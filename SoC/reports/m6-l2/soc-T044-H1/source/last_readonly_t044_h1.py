"""Complete all H1 branch/layer measurements and separate macro hold queries."""
import json
import os
from pathlib import Path
import re
import subprocess
import branches_t044_h1
BASE=Path('/work/reports/m6-l2/soc-T044-H1')
records=[]
for reference in json.loads((BASE/'preflight/hold-paths.json').read_text()):
 corner=reference['corner']
 stage=Path('/work/openlane/soc/runs/soc-T043-probe2/02-soc-t043baselinesta')/corner
 env=os.environ.copy()
 env.update(T042_QUERY_ENV=str(next(stage.glob('_env*.tcl'))),T042_QUERY_CORNER=corner,
            T042_QUERY_LIBS=' '.join(reference['libs']),T042_QUERY_SDC=reference['source_sdc'],
            T042_QUERY_SPEF=reference['source_spef'],T042_QUERY_SCRIPTS=str(Path(reference['source_sdc']).parent))
 p=BASE/'preflight'/('macro-hold-'+corner+'.rpt')
 with p.open('w') as f:r=subprocess.run(['sta','-no_splash','-exit',str(BASE/'source/query_macro_t044_h1.tcl')],env=env,stdout=f,stderr=subprocess.STDOUT)
 text=p.read_text()
 assert r.returncode==0 and 'H1_MACRO_QUERY_COMPLETE' in text and not re.search(r'^Error',text,re.M),(corner,text[-1000:])
 records.append({'corner':corner,'group_count':1,'macro_instances':16,
  'slack_ns':float(re.search(r'H1_MACRO_SLACK_NS (\S+)',text)[1]),
  'startpoint':re.search(r'H1_MACRO_START (\S+)',text)[1],'endpoint':re.search(r'H1_MACRO_END (\S+)',text)[1],
  'report':p.name})
 print('H1_MACRO_READONLY',corner,records[-1]['slack_ns'],flush=True)
(BASE/'preflight/macro-hold-paths.json').write_text(json.dumps(records,indent=2)+'\n')
