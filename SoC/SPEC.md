# Specification: RISC-V SoC with a custom CNN accelerator

Status: v0.11 (2026-11-30). Records the Level 2 attempts (T040, T041,
T042 a–d and follow-up work through T052). The kept run is
`soc-25mhz-T042-d`: (a) KLayout DRC 0 and Magic DRC 0 outside the SRAM
macros; (b) LVS match; (c) nonnegative setup and hold slack at all nine
corners; (d) reported antenna violations 0 within checker coverage,
excluding SRAM inputs without gate area (limit (5) below); (e) not met,
with 351 max slew violations outside the named exception and 284 max cap
violations. Criterion 10 remains unmet. Sources: `reports/m6-l2/soc-T042/README.md`
and [`../AI/T042-RASOAT-MAGIC.md`](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T042-RASOAT-MAGIC.md). Quân chose to close T052 with a negative
result; see [`../AI/T052-BAOCAO.md`](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T052-BAOCAO.md). No design behaviour changes.
v0.10 (2026-11-15). Adds success criterion 10 for Level 2 (the
whole SoC with SRAM macros), with its named exceptions; approved by Quân
after layout runs 01 to 07 and 06L. No design behaviour changes.
v0.9 (2026-11-14). Records that the bounded whole-run formal check
`formal/nna_run.sby` now finishes and passes (section 8), and the repository
name (section 12). Approved by Quân. No design behaviour changes. Same day,
Quân chose the Level 2 memory sizes (section 9): 16 KB CPU RAM and 16 KB
tensor RAM, each built from 2 KB macros, with a reduced firmware.
v0.8 (2026-11-13). Records three decisions made during SoC
integration (M4) and approved by Quân: behaviour of unmapped addresses, the
exact PicoRV32 configuration, and synchronous RAM timing (all in section 4).
Also records the measured firmware size against the Level 2 memories
(section 9) and that M6 closed at Level 1 without a Level 2 attempt
(section 11). No accelerator behaviour changes.
v0.7 (2026-11-13). The formal scope for termination changed after
measuring what the tools can do (section 8); proposed by GPT/Codex, reviewed
and accepted by Claude.
v0.6 (2026-11-12): one clarification found while writing the RTL:
`CYCLES` equals the number of clock cycles in which `busy` is 1.
v0.5 (2026-11-11): second review round by Gemini (task T018) found no
blocking issue and five minor ambiguities; v0.5 settles all five (`irq_en`
on a soft-reset write, when `CYCLES` updates, the exact index formula, byte
lanes and unused APB signals, the address-check parameter).
v0.4 closes gaps found in Claude's own re-read
before any code is written: clock and reset, where weights come from, memory
region rules (the parameter ranges allow layers larger than the tensor RAM),
soft reset when idle, how cycles are measured, and two more risks. The numbers
in this file are checked by `tools/spec_check.py`.
v0.3 adds three points from the GPT review of the
learning notebook (task T017): exact accumulator width, the memory assumption
behind the formal progress proof, and soft-reset behaviour on the memory port.
v0.1 approved by Phạm Anh Quân; v0.2 fixes the
gaps found in the Gemini review (task T016): CPU stack moved out of the shared
RAM, exact arithmetic and memory layout, register bit fields, memory-port
protocol, error conditions, measurement conditions.
Working name: `pico-nn-soc` (open, see section 12).

## 1. Purpose

Build a small, complete system-on-chip that runs neural-network inference on a
custom hardware accelerator, and take it through the whole digital IC flow:
architecture, RTL, verification, physical design, and firmware.

The project is a portfolio piece for a master's application in IC design
(Taiwan, Fall 2027). The existing portfolio is verification-only (ACT4 on CVA6,
upstream PRs). This project keeps verification as the strongest part and adds
evidence for design, physical design and system integration.

No money is spent: every tool is free, no FPGA board is bought, and the chip is
made tape-out ready but is not fabricated.

## 2. Decisions already made

| Topic | Decision |
|---|---|
| CPU | PicoRV32, used as existing IP and not modified |
| Main workload | MNIST digit recognition with a small int8 CNN |
| Second workload | 3x3 image filtering (Sobel, blur) on the same accelerator |
| Stretch workload | Keyword spotting with 1-D convolution, audio features computed offline |
| Hardware | None. Verilator simulation, Vivado synthesis reports, OpenLane GDS |
| Authoring | Other AIs (Gemini, GPT) write RTL, testbench, firmware and scripts from task briefs; Claude supervises, checks results with real commands and keeps `SO-TAY-HOC.md` up to date; Quân reviews every milestone |
| Repository | A new public GitHub repository, created only after Quân approves name and push |

## 3. Scope

In scope:

- An accelerator ("NNA") for convolution and fully-connected layers.
- An SoC that joins PicoRV32, memories, the NNA and a UART.
- A bit-exact golden model and a training and quantization script.
- A UVM environment, assertions, formal proofs and coverage for the NNA.
- Firmware in C that runs the workloads with and without the accelerator.
- An RTL-to-GDS run on the SkyWater sky130 open PDK.
- A Vivado synthesis report for an Artix-7 part (no board needed).

Out of scope:

- Fabrication and any FPGA board bring-up.
- Verifying PicoRV32 itself (only a smoke test that it boots and runs code).
- Training features beyond one small script (no batch normalization in
  hardware; it is folded into weights before quantization).
- Kernel sizes above 3x3, stride above 1, padding in hardware.
- An operating system, external memory, or DMA to off-chip devices.

## 4. System architecture

```
            +-----------+     native mem bus     +----------------+
            | PicoRV32  |----------+-------------| CPU RAM        |
            | (RV32IM)  |          |             | code+data+stack|
            +-----------+          |             +----------------+
                 ^ irq             |             +----------------+
                 |                 +----mux------| Tensor RAM     |
                 |                 |     ^       | (shared)       |
                 |          +-------------+      +----------------+
                 |          | Bus bridge  |
                 |          | native->APB |
                 |          +-------------+
                 |             |       |
                 |          APB|    APB|
                 |        +------+  +------+   memory master port
                 +--------| NNA  |  | UART |   (NNA owns the tensor RAM
                          +------+  +------+    while it is busy)
                              |__________________________^
```

- PicoRV32 is configured as RV32IM so the software baseline uses a hardware
  multiplier. This keeps the reported speed-up honest.
- Peripherals sit on APB4. The CPU reaches them through one bridge.
- The CPU RAM holds code, constants, global data and the stack. The CPU can
  therefore keep running (polling, interrupt handler) while the NNA works.
- The tensor RAM holds images, weights and feature maps. It has one port,
  shared through a mux. While the NNA is busy it owns the port, and a CPU
  access to the tensor RAM is stalled until the NNA finishes. Firmware must not
  touch the tensor RAM during a run.
- The NNA interrupt is level-high, `irq = STATUS.done & CTRL.irq_en`, wired to
  PicoRV32 `irq[3]`. Firmware polls `STATUS` by default; an interrupt-driven
  variant is optional.
- All multi-byte values are little-endian.
- One clock, `clk`. One reset, `resetn`, active low and synchronous (sampled
  on the rising clock edge), the same convention as PicoRV32. Every register
  takes its reset value while `resetn` is low.
- PicoRV32 is built with `ENABLE_COUNTERS` so firmware can read the cycle
  counter (`rdcycle`), and with `ENABLE_IRQ` for the optional interrupt path.
  The full configuration (v0.8): `ENABLE_FAST_MUL` = 1 (single-cycle
  multiplier; `ENABLE_MUL` = 0), `ENABLE_DIV` = 1, `BARREL_SHIFTER` = 1,
  `COMPRESSED_ISA` = 0, `ENABLE_IRQ_QREGS` = 1, `ENABLE_IRQ_TIMER` = 0,
  `LATCHED_IRQ` = `0xFFFF_FFF7` (bit 3 is 0, so `irq[3]` is level-sensitive
  and matches the level-high NNA interrupt), reset vector `0x0000_0000`,
  interrupt vector `0x0000_0010`. The fast multiplier and barrel shifter are
  chosen so the software baseline is not slowed artificially.
- Both RAMs are synchronous single-port memories (v0.8): the address is
  registered and read data appears one cycle later, so every RAM access takes
  2 clock cycles (request, then `ready` with data). This matches block RAM on
  FPGA and SRAM macros on sky130. The tensor RAM arbiter adds no further wait
  cycle for the master that owns the port.
- Unmapped addresses (v0.8): a CPU access outside every region of the address
  map completes after one wait cycle; a read returns 0 and a write is
  ignored. An access inside the APB range that selects no slave completes as
  a normal APB transfer with the same result. Neither case traps or raises an
  interrupt. The SoC raises a one-cycle `bus_miss` output for the test bench;
  it is not connected to the CPU.
- Weights and biases are part of the firmware image in the CPU RAM. At start
  firmware copies them into the tensor RAM once. In simulation the test bench
  may preload them instead, to save simulation time; both ways must give the
  same result.

Address map:

| Region | Base | Size |
|---|---|---|
| CPU RAM | `0x0000_0000` | 32 KB |
| Tensor RAM | `0x1000_0000` | 64 KB |
| NNA registers | `0x4000_0000` | 4 KB |
| UART | `0x4000_1000` | 4 KB |

UART (transmit only, 8N1):

| Offset | Name | Content |
|---|---|---|
| `0x00` | `TXDATA` | bits 7:0, write starts transmission |
| `0x04` | `STATUS` | bit 0 `tx_busy` (read only) |
| `0x08` | `CLKDIV` | bits 15:0, clock cycles per bit; reset value 4; values below 2 behave as 2 |

A write to `TXDATA` while `tx_busy` is 1 is ignored.

NNA memory master port: the PicoRV32 native memory protocol (`mem_valid`,
`mem_ready`, `mem_addr[31:0]`, `mem_wdata[31:0]`, `mem_wstrb[3:0]`,
`mem_rdata[31:0]`). A transfer completes in the cycle where `mem_valid` and
`mem_ready` are both high; the slave may insert any number of wait cycles.
The NNA always uses word-aligned addresses and selects bytes with `mem_wstrb`.
The byte at address `A` sits in data bits `[8*A[1:0]+7 : 8*A[1:0]]` and is
written when `mem_wstrb[A[1:0]]` is 1. `mem_wstrb` is 0 on a read.

APB details: both slaves answer without wait states (`PREADY` is always 1),
never signal an error (`PSLVERR` is always 0), ignore `PSTRB` and `PPROT`, and
treat every write as a full 32-bit write. Register offsets use `PADDR[11:0]`;
a read of an unmapped offset returns 0 and a write to it is ignored.

In simulation the test bench may load the tensor RAM directly between runs
(for example the next test image). This is how more images than fit in 64 KB
are run; it is a test-bench facility, not part of the chip.

## 5. Accelerator (NNA)

One engine computes one layer per start command. A fully-connected layer is
run as a 1x1 convolution on a 1x1 feature map, so the same engine covers both.

Function of one run:

1. Read the input feature map, weights and biases from the tensor RAM.
2. For every output position and channel, accumulate
   `acc = bias + sum(input * weight)`. This and the rounding addition of step
   3 are computed exactly, with no wrap-around. The sum of products needs at
   most 28 signed bits (9 x 512 x 128 x 128 = 75,497,472) and the bias is 32
   bits. Bias plus sum plus the largest rounding term (2^30) stays inside a
   33-bit signed range, so the hardware uses a 33-bit signed accumulator. The C model uses
   64-bit integers.
3. Round and shift: if `shift > 0`, `v = (acc + (1 << (shift-1))) >>> shift`
   (arithmetic shift, half rounds up); if `shift == 0`, `v = acc`.
4. Saturate `v` to signed int8, range -128 to 127.
5. If ReLU is on, `v = max(v, 0)`.
6. If pooling is on, take the maximum over each 2x2 window with stride 2 on
   the signed values. When the convolution output height or width is odd, the
   last row or column is dropped (output size is the floor of half).
7. Write the output feature map to the tensor RAM, then set `done`.

Exact indexing (no kernel flip; this is what CNN frameworks call convolution
and mathematics calls cross-correlation). `Kh x Kw` is 1x1, 3x3, or 1x3
(height 1, width 3). `Hc = H - Kh + 1` and `Wc = W - Kw + 1` are the
convolution output sizes. For output position `(oh, ow)` and output channel
`co`, before pooling:

```
acc = bias[co] + sum over kh < Kh, kw < Kw, ci < Cin of
        in [((oh + kh) * W + (ow + kw)) * Cin + ci]
      * wgt[((co * Kh + kh) * Kw + kw) * Cin + ci]
```

Without pooling the result goes to `out[(oh * Wc + ow) * Cout + co]`. With
pooling, `Hout = Hc / 2` and `Wout = Wc / 2` (integer division), and
`out[(ph * Wout + pw) * Cout + co]` is the maximum of the four values at
`oh` in `{2ph, 2ph+1}` and `ow` in `{2pw, 2pw+1}`. All indices are byte
offsets from the corresponding start address (`bias[co]` is the 32-bit word at
`BIAS_ADDR + 4*co`).

The order of steps 3 to 6 is fixed. With ReLU off the output stays signed
int8 (needed for Sobel).

Memory layout:

- Feature maps: one byte per value, order height, width, channel (HWC); the
  channel index changes fastest. A 5x5x16 output is therefore already the flat
  400-element input of a following fully-connected layer, with no copying.
- Weights: one byte per value, order `[Cout][Kh][Kw][Cin]`.
- Biases: one signed 32-bit word per output channel.
- `SRC_ADDR`, `WGT_ADDR`, `BIAS_ADDR` and `DST_ADDR` must be multiples of 4.
- Region sizes in bytes: input `H x W x Cin`; weights `Cout x Kh x Kw x Cin`;
  biases `4 x Cout`; output `Hout x Wout x Cout`.
- The register ranges allow layers far larger than the 64 KB tensor RAM (the
  largest weight set alone is 32 x 9 x 512 = 147,456 bytes). The NNA checks
  only the four start addresses, not the region lengths. Firmware is
  responsible for making every region fit inside the tensor RAM and for
  keeping the output region from overlapping the other three. If it does not,
  the NNA still finishes and sets `done`, but the memory contents are
  undefined. The tensor RAM decodes only the low 16 address bits, so an access
  past its end wraps around instead of reaching another device.
- The NNA reads and writes whole 32-bit words. Bytes of the last word of the
  output region that lie beyond the region are left unchanged (their write
  strobes stay 0).

Parameters set per layer:

| Parameter | Range |
|---|---|
| Input height, width | 1 to 32 |
| Input channels | 1 to 512 |
| Output channels | 1 to 32 |
| Kernel | 1x1, 3x3, and 1x3 (for the 1-D stretch workload) |
| Stride, padding | 1, none ("valid") |
| Output shift | 0 to 31 |
| ReLU, max-pool 2x2 | on or off, independently |

Data formats: int8 activations and weights, int32 biases, power-of-two
scaling only. The simple scaling keeps the datapath to one multiplier-adder
and makes the golden model easy to match bit for bit.

Register map (APB4, 32-bit):

| Offset | Name | Fields (bit range, access) | Reset |
|---|---|---|---|
| `0x00` | `CTRL` | `start` [0] write 1 to start, reads 0; `soft_reset` [1] write 1, reads 0; `irq_en` [2] RW | 0 |
| `0x04` | `STATUS` | `busy` [0] RO; `done` [1] write 1 to clear; `error` [2] write 1 to clear | 0 |
| `0x08` | `SRC_ADDR` | [31:0] RW, input feature map address | 0 |
| `0x0C` | `WGT_ADDR` | [31:0] RW, weights address | 0 |
| `0x10` | `BIAS_ADDR` | [31:0] RW, biases address | 0 |
| `0x14` | `DST_ADDR` | [31:0] RW, output address | 0 |
| `0x18` | `DIM` | `width` [5:0] RW; `height` [13:8] RW | 0 |
| `0x1C` | `CHAN` | `cin` [9:0] RW; `cout` [21:16] RW | 0 |
| `0x20` | `CFG` | `kernel` [1:0] RW (0 = 1x1, 1 = 3x3, 2 = 1x3); `shift` [12:8] RW; `relu` [16] RW; `pool` [17] RW | 0 |
| `0x24` | `CYCLES` | [31:0] RO, clock cycles from `start` to `done` of the last run | 0 |

Unused bits read as 0 and ignore writes. A start also clears `done` and
`error`.

A configuration is illegal, and a start with it sets `error` and `done`
without any memory access, when any of these holds:

- `height` or `width` is 0 or above 32, or smaller than the kernel in that
  direction;
- `cin` is 0 or above 512; `cout` is 0 or above 32;
- `kernel` is 3;
- `pool` is on and the convolution output is smaller than 2x2;
- any of the four addresses is not a multiple of 4 or lies outside the tensor
  RAM. The check is `TENSOR_BASE <= addr < TENSOR_BASE + TENSOR_RAM_BYTES`,
  with RTL parameters `TENSOR_BASE` (default `0x1000_0000`) and
  `TENSOR_RAM_BYTES` (default 65,536, a power of two; 16,384 at Level 2).

Other required behaviour:

- Writes to the configuration registers and to `start` while busy are ignored.
- Soft reset while busy returns the engine to idle and releases the tensor RAM
  within 4 clock cycles; `done` and `error` are cleared and the output memory
  may be partly written. A memory request that is still waiting is withdrawn
  (`mem_valid` goes low without `mem_ready`); this is the only case where the
  NNA drops a request, and the memory must tolerate it.
- Soft reset while idle only clears `done` and `error`. Configuration
  registers and `irq_en` keep their values in both cases.
- `irq_en` is updated from bit 2 on every write to `CTRL` in which
  `soft_reset` is 0, also while busy. A write with `soft_reset` = 1 leaves
  `irq_en` unchanged.
- If `start` and `soft_reset` are written as 1 in the same write, soft reset
  wins and no run starts.
- `CYCLES` changes only at the moment `done` is set: it takes the number of
  clock cycles from the cycle after the accepted `start` up to and including
  the cycle in which `done` is set, or 0 if the run ended in `error`. While
  busy it still shows the previous run's value, and a soft reset leaves it
  unchanged. Stated another way: `busy` rises in the cycle after the accepted
  `start` and falls in the cycle after the last output write completes, and
  `CYCLES` is the number of cycles in which `busy` is 1.

## 6. Workloads

MNIST network (5,224 weight bytes and 34 biases):

| Layer | Operation | Output size |
|---|---|---|
| 1 | conv 3x3, 1 to 8 channels, ReLU, pool | 13 x 13 x 8 |
| 2 | conv 3x3, 8 to 16 channels, ReLU, pool | 5 x 5 x 16 |
| 3 | fully connected, 400 to 10 | 10 |

The firmware runs the network twice per image: once in plain C on the CPU and
once through the NNA. It prints the predicted digit and the cycle counts of
both runs.

Image filtering: Sobel and box blur on a 28x28 or 32x32 grayscale image, one
NNA run per filter, compared with the C version.

Keyword spotting (stretch, only after everything else is done): a small 1-D
CNN on precomputed audio features, using the 1x3 kernel mode. The 2x2 pooling
of version 1 cannot be used on a feature map of height 1, so this workload
either runs without pooling or needs a 1x2 pooling mode added later.

Tensor RAM use of the MNIST demo, in bytes: weights 5,224 and biases 136; input
image 784; layer outputs 1,352, 400 and 10. Total 7,906 of 65,536.

## 7. Golden model

- A Python script trains the MNIST network, folds and quantizes it, and exports
  weights and test images.
- One C implementation of the layer arithmetic is the single reference. It is
  used in three places: as the software baseline in firmware, as the reference
  model in the UVM scoreboard (through DPI-C; a SystemVerilog model is the
  fallback if DPI in xsim proves troublesome), and as a host program checked
  against the Python quantized model.
- "Correct" always means bit-exact equality with this C model.

## 8. Verification

Block level, NNA, in UVM (Vivado xsim 2025.1, already shown to run UVM on this
machine):

- APB agent that drives the registers.
- Memory agent that answers the NNA memory port from a memory model, with
  random wait states.
- Scoreboard that compares every output byte with the golden model.
- Tests: directed tests for each kernel mode, constrained-random layer
  configurations, corner sizes (1x1 map, maximum sizes), saturation, illegal
  configuration, back-to-back runs, soft reset while busy, register access.
- Functional coverage: each parameter range, crosses of kernel with ReLU and
  pooling, saturation in both directions, wait-state patterns, every error and
  reset scenario.
- Assertions (SVA): APB protocol rules, memory-port handshake, engine state
  machine safety (no memory access when idle, `done` only after the last write).

Formal (SymbiYosys):

- Unbounded proofs for the APB slave interface properties and for the
  soft-reset path (idle within 4 cycles).
- "A start always reaches `done`" is not proven as one machine-checked
  theorem. Whole-run bounded model checking did not scale: with every
  dimension at most 2 (longest run 84 cycles) the solver needed 49 minutes to
  reach step 99. Instead three things are proven by induction for every legal
  configuration: the loop counters stay in range; every multiply-accumulate
  and every output write strictly advances the loop index or ends its loop;
  and with a memory that answers within `B` wait cycles and no soft reset,
  the engine completes one unit of work at least every `2B + 5` cycles
  (proven for `B = 2`). Termination follows from these by the counting
  argument written in `formal/README.md`. That last step is a written
  derivation, not a solver result.
- The whole-run check is kept as `formal/nna_run.sby` (dimensions at most 2,
  no memory waits, depth 80). Earlier runs timed out. On 2026-11-14 it
  passed to depth 80 in 296 s with oss-cad-suite 2026-11-14 (Yosys 0.71+34,
  Boolector 3.2.4); logs in `reports/rerun-2026-11-14/formal/`. It remains a
  bounded check of small configurations, not the termination proof. A
  time-out is reported as inconclusive, never as a pass.

System level (Verilator): the real firmware runs on the full SoC RTL; UART
output and tensor RAM contents are compared with the golden model.

Regression: one command runs everything and prints a pass or fail table.
Lint and the Verilator system tests also run in GitHub Actions.

## 9. Physical design and synthesis

- OpenLane on sky130A, run in WSL.
- Level 1 (required): harden the NNA alone to GDS with clean DRC, LVS and
  timing.
- Level 2 (target): harden the full SoC with sky130 SRAM macros. The open
  sky130 OpenRAM macros come in 1, 2, 4 and 8 KB sizes, so this level uses
  reduced memories, proposed 8 KB CPU RAM and 16 KB tensor RAM (three 8 KB
  macros). The MNIST demo needs 7,906 bytes of tensor RAM and fits.
  Measured at M4 (v0.8): the demo firmware is 17 to 20 KB depending on the
  compiler, of which 5,384 bytes are weights, so it does not fit 8 KB.
  Level 2 would need a 32 KB CPU RAM, or a firmware without the self-tests
  and the C baseline. Level 2 was not attempted before 2026-11-14.
  Decided on 2026-11-14 (plan B in `openlane/LEVEL2-PLAN.md`): the pinned
  PDK has only 1 KB and 2 KB macros, with TT timing only, so Level 2 uses
  16 KB CPU RAM and 16 KB tensor RAM, each as eight 2 KB macros, and a
  reduced firmware that runs the MNIST demo on the NNA without the
  self-tests and the C baseline. The RTL default (32 KB and 64 KB, RAMs
  from flip-flops) is unchanged.
  Level 2 was later attempted in T040, T041 and T042 a–d, with follow-up
  work through T052. On 2026-11-30 Quân closed T052 with a negative result,
  keeping `soc-25mhz-T042-d`; criterion 10(e) remains unmet (351 max slew
  violations outside the named exception and 284 max cap violations).
  See [`../AI/T052-BAOCAO.md`](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T052-BAOCAO.md) and the v0.11 status above for (a)–(d).
- Timing is signed off at 50 MHz across the standard OpenLane corners with a
  5% timing derate; the
  typical corner is `tt_025C_1v80`. Power is estimated from the switching
  activity of one MNIST inference.
- Vivado out-of-context synthesis and implementation for an Artix-7 part,
  reporting LUTs, flip-flops, block RAM, DSP blocks and maximum frequency.

## 10. Success criteria

Each item is measured by a command and recorded with its output; none is
claimed before it is run.

| # | Criterion | Target |
|---|---|---|
| 1 | NNA output equals the golden model in every UVM test | 100% of tests pass |
| 2 | Functional coverage of the defined cover points | 100% |
| 3 | Code coverage of the NNA (line, branch) | at least 95%, 90%; every hole explained |
| 4 | Formal properties | all proven |
| 5 | MNIST accuracy of the int8 network on the 10,000 test images (golden model) | at least 97% |
| 6 | SoC run on Verilator matches the golden model | at least 1,000 images, all bit-exact |
| 7 | Inference speed-up, NNA against plain C on the same CPU | measured and reported; target at least 10 times end to end |
| 8 | NNA GDS | DRC, LVS and timing clean at the chosen clock |
| 9 | Reports | area, cell count, maximum frequency, power estimate, FPGA utilization |
| 10 | Level 2 (whole SoC with SRAM macros, optional) GDS at 25 MHz | (a) KLayout DRC 0 on the final GDS and Magic DRC 0 outside the macros; (b) LVS match; (c) setup and hold slack not negative at all nine corners; (d) 0 antenna violations; (e) 0 max slew and 0 max cap violations, except the named macro-pin exception below |

Criterion 7 is a target, not a promise: the real number is whatever the
measurement gives, and it is reported either way. Measurement conditions:
firmware built with `riscv64-unknown-elf-gcc -O2 -march=rv32im -mabi=ilp32`;
cycles counted for the whole network from the first layer's start to the last
layer's result, including the CPU's register writes and polling. Firmware
reads the CPU cycle counter (`rdcycle`) before and after each of the two runs;
the copy of weights into the tensor RAM is outside the measured interval for
both.

Criterion 10 is judged on the run's reports, read as notebook lesson L54
asks (the tool finished, the report was written after the step began, no
out-of-memory kill), and is stated together with these limits: (1) the
SRAM macros have a TT-only timing library, so their timing at the ss and
ff corners is not characterised; (2) KLayout's sky130 deck excludes five
rules (nwell.6, nsd.1, nsd.2, psd.1, psd.2) inside SRAM cells, as shipped
in the PDK; (3) Magic DRC is not used inside the macros, because Magic
does not read some SRAM layers (run 06L); (4) the named exception to (e):
the macro inputs addr0 and wmask0 (208 pins) have a 40 ps max_transition
in the macro library, which no run has met at any corner. (5) The LEF for
`sky130_sram_2kbyte_1rw1r_32x512_8` has no `ANTENNAGATEAREA`;
OpenROAD's antenna checker skips input pins without gate area. The reported
0 antenna violations in (d) therefore do not cover these SRAM input pins.
T052 measured 125 nets missing SRAM gate area on B600 (not a new measurement
on T042-d); see [`../AI/T052-I5I7-DONG.md`](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T052-I5I7-DONG.md), section 2 and its correction.
This is a coverage limit, not a change to any criterion or threshold. 50 MHz for
Level 2 is a further target, not part of criterion 10.

Criterion 4 means: every inductive proof listed in section 8 under "Formal"
passes, and the limits of what is proven (the written counting step, the
inconclusive whole-run check) are stated next to the result.

## 11. Milestones

| # | Milestone | Done when |
|---|---|---|
| M0 | Repository and tools | Repo skeleton, lint and one Verilator "hello" test pass in CI |
| M1 | Golden model | Training script, C model and exported weights; criterion 5 met |
| M2 | NNA RTL | Directed self-checking tests pass against the golden model |
| M3 | NNA verification | Criteria 1 to 4 met |
| M4 | SoC integration | PicoRV32 boots, UART prints, MNIST runs through the NNA; criterion 6 met |
| M5 | Measurements and second workload | Criterion 7 measured; image filter demo runs |
| M6 | Physical design | Criteria 8 and 9 met for Level 1 (closed 2026-11-13). Level 2 was attempted; criterion 10 remains unmet (10(e)). Keep `soc-25mhz-T042-d` (351 max slew / 284 max cap); Quân closed T052 with a negative result on 2026-11-30. See [`../AI/T052-BAOCAO.md`](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T052-BAOCAO.md) |
| M7 | Write-up | README with architecture figure, results table and reproduction steps (closed 2026-12-01). See [`../AI/M7-BAOCAO.md`](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/M7-BAOCAO.md) |

Rough effort: 6 to 8 weeks at a steady pace. M3 and M6 carry the most risk.

Review rule: at the end of each milestone Claude gives Quân a short
walkthrough of what was built and why, and Quân reviews before the next
milestone starts. The aim is that Quân can explain every block in an interview.

## 12. Open questions

1. Repository name: settled on 2026-11-14, the repository is
   `ic-dv-portfolio` (it also holds `Riscv/` and `CVA6/`). The SoC project
   keeps the working name `pico-nn-soc`.
2. License: settled on 2026-11-13, Apache-2.0 for the `SoC/` directory
   (`LICENSE`); PicoRV32 stays under ISC.
3. Clock target for sky130: 50 MHz, revised after the first OpenLane run if
   it cannot be met.

Settled on 2026-11-11: the name stays a placeholder for now; tool installs are
approved; the README will state that the code was written with AI assistance
and reviewed by Quân. Verilator, Yosys, SymbiYosys, the RISC-V GCC and Vivado
were already on the machine; PyTorch was installed in a WSL virtual
environment; OpenLane waits for Docker Desktop (needed only at M6).

## 13. Risks

| Risk | Mitigation |
|---|---|
| sky130 SRAM macros are hard to place and route | Level 1 does not depend on them; Level 2 is a target, not a requirement |
| DPI-C in xsim is awkward | Fall back to a SystemVerilog reference model |
| Open-source formal tools support only part of SystemVerilog | Keep formal properties in a simple subset, in formal-only include files (Yosys does not support bind) |
| Speed-up below target | Report the measured value; the datapath can be widened in a later version |
| Scope growth from the stretch workload | Keyword spotting starts only after M7 |
| Power-of-two scaling costs accuracy and criterion 5 (97%) is missed | Try quantization-aware training first; if still short, report the measured accuracy and the reason |
| Code coverage report from xsim (`xcrg`) has not yet worked on this machine | Resolved in M3: functional and code reports exported; inspect RTL module scores |
