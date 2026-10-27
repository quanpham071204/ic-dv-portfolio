# Study 5: ACT4 privileged trên CVA6 và kiểm tra PR #3592

Ngày thực hiện: 27/10/2026, chiều (giờ VN).

## Mục tiêu

- Chạy toàn bộ bộ test ACT4 privileged (Sm, S, Sv, Sstvecd) trên CVA6, dùng Sail làm golden.
- Phân loại các test FAIL: lỗi config, lỗi test hay bug RTL.
- Với các bug RTL: đối chiếu spec, tìm issue upstream đã có, và kiểm tra PR sửa lỗi nếu có.

## Môi trường

| Thành phần | Giá trị |
|---|---|
| CVA6 baseline | `master_candidate` @ `fbeefd0` + linker fix `e3a72caab` (PR #3672) |
| Target baseline | `cv64a6_imafdc_sv39_hpdcache_pmp_mmu_axi` |
| Target bản PR #3592 | `cv64a6_imafdc_sv39_hpdcache` (tên cũ, vì nhánh PR tách ra trước khi đổi tên). Các tham số chính giống baseline: XLEN 64, MMU, 8 PMP, Zicbom, Zicond, Zcb, HPDcache, AXI |
| Simulator | Verilator 5.008, `Variane_testharness`, timeout 600 s mỗi ELF |
| ACT4 | `riscv-arch-test`, nhánh `study4-cva6`, config `cv64a6_study4` (commit `8916bca14` và `ef8150df0`) |
| Sail | `cache_block_size_exp = 4` |

## Kết quả 91 test (baseline)

**81 PASS / 10 FAIL / 0 TIMEOUT.** Chi tiết ở `baseline/all_results.txt` và `fail_summary.txt`.

## Phân loại 10 FAIL

| Loại | Test | Hành vi | Issue upstream |
|---|---|---|---|
| Bug RTL | S_F-00, Sm_F-00 (2) | FS không lên Dirty khi `fcvt.w.s` bật cờ NX (f5 = 1.5f). `fd_changes_rd_state()` loại FCVT_F2I | [#3173](https://github.com/openhwfoundation/cva6/issues/3173) |
| Bug RTL | 5 test Zalrsc | `lr.w` báo cause Store/AMO (6 / 0xf) thay vì Load (4 / 0xd); spec bắt buộc dùng cause Load | [#2455](https://github.com/openhwfoundation/cva6/issues/2455), [#3394](https://github.com/openhwfoundation/cva6/issues/3394) (liên quan #3606) |
| Bug RTL | 2 test Zicbo | `cbo.clean` bị kiểm tra quyền W như store thường, gây store page fault trên trang R=1, W=0 | [#3431](https://github.com/openhwfoundation/cva6/issues/3431), PR [#3592](https://github.com/openhwfoundation/cva6/pull/3592) |
| Lỗi test ACT4 | Sm_mcsr_cntr-00 (1) | `cp_mtime_write` chỉ guard bằng `RVMODEL_MTIME_ADDRESS`, sau đó đọc CSR `time` mà không kiểm tra Zicntr. CVA6 không có CSR time nên trap (hợp lệ theo spec). `RVMODEL_MTIME_ADDRESS` phải giữ, vì `MTI_INTR_IMPL = true` | chưa báo |

Không có bug RTL mới; cả 3 hành vi RTL đều đã có issue. Trích dẫn spec và file:line ở `verify_report.md`.

## Test PR #3592 (Fix CBO permission checks for MMU and PMP)

- **Build:** PR head `09a4e61c1` không build được nguyên trạng. Phải sửa 3 chỗ tên port/wire: `issue_stage.sv`, `ex_stage.sv`, `cva6.sv` (xem `pr3592/pr3592_local_fix.diff`).
- **Kết quả:** `Sv_Zicbo_sv39_zicbom_exceptions_Smode-00` PASS (baseline FAIL); `Umode-00` vẫn FAIL với cùng triệu chứng (cbo.clean ở test4, sepc 0x1800006d8, scause 0xf).
- **Bằng chứng nguyên nhân:** thêm `$display` vào nhánh `PROPAGATE_ERROR` của `cva6_ptw.sv` (`pr3592/ptw_display.diff`). Log U-mode cho ra:
  ```
  [PTW] store=1 cbo=0 r=1 w=0 d=1 u=1
  ```
  Tại điểm PTW quyết định, cờ CBO đã về 0 trong khi store = 1, nên PTW áp điều kiện `pte.w && pte.d` của store thường. Cờ `lsu_is_cbo_mgmt_i` đi thẳng từ issue stage (`load_store_unit.sv:300`), không được giữ suốt quá trình walk, trong khi `st_translation_req` được store unit giữ ổn định. Ở S-mode, cùng kiểu truy cập có lúc PTW thấy cbo=1, có lúc cbo=0 (`pr3592/ptw_smode.txt`).
- **Regression 91 test:** 82 PASS / 9 FAIL / 0 TIMEOUT. Khác baseline duy nhất ở Smode-00 (FAIL → PASS); không có regression. 9 FAIL còn lại có sẵn từ baseline (`pr3592/diff_vs_baseline.txt`).

## Comment đã đăng

- Review chính: https://github.com/openhwfoundation/cva6/pull/3592#issuecomment-6439754666
- Trả lời tác giả (trước khi chạy lại CI): https://github.com/openhwfoundation/cva6/pull/3592#issuecomment-6445198331
- Toàn văn ở `pr3592/pr3592_comments.md`.

## Bài học

- **Kiểm tra config trước khi kết luận bug.** Một FAIL tưởng là do config (`RVMODEL_MTIME_ADDRESS`) hoá ra là lỗi test; bỏ define thì build lỗi vì `check_defines.h`. Comment trong yaml (chép từ config Ara) cũng đã cũ và sai.
- **Check ECA ≠ CI.** Dấu ❌/✅ trên PR #3592 chỉ là check ECA (thoả thuận đóng góp Eclipse); PR chưa chạy CI build nào.
- **Dùng đúng Verilator.** Phải `source ~/cva6_env.sh` để dùng v5.008; nếu không, PATH sẽ lấy bản 5.053 của oss-cad-suite. Bản PR còn cần symlink `tools/spike`.
- **Debug trên một bản copy riêng** (`~/work/cva6-pr3592-dbg`), để không đè binary đang chạy regression.
- **WSL:** `bash -lc` không nạp `.bashrc`; gọi qua script file để tránh Git Bash hoặc wsl tự expand `$PATH`.

## Việc tiếp theo

1. Chờ tác giả PR #3592 sửa 3 lỗi build và lỗi giữ cờ CBO; khi có commit mới thì build lại, chạy 2 test Zicbo và bộ 91 test.
2. Issue #3173 (FS dirty): Quân tự viết fix trên một bản copy CVA6 riêng; kiểm chứng bằng S_F-00, Sm_F-00 và 200 test F/D của Study 4.

## Cấu trúc thư mục

| Đường dẫn | Nội dung |
|---|---|
| `verify_report.md` | Xác minh từng nhóm FAIL: trace, trích dẫn spec, file:line, issue trùng |
| `fail_summary.txt` | Phân loại ban đầu cùng khối RVCP DEBUG của 10 test |
| `baseline/` | `all_results.txt`, `all_list.txt`, `run_all.sh`, `progress_all.sh`, `run8.sh`, `results8.txt` |
| `pr3592/` | Kết quả regression, diff so với baseline, diff 3 sửa build, diff commit sửa của PR, diff `$display`, tóm tắt [PTW], log debug 2 test Zicbo, comment đã đăng |
| `logs.tar.gz` | Log từng test của baseline (`all/`) và của bản PR (`pr3592/all/`) |

Không lưu: trace `.dasm` (vài chục MB mỗi test) và các binary Verilator.
