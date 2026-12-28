# ic-dv-portfolio

Digital IC design and verification projects by Phạm Anh Quân. The main
project is **pico-nn-soc**: a PicoRV32 SoC with a custom int8 CNN accelerator,
from a C reference model through RTL, verification, firmware and sky130
physical design. This portfolio is aimed at design verification (DV) work, so
the verification evidence comes first.

## Verification

The accelerator (NNA) is verified at block level with a UVM 1.2 environment,
SVA assertions, formal proofs and mutation audits. Every layer is compared
byte for byte against the C golden model.

| What | Recorded result | Evidence |
|---|---|---|
| UVM regression | 9 tests, 278 layers, 0 mismatches, 0 `UVM_ERROR`, seed 1 | [summary](SoC/reports/m6/uvm-rerun/summary.txt), [logs](SoC/reports/m6/uvm-rerun/) |
| Functional coverage | 100%: kernel x ReLU x pool cross, size ranges, saturation, 12 illegal-configuration causes, soft-reset and busy scenarios | [functional report](SoC/reports/m6/uvm-rerun/functional-coverage/) |
| Code coverage | `nna_regs` 100 / 100 / 100 (statement / branch / condition); `nna_engine` 99.34 / 98.41 / 100 | [code report](SoC/reports/m6/uvm-rerun/code-coverage/) |
| Assertions | 8 groups (APB protocol, memory handshake, busy/start, soft reset) active in every test | [`nna_sva`](SoC/sim/uvm/nna_if.sv) |
| Formal (SymbiYosys) | Register, system-safety and loop-progress proofs pass; a start reaching `done` follows from proven progress properties plus a written argument, not one solver theorem | [formal README](SoC/formal/README.md) |
| Mutation audit | 33/33 formal mutants give a counterexample; 8/8 UVM mutants killed | [`m3-results.json`](SoC/verification/m3-results.json) |
| Golden model and RTL | 34/34 hand-computed C cases; 322 RTL layers byte-exact | `make model-test`, `make rtl-test` in `SoC/` |
| MNIST on the SoC | 98.49% int8 accuracy on 10,000 images; 1,000/1,000 images bit-exact through the whole SoC | `make train`; `make soc-mnist SOC_IMAGES=1000 SOC_CIMAGES=20` |

Read next:

- [Verification plan](SoC/docs/VERIFICATION-PLAN.md): feature to test to coverpoint table, closure and known gaps.
- [UVM walkthrough](SoC/docs/UVM-WALKTHROUGH.md): environment, scoreboard, coverage and assertions, component by component.
- [SoC README](SoC/README.md): architecture figure, acceptance criteria, all results and limits.

### Running the UVM tests

The UVM environment targets Vivado xsim 2025.1. The recorded regression ran on
Windows with `sim/uvm/run_uvm.sh` (Git Bash; the script calls the `.bat`
launchers). Without Vivado, read the committed logs and reports linked above.

On Linux the four tool commands are the same, since Vivado installs the same
`xsc`, `xvlog`, `xelab` and `xsim` launchers. This has not been run in this
repository, so it is unverified:

```bash
cd SoC
xsc sim/uvm/nna_dpi.c model/nna_ref.c -gcc_compile_options "-Imodel"
xvlog -sv -L uvm rtl/nna.sv rtl/nna_regs.sv rtl/nna_engine.sv sim/uvm/nna_if.sv sim/uvm/nna_uvm_pkg.sv sim/uvm/tb_top.sv
xelab -L uvm -sv_lib dpi tb_top -s nna_uvm -cc_type sbct -timescale 1ns/1ps
xsim nna_uvm -R -testplusarg UVM_TESTNAME=nna_directed_test -sv_seed 1
```

The other eight test names are listed in the
[UVM README](SoC/sim/uvm/README.md). The checks that use open-source tools (C
model, RTL simulation, formal) run on Linux as described in the
[SoC README](SoC/README.md#reproduce):

```bash
cd SoC
make check lint
make rtl-test
make soc-test
```

## My contribution

Most of the RTL, test benches, firmware and scripts were written with
assistance from AI models (Claude, GPT, Gemini), working from a written
specification. That includes the UVM environment. What is recorded in the
repository as Phạm Anh Quân's part:

- **Scope and criteria.** The project goal, the acceptance criteria and the
  open decisions in [`SoC/SPEC.md`](SoC/SPEC.md), for example the Level 2
  memory sizes.
- **Review.** The SPEC's review rule is that each milestone gets a walkthrough
  and is reviewed before the next one starts, with the aim of being able to
  explain every block in an interview. The [UVM walkthrough](SoC/docs/UVM-WALKTHROUGH.md)
  is written for that purpose.
- **Decisions on results.** Keeping the T042-d physical-design run and closing
  the T052 attempt as a negative result.
- **Learning record.** The Vietnamese [learning notebook](SoC/SO-TAY-HOC.md)
  records how each part was built and every mistake found on the way.

Results are tied to executed commands and archived reports; missing checks and
negative results are stated explicitly.

## Projects

| Project | Contents and evidence |
|---|---|
| [SoC/](SoC/README.md): main project | PicoRV32, shared tensor RAM, APB, UART and a custom convolution / fully-connected engine. MNIST and image filtering checked bit for bit against C; UVM, formal, mutation tests, ASIC and FPGA reports. |
| [Riscv/](Riscv/TIEN_DO.md) | Floating-point verification work for the RISC-V Architectural Test Suite (ACT4): BF16 with FLEN=64 (ZfbfminD), conversion rounding-mode studies and mutation-test evidence. The progress log records why the planned individual ACT4 upstream contributions were redirected to a personal study and CVA6 work. |
| [CVA6/](CVA6/study5/README.md) | ACT4 floating-point and privileged-test studies, failure classification and PR investigation: [F/D test configuration and results](CVA6/study4/README.txt) and [CBO permission-fix evaluation](CVA6/study5/README.md). These are dated research records; they do not establish current upstream PR status. |

## Physical design and other results

| What | Recorded result | Evidence |
|---|---|---|
| Speed-up on PicoRV32 | 33.59x vs reference C; 12.17x vs hand-optimised C, GCC 13.2, including register writes and polling | Same `make soc-mnist` command; compiler dependence in the SoC README |
| M6 Level 1, NNA only | Run 35 at 50 MHz across nine corners with a 5% timing derate; setup +1.2762 ns / hold +0.0769 ns; cell area 76,636.0 µm² | [Run 35 reports](SoC/reports/m6/run-35/) |

## Status and limits

- **Level 2 (whole SoC with SRAM macros) is not met.** The kept run
  `soc-25mhz-T042-d` meets criteria 10(a) to 10(d) within checker coverage, but
  10(e) fails: 351 max-slew violations outside the named exception and 284
  max-cap violations. The SRAM input pins have no antenna gate area in the LEF,
  so the reported 0 antenna violations do not cover them. The T052 attempt to
  close 10(e) was stopped as a negative result on 2026-11-30. Details are in
  the [SoC README](SoC/README.md#m6-level-2-whole-soc-with-sram-macros-not-met).
- Level 1 is an NNA-only physical-design result.
- No silicon measurements or FPGA board bring-up are claimed. The FPGA reports
  have negative global hold slack under their recorded I/O assumptions.
- Verification is block level for the NNA, with one recorded seed. The
  [plan](SoC/docs/VERIFICATION-PLAN.md#4-known-gaps) lists the gaps.
- Development logs, intermediate reports and agent notes were moved to the
  [`archive/dev-logs-20261201`](https://github.com/quanpham071204/ic-dv-portfolio/tree/archive/dev-logs-20261201)
  branch.

## License

[SoC/](SoC/LICENSE) uses Apache License 2.0, with the unmodified PicoRV32 IP
under ISC as documented in its
[third-party notice](SoC/rtl/third_party/README.md). The repository root
[LICENSE](LICENSE) is Apache License 2.0 as well. Consult each other directory
and its source notices for applicable terms.
