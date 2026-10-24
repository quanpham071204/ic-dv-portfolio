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

## Việc cần làm tiếp
1. Đọc spec: chương D, mục NaN-boxing (https://docs.riscv.org/reference/isa/v20260120/unpriv/d-st-ext.html#nanboxing)
2. Đọc issue #2644 và PR #2618
3. Đọc trong repo: `coverpoints/norm/D.yaml`, `generators/testgen/src/testgen/coverpoints/cp_fp_NaNBox.py`, `cp_fp_badNB.py`, `testplans/Zfhmin.csv`, `testplans/Zfbfmin.csv`
4. Comment nhận 3 mục (F S6, Zfbfmin #5, D S4) trên #2644
5. PR khởi động: sửa README (coverage cần Questa/VCS, GCC 16 chạy được, toolchain không multilib dùng được)
6. Làm mục chính, chạy trên Sail/Spike, mở PR
7. Ghi lại toàn bộ quá trình vào repo cá nhân và viết report tiếng Anh
