# NNA UVM environment: component walkthrough

A reading guide to `sim/uvm/` (about 1,900 lines: `nna_uvm_pkg.sv`,
`nna_if.sv`, `tb_top.sv`, `nna_dpi.c`). Every statement below can be checked in
those files. For what is verified and the recorded results, see the
[verification plan](VERIFICATION-PLAN.md).

## 1. What is being checked

The DUT is the NNA: an APB slave (registers) plus a memory master that reads
and writes a shared 64 KB tensor RAM. The test drives layers through the
registers and expects the RAM to end up byte-identical to the C golden model.

```
 tests ── sequences ──> apb_agent (sequencer, driver, monitor) ──> DUT APB port
                                                    │ apb_item
 tensor_mem <── mem_agent (driver answers DUT, monitor) <── DUT memory port
      │                                │ mem_item
      └────────────────> nna_scoreboard <────────┘
                            │  calls C model through DPI-C
                            │ nna_event
                            ▼
                       nna_coverage (3 covergroups)
 nna_sva: assertions bound on the same interfaces in tb_top
```

## 2. Components

| Component | Role |
|---|---|
| `apb_if`, `mem_if` | Interfaces with clocked signals, shared by the testbench and the assertions |
| `apb_agent` | Active agent. Sequencer and driver take `apb_item` (address, data, write) and run a full APB setup/access cycle with random `pstrb` and `pprot`. The monitor publishes every completed transfer, tagged with whether the DUT was busy or waiting |
| `mem_agent` | The memory side. The driver is not a sequence-driven driver: it answers the DUT's request from `tensor_mem`, inserting a random number of wait states from 0 to `max_wait`. It drops a pending request if the DUT withdraws it (allowed only on soft reset). The monitor publishes each completed transfer |
| `tensor_mem` | One shared byte array for the whole test. The memory driver reads and writes it; the scoreboard snapshots it; tests fill it with inputs |
| `layer_cfg` | A randomisable layer description: sizes, kernel, shift, ReLU, pool, wait states. A constraint keeps random layers small and legal, and `post_randomize` raises sizes to fit the kernel and pooling. Illegal cases are made by a separate helper that mutates a legal layer |
| `nna_scoreboard` | The checker, section 3 |
| `nna_coverage` | A subscriber to events from the scoreboard, section 4 |
| `nna_sva` | Concurrent assertions A1 to A8, section 5 |
| `nna_env` | Builds the agents, scoreboard and coverage, and connects the monitors to the scoreboard and the scoreboard to coverage |
| `nna_base_test` and nine tests | Helpers `wr`, `rd`, `run_layer`; each test overrides `test_body`. A watchdog (`MAX_RUN_CYCLES`) stops hangs |
| `nna_dpi.c` | Bridge from SystemVerilog to `model/nna_ref.c`, the same C model used for the MNIST results |

## 3. The scoreboard

The scoreboard does not read DUT internals. It builds its own picture from
what the monitors observe.

1. **Register model.** From completed APB writes it keeps a shadow copy of the
   configuration registers (applying the field masks) and tracks `irq_en`,
   `done`, `error`. Writes to configuration or `start` while busy are ignored,
   as in the SPEC, and are counted as activity events.
2. **Accepted start.** When a write to `CTRL` starts a run while idle, it
   copies the whole RAM into an `expected` array and calls the C model through
   DPI-C on that copy. The C model decides legality: a non-zero return means an
   illegal configuration, and the run ends at once with `error`.
3. **Completion.** When the DUT finishes, the scoreboard compares all 65,536
   bytes of `ram` with `expected`, including bytes outside the output region,
   so stray writes are caught too. A mismatch is a `UVM_ERROR` and is added to
   the `mismatches` counter.
4. **Independent reads.** Every STATUS, CTRL, CYCLES and configuration read is
   compared against the register model. The IRQ level is checked against
   `done AND irq_en`. CYCLES is the count of busy cycles of the last run, 0
   after an illegal start.
5. **Soft reset.** The model clears `done` and `error` and stops comparing the
   partly written output, as the SPEC allows, and it ignores a short window
   after the reset.
6. **Timing details.** The RAM is written at the completing clock edge, the
   monitors publish at +1 ps, and the scoreboard handles completion at +2 ps,
   so it does not race the non-blocking assignments of the DUT.
7. **Result line.** Each test prints one `NNA_RESULT test=... layers=...
   mismatches=... uvm_errors=...` line, which `run_uvm.sh` parses.

## 4. Functional coverage

`nna_coverage` samples three covergroups from scoreboard events, so coverage
means "the DUT actually ran this", not "a test asked for it".

- `start_cg`, sampled at each accepted start: kernel (1x1, 3x3, 1x3), ReLU,
  pool, and their cross (illegal configurations are excluded from the cross);
  height, width, Cin, Cout, shift split into bins from 1 up to the maximum;
  wait states 0, 1 and 2 to 3.
- `end_cg`, sampled at completion: one bin per result, legal or each of the
  twelve illegal causes (one malformed layer may hit several causes); positive
  and negative saturation seen; a negative result with ReLU off.
- `activity_cg`: soft reset while busy and waiting, while busy and not
  waiting, while idle; start while busy; configuration write while busy;
  back-to-back runs.

The recorded run has 100% functional coverage. Code coverage is read per
module (`nna_regs` 100/100/100; `nna_engine` statement 99.34, branch 98.41;
the one remaining line is state recovery that the formal proofs show cannot be
reached).

## 5. Assertions

`nna_sva` is a module with eight assertion groups on the two interfaces:

| ID | Rule |
|---|---|
| A1, A2 | A memory request implies `busy` and has a word-aligned address |
| A3 | A waiting request stays unchanged until accepted, except when withdrawn by soft reset |
| A4 | No write strobes without a valid request; at most one byte strobe at a time |
| A5 | APB never inserts a wait state or reports an error |
| A6 | After a soft-reset write the engine is idle within 4 cycles |
| A7 | `busy` rises only after an accepted start |
| A8 | APB setup then access phases, stable signals, `PENABLE` only with `PSEL` |

They report through `uvm_error`, so an assertion failure fails a test the same
way a data mismatch does.

## 6. Questions this walkthrough should let you answer

- Why is the scoreboard fed from monitors and not from the driver? (It checks
  what the DUT really saw, including ignored writes, and works with any stimulus.)
- Why compare the whole RAM and not only the output region? (It also catches
  writes outside the output.)
- Why is the legality decision left to the C model? (One source of truth for
  both the MNIST results and the testbench; `illegal_causes` is used only to
  classify coverage.)
- What does coverage 100% not mean? (One seed; toggle coverage is low; the
  testbench is block level and does not cover the CPU, tensor mux or firmware.)
- How was the checker itself checked? (Injected-bug runs: 8 of 8 UVM mutants
  killed and 33 of 33 formal mutants with a counterexample, in
  [`verification/m3-results.json`](../verification/m3-results.json).)
