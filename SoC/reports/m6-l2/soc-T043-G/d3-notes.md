# Ghi chú phép đo D3 (51 chân ra macro SRAM tại `max_ss_100C_1v60`)

Phép đo chỉ đọc theo quyết định **D3** trong `AI/T043-DE.md` và mục **D3** trong `AI/T043-RASOAT-DE.md`, thực hiện trên ODB stage 42 của lượt `soc-25mhz-T042-d` bằng OpenROAD trong container ghim. Không chạy flow OpenLane, không gọi bất kỳ lệnh sửa thiết kế / đặt cell / đi dây / ghi DB nào, không sửa file ngoài `SoC/reports/m6-l2/soc-T043-G/`, không kết luận "bất khả thi", không đề xuất sửa `SoC/SPEC.md` và không commit.

---

## 1. Nguồn dữ liệu và mã băm đối chứng

| Thành phần | Đường dẫn thực tế | Dung lượng (byte) | SHA-256 / Định danh |
|---|---|---:|---|
| ODB stage 42 (chỉ đọc) | `~/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb` | 72.894.977 | `0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4` |
| Bảng vi phạm T042-d (chỉ đọc) | `~/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/violations.csv` | 833.470 | `4f1771ef6a7d55c0ef24a575ee8399d00ea0f9655c3702052ecc859046f4675e` |
| Image Docker ghim | `ghcr.io/efabless/openlane2:2.3.10` | — | `sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e` |
| Binary OpenROAD trong image | `/nix/store/zzypcxbrgw1qink1l7fwgwpbk7fvdwpg-openroad/bin/.openroad-wrapped` | — | Commit `edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6` |
| Gốc PDK (chỉ đọc) | `~/m6-pdk/sky130A` → `volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A` | — | Volare `0fe599b2afb6708d281543108caf8310912f54af` |
| Liberty SRAM macro | `libs.ref/sky130_sram_macros/lib/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib` | — | `8656384775f5...` (`bus(dout0)` dòng 147–151: `max_capacitance : 0.027559999999999998`) |
| Liberty chuẩn góc SS | `libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__ss_100C_1v60.lib` | — | `9b24f0db3967...` |
| Liberty chuẩn góc TT | `libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib` | — | `8e78e1444206...` |
| Liberty chuẩn góc FF | `libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__ff_n40C_1v95.lib` | — | `fb61d91c55a7...` |
| Tech LEF `max` / `nom` / `min` | `libs.ref/sky130_fd_sc_hd/techlef/sky130_fd_sc_hd__{max,nom,min}.tlef` | — | `14f7e9f49907...` / `5de46c6f7c2c...` / `19aaf83af18d...` |
| CSV đầu ra D3 (51 chân) | `SoC/reports/m6-l2/soc-T043-G/d3-macro-output-pins.csv` | — | `758a3ca1b4510174271977a4a05e0b0c7bc06a7bd99ef61376e3c3797eabaf8e` |

---

## 2. Phương pháp đo

### 2.1. Xác định tập 51 chân từ `violations.csv`
1. Đọc dòng tiêu đề cột của `~/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/violations.csv`:
   `check,pin,limit,actual,excess,ratio,unit,corner,cell,net,pin_class,net_group,diode_on_net,exempt,severity` (tổng 4.536 hàng dữ liệu).
2. Lọc đúng điều kiện đề giao: `check == "cap"`, `corner == "max_ss_100C_1v60"`, `net_group == "from_macro"`.
3. Kết quả lọc ra **đúng 51 hàng**, tương ứng **51 chân vật lý phân biệt** và **51 net phân biệt**, toàn bộ thuộc bus đầu ra `dout0[...]` của 10 instance `sky130_sram_2kbyte_1rw1r_32x512_8` (`limit = 0.027560 pF` trên cả 51 chân). Giữ nguyên thứ tự giảm dần theo `actual_cap_pf` từ `violations.csv` (`rank_max_ss = 1..51`).

### 2.2. Ánh xạ ODB, tọa độ chân, lớp và hình chân
1. Đơn vị cơ sở dữ liệu trong `soc_top.odb`: `dbu = 1000` (1 DBU = 0,001 µm); khuôn die `3300,0 × 3100,0 µm`, vùng core `(5,52; 10,88) – (3294,06; 3087,20) µm`.
2. Trong ODB phẳng hóa từ Verilog/DEF, tên instance mang dấu thoát ngoặc vuông (`g_bank\[7\]`), trong khi `violations.csv` dùng tên bỏ dấu thoát (`g_bank[7]`). Tra cứu theo tên bỏ `\` khớp 1–1 cả 51 instance/chân và khớp 100% tên `net` giữa ODB và `violations.csv`.
3. Master `sky130_sram_2kbyte_1rw1r_32x512_8` có kích thước `683,100 × 416,540 µm`. Mỗi chân `dout0[0..31]` có đúng **1 hình chữ nhật trên lớp `met4`** kích thước `0,380 × 1,060 µm` nằm sát biên `y = 0,000..1,060 µm` ở hệ tọa độ gốc `R0` của master:
   - Các ngân hàng `g_tensor_sram` đặt hướng **`R0`** (`N`): chân `dout0[*]` nằm sát biên **`SOUTH`** (`y = 2001,920..2002,980 µm` cho `bank[4..7]`; `y = 2559,520..2560,580 µm` cho `bank[3]`), mở thẳng xuống phía dưới.
   - Các ngân hàng `g_cpu_sram` đặt hướng **`MX`** (`FS`, lật qua trục X): chân `dout0[*]` nằm sát biên **`NORTH`** (`y = 535,160..536,220 µm` cho `bank[0,2,3]`; `y = 1092,760..1093,820 µm` cho `bank[4,7]`), mở thẳng lên phía trên.
4. Đối chứng vật lý độc lập: giải mã `dbWire` của từng net trong ODB stage 42 bằng `odb.dbWireDecoder` và kiểm tra hình chữ nhật dây lớp `met4` giao trực tiếp với hộp bao chân đã biến đổi — đạt **51/51 chân**.

### 2.3. Kiểm tra tính hợp lệ của `buf_1` và bản đồ site trống `unithd`
1. Kiểm danh sách loại trừ của PDK dùng trong T042-d:
   - `libs.tech/openlane/sky130_fd_sc_hd/no_synth.cells` (199 dòng) và `drc_exclude.cells` (53 dòng): **không chứa** `sky130_fd_sc_hd__buf_1` và **không chứa** `sky130_fd_sc_hd__buf_2` (trong khi `inv_1` và `clkbuf_*` nằm trong `no_synth.cells`, còn `buf_16` nằm trong `drc_exclude.cells`). Do đó `sky130_fd_sc_hd__buf_1` là bộ đệm hợp lệ nhỏ nhất về diện tích của thư viện chuẩn.
2. Hình học `sky130_fd_sc_hd__buf_1` trong ODB/LEF:
   - Kích thước: rộng `1,380 µm` = **3 site `unithd`** (`3 × 0,460 µm`), cao `2,720 µm` = **1 hàng chuẩn**, diện tích `3,7536 µm²`.
   - Chân vào `buf_1/A`: 1 hình chữ nhật trên lớp **`li1`** tại `[0,105; 0,985] – [0,445; 1,355] µm` (kích thước `0,340 × 0,370 µm`) ở hướng `R0`. Trong hàng hướng `R0`, cell đặt hợp lệ ở `R0` hoặc lật ngang `MY`; trong hàng hướng `MX`, cell đặt hợp lệ ở `MX` hoặc `R180` để khớp ray nguồn `VPWR`/`VGND`.
3. Bản đồ chiếm chỗ trên ODB stage 42 (trước bước chèn filler stage 50):
   - Toàn chip có `3.707` đoạn hàng `dbRow` (đã cắt quanh 16 macro SRAM và halo đặt cell; `block.getBlockages() = 0`, `block.getObstructions() = 0`, `DPL_CELL_PADDING = 0`, `GPL_CELL_PADDING = 0`).
   - Tổng số instance trong ODB stage 42 là `117.957` (`0` instance chưa đặt): `16` macro SRAM (`FIRM`), `81.085` endcap/welltap (`7.414 decap_3` + `73.671 tapvpwrvgnd_1`, trạng thái `LOCKED`), `36.856` cell chuẩn + `diode_2` (`PLACED`, trong đó có `2.499` diode).
   - Tổng số site `unithd`: `4.146.815` site; đang trống: `3.795.962` site (**91,54%**), tạo thành **`3.607.223` vị trí 3-site liên tiếp hợp lệ cho `buf_1`** (và `3.516.759` vị trí 4-site cho `buf_2`).
4. Hai chuẩn đo khoảng cách tới site trống `buf_1` được ghi đồng thời trong CSV để tránh nhập nhằng:
   - `nearest_buf1_*` (`dist_to_buf1_site_euclid_um`, `dist_to_buf1_site_manhattan_um`, `wire_to_nearest_site_manhattan_um`): ô 3-site trống có khoảng cách hộp–hộp **Euclid** ngắn nhất từ hình chân macro tới biên cell `buf_1`.
   - `shortest_wire_buf1_*` (`dist_to_shortest_wire_site_manhattan_um`, `min_wire_dx_um`, `min_wire_dy_um`, `min_wire_manhattan_um`): ô 3-site trống và hướng lật hợp lệ cho chiều dài dây **Manhattan chân–chân** (`dout0[k]` tới `buf_1/A`) ngắn nhất toàn cục. Hai vị trí này **trùng khít trên 40/51 chân**; trên 11/51 chân còn lại, lùi sang hàng kế tiếp (`+2,720 µm` theo trục Y) cho phép đặt `buf_1/A` thẳng hàng theo trục X (`dx = 0,000 µm`) nên tổng chiều dài dây Manhattan ngắn hơn từ `0,2` tới `2,8 µm` so với ô gần nhất theo Euclid.

### 2.4. Vật cản kim loại, khoảng trống quanh chân và chiều dài dây hình học ngắn nhất
1. **Vật cản nội bộ macro (`LEF OBS`)**:
   - Trong master SRAM (`683,100 × 416,540 µm`), `OBS` của `met1`, `met2`, `met3`, `met4` đều lùi vào `0,620 µm` tính từ biên ngoài macro (`[0,620; 0,620] – [682,480; 415,920] µm`), và **không có `OBS` trên `met5`**.
   - Do chân `dout0[k]` (`met4`, dài `1,060 µm` từ biên `0,000` tới `1,060 µm`) vươn ra sát mép macro, phần ngoài dài **`0,620 µm`** của mọi chân hoàn toàn không chồng lấp `OBS` trên bất kỳ lớp `met1..met5` nào; phần trong `0,440 µm` chồng trên vùng có `OBS` của `met1,met2,met3` nhưng có hốc khoét trên `met4` với khoảng cách tới `OBS` `met4` gần nhất đúng bằng **`0,600 µm`** trên cả 51/51 chân (lớn hơn chuẩn spacing `met4` `0,300 µm`). Phía đi thẳng từ biên macro ra hành lang halo có **`0` vật cản `OBS` macro** trên cả 51/51 chân.
2. **Lưới nguồn PDN (`vccd1`/`vssd1`)**:
   - Lưới nguồn đặc biệt gồm `3.692` ray ngang `met1` (rộng `0,480 µm` dọc biên trên/dưới hàng chuẩn), `228` strap dọc `met4` (rộng `1,600 µm`, bước `153,600 µm`), `42` strap ngang `met5`, và `14.053` chồng via + pad `1,600 × 0,480 µm` trên `met2`/`met3` tại giao điểm strap `met4` với ray `met1` của hàng chuẩn.
   - Các strap dọc `met4` đã được cắt lùi cách biên macro `> 10,20 µm` (`FP_PDN_VERTICAL_HALO = 10 µm`): khoảng cách từ chân `dout0[k]` tới strap `met4` PDN gần nhất trên toàn bộ 51 chân đạt từ **`10,202 µm` đến `74,696 µm`** (trung bình `38,112 µm`). Khe halo giữa biên macro và hàng chuẩn đầu tiên (`10,500 µm` ở các macro `g_cpu_sram`, `10,880 µm` ở các macro `g_tensor_sram`) hoàn toàn trống PDN trên các lớp `met1..met4`.
3. **Dây tín hiệu khác ở ODB stage 42**:
   - Đo khoảng cách hộp–hộp trên `met4` từ chân `dout0[k]` tới dây `met4` của mọi net tín hiệu khác (`other_sig_met4_clear_um`: đạt `0,340–11,900 µm`, đều thỏa chuẩn spacing `0,300 µm`) và số net tín hiệu khác đi qua cửa sổ thoát chân rộng `±2,0 µm` × `5,0 µm` ra phía hành lang (`exit_win_other_nets_cnt`: từ `0` tới `15` net).
4. **Chiều dài dây ngắn nhất theo hình học (`min_wire_manhattan_um`, `min_wire_obs_free_um`)**:
   - Đoạn nối hợp lệ từ `dout0[k]` (`met4`) tới `buf_1/A` (`li1`, nằm ở giữa chiều cao hàng chuẩn `[0,985..1,735] µm`, cách ray `met1` biên hàng ít nhất `0,745 µm`) đi dọc trên `met4` qua khe halo (`dy`), rẽ ngang trên `met3` (`dx`), và hạ qua chồng via `via3 → met3 → via2 → met2 → via → met1 → mcon → li1`. Do `pdn_met4_clear_um ≥ 10,202 µm` trên mọi chân, không chân nào bị chặn lối thoát `met4` tại mép macro (`min_wire_obs_free_um == min_wire_manhattan_um` trên 51/51 chân).

### 2.5. Tra thông số điện dung từ Liberty và TLEF trong `~/m6-pdk`
1. **Điện dung vào `Cin` của bộ đệm từ Liberty `sky130_fd_sc_hd`**:

   | Cell / chân | `tt_025C_1v80` (`cap` / `rise` / `fall`, pF) | `ss_100C_1v60` (`cap` / `rise` / `fall`, pF) | `ff_n40C_1v95` (`cap` / `rise` / `fall`, pF) | Max `rise/fall` qua 3 PVT (pF) |
   |---|---|---|---|---:|
   | `sky130_fd_sc_hd__buf_1/A` | `0,002103` / `0,002191` / `0,002015` | `0,002061` / `0,002125` / `0,001996` | `0,002164` / `0,002258` / `0,002070` | **`0,002258`** |
   | `sky130_fd_sc_hd__buf_2/A` (đối chiếu) | `0,001727` / `0,001807` / `0,001647` | `0,001689` / `0,001753` / `0,001625` | `0,001799` / `0,001878` / `0,001719` | **`0,001878`** |

2. **Điện dung dây theo đơn vị chiều dài từ TLEF (`sky130_fd_sc_hd__{max,nom,min}.tlef`)**:
   - Đã kiểm tra trực tiếp cả ba file `max.tlef`, `nom.tlef`, `min.tlef`: các tham số điện dung (`CAPACITANCE CPERSQDIST` và `EDGECAPACITANCE`) **giống hệt nhau ở cả ba góc TLEF** (chỉ `RESISTANCE` đổi theo góc); các lớp cắt (`mcon`, `via`, `via2`, `via3`, `via4`) không khai báo `CAPACITANCE` trong TLEF.
   - Với bề rộng dây chuẩn `w`, điện dung mỗi µm theo TLEF là $c_{\text{TLEF}} = w \cdot C_{\text{area}} + 2 \cdot C_{\text{edge}}$:
     - `li1` (VERTICAL, `w = 0,17 µm`, min-area `0,0561 µm²`): `8,7681722e-5 pF/µm`
     - `met1` (HORIZONTAL, `w = 0,14 µm`, min-area `0,0830 µm²` → dài tối thiểu `0,595 µm`): `8,4742976e-5 pF/µm`
     - `met2` (VERTICAL, `w = 0,14 µm`, min-area `0,0676 µm²` → dài tối thiểu `0,485 µm`): `7,7889922e-5 pF/µm`
     - `met3` (HORIZONTAL, `w = 0,30 µm`, min-area `0,2400 µm²` → dài tối thiểu `0,800 µm`): `8,5689870e-5 pF/µm`
     - `met4` (VERTICAL, `w = 0,30 µm`, min-area `0,2400 µm²` → dài tối thiểu `0,800 µm`): `7,5876611e-5 pF/µm`
3. **Ba mức cộng `Cin(buf_1) + C_wire` ghi trong CSV cho từng chân**:
   - `wire_cap_tlef_geom_pf` $= \Delta x \cdot c_{\text{met3}} + \max(\Delta y,\, 0{,}800) \cdot c_{\text{met4}}$.
   - `wire_cap_tlef_stack_pf` $= \max(\Delta x,\, 0{,}800) \cdot c_{\text{met3}} + \max(\Delta y,\, 0{,}800) \cdot c_{\text{met4}} + 0{,}485 \cdot c_{\text{met2}} + 0{,}595 \cdot c_{\text{met1}}$ (cộng thêm các đoạn pad diện tích tối thiểu bắt buộc trên mọi lớp trung gian của chồng via `met4 → met3 → met2 → met1 → li1`, tức cộng thêm `~0,000157 pF`).
   - Ba cột tổng điện dung tương ứng:
     1. `total_cap_ss_nom_tlef_pf` $= 0{,}002061 + \text{wire\_cap\_tlef\_geom\_pf}$ (`capacitance` danh định góc SS + dây hình học TLEF).
     2. `total_cap_ss_rise_tlef_pf` $= 0{,}002125 + \text{wire\_cap\_tlef\_geom\_pf}$ (`rise_capacitance` lớn nhất ở góc `ss_100C_1v60` + dây hình học TLEF).
     3. `total_cap_3pvt_stack_pf` $= 0{,}002258 + \text{wire\_cap\_tlef\_stack\_pf}$ (cận trên bảo thủ qua 3 PVT + dây kèm pad min-area chồng via TLEF).

---

## 3. Lệnh đã chạy

1. Kiểm tra file nguồn trước khi đo:
   ```bash
   ls -la /home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/violations.csv
   ```
2. Chạy OpenROAD chỉ đọc trong Docker (image ghim đúng digest, `--rm --pull=never --network=none`, mọi thư mục nguồn gắn `:ro`, chỉ thư mục đầu ra `SoC/reports/m6-l2/soc-T043-G` gắn ghi được):
   ```bash
   docker run --rm --pull=never --network=none --user 1000:1000 \
     -v /home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt:/odb_src:ro \
     -v /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d:/vio_src:ro \
     -v /home/quanpham071204/m6-pdk:/pdk:ro \
     -v /home/quanpham071204/.gemini/antigravity-cli/brain/6e79a734-add2-45f2-a56c-6f89ad6dd6d1/scratch:/scripts:ro \
     -v /home/quanpham071204/soc-teleport-G/SoC/reports/m6-l2/soc-T043-G:/out \
     --entrypoint openroad \
     ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e \
     -no_init -exit -python /scripts/run_d3_measure.py
   ```
3. Kiểm chéo độc lập hình học và số học 51 hàng của `d3-macro-output-pins.csv` bằng Python chuẩn ngoài container:
   ```bash
   python3 /home/quanpham071204/.gemini/antigravity-cli/brain/6e79a734-add2-45f2-a56c-6f89ad6dd6d1/scratch/verify_d3_csv.py
   ```

---

## 4. Kết quả tóm tắt bằng số (51 chân)

### 4.1. Bảng thống kê toàn tập 51 chân

| Đại lượng đo trên 51 chân (`max_ss_100C_1v60`) | Nhỏ nhất | Trung bình | Lớn nhất | Đơn vị |
|---|---:|---:|---:|---|
| Giới hạn điện dung thư viện (`limit_cap_pf`) | `0,027560` | `0,027560` | `0,027560` | pF |
| Điện dung thực tế hiện tại (`actual_cap_pf`) | `0,027650` | `0,033088` | `0,043649` | pF |
| Mức vượt giới hạn hiện tại (`excess_cap_pf`) | `0,000090` | `0,005528` | `0,016089` | pF |
| Khoảng cách Manhattan tới tải chức năng hiện tại (`stage42_func_load_manhattan_um`) | `95,650` | `142,018` | `165,160` | µm |
| Chiều dài dây chi tiết hiện tại ở stage 42 (`stage42_routed_wire_um`) | `107,620` | `146,235` | `186,520` | µm |
| Khe halo từ mép macro tới `dbRow` đối diện (`halo_to_row_gap_um`) | `10,500` | `10,679` | `10,880` | µm |
| Khoảng cách Euclid tới ô 3-site trống gần nhất cho `buf_1` (`dist_to_buf1_site_euclid_um`) | `10,500` | `11,348` | `13,729` | µm |
| Khoảng cách Manhattan hộp–hộp tới ô 3-site có dây ngắn nhất (`dist_to_shortest_wire_site_manhattan_um`) | `10,500` | `12,079` | `16,320` | µm |
| Khoảng hở `met4` tới `OBS` nội bộ macro (`macro_obs_met4_clear_um`) | `0,600` | `0,600` | `0,600` | µm |
| Khoảng hở `met4` tới strap PDN gần nhất (`pdn_met4_clear_um`) | `10,202` | `38,112` | `74,696` | µm |
| Khoảng hở `met4` tới dây tín hiệu khác gần nhất (`other_sig_met4_clear_um`) | `0,340` | `5,442` | `11,900` | µm |
| Chiều dài dây hình học ngắn nhất `dout0` → `buf_1/A` (`min_wire_obs_free_um`) | `11,485` | `13,309` | `17,305` | µm |
| Điện dung dây hình học theo TLEF (`wire_cap_tlef_geom_pf`) | `0,000871` | `0,001015` | `0,001313` | pF |
| Điện dung dây kèm pad chồng via theo TLEF (`wire_cap_tlef_stack_pf`) | `0,001028` | `0,001155` | `0,001470` | pF |
| Tổng `Cin(buf_1, SS nom) + C_wire_geom` (`total_cap_ss_nom_tlef_pf`) | `0,002932` | `0,003076` | `0,003374` | pF |
| Tổng `Cin(buf_1, SS rise) + C_wire_geom` (`total_cap_ss_rise_tlef_pf`) | `0,002996` | `0,003140` | `0,003438` | pF |
| Tổng bảo thủ `Cin(buf_1, max 3-PVT) + C_wire_stack` (`total_cap_3pvt_stack_pf`) | `0,003286` | `0,003413` | `0,003728` | pF |
| Khoảng dư `limit - total_cap_ss_rise_tlef_pf` (`margin_ss_rise_to_limit_pf`) | `+0,024122` | `+0,024420` | `+0,024564` | pF |
| Tỷ số `total_cap_ss_rise_tlef_pf / limit` (`total_ss_rise_to_limit_ratio`) | `0,108724` | `0,113926` | `0,124748` | lần |
| Tỷ số bảo thủ `total_cap_3pvt_stack_pf / limit` (`total_3pvt_stack_to_limit_ratio`) | `0,119238` | `0,123855` | `0,135261` | lần |

### 4.2. Phân bố theo từng instance macro SRAM

| Instance macro | Số chân | Hướng / Cạnh thoát | Khe halo (µm) | Euclid tới site `buf_1` (µm) | Dây ngắn nhất `dout0` → `buf_1/A` (µm) | Tổng `Cin(SS rise) + C_wire` (pF) | Dây đã đi hiện tại ở stage 42 (µm) |
|---|---:|---|---:|---|---|---|---:|
| `g_cpu_sram.u_cpu_ram.g_bank[0].u_macro` | 6 | `MX` / `NORTH` | `10,500` | `10,500 – 10,500` | `11,865 – 11,865` | `0,003025 – 0,003025` | `142,58 – 164,08` |
| `g_cpu_sram.u_cpu_ram.g_bank[2].u_macro` | 2 | `MX` / `NORTH` | `10,500` | `10,500 – 10,500` | `11,865 – 11,865` | `0,003025 – 0,003025` | `150,00 – 152,28` |
| `g_cpu_sram.u_cpu_ram.g_bank[3].u_macro` | 5 | `MX` / `NORTH` | `10,500` | `10,500 – 10,507` | `11,865 – 12,350` | `0,003025 – 0,003067` | `138,02 – 156,98` |
| `g_cpu_sram.u_cpu_ram.g_bank[4].u_macro` | 10 | `MX` / `NORTH` | `10,500` | `10,500 – 13,104` | `11,485 – 15,950` | `0,002996 – 0,003349` | `115,58 – 127,90` |
| `g_cpu_sram.u_cpu_ram.g_bank[7].u_macro` | 4 | `MX` / `NORTH` | `10,500` | `10,500 – 13,222` | `11,485 – 16,110` | `0,002996 – 0,003393` | `135,60 – 138,96` |
| `g_tensor_sram.u_tensor_ram.g_bank[3].u_macro` | 3 | `R0` / `SOUTH` | `10,880` | `10,880 – 10,880` | `12,245 – 12,245` | `0,003054 – 0,003054` | `162,88 – 166,98` |
| `g_tensor_sram.u_tensor_ram.g_bank[4].u_macro` | 8 | `R0` / `SOUTH` | `10,880` | `10,880 – 13,729` | `11,865 – 16,950` | `0,003025 – 0,003431` | `123,60 – 166,58` |
| `g_tensor_sram.u_tensor_ram.g_bank[5].u_macro` | 3 | `R0` / `SOUTH` | `10,880` | `10,880 – 11,828` | `11,920 – 16,610` | `0,003030 – 0,003432` | `107,62 – 157,62` |
| `g_tensor_sram.u_tensor_ram.g_bank[6].u_macro` | 4 | `R0` / `SOUTH` | `10,880` | `10,880 – 13,643` | `11,865 – 17,305` | `0,003025 – 0,003438` | `141,20 – 166,04` |
| `g_tensor_sram.u_tensor_ram.g_bank[7].u_macro` | 6 | `R0` / `SOUTH` | `10,880` | `10,880 – 13,600` | `11,865 – 14,965` | `0,003025 – 0,003260` | `154,20 – 186,52` |

### 4.3. Kết luận bằng số theo từng chân và nhận xét vật lý từ ODB
1. **So với giới hạn `0,027560 pF` trên từng chân (chi tiết đủ 51 hàng trong `d3-macro-output-pins.csv`)**:
   - **0/51 chân** vượt giới hạn `0,027560 pF` khi đặt `sky130_fd_sc_hd__buf_1` tại site trống hợp lệ gần nhất và tính tổng `Cin + C_wire` theo Liberty/TLEF:
     - Theo `Cin` góc `ss_100C_1v60` (`rise_capacitance = 0,002125 pF`) cộng dây hình học TLEF: giá trị lớn nhất trong 51 chân là **`0,003438 pF`** (tại `g_tensor_sram.u_tensor_ram.g_bank[6].u_macro/dout0[30]`, hàng 23 CSV, dây `17,305 µm`), bằng **`12,47%`** giới hạn `0,027560 pF`, còn dư **`+0,024122 pF`**. Giá trị nhỏ nhất là **`0,002996 pF`** (`10,87%` giới hạn, còn dư **`+0,024564 pF`**).
     - Ngay cả với cận trên bảo thủ (`Cin = 0,002258 pF` lớn nhất qua cả 3 PVT + `wire_cap_tlef_stack_pf` đã cộng đủ pad min-area trên các lớp trung gian): cả 51/51 chân nằm trong khoảng **`0,003286 – 0,003728 pF`** (`11,92% – 13,53%` giới hạn, còn dư **`+0,023832` tới `+0,024274 pF`**). Nếu thay `buf_1` bằng `buf_2` (rộng 4 site = `1,840 µm`, `Cin` nhỏ hơn khoảng `0,000372 pF`), tổng điện dung còn thấp hơn nữa.
   - Hai trường hợp cục bộ đáng lưu ý về mật độ/PDN đều đã được định lượng trong CSV:
     - Tại `g_tensor_sram.u_tensor_ram.g_bank[6].u_macro/dout0[4]` (hàng 4 CSV): hàng chuẩn sát nhất `ROW_727` (`y = 1988,320 µm`) có mật độ cell cục bộ cao nên cửa sổ `±20 µm` chỉ còn 3 site trống rời rạc (`0` ô 3-site liên tiếp), nhưng ngay hàng kế tiếp `ROW_726` (`y = 1985,600 µm`, cách chân `13,600 µm`) có ô 3-site trống thẳng hàng (`dx = 0,000 µm`, dây `14,965 µm`, tổng `0,003260 pF`).
     - Tại 2 chân `g_cpu_sram.u_cpu_ram.g_bank[4].u_macro/dout0[5]` (hàng 31 CSV) và `g_tensor_sram.u_tensor_ram.g_bank[4].u_macro/dout0[18]` (hàng 41 CSV): hộp bao hành lang mở rộng chạm 1 đầu mút strap dọc `met4` PDN (bắt đầu cách chân `10,990 µm` và `10,247 µm`, tức nằm ở mép hàng chuẩn phía sau khe halo). Ngay cả khi bộ đi dây chi tiết né ngang qua bề rộng `1,600 µm` của chồng via strap–rail (`+2,2 µm` dây), điện dung tăng thêm theo TLEF chỉ khoảng `0,00019 pF`, tổng vẫn dưới `0,0035 pF`.
2. **Nguyên nhân số học làm 51 chân hiện vi phạm trong T042-d (đo trực tiếp từ ODB stage 42)**:
   - Trên ODB stage 42, **cả 51/51 net** đều đang lái đúng 1 tải chức năng là bộ đệm chia dây dài **`wire*`** thuộc cell `sky130_fd_sc_hd__clkbuf_2/A` (cộng `1× sky130_fd_sc_hd__diode_2/DIODE` trên 49/51 net; 2 net hàng 36 và 51 không có diode), đặt ở khoảng cách Manhattan **`95,650 – 165,160 µm`** (trung bình **`142,018 µm`**), với tổng chiều dài dây chi tiết **`107,620 – 186,520 µm`** (trung bình **`146,235 µm`**, xấp xỉ một nửa ngưỡng `GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH = 300 µm`).
   - Trừ `Cin` của `clkbuf_2/A` (`0,002273 pF` SS rise) và `diode_2` (`0,001007 pF` SS rise) khỏi `actual_cap_pf` của STA cuối, hệ số điện dung dây thực tế do OpenRCX trích xuất ở góc `max` trên 51 net này đạt **`0,000148 – 0,000262 pF/µm`** (trung bình **`0,000205 pF/µm`**), cao gấp **~2,4–2,7 lần** hệ số TLEF (`0,000076 – 0,000086 pF/µm`). Ở bước sửa sau GRT, ước lượng ký sinh theo GRT/TLEF cho đoạn dây `~146 µm` chỉ ra khoảng `0,0022 + 146 × 0,000080 ≈ 0,0139 pF < 0,016536 pF` (ngưỡng `0,027560 pF` trừ biên `40%`), nên bộ sửa dừng sau khi tách dây ở `~146 µm` mà không chèn đệm sát mép macro; tới khi thêm diode hậu DRT và trích RC bằng OpenRCX góc `max`, tổng tải vượt `0,027560 pF`.
   - Đối chiếu tham khảo: ngay cả nếu nhân chiều dài dây ngắn nhất (`11,485 – 17,305 µm`) với hệ số OpenRCX thực nghiệm lớn nhất quan sát được trên 51 net (`0,000262 pF/µm`), `Cin(buf_1) + L_min × 0,000262` vẫn nằm trong khoảng **`0,005136 – 0,006661 pF`** (nhỏ hơn `0,027560 pF` trên cả 51/51 chân). Đây chỉ là phép nhân tham khảo, không thay cho trích xuất OpenRCX thật sau khi đi dây.
3. **Lỗi kỹ thuật gặp khi truy vấn API Python OpenDB và cách xử lý (ghi nhận để cập nhật sổ)**:
   - Tên instance trong ODB mang ký tự thoát `\` trước `[`/`]` (`g_bank\[7\]`), khác chuỗi trong `violations.csv` (`g_bank[7]`): chuẩn hóa khóa tra cứu bằng `.replace("\\", "")` và đối chiếu ngược lại tên `net` + vị trí chạm dây `dbWire`.
   - SWIG Python của OpenROAD `edf00dff` không bọc lớp `odb.dbWireShapeItr`, `dbITerm` không có `.getId()`, và `dbWireDecoder.getRect()` không áp typemap trả tuple: chuyển sang giải mã trực tiếp cây dây bằng `odb.dbWireDecoder` (`PATH`/`JUNCTION`/`POINT`/`POINT_EXT`/`VIA`/`TECH_VIA` cùng `getBoxes()` của via), đối chiếu khóa `(inst.getName(), mterm.getName())`, chạy sạch mã thoát `0`.

---

## 5. Đã kiểm và Chưa kiểm

### Đã kiểm
- Đọc đầy đủ `AI/AGENTS.md`, quyết định D3 trong `AI/T043-DE.md` và mục D3 trong `AI/T043-RASOAT-DE.md`.
- Kiểm dung lượng và SHA-256 của `42-soc-repairantennaspostdrt/soc_top.odb` (`0ff64527...`) và `attempt-d/violations.csv` (`4f1771ef...`).
- Kiểm tiêu đề cột của `violations.csv` trước khi lọc; xác nhận tập `(check="cap", corner="max_ss_100C_1v60", net_group="from_macro")` có đúng **51 hàng / 51 chân / 51 net**.
- Tra trực tiếp Liberty (`tt`, `ss`, `ff` của `sky130_fd_sc_hd` và Liberty TT của SRAM macro), cả ba TLEF (`max`, `nom`, `min`), `no_synth.cells` và `drc_exclude.cells` trong `~/m6-pdk`.
- Chạy OpenROAD chỉ trong Docker đúng image digest ghim với `--rm --pull=never --network=none`, toàn bộ thư mục nguồn gắn `:ro`, chỉ thư mục đầu ra `SoC/reports/m6-l2/soc-T043-G/` gắn ghi được; không sửa bất kỳ file nào ngoài thư mục đầu ra.
- Xác minh trên ODB stage 42 cho đủ 51 chân: vị trí và hình chữ nhật chân trên `met4` (đối chiếu dây `dbWire` chạm trực tiếp chân trên 51/51 net), bản đồ site `unithd` trống trên 3.707 hàng chuẩn, vật cản `OBS` nội bộ macro, lưới nguồn PDN `met1..met5`, dây tín hiệu lân cận, chiều dài dây hình học ngắn nhất và tổng `Cin(buf_1) + C_wire` so với `0,027560 pF`; kiểm chéo độc lập lại toàn bộ 51 hàng của `d3-macro-output-pins.csv`.

### Chưa kiểm
- Chưa thực hiện chèn `buf_1` (ECO hay `repair_design`), chưa chạy `detailed_placement`, `check_placement`, `detailed_route`, hay vòng sửa antenna hậu DRT trên thiết kế thật (đúng giới hạn chỉ đọc của nhiệm vụ D3).
- Chưa trích xuất ký sinh thực bằng OpenRCX (`rules.openrcx.sky130A.{min,nom,max}.calibre`) và chưa chạy STA 9 góc trên tuyến dây ngắn mới sau khi đặt `buf_1` và đi dây chi tiết (số điện dung dây chính thức trong bảng D3 là số tính từ TLEF theo đúng đề bài, chưa gồm coupling thực tế của tuyến mới và ảnh hưởng của cell filler ở stage 50).
- Chưa kiểm tra tác động của việc chèn bộ đệm sát đầu ra macro lên setup/hold slack toàn thiết kế ở cả 9 góc (nền T042-d đang có `holdmin = +0,030384362552664818 ns` tại `max_ff_n40C_1v95`), routing DRC và antenna sau khi đi dây lại.
