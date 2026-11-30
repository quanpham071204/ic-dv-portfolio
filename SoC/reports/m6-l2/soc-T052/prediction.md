# T052 — Dự đoán và hợp đồng cổng đóng băng trước chạy (`agy2`, bản v2)

Vai làm Pha 1B: `agy2`. Các file đóng băng trước khi mọi tag T052 chạy: `SoC/openlane/soc/measure_t052.py`, `SoC/reports/m6-l2/soc-T052/{gates.json,plan.json,prediction.md,whitelist.json}`.
**TUYÊN BỐ QUAN TRỌNG:** Mọi khoảng số ứng viên trong bảng dưới đây chỉ là **ƯỚC LƯỢNG CHỦ QUAN** (giả thuyết kỹ thuật chưa kiểm trước khi chạy EDA), **KHÔNG phải số đo thực tế**. Mọi số đo ứng viên hiện tại đều là **`null — CHƯA KIỂM`**, không bao giờ điền `0` thay cho số chưa đo.

Nền tham chiếu giữ nguyên (`soc-25mhz-T042-d`, bất biến): **351 slew / 284 cap** tại góc `max_ss_100C_1v60` ngoài đúng **208 tên ngoại lệ slew** (`addr0`/`wmask0`); gồm **324 root / 620 chân phân biệt** (`250 data_long` = `296/229`, `19 data_short` = `54/0`, `51 macro_output` = `0/51`, `4 clock` = `1/4`). Tiêu chí 10(e) của `SoC/SPEC.md` hiện **chưa đạt**. Quỹ chung **2 full + 1 Magic** còn nguyên vẹn.

## 1. Bảng so sánh toàn bộ cổng `soc-T051` vs `soc-T052-v1` vs `soc-T052-v2` (Vá P1B-1)

Mặc định là **GIỮ** toàn bộ cổng `soc-T051/gates.json`; chỉ **NỚI** đúng 4 hạng mục đã chốt ở `AI/T051-HOP2-agy2.md`. Không có bất kỳ cổng T051 nào bị bỏ (`0` cổng bị xóa).

| Phase | Cổng (`metric`) | `soc-T051` | `soc-T052-v1` | `soc-T052-v2` | Quyết định & Lý do |
|---|---|---|---|---|---|
| `B0`, `dry`, `BASE` | Tất cả 49 cổng (`24+16+9`) | Như `T051` | Giữ nguyên | **GIỮ** | Giữ nguyên hợp đồng B0/dry/BASE (kèm `annotation_errors == 0` ép cho `BASE`). |
| `C600`, `G40` | `unknown`, `coverage_missing`, `marker_hash_errors`, `placement_errors`, `pg_errors`, `topology_errors`, `equivalence_errors`, `waypoint_audit_errors`, `grt_overflow`, `guide_annotation_errors`, `inherited_metrics_used`, `parent_errors`, `flow_id_errors`, `clock_edges=2`, `corners=3`, `setup_min_ns>=4.0`, `hold_min_ns>=0.02` | Như `T051` | Giữ nguyên | **GIỮ** | Bảo toàn toàn bộ cổng kiểm tra toàn vẹn, placement, PG, topology, equivalence, setup/hold tối thiểu 3 góc. |
| `C600`, `G40` | `tt_setup_ns` | `>= 12.0` | **Bị xóa** | **GIỮ (`>= 12.0`)** | Khôi phục cổng bị xóa nhầm (P1B-1); nền d40 là `+13.0289 ns`, `12.0 ns` bảo vệ biên setup TT trước khi RCX. |
| `C600`, `G40` | `tt_hold_ns` | `>= 0.15` | **Bị xóa** | **GIỮ (`>= 0.15`)** | Khôi phục cổng bị xóa nhầm (P1B-1); nền d40 là `+0.229989 ns`, chặn tụt hold TT quá sâu sau CTS600/chèn buffer. |
| `C600`, `G40` | `ff_hold_ns` | `>= 0.035` | **Bị xóa** | **GIỮ (`>= 0.035`)** | Khôi phục cổng bị xóa nhầm (P1B-1); bảo vệ riêng góc `nom_ff` GRT tương ứng với biên `max_ff` RCX nền `+0.030384 ns`. |
| `C600`, `G40` | `ss_resetn_hold_ns` | `>= 0.30` | **Bị xóa** | **GIỮ (`>= 0.30`)** | Khôi phục cổng bị xóa nhầm (P1B-1); giữ biên hold riêng cho nhánh `resetn` tại góc `nom_ss`. |
| `C600`, `G40` | `tt_rise_latency_ns` | `<= 3.197331` | **Bị xóa** | **GIỮ (`<= 3.197331`)** | Khôi phục cổng bị xóa nhầm (P1B-1); giới hạn trần latency cạnh lên `nom_tt` theo `T051`. |
| `C600`, `G40`, `QC` | `latency_delta_max_ns` | `<= 0.50` | **Bị xóa** | **GIỮ (`<= 0.50`)** | Khôi phục cổng bị xóa nhầm (P1B-1) ở cả 3 phase `C600`/`QC`/`G40`, chặn latency tăng vượt `+0.50 ns` so nền BASE cùng corner/cạnh. |
| `C600`, `G40` | `ss_leaf_latency_max_ns` | `<= 7.0` | Đổi sang `nom_ss_... <= 7.5` | **NỚI (`<= 7.5`)** + giữ `nom_ss_leaf_latency_max_ns <= 7.5` | Nới `7.0 -> 7.5 ns` theo `HOP2-agy2` (trên nền `d53 nom_ss` đã `6.197 ns`, `CTS=600` làm trễ tăng thêm nên `7.0` quá chật); khôi phục tên khóa chuẩn `ss_leaf_latency_max_ns`. |
| `QC` | `ss_leaf_latency_max_ns` (9 góc RCX) | `<= 7.0` | Thay bằng `nom_ss_... <= 7.5` | **NỚI (`<= 7.5`)** + giữ `nom_ss_leaf_latency_max_ns <= 7.5` | **Vá lỗi bỏ trống `max_ss_100C_1v60` ở `QC` (P1B-1)**: `ss_leaf_latency_max_ns` chấm trên cả `min_ss`, `nom_ss` và `max_ss` RCX (`<= 7.5 ns` theo `HOP2-agy2`, nền `d53 max_ss` là `6.461 ns`). |
| `C600`, `G40`, `QC` | `skew_delta_max_ns` | `<= 0.05` | `<= 0.25` | **NỚI (`<= 0.25`)** | Nới `0.05 -> 0.25 ns` theo `HOP2-agy2`: đổi `CTS 1000 -> 600` trên nền `d40` đã làm rise skew dịch `+0.0754 ns`, `+0.05` false-FAIL trước khi chèn. |
| `QS`, `QU`, `QC` | Toàn bộ cổng toàn vẹn, `corners=9`, `setup/hold`, `new_v=0`, `antenna/drt_drc/disconnected/open=0`, `root_count=1`, `segment_coverage_missing=0`, `inserted_buffer_count=1`, `ratio<=0.8`, `slew<=0.6`, `stub_um<=25.0`, `macro_limit_pf=0.02756`, `segment_length_max_um<=680.0` | Như `T051` | Giữ nguyên | **GIỮ** | Giữ nguyên toàn bộ ràng buộc mẫu; chỉ nới 2 ngưỡng cap theo `HOP2-agy2` ngay dưới đây. |
| `QS` | `macro_cap_pf` | `<= 0.010` | `<= 0.018` | **NỚI (`<= 0.018`)** | Nới `0.010 -> 0.018 pF` theo `HOP2-agy2`: `buf_2` ngoài halo `20 um` (`22.75–23.43 um`) + via/coupling có thể chạm `0.011–0.015 pF` trong khi `limit = 0.02756 pF` (`0.8x = 0.02205 pF`). |
| `QS`, `QU`, `QC` | `segment_cap_max_pf` | `<= 0.12` | `<= 0.16` | **NỚI (`<= 0.16`)** | Nới `0.12 -> 0.16 pF` theo `HOP2-agy2` (`0.8 x 0.20 pF` SDC = `0.16 pF`; trên `d53 max_ss`, `clkbuf_8` tải `0.14–0.19 pF` đạt `slew <= 0.452 ns << 0.60 ns`). |
| `G40` | `model_new_v`, `group_error_bounds_missing` | `== 0` | **Bị xóa** | **GIỮ (`== 0`)** | Khôi phục cổng bị xóa nhầm (P1B-1): mọi nhóm thiếu biên `GRT -> RCX` bị ghi vào `group_error_bounds_missing > 0` và chặn `full1`. |
| `G40` | `model_roots=324`, `model_unknown=0`, `grt_new_v=0`, `reproduced_slew=351`, `reproduced_cap=284`, `model_coverage_missing=0`, `full2_plan_missing=0`, `model_timing_clock_errors=0`, `reduction>=150/150`, `residual_upper<=60/60` | Như `T051` | Giữ nguyên | **GIỮ** | Giữ nguyên chuẩn D5; bổ sung thêm `calibrated_sample_phases == 3` và `samples_new_v == 0` để khóa chặt 3 mẫu đối chứng. |

## 2. Bảng ước lượng chủ quan vs ngưỡng cổng bất biến (`gates.json`)

| Phép đo | Ước lượng chủ quan trước chạy *(KHÔNG phải số đo)* | Ngưỡng cổng bất biến (`gates.json`) | Số đo thực | Trạng thái |
|---|---|---|---|---|
| `QS` stub & macro cap | ~15–25 µm; ~0,008–0,016 pF | `stub_um <= 25.0`; `macro_cap_pf <= 0.018`; `macro_limit_pf = 0.02756` | `null` | **CHƯA KIỂM** |
| `QS` sau `buf_2` | C ~0,035–0,070 pF; slew ~0,20–0,55 ns | `segment_cap_max_pf <= 0.16`; `ratio <= 0.8`; `slew_ss <= 0.60` | `null` | **CHƯA KIỂM** |
| `QU` mỗi đoạn (`clkbuf_8`) | ~450–670 µm; C ~0,095–0,145 pF; slew ~0,30–0,55 ns | `segment_length_max_um <= 680.0`; `cap <= min(0.16, 0.8*limit)`; `slew_ss <= 0.60` | `null` | **CHƯA KIỂM** |
| `QC` mỗi đoạn (`net6044`) | C ~0,095–0,145 pF; slew ~0,35–0,55 ns | `cap <= min(0.16, 0.8*limit)`; `slew_ss <= 0.60`; đủ `bank5`/`resetn`; `ss_leaf_latency_max_ns <= 7.5` (9 góc RCX) | `null` | **CHƯA KIỂM** |
| `C600` / `G40` timing & clock | `setup` ~4,5–13,5 ns; `hold` ~0,03–0,25 ns; `nom_ss` leaf latency ~6,0–7,2 ns; tăng `\|skew\|` ~0,00–+0,18 ns | `setup_min_ns >= 4.0`, `hold_min_ns >= 0.020`, `tt_setup >= 12.0`, `tt_hold >= 0.15`, `ff_hold >= 0.035`, `ss_resetn_hold >= 0.30`, `tt_rise_lat <= 3.197331`, `ss_leaf_lat <= 7.5`, `delta_lat <= 0.50`, `delta_skew <= +0.25` | `null` | **CHƯA KIỂM** |
| `QS`/`QU`/`QC` hậu-DRT/RCX | `antenna = 0`, `drt_drc = 0`, `open = 0`, `new_v = 0` (9 góc) | Tất cả `= 0` trên đủ 9 góc RCX (`clock_edges = 2`) | `null` | **CHƯA KIỂM** |
| `G40` + mô hình D5 (324 root) | Nếu 3 mẫu sạch + biên GRT->RCX đạt (trừ <=12 hốc hẹp): phần dư ước lượng ~54 S / ~0–12 C | `calibrated_sample_phases = 3`; `model_unknown = 0`; `group_error_bounds_missing = 0`; `reduction >= 150/150`; `residual_upper <= 60/60` | `null` | **CHƯA KIỂM** |

## 3. Vá D1–D3, `codexA` và vá D5 trung thực (`P1B-1`, `P1B-2`, `P1B-3`)

1. **D1–D3 & `codexA`**: giữ nguyên `-through [get_pins {*u_macro/*}]`, miễn đúng 160 chân port-1 nối `conb_*`, miễn đúng 512 chân `dout1[0..31]` bậc 1 không port, ép `annotation_errors == 0` cho `BASE`, và ghim `leaves.tsv` + `annotation-context.json` trong `worker.json['source_hashes']`.
2. **Vá `P1B-2` trong `measure_t052.py` (`model()` & `_check_envelope_for_root()`)**:
   - **Đủ 16 khung macro & chiều dài đường vòng / GRT**: lưu đủ 16 `macro_outlines_dbu` vào `B0/endpoints.json`; tính khoảng cách né macro `_detour_span_um` kết hợp chiều dài guide GRT (`grt_guide_wire_um` trên `fresh.guide` / `segments.json` GRT tại `nom_ss`) so ngưỡng `<= 25 um` (stub) / `<= 680 um` (đoạn thường) để phát hiện 21 net `rdata[*]` và `clknet_5_17_0_clk` đi vòng macro SRAM (`683 x 416 um`).
   - **Biên hiệu chuẩn `nom_ss GRT -> max_ss RCX` bắt buộc**: mỗi mẫu `{QS, QU, QC}` phải vừa `PASS` ở RCX vừa có `grt-sta/nom_ss_100C_1v60/segments.json` để rút ra biên dịch chuyển `(slew_margin_ns, cap_margin_pf, cap_ratio, stub_cap_margin_pf)`; đồng thời `G40` phải có `segments.json` GRT tại `nom_ss`. Thiếu biên hoặc thiếu đo GRT trên G40 bắt buộc trả `upper = None` (`UNKNOWN`), tăng `group_error_bounds_missing` và chặn `full1` (không bao giờ gán `0`).
   - **Chèn buffer thật & phủ tải sống**: bắt buộc `len(root_bufs) >= 1` (`macro_output` đúng `1` tầng `buf_2` không tải phụ trên `branch`), mọi đoạn có tọa độ đầu/cuối xác định, phủ 100% tải gốc của root, `1 <= fanout <= 12`, và `(GRT + margin)` thỏa ngưỡng. Trượt giữ trần bảo thủ `CONSERVATIVE_RESIDUAL`.
3. **Vá `P1B-3` (`model-input.json`, thượng nguồn `data_short` & khóa `mapping_algorithm.sha256`)**:
   - `data_short_calibration.verified` chỉ có hiệu lực khi `model-input.json` có hash ghim, đúng schema `T052-model-input-v1`, đọc được file `measure_path`, khớp cả `measure_sha256` lẫn `input-hashes.json`, đúng schema `T052-data-short-rcx-calibration-v1`, `parasitics == 'RCX'`, đủ 9 góc, `status == 'PASS'`, `unknown == 0`, `new_v == 0`, và khớp đủ 19 root `data_short`; sai/thiếu bất kỳ điều kiện nào giữ trần bảo thủ `>= 54` slew.
   - Bổ sung kiểm chứng nón đầu vào 1-hop của 16 driver logic `data_short` ở cả mức offline (`b0`/`verify_readonly` kiểm DEF + `d52 max.spef` + Liberty SS) và trên `G40` (`_audit_data_short_upstream_g40`).
   - `verify_readonly()` và `b0()` khóa chặt `plan.json['mapping_algorithm']['sha256']` khi file `insert_t052.py` hiện diện (bị điền đầy đủ ngay sau khi gộp nhánh `agy`).
