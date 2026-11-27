# Báo cáo T052 Pha 1A — agy

- Worktree / Nhánh: `/home/quanpham071204/soc-teleport-agy` — `agy/20261125-1944` (chỉ sửa 3 file Python trong `SoC/openlane/soc/`, không chạy `BASE` trở đi).
- Image ghim: `ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`.

## 1. Kiểm chứng trước sửa & các thay đổi P1A-1..3

- **P1A-1 (`dryrun_t052.py`)**: Tái hiện bản gốc miễn mọi chân `OUTPUT` bậc 1, dễ che lỗi đứt tải logic/buffer và bị `measure_t052.py` từ chối (`Invalid DEF annotation exemption`). Kiểm trên `d36` và `d42` DEF đều cho `1059 = 160 conb_1 + 387 clkload* + 512 dout1` (`0 unexplained`). **Sửa**: bỏ hàm `annotation_context()` tự viết, gọi trực tiếp `measure_t052.annotation_context` trong `probe()` và `sta_worker()`.
- **P1A-2 (`insert_t052.py`)**: Tái hiện trên Liberty `sky130_fd_sc_hd__tt_025C_1v80.lib`: `dlygate4sd{1,2,3}_1` đều có `function: "(A)"` như `buf_2`, nhưng regex `TRANSPARENT` cũ (`buf|clkbuf|dlymetal\w*`) trả `False` cho cả 3. **Sửa**: thêm `dlygate\w*` vào `TRANSPARENT` (`insert_t052.py:26`), giữ nguyên `is_allowed_post_repair_buffer` kiểm `dlygate4sd3_1` chỉ cho `hold\d+` kèm kiểm chứng Liberty `function` khi audit.
- **P1A-3 (`insert_t052.py` — `split_tree`)**:
  - Tái hiện trên `d36`/`d42`: 21 root `rdata[*]` có tải FF gần (`2.72–7.36 um`) và tải `buf_1` bên kia SRAM `683.1x416.54 um` nên `max_d_to_l = 453.00–487.24 um` / `HPWL = 458.60–489.13 um` nhưng `d42 wire_um = 1069.16–1338.34 um` (bị gộp chung không tách); `clknet_5_17_0_clk` có `HPWL = 478.88 um` (`482.04 um` theo gốc cell) vs `1052.48 um`.
  - Ghi nhận chính xác: `insert_t052.py` gốc dùng ngưỡng `len(records) < 5000`, **không** có lệnh chặn cứng `depth >= 2` như script nguyên mẫu cũ; tuy vậy thiếu tách lại thượng nguồn sau `push_outside_halos` và đo khoảng cách từ `(site['x'], site['y'])`.
  - **Sửa**: thêm `site_center` (tâm `bbox` thống nhất với `measure_t052.py`), `macro_boxes`, `push_outside_halos`, `detour_path_dbu`, `mst_detour_dbu`, `estimate_wire_um` (cận dưới bảo thủ gồm detour MST/HPWL/span/`wire_um` ở `d42`), `split_upstream_segment`, `refresh_buffer_records`, và chặn fail-closed `MAX_SPLIT_DEPTH = 12` + kiểm tiến bộ chiều dài dây (`< 0.95 * old`).
- **Tối ưu nhập module (`flow_t052.py`)**: chuyển kiểm tra `REPORT` lúc import sang hàm `report_dir()` gọi lười trong `initial_state()`.

## 2. Hàm băm 3 file đã sửa (`SoC/openlane/soc/`)

| File | SHA256 |
| --- | --- |
| `insert_t052.py` | `3a2efd9e15a4489797a50402494777c025760f9f586910cface9d76230d00515` |
| `dryrun_t052.py` | `96ef170e76215a6419ee6f13805bcaf92eb4d470d7a1f04e7d6c56a4a4bce68a` |
| `flow_t052.py` | `3548637b978ef2735760237d06bd0c87d2949228a8f340601ce769ee571ab3a2` |

## 3. Đã kiểm

- **Cú pháp & fixture offline**: `python3 -m py_compile` (3 file `.py`), `bash -n` (3 script `.sh`), và `dryrun_t052.py --self-test` đều PASS `12/12` bài test (`P1A-1` real `d36`/`d42` + broken loads, `P1A-2`, `P1A-3 a/b/c1/c2/d`, Bug #6).
- **Chứng minh OpenROAD thật trên `d36` (`agy-t052-d36-proof`, scratch ngoài repo)**:
  - `insertion.json` đạt `T052_COMPLETE`; `check_placement -verbose` và `reload_partition` đạt; `before_partition == after_contracted_partition` (`34996` net, `425430` terminal, `sha256: 61d77b44712c6e390ff81b78a78a5c84fe0b1ddff7a57e365dddec8312c619f5`).
  - Tổng `489` buffer chèn mới, `16` swap whitelist; `21/21` `rdata[*]` được tách (`2–4` buffer/root, `max_span_um = 594.68`, `max_detour_um = 594.68`); `clknet_5_17_0_clk` tách bởi `T052_buf_7` (`clkbuf_8`, hai đoạn `513.71` / `494.18 um`); `51/51` `dout0` có `buf_2` hợp lệ (`stub 22.75–23.43 um`).
  - Chạy `measure_t052._check_envelope_for_root` (`6f32d4a`) trên bản `d36` + đoạn GRT giả lập: `305/305` root hiệu chuẩn PASS (`0` lỗi; `19` `data_short` bỏ qua đúng quy tắc).
- **Chạy `dry-T052` trong image ghim (`exit=0`, `54.86s`, `oom_killed=false`, `kernel_oom=false`, `c5_stopped=false`)**:
  - Chấm cổng qua `measure_t052.collect` (thư mục kiểm cô lập với `started.json` bổ sung `parent_hashes: {}`): `verdict = PASS`, `unknown = 0`, `errors = []`, `16/16` chỉ số đạt (`hook_occurrences = 1`, `post_drt_antenna_occurrences = 1`, toàn bộ 14 bộ đếm lỗi `= 0`), `H1/H5/H8 = PASS`.
  - Live `annotation-context.json` tại `source0` (`d36`) và `source1` (`d42`): đều `1059 = 160 constant-driver + 387 clkload* + 512 dout1`, `0 unexplained`.
  - Xác nhận bất biến baseline: `108/108` hash `soc-25mhz-T042-d` khớp `plan.json['input_hashes']`.

## 4. Chưa kiểm

- `BASE`, `C600`, `QS`, `QU`, `QC`, `G40`, `full1`, `full2`, `Magic`: `null — CHƯA KIỂM` (dừng đúng phạm vi sau `dry-T052`).
- Đo GRT/RCX thật sau chèn toàn phần `G40` (bài kiểm `305/305` trên `d36` dùng thông số `g40_seg` giả lập và chứng từ placement tiền-`38/39/42`).

## 5. Ngân sách đã tiêu

- Tag chính thức: `1` tag (`dry-T052`), thời gian wall `54.86 s`, `peak_rss_mb = 1688.94 MiB`, `peak_container_memory_mb = 1553.41 MiB`, `OOMKilled = false`.
- Chạy thăm dò scratch ngoài tag: `agy-t052-d36-proof` (`~9m43s`, `MEM ~332.2 MiB`), `0` tag tiêu cho `BASE` trở đi.

DONE-agy
