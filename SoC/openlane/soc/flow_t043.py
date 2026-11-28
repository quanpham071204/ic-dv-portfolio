"""T043: one electrical repair followed by T040's bounded antenna repair."""
from pathlib import Path
from openlane.config import Variable
from openlane.flows import Flow
from openlane.steps import Step
from openlane.steps.openroad import RCX, STAPostPNR, RepairDesignPostGRT, DetailedRouting
from flow_t040 import SoCT040, RepairAntennasPostDRT


@Step.factory.register()
class T043BaselineRCX(RCX):
    id = 'SoC.T043BaselineRCX'


@Step.factory.register()
class T043BaselineSTA(STAPostPNR):
    id = 'SoC.T043BaselineSTA'


@Step.factory.register()
class T043RepairElectrical(RepairDesignPostGRT):
    id = 'SoC.T043RepairElectrical'
    name = 'T043 One Public Electrical Repair'
    config_vars = RepairDesignPostGRT.config_vars + [v for v in DetailedRouting.config_vars
        if v.name not in {x.name for x in RepairDesignPostGRT.config_vars}] + [
        Variable('T043_TARGET_FILE', str, 'T043-only fixed d target net list.'),
        Variable('T043_SLEW_MARGIN', int, 'T043-only repair slew margin percent.', default=40),
        Variable('T043_CAP_MARGIN', int, 'T043-only repair cap margin percent.', default=40),
        Variable('T043_PLACEMENT_PARASITICS', bool,
                 'T043 D4: placement estimates and no explicit global routing.', default=False),
    ]

    def prepare_env(self, env, state):
        env = super().prepare_env(env, state)
        from openlane.state import DesignFormat
        spefs = self.toolbox.filter_views(self.config, state[DesignFormat.SPEF])
        if len(spefs) != 1:
            raise ValueError('T043 needs exactly one freshly extracted default-corner SPEF')
        env['_T043_SPEF'] = spefs[0]
        return env

    def get_script_path(self):
        script = ('repair_electrical_t043_probe2.tcl' if self.config['T043_PLACEMENT_PARASITICS']
                  else 'repair_electrical_t043.tcl')
        return str(Path(__file__).with_name(script))


@Step.factory.register()
class T043RepairAntennas(RepairAntennasPostDRT):
    id = 'SoC.T043RepairAntennas'


steps = list(SoCT040.Steps)
index = next(i for i,s in enumerate(steps) if s.id=='SoC.RepairAntennasPostDRT')+1
steps[index:index] = [T043BaselineRCX,T043BaselineSTA,T043RepairElectrical,T043RepairAntennas]


@Flow.factory.register()
class SoCT043(SoCT040):
    Substitutions = {}
    Steps = steps


if __name__=='__main__':
    from openlane.__main__ import cli
    cli()
