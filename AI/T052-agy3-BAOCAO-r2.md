# T052 — Báo cáo sàng lọc `agy3` series `r2` (dừng tại `C600-r2`)

- **Vai trò / Worktree / Nhánh:** `agy3`, `/home/quanpham071204/soc-teleport-agy3-r2`, nhánh `t052-agy3-r2/20261127`.
- **Trạng thái cuối:** `BASE-r2` **`PASS`** (`unknown = 0`, đã niêm phong), **dừng ngay tại `C600-r2`** (`exit = 2`, `CANNOT-VERIFY`, `unknown = 23`, **không niêm phong**) theo Quy tắc 7.
- **Ngân sách:** `2` tag `r2` (`soc-T052-BASE-r2`, `soc-T052-C600-r2`), `0 full`, `0 Magic`, `0` tag ngoài sieve, `0` lần chạy lại.

## a) Commit, hash đã xác nhận & kết quả self-test

- **Commit gốc (`git rev-parse HEAD`):** `7f186cdd028c2e5b4440ad9ffb0d2dc26f15c748` (`origin/t052-fix2/20261127`), khớp tuyệt đối trước và suốt quá trình chạy (`git diff` trên mã `SoC/openlane/soc/`, cổng `gates.json`, kế hoạch, và toàn bộ chứng cứ `r1`/`T051` = `0` byte).
- **Self-test & kiểm read-only (`PASS` 4/4):**
  - `run_t052_tag.sh --self-test`: `PASS`.
  - `dryrun_t052.py --self-test`: `PASS` (`21/21`).
  - `measure_t052.py --self-test`: `PASS` (`51/51`).
  - `measure_t052.py --verify-readonly`: `PASS` (`frozen_inputs_verified = 303`, `roots = 324`, `pins = 620`, `exceptions_slew = 208`, `endpoints = 1909`, `16` macro, `upstream_violations = 0`).
- **Đối chiếu SHA-256:** `hashes.json` khớp **`16/16`**, `input-hashes.json` khớp **`322/322`** (gồm `114/114` tệp `soc-25mhz-T042-d`), `plan.json['input_hashes']` khớp **`303/303`**.

## b) Bảng pha `r2` (`flock /home/quanpham071204/.openlane.lock`, `--memory=8g`, `--read-only`, timeout `2400s`)

| Pha | Tag | `exit` / Thời gian / RAM đỉnh | Cổng `H1–H9` & Seal | Kết quả & Residual |
|---|---|---:|---|---|
| `BASE` | `soc-T052-BASE-r2` | `0` / `202.078 s` / `817.42 MiB` | `H1,H3,H8=PASS`; còn lại `CHUA-KIEM`; Seal: có (`292/292`) | **`PASS`** (`unknown=0`, `d36=3`, `d39=3`, `d42=9`, `annotation_errors=0`, `topology_spef_errors=0`, OOM=`false`); residual: `null — CHƯA KIỂM` |
| `C600` | `soc-T052-C600-r2` | **`2`** / `235.881 s` / `3019.36 MiB` | **`H1,H3,H5,H6,H8=CANNOT-VERIFY`**; `H2,H4,H7,H9=CHUA-KIEM`; Seal: **không** | **`CANNOT-VERIFY`** (`unknown=23`, lỗi tại step `08-soc-insertchannelwaypoints`, OOM=`false`); residual: `null — CHƯA KIỂM` |
| `QS` | Chưa mở (`soc-T052-QS-r2`) | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| `QU` | Chưa mở (`soc-T052-QU-r2`) | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| `QC` | Chưa mở (`soc-T052-QC-r2`) | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| `G40` | Chưa mở (`soc-T052-G40-r2`) | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |

## c) Pha dừng (`C600-r2`), log lỗi nguyên văn & phân loại

- **Đường dẫn & trạng thái chứng cứ:**
  - Run dir: `/home/quanpham071204/soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-C600-r2`
  - `SoC/reports/m6-l2/soc-T052/C600-r2/runner-seal.json`: **KHÔNG TỒN TẠI** (chưa niêm phong; giữ nguyên lỗi, `measure.json`/`verdict.json` ghi `CANNOT-VERIFY`, `unknown = 23`, `sink-map.json` có `unknown = 0`).
- **Điểm nổ trong flow:** Sau `01-openroad-cts` (`CTS=600`, 564 clock buffers), `03-openroad-resizertimingpostcts` (`1992` hold buffers), `05-openroad-globalrouting` (`overflow = 0 / 0 / 0`) và `07-openroad-repairdesignpostgrt` (`2825` buffers mới, `1804` resized, `overflow = 0 / 0 / 0`), step `08-soc-insertchannelwaypoints` thoát `exit = 1`, flow thoát `exit = 2`.
- **Log lỗi nguyên văn (`08-soc-insertchannelwaypoints/insertion.log`):**
```text
[WARNING ORD-0039] .openroad ignored with -python
Traceback (most recent call last):
  File "/work/openlane/soc/insert_t052.py", line 881, in <module>
    runtime_main()
  File "/work/openlane/soc/insert_t052.py", line 874, in runtime_main
    mutate(request)
  File "/work/openlane/soc/insert_t052.py", line 800, in mutate
    mapping = map_by_functional_sinks(block, manifest)
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/work/openlane/soc/insert_t052.py", line 128, in map_by_functional_sinks
    require(row['driver']['pin'] in terms, 'Functional source disappeared')
  File "/work/openlane/soc/measure_t052.py", line 179, in require
    raise ValueError(message)
ValueError: Functional source disappeared
```
- **Đuôi `container.log` nguyên văn (`SoC/reports/m6-l2/soc-T052/C600-r2/container.log`):**
```text
[13:37:50] ERROR    The following error was encountered while    __main__.py:187
                    running the flow:
                    Insert Registered Channel Waypoints:
                    subprocess (1, ['openroad', '-exit',
                    '-no_splash', '-python',
                    '/work/openlane/soc/insert_t052.py']) failed
[13:37:50] ERROR    OpenLane will now quit.                      __main__.py:188
```
- **Phân loại & chẩn đoán gốc:** **LỖI MÃ** tại `SoC/openlane/soc/insert_t052.py:127-130` (`map_by_functional_sinks`). Khi `row['group'] == 'clock'`, hàm đi ngược từ `functional_leaves` qua chuỗi buffer trong suốt để tìm net nhánh sống; nhưng với `row['group'] != 'clock'`, dòng `128` lại kiểm cứng `row['driver']['pin'] in terms` theo `manifest-324.json` (vốn chụp tại `d42` của `T042-d` chạy `CTS=1000`). Đối chiếu thực tế `07-openroad-repairdesignpostgrt/soc_top.def` của `C600-r2` cho thấy: `324/324` gốc còn đủ `functional_leaves` (`0` lá thiếu), nhưng đúng **`20`** driver trong manifest (`19` `data_long` `wire*`/`max_length*` và `1` `clock` `max_length6/X`, tất cả đều vắng ở `d29`) mang tên instance buffer chèn sau `d29` ở `T042-d` nên không xuất hiện cùng tên ở `C600-r2` dù **`20/20`** đều truy ngược về đúng cùng cell/port driver phi-buffer gốc (vd. `_40303_/Q`, `_41256_/Q`, `_36351_/Y`, `_40307_/Q`). Lưu ý phụ cho `agy`: `clknet_5_17_0_clk` trong `07-openroad-repairdesignpostgrt/after_grt.guide` đo theo `grt_guide_wire_um` vẫn là `1055.7 µm` (`05`/`07` GRT overflow = `0`).

## d) Số liệu residual cuối & khuyến nghị `full1`

- Toàn bộ số đo `G40-r2` (`model-324-r2.json`, `324` root, `data_short` ceiling `54`, `residual_upper_slew`, `residual_upper_cap`): **`null — CHƯA KIỂM`** (nền ban đầu `351 slew / 284 cap` giữ nguyên).
- **Khuyến nghị `full1`:** **KHÔNG MỞ `full1`** (chờ `agy` sửa `insert_t052.py:127-130` và `agy4` rà lại trước khi mở chuỗi mới).

## e) Dọn dẹp, Đã kiểm & Chưa kiểm

- **Dọn dẹp:** Đã `docker rm` 2 container dừng của chuỗi `r2` (`agy3-soc-T052-BASE-r2`, `agy3-soc-T052-C600-r2`); không đụng `aiotquantest-*` hay bằng chứng `r1`; mountpoint rỗng `runs/soc-25mhz-T042-d` đã xóa sạch; giữ `runs/soc-T052-BASE-r2` (nguồn niêm phong `292/292` SHA-256 trong `BASE-r2/runner-seal.json`) và `runs/soc-T052-C600-r2` (nguồn chứng cứ/log lỗi `C600-r2`); `0` container `r2` còn tồn tại, `0` tiến trình `openroad`/`flow_t052`/`supervise_t052`, `/home/quanpham071204/.openlane.lock` ở trạng thái `LOCK_FREE`.
- **Đã kiểm:** Commit `7f186cd`, self-test (`21/21`, `51/51`, `run_t052_tag.sh`), `verify-readonly` (`303/324`), `hashes`/`input-hashes`/`plan`, `BASE-r2` `PASS` & niêm phong, thực thi & dừng `C600-r2` tại `insert_t052.py:128`.
- **Chưa kiểm:** Hậu-`08` của `C600-r2` (`STA` 3 góc, `audit_worker`, `finalize_observations`), toàn bộ `QS-r2`, `QU-r2`, `QC-r2`, `G40-r2`, `model-324-r2.json`, `full1`, `full2`, `Magic` (`null — CHƯA KIỂM`).

DONE-agy3-r2
