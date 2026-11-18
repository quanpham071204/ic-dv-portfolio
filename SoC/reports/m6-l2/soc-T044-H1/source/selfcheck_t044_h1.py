"""Test pure audit rejection on the real immutable manifest, without a design mutation."""
import importlib.util
import json
from pathlib import Path
import sys
import types
if importlib.util.find_spec('odb') is None:
    sys.modules['odb']=types.ModuleType('odb')
from audit_t044_h1 import audit, read, guide_geometry
BASE=Path(__file__).resolve().parents[1]
before=read(BASE/'runtime/d42-manifest.json.gz')
mapped={n.replace('\\',''):n for n in before['nets']}
targets={mapped[n] for n in json.loads((BASE.parents[0]/'soc-T043/baseline/target-nets.json').read_text())['probe1_data_nets']}
checks={}
result=audit(before,before,targets,'restored')
assert result['passed'],result['errors'][:10]
checks['unchanged_manifest_passes']=True
name=next(n for n,i in before['instances'].items() if i['status']=='PLACED')
after={**before,'instances':{**before['instances'],name:{**before['instances'][name],'orient':'INVALID_TEST_ORIENT'}}}
r=audit(before,after,targets,'restored')
assert not r['passed'] and any(e[0]=='old_instance_orient' for e in r['errors'])
checks['orientation_change_rejected']=True
name=next(n for n,i in before['instances'].items() if i['status']=='LOCKED')
after={**before,'instances':{**before['instances'],name:{**before['instances'][name],'status':'PLACED'}}}
r=audit(before,after,targets,'restored')
assert not r['passed'] and any(e[0]=='old_instance_status' for e in r['errors'])
checks['wrong_restore_of_fixed_cell_rejected']=True
name=next(n for n,v in before['nets'].items() if n not in targets and v['type']=='CLOCK' and v['guides'])
after={**before,'nets':{**before['nets'],name:{**before['nets'][name],'guides':[],'guide_via':[]}}}
r=audit(before,after,targets,'restored')
assert not r['passed'] and r['clock_changed']==1 and r['outside_target_changed']==1
checks['protected_clock_guide_removal_rejected']=True
full=[['met1','met1',0,0,20,10]]
partitioned=[['met1','met1',0,0,10,10],['met1','met1',10,0,20,10],['met1','met1',0,0,10,10]]
hole=[['met1','met1',0,0,9,10],['met1','met1',10,0,20,10]]
assert guide_geometry(full)==guide_geometry(partitioned)
assert guide_geometry(full)!=guide_geometry(hole)
checks['guide_union_ignores_duplicates_and_partition']=True
checks['guide_union_detects_hole']=True
(BASE/'preflight/audit-selfcheck.json').write_text(json.dumps({'checks':checks,
 'method':'In-memory Python manifest fixtures; no OpenROAD, init, repair, placement or routing invoked'},indent=2)+'\n')
print(json.dumps(checks))
