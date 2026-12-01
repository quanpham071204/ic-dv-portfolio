# Báo cáo T052 Pha 1B + Merge + `dry-T052` — agy2 (v2)

- **Vai trò / Worktree / Nhánh**:
  - Pha 1B (`agy2`): `/home/quanpham071204/soc-teleport-agy2/t052` — nhánh `agy2/20261125-1944` (`6f32d4a`), chỉ sửa `SoC/openlane/soc/measure_t052.py` và `SoC/reports/m6-l2/soc-T052/{gates.json,plan.json,prediction.md}`.
  - Pha gộp + `dry-T052`: `/home/quanpham071204/soc-teleport-agy2/t052-merged` — nhánh `t052-merged/20261127` (tạo từ `agy2/20261125-1944` `6f32d4a`, merge `--no-ff` `origin/agy/20261125-1944` `d251202` tại `ea0bc7a`, đóng băng hash + `B0` seal trước tag tại `0f8271f`).
- **Image OpenLane ghim**: `ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e` (KHÔNG chạy `BASE`, `C600`, `QS`, `QU`, `QC`, `G40`, `full1`, `full2`, `Magic`).

---

## 1. Kiểm chứng độc lập từng lỗi `agy4` trước khi sửa & kết quả khắc phục

### P1B-1 — Hợp đồng cổng `SoC/reports/m6-l2/soc-T052/gates.json`
- **Tái hiện độc lập (100%)**: So sánh `soc-T051/gates.json` với `soc-T052/gates.json` bản v1 cho thấy bản v1 đã xóa ngoài danh mục `HOP2-agy2` (`C600` và `G40` mất `tt_setup_ns`, `tt_hold_ns`, `ff_hold_ns`, `ss_resetn_hold_ns`, `tt_rise_latency_ns`, `ss_leaf_latency_max_ns`, `latency_delta_max_ns`; `G40` mất thêm `model_new_v`, `group_error_bounds_missing`; `QC` mất `ss_leaf_latency_max_ns`, `latency_delta_max_ns` và thay bằng `nom_ss_leaf_latency_max_ns` khiến góc `max_ss_100C_1v60` không còn bị gác). Đối chiếu baseline `T042-d`: stage `40` `nom_tt` có `setup_ws = 13.0289`, `hold_ws = 0.229989`; stage `53` `min_hold` = `0.223064` (`nom_tt`), `0.707657` (`nom_ss`), `0.685482` (`max_ss`), `0.041751` (`nom_ff`), `0.030384` (`max_ff`).
- **Đã sửa**: Khôi phục toàn bộ cổng T051 (`removed = set()` trên cả 8 pha `{B0, dry, BASE, C600, QS, QU, QC, G40}`), chỉ nới đúng 4 ngưỡng đã chốt tại HOP2 (`macro_cap_pf 0.01->0.018` tại `QS`; `segment_cap_max_pf 0.12->0.16` tại `QS/QU/QC`; `ss_leaf_latency_max_ns 7.0->7.5` và `skew_delta_max_ns 0.05->0.25` tại `C600/QC/G40`) và thêm các cổng theo dõi bổ sung (`nom_ss_leaf_latency_max_ns <= 7.5`, `calibrated_sample_phases == 3`, `samples_new_v == 0`).

| Pha | Cổng | T051 | T052 v1 | T052 v2 (Hiện tại) | Quyết định & Lý do |
| --- | --- | --- | --- | --- | --- |
| `B0, dry, BASE` | Toàn bộ cổng T051 | Nguyên bản | Nguyên bản | Nguyên bản (`diff = 0`) | **GIỮ** toàn bộ (`0` bỏ, `0` nới). |
| `QS` | `macro_cap_pf` | `<= 0.01` | `<= 0.018` | `<= 0.018` | **NỚI** (`HOP2-agy2`: `buf_2` input+wire ~`0.012-0.015 pF` vẫn `<= 80%*0.02756`). |
| `QS, QU, QC` | `segment_cap_max_pf` | `<= 0.12` | `<= 0.16` | `<= 0.16` | **NỚI** (`HOP2-agy2`: `0.8 * min(0.20, liberty_limit_pf)`). |
| `C600, QC, G40` | `ss_leaf_latency_max_ns` | `<= 7.0` | **Bị xóa / thay** | `<= 7.5` | **KHÔI PHỤC & NỚI** (`HOP2-agy2`: gác đủ `9` góc RCX tại `QC`, gồm `max_ss_100C_1v60`). |
| `C600, QC, G40` | `skew_delta_max_ns` | `<= 0.05` | `<= 0.25` | `<= 0.25` | **NỚI** (`HOP2-agy2`: bù biên tăng do nhánh CTS600 + `clkbuf_8`). |
| `C600, G40` | `tt_setup_ns` | `>= 12.0` | **Bị xóa** | `>= 12.0` | **KHÔI PHỤC — GIỮ** (T042-d s40 `13.0289`; tránh đánh đổi timing `tt`). |
| `C600, G40` | `tt_hold_ns` | `>= 0.15` | **Bị xóa** | `>= 0.15` | **KHÔI PHỤC — GIỮ** (T042-d s53 `0.223064`). |
| `C600, G40` | `ff_hold_ns` | `>= 0.035` | **Bị xóa** | `>= 0.035` | **KHÔI PHỤC — GIỮ** (T042-d s53 `nom_ff = 0.041751`). |
| `C600, G40` | `ss_resetn_hold_ns` | `>= 0.30` | **Bị xóa** | `>= 0.30` | **KHÔI PHỤC — GIỮ** (gác đường hold resetn góc `ss`). |
| `C600, G40` | `tt_rise_latency_ns` | `<= 3.197331` | **Bị xóa** | `<= 3.197331` | **KHÔI PHỤC — GIỮ** (giới hạn trễ nhánh `tt`). |
| `C600, QC, G40` | `latency_delta_max_ns` | `<= 0.50` | **Bị xóa** | `<= 0.50` | **KHÔI PHỤC — GIỮ** (tránh lệch trễ clock quá mức so với BASE). |
| `G40` | `model_new_v`, `group_error_bounds_missing` | `== 0` | **Bị xóa** | `== 0` | **KHÔI PHỤC — GIỮ** (chặn collateral vi phạm và nhóm thiếu biên calibration). |
| `C600/QC/G40` | `nom_ss_leaf_latency_max_ns`, `calibrated_sample_phases`, `samples_new_v` | — | Thêm mới | Giữ nguyên | **BỔ SUNG — GIỮ** (`nom_ss <= 7.5`, `3` mẫu, `samples_new_v == 0`, chỉ tăng độ chặt). |

### P1B-2 — `model()` và `_check_envelope_for_root` (`SoC/openlane/soc/measure_t052.py`)
- **Kiểm chứng độc lập từng phần**:
  - *Không tái hiện nguyên văn ở điểm `no inserted buffer`*: Trên bản v1 (`56fe016`), `_check_envelope_for_root` dòng `1446` đã có `if not root_bufs: return False, f'{grp}: no inserted buffer'` — gọi trực tiếp với `g_cpu_sram.u_cpu_ram.rdata[10]` và `root_bufs=[]` trả về `(False, 'data_long: no inserted buffer')`. Tuy nhiên v1 thiếu bài kiểm hồi quy `root_bufs=[]` trong `--self-test` và **không** kiểm tải bypass còn sót trên `branch` hoặc `functional_loads`.
  - *Tái hiện 100% lỗi hình học detour, thiếu biên `GRT->RCX` và gán sai `0` khi thiếu dữ liệu*: Trên `T042-d`, `250/250` root `data_long` có Manhattan `max_span <= 613.39 um`, nhưng `21` net `g_cpu_sram.u_cpu_ram.rdata[*]` và `clknet_5_17_0_clk` vòng qua macro `g_cpu_sram.u_cpu_ram.g_bank[5].u_macro` `[899760, 677280, 1582860, 1093820]` (`rdata[10]` span `459.52 um` vs `wire_um = 1296.09 um`, `guide_um = 1304.10 um`; `clknet_5_17_0_clk` HPWL `478.88 um` vs `guide_um = 1069.50 um`; trên `39/after_grt.guide` `250/250 data_long` đều `guide_um > 680`, min `814.2 um`). `B0/endpoints.json` trước đó chỉ xuất `12/16` hộp macro. Giữa `nom_ss` GRT và `max_ss` RCX trên `T042-d`, số vi phạm tăng từ `247S/229C` lên `351S/284C` (pin vi phạm tăng tới `+0.1034 ns` slew / `+0.017639 pF` cap, tỷ lệ `1.0789x`), nhưng v1 dùng biên `0` và không yêu cầu đoạn GRT của `G40`/`grt-sta` mẫu.
- **Đã sửa**:
  - Xuất đủ `16` hộp `macro_outlines_dbu` từ `B0/endpoints.json` (`_macro_boxes_from_context`); tính chiều dài đoạn bảo thủ bằng `max(hpwl_um, _detour_span_um(..., macro_boxes), wire_um, grt_guide_wire_um)` (`_segment_wire_estimate_um`).
  - Bắt buộc `len(root_bufs) >= 1`, không còn tải không-diode nào sót trên `branch`, và toàn bộ `functional_loads` của `macro_output`/`data_long` nằm sau `buf_out_nets`.
  - Bắt buộc mỗi mẫu `{QS, QU, QC}` có cặp `grt-sta/nom_ss_100C_1v60/segments.json` + `segments.json` (`_compute_sample_grt_rcx_margin`) và `G40` có `sta/nom_ss_100C_1v60/segments.json`; thiếu bằng chứng => gán `upper_slew = None, upper_cap = None` (`UNKNOWN`), tăng `group_error_bounds_missing`, ép `H7 = CANNOT-VERIFY` và `full1_eligible = False`.
  - Thêm fixture `P1B-2a1`, `P1B-2a2`, `P1B-2b1`, `P1B-2b2`, `P1B-2c`, `P1B-2d1`, `P1B-2d2` trong `measure_t052.py --self-test`.

### P1B-3 — `model-input.json`, thượng nguồn `data_short`, `mapping_algorithm.sha256` & lỗi tích hợp `checks()`
- **Tái hiện độc lập (100%)**: Bản v1 chỉ cần `measure_path` tồn tại trên đĩa khi `data_short_calibration.verified == true` là đặt `optional_data_short_calibrated = True` (không đọc nội dung/hash/schema/19 root); `plan.json['mapping_algorithm']['sha256']` là `null`.
- **Đã sửa**:
  - `_validate_data_short_calibration`: chỉ nhận `verified == true` khi `model-input.json` và file `measure_path` nằm trong repo, khớp `input_hashes` + `measure_sha256`, đúng schema `T052-data-short-rcx-calibration-v1`, phủ `9` góc RCX, `PASS/0 unknown/0 new_v`, khớp đúng `19` anchor `data_short` (`slew <= 0.60`, `cap <= 0.16`, `violations_max_ss == 0`); thiếu bất kỳ điều kiện nào => giữ trần `54` slew.
  - Kiểm toán 1-hop thượng nguồn cho `16` driver `whitelist['logic']`: ngoại tuyến trên `d52 max.spef` + `ss_100C_1v60.lib` trong `b0()`/`verify_readonly()` cho `36` net thượng nguồn, `0` vi phạm, `max_post_upsize_cap_ratio = 0.498503`; trên `G40` (`_audit_data_short_upstream_g40`) rà soát chân vào tại `terminal_nets`/`checks.rpt`/`segments.json`, đẩy chân vi phạm vào `collateral_slew`/`collateral_cap` + `model_new_v` và khóa chứng nhận `0` cho `data_short`.
  - **Lỗi tích hợp phát hiện khi test `dryrun_t052.py` sau merge (`measure_t052.py:225`)**: OpenSTA `report_check_types -no_line_splits` in tên chân bắt đầu ở cột `0` (`wire3499/X ...`); khi gặp chân của buffer mới `T052_buf_0/X`, điều kiện cũ `line.startswith(('max fanout', 'H1_P2_', 'T051_', 'T052_'))` đặt nhầm `section = None` làm đứt `checks()` cho cả `segment-1.rpt` và `checks.rpt`. Đã sửa thành `s.startswith(('max fanout', 'H1_P2_')) or s in COMPLETE_MARKERS` kèm fixture hồi quy trong `--self-test`.
  - Băm `insert_t052.py` vào `plan.json['mapping_algorithm']['sha256']` (`3a2efd9e15a4489797a50402494777c025760f9f586910cface9d76230d00515`) và kiểm chứng AST hàm `map_by_functional_sinks` trong `verify_readonly()`.

---

## 2. Gộp nhánh, nối mạch, niêm phong hash trước tag & chạy `dry-T052`

- **Nối mạch `dryrun_t052.py` (`t052-merged/20261127`)**:
  - Chèn `Path(__file__).resolve().parent` vào `sys.path`, gọi `measure_t052.{sta_target_groups, annotation_context, sta_worker_source_hashes, grt_guide_wire_um}`.
  - Mở rộng `segment_observations()` chạy cả ở `nom_ss_100C_1v60` (`GRT`: `QS`/`QU`/`QC` -> `grt-sta/nom_ss_100C_1v60/segments.json`, `G40` -> `sta/nom_ss_100C_1v60/segments.json` gồm `branch`, `input_net`/`output_net` và net vào của `16` driver `whitelist['logic']`, hỗ trợ `net.getWire() is None` bằng `grt_guide_wire_um('fresh.guide')`) lẫn `max_ss_100C_1v60` (`RCX`).
  - Tạo `SoC/openlane/soc/run_t052_tag.sh` (tương đương `run_t051_tag.sh`).
- **Hash niêm phong trong `SoC/reports/m6-l2/soc-T052/hashes.json` (commit `0f8271f` TRƯỚC `dry-T052`)**:

| File | SHA256 |
| --- | --- |
| `SoC/openlane/soc/measure_t052.py` | `95c3e983543024c4eec6cc75376814e23e69105ebe30dfc2dcacc13c24143023` |
| `SoC/openlane/soc/insert_t052.py` | `3a2efd9e15a4489797a50402494777c025760f9f586910cface9d76230d00515` |
| `SoC/openlane/soc/flow_t052.py` | `3548637b978ef2735760237d06bd0c87d2949228a8f340601ce769ee571ab3a2` |
| `SoC/openlane/soc/dryrun_t052.py` | `0d2c80b13b1f920013b0cdd1686993a5c493e4e1d226b7e9b56af349600d5c95` |
| `SoC/openlane/soc/run_t052_tag.sh` | `05229a45ffe86c5a1bc95dfe36c55597b7f76acfdcf8d8981cd1fe18b97d8d53` |
| `SoC/reports/m6-l2/soc-T052/gates.json` | `5e319a96ca9f43f841c3be43965c05457109e20222d827aa4f163ba3ed2f60d9` |
| `SoC/reports/m6-l2/soc-T052/plan.json` | `ca7e62b156c63d517176d39feaa661d398c700de6df402736b02db19b619bbfe` |
| `SoC/reports/m6-l2/soc-T052/prediction.md` | `72fb4613ee9c367757833e5a3495e0bd950153752e42757f8a7c17276c83c42d` |
| `SoC/reports/m6-l2/soc-T052/whitelist.json` | `b22d5ecfeb337db0b798ab5f455d1faeac2f50ed5513097405f9e4ed1b5ff2ea` |
| `SoC/reports/m6-l2/soc-T052/B0/verdict.json` | `abadc3c6dedf3515f3c2f0cd3e43e25cbd342c517bb4d4c8ad5250d1a9c01359` |

## 3. Đã kiểm

- `python3 -m py_compile` (`measure_t052.py`, `insert_t052.py`, `flow_t052.py`, `dryrun_t052.py`) & `bash -n SoC/openlane/soc/run_t052_tag.sh`: **PASS**.
- `python3 SoC/openlane/soc/dryrun_t052.py --self-test`: **PASS** (`16/16` test, gồm P1A-1/2/3, Bug #6, `sta_target_groups`, `sta_worker_source_hashes`, `GRT segment_observations` cho `QS` và `G40`).
- `python3 SoC/openlane/soc/measure_t052.py --self-test`: **PASS** (`38/38` test, gồm P1B-1a/b/c, P1B-2a/b/c/d, P1B-3a/b/c, `checks()` với `T052_buf_0/X`).
- `python3 SoC/openlane/soc/measure_t052.py --verify-readonly`: **PASS** (`frozen_inputs_verified: 303`, `mapping_algorithm_sha256_verified: true`, `macro_outlines_dbu: 16`, `upstream_whitelist_checked: 16`, `upstream_nets: 36`, `upstream_violations: 0`, `upstream_max_post_upsize_cap_ratio: 0.498503`, `d2_real_port1_exempt: 160`, `d3_real_unexplained: 0`).
- `python3 SoC/openlane/soc/measure_t052.py --phase B0`: **PASS** (`status: "PASS"`, `unknown: 0`, `H8: "PASS"`, `roots: 324`, `slew: 351`, `cap: 284`).
- `dry-T052` (chạy 1 lần duy nhất trong container `t052-merged-dry-T052` giữ `flock ~/.openlane.lock`, `exit: 0`, `elapsed_seconds: 67.825`, `peak_rss_mb: 1576.96`, `oom_killed: false`, `kernel_oom: false`) + `python3 SoC/openlane/soc/measure_t052.py --phase dry`: **PASS** (`unknown: 0`, `H1: PASS`, `H5: PASS`, `H8: PASS`, `hook_occurrences: 1`, `post_drt_antenna_occurrences: 1`, toàn bộ 14 bộ đếm lỗi `= 0`, `source0` và `source1` đều `1059 = 160 constant-driver + 899 unconnected-dummy-output`).
- Đối chiếu sau `dry-T052`: toàn bộ `16/16` hash trong `hashes.json` bất biến.

## 4. Chưa kiểm

- `BASE`, `C600`, `QS`, `QU`, `QC`, `G40`, `full1`, `full2`, `Magic`: `null — CHƯA KIỂM` (chưa mở tag ngoài `B0` và `dry-T052` theo đúng giới hạn).
- Thực thi trực tiếp OpenROAD trên `QS`/`QU`/`QC`/`G40` cho `segment_observations` GRT (`GRT` hiện đã có unit fixture mô phỏng với `fresh.guide` và `net.getWire() is None`).

DONE-agy2-v2
