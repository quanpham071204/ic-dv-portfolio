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

07 finished exit 2: the 1.08 ns violator is gone. Slew 21 pins on 4 nets (corrected from "5" with analyze_run.py), all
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

09 (Claude): relative to 07, adds only PNR_SDC_FILE = nna/pnr.sdc, a copy of
OpenLane's base.sdc whose max transition is 0.60 ns instead of 0.75. Signoff
SDC unchanged (0.75). Prediction: the repair steps now fix nets down to
0.36 ns (0.60 with the 40% margin), so the post-extraction slew at max_ss
stays under 0.75; cost: more buffers/area, possibly setup and hold shifts.
Command: bash openlane/run_nna.sh --run-tag m6-50mhz-09.

09 finished exit 2. Two findings.
(a) My assumption was wrong: with only PNR_SDC_FILE set, signoff STA also
used pnr.sdc, so its slew limit became 0.60 ns (checks.rpt "Limit 0.600000").
The reported 43 slew violations are against 0.60, not comparable with
earlier runs. Against 0.75 ns run 09 has 6 pins on 2 nets at max_ss (worst
0.7976 ns, driver o41ai_1; 0.7531 ns, driver nor3b_1) and 3 pins on 1 net
at nom_ss (the o41ai_1 net, 0.7723 ns).
(b) The tighter target did help the nets with strong drivers (the nor2/and3b
nets of run 07 are gone) but the resizer cannot bring weak multi-input
"...oi_1" gates under the target even by its own pre-route estimate
(44-openroad-stamidpnr-3: _10028_/Y, an o41ai_1 with two buffer loads, at
0.734 ns). Those gates have 3-4 transistors in series; buffering the load
does not fix their output edge. Setup +1.3453 ns, hold +0.0925 ns, cap 0,
antenna 5 nets/8 pins, DRC/LVS 0, cell area 80206.9 um2.

10 (Claude): relative to 09, (1) correction, not a tuning change:
SIGNOFF_SDC_FILE = nna/signoff.sdc, an unmodified copy of base.sdc, so that
signoff is again checked at 0.75 ns; (2) the one tuning change: exclude
sky130_fd_sc_hd__o41ai_* and nor3b_*, the two families that drive the nets
above 0.75 ns in run 09. PNR limit stays 0.60.
Command: bash openlane/run_nna.sh --run-tag m6-50mhz-10.

10 finished exit 2: signoff limit is 0.75 ns again (checks.rpt "Limit
0.750000"). Slew: 4 pins on ONE net (_05384_, driver _11132_ nor2_1, loads two
o211a_1 and one repair buffer max_cap231, a clkbuf_2; corrected with analyze_run.py): 0.8529 ns at
max_ss, 0.7775 ns at nom_ss, none at min_ss. Pre-route STA (step 44, nom_ss,
limit 0.60) listed no violator, so this net grew from under 0.60 to 0.78
between the pre-route estimate and extraction. Cap 0; setup +1.7165 ns; hold
+0.0812 ns; antenna 8 nets/8 pins (worst ratio 2.07); DRC/LVS 0; cell area
82039.9 um2; 1854 timing-repair buffers; 84 antenna diodes. Deferred error:
Max Slew at max_ss and nom_ss only.

11a and 11b (Claude) run in parallel, each one change relative to 10, from
variant files next to config.json (NNA_CONFIG=openlane/nna/variant-11X.json;
copies in reports/m6/run-11X/input-config.json).
11a: place-and-route max transition 0.60 -> 0.50 ns (variant-pnr-050.sdc).
Prediction: the last net (pre-route under 0.60, post-route 0.78/0.85) gets
enough margin to stay under 0.75 after extraction; cost: more repair
buffers, area, possibly setup. If the count does not drop, the residual is
not a margin problem.
11b: RUN_HEURISTIC_DIODE_INSERTION true (HEURISTIC_ANTENNA_THRESHOLD stays at
the PDK default, 90 um). Prediction: antenna violations after detailed
routing drop from 8 nets towards 0 because long nets get a diode before
global routing instead of relying on the router's estimate; cost: more
diode cells and extra load on long nets, so slew and hold may move.
Commands: NNA_CONFIG=openlane/nna/variant-11a.json bash openlane/run_nna.sh
--run-tag m6-50mhz-11a (and 11b likewise).


11a/11b collected and independently inspected by Codex, 2026-11-13:
11a flow exit 0 and final/ exists, but NOT CLEAN: antenna 4 nets/6 pins
(worst ratio 3.04). Slew/cap 0 at all 9 corners, setup +0.6543 ns,
hold +0.0454 ns, area 83068.4 um2. Exit 0 alone is not acceptance.
11b exit 2: antenna 0, but slew 20 and cap 2; setup +0.9713 ns,
hold +0.0745 ns, area 101121 um2. Heuristic diodes at the default 90 um
increased loading substantially (including four diodes on the worst slew
net). Evidence: summary.json, checks.rpt, antenna_summary.rpt and final
netlist, inspected with analyze_run.py.

12 (Codex): relative to 11a, change only the heuristic diode group:
RUN_HEURISTIC_DIODE_INSERTION=true, HEURISTIC_ANTENNA_THRESHOLD=200 um.
Keep the 0.50 ns PNR target, 0.75 ns signoff limit, clock, CTS, margins,
cell exclusions and RTL unchanged. Hypothesis: earlier protection of long
nets reduces antenna without as much added loading as the 90 um threshold
in 11b. This is not a direct threshold-only comparison to 11b: 11b used
0.60 ns PNR. Watch setup (only 0.6543 ns headroom), hold, cap and slew.
Official parameter reference: https://openlane2.readthedocs.io/en/latest/reference/step_config_vars.html
Command (SoC/): bash openlane/run_variant.sh 12 openlane/nna/variant-12.json

12 completed the physical flow (final/ and Flow complete message), but the
wrapper failed with exit 2 because Codex edited its shell source while it
was running. The original flow exit was not saved; it is UNKNOWN, not 0.
Collect directly from final/ without --command-exit-code. Keep this
failure distinct from physical results. Never edit an executing runner.
Post-route STA: setup +0.5706 ns, hold +0.0452 ns; slew/cap zero at all
nine corners. Antenna 3 nets/3 pins, worst ratio 1.22 (was 4/6, 3.04 in
11a). Cell area 87264.9 um2; DRC/LVS inspected from final metrics before 13.

13 (Codex): relative to 12, change ONLY GRT_ANTENNA_MARGIN 30 -> 60 percent.
The three residual antenna ratios in detailed-route checks are 1.22, 1.07,
1.02. Hypothesis: more conservative global-route antenna repair catches
nets whose estimated ratio falls below the limit but exceeds it after
routing. Keep heuristic threshold 200 um, PNR 0.50 ns, signoff 0.75 ns,
50 MHz, all corners, CTS and RTL unchanged. Watch added diode load and
setup/hold. Source semantics checked in installed antenna_repair.tcl:
GRT_ANTENNA_MARGIN is passed to repair_antennas -ratio_margin.
Command: bash openlane/run_variant.sh 13 openlane/nna/variant-13.json
Freeze the runner until it returns; do not edit it during this run.

13 collected after handoff: final/ and Flow complete in flow.log, but no
.exit file; the --rm container is gone, so original exit is UNKNOWN/null.
The console log stopped early; it is not the completion source.
Setup +0.5667 ns, hold +0.0464 ns, slew/cap 0 across all nine corners,
DRC Magic/KLayout/routing and LVS 0. Antenna 2 nets/2 pins (ratios 1.10,
1.07). Cell area 87517.7 um2, 14437 instances. Relative to 12, antenna
3 -> 2, cell +252.8 um2, setup -0.0039 ns, hold +0.0012 ns.
Not clean. Default config now reproduces 13, with PNR 0.50 ns and
SIGNOFF_SDC_FILE explicit (0.75 ns). No new run or Level 2 at user request.
Analyzer records 204 fanout pins separately; fanout is not certified by
the current acceptance checks. See run-13/analysis.txt and L42.

14 (Codex, explicitly requested by Quan after closing run 13): relative
to 13, change ONLY HEURISTIC_ANTENNA_THRESHOLD 200 -> 150 um.
Evidence: run 13 leaves _02503_/_10150_/A1 on met3 (1.10) and
_04480_/_10180_/B on met2 (1.07). The latter already appears after
antenna repair's final re-routing; more iterations alone cannot be assumed
to fix it. The repair log reached zero on iteration 4 of 8 before reroute.
Hypothesis: earlier heuristic protection of shorter wires adds diodes
near sinks before routing, reducing unprotected lower-layer segments.
This is a hypothesis, not a guarantee; changing routing can create new
violations. Keep GRT margin 60%, PNR 0.50 ns, signoff 0.75 ns, clock
20 ns, nine corners, CTS, exclusions and RTL unchanged. Watch diode
loading, slew/cap, setup/hold and area. 90 um in 11b cost slew/cap, so
150 um tests an intermediate threshold with the tighter PNR target.
Command: bash openlane/run_variant.sh 14 openlane/nna/variant-14.json
Run detached with wrapper output and wrapper exit recorded separately;
freeze runner, SDC and variant until the flow and collector finish.

14 finished: flow exit 0, analyzer exit 0; physical checks PASS.
Setup +0.3638 ns, hold +0.0455 ns, slew/cap 0/0, antenna 0/0, cell 91874.4 um2.
DRC/LVS: {"magic__drc_error__count": 0, "klayout__drc_error__count": 0, "route__drc_errors": 0, "design__lvs_error__count": 0}. Chọn cấu hình 14 làm mặc định sau khi flow và analyzer cùng qua.

## Fanout experiments on the cloud machine (2026-11-14, Claude)

Environment: same pinned image (OpenLane 2.3.10, digest in run_nna.sh) and
the same PDK version as runs 01-14 (volare sky130 0fe599b2), but a different
host (4 cores, 15 GB, Docker in a cloud container) and PDK archives fetched
by hand because volare's GitHub API call is blocked there.

Evidence for the plan, from reports/m6/run-14/sta/nom_tt_025C_1v80/checks.rpt
(max fanout section, limit 10): 307 violating drivers in that corner; 127 have
fanout exactly 21, 50 have 13, 43 have 15, 39 have 17, 29 have 19. 208 of the
drivers are the "fanoutNNN" buffers that the fanout repair itself inserted.
Reading: design repair split nets down to at most 10 loads, then
Odb.HeuristicDiodeInsertion (which runs AFTER the last design repair, see the
step order) hung a diode next to the sinks of long nets, and every diode is
counted as one more load. 16 violating drivers are clock buffers (largest 35).

15 (Claude): NO change. Re-run of the run-14 configuration on the cloud host,
to learn whether this host reproduces run 14 before anything is compared
against it. Prediction: same violation counts; slack within a few tens of ps
if the tools are deterministic, otherwise note the spread.
Command: NNA_PDK_ROOT=/home/user/m6-pdk bash openlane/run_variant.sh 15 openlane/nna/config.json

16 (Claude): relative to 14/15, ONE change: run OpenROAD.RepairDesignPostGRT
a second time, right after Odb.HeuristicDiodeInsertion (config "meta":
substituting_steps {"+Odb.HeuristicDiodeInsertion":
"OpenROAD.RepairDesignPostGRT"}). Limits, SDC files, margins, clock, CTS,
exclusions and RTL unchanged; the signoff fanout limit stays 10.
Prediction: data/control fanout violations fall from 338 to a small number,
because the repair now sees the diodes as loads and buffers those nets.
Risks, each to be measured: (a) buffering may separate a diode from the gate
it protects, so antenna violations can return (RepairAntennas still runs
afterwards); (b) more buffers in series cost setup slack, and only 0.36 ns is
left; (c) the clock-tree violations (23 drivers) are not touched by this step
and should stay.
Command: NNA_PDK_ROOT=/home/user/m6-pdk bash openlane/run_variant.sh 16 openlane/nna/variant-16.json

15 finished: container exit 0, final/ present, analyzer exit 0. Every signoff
number equals run 14: setup +0.3638 ns, hold +0.0455 ns, slew/cap 0/0,
antenna 0/0, DRC/LVS 0, cell area 91874.4 um2, 16178 instances, 361 fanout.
The two metrics.json files differ only in the power-grid IR-drop values
(third significant digit). The cloud host reproduces run 14.
The wrapper shell was killed when the session reconnected; the containers
kept running and the exit codes were taken with `docker wait` (the L42 fix).

16 finished: container exit 2, no final/. Fanout 361 -> 53, as predicted.
Everything it was meant to protect got worse: setup -4.1222 ns (226
violating endpoints), slew 3457 pins on 337 nets (worst 1.779 ns against
0.75), cap 18, antenna 3 nets, area 95115 um2. The second repair pass
(step 43) reports "Found 748 slew violations. Found 325 fanout violations.
Inserted 793 buffers in 699 nets. Resized 61 instances": it split the nets
with new weakest-size buffers (buf_1), each driving about 10 loads half of
which are diodes, and nothing after it sized those buffers up. Already
before routing the estimate was 0.92 ns against the 0.50 ns target. The
prediction about the count was right, risk (b) was badly underestimated.
Rejected; config.json unchanged.

Breakdown of the 361 nets of run 15 by load type (final netlist, counting
instances per net): 338 exceed 10 only because diodes are counted; they have
at most 10 non-diode loads (127 nets are exactly 10 loads + 11 diodes). The
23 nets with more than 10 non-diode loads are all in the clock tree: 8
level-3 clock buffers driving 10 to 17 leaf buffers, and 15 leaf buffers
driving 11 to 14 flip-flops.

17 and 18 (Claude) target those 23 clock nets; run in parallel.
17: relative to 14/15, ONE change: CTS_SINK_CLUSTERING_SIZE 25 -> 10.
Prediction: the 15 leaf-buffer violations disappear; the 8 level-3 buffers
get no better and may get worse (more leaves). Clock skew and therefore hold
and setup slack will move; hold has only 0.045 ns.
18: relative to 17, ONE more change: CTS_SINK_CLUSTERING_MAX_DIAMETER 50 ->
100 um, so that clusters are limited by the size 10 rather than by the 50 um
diameter and there are fewer leaves. Prediction: about 707/10 = 71 leaves
instead of about 112, so the level-3 buffers drive about 9 each; some may
still exceed 10 because the split is not even. Longer leaf nets may cost
clock slew and add antenna diodes.
Commands: NNA_PDK_ROOT=/home/user/m6-pdk bash openlane/run_variant.sh 17 openlane/nna/variant-17.json (18 likewise).

17 and 18: the first attempt of both was killed at detailed routing when the
cloud worker restarted (Docker stopped with it); the partial directories are
kept locally as runs/killed-m6-50mhz-17 and -18. Both re-run unchanged.

17 finished: container exit 2, no final/. Max cap 2 nets, both level-3 clock
nets (clknet_3_5__leaf_clk 0.224 pF, clknet_3_6__leaf_clk 0.207 pF, limit
0.2); setup +0.4027 ns, hold +0.0631 ns, slew 0, antenna 0, area 92123.4 um2,
fanout 348. Prediction wrong in its main point: the CTS log shows 108 leaf
buffers against 105 in run 15. The clusters were already limited by the
50 um diameter, not by the size 25, so lowering the size changed little.
Rejected.

18 finished: container exit 0, final/ present, analyzer CLEAN. Setup +0.4705
ns (run 14: +0.3638), hold +0.0482 ns (+0.0455), slew/cap/antenna/DRC/LVS 0,
cell area 90525.6 um2 (91874.4), 16033 instances (16178). CTS: 73 leaf
buffers, 3 levels (predicted about 71). Fanout count 358 (361), but counted
by real loads only: 15 nets over 10 (run 15: 23), all clock, largest 12
(run 15: 17): 3 level-3 buffers with 12 leaves each, 12 leaf buffers with 10
flip-flops plus one more load. Better than run 14 on every signoff number.

Why diodes inflate the count (sky130_fd_sc_hd tt liberty): DIODE pin of
diode_2 0.000878 pF, against 0.001678 (dfxtp_1/D), 0.001462 (and2_1/A),
0.003917 (clkbuf_8/A). A diode loads a net about half as much as the
smallest gate input, but the fanout check counts it as a full load. Slew and
cap, which the fanout limit exists to protect, are measured directly and are
0 at all nine corners.

19 and 20 (Claude), relative to 18, ONE change each, run in parallel:
19: CTS_SINK_CLUSTERING_SIZE 10 -> 9. 20: 10 -> 8.
Target: the 12 leaf buffers with 11 loads (10 flops + one). Prediction:
leaves stop exceeding 10; the number of leaves rises (about 81 and 92), so the
level-3 buffers may exceed 10 more often unless CTS adds a level. Watch hold.

19 finished: exit 0, final/, analyzer CLEAN. Setup +0.4594 ns, hold +0.0618
ns, slew/cap/antenna/DRC/LVS 0, cell area 90813.3 um2, 16070 instances.
CTS: 80 leaf buffers, 3 levels. Fanout count 345; by real loads 4 nets over
10, all level-3 clock buffers (11, 12, 14 and 15 leaf buffers). No leaf
buffer and no data net exceeds 10 real loads any more.
20 finished: exit 0, final/, analyzer CLEAN. Setup +0.2894 ns, hold +0.0591
ns, area 90973.5 um2, 90 leaf buffers; fanout count 344, by real loads 6
nets over 10 (largest 16). Smaller clusters gave more leaves and pushed the
excess up to level 3, as predicted, and cost setup.

Comparison (all clean except where noted; fanout "real" = nets with more
than 10 non-diode loads, from the final netlist):

| Run | Cluster size / diameter | Setup ns | Hold ns | Cell um2 | Fanout metric | Real > 10 | Largest real |
|---|---|---:|---:|---:|---:|---:|---:|
| 14/15 | 25 / 50 | +0.3638 | +0.0455 | 91874.4 | 361 | 23 | 17 |
| 18 | 10 / 100 | +0.4705 | +0.0482 | 90525.6 | 358 | 15 | 12 |
| 19 | 9 / 100 | +0.4594 | +0.0618 | 90813.3 | 345 | 4 | 15 |
| 20 | 8 / 100 | +0.2894 | +0.0591 | 90973.5 | 344 | 6 | 16 |

Decision (Claude, 2026-11-14): config.json now equals variant-19 (cluster
size 9, diameter 100 um, everything else as run 14). Reason: fewest real
fanout violations, best hold margin, setup and area both better than run 14.
Not fixed, and stated as such: 4 level-3 clock buffers drive 11-15 leaf
buffers; the fanout metric still counts about 340 nets whose excess is only
antenna diodes. Stopped here: the next step would change the clock-tree
topology itself, not a sizing knob.

## The four level-3 clock buffers (2026-11-14, Claude, cloud)

Why no CTS setting fixes them: the run-19 CTS log prints "Stop criterion
found. Max number of sinks is 15" for every run (15, 18, 19, 20): TritonCTS
stops splitting the H-tree once a region holds at most 15 clusters, and this
OpenROAD build (edf00dff) has no option for that number. Probes that re-ran
only the CTS step of run 19 (python3 -m openlane.steps run, outputs in the
ignored runs/probe-cts) with -num_static_layers 3/4/5, a smaller
-wire_unit, -sink_clustering_levels 2 and -balance_levels all still built 3
levels with level-3 fanout up to 15-16.

Fix: clone the buffer. openlane/nna/cts_split.tcl, called right after
clock_tree_synthesis from openlane/nna/cts.tcl (OpenLane's own cts.tcl plus
that one call, mounted over the original by run_nna.sh when
NNA_CTS_OVERLAY=1). For every clock buffer whose output drives more than 10
inputs it creates a second buffer of the same cell on the same input net and
moves the half of the loads on one side (split along the wider axis) to it.
Every leaf keeps the same number of buffers on its clock path, so the tree
stays balanced in depth; the level-2 buffers drive 3 instead of 2. The probe
on run 19's CTS input: 4 buffers cloned (11 -> 5+6, 12 -> 6+6, 15 -> 7+8,
14 -> 7+7), no net above 10 loads after CTS, clones powered (VPWR/VGND
present in the powered netlist).

21 (Claude): run-19 configuration + NNA_CTS_OVERLAY=1. Prediction: real-load
fanout violations 4 -> 0. Clock skew changes because the clones sit at the
centre of their loads, so hold (+0.0618) and setup (+0.4594) will move;
heuristic diodes still attach to the clone nets, so the fanout metric that
counts diodes stays in the hundreds.
Command: NNA_CTS_OVERLAY=1 NNA_PDK_ROOT=/home/user/m6-pdk bash openlane/run_variant.sh 21 openlane/nna/variant-21.json

21 finished: container exit 0, final/, analyzer NOT CLEAN on one point:
antenna 1 net / 1 pin (net1946, ratio 1.25 on met1, driver max_cap1946
clkbuf_2, a data net, not a clock net). Fanout goal met: in the final
netlist no net has more than 10 non-diode loads (largest exactly 10); the
fanout metric that counts diodes reads 347. Setup +0.3811 ns (run 19:
+0.4594), hold +0.0608 ns (+0.0618), slew/cap 0, DRC/LVS 0, cell area
90936 um2, 16063 instances. The clones moved placement and routing enough
for one data net to lose its antenna protection.

22 and 23 (Claude), relative to 21, ONE change each, run in parallel, both
with NNA_CTS_OVERLAY=1:
22: GRT_ANTENNA_MARGIN 60 -> 80 (more conservative global-route antenna
repair, the change that cut run 12's 3 nets to run 13's 2).
23: HEURISTIC_ANTENNA_THRESHOLD 150 -> 130 um (early diodes on more nets, the
change that cleared run 13's last 2 nets in run 14).
Prediction: at least one of them clears the single net; 23 adds diodes, so
its fanout metric rises and setup may fall; 22 changes only repair.

22 finished: exit 0, final/, analyzer CLEAN. Setup +0.2807 ns, hold +0.0613
ns, slew/cap/antenna/DRC/LVS 0, cell area 92327.3 um2, 16619 instances.
Fanout: no net above 10 non-diode loads (largest 10); metric counting diodes
417.
23 finished: exit 0, final/, analyzer CLEAN. Setup +0.1982 ns, hold +0.0622
ns, area 93623.5 um2, 17137 instances; no net above 10 non-diode loads;
metric 443. More early diodes cost more setup and area, as predicted.

| Run | Change | Setup ns | Hold ns | Cell um2 | Antenna | Real > 10 | Metric |
|---|---|---:|---:|---:|---:|---:|---:|
| 19 | cluster 9 / 100 um | +0.4594 | +0.0618 | 90813.3 | 0 | 4 | 345 |
| 21 | 19 + clone clock buffers | +0.3811 | +0.0608 | 90936.0 | 1 | 0 | 347 |
| 22 | 21 + GRT_ANTENNA_MARGIN 80 | +0.2807 | +0.0613 | 92327.3 | 0 | 0 | 417 |
| 23 | 21 + heuristic threshold 130 | +0.1982 | +0.0622 | 93623.5 | 0 | 0 | 443 |

Decision (Claude, 2026-11-14, on Quan's request to fix the four buffers):
config.json now equals variant-22, and the CTS overlay is on by default in
run_nna.sh and run_variant.sh (NNA_CTS_OVERLAY=0 reproduces runs 01-20).
Price, stated: against run 19, setup slack 0.4594 -> 0.2807 ns and cell
area +1.7%. Run 19 remains the better layout if the real-load fanout limit
is not required; its configuration is reports/m6/run-19/input-config.json.

## Recovering setup slack after run 22 (2026-11-14, Claude, cloud)

Run 22's worst setup path (nom/max ss_100C_1v60) starts at
u_engine.in_ptr[0] and passes about 20 repair buffers (max_capNNN, wireNNN,
fanoutNNN) that each add 0.2-0.3 ns. Against run 21 the antenna margin 80
cost 0.10 ns. Three runs from run 22, ONE change each, run in parallel:
24: GRT_ANTENNA_MARGIN 80 -> 70. Prediction: setup between 21 and 22
(+0.28..+0.38); antenna clean is not guaranteed (60 left one net).
25: FP_CORE_UTIL 35 -> 45. Prediction: shorter wires, fewer wire/max_cap
buffers, setup up; risk: congestion and new antenna nets.
26: DESIGN_REPAIR_* and GRT_DESIGN_REPAIR_* slew/cap margins 40 -> 30.
Prediction: fewer repair buffers, setup up; risk: slew violations return
(the margins were raised 20 -> 40 to remove them).
Accept a run only if the analyzer says CLEAN and no net has more than 10
non-diode loads; otherwise run 22 stays the default.

Results (container exit and analyzer verdict from run_variant.sh; real-load
count from the final netlist, non-diode input pins per net):
24 finished: exit 0, final/, analyzer CLEAN. Setup +0.2802 ns, hold +0.0627
ns, slew/cap/antenna/DRC/LVS 0, cell area 91216.2 um2, 16175 instances; no
net above 10 non-diode loads (largest 10); fanout metric 367.
25 finished: flow exit 2, no final/. Setup -0.2441 ns (2 endpoints), 3 slew
violations, area 89484.6 um2. Denser placement made the critical path
worse, not better.
26 finished: flow exit 2, no final/. Setup -0.1396 ns, 15 slew violations,
1 antenna net (net109, met3, ratio 1.48), area 91381.4 um2. Fewer repair
buffers left slow transitions that cost more than the buffers saved.

| Run | Change from 22 | Setup ns | Hold ns | Cell um2 | Clean | Real > 10 |
|---|---|---:|---:|---:|---|---:|
| 22 | - | +0.2807 | +0.0613 | 92327.3 | yes | 0 |
| 24 | antenna margin 80 -> 70 | +0.2802 | +0.0627 | 91216.2 | yes | 0 |
| 25 | core utilization 35 -> 45 | -0.2441 | +0.0609 | 89484.6 | no | - |
| 26 | repair margins 40 -> 30 | -0.1396 | +0.0828 | 91381.4 | no | - |

Prediction check: 24 was predicted between +0.28 and +0.38 and came out at
+0.2802, the bottom of that range: the 0.10 ns drop from 21 to 22 was not
caused by the antenna margin alone. 25 and 26 were predicted to gain setup
and both lost it.

Decision (Claude, 2026-11-14): run 22 stays the default. Run 24 is as good
on timing and 1.2% smaller, but the difference is the size of run-to-run
variation, and switching would invalidate the run-22 power figure, which
needs Verilator >= 5.0xx with SAIF to re-measure. None of the three flow
changes recovers setup; the remaining lever is the RTL path from
u_engine.in_ptr through the address logic, which M6 Level 1 does not touch.

## Re-optimising at 50 MHz with the derate applied (2026-12-28, Claude, cloud)

Finding (2026-12-26): both SDC files computed 5 / 100 as an integer, so runs
03-26 used no timing derate. STA on the identical run-22 layout with 5% gives
setup -0.7987 ns, hold +0.0465 ns (reports/m6/run-22-derate/).
27: run 22 with ONE change, the corrected derate in pnr.sdc and signoff.sdc.
Prediction: setup better than -0.80 because the resizer now sees the derate,
but probably still negative at max_ss; hold positive; the critical path stays
u_engine.in_ptr through the address logic.
28 (started before 27 finished): 27 + PL_RESIZER_SETUP_SLACK_MARGIN 0.05 ->
1.0, so the post-CTS resizer also works past zero slack. Prediction: better
setup than 27, slightly more area.
Synthesis sweep (run_nna.sh --flow SynthesisExploration, derate applied, no
layout), worst setup ns: DELAY 0 (used so far) -0.65, DELAY 1 -0.61, DELAY 2
+0.20, DELAY 3 -2.54, DELAY 4 +2.96, AREA 0 -2.99, AREA 1 +0.00, AREA 2
-7.72, AREA 3 +4.29.
29: 27 + SYNTH_STRATEGY DELAY 4. 30: 27 + SYNTH_STRATEGY AREA 3.
Prediction: both beat 27 and close setup at all nine corners; antenna or slew
may need re-tuning because the netlist is new.

28 stopped by hand in detailed routing: its netlist and DEF after step 44 have
the same sha256 as 27, so the margin had no effect (step 36 logs "No setup
violations found").
Results so far: 27 setup -1.1489 ns, 47 slew: worse than -0.80, prediction
wrong. 29 setup -0.1147 ns, 1 antenna net. 30 setup +1.1724 ns at all nine
corners (reg-to-reg +5.3574), hold +0.0717 ns, area 77627 um2, but 37 slew pins
on 3 nets, worst 0.7988 ns (limit 0.75); two are and3_1 driving 12-19 diodes.
Three runs from 30, ONE change each:
31: exclude and3_1. Prediction: the two and3_1 nets pass; _04809_ may remain.
32: GRT_ANTENNA_MARGIN 80 -> 60. Prediction: fewer diodes, less slew; risk:
an antenna net returns.
33: PNR max transition 0.50 -> 0.45 ns. Prediction: all three nets pass, more
buffers. Accept only a CLEAN analyzer verdict.

31: setup +1.3716, 6 slew pins on one new net (nor2_1, 0.8343 ns), 1 antenna
net. 32: setup +1.2893, hold +0.0674, slew/cap/DRC/LVS 0, flow exit 0, but 1
antenna net (u_engine.row_stride[14], ratio 1.04). 33: setup +1.1140, antenna
0, 28 slew pins, both nets driven by and3_1. None is CLEAN; 33's prediction
was wrong for the and3_1 nets.
34: 30 + GRT_ANTENNA_MARGIN 70. 35: 30 + GRT_ANTENNA_MARGIN 65. Prediction:
between 30 (80: antenna 0, slew 37) and 32 (60: slew 0, antenna 1); at least
one of them clean.
36: 33 + exclude and3_1, the driver of both nets left in 33. Prediction: clean,
largest area of the three.

| Run | Change | Setup ns | Hold ns | Cell um2 | Slew pins | Antenna nets | Clean |
|---|---|---:|---:|---:|---:|---:|---|
| 22 | old layout, STA with 5% derate | -0.7987 | +0.0465 | 92327.3 | 0 | 0 | no |
| 27 | derate also in place and route | -1.1489 | +0.0636 | 94609.5 | 47 | 1 | no |
| 29 | 27 + DELAY 4 | -0.1147 | +0.0517 | 85186.7 | 0 | 1 | no |
| 30 | 27 + AREA 3 | +1.1724 | +0.0717 | 77627.0 | 37 | 0 | no |
| 31 | 30 + no and3_1 | +1.3716 | +0.0781 | 77768.3 | 6 | 1 | no |
| 32 | 30 + antenna margin 60 | +1.2893 | +0.0674 | 76558.4 | 0 | 1 | no |
| 33 | 30 + PNR slew 0.45 ns | +1.1140 | +0.0729 | 79358.6 | 28 | 0 | no |
| 34 | 30 + antenna margin 70 | +1.2762 | +0.0761 | 76791.1 | 12 | 1 | no |
| **35** | **30 + antenna margin 65** | **+1.2762** | **+0.0769** | **76636.0** | **0** | **0** | **yes** |
| 36 | 33 + no and3_1 | +0.8433 | +0.0562 | 79402.4 | 2 | 2 | no |

Prediction check: 34/35 as predicted (one of the two clean); 36 wrong.
Every run built on AREA 3 meets setup and hold at all nine corners, so timing
closure does not depend on one lucky run. Slew and antenna do: margins 60, 65
and 70 differ by one or two marginal nets each, so 35 is the clean one of
several tries, not proof that margin 65 is better in general.
Run 35 checks: 5% derate printed at all nine corners and present in
final/sdc/nna.sdc; no net above 10 non-diode loads; gate-level MNIST image 0
matches the C model (375458 cycles, as run 22); 3.251341 mW
(reports/m6/power-35/, Verilator 5.048).
Decision (Claude, 2026-12-28, on Quan's request to re-optimise at 50 MHz):
config.json now equals variant-35. Run 22 needs its archived input-config.json,
pnr.sdc and signoff.sdc to be reproduced.

## T052 closure (2026-11-30)

Quan chose to close T052 as a negative result: criterion 10(e) was not met.
Keep `soc-25mhz-T042-d` (351 slew / 284 cap; d29, d36 and d42) as the M6
result. Its reported zero antenna violations exclude 125 SRAM pins without
gate-area models. No new DRT measurement run was authorized; the frozen
contracts and historical results remain unchanged. See
[the closure report](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T052-BAOCAO.md) for the I5–I7 verdicts,
measurement limits and the separate registration required for future work.
