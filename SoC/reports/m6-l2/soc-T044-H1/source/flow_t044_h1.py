"""T040 inheritance with one H1 step; CLI is restricted by the host supervisor."""
from pathlib import Path
import sys
import json
from decimal import Decimal
from openlane.config import Variable
from openlane.flows import Flow
from openlane.steps import Step
from openlane.steps.openroad import RCX, STAPostPNR, RepairDesignPostGRT, DetailedRouting

sys.path.insert(0,'/work/openlane/soc')
from flow_t040 import SoCT040


@Step.factory.register()
class T044H1BaselineRCX(RCX):
    id='SoC.T044H1BaselineRCX'


@Step.factory.register()
class T044H1BaselineSTA(STAPostPNR):
    id='SoC.T044H1BaselineSTA'


@Step.factory.register()
class T044H1Repair(RepairDesignPostGRT):
    id='SoC.T044H1Repair'
    config_vars=RepairDesignPostGRT.config_vars+[
        v for v in DetailedRouting.config_vars
        if v.name not in {x.name for x in RepairDesignPostGRT.config_vars}]+[
        Variable('T044_H1_MAX_DISPLACEMENT_UM',int,'H1-only fixed displacement.',default=225),
        Variable('T044_H1_SLEW_MARGIN',int,'H1-only fixed slew margin.',default=40),
        Variable('T044_H1_CAP_MARGIN',int,'H1-only fixed cap margin.',default=40),
        Variable('T044_H1_MAX_WIRE_LENGTH',int,'H1-only fixed electrical length.',default=0)]

    def prepare_env(self,env,state):
        for key,wanted in [('T044_H1_MAX_DISPLACEMENT_UM',225),('T044_H1_SLEW_MARGIN',40),
                           ('T044_H1_CAP_MARGIN',40),('T044_H1_MAX_WIRE_LENGTH',0)]:
            if self.config[key]!=wanted:
                raise ValueError(f'Unapproved H1 setting: {key}')
        reference=json.loads(Path('/work/reports/m6-l2/soc-T043/baseline/metrics.json').read_text(),
                             parse_float=Decimal)
        prefixes=('design__max_slew_violation__count','design__max_cap_violation__count',
                  'timing__setup__ws','timing__hold__ws','timing__setup_vio__count','timing__hold_vio__count')
        keys=[k for k in reference if '__corner:' in k and k.split('__corner:')[0] in prefixes]
        # Compare exact decimal text, never the binary expansion of a float.
        # Missing, non-numeric and non-finite metrics must fail the same gate.
        def number(value):
            if isinstance(value,bool) or not isinstance(value,(int,float,Decimal)):
                raise ValueError(f'Invalid baseline metric: {value!r}')
            result=Decimal(str(value))
            if not result.is_finite():
                raise ValueError(f'Non-finite baseline metric: {value!r}')
            return result
        if len(keys)!=54 or any(k not in state.metrics or number(state.metrics[k])!=number(reference[k]) for k in keys):
            raise ValueError('Fresh d42 baseline does not match all 54 reference metrics')
        return super().prepare_env(env,state)

    def get_script_path(self):
        return str(Path(__file__).with_name('repair_electrical_t044_h1.tcl'))


@Step.factory.register()
class T044H1FinalAudit(RepairDesignPostGRT):
    id='SoC.T044H1FinalAudit'

    def get_script_path(self):
        return str(Path(__file__).with_name('audit_final_t044_h1.tcl'))


steps=list(SoCT040.Steps)
index=next(i for i,s in enumerate(steps) if s.id=='SoC.RepairAntennasPostDRT')+1
steps[index:index]=[T044H1BaselineRCX,T044H1BaselineSTA,T044H1Repair]
index=next(i for i,s in enumerate(steps) if s.id=='OpenROAD.RCX')
steps[index:index]=[T044H1FinalAudit]


@Flow.factory.register()
class SoCT044H1(SoCT040):
    Substitutions={}
    Steps=steps


if __name__=='__main__':
    from openlane.__main__ import cli
    cli()
