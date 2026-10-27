# Study 5: xác minh 10 FAIL của ACT4 priv trên CVA6

Ngày 27/10/2026. DUT: CVA6 `~/work/cva6`, `Variane_testharness` (cv64a6_imafdc_sv39_hpdcache_pmp_mmu_axi). Config ACT: `cv64a6_study4` (riscv-arch-test, nhánh `study4-cva6`).
Kết quả toàn bộ priv: 91 test, 81 PASS, 10 FAIL, 0 TIMEOUT (chi tiết trong `fail_summary.txt`).

## Tóm tắt

| # | Hành vi | Test | Kết luận | Issue upstream |
|---|---|---|---|---|
| 1 | FS không lên Dirty khi `fcvt.w.s` bật NX | S_F-00, Sm_F-00 | **Bug RTL, đã xác nhận** | Trùng [#3173](https://github.com/openhwfoundation/cva6/issues/3173) (open) |
| 2 | `lr.w` báo cause Store/AMO (6 / 0xf) thay vì Load (4 / 0xd) | 5 test Zalrsc | **Bug RTL, spec bắt buộc dùng cause Load** | Trùng [#2455](https://github.com/openhwfoundation/cva6/issues/2455) (misaligned), [#3394](https://github.com/openhwfoundation/cva6/issues/3394) (page fault); liên quan [#3606](https://github.com/openhwfoundation/cva6/issues/3606) (PMP), [#935](https://github.com/openhwfoundation/cva6/issues/935) (closed) |
| 3 | `cbo.clean` gây store page fault trên trang R=1, W=0 | 2 test Zicbo | **Bug RTL, đã xác nhận** | Trùng [#3431](https://github.com/openhwfoundation/cva6/issues/3431) (open); PR sửa [#3592](https://github.com/openhwfoundation/cva6/pull/3592) (open, chưa review) |
| 4 | `rdtime` trap illegal | Sm_mcsr_cntr-00 | **Đổi phân loại (a) thành (b) lỗi test**: không sửa được bằng config | Chưa thấy issue (riscv-arch-test) |

Không tìm được bug RTL mới nào: cả 3 hành vi đều đã có issue upstream.

---

## Bước 1: FS dirty (trace RVFI)

Chạy lại trong `~/study5/dbg_SF` và `~/study5/dbg_SmF` (không dùng `~/study5/run`).

Trace `trace_rvfi_hart_00.dasm` của S_F-00:
```
0x80001540 flw ft5,0(gp)          f 5 0xffffffff3fc00000   # f5 = 1.5f (NaN-boxed)
0x800026c4 fsflags x0                                       # fflags = 0
0x800026d4 csrc sstatus,0x6000 ; 0x800026e0 csrs sstatus,0x2000   # FS = Initial (01)
0x800026e4 fcvt.w.s a4,ft5 (rm=dyn, RNE)  x14 0x0000000000000002
0x800026e8 csrr a4,sstatus        x14 0x0000000200002020   # FS=01, SD=0
```
Sm_F-00 giống hệt: f5 = 0x3fc00000, `fcvt.w.s x9` cho ra 2, `csrr mstatus` = 0x0000000a00002080 (FS=01).

- 1.5 làm tròn RNE ra 2, kết quả không chính xác nên **NX được set, fflags đổi từ 0x00 sang 0x01**. Trạng thái FP thực sự bị thay đổi. Trace RVFI không in fflags; kết luận này suy ra từ IEEE-754 (1.5 không biểu diễn chính xác được bằng số nguyên) và từ việc Sail chờ FS=Dirty.
- Expected (Sail): 0x8000000200006020 (FS=11, SD=1).

Spec (Privileged, mục "Extension Context Status in mstatus", `src/priv/machine.adoc`):
- *"When the status is Dirty, the corresponding state has potentially been modified since the last context save."* (norm:mstatus_fs_vs_xs_dirty_op)
- *"If an instruction explicitly or implicitly writes a floating-point register or the fcsr but does not alter its contents, and FS=Initial or FS=Clean, it is implementation-defined whether FS transitions to Dirty."* (norm:mstatus_fs_no_change_dirty). Theo đó, khi nội dung fcsr **có** thay đổi thì FS bắt buộc phải lên Dirty.

CVA6:
- `core/include/ariane_pkg.sv:609-618` `fd_changes_rd_state()`: trả 0 cho `FCVT_F2I`, `FMV_F2X`, `FCLASS`, store FP.
- `core/commit_stage.sv:125-131`: `dirty_fp_state_o` chỉ được set khi FU là FPU **và** `fd_changes_rd_state()`, hoặc khi rd là thanh ghi FP.
- `core/csr_regfile.sv:2155-2157`: `csr_write_fflags_i` OR cờ vào `fcsr_d.fflags` nhưng **không** set `mstatus_d.fs = Dirty` (việc set Dirty nằm ở dòng 2132, chỉ theo `dirty_fp_state_csr || dirty_fp_state_i`).

Các lệnh FP→int khác:
- `fcvt.{w,wu,l,lu}.{s,d}` (FCVT_F2I) đều **bị lỗi** khi bật cờ NV/NX.
- `fmv.x.w/.d` và `fclass` không bao giờ bật cờ, nên việc loại chúng ra là hợp lệ.
- `feq/flt/fle` (FCMP) **không** bị loại, nên luôn được đánh Dirty (bảo thủ, hợp lệ).

Vì vậy chỉ FCVT_F2I sai. Cách sửa hợp lý: set Dirty khi `csr_write_fflags_i` có cờ mới (khác 0), hoặc bỏ FCVT_F2I khỏi danh sách loại trừ.

## Bước 2: loại exception của LR (spec + Sail)

Spec:
- Privileged, `machine.adoc` (mcause): *"Note that load and load-reserved instructions generate load exceptions, whereas store, store-conditional, and AMO instructions generate store/AMO exceptions."* (norm:mcause_exccode_ld_ldrsv / norm:mcause_exccode_st_sc_amo)
- Unprivileged Zalrsc (`zalrsc.adoc`, norm:lr_sc_alignment): khi địa chỉ không aligned thì *"an address-misaligned exception or an access-fault exception will be generated"*. Câu này cho chọn misaligned hoặc access-fault, nhưng không cho đổi sang kiểu store.
- PMP (`machine.adoc` norm:pmp_load_fault): load và load-reserved vi phạm PMP thì sinh load access-fault.

Kết luận: spec **bắt buộc** LR dùng cause kiểu Load: 4 (misaligned) / 0xd (page fault) / 5 (access fault). Riêng với misaligned, được phép chọn access-fault (5) thay cho misaligned (4), nhưng cause 6 và 0xf luôn sai.

Sail (golden), `model/extensions/A/zalrsc_insts.sail:45`: LR gọi `vmem_read(..., LoadReserved(aq, rl, Data), ...)`, tức là một access kiểu đọc, nên exception sinh ra là kiểu Load. SC (dòng 73) dùng `vmem_write(..., StoreConditional ...)`.

CVA6:
- `core/decoder.sv:1592`: với `OpcodeAmo`, `instruction_o.fu = STORE` (gồm cả `AMO_LRW` ở dòng 1603 và `AMO_LRD` ở dòng 1622).
- `core/load_store_unit.sv:589-604`: FU STORE đi đường `st_translation_req`, và `lsu_is_store_i` bằng 1.
- `core/load_store_unit.sv:717-719`: misaligned với FU STORE gán `ST_ADDR_MISALIGNED`.
- `core/cva6_mmu/cva6_mmu.sv:635-651` (và 704-718): `lsu_is_store_q` dẫn tới kiểm tra W/D và gán `STORE_PAGE_FAULT`.

Hệ quả thêm (chưa test riêng): LR trên trang R=1, W=0 hoặc vùng PMP R-only sẽ bị fault sai. Issue #3606 đã báo phần PMP.

## Bước 3: quyền truy cập của CBO

Trap tại `0x800006d0 cbo.clean (a5)`, nhãn `cp_PTE_r_set_w_unset_zicbom_s_test4_clean`, scause=0xf, stval=0x14000d000. Bản Umode trap tại 0x800006d8.
PTE của trang test4 (source `Sv_Zicbo_sv39_zicbom_exceptions_Smode-00.S`): `SUPERPAGE_PTE_SETUP_SV39(rvtest_data_1, (PTE_D | PTE_A | PTE_X | PTE_R | PTE_V), va_data, LEVEL2)`, tức superpage 1 GiB với **R=1, W=0**, X=1, A=D=1.
Sail không trap ở đây; trap đầu tiên Sail chờ là test6 (0x80000970).

Spec Zicbom (`src/unpriv/cmo.adoc`, norm:cbm_access / norm:cbm_unperm_fault):
- *"A cache-block management instruction is permitted to access the specified cache block whenever a load instruction or store instruction is permitted to access the corresponding physical addresses."*
- Chỉ khi không quyền nào được phép thì mới *"raises a store page-fault ... if address translation does not permit any access"*.
- Áp dụng giống nhau cho cả clean, flush và inval: cả ba thuộc nhóm "cache-block management", chỉ cần R **hoặc** W. Riêng `cbo.zero` thì cần quyền store (norm:cbz_access).

CVA6:
- `core/decoder.sv:444`: CBO được decode với `instruction_o.fu = STORE`.
- `core/store_unit.sv:286-302`: CBO đi qua store unit, rồi dùng `st_translation_req`.
- `core/cva6_mmu/cva6_mmu.sv:635-651`: `!dtlb_pte_q.w || ... || !dtlb_pte_q.d` dẫn tới `STORE_PAGE_FAULT`. **Ở đây CBO bị kiểm tra W như một store thường.**
- Không có nhánh riêng nào cho CBO trong MMU/PMP. PR #3592 thêm cờ CBO đi xuyên decode→LSU→MMU/PMP để sửa đúng chỗ này.

## Bước 4: mâu thuẫn RVMODEL_MTIME_ADDRESS

Thử: backup `rvmodel_macros.h` sang `~/study5/rvmodel_macros.h.bak_before_mtime`, rồi comment dòng 52 `#define RVMODEL_MTIME_ADDRESS 0x0200BFF8`.
Kết quả: **build fail**:
```
tests/env/check_defines.h:100: #error "UDB_MTI_INTR_IMPL is set but RVMODEL_MTIME_ADDRESS is not defined."
```
Lý do: yaml khai báo `MTI_INTR_IMPL: true` (dòng 327), và framework bắt buộc phải có mtime để test timer interrupt. Variane testharness có CLINT (mtime ở 0x0200BFF8), nên **define này đúng**. Chỗ sai là comment trong `cv64a6_study4.yaml:77-80`: comment này chép từ config Ara và không đúng với Variane.

Đã **khôi phục** file từ backup (`git diff` rỗng), rebuild lại: 455 OK, 91 ELF priv. run8.sh vẫn **8/8 SUCCESS**. Sm_mcsr_cntr-00 vẫn FAIL như cũ.

Phân loại lại: **(b) lỗi test**. `tests/priv/Sm/Sm_mcsr_cntr-00.S:2572` chỉ guard bằng `#ifdef RVMODEL_MTIME_ADDRESS`, sau đó `csrr x6, time`. Coverpoint này còn cần CSR `time` (Zicntr), nhưng UDB config không khai báo Zicntr. Spec cho phép thiếu CSR time (trap rồi emulate), nên trap của CVA6 là hợp lệ.
Nguồn gốc: `generators/testgen/src/testgen/priv/extensions/Sm.py:1610` (`cp_mtime_write`) và `testplans/priv/Sm.yaml:68`. Nên thêm điều kiện Zicntr/time-CSR vào guard. Đây là việc của riscv-arch-test, không phải của CVA6.

Đề xuất (chưa làm, Wan quyết):
- (i) sửa comment yaml dòng 77-80 cho đúng với Variane;
- (ii) chấp nhận Sm_mcsr_cntr-00 là known-fail, hoặc báo lên riscv-arch-test.

## Bước 5: issue upstream

Tìm ẩn danh qua GitHub search API trên `openhwfoundation/cva6`, `openhwgroup/cva6`, `openhwfoundation/core-v-verif`. Kết quả thô ở `~/study5/gh_search.txt` và `gh_details.txt`. Một truy vấn ("cbo permission") bị rate limit; các truy vấn còn lại đã phủ đủ.

**FS dirty**
- **#3173** [open] "`fcvt` instructions fail to update `mstatus.FS` to Dirty after implicit `fcsr` modification" (hjw-arch, 03/01/2026): **trùng hoàn toàn**. Ngày 15/06/2026, MikeOpenHWGroup xác nhận bug nằm ở core chứ không ở cvfpu. Chưa có PR sửa.
- #2934 / PR #2936 [closed]: lỗi FS dirty cũ, đã sửa, khác nguyên nhân.
- #3362 [open]: lệnh FPU sai đường (wrong-path) bị huỷ nhưng vẫn làm dirty FS. Hướng ngược lại, không trùng.
- #3637/#3181 [open]: SD với VS. Không liên quan.

**LR**
- **#2455** [open, PARAM:AMO] "CVA6 core throw `Store Address Misaligned` while address for `Load-Reserved` is misaligned": **trùng phần misaligned**. Đã được nhắc là bug MorFuzz B17.
- **#3394** [open, Status:New] "CVA6 reports Store/AMO page fault for LR.W instead of Load page fault": **trùng phần page fault**, chưa có comment.
- #3606 [open] "LR is treated as a store during PMP checks": cùng nguyên nhân gốc (LR có fu=STORE), phần PMP.
- #935 [closed] "Incorrect exception type for LR instructions": issue cũ, đóng nhưng bug vẫn còn.

**CBO**
- **#3431** [open, Status:In Progress] "Zicbom CBO.INVAL/CLEAN/FLUSH are permission-checked as plain stores…": **trùng hoàn toàn**.
- **PR #3592** [open, mergeable=clean, chưa review] "Fix CBO permission checks for MMU and PMP" (8 file: decoder, issue_read_operands, ex_stage, lsu, cva6_mmu, cva6_ptw, pmp_data_if, cva6.sv). Có thể áp thử PR này để xác nhận 2 test Zicbo chuyển sang PASS.

**PR #3672 / issue #3585**
- PR #3672 [open]: 0 comment, 0 review; cập nhật lần cuối 25/10.
- Issue #3585 [closed]: comment duy nhất từ 26/10 là của Wan (26/10 13:13Z, báo kết quả chạy lại F/D). **Chưa có maintainer trả lời.**

## Thay đổi trên máy
- Không push, không đụng submodule. `rvmodel_macros.h` đã sửa thử rồi **khôi phục nguyên trạng** (backup ở `~/study5/rvmodel_macros.h.bak_before_mtime`).
- Tạo các thư mục debug `~/study5/dbg_SF`, `dbg_SmF`, `dbg_cntr`; tải spec về `~/study5/spec/`; log build ở `~/study5/build_mtime.log` và `build_restore.log`.

## Bước tiếp theo đề xuất
1. Không mở issue mới. Có thể comment vào #3173, #3394, #2455, #3431 kèm bằng chứng ACT4: tên test, Sail expected, commit CVA6.
2. Áp thử PR #3592 lên bản copy CVA6 rồi chạy lại 2 test Zicbo (cần build lại Verilator model).
3. Sửa comment yaml dòng 77-80; ghi Sm_mcsr_cntr-00 là known-fail do test thiếu guard Zicntr.
