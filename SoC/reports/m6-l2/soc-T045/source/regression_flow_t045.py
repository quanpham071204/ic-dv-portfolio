"""Execute actual STA override body and Tcl report body with EDA boundaries stubbed."""
import ast
import ctypes
import ctypes.util
import json
from pathlib import Path
import tempfile
import types
from audit_electrical_t045 import CLOCKS
from evaluate_t045 import evaluate

SOURCE=Path(__file__).resolve().parent


def tcl_eval(script):
    lib=ctypes.CDLL(ctypes.util.find_library('tcl8.6'))
    lib.Tcl_CreateInterp.restype=ctypes.c_void_p
    lib.Tcl_Eval.argtypes=[ctypes.c_void_p,ctypes.c_char_p]
    lib.Tcl_GetStringResult.argtypes=[ctypes.c_void_p];lib.Tcl_GetStringResult.restype=ctypes.c_char_p
    lib.Tcl_DeleteInterp.argtypes=[ctypes.c_void_p]
    interp=lib.Tcl_CreateInterp()
    try:
        rc=lib.Tcl_Eval(interp,script.encode());text=lib.Tcl_GetStringResult(interp).decode()
        assert rc==0,text
        return text
    finally:lib.Tcl_DeleteInterp(interp)


def test_tcl(before):
    checks={}
    for p in SOURCE.glob('*.tcl'):
        # Pass arbitrary script bytes safely as a hex string, never Tcl quoting.
        assert tcl_eval('info complete [binary decode hex '+p.read_bytes().hex()+']')=='1'
    checks['all_Tcl_scripts_info_complete_on_host_libtcl']=True
    clocks=list(CLOCKS)+sorted(n.replace('\\','') for n,v in before['nets'].items() if v['type']=='CLOCK' and n.replace('\\','') not in CLOCKS)
    body=(SOURCE/'report_electrical_t045.tcl').read_text()
    for missing in (0,1):
        stub='''
set ::env(SCRIPTS_DIR) /stub
set calls {}; set messages {}
proc source {path} {if {$path eq "/out/clock-nets.tcl"} {set ::h1_clock_nets $::all_clocks}}
proc puts {s} {lappend ::messages $s}
proc get_nets {args} {if {$::missing} {return {}}; return unique}
proc report_check_types {args} {
    if {[lsearch -exact $args -net]>=0 && [lsearch -exact $args -violators]>=0} {error OMITTED_MET}
    if {[lindex $args [expr {[lsearch -exact $args -digits]+1}]] != 17} {error PRECISION}
    lappend ::calls $args
}
'''
        script=stub+'\nset all_clocks {'+' '.join(clocks)+'}\nset missing '+str(missing)+'\n'
        script+='set code [catch {'+body+'} why]\nlist $code [llength $calls]'
        assert tcl_eval(script)==('1 1' if missing else '0 '+str(len(clocks)+1))
    checks['actual_report_Tcl_all_parent_clocks_MET_precision17_missing_net_fails']=True
    checks.update(test_forest_faults(before))
    return checks


def test_final_sta(before,after,baseline,final,metrics,exceptions,spefs,raw):
    method=next(m for c in ast.parse((SOURCE/'flow_t045.py').read_text()).body
        if isinstance(c,ast.ClassDef) and c.name=='T045FinalSTA' for m in c.body if isinstance(m,ast.FunctionDef) and m.name=='run')
    cls=ast.ClassDef(name='FinalSTA',bases=[ast.Name(id='Parent',ctx=ast.Load())],keywords=[],body=[method],decorator_list=[])
    module=ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[]))
    from audit_electrical_t045 import validate_final_spefs
    class Parent:
        def run(self,state,**kwargs):return {},metrics
    ns={'Parent':Parent,'Path':Path,'json':json,'RAW':raw,
        'validate_final_spefs':validate_final_spefs,'exceptions':lambda:exceptions,
        'read_snapshot':lambda p:before if str(p)=='/out/parent.json.gz' else after,
        'unique':lambda p:baseline if 'baselinesta' in p else raw/'13-soc-t044h1finalaudit/final.json.gz',
        'DesignFormat':types.SimpleNamespace(SPEF='spef')}
    class State(dict):metrics={}
    with tempfile.TemporaryDirectory(prefix='t045-final-sta-') as td:
        def replay(b,a,base,stage,m,ex,output):return evaluate(b,a,base,final,m,ex,output)
        ns['evaluate']=replay
        exec(compile(module,'<actual T045FinalSTA.run>','exec'),ns)
        step=ns['FinalSTA']();step.step_dir=td
        state=State(spef=spefs)
        _,returned=step.run(state)
        assert returned['t045__electrical_gate__pass']==0
        d=json.loads((Path(td)/'electrical-audit.json').read_text())
        assert d['new_violation_count']==357 and len(d['clock_coverage_changes'])==15
        bad=State(spef={})
        _,returned=step.run(bad)
        assert returned['t045__electrical_gate__pass']==0
        assert json.loads((Path(td)/'electrical-audit.json').read_text())['status']=='DATA_ERROR'
    return {'actual_final_STA_body_replays_saved_reports_and_persists_FAIL':True,
            'actual_final_STA_body_persists_DATA_ERROR_and_rejection_without_losing_state':True,
            **test_collector(before,after,baseline,final,metrics,exceptions,spefs)}


def test_collector(before,after,baseline,final,metrics,exceptions,spefs):
    """Historical report fixture, temporary T045 layout; no new baseline claimed."""
    from unittest.mock import patch
    import collect_t045 as collector
    import importlib
    import evaluate_t045 as evaluation
    importlib.reload(evaluation)
    importlib.reload(collector)
    from evaluate_t045 import register_baseline
    from decimal import Decimal
    with tempfile.TemporaryDirectory(prefix='t045-collector-') as td:
        temp=Path(td);raw=temp/'runtime/runs/soc-T045-1';out=temp/'result';raw.mkdir(parents=True);out.mkdir()
        bs=raw/'02-soc-t045baselinesta';bs.mkdir()
        for c in collector.CORNERS:(bs/c).symlink_to(baseline/c,target_is_directory=True)
        (bs/'state_out.json').symlink_to(baseline/'state_out.json')
        bmetrics=json.loads((baseline/'state_out.json').read_text(),parse_float=Decimal)['metrics']
        registration=register_baseline(before,bs,bmetrics,exceptions,metrics,bs/'baseline-registration.json',historical_sta=final)
        delta=registration['named_set_delta_from_historical']
        assert delta['reference_count']==2563 and delta['measured_count']==2664
        assert len(delta['added'])==458 and len(delta['removed'])==357
        fs=raw/'15-openroad-stapostpnr';fs.mkdir()
        for c in collector.CORNERS:(fs/c).symlink_to(final/c,target_is_directory=True)
        rcx=raw/'14-openroad-rcx';rcx.mkdir()
        paths={}
        for key,path in spefs.items():
            rc=key.split('_')[0];(rcx/rc).mkdir()
            dest=rcx/rc/Path(path).name;dest.symlink_to(path)
            paths[key]='/out/'+str(dest.relative_to(temp/'runtime'))
        (fs/'state_in.json').write_text(json.dumps({'spef':paths}))
        (out/'supervisor-result.json').write_text(json.dumps({'supervisor_exit':1,'original_exit':1,'container_shutdown_confirmed':True}))
        (out/'console.log').write_text('H1_TECHNICAL_SEQUENCE_COMPLETE\n')
        repair=raw/'03-soc-t045repair';repair.mkdir()
        for name in ('locked','init','before-repair','repair','placement','pre-drt','post-drt','antenna-final','restored'):
            (repair/(name+'.json')).write_text(json.dumps({'mode':name,'passed':True,'errors':[],
                'protected_wire_summary':{'count':0,'clock_count':0},'protected_wire_changes':{}}))
        fa=raw/'13-soc-t045finalaudit';fa.mkdir();(fa/'final.json.gz').write_text('Cached read-only snapshot boundary')
        with patch.object(collector,'read_snapshot',lambda p:before if Path(p).name=='parent.json.gz' else after), patch.object(collector,'score_predictions',return_value={'historical_fixture':{'score':'CHUA_KIEM'}}):
            r=collector.collect(out,raw)
        assert r['collector_exit']==1 and r['missing_audits']==['final'] and 'error' not in r,r
        assert r['electrical']['new_violation_count']==357
        assert len(r['electrical']['clock_coverage_changes'])==15
        assert r['electrical']['clock_status']=='không so sánh được'
        assert r['metric_origin'].startswith('Diagnostics from saved STA logs')
        assert (out/'collection.json').is_file()
    return {'actual_collector_saved_STA_missing_final_audit_and_original_failure_preserved':True}


def test_forest_faults(before):
    from selector_t045 import forest
    selector=json.loads((SOURCE.parent/'selector.json').read_text())
    args=(selector['roots'],selector['children'])
    good=forest(before,*args)
    name=next(n for n in good['anchors'] if n.replace('\\','') in selector['children'])
    driver=good['anchors'][name]['driver'][0]
    def rejected(s):
        try:forest(s,*args)
        except AssertionError:return
        raise AssertionError('Invalid forest accepted')
    for mode in ('cycle','multi_driver','normalization_collision'):
        bad={**before,'nets':dict(before['nets'])}
        if mode=='normalization_collision':bad['nets']['net\\10849']=before['nets'][name]
        else:
            terms=list(before['nets'][name]['terms'])
            if mode=='cycle':terms.append([driver,'A'])
            else:
                other=next(a['driver'] for n,a in good['anchors'].items() if n!=name)
                terms.append(other)
            bad['nets'][name]={**before['nets'][name],'terms':terms}
        rejected(bad)
    return {'actual_stage07_forest_cycle_multidriver_name_collision_rejected':True}
