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
| NNA formal (SymbiYosys) | `cd formal && sby -f nna_safety.sby` | 3 unbounded safety tasks pass; whole-run termination is a written argument. The bounded whole-run check (`sby -f nna_run.sby`: dimensions at most 2, depth 80) timed out in earlier runs and passed in 5 minutes on 2026-11-14 with oss-cad-suite 2026-11-14 (why it now finishes is not established); it is a bounded check, not a proof (see `formal/README.md`) |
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

**Run 22 (current default): PASS under the physical acceptance checks.**
50 MHz across all nine corners: worst setup +0.2807 ns, hold +0.0613 ns.
Slew/cap violations: 0/0; antenna: 0 nets/0 pins.
DRC Magic/KLayout/routing and LVS: [0, 0, 0, 0]; flow exit 0.
Cell area: 92327.3 µm²; 16,619 instances. Full evidence: reports/m6/run-22/.
No net drives more than 10 real (non-diode) loads.

How it got there (runs 15-23, details in
[openlane/EXPERIMENTS.md](openlane/EXPERIMENTS.md)):

| Run | Change | Setup ns | Hold ns | Cell µm² | Nets > 10 real loads |
|---|---|---:|---:|---:|---:|
| 14 | earlier clean run | +0.3638 | +0.0455 | 91874.4 | 23 |
| 15 | unchanged repeat of 14 on a second machine | identical | identical | identical | 23 |
| 19 | clock clustering: size 9, diameter 100 µm | +0.4594 | +0.0618 | 90813.3 | 4 |
| 22 | 19 + clock-buffer cloning + antenna margin 80% | +0.2807 | +0.0613 | 92327.3 | 0 |

The last four were level-3 clock buffers. This OpenROAD build stops
splitting the clock H-tree at 15 sinks per region and has no option for
it, so `openlane/nna/cts_split.tcl` clones any clock buffer with more than
10 loads right after CTS (same cell, same input net, half of the loads
each). It is mounted into the flow by `openlane/run_nna.sh` and is on by
default; `NNA_CTS_OVERLAY=0` reproduces runs 01-20. The price against run
19: 0.18 ns of setup slack and 1.7% more cell area. Run 19 is the better
layout if the real-load fanout limit is not required.

**M6 is closed at Level 1** (2026-11-13): SPEC criteria 8 (NNA GDS with DRC,
LVS and timing clean at 50 MHz) and 9 (area, cell count, frequency, power
estimate, FPGA utilization) are met for the NNA alone. Three limits are stated
rather than fixed:

- Fanout metric. OpenSTA's fanout check still reports 417 drivers over the
  limit of 10, because it counts antenna diodes as loads. No driver has
  more than 10 real (non-diode) loads. A sky130 diode pin has 0.000878 pF,
  0.5 to 0.6 of an ordinary gate input (0.001462 pF for and2_1/A, 0.001678
  pF for dfxtp_1/D), and slew and capacitance, which the limit protects,
  are measured directly and are clean at all nine corners.
- FPGA out-of-context hold is negative at the block boundary under the
  recorded I/O assumptions (see below); internal register timing passes.
- Level 2 (full SoC with SRAM macros, optional) was later attempted through
  T052, which Quân closed with a negative result on 2026-11-30. The kept run
  is `soc-25mhz-T042-d`; SPEC criterion 10(e) remains unmet (351 max slew
  violations outside the named exception / 284 max cap). Its reported zero
  antenna violations exclude SRAM inputs without gate area; see
  [the closure report](../AI/T052-BAOCAO.md) and SPEC limit (5).

The setup margin is thin (+0.28 ns of 20 ns), and the 50.7 MHz figure is
derived from that slack, not from a frequency sweep.
No RTL changes; UVM/formal/1,000-image results were not rerun.
See [OpenLane](openlane/README.md) and ../AI/T031-M6-KETQUA.md.

## MNIST power and Artix-7 reports

NNA functional activity estimate on the run-22 netlist: **3.707254 mW**,
TT/25°C/1.8 V, 50 MHz, selected MNIST image0; 375,560-cycle window
(7.5112 ms), **27.8459 µJ** (`reports/m6/power-22/`). Same method on other
netlists: run 19 3.650224 mW (`power-19/`); run 14 4.091753 mW and 30.7340
µJ (`power/`), reproduced exactly on the run-15 netlist (`power-15/`). Most
of the drop from run 14 is the smaller clock tree. Gate-level outputs match C and exported logits. Zero-delay
SAIF excludes glitches, CPU/external RAM and unmodeled physical-cell power;
this is an estimate for one image, not silicon power. [Method](sim/power/README.md).

| Top | LUT | FF | BRAM36 eq. | DSP | Toàn bộ setup/hold ns | Nội bộ setup/hold ns | Fmax nội bộ ước lượng MHz |
|---|---:|---:|---:|---:|---:|---:|---:|
| nna | 965 | 699 | 0 | 1 | +5.395 / -1.528 | +6.173 / +0.061 | 72.32 |
| soc | 2701 | 1603 | 24 | 5 | +6.201 / -1.249 | +6.201 / +0.051 | 72.47 |

Vivado2025.1, xc7a100tcsg324-1, out-of-context. **Global FPGA timing FAILS
hold under the recorded I/O assumptions**; internal register timing passes
50 MHz. Fmax is an internal setup-based estimate, not a frequency sweep or
full-interface operating frequency. Route and DRC pass; all coverage checks
are zero. [FPGA reproduction](fpga/README.md), [full report](../AI/T033-M6-REPORT.md).

## Not done or not re-checked

- M6 is closed at Level 1 (NNA only, OpenLane/sky130) with the three limits
  listed in the M6 section; details in [openlane/README.md](openlane/README.md).
  Full-SoC ASIC physical design (Level 2) was attempted through T052; criterion
  10(e) remains unmet on the kept T042-d run (see the closure report above).
  Silicon measurements have not been performed. OpenLane runs 01-14 and Vivado
  ran on the author's machine; OpenLane runs 15-26 and the power runs on runs 15, 19 and 22 ran on a
  second (cloud) machine with the same pinned image and PDK version. Vivado
  and the UVM run (Vivado xsim) have not been re-run on a second machine; on 2026-11-14 both were re-run
  on the author's machine at the latest commit and matched every number
  ([reports/m6/fpga-soc-rerun](reports/m6/fpga-soc-rerun), `fpga-nna-rerun`, `uvm-rerun`).
  The five formal tasks and the 1,000-image `make soc-mnist` were re-run
  there on 2026-11-14 with the same results
  ([reports/rerun-2026-11-14/](reports/rerun-2026-11-14/)).
- Setup slack is +0.28 ns at the slow corner. Runs 24-26 tried three flow
  changes to recover it (antenna repair margin, core utilization, repair
  slew/cap margins); none did ([EXPERIMENTS.md](openlane/EXPERIMENTS.md)).
  The worst path runs from the engine's input pointer through the address
  logic; shortening it needs an RTL change, which was not made.
- The whole SoC synthesises with Yosys to generic gates (`make soc-synth`:
  22,751 cells, 1,741 of them flip-flops, RAMs kept as memories). That is a
  smoke test only: no timing, no area against a real cell library.
- PicoRV32 itself is not verified here beyond running this firmware.
- The hand-optimised C baseline is C only; no assembly tuning and no `-O3` run.
- The demo firmware is 17 to 20 KB depending on the compiler (GCC 13.2 or
  16.1), so it does not fit the 8 KB CPU RAM proposed
  for the full-SoC hardening in SPEC section 9.

## License

Everything in this directory is under the Apache License 2.0 ([LICENSE](LICENSE)),
copyright 2026 Phạm Anh Quân, except `rtl/third_party/picorv32.v`, which is
PicoRV32 by YosysHQ under the ISC license (text in the header of that file).
The license covers the `SoC/` directory only, not the other projects in this
repository.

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
