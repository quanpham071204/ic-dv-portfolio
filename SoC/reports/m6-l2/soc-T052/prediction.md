# T052 — Dự đoán và hợp đồng cổng đóng băng trước chạy (agy2)

Vai làm Pha 1B: `agy2`. Các file đóng băng trước khi mọi tag T052 chạy: `SoC/openlane/soc/measure_t052.py`, `SoC/reports/m6-l2/soc-T052/{gates.json,plan.json,prediction.md,whitelist.json}`.
**TUYÊN BỐ QUAN TRỌNG:** Mọi khoảng số ứng viên trong bảng dưới đây chỉ là **ƯỚC LƯỢNG CHỦ QUAN** (giả thuyết kỹ thuật chưa kiểm trước khi chạy EDA), **KHÔNG phải số đo thực tế**. Mọi số đo ứng viên hiện tại đều là **`null — CHƯA KIỂM`**, không bao giờ điền `0` thay cho số chưa đo. Không có bất kỳ phép chạy Docker, `full1`, `full2` hay `Magic` nào được thực hiện trong phiên này.

Nền tham chiếu giữ nguyên (`soc-25mhz-T042-d`, bất biến): **351 slew / 284 cap** tại góc `max_ss_100C_1v60` ngoài đúng **208 tên ngoại lệ slew** (`addr0`/`wmask0`); gồm **324 root / 620 chân phân biệt** (`250 data_long` = `296/229`, `19 data_short` = `54/0`, `51 macro_output` = `0/51`, `4 clock` = `1/4`). Tiêu chí 10(e) của `SoC/SPEC.md` hiện **chưa đạt**. Quỹ chung **2 full + 1 Magic** còn nguyên vẹn.

## 1. Bảng ước lượng chủ quan vs ngưỡng cổng bất biến (`gates.json`)

Ngưỡng lấy theo bảng đã chốt tại `AI/T051-HOP2-agy2.md` (áp dụng cho cả hai cạnh `rise`/`fall`, mọi corner yêu cầu, và bao phủ `bank[5]/clk0`, `resetn`, macro):

| Phép đo | Ước lượng chủ quan trước chạy *(KHÔNG phải số đo)* | Ngưỡng cổng bất biến (`gates.json`) | Số đo thực | Trạng thái |
|---|---|---|---|---|
| `QS` stub & macro cap | ~15–25 µm; ~0,008–0,016 pF | `stub_um ≤ 25,0`; `macro_cap_pf ≤ 0,018`; `macro_limit_pf = 0,02756` | `null` | **CHƯA KIỂM** |
| `QS` sau `buf_2` | C ~0,035–0,070 pF; slew ~0,20–0,55 ns | `segment_cap_max_pf ≤ 0,16`; `ratio ≤ 0,8`; `slew_ss ≤ 0,60` | `null` | **CHƯA KIỂM** |
| `QU` mỗi đoạn (`clkbuf_8`) | ~450–670 µm; C ~0,095–0,145 pF; slew ~0,30–0,55 ns | `segment_length_max_um ≤ 680,0`; `cap ≤ min(0,16; 0,8×limit)`; `slew_ss ≤ 0,60` | `null` | **CHƯA KIỂM** |
| `QC` mỗi đoạn (`net6044`) | C ~0,095–0,145 pF; slew ~0,35–0,55 ns | `cap ≤ min(0,16; 0,8×limit)`; `slew_ss ≤ 0,60`; đủ `bank5`/`resetn` | `null` | **CHƯA KIỂM** |
| `C600` / `G40` / `QC` timing & clock | `setup` ~4,5–13,5 ns; `hold` ~0,03–0,25 ns; `nom_ss` leaf latency ~6,0–7,2 ns; tăng `\|skew\|` ~0,00–+0,18 ns | `setup_min_ns ≥ 4,0`; `hold_min_ns ≥ 0,020`; `nom_ss_leaf_latency_max_ns ≤ 7,5`; `skew_delta_max_ns ≤ +0,25` | `null` | **CHƯA KIỂM** |
| `QS`/`QU`/`QC` hậu-DRT/RCX | `antenna = 0`, `drt_drc = 0`, `open = 0`, `new_v = 0` (9 góc) | Tất cả `= 0` trên đủ 9 góc RCX (`clock_edges = 2`) | `null` | **CHƯA KIỂM** |
| `G40` + mô hình D5 (324 root) | Nếu 3 mẫu sạch & GRT sạch (trừ ≤12 hốc hẹp): phần dư ước lượng ~54 S / ~0–12 C | `calibrated_sample_phases = 3`; `model_unknown = 0`; `reduction ≥ 150/150`; `residual_upper ≤ 60/60` | `null` | **CHƯA KIỂM** |

## 2. Vá D1–D3, codexA và thiết kế lại D5 (So sánh Trước / Sau)

1. **D1 (`measure_t052.py`):** Dùng selector `-through [get_pins {*u_macro/*}]` (`sta_target_groups`) và kiểm `commands.tcl` bác selector `{*u_macro*}` thiếu `/`.
2. **D2 (`check_setup_coverage`):** Chỉ miễn đúng **160** chân port-1 không dùng (`PORT1_UNUSED_ENDPOINTS`: `addr1[0..8]`, `csb1` × 16 macro) và đối chiếu DEF xác nhận chúng được nối hằng qua `conb_*`; **không** che bất kỳ chân port-0 nào (`PORT0_MACRO_INPUTS`: 768 chân) hoặc cảnh báo phụ khác.
3. **D3 (`annotation_context` & `annotation_context_from_def`):** Miễn đúng **512** chân `dout1[0..31]` (`DOUT1_UNUSED_DRIVERS`) chỉ khi thuộc `sky130_sram_2kbyte_1rw1r_32x512_8` và nối vào net bậc 1 thuần (`len(ITerms) == 1`, 0 `BTerm`).
4. **Hai điểm rà `codexA`:**
   - Luôn ghi `metrics['annotation_errors']` và ép `finish()` chấm `eq 0` (gắn cổng `H1`) cho `BASE` dù `gates.json['metrics']['BASE']` không liệt kê `guide_annotation_errors`.
   - Đưa `leaves.tsv` và `annotation-context.json` (cùng `*.rpt`, `segments.json`) vào `worker.json['source_hashes']` (`sta_worker_source_hashes`), và bắt buộc xác minh hash tại `report_integrity()`.
5. **Giải D5 trung thực (`B5/H7/H9`) — Trước vs Sau:**
   - **Trước (T051):** `measure_t051.py:772–853` đòi `≥ 2` root hiệu chuẩn độc lập cho mỗi lớp 5-tuple tinh (`group, master, fanout, mapped_nets, layer`) chỉ từ 3 mẫu đơn (`QS`, `QU`, `QC`), nên khóa cứng `model_unknown = 324` (`CANNOT-VERIFY` ở H7/H9).
   - **Sau (T052):** Tách hai tầng trung thực trong `model()`:
     - Ba nhóm có mẫu đại diện (`macro_output` ← `QS`, `data_long` ← `QU`, `clock` ← `QC`, tổng 305 root): chỉ cấp `upper = 0` khi mẫu tương ứng `PASS` (0 `max_ss` RCX tại root mẫu, 0 `new_v`) **và** root đó trong `G40` đạt đủ bao hình học (`stub ≤ 25 µm` hoặc mọi đoạn `≤ 680 µm`, `fanout ≤ 12`), qua audit sau bước 39, và `G40 GRT = 0`. Nếu bất kỳ mẫu nào thiếu/trượt, nhóm tương ứng trả `UNKNOWN` (`model_unknown > 0`, `residual_upper = None`) và **chặn `full1`**. Nếu một root trượt bao hình học hoặc còn lỗi GRT, giữ trần bảo thủ `max(base_RCX, G40_GRT)`.
     - Nhóm không có mẫu đơn trong `{QS, QU, QC}` (`data_short`: 19 root, **54 slew / 0 cap**): **không** tự bịa sạch `= 0`, giữ nguyên nhãn `UNVERIFIED_RCX_CONSERVATIVE_CEILING` với trần bảo thủ `max(base_RCX, G40_GRT)` (`≥ 54` slew) cộng trực tiếp vào `residual_upper_slew` (chỉ còn dư 6 slew dưới ngưỡng `≤ 60` để xét `full1`, và bắt buộc kèm kế hoạch `full2` cho từng root).
   - Ngoài ra vá thêm sai số IEEE-754 trên `QS.macro_limit_pf` (`0.027559999999999998` vs `0.02756`, `abs_tol = 1e-9`) và lỗi đếm lặp `unknown` (`T051-RASOAT.md:98`).
