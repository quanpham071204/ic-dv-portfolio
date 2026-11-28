# T044-H1: sửa slew/cap trên dây chi tiết nhưng giữ nguyên cell hai đầu (M6 Level 2, cả SoC) — bản 1

Người viết đề bản 1: phiên `agy` hướng H1 (Gemini Carbon 4 High), ngày 2026-11-18.
Bằng chứng chẩn đoán chỉ đọc trên ODB và mã máy OpenROAD đi kèm đề này nằm tại
`SoC/reports/m6-l2/soc-T044-H1/probe1-probe2-diagnosis.json` và `README.md`.
**Bản 1 chưa được duyệt và không phải lệnh khởi chạy T044-H1.** Đề này phải qua
một phiên độc lập rà chéo vào `AI/T044-H1-RASOAT-DE.md` và có chữ **"DUYỆT"**
của Claude trước khi chạy bất kỳ lượt flow OpenLane đầy đủ nào. Ở bước viết và
rà đề chỉ đọc tài liệu, thư viện, ODB và binary trong container chỉ đọc; không
chạy flow OpenLane, không chạy probe sửa/place/route, không commit, không push
và không sửa file ngoài phạm vi được giao.

**Hai điểm kỹ thuật đã tra binary/nguồn, ghi rõ để phiên rà đề và Claude chốt trước khi chạy:**

- **Điểm chờ chốt P1 (khóa trạng thái đặt chỗ `FIRM` cho cell cũ khi legalize):**
  mã máy `dpl::Opendp::updateDbInstLocations` (`0x2a9f530..0x2a9f64d`) ghi đè
  hướng (`dbInst::setOrient`) của **mọi** cell có `dbPlacementStatus == PLACED`
  về hướng mặc định của hàng (`R0`/`MX`) bất kể giá trị `-max_displacement` hay
  cờ `set_dont_touch`, làm lật `17.467` cell gương ngang (`MY`/`R180`) và gây nổ
  `DRT-0218` trong `soc-T043-probe2`. Bản thân `grt::RepairAntennas` của C++
  (`0x29fbc10+0x234`) và các script chuẩn của OpenLane trong image ghim
  (`scripts/openroad/insert_buffer.tcl:80,106`, `scripts/odbpy/placers.py:109–111`)
  đều dùng phương thức đối tượng OpenDB chuẩn `[$inst setPlacementStatus FIRM]`
  trước khi legalize cell mới rồi trả về `PLACED`. Đề H1 dùng đúng thao tác trạng
  thái đặt chỗ OpenDB này (không gọi `rsz::repair_net_cmd` hay tạo cell/nối chân
  ECO nội bộ); đề nghị phiên rà và Claude xác nhận rõ điều này nằm trong phạm vi
  hợp lệ của điều 5 `AI/T044-YEUCAU.md`.
- **Điểm chờ chốt P2 (khởi tạo `FastRouteCore` sạch với `routes_` rỗng trước
  `global_route -start_incremental -allow_congestion`):** mã máy cho thấy gọi
  `global_route -start_incremental` một mình không khởi tạo lưới `FastRouteCore`
  (`0x29cd820+0x2d5`), còn gọi `estimate_parasitics -global_routing` sẽ nạp toàn
  bộ `34.998` guide 3D của DRT qua `loadGuidesFromDB` (`>1.000` cảnh báo
  `GRT-0026`, đẩy `has2Doverflow() = true` gây `GRT-0232` trong `probe1`, và làm
  `saveGuides` ghi đè guide của cả net bảo vệ). Ngược lại, gọi lệnh công khai
  `repair_antennas <diode> -iterations 1 -ratio_margin 0` trên ODB stage 42 (vốn
  đã có `0` lỗi antenna) sẽ gọi `GlobalRouter::initFastRoute` (`0x29d121b`), xóa
  sạch `routes_` khi `0` vi phạm và không đụng tới bất kỳ cell/net/wire/guide nào;
  tiếp đó cặp lệnh công khai `global_route -start_incremental -allow_congestion` /
  `global_route -end_incremental -allow_congestion` chỉ xóa `dbWire` cũ và sinh
  guide mới cho đúng `M + K` net bẩn mà không kích hoạt vòng `detailedPlacement`
  30 bước hay lỗi `GRT-0232` (`0x29cdfe0+0x616`). Đề nghị phiên rà kiểm tra lại
  chuỗi lệnh công khai này trên binary ghim trước khi Claude duyệt.

Đọc trước: `AI/AGENTS.md`, `AI/T044-YEUCAU.md`, `AI/T043-YEUCAU.md`,
`AI/T042-DE.md`, `AI/T042-BAOCAO.md`, `AI/T043-DE.md`, `AI/T043-BAOCAO.md`,
`AI/T043-RASOAT.md` (đặc biệt mục “Rà độc lập probe2 theo D4”),
`SoC/reports/m6-l2/soc-T043-G/d3-notes.md`, tiêu chí 10 của `SoC/SPEC.md`,
L52–L59 trong `SoC/SO-TAY-HOC.md`, các mục T042 và T043 trong
`SoC/openlane/soc/EXPERIMENTS.md`. Đọc thêm `SoC/openlane/soc/config-T042-d.json`,
`flow_t040.py`, `flow_t043.py`, `repair_antennas_post_drt.tcl`,
`repair_electrical_t043.tcl`, `repair_electrical_t043_probe2.tcl` và bằng chứng
chẩn đoán tại `SoC/reports/m6-l2/soc-T044-H1/probe1-probe2-diagnosis.json`.

## Vấn đề, phạm vi thu hẹp của H1 và nền T042-d

Mục tiêu chung của đợt T044 là tiếp tục M6 Level 2 của `soc_top` ở 25 MHz (chu kỳ
40 ns) tới khi đạt tiêu chí `(e)` của mục 10 trong `SoC/SPEC.md` (0 chân vi phạm
max slew ngoài 208 chân ngoại lệ và 0 chân vi phạm max capacitance ở đủ chín góc),
đồng thời giữ trọn `(a)`–`(d)`. Ba hướng chạy song song, mỗi hướng chỉ đổi đúng
**một cơ chế**: **H1** sửa điện trên dây chi tiết bằng chèn đệm dọc dây nhưng giữ
nguyên cell hai đầu; **H2** kiểm chứng và giảm tải diode antenna; **H3** xử lý
nhóm nhỏ gồm 51 chân ra macro SRAM và 5 nhánh clock.

Nền bắt buộc của H1 là **`soc-25mhz-T042-d`** (nguồn tại
`SoC/reports/m6-l2/soc-T042/selected.json`, `selected-corners.csv`, `attempt-d/`
và `SoC/reports/m6-l2/soc-T043/baseline/`). Ở nền `T042-d`: antenna cuối 0 net /
0 pin, routing DRC 0, KLayout DRC 0 (248 mục rule trong XML, 0 vi phạm), LVS khớp
duy nhất (0 khác biệt); Magic DRC ngoài 16 macro trên chính GDS `T042-d` **chưa
kiểm**. Tổng diode trong DB cuối là `2.499`, tổng buffer `__buf_*`/`__clkbuf_*` là
`9.304`. ODB sau sửa antenna stage 42 (`42-soc-repairantennaspostdrt/soc_top.odb`)
có SHA-256 `0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4`;
ODB cuối trước RCX/STA stage 51 (`51-odb-cellfrequencytables/soc_top.odb`) có
SHA-256 `b153190a283e1837a6006ef52ed7318b37b0be125fda02faa0dbfc3635fd3200`.

| Góc | Slew thô | Slew ngoài ngoại lệ | Cap | Setup slack (ns) | Hold slack (ns) |
|---|---:|---:|---:|---:|---:|
| `nom_tt_025C_1v80` | 210 | 2 | 228 | +11,834249471 | +0,223063574 |
| `nom_ss_100C_1v60` | 455 | 247 | 229 | +5,288242882 | +0,707657064 |
| `nom_ff_n40C_1v95` | 208 | 0 | 226 | +14,631578141 | +0,041751492 |
| `min_tt_025C_1v80` | 208 | 0 | 116 | +12,119859237 | +0,231463077 |
| `min_ss_100C_1v60` | 382 | 174 | 118 | +5,784802134 | +0,732031789 |
| `min_ff_n40C_1v95` | 208 | 0 | 114 | +14,881303722 | +0,051286532 |
| `max_tt_025C_1v80` | 218 | 10 | 283 | +11,640466698 | +0,207313950 |
| `max_ss_100C_1v60` | 559 | 351 | 284 | +4,992063793 | +0,685482357 |
| `max_ff_n40C_1v95` | 208 | 0 | 282 | +14,402598632 | +0,030384363 |

Giá trị đầy đủ để xét dấu timing của nền `T042-d`: `setupmin = +4,99206379252862 ns`
tại `max_ss_100C_1v60` và `holdmin = +0,030384362552664818 ns` tại `max_ff_n40C_1v95`.

**Thu hẹp phạm vi mục tiêu của H1 bằng số đã tra nguồn:** hợp vi phạm ngoài ngoại
lệ trên cả chín góc của `T042-d` gồm `324` net. Trong đó có `4` net clock (`1`
chân slew ở `net6044` vào `clk0` của CPU SRAM bank 5 và `4` chân cap nhánh clock)
cùng `51` net đầu ra macro SRAM (`dout0` giới hạn `0,02756 pF`) thuộc phạm vi
riêng của **H3**, nơi `repair_design` công khai hoặc bỏ qua mạng clock
(`RepairDesign.cc:207–210`), hoặc đặt đệm bằng cây Steiner ước lượng không bảo đảm
khoảng cách `10–16 µm` sát chân macro. Loại `4 + 51 = 55` net của H3 còn lại đúng
**`269` net dữ liệu do standard cell lái** (`40` net chỉ lỗi slew, `162` net chỉ
lỗi cap, `67` net lỗi cả hai; theo nhóm gồm `144` net `other` và `125` net
`to_macro`; tại `max_ss_100C_1v60` chiếm **`350/351` chân slew** trên `107/108`
net và **`229/284` chân cap** trên `229/284` net). Vì một mình H1 giữ `dont_touch`
trên `55` net của H3, **riêng H1 không thể tự đưa toàn chip về 0 lỗi cap/slew nếu
chưa ghép can thiệp của H3** (tối thiểu còn `1` slew và `55` cap của H3 ở `max_ss`).
Do đó H1 thu hẹp mục tiêu kỹ thuật vào việc giải quyết sạch tập **`269` net dữ
liệu** sau đi dây chi tiết mà **không làm xê dịch, đổi master hay lật hướng bất kỳ
cell sẵn có nào**, tạo cơ chế nền sạch để ghép với H2/H3 trong ngân sách flow đầy
đủ chung khi được Claude duyệt.

## Chẩn đoán gốc đã kiểm từ ODB và binary cho `probe1` và `probe2`

Trước khi viết các bước thực hiện, phiên H1 đã đọc trực tiếp ba snapshot ODB của
`soc-T043-probe2`, ODB/DEF stage 42 của `T042-d` và giải mã mã máy ELF thực tế
`/nix/store/zzypcxbrgw1qink1l7fwgwpbk7fvdwpg-openroad/bin/.openroad-wrapped`
(chi tiết lưu tại `SoC/reports/m6-l2/soc-T044-H1/probe1-probe2-diagnosis.json`).
Bốn nguyên nhân gốc đã được xác định bằng số tuyệt đối, không còn giả đoán:

1. **Nguyên nhân gốc trực tiếp gây nổ `DRT-0218` trong `soc-T043-probe2`:**
   trong `before-repair.odb` (= stage 42 của `T042-d`), `117.957` instance gồm
   `16` macro SRAM (`FIRM`), `81.085` cell tap/decap (`LOCKED`) và `36.856`
   standard cell + diode ở trạng thái `PLACED` với bốn hướng: `9.801 R0`,
   `9.634 MX`, **`8.721 MY` (`FN`)** và **`8.700 R180` (`S`)** — tức **`17.421`
   cell đã được lật gương ngang** bởi `optimize_mirroring` ở các bước trước GRT/DRT.
   Trong `probe2`, lệnh `detailed_placement` toàn cục (dòng 92 của
   `repair_electrical_t043_probe2.tcl`) chạy khi cả `36.856` cell cũ vẫn mang trạng
   thái `PLACED`. Giải mã `dpl::Opendp::updateDbInstLocations` (`0x2a9f530..0x2a9f64d`)
   chứng minh rằng với mọi cell không cố định (`!dbPlacementStatus::isFixed()`),
   `Opendp` luôn ghi đè `dbInst::setOrient` về hướng mặc định của hàng (`R0` hoặc
   `MX`), **xóa sạch toàn bộ `MY`/`R180` bất kể `-max_displacement`**. Hậu quả
   trên `after-placement.odb`: `PLACED:MY = 0`, `PLACED:R180 = 0`; tổng cộng
   **`17.467` cell cũ bị đổi hướng** (`8.718 MY->R0`, `8.699 R180->MX` và `50`
   cell đổi hàng), làm số `unique instances` của `DRT-0164` tụt từ `582` xuống
   `343`, tổng HPWL vọt thêm `+35.374,9 µm` (`2.152.733,1 -> 2.188.108,0 µm`), và
   làm **dịch hộp bao chân (`iterm.getBBox()`) trên `26.356 / 34.729` net bảo vệ
   (`75,89%`)** — điều mà bộ kiểm `t043_topology` bỏ sót vì chỉ ghi `(master,
   getLocation())` mà quên `getOrient()`. Trong `1.000` thông báo `DRT-1000` đầu
   tiên của `probe2`, `999/1.000` thuộc cell cũ không hề đổi `(x, y)` hay `master`,
   và `100%` số ánh xạ được trong DEF42 đều mang hướng `FN` (`532`) hoặc `S` (`454`).
   Cụ thể tại net bảo vệ gây chết **`_08989_`** (`dont_touch = true`, `2` chân):
   trước `detailed_placement`, cả driver `_26428_/X` (`mux2_1`, rộng `4,140 µm`,
   gốc `(1398,400; 1289,280) µm`, hướng `MY`, bbox chân `x = [1402,115..1402,450] µm`)
   lẫn tải `_26432_/A1` (`mux4_1`, rộng `9,660 µm`, gốc `(1392,880; 1294,720) µm`,
   hướng `MY`, bbox chân `x = [1402,045..1402,390] µm`) đều nằm gọn trong ô
   **GCell `(203, 187)`** (`[1400,700..1407,600] × [1290,300..1297,200] µm`, bước
   lưới `6,900 µm`), khớp đúng `dbGuide` đã lưu của `_08989_`. Sau khi bị lật về
   `R0` tại cùng gốc `(x, y)`, chân `_26428_/X` nhảy sang `x = [1398,490..1398,825] µm`
   (**GCell `X = 202`**) còn chân `_26432_/A1` nhảy **`-9,015 µm`** sang
   `x = [1393,030..1393,375] µm` (**GCell `X = 201`**, cách guide `2` ô GCell, vượt
   bán kính vá `1` ô của `GuideProcessor::patchGuides` -> `DRT-1001` và `DRT-0215`),
   khiến guide ở `X = 203` không còn chạm bất kỳ chân nào của `_08989_` (`DRT-0225`,
   `DRT-0224: _08989_ 2 pin not visited, number of guides = 3`) và nổ lỗi cứng
   **`[ERROR DRT-0218] Guide is not connected to design`** tại
   `GuideProcessor::genGuides + 0x96f`.
2. **Nguyên nhân gốc làm `206` / `221` net `dont_touch` bị đổi master/vị trí và quy
   tắc sống còn khi đặt `set_dont_touch` theo instance:** trên `T042-d` stage 42,
   `269` net mục tiêu của H1 có đúng **`269` cell lái duy nhất** (`266` tổ hợp, `3`
   tuần tự), **`0` cổng mức đỉnh (`BTerm`)** và **`0` cell nối tầng (`cascade`:
   vừa có chân vào thuộc `269` net mục tiêu vừa có chân ra thuộc `269` net mục
   tiêu)**; toàn bộ `269/269` cell lái đều có chân vào nối vào net bảo vệ. Trong
   `probe2`, `100%` (`193/193`) cell bị đổi master trong `repair_design` đều là
   cell lái của tập mục tiêu (kéo theo `206` net bảo vệ ở đầu vào đổi master và `70`
   cell trong số đó đổi vị trí; sau `detailed_placement` thêm `155` cell cũ bị xô
   lệch thành `221` net bảo vệ). Giải mã `RepairDesign::repairDesign` (`0x298c2d0`)
   và `Resizer::resizeToTargetSlew` (`0x29653f0`) chứng minh: vòng lặp ngoài chỉ
   kiểm `dontTouch(Net*)` (`+0x747`), nhưng `resizeToTargetSlew` có kiểm
   `dbInst::isDoNotTouch()` (`+0x82`) và lập tức bỏ qua resize nếu cell lái mang cờ
   `dont_touch`. **Tuy nhiên, giải mã `RepairDesign::makeRepeater` (`0x2998560`,
   đoạn `0x2998890..0x2998aef`) phát hiện một bẫy quan trọng:** nếu bất kỳ **cell
   tải (`load_pins`)** nào mang `dont_touch == true`, `makeRepeater` hạ `%bpl = 0`,
   giữ tải đó trên net cũ rồi tạo net mới ở phía driver và ngắt/chuyển các chân
   còn lại sang net mới. Vì `Cascade == 0`, `100%` cell tải của `269` net mục tiêu
   đều có đầu ra thuộc tập net bảo vệ nên `RepairDesign` vốn không bao giờ duyệt
   tới hay resize chúng (`0/193` trong `probe2`). Do đó, **chỉ đặt `set_dont_touch`
   trên đúng `269` cell lái của tập mục tiêu (tuyệt đối không đặt `set_dont_touch`
   lên cell tải)** sẽ chặn `100%` phép resize cell cũ (`193 -> 0`) mà vẫn giữ
   `makeRepeater` chạy trên nhánh chuẩn (`%bpl = 1`: driver giữ nguyên net gốc, tải
   tách sang net mới, `0` net bảo vệ bị động chạm).
3. **Lỗi trạng thái dây/guide tiềm ẩn trong `probe2` và nguyên nhân `GRT-0232`
   trong `probe1`:** trong `after-placement.odb` của `probe2`, vì không có bước
   cập nhật định tuyến tăng dần, cả **`36/36` net mục tiêu được chèn đệm vẫn giữ
   nguyên `dbWire` chi tiết cũ** (gây chập mạch qua bộ đệm mới nếu vào DRT!) và
   cả **`44/44` net mới tạo (`net10849..net10892`) đều có `0` `dbGuide`**. Ngược
   lại ở `probe1`, gọi `estimate_parasitics -global_routing` đã kích hoạt
   `GlobalRouter::loadGuidesFromDB` (`0x29ccae0`), nạp toàn bộ guide 3D của DRT vào
   `routes_` (sinh `>1.000` cảnh báo `GRT-0026`) và gọi `updateEdgesUsage()`, làm
   `fastroute_->has2Doverflow() = true` trong khi `allow_congestion_ = false`; tới
   khi `repair_design` gọi `GlobalRouter::updateDirtyRoutes` (`0x29cdfe0`), nhánh
   `+0x609..+0x73b` nhảy vào vòng lặp `30` lần gọi `Opendp::detailedPlacement` trên
   cell `PLACED` chưa khóa rồi nổ `GRT-0232` tại `+0xbb0`. Đối chiếu với
   `GlobalRouter::repairAntennas` (`0x29d11a0`) của T040 cho thấy cách xử lý sạch:
   `repairAntennas` gọi `initFastRoute` (`+0x7b`, đặt lại dung lượng `FastRouteCore`
   sạch) và xóa `routes_` khi số lỗi antenna bằng `0`; sau đó cặp lệnh công khai
   `global_route -start_incremental -allow_congestion` và
   `global_route -end_incremental -allow_congestion` sẽ gọi `updateDirtyNets`
   (`0x29d3770+0x1cd`: hủy `dbWire` cũ bằng `odb::dbWire::destroy`), định tuyến lại
   đúng `M + K` net bẩn, bỏ qua vòng lặp `detailedPlacement` nhờ cờ
   `-allow_congestion` (`0x29cdfe0+0x616`) và gọi `saveGuides` (`0x29d07d0`) chỉ
   ghi `dbGuide` cho các net nằm trong `routes_` (giữ nguyên byte-for-byte cả
   `dbWire` lẫn `dbGuide` của toàn bộ `34.729` net bảo vệ).
4. **Giới hạn độ phủ của ký sinh `-placement` trên các dây vòng qua macro SRAM:**
   đo trên stage 42 của `T042-d` cho thấy `269` net mục tiêu có HPWL chân chức năng
   trung vị chỉ **`448,5 µm`** (`p10 = 441,4 µm`, `p90 = 481,4 µm`, `max = 613,4 µm`,
   `250/269` net `> 300 µm`), nhưng tổng chiều dài `dbWire` 3D thực tế có trung vị
   tới **`1.101,0 µm`** (`p90 = 1.273,3 µm`, `max = 1.378,6 µm`, gấp **`2,433` lần
   HPWL**) kèm `1.028` diode trên `221/269` net vì dây phải đi vòng qua vật cản
   `li1..met4` của các macro SRAM kích thước `~683 × 416 µm`. Trong `probe2`
   (`-max_wire_length 0 -slew_margin 20 -cap_margin 20` với `-placement`), bộ sửa
   chỉ chèn đệm trên `36/269` net (`35` bộ đệm tách cụm `fanout*` và `1` bộ đệm
   `max_cap96`, độ dịch hợp thức hóa Manhattan chỉ `0,08..18,28 µm`, trung vị
   `1,44 µm`), chỉ resize driver trên `166/269` net (nhờ `resizeToTargetSlew` chạy
   trước chèn đệm Steiner tại `RepairDesign::repairNet + 0x78b`) và bỏ sót `67/269`
   net vì điện dung ước lượng theo HPWL nhỏ hơn nhiều RCX thật. Khi khóa `269`
   driver bằng `set_dont_touch`, nhóm `166` net không còn đường lách qua resize
   driver; tuy nhiên nhóm `67` net (và một phần nhóm `166` net) cần kiểm chứng bằng
   số giữa `probe1` (giữ tham số gốc để cô lập cơ chế bảo vệ + reroute) và `probe2`
   (chỉnh đúng một tham số `-max_wire_length` hoặc biên sửa theo tỉ số
   `RCX_cap / placement_cap` đã đo ở bước 1).

## Việc

1. **Đo và phân loại lại phần còn lại của T042-d cho nhóm 269 net của H1 trước lượt
   đầu, rồi commit mốc dự đoán trước giờ chạy.**
   Kiểm chứng hoàn tất của nền `soc-25mhz-T042-d` theo L54/L55 trước khi dùng số;
   đối chiếu chín `checks.rpt`, `metrics.json`, `resolved.json`, ODB stage 42
   (`0ff64527...`) và ODB stage 51 (`b153190a...`) đúng từng thời điểm, không trộn
   SPEF stage 52 với ODB stage 42.

   Từ bảng vi phạm chín góc của `T042-d`, xuất phân loại riêng của H1 vào
   `SoC/reports/m6-l2/soc-T044-H1/baseline/`: tách rõ `208` chân ngoại lệ slew theo
   đúng danh sách tên (`addr0[0..8]` và `wmask0[0..3]` trên 16 SRAM), `55` net ngoài
   phạm vi H1 thuộc H3 (`4` clock + `51` `from_macro`), và **`269` net dữ liệu mục
   tiêu của H1**. Với từng net trong `269` net mục tiêu, ghi đầy đủ: góc vi phạm,
   loại kiểm (`slew_only`, `cap_only`, `both`), `limit`, `actual`, `ratio`, cell
   lái duy nhất (master, hướng `R0/MX/MY/R180`, tọa độ), danh sách tải chức năng làm
   **neo cố định** (bỏ diode khỏi neo; sau sửa truy xuyên chuỗi buffer mới, kiểm
   parity không đảo và ghi `UNMAPPED` nếu mất neo), số diode hiện có trên dây,
   `HPWL` chân chức năng, chiều dài `dbWire` thực tế theo từng lớp, tỉ số điện dung
   `C_RCX_max / C_placement_est`, và khoảng cách từ trung điểm Steiner tới kênh
   hàng standard cell hợp lệ gần nhất ngoài macro SRAM. Đồng thời truy chín báo cáo
   `min.rpt` cùng truy vấn đường ngắn qua tập `269` net để lập danh sách các net có
   biên hold thấp cần canh theo L52.

   **Mốc bắt buộc trước giờ chạy:** trước khi khởi chạy `soc-T044-H1-probe1` (hoặc
   bất kỳ lượt nào tới trước), commit riêng toàn bộ phân loại nền H1, script đo,
   danh sách `269` net + `269` cell lái, giả thuyết và bảng dự đoán bằng số của lượt
   sắp chạy trên nhánh cục bộ của worktree H1 sao cho `committer timestamp <
   started` thực tế (theo chuẩn D4). Lưu `HEAD` và timestamp; chỉ thực hiện bước
   commit này sau khi sang giai đoạn thực thi đề, tuyệt đối không commit ở phiên
   viết/rà đề.

2. **Chọn cơ chế sửa điện H1 từ kết quả tra nguồn/binary, không đoán API và không
   dùng API nội bộ/ECO không công khai.**
   Môi trường thực thi giữ cố định tại image ghim
   `ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`
   (OpenROAD `edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6`, ELF SHA-256
   `2ee1647f9c6a35f290c44230314b670f3fa138a88a6b0c48e705d4e60483a45c`).

   | Thành phần cơ chế H1 | Lệnh / phương thức thực có trong image ghim | Bằng chứng mã máy / nguồn đã tra |
   |---|---|---|
   | Khóa net ngoài mục tiêu | `set_dont_touch` / `unset_dont_touch` trên `34.729` net không thuộc tập `269` net (gồm cả `578` net clock) | `RepairDesign::repairDesign` (`0x298c2d0+0x747`) bỏ qua mọi net có `dontTouch(Net*)` |
   | Khóa cell lái không cho đổi master | `set_dont_touch` / `unset_dont_touch` trên đúng `269` cell lái duy nhất; **không** đặt trên cell tải | `Resizer::resizeToTargetSlew` (`0x29653f0+0x82`) bỏ qua resize khi `isDoNotTouch()`; không đặt lên tải để tránh nhánh `%bpl = 0` của `makeRepeater` (`0x2998890..0x2998aef`) |
   | Khóa vị trí và hướng gương `MY`/`R180` của mọi cell cũ khi legalize | Tạm chuyển `36.856` cell `PLACED` sẵn có sang `FIRM` (`[$inst setPlacementStatus FIRM]`) trước `detailed_placement -max_displacement ...`, khôi phục `PLACED` sau cập nhật guide (chờ chốt P1) | `Opendp::updateDbInstLocations` (`0x2a9f530`) giữ nguyên cả `(x, y)` lẫn hướng `MY`/`R180` khi `isFixed() == true`; khớp `RepairAntennas.cpp:474–538` và `scripts/odbpy/placers.py:109–111` |
   | Khởi tạo `FastRouteCore` sạch và cập nhật guide / xóa `dbWire` cũ chỉ cho net bẩn | `repair_antennas <diode> -iterations 1 -ratio_margin 0` trên ODB stage 42 sạch (`0` lỗi), rồi bọc `repair_design` + `detailed_placement` trong `global_route -start_incremental -allow_congestion` .. `global_route -end_incremental -allow_congestion` (chờ chốt P2) | `repairAntennas` (`0x29d121b`) gọi `initFastRoute` với `routes_` rỗng; `updateDirtyNets` (`0x29d3770+0x1cd`) hủy `dbWire` cũ của net tách; `-allow_congestion` (`0x29cdfe0+0x616`) chặn vòng DPL 30 bước và `GRT-0232`; `saveGuides` (`0x29d07d0`) chỉ ghi guide cho `M + K` net trong `routes_` |
   | Đi dây chi tiết và sửa antenna cuối | `detailed_route` với đúng tham số T040 (`-or_seed 42`, không có `-incremental`), tiếp bằng vòng `repair_antennas` tối đa 4 vòng margin 0 của T040 | `repair_antennas_post_drt.tcl:43–56`; bảo toàn toàn bộ dây của `34.729` net bảo vệ và kiểm lại antenna trên dây cuối |

   Ghi rõ giới hạn trung thực trong mọi báo cáo: bước chọn vị trí chèn đệm của
   `repair_design` dùng ký sinh ước lượng `-placement` (cây Steiner Manhattan),
   không phải RCX chi tiết; hiệu quả thật chỉ được kết luận sau khi đi dây chi tiết,
   sửa antenna, trích RCX ba góc mới và chạy STA chín góc. Tuyệt đối không dùng
   `rsz::repair_net_cmd`, không chèn cell ECO thủ công trong H1 (tránh giẫm lên cơ
   chế của H3), và không sửa mã C++/Tcl của image ghim.

3. **Cổng trước flow đầy đủ: tối đa 2 probe chỉ trên snapshot ODB stage 42 của
   T042-d, có cổng chặn cứng trước DRT và quy tắc L58/L59.**
   Đặt các file thực thi mới của H1 với tiền tố riêng (`flow_t044_h1.py`,
   `run_t044_h1.sh`, `repair_electrical_t044_h1.tcl`, `audit_t044_h1.py`,
   `config-T044-H1-*.json`), không sửa bất kỳ file T040/T042/T043 nào. Mọi container
   đo/probe chạy với `--rm --pull=never --network=none --memory=8g`, gắn `:ro` cho
   ODB của `T042-d` và `~/m6-pdk`, tối đa **2 container cùng lúc** theo quy tắc tài
   nguyên chung. Tag probe là `soc-T044-H1-probe1` và (nếu cần) `soc-T044-H1-probe2`,
   mỗi tag dùng đúng một lần.

   Trên snapshot stage 42 của `T042-d` (`0ff64527...`), probe phải thực hiện đối
   chứng RCX + STA chín góc trước sửa trên chính snapshot stage 42 (hoặc đối chiếu
   khớp tuyệt đối với baseline stage 42 đã trích ở `soc-T043-probe1/01..02` bằng
   hash input/SPEF), rồi chạy chuỗi sửa điện H1. **Ngay trước lệnh `detailed_route`,
   script phải chạy cổng kiểm tự động 5 bất biến và dừng khẩn cấp (`error`) nếu bất
   kỳ điều kiện nào vi phạm:**
   - (i) `0 / 34.729` net bảo vệ (kể cả `578` net clock) bị đổi tập chân nối
     `(inst, mterm)` hoặc `BTerm`;
   - (ii) `0 / 34.729` net bảo vệ có cell nối vào bị đổi `master` (`206 -> 0`);
   - (iii) `0 / 34.729` net bảo vệ có cell nối vào bị đổi tọa độ gốc `getLocation()`
     (`221 -> 0`);
   - (iv) **`0 / 34.729` net bảo vệ có cell nối vào bị đổi hướng `getOrient()` hoặc
     đổi hộp bao chân `iterm.getBBox()` (`17.467 -> 0` instance và `26.356 -> 0`
     net bảo vệ)**, đồng thời `16/16` macro SRAM giữ nguyên trạng thái/tọa độ/hướng;
   - (v) `0` net bảo vệ bị mất `dbWire` hoặc đổi `dbGuide`; `100%` net mục tiêu thực
     sự tách chân (`M` net) đã được xóa `dbWire` cũ (`getWire() == NULL`) và có
     `getGuides() > 0`; `100%` net mới tạo (`K` net) có `getGuides() > 0`.

   **Phân bổ tối đa 2 probe theo quy tắc mỗi lượt một thay đổi:**
   - **`soc-T044-H1-probe1`:** giữ nguyên tham số `repair_design` của `T043-probe2`
     (`estimate_parasitics -placement`, `-max_wire_length 0`, `-slew_margin 20`,
     `-cap_margin 20`) và chỉ áp dụng cơ chế bảo vệ hai đầu + cập nhật guide tăng
     dần của H1 (`-max_displacement {50 50}` µm cho bộ đệm mới). Mục đích là chứng
     minh bằng số rằng lỗi `221` / `26.356` net bảo vệ đổi về đúng `0`, `DRT-0218`
     và `GRT-0232` biến mất, chuỗi DRT → antenna T040 → RCX ba góc → STA chín góc
     chạy trọn vẹn tới cuối.
   - **`soc-T044-H1-probe2` (chỉ chạy nếu `probe1` hợp lệ về chuỗi kỹ thuật nhưng
     còn bỏ sót nhiều net trong nhóm `166 + 67` net vòng qua macro do `-placement`
     ước lượng thấp hơn RCX):** giữ nguyên toàn bộ chuỗi bảo vệ/reroute của `probe1`,
     chỉ đổi **đúng một tham số** của `repair_design` được chọn bằng số từ bước 1
     (ưu tiên đặt `-max_wire_length` theo phân vị HPWL đã đo, ví dụ `300` µm khớp
     ngưỡng cha `T042-d`, hoặc nâng biên `-cap_margin`/`-slew_margin` nếu phân tích
     bước 1 chỉ ra ngưỡng dây không chạm nhóm `HPWL < 300 µm`; kèm giới hạn dịch
     chuyển bộ đệm mới đủ thoát bề rộng nửa macro `350 × 250 µm` trong khi toàn bộ
     cell cũ vẫn khóa `FIRM`). Nếu `probe1` đã phủ tốt tập `269` net và đạt cổng thì
     chuyển thẳng sang xin duyệt flow đầy đủ, không bắt buộc tiêu probe thứ hai.

   **Điều kiện qua cổng để đề xuất chạy flow đầy đủ:** chuỗi probe chạy tới hết
   không lỗi GRT/DRT; đủ 5 bất biến bảo vệ đạt `0` sai lệch; `check_placement` 0 lỗi;
   routing DRC `0`; antenna sau vòng T040 `0` net / `0` pin; RCX ba góc và STA chín
   góc hoàn tất với `target UNMAPPED = 0`; setup và hold chín góc đều `>= 0 ns`; số
   lỗi slew/cap trên tập `269` net giảm thực sự so với đối chứng cùng snapshot và
   khớp chiều hướng dự đoán đã commit trước giờ chạy. **Theo đúng L58 và L59:** nếu
   một probe gãy ở bất kỳ bước nào (repair, legalize, GRT tăng dần, DRT, antenna,
   RCX hay STA), mọi chỉ số phía sau điểm gãy bắt buộc ghi là **`"chưa kiểm"`**,
   tuyệt đối không gán `0` hay suy diễn kết quả. Nếu cả hai probe cho thấy dù đã
   chèn đệm dọc dây và qua cổng sạch mà các dây vòng qua macro vẫn tái phát quá giới
   hạn sau bước chèn diode T040 (do tải diode + vòng tránh macro không thể cắt nhỏ
   hơn bề rộng macro nếu giữ nguyên floorplan), H1 phải kết luận bằng số về trần cơ
   chế của mình để nhường ngân sách flow đầy đủ cho H2/H3 hoặc phương án ghép.

4. **Chạy flow OpenLane đầy đủ trong ngân sách chung: một lượt một lúc qua khóa
   `flock`, chỉ sau khi có chữ "DUYỆT" của Claude, mỗi lượt đổi một thứ.**
   **Cổng quản trị bắt buộc:** không phiên nào được tự ý mở flow đầy đủ khi chưa có
   bản rà `AI/T044-H1-RASOAT-DE.md` và chữ **"DUYỆT"** tường minh của Claude cùng
   thứ tự cấp lượt trong ngân sách chung (tối đa **4 lượt flow đầy đủ cho tổng cả ba
   hướng H1 + H2 + H3**). Khi được cấp lượt, bắt buộc bọc lệnh chạy trong khóa chung
   trên laptop:
   `flock ~/.openlane.lock <lệnh chạy>`
   với `NNA_PDK_ROOT=$HOME/m6-pdk`, `NNA_CTS_OVERLAY=0`, 4 luồng như `T040`/`T042-d`,
   trong worktree và nhánh cục bộ riêng của H1.

   Mỗi lượt flow đầy đủ mang tag mới `soc-T044-H1-1`, `soc-T044-H1-2`, ... (kiểm tra
   chưa tồn tại trước khi chạy, mỗi tag dùng đúng một lần kể cả lượt lỗi) và chỉ đổi
   **đúng một thứ** so với cha (`soc-25mhz-T042-d`, hoặc một lượt cha dương đã hoàn
   tất được Claude chỉ định khi ghép hướng). Lượt đầu của H1 chỉ chèn đúng khối một
   vòng sửa điện H1 đã qua cổng probe ngay sau `SoC.RepairAntennasPostDRT` gốc (stage
   42), nối tiếp bằng khối sửa antenna T040 bổ sung (tối đa 4 vòng, margin 0) rồi giữ
   nguyên toàn bộ chuỗi filler, xuất DEF/GDS, RCX ba góc, STA chín góc, KLayout DRC
   và Netgen LVS phía sau; không đổi đồng thời CTS, biên hold sau GRT hay tham số
   GRT/floorplan. Lưu danh sách bước của flow đã dựng để chứng minh không làm rơi
   bất kỳ checker gốc nào. Trước mỗi lượt flow đầy đủ phải commit dự đoán bằng số
   vào mục `"T044"` của `SoC/openlane/soc/EXPERIMENTS.md` trước timestamp `started`.

5. **Bảo vệ hold/setup chín góc theo L52 và kiểm hoàn tất theo L54, L55.**
   Chèn bộ đệm mới trên dây dữ liệu sau DRT nằm sau bước sửa hold post-GRT; dù thêm
   đệm thường tăng trễ dữ liệu (có lợi cho hold), việc thay đổi ghép tụ chéo (crosstalk
   / coupling cap) quanh dây sửa hoặc thêm diode mới vẫn có thể xê dịch trễ trên các
   đường lân cận khi biên hold nền tại `max_ff_n40C_1v95` chỉ là
   `+0,030384362552664818 ns`. Sau mỗi probe hoàn tất và mỗi flow đầy đủ, kiểm setup
   và hold sau RCX cuối ở **đủ chín góc** bằng số đầy đủ trong `metrics.json` (không
   làm tròn số âm nhỏ thành `0`), ghi `STA_MAX_VIOLATOR_COUNT` và số path thực xuất,
   đồng thời query riêng đường từ cổng vào/`resetn` và đường vào macro SRAM theo L52.
   Nếu `hold < 0 ns` hoặc `setup < 0 ns` ở bất kỳ góc nào, lượt đó **không đạt** dù
   slew/cap giảm; phải truy đường lỗi, giữ cha có timing dương và không tự chèn vòng
   sửa hold chưa qua kiểm chứng.

   Mọi báo cáo số phải qua bước kiểm hoàn tất L54/L55: tiến trình đã kết thúc, log có
   marker hoàn tất của từng công cụ (`Total elapsed` của KLayout cùng đủ 248 mục rule;
   `Circuits match uniquely` và `LVS Done` của Netgen; đủ chín góc STA có `mtime` sau
   lần reroute/RCX cuối), lưu mã thoát gốc của flow **trước** khi chạy collector, và
   chụp `dmesg` trước/sau để kiểm OOM mới (có chuẩn hóa độ trôi nhãn `ctime` 13–14 giây
   của WSL như đã ghi ở T043; thiếu quyền đọc kernel thì ghi `"chưa kiểm"`, không suy
   luận không có OOM). Tổng diode và tổng buffer phải đếm trực tiếp từ ODB/netlist cuối,
   không dùng riêng biến đếm cục bộ của một tiến trình OpenROAD. Mọi phép trừ ngoại lệ
   slew ở chín góc phải giao đúng tập 208 tên chân SRAM, giữ nguyên số thô cạnh số
   ngoài ngoại lệ; nếu flow trả mã thoát `2` do deferred errors, phải liệt kê toàn bộ
   deferred errors và chỉ coi là hợp lệ theo ngoại lệ khi không còn bất kỳ lỗi cap,
   slew ngoài 208 chân hay lỗi công cụ nào khác.

6. **Tiêu chí đạt, kiểm Magic DRC, ngân sách dừng, điều cấm và hồ sơ nộp.**

   **Đạt toàn diện tiêu chí 10 khi cùng một thiết kế cuối có đủ bằng chứng:**
   - **(e)** `0` chân vi phạm max slew ngoài đúng `208` chân ngoại lệ (`addr0[0..8]`,
     `wmask0[0..3]` × `16` macro SRAM, limit `0,040 ns`) và `0` chân vi phạm max
     capacitance ở **từng góc trong đủ chín góc** sau RCX cuối;
   - **(c)** Setup slack `>= 0 ns`, hold slack `>= 0 ns`, `0` đường vi phạm setup/hold
     ở cả chín góc sau RCX cuối (báo rõ `holdmin` đối chiếu nền `+0,030384362552664818 ns`);
   - **(d)** Antenna `0` net / `0` pin trên dây chi tiết cuối cùng; routing DRC `0`;
   - **(b)** LVS khớp duy nhất (`Circuits match uniquely`), `0` khác biệt;
   - **(a)** KLayout DRC `0` trên GDS cuối và **Magic DRC `0` ngoài 16 macro SRAM trên
     chính GDS cuối đó** (có SHA-256 GDS, marker `DRC Checking DONE`, phân loại hộp lỗi
     theo đúng biên macro lấy từ DEF cuối — giữ mọi hộp nằm ngoài hoặc cắt biên macro,
     không loại theo tâm hộp). **Quy tắc tài nguyên bắt buộc:** Magic DRC tiêu khoảng
     `24,5 GB` RAM cộng swap và kéo dài gần 2 giờ (L54/06L), nên **tuyệt đối không chạy
     song song với bất kỳ flow OpenLane hay container nặng nào khác** (dùng chung khóa
     hoặc xác nhận máy rảnh hoàn toàn trước khi chạy). Kèm ghi chú giới hạn cố hữu:
     macro SRAM chỉ có Liberty TT dùng lại cho góc `ss`/`ff`; deck KLayout loại 5 rule
     trong vùng SRAM (`nwell.6`, `nsd.1`, `nsd.2`, `psd.1`, `psd.2`); Magic không dùng
     để kết luận bên trong macro.

   **Ngân sách và điều kiện dừng:** tổng ngân sách toàn đợt T044 là tối đa **6 probe
   (tối đa 2 probe cho H1)** và **4 lượt flow đầy đủ dùng chung cho cả ba hướng
   H1 + H2 + H3**. Dừng ngay khi: (1) có ứng viên full flow đạt `(e)` đồng thời giữ
   `(b)`–`(d)` và đã kiểm xong Magic DRC ngoài macro đạt `(a)` trên chính GDS đó; hoặc
   (2) hết ngân sách (2 probe của H1 mà không qua cổng, hoặc hết 4 flow chung); hoặc
   (3) số đo chứng minh H1 chạm trần vật lý trong phạm vi giữ nguyên floorplan/cell hai
   đầu. Nếu dừng mà chưa đạt `(e)`, ghi rõ **`KẾT QUẢ: KHÔNG ĐẠT`** (hoặc đạt một phần
   trên tập `269` net của H1 để chuyển sang ghép H2/H3), nộp đầy đủ bằng chứng số cho
   Quân quyết định; tuyệt đối không tự sửa `SoC/SPEC.md` hay đề xuất nới ngoại lệ.

   **Điều cấm (theo mục 5 `AI/T044-YEUCAU.md` và mục 6 `T043`):** cấm sửa bất kỳ file
   nào trong `SoC/rtl/`, firmware, `SoC/SPEC.md`, SDC hoặc `SoC/openlane/soc/config.json`
   mặc định; cấm đổi kích thước khuôn, floorplan, vị trí/hướng 16 macro hoặc halo/vật
   cản để lấy chỗ đặt cell; cấm sửa Liberty/TLEF hay nới giới hạn slew/cap/timing; cấm
   tắt bộ kiểm, bỏ góc STA, giấu lỗi thô hoặc trừ cứng `208`; cấm dùng/sửa API nội bộ
   hay ECO không công khai của OpenROAD; cấm thay image/binary/PDK đã ghim hoặc làm đổi
   flow NNA; cấm push, cấm sửa nhánh `main`, cấm ghi sang thư mục của hướng khác
   (`T044-H2`, `T044-H3`); cấm commit `runs/`, ODB/DEF/SPEF/GDS lớn hoặc log thô `> 1 MB`;
   cấm ghi khóa/token và cấm mọi dòng ghi công AI (`Co-Authored-By`, `Claude-Session`,
   v.v.); cấm báo đạt khi chưa chạy lệnh thật.

   **Nộp khi thực hiện T044-H1 (sau khi đề được duyệt):**
   - Các file flow/runner/Tcl/config/audit riêng của H1 (`*t044_h1*`) kèm SHA-256, lệnh
     tái lập và diff đúng một thay đổi mỗi lượt so với cha / `T042-d`.
   - `SoC/reports/m6-l2/soc-T044-H1/`: chẩn đoán gốc, phân loại nền `269` net và neo
     tải chức năng, hồ sơ từng probe (tách riêng, không gọi là signoff) và từng lượt
     full flow (input/resolved config, manifest SHA-256, `HEAD`/timestamp/mã thoát gốc,
     log hoàn tất, `dmesg` trước/sau, `metrics.json`, chín `checks.rpt`, truy vấn hold,
     bảng kiểm 5 bất biến trước DRT, số diode/buffer từ DB, routing DRC/antenna,
     KLayout/LVS và Magic DRC ngoài macro nếu có ứng viên đạt `(e)`).
   - Mục `"T044"` (phần H1) trong `SoC/openlane/soc/EXPERIMENTS.md` ghi mốc commit phân
     loại, giả thuyết và dự đoán số trước từng probe/flow cùng bảng chấm đúng/sai sau
     chạy và sổ ngân sách.
   - `AI/T044-H1-BAOCAO.md` (10 dòng đầu tóm tắt `KẾT QUẢ`, lượt chọn, ngân sách đã
     dùng, trạng thái từng mục `(a)`–`(e)`; bên dưới tách bạch rõ **"Đã kiểm"** và
     **"Chưa kiểm"**, bảng chín góc, lỗi gặp phải và cách xử lý, lý do dừng và bài học)
     cùng `AI/T044-H1-RASOAT.md` do phiên độc lập thực hiện.

Rà soát đề và kết quả (phiên độc lập): ở bước rà đề (`AI/T044-H1-RASOAT-DE.md`), kiểm
lại bằng lệnh chỉ đọc trên container ghim toàn bộ chẩn đoán `DRT-0218` (`17.467` cell
đổi hướng, net `_08989_`), `GRT-0232`, phân loại `269` net (`0` cascade, `0` BTerm),
nhánh `%bpl` của `makeRepeater` và hai điểm chờ chốt **P1, P2** để trình Claude duyệt.
Ở bước rà kết quả thực thi (`AI/T044-H1-RASOAT.md`), kiểm độc lập `committer time <
started`, đúng một thay đổi mỗi lượt, đủ 5 bất biến bảo vệ = `0` trước DRT, RCX mới phủ
mọi net đổi, chín góc STA/hold/ngoại lệ theo tên, tổng diode/buffer trên DB, mã thoát
gốc, log hoàn tất/OOM theo L54–L59 và DRC/LVS/Magic trên đúng GDS cuối, không mở thêm
probe/flow ngoài ngân sách.
