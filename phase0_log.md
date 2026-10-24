# Phase 0 log: dựng môi trường DV và smoke test ACT4 (23/10/2026)

Viết lại từ transcript phiên làm việc ngày 23/10/2026 trên laptop Windows (WSL2 Ubuntu 24.04.3, 8 nhân, 15 GiB RAM). Không đụng gì phía Windows; mọi thứ cài trong Ubuntu.

## 1. Sửa mạng WSL
- **Triệu chứng:** `apt-get update/install` bị treo. Báo lỗi `Temporary failure resolving 'archive.ubuntu.com'`. Không resolve được `github.com` hay `api.github.com`. Phía Windows mạng vẫn bình thường (github.com trả HTTP 200).
- **Nguyên nhân:** DNS mặc định của WSL (`nameserver 10.255.255.254`) liên tục timeout. Ngoài ra apt cố kết nối qua IPv6 trong khi WSL không có đường IPv6. Có thể Tailscale hoặc VMware adapter đang gây nhiễu. Ping tới IP trực tiếp (1.1.1.1) thì vẫn thông.
- **Sửa tạm:** ghi `/etc/resolv.conf` dùng `1.1.1.1` và `8.8.8.8` (bản gốc lưu ở `/etc/resolv.conf.wsl-orig`). Thêm `/etc/apt/apt.conf.d/99force-ipv4` với nội dung `Acquire::ForceIPv4 "true";`.
- **Sửa vĩnh viễn** (Quân đồng ý): backup sang `/etc/wsl.conf.bak-dv`, rồi thêm `[network] generateResolvConf = false` vào `/etc/wsl.conf` (vẫn giữ `[boot] systemd=true` và `[user] default=quanpham071204`). Xoá symlink `/etc/resolv.conf -> /mnt/wsl/resolv.conf` và tạo file thường chứa 1.1.1.1 / 8.8.8.8.
- **Kiểm tra:** sau `wsl --terminate Ubuntu`, file resolv.conf vẫn giữ nguyên. github.com, archive.ubuntu.com và pypi.org đều resolve được, github trả 200.

## 2. Cài công cụ
| Tool | Version | Path | Ghi chú |
|---|---|---|---|
| gcc / cmake / make / autoconf / dtc / gtkwave / pip | 13.3.0 / 3.28.3 / 4.3 / 2.71 / 1.7.0 / 3.3.116 / 24.0 | /usr/bin (apt) | cài bằng root của WSL (`wsl -u root`) nên không cần mật khẩu sudo |
| OSS CAD Suite | 2026-10-23 | ~/tools/oss-cad-suite/bin | |
| Verilator | 5.053 devel (rev v5.052-555) | ↑ | ACT4 yêu cầu ≥ 5.050: đạt |
| Yosys | 0.70+201 | ↑ | |
| Icarus Verilog | 14.0 devel | ↑ | |
| SBY / Z3 / Boolector / Bitwuzla | có / 4.15.5 / 3.2.4 / 0.9.1 | ↑ | |
| riscv64-unknown-elf-gcc | 16.1.0 (release 2026.10.21, `riscv64-elf-ubuntu-24.04-gcc`) | ~/tools/riscv/bin | **không có multilib** (`-print-multi-lib` chỉ ra `.;`) |
| Spike | 1.1.1-dev (commit 2c300cd9, 21/10) | ~/tools/spike/bin | build từ source ở ~/tools/src/riscv-isa-sim |
| Sail (sail_riscv_sim) | 0.16 | ~/tools/sail/bin | bản dựng sẵn |
| cocotb / cocotb-coverage / pyuvm / riscof | 2.1.0 / 2.0 / 5.0.0 / 1.25.3 | ~/dv-venv | pip cảnh báo GitPython 3.1.17 đã bị yank, nhưng vẫn cài được |
| mise (uv, Ruby 3.4.11, Bundler 4.0.23) | — | ~/.local/bin | `mise install` trong repo mất khoảng 30s; tạo .venv (CPython 3.14.8) và cài 74 gem |
| riscv-arch-test | nhánh mặc định `act4`, commit ac9f199c9 (23/10) | ~/work/riscv-arch-test | |

- Lỗi khi build Spike lần đầu: thiếu `softfloat/specialize_upstream.h`. Đây là symlink trỏ vào submodule `berkeley-softfloat-3`. Chạy `git submodule update --init` rồi build lại thì được.
- Đã thêm block `# DV tools … # end DV tools` vào cuối `~/.bashrc`. PATH được nối sau đường dẫn hệ thống. Alias `dv` dùng để bật `~/dv-venv`.
- Dung lượng home khoảng 12G. Thư mục build của Spike (~3–4G) có thể xoá.

## 3. Smoke test ACT4
Chạy trong `~/work/riscv-arch-test`. Thời gian đo cho cả quá trình: sinh test, chạy Sail lấy kết quả mong đợi, compile ELF và chạy DUT.

| Lệnh | Kết quả | Thời gian |
|---|---|---|
| `make spike-RVI20U64` | 337/337 PASS | 351s |
| `make sail-RVI20U64` | 339/339 PASS | 253s |
| `make spike-RVI20U32` | 292/292 PASS | 209s |
| `make spike-rv64-max EXTENSIONS=F,D` | 200/200 PASS | 205s |
| `make sail-rv64-max EXTENSIONS=F,D` | 200/200 PASS | 233s |

- Tổng cộng 1368 test, tất cả đều PASS với GCC 16.1.
- `make spike-RVI20U64` sinh ra 76 covergroup và 238 test suite. Spike được chạy với `--isa=rv64imafdc_zicclsm_zicsr_zifencei_zicntr_zca_zcd_zaamo_zalrsc`.
- Kết quả tổng hợp nằm ở `work/<config>/summary.log`.

### Vì sao Sail có 339 test còn Spike 337
So danh sách ELF giữa hai config: Sail có thêm `Zihpm-csrrc-00.elf` và `Zihpm-csrrs-00.elf`. Hai config đều ghi isa là RVI20U64, nhưng config Sail bật thêm Zihpm còn config Spike thì không. Đây là khác biệt do config, **không phải bug**.

## 4. Thử coverage
| Lệnh | Kết quả |
|---|---|
| `make coverage COVERAGE_SIMULATOR=verilator EXTENSIONS=I CONFIG_FILES=config/sail/sail-rv64-max/test_config.yaml` | Dừng sau 1s: `Invalid value for '--coverage-simulator': 'verilator' is not one of 'questa', 'vcs'.` (`make: *** [Makefile:181: elfs] Error 2`) |
| Như trên nhưng để mặc định (questa) | rc=2 sau 19s. Tracelist sinh xong (`work/sail-rv64-max/coverage/rv64i/I/I.tracelist`), rồi báo `[Errno 2] No such file or directory: 'vsim'` |

- Trong code: enum `CoverageSimulator` (`framework/src/act/act.py:77`, `coverreport.py:131-139`) chỉ có QUESTA và VCS. Hiện không có backend coverage mã nguồn mở.

## 5. Thiếu sót trong tài liệu / ý tưởng đóng góp
1. Không có backend coverage mã nguồn mở. Hai hướng: thêm `CoverageSimulator.VERILATOR` để chạy covergroup SV qua Verilator, hoặc tính coverage bằng Python (cocotb-coverage) từ tracelist. Cần kiểm tra trước xem `coverpoints/` có dùng cú pháp mà Verilator chưa hỗ trợ không.
2. README không nói rõ coverage cần Questa/VCS, chỉ nhắc `COVERAGE_SIMULATOR` trong Makefile. Người dùng sẽ gặp lỗi `vsim` mà không biết vì sao.
3. README ghi toolchain chính thức là GCC 15, nhưng GCC 16.1 chạy được cả 1368 test.
4. Toolchain dựng sẵn không có multilib vẫn build được test rv32, vì ACT không link libc. README thì hướng dẫn tự build toolchain với `--with-multilib-generator`, mất vài giờ.
5. Sail và Spike lệch nhau 337/339 do Zihpm (xem mục 3).

## 6. Issue #2644 (Critical Review Report for ACT, tác giả davidharrishmc)
- Trạng thái lúc kiểm tra: open, label `status: needs-triage`, chưa có ai được assign, có 2 comment.
- **PR #2618** "D, Zfh, Zfa: make the NaN-boxing tests able to fail": **đã merge ngày 12/10/2026**. Lỗi NaN-boxing pass trivially đã được sửa.
- **PR #2619** "FP conversions: add rounding-mode, saturation and boundary edges": **đang mở**.
- **PR #2620** "ZicsrF: tininess, frm-reserved and FMA special cases under every static rounding mode": **đang mở**.
- PR #2626 (norm: sửa mapping từ rule sang coverpoint) đã đóng ngày 30/09.
- Tìm "ZfbfminD" trên GitHub chỉ thấy #2644 và #2687 (Test Plan Review), chưa có PR nào. Repo có `testplans/Zfbfmin.csv` và `tests/rv64i/Zfbfmin`, nhưng chưa có suite ZfbfminD.

### Các mục ứng viên (Quân chọn làm cả 3, theo thứ tự)
1. **F S6** (khởi động): `ZicsrF.yaml` tham chiếu tới coverpoint không tồn tại. Chỉ cần sửa YAML.
2. **Zfbfmin #5** (phần chính): tạo suite ZfbfminD theo mẫu ZfhminD, để kiểm tra NaN-boxing của BF16 khi FLEN=64. Hiện mới chỉ test với FLEN=32.
3. **D S4** (nâng cao): `fcvt.d.*` mới chỉ được test với rm=000. Cần thêm các rounding mode khác bằng `.insn`. Phải tránh trùng với #2619.
- Để sau: mục Vf16/Vf32 được đánh dấu BLOCKING (NaN-boxing sai ở lệnh vector).

### File cần đọc trong repo (tìm theo "NaN box")
`coverpoints/norm/D.yaml`, `generators/testgen/src/testgen/coverpoints/cp_fp_NaNBox.py`, `cp_fp_badNB.py`, `coverpoints/unpriv/D_coverage.svh` (và các file Zfh/Zfa/Zfhmin/Zfbfmin tương ứng), test mẫu `tests/rv64i/Zfhmin/ZfhminD-fmv.h.x-00.S`.

### Spec
- Chương F: https://docs.riscv.org/reference/isa/v20260120/unpriv/f-st-ext.html
- Chương D, mục NaN-boxing: https://docs.riscv.org/reference/isa/v20260120/unpriv/d-st-ext.html#nanboxing (rule `norm:fp_nan-boxing`, `norm:FP_nontransfer_instrs_improper_nan-boxed_input`)
