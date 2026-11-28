"""Read-only config validation, binary identity and fresh target hold queries."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys

BASE=Path('/work/reports/m6-l2/soc-T044-H1')
OUT=BASE/'preflight'
RAW=Path('/out')
SCRIPTS=Path('/nix/store/ss2cw3sxbrwwx9jl0rrppbw4kgcmgi2n-python3-3.11.9-env/lib/python3.11/site-packages/openlane/scripts')
elf=Path('/nix/store/zzypcxbrgw1qink1l7fwgwpbk7fvdwpg-openroad/bin/.openroad-wrapped')
assert hashlib.sha256(elf.read_bytes()).hexdigest()=='2ee1647f9c6a35f290c44230314b670f3fa138a88a6b0c48e705d4e60483a45c'
sys.path.insert(0,str(BASE/'source'))
from flow_t044_h1 import SoCT044H1
from openlane.config import Config
from openlane.state import State
flow=SoCT044H1(str(BASE/'source/config-T044-H1-1.json'),
                  pdk_root='/pdk',pdk='sky130A',scl='sky130_fd_sc_hd',design_dir='/out')
config=flow.config
(OUT/'resolved.json').write_text(config.dumps())
(OUT/'steps.txt').write_text('\n'.join(s.id for s in SoCT044H1.Steps)+'\n')
help_run=subprocess.run(['python3',str(BASE/'source/flow_t044_h1.py'),'--help'],capture_output=True,text=True)
(OUT/'cli-help.txt').write_text(help_run.stdout+help_run.stderr)
assert help_run.returncode==0
assert '--design-dir' in help_run.stdout or '--design-dir' in help_run.stderr
anchors=json.loads((OUT/'target-anchors.json').read_text())
with (RAW/'target-driver-pins.tcl').open('w') as f:
 f.write('set h1_driver_pins [dict create]\n')
 for a in anchors.values():
  name='/'.join(a['driver']).replace('\\','')
  assert '}' not in name and '{' not in name
  f.write('dict set h1_driver_pins {'+name+'} 1\n')
STA=Path('/work/openlane/soc/runs/soc-T043-probe2/02-soc-t043baselinesta')
records=[]
for corner in json.loads(Path('/work/reports/m6-l2/soc-T043/baseline/resolved.json').read_text())['STA_CORNERS']:
 stage=STA/corner
 log=(stage/'sta.log').read_text()
 libs=re.findall(r"Reading cell library .* at '([^']+)'",log)
 assert len(libs)==2
 env=os.environ.copy()
 env.update(T042_QUERY_ENV=str(next(stage.glob('_env*.tcl'))),T042_QUERY_CORNER=corner,
            T042_QUERY_LIBS=' '.join(libs),T042_QUERY_SDC=re.search(r"Reading design constraints file at '([^']+)'",log)[1],
            T042_QUERY_SPEF=re.search(r"Reading top-level design parasitics .* at '([^']+)'",log)[1],
            T042_QUERY_SCRIPTS=str(SCRIPTS))
 path=OUT/('hold-'+corner+'.rpt')
 with path.open('w') as f:
  r=subprocess.run(['sta','-no_splash','-exit',str(BASE/'source/query_hold_t044_h1.tcl')],env=env,stdout=f,stderr=subprocess.STDOUT)
 txt=path.read_text()
 assert r.returncode==0 and 'H1_HOLD_QUERY_COMPLETE' in txt and not re.search(r'^Error',txt,re.M),(corner,txt[-1500:])
 section=txt.split('H1_HOLD_TARGET_REPORT\n')[1].split('H1_HOLD_INPUT_REPORT')[0]
 clocks=re.findall(r'([-\d.]+) [\^v] (\S+/(?:CLK|clk0|clk1)) \(',section)
 arrival=re.search(r'([-\d.]+)\s+data arrival time',section)
 assert arrival and len(clocks)>=2
 crossed=re.findall(r'^\s*(\S+) \(net\)',section,re.M)
 target=set(anchors0.replace('\\','') for anchors0 in anchors)
 assert set(crossed)&target
 record={'corner':corner,'query_limit':1,'scope':'Worst reported path through any of 269 direct H1 drivers; not all logical paths',
   'target_nets_crossed':sorted(set(crossed)&target),
   'slack_ns':float(re.search(r'H1_HOLD_SLACK_NS (\S+)',txt)[1]),
   'startpoint':re.search(r'H1_HOLD_START (\S+)',txt)[1],'endpoint':re.search(r'H1_HOLD_END (\S+)',txt)[1],
   'launch_clock_ns':float(clocks[0][0]),'capture_clock_ns':float(clocks[-1][0]),
   'min_data_delay_ns':float(arrival[1])-float(clocks[0][0]),
   'source_spef':env['T042_QUERY_SPEF'],'source_sdc':env['T042_QUERY_SDC'],'libs':libs,
   'report_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
 records.append(record)
 print('H1_READ_ONLY_HOLD',corner,record['slack_ns'],flush=True)
(OUT/'hold-paths.json').write_text(json.dumps(records,indent=2)+'\n')
(OUT/'validation.json').write_text(json.dumps({'binary_sha256':hashlib.sha256(elf.read_bytes()).hexdigest(),
 'config_loaded':True,'hold_corners':len(records),'flow_type':'probe only; no launch in validation'},indent=2)+'\n')
