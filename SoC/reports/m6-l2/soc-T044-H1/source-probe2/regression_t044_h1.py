"""Host-only P2 regression: real Python gates, synthetic reports/DBs, no EDA."""
import ast
from copy import deepcopy
from decimal import Decimal
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import types
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parent
BASE=SOURCE.parent
ROOT=SOURCE.parents[4]
checks={}

def no_process(event,args):
    if event in ('subprocess.Popen','os.system','os.exec','os.posix_spawn'):
        raise AssertionError('Regression forbids real child processes: '+event)
sys.addaudithook(no_process)

# The archived P1 regression expects the pre-C7 allocation and decision. Supply
# those fixture bytes in memory; never edit the consumed P1 registration.
original_read=Path.read_text
original_bytes=Path.read_bytes
allocation=json.loads((BASE/'allocation.json').read_text())
allocation['execution_blockers']=['C7: independent review pending (historical fixture)']
allocation['c7_review']['result']='PENDING'
manifest=json.loads((BASE/'manifest.json').read_text())
wanted=manifest['files']['AI/T044-H1-RASOAT-DE.md']
decision=(ROOT/'AI/T044-H1-RASOAT-DE.md').read_bytes()
h=hashlib.sha256();legacy_decision=None
for i,b in enumerate(decision):
    h.update(bytes([b]))
    if h.hexdigest()==wanted:legacy_decision=decision[:i+1].decode();break
assert legacy_decision is not None,'Historical P1 decision must be an intact prefix'
def historical_read(path,*args,**kwargs):
    if path==BASE/'allocation.json':return json.dumps(allocation)
    if path==ROOT/'AI/T044-H1-RASOAT-DE.md':return legacy_decision
    return original_read(path,*args,**kwargs)
def historical_bytes(path):
    if path==ROOT/'AI/T044-H1-RASOAT-DE.md':return legacy_decision.encode()
    return original_bytes(path)
sys.path.insert(0,str(BASE/'source'))
with patch.object(Path,'read_text',historical_read),patch.object(Path,'read_bytes',historical_bytes),patch('builtins.print'):
    legacy=runpy.run_path(str(BASE/'source/regression_t044_h1.py'))
assert len(legacy['checks'])==37 and all(legacy['checks'].values())
checks.update({'P1_'+k:v for k,v in legacy['checks'].items()})

# Load actual P2 modules under independent names to avoid the archived imports.
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
sys.path.insert(0,str(SOURCE))
physical=load('probe2_physical',SOURCE/'audit_t044_h1.py')
supervisor=load('probe2_supervisor',SOURCE/'supervise_t044_h1.py')
from audit_electrical_t044_h1 import audit_electrical, audit_reports, tables, CORNERS, CLOCKS
collector=load('probe2_collector',SOURCE/'collect_t044_h1.py')
before,locked,repaired,targets=legacy['fixtures']()
primary=deepcopy(repaired)
primary['nets']['protected-data']=deepcopy(primary['nets']['protected-clock'])
primary['nets']['protected-data']['type']='SIGNAL'
before['nets']['protected-data']=deepcopy(before['nets']['protected-clock'])
before['nets']['protected-data']['type']='SIGNAL'
locked['nets']['protected-data']=deepcopy(primary['nets']['protected-data'])
for n in ('protected-data','protected-clock'):primary['nets'][n]['wire']='rerouted-'+n
for t in ('t0','t1','leaf0','leaf1'):primary['nets'][t]['wire']='fresh-'+t
result=physical.audit(before,primary,targets,'post-drt',repaired,probe2=True)
assert result['passed'],result['errors']
assert result['protected_wire_summary']['count']==2
assert result['protected_wire_summary']['clock_count']==1 and result['protected_wire_summary']['nonclock_count']==1
assert result['protected_wire_summary']['delta_from_probe1']==-99
assert set(result['protected_wire_changes'])=={'protected-data','protected-clock'}
assert result['protected_wire_changes']['protected-clock']['clock']
assert not physical.audit(before,primary,targets,'post-drt',repaired)['passed']
checks['P2_wire_observed_names_clock_nonclock_counts_and_P1_strict']=True
for mode in ('init','repair','placement','pre-drt'):
    bad=deepcopy(locked);bad['nets']['protected-clock']['wire']='changed'
    r=physical.audit(before,bad,targets,mode,repaired,locked,probe2=True)
    assert any(e[0]=='protected_net_changed' for e in r['errors'])
checks['P2_wire_before_primary_DRT_still_blocks']=True
for mode in ('post-drt','antenna','restored'):
    good=deepcopy(primary)
    if mode=='restored':
        for n,old in before['instances'].items():
            good['instances'][n]['status']=old['status'];good['instances'][n]['dont_touch']=old['dont_touch']
        for n,old in before['nets'].items():good['nets'][n]['dont_touch']=old['dont_touch']
    assert physical.audit(before,good,targets,mode,repaired,probe2=True)['passed']
    for key,value in (('master','bad'),('location',[1,0]),('orient','MX'),('status','UNPLACED')):
        bad=deepcopy(good);bad['instances']['d0'][key]=value
        assert any(e[0]=='old_instance_'+key for e in physical.audit(before,bad,targets,mode,repaired,probe2=True)['errors'])
    for key,value in (('terms',[['d0','X']]),('ports',['extra']),('type','ANALOG'),('pdn',[['bad']]),
                      ('guides',[]),('guide_via',[]),('dont_touch',not good['nets']['protected-clock']['dont_touch'])):
        bad=deepcopy(good);bad['nets']['protected-clock'][key]=value
        assert not physical.audit(before,bad,targets,mode,repaired,probe2=True)['passed'],(mode,key)
checks['P2_old_cells_terms_ports_guides_type_PDN_flags_still_block']=True
bad=deepcopy(primary)
for snap in (before,bad):
    snap['nets']['VPWR']=deepcopy(snap['nets']['protected-clock'])
    snap['nets']['VPWR']['type']='POWER';snap['nets']['VPWR']['dont_touch']=False
bad['nets']['VPWR']['wire']='changed-PDN'
assert ['power_geometry','VPWR'] in physical.audit(before,bad,targets,'post-drt',repaired,probe2=True)['errors']
checks['P2_power_wire_still_blocks']=True
del before['nets']['VPWR']
# Later pre-DRT permits measured collateral, while retaining per-round stale-wire.
round_before=deepcopy(primary)
antenna=deepcopy(primary)
antenna['instances']['ANT']=legacy['inst']('sky130_fd_sc_hd__diode_2',{'DIODE':legacy['pin']('INPUT','t0')})
antenna['nets']['t0']['terms']=sorted(antenna['nets']['t0']['terms']+[['ANT','DIODE']])
antenna['nets']['t0']['wire']=None
r=physical.audit(before,antenna,targets,'pre-drt',repaired,round_before,{},1,probe2=True)
assert r['passed'],r['errors']
antenna['nets']['t0']['wire']='stale'
assert any(e[0]=='stale_split_wire' for e in physical.audit(before,antenna,targets,'pre-drt',repaired,round_before,{},1,probe2=True)['errors'])
checks['P2_antenna_collateral_observed_stale_round_wire_still_blocks']=True

# C7 P2 must block before mkdir/flock/docker ps or any child process.
with patch.object(sys,'argv',['supervise']),patch.object(supervisor.subprocess,'run',side_effect=AssertionError('PROCESS_FORBIDDEN')),patch.object(supervisor.subprocess,'check_output',side_effect=AssertionError('PROCESS_FORBIDDEN')):
    try:supervisor.main()
    except AssertionError as e:assert 'C7/P2.5' in str(e)
    else:raise AssertionError('Pending P2 review accepted')
checks['P2_C7_pending_blocks_before_any_process']=True
# Lifecycle and C5 are byte-for-byte equivalent functions to the tested P1 code.
def function_ast(path,name):
    return ast.dump(next(x for x in ast.parse(path.read_text()).body if isinstance(x,ast.FunctionDef) and x.name==name),include_attributes=False)
for name in ('supervise_container','memory'):
    assert function_ast(SOURCE/'supervise_t044_h1.py',name)==function_ast(BASE/'source/supervise_t044_h1.py',name)
checks['P2_B4_C5_functions_identical_to_11_tested_P1_lifecycle_cases']=True
assert (SOURCE/'config-T044-H1-2.json').read_bytes()==(BASE/'source/config-T044-H1-1.json').read_bytes()
old=(BASE/'source/repair_electrical_t044_h1.tcl').read_text()
new=(SOURCE/'repair_electrical_t044_h1.tcl').read_text()
assert new==old.replace('/soc-T044-H1/source','/soc-T044-H1/source-probe2').replace('--mode $mode]','--mode $mode --probe2]').replace('# Probe 1 decision:','# P2.2 decision:')
old_table=(BASE/'prediction.md').read_text().split('| Đại lượng',1)[1].split('\n\nGiữ nguyên bảng',1)[0]
assert '| Đại lượng'+old_table in (BASE/'probe2/prediction.md').read_text()
checks['P2_config_chain_and_old_prediction_table_unchanged']=True
report_tcl=(SOURCE/'report_electrical_t044_h1.tcl').read_text()
for missing in (0,1):
    stub='''
set ::env(SCRIPTS_DIR) /mock
set calls {};set messages {}
proc source {args} {}
proc puts {s} {lappend ::messages $s}
proc get_nets {args} {if {$::missing} {return {}};return unique}
proc report_check_types {args} {
    if {[lsearch -exact $args -net]>=0 && [lsearch -exact $args -violators]>=0} {error CLOCK_MET_PINS_OMITTED}
    if {[lindex $args [expr {[lsearch -exact $args -digits]+1}]] != 17} {error PRECISION}
    lappend ::calls $args
}
'''
    script=stub+'\nset missing '+str(missing)+'\nset code [catch {'+report_tcl+'} why]\n'
    script+='list $code [llength $calls] [expr {[lsearch -exact $messages H1_P2_ELECTRICAL_REPORTS_COMPLETE]>=0}]'
    assert legacy['tcl_eval'](script)==('0 6 1' if not missing else '1 1 0')
checks['P2_actual_STA_report_Tcl_all_five_clocks_MET_precision17_missing_net_terminal']=True
with tempfile.TemporaryDirectory(prefix='t044-h1-p2-cli-') as tmp:
    tmp=Path(tmp);target_path=tmp/'targets.json'
    target_path.write_text(json.dumps({'probe1_data_nets':sorted(targets)}))
    for label,data in (('before',before),('seeds',repaired)):
        with gzip.open(tmp/(label+'.json.gz'),'wt') as f:json.dump(data,f)
    def cli_path(value):
        if str(value)=='/work/reports/m6-l2/soc-T043/baseline/target-nets.json':return target_path
        return Path(value)
    argv=['audit','synthetic.odb',str(tmp/'post-drt'),'--before',str(tmp/'before.json.gz'),
          '--seeds',str(tmp/'seeds.json.gz'),'--mode','post-drt','--probe2']
    with patch.object(physical,'snapshot',return_value=primary),patch.object(physical,'Path',cli_path),patch.object(sys,'argv',argv),patch('builtins.print'):
        physical.main()
    gate=json.loads((tmp/'post-drt.json').read_text())
    assert gate['passed'] and gate['protected_wire_summary']['count']==2
checks['P2_actual_physical_CLI_probe2_flag_records_wire_changes']=True

# Electrical fixtures contain all nine corners and all five clock nets. Clean
# clock pins are included so a sub-limit regression cannot hide in totals.
def row(kind,pin,actual='0.5',limit='1'):
    return {'check':kind,'pin':pin,'actual':actual,'limit':limit,'ratio':str(Decimal(actual)/Decimal(limit)),
            'violated':Decimal(actual)>Decimal(limit)}
b,a,repair,ts=legacy['fixtures']();b['counts']={'buffers':0,'diodes':1};a=deepcopy(repair)
a['counts']={'buffers':2,'diodes':1}
for n in CLOCKS:
    for snap in (b,a):
        snap['nets'][n]=legacy['net']([[n,'X']]);snap['nets'][n]['type']='CLOCK'
        snap['instances'][n]=legacy['inst']('clock',{'X':legacy['pin']('OUTPUT',n)})
refs={c:[] for c in CORNERS};measured=deepcopy(refs)
clocks={c:{n:[row(k,n+'/X') for k in ('slew','cap')] for n in CLOCKS} for c in CORNERS}
metrics={}
for c in CORNERS:
    for k in ('slew','cap'):metrics[f'design__max_{k}_violation__count__corner:{c}']=0
    for k,v in (('setup','4.5'),('hold','0.02')):
        metrics[f'timing__{k}__ws__corner:{c}']=v;metrics[f'timing__{k}_vio__count__corner:{c}']=0

def electric(ref=None,cur=None,met=None,cr=None,cm=None,exceptions=None):
    return audit_electrical(b,a,refs if ref is None else ref,measured if cur is None else cur,
        metrics if met is None else met,set() if exceptions is None else exceptions,
        clocks if cr is None else cr,clocks if cm is None else cm)
assert electric()['passed']
assert electric()['clock_comparison_count']==90
checks['P2_electrical_clean_nine_corners_five_clocks_pass']=True
corner=sorted(CORNERS)[0]
for pin in ('l0/A','b0/A'):
    for kind in ('slew','cap'):
        ref=deepcopy(refs);cur=deepcopy(measured);met=deepcopy(metrics)
        ref[corner]=[row(kind,'d1/X','2')]
        cur[corner]=[row(kind,pin,'2')];met[f'design__max_{kind}_violation__count__corner:{corner}']=1
        r=electric(ref,cur,met)
        assert not r['passed'] and r['new_violation_count']==1
        assert r['new_violations'][0]['old_cell']==(pin=='l0/A')
checks['P2_new_named_violation_old_reconnected_or_new_cell_blocks_despite_equal_totals']=True
cur=deepcopy(measured);met=deepcopy(metrics)
cur[corner]=[row('slew','l0/A','2')];met[f'design__max_slew_violation__count__corner:{corner}']=1
assert electric(cur=cur,met=met,exceptions={'l0/A'})['passed']
cur[corner]=[row('cap','l0/A','2')];met[f'design__max_slew_violation__count__corner:{corner}']=0
met[f'design__max_cap_violation__count__corner:{corner}']=1
assert not electric(cur=cur,met=met,exceptions={'l0/A'})['passed']
checks['P2_only_named_slew_exemption_never_cap']=True
for c in CORNERS:
    for kind,minimum in (('setup',Decimal('4')),('hold',Decimal('0.010'))):
        met=deepcopy(metrics);key=f'timing__{kind}__ws__corner:{c}'
        met[key]=str(minimum);assert electric(met=met)['passed']
        met[key]=str(minimum-Decimal('1e-24'));assert not electric(met=met)['passed']
        met[key]=str(minimum);met[f'timing__{kind}_vio__count__corner:{c}']=1
        assert not electric(met=met)['passed']
checks['P2_exact_setup_hold_boundaries_and_negative_paths_all_nine_corners']=True
for c in CORNERS:
    for n in CLOCKS:
        for k in (0,1):
            cm=deepcopy(clocks);cm[c][n][k]['actual']='0.500000000000000000000001'
            r=electric(cm=cm);assert not r['passed'] and r['clock_regression_count']==1
checks['P2_each_clock_pin_MET_slew_cap_regression_all_corners_blocks']=True
for value in ('NaN','Infinity','-Infinity'):
    met=deepcopy(metrics);met[f'timing__setup__ws__corner:{corner}']=value
    try:electric(met=met)
    except ValueError:pass
    else:raise AssertionError('Nonfinite metric accepted')
for kind in ('missing_corner','missing_clock','missing_pin','changed_limit','unknown_pin','truncated_metric'):
    cm=deepcopy(clocks);cur=deepcopy(measured);met=deepcopy(metrics)
    if kind=='missing_corner':del cur[corner]
    elif kind=='missing_clock':del cm[corner][CLOCKS[0]]
    elif kind=='missing_pin':cm[corner][CLOCKS[0]].pop()
    elif kind=='changed_limit':cm[corner][CLOCKS[0]][0]['limit']='2'
    elif kind=='unknown_pin':cur[corner]=[row('cap','UNKNOWN/X','2')]
    else:met[f'design__max_slew_violation__count__corner:{corner}']=1
    try:r=electric(cur=cur,met=met,cm=cm)
    except ValueError:pass
    else:assert not r['passed'],kind
checks['P2_missing_nonfinite_unknown_or_incomplete_evidence_never_passes']=True

with tempfile.TemporaryDirectory(prefix='t044-h1-p2-') as tmp:
    base=Path(tmp);raw=base/'runtime/runs/soc-T044-H1-2';out=base/'soc-T044-H1-2'
    sta=raw/'06-openroad-stapostpnr';baseline=raw/'02-soc-t044h1baselinesta'
    out.mkdir(parents=True);(base/'preflight').mkdir();sta.mkdir(parents=True);baseline.mkdir()
    (out/'started.txt').write_text('2000-01-01T00:00:00+00:00')
    (base/'preflight/resolved.json').write_text(json.dumps({'STA_CORNERS':sorted(CORNERS)}))
    def report(rows,marker):
        return ''.join(k+'\n'+''.join(f"{r['pin']} {r['limit']} {r['actual']} 0 ({'VIOLATED' if r['violated'] else 'MET'})\n" for r in rows if r['check']==kind)
                       for kind,k in (('slew','max slew'),('cap','max capacitance')))+marker+'\n'
    for c in CORNERS:
        for stage in (sta,baseline):
            p=stage/c;p.mkdir()
            (p/'h1-p2-checks.rpt').write_text(report([],'H1_P2_CHECKS_COMPLETE'))
            (p/'checks.rpt').write_text('max slew\nmax capacitance\n')
            for i,n in enumerate(CLOCKS):
                (p/f'h1-p2-clock-{i}.rpt').write_text(report(clocks[c][n],'H1_P2_CLOCK_COMPLETE '+n))
    (baseline/'state_out.json').write_text(json.dumps({'metrics':metrics}))
    exceptions=set(json.loads((ROOT/'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json').read_text()))
    assert audit_reports(b,a,baseline,sta,metrics,exceptions)['passed']
    path=sta/corner/'h1-p2-checks.rpt'
    for content in ('', 'max slew\nl0/A BAD 2 0 (VIOLATED)\nH1_P2_CHECKS_COMPLETE\n'):
        path.write_text(content)
        try:audit_reports(b,a,baseline,sta,metrics,exceptions)
        except ValueError:pass
        else:raise AssertionError('Malformed report accepted')
    path.write_text(report([],'H1_P2_CHECKS_COMPLETE'))
    checks['P2_actual_report_parser_completion_malformed_rows_and_clock_MET_coverage']=True
    for name,data in ((base/'runtime/d42-manifest.json.gz',b),
                      (raw/'04-soc-t044h1finalaudit/final.json.gz',a),
                      (out/'restored-audit.json.gz',{'allowed_target_descendants':sorted(ts|{'leaf0','leaf1'})})):
        name.parent.mkdir(parents=True,exist_ok=True)
        with gzip.open(name,'wt') as f:json.dump(data,f)
    spefs={}
    for rc in ('nom','min','max'):
        p=raw/'05-openroad-rcx'/rc/f'soc_top.{rc}.spef';p.parent.mkdir(parents=True);p.write_text('synthetic SPEF')
        spefs[rc+'_*']='/out/'+str(p.relative_to(base/'runtime'))
    actual_schema=json.loads((ROOT/'SoC/openlane/soc/runs/soc-25mhz-T042-d/53-openroad-stapostpnr/state_in.json').read_text())['spef']
    assert set(spefs)==set(actual_schema)
    state={'metrics':{**metrics,'antenna__violating__nets':0,'antenna__violating__pins':0,'route__drc_errors':0,'design__disconnected_pin__count':0},'spef':spefs}
    # JSON numeric fields match actual OpenLane state representation.
    state['metrics']={k:float(v) if isinstance(v,str) else v for k,v in state['metrics'].items()}
    (sta/'state_out.json').write_text(json.dumps(state))
    gates={'post-drt':{'passed':True,'protected_wire_summary':{'count':101,'clock_count':5}}}
    gates['final']=deepcopy(gates['post-drt'])
    def fixture_targets(path,*args,**kwargs):
        if path==ROOT/'SoC/reports/m6-l2/soc-T043/baseline/target-nets.json':
            return json.dumps({'probe1_data_nets':sorted(ts)})
        return original_read(path,*args,**kwargs)
    with patch.object(collector,'BASE',base),patch.object(collector,'RAW',raw),patch.object(collector,'OUT',out),patch.object(Path,'read_text',fixture_targets):
        r=collector.evaluate_final(sta,gates)
        assert r['all_thresholds_pass'],r['thresholds']
        assert r['predictions']['old_cells_scope_clock_wire_guide']=='SAI'
        p=sta/corner/'h1-p2-clock-0.rpt'
        badrows=deepcopy(clocks[corner][CLOCKS[0]]);badrows[0]['actual']='0.6'
        p.write_text(report(badrows,'H1_P2_CLOCK_COMPLETE '+CLOCKS[0]))
        r=collector.evaluate_final(sta,gates)
        assert not r['all_thresholds_pass'] and not r['thresholds']['P2_3_electrical']
    checks['P2_actual_collector_reaudits_and_rejects_clean_clock_regression']=True

    # Run the real final-STA override body. Only the OpenLane superclass and
    # container path prefix are adapted; report audit and failure are real.
    tree=ast.parse((SOURCE/'flow_t044_h1.py').read_text())
    method=next(m for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='T044H1FinalSTA'
                for m in c.body if isinstance(m,ast.FunctionDef) and m.name=='run')
    cls=ast.ClassDef(name='FinalSTA',bases=[ast.Name(id='Parent',ctx=ast.Load())],keywords=[],body=[method],decorator_list=[])
    module=ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[]))
    def mapped_path(*parts):
        p=Path(*parts)
        if p.is_relative_to('/out'):return base/'runtime'/p.relative_to('/out')
        if p.is_relative_to('/work'):return ROOT/'SoC'/p.relative_to('/work')
        return p
    real_gzip_open=gzip.open
    class Parent:
        def run(self,state_in,**kwargs):return {},state_in.metrics
    class State(dict):pass
    ns={'Parent':Parent,'Path':mapped_path,'json':json,
        'gzip':types.SimpleNamespace(open=lambda p,*a,**kw:real_gzip_open(mapped_path(p),*a,**kw)),
        'DesignFormat':types.SimpleNamespace(SPEF='spef')}
    exec(compile(module,'<actual final STA run>','exec'),ns)
    step=ns['FinalSTA']();step.step_dir=str(sta)
    sin=State(spef={k:str(mapped_path(v)) for k,v in spefs.items()});sin.metrics=state['metrics']
    p.write_text(report(clocks[corner][CLOCKS[0]],'H1_P2_CLOCK_COMPLETE '+CLOCKS[0]))
    step.run(sin)
    assert json.loads((sta/'p2-electrical-audit.json').read_text())['passed']
    p.write_text(report(badrows,'H1_P2_CLOCK_COMPLETE '+CLOCKS[0]))
    try:step.run(sin)
    except ValueError as e:assert 'P2.3 final electrical gate failed' in str(e)
    else:raise AssertionError('Final STA accepted clock regression')
    assert not json.loads((sta/'p2-electrical-audit.json').read_text())['passed']
    p.write_text(report(clocks[corner][CLOCKS[0]],'H1_P2_CLOCK_COMPLETE '+CLOCKS[0]))
    (sta/corner/'h1-p2-checks.rpt').write_text(report([row('cap','l0/A','2')],'H1_P2_CHECKS_COMPLETE'))
    sin.metrics={**state['metrics'],f'design__max_cap_violation__count__corner:{corner}':1}
    try:step.run(sin)
    except ValueError as e:assert 'P2.3 final electrical gate failed' in str(e)
    else:raise AssertionError('Final STA accepted new electrical violation')
    audit=json.loads((sta/'p2-electrical-audit.json').read_text())
    assert not audit['passed'] and audit['new_violation_count']==1
    checks['P2_actual_final_STA_gate_rejects_new_violation_and_clock_regression_persists_failure']=True

    # An inherited baseline SPEF from the same tag must also fail.
    from audit_electrical_t044_h1 import validate_final_spefs
    validate_final_spefs(sin['spef'],raw)
    badspef=deepcopy(sin['spef']);badspef['nom_*']=str(baseline/'soc_top.nom.spef')
    try:validate_final_spefs(badspef,raw)
    except ValueError:pass
    else:raise AssertionError('Inherited RCX accepted')
    checks['P2_final_three_RC_SPEFs_required_no_baseline_substitution']=True

    # Collector main must not call a completed Tcl marker sufficient when an
    # obligatory post-filler physical audit is absent.
    repair_dir=raw/'03-soc-t044h1repair';repair_dir.mkdir()
    gate=deepcopy(result);gate.update(legacy221_total=221,legacy221_changed=0)
    for name in ('locked','init','before-repair','repair','placement','pre-drt','post-drt','antenna-final','restored'):
        (repair_dir/(name+'.json')).write_text(json.dumps(gate))
    for name,content in {'exit.txt':'0','finished.txt':'2000-01-01T00:00:01+00:00',
                         'console.log':'H1_TECHNICAL_SEQUENCE_COMPLETE',
                         'kernel-before.txt':'','kernel-after.txt':'',
                         'memory.jsonl':json.dumps({'available_bytes':2**30,'swap_used_bytes':0,'stop':False})}.items():
        (out/name).write_text(content)
    (out/'supervisor-result.json').write_text(json.dumps({'kernel_before_exit':0,'kernel_after_exit':0}))
    (out/'container-inspect.json').write_text(json.dumps([{'State':{'OOMKilled':False},'HostConfig':{'Memory':8*2**30,'NetworkMode':'none'}}]))
    (base/'probe2').mkdir();(base/'probe2/probe1-wire-reference.json').write_bytes((BASE/'probe2/probe1-wire-reference.json').read_bytes())
    with patch.object(collector,'BASE',base),patch.object(collector,'RAW',raw),patch.object(collector,'OUT',out),patch('builtins.print'):
        try:collector.main()
        except SystemExit as e:assert e.code==1
        else:raise AssertionError('Missing final audit accepted')
    collected=json.loads((out/'collection.json').read_text())
    assert collected['missing_required_audits']==['final'] and not collected['technical_sequence_complete']
    assert collected['final_electrical'] is None and collected['collector_exit']==1
    checks['P2_collector_missing_final_physical_audit_still_blocks']=True

prepare=load('probe2_prepare',SOURCE/'prepare_t044_h1.py')
def manifest_case(change=None):
    with tempfile.TemporaryDirectory(prefix='t044-h1-p2-manifest-') as tmp:
        root=Path(tmp);base=root/'SoC/reports/m6-l2/soc-T044-H1';probe=base/'probe2'
        probe.mkdir(parents=True);(base/'source-probe2').mkdir()
        parent_name='SoC/fixture/42-soc-repairantennaspostdrt/soc_top.odb'
        parent_bytes=b'synthetic d42 for manifest regression'
        inputs={'AI/T044-H1-RASOAT-DE.md':decision,
                'AI/T044-H1-RASOAT-CHAY.md':b'old review\n',
                'AI/T044-H1-BAOCAO.md':b'old report\n','AI/NOTES.md':b'old notes\n',
                'AI/T044-H1-DE-merged.md':b'fixed proposal',parent_name:parent_bytes,
                'SoC/reports/m6-l2/soc-T044-H1/prediction.md':b'fixed P1 prediction'}
        for name,data in inputs.items():
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        old={'branch':'claude/keen-ptolemy-87e1d3','parent_sha256':prepare.PARENT,
             'files':{n:prepare.PARENT if n==parent_name else hashlib.sha256(data).hexdigest() for n,data in inputs.items()}}
        (base/'manifest.json').write_text(json.dumps(old))
        (base/'allocation.json').write_text('{}');(base/'experiments-entry.md').write_text('P1 entry')
        (base/'soc-T044-H1-1').mkdir()
        for n in ('post-drt-audit.json.gz','collection.json'):(base/'soc-T044-H1-1'/n).write_text('P1 frozen')
        (probe/'allocation.json').write_text((BASE/'probe2/allocation.json').read_text())
        (probe/'prediction.md').write_text('fixed P2 prediction')
        (probe/'experiments-entry.md').write_text('fixed P2 entry')
        (base/'source-probe2/test.py').write_text('corrective source')
        def fake_git(command,**kwargs):
            if command==['git','branch','--show-current']:return 'claude/keen-ptolemy-87e1d3\n'
            assert command==['git','rev-parse','HEAD']
            return 'fixture-head\n'
        def fixture_hash(data=b''):
            if data==parent_bytes:return types.SimpleNamespace(hexdigest=lambda:prepare.PARENT)
            return hashlib.sha256(data)
        completed_report=b'Probe 1 result header\nold report\nsection 12\n'
        if change in ('initial_result_header','initial_result_header_tampered'):
            data=completed_report+b'new section 13\n'
            if change.endswith('_tampered'):data=data.replace(b'Probe 1',b'Probe X')
            (root/'AI/T044-H1-BAOCAO.md').write_bytes(data)
        with patch.object(prepare,'ROOT',root),patch.object(prepare,'BASE',base),patch.object(prepare,'PROBE',probe),patch.object(prepare,'hashlib',types.SimpleNamespace(sha256=fixture_hash)),patch.object(prepare,'PROBE1_RESULT_REPORT_SHA',hashlib.sha256(completed_report).hexdigest()),patch.object(prepare.subprocess,'check_output',fake_git),patch('builtins.print'):
            try:prepare.prepare()
            except AssertionError:
                assert change=='initial_result_header_tampered'
                assert not (probe/'manifest.json').exists()
                return
            assert change!='initial_result_header_tampered'
            first=(probe/'manifest.json').read_bytes()
            if change=='review_append':
                (root/prepare.REVIEW).write_bytes(inputs[prepare.REVIEW]+'\nRà Probe 2\n'.encode())
            elif change=='review_edit':(root/prepare.REVIEW).write_text('edited old review\nnew tail')
            elif change=='P1_prediction':(base/'prediction.md').write_text('changed P1')
            elif change=='P2_prediction':(probe/'prediction.md').write_text('changed P2')
            elif change=='proposal':(root/'AI/T044-H1-DE-merged.md').write_text('changed proposal')
            elif change=='parent':(root/parent_name).write_text('changed d42')
            elif change=='source':(base/'source-probe2/test.py').write_text('corrective source updated')
            elif change=='started':
                (base/'soc-T044-H1-2').mkdir();(base/'soc-T044-H1-2/started.txt').write_text('consumed')
            elif change=='runtime':(base/'runtime/runs/soc-T044-H1-2').mkdir(parents=True)
            accepted=change in (None,'review_append','source','initial_result_header')
            try:prepare.prepare()
            except AssertionError:
                assert not accepted,change
                assert (probe/'manifest.json').read_bytes()==first
            else:
                assert accepted,change
                new=json.loads((probe/'manifest.json').read_text())
                assert set(old['files'])<=set(new['files'])
                assert prepare.REVIEW in new['files']
                if change=='review_append':
                    assert new['files'][prepare.REVIEW]==hashlib.sha256((root/prepare.REVIEW).read_bytes()).hexdigest()
                assert json.loads((probe/'allocation.json').read_text())['execution_blockers']
for case in (None,'review_append','source','review_edit','P1_prediction','P2_prediction','proposal','parent','started','runtime',
             'initial_result_header','initial_result_header_tampered'):
    manifest_case(case)
checks['P2_manifest_keeps_inputs_append_only_review_freezes_predictions_parent_and_consumed_tag']=True

print(json.dumps({'method':'Host-only; synthetic snapshots, full-precision reports, AST/Tcl/process stubs; no EDA/Docker',
                  'checks':checks,'passed':len(checks),'legacy_groups':37},indent=2))
