"""Host-only regressions: synthetic RAM data and mocked processes, never EDA/Docker."""
import ast
from copy import deepcopy
from decimal import Decimal
import importlib.util
import io
import json
from pathlib import Path
import signal
import sys
import types
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parent
sys.modules.setdefault('odb',types.ModuleType('odb'))
from audit_t044_h1 import audit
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
    before['nets']['protected-clock']=net([])
    before['nets']['protected-clock']['type']='CLOCK'
    locked=deepcopy(before)
    for name,i in locked['instances'].items():
        i['status']='FIRM';i['dont_touch']=name.startswith('d')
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
# Synthetic pre-legalize diode seed ONLY for exercising the audit. The real
# public antenna API cannot supply it; no production seed is fabricated.
seeds['instances']['ANTENNA_TEST']=deepcopy(antenna['instances']['ANTENNA_TEST'])
r=audit(before,antenna,targets,'pre-drt',seeds,round_before)
assert r['passed'],r['errors']
assert antenna['nets']['t1']['wire']=='fresh-primary-wire-t1'
checks['B2_unchanged_split_net_retains_fresh_wire']=True
bad=deepcopy(antenna);bad['nets']['t0']['wire']='fresh-primary-wire-t0'
r=audit(before,bad,targets,'pre-drt',seeds,round_before)
assert any(e[0]=='stale_split_wire' and e[1]=='t0' for e in r['errors'])
checks['B2_current_round_stale_wire_rejected']=True
bad=deepcopy(repaired);bad['nets']['t0']['wire']='baseline-wire'
assert any(e[0]=='stale_split_wire' for e in audit(before,bad,targets,'pre-drt',repaired,locked)['errors'])
checks['B2_primary_stale_wire_still_rejected']=True
assert any(e[0]=='missing_round_before' for e in audit(before,antenna,targets,'pre-drt',seeds)['errors'])
checks['B2_missing_round_reference_rejected']=True
for mode in ('placement','pre-drt','post-drt','antenna','restored'):
    r=audit(before,antenna,targets,mode,repaired,round_before)
    assert ['missing_prelegalize_seed','ANTENNA_TEST'] in r['errors']
checks['B3_diode_missing_seed_rejected_at_every_legalized_gate']=True
assert any(e[0]=='missing_prelegalize_seed' and e[1]=='b0'
           for e in audit(before,primary,targets,'post-drt')['errors'])
checks['B3_buffer_missing_seed_rejected']=True
for name in ('b0','ANTENNA_TEST'):
    for delta in (225000,225001,-225000,-225001):
        for axis in (0,1):
            moved=deepcopy(antenna);moved['instances'][name]['location'][axis]=delta
            r=audit(before,moved,targets,'antenna',seeds)
            exceeded=any(e[0]=='new_displacement_exceeded' and e[1]==name for e in r['errors'])
            assert exceeded==(abs(delta)>225000)
checks['B3_buffer_and_diode_225_boundary_both_axes_signs']=True
badseeds=deepcopy(seeds);badseeds.pop('dbu_per_micron')
assert any(e[0]=='missing_or_mismatched_seed_units' for e in audit(before,antenna,targets,'antenna',badseeds)['errors'])
checks['B3_missing_units_rejected']=True
bad=deepcopy(antenna);bad['instances']['b1']['location'][0]+=1
assert any(e[0]=='previous_new_fixed_cell_changed' for e in audit(before,bad,targets,'antenna',seeds,round_before)['errors'])
checks['B3_previous_new_fixed_cell_cannot_drift']=True
bad=deepcopy(antenna);bad['instances']['l1']['orient']='INVALID'
assert any(e[0]=='old_instance_orient' for e in audit(before,bad,targets,'antenna',seeds,round_before)['errors'])
checks['B2_d42_old_cell_invariant_retained']=True
bad=deepcopy(antenna);bad['nets']['protected-clock']['wire']='changed-protected-wire'
r=audit(before,bad,targets,'antenna',seeds,round_before)
assert r['clock_changed']==1 and any(e[0]=='protected_net_changed' for e in r['errors'])
checks['B2_d42_protected_wire_invariant_retained']=True
limited=deepcopy(antenna)
limited['instances']['ANTENNA_TEST']['pins']['DIODE']['layers']=['met5']
assert audit(before,limited,targets,'pre-drt',seeds,round_before)['passed']
checks['N2_known_bbox_layer_diode_limitation_reproduced_NOT_pin_access_proof']=True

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
assert allocation['c7_review']['result']!='PASS_NO_BLOCKERS'
RamPath.files={'base/allocation.json':json.dumps(allocation)}
def ram_read_text(self):return self.files[self.name]
with patch.object(RamPath,'read_text',ram_read_text,create=True),patch.object(supervisor,'BASE',RamPath('base')),patch.object(sys,'argv',['supervise']),patch.object(supervisor.subprocess,'run',side_effect=AssertionError('Forbidden process call')),patch.object(supervisor.subprocess,'check_output',side_effect=AssertionError('Forbidden process call')):
    try:supervisor.main()
    except AssertionError as exc:assert 'B3' in str(exc) and 'C7' in str(exc)
    else:raise AssertionError('Blocked allocation started a run')
checks['B1_entry_accepted_but_B3_C7_still_block_run']=True
tcl=(SOURCE/'repair_electrical_t044_h1.tcl').read_text()
assert tcl.count('repair_design -max_wire_length 0 -slew_margin 40 -cap_margin 40 -verbose')==1
assert tcl.count('detailed_placement -max_displacement 225')==1
assert tcl.index('h1_require_antenna_seeds\n        repair_antennas')>0
assert 'write_guides' not in tcl and 'read_guides' not in tcl
checks['B3_no_unobserved_antenna_legalize_and_parameters_unchanged']=True
print(json.dumps({'method':'Synthetic RAM fixtures, actual audit/prepare_env/supervisor bodies; all processes and output files mocked',
                  'checks':checks,'passed':len(checks)},indent=2))
