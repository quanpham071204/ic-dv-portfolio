"""Load the final committed H1 class graph without starting any flow step."""
import json
from pathlib import Path
from flow_t044_h1 import SoCT044H1
BASE=Path('/work/reports/m6-l2/soc-T044-H1')
flow=SoCT044H1(str(BASE/'source/config-T044-H1-1.json'),pdk_root='/pdk',pdk='sky130A',scl='sky130_fd_sc_hd',design_dir='/out')
(BASE/'preflight/resolved.json').write_text(flow.config.dumps())
steps=[s.id for s in flow.Steps]
assert steps.index('SoC.T044H1FinalAudit')<steps.index('OpenROAD.RCX')<steps.index('OpenROAD.STAPostPNR')
assert steps.count('SoC.T044H1Repair')==1
(BASE/'preflight/steps.txt').write_text('\n'.join(steps)+'\n')
(BASE/'preflight/config-validation-final.json').write_text(json.dumps({'config_loaded':True,'steps':len(steps),
 'physical_steps_executed':False,'final_audit_after_filler_before_RCX':True},indent=2)+'\n')
print('H1_FINAL_CONFIG_VALID',len(steps),'steps; no step executed')
