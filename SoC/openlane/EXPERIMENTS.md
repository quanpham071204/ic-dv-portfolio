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

06 (Claude): changes only the clock tree relative to 05: CTS_CLK_MAX_WIRE_LENGTH
0 -> 200 um. Target: the single max-cap violation, clkbuf_0_clk/X (root clock
buffer), 0.2292 pF against 0.2 in run 05, unchanged since run 02.
Evidence for the choice: runs/m6-50mhz-05/34-openroad-cts log prints
"Repairing long wires on clock nets" followed by "Using max wire length
6335um", i.e. with the default 0 no clock wire is ever split; the same log
reports an average sink wire length of 618 um. A 200 um limit should make
the resizer insert buffers along the root net and so cut its capacitance.
Expected side effects to watch: more clock buffers (area, clock power),
changed skew and therefore hold slack. Everything else as in 05.
Command: bash openlane/run_nna.sh --run-tag m6-50mhz-06.

06 finished exit 2: max cap 0 in all nine corners (was 1): the CTS log now
prints "Inserted 5 buffers in 2 nets". Setup +1.8408 ns (was +2.8275, worst
path still flop -> mem_addr[30] output port), hold +0.1062 ns, slew 12 (the
same 4 nets), antenna 9 nets/10 pins (was 6/6), DRC/LVS 0, cell area
80219.4 um2. The deferred error now lists only Max Slew (three ss corners).
Source: reports/m6/run-06/summary.json, reports/m6/openlane-06.log.

07 (Claude): changes only the cell exclusion list relative to 06: add
sky130_fd_sc_hd__nor4b_* and nor4bb_*. Evidence: in the run-06 netlist
(runs/m6-50mhz-06/53-openroad-fillinsertion/nna.nl.v) three of the four
drivers of the violating nets are nor4b_1 (_05822_, _06180_, _10309_); the
run-05 pattern nor4_* does not match the nor4b family. The fourth driver is
a nor2_2 (_07734_, 0.823 ns against 0.75), left alone in this run.
Command: bash openlane/run_nna.sh --run-tag m6-50mhz-07.

07 finished exit 2: the 1.08 ns violator is gone. Slew 21 pins on 5 nets, all
within 4.4% of the limit (worst 0.7830 ns against 0.75) and **only in the
max_ss_100C_1v60 corner** (nom_ss and min_ss: 0; run 06 had 9/6/12). Cap 0.
Setup +1.9801 ns, hold +0.0883 ns (was +0.1062), antenna 5 nets/8 pins
(worst ratio 1.65), DRC/LVS 0, cell area 79322.3 um2, 73 antenna diodes.
Drivers now: and3b_4, nor2_1 (x2), nor2_4; several loads are ANTENNA diodes
and fanout buffers. Source: reports/m6/run-07/summary.json and
runs/m6-50mhz-07/56-openroad-stapostpnr/max_ss_100C_1v60/checks.rpt.

08 (Claude): changes only DEFAULT_CORNER, nom_ss_100C_1v60 -> max_ss_100C_1v60.
Reason: the remaining slew violations exist only with the "max" interconnect
corner; the repair steps optimise against DEFAULT_CORNER, which so far used
the nominal interconnect. Not excluding more cell families: the drivers are
ordinary nor2 cells and the misses are small, so chasing them one family at
a time would not converge. Risk: tighter repair costs area and may move
setup/hold. Command: bash openlane/run_nna.sh --run-tag m6-50mhz-08.

08 finished exit 2: **worse**. Slew 30 pins, worst 0.8737 ns, again in all
three ss corners; cap 0; setup +2.1237 ns, hold +0.0904 ns; antenna 5 nets/5
pins but worst ratio 3.77 (was 1.65); cell area 79527.5 um2. The prediction
was wrong, so DEFAULT_CORNER is reverted: config.json now equals the run-07
configuration, the best run so far.
Measured clue from run 07: slew violations at ss are 0 before detailed
routing (44-openroad-stamidpnr-3) and 21 after extraction
(56-openroad-stapostpnr); several violating nets carry ANTENNA diodes added
after the repair step. Next candidate (not run): over-constrain slew during
place and route only, through PNR_SDC_FILE (e.g. max transition 0.6 ns),
keeping signoff at 0.75 ns.

