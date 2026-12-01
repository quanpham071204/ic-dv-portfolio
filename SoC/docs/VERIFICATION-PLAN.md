# NNA verification plan

Scope: the neural-network accelerator (`rtl/nna.sv`, `nna_regs.sv`,
`nna_engine.sv`) verified at block level. The reference for every check is the
C golden model (`model/nna_ref.c`) and the register and behaviour rules in
[SPEC section 5](../SPEC.md). Results quoted here come from
[`verification/m3-results.json`](../verification/m3-results.json) and the
[UVM report](../reports/m6/uvm-rerun/summary.txt); a seed-1 run, not a
multi-seed study.

## 1. Strategy

| Layer | What it proves | Where | Result recorded |
|---|---|---|---|
| UVM testbench | Every accepted layer produces the same 65,536-byte RAM image as the C model; register, STATUS, CYCLES and IRQ behaviour match a register model built from observed APB traffic | `sim/uvm/` | 9 tests, 278 layers, 0 mismatches, seed 1 |
| SVA (in the testbench) | APB protocol rules, memory-port handshake, busy/start relation, soft-reset timing | `sim/uvm/nna_if.sv`, module `nna_sva` | 0 `UVM_ERROR` in all 9 tests |
| Formal (SymbiYosys) | Register and safety properties, loop-index progress | `formal/` | `regs`, `system`, `progress` pass; whole-run BMC is a bounded cross-check |
| Mutation audit | The checks above fail when a bug is injected | `tools/formal_mutations.py`, `formal_mutation_bmc.py`; UVM mutants | 33/33 formal mutants give a counterexample; 8/8 UVM mutants killed |
| Coverage | The stimulus reached the interesting space | Vivado `xcrg` reports | Functional 100%; engine statement 99.34%, branch 98.41% |

## 2. Feature to test to coverage

Feature numbers are local to this document. "Coverage" names covergroups and
coverpoints in `nna_coverage` (`nna_uvm_pkg.sv`); "SVA" names assertions in
`nna_sva`.

| ID | Feature (SPEC section 5) | Tests | Coverage / checks |
|---|---|---|---|
| F1 | Register map: reset values, read-only and unmapped registers, field masks | `nna_reg_test` | Scoreboard read check against the register model |
| F2 | Convolution modes 1x1, 3x3, 1x3 with optional ReLU and 2x2 pooling | `nna_directed_test`, `nna_random_test` | `start_cg`: `k`, `r`, `p`, cross `kernel_relu_pool` (illegal configurations excluded) |
| F3 | Output equals golden model, including int8 saturation | all tests that start a layer | Full RAM compare at every completion; `end_cg`: `sat_positive`, `sat_negative`, `negative_relu_off` |
| F4 | Size ranges: height, width, Cin, Cout, shift | `nna_directed_test`, `nna_max_test`, `nna_random_test` | `start_cg`: `h`, `w`, `ci`, `co`, `sh` bins from 1 to the maximum |
| F5 | Illegal configurations set `error` and `done`, no memory access | `nna_illegal_test`, `nna_random_test` (about 10% illegal) | `end_cg.result` has one bin per cause: dimension zero, dimension above 32, smaller than kernel, Cin zero, Cin above 512, Cout zero, Cout above 32, kernel 3, pool too small, address unaligned, below base, at or after end |
| F6 | Writes to configuration and `start` are ignored while busy | `nna_busy_test` | `activity_cg`: `start_busy`, `config_busy`; SVA A7 (busy only after an accepted start) |
| F7 | Soft reset: while busy (waiting and not waiting), while idle, wins over a simultaneous start, same-layer recovery | `nna_soft_reset_test` | `activity_cg`: `reset_busy_waiting`, `reset_busy_not_waiting`, `reset_idle`; SVA A6 (idle within 4 cycles), A3 (waiting request may only drop on soft reset) |
| F8 | IRQ: level output, `irq = done AND irq_en`, independent write-1-to-clear flags | `nna_irq_test` | Scoreboard checks the IRQ level independently of STATUS |
| F9 | Back-to-back runs, start within 4 cycles of completion | `nna_back_to_back_test` | `activity_cg.back_to_back` |
| F10 | `CYCLES` counts busy cycles of the last run, 0 after an error, unchanged by soft reset | `nna_busy_test`, `nna_illegal_test` | Scoreboard counts busy cycles (0 after an illegal start) and compares every STATUS and CYCLES read |
| F11 | Memory wait states do not change results | all tests (per-layer `max_wait`) | `start_cg.waits`: 0, 1, 2 to 3 wait cycles; SVA A3 (request stable while waiting) |
| F12 | Memory-port protocol: aligned, one-hot write strobe, no request when idle | all tests | SVA A1, A2, A4_IDLE, A4_ONEHOT |
| F13 | APB protocol: setup then access, stable signals, no wait state or error | all tests | SVA A5, A8_SELECT, A8_SETUP, A8_ACCESS |
| F14 | Termination and loop-index safety for every legal configuration | formal only | `progress` task (LP1, LP2, LPH01 to LPH14); written argument in `formal/README.md` |

## 3. Closure

`run_uvm.sh` fails the run unless every test reports `mismatches=0` and
`uvm_errors=0` with no `UVM_ERROR` or `UVM_FATAL`, and the coverage reports are
generated. Coverage is then read per RTL module (the combined testbench score
is not used).

| Item | Recorded value |
|---|---|
| Tests, layers | 9 tests, 278 layers, seed 1 |
| Functional coverage | 100% |
| `nna_regs` statement / branch / condition | 100 / 100 / 100 |
| `nna_engine` statement / branch / condition | 99.34 / 98.41 / 100 |
| Remaining engine line hole | Default state recovery, unreachable under the formally proved legal-state invariant |
| Formal | `regs`, `system`, `progress` pass; `cover` passes; `nna_run.sby` (whole-run BMC) timed out in the first run and passed to depth 80 in a later re-run, as a bounded cross-check only |
| Mutants | 33/33 formal mutants (14 register, 19 engine) give a counterexample; 8/8 UVM mutants killed |

## 4. Known gaps

- One seed (1) in the recorded regression. The runner takes a seed argument and
  random tests accept `NUM_LAYERS`; a multi-seed sweep is not recorded.
- "A start always reaches `done`" is not one solver theorem. It follows from
  proven progress properties plus a written counting argument.
- Toggle coverage is low (engine about 51%) and is not a closure criterion.
- The testbench checks the NNA alone. The whole-SoC paths (CPU, tensor mux,
  firmware) are covered by `make soc-test` and the MNIST run, not by UVM.
- The testbench environment and tests were written with AI assistance. See
  [UVM-WALKTHROUGH.md](UVM-WALKTHROUGH.md) for a component-level explanation
  and the root README for how the work was done.
