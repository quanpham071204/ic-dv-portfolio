# Artix-7 out-of-context synthesis and implementation

`run_ooc.tcl` processes either the complete `soc_top` (32 KB CPU RAM,
64 KB tensor RAM) or the standalone `nna`. The default part is
`xc7a100tcsg324-1`, with a 20 ns clock. The part is checked against the
installed Vivado device database before synthesis. This measures an
unprogrammed FPGA implementation; no board or bitstream is involved.

Run each design from `SoC/` in Windows PowerShell, using fresh output folders:

```powershell
$env:PROCESSOR_ARCHITECTURE = 'AMD64'
$vivado = 'D:/Hoc/251/ChipLab/Lab/2025.1/Vivado/bin/vivado.bat'
& $vivado -mode batch -nojournal -log reports/m6/fpga-soc-vivado.log -source fpga/run_ooc.tcl -tclargs soc_top xc7a100tcsg324-1 reports/m6/fpga-soc
if ($LASTEXITCODE -ne 0) { throw 'soc_top OOC failed; inspect reports' }
& $vivado -mode batch -nojournal -log reports/m6/fpga-nna-vivado.log -source fpga/run_ooc.tcl -tclargs nna xc7a100tcsg324-1 reports/m6/fpga-nna
if ($LASTEXITCODE -ne 0) { throw 'nna OOC failed; inspect reports' }
```

From WSL, invoke the same launcher through Windows `cmd.exe` with an explicit
Windows working directory. Set `PROCESSOR_ARCHITECTURE` in the child only:

```sh
cmd.exe /d /c 'set PROCESSOR_ARCHITECTURE=AMD64&& D:\Hoc\251\ChipLab\Lab\2025.1\Vivado\bin\vivado.bat -mode batch -nojournal -log reports/m6/fpga-soc-vivado.log -source fpga/run_ooc.tcl -tclargs soc_top xc7a100tcsg324-1 reports/m6/fpga-soc'
```

Constraints are explicit and retained as `input.xdc`: all non-clock inputs
have 4 ns maximum and 0 ns minimum arrival delay; outputs have 4 ns maximum
and 0 ns minimum external delay; clock uncertainty is 0.1 ns. Reset is timed,
with no reset false path. The OOC clock source is explicitly assumed to be
`BUFGCTRL_X0Y0`, checked against the selected device's sites. This supplies
an assumed upstream clock location, not a measured board clock network.
No fixed board pins or I/O standards are assigned
in this OOC flow. These are interface assumptions, not measured board timing.

Evidence in each output folder:

- `utilization-route.rpt`: Vivado LUT/register/BRAM/DSP utilization, including
  LUT memory/SRL occupancy; `utilization-route-hier.rpt` breaks down the SoC.
- `timing-route.rpt`, `check-timing.rpt`, `clocks.rpt`: timing and constraint
  coverage; `route-status.rpt`, `drc.rpt`: routing completeness and DRC.
- `summary.tsv`: machine-readable setup/hold slack, route/DRC counts,
  primitive counts, and pass/fail. `primitive-counts.tsv` retains the complete
  primitive histogram. LUT primitive count excludes distributed RAM/SRL;
  use the utilization report for total LUT resource occupancy.
- `synthesized.dcp` and `routed.dcp`: local checkpoints, keep out of Git.

The script returns nonzero on any command error, missing/nonzero timing
coverage checks, absent/invalid setup or hold
path, negative setup or hold slack, incomplete/invalid routing, or DRC errors.
After Vivado exits, also run the independent report checker with its actual
exit code (do not copy `0` unless that was the command result):

```sh
python3 fpga/check_reports.py reports/m6/fpga-soc --command-exit-code 0
python3 fpga/check_reports.py reports/m6/fpga-nna --command-exit-code 0
```

It requires known-zero clock/endpoint/input/output coverage counts, cross-checks
the timing table and routing report, and extracts LUT/FF/BRAM/DSP utilization.
Missing or unrecognized evidence produces `FAIL` in `validation.json` and exit 1.
The reported
`1000/(20 - worst_setup_slack_ns)` is a fixed-constraint STA estimate, not a
frequency sweep or a board measurement; I/O constraints remain fixed.

OOC ports without `HD.PARTPIN_LOCS` have no complete upstream/downstream
physical routes. Keep any boundary setup/hold violation in the global result;
do not relax arrival constraints just to remove it. To measure internal
register-to-register timing separately, read the existing routed checkpoint:

```powershell
& $vivado -mode batch -nojournal -log reports/m6/fpga-soc-internal.log -source fpga/report_internal.tcl -tclargs reports/m6/fpga-soc-v2
```

Repeat with the NNA output directory. `internal-summary.tsv` and the two
`timing-internal-*.rpt` reports include all paths between `clk` register cells,
including control-pin arcs. They exclude top-level I/O, and do not change the
original global `FAIL`. Internal Fmax is a fixed-checkpoint slack estimate.

No Vivado execution is implied by the existence of these scripts. Measured
results must come from a completed run and its actual command exit status.

Measured on 2026-11-13 with Vivado 2025.1, `xc7a100tcsg324-1`:

| Routed v2 design | LUT resource use | FF | BRAM36 equivalent | DSP | Global setup/hold ns | Internal setup/hold ns |
|---|---:|---:|---:|---:|---:|---:|
| `soc_top` | 2701 | 1603 | 24 | 5 | +6.201 / −1.249 | +6.201 / +0.051 |
| `nna` | 965 | 699 | 0 | 1 | +5.395 / −1.528 | +6.173 / +0.061 |

Both v2 implementations retain **global FAIL** from boundary hold paths,
with fully routed internal nets, DRC error count zero and all twelve timing
coverage counts zero. Independent validation agrees. The checkpoint queries
show internal register-to-register timing PASS at 50 MHz; internal slack
estimates are 72.4690 MHz for SoC and 72.3223 MHz for NNA, not swept Fmax.
Actual files are under `reports/m6/fpga-soc-v2/` and `fpga-nna-v2/`.
Use LUT resource counts from `utilization-route.rpt`, not raw LUT primitive
counts: LUT combining and LUT memory occupancy make them different.

The original `fpga-soc/` and `fpga-nna/` runs had input constraints rejected
by the XDC parser (`remove_from_collection` is unsupported there). Their
earlier Tcl PASS is invalid; independent validation marks both FAIL. The v2
scripts use direct supported `get_ports -filter` queries and fail unknown
or nonzero coverage counts. No input arrival constraint was relaxed to hide
the remaining v2 hold failures.

Primary references: AMD [synth_design](https://docs.amd.com/r/2025.1-English/ug835-vivado-tcl-commands/synth_design),
[get_timing_paths](https://docs.amd.com/r/2025.1-English/ug835-vivado-tcl-commands/get_timing_paths),
[report_route_status](https://docs.amd.com/r/2025.1-English/ug835-vivado-tcl-commands/report_route_status),
and [ROUTE_STATUS](https://docs.amd.com/r/2022.1-English/ug912-vivado-properties/ROUTE_STATUS).
