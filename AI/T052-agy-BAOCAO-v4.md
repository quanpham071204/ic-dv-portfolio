# T052 — Báo cáo sửa vòng 3 (`agy`, nhánh `t052-fix2/20261127`)

- **Cơ sở & đối tượng:** Đã đọc [T052-agy4-BAOCAO-v3.md](file:///home/quanpham071204/soc-teleport-agy4/AI/T052-agy4-BAOCAO-v3.md) trên `origin/agy4/20261125-1944` (`b1a762a322d2a449838a74fcd03b59dfb18faf8b`). Nhánh `t052-fix2/20261127` tách đúng từ `origin/t052-fix/20261127` (`31a3b4c83928e796002aef219c9476fd7519a3ca`).
- **Ngân sách đã tiêu:** **`0 tag sàng lọc, 0 full, 0 Magic`** (`1` `--run-startup-probe` chỉ-đọc `0` step EDA).

## Tái hiện trước khi sửa (trên `31a3b4c`) & Nội dung đã vá

Lệnh tái hiện độc lập (trong thư mục tạm cô lập, giữ nguyên worktree thật):
`python3 -B /home/quanpham071204/.gemini/antigravity-cli/brain/8d46b51b-0eea-49ba-aa06-8c678a368efe/scratch/t052-fix2/repro_b1_b2_b3.py`
([repro_before_fix.json](file:///home/quanpham071204/.gemini/antigravity-cli/brain/8d46b51b-0eea-49ba-aa06-8c678a368efe/scratch/t052-fix2/repro_before_fix.json) → [repro_after_fix.json](file:///home/quanpham071204/.gemini/antigravity-cli/brain/8d46b51b-0eea-49ba-aa06-8c678a368efe/scratch/t052-fix2/repro_after_fix.json))

1. **B1 — Fallback `drt_drc` làm H4 PASS oan:**
   - **Tái hiện `31a3b4c`:** `5` ca chuẩn cho kết quả như `agy4`, nhưng `b1a_drc_null` (`route__drc_errors: null`), `b1b_json_corrupt` (JSON bước 42 cụt), và `b1c_before232_after0_no_drc` (`antenna__violating__nets` `232 -> 0`, có `round-1.drc`/`antenna-after-1.rpt`, thiếu `route__drc_errors`) đều trả sai **`drt_drc=0, status=PASS, H4=PASS`**.
   - **Đã sửa ([measure_t052.py](file:///home/quanpham071204/soc-teleport-agy-t052-fix2/SoC/openlane/soc/measure_t052.py)):** Thêm `_MissingMetricKeyError` (không kế thừa `ValueError`) và `_parse_metrics_objects()` parse tuần tự mọi JSON object top-level giữ thứ tự khóa trùng; chỉ catch `_MissingMetricKeyError` khi fallback và bắt buộc: JSON bước 42 hợp lệ thiếu khóa `route__drc_errors`, có `antenna__violating__nets` với giá trị đầu (`before`) và toàn bộ chuỗi đều `== 0`, không có `round-*.drc` / `antenna-after-*.rpt`, và step 44 `antenna == 0`. Sau vá: cả `3` ca lỗi (và ca có `round-1.drc` dù `before=0`) đều trả **`drt_drc=null, CANNOT-VERIFY, H4=CANNOT-VERIFY`**; `5` ca chuẩn giữ đúng hành vi.

2. **B2 — Khóa một-lần-ghi `runner-seal.json` & nguồn bị xóa:**
   - **Tái hiện `31a3b4c`:** `second_seal_rejected=false`, `collect_after_seal_rejected=false` (`collect()` + `seal_phase()` ghi đè `runner-seal.json`, làm `G40` nhận `sink-map.json` bị sửa), `deleted_source_rejected=false` (xóa `observations.json` trong `measure['sources']` vẫn seal qua nhờ `if kp.is_file():`).
   - **Đã sửa ([measure_t052.py](file:///home/quanpham071204/soc-teleport-agy-t052-fix2/SoC/openlane/soc/measure_t052.py)):** Thêm `_require_unsealed_phase()` chặn `ValueError` ở `finish()`, `collect()`, và `seal_phase()` hễ `runner-seal.json` đã tồn tại; bỏ nhánh `if kp.is_file():` trong `seal_phase()`, dùng `resolve(root, k, phase, series)` để fail-closed khi nguồn bị xóa. Test `B2` mới trong `measure_t052.py` và `dryrun_t052.py` xác nhận G40 vẫn bác bỏ `sink-map.json` / `runner-seal.json` bị sửa và mọi ghi đè seal đều bị từ chối.

3. **B3 — Khóa `r1` trên `seal_phase()`, `--root` khác, và `--name` container:**
   - **Tái hiện `31a3b4c`:** `seal_phase(..., 'BASE', 'r1')` ghi được `BASE/runner-seal.json` (`seal_phase_r1_same_root_blocked=false`); `collect(other_wt, 'BASE', 'r1')` ghi đè `BASE/measure.json` qua được kiểm tra `_REPO_ROOT` (`base_r1_overwritten=true`).
   - **Đã sửa ([measure_t052.py](file:///home/quanpham071204/soc-teleport-agy-t052-fix2/SoC/openlane/soc/measure_t052.py), [run_t052_tag.sh](file:///home/quanpham071204/soc-teleport-agy-t052-fix2/SoC/openlane/soc/run_t052_tag.sh)):** Gọi `_guard_frozen_r1()` ở đầu `b0()`, `finish()`, `collect()`, `seal_phase()`; bỏ điều kiện bằng `_REPO_ROOT` — chặn mọi series rỗng/`r1` hễ dưới `root/SoC/reports/m6-l2/soc-T052` tồn tại `hashes.json` hoặc `{B0,dry,BASE,C600}`. Trong `run_t052_tag.sh`, thêm `guard_series_not_frozen_r1` (exit `64` cho `--print-command`/`--run-startup-probe` với `r1`) và **đã thêm `--name "$probe_name"` + `--label "t052.screen=startup-probe"`** tại `docker run` (`probe_name="t052-startup-probe-${safe_series}-$$"`) để định danh container và khớp bộ kiểm tra `t052.screen` ở dòng 160.

## Đã kiểm

- `py_compile` (`measure_t052.py`, `dryrun_t052.py`, `flow_t052.py`, `insert_t052.py`): **PASS**.
- `bash -n run_t052_tag.sh`: **PASS**; `run_t052_tag.sh --self-test`: **PASS**; `--print-command --series r1 BASE` exit **`64`**.
- `dryrun_t052.py --self-test`: **PASS `21/21`** (`+1` test `B2/B3` cho `seal_phase` + `G40`, chỉ sửa trong `self_test()`).
- `measure_t052.py --self-test`: **PASS `51/51`** (gồm `8` fixture B1 + `b1_round_artifact_present`, `B2`, `B3` với `--root` ngoài repo).
- `measure_t052.py --verify-readonly`: **PASS (`303/303` input khớp, `324` root, `1059 = 160+387+512`)**.
- Đăng ký lại hash (`303/303` `plan.json`, `322/322` `input-hashes.json`, `16/16` `hashes.json`):
  - `measure_t052.py`: `bd2852ea304b8c8c0949659600e2f89b0c1d1574328523f48cc6aa7125e46d6c`
  - `dryrun_t052.py`: `526875acbe5f9b82b46abd85c885a548c00c8d5690a7f06e3501c20f2b564dab`
  - `run_t052_tag.sh`: `c930062af1a64274970041de4837cdce601b104074f53349c15a81b378d8f375`
  - `plan.json`: `7a61ff2e3ba9154b072e340f0a9a6f1dd4ddc2efc46e8ee5ed3dd3ad2b806b3a`
  - `input-hashes.json`: `ab133210d1dbc436087240a4b10958f682e5f82cd02b806332295ed29b0589f3`
- Startup probe thật trong image ghim `ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd...` ([probe-summary.json](file:///home/quanpham071204/.gemini/antigravity-cli/brain/8d46b51b-0eea-49ba-aa06-8c678a368efe/scratch/t052-fix2/c600-startup-probe/probe-summary.json)): **PASS**, `stopped_before_step="OpenROAD.CTS"`, `step_dirs=[]`, `T042-d` SHA-256 `3/3` nguyên vẹn, `runs/` dọn sạch.
- `git diff 31a3b4c` trên `gates.json`, `insert_t052.py`, `flow_t052.py`, `prediction.md`, `whitelist.json`, `manifest-324.json`, `soc-T052/{B0,dry,BASE,C600}/`: **`0` byte**.

## Chưa kiểm & Lỗi gặp trong phiên

- **Chưa kiểm:** Các pha EDA thật `BASE-r2`, `C600-r2`, `QS-r2`, `QU-r2`, `QC-r2`, `G40-r2`, `full1`, `full2`, `Magic/KLayout/Netgen` (ngoài phạm vi vòng sửa `t052-fix2`).
- **Lỗi gặp & cách xử lý:**
  1. Ở lần chạy kiểm tra đầu tiên (`task-582`), `measure_t052.py --verify-readonly` fail đúng như kỳ vọng với mã hash cũ vì `plan.json` chưa cập nhật hash mới → chạy [update_hashes.py](file:///home/quanpham071204/.gemini/antigravity-cli/brain/8d46b51b-0eea-49ba-aa06-8c678a368efe/scratch/t052-fix2/update_hashes.py) cập nhật đúng `3` file mã + `plan.json`/`input-hashes.json`/`hashes.json`, rồi chạy lại toàn bộ `--self-test` + `--verify-readonly` đạt `PASS`.
  2. Trong bản nháp đầu của script tái hiện, `def` của `C600` gán đường dẫn host `/tmp/...` nên `flow_t052.container_state` ném lỗi trước lúc G40 kiểm seal → sửa fixture `state_out.json` dùng `/out/...` và tạo đủ `BASE-r2`/`B0` cho từng trường hợp để tái hiện chính xác `B2` và `B3`.

DONE-agy-v4
