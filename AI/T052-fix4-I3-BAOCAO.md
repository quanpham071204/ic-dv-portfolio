# Báo cáo T052-fix4-I3: Sửa kiểm tra I2 và đánh giá bước chuẩn OpenLane post-GRT
Worktree: `/home/quanpham071204/soc-teleport-agy-t052-fix4-I3` (nhánh `t052-fix4-I3/20261129`, gốc `9313bfc`); scratch: `/home/quanpham071204/t052-fix4-I3-scratch`.

## Bước 0: Sửa 4 lỗi `codexA` trong script mới `I3` (không chạm `insert_t052.py`/`measure_t052.py`)
- **0a (fail-closed hội tụ & slew):** `_run_pass2_loop` / `evaluate_post_final_check` / `_query_dl_slews_in_design_strict` (`insert_fix4_i3.py`) bắt buộc đủ file `guide` và đủ đo `wl`+`slew` cho mọi `dl_seg_nets`; thiếu khóa hoặc giá trị không hữu hạn -> `ValueError` (không fallback `0.0`).
- **0b (so sánh float thô):** `evaluate_fix4_i3.py` so trực tiếp float chưa làm tròn (`<= 0.03`, `>= 4.0`, `>= 0.02`, `<= 0.50`, `<= 0.25`); chỉ làm tròn khi in bảng.
- **0c (hai công thức latency Δ):** Báo đồng thời `code` (`max(cur)-max(base)`) và `gates.json:918` (`(max-min)_cur-(max-min)_base`), chấm `verdict` riêng cho từng công thức.
- **0d (log `BypassSandbox` nguyên văn):** `validate_bypass_sandbox_log` kiểm mọi mục trong `bypass_sandbox_log.json` đủ lệnh và lỗi sandbox nguyên văn `fork/exec .../agy.*.old: no such file or directory.`.
- **Self-test (`i3_selftest.json`):** `worker_selftest` **6/6** (`missing -> ValueError`, `slew_viol`, `post_final_check`), `evaluator_selftest` **2/2** (`0.0300004 -> FAIL`, `tampered pre_spec -> ValueError`, dual latency), `bypass_log_validation: ok`.

## Bước 1 & 2: Tái hiện `I2` và khóa `i3_pre_spec.json` trước Bước 3
- `repro_vs_i2_comparison.json`: `J2_repro` (`704` buf, `conv=False`) và `J3_repro` (`631` buf, `conv=True`) khớp `I2` **0.0 ns** trên cả 11 metric (`<= 1e-6 ns`).
- `i3_pre_spec.json` khóa **trước Bước 3** lúc `2026-11-29T09:10:57Z`, SHA-256 `a1b27eb30715c499cbaf9fafb6c6cc5371b2bdc797c54b0facd335cbd36428b4` (không chỉnh sửa sau khi khóa).

## Bước 3 & 5: Chuỗi bước chuẩn OpenLane `2.3.10` (`T042-d`) & kết quả các biến thể
- Chuỗi chạy trong container `--read-only --network=none` qua `python3 -m openlane.steps run` (`T042-d/resolved.json` SHA `38fd9a2b...`, `DESIGN_DIR=/out/runtime`, `CTS_CLK_MAX_WIRE_LENGTH=600`):
  1. `41-odb-diodesonports` (`Odb.DiodesOnPorts`, `DIODE_ON_PORTS=none`, skip sạch); `Odb.HeuristicDiodeInsertion` bị gate tắt (`RUN_HEURISTIC_DIODE_INSERTION=false`).
  2. `42-openroad-repairantennas` (`OpenROAD.RepairAntennas`: `grt.tcl` + `repair_antennas diode_2 -iterations 8 -ratio_margin 10` + `dpl.tcl` + `optimize_mirroring` + `grt.tcl`).
  3. `43-openroad-resizertimingpostgrt` (`OpenROAD.ResizerTimingPostGRT`: `grt.tcl` + `repair_timing` + `dpl.tcl` + `grt.tcl`).
  4. `SoC.STAMidPNR3Corner` (`insert_t052.py`, 3 góc GRT `nom_tt_025C_1v80`, `nom_ss_100C_1v60`, `nom_ff_n40C_1v95`).

| Biến thể | Buf (conv) | WP err | Residual | Lat Δ `code` / `g918` (ns) | Skew Δ (ns) | Out4 vs K1 (ns) | Setup / Hold (ns) | L70(40 / sau-STD) | Kết luận (`code` / `g918`) |
|---|---|---|---|---|---|---|---|---|---|
| `J2_repro` | 704 (F) | 0 | 54S/0C | +0.010134 / +0.022698 | +0.022698 | 0.026359 | 5.7907 / 0.0398 | PASS / PASS | **PASS / PASS** |
| `J3_repro` | 631 (T) | 0 | 54S/0C | -0.022805 / +0.002542 | +0.002542 | 0.000000 | 5.9714 / 0.0398 | PASS / PASS | **PASS / PASS** |
| `J2-STD` | 704 (F) | 78 | 80S/31C | +0.045096 / +0.021576 | +0.021576 | 0.080731 | 5.7767 / 0.0578 | PASS / FAIL | **FAIL / FAIL** |
| `J3-STD` | 631 (T) | 57 | 86S/20C | +0.051436 / +0.025674 | +0.025674 | 0.084450 | 6.0136 / 0.0576 | PASS / FAIL | **FAIL / FAIL** |
| `J4A` | 717 (T) | 0 | 54S/0C | -0.022805 / +0.002542 | +0.002542 | 0.000000 | 5.7298 / 0.0398 | PASS / PASS | **PASS / PASS** |
| `J4A-STD` | 717 (T) | 75 | 74S/33C | +0.008065 / +0.021828 | +0.021828 | 0.048115 | 5.7815 / 0.0578 | PASS / FAIL | **FAIL / FAIL** |
| `J4B-STD` | 700 (F) | 57 | 86S/20C | +0.012735 / +0.023588 | +0.023588 | 0.051199 | 5.7709 / 0.0576 | PASS / FAIL | **FAIL / FAIL** |

- **Kế toán L70 tách riêng (`std_cell_changes_*.json`):** Tại biên chèn `40`, mọi biến thể đều **PASS (0 sai khác)**. Bước `43` (`ResizerTimingPostGRT`) chỉ thêm `2` cell hold `dlygate4sd3_1` (`0` resize/move/flip, `0` chạm FIRM/clock). Toàn bộ vi phạm phát sinh ở bước `42` (`RepairAntennas` + `dpl.tcl` + `optimize_mirroring`):
  - `J2-STD`: `+1472` `diode_2` (`7` trên lưới clock), `442` dịch XY, `293` đổi orient, **78 FIRM `T052_buf_*` bị mở khóa/dịch/lật**, **13** cell clock `PLACED` bị dịch/lật.
  - `J3-STD`: `+1441` `diode_2` (`7` trên clock), `449` dịch XY, `272` đổi orient, **57 FIRM (`56 T052_buf_*` + `T052_clone_5`)**, **10** cell clock bị dịch/lật (`0` đoạn `>680 µm`, nhưng `16` `data_long` + `4` clock bị `measure_t052` loại vì buffer đổi vị trí/orient sau step 39).
  - `J4A-STD`: `+1509` `diode_2` (`6` trên clock), `454` dịch XY, `298` đổi orient, **75 FIRM (`74 T052_buf_*` + `T052_clone_5`)**, **10** cell clock bị dịch/lật.
  - `J4B-STD`: Pass-2 sau step 43 (`560 µm`, 1 vòng) thêm `69 clkbuf_8` nhưng không gỡ được `57` buffer đã bị step 42 dịch/lật (`86S/20C`, `out4=0.051199 ns`).
- Cả 4 biến thể `-STD` đều `grt_overflow = 0`, `grt_new_v = 0`, `macro_output = 51/51` (`stub <= 24.19 <= 25 µm`, `cap <= 0.004326 <= 0.018 pF`), và **đạt chuẩn `gates.json` clock** (`lat <= 0.50`, `skew <= 0.25 ns`).

## Bước 4: Kiểm tra TritonRoute `pin_access` cho 51 buffer `macro_output` (`buf_2`, halo `18.5 µm`)
- `pin_access -bottom_routing_layer met1 -top_routing_layer met5 -verbose 1` (`pin_access_summary.json`): `J3_repro`, `J2-STD`, `J3-STD` đều cho **`#stdCellPinNoAp = 0`** (`110,281..110,285` pin), **`#macroNoAp = 0`** (`macroValidPlanarAp = 524`); **51/51** `buf_2` ở cả 4 hành lang (`A_cpu_b0_3`: 13, min `18.66 µm`; `B_cpu_b4_7`: 14, `18.66 µm`; `C_tensor_b3`: 3, `19.04 µm`; `D_tensor_b4_7`: 21, `19.04 µm`) đều có **`1/1` valid AP** trên cả `A` và `X` (DRT toàn chip vẫn `null — CHƯA KIỂM`).

## Lỗi gặp & xử lý / Đã kiểm & Chưa kiểm / Hash / Đề xuất cho `r4`
- **Lỗi gặp:** (1) Sandbox binary `agy.*.old` lỗi -> thử `BypassSandbox: false` trước rồi `true` và ghi log; (2) `dbMPin.getPinAccess()` SWIG -> bọc fallback sang `iterm.getPrefAccessPoints()`; (3) `enforce_prespec` cho `FROM_J4A_INSERTION`/`FROM_J3_STD_STEP43` -> truyền đúng `odb_path` và `expected_odb_sha`.
- **Đã kiểm:** Self-test (`6/6`, `2/2`, `bypass_log`), repro `I2` (`0.0 ns`), `J2-STD`, `J3-STD`, `J4A`, `J4A-STD`, `J4B-STD`, `pin_access` (3 ODB), hash bảo vệ **4/4 OK** (`t052-fix4-protected.sha256`), bằng chứng **9/9 OK** (`t052-fix4-evidence.sha256`), `git diff 9313bfc` trên file bảo vệ = `0` byte.
- **Chưa kiểm (`null — CHƯA KIỂM`):** `detailed_route` toàn chip, `Magic` DRC/LVS, `RCX` SPEF, luồng `r4` hoàn chỉnh có khóa `FIXED`/`dont_touch` ở bước `42`.
- **Đề xuất định lượng cho `r4`:** Chọn cấu hình **`J3`** (`631` buffer, `target=600 µm`, `openroad_incremental_grt`, `0.000 ns` lệch clock tại step 40) hoặc **`J4A`** (`717` buffer, `target=560 µm`, `0.000 ns` lệch clock tại step 40), nhưng ở `r4` **bắt buộc** vá bước `42` (`OpenROAD.RepairAntennas`): đánh dấu `FIXED` + `dont_touch` cho `T052_buf_*` & cây clock (hoặc bỏ `optimize_mirroring` / cấm chèn `diode_2` lên lưới clock) và cập nhật `measure_t052` chấp nhận diode step 42.

DONE-fix4-I3
