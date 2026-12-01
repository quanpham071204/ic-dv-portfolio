# ic-dv-portfolio

Digital IC design and verification projects by Phạm Anh Quân. The main
project is **pico-nn-soc**: a PicoRV32 SoC with a custom int8 CNN accelerator,
from a C reference model through RTL, verification, firmware and sky130
physical design.

Start with [SoC/README.md](SoC/README.md) for the architecture figure,
acceptance criteria, results, limits and reproduction commands.

| Project | Contents and evidence |
|---|---|
| [SoC/](SoC/README.md) — main project | PicoRV32, shared tensor RAM, APB, UART and a custom convolution / fully-connected engine. MNIST and image filtering checked bit for bit against C; UVM, formal, mutation tests, ASIC and FPGA reports. |
| [Riscv/](Riscv/TIEN_DO.md) | Floating-point verification work for the RISC-V Architectural Test Suite (ACT4): BF16 with FLEN=64 (ZfbfminD), conversion rounding-mode studies, patches and mutation-test evidence. The progress log records why the planned individual ACT4 upstream contributions were redirected to a personal study and CVA6 work. |
| [CVA6/](CVA6/study5/README.md) | ACT4 floating-point and privileged-test studies, failure classification and PR investigation. Includes a [Sv39 smoke-test linker-path patch and report](CVA6/TU_LIEU_PR3672.md), [F/D test configuration and results](CVA6/study4/README.txt), and [CBO permission-fix evaluation](CVA6/study5/README.md). These are dated research records; they do not establish current upstream PR status. |

SoC highlights (recorded results; sources and measurement conditions in the
[SoC README](SoC/README.md)):

| What | Recorded result | Evidence |
|---|---|---|
| Golden model and RTL | 34/34 hand-computed C cases; 322 RTL layers byte-exact | `make model-test`, `make rtl-test` in `SoC/` |
| NNA verification | UVM: 9 tests, 278 layers, 0 mismatches; functional coverage 100%; statement / branch 99.34% / 98.41% on the engine | [UVM reports](SoC/reports/m6/uvm-rerun/) |
| MNIST | 98.49% int8 accuracy on 10,000 images; whole-SoC NNA 1,000/1,000 images bit-exact | `make train`; `make soc-mnist SOC_IMAGES=1000 SOC_CIMAGES=20` |
| Speed-up on PicoRV32 | 33.59x vs reference C; 12.17x vs hand-optimised C, GCC 13.2, including register writes and polling | Same `make soc-mnist` command; compiler dependence described in the SoC README |
| M6 Level 1, NNA only | Run 22 at 50 MHz across nine corners; setup +0.2807 ns / hold +0.0613 ns; cell area 92,327.3 µm² | [Run 22 reports](SoC/reports/m6/run-22/) |
| M6 Level 2, whole SoC with SRAM | **Not met (10(e))**: kept T042-d has 351 slew violations outside the named exception / 284 cap violations; SRAM antenna coverage is incomplete | [Level 2 results and all published limits](SoC/README.md#m6-level-2-whole-soc-with-sram-macros-not-met) |

To reproduce the short SoC checks, install the tools listed in the
[reproduction instructions](SoC/README.md#reproduce), then run:

```bash
cd SoC
make check lint
make rtl-test
make soc-test
```

No silicon measurements or FPGA board bring-up are claimed. Level 1 is an
NNA-only physical-design result; whole-SoC Level 2 remains unmet, and the
FPGA reports have negative global hold slack under their recorded I/O
assumptions. See the SoC README for the scope of formal checks, power
estimates and other limits.

**How this was made.** The SoC RTL, test benches, firmware and scripts were
written with assistance from Claude, GPT and Gemini, working from a written
specification. Phạm Anh Quân reviews each milestone. The results are tied to
executed commands and archived reports; missing checks and negative results
are stated explicitly. The Vietnamese [learning notebook](SoC/SO-TAY-HOC.md)
records the reasoning and mistakes. The other directories retain their
own research notes and reports.

**License.** [SoC/](SoC/LICENSE) uses Apache License 2.0, with the unmodified
PicoRV32 IP under ISC as documented in its
[third-party notice](SoC/rtl/third_party/README.md). This license covers only
`SoC/`; consult each other directory and its source notices for applicable
terms.
