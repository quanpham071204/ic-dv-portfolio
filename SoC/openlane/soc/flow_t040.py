"""Classic plus measured antenna repair after detailed routing (OpenLane 2.3.10)."""

from pathlib import Path

from openlane.config import Variable
from openlane.flows import Flow
from openlane.flows.classic import Classic
from openlane.steps import Step
from openlane.steps.openroad import DetailedRouting, GlobalRouting


@Step.factory.register()
class RepairAntennasPostDRT(DetailedRouting):
    id = "SoC.RepairAntennasPostDRT"
    name = "Repair Antennas After Detailed Routing"
    config_vars = DetailedRouting.config_vars + [
        v for v in GlobalRouting.config_vars
        if v.name not in {d.name for d in DetailedRouting.config_vars}
    ] + [
        Variable("POST_DRT_ANTENNA_ROUNDS", int,
                 "Maximum measured repair/reroute rounds.", default=4),
        Variable("POST_DRT_ANTENNA_MARGIN", int,
                 "Antenna ratio margin on detailed wires, in percent.", default=0),
    ]

    def get_script_path(self):
        return str(Path(__file__).with_name("repair_antennas_post_drt.tcl"))


@Flow.factory.register()
class SoCT040(Classic):
    """Keep the Classic signoff checks after the new repair step."""

    Substitutions = {"+OpenROAD.DetailedRouting": RepairAntennasPostDRT}


if __name__ == "__main__":
    from openlane.__main__ import cli

    cli()
