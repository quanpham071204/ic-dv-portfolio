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

![Default Level 1 RTL: PicoRV32, memories, NNA and UART](docs/architecture.svg)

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

Status against [SPEC section 10](SPEC.md#10-success-criteria). "Met" uses
archived evidence; it does not mean every tool was re-run for this write-up.

| # | Criterion | Status | Key result | Source |
|---|---|---|---|---|
| 1 | UVM output equals C golden model | Met | 9 tests, 278 layers, 0 mismatches | `sim/uvm/run_uvm.sh 1`; [UVM reports](reports/m6/uvm-rerun/) |
| 2 | Defined functional coverage | Met | 100% | [UVM reports](reports/m6/uvm-rerun/) |
| 3 | NNA line / branch coverage | Met | statement 99.34% / branch 98.41% on the engine (xcrg reports statement coverage, counted as line; targets 95% / 90%) | [UVM reports](reports/m6/uvm-rerun/) |
| 4 | Formal properties, with stated scope | Met | 3 unbounded safety tasks; termination uses a written counting step; whole-run depth-80 check is bounded | [Formal scope and commands](formal/README.md); [re-run logs](reports/rerun-2026-11-14/formal/) |
| 5 | int8 MNIST accuracy | Met | 98.49% on 10,000 images (target 97%) | `make train` |
| 6 | Whole SoC equals C golden model | Met | 1,000/1,000 NNA images bit-exact; CPU C checked on 20 | `make soc-mnist SOC_IMAGES=1000 SOC_CIMAGES=20` |
| 7 | End-to-end speed-up on the same CPU | Measured | 33.59x vs reference C; 12.17x vs hand-optimised C (target 10x, GCC 13.2) | Same `make soc-mnist` command; measurement conditions below |
| 8 | NNA GDS: DRC, LVS, timing | Met | Run 35: 50 MHz, nine corners, 5% derate; setup +1.2762 ns / hold +0.0769 ns; DRC/LVS 0 | [Run 35 reports](reports/m6/run-35/) |
| 9 | Area, cells, frequency, power, FPGA reports | Measured | 76,636.0 µm²; 14,975 instances; 53.4 MHz slack-derived estimate (fixed 4 ns I/O delay); 3.251341 mW; NNA FPGA 965 LUT / 699 FF | [Run 35](reports/m6/run-35/), [power](reports/m6/power-35/), [FPGA](fpga/README.md); limits below |
| 10 | Whole-SoC SRAM GDS at 25 MHz | **Not met (10(e))** | T042-d: 351 slew outside exception / 284 cap; (a)–(d) within published limits | [T042 reports](reports/m6-l2/soc-T042/README.md), [SPEC v0.11](SPEC.md); [Level 2 limits below](#m6-level-2-whole-soc-with-sram-macros-not-met) |

Commands and archived reports are the evidence for the numbers below. M4, M5 results:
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
| NNA in UVM (xsim) | `sim/uvm/run_uvm.sh 1` | 9 tests, 278 layers, 0 mismatches; functional coverage 100 %; statement / branch 99.34 % / 98.41 % on the engine (xcrg) |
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

## M6 Level 1: physical-design result (NNA only)

**Run 35 (current default): PASS under the physical acceptance checks.**
50 MHz across all nine corners with a 5% timing derate: worst setup
+1.2762 ns, hold +0.0769 ns.
Slew/cap violations: 0/0; antenna: 0 nets/0 pins.
DRC Magic/KLayout/routing and LVS: [0, 0, 0, 0]; flow exit 0.
Cell area: 76636.0 µm²; 14,975 instances. Full evidence: reports/m6/run-35/.
No net drives more than 10 real (non-diode) loads.

**Correction (2026-12-28).** Runs 03-26 were checked without the 5% derate
they were configured for: the SDC computed `5 / 100` as an integer, which is 0
in Tcl. With the derate applied, the earlier default, run 22, fails setup at
-0.7987 ns ([STA rerun](reports/m6/run-22-derate/)). Run 35 fixes the SDC,
changes the synthesis strategy from `DELAY 0` to `AREA 3` and the antenna
repair margin from 80% to 65%.

How it got there (details in [openlane/EXPERIMENTS.md](openlane/EXPERIMENTS.md));
slacks of runs 14-22 are as reported then, without the derate:

| Run | Change | Setup ns | Hold ns | Cell µm² | Nets > 10 real loads |
|---|---|---:|---:|---:|---:|
| 14 | earlier clean run | +0.3638 | +0.0455 | 91874.4 | 23 |
| 15 | unchanged repeat of 14 on a second machine | identical | identical | identical | 23 |
| 19 | clock clustering: size 9, diameter 100 µm | +0.4594 | +0.0618 | 90813.3 | 4 |
| 22 | 19 + clock-buffer cloning + antenna margin 80% | +0.2807 | +0.0613 | 92327.3 | 0 |
| 22, 5% derate | same layout, corrected STA | -0.7987 | +0.0465 | 92327.3 | 0 |
| 35, 5% derate | 22 + `AREA 3` synthesis + antenna margin 65% | +1.2762 | +0.0769 | 76636.0 | 0 |

The last four in run 19 were level-3 clock buffers. This OpenROAD build stops
splitting the clock H-tree at 15 sinks per region and has no option for
it, so `openlane/nna/cts_split.tcl` clones any clock buffer with more than
10 loads right after CTS (same cell, same input net, half of the loads
each). It is mounted into the flow by `openlane/run_nna.sh` and is on by
default; `NNA_CTS_OVERLAY=0` reproduces runs 01-20. The price against run
19: 0.18 ns of setup slack and 1.7% more cell area. Run 19 is the better
layout if the real-load fanout limit is not required.

**M6 is closed at Level 1.** It was first closed on 2026-11-13 with a timing
derate that was 0% by mistake; run 35 (2026-12-28) meets the same criteria with
the intended 5%. SPEC criteria 8 (NNA GDS with DRC,
LVS and timing clean at 50 MHz) and 9 (area, cell count, frequency, power
estimate, FPGA utilization) are met for the NNA alone. The following limits remain:

- Fanout metric. OpenSTA's fanout check still reports 255 drivers over the
  limit of 10, because it counts antenna diodes as loads. No driver has
  more than 10 real (non-diode) loads. A sky130 diode pin has 0.000878 pF,
  0.5 to 0.6 of an ordinary gate input (0.001462 pF for and2_1/A, 0.001678
  pF for dfxtp_1/D), and slew and capacitance, which the limit protects,
  are measured directly and are clean at all nine corners.
- FPGA out-of-context hold is negative at the block boundary under the
  recorded I/O assumptions (see below); internal register timing passes.

The worst setup path ends at an output port (`mem_addr[31]`) and depends on the
assumed 20% I/O delay; the worst register-to-register setup slack is
+5.4757 ns. The 53.4 MHz figure is derived from the worst slack with the I/O
delay held at 4 ns, not from a frequency sweep. The hold margin is small (+0.0769 ns).
No RTL changes; UVM/formal/1,000-image results were not rerun.
See [OpenLane](openlane/README.md) and [AI/T031-M6-KETQUA.md](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T031-M6-KETQUA.md).

## M6 Level 2: whole SoC with SRAM macros (not met)

**Criterion 10 is not met: 10(e) still fails.** The kept run is
`soc-25mhz-T042-d`, at 25 MHz (40 ns). Level 2 uses 16 KB CPU RAM and
16 KB tensor RAM, each built from eight 2 KB SRAM macros, with reduced
firmware. These sizes differ from the default RTL shown in Architecture.
See [SPEC section 9](SPEC.md#9-physical-design-and-synthesis).

Progress from T040 to T042 ([source table](reports/m6-l2/soc-T042/README.md)).
Slew and cap are worst-corner violation counts; setup and hold are minimum
slack across the nine corners. Only the named SRAM input slew exception is
excluded; capacitance has no exception.

| Run (parent) | Slew outside exception | Cap | Setup ns | Hold ns |
|---|---:|---:|---:|---:|
| T040 | 1,143 | 560 | +7.018002378 | +0.024446668 |
| T042-a (T040) | 596 | 377 | +6.917584923 | +0.035065729 |
| T042-b (a) | 393 | 298 | +5.356316431 | +0.024774405 |
| T042-c (b) | 329 | 269 | +0.234535953 | +0.012309709 |
| T042-d (b), kept | 351 | 284 | +4.992063793 | +0.030384363 |

T042-d was kept because it retains **4.99 ns** of setup slack; c has only
**0.23 ns**, despite its lower slew/cap counts. Compared with T040, d reduces
slew violations by `(1143 - 351) / 1143 × 100 = 69.29%` (about 69%) and cap
violations by `(560 - 284) / 560 × 100 = 49.29%` (about 49%). Neither reaches
the required zero.

T042-d meets (a) KLayout DRC 0 on the final GDS and Magic DRC 0 outside
SRAM macros, (b) LVS match, (c) nonnegative setup and hold across all nine
corners, and (d) reported antenna violations 0 within checker coverage.
The original T042 table predates the Magic check; the later
[Magic review](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T042-RASOAT-MAGIC.md) and [SPEC v0.11](SPEC.md) record
completion of (a). These results carry all five limits in SPEC section 10:

- The SRAM timing library is TT-only and is reused at ss/ff; SRAM timing at
  those corners is not characterised.
- KLayout excludes five rules inside SRAM cells: `nwell.6`, `nsd.1`, `nsd.2`,
  `psd.1`, `psd.2`, as shipped in the PDK.
- Magic does not establish DRC inside the SRAM macros because it does not
  read some SRAM layers.
- The slew exception covers only the 208 named `addr0` / `wmask0` macro
  inputs with a 40 ps library limit; it does not waive capacitance checks.
- **Antenna limit (5):** the SRAM LEF has no `ANTENNAGATEAREA`, so OpenROAD
  skips those input pins. Reported zero antenna violations do not cover
  these SRAM inputs. T052 measured 125 nets missing SRAM gate area on B600;
  this is not a new measurement on T042-d ([corrected record](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T052-I5I7-DONG.md)).

T043–T052 tried further clock and data ECO chains; none established a result
that supersedes T042-d under the registered checks. Some offline candidates
improved partial metrics, but later flow steps, antenna coverage, routing
measurements or incomplete checks prevented closure. T052 closed with a
negative result on 2026-11-30, keeping T042-d and leaving 10(e) unmet.
That result does not prove every future ECO must fail; see the
[closure report](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T052-BAOCAO.md).

With slew/cap limits exceeded, slow input edges and large loads fall outside
the characterised library tables, so the affected timing numbers use
extrapolation. Positive setup slack of 4.99 ns on a 40 ns period is an
argument for margin, not signoff while those electrical limits remain
unmet. The TT-only SRAM models further limit the corner claims.

## MNIST power and Artix-7 reports

NNA functional activity estimate on the run-35 netlist: **3.251341 mW**,
TT/25°C/1.8 V, 50 MHz, selected MNIST image0; 375,560-cycle window
(7.5112 ms), **24.4215 µJ** (`reports/m6/power-35/`). Same method on other
netlists: run 22 3.707254 mW (`power-22/`); run 19 3.650224 mW (`power-19/`); run 14 4.091753 mW and 30.7340
µJ (`power/`), reproduced exactly on the run-15 netlist (`power-15/`). Most
of the drop from run 14 to 22 is the smaller clock tree. Gate-level outputs match C and exported logits. Zero-delay
SAIF excludes glitches, CPU/external RAM and unmodeled physical-cell power;
this is an estimate for one image, not silicon power. [Method](sim/power/README.md).

| Top | LUT | FF | BRAM36 eq. | DSP | Global setup/hold ns | Internal setup/hold ns | Estimated internal Fmax MHz |
|---|---:|---:|---:|---:|---:|---:|---:|
| nna | 965 | 699 | 0 | 1 | +5.395 / -1.528 | +6.173 / +0.061 | 72.32 |
| soc | 2701 | 1603 | 24 | 5 | +6.201 / -1.249 | +6.201 / +0.051 | 72.47 |

Vivado2025.1, xc7a100tcsg324-1, out-of-context. **Global FPGA timing FAILS
hold under the recorded I/O assumptions**; internal register timing passes
50 MHz. Fmax is an internal setup-based estimate, not a frequency sweep or
full-interface operating frequency. Route and DRC pass; all coverage checks
are zero. [FPGA reproduction](fpga/README.md), [full report](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T033-M6-REPORT.md).

## Lessons

- Use one bit-exact C reference, check it against independent cases and a
  Python model, and specify intermediate widths before implementing the
  arithmetic. A rounding addition can overflow even when the final output
  is only int8. [L08](SO-TAY-HOC.md#l08--phép-cộng-làm-tròn-có-thể-tràn-32-bit).
- Show that the tests can fail: inject bugs, then check that each stimulus
  both activates the bug and exposes it at a compared output.
  [L14–L15](SO-TAY-HOC.md#l14--test-qua-hết-ngay-lần-đầu-chưa-chứng-minh-được-gì).
- State the software baseline, compiler flags and timing interval beside a
  speed-up; a faster C implementation changes the ratio.
  [L28](SO-TAY-HOC.md#l28--nhanh-hơn-336-lần-đúng-theo-đặc-tả-nhưng-dễ-bị-hiểu-quá-mức).
- Treat zero violations as evidence only after checking tool completion,
  report timestamps and process exit status. An empty report can mean the
  tool died. [L54](SO-TAY-HOC.md#l54--công-cụ-chết-giữa-chừng-hiện-ra-như-0-lỗi-magic-drc-của-lượt-04).
- Freeze construction rules and acceptance checks before measuring; rebuild
  the input set independently during review. A correct measurement on the
  wrong candidate does not validate the registered experiment.
  [L68](SO-TAY-HOC.md#l68--người-làm-thêm-một-luật-ngoài-đăng-ký-vào-phép-dựng-số-đo-đúng-nhưng-không-còn-là-phép-thử-đã-đăng-ký).
- Check measurement resolution and model coverage before setting thresholds.
  GCell guides round wire lengths; absent SRAM gate-area data means antenna
  coverage is unknown, not zero violations.
  [L77](SO-TAY-HOC.md#l77--đo-bằng-guide-gcell-làm-tròn-chiều-dài-tên-có-escape-gây-lỗi-ba-lần-liên-tiếp-một-pdk-thiếu-model-thì-luật-phải-đo-được-không-thể-đạt).
- Define when to stop. Local route success does not establish whole-chip
  closure; repeated failures of the measurement infrastructure justify
  stopping screening and preserving a negative result.
  [L78](SO-TAY-HOC.md#l78--route-eco-cô-lập-sạch-không-có-nghĩa-là-chip-sạch-khi-hạ-tầng-đo-offline-liên-tục-phát-sinh-lỗi-mới-thì-đã-đến-lúc-dừng-sàng-lọc).

## Not done or not re-checked

- No silicon measurements. Level 1 scope and remaining physical limits are
  stated above; [Level 2](#m6-level-2-whole-soc-with-sram-macros-not-met)
  remains unmet. OpenLane runs 01–14 and Vivado ran on the author's machine;
  runs 15–26 and power runs on 15, 19 and 22 ran on a second cloud machine
  with the same pinned image and PDK. Vivado and UVM/xsim have not been
  re-run on a second machine. Their 2026-11-14 local re-runs matched the
  recorded numbers ([SoC FPGA](reports/m6/fpga-soc-rerun/),
  [NNA FPGA](reports/m6/fpga-nna-rerun/), [UVM](reports/m6/uvm-rerun/));
  the five formal tasks and 1,000-image SoC run also matched
  ([re-run evidence](reports/rerun-2026-11-14/)). These archived runs are
  separate from the checks performed for this write-up.
- Level 1 hold slack is small (+0.0769 ns at the fast corner), and the worst
  setup path is an output port that depends on the assumed 20% I/O delay.
- The kept Level 2 run uses the stock OpenLane 2.3.10 SDC, which has the same
  integer division, so its setup and hold figures were reported without the
  configured 5% derate. They have not been recomputed.
- Whole-SoC Yosys synthesis (`make soc-synth`: 22,751 generic cells,
  including 1,741 flip-flops, RAMs kept as memories) is a smoke test only;
  it gives no timing or area against a real cell library.
- PicoRV32 itself is not verified here beyond running this firmware.
- The hand-optimised C baseline has no assembly tuning or `-O3` run.
- The full demo firmware is 17–20 KB depending on compiler (GCC 13.2 or
  16.1), too large for the historical 8 KB CPU RAM proposal in SPEC section
  9. Level 2 instead uses the reduced firmware and 16 KB CPU RAM described
  above; the full demo remains outside that reduced configuration.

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
