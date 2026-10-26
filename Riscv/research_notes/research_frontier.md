# Research Frontier in Hardware Design Verification (2023-2026): Open Problems, Benchmarks, Artifacts, Undergrad-Feasible Projects

Notes conventions: facts with a URL were checked against that page in this session (Oct 2026). Items marked [UNVERIFIED-PRIOR] are from prior knowledge and were not re-fetched this session. The writer should either verify them or leave them out.

## Q1. What do the latest papers (DAC/ICCAD/DATE/ASP-DAC/USENIX Sec/CCS/MLCAD/LAD 2024-2026) identify as unsolved?

### Takeaway
LLMs are fairly good at RTL Q&A and simple debugging. They are still weak at verification proper. In NVIDIA's CVDP benchmark, the best model reached only 11% on testbench checker generation and about 23% on assertion generation. Assertion-generation pipelines produce many vacuous, redundant or wrongly-signalled SVAs. In processor fuzzing, coverage metrics do not track bug-finding well. The open problems are clear and recurring: specification-grounded SVA generation, vacuity- and redundancy-aware evaluation, open-source (non-Cadence) evaluation harnesses, microarchitectural/speculative oracles for fuzzers, and better fuzzing coverage metrics.

### Cited Findings

**(a) LLMs for verification: SVA / assertion generation**
- A 2026 survey of LLM-assisted assertion generation (Mali & Karfa, IIT Guwahati) lists 7 open challenges:
  1. RTL may itself be buggy, so assertions mined from RTL capture wrong behaviour.
  2. Signal-name hallucination (assertions reference signals absent from the RTL).
  3. Ambiguous or heterogeneous NL specs.
  4. One-shot generation has no formal feedback.
  5. Coverage metrics inflated by vacuous proofs ("Formal Coverage, Branch Coverage etc., are not sufficient").
  6. No analysis of redundant or subsumed assertions.
  7. Long-context limits.
  — [arXiv 2607.07444](https://arxiv.org/pdf/2607.07444)
- In that survey's case studies, only 11.6% (AssertLLM) and 10.6% (AssertionForge) of generated assertions were judged syntactically and semantically correct. On UART, AssertLLM produced 249 assertions with 29 proven, SANGAM 276 with 107 proven, and AssertionForge 253 with 27 proven. Vacuous assertions were about 22-36% on i2c/GA_68. — [arXiv 2607.07444](https://arxiv.org/pdf/2607.07444)
- Future directions stated in the same survey:
  - generate SVAs from the spec and use RTL only for signal mapping;
  - a mandatory signal-mapping step;
  - knowledge-graph spec representations;
  - vacuity metrics;
  - cone-of-influence-based prioritisation;
  - removing redundant assertions via equivalence/strength checks;
  - formal-log-guided rectification loops;
  - per-signal incremental generation with GraphRAG/LlamaIndex.

  It also notes there is no shared benchmark dataset or standard spec preprocessing. — [arXiv 2607.07444](https://arxiv.org/pdf/2607.07444)
- Methods named in that survey: Orenes-Vera et al. (iterative correction), Kande et al. (security assertions), ChIRAAG, LAAG-RV, AssertLLM, AssertionForge (knowledge graph), SANGAM (MCTS self-refine), AssertCoder (multimodal). — [arXiv 2607.07444](https://arxiv.org/pdf/2607.07444); ChIRAAG paper: [arXiv 2402.00093](https://arxiv.org/pdf/2402.00093); AssertLLM / Spec2SVA-Eval: [arXiv 2402.00386](https://arxiv.org/html/2402.00386v3)
- A USF survey on LLM-integrated DV (Oct 2026) tabulates SVA benchmarks and their gaps:

  | Benchmark | Size | Gap |
  |---|---|---|
  | AssertLLM | 20 designs | assumes bug-free golden RTL |
  | VERT | ~20k samples | synthetic snippets |
  | AssertionBench | 100 designs | no NL spec intent; mined-assertion bias |
  | FVEval | 571 cases | small human subset |
  | Hybrid-NL2SVA | 40 designs / 229 SVAs eval | property-level only |
  | CVDP-cid14 | 98 tasks | harness pass ≠ formal correctness |
  | AssertLLM2 | 83 designs | small, little community testing |

  — [arXiv 2610.10580](https://arxiv.org/html/2610.10580v1)
- The same USF survey names these open challenges:
  - spec/evidence semantic alignment;
  - scalable integration with simulators, formal engines and solvers;
  - generalisation to unseen designs;
  - rigorous evaluation of correctness, cost, robustness and human effort;
  - independent validation of intermediate artifacts in agentic pipelines;
  - training datasets with spec, hierarchy, intent and assertions plus contamination control;
  - neuro-symbolic / persistent agentic systems.

  — [arXiv 2610.10580](https://arxiv.org/html/2610.10580v1)
- FVEval (NVIDIA; AAAI) calls itself "only the first step". Problems it reports:
  - models hallucinate SVA operators;
  - BLEU does not correlate with formal equivalence;
  - design variety is narrow (arithmetic pipelines and FSMs only);
  - agentic / tool-feedback frameworks were not evaluated.

  Evaluation needs commercial Cadence Jasper for syntax and equivalence checking. — [arXiv 2410.23299](https://arxiv.org/html/2410.23299v1); [GitHub NVlabs/FVEval](https://github.com/NVlabs/FVEval); [AAAI version](https://ojs.aaai.org/index.php/AAAI/article/view/37079/41041)

**(a) Testbench / stimulus / coverage closure**
- LLM4Cov (UCSD + NVIDIA, Feb 2026 preprint) trains an offline agent for coverage-driven testbench generation on CVDP cid012.
  - Results: a fine-tuned Qwen3-4B reaches 69.2% agentic Cov-Pass, beating its 30B teacher (63.9%) and close to Qwen3-235B (69.9%).
  - Compute: about 72 GPU-hours of SFT on A100s, about 420k simulator calls.
  - Tools: Cadence Xcelium + IMC.
  - Stated limits: offline-only because simulation is slow; RL left for future work; full testbench regeneration instead of patching; stimulus only, no assertions; single task (cid012).

  — [arXiv 2602.16953](https://arxiv.org/html/2602.16953v2); [project page](https://hejiaz2023.github.io/llm4cov_oss/)
- Other 2025-2026 LLM-UVM / agentic DV works seen:
  - UVM² "LLM-aided UVM Machine": [arXiv 2504.19959](https://arxiv.org/html/2504.19959)
  - UVMarvel, subsystem-level: [Pith 2605.04704](https://pith.science/paper/2605.04704)
  - AgentDV closed-loop: [Pith 2608.27148](https://pith.science/paper/2608.27148)
  - data-integrity verification for LLM-driven coverage closure: [arXiv 2610.21570](https://arxiv.org/html/2610.21570)

  Details of these were not fetched.

**(a) LLM-generated RTL / RL with testbench feedback**
- RL with testbench feedback for Verilog generation ("Insights from Verification"): [arXiv 2504.15804](https://arxiv.org/abs/2504.15804).
- CodeV-R1, reasoning-enhanced Verilog: [arXiv 2505.24183](https://arxiv.org/abs/2505.24183). CodeV-R1-7B with DAPO reports 74% on a refined VerilogEval v2, per a Taiwan-funded comparison paper. — [arXiv 2604.15388](https://arxiv.org/html/2604.15388v1)

**(b) Processor fuzzing: open problems**
- Cascade (ETH, USENIX Sec'24):
  - Bugs found: 37 new bugs across VexRiscv, PicoRV32, Kronos, CVA6, Rocket and BOOM (new bugs in 5 of them; Rocket only re-surfaced a known one), plus 1 Yosys bug. CVE counts conflict inside the paper (28 in the abstract vs 29 in the intro).
  - Speed: reaches DifuzzRTL's 48-hour coverage in 30 minutes (97x).
  - Critique of prior fuzzers: DifuzzRTL test cases complete only 19.3% on average (median 1.7%). TheHuzz's coverage is dominated by toggle coverage. TheHuzz is not open source, and its authors did not respond to code requests for over a year. Some reported "bugs" are behaviours the spec permits.
  - Stated limits: masking known bugs under-explores components (auto RTL patching as future work); no self-modifying code; RISC-V-only, CISC harder; program construction takes 26.5-78.9% of fuzzing time.

  — [USENIX Sec'24 paper](https://usenix.org/system/files/usenixsecurity24-solt.pdf); [presentation page](https://www.usenix.org/conference/usenixsecurity24/presentation/solt); [artifact](https://comsec.ethz.ch/cascade)
- Encarsia (ETH, USENIX Sec'25) injects realistic bugs into Ibex, Rocket and BOOM via Yosys IR and confirms each with formal (Jasper or open-source Yosys). It released EnCorpus (90 verified bugs).
  - Results: in 24 hours, DifuzzRTL / ProcessorFuzz / Cascade found 41.67% / 41.67% / 40% of injected bugs. Structural coverage feedback did not help bug detection. Seeds matter a lot. Combining fuzzers found 21/30. TheHuzz could not be evaluated because it is not available.
  - Stated limits: formal confirmation succeeded only 2.3-45% of the time; Yosys has incomplete SystemVerilog support.
  - Future work: architectural / microarchitectural coverage metrics, black-box functional coverage models, combining fuzzers.

  — [paper](https://comsec-files.ethz.ch/papers/encarsia_sec25.pdf); [GitHub comsec-group/encarsia](https://github.com/comsec-group/encarsia); [Zenodo](https://doi.org/10.5281/zenodo.14664723); [SemiEngineering summary](https://semiengineering.com/analysis-of-risc-v-cpu-fuzzers-via-automatic-bug-injection-eth-zurich/)
- GenHuzz (USENIX Sec'25, TAMU/TU Darmstadt group):
  - Method: a roughly 12M-parameter GPT generates RISC-V programs and is tuned with PPO on RTL coverage.
  - Results on Rocket, BOOM and CVA6: 10 new issues, e.g. CVA6 PMP NA4 bypass (CVSS 9.3) and BOOM/Rocket LR/SC reservation bug (CVSS 8.5).
  - Compute: one A6000 trains it in about 1 hour. Uses Synopsys VCS.
  - Stated limits: static bugs only (the Spike oracle has no speculation/OoO); manual triage of mismatches; open RTL only.
  - Availability conflicts inside the paper: "released on Zenodo" vs "access on request".

  — [USENIX Sec'25 paper](https://www.usenix.org/system/files/usenixsecurity25-wu-lichao.pdf)
- Other recent fuzzing works found:
  - ReFuzz (contextual bandits to reuse tests): [arXiv 2512.04436](https://arxiv.org/pdf/2512.04436)
  - logic-solver-guided directed hardware fuzzing: [arXiv 2509.26509](https://arxiv.org/html/2509.26509v1)
  - coverage-guided pre-silicon fuzzing of open-source cores: [arXiv 2511.08443](https://arxiv.org/pdf/2511.08443)
  - ProcessorFuzz (CSR-transition coverage): [arXiv 2209.01789](https://arxiv.org/pdf/2209.01789), [HOST'23 PDF](https://bu-icsg.github.io/publications/2023/profuzz_host_2023.pdf)
  - DifuzzRTL (S&P'21): [PDF](https://compsec.snu.ac.kr/papers/hur-difuzzrtl.pdf)
  - RFuzz: [arXiv 2103.11518 / related](https://arxiv.org/abs/2103.11518) (the link appeared in search; content not verified)

**(c) Formal / information-flow / security**
- CellIFT (USENIX Sec'22) is cell-level dynamic IFT in RTL (Yosys pass). Its artifact meta-repo is open. — [paper](https://www.usenix.org/system/files/sec22-solt.pdf); [GitHub cellift-meta](https://github.com/comsec-group/cellift-meta)
- µCFI (CCS'24), formal verification of microarchitectural control-flow integrity: [ETH PDF](https://comsec.ethz.ch/wp-content/files/mucfi_ccs24.pdf), [ACM](https://dl.acm.org/doi/pdf/10.1145/3658644.3690344). VerIFI (EuroS&P'26), formal microarchitectural information-flow integrity: [PDF](https://comsec-files.ethz.ch/papers/ifi_eurosp26.pdf). Details not fetched.
- LLM-IFT, LLM-powered information-flow tracking: [arXiv 2504.07015](https://arxiv.org/pdf/2504.07015). Efficient HW IFT for pre-silicon security testing (2026): [arXiv 2609.06791](https://arxiv.org/html/2609.06791). Details not fetched.
- Hack@DAC/DATE/CHES'25 (all OpenTitan-based), from the AttackonCTF paper:
  - LLM-based detectors reach 75-83% detection on unobfuscated designs, but under obfuscation accuracy drops to about 15%.
  - The authors read this as reliance on syntactic diffs rather than security reasoning; detectors can also diff against the clean design.
  - Stated gaps: only two LLMs tested (Claude Sonnet 4.5, GPT-5); single platform (OpenTitan); scarcity of open designs.

  — [arXiv 2606.15809](https://arxiv.org/html/2606.15809v1); [HackTheSilicon](https://hackthesilicon.com/)
- Related security-bug LLM works:
  - BugWhisperer (fine-tuned LLMs for SoC vuln detection): [IACR ePrint 2025/546](https://eprint.iacr.org/2025/546)
  - Fixbench-RTL (RTL debugging benchmark, AsianHOST'25): [PDF](https://ece.k-state.edu/research/hardware-security/papers/AsianHOST2025_Fixbench_RTL.pdf)
  - fixing HW security bugs with LLMs: [arXiv 2302.01215](https://arxiv.org/pdf/2302.01215)
  - UF team won 1st place at Hack@DAC 2025: [UF page](https://swarup.ece.ufl.edu/2025/07/first-place-win-in-hackdac-competition)

### Inferences
- Several independent sources repeat the same gaps: Encarsia's "structural coverage doesn't help", Cascade's toggle-coverage critique, and GenHuzz's static-only oracle. That points to **microarchitectural/semantic coverage metrics and speculative-aware oracles** as the central open problem in CPU fuzzing.
- In LLM-SVA work, the recurring unsolved items are **vacuity, redundancy, and signal-grounding**. They are tool-checkable with open-source formal (SymbiYosys/Yosys), which makes them good undergraduate targets.
- Most headline LLM-DV benchmarks (FVEval, CVDP cid12-14, LLM4Cov, FIXME) depend on commercial tools (Jasper, Xcelium, VCS). **Open-source evaluation ports** are an obvious reproducibility contribution.

### Gaps
- I did not fetch DAC'25 / ICCAD'25 / MLCAD'25 / LAD'25 proceedings pages directly. The open problems above come from arXiv/USENIX papers. Venue attributions for AssertionForge, SANGAM, AssertCoder, AssertLLM2, VERT and AssertionBench were not verified.
- Not verified this session: ChipNeMo, LLM4DV, AutoSVA, VerilogEval, RTLLM, MorFuzz, SurgeFuzz, HyPFuzz, TheHuzz; and the bug-localization works (VeriDebug, MEIC, HDLdebugger).
  - [UNVERIFIED-PRIOR] AutoSVA (DAC'21, Orenes-Vera, Princeton) generates SVA from annotated interfaces and is open source on GitHub (PrincetonUniversity/AutoSVA).
  - [UNVERIFIED-PRIOR] LLM4DV (Zhang et al., 2023) is an LLM stimulus-generation framework with open code.
  - [UNVERIFIED-PRIOR] ChipNeMo (NVIDIA 2023) is a domain-adapted LLM, not released.

## Q2. Which benchmarks exist (Hack@DAC, VerilogEval, RTLLM, FVEval, CVDP) and what is missing?

### Takeaway
CVDP (NVIDIA, 2025) is the broadest DV benchmark. It has 783 problems in 13 categories and shows verification tasks are far from solved, but its DV categories need Cadence Xcelium. FVEval needs Jasper. FIXME needs VCS. The main gaps: no fully open-source-toolchain DV benchmark, few large-design or SoC-level tasks, no vacuity/redundancy-aware SVA metrics, contamination and diff-shortcut problems in Hack@DAC-style security sets, and single-platform security benchmarks (OpenTitan).

### Cited Findings
- **CVDP** (NVIDIA, arXiv 2506.14074):
  - Size: 783 retained problems (617 non-agentic, 166 agentic) out of 1,313 written; 13 categories.
  - Best pass@1 by category:

    | Category | Best pass@1 | Model |
    |---|---|---|
    | Spec-to-RTL (cid03) | 48% | Claude 3.7 Sonnet |
    | Testbench stimulus (cid12) | 25% | Claude 3.7 Sonnet |
    | Testbench checker (cid13) | 11% | o4-mini |
    | Assertion generation (cid14) | 23% | Claude 3.7 Sonnet (Thinking) |
    | Debugging (cid16) | 53% | Claude 3.7 Sonnet |
    | Overall code generation | 33.56% | Claude 3.7 Sonnet |

    Models "struggle to produce even syntactically valid testbench code."
  - Tools: Icarus, Yosys, Verilator, CocoTB and Docker, but **Cadence Xcelium is required for cid12-14**.
  - Stated limits: oracle agentic contexts; Q&A too easy (they suggest a spec-from-RTL category); no full-lifecycle or org-specific tasks; may contain errors.

  — [arXiv 2506.14074](https://arxiv.org/html/2506.14074v1); [GitHub NVlabs/cvdp_benchmark](https://github.com/NVlabs/cvdp_benchmark); Si2 note on CVDP 1.1.0: [si2.org](https://si2.org/summary-and-key-improvements-in-cvdp1-1-0/); Turing's data contribution: [case study](https://www.turing.com/case-study/benchmarking-rtl-agents-with-real-world-verilog-tasks-for-nvidia-cvdp)
- **FVEval** (NVIDIA):
  - Subsets: NL2SVA-Human (79 assertions), NL2SVA-Machine (300), Design2SVA (192).
  - Best results: GPT-4o functional score 0.456 on NL2SVA-Human. Design2SVA Func@5 is 0.615 (pipelines) and 0.906 (FSMs).
  - Requires Jasper.

  — [arXiv 2410.23299](https://arxiv.org/html/2410.23299v1); [GitHub](https://github.com/NVlabs/FVEval)
- **FIXME** (Southeast University, Nanjing, 2025):
  - Size: 180 tasks in 6 DV sub-domains (spec comprehension, reference model, testcase design, testbench, SVA, debugging) at L1-L3 difficulty; designs from OpenCores.
  - Tools: Synopsys VCS.
  - Results: testcase design is about 7-11% for all models; SVA functional pass is about 14-22%.
  - The paper has internal number inconsistencies (text vs Table III).
  - Future work: FSDB→LLM-friendly IR; more open datasets.

  — [arXiv 2507.04276](https://arxiv.org/html/2507.04276); [GitHub ChatDesignVerification/FIXME](https://github.com/ChatDesignVerification/FIXME)
- **SVA benchmark gaps table** (AssertLLM, VERT, AssertionBench, FVEval, Hybrid-NL2SVA, CVDP-cid14, AssertLLM2): see Q1. — [arXiv 2610.10580](https://arxiv.org/html/2610.10580v1)
- **Hack@DAC-family:** all '25 editions are OpenTitan-based. LLM detectors exploit diffs and degrade under obfuscation. No new dataset was released by the AttackonCTF paper. — [arXiv 2606.15809](https://arxiv.org/html/2606.15809v1); [HackTheSilicon](https://hackthesilicon.com/)
- **EnCorpus:** 90 formally confirmed injected CPU bugs (Ibex, Rocket, BOOM), usable as a fuzzer benchmark. — [Encarsia GitHub](https://github.com/comsec-group/encarsia)
- **VerilogEval v2:** used refined by a Taiwan-funded group because of issues in the original, so their scores are not directly comparable. — [arXiv 2604.15388](https://arxiv.org/html/2604.15388v1)
- **Fixbench-RTL**, an RTL debugging benchmark: [AsianHOST'25 PDF](https://ece.k-state.edu/research/hardware-security/papers/AsianHOST2025_Fixbench_RTL.pdf)

### Inferences
Missing pieces, any of which could be an undergraduate contribution:
1. An **open-tool port** of CVDP cid12-14 / FVEval: SymbiYosys + Verilator/Icarus, with an equivalence check via `sby` or EBMC.
2. **Vacuity/redundancy/COI-aware SVA metrics** (the survey explicitly asks for them).
3. **Security-bug benchmarks beyond OpenTitan** (e.g. CVA6, Rocket, Caliptra) with obfuscation and diff-free settings.
4. **Contamination-controlled** held-out splits.
5. Benchmarks for verifying **LLM-generated RTL** (e.g. formal equivalence vs reference rather than a testbench pass).

### Gaps
- RTLLM and VerilogEval primary pages were not fetched. [UNVERIFIED-PRIOR] VerilogEval (NVIDIA, ICCAD'23; v2 2024) is at github.com/NVlabs/verilog-eval. RTLLM (HKUST, ASP-DAC'24) is at github.com/hkust-zhiyao/RTLLM. Both are RTL-generation benchmarks, not DV.
- Hack@DAC bug lists and buggy-SoC releases (Hack@DAC'18/'19/'21 on OpenPiton/Ariane) were not verified this session.

## Q3. Which fuzzers are open source, which cores did they find bugs in, and what are the reproducibility problems?

### Takeaway
Open, reusable fuzzers include Cascade, Encarsia (an evaluation framework), the CellIFT meta-repo, DifuzzRTL and ProcessorFuzz. TheHuzz is closed and unobtainable. GenHuzz's availability is contradictory. Reproducibility problems: commercial simulators (VCS for GenHuzz), inconsistent coverage metrics across papers, ISS mismatches that are spec-legal, known-bug masking, and CVE counts that don't match inside a paper.

### Cited Findings

| Fuzzer | Open? | Cores / bugs | Notes |
|---|---|---|---|
| Cascade (USENIX Sec'24) | Yes ([comsec.ethz.ch/cascade](https://comsec.ethz.ch/cascade)) | 37 new bugs: VexRiscv, PicoRV32, Kronos, CVA6, BOOM (+Rocket known bug) + 1 Yosys bug; 28 or 29 CVEs | Black-box, Verilator-based; RISC-V only — [paper](https://usenix.org/system/files/usenixsecurity24-solt.pdf) |
| Encarsia (USENIX Sec'25) | Yes ([GitHub](https://github.com/comsec-group/encarsia)) | Bug injection into Ibex/Rocket/BOOM; 90-bug EnCorpus | Fuzzers find about 40% in 24 h — [paper](https://comsec-files.ethz.ch/papers/encarsia_sec25.pdf) |
| GenHuzz (USENIX Sec'25) | Contradictory (Zenodo vs on request) | Rocket, BOOM, CVA6; 10 new issues | VCS; 1×A6000 — [paper](https://www.usenix.org/system/files/usenixsecurity25-wu-lichao.pdf) |
| TheHuzz | Not open; authors unresponsive | — | Per [Cascade](https://usenix.org/system/files/usenixsecurity24-solt.pdf) and [Encarsia](https://comsec-files.ethz.ch/papers/encarsia_sec25.pdf) |
| DifuzzRTL (S&P'21) | Evaluated by Encarsia (implies usable code) | — | Low test-case completion rate (19.3% avg) — [Cascade](https://usenix.org/system/files/usenixsecurity24-solt.pdf); [paper](https://compsec.snu.ac.kr/papers/hur-difuzzrtl.pdf) |
| ProcessorFuzz (HOST'23) | Evaluated by Encarsia | — | CSR-guided — [arXiv](https://arxiv.org/pdf/2209.01789) |
| HyPFuzz | — | Built on TheHuzz metric; "found only one new bug" per Cascade | — [Cascade](https://usenix.org/system/files/usenixsecurity24-solt.pdf) |
| CellIFT (Sec'22) | Yes ([cellift-meta](https://github.com/comsec-group/cellift-meta)) | IFT instrumentation | Yosys pass |

- Encarsia found that DifuzzRTL's known-bug filtering also produced false positives, with 1% of inputs filtered. — [Encarsia](https://comsec-files.ethz.ch/papers/encarsia_sec25.pdf)

### Inferences
- Undergraduate-scale reproducibility study: rerun Cascade, DifuzzRTL and ProcessorFuzz on EnCorpus under one fixed open toolchain (Verilator) and add a newer core (e.g. CVA6 or a newer Ibex). Alternatively, add a new mutation class to Encarsia, such as CSR/PMP-specific or FSM-transition mutations. Needs a CPU server only; no GPU.

### Gaps
- MorFuzz (USENIX Sec'23), SurgeFuzz (ASP-DAC'23), HyPFuzz (USENIX Sec'23), TheHuzz (USENIX Sec'22) and RFuzz (ICCAD'18) primary pages were not fetched. Their bug counts and open-source status are therefore unverified here. [UNVERIFIED-PRIOR] MorFuzz (Tsinghua) has code on GitHub and reported bugs in CVA6, BOOM and Rocket. RFuzz is in the ekiwi/rfuzz repo. Verify before citing.

## Q4. Formal verification advances (open-source RISC-V formal, ISA formal, IFT/Spectre, equivalence)

### Takeaway
ETH COMSEC dominates open RTL security-verification artifacts: CellIFT, µCFI (CCS'24) and VerIFI (EuroS&P'26). LLM-assisted IFT has also appeared (LLM-IFT 2025). Open-source formal (Yosys-based) is usable, but SystemVerilog support gaps limit it: Encarsia could not preserve assertions, and its formal confirmations often failed (2.3-45% success).

### Cited Findings
- µCFI, formal verification of microarchitectural CFI: [CCS'24 PDF](https://comsec.ethz.ch/wp-content/files/mucfi_ccs24.pdf)
- VerIFI, formal microarchitectural information-flow integrity: [EuroS&P'26 PDF](https://comsec-files.ethz.ch/papers/ifi_eurosp26.pdf)
- CellIFT: [paper](https://www.usenix.org/system/files/sec22-solt.pdf), [artifact](https://github.com/comsec-group/cellift-meta)
- LLM-IFT: [arXiv 2504.07015](https://arxiv.org/pdf/2504.07015). Efficient HW-IFT for pre-silicon testing: [arXiv 2609.06791](https://arxiv.org/html/2609.06791)
- Yosys does not support all SystemVerilog features, and formal confirmation was often inconclusive. — [Encarsia](https://comsec-files.ethz.ch/papers/encarsia_sec25.pdf)
- The USF survey covers LLMs for proof generation and model checking, logic equivalence checking, and SAT/SMT optimisation (Section VI) as an emerging subarea. — [arXiv 2610.10580](https://arxiv.org/html/2610.10580v1)

### Inferences
- Feasible undergraduate work: use LLM agents to write riscv-formal / SymbiYosys harnesses for small cores, then measure proof success and vacuity. Or port FVEval's Jasper-based equivalence check to SymbiYosys or EBMC.

### Gaps
- [UNVERIFIED-PRIOR] riscv-formal (YosysHQ), Sail RISC-V ISA model, and Spectre RTL verification tools (e.g. LEAVE, UPEC, Contract Shadow Logic, ISCA'24?) were not fetched. Treat as leads only.

## Q5. Which items are feasible for a strong undergraduate in 3-9 months?

### Takeaway
The highest-feasibility projects are open-tool re-implementations, metric add-ons, and benchmark extensions on top of existing open artifacts (Encarsia/EnCorpus, Cascade, FVEval, CVDP, FIXME, CellIFT). They need CPUs and API credits rather than large GPUs. Fine-tuning à la LLM4Cov needs about 72 A100-hours plus a commercial simulator, which is harder.

### Cited Findings (ingredients for project ideas)

| Idea | Builds on | Explicit motivation | Compute / tools | Difficulty |
|---|---|---|---|---|
| Open-source FVEval/CVDP-cid14 harness (SymbiYosys equivalence instead of Jasper) | [FVEval GitHub](https://github.com/NVlabs/FVEval), [CVDP GitHub](https://github.com/NVlabs/cvdp_benchmark) | Both need commercial tools ([FVEval](https://arxiv.org/html/2410.23299v1), [CVDP](https://arxiv.org/html/2506.14074v1)) | CPU + LLM API; Yosys/SBY | Medium |
| Vacuity/redundancy/COI-aware SVA metric + signal-grounding filter for LLM SVA | AssertLLM/AssertionForge outputs | Explicit future work in [2607.07444](https://arxiv.org/pdf/2607.07444) | CPU, open formal | Low-medium; good workshop paper (LAD/MLCAD/DVCon) |
| Fuzzer bake-off on EnCorpus + new bug mutation classes | [Encarsia](https://github.com/comsec-group/encarsia), [Cascade](https://comsec.ethz.ch/cascade) | Future work: new coverage metrics, combining fuzzers ([Encarsia](https://comsec-files.ethz.ch/papers/encarsia_sec25.pdf)) | Multi-core CPU, Verilator | Medium |
| Microarchitectural coverage metric (e.g. pipeline-hazard / CSR-transition) plugged into Cascade | Cascade | Structural coverage doesn't track bugs ([Encarsia](https://comsec-files.ethz.ch/papers/encarsia_sec25.pdf)) | CPU | Medium-high |
| Obfuscation-robust / diff-free Hack@DAC-style security-bug benchmark on a second platform (e.g. CVA6) | [HackTheSilicon](https://hackthesilicon.com/) | Single-platform, diff shortcut ([2606.15809](https://arxiv.org/html/2606.15809v1)) | CPU + API | Medium |
| LLM testbench/checker agent evaluated on CVDP cid12/13 with Verilator+cocotb coverage | [CVDP](https://github.com/NVlabs/cvdp_benchmark) | cid13 best is only 11% | API or 1 GPU for 7B; Xcelium absent → coverage via Verilator | Medium |
| Small RL/SFT for stimulus (LLM4Cov-style at 1-4B) | [LLM4Cov](https://hejiaz2023.github.io/llm4cov_oss/) | RL left as future work | ≥1-4 A100s, ~72 GPU-h reported | High |

### Inferences
- Projects 1-3 can produce an open-source tool plus a workshop paper (e.g. LAD, MLCAD, DVCon, a CAD-contest-style artifact) within 3-6 months.
- GPU-heavy training is feasible only with access to NCHC Taipei-1 or similar. The Taiwan-funded paper used it. — [arXiv 2604.15388](https://arxiv.org/html/2604.15388v1)

### Gaps
- No venue acceptance rates or workshop deadlines were checked.

## Q6. Taiwanese research activity (NTU, NYCU, NTHU, NCKU) and TSMC/MediaTek/Realtek interest

### Takeaway
Concrete evidence found this session is limited. One 2026 Taiwan-funded paper ("Exploring LLM-based Verilog Code Generation with Data-Efficient Fine-Tuning and Testbench Automation") acknowledges Academia Sinica's SiliconMind project, NSTC grants, and NCHC Taipei-1. The NTU EDA Lab exists, but its page gave no content. Industry (TSMC/MediaTek/Realtek) DV/AI-EDA statements were not found in primary sources.

### Cited Findings
- arXiv 2604.15388:
  - Acknowledgements: Academia Sinica SiliconMind Project; NSTC grants 112-2221-E-002-159-MY3 and 114-2221-E-006-165-MY3; NCHC Taipei-1.
  - Method: multi-agent (GPT-4.1) spec refinement and testbench generation, then SFT of Qwen-Coder-7B.
  - Results: MA-tb-7B gets 68% pass@1 on a refined VerilogEval v2 with 38k samples. CodeV-R1-7B gets 74%.
  - Compute: 2×8 H100 DGX; Icarus Verilog.
  - No code link; author list not visible in the fetched HTML.

  — [arXiv 2604.15388](https://arxiv.org/html/2604.15388v1)
- NTU EDA Lab homepage: [eda.ee.ntu.edu.tw](https://eda.ee.ntu.edu.tw/). The page returned no content. NTU GIEE faculty list: [giee.ntu.edu.tw](https://giee.ntu.edu.tw/en/faculty_all.php)
- Prof. Jie-Hong Roland Jiang (NTU EE; logic synthesis and formal verification): [NTU profile](https://ee.ntu.edu.tw/en/article/teacher.person/jobSN/3/navSN/356/webSN/385/teacherSN/12), [publication list](http://www.ee.ntu.edu.tw/publist1.php?id=678), [Google Scholar](https://scholar.google.com/citations?user=p2V7WagAAAAJ&hl=en). Specific LLM-for-verification papers from his group were not found this session.
- Prof. Mark Po-Hung Lin (NYCU; EDA): [homepage](https://sites.google.com/view/mphlin). NYCU CS faculty: [list](https://www.cs.nycu.edu.tw/members/prof?locale=en). Prof. Cheng-Wen Wu (NTHU/NCKU; test and verification): [Wikipedia](https://en.wikipedia.org/wiki/Wu_Cheng-wen_(engineer)). Their LLM-DV work was not verified.
- TSMC OIP 2025 featured AI and chiplets prominently ([Design & Reuse](https://www.design-reuse.com/news/202529420-ai-and-chiplets-prominent-at-tsmc-oip-2025/)). That is an ecosystem signal, not a DV-specific statement.

### Inferences
- NSTC grant codes follow the pattern 2221-E-002 = NTU and E-006 = NCKU. This suggests the 2604.15388 paper involves NTU and NCKU PIs. That reading is not confirmed from the author list.
- Academia Sinica's "SiliconMind" looks like a national LLM-for-chip-design effort worth checking for collaboration.

### Gaps
- No primary sources were found for MediaTek/Realtek/TSMC DV-specific AI-for-EDA programs, NTHU or NCKU LLM-EDA lab pages, or Taiwan's IC/CAD Contest verification problems.
  - [UNVERIFIED-PRIOR] Leads: the ICCAD CAD Contest has long had Taiwan-organised problems with TSMC/Cadence/Synopsys sponsors. Prof. Yao-Wen Chang (NTU) works on physical design. Prof. Chung-Yang (Ric) Huang (NTU) works on formal/verification. Prof. Iris Hui-Ru Jiang (NTU) works on EDA/ML. Prof. Ching-Yi Huang? Verify all names before use.
