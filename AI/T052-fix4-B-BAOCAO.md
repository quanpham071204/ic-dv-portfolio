# T052-fix4-B — Stub `macro_output`, `_22312_`, `17` net `data_long` dài & `net8858` (chỉ offline)

- **Nhánh & Nền**: `t052-fix4-B/20261128` (`b6da765`), `0 tag / 0 full / 0 Magic`, dùng bản sao [insert_fix4.py](SoC/openlane/soc/t052fix4/insert_fix4.py) (không sửa `insert_t052.py`/`measure_t052.py`). Nền `(i) C600`: khớp tuyệt đối `v5` (`475` buf, `16` swap, `exact_sites_match=true`, `exact_swaps_match=true`, `59S/55C`). Nền `(ii) d36` (chính, ánh xạ `324/324`): `489` buf, `16` swap, `59S/52C`.

## 1. Stub `macro_output` (`measure_t052` + lưới GCell ODB thật + kết quả B1)
- **Công thức & lưới thật**: `measure_t052.grt_guide_wire_um` hợp nhất các khoảng guide ngang/dọc theo `(layer, track)` rồi cộng `max(0, (b - a) - gstep) / 1000.0`. ODB `dbGCellGrid` có gốc `(0, 0)`, miền `0..3291.3 × 0..3091.2 µm`, bước `gstep = 6.900 µm`, row cao `2.720 µm`, `buf_2` = `1.84 × 2.72 µm`, chân `A` cục bộ `(0.263, 1.170)`. Do đó `ΔGCell = 3 → 20.70 µm <= 25.0`, `ΔGCell = 4 → 27.60 µm > 25.0`.
- **Chứng minh số học 51 root (giống hệt nhau trên cả `(i)` và `(ii)`)**:
  - `14/51` cạnh trên `cpu_ram.bank[4..7]` (`y_pin=1093.82`, `offset_y=3.62`, `halo_top=1113.82` ở GCell `161`): hàng hợp lệ `ROW_406` (`N`, `1115.20..1117.92`) đặt chân `A = 1116.37 <= 1117.80` → `ΔG = 3` (`20.70 µm`, ĐẠT).
  - `13/51` cạnh trên `cpu_ram.bank[0..3]` (`536.22`, `offset_y=4.92`, `halo_top=556.22` ở GCell `80`): hàng ngoài halo đầu tiên `ROW_201` (`FS`, `557.60..560.32`) cho chân `A = 559.15` (cả `MX/R180`), **lệch `+0.25 µm` vượt mép `558.90`** sang GCell `81` (`ΔG = 4`, mọi pin X cách mép ngang halo `>= 30 µm` → bất khả thi với halo `20 µm`).
  - `21/51` cạnh dưới `tensor_ram.bank[4..7]` (`2001.92`, `offset_y=0.92`, `halo_bot=1981.92` ở GCell `287`): phần GCell `287` ngoài halo chỉ còn `1.62 < 2.72 µm`; hàng đầu tiên vừa `1977.44..1980.16` ép `A = 1978.99` (`-1.31 µm` vào GCell `286`, `ΔG = 4`, cách mép ngang `>= 30 µm` → bất khả thi).
  - `3/51` cạnh dưới `tensor_ram.bank[0..3]` (`2559.52`, `offset_y=6.52`, `halo_bot=2539.52` ở GCell `368`): đặt được `A` ở `2536.21` (`GCell 367`, **`ΔG_pinA = 3`**), nhưng **hình học `met4` của chân macro nhô qua ranh `2559.90` lên `GCell 371` (`2553.0..2566.8`)**, nên GRT nối `5` GCell (`(5-1)×6.9 = 27.60 µm`, bất khả thi nếu giữ pin/halo/GRT). Tuy vậy `macro_cap = 0.0036–0.0047 <= 0.018 pF` đạt **`51/51`**.
| Cách thử × Nền | `evict` | `audit` | `stub<=25` | `cap<=0.018` | `stub min..max` | `cap min..max` | `setup` / `hold` | Residual S/C |
|---|---|---|---|---|---|---|---|---|
| `baseline` `(i) C600` / `(ii) d36` | 0 / 0 | 0 / 0 | 14/51 / 14/51 | 51/51 / 51/51 | 20.7–27.6 | 0.0036–0.0047 | 6.3556 / 6.4932 ; 0.0398 | 59S/55C / 59S/52C |
| `gcell_free` `(i)` / `(ii)` | 0 / 0 | 0 / 0 | 14/51 / 14/51 | 51/51 / 51/51 | 20.7–27.6 | 0.0036–0.0047 | 6.3557 / 6.4933 ; 0.0398 | 59S/55C / 59S/52C |
| `gcell_dpl` `(i)` / `(ii)` | 0 / 0 | 0 / 0 | 14/51 / 14/51 | 51/51 / 51/51 | 20.7–27.6 | 0.0036–0.0047 | 6.3291 / 6.3888 ; 0.0403 | 61S/53C / 64S/61C |
- `gcell_dpl` ép `detailed_placement` làm trôi cell thường khiến `d36` tăng residual lên `64S/61C`, nên bản gộp dùng `gcell_free`.

## 2. Sửa `_22312_` / `model_new_v = 1` (PDK có `xnor2_1, xnor2_2, xnor2_4`; nguồn `_05257_` là `_22311_/Y`)
| Cách thử (cùng hành vi điện trên `(i)/(ii)`) | `buf (i/ii)` | `swp` | `slew _05257_` | `slew/cap _00107_` | `model_new_v` | `setup (i/ii)` | `hold` | Residual `(i)` / `(ii)` |
|---|---|---|---|---|---|---|---|---|
| Baseline (`swap -> xnor2_4`) | 475 / 489 | 16 | **0.6164** | 0.2906 / 0.0174 | 1 | 6.3556 / 6.4932 | 0.0398 | 59S/55C / 59S/52C |
| (a1) `noswap_buf4` (`buf_4` lên `_00107_`) | 476 / 490 | 15 | 0.3705 | 0.2877 / 0.0107 (+0.0719) | **0** | 6.3442 / 6.4881 | 0.0398 | 57S/53C / 60S/60C |
| (a2) `noswap_noop` (bỏ swap, không chèn) | 475 / 489 | 15 | **0.3705** | **0.4021 / 0.0173** | **0** | **6.3556 / 6.4932** | 0.0398 | **58S/55C / 58S/52C** |
| (a3) `noswap_buf2` (`buf_2` lên `_00107_`) | 476 / 490 | 15 | 0.3705 | 0.2752 / 0.0100 (+0.0989) | **0** | 6.3442 / 6.4881 | 0.0398 | 57S/53C / 60S/60C |
| (b) `swap_smaller` (`xnor2_2 -> xnor2_1`) | 475 / 489 | 16 | 0.2466 | **0.6551 (FAIL)** / 0.0172 | 0 | 6.3556 / 6.4932 | 0.0398 | 58S/55C / 58S/52C |
| (c1) `swap_upsize_upstream` (`_22311_` `_2`) | 475 / 489 | 17 | 0.3742 | 0.2838 / 0.0174 | **0** | 6.3556 / 6.4932 | 0.0398 | 58S/55C / 58S/52C |
| (c2) `swap_buf_upstream` (`buf_4` trên `_05257_`) | 476 / 490 | 16 | 0.2090 (B:0.0997) | 0.2843 / 0.0174 | **0** | 6.3442 / 6.4881 | 0.0398 | 57S/53C / 60S/60C |
- `noswap_noop` giữ nguyên 0 buffer chèn thêm, không sửa `_22311_` ngoài `whitelist.json`, `_05257_` và `_00107_` đều `<= 0.4021 <= 0.60`.

## 3. Tách `data_long` (`640/600 µm`, max `+1` buf/đoạn) và `net8858` (`slew 0.6048`)
| Tham số × Nền `(i) C600` / `(ii) d36` | `+buf (i/ii)` | `dl > 680` | `max_wl (µm)` | `max_slew (i/ii) ; cap` | `slew net8858` | `setup (i/ii)` / `hold` | `dl pass` / Residual |
|---|---|---|---|---|---|---|---|
| Baseline (`det=600, span=680, h=0`) | +0 / +0 | 17 / 15 | 793.5 / 807.3 | 0.6048 / 0.2909 ; 0.0726 | 0.6048 / 0.1680 | 6.3556 / 6.4932 ; 0.0398 | 232 / 235 ; 59S/55C / 59S/52C |
| `ana_640` (`det=640, h=20` → thưa hơn) | -14 / -17 | 18 / 19 | 807.3 / 745.2 | 0.6048 / 0.2896 ; 0.0700 | 0.6048 / 0.1406 | 6.6056 / 6.7202 ; 0.0398 | 231 / 231 ; 59S/56C / 59S/56C |
| `ana_600` (`det=600, span=600, h=20`) | +2 / +2 | 18 / 13 | 793.5 / 807.3 | 0.6048 / 0.2938 ; 0.0721 | 0.6048 / 0.1399 | 6.3510 / 6.4992 ; 0.0398 | 231 / 237 ; 59S/56C / 59S/50C |
| `grt_640` (GRT-guided `> 640`) | +43 / +44 | **3** / 9 | 752.1 / 745.2 | 0.6048 / 0.2859 ; 0.0705 | 0.6048 / 0.1665 | 6.3278 / 6.4995 ; 0.0398 | 246 / 241 ; 57S/41C / 58S/46C |
| `grt_600` (GRT-guided `> 600`) | +81 / +85 | 5 / **5** | 765.9 / 738.3 | 0.6048 / 0.2878 ; 0.0710 | 0.6048 / 0.1680 | 6.1727 / 6.0364 ; 0.0398 | 244 / **245** ; 57S/43C / 56S/42C |
| `grt_600_slew` (+ tách `slew > 0.60`) | +82 / +85 | 5 / **5** | 765.9 / 738.3 | **0.2909** / 0.2878 ; 0.0710 | **0.2294** / 0.1680 | 6.1727 / 6.0364 ; 0.0398 | **245 / 245** ; 57S/42C / **56S/42C** |
- `net8858` trên `C600` do `wire966/X` bị hạ xuống `buf_1` kéo `324.3 µm + T052_buf_361/A`; `grt_600_slew` chèn `buf_4` chia còn `103.5 µm` (`0.2294 ns <= 0.60`). `5` đoạn `> 680` còn lại đều xuất phát `<= 600` ở Pass-1 rồi giãn tuyến nhẹ khi GRT lại sau khi thêm `82/85` buffer.

## 4. `G40_fix4` gộp (`gcell_free + noswap_noop + grt_600_slew`), diff `r4`, lỗi & kiểm hash
| Nhóm `G40_fix4` | `(i) C600` (`557 buf, 15 swp`, `env_pass`, `S/C`) | `(ii) d36` (`574 buf, 15 swp`, `env_pass`, `S/C`) | Ngưỡng `r4` / Ghi chú |
|---|---|---|---|
| `data_long` (`250`) | `245/250` (`2S / 5C`) | `245/250` (`1S / 5C`) | Hết vi phạm slew `net8858` |
| `data_short` (`19`) | `0/19` (`54S / 0C`, trần bảo thủ) | `0/19` (`54S / 0C`, trần bảo thủ) | `model_new_v = 0` (`_05257_=0.3705`, `_00107_=0.4021`) |
| `macro_output` (`51`) | `14/51` (`0S / 37C`, mọi cap `<= 0.0047`) | `14/51` (`0S / 37C`, mọi cap `<= 0.0047`) | `37/51` bất khả thi hình học tại halo `20` + GCell `6.9` |
| `clock` (`4`) / collateral | `4/4` (`0S / 0C`) / `0S / 0C` | `4/4` (`0S / 0C`) / `0S / 0C` | `audit=0`, `equiv=true`, `grt_new_v=0` |
| **Tổng `residual_upper`** | **`56S / 42C` (`<= 60/60`)** (gốc `59S/55C`) | **`55S / 42C` (`<= 60/60`)** (gốc `59S/52C`) | `setup 6.1728 / 6.0364`, `hold 0.0398`, `lat_Δ 1.080 / 0.598` |
- **Đề xuất diff cho bản `r4` (`insert_t052.py`)**: (1) Tại `insert_t052.py:1066-1094` (`mutate`, `whitelist['logic']`): bỏ swap `_22312_` (chỉ swap khi slew root vượt `0.60` ở baseline d42/d36 hoặc trừ ngoại lệ `_22312_` để `model_new_v=0`); (2) Sau `refresh_buffer_records` (`:1098`): thêm pha Pass-2 `grt_guided_1perseg` (`nom_ss` `pre_grt_probe` trong tiến trình con sạch) cắt `1` `clkbuf_8` tại trung điểm guide cho mọi segment `data_long` `guide_um > 600` và `1` `buf_4` nếu `slew > 0.60`; (3) Đặt `macro_output` dùng chọn site GCell không-evict (`N/FN/FS/S`), và **quyết định thiết kế bắt buộc cho r4**: hoặc nới trần `stub_um` G40 từ `25.0` lên `28.0` (do `macro_cap <= 0.0047 <= 0.018` đạt `51/51`, còn `25.0` cắt đôi lưới `3×6.9=20.7` và `4×6.9=27.6`), hoặc xử lý `37/51` ở bước floorplan/halo trước GRT.
- **Lỗi đã gặp & xử lý**: (1) `run_fix4_b.py` sai đường dẫn `v5_out/g40_sim/` → sửa về `40-soc-insertchannelwaypoints/` & `sta/.../fresh.guide`; (2) `select_macro_gcell_site` gặp `KeyError` với `T052_buf_*` mới chèn khi bật DPL → chặn trong `inst_objs.get(hn)`; (3) `net8858` (`0.6048 < 0.75` SDC) không xuất hiện trong `checks.rpt` → đo thẳng `slew_corner` vào `dl_slew_by_net.json` trong `pre_grt_probe`.
- **Đã kiểm / chưa kiểm & hash**: Đã kiểm B0–B4 trên `(i)` & `(ii)` (insert, reload, `audit_worker` 0 lỗi, GRT + STA `tt/ss/ff`, `measure_t052` zero-margin). Chưa kiểm: 9 góc RCX (`null — CHƯA KIỂM`), DRT/antenna/Magic (`null — CHƯA KIỂM`), `0 tag / 0 full / 0 Magic`. Hash: `~/t052-fix4-protected.sha256` **4/4 OK**, `~/t052-fix4-evidence.sha256` **9/9 OK**.

DONE-fix4-B
