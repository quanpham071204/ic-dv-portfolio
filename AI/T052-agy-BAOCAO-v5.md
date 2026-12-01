# T052 Round 3 Fix Report (`t052-fix3/20261127`)

- **Nhánh & Gốc**: `t052-fix3/20261127` tách từ `origin/t052-agy3-r2/20261127` (`7ff879412f42ef2b22a28ffec4d30c5b3842396d`; prompt ghi nhầm `7ff8798`, cha `t052-fix2` `7f186cd`).
- **Ngân sách & Bảo toàn bằng chứng**: `0 tag / 0 full / 0 Magic`. `gates.json`, `prediction.md`, `whitelist.json`, `manifest-324.json`, toàn bộ `r1`/`r2` (`BASE-r2` sealed, `C600-r2` failed) và worktree `agy3-r2` giữ nguyên (`0` byte diff).
- **Diff tóm tắt (`+1044/-158`, 8 tệp)**: `insert_t052.py` (+361), `measure_t052.py` (+423), `dryrun_t052.py` (+270), `flow_t052.py` (+32), `run_t052_tag.sh` (+60), `plan.json`, `input-hashes.json`, `hashes.json`.

## 1. Tái hiện OFFLINE & nguyên nhân thực (0 tag)
- Chạy `openroad -exit -no_splash -python /work/openlane/soc/insert_t052.py` trong container `--read-only` trên bản sao ODB bước 07 `C600-r2`: bản gốc `7ff8794` thoát mã `1` đúng tại `insert_t052.py:128` (`map_by_functional_sinks`): `ValueError: Functional source disappeared`.
- **20 driver mất tên**: `19 data_long` (`16 wire*`, `3 max_length*`: `max_length278/X`, `281/X`, `5507/X`) và `1 clock` (`net6044`: `max_length6/X` đổi thành `max_length10/X` trên `net6048`).
- **Phát hiện thêm 131 driver đổi nghĩa (`driver_reassigned`)**: chạy lại từ `d29` làm OpenROAD cấp lại tên buffer tuần tự (`wire*`, `hold*`) cho nón logic khác (`130 data_long wire*` + `1 data_short` `net7987`: `hold1936/X` nay không còn lái đúng nón cũ, nhánh sống là `net5325` / `fanout5325/X`). Do đó `row['driver']['pin'] in terms` vẫn `True` dù đã trỏ nhầm net; mã mới bắt buộc kiểm tra tập lá thuận của driver net khớp `functional_leaves`.

## 2. Sửa `map_by_functional_sinks` & kết quả ánh xạ `324/324`
- Tách logic chung `_resolve_manifest_branches` cho cả `map_by_functional_sinks` (ODB) và `map_def_sinks` (DEF `COMPONENTS+PINS+NETS`):
  - Giữ đường cũ `direct_driver` khi driver pin `d42` còn tồn tại và tập lá thuận trùng khớp chính xác `functional_leaves`.
  - Khi driver biến mất (`driver_pin_missing`) hoặc đổi nón (`driver_reassigned`), đi ngược từ mọi lá qua buffer `TRANSPARENT` (`buf/clkbuf/dlymetal*/dlygate*`) theo thứ tự xác định để lấy LCA chung đầu tiên.
  - Fail-closed (`ValueError` → `CANNOT-VERIFY`) nếu thiếu/lệch tập lá thuận của LCA, không có LCA duy nhất, hoặc 2 root gán trùng nhánh sống.
  - Ghi vết audit chi tiết (`resolution_counts`, `inferred_count`, `inferred_roots`) vào cả `sink-map.json` và `observations.json` (`branch_mapping`).
- **Kết quả ODB == DEF (`0` ambiguous, `0` duplicate)**:
  - `C600-r2` bước 07: `324/324` — `170 direct_driver` (`101 data_long`, `18 data_short`, `51 macro_output`), `150` non-clock suy ngược (`19 inferred_lca:driver_pin_missing`, `131 inferred_lca:driver_reassigned`), `3 clock_lca`, `1 clock_lca:driver_pin_missing` (`net6044`). Tổng `inferred_count = 151` (`154` root qua LCA).
  - `T042-d` `d36` (`BASE-r2`): `324/324` — `320 direct_driver` + `4 clock_lca` (`inferred_count = 0`), trùng `100%` `(anchor, group, sinks, mapped_nets, branch)` với `7ff8794`.

## 3. Replay hậu-08 OFFLINE: 4 lỗi mã đã sửa & 4 vướng mắc thiết kế/gate
Chạy nối tiếp `mutate(C600)`, `sta_worker(C600 tt/ss)`, `audit_worker(G40)`, `sta_worker(G40 tt/ss/ff)` + `segment_observations`, và phân tích bằng `measure_t052` (trên kết quả insertion `G40`: `475` buffer, `16` swap, `equiv_match=true`, `audit_counts` `0/0/0/0`, `grt_new_v=0`):

**A. 4 lỗi phần mềm đã sửa trong phạm vi:**
1. `measure_t052.checks(path, marker)`: OpenSTA `-violators` bỏ tiêu đề `max capacitance` khi `0` vi phạm cap → cho phép thiếu section khi đã xác thực completion `marker` (vẫn từ chối khi `marker=None`, có `Error:` hoặc trùng tiêu đề).
2. `_check_envelope_for_root()`: bỏ kiểm cứng tên `functional_loads` `d42` (vốn gây `241` lỗi giả), thay bằng truy xuôi/ngược `functional_leaves` qua buffer trong suốt tới `buf_out_nets`.
3. Tọa độ cũ `B0/endpoints.json`: bỏ qua tọa độ cell chuẩn lệch `>15 µm` hậu-`d29` và dùng `macro_pin_points` (`1968` chân) từ `audit_worker` (sửa sai lệch `macro_boxes`/gốc SRAM cho `din0`).
4. `map_def_sinks` & `finalize_observations`: ghi đầy đủ `resolution_counts`, `inferred_count`, `inferred_roots` vào `sink-map.json` & `observations.json`.

**B. 4 vướng mắc gate/vật lý (DỪNG & BÁO CÁO, không sửa `gates.json`):**
1. **H3/H6 đồng hồ (`CTS=600` vs `BASE CTS=1000`)**: slack/latency nội bộ đạt (`C600`: `tt_setup=12.8461`, `tt_hold=0.2135`, `ss_resetn_hold=5.2000`, `tt_rise_lat=3.0374<=3.1973`, `nom_ss_lat=5.3431<=7.5`; `G40`: `setup_min=6.3556>=4.0`, `hold_min=0.0398>=0.02`, `tt_rise_lat=3.1821`), nhưng **`latency_delta_max_ns` / `skew_delta_max_ns` vượt ngưỡng `0.50 / 0.25 ns`** ở cả `C600` (`+0.8106 / +0.4299 ns`, bỏ `clk1`: `+0.7265 / +0.3458`) và `G40` (`+1.0618 / +0.6952 ns`, bỏ `clk1`: `+0.8630 / +0.4963`).
2. **H6/H7/H9 `macro_output` `stub_um <= 25.0 µm`**: halo `20 µm` + lưới GCell `6.9 µm` làm `37/51` root `macro_output` (gồm mẫu `QS` `dout[7][7]`) có `fresh.guide = 27.60 µm > 25.0` (khoảng `20.7–27.6`), kéo `upper_cap` `+37`.
3. **H2/H7 `model_new_v == 0`**: upsize `_22312_` đẩy net nguồn `_05257_` (`_22312_/B`) lên slew GRT `0.6164 > 0.60 ns` (`collateral_slew=['_22312_/B']`, `model_new_v=1`).
4. **H9 & độ dài nhánh LCA**: ngay cả khi giả lập `0` GRT→RCX margin, `17` `data_long` (`11 direct` + `6 inferred_lca`: `1 missing`, `5 reassigned`) vượt `680.0 µm` (`683.10–793.50`) + `net8804` (`direct`, net `net8858`) slew `0.6048 > 0.60`, cho cận dưới `residual_upper = 59S / 55C` (`data_short=54S`, `data_long=4S/18C`, `macro=37C`, `collateral=1S`); thêm margin từ `{QS,QU,QC}` sẽ càng nới vi phạm.

## 4. Self-test, Series `r3` & Bảng Hash mới
- `dryrun_t052.py --self-test`: **`25/25` PASS** (+4 `Fix3-1..4`: driver đổi tên/cả `net6044`, không duy nhất fail-closed, root nguyên vẹn, chặn `r2` + `r3` default).
- `measure_t052.py --self-test`: **`55/55` PASS** (+4 `Fix3-M1..M4`: `checks()`, envelope/bypass, `collect(C600, r3)` + fail-closed, chặn `r2`).
- `measure_t052.py --verify-readonly`: **`PASS`** (`303/303` inputs, `mapping_algorithm_sha256_verified=true`).
- `run_t052_tag.sh`: `--self-test` `PASS`, `--print-command --series r1/r2` thoát `64`, `--run-startup-probe --series r3` `PASS`.

| Tệp (`SoC/...`) | SHA-256 mới (`r3`) |
|---|---|
| `openlane/soc/insert_t052.py` | `dee0cc8c86ee4ce9148ebdea019f2367ad4673cdec2ec6290409df21bebdf219` |
| `openlane/soc/measure_t052.py` | `d611323a5d3e2712787b302ccda114d9145e336314fdbdcbd7641d88a9721c8a` |
| `openlane/soc/flow_t052.py` | `f32dcb1bfe81e3759a5972dc83e2a95f477ba2370509537142a94a8c7b8ba0bd` |
| `openlane/soc/dryrun_t052.py` | `c21968b135a1c968767985b2af9ebadf44c7ad004ec9b26e1e162cd0b9bf84d8` |
| `openlane/soc/run_t052_tag.sh` | `a60c5f0e6db62f92da0e43496fa77eed88001266d59f8b1e19312a10c0494b98` |
| `reports/m6-l2/soc-T052/plan.json` | `1f7047d421d381f8f5b3893cb5e84c652dcbec4d7530a00de6c92cd480fceb80` |
| `reports/m6-l2/soc-T052/input-hashes.json` | `8508498efd302d51f92879c4ecbbcda8f8e903aff9fa7efa4d6fabb90d7137cd` |
| `reports/m6-l2/soc-T052/hashes.json` *(tổng hợp 16/16)* | updated (xem file; chứa hash 8 mục trên + `prediction/gates/whitelist/manifest/B0`) |

## 5. Tái dùng `BASE-r2`, Rủi ro tồn đọng & Kiến nghị
- **`BASE-r2` KHÔNG tái dùng được cho `r3`**: `BASE-r2/runner-seal.json` niêm `started.json` & `measure.json`, vốn ghim SHA cũ của `insert_t052.py` (`3a2efd9e...`) và 4 script/`plan.json`/`input-hashes.json`; đồng thời `measure_t052` đòi `BASE-r3/clock-leaves.json` và `runs/soc-T052-BASE-r3`. Nếu chạy `r3`, bắt buộc chạy lại `BASE-r3` (+ `dry-T052-r3`).
- **Residual risk**: Dù phần mềm bước `08 → G40` đã thông, replay thực cho thấy `C600` và `G40` vẫn gãy 4 điều kiện vật lý/gate trong `gates.json` (đặc biệt độ lệch skew/latency `CTS=600`, `37/51` macro stub `27.60 > 25.0`, và `model_new_v=1` trên `_22312_/B`).
- **Kiến nghị**: **KHÔNG mở chạy `r3`**, dừng `T052` ở đây và giữ `T042-d` làm Level 2 trừ khi có quyết định thiết kế mới về ngưỡng `gates.json`.

DONE-agy-v5
