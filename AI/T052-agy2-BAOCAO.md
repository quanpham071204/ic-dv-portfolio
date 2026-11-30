# Báo cáo T052 — Vai agy2 (Pha 1B)

- Nhánh / Worktree: `agy2/20261125-1944` (`/home/quanpham071204/soc-teleport-agy2/t052`), gốc `b9aa4f08` (`origin/claude/keen-ptolemy-87e1d3`).
- Tệp sở hữu: `SoC/openlane/soc/measure_t052.py`, `SoC/reports/m6-l2/soc-T052/{gates.json,plan.json,prediction.md,whitelist.json}`, `AI/T052-agy2-BAOCAO.md`.
- Nền `soc-25mhz-T042-d` giữ nguyên bất biến: **351 slew / 284 cap** (`max_ss_100C_1v60`) ngoài **208 ngoại lệ slew** (`addr0`/`wmask0`), **324 root / 620 chân**. Tiêu chí 10(e) hiện **CHƯA ĐẠT / CHƯA KIỂM** cho T052.

## 1. Vá kỹ thuật D1–D3, rà soát codexA và lỗi phát sinh

1. **D1 (`sta_target_groups`, `report_integrity`)**: đổi sang `-through [get_pins {*u_macro/*}]` (`MACRO_PIN_SELECTOR`), kiểm tra `commands.tcl` bác selector cũ `{*u_macro*}` thiếu `/`.
2. **D2 (`check_setup_coverage`, `b0`, `report_integrity`)**: chỉ miễn đúng **160** chân port-1 không dùng (`PORT1_UNUSED_ENDPOINTS`: `addr1[0..8]`, `csb1` × 16 macro) sau khi đối chiếu DEF xác nhận nối hằng `conb_*`; từ chối mọi miễn trừ chạm **768** chân port-0 (`PORT0_MACRO_INPUTS`) hoặc cảnh báo lạ.
3. **D3 (`annotation_context`, `annotation_context_from_def`)**: đưa đúng **512** chân `dout1[0..31]` (`DOUT1_UNUSED_DRIVERS`) vào ngữ cảnh miễn trừ chỉ khi là `dout1` của `sky130_sram_2kbyte_1rw1r_32x512_8` nối net bậc 1 thuần (`len(ITerms) == 1`, `BTerms == 0`). Trên DEF thật `d36`/`d42`: `1059 = 160 conb_1 + 387 clkload* + 512 dout1_unused` (`0` unexplained).
4. **Điểm rà codexA #1 & #2**:
   - `finish()` luôn ghi `metrics['annotation_errors']` và ép điều kiện `eq 0` (cổng `H1`) cho `BASE` ngay cả khi `gates.json['metrics']['BASE']` cố ý không liệt kê `guide_annotation_errors`.
   - `sta_worker_source_hashes()` và `_validate_worker_hashes()` bắt buộc băm thêm `leaves.tsv` và `annotation-context.json` vào `worker.json['source_hashes']`.
5. **Vá lỗi phát hiện thêm & môi trường**:
   - Vá so khớp float `QS.macro_limit_pf` (`0.027559999999999998` vs `0.02756`) bằng `math.isclose(..., abs_tol=1e-9)` trong `_check_rule()`, và vá lỗi đếm trùng `unknown` trong `finish()` (`T051-RASOAT.md:98`).
   - Do sandbox đặt `HOME=/home/quanpham071204/agy-home-2`, dùng `pwd.getpwuid(os.getuid()).pw_dir` trong `pdk_root()` và `baseline_root()` chỉ để đọc đường dẫn gốc PDK/baseline chỉ-đọc (không áp dụng cho `/out/` hay `soc-T052/`).

## 2. Thiết kế lại D5 trung thực (`B5/H7/H9`) — So sánh Trước / Sau

- **Lý do**: `T051` đòi `>= 2` root hiệu chuẩn độc lập cho mỗi khóa 5-tuple tinh từ chỉ 3 mẫu đơn (`QS`, `QU`, `QC`), nên toàn bộ `324` root rơi vào `model_unknown = 324` và khóa cứng cổng H7/H9. Ngược lại, suy diễn toàn chip sạch `= 0` từ 3 mẫu đơn mà không kiểm điều kiện từng root sẽ biến thiếu số liệu thành PASS giả.
- **Thiết kế mới (`measure_t052.py:model`)**:

| Hạng mục | Trước (`T051`) | Sau (`T052`) |
|---|---|---|
| Cách nhóm hiệu chuẩn | Khóa 5-tuple tinh `(group, master, fanout, mapped_nets, layer)` đòi `>= 2` mẫu | Bao cơ chế theo nhóm + kiểm tra hình học/GRT từng root |
| Nhóm có mẫu (`QS→macro_output` 51, `QU→data_long` 250, `QC→clock` 4) | 100% `UNKNOWN` (`model_unknown = 324`) | Chỉ gán `upper = 0` khi mẫu `PASS` **và** root `G40` đạt bao (`stub<=25` hoặc mọi đoạn `<=680 µm`, `fanout<=12`, sau bước 39 sạch, `GRT=0`). Trượt hình học/GRT -> giữ `max(base_RCX, G40_GRT)` |
| Nhóm không có mẫu đơn (`data_short`: 19 root, `54 S / 0 C`) | Rơi vào `UNKNOWN` chung | Giữ nhãn `UNVERIFIED_RCX_CONSERVATIVE_CEILING` với trần bảo thủ `max(base_RCX, G40_GRT)` (`>= 54` slew) cộng thẳng vào `residual_upper_slew` và buộc kèm kế hoạch `full2` |
| Khi thiếu/hỏng mẫu hiệu chuẩn `{QS,QU,QC}` | `CANNOT-VERIFY` trên toàn chip | Nhóm thiếu mẫu có `upper = null`, `model_unknown > 0`, H7/H9 trả `CANNOT-VERIFY`, chặn `full1` (`model_coverage_missing > 0`), không điền `0` |

## 3. Ngưỡng Hop2 & Đăng ký đóng băng T052 (Trước mọi tag)

- Ngưỡng trong `gates.json` lấy theo `AI/T051-HOP2-agy2.md`: `QS` (`stub_um <= 25.0`, `macro_cap_pf <= 0.018`, `macro_limit_pf = 0.02756`, `segment_cap_max_pf <= 0.16`, `ratio <= 0.8`, `slew_ss <= 0.60`); `QU`/`QC` (`segment_length_max_um <= 680.0`, `segment_cap_max_pf <= 0.16`, `ratio <= 0.8`, `slew_ss <= 0.60`); `C600`/`G40`/`QC` (`setup_min_ns >= 4.0`, `hold_min_ns >= 0.02`, `nom_ss_leaf_latency_max_ns <= 7.5`, `skew_delta_max_ns <= 0.25`); D5 (`calibrated_sample_phases == 3`, `model_unknown == 0`, `reduction_{slew,cap} >= 150`, `residual_upper_{slew,cap} <= 60`).
- `prediction.md` ghi rõ các khoảng số ứng viên chỉ là **ước lượng chủ quan trước chạy**, mọi số đo ứng viên đều `null — CHƯA KIỂM`.
- **Lưu ý gộp Pha 1 (`agy` + `agy2`)**: `plan.json['mapping_algorithm']['sha256']` đang giữ `null` (`CHƯA KIỂM`) chờ `agy` hoàn thiện `insert_t052.py`; khi gộp nhánh cần nối `dryrun_t052.py` tới `measure_t052.{sta_target_groups,annotation_context,sta_worker_source_hashes}`, băm `insert_t052.py`/`flow_t052.py`/`run_t052_tag.sh`/`dryrun_t052.py` trước khi chạy tag.

## 4. Kết quả kiểm chứng offline (`Đã kiểm` vs `Chưa kiểm`)

### Đã kiểm (thực chạy trên worktree `t052`)
1. `python3 -m py_compile SoC/openlane/soc/measure_t052.py` -> exit `0`.
2. `bash -n SoC/openlane/soc/run_t051_tag.sh AI/run_t051_sangloc_all.sh` -> exit `0`.
3. `python3 SoC/openlane/soc/measure_t052.py --self-test` -> exit `0`: `{"status": "PASS", "tests_passed": 23}` (bao gồm fixture D1/D2/D3, `codexA #1/#2a/#2b/#2c`, Hop2, `0.02756`, D5 `54S/12C` và chặn thiếu mẫu, đếm `unknown`).
4. `python3 SoC/openlane/soc/measure_t052.py --verify-readonly` -> exit `0`:
   - `frozen_inputs_verified: 299`, `roots: 324`, `pins: 620`, `slew: 351`, `cap: 284`, `exceptions_slew: 208`, `endpoints: 1909` (`cell=1725, macro_clk0=3, macro=176, IO=5, undefined=0`).
   - DEF `d36`/`d42`: `port1_tied=160`, `port0_tied=0`, `dout1_deg1=512`; `d2_real_port1_exempt=160`, `d2_real_unexpected=0`; `d3_real_unannotated=1059` (`conb=160, clkload=387, dout1=512, unexplained=0`).
5. `sha256sum` các file đóng băng T052 (Pha 1B):
   - `SoC/openlane/soc/measure_t052.py`: `c7e47562e27e7972886c6f255d09296ac153a45bc7abda9549b30f55ea7e62d3`
   - `SoC/reports/m6-l2/soc-T052/gates.json`: `ac5edf24cb5a8c3438ecad0864d6b489d06659b9f409882a544db3a6107acae2`
   - `SoC/reports/m6-l2/soc-T052/plan.json`: `a96ccf5aa84bad05bbaf17616a87f51a9e188604abbeeb202cd6eb95938e44b4`
   - `SoC/reports/m6-l2/soc-T052/prediction.md`: `714fc6b17f86151b6f8030f3d634d4df0515ba3027239b561de0c9fbf6c3d1be`
   - `SoC/reports/m6-l2/soc-T052/whitelist.json`: `b22d5ecfeb337db0b798ab5f455d1faeac2f50ed5513097405f9e4ed1b5ff2ea`

### Chưa kiểm
- Toàn bộ phép chạy Docker T052 (`dry`, `BASE`, `C600`, `QS`, `QU`, `QC`, `G40`, `full1`, `full2`, `Magic`), giá trị thực tế hậu chèn và trạng thái đạt/không đạt tiêu chí 10(e) đều **CHƯA KIỂM**.
- Hàm băm `SoC/openlane/soc/insert_t052.py` và các script Pha 1A của `agy` (**CHƯA KIỂM** — chưa gộp nhánh).

## 5. Ngân sách đã tiêu
- Pha 1B (`agy2`): **0** Docker run, **0** tag T052, **0 full**, **0 Magic**. Quỹ chung **2 full + 1 Magic** còn nguyên; `soc-25mhz-T042-d` nguyên vẹn.

DONE-agy2
