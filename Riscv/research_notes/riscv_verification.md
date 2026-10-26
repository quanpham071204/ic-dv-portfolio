# Open Problems in RISC-V Processor Verification (2024-2026): Contributor-Ready Gaps for an Undergraduate DV Project

Research date: 2026-10-23. Method note: the GitHub REST/GraphQL API was not reachable from this session, so I could not list issues by label ("help wanted", "good first issue"). Findings come from web search plus fetches of public GitHub pages, docs, and papers. Issue status is as of the fetch date.

## 1. riscv-arch-test / ACT4 / RISCOF: which extensions lack tests, and where help is needed

### Takeaway
ACT4 (riscv-arch-test 4.0.0, released 2026-04-16) replaces RISCOF and is under very active development. Two critical-review issues opened in Sept-Oct 2026 list hundreds of concrete, still-untriaged testplan and coverpoint gaps. These include Sv48/Sv57, vector privileged (SvV), hypervisor, Sdtrig, compressed FP with FS=Off, and weak store checks. This is the richest, most current source of bounded tasks a student could pick up and turn into PRs.

### Cited Findings
**Framework status**
- ACT4 is a Makefile/Python framework that generates self-checking ELFs. It "replaces the deprecated riscof tool." The Sail model computes expected results. DUT config comes from riscv-unified-db (UDB, Ruby gem). Optional SystemVerilog functional coverage ("make coverage") maps coverpoints to normative rules. Toolchain: GCC 15/Binutils 2.44 or LLVM/Clang 22 — [ACT4 README](https://github.com/riscv/riscv-arch-test/blob/act4/README.md)
- The README says ACT tests "are not verification tests and additional verification should be run on all processors." The user must run the ELFs on the DUT with their own testbench — [ACT4 README](https://github.com/riscv/riscv-arch-test/blob/act4/README.md)
- Open TODOs stated in the README:
  - The principles-of-operation doc is "[LINK COMING SOON]".
  - Example scripts for running ELFs on a DUT are "coming soon".
  - `sail.json`, `rvtest_config.svh` and `rvtest_config.h` are handwritten for now and "will be auto-generated" from the UDB config.
  - The default `EXCLUDE_EXTENSIONS` list holds privileged extensions "still being stabilized or have known issues with the Sail reference model".

  Source: [ACT4 README](https://github.com/riscv/riscv-arch-test/blob/act4/README.md); [repo root](https://github.com/riscv/riscv-arch-test)
- The two pages disagree on the supported Sail version: the act4 README says 0.15 and the repo root page says 0.16. The repo is being updated quickly — [README](https://github.com/riscv/riscv-arch-test/blob/act4/README.md) vs [repo root](https://github.com/riscv/riscv-arch-test)
- CHANGELOG: version 4.0.0, dated 2026-04-16. Tests are now "self-checking", "many more RISC-V extensions are now supported", and SV-based functional coverage is linked to ISA-manual rules — [CHANGELOG](https://github.com/riscv/riscv-arch-test/blob/act4/CHANGELOG.md)
- Supporting docs: the Certification Test Plan (riscv.github.io/riscv-arch-test/ctp.html), `docs/DeveloperGuide.md` and `docs/RVA23Cert.md`. The ACT SIG mailing list is open only to RISC-V members, but issues and PRs are public — [repo root](https://github.com/riscv/riscv-arch-test)
- The repo now appears at github.com/riscv/riscv-arch-test. The older riscv-non-isa/riscv-arch-test URL is still cited elsewhere — [repo](https://github.com/riscv/riscv-arch-test); [cvw-arch-verif README](https://github.com/openhwgroup/cvw-arch-verif)

**Concrete open gaps (best student entry points)**
- **Issue #2687 "Test Plan Review"** (opened 2026-10-02 by David Harris; rev 9 dated 2026-10-19; open, `status: needs-triage`, no assignee). It reviewed 160 testplans: 13 "Adequate", 34 "Adequate with minor gaps", and 113 with at least one "Important" gap.
  - Tier 1 (testplan can fail a legal DUT): Sm, ExceptionsSm/S/U, InterruptsSm, Zicntr/Zihpm (assumes writable counter-enable bits), Sstvecd/Sv/Ssnpm, Zkr, SmF/SmV, the vector Vx*/Vls*/MisalignV/ExceptionsVls suites, SvPMPZicbo, Svpbmt, Zawrs, SsstrictV, Zalrsc, Sscofpmf, Sdtrig.
  - Tier 2 (missing): SvV (no suite), InterruptsS (no covergroup), Multimaster (no suite), vector privileged suites that skip Zve* DUTs, ZfbfminD (no testplan), compressed FP/D/Zfh/Q with FS=Off, the H halves of RVA23 extensions, and most of Sdtrig.

  Source: [Issue #2687](https://github.com/riscv/riscv-arch-test/issues/2687)
- **Issue #2644 "Critical Review Report for ACT"** (opened 2026-09-30; open, needs-triage; follows ~100 issues closed from the earlier review in #2146/#2147). Findings:
  - Weak store checks in self-check mode: dropped stores can pass (I, F, D, Zca, Zcf; PR #2601).
  - Zalrsc SC tests write values memory already holds.
  - No INT32_MIN pattern in RV64 edge values, so W-ops in M/I/Zba/Zbb are under-tested.
  - Branch offset bits are not tested independently.
  - Coverage bloat from register-aliasing bins.
  - NaN-boxing checks pass trivially.
  - Some tests assume SC succeeds on the first try.
  - UDB YAML and sail.json mismatches.
  - Not tested: Sv48, Sv57, Za128rs. Zclsd has no exception suite. E variants are absent in many suites.
  - Hypervisor suites have blocking findings.
  - Zbb clz/ctz reach only about 8-11 result values.
  - Sstc stimecmp writes are not tested against the STCE/TM gates.
  - ECALL tests check only xepc.

  Source: [Issue #2644](https://github.com/riscv/riscv-arch-test/issues/2644)
- Issue #2147 "Potential unprivileged issues found by Claude code review" belongs to the earlier review round that was largely closed — [Issue #2147](https://github.com/riscv/riscv-arch-test/issues/2147); context in [#2644](https://github.com/riscv/riscv-arch-test/issues/2644)
- **Issue #1675 "Possible vector test missing features"** (last comment 2026-06-11; open, with closure planned after one more PR). Status of each gap:
  - Segment load/store: only field 0 is checked.
  - Fault-only-first vl truncation: never exercised, and needs page tables, so it is deferred to the new SvV suite.
  - Unordered FP reductions: an order-dependence issue.
  - vstart semantics: "untestable in the current framework".
  - Maintainers added an SvV placeholder "at the end of the queue".

  Source: [Issue #1675](https://github.com/riscv/riscv-arch-test/issues/1675)
- Other live items: [Issue #2587](https://github.com/riscv/riscv-arch-test/issues/2587) (vector tests silently not building when M is missing), [Issue #1221](https://github.com/riscv/riscv-arch-test/issues/1221) (Zicbom improvements), and [PR #2886](https://github.com/riscv/riscv-arch-test/pull/2886) (PMPZicbo/PMPF coverage gates). [PR #2610](https://github.com/riscv/riscv-arch-test/pull/2610) (Zca review fixes) and [PR #2818](https://github.com/riscv/riscv-arch-test/pull/2818) (testplan fixes for #2511) show the active PR style. Sources: search-result titles only; I did not fetch these pages.
- **cvw-arch-verif** (the HMC/Wally coverage effort) is deprecated, and "All further development" moved to riscv-arch-test.
  - Its last table marked these as **not tested**: PMA, Ziccif, Ziccrse, Ziccamoa, Svpbmt, Za64rs, Zi64b, Zicbop, Zkt, Zkr, Ssccptr.
  - It marked V, hypervisor, debug, Zce and Zks as **unsupported**.
  - The README is internally inconsistent: its notes say atomics, CBO and crypto were not implemented as of 12/7/24, while the table marks them done.

  Source: [cvw-arch-verif](https://github.com/openhwgroup/cvw-arch-verif)
- Harvey Mudd runs a 2025 clinic project, "RISC-V Architectural Functional Verification", feeding this effort. Student teams are already contributing — [HMC Clinic 2025](https://www.hmc.edu/clinic/2025/risc-v-architectural-functional-verification/)

### Inferences
- **Best-fit project A (3-6 months, medium):** pick one Tier-1/Tier-2 item from #2687/#2644 and close it end to end: testplan entry, coverpoints, test, and Sail run.
  - Example targets: an Sv48/Sv57 suite, an Sstc STCE/TM gating test, ExceptionsZc with FS=Off, the INT32_MIN edge values, or a ZfbfminD testplan.
  - Tools: riscv-gnu-toolchain, Sail (free), Spike. Running the SV coverage likely needs a simulator with covergroup support. Verilator's covergroup support is still incomplete (see section 6), so a commercial simulator or a university license may be required for "make coverage".
  - Public evidence: merged PRs referencing #2644/#2687.
- **Best-fit project B (6-9 months, hard):** build the SvV suite (vector + virtual memory: fault-only-first truncation, vstart, segment faults), which maintainers explicitly queued but have not started.
- **Low-difficulty entry:** write the "coming soon" example DUT run scripts, for example for Spike, Wally/cvw or a Verilator-built core. Another option is a UDB→sail.json/rvtest_config generator.
- The two big review issues are needs-triage, so a student should comment and claim an item before starting to avoid duplicate work.

### Gaps
- Could not enumerate "help wanted" or "good first issue" labels (GitHub API blocked). The CTP page (ctp.html) with the per-extension status table was not fetched.
- Whether the RISCOF repo is formally archived was not confirmed. ACT4 calls it "deprecated".

## 2. Sail RISC-V model: missing extensions, coverage, lockstep use

### Takeaway
Sail is now the ACT4 reference model. Its Extension Roadmap wiki lists unsupported extensions, almost all assigned and many with PRs under review. Unassigned or not-started items include Smaia/Ssaia (AIA), Sm/Ss1p13, Sm/Ss1p12 and mutable XLEN, though even these name Prashanth Mundkur as owner. The 2026 RVVTS paper found concrete vector-legality bugs in Sail. Cross-checking Sail against Spike or RTL is therefore a proven, publishable student activity.

### Cited Findings
- From the [Sail Extension Roadmap wiki](https://github.com/riscv/sail-riscv/wiki/Extension-Roadmap). Every entry has a developer assigned; none is marked help wanted.
  - **In progress (PR in review):**
    - H/Sha (#612; Mingzhu Yan, Nadime Barhoumi, Lowie Deferme)
    - Sdtrig (#573, #1588 partial)
    - Ssstrict (#1383)
    - Q (#445)
    - Zilsd/Zclsd (#765)
    - Zcmp (#730), Zcmt (#757)
    - Zalasr (#328)
    - Smcdeleg/Ssccfg
    - Smcsrind/Sscsrind (#956)
    - Smctr (#491)
    - Smdbltrp/Ssdbltrp (#416)
    - Smepmp (#601)
    - Smrnmi
    - Sdext (#954)
    - Big Endian (#751)
    - Unratified: Sspmp (#1457), Zvzip (#1449), Zvdot4a8i (#1495), Smsdid (#1727)
  - **Not started (status blank):** Sm1p13, Ss1p13, Sm1p12, Ss1p12, Smaia, Ssaia, Mutable XLEN.
- Issue #985 (May 2025): the SPMP Task Group asked for Sail modeling help before spec freeze.
  - A volunteer adapted the PMP code.
  - Maintainers said to implement full functionality and to wait for indirect-CSR PR #956.
  - The question of how PMP and SPMP share entries went unanswered.
  - This shows that task groups do seek outside Sail contributors.

  Source: [sail-riscv #985](https://github.com/riscv/sail-riscv/issues/985)
- RVVTS (JKU, RISC-V Summit Europe 2026) used Sail as the DUT against Spike for RVV:
  - Deviation rates: 0.23% on positive tests, 3.73% on negative tests.
  - 1,803 "invalid accept" cases (missing traps).
  - 1,038 cases where Sail hits an internal assertion instead of trapping.
  - 15 overly strict assertions, isolated to `vrgatherei16.vv`.
  - Confirmed bug: `vssubu` does not set `vcsr.vxsat`.
  - The authors conclude that Sail's RVV legality checks "need more work".
  - Repo: [github.com/ics-jku/RVVTS_SailRV_Spike](https://github.com/ics-jku/RVVTS_SailRV_Spike)

  Source: [RVVTS paper](https://ics.jku.at/files/2026RISC-V_Summit_Europe_RVVTS_SailRV_Spike.pdf)
- The NA Summit 2025 talk "The State of the Sail RISC-V Model" (Alasdair Armstrong, Cambridge) exists on the tech-golden-model list, but the PDF could not be fetched — [slides link](https://lists.riscv.org/g/tech-golden-model/attachment/381/0/riscv-nasummit2025-sail-slides.pdf)
- Sail ChangeLog: [doc/ChangeLog.md](https://github.com/riscv/sail-riscv/blob/master/doc/ChangeLog.md) (not fetched)

### Inferences
- **Project C (3-6 months, medium):** differential testing of Sail vs Spike (and an RTL core) for a less-covered area: Zvk* vector crypto, Zfh/Zfa corner cases, or CSR legality across configs. File the bugs or fix PRs upstream. The RVVTS method proves this finds real bugs. Tools: free (Sail, Spike, a Python generator).
- **Project D (6-9 months, hard):** take an unstarted roadmap item, for example Smaia/Ssaia CSR modeling, coordinated with the listed owner, or help review and test an in-review PR such as Sdtrig, Sdext or H. Learning Sail itself is a real ramp-up.
- **Lockstep:** core-v-verif uses the Imperas model, not Sail (section 3). A Sail-based open lockstep or RVFI/RVVI trace comparison flow for an open core would therefore be a novel public demo. I found no source showing Sail RVVI lockstep is production-ready.

### Gaps
- No Sail "help wanted" label list or official coverage-generation roadmap was retrieved. Sail-to-RVVI lockstep status is unknown.

## 3. OpenHW CORE-V-VERIF (CV32E40P/X/S, CVA6): verification gaps

### Takeaway
core-v-verif is a UVM step-and-compare environment built around a commercial reference model (Imperas, linked as a binary). Public material describes CV32E40P as fully verified, while other cores are "adapted". The org appears to be transitioning: an openhwfoundation GitHub org exists, along with an Eclipse GitLab "backup-20251214". I could not retrieve a current public task list.

### Cited Findings
- core-v-verif design:
  - UVM testbench "vendor-neutral, any SystemVerilog-compliant simulator".
  - Stimulus from core-dv, an extension of riscv-dv.
  - Step-and-Compare lockstep against the Imperas RISC-V model linked as a binary object.
  - CV32E40P has "complete code coverage and comprehensive functional coverage" for RV32IMCZifencei. The environment "will be adapted" to CV32E40X/S, CVA6 and future cores.

  Source: [OpenHW blog](https://openhwfoundation.org/resources/blog/openhw-industrial-grade-verification-for-open-source-core-v-ip-cores/)
- CVA6 verification:
  - The `verif/` directory carries core-v-verif as a submodule.
  - Smoke regression via `verif/regress/smoke-tests.sh` with `DV_SIMULATORS=veri-testharness,spike`. A custom Verilator and Spike "must be used".
  - The debug implementation follows the draft 0.13 debug spec.
  - The README does not state per-config (cv32a65x/cv64a6) verification status.
  - The project "highly appreciate[s] community contributions" and points to CONTRIBUTING.md and a Kanban board.

  Source: [CVA6 repo](https://github.com/openhwgroup/cva6)
- An openhwfoundation GitHub org now hosts cva6 (dependabot PR #3577 bumps core-v-verif) — [openhwfoundation/cva6 PR #3577](https://github.com/openhwfoundation/cva6/pull/3577); [openhwfoundation org](https://github.com/openhwfoundation)
- An Eclipse GitLab "backup-20251214" of cv32e40s issues exists, which suggests issue trackers were migrated or archived in Dec 2025 — [gitlab.eclipse.org backup](https://gitlab.eclipse.org/openhw-group/backup-20251214/cv32e40s/-/issues/532)
- The 10x-Engineers CVA6-DX dual-issue fork shows CVA6 derivatives that need verification — [cva6-dx](https://github.com/10x-Engineers/cva6-dx)

### Inferences
- **Project E (3-6 months, medium):** extend CVA6's open Verilator+Spike flow:
  - add ACT4 to CVA6 CI;
  - write functional coverage that runs without a commercial simulator;
  - or add open lockstep via RVFI/Spike-commit-log comparison.

  Evidence: a public CI dashboard.
- The full core-v-verif UVM+ImperasDV flow depends on a commercial simulator and the Imperas model, which is a barrier for a solo student.

### Gaps
- Status of the CVA6 verification plan, ISACOV, cvfpu verification, and the current open-task list: not retrieved. The GitHub API was blocked and the org migration makes tracker locations uncertain.

## 4. riscv-dv and alternative generators

### Takeaway
riscv-dv (now CHIPS Alliance) is still widely used: core-dv, Ibex and VeeR build on it. It has 136 open issues and 32 open PRs and supports only RV32/64IMAFDC + M/S/U. Its README advertises only commercial simulators. This suggests a maintenance backlog and an extension gap (no V, B, Zc*, Zfh, H in the stated support).

### Cited Findings
- riscv-dv details:
  - Supports RV32IMAFDC/RV64IMAFDC with machine, supervisor and user modes.
  - Verified with VCS, Xcelium, Questa and Riviera-PRO; Verilator is not mentioned.
  - ISS co-sim: spike, ovpsim, whisper, sail-riscv.
  - A `pygen` directory exists with no status statement.
  - 136 open issues and 32 PRs.
  - The README still clones `google/riscv-dv`.

  Source: [chipsalliance/riscv-dv](https://github.com/chipsalliance/riscv-dv)
- VeeR/Caliptra (2023): "UVM testbenches and tools like riscv-dv cannot yet run with open source tools alone" — [CHIPS Alliance blog](https://chipsalliance.org/news/open-source-rtl-ci-testing-and-verification-for-caliptra-veer/)

### Inferences
- **Project F (3-6 months, medium):** get riscv-dv's SV generator running under Verilator now that upstream UVM 2017 elaborates (section 6), or extend pygen for an extension such as Zba/Zbb/Zbs/Zicond/Zcb. Report what breaks. Evidence: a PR or fork, and a blog post.

### Gaps
- No explicit maintenance or deprecation statement found. riscv-ctg/isac/force-riscv status was not researched in this pass.

## 5. Other cores and formal: Ibex, Wally (cvw), VeeR, riscv-formal

### Takeaway
- **Ibex:** only the `opentitan` config is at V2S, and every V3 item is "Not Started". Named future work: more efficient PMP verification (the random test is inefficient) and formal for PMP.
- **riscv-formal:** supports RV32/64 I, C, M, B/Zbk* and M-mode CSR checks (`csr_spec 1.12` only). It has no S-mode, MMU, A, F, or debug models.
- **VeeR:** a 2023 blog lists unfinished UVM/cocotb/coverage work.

### Cited Findings
- Ibex verification stages:
  - `opentitan` config is at V2S; other configs "do not have a formal verification stage".
  - All V3 items are Not Started: 100% code/functional/FPV coverage, X-prop analysis, public nightly regression.
  - `riscv_assorted_traps_interrupts_debug` "fails often".
  - `pmp_full_random_test` is inefficient, and "better approaches are future work".
  - Formal methods for PMP are future work.
  - Formal is applied only to security countermeasures.

  Source: [Ibex verification stages](https://ibex-core.readthedocs.io/en/latest/03_reference/verification_stages.html)
- The CHERIoT Ibex got formal verification work in Feb 2025 — [riscv.org news](https://riscv.org/ecosystem-news/2025/02/groundbreaking-formal-verification-further-enhances-the-quality-of-cheriot-ibex) (not fetched)
- riscv-formal:
  - Checks: insn, reg, pc_fwd/bwd, causal, liveness, uniqueness, faults, bus_*, and the CSR checks csrw, csr_ill, csrc_*.
  - ISA: rv32i/rv64i, C, M, B (Zba/Zbb/Zbc/Zbs/Zbkb/Zbkc/Zbkx).
  - Privileged arch is not an ISA module; `csr_spec` only supports "1.12".
  - CSR checks "may not work correctly" when more than one channel modifies a CSR.
  - Multi-extension combos are "currently limited".

  Source: [riscv-formal procedure docs](https://yosyshq.readthedocs.io/projects/riscv-formal/en/latest/procedure.html)
- riscv-formal repo: "work in progress", only PicoRV32 bindings linked, about 8 issues and 7 PRs — [YosysHQ/riscv-formal](https://github.com/YosysHQ/riscv-formal)
- VeeR future work (2023): unified coverage visualization; finish the cocotb testbench; extend UVM to DMA, CCM buses and debug; open UVM in Verilator — [CHIPS Alliance blog](https://chipsalliance.org/news/open-source-rtl-ci-testing-and-verification-for-caliptra-veer/)

### Inferences
- **Project G (4-9 months, medium-hard):** extend riscv-formal with new instruction models such as Zicond, Zcb or A (LR/SC, AMO), or add `csr_spec` 1.13 support. Then integrate a second core: Ibex, CV32E40P, cvw or SERV. Tools: all free (Yosys, SBY, Bitwuzla/Boolector). Evidence: SBY pass/fail logs in CI.
- **Project H (3-6 months, medium):** a directed or formal PMP verification for Ibex, against named future work. A pyuvm/cocotb environment for the VeeR debug or DMA path is another option.

### Gaps
- Wally (cvw) RTL verification gaps beyond cvw-arch-verif were not retrieved. VeeR status after 2023 was not checked.

## 6. AIA/CLIC/debug gaps, and open-tool (Verilator) usability

### Takeaway
Interrupt and debug architecture is a consistent hole:
- Sail: Smaia/Ssaia not started; Sdext and Sdtrig still in review.
- ACT4: "most of Sdtrig" missing, InterruptsS has no covergroup, and cvw-arch-verif listed debug as unsupported.

Verilator now elaborates upstream UVM 2017 (Oct 2025) with constrained randomization, but functional coverage (covergroups) is still not supported. Fully open UVM coverage flows therefore remain blocked.

### Cited Findings
- Sail: Smaia/Ssaia not started; Sdext (#954) and Sdtrig (#573) in review — [Sail Roadmap](https://github.com/riscv/sail-riscv/wiki/Extension-Roadmap)
- ACT4: "most of Sdtrig" missing; InterruptsS has no covergroup — [Issue #2687](https://github.com/riscv/riscv-arch-test/issues/2687)
- cvw-arch-verif: debug unsupported — [cvw-arch-verif](https://github.com/openhwgroup/cvw-arch-verif)
- Verilator (Antmicro/CHIPS, Oct 2025):
  - Elaborates upstream UVM 2017-1.0 "no patches or workarounds required".
  - Supports constrained randomization, partial size constraints, parameterized classes, and nested classes.
  - Covergroups are only "parsed and initially elaborated", and covergroup code is excluded from tests.
  - UVM 2020 is planned.

  Source: [Antmicro blog](https://antmicro.com/blog/2025/10/support-for-upstream-uvm-2017-in-verilator); [CHIPS Alliance](https://chipsalliance.org/news/uvm-verilator/)
- Verilator supports line, toggle and functional coverage at some level, per the 2023 VeeR blog — [CHIPS Alliance blog](https://chipsalliance.org/news/open-source-rtl-ci-testing-and-verification-for-caliptra-veer/)
- The RISC-V Fast Interrupts TG (CLIC) and wiki status pages exist, but were not fetched — [Fast Interrupts TG](https://lf-riscv.atlassian.net/wiki/x/FoD2)

### Inferences
- **Project I (6-9 months, hard):** an Sdtrig or debug-mode ACT4 suite, or a cocotb/pyuvm debug-module testbench for an open core using OpenOCD+GDB. Both target named gaps.
- **Project J (3-6 months, medium, tool-oriented):** run an existing RISC-V UVM testbench under Verilator 5.x (riscv-dv generator, Ibex DV pieces or core-v-verif uvma agents) and upstream fixes. Contributions to Verilator covergroup support would be high-impact but hard.
- The cheapest fully open stack is Verilator + Spike/Sail + cocotb/pyuvm + SymbiYosys + ACT4. The weakest point is SystemVerilog functional coverage.

### Gaps
- CLIC/AIA spec-level verification calls for help and the status of ImperasDV/RVVI open alternatives were not found. RISE project calls and DVCon 2025-2026 papers were not searched in this pass.
