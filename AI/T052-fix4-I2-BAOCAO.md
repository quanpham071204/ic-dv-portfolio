# Báo cáo T052-fix4-I2 (K1 + halo 18.5µm macro_output + Pass-2 lặp)
- Worktree/nhánh/nền: `/home/quanpham071204/soc-teleport-agy-t052-fix4-I2` (`t052-fix4-I2/20261129` từ `d6499ba`), nền `K1` (`odb` `0cff4148...`, `sdc` `84ed30f1...`), chỉ `320` root (trừ `4` root clock), `flock ~/.openlane.lock`, ngân sách `0 full / 0 Magic`, scratch `/home/quanpham071204/t052-fix4-I2-scratch/`.

## Bước 0: Nguyên nhân I trượt 16S/9C và Δ clock 0.057696 ns
- **data_long (9 root trượt ở I: `net2461/2582/2659`, nhánh con `net3491/3495`, `net8405/8873/9025/9136`)**: ở vòng Pass-2 duy nhất trước GRT của I, 9 đoạn đều đạt `483.0..593.4 µm <= 600` (4 root 2-tải có span `222.4..237.8 µm <= 250`), rồi khi GRT toàn chip chạy lại sau chèn đã giãn thành `683.1..738.3 µm > 680`.
- **Clock Δ ngoài 4 root**: `112/585` tuyến clock đổi guide (`42` đổi chiều dài), mạnh nhất là `net6040` (`1028.1->1124.7 µm`, `+96.6`), `clknet_4_8_0_clk` (`-82.8`), `clknet_5_21_0_clk` (`+34.5`), `clknet_0_clk` (`+13.8 µm`), quanh cụm `87` buffer mới (`T052_buf_88/94/106...`).

## Pre-spec đóng băng & rào bảo vệ
- Pre-spec `/home/quanpham071204/t052-fix4-I2-scratch/i2_pre_spec.json` (`sha256` `75c3ab76cb3f81ae08d47861da9b943f5d7005a057cc058dd6040dae231f7783`, `frozen_utc 2026-11-28T19:04:34Z`) khóa cứng tham số `J1/J2/J3` trước mọi container run.
- `enforce_i2_prespec()` kiểm khớp SHA-256 (`actual == expected == .sha256 == I2_PRE_SPEC_SHA256`), đúng `opts == pre_spec.variants[vid]`, đúng SHA ODB/spec; `--self-test-prespec-guard` đạt `5/5`; `run_fix4_i.py` & `run_fix4_i2.py` bọc `flock ~/.openlane.lock`.

## So sánh biến thể J1 / J2 / J3
| Biến thể | Bufs | Pass-2 (vòng; max cuối) | Residual zero-margin* | setup / hold (ns) | ngoài 4R vs K1 (|Δ| ns) | lat / skew Δ vs d39 & vs d36 (ns) | L70 / GRT mới / K1 cũ >0 | Kết luận |
|---|---|---|---|---|---|---|---|---|
| `J1` (600, none) | 602 | 3v (`87/29/13`, conv=F); 745.2 | **54S/2C** (`dlong 2C`, `dshort 54S`) | 5.981008 / 0.039775 | **0.048785 FAIL** (`trong 4R 0.092356`) | d39: +0.036973 / +0.023793; d36: +0.057840 / +0.022547 | 0 / 0 / 218 (`92 >1e-6`) | FAIL Part C |
| `J2` (560, none) | 704 | 3v (`190/30/11`, conv=F); 621.0 | **54S/0C** (`dlong 250/250`) | 5.790696 / 0.039775 | **0.026359 PASS** (`trong 4R 0.072512`) | d39: +0.010134 / +0.022698; d36: +0.031001 / +0.021453 | 0 / 0 / 221 (`82 >1e-6`) | PASS |
| **`J3`** (600, incr_grt) | **631** | **3v (`157/1/0`, conv=T); 593.4** | **54S/0C** (`dlong 250/250`) | **5.971401 / 0.039775** | **0.000000 PASS** (`trong 4R 0.000000`) | **d39: -0.022805 / +0.002542; d36: -0.002959 / -0.001697** | **0 / 0 / 0** | **PASS (Chọn J3)** |

- Các cổng offline chung đạt ở cả `J1/J2/J3`: `coverage_missing=0`, `marker_hash_errors=0`, `placement/pg/topology/equiv/wp_errors=0`, `grt_overflow=0` (3 góc), `unannot=1059/0`, `grt_new_v=0` (vs K1/d39/d36), `data_short` (`_22312_`: `up_05257=0.370522`, `root_00107=0.402053 ns`, `cap=0.017257 pF`).
- \*Lưu ý cận residual: `54S/0C` (`54S/2C` ở `J1`) là cận **zero-margin riêng kiểu `evaluate_fix4_b.py`**, không phải `measure_t052.model()` (`data_long 250/250`, `macro_output 51/51`, `clock 4/4` ở `J2/J3`; 4 net cha clock `1007.4..1455.9 µm > 680` được nhánh `clock` của `evaluate_fix4_i.py` bỏ kiểm chiều dài giống `evaluate_fix4_b.py` như `IR` đã ghi).
- **Cảnh báo J3 incremental GRT**: đối chiếu `fresh.guide` góc `nom_ss` xác nhận `571/571` tuyến clock giữ y hệt `K1` trong khi `331` net dữ liệu sửa đổi và `631` net buffer mới được định tuyến sạch (`overflow=0`); tuy nhiên `openroad_incremental_grt` là cơ chế thử nghiệm ngoại tuyến, còn **CHƯA KIỂM** tái lập trên flow `38->39->40` chuẩn (`full` GRT không giữ tuyến clock sẽ hành xử như `J2`). `J2` đóng vai phương án dự phòng đã PASS khi không dùng incremental GRT.

## Nhóm macro_output (A/B/C/D), L70 và danh sách vi phạm cũ xấu thêm
- `macro_output` đạt **51/51** ở cả `J1/J2/J3` (halo `18.5 µm` chỉ cho `macro_output` `buf_2`, thực đo min `18.66 µm`; các nhóm khác `>= 20.0 µm`, thực đo min `20.70 µm`, `0` eviction; mọi nhóm guide `20.7..20.7 µm <= 25`, `cap <= 0.018 pF`; số liệu A/B/C/D dưới đây của `J3`, `J1/J2` khớp A/C và chênh B/D tối đa `0.000028 pF`):
  - `A_cpu_b0_3 (13)`: env `20.7..21.05 µm`, cap `0.003470..0.003866 pF`, clr `18.66 µm`; `B_cpu_b4_7 (14)`: env `20.7..20.70 µm`, cap `0.003482..0.003959 pF`, clr `18.66 µm`.
  - `C_tensor_b3 (3)`: env `20.7..21.31 µm`, cap `0.004230..0.004326 pF`, clr `19.04 µm`; `D_tensor_b4_7 (21)`: env `20.7..24.19 µm`, cap `0.003803..0.004191 pF`, clr `19.04 µm`.
  - Lưu ý pin-access: mới đánh giá qua gcell/GRT guide, **CHƯA KIỂM** DRT thực tế cho truy cập chân gần macro với halo `18.5 µm`.
- **Bất biến L70 = 0** (`J1/J2/J3`): `0` sai khác trên `115.448` cell nền ngoài `15` swap whitelist (`trừ _22312_`), `0/11` cell K1, `0/971` cell cây clock (trace từ `clk`: `564 clkbuf + 387 clkload + 7 T052_clone + 10 wire* + 3 max_length*`), `0/5.370` superset `__clk`, `equiv I2 == K1 == d36`.
- **Vi phạm cũ xấu thêm (đủ toàn bộ, không cắt top-15)** lưu tại `/home/quanpham071204/t052-fix4-I2-scratch/worsened_preexisting_{J1,J2,J3}.json`: `J1` `218` dòng (`92 > 1e-6`, max `+0.001022` ở `g_cpu_sram.u_cpu_ram.g_bank[6].u_macro/addr0[1]`), `J2` `221` dòng (`82 > 1e-6`, max `+0.001387` ở `g_cpu_sram.u_cpu_ram.g_bank[7].u_macro/addr0[0]`), `J3` `0` dòng (`0/624`). Kết quả chi tiết nằm tại `fix4_i2_summary.json`, `fix4_i2_eval_{J1,J2,J3}.json`, `step0_analysis.json`, `prespec_guard_selftest.json` trong cùng thư mục scratch.

## Đã kiểm / Chưa kiểm, lỗi đã xử lý, BypassSandbox & kiểm hash
- **Chưa kiểm (`null — CHƯA KIỂM`)**: `ss_leaf_latency_max_rcx9_ns`, `calibrated_sample_phases`, `samples_new_v`, `model_unknown`, `measure_t052_model_residual_upper_*`, `model_coverage_missing`, `group_error_bounds_missing`, `full2_plan_missing`, `model_timing_clock_errors`, `inherited_metrics_used`, `parent_errors`, `flow_id_errors`, DRT/Antenna/RCX 9 góc/LVS/Magic.
- **Lỗi gặp & sửa**: (1) `insert_fix4_i2.py` sửa import nhầm `check_setup_coverage` -> `annotation_context`; (2) `evaluate_fix4_i.py:968` sửa kiểm `traced_clock_tree_cells_count==971` (`13` `wire*/max_length*`) thay vì `all_clock_cells_checked==5370` (trùng `4.399` cell `__clk` ngoài cây clock); (3) lưu `delta_raw` ở `pre_rows` để lọc `all_worsened_gt_0` khớp chính xác `218/221/0` không bị rơi khi làm tròn 6 chữ số.
- **Nhật ký `BypassSandbox: true`**: mọi lệnh đều thử `BypassSandbox: false` trước và chỉ bật `BypassSandbox: true` khi gặp lỗi `fork/exec .../agy.*.old: no such file or directory`. Đã dùng `18` lượt qua Bước 3 (`seq 1..18` trong `/home/quanpham071204/t052-fix4-I2-scratch/bypass_sandbox_log.json`: `seq 1..8` chuẩn bị/Step0/pre-spec; `9` self-test; `10,13` chạy `run_fix4_i2.py`; `11..12` debug `971/5370`; `14..18` trích xuất/kiểm guide `J3`/làm mới đánh giá), cộng lượt kiểm tra hash cuối & commit ở Bước 4 nếu sandbox tiếp tục lỗi.
- **Hash**: `t052-fix4-protected.sha256` **4/4 OK**; `t052-fix4-evidence.sha256` **9/9 OK**; 3 script copy từ H khớp SHA-256 (`insert_fix4_h.py 4cb58936`, `container_exec_h.py 980cab32`, `run_and_analyze_h.py 6477d952`).
DONE-fix4-I2
