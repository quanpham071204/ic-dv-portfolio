"""One checkpoint ECO, followed by inherited checks and standard FillInsertion."""
from pathlib import Path
import hashlib
import json
import sys
from decimal import Decimal
from openlane.config import Variable
from openlane.flows import Flow
from openlane.steps import Step
from openlane.state import DesignFormat
from openlane.steps.openroad import RCX, STAPostPNR, RepairDesignPostGRT, DetailedRouting
sys.path.insert(0,'/work/openlane/soc')
from flow_t040 import SoCT040
from evaluate_t045 import evaluate, register_baseline, electrical_metrics, read_snapshot
from audit_electrical_t045 import validate_final_spefs

BASE=Path('/work/reports/m6-l2/soc-T045')
RAW=Path('/out/runs/soc-T045-1')
PARENT_SHA='88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835'


def unique(pattern):
    paths=list(RAW.glob(pattern))
    if len(paths)!=1:raise ValueError('Missing unique evidence: '+pattern)
    return paths[0]


def exceptions():
    return set(json.loads(Path('/work/reports/m6-l2/soc-T043/baseline/exceptions.json').read_text()))


@Step.factory.register()
class T045Parent(RepairDesignPostGRT):
    id='SoC.T045Parent'
    # Snapshot only: retain the exact stage07 ODB/DEF/SDC for control RCX/STA.
    outputs=[]

    def get_script_path(self):
        return str(BASE/'source/parent_t045.tcl')

    def prepare_env(self,env,state):
        if hashlib.sha256(Path(state[DesignFormat.ODB]).read_bytes()).hexdigest()!=PARENT_SHA:
            raise ValueError('Wrong stage07 parent')
        if state.metrics or state[DesignFormat.SPEF]:
            raise ValueError('Initial state must discard inherited metrics/SPEF')
        return super().prepare_env(env,state)


@Step.factory.register()
class T045BaselineRCX(RCX):
    id='SoC.T045BaselineRCX'


@Step.factory.register()
class T045BaselineSTA(STAPostPNR):
    id='SoC.T045BaselineSTA'

    def get_script_path(self):
        return str(BASE/'source/report_electrical_t045.tcl')

    def run(self,state_in,**kwargs):
        views,metrics=super().run(state_in,**kwargs)
        before=read_snapshot('/out/parent.json.gz')
        if before['source_sha256']!=PARENT_SHA or before['counts']['instances']!=118009:
            raise ValueError('Snapshot does not identify stage07 parent')
        # RCX preceding THIS STA is the only accepted electrical baseline.
        spefs=state_in[DesignFormat.SPEF]
        if set(spefs or {})!={'nom_*','min_*','max_*'}:
            raise ValueError('Three fresh baseline RCs required')
        for path in spefs.values():
            if Path(path).parent.parent!=unique('*-soc-t045baselinercx') or not Path(path).is_file():
                raise ValueError('Inherited baseline SPEF')
        merged={**state_in.metrics,**metrics}
        historical=json.loads((BASE/'historical-metrics.json').read_text(),parse_float=Decimal)
        register_baseline(before,self.step_dir,merged,exceptions(),historical,
                          Path(self.step_dir)/'baseline-registration.json',
                          BASE.parent/'soc-T044-H1/runtime/runs/soc-T044-H1-2/15-openroad-stapostpnr')
        return views,metrics


@Step.factory.register()
class T045Repair(RepairDesignPostGRT):
    id='SoC.T045Repair'
    config_vars=RepairDesignPostGRT.config_vars+[
        v for v in DetailedRouting.config_vars
        if v.name not in {x.name for x in RepairDesignPostGRT.config_vars}]+[
        Variable('T044_H1_MAX_DISPLACEMENT_UM',int,'Fixed displacement.',default=225),
        Variable('T044_H1_SLEW_MARGIN',int,'Fixed slew margin.',default=40),
        Variable('T044_H1_CAP_MARGIN',int,'Fixed cap margin.',default=40),
        Variable('T044_H1_MAX_WIRE_LENGTH',int,'Fixed electrical length.',default=0)]

    def prepare_env(self,env,state):
        for key,wanted in [('T044_H1_MAX_DISPLACEMENT_UM',225),('T044_H1_SLEW_MARGIN',40),
                           ('T044_H1_CAP_MARGIN',40),('T044_H1_MAX_WIRE_LENGTH',0),('DRT_OPT_ITERS',64)]:
            if self.config[key]!=wanted:raise ValueError('Unapproved setting: '+key)
        registration=json.loads(unique('*-soc-t045baselinesta/baseline-registration.json').read_text())
        if registration['origin']!='FRESH_STAGE07_RCX_STA' or registration['status']!='PASS':
            raise ValueError('Fresh stage07 RCX/STA required before mutation')
        if electrical_metrics(state.metrics)!=registration['metrics']:
            raise ValueError('Baseline metric changed before mutation')
        return super().prepare_env(env,state)

    def get_script_path(self):
        return str(BASE/'source/repair_electrical_t045.tcl')


@Step.factory.register()
class T045FinalAudit(RepairDesignPostGRT):
    id='SoC.T045FinalAudit'

    def get_script_path(self):
        return str(BASE/'source/audit_final_t045.tcl')


class T045FinalSTA(STAPostPNR):
    def get_script_path(self):
        return str(BASE/'source/report_electrical_t045.tcl')

    def run(self,state_in,**kwargs):
        views,metrics=super().run(state_in,**kwargs)
        output=Path(self.step_dir)/'electrical-audit.json'
        try:
            validate_final_spefs(state_in[DesignFormat.SPEF],RAW)
            result=evaluate(read_snapshot('/out/parent.json.gz'),
                read_snapshot(unique('*-soc-t045finalaudit/final.json.gz')),
                unique('*-soc-t045baselinesta'),self.step_dir,
                {**state_in.metrics,**metrics},exceptions(),output)
        except Exception as exc:
            result={'passed':False,'status':'DATA_ERROR','error':repr(exc)}
            output.write_text(json.dumps(result,indent=2)+'\n')
        # This is the last flow step. Preserve its genuine state_out even when
        # electrical acceptance fails. The shared-gate collector returns the
        # failing process exit; UNKNOWN must never crash away the STA evidence.
        metrics['t045__electrical_gate__pass']=int(result['status']=='PASS')
        metrics['t045__electrical_gate__unknown']=int(result['status']=='UNKNOWN')
        return views,metrics


# Start from the checkpoint. No synthesis/place/CTS or second electrical repair.
tail=list(SoCT040.Steps)
tail=tail[next(i for i,s in enumerate(tail) if s.id=='SoC.RepairAntennasPostDRT')+1:]
tail=[T045FinalSTA if s.id=='OpenROAD.STAPostPNR' else s for s in tail]
index=next(i for i,s in enumerate(tail) if s.id=='OpenROAD.RCX')
tail[index:index]=[T045FinalAudit]
assert sum(s.id=='OpenROAD.FillInsertion' for s in tail)==1
assert next(i for i,s in enumerate(tail) if s.id=='OpenROAD.FillInsertion')<index
tail=tail[:next(i for i,s in enumerate(tail) if s.id=='OpenROAD.STAPostPNR')+1]


@Flow.factory.register()
class SoCT045(SoCT040):
    Substitutions={}
    Steps=[T045Parent,T045BaselineRCX,T045BaselineSTA,T045Repair,*tail]


if __name__=='__main__':
    from openlane.__main__ import cli
    cli()
