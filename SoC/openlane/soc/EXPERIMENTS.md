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
