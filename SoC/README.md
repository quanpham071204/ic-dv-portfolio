# pico-nn-soc: a RISC-V SoC with a custom CNN accelerator

A small system-on-chip: a PicoRV32 CPU (RV32IM), a self-designed accelerator
for convolution and fully-connected layers ("NNA"), a shared tensor RAM, and a
UART. It runs int8 MNIST digit recognition and 3x3 image filters, and every
hardware result is checked bit for bit against one C reference model.

Portfolio project of Phạm Anh Quân. `pico-nn-soc` is a working name.

**How this was made.** The RTL, test benches, firmware and scripts in this
directory were written with the assistance of AI models (Claude, GPT, Gemini)
working from the specification in `SPEC.md`. Every result below comes from a
command that was actually run; what was not run is listed under "Not done or
not re-checked". Phạm Anh Quân reviews each milestone; the learning notebook
`SO-TAY-HOC.md` (Vietnamese) records how each part was built and every
mistake found on the way.

## Architecture

```
                 +------------------+
                 |    PicoRV32      |  RV32IM, cycle counter, interrupts
                 |  (unmodified IP) |
                 +--------+---------+
            native memory bus (valid / ready)
                          |
        +-----------------+------------------+--------------------+
        |                 |                  |                    |
+-------v------+  +-------v--------+  +------v-------+     (unmapped: reads 0,
|  CPU RAM     |  | soc_tensor_mux |  | soc_apb_     |      pulses bus_miss)
|  32 KB       |  |   (arbiter)    |  | bridge       |
|  0x0000_0000 |  +---+--------^---+  +--+--------+--+
|  code, data, |      |        |         | APB4   | APB4
|  stack       |      |        |      +--v---+ +--v-------+
+--------------+  +---v-----+  |      | NNA  | | UART TX  |--> uart_tx
                  | Tensor  |  |      | regs | | 8N1      |
                  | RAM     |  |      +--+---+ +----------+
                  | 64 KB   |  |         |      0x4000_1000
                  | 0x1000_ |  |      +--v---------+
                  |    0000 |  +------+ NNA engine |  owns the tensor RAM
                  +---------+ memory  | conv / FC  |  while busy; irq -> irq[3]
                              master  +------------+  0x4000_0000
```

| Block | File | Role |
|---|---|---|
| CPU | `rtl/third_party/picorv32.v` | PicoRV32 from YosysHQ, ISC license, unmodified (source and commit in `rtl/third_party/README.md`) |
| Accelerator | `rtl/nna.sv`, `rtl/nna_regs.sv`, `rtl/nna_engine.sv` | One layer per start command: conv 1x1, 3x3 or 1x3, round, saturate, ReLU, 2x2 max-pool |
| Top level | `rtl/soc/soc_top.sv` | Address decode, CPU RAM, response mux, interrupt wiring |
| Arbiter | `rtl/soc/soc_tensor_mux.sv` | The NNA owns the tensor RAM while busy; a CPU access waits |
| Bridge | `rtl/soc/soc_apb_bridge.sv` | PicoRV32 native bus to APB4, 3 cycles per register access |
| UART | `rtl/soc/soc_uart_tx.sv` | Transmit only, 8N1, programmable divider |
| RAM | `rtl/soc/soc_ram.sv` | Synchronous single-port RAM with byte strobes |
| Golden model | `model/nna_ref.c` | The single reference for "correct"; also the software baseline on the CPU |
| Firmware | `fw/` | Start code, linker script, bus self-tests, MNIST on the NNA and in plain C, image filters |

The full specification, including the register map and the exact arithmetic,
is `SPEC.md`.

## Results

All numbers were produced by the command in the same row. M4, M5 results:
Ubuntu 24.04, Verilator 5.020, riscv64-unknown-elf-gcc 13.2. M1 to M3
results: the author's machine (WSL, Verilator 5.053, Vivado xsim 2025.1,
SymbiYosys).

The M4 and M5 commands were then re-run on the author's machine (Verilator
5.053, riscv64-unknown-elf-gcc 16.1) and pass there too: 1000/1000 images
bit-exact, the same mutation result, and a speed-up of **34.62x** (16,560,556
against 478,343 cycles). The plain-C cycle count, the firmware size (13.8 KB
with GCC 13.2, 17.2 KB with GCC 16.1) and therefore the speed-up depend on
the compiler version. That re-run exposed two version-dependent bugs, now
fixed (notebook entries L29 and L30).

| What | Command | Result |
|---|---|---|
| Golden model against hand-computed cases | `make model-test` | 34 of 34 |
| C model against an independent Python model | `make model-diff` | 300 random layers per seed, all equal |
| int8 MNIST accuracy, 10,000 test images | `make train` | 98.49 % (target 97 %) |
| NNA RTL against the C model | `make rtl-test` | 8 test groups, 322 layers, byte-exact |
| NNA in UVM (xsim) | `sim/uvm/run_uvm.sh 1` | 9 tests, 278 layers, 0 mismatches; functional coverage 100 %; line / branch 99.34 % / 98.41 % on the engine |
| NNA formal (SymbiYosys) | `cd formal && sby -f nna_safety.sby` | 3 unbounded safety tasks pass; whole-run termination is a written argument, the whole-run check times out (see `formal/README.md`) |
| Whole SoC: boot, UART, 16 bus self-test lines | `make soc-test` | PASS |
| Whole SoC against the C model (criterion 6) | `make soc-mnist SOC_IMAGES=1000 SOC_CIMAGES=20` | 1,000 of 1,000 images bit-exact through the NNA (five tensor RAM regions and the printed digit per image); 981 labels correct; plain C on the CPU checked on 20 of those images |
| Speed-up, NNA against plain C on the same CPU (criterion 7, target 10x) | same command | **33.59x** against the reference C (16,070,463 cycles, mean of 20 images) and **12.17x** against hand-optimised C (5,825,509 cycles); the NNA takes 478,347 cycles |
| Image filters against plain C | `make soc-test` | Sobel (1,352 bytes) and box blur (676 bytes) bit-exact; 45.7x and 43.9x |
| Does the SoC test bench catch bugs? | `python3 tools/soc_mutations.py` | 47 injected bugs: 41 simulated, 39 caught, 2 survivors that are equivalent in this SoC, 6 rejected by lint at build time (not counted as caught) |

How the speed-up was measured (SPEC section 10): firmware built with
`-O2 -march=rv32im -mabi=ilp32`; PicoRV32 with the fast multiplier, divider
and barrel shifter enabled, so the software baseline is not artificially
slow; the CPU cycle counter is read before the first register write of layer
1 and after the poll that sees layer 3 done, so register writes and polling
are included; copying the weights is outside the interval for both runs.

Two software baselines are reported because the ratio depends on the code it
is compared with. The reference model (`model/nna_ref.c`) is written for
clarity and bit-exactness and spends 57 to 163 cycles per multiply-accumulate.
`fw/mnist_fast.c` is a hand-optimised C version of the same network (running
pointers, straight dot products, compile-time layer sizes); it is bit-exact
on the 20 images it was run on and spends about 35 cycles per
multiply-accumulate. The NNA spends 2.5 to 3.6. No assembly-level tuning was
tried.

Per layer, first test image:

| Layer | Multiply-accumulates | Plain C (cycles) | NNA (cycles) | Speed-up |
|---|---|---|---|---|
| conv 3x3, 1 to 8, ReLU, pool | 48,672 | 7,948,271 | 176,545 | 45.0 |
| conv 3x3, 8 to 16, ReLU, pool | 115,200 | 7,895,591 | 291,476 | 27.1 |
| fully connected, 400 to 10 | 4,000 | 226,484 | 10,333 | 21.9 |

## Reproduce

Tools: Verilator 5, a RISC-V GCC (`riscv64-unknown-elf-gcc`, no C library
needed), GCC, make, Python 3. On Ubuntu:

```bash
sudo apt-get install -y verilator gcc-riscv64-unknown-elf make gcc g++ python3
```

Then, in this directory:

```bash
make check lint      # C model tests, spec and exercise numbers, RTL lint
```

```bash
make rtl-test        # accelerator alone against the C model
```

```bash
make soc-test        # whole SoC: boot, self-tests, 2 images, filters (about 10 s)
```

```bash
make soc-mnist       # whole SoC: 1,000 images, 20 of them also in plain C (about 3 min)
```

```bash
make soc-synth       # Yosys synthesis smoke test of the whole SoC (about 20 s, needs yosys)
```

```bash
python3 tools/soc_mutations.py --jobs 3    # inject 47 bugs, one at a time (about 10 min)
```

`make soc-test` prints the UART output of the firmware line by line and ends
with `RESULT: PASS  errors=0`. The MNIST data needed for these targets
(weights, the first 1,000 test images, labels, reference logits) is in
`data/mnist/`; `make train` regenerates everything and needs PyTorch.

`make check lint`, `make rtl-test`, `make soc-test`, a 100-image `make
soc-mnist` and `make soc-synth` also run in GitHub Actions on every push that
touches this directory (`.github/workflows/soc.yml`).

## M6 physical-design result (NNA only)

**Run 13: FAIL under the current physical acceptance checks.**
Post-route STA is evaluated at 50 MHz across all nine corners: worst setup
+0.5667 ns, hold +0.0464 ns. Remaining violations: slew
0, capacitance
0, antenna
2 nets / 2 pins.
Magic/KLayout/routing DRC and LVS are zero. Original flow exit: unknown (stored as null). Cell area: 87517.7 µm².

Read `reports/m6/run-13/summary.json` and `analysis.txt`, or regenerate
`reports/m6/comparison.md` with `python3 openlane/compare_reports.py`.
Runs 12/13 have unknown flow exits after wrapper loss; neither is recorded
as zero. GDS and complete compressed reports remain local; artifact hashes
and selected reports are versioned. The learning notebook records the
constraint inheritance and wrapper errors (L39–L42).

The complete M6 milestone is still open: activity-based power and FPGA
reports are pending, and Level 2 requires a separate scope decision.
Reproduction: [OpenLane](openlane/README.md).

## Not done or not re-checked

- M6 Level 1 (NNA only) has been run through OpenLane/sky130; results and
  remaining violations are in [openlane/README.md](openlane/README.md).
  Full-SoC physical design (Level 2), Vivado synthesis and silicon measurements
  have not been performed.
- The whole SoC synthesises with Yosys to generic gates (`make soc-synth`:
  22,751 cells, 1,741 of them flip-flops, RAMs kept as memories). That is a
  smoke test only: no timing, no area against a real cell library.
- PicoRV32 itself is not verified here beyond running this firmware.
- The hand-optimised C baseline is C only; no assembly tuning and no `-O3` run.
- The demo firmware is 17 to 20 KB depending on the compiler (GCC 13.2 or
  16.1), so it does not fit the 8 KB CPU RAM proposed
  for the full-SoC hardening in SPEC section 9.

## Layout

```
SPEC.md            specification
SO-TAY-HOC.md      learning notebook (Vietnamese)
model/             C golden model, Python model, MNIST training
rtl/               accelerator; rtl/soc/ SoC blocks; rtl/third_party/ PicoRV32
fw/                firmware
sim/nna/           accelerator test bench (Verilator)
sim/soc/           whole-SoC test bench (Verilator)
sim/uvm/           UVM environment (Vivado xsim)
formal/            SymbiYosys proofs
tools/             number checks and mutation audits
data/mnist/        weights and the first 1,000 test images
```
