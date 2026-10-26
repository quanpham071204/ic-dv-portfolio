# Open problems and gaps in open-source hardware verification tools (2024-2026), and project candidates for undergraduates

Research date: 2026-10-23. GitHub issue search pages (github.com/.../issues?q=) were blocked to the fetcher by robots.txt, and the GitHub API was not available to this session. Issue lists therefore come from the unfiltered first page of each repo's /issues, plus individual issue pages. Version numbers and dates come from primary sources (project changelogs, blogs, PyPI).

## Q1. Verilator: UVM, timing, constrained random, covergroups. What is still missing?

### Takeaway
Between 2023 and 2026 Verilator went from "simple UVM testbenches" to official support for UVM 2020-3.2 (v5.052, Sept 2026), with 96% of the UVM test suite passing. A few named blockers remain open. Covergroups/coverpoints/bins only landed in 5.050 (July 2026), and SVA sequence operators arrived in 5.048-5.052, so these areas are new and immature. That makes them the best places for an undergraduate to contribute tests, bug minimization and fixes.

### Cited Findings
- Tracking issue #1538, "Tracking: UVM support" (opened Oct 2019, still open, labels "effort: weeks" and "type: feature-IEEE"). Sept 13, 2026 update: "As of the last release 5.052, Verilator now officially supports UVM 2020 3.2." All 658 UVM tests build and 632 pass (96.0%). The pass rate was 12.8% out of the box in Dec 2025, 94.0% in Apr 2026 and 94.8% in Jun 2026 — [verilator#1538](https://github.com/verilator/verilator/issues/1538)
- Blockers still listed in #1538 (Sept 2026): code executing after `$finish` (#7213), data propagation through a virtual interface with clocking (#7688), process `kill()` continuing the process (#8332), and code requiring X/Z values. The maintainer says more UVM bugs exist but asks people not to file them until these are fixed. He also asks for *minimized test cases that don't require UVM*, which is a concrete contribution style suited to students — [verilator#1538](https://github.com/verilator/verilator/issues/1538)
- Other UVM versions "may work but require a custom DPI library and aren't formally supported" — [verilator#1538](https://github.com/verilator/verilator/issues/1538)
- Antmicro, Oct 2025: Verilator elaborates upstream UVM 2017-1.0 "with no patches or workarounds." At that time covergroups had only "parsing and initial elaboration," and UVM 2020 was a future goal. Linked resources: upstream PR chipsalliance/uvm-verilator#9, example repo antmicro/verilator-uvm-example, dashboard antmicro.github.io/verilator-verification. Work funded by the TRISTAN (Chips JU) project — [Antmicro blog 2025-10](https://antmicro.com/blog/2025/10/support-for-upstream-uvm-2017-in-verilator); mirror [CHIPS Alliance news](https://chipsalliance.org/news/uvm-verilator/)
- Antmicro, Sept 2024: Verilator can run the UVM-based `axi-vip` (github.com/SymbiFlow/axi-vip), motivated by the Caliptra 2.0 MCU subsystem. The test passed with 0 UVM errors but 116 warnings. It needed `inout` clocking items, clocking blocks in virtual interfaces, `rand_mode`, and `randomize() with`. Constrained random needs an external SMT solver (Z3/CVC4) — [Antmicro blog 2024-09](https://antmicro.com/blog/2024/09/open-source-uvm-verification-axi-in-verilator)
- Earlier background on constrained randomization (SMT-solver based): [Antmicro 2024-03](https://antmicro.com/blog/2024/03/introducing-constrained-randomization-in-verilator), [implementation details 2024-08](https://antmicro.com/blog/2024/08/constrained-randomization-in-verilator-implementation-details), [Antmicro 2023-10 simple UVM](https://antmicro.com/blog/2023/10/running-simple-uvm-testbenches-in-verilator/)
- Verilator changelog (from [Revision History](https://www.veripool.org/guide/latest/changes.html)):
  - **5.046 (2026-02-28):** `#0` now follows IEEE semantics, with a possible performance cost (`-no-sched-zero-delay`). Added `solve…before`, constraint-violation reporting, `std::randomize` on queues/dynamic/associative arrays, and `disable iff` with sequences.
  - **5.048 (2026-04-26):** Soft constraints, "imperfect distributions," and `+verilator+solver+file` for solver debugging. Experimental `--coverage-fsm`. SVA `##` cycle delays, `throughout`, `intersect`, `within`, `first_match`, and goto/consecutive repetition.
  - **5.050 (2026-07-01):** Added covergroups, coverpoints and bins with a runtime model and hierarchical cross members. `--coverage-per-instance` and hierarchy-aware `verilator_coverage`. Expression coverage on assigns. `s_eventually`, `accept_on`/`reject_on`, `cover sequence`, `$assertcontrol`. `+verilator+seed` default changed to 1.
  - **5.052 (2026-09-05):** UVM 2020-3.2 support. More covergroup features: embedded covergroup member refs, clocking events, class-handle and interface arguments. FSM coverage in `.info` output. Unigen2 randomization algorithm, soft `foreach`, and `solve…before` with associative arrays, plus "several solver hang and failure fixes." `[*N:$]`, `weak`/`strong`, `s_until`.
- sv-tests dashboard, UVM rows: Verilator passes 155/169 "uvm" tests and 315/317 "uvm-req." Slang passes 163/169 and Surelog 155/169 — [sv-tests results](https://chipsalliance.github.io/sv-tests-results/) (partial read of the page; see Q6)
- Verilator's coverage reporting tool is `verilator_coverage` (annotation, `.info`/lcov output) — [verilator_coverage docs](https://verilator.org/guide/latest/exe_verilator_coverage.html)

### Inferences
- **Project idea V1, "Verilator covergroup conformance suite + bug fixes" (medium-hard, 3-6 months).** Covergroups have only been in a release since 5.050, three months before this research. Write a systematic test matrix covering bins (auto, explicit, wildcard, illegal/ignore), `cross` with `binsof`/`intersect`, `option.*`/`type_option.*`, `sample()` with arguments, `get_coverage()`/`get_inst_coverage()`, and `iff` guards. Compare against Questa/VCS reference semantics from the LRM, file minimized issues and fix the simpler ones. Public output: test PRs to verilator/test_regress, an issue tracker table, and a blog post. Tools: Verilator only (free).
- **V2, "Minimize UVM failures into UVM-free test cases" (medium).** This matches the maintainer's explicit request in #1538. Pick one of the four listed blockers (#7213, #7688, #8332) or the remaining 26 failing tests, then reduce and possibly fix. A C++ scheduler fix such as `kill()` semantics is hard, while a minimized reproducer is easy-medium. Public output: upstream issue or PR.
- **V3, "Constrained-random quality benchmark" (medium).** Verilator now offers several solver back ends and algorithms (SMT, Unigen2, soft constraints, "imperfect distributions"). Nobody appears to have published a distribution-quality and performance comparison against the LRM `dist` intent. Build a benchmark of constraint classes (dist, solve-before, unique, foreach, large arrays), measure solve time and chi-square distribution error, and report solver hangs. Public output: a benchmark repo and report, plus issues for hangs.
- **V4, "SVA in Verilator" (medium).** The large SVA additions in 5.048-5.052 likely have semantic edge cases. Cross-check against formal results (SBY with Verific or yosys-slang) or against the LRM.
- Note: Antmicro's 2025 blog is already partly stale. It says UVM 2020 is "future," but 5.052 supports it.

### Gaps
- No data found on how complete covergroup *reporting* is: whether `verilator_coverage` reports covergroup bins in a usable per-bin report, and whether there is a UCIS/XML export. Needs a hands-on check of the 5.052 docs.
- I could not read the filtered Verilator issue lists for "covergroup" or "randomize" because the search pages were blocked. I could not count open issues per area.
- No reliable source found on Verilator `--timing` performance overhead for UVM testbenches compared with commercial simulators.

## Q2. cocotb 2.x and pyuvm: roadmap, open issues, missing features, performance

### Takeaway
cocotb has no formal roadmap and is user-driven. 2.0.0 shipped at ORConf in Sept 2025 and 2.0.1 in Nov 2025, and a 2.1 line and a 2.2 milestone now exist. Open issues cover the scheduler, GPI performance, pytest integration, simulator interop (Verilator coverage, NVC, Icarus VPI), and typing tooling. pyuvm's biggest gap is a mostly-stubbed Register Abstraction Layer (RAL), which has an open RFC (July 2026).

### Cited Findings
- cocotb roadmap page: "no master plan." Maintainers focus on review and bugfixes, features come from users, releases are roughly every 6 months, and work is tracked through `type:feature` and `good first issue` labels — [cocotb roadmap](https://docs.cocotb.org/en/stable/roadmap.html)
- cocotb 2.0.0 was released at ORConf in Sept 2025 and 2.0.1 in Nov 2025. The release focuses on developer experience, with some breaking API changes and a migration guide — [cocotb.org 2.0 post](https://www.cocotb.org/2025/11/19/cocotb-2.0.html); [release notes](https://docs.cocotb.org/en/v2.0.1/release_notes.html)
- The cocotb repo had 352 open issues (Oct 2026). Selected open issues ([cocotb issues](https://github.com/cocotb/cocotb/issues)):
  - #5684: `--coverage-per-instance has no effect under the cocotb Verilator harness (per-instance hierarchies collapse to *)` (Jul 2026). This is a coverage plus Verilator interop bug.
  - #5825: `cocotbvpi_verilator` missing on Windows.
  - #5622: Performance of Task Lists (scheduler, performance). #5742: Optimize ArrayObject value setting. #5510: API to check whether the GPI logger is active, for performance.
  - #5676: Move write scheduler into GPI (milestone 2.2). #5751: free-threaded Python support (milestone 2.2). #5544: set waveform file name (2.2).
  - #5722: NVC simulator with Verilog sources. #5629: RyuSim simulator support. #5686: Icarus inconsistent vpiVector/vpiScalar (upstream report filed). #5655: Questa VPI enum length.
  - #5715: Integrate with interactive Surfer simulation. #5694/#5693/#5767: pytest-plugin branch work.
  - #5520: "Make simulation version objects useful" (good first issue). #5841: Cancelling a Task at end-of-test causes a RuntimeError.
- FOSSi GSoC 2025 cocotb ideas: "cocotb v2 Code Migration Helper" (LibCST-based rewriting, intermediate/advanced, 175 h, mentor Kaleb Barrett) and "DUT Python typing stub generator" (beginner-intermediate, 175 h, tied to cocotb#4504) — [FOSSi GSoC 2025 ideas](https://fossi-foundation.org/gsoc/gsoc25-ideas). The migration helper reappears on the 2026 list — [FOSSi GSoC 2026 ideas](https://fossi-foundation.org/gsoc/gsoc26-ideas)
- pyuvm has only 4 open issues (Oct 2026): #411 Standardize headers, #405 logger handler ownership, #399 "RFC: Complete a Practical pyuvm Register Abstraction Layer Core" (Jul 2026), and #156 Running pyuvm tests with pytest (2023, stale) — [pyuvm issues](https://github.com/pyuvm/pyuvm/issues)
- pyuvm#399 says the `_reg` package "has many stubs." Missing pieces: frontdoor access via `uvm_reg_map`/adapter/bus_op, backdoor, `uvm_mem` parity, `uvm_reg_sequence`/frontdoor, and `uvm_reg_predictor`. It proposes a 9-PR staged plan. HDL backdoor, coverage, callbacks and virtual registers are left for follow-on work. A commenter notes that PRs #392/#393 only cover the memory map, and maintainer ktbarrett says full RAL "would be welcome" — [pyuvm#399](https://github.com/pyuvm/pyuvm/issues/399)

### Inferences
- **C1, "pyuvm RAL completion" (medium, 4-9 months).** This is the strongest fit: an explicit RFC, a staged plan and a welcoming maintainer. Deliverable: upstream PRs implementing stages and an end-to-end demo, for example a cocotb + Verilator APB or AXI-Lite register block, possibly generated from PeakRDL. Free tools only.
- **C2, "cocotb + Verilator coverage-per-instance fix (#5684)" (easy-medium, under 1 month)**, which could grow into a "cocotb coverage pipeline" project: merge Verilator code coverage with cocotb-coverage functional coverage (see Q3).
- **C3, cocotb scheduler or handle performance (#5622, #5742)** (medium). Deliverable: a benchmark suite and measured speedups in an upstream PR.
- **C4, cocotb v2 migration tool (LibCST)** (medium). Listed in GSoC 2025 and 2026, so it is likely still unclaimed or unfinished. Check before starting.
- **C5, DUT typing stub generator (cocotb#4504)** (easy-medium).

### Gaps
- I did not verify the status of cocotb-coverage (mciepluc/cocotb-coverage) or cocotb-based constrained-random libraries (e.g., PyVSC) against cocotb 2.x. Their 2.x compatibility may itself be an open gap.
- No published head-to-head performance numbers for cocotb compared with native SV testbenches were found in this pass.

## Q3. Coverage tooling: merging, UCIS, reporting for open simulators

### Takeaway
There is no mature, end-to-end open-source functional-coverage database flow. The UCIS-oriented tooling (pyucis, pyEDAA.UCIS) is documented mainly around XML. Verilator's coverage is reported through its own `verilator_coverage`/lcov path. OpenTitan relies on VCS/Verdi for coverage closure. The gap between open simulators, a common coverage DB and a vPlan is a well-scoped project area.

### Cited Findings
- pyucis CLI documents `convert`, `merge` and `report`, with XML as the default input and output format and txt as the default report format. It has `--libucis` for a UCIS shared library. The docs do not mention Verilator or cocotb-coverage, and the `merge` help text has a documentation inconsistency — [pyucis commands](https://pyucis.readthedocs.io/en/latest/commands.html); [pyucis PyPI](https://pypi.org/project/pyucis); see also [pyEDAA.UCIS](https://pypi.org/project/pyEDAA.UCIS/0.2.0)
- Verilator 5.050/5.052 added covergroups, `--coverage-per-instance`, hierarchy-aware reports, `--coverage-fsm` (experimental in 5.048) and FSM state/arc in `.info` output — [Verilator changes](https://www.veripool.org/guide/latest/changes.html)
- cocotb#5684: `--coverage-per-instance` has no effect under the cocotb Verilator harness — [cocotb issues](https://github.com/cocotb/cocotb/issues)
- OpenTitan: "Our primary tool of choice for our coverage closure needs is Synopsys VCS & Verdi." UNR analysis also uses VCS — [OpenTitan DV methodology](https://opentitan.org/book/doc/contributing/dv/methodology/index.html)
- dvsim open enhancement issues: #251 "Let a flow config name the coverage sources its vPlan annotation reads," #252 "Annotate a vPlan from a formal run," and #88 report improvements (Aug 2026) — [lowRISC/dvsim issues](https://github.com/lowRISC/dvsim/issues)
- Caliptra and VeeR use CI-generated public coverage dashboards and verification-test dashboards (Antmicro) — [OSS Vienna 2024 Caliptra 2.0 slides](https://www.chipsalliance.org/events/presentations/2024-osseu/OSSVienna2024-New-open-source-IP-tools-and-verification-flows-for-Caliptra-2_0.pdf)

### Inferences
- **K1, "Verilator → UCIS bridge" (medium, 3-6 months).** Convert Verilator coverage.dat output (line, toggle, expression, FSM and, since 5.050, covergroup bins) into UCIS XML using pyucis. Merge it with cocotb-coverage XML and produce an HTML report or a vPlan annotation. Show it on an OpenTitan or Caliptra block. Public output: a pyucis plugin PR and a demo repo.
- **K2, "dvsim + Verilator coverage flow" (medium).** Teach dvsim's coverage reporting to consume Verilator coverage (dvsim #251 is a hook) and annotate an OpenTitan testplan (Hjson). Public output: a PR to lowRISC/dvsim.
- Verify first that pyucis has not already gained a Verilator importer in recent versions. This could not be checked here.

### Gaps
- No source found describing a covergroup-bin export format from Verilator 5.050+ (whether it goes into coverage.dat or elsewhere).
- No information found about Verible having coverage features. As far as I know it is a linter/formatter/LSP, but this is not confirmed by a source here.

## Q4. OpenTitan DV: methodology, open-tool support, status

### Takeaway
OpenTitan DV is UVM-based. VCS is the signoff simulator, Xcelium has partial support, and JasperGold (or VC Formal) is used for FPV. Open tools are "promoted" with a stated goal of becoming "signoff-grade," but DV regressions cannot run in public CI because of proprietary tools. dvsim was split into its own repo and PyPI package (v1.56.1, Oct 2026) with 37 open issues. Now that Verilator officially runs UVM 2020-3.2, running OpenTitan's UVM DV environments on Verilator is an unaddressed and high-impact gap.

### Cited Findings
- "the team has chosen Synopsys' VCS as the simulator of choice". Xcelium support is "not as mature as for VCS." "the use of other simulators is welcome." "we promote other open source verification methodologies - Verilator, Yosys, cocoTB, etc" and "work towards a future where these are signoff-grade." JasperGold for FPV, with VC Formal also supported. "Due to use of proprietary tools for running DV simulations, this cannot be accomplished" (about CI sanity regressions) — [OpenTitan DV methodology](https://opentitan.org/book/doc/contributing/dv/methodology/index.html)
- dvsim v1.56.1 (Oct 9, 2026, lowRISC, Apache-2.0) runs simulation, UNR, FPV, lint, synthesis, CDC and RDC flows. Open issues include #255 "Stop using DV to mean simulation," #97 "Non-C DPI-C libraries," #226 "dvsim sometimes erases the current directory," #225 timeout bug, #258 newline corrupting commands, #247 OneShotCfg.gen_results never writes reports, and RFCs #4/#5 on release process — [dvsim PyPI](https://pypi.org/project/dvsim/); [lowRISC/dvsim issues](https://github.com/lowRISC/dvsim/issues)
- CHIPS Alliance SV Tools Project (launched Mar 30, 2026) groups sv-tests, Verible, Synlig and RISCV-DV. It references Verilator UVM as the converging effort toward a fully open ASIC flow. OpenTitan appears as a Synlig test design. There is no explicit call for contributors, but TSC meetings are public — [CHIPS Alliance SV Tools launch](https://www.chipsalliance.org/news/sv-tools-project-launch/)
- Earl Grey 1.0.0 docs exist at a versioned URL — [Earl Grey 1.0.0 book getting started](https://opentitan.org/earlgrey_1.0.0/book/doc/getting_started/index.html)

### Inferences
- **O1, "Run an OpenTitan IP UVM environment on Verilator" (hard but high-visibility, 6-9 months).** Pick a small IP (e.g., `uart`, `gpio`, `rv_timer`), port its `dv/` environment (dv_lib, cip_lib, tl_agent) to compile under Verilator 5.052, and add a Verilator tool config to dvsim. Report pass/fail per test and a list of minimized Verilator bugs fed into #1538. Public output: a fork plus a report, upstream dvsim PRs, and Verilator issues. This sits right where two projects' stated goals meet. Check with lowRISC first, because someone may already be doing it.
- **O2, dvsim good-first bugfixes (#225, #226, #233, #258) (easy)**, as an entry ramp toward O1/K2.

### Gaps
- I did not find a public lowRISC or Antmicro statement (2025-2026) that OpenTitan UVM DV environments run on Verilator. Absence is not proof.
- Earl Grey and Darjeeling verification status (V2/V3 sign-off per block) was not retrieved. The OpenTitan hardware dashboard would need checking.

## Q5. Caliptra verification

### Takeaway
Caliptra RTL verification uses UVM on VCS with commercial VIPs (Mentor QVIP AHB, Avery AXI, UVM-Frameworks). Verilator (5.046) runs only top-level simulation and an L0 smoke regression. Lint, CDC, RDC and synthesis are all commercial. Antmicro's Verilator UVM/axi-vip work is explicitly motivated by moving the Caliptra 2.0 MCU subsystem to an open flow, which remains partial.

### Cited Findings
- The caliptra-rtl README lists VCS+Verdi and Verilator 5.046. UVM is used for `caliptra_top` and unit benches (ECC, HMAC, SHA512, KeyVault, PCRVault, SOC_IFC), with prerequisites Mentor QVIP AHB, Avery AXI VIP, UVM 1.1d and UVM-Frameworks. Verilator runs a top-level sim and the L0 suite via `run_verilator_l0_regression.py`. Lint (Spyglass), CDC (Questa), RDC (Meridian) and synthesis (Fusion Compiler) are commercial, and cocotb is not mentioned — [chipsalliance/caliptra-rtl](https://github.com/chipsalliance/caliptra-rtl)
- At OSS EU 2024 (Vienna), Caliptra 2.0 open-flow work was presented: an open I3C core, the MCU subsystem (VeeR EL2 + AXI), Verilator extensions for axi-vip, RISCV-DV for VeeR EL2 (User mode, PMP), coverage dashboards, and Renode SystemRDL models. Listed gaps: Verilator UVM still in progress, I3C core under development — [OSS Vienna 2024 slides](https://www.chipsalliance.org/events/presentations/2024-osseu/OSSVienna2024-New-open-source-IP-tools-and-verification-flows-for-Caliptra-2_0.pdf)
- 2023 background: Antmicro and Google CI-driven RTL verification for the VeeR core — [Google Open Source Blog 2023](https://opensource.googleblog.com/2023/11/open-source-and-ci-driven-rtl-testing-and-verification-caliptra-risc-v-veer-core.html)

### Inferences
- **CA1, "Open-VIP Caliptra unit benches" (medium-hard).** Replace the commercial QVIP AHB / Avery AXI dependencies in one Caliptra unit bench (e.g., SHA512 or HMAC) with open VIPs (SymbiFlow axi-vip, or a pyuvm/cocotb AHB agent) and run it on Verilator 5.052. Public output: a fork, a report, and a possible PR. Highly portfolio-visible because Caliptra is an industry root of trust.
- **CA2, "cocotb testbench for a Caliptra crypto block"** (easy-medium). Use NIST vectors as a reference model.

### Gaps
- I could not list open caliptra-rtl, caliptra-ss or i3c-core issues. Contribution guidance (CONTRIBUTING.md) was not read.

## Q6. sv-tests: what fails across open tools

### Takeaway
On the UVM-related rows, slang leads (163/169 uvm), followed by Verilator and Surelog (155/169 each). circt-verilog (11/169 uvm, 3/66 uvm-random) and Icarus (3/169 uvm, 0/36 UVM classes) are far behind. Yosys covers only 101/244 uvm-req. FOSSi GSoC 2026 explicitly lists "Improve CIRCT's Verilog Frontend" driven by sv-tests failures.

### Cited Findings
- Visible rows: Slang uvm-req 317/317, uvm 163/169. Verilator 315/317, 155/169. Surelog 306/317, 155/169. circt_verilog 271/317, 11/169, uvm-random 3/66. Icarus 221/317, 3/169, UVM classes 0/36, UVM assertions 0/26. Yosys uvm-req 101/244. I read only about 40% of the page — [sv-tests results](https://chipsalliance.github.io/sv-tests-results/)
- GSoC 2026 "Improve CIRCT's Verilog Frontend": use sv-tests to find missing features. "small fixes can unlock many passing tests." Advanced, 175/350 h, mentors Fabian Schuiki and Martin Erhart — [FOSSi GSoC 2026](https://fossi-foundation.org/gsoc/gsoc26-ideas)
- sv-tests now sits under the CHIPS Alliance SV Tools Project (Mar 2026) — [CHIPS Alliance](https://www.chipsalliance.org/news/sv-tools-project-launch/)

### Inferences
- **S1, "sv-tests coverage of new LRM features" (easy-medium).** Add sv-tests cases for covergroup, constraint and SVA features that Verilator just added (5.048-5.052) and that sv-tests may under-test. Public output: PRs to chipsalliance/sv-tests that improve the dashboard for all tools.
- **S2, "Fix a cluster of circt-verilog sv-tests failures"** (advanced). This is the GSoC 2026 idea.

### Gaps
- Per-chapter pass rates for non-UVM chapters (e.g., chapter 16 assertions, chapter 18 constrained random, chapter 19 coverage) were not captured, because the page is too large for a single fetch.

## Q7. Open formal: SymbiYosys, EQY, SVA support

### Takeaway
With the open-source Yosys frontend (`read -formal`), only immediate assertions, `$past`/`$rose`/`$fell`/`$stable`, and `anyconst`/`anyseq` are documented. Concurrent SVA, liveness and `bind` are documented as needing the Verific frontend (commercial Tabby CAD). The yosys-slang repo now points to "sv-elab" and describes a "synthesizable subset" without documenting SVA in the README. The open-flow SVA gap remains the central formal tooling gap. CIRCT's circt-bmc lacking counterexample traces is a listed GSoC project.

### Cited Findings
- SBY "Formal extensions to Verilog": immediate assert/assume/cover in `always` blocks. `$past` has no initial value, and `$rose`/`$fell` on multi-bit signals check only the LSB. Liveness/fairness is "TBD," SVA concurrent assertions are "TBD, see Supported SVA Property Syntax" (Verific page), and `bind()` is available "when using the Verific front end" — [SBY docs](https://yosyshq.readthedocs.io/projects/sby/en/latest/verilog.html)
- github.com/povik/yosys-slang now presents "sv-elab," supporting "an (informally defined) synthesizable subset" of IEEE 1800-2017/2023. Feature details are in the wiki "Feature support" page, which I did not read — [povik/yosys-slang](https://github.com/povik/yosys-slang)
- GSoC 2025/2026 "Generate Counter Examples for Bounded Model Checks in CIRCT": circt-bmc should emit VCD traces from Z3 models. Medium, 175/350 h — [FOSSi GSoC 2026](https://fossi-foundation.org/gsoc/gsoc26-ideas); [GSoC 2025](https://fossi-foundation.org/gsoc/gsoc25-ideas)
- GSoC "Using AI to Improve Open-Source IP": a Verilog → TL-Verilog agentic flow checked by SymbiYosys and EQY equivalence, demonstrated on SERV — [FOSSi GSoC 2026](https://fossi-foundation.org/gsoc/gsoc26-ideas)
- Verilator now implements many SVA sequence/property operators in simulation (5.048-5.052) — [Verilator changes](https://www.veripool.org/guide/latest/changes.html)

### Inferences
- **F1, "Open SVA formal benchmark" (medium).** Write a corpus of SVA properties (sequences, `##[m:n]`, `throughout`, `s_eventually`, `disable iff`) on small IPs. Run them through yosys-slang/sv-elab + SBY, circt-bmc and Verilator simulation, and document which constructs each tool accepts and whether results agree. Public output: a benchmark repo, a results table and issues upstream.
- **F2, circt-bmc counterexample VCD (medium, C++/MLIR).** This is the GSoC idea.
- **F3, "Formal property kit for an OpenTitan or Caliptra IP using only open tools"** (medium). Compare with the JasperGold FPV testplans that OpenTitan already has.

### Gaps
- I did not obtain an authoritative current list of SVA constructs supported by yosys-slang/sv-elab, or whether it lowers concurrent assertions to Yosys `$assert` cells with sequence support.
- EQY limitations were not researched in detail.

## Q8. Mentorship and contribution programs (GSoC, LFX, FOSSi) with verification tasks

### Takeaway
The FOSSi GSoC 2025 and 2026 idea lists contain several verification-tooling projects (cocotb migration and typing tools, circt-bmc counterexamples, the CIRCT sv-tests frontend, BlackParrot UVM testbenches plus a Verilator UVM wishlist, a PeakRDL register visualizer, Surfer waveform features). They serve as ready-made, mentor-endorsed scopes.

### Cited Findings
- GSoC 2026: "BlackParrot UVM Testbenches." Build UVM testbenches for BlackParrot modules and compile a "wishlist of UVM features for Verilator." Rated **Beginner**, mentor Dan Ruelas-Petrisko — [FOSSi GSoC 2026](https://fossi-foundation.org/gsoc/gsoc26-ideas)
- GSoC 2026 also lists: cocotb v2 migration helper; circt-bmc counterexamples; CIRCT Verilog frontend via sv-tests; Verilator SAIF power estimation for OpenPiton (linked to [Antmicro SAIF blog 2025-07](https://antmicro.com/blog/2025/07/power-estimation-in-openroad-using-saif-in-verilator)); Surfer memory/array view; TL-Verilog in Surfer — [FOSSi GSoC 2026](https://fossi-foundation.org/gsoc/gsoc26-ideas)
- GSoC 2025 also lists: DUT typing stubs for cocotb (#4504); Metro-MPI++ (upgrade Verilator v4→v5 support, automatic partitioning); a PeakRDL plugin for "Visualizing Registers in Simulation" — [FOSSi GSoC 2025](https://fossi-foundation.org/gsoc/gsoc25-ideas)
- The CHIPS Alliance SV Tools Project TSC meetings are public, though there is no explicit contributor call — [CHIPS Alliance](https://www.chipsalliance.org/news/sv-tools-project-launch/)

### Inferences
- The best first project for a DV-focused undergraduate is the **BlackParrot UVM testbench on Verilator** (rated beginner by its mentor). It produces both a UVM portfolio piece and a list of Verilator gaps, and the gaps feed V2.
- Ranked shortlist by difficulty and visibility: (1) pyuvm RAL (C1); (2) BlackParrot UVM on Verilator; (3) Verilator covergroup conformance (V1); (4) Verilator-to-UCIS coverage bridge (K1); (5) OpenTitan IP DV on Verilator (O1, hardest and most impactful); (6) open SVA formal benchmark (F1).

### Gaps
- LFX Mentorship listings for CHIPS Alliance and lowRISC programs in 2025-2026 were not found in this pass.
- No research was done on GHDL, NVC or Icarus verification gaps (VHDL PSL, OSVVM/UVVM on GHDL), apart from cocotb issues #5722 (NVC Verilog) and #5686 (Icarus VPI) — [cocotb issues](https://github.com/cocotb/cocotb/issues). ChiselTest/ChiselSim and Surelog/UHDM were not researched beyond the sv-tests numbers.
