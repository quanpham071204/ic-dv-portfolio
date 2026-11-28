"""Host-only regressions: synthetic RAM data and mocked processes, never EDA/Docker."""
import ast
import ctypes
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import signal
import sys
import tempfile
import types
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parent
sys.modules.setdefault('odb',types.ModuleType('odb'))
from audit_t044_h1 import audit
import audit_t044_h1 as audit_module
import supervise_t044_h1 as supervisor

checks={}


def pin(direction,net):
    return {'direction':direction,'type':'SIGNAL','net':net,'bbox':[0,0,10,10],'layers':['met1']}


def inst(master,pins):
    return {'master':master,'pins':pins,'location':[0,0],'origin':[0,0],
            'orient':'R0','bbox':[0,0,10,10],'macro':False,'status':'PLACED','dont_touch':False}


def net(terms,wire='baseline-wire'):
    return {'terms':sorted(terms),'ports':[],'type':'SIGNAL','dont_touch':False,
            'wire':wire,'pdn':[],'guides':[['met1',-10,-10,300000,300000]],
            'guide_via':[['met1','met1',-10,-10,300000,300000]]}


def fixtures():
    before={'instances':{},'nets':{},'source_sha256':'synthetic-d42','dbu_per_micron':1000,'counts':{}}
    targets={f't{k}' for k in range(269)}
    for k in range(269):
        t,d,l=f't{k}',f'd{k}',f'l{k}'
        before['instances'][d]=inst('driver',{'X':pin('OUTPUT',t)})
        before['instances'][l]=inst('load',{'A':pin('INPUT',t)})
        before['nets'][t]=net([[d,'X'],[l,'A']])
    before['instances']['old-diode']=inst('sky130_fd_sc_hd__diode_2',{'DIODE':pin('INPUT','t2')})
    before['nets']['t2']['terms'].append(['old-diode','DIODE'])
    before['nets']['t2']['terms'].sort()
    before['instances']['d2']['status']='FIRM'
    before['instances']['l2']['status']='LOCKED'
    before['nets']['protected-clock']=net([])
    before['nets']['protected-clock']['type']='CLOCK'
    locked=deepcopy(before)
    for name,i in locked['instances'].items():
        if i['status']=='PLACED':i['status']='FIRM'
        i['dont_touch']=name.startswith('d')
    locked['nets']['protected-clock']['dont_touch']=True
    repaired=deepcopy(locked)
    repaired['source_sha256']='synthetic-prelegalize-repair'
    for k in (0,1):
        t,b,leaf=f't{k}',f'b{k}',f'leaf{k}'
        repaired['instances'][b]=inst('sky130_fd_sc_hd__buf_1',{'A':pin('INPUT',t),'X':pin('OUTPUT',leaf)})
        repaired['instances'][f'l{k}']['pins']['A']['net']=leaf
        repaired['nets'][t]=net([[f'd{k}','X'],[b,'A']],None)
        repaired['nets'][leaf]=net([[b,'X'],[f'l{k}','A']],None)
    return before,locked,repaired,targets


before,locked,repaired,targets=fixtures()
assert audit(before,repaired,targets,'pre-drt',repaired,locked)['passed']
primary=deepcopy(repaired)
for t in ('t0','t1','leaf0','leaf1'):
    primary['nets'][t]['wire']='fresh-primary-wire-'+t
assert audit(before,primary,targets,'post-drt',repaired)['passed']
round_before=deepcopy(primary)
round_before['source_sha256']='synthetic-before-antenna-1'
for b in ('b0','b1'):
    round_before['instances'][b]['status']='FIRM'
antenna=deepcopy(round_before)
antenna['instances']['ANTENNA_TEST']=inst('sky130_fd_sc_hd__diode_2',{'DIODE':pin('INPUT','t0')})
antenna['nets']['t0']['terms']=sorted(antenna['nets']['t0']['terms']+[['ANTENNA_TEST','DIODE']])
antenna['nets']['t0']['wire']=None
seeds=deepcopy(repaired)
# Record an observed antenna birth, without inventing a diode seed.
birth=audit(before,antenna,targets,'pre-drt',seeds,round_before,antenna_round=1)
assert birth['passed'],birth['errors']
diodes=birth['antenna_diodes']
r=audit(before,antenna,targets,'pre-drt',seeds,round_before,diodes)
assert r['passed'],r['errors']
assert antenna['nets']['t1']['wire']=='fresh-primary-wire-t1'
checks['B2_unchanged_split_net_retains_fresh_wire']=True
bad=deepcopy(antenna);bad['nets']['t0']['wire']='fresh-primary-wire-t0'
r=audit(before,bad,targets,'pre-drt',seeds,round_before,diodes)
assert any(e[0]=='stale_split_wire' and e[1]=='t0' for e in r['errors'])
checks['B2_current_round_stale_wire_rejected']=True
bad=deepcopy(repaired);bad['nets']['t0']['wire']='baseline-wire'
assert any(e[0]=='stale_split_wire' for e in audit(before,bad,targets,'pre-drt',repaired,locked)['errors'])
checks['B2_primary_stale_wire_still_rejected']=True
assert any(e[0]=='missing_round_before' for e in audit(before,antenna,targets,'pre-drt',seeds,antenna_diodes=diodes)['errors'])
checks['B2_missing_round_reference_rejected']=True
for mode in ('placement','pre-drt','post-drt','antenna','restored'):
    current=deepcopy(antenna)
    if mode=='restored':
        for n in before['instances']:
            current['instances'][n]['status']=before['instances'][n]['status']
            current['instances'][n]['dont_touch']=before['instances'][n]['dont_touch']
        current['nets']['protected-clock']['dont_touch']=False
    # Even a deliberately distant diode has no displacement check. Its real
    # legality belongs to check_placement, exercised separately below.
    current['instances']['ANTENNA_TEST']['location']=[999999,-999999]
    r=audit(before,current,targets,mode,seeds,round_before,diodes)
    assert r['passed'],r['errors']
    assert 'ANTENNA_TEST' not in r['new_signal_displacements']
    assert r['new_antenna_diode_positions']['ANTENNA_TEST']['location_dbu']==[999999,-999999]
    assert r['diode_delta_status']=='delta diode: không kiểm, đã miễn theo quyết định'
checks['B3_exemption_only_registered_antenna_diode_no_seed_or_delta']=True
unknown=audit(before,antenna,targets,'antenna',seeds)
assert ['unregistered_new_diode','ANTENNA_TEST'] in unknown['errors']
checks['B3_diode_outside_antenna_birth_not_exempt']=True
for mode in ('placement','pre-drt','post-drt','antenna','restored'):
    r=audit(before,antenna,targets,mode,None,round_before,diodes)
    assert ['missing_prelegalize_seed','b0'] in r['errors']
checks['B3_point5_buffer_missing_seed_rejected_every_gate']=True
for delta in (225000,225001,-225000,-225001):
    for axis in (0,1):
        moved=deepcopy(antenna);moved['instances']['b0']['location'][axis]=delta
        r=audit(before,moved,targets,'antenna',seeds,antenna_diodes=diodes)
        exceeded=['new_displacement_exceeded','b0'] in r['errors']
        assert exceeded==(abs(delta)>225000)
checks['B3_point5_buffer_225_boundary_both_axes_signs']=True
badseeds=deepcopy(seeds);badseeds.pop('dbu_per_micron')
assert any(e[0]=='missing_or_mismatched_seed_units' for e in audit(before,antenna,targets,'antenna',badseeds,antenna_diodes=diodes)['errors'])
checks['B3_missing_units_rejected']=True
bad=deepcopy(antenna);bad['instances']['b1']['location'][0]+=1
assert any(e[0]=='previous_new_fixed_cell_changed' for e in audit(before,bad,targets,'antenna',seeds,round_before,diodes)['errors'])
checks['B3_previous_new_fixed_cell_cannot_drift']=True
bad=deepcopy(antenna);bad['instances']['l1']['orient']='INVALID'
assert any(e[0]=='old_instance_orient' for e in audit(before,bad,targets,'antenna',seeds,round_before,diodes)['errors'])
checks['B2_d42_old_cell_invariant_retained']=True
bad=deepcopy(antenna);bad['nets']['protected-clock']['wire']='changed-protected-wire'
r=audit(before,bad,targets,'antenna',seeds,round_before,diodes)
assert r['clock_changed']==1 and any(e[0]=='protected_net_changed' for e in r['errors'])
checks['B2_d42_protected_wire_invariant_retained']=True
limited=deepcopy(antenna)
limited['instances']['ANTENNA_TEST']['pins']['DIODE']['layers']=['met5']
assert audit(before,limited,targets,'pre-drt',seeds,round_before,diodes)['passed']
checks['N2_known_bbox_layer_diode_limitation_reproduced_NOT_pin_access_proof']=True

# Point 1: every old-cell attribute and temporary/final status are protected.
for mode in ('pre-drt','antenna','restored'):
    good=deepcopy(antenna)
    if mode=='restored':
        for n,old in before['instances'].items():
            good['instances'][n]['status']=old['status']
            good['instances'][n]['dont_touch']=old['dont_touch']
        good['nets']['protected-clock']['dont_touch']=False
    assert audit(before,good,targets,mode,seeds,round_before,diodes)['passed']
    for name in ('d0','d2','l2','old-diode'):
        for key,value in (('master','changed'),('location',[1,0]),('orient','MX'),('status','UNPLACED')):
            bad=deepcopy(good);bad['instances'][name][key]=value
            result=audit(before,bad,targets,mode,seeds,round_before,diodes)
            assert any(e[:2]==['old_instance_'+key,name] for e in result['errors']),(mode,name,key,result['errors'])
checks['B3_point1_old_master_location_orient_status_all_gates']=True

# Point 3: count actual masters, reject overflow even with stale count metadata.
full=deepcopy(antenna);records=deepcopy(diodes)
for k in range(2585):
    name=f'extra-diode-{k}'
    full['instances'][name]=deepcopy(antenna['instances']['ANTENNA_TEST'])
    full['nets']['t0']['terms'].append([name,'DIODE'])
    records[name]={'round':1,'master':full['instances'][name]['master']}
full['nets']['t0']['terms'].sort()
assert audit(before,full,targets,'antenna',seeds,antenna_diodes=records)['passed']
assert sum('__diode_' in i['master'] for i in full['instances'].values())==2587
full['instances']['overflow-diode']=deepcopy(full['instances']['ANTENNA_TEST'])
assert ['diode_total_exceeded',2588] in audit(before,full,targets,'antenna',seeds,antenna_diodes=records)['errors']
for name in ('old-diode','ANTENNA_TEST'):
    for action in ('remove','resize'):
        bad=deepcopy(antenna)
        if action=='remove':
            del bad['instances'][name]
            for n in bad['nets'].values():n['terms']=[p for p in n['terms'] if p[0]!=name]
        else:bad['instances'][name]['master']='sky130_fd_sc_hd__diode_4'
        errors=audit(before,bad,targets,'antenna',seeds,antenna_diodes=diodes)['errors']
        expected=(('removed_instance' if action=='remove' else 'old_instance_master')
                  if name=='old-diode' else ('removed_antenna_diode' if action=='remove' else 'resized_antenna_diode'))
        assert [expected,name] in errors
checks['B3_point3_2587_pass_2588_fail_no_old_or_prior_diode_remove_resize']=True

# Point 4: output carries final positions of every new diode in each round.
end1=audit(before,antenna,targets,'antenna',seeds,antenna_diodes=diodes)
prior=deepcopy(antenna);prior['instances']['ANTENNA_TEST']['status']='FIRM'
second=deepcopy(prior)
second['instances']['ANTENNA_TWO']=inst('sky130_fd_sc_hd__diode_2',{'DIODE':pin('INPUT','t1')})
second['instances']['ANTENNA_TWO']['location']=[12345,67890]
second['nets']['t1']['terms'].append(['ANTENNA_TWO','DIODE']);second['nets']['t1']['terms'].sort()
second['nets']['t1']['wire']=None
birth2=audit(before,second,targets,'pre-drt',seeds,prior,diodes,2)
assert birth2['passed'],birth2['errors']
end2=audit(before,second,targets,'antenna',seeds,antenna_diodes=birth2['antenna_diodes'])
assert end1['new_antenna_diode_positions']=={'ANTENNA_TEST':{
    'round':1,'master':'sky130_fd_sc_hd__diode_2','location_dbu':[0,0],'orient':'R0','status':'PLACED'}}
assert set(end2['new_antenna_diode_positions'])=={'ANTENNA_TEST','ANTENNA_TWO'}
assert end2['new_antenna_diode_positions']['ANTENNA_TWO']['location_dbu']==[12345,67890]
assert end2['new_antenna_diode_positions']['ANTENNA_TWO']['round']==2
bad=deepcopy(second);bad['instances']['ANTENNA_TEST']['location'][0]=1
assert ['previous_new_fixed_cell_changed','ANTENNA_TEST','location'] in audit(
    before,bad,targets,'pre-drt',seeds,prior,birth2['antenna_diodes'])['errors']
checks['B3_point4_each_round_final_positions_no_seed_or_delta']=True

# Point 2: execute production Tcl control flow with EDA/file/process commands
# stubbed in a host Tcl interpreter. No OpenROAD or other EDA binary is loaded.
lib=ctypes.CDLL('libtcl8.6.so')
lib.Tcl_CreateInterp.restype=ctypes.c_void_p
lib.Tcl_Eval.argtypes=[ctypes.c_void_p,ctypes.c_char_p];lib.Tcl_Eval.restype=ctypes.c_int
lib.Tcl_GetStringResult.argtypes=[ctypes.c_void_p];lib.Tcl_GetStringResult.restype=ctypes.c_char_p
lib.Tcl_DeleteInterp.argtypes=[ctypes.c_void_p]
def tcl_eval(script):
    interp=lib.Tcl_CreateInterp()
    try:
        code=lib.Tcl_Eval(interp,script.encode())
        result=lib.Tcl_GetStringResult(interp).decode()
        assert code==0,result
        return result
    finally:lib.Tcl_DeleteInterp(interp)
tcl=(SOURCE/'repair_electrical_t044_h1.tcl').read_text()
body=tcl.split('set result [catch {\n',1)[1].split('} reason options]',1)[0]
require=tcl.split('proc h1_require_antenna_seeds {} {',1)[1].split('\n}',1)[0]
stubs="""
set ::env(STEP_DIR) /mock
set ::env(DIODE_CELL) fake-diode
set ::env(SCRIPTS_DIR) /mock
set h1_source /mock
set diode fake-diode
set h1_status [dict create]
set driver_set [dict create]
set h1_target [dict create]
set placement_calls 0
set events {}
proc block {method args} {return {}}
namespace eval ord {proc get_db_block {} {return block}}
proc puts {args} {lappend ::events [lindex $args end]}
proc file {args} {return 1}
proc h1_audit {args} {lappend ::events [lindex $args 0]}
proc h1_restore {} {lappend ::events restore}
proc h1_check_antenna {label} {
    if {$label eq {baseline} || $label eq {after-2}} {return 0}
    return 1
}
proc h1_route {label} {lappend ::events route-$label}
proc check_placement {args} {
    incr ::placement_calls
    if {$::placement_calls == $::fail_at} {error ILLEGAL_PLACEMENT}
    lappend ::events legal-$::placement_calls
}
foreach cmd {source read_current_odb write_db close repair_antennas global_route estimate_parasitics report_parasitic_annotation exec repair_design detailed_placement set_global_connections write_views} {
    proc $cmd {args} {}
}
"""
for fail_at in range(7):
    script=stubs+'\nset fail_at '+str(fail_at)+'\nproc h1_require_antenna_seeds {} {'+require+'}\n'
    script+='set code [catch {'+body+'} why]\nlist $code $placement_calls [expr {[lsearch -exact $events H1_TECHNICAL_SEQUENCE_COMPLETE]>=0}]'
    code,calls,complete=map(int,tcl_eval(script).split())
    assert (code,calls,complete)==((0,6,1) if fail_at==0 else (1,fail_at,0)),(fail_at,code,calls,complete)
final=(SOURCE/'audit_final_t044_h1.tcl').read_text()
final_stubs='\n'.join('proc '+cmd+' {args} {}' for cmd in ('source','read_current_odb','write_db','close'))
final_stubs+='\nproc glob {args} {return /mock/unique}\nproc open {args} {return fake-log}\n'
for fail_at in (0,1):
    result=tcl_eval(stubs+final_stubs+'\nset fail_at '+str(fail_at)+'\nset code [catch {'+final+'} why]\nlist $code $placement_calls')
    assert result==('0 1' if fail_at==0 else '1 1'),result
checks['B3_point2_actual_Tcl_every_round_and_final_placement_failure_is_terminal']=True

# Exercise the real CLI adapter, ledger persistence and serialized positions.
# Only the ODB reader and the container-specific target-list path are adapted.
with tempfile.TemporaryDirectory(prefix='t044-h1-b3-') as temporary:
    root=Path(temporary)
    target_path=root/'targets.json'
    target_path.write_text(json.dumps({'probe1_data_nets':sorted(targets)}))
    for name,data in (('before',before),('seeds',seeds),('round',round_before)):
        with audit_module.gzip.open(root/(name+'.json.gz'),'wt') as stream:json.dump(data,stream)
    ledger=root/'antenna-diodes.json'
    def cli_path(value):
        if str(value)=='/work/reports/m6-l2/soc-T043/baseline/target-nets.json':return target_path
        return Path(value)
    def cli(data,label,extra):
        argv=['audit','mock.odb',str(root/label),'--before',str(root/'before.json.gz'),
              '--antenna-diodes',str(ledger),*extra]
        with patch.object(audit_module,'snapshot',return_value=data),patch.object(audit_module,'Path',cli_path),patch.object(sys,'argv',argv),patch('builtins.print'):
            audit_module.main()
        return json.loads((root/(label+'.json')).read_text())
    cli(locked,'locked',['--initialize-antenna-diodes'])
    assert json.loads(ledger.read_text())=={}
    common=['--seeds',str(root/'seeds.json.gz')]
    birth=cli(antenna,'antenna-pre-drt-1',['--mode','pre-drt','--round-before',str(root/'round.json.gz'),
              '--record-antenna-round','1',*common])
    assert json.loads(ledger.read_text())==diodes==birth['antenna_diodes']
    output=cli(antenna,'antenna-1',['--mode','antenna',*common])
    assert output['passed'] and output['new_antenna_diode_positions']==end1['new_antenna_diode_positions']
    assert output['dbu_per_micron']==1000
    # A failed gate must not register a birth in the persistent ledger.
    ledger.write_text('{}')
    stale=deepcopy(antenna);stale['nets']['t0']['wire']='stale'
    try:cli(stale,'failed',['--mode','pre-drt','--round-before',str(root/'round.json.gz'),
                           '--record-antenna-round','1',*common])
    except SystemExit as exc:assert exc.code==3
    else:raise AssertionError('Failed antenna gate accepted')
    assert json.loads(ledger.read_text())=={}
    ledger.unlink()
    try:cli(antenna,'missing-ledger',['--mode','antenna',*common])
    except FileNotFoundError:pass
    else:raise AssertionError('Missing antenna ledger accepted')
checks['B3_real_CLI_records_birth_and_positions_persists_only_PASS_fails_missing_ledger']=True

# Execute the actual prepare_env body with a fake superclass and fake Path;
# importing the OpenLane flow is deliberately unnecessary.
tree=ast.parse((SOURCE/'flow_t044_h1.py').read_text())
method=next(m for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='T044H1Repair'
            for m in c.body if isinstance(m,ast.FunctionDef) and m.name=='prepare_env')
cls=ast.ClassDef(name='T044H1Repair',bases=[ast.Name(id='Parent',ctx=ast.Load())],keywords=[],body=[method],decorator_list=[])
module=ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[]))
text=(SOURCE.parents[1]/'soc-T043/baseline/metrics.json').read_text()
class FakePath:
    def __init__(self,*args):pass
    def read_text(self):return text
class Parent:
    def prepare_env(self,env,state):return 'SUPER_CALLED'
ns={'Parent':Parent,'Decimal':Decimal,'Path':FakePath,'json':json}
exec(compile(module,'<actual prepare_env>','exec'),ns)
flow=ns['T044H1Repair']()
flow.config={'T044_H1_MAX_DISPLACEMENT_UM':225,'T044_H1_SLEW_MARGIN':40,
             'T044_H1_CAP_MARGIN':40,'T044_H1_MAX_WIRE_LENGTH':0}
prefixes=('design__max_slew_violation__count','design__max_cap_violation__count',
          'timing__setup__ws','timing__hold__ws','timing__setup_vio__count','timing__hold_vio__count')
for parser in (json.loads,lambda s:json.loads(s,parse_float=Decimal)):
    metrics=parser(text)
    assert flow.prepare_env({},types.SimpleNamespace(metrics=metrics))=='SUPER_CALLED'
    keys=[k for k in metrics if '__corner:' in k and k.split('__corner:')[0] in prefixes]
    assert len(keys)==54
    for key in keys:
        changed=dict(metrics);changed[key]=Decimal(str(metrics[key]))+Decimal('0.000000000000000000000001')
        try:flow.prepare_env({},types.SimpleNamespace(metrics=changed))
        except ValueError:pass
        else:raise AssertionError(('Metric change accepted',key))
    for value in (None,True,'0',float('nan'),float('inf')):
        bad=dict(metrics);bad[keys[0]]=value
        try:flow.prepare_env({},types.SimpleNamespace(metrics=bad))
        except ValueError:pass
        else:raise AssertionError(('Invalid metric accepted',value))
    bad=dict(metrics);del bad[keys[0]]
    try:flow.prepare_env({},types.SimpleNamespace(metrics=bad))
    except ValueError:pass
    else:raise AssertionError('Missing metric accepted')
checks['N1_actual_prepare_env_float_decimal_and_108_exact_change_rejections']=True


class RamPath:
    files={}
    def __init__(self,name):self.name=name
    def __truediv__(self,name):return RamPath(self.name+'/'+name)
    def write_text(self,text):self.files[self.name]=text
    def open(self,*args):return io.StringIO()


def lifecycle(case):
    """All subprocesses and output files are fakes; no OS process is started."""
    RamPath.files={}
    handlers={}
    calls=[]
    state={'running':case!='normal','exists':True,'retry':case=='inspect_error',
           'race':case=='creation_race','pending_start':case=='pending_start',
           'wrong_owner':case=='wrong_owner_once','stop_fail':case=='stop_error'}
    class Child:
        def poll(self):return None if state['running'] else 0
        def wait(self,**kwargs):
            assert not state['running']
            return 0
        def terminate(self):raise AssertionError('Live container client must not be terminated')
    child=Child()
    def fake_signal(signum,handler):
        previous=handlers.get(signum)
        handlers[signum]=handler
        return previous
    def fake_popen(*args,**kwargs):
        if case=='launch_error':
            state['running']=False;state['exists']=False
            raise OSError('synthetic launch failure')
        return child
    def fake_memory():
        if case=='sigterm':handlers[signal.SIGTERM](signal.SIGTERM,None)
        elif case=='sigint':handlers[signal.SIGINT](signal.SIGINT,None)
        elif case!='memory':raise RuntimeError('synthetic monitor error')
        return {'utc':'synthetic','stop':case=='memory'}
    def fake_run(cmd,**kwargs):
        calls.append(cmd)
        if cmd[0]=='free':return types.SimpleNamespace(returncode=0)
        assert cmd[0]=='docker'
        if cmd[1]=='inspect':
            if state['retry']:
                state['retry']=False
                return types.SimpleNamespace(returncode=1,stdout='',stderr='daemon temporarily unavailable')
            if state['race']:
                state['race']=False
                state['absent_once']=True
                return types.SimpleNamespace(returncode=1,stdout='',stderr='not yet created')
            if not state['exists']:return types.SimpleNamespace(returncode=1,stdout='',stderr='not created')
            if state['wrong_owner']:
                state['wrong_owner']=False
                data=[{'Id':'FOREIGN_ID','Config':{'Labels':{'t044.h1.owner':'foreign'}},
                       'State':{'Running':True,'Restarting':False,'Status':'running'}}]
                return types.SimpleNamespace(returncode=0,stdout=json.dumps(data),stderr='')
            if state['pending_start']:
                state['pending_start']=False
                data=[{'Id':'OWNED_ID','Config':{'Labels':{'t044.h1.owner':'owner'}},
                       'State':{'Running':False,'Restarting':False,'Status':'created'}}]
                return types.SimpleNamespace(returncode=0,stdout=json.dumps(data),stderr='')
            data=[{'Id':'OWNED_ID','Config':{'Labels':{'t044.h1.owner':'owner'}},
                   'State':{'Running':state['running'],'Restarting':False,'Status':'running' if state['running'] else 'exited'}}]
            return types.SimpleNamespace(returncode=0,stdout=json.dumps(data),stderr='')
        if cmd[1]=='ps':
            if state.pop('absent_once',False) or not state['exists']:
                return types.SimpleNamespace(returncode=0,stdout='',stderr='')
            return types.SimpleNamespace(returncode=1,stdout='',stderr='daemon temporarily unavailable')
        if cmd[1]=='stop':
            assert cmd[-1]=='OWNED_ID'
            if case=='sigterm':handlers[signal.SIGINT](signal.SIGINT,None)
            if state['stop_fail']:
                state['stop_fail']=False
                raise supervisor.subprocess.TimeoutExpired(cmd,25)
            state['running']=False
            return types.SimpleNamespace(returncode=0)
        if cmd[1]=='rm':
            assert cmd[-1]=='OWNED_ID' and not state['running']
            state['exists']=False
            return types.SimpleNamespace(returncode=0)
        raise AssertionError(cmd)
    with patch.object(supervisor.signal,'signal',fake_signal),patch.object(supervisor.subprocess,'Popen',fake_popen),patch.object(supervisor.subprocess,'run',fake_run),patch.object(supervisor,'memory',fake_memory),patch.object(supervisor.time,'sleep',lambda _:None):
        result=supervisor.supervise_container(['FAKE_RUN'],'own-name','owner',RamPath('out'))
    assert not state['exists'] and not state['running'] and result['container_shutdown_confirmed']
    assert 'out/exit.txt' in RamPath.files and 'out/finished.txt' in RamPath.files
    assert 'out/container-inspect.json' in RamPath.files and 'out/supervisor-result.json' in RamPath.files
    if case=='normal':assert result['supervisor_exit']==0
    else:assert result['supervisor_exit']!=0
    if case in ('sigterm','sigint'):
        assert result['supervisor_exit']==128+getattr(signal,'SIGTERM' if case=='sigterm' else 'SIGINT')
    if case in ('inspect_error','stop_error','wrong_owner_once'):assert result['cleanup_errors']
    if case=='launch_error':assert result['original_exit'] is None
    return calls


for case in ('normal','monitor_error','sigterm','sigint','memory','inspect_error','creation_race','pending_start','wrong_owner_once','stop_error','launch_error'):
    lifecycle(case)
    checks['B4_mock_lifecycle_'+case]=True

# The allocation gate is executed before even docker ps, with no fake PASS C7.
allocation=json.loads((SOURCE.parent/'allocation.json').read_text())
assert allocation['isolated_entry_accepted'] and allocation['probe1_authorized']
assert allocation['execution_blockers'] and not allocation['antenna_prelegalize_seed_capture_implemented']
assert allocation['antenna_diode_delta_exemption']['implemented']
assert not any(x.startswith('B3:') for x in allocation['execution_blockers'])
assert allocation['c7_review']['result']!='PASS_NO_BLOCKERS'
RamPath.files={'base/allocation.json':json.dumps(allocation)}
def ram_read_text(self):return self.files[self.name]
with patch.object(RamPath,'read_text',ram_read_text,create=True),patch.object(supervisor,'BASE',RamPath('base')),patch.object(sys,'argv',['supervise']),patch.object(supervisor.subprocess,'run',side_effect=AssertionError('Forbidden process call')),patch.object(supervisor.subprocess,'check_output',side_effect=AssertionError('Forbidden process call')):
    try:supervisor.main()
    except AssertionError as exc:assert 'C7' in str(exc)
    else:raise AssertionError('Blocked allocation started a run')
checks['B1_B3_resolved_but_independent_C7_still_blocks_run']=True
tcl=(SOURCE/'repair_electrical_t044_h1.tcl').read_text()
assert tcl.count('repair_design -max_wire_length 0 -slew_margin 40 -cap_margin 40 -verbose')==1
assert tcl.count('detailed_placement -max_displacement 225')==1
assert tcl.index('h1_require_antenna_seeds\n        repair_antennas')>0
assert 'write_guides' not in tcl and 'read_guides' not in tcl
assert 'delta diode: không kiểm, đã miễn theo quyết định' in (SOURCE/'collect_t044_h1.py').read_text()
checks['B3_antenna_seed_guard_and_parameters_unchanged']=True

# Execute the production refresh function, without importing preparation's
# top-level baseline work. Only the synthetic ODB hash and Git reads are faked;
# review/immutable bytes use real SHA256 and manifests are real temporary files.
prepare_tree=ast.parse((SOURCE/'prepare_t044_h1.py').read_text())
refresh_defs=ast.Module(body=[n for n in prepare_tree.body if isinstance(n,ast.FunctionDef)
                            and n.name in ('has_hashed_prefix','refresh_manifest_only')],type_ignores=[])
refresh_code=compile(ast.fix_missing_locations(refresh_defs),str(SOURCE/'prepare_t044_h1.py'),'exec')
review_name='AI/T044-H1-RASOAT-CHAY.md'
review_old='Kết quả cũ: FAIL C7.\nGiữ nguyên các quyết định.\n'.encode()
review_append='\nRà lại: vẫn chưa chạy Probe 1.\n'.encode()
parent_sha='0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4'
decision_bytes=(SOURCE.parents[4]/'AI/T044-H1-RASOAT-DE.md').read_bytes()


def refresh_case(review_new,change_other=None,accepted=True):
    with tempfile.TemporaryDirectory(prefix='t044-h1-refresh-') as tmp:
        root=Path(tmp);base=root/'SoC/reports/m6-l2/soc-T044-H1'
        base_name=str(base.relative_to(root))
        parent_name='SoC/fixture/42-soc-repairantennaspostdrt/soc_top.odb'
        absolute_input=str(root/'external/immutable.lib')
        inputs={review_name:review_old,'AI/T044-H1-RASOAT-DE.md':decision_bytes,
                'AI/T044-H1-DE-merged.md':b'immutable proposal',
                'AI/T044-H1-BAOCAO.md':b'report','AI/NOTES.md':b'notes',
                parent_name:b'synthetic physical parent',absolute_input:b'immutable library',
                base_name+'/prediction.md':b'immutable prediction',
                base_name+'/source/prepare_t044_h1.py':b'mutable corrective source',
                base_name+'/allocation.json':json.dumps(allocation).encode(),
                base_name+'/preparation-commit.json':b'{}',
                base_name+'/preflight/regression-b3-decision.json':b'{}'}
        def path_for(name):return Path(name) if name.startswith('/') else root/name
        for name,data in inputs.items():
            p=path_for(name);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        old={'branch':'claude/keen-ptolemy-87e1d3','parent_sha256':parent_sha,
             'files':{name:(parent_sha if name==parent_name else hashlib.sha256(data).hexdigest())
                      for name,data in inputs.items()}}
        manifest=base/'manifest.json';manifest.write_text(json.dumps(old))
        original_manifest=manifest.read_bytes()
        (root/review_name).write_bytes(review_new)
        if change_other:
            name={'proposal':'AI/T044-H1-DE-merged.md','prediction':base_name+'/prediction.md',
                  'absolute':absolute_input,'parent':parent_name}[change_other]
            path_for(name).write_bytes(inputs[name]+b' changed')
        calls=[]
        def fake_git(command,**kwargs):
            assert kwargs=={'cwd':root,'text':True},kwargs
            calls.append(command)
            if command==['git','rev-parse','HEAD']:return 'fixture-head\n'
            assert command==['git','branch','--show-current'],command
            return 'claude/keen-ptolemy-87e1d3\n'
        def fixture_sha256(data=b''):
            if data==inputs[parent_name]:
                return types.SimpleNamespace(hexdigest=lambda:parent_sha)
            return hashlib.sha256(data)
        ns={'ROOT':root,'BASE':base,'Path':Path,'json':json,'datetime':datetime,'timezone':timezone,
            'hashlib':types.SimpleNamespace(sha256=fixture_sha256),
            'subprocess':types.SimpleNamespace(check_output=fake_git)}
        exec(refresh_code,ns)
        with patch('builtins.print'):
            try:ns['refresh_manifest_only']()
            except AssertionError as exc:
                assert not accepted,exc
                assert exc.args[0]==('Unapproved input change',name if change_other else review_name),exc
                assert manifest.read_bytes()==original_manifest and not calls
            else:
                assert accepted,'Invalid refresh accepted'
                new=json.loads(manifest.read_text())
                assert new['files'][review_name]==hashlib.sha256(review_new).hexdigest()
                assert set(new['files'])==set(old['files'])
                assert all(new['files'][n]==h for n,h in old['files'].items() if n!=review_name)
                assert new['execution_state']==allocation['state']
                assert json.loads((base/'allocation.json').read_text())==allocation
                # A second append must use the just-refreshed review as prefix.
                next_review=review_new+b'\nAnother appended review.\n'
                (root/review_name).write_bytes(next_review)
                ns['refresh_manifest_only']()
                assert json.loads(manifest.read_text())['files'][review_name]==hashlib.sha256(next_review).hexdigest()


refresh_case(review_old)
checks['B1_R_refresh_unchanged_review_and_next_append_pass']=True
refresh_case(review_old+review_append)
checks['B1_R_refresh_append_pass_rehash_keep_review_and_C7_block']=True
edited=review_old.replace(b'FAIL',b'PASS')
for data in (edited,edited+review_append,review_append+review_old):
    refresh_case(data,accepted=False)
checks['B1_R_refresh_middle_edit_or_prepend_even_with_append_rejected']=True
for data in (b'',review_old[:-1],review_old[:len(review_old)//2]):
    refresh_case(data,accepted=False)
checks['B1_R_refresh_truncated_review_rejected']=True
for kind in ('proposal','prediction','absolute','parent'):
    refresh_case(review_old+review_append,change_other=kind,accepted=False)
checks['B1_R_refresh_other_immutable_input_change_rejected']=True
print(json.dumps({'method':'Host synthetic fixtures and Tcl control flow; actual audit CLI/prepare_env/supervisor; ODB/EDA/process adapters mocked',
                  'checks':checks,'passed':len(checks)},indent=2))
