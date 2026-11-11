# Specification: RISC-V SoC with a custom CNN accelerator

Status: draft v0.1 (2026-11-11), waiting for review by Phạm Anh Quân.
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
| Authoring | Claude writes RTL, testbench, firmware and scripts; Quân reviews every milestone |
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
            | PicoRV32  |----------+-------------| Instruction RAM|
            | (RV32IM)  |          |             +----------------+
            +-----------+          |
                 ^ irq             |             +----------------+
                 |                 +----mux------| Data RAM       |
                 |                 |     ^       | (shared)       |
                 |          +-------------+      +----------------+
                 |          | Bus bridge  |
                 |          | native->APB |
                 |          +-------------+
                 |             |       |
                 |          APB|    APB|
                 |        +------+  +------+   memory master port
                 +--------| NNA  |  | UART |   (NNA owns the data RAM
                          +------+  +------+    while it is busy)
                              |__________________________^
```

- PicoRV32 is configured as RV32IM so the software baseline uses a hardware
  multiplier. This keeps the reported speed-up honest.
- Peripherals sit on APB4. The CPU reaches them through one bridge.
- Code lives in the instruction RAM. Images, weights and feature maps live in
  the data RAM.
- The data RAM has one port, shared through a mux. While the NNA is busy it
  owns the port and CPU accesses to the data RAM are stalled. The CPU waits
  for the NNA interrupt or polls its status register.
- The UART is transmit-only and prints results in simulation.

Address map (to be fixed in the plan):

| Region | Base | Size |
|---|---|---|
| Instruction RAM | `0x0000_0000` | 32 KB |
| Data RAM | `0x1000_0000` | 64 KB |
| NNA registers | `0x4000_0000` | 4 KB |
| UART | `0x4000_1000` | 4 KB |

## 5. Accelerator (NNA)

One engine computes one layer per start command. A fully-connected layer is
run as a 1x1 convolution on a 1x1 feature map, so the same engine covers both.

Function of one run:

1. Read the input feature map, weights and biases from the data RAM.
2. For every output position and channel, accumulate
   `sum(input * weight) + bias` in 32 bits.
3. Shift right by a per-layer amount with rounding, saturate to int8.
4. Optionally apply ReLU, then optionally 2x2 max-pooling.
5. Write the output feature map to the data RAM, raise `done` and the interrupt.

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

| Offset | Name | Content |
|---|---|---|
| `0x00` | `CTRL` | start, soft reset, interrupt enable |
| `0x04` | `STATUS` | busy, done, error (illegal configuration) |
| `0x08` | `SRC_ADDR` | input feature map address |
| `0x0C` | `WGT_ADDR` | weights address |
| `0x10` | `BIAS_ADDR` | biases address |
| `0x14` | `DST_ADDR` | output address |
| `0x18` | `DIM` | input height, width |
| `0x1C` | `CHAN` | input channels, output channels |
| `0x20` | `CFG` | kernel, shift, ReLU enable, pool enable |
| `0x24` | `CYCLES` | clock cycles used by the last run |

Required behaviour at the edges:

- A start with an illegal configuration sets `error`, does not touch memory,
  and does not hang.
- Writes to configuration registers while busy are ignored.
- Soft reset while busy returns the engine to idle within a bounded number of
  cycles and releases the data RAM.

## 6. Workloads

MNIST network (about 5.3 KB of parameters):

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
CNN on precomputed audio features, using the 1x3 kernel mode.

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

Formal (SymbiYosys): prove the APB slave interface properties and that the
engine always returns to idle after a start or a soft reset.

System level (Verilator): the real firmware runs on the full SoC RTL; UART
output and data RAM contents are compared with the golden model.

Regression: one command runs everything and prints a pass or fail table.
Lint and the Verilator system tests also run in GitHub Actions.

## 9. Physical design and synthesis

- OpenLane on sky130A, run in WSL.
- Level 1 (required): harden the NNA alone to GDS with clean DRC, LVS and
  timing.
- Level 2 (target): harden the full SoC with sky130 SRAM macros. Memory sizes
  may be reduced for this level; the reduction is stated in the report.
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

Criterion 7 is a target, not a promise: the real number is whatever the
measurement gives, and it is reported either way.

## 11. Milestones

| # | Milestone | Done when |
|---|---|---|
| M0 | Repository and tools | Repo skeleton, lint and one Verilator "hello" test pass in CI |
| M1 | Golden model | Training script, C model and exported weights; criterion 5 met |
| M2 | NNA RTL | Directed self-checking tests pass against the golden model |
| M3 | NNA verification | Criteria 1 to 4 met |
| M4 | SoC integration | PicoRV32 boots, UART prints, MNIST runs through the NNA; criterion 6 met |
| M5 | Measurements and second workload | Criterion 7 measured; image filter demo runs |
| M6 | Physical design | Criteria 8 and 9 met for Level 1; Level 2 attempted |
| M7 | Write-up | README with architecture figure, results table and reproduction steps |

Rough effort: 6 to 8 weeks at a steady pace. M3 and M6 carry the most risk.

Review rule: at the end of each milestone Claude gives Quân a short
walkthrough of what was built and why, and Quân reviews before the next
milestone starts. The aim is that Quân can explain every block in an interview.

## 12. Open questions

1. Repository name (`pico-nn-soc` is a placeholder).
2. License: Apache-2.0 is proposed (PicoRV32 is ISC and compatible).
3. Clock target for sky130: 50 MHz is proposed and will be revised after the
   first OpenLane run.
4. Tools that must be installed and need approval first: OpenLane (Docker in
   WSL), OSS CAD Suite (SymbiYosys), a RISC-V 32-bit GCC, PyTorch.
5. Whether the README states that the code was written with AI assistance.

## 13. Risks

| Risk | Mitigation |
|---|---|
| sky130 SRAM macros are hard to place and route | Level 1 does not depend on them; Level 2 is a target, not a requirement |
| DPI-C in xsim is awkward | Fall back to a SystemVerilog reference model |
| Open-source formal tools support only part of SystemVerilog | Keep formal properties in a simple subset, in a separate bind file |
| Speed-up below target | Report the measured value; the datapath can be widened in a later version |
| Scope growth from the stretch workload | Keyword spotting starts only after M7 |
