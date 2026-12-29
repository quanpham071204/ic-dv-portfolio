# Study 6: sửa issue #3173 (FS không lên Dirty sau fcvt) trên CVA6

Ngày: 27–28/10/2026. Code sửa do Quân viết; Claude dựng môi trường test, chạy regression và soát kỹ thuật.

## Bug

- Issue: [openhwfoundation/cva6#3173](https://github.com/openhwfoundation/cva6/issues/3173). Issue mở từ 01/2026; maintainer đã xác nhận bug nằm ở core, không ở cvfpu. Chưa có PR sửa.
- **Hiện tượng** (ACT4 `S_F-00`, `Sm_F-00`, test 155):
  - fflags = 0 và FS = Initial, sau đó chạy `fcvt.w.s x14, f5` với f5 = 1.5f (rm = RNE), cho kết quả 2.
  - Kết quả không chính xác nên cờ NX bật, fflags đổi từ 0 sang 1.
  - Sau lệnh, CVA6 vẫn để FS = 01 và SD = 0. Sail chờ FS = 11 (Dirty) và SD = 1.
- **Spec** (priv, mstatus.FS): khi trạng thái FP, kể cả fcsr/fflags, bị thay đổi thì FS phải lên Dirty. Trường hợp ghi mà không đổi nội dung là implementation-defined.
- **Nguyên nhân:**
  - `ariane_pkg.sv:609-618`: `fd_changes_rd_state()` loại `FCVT_F2I`, nên `commit_stage.sv:125-131` không bật `dirty_fp_state`.
  - `csr_regfile.sv:2155`: chỉ OR cờ vào fflags, không set FS.
  - Hệ quả: các lệnh `fcvt.{w,wu,l,lu}.{s,d}` bật NV hoặc NX mà FS vẫn giữ nguyên.

## Môi trường

| Thành phần | Giá trị |
|---|---|
| CVA6 | `~/work/cva6-fs3173`, nhánh `fix-3173-fs-dirty` tạo từ `fbeefd0e8` (không kèm linker fix của PR #3672) |
| Target | `cv64a6_imafdc_sv39_hpdcache_pmp_mmu_axi`, Verilator 5.008 |
| Test | ACT4 (`riscv-arch-test`, nhánh `study4-cva6`, config `cv64a6_study4`), Sail làm golden |
| Script | `run_suite.sh <SIM> <OUTDIR> <danh sách ELF>`, `regress.sh` |

## Bản sửa đã test (bản bảo thủ)

`fix3173.diff`: thêm `csr_write_fflags_i` vào điều kiện set `mstatus.fs = Dirty` (`csr_regfile.sv:2132`).

- `commit_stage.sv:221-227` đặt `csr_write_fflags_o = 1` cho mọi lệnh FU FPU khi commit. Vì vậy với bản sửa này, mọi lệnh FPU commit đều đánh FS = Dirty, kể cả khi không bật cờ nào.
- Spec cho phép điều này, vì trường hợp ghi mà không đổi nội dung là implementation-defined. Bản sửa đơn giản và sửa được bug, nhưng bảo thủ hơn hành vi cũ.
- Phương án khác chưa thử: chỉ set Dirty khi có bit cờ mới so với `fcsr_q`. Nếu làm, chú ý thứ tự trong `always_comb`: khối set FS nằm trước dòng cập nhật `fcsr_d.fflags`.

## Kết quả

| Bộ test | Trước sửa | Sau sửa |
|---|---|---|
| `list_fs` (S_F-00, Sm_F-00) | 0/2 (FAIL ở test 155 `fs1_fcvt.w.s`) | **2/2 PASS** (qua toàn bộ các bin) |
| `list_fd` (200 test F/D) | 200/200 (Study 4) | **200/200 PASS** |
| `list_priv` (91 test) | 81 PASS / 10 FAIL | **83 PASS / 8 FAIL / 0 TIMEOUT** |

- Khác biệt duy nhất so với baseline: `S_F-00` và `Sm_F-00` chuyển từ FAIL sang PASS (`results/priv_diff_vs_baseline.txt`). Không có regression.
- 8 FAIL còn lại đều có từ trước:
  - `Sm_mcsr_cntr-00`: lỗi phía test;
  - 5 test Zalrsc: #2455 / #3394;
  - 2 test Zicbo: #3431, bản này chưa có PR #3592.
- Ghi chú: RVCP dừng ở lỗi đầu tiên. Với bản bảo thủ, Sail không báo lỗi ở bin nào phía sau test 155, kể cả với các lệnh FP không đổi cờ.

## Việc tiếp theo

1. Quân chọn giữa bản bảo thủ và bản "bit cờ mới". Nếu thử bản "bit cờ mới" thì chạy lại `list_fs`, `list_fd` và `list_priv` để so.
2. Quân tự viết mô tả PR lên `openhwfoundation/cva6`, gồm: nguyên nhân, lựa chọn thiết kế, kết quả test, và `Fixes #3173`. Claude soát kỹ thuật trước khi mở PR.

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `fix3173.diff` | Bản sửa (do Quân viết) |
| `run_suite.sh`, `regress.sh` | Script chạy test và regression |
| `results/` | Danh sách ELF; kết quả `fs_before`, `fs_after`, `fd_after`, `priv_after`; diff so với baseline; khối RVCP lúc trước sửa; commit gốc CVA6 |
| `logs.tar.gz` | Log từng test của 4 lần chạy |
