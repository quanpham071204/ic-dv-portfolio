# T052 — Báo cáo vá khởi động `C600`, rà nhánh `flow_t052.py` & chuỗi `r2` (`agy`)

- **Worktree / Nhánh**: `/home/quanpham071204/soc-teleport-agy-t052-fix` — `t052-fix/20261127` tách từ `origin/t052-agy3/20261127` (`e095280eca86d4b4088937a8edeaee0aeac2c319`).
- **Image ghim**: `ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`.

## 1. Tái hiện lỗi bằng lệnh thật & lỗi khởi động #2

1. **Bug 2 (`runc` `EROFS`, `BUG2_RC=125`)**: Không có thư mục rỗng `SoC/openlane/soc/runs/soc-25mhz-T042-d` khi mount `:ro` `/work` + `/work/.../soc-25mhz-T042-d` -> `runc create failed: ... make mountpoint "/work/openlane/soc/runs/soc-25mhz-T042-d": mkdirat .../work/openlane/soc/runs: read-only file system`.
2. **Bug 1 (`flow_t052.py:362`, `BUG1_RC=1`)**: Tạo tạm mountpoint rỗng và chạy bản `e095280` với `--phase C600` trong image ghim -> thoát `1` với `FileNotFoundError: [Errno 2] No such file or directory: '/out/runtime'` và `click.exceptions.BadParameter: Directory '/out/runtime' does not exist.` (khớp `SoC/reports/m6-l2/soc-T052/C600/container.log:1-44`).
3. **Lỗi khởi động #2 phát hiện khi chạy `--run-startup-probe`**: Sau khi đã tạo `/out/runtime`, `Flow.__init__` / `Flow.start()` đọc `resolved.json['DESIGN_DIR'] == '/work/openlane/soc'` (ưu tiên hơn `--design-dir`) nên ghi ra `/work/openlane/soc/runs/runtime` (`openlane/flows/flow.py:629`), chết với `OSError: [Errno 30] Read-only file system: '/work/openlane/soc/runs/runtime'`. Kiểm tra toàn bộ khóa đường dẫn trong `resolved.json` cho thấy `VERILOG_FILES` và `MACROS.*.vh` đã tuyệt đối `/work/...`, chỉ còn `DESIGN_DIR` trỏ `:ro`.

## 2. Khắc phục & kiểm chứng khởi động `C600` (`--startup-probe`)

- **`flow_t052.py`**: Tạo `runtime_dir = out_root / 'runtime'` (`parents=True, exist_ok=True`) và ghi đè `config['DESIGN_DIR'] = str(runtime_dir)` trước `cli.main(...)`. Thêm chế độ `--startup-probe` vào `SoCT052.run()` để chạy qua `cli.main` -> `Config.load` -> `Flow.start()` -> kiểm `design_dir`, khởi tạo toàn bộ `self.Steps`, tính `first_step_dir`, ghi `startup-probe.json`, rồi dừng sạch trước `OpenROAD.CTS` (`super().run(...)` không chạy).
- **`run_t052_tag.sh`**: Bổ sung `ensure_ro_mountpoints` + `trap cleanup_ro_mountpoints EXIT INT TERM HUP` (tự tạo mountpoint rỗng trước container, `rmdir` đúng thư mục đã tạo sau khi dừng), giữ khóa `flock /home/quanpham071204/.openlane.lock`, thêm `--run-startup-probe` và `--self-test`.
- **Chạy thật `--run-startup-probe` trong image ghim vào scratch (`exit=0`)**: `status=PASS`, `cli_parsed=true`, `flow_started=true`, `design_dir=/out/scratch/c600-startup/runtime`, `run_dir=/out/scratch/c600-startup`, `first_step_dir=/out/scratch/c600-startup/1-openroad-cts`, `cts_clk_max_wire_length=600`, `stopped_before_step=OpenROAD.CTS`, đủ `13` step `C600`, `step_dirs=[]`, `T042-d` `3/3` hash bất biến, mountpoint tự xóa sạch.

## 3. Rà soát toàn bộ nhánh `flow_t052.py` chưa chạy ở `BASE` / `dry`

| Nhánh / Hàm | Phát hiện khi rà | Xử lý & Phạm vi kiểm chứng |
|---|---|---|
| `main()` -> `cli.main(standalone_mode=False)` | Nuốt mã thoát `1/2` (FlowError/BadParameter trả về int thay vì exit) | Vá `if rc not in (None, 0): sys.exit(int(rc))`. **Kiểm offline** (mock CLI) + **probe**. |
| `main()` `resolved.json['DESIGN_DIR']` | Gây `EROFS` ở `Flow.start()` trên `/work/openlane/soc/runs/runtime` | Vá `config['DESIGN_DIR'] = str(runtime_dir)`. **Kiểm thật** qua startup probe. |
| `initial_state('G40')` & `container_state()` | Hardcode `C600` / `soc-T052-C600` + chưa có CLI tạo `runner-seal.json` | Tham số hóa `--series r2`, sửa shadow biến `seal_name`, thêm `--seal-phase` ở `measure_t052.py`. **Kiểm offline** (`dryrun` & `measure` self-test). |
| `native_metrics()` (`drt_drc`) | Khi `antenna__violating__nets == 0`, `repair_antennas_post_drt.tcl:43` chạy `0` vòng reroute, có thể thiếu `route__drc_errors` mới | Cho phép `drt_drc` đọc `openroad-detailedrouting` chỉ khi `checkantennas-1 == 0`. **Kiểm offline** (`QS-r2` fixture). |
| `registered_flow()` (`InsertChannelWaypoints`, `STAMidPNR3Corner`, `FinalSTA`, `audited`), `finalize_observations` | Đã kiểm khởi tạo class `Step` trong probe & logic gom trong mock fixture | Thực thi Tcl OpenROAD/OpenLANE từ `OpenROAD.CTS` tới `OpenROAD.STAPostPNR` **chỉ lộ khi chạy thật** `C600-r2..G40-r2`. |

## 4. Đăng ký hash, hậu tố `r2` & quyết định về `BASE`

- Giữ nguyên `100%` bằng chứng cũ `r1` (`B0`, `dry`, `BASE`, `C600`, `gates.json` SHA `5e319a96...`, `insert_t052.py` SHA `3a2efd9e...`, và các báo cáo cũ). Chuỗi mới dùng hậu tố **`r2`** (`--series r2`, tag `soc-T052-<phase>-r2`, báo cáo `<phase>-r2`, `model-324-r2.json`).
- **Hash SHA-256 mới (`hashes.json` `16/16` & `input-hashes.json` `322/322` khớp đĩa)**: `measure_t052.py` `a23e76b55987e7491125b41a787fc2ec13e1eb15f3ea690759b05f8f957fc97f`, `flow_t052.py` `3a4571be805b38a4e3250694d484fa561c3c9c5fcdd89ab881e2bafd61e25101`, `dryrun_t052.py` `70bbd3c2fff84dec0e1852db548c72fc4df2d59cdb648e37d9e1d75fbbc5cc0e`, `run_t052_tag.sh` `1033758be116f6c6c4836694e442ede5f6fd4f64f0a8db0836e619ff191dd981`, `plan.json` `60d669318bbb6a660678fad47ca9a3f4ba3317d7dcf55a2ada8d99ea7d3a9352`, `input-hashes.json` `ae6fd921597ef228c1ded5f90f3219530cdd70c2cf06ba62f7a6e3b46192a933`.
- **Kiểm chứng & quyết định `BASE`**: `soc-T052/BASE` (`r1`) **hợp lệ về số học** (`verdict.json=PASS`, `unknown=0`, `31/31` hash `T042-d` trong `BASE/started.json` khớp nền đĩa). Tuy nhiên `runs/soc-T052-BASE/*/checks.rpt` bị gitignore (vắng ở worktree sạch) và `BASE/started.json` niêm phong `flow_t052.py` cũ (`3548637b...`). **Quyết định**: giữ nguyên `BASE` cũ và **chạy lại `soc-T052-BASE-r2`** (~`270,5 s`, `0 full`, `0 Magic`) khi mở chuỗi `r2`.

## 5. Đã kiểm, Chưa kiểm & Ngân sách

- **Đã kiểm**: Tái hiện Bug 1/2 + phát hiện & vá Crash #2; `bash -n`, `py_compile`; `run_t052_tag.sh --self-test` (`PASS`), `dryrun_t052.py --self-test` (`20/20`), `measure_t052.py --self-test` (`41/41`), `measure_t052.py --verify-readonly` (`303/303`, `mapping_algorithm_sha256_verified=true`); `hashes.json` `16/16`, `input-hashes.json` `322/322`; `C600` `--run-startup-probe` trong image ghim (`PASS`, `0` step chạy, `T042-d` bất biến); `git diff e095280` trên toàn bộ chứng từ `r1` và `gates.json` = `0`.
- **Chưa kiểm**: `BASE-r2`, `C600-r2`, `QS-r2`, `QU-r2`, `QC-r2`, `G40-r2`, `full1`, `full2`, `Magic` (`null — CHƯA KIỂM`); chạy thật OpenROAD/OpenLANE qua các bước `CTS..STAPostPNR`.
- **Ngân sách đã tiêu**: **`0` tag sàng lọc mới, `0` full, `0` Magic** (`1` phép `dry` startup probe + tái hiện trước sửa dưới scratch; không đụng `T042-d` và quỹ `2 full + 1 Magic`).

DONE-agy-v3
