# Whole-SoC OpenLane runs (M6 Level 2, step 4)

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
