# NNA UVM 1.2 Environment

Targets Vivado xsim 2025.1 and the default 64-KB tensor RAM.

## Build

Run from the SoC directory in the Vivado command environment.
Commands are shown as single lines for Windows shells.

    xsc sim/uvm/nna_dpi.c model/nna_ref.c -gcc_compile_options "-Imodel"
    xvlog -sv -L uvm rtl/nna.sv rtl/nna_regs.sv rtl/nna_engine.sv sim/uvm/nna_if.sv sim/uvm/nna_uvm_pkg.sv sim/uvm/tb_top.sv
    xelab -L uvm -sv_lib dpi tb_top -s nna_uvm -cc_type sbct -timescale 1ns/1ps
    xsim nna_uvm -R -testplusarg UVM_TESTNAME=nna_directed_test -sv_seed 1

## Tests

- `nna_reg_test`: reset, masks, read-only and unmapped registers.
- `nna_directed_test`: all kernel/ReLU/pool combinations and arithmetic corners.
- `nna_random_test`: 200 transactions by default, approximately 10% illegal.
- `nna_illegal_test`: all twelve illegal-cause categories and first boundaries.
- `nna_busy_test`: ignored configuration/start writes, IRQ enable, old CYCLES.
- `nna_soft_reset_test`: busy/idle resets, reset priority, same-layer recovery.
- `nna_irq_test`: level IRQ, enable gating, independent W1C flags.
- `nna_back_to_back_test`: starts within four cycles of completion.
- `nna_max_test`: separate maximum dimensions/channels and remaining size bins.

For random runs add `-testplusarg NUM_LAYERS=500`.
Optional watchdog override: `-testplusarg MAX_RUN_CYCLES=20000000`.
The independent UVM simulation timeout is one second.

## Checking And Coverage

The scoreboard models registers from completed APB transfers, not RTL internals.
Each accepted start snapshots all RAM and invokes the C reference model.
Every non-aborted completion compares all 65,536 bytes, including guards.
STATUS/CYCLES reads and the level IRQ are checked independently.
Busy cycles are sampled before each edge; completion is detected after NBA.
RAM writes happen at completing edges; monitors publish at +1 ps.
The scoreboard processes completion at +2 ps to avoid callback/NBA races.
Sequences may get RAM from config_db at `uvm_test_top.env`, field `ram`.
Per-layer max_wait overrides the memory agent's initial configured value.
Functional coverage percentages and scoreboard totals appear in the UVM report.
Each normally completed test emits one `NNA_RESULT` line in final_phase.
Use both mismatches and uvm_errors for pass/fail; assertion errors count too.
Run the full test suite and multiple random seeds for coverage closure.

## Repeatable regression

From `SoC/` in Git Bash:
`VIVADO_BIN=/d/Hoc/251/ChipLab/Lab/2025.1/Vivado/bin bash sim/uvm/run_uvm.sh 1`
The runner prints a unique results directory and preserves earlier runs.
Vivado requires PROCESSOR_ARCHITECTURE=AMD64 on this x64 Windows host;
Codex child environments may omit it. Set it in the calling process if needed.
Compilation/simulation failures and missing/error coverage reports fail the run.
Functional databases are kept per test and merged in isolation. Code coverage
accumulates in the elaboration database. Read RTL module scores, not the
combined testbench score. Engine default state recovery is unreachable under
the formally proved legal-state invariant, explaining its remaining line hole.
