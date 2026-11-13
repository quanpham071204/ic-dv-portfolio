# M6 experiments (2026-11-13)

01: baseline 20 ns, utilization 35%; config in reports/m6/run-01/input-config.json.
02: inherited experiment; slow default corner, DELAY 0, post-GRT repairs and antenna margins; config archived in run-02. Multiple groups changed by prior session, so improvement cannot be attributed to one knob.

03: relative to 02, change only electrical design-repair margin group:
DESIGN_REPAIR_MAX_SLEW_PCT and DESIGN_REPAIR_MAX_CAP_PCT 20 → 40.
Reason: post-route 02 passes setup/hold but has 52 slew and 1 cap violations.
Margin reserves more headroom before extracted wire parasitics. Root-clock
cap and antenna may need separate experiments; no guarantee this fixes them.
Command (SoC/): bash openlane/run_nna.sh --run-tag m6-50mhz-03
Keep 20 ns, synthesis, floorplan, CTS and antenna settings unchanged.

03 finished: command exit 2, no final/. Post-route setup/hold +3.2604/+0.1061 ns; slew 26, cap 1, antenna 9 nets/11 pins. DRC/LVS zero. Area 79253.5 um². Source: reports/m6/run-03/summary.json and comparison.md. Stop further trials at user request to reserve quota for handoff.

04: user requested continued fixes after handoff. Only change post-GRT electrical
repair margins: GRT_DESIGN_REPAIR_MAX_SLEW_PCT / MAX_CAP_PCT to 40.
Inspection of repair_design_postgrt.tcl showed run-03's DESIGN_REPAIR_*
margins apply to post-placement repair, not this post-global-routing step.
Keep all other parameters and flow order unchanged. Full run from RTL;
command: bash openlane/run_nna.sh --run-tag m6-50mhz-04.

04 finished exit 2: setup +3.3006 ns / hold +0.1074 ns; slew 31, cap 1,
antenna 13 nets/15 pins. Increasing GRT margins did not clean the design.
05 changes only cell mapping exclusions relative to 04: add
EXTRA_EXCLUDED_CELLS a2111oi_* and nor4_* (sky130_fd_sc_hd).
Reason: most violating output drivers in 04 are a2111oi cells; the worst
is nor4_1. Force synthesis/PnR to use other equivalent cell combinations.
Keep all margins, CTS, antenna, clock and RTL unchanged. Full run from RTL.
Command: bash openlane/run_nna.sh --run-tag m6-50mhz-05.

05 finished exit 2 (reviewed by Claude, 2026-11-13): setup +2.8275 ns / hold
+0.1064 ns; slew 12 (4 nets, 3 pins each), cap 1 (clkbuf_0_clk/X, 0.2292 pF
against 0.2), antenna 6 nets/6 pins; DRC and LVS 0; cell area 80129.4 um2.
Excluding the two weak cell families cut slew from 31 to 12 and cost 0.47 ns
of setup slack. Not clean yet. Source: reports/m6/run-05/summary.json and
runs/m6-50mhz-05/56-openroad-stapostpnr/max_ss_100C_1v60/checks.rpt.
Next candidates, one group per run: CTS parameters for the clock root cap;
port diodes and more antenna repair iterations; the four slew nets.
