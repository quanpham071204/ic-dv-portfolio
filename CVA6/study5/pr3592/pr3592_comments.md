# Comment của Quân trên PR #3592 (openhwfoundation/cva6)
PR: https://github.com/openhwfoundation/cva6/pull/3592

---

## Comment 1: 2026-10-27T10:37:26Z

Link: https://github.com/openhwfoundation/cva6/pull/3592#issuecomment-6439754666

### Setup

I tested this PR against the ACT4 privileged tests, using Sail as the reference model.

- **PR HEAD:** `09a4e61c1`
- **Target:** `cv64a6_imafdc_sv39_hpdcache`
- **Verilator:** `5.008`
- **Focused tests:** `Sv_Zicbo_sv39_zicbom_exceptions_Smode-00` and `Sv_Zicbo_sv39_zicbom_exceptions_Umode-00`
- **Regression coverage:** The full 91-test privileged suite covering Sm, S, Sv, and Sstvecd tests.

### Build note

The build required three local port/wire naming fixes:

- `core/issue_stage.sv`: added and connected `is_cbo_mgmt_o`.
- `core/ex_stage.sv`: connected the LSU port using its declared name, `is_cbo_mgmt`.
- `core/cva6.sv`: declared and connected `cbo_mgmt_id_ex`.

The results below were obtained with these build-only changes applied. They are not proposed functional fixes for the CBO permission issue.

### Results

The Zicbom specification permits a CBO management instruction when **either the load permission or the store permission** is granted. Therefore, a page with `R=1, W=0` should not trigger a page fault solely because its write permission is unset.

- **S-mode:** PASS with this PR. The baseline (`master_candidate` at `fbeefd0`, with linker fix `e3a72caab`) FAILs.
- **U-mode:** FAIL with this PR. The same test also FAILs on the baseline with the same symptom, so this PR does not appear to introduce the U-mode failure, but it does not resolve it either.
- The failing U-mode test is `cp_PTE_r_set_w_unset_zicbom_u_test4_clean`. It executes `cbo.clean` at `sepc = 0x1800006d8` (VA; `0x800006d8` in the ELF), with `stval = 0x14000d000`. The PTE has `R=1, W=0, U=1`. CVA6 raises a store/AMO page fault (`scause=0xf`), while Sail does not trap at this access.

### Debug evidence

I added a `$display` in the `PROPAGATE_ERROR` branch of `core/cva6_mmu/cva6_ptw.sv`, immediately after the permission-check block around lines 509–523. The U-mode log reports:

```text
[PTW] time=10120 store=1 cbo=0 r=1 w=0 d=1 u=1
```

At the permission-check point, the PTW sees `store=1, cbo=0`. It therefore applies the ordinary store-access condition (`pte.w && pte.d`), enters `PROPAGATE_ERROR`, and ultimately raises a store/AMO page fault.

`lsu_is_cbo_mgmt_i` is connected directly from the LSU port (`load_store_unit.sv:300`) and is used in the PTW permission check (`cva6_ptw.sv:515–519`).

In the S-mode log, the same type of CBO access reaches the PTW with both `cbo=1` and `cbo=0` on different occasions. No S-mode PTW error log reports `r=1, w=0`, consistent with the S-mode PASS result.

### Suggestion

Ensure the CBO-management flag is held stable together with the translation request throughout the page-table walk. For example, the `store_unit` could retain the flag for as long as it holds `st_translation_req`, or the PTW could register the flag when a walk starts and use that registered value until the walk completes.

### Regression

The full 91-test ACT4 privileged regression completed with **82/91 PASS, 9 FAIL, and 0 timeouts** on the PR build. The baseline had **81 PASS and 10 FAIL**.

The only difference from the baseline was `Sv_Zicbo_sv39_zicbom_exceptions_Smode-00`, which changed from FAIL to PASS. No previously passing test regressed to FAIL. All nine remaining failures were already present in the baseline and are unrelated to this PR:

- Zicbo U-mode exception test (**1**).
- FS dirty-state issue (#3173) (**2**).
- LR exception-type issues (#2455 / #3394) (**5**).
- Test-side issue: `Sm_mcsr_cntr-00` (**1**).

Both Zicbo tests and the full 91-test regression were run using the same binary.


---

## Comment 2: 2026-10-27T14:52:34Z

Link: https://github.com/openhwfoundation/cva6/pull/3592#issuecomment-6445198331

 @Chandana5599 Before rerunning CI, could you please fix the three port/wire naming mismatches mentioned in my review? I expect the build to fail on `09a4e61` otherwise.

Also, could you take a look at the U-mode Zicbom failure? The CBO-management flag does not appear to be held stable throughout the PTW walk, causing `cbo.clean` on an `R=1, W=0` page to raise an unexpected store page fault.
