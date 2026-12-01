# Whole-SoC OpenLane runs (M6 Level 2, step 4)

> Note (2026-12-01): only `reports/m6-l2/soc-T042/` (the kept run) stays on
> `main`. The report folders of the other runs and attempts named below moved
> to the [`archive/dev-logs-20261201`](https://github.com/quanpham071204/ic-dv-portfolio/tree/archive/dev-logs-20261201/SoC/reports/m6-l2) branch, at the same paths.

Same image and PDK as the NNA runs (OpenLane 2.3.10, sky130A 0fe599b),
cloud machine. Configuration: `config.json`; each run's input configuration
is kept in `../../reports/m6-l2/soc-NN/`.

## Bring-up probes (2026-11-14, Claude)

Three runs stopped at PDN generation (`--to OpenROAD.GeneratePDN`):
1. Macro instance names were written with escaped brackets (`g_bank\[0\]`);
   OpenLane escapes them itself, so the names must be plain (`g_bank[0]`).
2. `soc_sram_bank.sv` tied the macro power pins to `1'b1`/`1'b0` under
   `USE_POWER_PINS`; OpenLane's Set Power Connections step cannot map a
   constant to a power net (KeyError '1'). The ties were removed; the pins
   are connected by `PDN_MACRO_CONNECTIONS`. Simulation does not define
   `USE_POWER_PINS`, so `sram-test` and `lint` are unchanged.
3. PDN generated; all 16 macros matched `g_.*u_macro`.

## Run 01 (25 MHz, OpenLane defaults apart from the floorplan)

Flow stopped at 52-magic-streamout, exit 2: Magic reported "Unknown
layer/datatype" (33/42, 33/43, 22/21, 22/22) while reading the SRAM macro
GDS, and OpenLane treats Magic errors as fatal (MAGIC_CAPTURE_ERRORS).
Metrics after routing (50-openroad-stapostpnr, all nine corners):

| Item | Value |
|---|---|
| Setup worst slack | +8.3005 ns (max_ss_100C_1v60) |
| Hold worst slack | +0.0475 ns (min_ff_n40C_1v95) |
| Routing DRC | 0 (after 5 iterations) |
| Max slew violations | 2718 (worst corner max_ss); 672 of them on macro pins |
| Max cap violations | 830; 258 on macro pins; long wires up to 0.50 pF against 0.20 pF |
| Antenna | 180 nets / 229 pins |
| Std-cell area | 0.393 mm² (macros 4.553 mm²) |
| Instances | 106,607 (16 macros) |

Reading: timing at 25 MHz has a lot of margin; the problems are electrical
(slew, cap, antenna) on long wires across a 3.3 mm die, and the flow ran
without post-global-route design repair.

## Run 02 (prediction, written before the run)

Changes from run 01: final GDS from KLayout (`PRIMARY_GDSII_STREAMOUT_TOOL`
klayout, it copies the macro GDS unchanged) and MAGIC_CAPTURE_ERRORS false
so Magic's layer warnings no longer stop the flow; plus the repair settings
that worked for the NNA: post-GRT design repair and resizer timing, slew/cap
repair margins 40%, GRT antenna repair 8 iterations at 80% margin,
heuristic diodes at 150 um.
Prediction: slew and cap violations drop by at least an order of magnitude
but may not reach 0 on macro pins (the macro's own output drive is fixed);
antenna drops sharply; setup stays positive by several ns. Risk: Magic DRC
or the KLayout XOR reports differences inside the macros because Magic
drops the unknown layers.

Run 02 result: flow stopped at 59-klayout-xor, exit 2. Magic now writes its
GDS without stopping, but the file is broken: KLayout cannot read it
("Invalid record or data type", cell sky130_fd_bd_sram__openram_dff_2).
The final GDS comes from KLayout, which read the macro GDS without error.
After routing (53-openroad-stapostpnr): setup +6.6050 ns, hold +0.0293 ns,
0 setup/hold violations, routing DRC 0, std-cell area 0.469 mm².

| Item | Run 01 | Run 02 | Prediction for 02 |
|---|---:|---:|---|
| Antenna nets | 180 | 13 | drop sharply: right |
| Max slew violations | 2718 | 5288 | drop 10x: wrong, doubled |
| Max cap violations | 830 | 767 | drop 10x: wrong |
| Setup slack ns | +8.30 | +6.61 | stays positive: right |

Why slew got worse, from checks.rpt at max_ss_100C_1v60 (counts are pins,
so one slow net with many diodes counts many times):
1. 3,779 of the 5,288 pins are antenna DIODE pins. The worst net is the
   clock input: `clkbuf_0_clk/A` has a 2.74 ns transition, because the clk
   pin sits on the die edge and the wire to the root clock buffer near the
   centre of a 3.3 mm die is long, unbuffered, and now carries diodes.
   The NNA configuration had CTS_CLK_MAX_WIRE_LENGTH 200 um for this; the
   SoC configuration did not.
2. 529 pins are on the macros: din0 247, addr0 144, wmask0 64, clk0/clk1 20,
   csb0 7, DIODE 47. The macro library gives addr0, wmask0 and addr1 a
   max_transition of 0.04 ns (40 ps). All 208 of these pins violate at
   every corner, even the fast one (best 43.9 ps at max_ff, 54.4 ps at
   nom_tt). Meeting 40 ps would need a strong driver right next to each
   pin; the flow's repair does not get there. It is a property of the
   macro's characterisation (one TT library) and has to be reported as
   such, not hidden. The macro outputs also have max_capacitance 0.0276 pF.

Run 03 (prediction, written before the run): run 02 plus
CTS_CLK_MAX_WIRE_LENGTH 200 (buffers on the long clock wire), RUN_KLAYOUT_XOR
false and MAGIC_DRC_USE_GDS false (Magic's GDS is unreadable, so XOR is off
and Magic DRC runs on DEF/LEF; KLayout DRC still checks the final GDS).
Prediction: the 2.74 ns clock-root slew and most DIODE-pin violations go;
total slew violations fall below 1,000, the 208 addr0/wmask0 pins remain;
the flow reaches LVS and the DRC checks.

Run 03 result: flow ran to the end (71 steps, 13:43 to 15:06) and quit with
deferred errors. Reports: `../../reports/m6-l2/soc-03/`.

| Item | Run 02 | Run 03 | Prediction for 03 |
|---|---:|---:|---|
| Reaches LVS and DRC | no (XOR) | yes | right |
| LVS | - | pass, 0 differences | - |
| KLayout DRC (final GDS) | - | 0 | - |
| Magic DRC (DEF/LEF) | - | 4,363 | - |
| Max slew violations (max_ss) | 5,288 | 5,219 | below 1,000: wrong |
| Max cap violations | 767 | 740 | - |
| Antenna nets | 13 | 15 | - |
| Setup worst slack ns | +6.61 | +3.39 | - |
| Hold worst slack ns | +0.029 | -2.446 (1,558 paths) | not predicted |

What went wrong, from the reports:
1. **The clock wire buffers doubled the clock latency.** CTS_CLK_MAX_WIRE_LENGTH
   200 put buffers on every clock wire longer than 200 um. On a 3.3 mm die
   that is a chain of 15 buffers before the root and more inside the tree.
   At max_ss the root clock arrives at 4.48 ns (run 02: 1.98 ns, slow but
   unbuffered) and the leaves at about 13.8 ns (run 02: about 6.4 ns). The
   setting worked on the small NNA die; on this die it costs more than it
   saves.
2. **Hold now fails, for two reasons.** (a) At the ss corners 913 of the
   listed paths start at the `resetn` input port. The input is constrained
   to change 8 ns after the clock edge (IO_DELAY_CONSTRAINT 20% of 40 ns),
   and a flip-flop clocked 13.8 ns after the edge sees that change inside
   its hold window. In run 02 the clock arrived before 8 ns, so it passed.
   (b) At the tt/ff corners 3 to 22 paths from flip-flops into
   `g_cpu_sram.u_cpu_ram.g_bank[5].u_macro` miss by 0.09 to 0.22 ns:
   that macro's clk0 sits at the end of its own chain of wire buffers.
3. **Slew is dominated by antenna diodes, not by the clock root.** The
   netlist has 10,462 antenna diodes (heuristic insertion at 150 um plus GRT
   repair), up to 88 on one net. Of the violating pin entries at max_ss,
   about 4,500 are DIODE pins (worst 2.02 ns against 0.75 ns); the macro
   pins are as before (din0 242, addr0 144, wmask0 64).
4. **Magic DRC errors look like an artefact of DEF/LEF mode.** All 4,363
   are nwell.4 ("nwell must contain metal-connected N+ taps"), each a box
   2.83 um high along a standard-cell row, on 575 distinct rows: every
   nwell strip of the die, not a local fault. With MAGIC_DRC_USE_GDS false
   Magic sees the cells as LEF abstracts without their taps. KLayout,
   which checks the real GDS, finds 0. This is a reading, not yet a proof;
   run 04 checks it.

Run 04 (prediction, written before the run): run 03 with
CTS_CLK_MAX_WIRE_LENGTH removed (default), RUN_HEURISTIC_DIODE_INSERTION
false (GRT antenna repair stays), MAGIC_DRC_USE_GDS true (Magic reads the
final GDS, which comes from KLayout and is readable).
Prediction: clock leaves at max_ss back near 6.5 ns, so hold is positive
again; diodes fall below 1,500 and slew violations below run 01's 2,718,
with the clock root slew back around 1 ns at max_ss; antenna nets rise but
stay below 60; Magic's nwell.4 row errors disappear. Risk: Magic reports
DRC errors inside the SRAM macros because it drops the unknown layers
(22/21, 22/22, 33/42, 33/43, 235/0).

Run 04 result: flow ran to the end (15:09 to 16:45) and quit with deferred
errors for max slew and max cap only. Reports:
`../../reports/m6-l2/soc-04/`.

| Item | Run 03 | Run 04 | Prediction for 04 |
|---|---:|---:|---|
| LVS | pass | pass | - |
| Magic DRC | 4,363 (DEF/LEF) | not run: Magic killed (out of memory), reported as 0 | not tested |
| KLayout DRC | 0 | 0 | - |
| Hold worst slack ns | -2.446 | +0.072, 0 violations | positive again: right |
| Clock leaf arrival at max_ss ns | about 13.8 | about 6.6 | about 6.5: right |
| Setup worst slack ns | +3.39 | +6.58 | - |
| Antenna diodes | 10,462 | 25,240 | below 1,500: wrong |
| Max slew violations (max_ss) | 5,219 | 7,966 | below 2,718: wrong |
| Max cap violations | 740 | 800 | - |
| Antenna nets | 15 | 62 | below 60: wrong, just |

Reading:
1. (Corrected 2026-11-14, see "Run 04 correction" below.) Magic DRC on the
   GDS did not run to the end, so it says nothing about the nwell.4
   errors of run 03. The DRC result of run 04 is KLayout's alone.
2. The diodes do not come from the heuristic step. With heuristic insertion
   off, GRT antenna repair (`grt-antenna-repair.log`) found 4,114
   violations in its first iteration and inserted 20,870 diodes, then 2,627,
   881, 280, 188, 182 in the next five iterations. GRT_ANTENNA_MARGIN 80
   makes the repair treat a net as violating when it is within 80% of the
   limit, so on a die with long wires it marks thousands of nets. In run 03
   the heuristic diodes were in place first, so GRT added fewer. The
   notebook entry that blamed heuristic insertion for the slew increase
   (L53) has to be corrected: the margin is the cause.
3. Slew: 6,360 of 9,994 violating pin entries at max_ss are DIODE pins; the
   worst net (net2534) carries 110 diodes. Macro pins as before (din0 214,
   addr0 144, wmask0 64).

Run 05 (prediction, written before the run): run 04 with GRT_ANTENNA_MARGIN
back to the OpenLane default (10). Prediction: GRT finds fewer than 1,500
violations in the first iteration, total diodes below 8,000, max slew
violations at max_ss below 5,000; antenna nets stay below 100; hold stays
positive; LVS and both DRCs stay clean. The 208 addr0/wmask0 macro pins
remain whatever the margin.

## Run 04 correction and run 05 (2026-11-14, Claude)

**The "Magic DRC 0" of run 04 is false.** The Linux kernel killed Magic for
lack of memory at 16:16 (dmesg: "Out of memory: Killed process 8896
(magicdnull)", 15.9 GB resident on a 16 GB machine). The Magic log stops at
"Loading DRC CIF style."; the report `drc_violations.magic.rpt` is empty
(0 bytes, written at 15:45 when the step began). OpenLane read the empty
report as 0 errors and the manufacturability report printed "DRC Passed".
The first report of run 04 repeated that claim; it was checked only by
the count, not by the log. What run 04 does show: KLayout DRC on the final
GDS 0, LVS "Circuits match uniquely" (Magic extraction, step 62, finished).
The nwell.4 reading of run 03 (an artefact of DEF/LEF mode) is therefore
still unproven.

**Run 05 died at step 39 (16:59) without an exit line.** The disk
allowance of the cloud session was full (2.4 MB free; runs 02 to 05 held
about 14 GB). The log stops mid-line, so the cause is a reading, not a
quote. What it showed before stopping: with GRT_ANTENNA_MARGIN at the
default, GRT antenna repair found 985 violations in its first iteration
(run 04: 4,114) and inserted 2,347 diodes (run 04: 20,870), the first
part of the run 05 prediction. Runs 02, 03 and the PDN probe were deleted
from the machine; their selected reports stay in `../../reports/m6-l2/`.

Run 06 (prediction, written before the run): run 05's settings plus
RUN_MAGIC_DRC false, since a full-chip Magic DRC of this die does not fit
in 16 GB. Sign-off DRC is KLayout's, stated as such. The run 05
prediction carries over: total diodes below 8,000, max slew violations at
max_ss below 5,000, antenna nets below 100, hold positive, KLayout DRC 0,
LVS clean; the 208 addr0/wmask0 macro pins remain.

Run 06 result: flow ran to the end (19:30) and quit with deferred errors for
max slew and max cap. Reports: `../../reports/m6-l2/soc-06/`. Checked as
L54 asks: the KLayout DRC log ends normally and its report was written at
19:23, 20 minutes after the step began (248 rule categories, 0 items);
the LVS report ends "Final result: Circuits match uniquely."; dmesg shows
no out-of-memory kill after the one of run 04.

| Item | Run 04 | Run 06 | Prediction for 05/06 |
|---|---:|---:|---|
| GRT repair, first iteration | 4,114 found, 20,870 diodes | 985 found, 2,347 diodes | below 1,500 found: right |
| Antenna diodes | 25,240 | 2,819 | below 8,000: right |
| Max slew violations (max_ss) | 7,966 | 1,860 | below 5,000: right |
| Max cap violations | 800 | 668 | - |
| Antenna nets (after detailed routing) | 62 | 178 | below 100: wrong |
| Hold worst slack ns | +0.072 | +0.069, 0 violations | positive: right |
| Setup worst slack ns | +6.58 | +6.95 | - |
| KLayout DRC | 0 | 0 | 0: right |
| LVS | pass | pass | pass: right |
| Magic DRC | killed | off | - |

Reading:
1. The margin trades diodes against antenna. At the default 10% the GRT
   repair converges on its own estimate (985, 164, 49, 28, 23, 11, 8, 7
   violations over eight iterations), but after detailed routing 178 nets
   still violate: the real routes are longer than the global-route
   estimate, and a 10% margin does not cover the difference. At 80% the
   repair covered it better (62 nets) but at 9 times the diodes.
2. Slew is now spread out: of 2,115 violating pin entries at max_ss, 624
   are DIODE pins, 698 are other cell pins, and 432 are macro pins (din0
   224, addr0 144, wmask0 64). The 208 addr0/wmask0 pins are the macro's
   40 ps limit, unchanged in every run.
3. KLayout's sky130 deck leaves five rules out inside the SRAM cells
   (nwell.6, nsd.1, nsd.2, psd.1, psd.2: "Cell exclusion list" in the log;
   corrected 2026-11-15, the first version said four because a search for
   "| sram" missed the nwell.6 line, which also lists two I/O cells). This
   is part of the PDK deck, because OpenRAM bit cells follow their own
   foundry rules; "KLayout DRC 0" includes that exclusion.

Run 07 (prediction, written before the run): run 06 with
GRT_ANTENNA_MARGIN 40, halfway between the two measured points.
Prediction: diodes between 5,000 and 12,000; antenna nets after detailed
routing between 62 and 178, most likely below 120; max slew violations at
max_ss between 1,860 and 5,000; hold positive, KLayout DRC 0, LVS pass.
If this holds, the margin is a smooth trade-off and no single value gives
both few diodes and 0 antenna nets; the next step would then be a
different repair (for example rerouting long nets on higher metal) rather
than another margin.

Run 07 result: flow ran to the end (19:32 to 20:29) and quit with deferred
errors for max slew and max cap. Reports: `../../reports/m6-l2/soc-07/`.
Checked as L54 asks: KLayout DRC log ends normally, report written at
20:22 (249 rules, 0 items); LVS "Circuits match uniquely."; no new
out-of-memory kill in dmesg.

| Item | Run 06 (margin 10) | Run 07 (margin 40) | Run 04 (margin 80) | Prediction for 07 |
|---|---:|---:|---:|---|
| GRT repair, first iteration found / diodes | 985 / 2,347 | 1,525 / 4,427 | 4,114 / 20,870 | - |
| Antenna diodes | 2,819 | 5,125 | 25,240 | 5,000 to 12,000: right (low end) |
| Antenna nets after detailed routing | 178 | 149 | 62 | 62 to 178: right; below 120: wrong |
| Max slew violations (max_ss) | 1,860 | 2,473 | 7,966 | 1,860 to 5,000: right |
| Max cap violations | 668 | 682 | 800 | - |
| Hold worst slack ns | +0.069 | +0.086 | +0.072 | positive: right |
| Setup worst slack ns | +6.95 | +7.00 | +6.58 | - |
| KLayout DRC / LVS | 0 / pass | 0 / pass | 0 / pass | right |

Reading: the margin is a smooth trade-off and a poor one. From 10% to 40%
the diodes nearly double and the antenna nets fall only from 178 to 149;
from 40% to 80% the diodes grow five times to reach 62 nets. No margin in
this range reaches 0 antenna nets at a reasonable diode count, as run
07's prediction anticipated. Slew at max_ss: 1,286 cell pins, 1,206 DIODE
pins, 443 macro pins.

Stopped here (Quân, 2026-11-14: run up to 07, then stop). `config.json`
stays at the run 07 settings. Proposals for the next step, not run:
1. Repair the antennas that remain after detailed routing, where the real
   wire lengths are known (detailed-routing antenna repair or diode
   insertion on the routed design; the variable names have to be checked
   in OpenLane 2.3.10 before use), starting from run 06's low-diode
   settings.
2. Shorten long nets on the lower metals: limit the signal routing layers
   or give long nets higher metal, so less charge collects on the gate
   during manufacture.
3. Report the remaining limits as they are: the 208 addr0/wmask0 macro
   pins (40 ps limit of a TT-only library), Magic DRC not run on the full
   GDS on a 16 GB machine (the laptop run 06L with 25 GB tests it).

## Run 06L: run 06 with Magic DRC on the final GDS (2026-11-15, Claude, laptop)

Laptop WSL with 25 GiB RAM and 16 GiB swap. `config-06L.json` is run 06's
`config.json` with `RUN_MAGIC_DRC` true and nothing else changed (checked
by `diff` against `../../reports/m6-l2/soc-06/input-config.json`). Tag
`soc-25mhz-06L`, PDK at `~/m6-pdk`. Predictions written before the run
(01:54:01) are in `../../reports/m6-l2/soc-06L/predictions-before-run.txt`;
selected reports in the same folder.

Same results as run 06 up to step 57: hold +0.0688 ns, setup +6.953 ns,
slew 1,860, cap 668, 2,819 diodes, 178 antenna nets, and the GRT repair
log line for line. The cloud machine and the laptop give the same numbers.

Magic DRC (step 58) ran to the end. Checked as L54 asks: the log ends with
"DRC Checking DONE" and "COUNT: 83620768"; `drc_violations.magic.rpt`
(3.7 GB) was written at 04:08:43, 1 h 46 min after the step began (02:22);
the Magic process exited by itself; dmesg shows no out-of-memory kill.
Memory: Magic held up to 24.5 GB resident and the machine used up to
8.4 GB of swap while it ran (`memory.log`). Run 04's 16 GB machine could
not have held it.

| Item | Result | Prediction |
|---|---|---|
| Magic finishes | yes | yes: right |
| Peak memory | 24.5 GB resident plus swap | 18 to 24 GB, no swap: wrong |
| Magic DRC count (boxes) | 83,620,768 over 29 rules | 0: wrong for the chip |
| Boxes outside the 16 SRAM macros | 0 | - |
| nwell.4 boxes | 0 | 0: right |

Reading:
1. Every box has its centre inside one of the 16 SRAM macro outlines
   (`magic-drc-in-out-macro.txt`; a box straddling a macro edge would be
   counted inside, so "0 outside" is by centre). Several rule names refer to
   the SRAM core ("poly overhang of SRAM core transistor", "Diffusion
   contact to SRAM gate", "Core local interconnect spacing"). Magic's full
   deck checks the OpenRAM bit cells against the logic rules; KLayout's deck
   excludes nwell.6, nsd.1, nsd.2, psd.1 and psd.2 for `sram` cells ("Cell
   exclusion list" in `../soc-06/klayout-drc.log`). Not yet checked against
   OpenRAM or OpenLane documentation.
2. No nwell.4 box on the GDS. The 4,363 nwell.4 errors of run 03, read from
   DEF/LEF over every row of the die, do not appear when the same design
   is read from GDS. This supports the reading that they came from the
   DEF/LEF mode.
3. After Magic, OpenLane converted the 83.6 million boxes into
   `drc_violations.magic.xml` (15 GB when stopped); the wrapper process
   held 24.8 GB and swap stayed at 96 to 99%. The run was stopped with
   `docker stop` at 04:52 (exit 137, Quân approved), with steps after 58
   not run; KLayout DRC and LVS for this configuration are run 06's.

Review of run 06L (2026-11-15, Claude, cloud): the evidence files in
`../../reports/m6-l2/soc-06L/` support the table above (log ends with "DRC
Checking DONE", exit record, memory log, rule counts summing to the COUNT).
Two additions:
1. 83,620,768 is a count of error boxes, not of distinct violations. The
   Magic log itself prints "Should be divided by 3 or 4" right after the
   COUNT line, because one fault is reported as several boxes. The number
   says the SRAM cells fail Magic's logic rules massively; it is not a
   count of faults to repair.
2. When Magic read the macro GDS it reported unknown layers (22/21, 22/22,
   33/42, 33/43, 235/0; runs 01 to 04). Magic therefore checks the bit
   cells without some of their layers, under rules written for logic.
   Whether the boxes are real faults of the macro or an effect of Magic's
   reading is open; KLayout, with the PDK's SRAM exclusions, finds 0. The
   sign-off DRC of this layout remains KLayout's; Magic's result is
   reported as "0 outside the macros, not usable inside them".

## Runs 08 (cloud) and 08L (laptop): macro floorplan (2026-11-15)

Why: in runs 01 to 07 the 16 macros sat in a 4 x 4 grid over the whole
die, so the standard cells (about 7% of the die area) lived in thin channels
between macros (horizontal channels about 300 um high, vertical about
97 um wide) and many nets crossed the 3.3 mm die. The antenna nets left
after run 07 are long met3/met4 nets (worst `u_cpu.genblk1.pcpi_mul.rd[60]`,
ratio 12.55). Slew, cap and antenna look like symptoms of long wires, which
the antenna margin cannot fix (runs 04, 06, 07).

New floorplan (both runs): CPU macros in the two bottom rows, mirrored
(FS) so their port0 pins (bottom and left edges of the macro) face up; tensor
macros in the two top rows, orientation N, port0 pins facing down. The
logic sits in one band between the two groups. Rows on the 2.72 um site
grid; 141 um between the two rows of a group. All other settings are
run 06's (GRT antenna margin at the default 10, Magic DRC off). A probe to
PDN generation (`probe-08b`) connected all 16 macros.
- Run 08, cloud, `config.json`: die 3300 x 3100 um, logic band 908 um high.
- Run 08L, laptop, `config-08L.json`: die 3300 x 2600 um, logic band 410 um
  high; only the die height and the two tensor rows differ from 08.
Found on the way: OpenLane 2.3.10 reports `PL_MACRO_HALO` as an unused key
(also in run 07's log), so no halo was applied in any run. Left as it is,
so that 08 differs from 06 only in the floorplan.

Prediction (written before the runs), against run 06:
- 08: antenna nets below 60 (run 06: 178), max slew violations at max_ss
  below 1,200 (1,860) with the 208 addr0/wmask0 pins still there, max cap
  below 400 (668), diodes below 2,819; hold positive, KLayout DRC 0, LVS
  pass. Risk: the outer row of each group reaches the band only through the
  141 um channel and the 97 um gaps between columns, so its pins get long
  routes and may become the new worst nets.
- 08L: shorter wires than 08, so antenna, slew and cap lower than 08;
  risk of routing congestion in the 410 um band (GRT overflow or detailed
  routing DRC above 0). If 08L routes cleanly it is the better floorplan.

Run 08L result (2026-11-15, Claude, laptop): tag `soc-25mhz-08L`, flow ran
to the end (12:57 to 13:40, 44 min) and quit with deferred errors for
antenna, max slew and max cap (exit 2, `exit.txt`), as runs 06 and 07 did.
Reports: `../../reports/m6-l2/soc-08L/`. The raw directory of run 06L was
deleted before this run. Checked as L54 asks: the KLayout DRC log ends with
"Writing report database" and "Total elapsed: 889.190s", the report was
written at 13:36:50 (249 rule names, 0 items; `klayout__drc_error__count
0`); LVS "Final result: Circuits match uniquely."; no out-of-memory kill in
dmesg. Magic DRC off.

| Item | Run 06 (4 x 4 grid, 3100 um) | Run 08L (two groups, 2600 um) | Prediction for 08L |
|---|---:|---:|---|
| GRT overflow / detailed-routing DRC | not read / 0 | 0 / 0 (7 iterations) | risk of congestion: did not happen |
| GRT repair, first iteration found / diodes | 985 / 2,347 | 947 / 2,171 | - |
| Antenna diodes | 2,819 | 2,479 | below 08's bound of 2,819: right |
| Antenna nets after detailed routing | 178 | 186 (219 pins) | below 08's bound of 60: wrong |
| Worst antenna ratio | 12.22 | 14.76 (`net110`, met3) | - |
| Max slew violations (max_ss) | 1,860 | 1,535 | below 08's bound of 1,200: wrong |
| Max cap violations (all corners / max_ss) | 668 | 623 / 622 | below 08's bound of 400: wrong |
| Routed wire length um | 2,695,486 | 2,575,429 | - |
| Hold worst slack ns | +0.069 | +0.048, 0 violations | positive: right |
| Setup worst slack ns | +6.95 | +6.02, 0 violations | - |
| KLayout DRC / LVS | 0 / pass | 0 / pass | right |

The prediction for 08L was "lower than 08", and 08 had bounds against run
06; the last column tests 08L against those bounds. Whether 08L is lower
than 08 itself stays open until run 08 is recorded.

Reading:
1. The floorplan did not shorten the wires much. Routed length fell 4.5%
   (2.70 m to 2.58 m) and the longest net is still 2,791 um (2,876 um in
   run 06). Antenna nets did not fall (178 to 186) and the worst ratio rose.
   The idea that slew, cap and antenna are symptoms of wires crossing the
   die is not supported by this run: with the logic in one band the same
   number of nets still violate.
2. The risk named in the prediction shows up. Of the 216 cell pins in the
   antenna report, 148 sit in the logic band and 68 outside it (52 in the
   CPU group, 16 in the tensor group). The worst net ends at `wire108`,
   placed at (2446, 2195) between two macro columns of the top tensor row;
   the next ones outside the band are buffers at y about 660 um, in the
   141 um channel between the two CPU rows, and several of the worst inside
   the band are buffers at y about 1,490 um, on the band's upper edge under
   the tensor macros. The long antenna nets are the routes to the macro pins
   of the outer rows.
3. GRT repair again converges on its own estimate (947, 141, 15, 3, 3, 2,
   2, 2 violations over eight iterations) and 186 nets violate after
   detailed routing, the same gap between estimate and real route as in
   run 06.
4. Slew at max_ss, 1,535 pins (same classification applied to run 06's
   `checks-max_ss.rpt` gives 1,860): 539 DIODE pins (624), 524 other cell
   pins (783), 471 macro pins (452), 1 port. The 471 are din0 241, addr0
   144, wmask0 64, clk0/clk1 18, csb0 4. The 208 addr0/wmask0 pins are unchanged. The
   worst slew is still the `clk` port into `clkbuf_0_clk/A` (2.38 ns, limit
   0.75 ns; 2.44 ns in run 06), which the floorplan does not touch.
5. Routing in the 410 um band is not congested: GRT total overflow 0, usage
   17.7% on met1 at most; detailed routing reaches 0 violations.
   Standard-cell utilisation of the core is 9.5% (7.2% in run 06).
6. Hold slack fell from +0.069 to +0.048 ns and setup from +6.95 to
   +6.02 ns; both still pass in all nine corners.
Not checked: comparison with run 08 (cloud run not yet recorded here), and
which drivers and macro pins the 186 nets connect (only the violating pin
positions were read).

Run 08 result (2026-11-15, Claude, cloud): flow ran to the end (05:54 to
06:50) and quit with deferred errors for antenna, max slew and max cap.
Reports: `../../reports/m6-l2/soc-08/`. Checked as L54 asks: KLayout DRC
log ends normally ("Total elapsed: 1372.760s"), report written at 06:48:17
(249 rules, 0 items); LVS "Circuits match uniquely."; no out-of-memory
line in dmesg.

| Item | Run 06 (4 x 4 grid) | Run 08 (band 908 um) | Run 08L (band 410 um) | Prediction for 08 |
|---|---:|---:|---:|---|
| Antenna nets after detailed routing | 178 | 174 | 186 | below 60: wrong |
| Antenna diodes | 2,819 | 2,125 | 2,479 | below 2,819: right |
| Max slew violations (max_ss) | 1,860 | 1,336 | 1,535 | below 1,200: wrong (close) |
| Max cap violations | 668 | 556 | 623 | below 400: wrong |
| Routed wire length (um) | 2,695,486 | 2,482,809 | 2,575,429 | - |
| Hold worst slack ns | +0.069 | +0.024 | +0.048 | positive: right |
| Setup worst slack ns | +6.95 | +7.12 | +6.02 | - |
| Routing DRC / KLayout DRC / LVS | 0 / 0 / pass | 0 / 0 / pass | 0 / 0 / pass | right |

Reading, with run 08L's (above):
1. The floorplan helps slew and cap by 15 to 30% and the wire length by
   8% (08) or 4.5% (08L), but not the antenna nets. The hypothesis behind
   runs 08/08L (long wires because the macro grid split the logic into
   channels) is not the main cause.
2. A second hypothesis, written in chat before checking (logic spread out
   because PL_TARGET_DENSITY_PCT 40 makes it fill about 1 mm2 across the
   band), is also wrong. In run 08's detailed placement 90% of the 22,558
   logic cells lie inside x 991 to 1,912 um and y 1,216 to 1,918 um, a
   block of about 920 x 700 um in the middle of the die.
3. What the long nets are: the 16 macros span 120 to 3,143 um in x
   (four 683 um macros per row), while the logic block is 920 um wide. The
   nets between the logic and the outer macro columns are 1 to 1.5 mm
   long. The worst antenna nets of run 08 are repeater nets (`wire*`,
   `load_slew*`, the buffers the repair puts on long wires) on met3 and
   the macro read-data nets `g_cpu_sram.u_cpu_ram.rdata[*]`; run 08L's
   reading (routes to the outer-row macro pins) agrees. The distance
   between logic and macros is set by the macro size and count, not by
   the placement settings tried so far.
4. The gap between GRT's antenna estimate and the real routes stays: GRT
   repair converges (896 found in the first iteration, 1,903 diodes), the
   check after detailed routing finds 174 nets.

Stopped after run 08 (no run 09 without Quân's decision). Options:
1. Antenna repair after detailed routing (the real lengths are known
   there). OpenLane 2.3.10 has no variable for it (only GRT_ANTENNA_* and
   heuristic insertion; checked in `resolved.json`), so it needs a custom
   step: OpenROAD `repair_antennas` on the routed design, then incremental
   detailed routing.
2. Move the macros closer to the logic: a ring of macros around a central
   logic block (macros on all four sides), so the farthest macro pin is
   nearer than 1.5 mm.
3. Accept and report: antenna, slew and cap are not clean on this die;
   criterion 10 (d) and (e) are not met at Level 2, with the measured
   numbers and causes. Level 1 (NNA alone) stays clean.

## T040 (2026-11-15, Codex, laptop)

Tag `soc-25mhz-T040`, 07:53:16–08:50:58 UTC (57 min 43 s).
**T040 technical criteria PASS; Gemini review unavailable, awaiting Claude.** `config-T040.json` is exactly run 08 plus the custom flow
name and two new post-DRT controls (four rounds, zero ratio margin).
NNA_PDK_ROOT=$HOME/m6-pdk, NNA_CTS_OVERLAY=0. No RTL, floorplan or GRT margin
changes. Magic DRC remains disabled, as in run 08.

The pinned image's OpenROAD accepts `repair_antennas` on detailed wires;
its Tcl checks `have_routes || have_detailed_routes`. The existing OpenLane
RepairAntennas step instead calls global_route before repair, so it is not
reused here. `flow_t040.py` inserts a custom step after DetailedRouting;
each round measures real antenna nets, repairs once, reruns detailed_route,
and measures again. There is no `detailed_route -incremental` option in
this binary. The repair updates guides for changed nets; the new step does
not promise that only changed nets are rerouted. All subsequent Classic
connectivity, extraction, timing, DRC and LVS checks remain.

Predictions saved before the run: fewer than 20 antenna nets (possibly 0),
fewer than 600 added diodes, routing/KLayout DRC 0, LVS unique match;
setup positive, hold at risk from the small +0.0244 ns run 08 margin.
Slew/cap expected to remain nonzero and may worsen with diode load.

Probe `soc-T040-probe1` reused only run 08L's detailed-routing ODB:
antenna 186 -> 4 -> 1 -> 1 -> 1, diodes 2479 -> 2864 (+385), each reroute
ended at routing DRC 0, exit 0. This probe did not run signoff. It exposed
a metric trap: GRT's antenna_diodes_count was 385 (new diodes in that
process), while the database total was 2864. Before the main run reaches
the custom step, the final metric was changed to publish the actual total.

Selected evidence: `../../reports/m6-l2/soc-T040/`; report
[`../../../AI/T040-BAOCAO.md`](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T040-BAOCAO.md). Source paths and exact OpenROAD-commit C++
excerpts are recorded with the evidence; C++ was fetched from upstream,
not claimed to be installed in the image.

Final main-run measurements: antenna 174 -> 2 -> 0,
diodes 2125 -> 2435 -> 2437 (+312); each reroute DRC 0. Post-RCX STA
completed all nine corners: setup +7.0180 ns, hold +0.02445 ns, no
setup/hold violations. Slew/cap 1351/560 (08: 1336/556).

| Item | Run 08 | T040 |
|---|---:|---:|
| Antenna nets / pins | 174 / 184 | 0 / 0 |
| Total diodes | 2125 | 2437 (+312, +14.7%) |
| Max slew / max cap violations | 1336 / 556 | 1351 / 560 |
| Setup worst slack ns | +7.1161 | +7.0180 |
| Hold worst slack ns | +0.024369 | +0.024447 |
| Routing DRC / KLayout DRC | 0 / 0 | 0 / 0 |
| LVS | unique match | unique match |

L54 evidence: KLayout log ends with `Writing report database` and
`Total elapsed: 1222.590s`; XML written at 08:45:02 UTC (39027 bytes),
249 rules, zero items, agrees with JSON. LVS report written 08:50:58,
ends `Final result: Circuits match uniquely.` and log ends `LVS Done.`.
Supervisor saved the original flow exit **2**, then finish time and dmesg;
no new OOM/kill. Flow reached manufacturability; deferred failures are
max slew/max cap in all nine corners. Collector exit **0** certifies only
the requested T040 technical criteria. It also rejects a missing STA
corner and an empty KLayout rule report in negative checks.

Prediction: antenna below 20, added diodes below 600, DRC/LVS and timing
pass were all met; slew/cap remain nonzero and rise slightly as expected.
The measured repair fixes the gap between GRT estimation and final wires;
it does not close all Level 2 electrical criteria. Macro TT-only timing,
Magic DRC disabled, and the KLayout SRAM rule exclusions still apply.
Two Gemini review attempts through 9router produced no tool calls, only
reconnects; both were stopped after more than ten minutes (143).
`AI/T040-RASOAT.md` records that review is still missing, without claiming
Codex's checks were Gemini's review.

## T041 (2026-11-15, Codex, laptop)

Prediction written **2026-11-15T08:26:14.222270+00:00**, before either T041 run.
Reassigned from Gemini to Codex (`cx/gpt-6.1-sol`) by Quan because
9router returns 403/404 for every Antigravity account. No existing T041
run or configuration was present; T040 is still running signoff, so T041
will wait for it to finish before launching any OpenLane flow.

`config-T041.json` copies run 08 exactly except DIE_AREA and the 16 macro
locations/orientations. Die: 3100 x 2940 um (08: 3300 x 3100). Four macros
on each side; CPU banks 0-3 bottom, 4-7 left; tensor banks 0-3 top, 4-7
right. Bottom/top x = 119.60, 842.72, 1565.84, 2288.96 um; bottom y =
119.68, top y = 2404.48. Left/right x = 119.60/2288.96; side y = 576.64,
1033.60, 1490.56, 1947.52. Each macro remains 683.10 x 416.54 um.
The centre opening is 1486.26 x 1868.26 um; the 920 x 700 um logic
cluster measured in 08 fits inside it. Macro-to-macro gaps are at least
40.02 um; x is on 0.46 um grid, y on 2.72 um grid.

Orientations by quadrant: bottom-left S, bottom-right FS, top-left FN,
top-right N. Actual LEF confirms data/address/wmask on the original
bottom edge and clk0/csb0 on the left edge; the mirrors turn both edges
towards the die centre. No 90-degree rotations, PDN or repair-setting
changes. `check_t041.py` checks field scope, all bounds, grid, every pair
of rectangles and both port0 edge normals.

Prediction relative to run 08: routed wire length < 2,300,000 um
(08: 2,482,809); antenna nets < 150 (174), total diodes < 2,125, max_ss
slew < 1,336 and worst-corner cap < 556. Setup and hold remain positive
in all nine corners; routing DRC and KLayout DRC stay 0, LVS matches.
The 208 macro addr0/wmask0 transition violations should remain. Risks:
40 um gaps may concentrate routing or PDN access; bank groups on adjacent
sides may spread CPU/NNA logic; the clock root still has a long input
wire; 08 has only +0.0244 ns hold slack. GRT-vs-detailed antenna mismatch
is untouched, so a smaller floorplan may still leave many antenna nets.

Planned one-use tags: `probe-T041` to OpenROAD.GeneratePDN, then
`soc-25mhz-T041` full Classic flow. Both use
NNA_CONFIG=openlane/soc/config-T041.json, NNA_PDK_ROOT=$HOME/m6-pdk,
NNA_CTS_OVERLAY=0 and the pinned OpenLane 2.3.10 image. Store real exits
and completion evidence per L54. Magic DRC remains disabled as in 08.

T041 probe result: `probe-T041` ran 08:51:07–08:52:37 UTC, exit 0.
T040 had finished at 08:50:58 UTC; no overlap. All 16 macro locations and
orientations in the generated DEF match the config. VPWR/VGND are connected;
both PDN grid-error reports are empty. Full `soc-25mhz-T041` started
08:52:37 UTC after the probe exited. Both tags are now consumed.

T041 first full run **failed**: exit 2, finished 09:06:07 UTC. Global
routing stopped at step 34 with GRT-0118 (congestion too high), after
50 congestion iterations plus extra iterations. Runtime of failed GRT:
7m48s; peak 699 MiB; no completed detailed routing, antenna repair,
post-route STA, DRC or LVS. Do not use pre-route metrics as signoff.
Evidence is in `soc-T041/attempt-a/`.

T041b prediction written **2026-11-15T09:09:30.585053+00:00**, before rerun. The 40 um
channels are a suspect, particularly the opposing port0 data edges of
the two middle side macros, which face each other. This is a hypothesis,
not a proven attribution. `config-T041b.json` keeps all T041 orientations
and widens x spacing to 97.06 um (run 08 pitch) and y spacing to
100.26 um. Die 3300 x 3240 um; central opening 1657.38 x 2167.46 um.
Only DIE_AREA and macro locations differ from run 08. Expect GRT to
finish with zero overflow, routing/KLayout DRC 0 and LVS match;
wire length now <2,482,809 um, antenna <174, diode <2,125,
slew <1,336, cap <556, setup/hold positive in all nine corners.
The initial <2.30 m prediction is retained as the original target;
wider channels weaken the shortening argument. Tags `probe-T041b`
and `soc-25mhz-T041b` are new, one-use tags. No flow relaxation
and no change to density, PDN, GRT margin, or electrical constraints.

T041b probe result: `probe-T041b` 09:10:06–09:11:36 UTC, exit 0;
PDN VPWR/VGND connected, both grid-error reports empty, DEF locations and
orientations match all 16 macros. Full `soc-25mhz-T041b` started
09:11:36 UTC. These two tags are consumed as well.

T041b final result: flow ran to the end, 09:11:36–10:07:06 UTC (supervisor
completion), exit 2 for deferred antenna/max-slew/max-cap errors. Reports:
`../../reports/m6-l2/soc-T041/`. Classic flow unchanged; Magic DRC off.

| Item | Run 08 | T041b | Prediction |
|---|---:|---:|---|
| Antenna nets / pins | 174 / 184 | 137 / 148 | lower: right, still nonzero |
| Antenna diodes | 2125 | 2431 | lower: wrong |
| Max slew (max_ss) | 1336 | 1514 | lower: wrong |
| Max cap (all corners / max_ss) | 556 / 556 | 619 / 619 | lower: wrong |
| Routed wire length um | 2482809 | 2709981 | lower: wrong, +9.15% |
| Longest routed net um | 3065.89 | 3114.58 | not shorter |
| Hold worst slack ns | +0.024369 | +0.083875 | positive: right |
| Setup worst slack ns | +7.116054 | +6.143434 | positive: right |
| Routing DRC / KLayout DRC / LVS differences | 0 / 0 / 0 | 0 / 0 / 0 | right |

Completion evidence per L54: KLayout log contains "Writing report database"
and "Total elapsed: 1377.770s", step state_out exists, report written
10:00:14 UTC after step start; 249 rule names, zero XML items and zero
summed JSON errors. Netgen log ends "LVS Done.", report says "Final result:
Circuits match uniquely." All nine STA corners have reports and zero
setup/hold violations. Supervisor saved exit/finished and kernel logs;
no new OOM event, no kernel-log rotation. Collector exit 0 means evidence
collected; `physical_clean` is false. Final macro DEF still matches config.

Reading:
1. PDN success and a legal 40 um minimum gap did not imply routability.
   The first full run stopped at GRT-0118; opening the channels to about
   97-100 um let GRT finish in 32.975s with zero total overflow. The narrow
   opposing pin edges are a suspect; no congestion heatmap was analysed
   to isolate the exact bottleneck, and both x/y spacings changed.
2. The ring tried here reduces antenna nets by 21.26%, but does not
   support the shorter-wire hypothesis: total length increases 9.15%,
   maximum net length also increases; diodes +14.40%, slew +13.32%, cap
   +11.33%. The wider ring also has 4.52% more die area than 08. This is
   not evidence that every possible ring arrangement fails.
3. GRT repair first found 993 violations and inserted 2106 diodes; total
   2431. Its last internal iteration reports 1 violation, but the check
   after global-routing again reports 114 nets/127 pins; after detailed
   routing 137/148. Keep these three measurement points separate.
4. Max_ss slew classifications (08 -> T041b): macro pins 506 -> 474,
   diode pins 505 -> 521, other cell pins 324 -> 518, port 1 -> 1.
   The 208 addr0/wmask0 pins remain. Worst pin clkbuf_0_clk/A falls only
   2.927 -> 2.812 ns against 0.75 ns. Electrical failures cannot all be
   attributed to the macros or to diode count alone.
5. Physical signoff remains FAIL. Timing, routing DRC, KLayout DRC and
   LVS pass within the same macro TT timing library and KLayout rule
   exclusions as 08. No RTL, firmware, repair controls or default config
   changed. No further run opened; Claude final review pending.

## T042 — phân loại T040 và sửa slew/cap (2026-11-15)

### Trước lượt a — 2026-11-15T11:08:11.004189+00:00

Claude D1: giữ nguyên floorplan/khuôn/macro suốt T042. Phân loại và giả
thuyết này phải được commit trước lượt OpenLane đầu; không chờ duyệt lại.
Nền T040 đã đối chiếu 55 hash, collector kiểm lại hoàn tất mã 0; flow gốc
2 chỉ deferred slew/cap. Bằng chứng phân loại: `../../reports/m6-l2/soc-T042/baseline/`.

Số hàng khớp metric cả 18 bảng. Slew thô/ngoài ngoại lệ max_ss =
1.351/1.143; cap = 560. Hợp chín góc: 1.351 chân slew/533 net,
560 chân cap/560 net; không cộng số góc. Ngoại lệ giao theo đúng 208 tên.
Nhóm khác chiếm 849/1.351 chân slew (62,84%), có diode 766/1.351
(56,70%, dấu độc lập). Nhiều chân nhất là các net rdata sau mux: dây
1,4–1,6 mm, 12–20 diode/net. Cap tới macro 265/560 net, khác 236/560.
Có 994 chân slew ngoài ngoại lệ trên 267 net không phải clock dài >600 µm
và 501/560 net cap cùng điều kiện. D1 cho phép thử bộ đệm vì chạm nhóm chính.

Tag mới dự kiến `soc-25mhz-T042-a`, cha `soc-25mhz-T040`. Config riêng
`config-T042-a.json` chỉ thêm **GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH: 0 → 600 µm**;
không đổi flow T040, antenna tối đa 4 vòng/margin 0, timing repair hay CTS.
Tra đúng image ghim: openroad.py:2200–2236 và repair_design_postgrt.tcl:15–58
trong `image-source-excerpts.txt`. Biến đi thẳng tới repair_design; 0 của
nền tự chọn 6.335 µm (log RSZ-0058). Giả thuyết: ngưỡng 600 chia net dữ liệu
dài, hạ tải dây/diode tập trung trước các bước antenna và timing GRT;
chưa biết hiệu quả giữ được sau RCX và sửa antenna trên dây thật.

Dự đoán ghi trước, áp dụng cho **cả chín góc**:

| Đại lượng | Dự đoán a |
|---|---:|
| Slew ngoài 208 ngoại lệ theo tên | ≤1.000 chân/góc |
| Cap (không có ngoại lệ) | ≤450 chân/góc |
| Net dài mục tiêu còn vi phạm slew / cap | ≤220 / ≤400 net (nhóm tương ứng, so 267/501 của T040) |
| Slew ngoài ngoại lệ tệ nhất | ≤3,10 ns (clock vẫn có thể xấu nhất) |
| Cap tệ nhất | ≤0,49 pF (clock chưa được chữa) |
| Setup nhỏ nhất / hold nhỏ nhất | ≥+6,0 / ≥+0,010 ns; 0 đường vi phạm |
| Tổng diode cuối DB | ≤2.600 |
| Tổng buffer __buf_*/__clkbuf_* tăng so T040 | +200 đến +1.500 (nền 6.599) |
| Antenna net/pin, routing/KLayout DRC, LVS khác biệt | 0/0, 0/0, 0 và khớp duy nhất |

Không đổi clock nên không có dự đoán thay đổi latency. Nền max_ss rise:
gốc input 2,143755 ns, output 3,250707 ns trên đường hold được xuất;
lá 6,050095–7,462473 ns trong clock.rpt. Clock gốc và leaf cap còn lỗi
có thể khiến (e) vẫn không đạt. Chưa có ứng viên sạch để kiểm Magic bổ sung.

Lệnh: `NNA_PDK_ROOT=$HOME/m6-pdk NNA_CTS_OVERLAY=0 NNA_T042_CONFIG=openlane/soc/config-T042-a.json bash SoC/openlane/soc/run_t042.sh --run-tag soc-25mhz-T042-a --condensed`.
Supervisor `supervise_t042.py a` lưu hash, HEAD, lệnh, giờ, kernel và exit
gốc trước collector. Một flow một thời điểm, 4 jobs, image digest và PDK như T040.

Làm rõ cách chấm target theo rà độc lập, ghi **2026-11-15T11:26:02.307879+00:00**, trước RCX a:
giữ nguyên prediction cũ. Tập gốc 267/501 net được theo qua nguồn chức năng
và các tải gốc, xuyên qua buffer/inverter/delay; bất kỳ đoạn trên đường còn
lỗi thì target chưa sạch (phép đếm bảo thủ). Không dùng diode làm điểm
neo, không coi net ngắn đi là hết lỗi; mất điểm neo ghi UNMAPPED và chưa
chấm prediction đó. Script chỉ đọc ODB: `trace_t042_targets.py`.

### Dự đoán trước lượt b — 2026-11-15T11:48:31.255213+00:00

Lượt a đã hoàn tất STA chín góc (stage 53); DRC/LVS và mã flow còn chờ.
Chỉ chạy b sau khi a kết thúc, đủ bằng chứng và giữ (b)–(d) cùng KLayout.
Kết quả STA a: slew thô/ngoài ngoại lệ max_ss 804/596, cap 377;
setupmin+6,917584922904446 ns, holdmin+0,03506572909069734 ns.
Diode DB sau reroute 1843; buffer 7337, tăng 738 so với T040 (đúng bằng
881−143 buffer thêm tại bước 36). Đây là đo tại các bước đã xong,
chưa gọi toàn flow đạt. Cả 267/501 target T040 truy được qua nguồn/tải;
a còn 155/337 target có lỗi trên đường chức năng, không phải chỉ đếm tên net cũ.

Tag mới `soc-25mhz-T042-b`; cha a; config `config-T042-b.json` chỉ đổi
**GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH: 600→300 µm**. So T040 vẫn chỉ một
biến 0→300; mọi cấu hình/flow/SDC/floorplan/clock giữ nguyên. A đã chứng
minh giảm ngưỡng có tác dụng, nhưng chưa sạch. Tại max_ss của a, 529/584
chân slew không clock ngoài ngoại lệ (196 net) và 312/368 net cap không
clock còn có dây >300 µm. Macro output cap 56 chân có limit 0,02756 pF,
nhiều net ngắn hơn 300 µm; không hứa biến này chữa được nhóm ấy.

Dự đoán b, áp dụng cho cả 9 góc; không sửa lại prediction a:

| Đại lượng | Dự đoán b |
|---|---:|
| Slew ngoài ngoại lệ theo tên | ≤450 chân/góc |
| Cap | ≤250 chân/góc |
| Target T040 còn lỗi, truy bảo thủ như a | ≤120/267 slew; ≤230/501 cap |
| Slew ngoài ngoại lệ tệ nhất / cap tệ nhất | ≤3,10 ns / ≤0,49 pF |
| Setupmin / holdmin | ≥+6,0 / ≥+0,010 ns; 0 path vi phạm từng góc |
| Diode tổng DB cuối | ≤2.000 |
| Buffer __buf_*/__clkbuf_* thêm so a 7337 | +200 đến +1.500 |
| Antenna net/pin; routing/KLayout DRC; LVS khác biệt | 0/0; 0/0; 0 và khớp duy nhất |

Giữ CTS và biên timing GRT như nền; không có dự đoán đổi latency clock.
Biến chèn buffer ở stage 36, trước diode GRT và hold repair stage 39;
repair timing dùng nom_tt/nom_ss/nom_ff và RC ước lượng GRT, không phải
RCX cuối. Clock/capmacro có thể vẫn khiến (e) không đạt. Nếu b âm timing
thì giữ riêng để phân tích, không chọn nó thay a/T040. Không có thay đổi
hold dự phòng trong cùng lượt. B vẫn tính một trong tối đa 4 full flow.

Lệnh thực tế dự kiến: `NNA_PDK_ROOT=$HOME/m6-pdk NNA_CTS_OVERLAY=0 NNA_T042_CONFIG=openlane/soc/config-T042-b.json bash SoC/openlane/soc/run_t042.sh --run-tag soc-25mhz-T042-b --condensed`;
supervisor `python3 SoC/openlane/soc/supervise_t042.py b`.


### Kết quả a và STA b — tiếp nhận 2026-11-15T13:00:33.437955+00:00

A hoàn tất 11:08:43–12:15:14 UTC, flow exit 2 chỉ deferred slew/cap;
collector T042 exit 1 vì điện chưa sạch và Magic chưa kiểm, không phải
lỗi thu dữ liệu. KLayout 249 rule/0 item, LVS khớp duy nhất/0 khác biệt,
antenna 0 net/0 pin, routing DRC 0, không OOM mới theo kernel trước/sau.
Đạt (b)–(d), (a) chưa đủ Magic, (e) không đạt. Chín góc được kiểm lại từ
STA cuối; giữ nguyên bảng prediction cũ. `attempt-a/prediction-comparison.json`:
tất cả chặn đã dự đoán đều đúng: slew ngoài ngoại lệ max 596, cap max 377,
target 155/267 và 337/501 (unmapped=0), slew tệ nhất 2,810391 ns,
cap 0,457316 pF, setupmin +6,917584922904446 ns, holdmin
+0,03506572909069734 ns, diode 1843, buffer 7337 (+738 so T040).
Đạt prediction không có nghĩa đạt tiêu chí điện về 0.

B do Quân khởi chạy bằng supervisor lúc 12:22:58 UTC từ HEAD bdb2353;
đã tiêu lượt 2/4. Lúc tiếp nhận b còn chạy, không có exit/finished; không
chạy lại tag. STA stage53 sau RCX đã xong: slew ngoài ngoại lệ max 393,
cap max 298; setupmin +5,3563164308904465 ns và holdmin
+0,02477440545057348 ns (nom_ff), 0 path vi phạm cả chín góc. Diode DB
2640, buffer 9293 (+1956 so a). Target T040 còn 71/267 slew và 237/501 cap,
unmapped=0; đã kiểm master/chức năng chân neo và parity inverter.
Prediction b đúng slew, target slew và hold; sai cap ≤250, target cap
≤230, setup ≥6 ns, diode ≤2000 và buffer tăng ≤1500. Chưa chấm các kiểm
cuối khi flow chưa xong; bảng cuối sẽ bổ sung sau collector.

### Dự đoán trước lượt c — 2026-11-15T13:00:33.437955+00:00

**Chỉ chạy sau khi b hoàn tất và đủ bằng chứng timing/antenna/DRC/LVS.**
Tag mới chưa dùng `soc-25mhz-T042-c`, cha b. Config `config-T042-c.json`
chỉ đổi **GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH: 300→150 µm**; so T040 vẫn
chỉ một biến 0→150. Giữ nguyên floorplan, macro, 40 ns, SDC, flow antenna
4 vòng/margin 0, CTS và timing repair. Không sửa script/config đang chạy.

Đo trên snapshot cuối b ở max_ss: 383 chân slew ngoài ngoại lệ không
clock, trong đó 375 chân/115 net có tổng dây >150 µm; cap không clock
288 net, 259 net >150 µm. Net dữ liệu còn chiếm nhiều: 280 slew trên nhóm
khác và 103 tới macro; cap 128 khác, 107 tới macro, 53 từ macro, 10 clock.
Không dùng riêng tổng chiều dài net để hứa mọi nhánh dài >150 µm hoặc
sẽ được buffer đúng vị trí. B đã giảm 596→393 slew, 377→298 cap so a,
nhưng số diode/buffer tăng và setup giảm; c kiểm tiếp giả thuyết chia dây
trong nhóm còn sửa được. Clock và macro output cap có thể vẫn lỗi;
chưa có cơ sở thêm ngoại lệ hoặc kết luận chỉ còn hai nhóm ấy.

| Đại lượng (chặn áp dụng cả chín góc) | Dự đoán c |
|---|---:|
| Slew ngoài ngoại lệ theo tên | ≤280 chân/góc |
| Cap, không miễn | ≤220 chân/góc |
| Target T040 còn lỗi, truy bảo thủ | ≤55/267 slew; ≤190/501 cap |
| Slew ngoài ngoại lệ tệ nhất / cap tệ nhất | ≤3,10 ns / ≤0,49 pF |
| Setupmin / holdmin; đường vi phạm | ≥+3,0 / ≥+0,005 ns; 0 từng góc |
| Diode tổng DB cuối | ≤4.000 |
| Buffer __buf_*/__clkbuf_* tăng so b 9293 | +1.000 đến +4.500 |
| Antenna net/pin; routing/KLayout DRC; LVS khác biệt | 0/0; 0/0; 0 và khớp duy nhất |

Biến đã tra trong `image-source-excerpts.txt`: stage36 repair_design
nhận -max_wire_length, ký sinh ước lượng GRT; sau đó diode GRT và sửa
hold stage39, rồi DRT/sửa antenna/RCX. Không đổi biên hold cùng lượt.
Nếu c timing âm, giữ b/a để quay về, chỉ xét lượt d cứu hold khi snapshot
trước/sau giải thích được nguồn lỗi; không lén repair thêm. Không đổi
clock nên không dự đoán latency mới; vẫn lưu clock/input/macro query.

Lệnh dự kiến: `python3 SoC/openlane/soc/supervise_t042.py c` (4 jobs,
image ghim, overlay 0, PDK ~/m6-pdk). Supervisor kiểm tag và không có
flow OpenLane khác trước khi chạy, ghi hash/HEAD/exit gốc trước collector.


### B hoàn tất và chấm dự đoán — 2026-11-15T13:35:12.040010+00:00

B chạy 12:22:58.885185–13:32:09.271100 UTC, flow exit 2; toàn bộ deferred
errors chỉ max slew/max cap, không còn dòng lỗi chưa phân loại. Collector
T042 exit 1 vì (e) không đạt và (a) chưa kiểm Magic, không phải thiếu hồ sơ.
Antenna cuối 0 net/0 pin, routing DRC 0; KLayout 249 rule/0 item,
Total elapsed 1351,570 s; LVS khớp duy nhất, 0 khác biệt, có LVS Done.
Log kernel trước/sau nối tiếp, không OOM mới. STA metric cuối trùng stage53
cả chín góc; số path setup/hold vi phạm và số path thực xuất đều 0.
Đạt (b)–(d) và KLayout, (a) chưa đủ Magic, (e) không đạt.

Giữ nguyên prediction b. So với chặn cả chín góc: slew 393≤450 ĐÚNG;
cap 298>250 SAI; target slew 71≤120 ĐÚNG, target cap 237>230 SAI;
slew tệ nhất 2,579788≤3,10 ns ĐÚNG, cap 0,484970≤0,49 pF ĐÚNG;
setupmin 5,3563164308904465<6 ns SAI; holdmin
0,02477440545057348≥0,010 ns ĐÚNG; diode 2640>2000 SAI;
buffer tăng 1956>1500 so a SAI; antenna/DRC/LVS đúng các số 0 đã hứa.
Chi tiết máy đọc: attempt-b/prediction-comparison.json. Các dự đoán sai
không biến timing dương thành âm; ngược lại, điện vẫn chưa về 0.

Resolved A→B chỉ khác đúng ngưỡng 600→300. Nguồn flow/RTL/SDC/floorplan
không đổi; hai file collector/target-trace được sửa sau giờ b bắt đầu chỉ
phục vụ thu/đối chiếu, không phải script mà flow gọi để sửa thiết kế.
Lưu phiên bản nguồn collector theo SHA riêng từng lần thu, không giả định
hash lúc chạy flow phải bằng hash công cụ phân tích được bổ sung sau đó.
B được giữ làm phương án quay về có timing/signoff đạt các phần đã kiểm;
chưa dùng nó để báo đạt T042. Đủ điều kiện chạy c theo prediction đã ghi
trước đó; tag c vẫn chưa dùng tại mốc chấm này.


### STA c và dự đoán trước lượt d — 2026-11-15T14:12:39.809811+00:00

C đã hoàn tất STA stage53 sau RCX, nhưng signoff toàn flow còn chạy.
Max_ss: slew 537 thô/329 ngoài ngoại lệ, cap 269; setupmin
+0,2345359528528236 ns (max_ss), holdmin +0,012309709155976236 ns (max_ff).
Cả chín góc 0 setup/hold path vi phạm. Diode DB 2641, buffer 15182
(+5889 so b), stage36 chèn 8776 buffer so 2836 của b. Target T040 còn
18/267 slew và 222/501 cap, unmapped=0 và không đổi chức năng/parity neo.
Slew/cap giảm so b 393/298 nhưng setup giảm 5,121780478037623 ns;
không hạ tiếp ngưỡng dây vì chưa có bằng chứng giữ timing cho 75 µm.
C vẫn còn 318 chân slew nhóm khác, 2 tới macro, 9 clock tại max_ss;
cap 224 khác, 36 từ macro, 9 clock. Target cũ sạch không có nghĩa mọi
lỗi mới đều sạch; không đề nghị ngoại lệ để bỏ các lỗi cell thường/diode.

**Chỉ chạy d sau khi c kết thúc và được thu/giải thích đầy đủ; chạy tuần tự.**
Tag mới chưa dùng `soc-25mhz-T042-d`, lượt thứ 4/4. **Cha là b, không phải c**:
chọn b để thử clock với setupmin +5,3563164308904465 ns thay vì +0,234536
của c. Giữ GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH=300 µm của b.
Config `config-T042-d.json` chỉ thêm **CTS_CLK_MAX_WIRE_LENGTH: 0→1000 µm**
so b. So T040 có hai thay đổi tích lũy: maxwire dữ liệu 0→300 từ b và
clock 0→1000 ở d; không sửa đồng thời hai biến trong lượt d.

Tra thật trong image ghim: steps/openroad.py:2033–2039 khai báo µm;
cts.tcl:60–65 gọi repair_clock_nets -max_wire_length sau tạo cây clock
và trước các bước sửa timing. Bản trích/hash ở timing-repair-image-source.txt
và image-source-excerpts.txt. Không đổi cổng clk, chu kỳ 40 ns, SDC,
giới hạn thư viện, floorplan/macro, biên hold/setup hoặc antenna.

Cơ sở: B clock gốc max_ss slew clkbuf_0_clk/A 2,579788/0,75 ns, clk
có tổng dây 3044,3 µm; clock lá clknet_6_0__leaf_clk cap
0,484892/0,2 pF, 3174,51 µm và 8 tải. Sửa dữ liệu 600→300→150
chưa chữa clock; cần thử đúng biến gọi repair_clock_nets. Không lặp 200 µm
đã thất bại ở L52: 1000 là khoảng lớn gấp 5, nhằm ít tầng đệm hơn, không
hứa latency hay skew bằng nền. B max_ss trên đường hold đầu: gốc input/
output 1,859887/2,897232 ns; latency lá rise max 7,157719 ns. Query B
input holdmin +3,785827398 ns và macro +0,464979410 ns. Các biên này hỗ
trợ thử có kiểm, không chứng minh clock mới chắc giữ hold. GRT hold repair
0,05 ns vẫn bật, dùng nom_tt/ss/ff và RC GRT ước lượng; không là bộ cứu
hold sau DRT. Nếu d âm timing, giữ nguyên lỗi và quay về b/c đủ signoff;
không có lượt thứ 5, không thêm repair ngoài flow để cứu.

| Đại lượng (chặn cả chín góc trừ latency ghi phạm vi riêng) | Dự đoán d |
|---|---:|
| Slew ngoài ngoại lệ / cap toàn thiết kế | ≤450 / ≤300 chân/góc |
| Target T040 còn lỗi, truy bảo thủ | ≤90/267 slew; ≤250/501 cap |
| Slew ngoài ngoại lệ tệ nhất / cap tệ nhất | ≤1,50 ns / ≤0,35 pF |
| Clock: slew ngoài ngoại lệ / cap | ≤3 / ≤3 chân/góc |
| Setupmin / holdmin; đường vi phạm | ≥+3,0 / ≥+0,005 ns; 0 từng góc |
| Input holdmin / macro holdmin, query riêng | ≥+1,0 / ≥0 ns |
| Diode tổng DB cuối | ≤3.000 |
| Buffer __buf_*/__clkbuf_* chênh so b 9293 | −300 đến +800 |
| Clock max_ss: gốc input/output trên đường hold đầu | ≤4,0 / ≤5,0 ns |
| Clock max_ss: latency lá rise max trong clock.rpt | ≤9,5 ns |
| Antenna net/pin; routing/KLayout DRC; LVS khác biệt | 0/0; 0/0; 0 và khớp duy nhất |

Khoảng buffer dự báo gồm ảnh hưởng gián tiếp lên sửa dữ liệu và timing,
không giả định delta tổng bằng riêng số repeater clock mới. Latency gốc
chỉ chấm đúng đường được xuất, không gọi là mọi latency của clock.
Đo cả chín góc và các path input/macro sau RCX, lưu tên chân/net clock
thực tế kể cả net đổi tên sau buffer. Không lấy việc giảm clock để suy
mọi lỗi dữ liệu của b hoặc c đã được chữa.

Lệnh dự kiến: `python3 SoC/openlane/soc/supervise_t042.py d`; supervisor
lưu HEAD/SHA/input/exit thật, 4 jobs, image ghim/PDK/overlay như T040.
Đây là lượt cuối trong ngân sách T042; không chạy khi còn flow khác.


### C hoàn tất và chấm prediction — 2026-11-15T14:41:42.584598+00:00

C chạy 13:35:47.249686–14:39:14.506359 UTC, flow exit 2 chỉ deferred
slew/cap; collector T042 exit 1 vì (e) không đạt và Magic chưa kiểm,
không phải thiếu bằng chứng. Antenna cuối 0 net/0 pin, routing DRC 0,
KLayout 249 rule/0 item với Total elapsed 1316,350 s, LVS khớp duy nhất/
0 khác biệt và LVS Done. Kernel trước/sau nối tiếp, không OOM mới.
STA cuối đủ chín góc, 0 path setup/hold vi phạm khớp số path thực xuất.
C giữ (b)–(d) và KLayout; (a) chưa đủ Magic, (e) không đạt.

Chấm nguyên prediction c: slew 329>280 SAI; cap 269>220 SAI;
target slew 18≤55 ĐÚNG, target cap 222>190 SAI; worst slew
2,710904≤3,10 ns và cap0,474844≤0,49 pF ĐÚNG; setupmin
0,2345359528528236<3 ns SAI; holdmin 0,012309709155976236≥0,005 ns ĐÚNG;
diode 2641≤4000 ĐÚNG; buffer tăng 5889>4500 SAI; antenna/DRC/LVS đúng
các số 0 đã hứa. Chi tiết: attempt-c/prediction-comparison.json.
So T040 holdmin giảm 0,012136958448458838 ns; không làm tròn thành 0
hoặc lấy input holdmin +4,927 ns để thay worst hold toàn thiết kế.

C cap output macro còn 36 chân (b 53), nên không khẳng định biến dữ liệu
hoàn toàn không chạm output macro. Tuy nhiên còn 224 driver cell thường
và 318 chân slew nhóm khác ở max_ss; không có cơ sở thêm riêng ngoại lệ
clock gốc/output macro rồi coi đạt toàn thiết kế. Danh sách chính xác
chân/limit/actual/góc có trong CSV chọn riêng và macro-output-cap-pins.txt.
Floorplan-check trên DEF cuối T040/A/B/C khớp toàn bộ 16 macro FIXED,
tọa độ/hướng và khuôn 3300×3100 µm; nguồn RTL/firmware/SDC/SPEC không đổi.

D đã có cấu hình/prediction trước chạy, cha b để có biên setup rộng hơn;
chỉ đổi CTS_CLK_MAX_WIRE_LENGTH 0→1000, giữ ngưỡng dữ liệu 300. Tới mốc
này chưa dùng tag d, ngân sách 3/4. Không mở lượt thứ 5 dù d không đạt.


### D hoàn tất; dừng T042 — 2026-11-15T15:51:41.387630+00:00

D chạy 14:42:48.555058–15:44:29.071958 UTC, mã flow gốc 2; chỉ deferred
max slew/max cap, không có dòng deferred khác. Collector T042 exit 1 vì
(e) chưa đạt và (a) còn thiếu Magic. Kernel trước/sau exit0, nối tiếp,
không OOM mới. Antenna sau reroute cuối 0 net/0 pin, routing DRC 0;
KLayout đủ 249 rule/0 item, Total elapsed 1325,190 s; LVS khớp duy nhất,
0 khác biệt, có LVS Done. Metric STA cuối trùng stage53 đủ 9 góc, số path
setup/hold vi phạm và thực xuất đều 0. Không mượn signoff của b/c.

D: slew 559 thô/351 ngoài 208 ngoại lệ ở max_ss, cap 284; setupmin
+4,99206379252862 ns tại max_ss (CPU bank[4]→_39703_), holdmin
+0,030384362552664818 ns tại max_ff (_39529_→_39400_), hơn T040
+0,005937694948229745 ns. Diode 2499; buffer 9304 (+11 so b).
Target cố định T040 còn 70/267 slew, 233/501 cap, unmapped 0; không đổi neo/
hướng/parity. Query input holdmin +4,443036079 ns, macro +0,449871719 ns.

Chấm prediction d: mọi chặn đã ghi đúng, **trừ clock cap 4>3 chân/góc**.
Cụ thể slew 351≤450, cap 284≤300, target 70≤90/233≤250, slew tệ nhất
1,247115≤1,50ns, cap 0,286196≤0,35pF, setup≥3/hold≥0,005ns,
diode≤3000, buffer+11 nằm [-300,+800], clock slew1≤3; input≥1/macro≥0ns;
root input/output 1,836006/2,282589≤4/5ns, leaf rise max 6,461084≤9,5ns;
antenna/DRC/LVS đạt số 0 đã hứa. Xem prediction-comparison.json nguyên vẹn.

**KẾT QUẢ: KHÔNG ĐẠT. Dùng đủ 4/4 lượt; không chạy lượt thứ 5.**
Chọn d làm bản bàn giao: giữ (b)–(d) và KLayout, clock gốc sạch, biên
setup/hold lớn hơn c, ít hơn 5878 buffer và 142 diode, không còn nhóm vượt
>2 lần ngoài ngoại lệ. C giữ làm phương án ít chân lỗi hơn (329/269 so
351/284); không nói d tốt hơn c về mọi đại lượng. Cấu hình mặc định, RTL,
firmware, SDC, SPEC và floorplan không đổi. selected.json ghi rõ lựa chọn/
GDS fingerprint; selected-config.json trùng input d, không đổi config nền.

(a) chưa kiểm đủ: Magic ngoài macro chưa chạy trên GDS này, không dùng
06L thay. (e) không đạt cả mục tiêu về 0; còn lỗi driver cell thường/diode,
không chỉ clock/output macro. Clock còn 1 slew và 4 cap trên các chân cụ thể
đã ghi BAOCAO/CSV; macro output còn 51 cap, Liberty limit 0,02756 pF.
Thêm riêng ngoại lệ clock gốc hoặc cap macro không đủ đạt; không tự sửa SPEC.
Giới hạn TT-only macro/năm rule SRAM bị loại/Magic không kết luận bên
trong macro vẫn giữ. Không báo đóng T042 hoặc Level 2; chờ tài khoản còn
lại rà độc lập cuối, Claude duyệt cuối. Không push.


### Làm rõ giao ngoại lệ ở kiểm cuối

Tập đủ điều kiện ngoại lệ vẫn đúng 208 tên addr0/wmask0 và chỉ slew.
C ở nom_ff và min_ff chỉ có 207 tên trong bảng slew vi phạm: chân
`g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/addr0[2]` (xem danh sách thực
trong exception-intersections.json) không được tự động tính là một lỗi
đã miễn nếu không có hàng vi phạm. Mỗi góc ấy raw 210, giao 207, ngoài
ngoại lệ 3; không phải 210−208=2. Collector/CSV/corner table đã dùng giao
theo tên và có đúng số 3 trước khi kiểm cuối; không sửa các số kết quả.
Lệnh tự kiểm cuối ban đầu giả định mọi góc luôn giao 208 nên assert dừng;
đã thay bằng so đúng tập tên thực và lưu số giao từng góc. A/B/D thực tế
giao 208 ở cả chín góc. Cap không có ngoại lệ ở bất kỳ góc nào.


## T043 — sửa điện sau DRT theo D1–D3 (2026-11-17T17:32:54.298566+00:00)

### Mốc phân loại và prediction trước probe đầu

HEAD nền `582d888a91f2c4b599e53c22b0e87ef3cb975eb0`; nhánh
`claude/keen-ptolemy-87e1d3`. Phần này cùng script/CSV/nguồn được commit
riêng trước started; invocation của supervisor sẽ lưu HEAD commit đó và
giờ chạy thật. Chưa mở tag T043 ở thời điểm ghi prediction.

Phân loại lại d khớp chín checks/metric, đã kiểm L54/L55: d flow2 chỉ
slew/cap; KLayout đủ249 rule/0 item/Total elapsed, LVS unique/0 khác biệt/
LVS Done, antenna cuối0/0, routing0, kernel trước/sau không OOM mới.
Magic trên GDS d chưa kiểm. Snapshot STA51 SHA b153190a…fd3200, snapshot
probe42 SHA0ff64527…64cd4, ba SPEF52 lấy đúng state_in53. Selected/config/
GDS và raw-report SHA đã đối chiếu. Không lấy c/T040 thay d.

| Góc d | Slew thô / ngoài ngoại lệ | Cap | Setup ns | Hold ns |
|---|---:|---:|---:|---:|
| nom_tt_025C_1v80 | 210 / 2 | 228 | 11.834249470895 | 0.223063573926 |
| nom_ss_100C_1v60 | 455 / 247 | 229 | 5.288242882166 | 0.707657064088 |
| nom_ff_n40C_1v95 | 208 / 0 | 226 | 14.631578140996 | 0.041751492334 |
| min_tt_025C_1v80 | 208 / 0 | 116 | 12.119859237039 | 0.231463077478 |
| min_ss_100C_1v60 | 382 / 174 | 118 | 5.784802134382 | 0.732031789239 |
| min_ff_n40C_1v95 | 208 / 0 | 114 | 14.881303721612 | 0.051286532028 |
| max_tt_025C_1v80 | 218 / 10 | 283 | 11.640466697805 | 0.207313949653 |
| max_ss_100C_1v60 | 559 / 351 | 284 | 4.992063792529 | 0.685482356946 |
| max_ff_n40C_1v95 | 208 / 0 | 282 | 14.402598632494 | 0.030384362553 |

Mỗi góc giao208 tên ngoại lệ slew; không trừ cứng. Hợp qua chín góc:
slew559 chân/316 net (ngoài ngoại lệ351 chân/108 net), cap284 chân/284 net.
Ở max_ss, slew ngoài ngoại lệ: diode188, cell thường99, macro khác64;
net khác287 chân/44 net, tới macro63/63, clock1/1. Cap: khác122, tới
macro107, từ macro51, clock4. Dấu mang diode312 chân slew/87 net và
248 net cap là tập trùng, không cộng nhóm. Severity và cực đại từng góc
ở classification/CSV. Không có chênh report/metric/tên cần bù trừ.

Top net đã truy nối và từng nhánh: CPU rdata[26] có15 diode, dây1208um,
nhánh driver–load5,14–1189,52um; _16400_ có11 diode, dây1239,02um,
nhánh1216,86–1230,46um. Không lấy tổng net thay chiều dài nhánh.
Diode toàn thiết kế2169 sauGRT/DRT→2499 sau antenna; buffer9304.
Bảng top-net-stages/load tách bốn snapshot, Cin và RCX dây cuối.
Chưa có RCX riêng trước antenna, không gán ký sinh cuối cho topology cũ.

D3 làm chỉ đọc, không tốn probe:51 chân, site buf_1 trống gần nhất cách
10,5–16,32um. Cin+dây met1 theo TLEF ở9 tổ hợp nằm0,003014801248–
0,00364100536832pF, dưới0,02756pF; chưa chứng minh pin access/via/coupling.
Không kết luận bất khả thi, không đề xuất sửa SPEC. Có pin/obstruction/
khoảng trống/screen từng chân, ba PVT và ba RC.

### Probe1 — can thiệp và prediction trước started

Tag mới `soc-T043-probe1`, cha d stage42. D1: API công khai,
`set_dont_touch` tất cả net ngoài269 net dữ liệu cố định (kể cả clock),
giữ/khôi phục cờ cũ. Snapshot còn5152 guide của tập mục tiêu; nguồn
resizer là `estimate_parasitics -global_routing`, không gọi global_route
lại toàn chip. RCX/STA chín góc đối chứng trước sửa; RCX chọn target nhưng
resizer nội suy GRT, không tuyên bố sửa theo RCX cập nhật trực tiếp.
Một `repair_design -max_wire_length 0 -slew_margin 40 -cap_margin 40` →
detailed_placement/check → cập nhật net bẩn → DRT → block antenna T040 →
RCX/STA chín góc mới. Không API sửa net nội bộ/ECO ở probe1.
Tcl kiểm thay đổi master/kết nối/vị trí của mọi net cũ; thay ngoài tập
mục tiêu hoặc clock làm probe không hợp lệ theo D1.

D2: đúng1 vòng điện. Probe bỏ qua block antenna gốc vì đầu vào d42 đã
sạch; chỉ1 block sau sửa, tối đa4 vòng, mỗi vòng1 repair/margin0 rồi
DRT và đo lại. Trần5 lần reenter DRT ở probe. Full nếu được chuyển:
2 block antenna (gốc T040 và sau điện), tối đa8 repair antenna +1 repair
điện, tối đa9 lần reenter DRT ngoài DRT gốc. Không vòng điện thứ hai.
Danh sách bước flow thật được lưu; toàn T040 và signoff đều giữ nguyên.

Rủi ro hold: đường xấu d max_ff _39529_→_39400_ có launch CLK2,048815ns,
capture CLK2,212334ns, arrival2,474612ns, min data delay0,425797ns,
hold+0,030384362552664818ns. Đường này không đi qua269 target trực tiếp,
nhưng legalize/reroute có thể đổi RC clock; không suy ra hold an toàn.
Giữ clock và biên hold GRT0,05ns của d, query riêng input/resetn/macro
sau RCX, xét0path âm và slack đầy đủ cả9góc.

| Đại lượng (chặn áp dụng cả chín góc) | Prediction probe1 |
|---|---:|
| Slew ngoài ngoại lệ / cap toàn thiết kế | ≤260 / ≤220 chân mỗi góc |
| Target cố định còn lỗi (bảo thủ xuyên buffer) | ≤85/108 slew; ≤240/284 cap |
| Worst slew ngoài ngoại lệ / ratio | ≤1,10ns / ≤1,50 |
| Worst cap / ratio | ≤0,285pF / ≤1,60 |
| Setupmin / holdmin; path vi phạm | ≥4,0ns / ≥0,005ns; 0 mỗi góc |
| Diode tổng / thêm so d2499 | ≤3000 / ≤501 |
| Buffer tổng / thêm so d9304 | ≤10104 / từ0 đến800 |
| Antenna net/pin; routing DRC | 0/0; 0 |
| Net ngoài mục tiêu / clock đổi; UNMAPPED | 0 / 0; 0 |

KLayout/LVS không chạy ở probe, không là ứng viên signoff; prediction cho
full nếu đủ chặn chuyển là KLayout DRC0, LVS unique/0 khác biệt; Magic
riêng trên chính GDS full nếu (e) đạt. Không chuyển full khi chuỗi thiếu
bất kỳ kiểm kỹ thuật, timing âm hoặc không đạt chặn đã ghi. Chỉ xét
probe2 API nội bộ/ECO nếu probe1 hợp lệ toàn chuỗi nhưng chưa phủ target,
phải có lý do bằng số trước chạy; không dùng để chữa probe1 không hợp lệ.

Lệnh: `python3 SoC/openlane/soc/supervise_t043.py probe1`; supervisor giữ
HEAD/hash/input/resolved, started/finished, exit gốc trước collector,
kernel trước/sau. Image/PDK ghim, overlay0,4jobs, tuần tự. Ngân sách lúc
ghi:0/4 full,0/2 probe. Hash chính xác của config/flow/Tcl/runner nằm ở
`SoC/reports/m6-l2/soc-T043/baseline/intervention-sha256.json`:

```text
config-T043-probe1.json b9cd995b58ed28432f0e186de35324d02bc927ff76c5ca2aa0e281f7c8f30c9e
run_t043.sh 6cd7965f8e563d69a69cc6818ecf51cad6452b1613e98a6b3dc29cf0ef687939
flow_t043.py 19eaaf2c234576d1623809377d60856b08ed725e0aa49daae789c4a7885e3cb1
repair_electrical_t043.tcl c87dec3db349ab78a5be32e8469d40cc227611a376d69475643c3be654dfab90
repair_antennas_post_drt.tcl d08f37e0ecc9e934405e2ab2a9e6ab059d9111915b35fedd97e3f996478c4626
supervise_t043.py 9c30156ec947e5eb76048077074ec6b7f2ad1b2c39cc90ded84b7508e9d7dba4
```


### Probe1 kết thúc; dừng theo D1 — 2026-11-17T17:41:02.680846+00:00

Commit730adce17:33:49UTC có trước started17:33:59.914343UTC; finished
17:36:21.334431UTC. Mã flow gốc2, lỗi GRT0232 bên trong repair_design,
không phải deferred slew/cap. RCX+STA đối chứng đủ9góc hoàn tất,54khóa
điện/timing/path trùng đúngd. Có1REPAIR_BEGIN/0REPAIR_END,0state_out bước
sửa, chưa tới legalize/audit/reroute/antenna/RCX/STA sau. Log tiến độ
resized1/buffer1/nets2 không là số cuối.1000warning GRT0026 bị giới hạn in,
annotation báo35543unannotated trước estimate. Không chứng minh scope hoặc
clock không đổi; không coi việc đọc SPEF thành công là annotation đủ.

Chấm prediction: chuỗi kỹ thuật FAIL, các chặn số sau sửa CHƯA KIỂM,
không dùng sốd để chấm. Collector0 chỉ thu hồ sơ. Kernel543nội dung/thứ tự
trước/sau trùng sau bỏ nhãn ctime đổi13giây do chỉnh giờWSL, không dòng
mới/không OOM mới; lưu cả log và diagnostics. Probe1 không là signoff.

Theo D1, không được probe2 nội bộ/ECO vì probe1 chưa hợp lệ về chuỗi;
không chuyển full khi API chưa chứng minh. Dừng0/4full,1/2probe, giữd.
D2 thực tế1repair bắt đầu/0hoàn tất,0block antenna sau/0DRT tường minh;
không thêm vòng điện. D3 đủ51pin screening, chưa có bằng chứng bất khả
thi. KẾT QUẢ: KHÔNG ĐẠT. Bản giữd có(b)–(d)đạt, KLayout0, thiếuMagic;
(e)351slew ngoài ngoại lệ/284cap còn lỗi. Không sửaSPEC/không ngoại lệ.
Báo cáoAI/T043-BAOCAO.md; chờ CodexA rà độc lập và Claude duyệt cuối.


### Hoàn thiện collector sau probe — 2026-11-17T17:55:30.908334+00:00

Bản collector đầu trả0 chỉ để thu hồ sơ, không chấm thiết kế. Đã làm rõ
semantics: đọc9checks đối chứng, đối chiếu metric, giao208tên ngoại lệ
slew theo corner; ghi riêng pre_repair_reference_corners và không dùng
thay số sau sửa. Vì không có finalsignoff, criterion_10_met=false và
collector cuối exit1, lưu collector-exit.txt; flow gốc vẫn2. Đây là
phân tích chỉ đọc sau chạy, không tiêu probe/flow hoặc thay prediction.


### Rà độc lập và phản hồi R1–R7 — 2026-11-17T18:13:01.880250+00:00

Codex A CLI đã rà độc lập, exit0; AI/T043-RASOAT.md giữ nguyên văn. Rà
xác nhận dừng0/4full+1/2probe tuân thủD1, không có lý do mở thêm lượt.
Người làm nhận đủ bảy ý, phản hồi trong BAOCAO. Bổ sung chỉ đọc report
GRT40 nom_tt:208slew thô/0ngoài ngoại lệ,0cap; ss/ff metric trong state
là kế thừa, không đo mới. Có84hàng top42net×2check; RCX/STA DRT41 vẫn
chưa kiểm nên không gọi đã truy nguyên mọi stage. Bổ sung9đường hold
qua target từ rawmin.rpt; max_ff _41380_→_41380_ qua rdata[28] có
data0,356104ns, clocklaunch/capture2,387527ns, slack+0,131250ns. Đây là
bổ sung sauprobe, không sửa prediction hoặc nhận là đo trước chạy.

Đính chính số nền: KLayout d có248 XML category/0item; JSON249khóa gồm
total0, không phải249rule. Kernel543nội dung/thứ tự vẫn trùng, nhãn
ctime lệch13–14giây (342dòng+13,201dòng+14), không mới/OOM mới.
Chưa tới lệnh placement/DRT tường minh saurepair không loại trừ hoạt
động nội bộ API. Collector/audit chưa là bộ kiểm full signoff thành
công; D3 chỉscreen met1, pin thậtmet4/chưa pinA/via/route hợp lệ.
Giữ KHÔNG ĐẠT, d không đổi, không chạy thêm, chờClaude duyệt cuối.


### Probe2 D4 — prediction trước started (2026-11-17T18:33:36.838805+00:00)

Quân giao thực hiện probe2 theo D4; D4 thay điều kiện probe2 nội bộ/ECO
của D1. Các kết luận dừng theo D1 ở trên là lịch sử của probe1.
Tag mới `soc-T043-probe2`, cha **d stage42**, ODB SHA
`0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4`.
Chưa chạy tag này tại lúc ghi. Một commit riêng sẽ chứa toàn bộ prediction,
source/hash/diff dưới `probe2-preflight/`, trước started thực tế.

Giữ đúng 269 net/34.729 dont-touch, target file `baseline/probe1-nets.tcl`
trùng byte; giữ `repair_design -max_wire_length 0 -slew_margin 40
-cap_margin 40` đúng một lần. Duy nhất đổi mô hình trước repair thành
`estimate_parasitics -placement`; bỏ hai lời gọi `global_route
-start_incremental/-end_incremental` quanh legalize để tuân thủ cấm GRT
của D4. Tcl probe1 giữ nguyên. Biến **T043 tự thêm**
`T043_PLACEMENT_PARASITICS=true` chỉ chọn Tcl probe2, không là biến sẵn của
OpenLane. Config còn lại trùng probe1; 83 step ID trùng trước. Giữ RCX/STA
đối chứng cùng snapshot → repair → detailed_placement/check → DRT → block
antenna T040 → RCX/STA chín góc. Không API nội bộ/ECO, không vòng cứu lỗi.

Hạn chế: placement không dùng dây đã đi; quyết định sửa dựa trên ước lượng,
không phải RC thật. Dây/guide bẩn phải được kiểm trên DB và reroute thực;
không coi việc không gọi GRT là bằng chứng đã cập nhật dây đúng. Chỉ RCX/STA
cuối trên dây thật quyết định hiệu quả. Nếu API vẫn tự GRT rồi gãy, hoặc
thiếu bất kỳ kiểm của cổng, dừng toàn bộ T043 và giữ d.

Prediction điểm: **50 net gốc mục tiêu thực đổi, 100 buffer thêm** so d
(tổng dự kiến 9.404); khoảng kỳ vọng 1–150 net và 0–400 buffer. Đây là giả
thuyết vì placement có thể đánh giá thấp dây đi vòng và diode; chưa có số đo
sau sửa. Chặn chuyển full giữ nguyên probe1, không nới theo kết quả:

| Đại lượng (mọi góc) | Chặn probe2 trước chạy |
|---|---:|
| Slew ngoài ngoại lệ / cap toàn thiết kế | ≤260 / ≤220 chân/góc |
| Target cố định còn lỗi | ≤85/108 slew; ≤240/284 cap |
| Worst slew ngoài ngoại lệ / ratio | ≤1,10 ns / ≤1,50 |
| Worst cap / ratio | ≤0,285 pF / ≤1,60 |
| Setupmin / holdmin; path vi phạm | ≥4,0 ns / ≥0,005 ns; 0/góc |
| Diode tổng / thêm so d | ≤3000 / ≤501 |
| Buffer tổng / thêm so d | ≤10104 / 0…800 |
| Net mục tiêu thực đổi | ≥1 (dự đoán điểm 50) |
| Net ngoài target / clock đổi; UNMAPPED | 0 / 0; 0 |
| Antenna cuối net/pin; routing DRC | 0/0; 0 |

Cổng còn bắt buộc chuỗi hoàn tất, DB sau sửa, kiểm neo/chức năng/hướng/
master/parity/nguồn cấp, macro/floorplan không đổi, placement hợp lệ,
routing/antenna sạch, RC mới phủ net đổi, STA đủ chín góc. Không lấy counters
trung gian hoặc số trước sửa chấm prediction. KLayout/LVS không chạy ở probe;
prediction cho full nếu mở: KLayout0, LVS unique/0 khác biệt; Magic GDS cuối
nếu (e) đạt theo đề. Probe không là ứng viên signoff.

Hold cần theo dõi: đường toàn chip d max_ff _39529_→_39400_ có data delay
0,425797 ns, launch2,048815/capture2,212334 ns và hold+0,030384362552664818 ns.
Bổ sung R4 đã có **trước probe2**: đường qua target CPU rdata[28],
_41380_→_41380_, max_ff launch/capture2,387527 ns, arrival2,743631 ns,
data delay0,356104 ns, hold+0,131250 ns; các góc khác có trong
`post-review/target-hold-risk.json`. Chỉ là path xấu nhất trong report có
sẵn, không phải mọi đường logic. Legalize/reroute có thể đổi data/skew,
phải kiểm hold toàn chip và input/resetn/macro riêng khi có DB cuối.

D2:1 repair điện,1 block antenna≤4 vòng/margin0,≤5 lần DRT tường minh ở
probe. Full nếu qua cổng:2 block antenna≤8 vòng,1 repair điện,≤9 lần DRT
reentry ngoài DRT gốc. Ngân sách trước probe2:1/2 probe và0/4 full;
sau start sẽ2/2 probe. Không probe3. Môi trường image/binary SHA đúng đề,
PDK~/m6-pdk read-only, overlay0,4jobs; không container OpenLane khác.
Lệnh dự kiến: `python3 SoC/openlane/soc/supervise_t043.py probe2`.

Kiểm trước chạy: Python compile/Bash syntax qua; config/step dựng chỉ đọc
trong image chấp nhận biến và chọn đúng Tcl; toàn bộ83 step ID trùng.
Hai lỗi tra cứu đã sửa trước chạy: constructor cần State rỗng; artifact
cũ có marker cuối ngoài danh sách step. Không nạp/sửa thiết kế ở các query.
Hash config/flow/Tcl/runner/target trong `probe2-preflight/intervention-sha256.json`.


### Probe2 D4 đã kết thúc — 2026-11-17 18:36:26 UTC

Prediction commit a756924 lúc 18:34:07 UTC, trước started 18:34:16.639866 UTC
9,639866 giây; finished 18:36:26.888119 UTC, chạy 130,248253 giây. Flow exit 2
vì DRT-0218, collector exit 1: KHÔNG ĐẠT. Đây không phải deferred slew/cap.
RCX/STA trước sửa đủ chín góc; 54 metric và chín bảng pin/limit/actual trùng d.
Hash nguồn lúc bắt đầu vẫn khớp sau chạy.

Repair và placement hoàn tất, có DB trước/sau repair và sau placement.
RSZ báo 44 buffer mới/208 thao tác resize. DB có 193 cell cũ đổi master,
44 instance mới, buffer 9304→9350 (+46), diode giữ 2499. Hai cell delay
hold1936/wire3585 thành clkbuf_2 giải thích hai buffer tăng ngoài 44 mới.
Net gốc mục tiêu đổi 202 sau repair/205 sau placement; ngoài target 206/221
do master hoặc vị trí. Kết nối net bảo vệ và clock không đổi tại các DB đã
lưu; 16 macro/khuôn/nguồn cell cũ giữ nguyên. 44 cell mới chưa nối nguồn vì
chuỗi gãy trước write_views; cả 44 net mới thiếu guide/dây. Chưa có signoff.

DRT thiếu guide, gãy `DRT-0218: Guide is not connected to design`, Tcl dòng
102; không có state_out/reroute DB/antenna/RCX/STA cuối. Không có marker GRT
trong log; Tcl không gọi GRT tường minh. Placement ước lượng không dùng dây
đã đi, không phải sửa dựa trên RC thật. Không sửa chuỗi hoặc route cứu lỗi.

Dự đoán điểm 50 net/100 buffer không khớp quan sát trung gian 202/+46;
khoảng net 1–150 sai, buffer 0–400 đúng tại snapshot. Chặn phạm vi 0 sai với
206/221 net ngoài mục tiêu. Mọi prediction điện/timing/antenna/DRC cuối đều
CHƯA KIỂM. Giữ nguyên prediction đã commit. Kernel khớp nội dung/thứ tự,
không OOM mới. Bằng chứng trong probe2/decision.json, snapshot-audit,
prediction-comparison, log/source/hash và AI/T043-BAOCAO.md.

**Dừng T043 theo D4: chuỗi không hợp lệ, cổng full FAIL; 2/2 probe, 0/4 full.**
Không mở a–d, không API nội bộ/ECO. Giữ T042-d, KHÔNG ĐẠT (e).
Rà D4 độc lập bằng Codex A CLI chưa chạy: bộ duyệt tự động từ chối vì khả
năng gửi source/log/report ra ngoài; đang xin Quân quyền gửi rõ tới OpenAI.
Tự kiểm chỉ đọc đã xong, không gọi đó là rà độc lập. Claude duyệt cuối.

## T045 — ECO 1 trên Probe 2 trước FillInsertion (chuẩn bị, chưa chạy)

- Tag duy nhất `soc-T045-1`; ngân sách1 ECO/0 full, đã tiêu0. ECO2 chưa cấp.
- Cha `soc-T044-H1-2/07-odb-reportdisconnectedpins/soc_top.odb`, SHA-256
  `88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835`.
- Can thiệp duy nhất: selector269 root +46 net con `net10849`…`net10894` =315;
  margin40/40, length0, displacement225µm, placement parasitics, seed42/64 giữ nguyên.
- Số nền điện cha mới chưa đo; một RCX3RC/STA9góc đối chứng bắt buộc trước mutation;
  số296/285 và2.563 bộ của Probe2 sau filler chỉ lịch sử. Kết thúc bằng FillInsertion chuẩn.
- Source/config/allocation/prediction/manifest ở `SoC/reports/m6-l2/soc-T045/`.
  **Chặn rà độc lập và DUYỆT thực thi còn bật**, không EDA trong phiên chuẩn bị.
- Dự báo max/SS180–340 slew/180–310 cap: ngay cận dưới cũng chưa <150; chủ yếu mua thông tin, chưa biết hội tụ.
- Supervisor setsid/PID/start-time; guardian giữ cùng fd flock tới cleanup owner;
  host regression không chứng minh Docker/container thật. Báo cáo `AI/T045-BAOCAO.md`.


## T047 — sàng lọc cấu hình thuần s1/s2, dừng tại B0 (2026-11-20)

- Cấu hình mới chỉ đổi bố cục được cho phép; flow SoCT040 và mọi núm điện giữ nguyên d.
- Đã chạy khô trong image/PDK ghim; FP_OBSTRUCTIONS là blockage đặt cell trước initialize_floorplan.
  Hai tag `dry-T047-s1`, `dry-T047-s2` mỗi tag một lần, chỉ tới Yosys.JsonHeader, exit 0; giữ thư mục nháp.
- Parser DEF/LEF thuần Python tự kiểm d42: 1926/1926 bbox chân, đủ N/FS/FN/S; 51/51 mục macro-geometry khớp.
  Trên d23/d36, ánh xạ chức năng/hướng/parity đủ 250/250. Lỗi regex khoảng trắng LEF lần đầu đã sửa trong B0, giữ stderr.
- Điểm chặn: đề dùng tâm bbox chân nhưng cấm mọi phần trong macro. Có 329 lượt terminal (327 chân),
  làm 196/250 liên kết không có đường hợp lệ; L/N600/vòng/p95 toàn tập là null. Không tự thêm quy tắc thoát macro.
  Nền d23 HPWL 1523135,4235 µm; clock MST k=10 là 49890,923 µm; straddle 100. Không dùng tập con 54 liên kết để chấm 250.
- s1/s2 đều CANNOT-VERIFY; B1 chưa đăng ký dự đoán, B2/B3 chưa vào. `soc-T047-s1/s2` chưa dùng (0 lần/tag),
  0 flow đầy đủ, 0 Magic, không push; hash 8 file nền không đổi. Đề xuất đề riêng sửa định nghĩa/hiệu chuẩn proxy trước khi mở lượt mới.
- Bằng chứng: `SoC/reports/m6-l2/soc-T047/`; báo cáo đầy đủ `AI/T047-SANGLOC-BAOCAO.md`.
  Chưa kiểm placement/PDN/route/signoff ứng viên, không kết luận bố cục FAIL vật lý hoặc (e) đạt.


## T047 — sàng lọc lần 2 theo Phụ lục A (2026-11-20)

- B0.6 lần1 dừng do terminal trong macro; Phụ lục A đã đăng ký trước ứng viên. Hiệu chuẩn lại PASS250/250, N600250/vòng230.
- Prediction commit `4a70bb9` UTC11:08:49; giữ số dự đoán, chỉ thêm hậu kiểm. Runner `run_t047_screen.sh` SoCT040 tới RepairDesignPostGRT, đúng image/PDK/mount ro/lock/90m/8g/4jobs.
- `soc-T047-s1`: started11:11:12Z, finished11:28:07Z, 16.909phút, exit0, không OOM, một lần. Stage23 L245/250 => N600/vòng/p95 null. FAIL G7 HPWL1,029330 (clock0,983129), G9 95 cell chồng hộp (stage36 còn0).
- `soc-T047-s2`: started11:28:50Z, finished11:46:16Z, 17.425phút, exit0, không OOM, một lần. Stage23 N600217/vòng110/p952777,465µm: FAIL G2/G3/G4; FAIL G7 HPWL1,066518/clock1,010425.
- G1/G5/G6/G8 PASS ở cả hai; netlist tổng hợp thô cùng SHA d, 16 macro/kết nối1968 chân không đổi, nguồn0 lỗi, overflow34=0; cảnh báo PDN d/s1/s2=35/16/30.
- Stage36 (chỉ báo cáo): s1 N600203/vòng66/p952747,175; s2 217/110/2772,925; toàn chip net>600/net vòng/buffer d=439/417/9304, s1=171/39/9057, s2=234/193/9525.
- Lỗi preflight so canonical digest trước khi có container được sửa công khai; collector phụ đọc SITE/wildcard/schema event được sửa offline với bằng chứng, không sửa script ghim/không chạy lại tag.
- Đã kiểm hồ sơ lượt chạy và hash nền; chưa RTL test mới/DRT/RCX/STA ký duyệt9 góc/LVS/DRC/Magic/rà độc lập lần2; không báo(e) đạt.
- Dừng sau2 sàng lọc, cả hai FAIL. Giữ T042-d; không mở full. 0 full/0 Magic/không tag khác/không push; ngân sách2 full+1 Magic còn nguyên.
- Báo cáo `AI/T047-SANGLOC2-BAOCAO.md`; số gốc/nguồn/hash ở `SoC/reports/m6-l2/soc-T047/`, `evidence-manifest2.json`, `execution-audit2.json`, `step-resources.csv`.

## T048 — hook phân cụm cell theo bank, FAIL offline ở B0.3 (2026-11-20)

- Theo `AI/T048-DE.md` mục 6–7: K1 và K2 đều trượt G2/G3/G4/C1/T2, dừng trước B0.4/B0.5/B1.
  Runner `/home/quanpham071204/t048-sangloc.log` lúc13:34:33Z: gate A=FAIL, gate M=SKIPPED; không mở m1/c1.
- Hiệu chuẩn bản sao s2-23 không sửa: ánh xạ/L250/250, N600217/vòng110/p952777,465µm/tổng358310,188µm khớp.
  Xét22718 cell,518 cell chung; K1 gán169, K2 gán226. Cả122 neo flop của nhóm hai bank là cell chung, không dời; vẫn122 L>600.
- Trần trên bản sao s2-29: K1 N600207/vòng93/p952779,7225µm/HPWL-d291,312171775/toàn chip1167;
  K2 207/84/2779,7225µm/1,358866361/1223. Ngưỡng lần lượt≤50/25/550/1,080/739; cả hai FAIL.
  T2=744−0,5×(217−207)=739. Net vòng toàn chip334/333 so s2-29=288 chỉ báo cáo ở B0; không chấm c1 thật.
- Nguồn tuyệt đối: `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T048/`:
  `b0-gate.json`, `ideal-K{1,2}{,-allnet,-gates}.json`, `ideal-context-{d29,s2-29}.json`, hai cluster-map và pre/postflight.
  B0 đã commit `ef3c5cf`; B4 chỉ tổng hợp bằng chứng, không chạy lại phép đo hay EDA. DEF sửa chỉ ở `/home/quanpham071204/t048-scratch/`.
- Lỗi collector phụ s2-23 exit2: hai tie-cell HI trong macro; chẩn đoán giữ tại `calibration-s2-23-allnet-diagnosis.json`.
  N600/vòng toàn chip stage23=null/CHƯA KIỂM, không dùng tập con, không chạy lại; C1/T2 dùng stage29 xác định đầy đủ30035 net.
- Đã kiểm hồ sơ B0, số học cổng và hash17 đầu vào/40 file manifest trước ghi B4. CHƯA KIỂM hiệu chuẩn đầy đủ d29/sáu baseline,
  builtin-fallback/binding/dryrun/prediction/m1/c1/các cổng ứng viên/điện/signoff/rà độc lập T048; không báo(e) đạt.
- `dry-T048-c1`, `soc-T048-m1`, `soc-T048-c1` mỗi tag0 lần;0 full/0 Magic/không tag khác/không push.
  Giữ T042-d; không thêm hook/K3/nới cổng. Ngân sách2 full+1 Magic còn nguyên; quyết định tiếp theo thuộc Claude+Quân.
- Báo cáo `AI/T048-SANGLOC-BAOCAO.md`; danh sách bằng chứng nhỏ: `SoC/reports/m6-l2/soc-T048/COMMIT-LIST.txt`.

## T050 — PA1, CANNOT-VERIFY tại B0.5; B6 trên dữ liệu đã có (2026-11-20)

- Runner `/home/quanpham071204/t050-sangloc.log` lúc 16:29:56Z: gate A=FAIL, QS=SKIPPED, QU=SKIPPED, QC=SKIPPED; không B5.
  B0 lưu ở commit `2417acd`; B6 chỉ báo cáo, không Docker/EDA/collector/tag hoặc thêm mẫu.
- B0.1–B0.4/B0.6 PASS: hash 4/4; max_ss 351/284, hợp 324/giao 68 net, 620 chân; manifest 250/19/51/4.
  Replay d→d: 2664/0 mới; d→P2: 2563/357 mới/99 chân; clock 15/45 UNKNOWN; phát hiện 46 cặp khóa T045, ba mẫu sạch.
- B0.5 hình học có 0 đầu mút không xác định, nhưng 18 report clock không có bank[5]/clk0; 18 report hold không có bank 5 ở Startpoint/Endpoint.
  Latency/skew/hold chuyên biệt bank 5=null/null/null — CHƯA KIỂM. Quota telemetry lúc 16:26:57.340Z còn 2,0%; dừng ranh giới B0.
  Gate A còn thiếu dryrun/gates.json; không coi đây là FAIL vật lý của PA1 hoặc lỗi binding thực đo.
- Lỗi DFS `clkload248` đã sửa offline ở B0 theo quy tắc lá output CTS chưa nối, lưu `offline-harness-errors.json`; không retry tag.
- Đã kiểm B6: tự đếm CSV/nhóm manifest và đối chiếu coverage, băm 160 file nguồn khớp; runner chuỗi giữ nguyên.
  CHƯA KIỂM B1/binding/runtime/B2, mọi số sau ECO QS/QU/QC, điện/timing/signoff, B5/H7/H9 và rà độc lập T050.
  Phần dư theo nhóm/toàn chip=null, UNKNOWN mô hình=null — CHƯA KIỂM; không suy đạt H9 ≤60/60 hoặc mức giảm 326/259 cho ≤25/25.
- dry-T050/QS/QU/QC mỗi tag 0 lần; thời gian/exit/OOM/RAM đỉnh=null — CHƯA KIỂM vì chưa chạy; không tạo started/finished giả.
  0 flow đầy đủ, 0 Magic, không push. **Chốt T042-d; 10(e) chưa đạt 351/284.** Quyết định tiếp theo thuộc Claude + Quân.
- Báo cáo `/home/quanpham071204/soc-teleport/AI/T050-BAOCAO.md`; B6 commit cục bộ bốn file tường minh trong
  `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050/COMMIT-LIST.txt`.
