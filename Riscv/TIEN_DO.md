# Self-Project: Design Verification (RISC-V ACT4)

Cập nhật: 24/10/2026

## Mục tiêu
Làm một dự án DV đủ nặng để đưa vào hồ sơ thạc sĩ IC/bán dẫn ở Đài Loan. Dự án phải đóng góp được vào một vấn đề đang mở của cộng đồng mã nguồn mở. Không đặt mốc thời gian cứng.

## Dự án đã chọn
**Closing floating-point verification gaps in the RISC-V Architectural Test Suite (ACT4)**
- Repo: https://github.com/riscv/riscv-arch-test (nhánh mặc định: `act4`)
- Các issue nguồn: [#2644](https://github.com/riscv/riscv-arch-test/issues/2644), [#2687](https://github.com/riscv/riscv-arch-test/issues/2687)
- Ba lớp:
  1. Đóng góp test FP vào ACT4 (các PR upstream).
  2. Chạy bộ test trên một core thật có FPU (CVW/Wally) bằng Verilator, so với Sail để tìm bug.
  3. Thêm backend coverage chạy bằng Verilator cho ACT4. Hiện `make coverage` chỉ chạy được với Questa hoặc VCS.

## Tài liệu trong thư mục này
- `10_du_an_DV.md` / `.html`: báo cáo 10 đề xuất dự án DV. Bản online: https://claude.ai/artifact/FSeizbrciBK8Yv3zVSnm1c
- `research_notes/`: ghi chú nghiên cứu gốc (RISC-V verification, công cụ mã nguồn mở, AI/fuzzing/formal)

## Môi trường (WSL2 Ubuntu 24.04), cài ngày 23/10/2026
| Tool | Version | Path |
|---|---|---|
| Verilator | 5.053 | ~/tools/oss-cad-suite/bin |
| Yosys / iverilog / SBY | 0.70 / 14.0 / có | ~/tools/oss-cad-suite/bin |
| riscv64-unknown-elf-gcc | 16.1.0 (không multilib) | ~/tools/riscv/bin |
| Spike | 1.1.1-dev | ~/tools/spike/bin |
| Sail (sail_riscv_sim) | 0.16 | ~/tools/sail/bin |
| cocotb / pyuvm / riscof | 2.1.0 / 5.0.0 / 1.25.3 | ~/dv-venv (lệnh `dv`) |
| ACT4 repo | act4 | ~/work/riscv-arch-test |

Ghi chú về cài đặt:
- DNS của WSL đã sửa vĩnh viễn: thêm `generateResolvConf=false` vào /etc/wsl.conf (bản backup: /etc/wsl.conf.bak-dv).
- ACT4 dùng make + mise (uv, Ruby). riscof đã bị bỏ (deprecated).

## Phase 0: chạy thử (xong 23/10/2026)
| Lệnh | Kết quả | Thời gian |
|---|---|---|
| make spike-RVI20U64 | 337/337 PASS | 351s |
| make sail-RVI20U64 | 339/339 PASS | 253s |
| make spike-RVI20U32 | 292/292 PASS | 209s |
| make spike-rv64-max EXTENSIONS=F,D | 200/200 PASS | 205s |
| make sail-rv64-max EXTENSIONS=F,D | 200/200 PASS | 233s |

Những điều phát hiện được (có thể thành đóng góp):
1. `make coverage` chỉ nhận `questa` hoặc `vcs`. Không có backend mã nguồn mở, và README không ghi rõ điều này.
2. README ghi dùng GCC 15, nhưng GCC 16.1 chạy được cả 1368 test.
3. Toolchain dựng sẵn không có multilib vẫn build được test rv32, vì ACT không link libc.
4. Sail có 339 test còn Spike 337. Chênh lệch là do config Sail bật Zihpm, không phải bug.

## Đính chính (23/10/2026)
Lỗi "NaN-boxing checks pass trivially" trong #2644 **đã được sửa** bởi PR #2618 (merge 12/10). Hai PR #2619 và #2620 (chuyển đổi FP, rounding mode) vẫn đang mở, nên tránh làm trùng.

## Mục tiêu đóng góp (24/10: Quân chọn làm cả 3, theo thứ tự)
1. **F S6** (khởi động): `ZicsrF.yaml` tham chiếu tới coverpoint không tồn tại. Chỉ cần sửa YAML.
2. ⭐ **ZfbfminD suite (Zfbfmin #5)** (phần chính): viết testplan và suite cho BF16 với FLEN=64, dựa theo ZfhminD. Hiện chưa có suite này và chưa ai nhận.
3. **D S4** (nâng cao): `fcvt.d.*` mới chỉ test với rm=000. Cần thêm các rounding mode khác bằng `.insn`.
Mỗi mục là một PR riêng, tham chiếu tới #2644. Comment nhận cả 3 mục trên issue trước khi bắt đầu.

## Đổi hướng (24/10/2026 tối)
Quân đã comment nhận mục trên #2644 (09:01 UTC). David Harris từ chối (11:10 UTC): nhóm sẽ xử lý các mục này hàng loạt bằng AI, và không có người review từng PR lẻ. **Vì vậy không mở PR ZfbfminD / D S4 lên upstream ACT4.**

Kế hoạch mới:
- **(a)** Repo cá nhân `quanpham071204/act4-fp-mutation-study`: đưa ZfbfminD, D S4 và report tiếng Anh vào đây. Còn thiếu: kill matrix D S4 (M1..M4, trước và sau khi sửa).
- **(b)** Upstream mới là **CVA6**: thêm config ACT4 cho `cv64a6_imafdc_sv39`, chạy F/D trên Verilator.

Các mục bên dưới (mục tiêu đóng góp, việc cần làm tiếp) là kế hoạch cũ, chỉ giữ để tham khảo.

## Trạng thái 24/10/2026 chiều (sau khi máy local hết quota)
- **F S6:** đã được PR #2616 sửa. Thay bằng lỗi thật còn lại: `Vx.yaml` dòng 2808 `Vx16_vrgatherei16_vv_cg/cr_vl_lmul_sew16` (nên là `cr_vl_lmul_e16_sew16`). Kiểm tra lại trên `act4` @ `6da7a898d`: vẫn còn. Chi tiết: `research_notes/act4_F_S6.md`.
- **ZfbfminD:** patch `zfbfmind/0001-ZfbfminD.patch` (đã gỡ khỏi `main`, còn ở [nhánh lưu trữ](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/Riscv/zfbfmind/0001-ZfbfminD.patch)) xong, áp sạch lên `act4` @ `6da7a898d`. Sail/Spike 12/12 PASS, mutation test bắt 2/2 lỗi. Chi tiết: `zfbfmind/TIEN_DO_bosung.md`.
- **D S4:** nghiên cứu xong, prototype ở `~/work/act4-r-dS4` (11 file sửa, Spike rv32/rv64-max PASS), Spike mutant đã build ở `~/work/spike-mut-dS4`. Chi tiết: `d_s4/TIEN_DO_snippet.md`.
- ⚠️ Upstream vừa merge #2962 "Remove support for Spike as a reference model". Cần kiểm tra Spike còn chạy được ở vai DUT không trước khi làm Bước 4 của `HUONG_DAN_TAI_HIEN.md`.
- Repo `~/work/riscv-arch-test` đang chậm hơn `origin/act4` 17 commit.

## 27/10/2026: Study 5 (ACT4 priv trên CVA6) và kiểm tra PR #3592
- Chạy cả 91 test priv (Sm, S, Sv, Sstvecd) trên CVA6 baseline: 81 PASS / 10 FAIL.
- Cả 3 bug RTL tìm thấy đều đã có issue upstream: FS dirty (#3173), LR cause (#2455/#3394), CBO quyền W (#3431). Sm_mcsr_cntr-00 là lỗi phía test ACT4.
- Kiểm tra PR #3592: phải sửa 3 lỗi build; Zicbo S-mode PASS, U-mode vẫn FAIL. Dùng `$display` xác nhận cờ CBO bị mất trong lúc PTW walk (`store=1 cbo=0 r=1 w=0`). Regression 82/91, không có regression.
- Đã đăng review lên PR #3592 (2 comment). Sửa comment cũ trong config `cv64a6_study4` (commit `ef8150df0`, chỉ comment).
- Chi tiết: `CVA6/study5/README.md`. Việc tiếp theo: chờ tác giả #3592; Quân tự viết fix #3173.

## 27–28/10/2026: Study 6 (sửa #3173 FS dirty)
- Dựng `~/work/cva6-fs3173`, nhánh `fix-3173-fs-dirty` tạo từ `fbeefd0e8`. Tái hiện được bug: S_F-00 và Sm_F-00 FAIL ở test 155.
- Bản sửa bảo thủ của Quân (thêm `csr_write_fflags_i` vào điều kiện set FS = Dirty): list_fs 2/2, F/D 200/200, priv 83/91. Không có regression.
- Chi tiết: `CVA6/study6/README.md`. Việc tiếp theo: chọn bản bảo thủ hay bản "bit cờ mới", rồi Quân tự viết PR lên CVA6.

## Việc cần làm tiếp
1. Đọc spec: chương D, mục NaN-boxing (https://docs.riscv.org/reference/isa/v20260120/unpriv/d-st-ext.html#nanboxing)
2. Đọc issue #2644 và PR #2618
3. Đọc trong repo: `coverpoints/norm/D.yaml`, `generators/testgen/src/testgen/coverpoints/cp_fp_NaNBox.py`, `cp_fp_badNB.py`, `testplans/Zfhmin.csv`, `testplans/Zfbfmin.csv`
4. Comment nhận 3 mục (F S6, Zfbfmin #5, D S4) trên #2644
5. PR khởi động: sửa README (coverage cần Questa/VCS, GCC 16 chạy được, toolchain không multilib dùng được)
6. Làm mục chính, chạy trên Sail/Spike, mở PR
7. Ghi lại toàn bộ quá trình vào repo cá nhân và viết report tiếng Anh
