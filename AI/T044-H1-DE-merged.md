# T044-H1 — đề hợp nhất: chèn đệm hậu DRT, giữ nguyên cell cũ

TRẠNG THÁI: ĐỀ ĐỂ RÀ, CHƯA ĐƯỢC PHÊ DUYỆT THỰC THI.
Lấy khung cơ chế H1-alt, quy trình/collector/ngân sách H1 chính; xử lý F1–F10.
Giữ 269 net dữ liệu, margin 40/40 của cha thật, max_wire_length=0.
Chốt duy nhất `detailed_placement -max_displacement 225` µm từ screening nền.
Lưu/khôi phục placement status theo từng instance; không trả hàng loạt về PLACED.
Ưu tiên chuỗi khởi tạo guide P2; hành vi binary/toàn chuỗi vẫn chưa kiểm.
Chưa chạy mutation, probe, OpenLane, Docker, OpenROAD hoặc signoff mới.
Phiên hợp nhất chỉ ghi đề này và bản rà H3; không commit/push hay sửa file khác.
Không dùng đề này thay chữ phê duyệt của Claude hoặc sổ cấp ngân sách chung.

## 1. Mục tiêu, phạm vi và đối chứng

Đọc trước khi thực hiện: `AI/AGENTS.md`, `AI/T044-YEUCAU.md`, đề này,
`AI/T044-H1-RASOAT-DE.md` mục 6/F1–F10, hai đề H1 gốc, yêu cầu T043 mục 6,
báo cáo/rà T042–T043 (đặc biệt rà probe2 theo D4), L52–L59, tiêu chí 10
trong `SoC/SPEC.md`, cấu hình d, flow/antenna T040 và Tcl probe2 T043.
Đọc thêm D3 mới tại `SoC/reports/m6-l2/soc-T043-G/d3-notes.md`; file này
hiện đã có, thay nhận xét thiếu D3 ở mốc rà H1 trước.

Mục tiêu chung T044: đủ chín góc `nom/min/max × TT/SS/FF`, 0 max slew
ngoài ngoại lệ và 0 max cap, giữ (a)–(d). H1 thử cơ chế chèn đệm trên
snapshot đã có dây chi tiết, giữ nguyên master/vị trí/hướng mọi cell cũ.
**Bộ sửa chọn theo ký sinh placement; chỉ RCX/STA sau route mới chấm
hiệu quả trên dây thật.** Không gọi đây là repair_design dùng RCX chi tiết.

Nền thiết kế là `soc-25mhz-T042-d`; hồ sơ `soc-T042/selected.json`,
`selected-corners.csv`, `attempt-d/`. Comparator cho **tham số và chuỗi
bị lỗi** là T043-probe2, không phải một cha đã signoff. Config gốc
`soc-T043/probe2/input-config.json` có `T043_SLEW_MARGIN=40`,
`T043_CAP_MARGIN=40`, `T043_PLACEMENT_PARASITICS=true`; Tcl giữ
`-max_wire_length 0`. Không chép 20/20 từ H1-alt. Nền d còn giữ ngưỡng
dữ liệu GRT 300 µm, CTS 1000 µm, các biến hold/CTS/route khác như cũ.

| Góc | Slew thô / ngoài ngoại lệ | Cap | H1 slew / cap | Setup ns | Hold ns |
|---|---:|---:|---:|---:|---:|
| nom/TT | 210 / 2 | 228 | 2 / 180 | 11,834249471 | 0,223063574 |
| nom/SS | 455 / 247 | 229 | 246 / 181 | 5,288242882 | 0,707657064 |
| nom/FF | 208 / 0 | 226 | 0 / 178 | 14,631578141 | 0,041751492 |
| min/TT | 208 / 0 | 116 | 0 / 87 | 12,119859237 | 0,231463077 |
| min/SS | 382 / 174 | 118 | 174 / 89 | 5,784802134 | 0,732031789 |
| min/FF | 208 / 0 | 114 | 0 / 85 | 14,881303722 | 0,051286532 |
| max/TT | 218 / 10 | 283 | 10 / 228 | 11,640466698 | 0,207313950 |
| max/SS | 559 / 351 | 284 | 350 / 229 | 4,992063793 | 0,685482357 |
| max/FF | 208 / 0 | 282 | 0 / 228 | 14,402598632 | 0,030384363 |

Đây là kiểm lại hồ sơ d, không phải STA mới. Khi xét dấu dùng số đầy đủ:
setupmin `+4,99206379252862 ns`, holdmin `+0,030384362552664818 ns`.
Nền có antenna 0 net/0 pin, routing DRC 0, LVS khớp duy nhất/0 khác biệt,
KLayout 248 category duy nhất/0 item (khóa `total` không là category thứ
249), diode 2.499 và buffer/clkbuf 9.304, không tính inverter. Hồ sơ
chuẩn được đối chiếu vẫn ghi Magic trên GDS d chưa kiểm; phiên này không
thẩm định riêng thư mục Magic mới chưa tích hợp để nâng trạng thái (a).

Tập H1 lấy nguyên `soc-T043/baseline/target-nets.json:probe1_data_nets`:
269 net = 144 other + 125 to_macro; 40 chỉ slew, 162 chỉ cap, 67 cả hai.
Ngoài H1 là 51 net macro dout0 và bốn net clock/năm chân lỗi của H3.
Tổng hợp vi phạm qua chín góc là 324 net; không cộng các góc thành số
chân vật lý. Tại max/SS, H1 chiếm 350 slew/229 cap; ngay nếu H1 sạch thì
nhóm H3 vẫn còn 1 slew/55 cap, nếu không thay đổi điện ngoài nhóm.

**Không mở từ 269 lên 320 net ở Probe 2.** Không ghép H2/H3 trong cùng
probe để cứu kết quả. Ghép hướng cần đề/diff/cha/dự đoán/cổng riêng, còn
ngân sách và quyết định điều phối; không cộng số sạch của các thiết kế
riêng thành một thiết kế đạt (e).

## 2. Nguồn cơ chế và giới hạn chẩn đoán

Môi trường giữ nguyên: OpenLane 2.3.10, image
`ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`,
OpenROAD `edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6`, ELF SHA-256
`2ee1647f9c6a35f290c44230314b670f3fa138a88a6b0c48e705d4e60483a45c`,
Volare `0fe599b2afb6708d281543108caf8310912f54af`,
`NNA_PDK_ROOT=$HOME/m6-pdk`, `NNA_CTS_OVERLAY=0`, bốn luồng như nền.

Nguồn đã tra trước khi chọn phương án:

| Nguồn | Điều dùng trong đề, cùng giới hạn |
|---|---|
| [OpenDB API](https://openroad.readthedocs.io/en/latest/main/src/odb/README.html) | Header công khai khác DB nội bộ; có cách liệt kê binding. Tài liệu hiện hành không chứng minh binary ghim. |
| [GRT](https://openroad.readthedocs.io/en/latest/main/src/grt/README.html), [DPL](https://openroad.readthedocs.io/en/latest/main/src/dpl/README.html) | Listener incremental, allow_congestion và displacement là giao diện công khai; đối chiếu thêm `soc-T043/baseline/pinned-api.txt` cho cờ thật của binary. Không dùng engine/cờ mới chỉ có trên latest. |
| `AI/T044-H1-RASOAT-DE.md` mục 2 | Dẫn nguồn ghim [db.h](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/include/odb/db.h#L2928-L2930), [Opendp.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/dpl/src/Opendp.cpp#L160-L178), [RepairAntennas.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/RepairAntennas.cpp#L585-L599): fixed giữ hướng/vị trí; có tiền lệ lưu đúng tập PLACED, chuyển FIRM rồi khôi phục đúng tập. |
| Cùng bản rà, [Resizer.cc](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/Resizer.cc#L1007-L1012), [RepairDesign.cc](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/RepairDesign.cc#L1699-L1750) | Khóa driver để chặn resize; không khóa tải mù quáng vì ảnh hưởng nhánh makeRepeater. Giữ kiểm cascade/đồ thị trên snapshot thật. |
| Cùng bản rà, [GlobalRouter.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp#L1805-L1889) | readGuides có thể nạp và ghi lại guide rộng; nhánh repairAntennas khởi tạo router là ứng viên P2, chưa là bảo đảm no-op. Không suy vòng congestion luôn gọi DPL 30 lần. |
| Tcl antenna T040, `flow_t040.py`, pinned-api/config/Tcl/log T043 | Kiểm được từ file hiện có: một repair/vòng antenna rồi DRT, tối đa bốn vòng/margin 0; tham số thật 40/40; audit T043 thiếu orient và không abort khi scope sai. |

Các link source ghim trên là nguồn được bản rà trước đã đọc. Phiên hợp
nhất thử tải lại nhưng web báo Cache miss, urllib shell lỗi DNS. Vì vậy
**đã đọc trực tiếp tài liệu hiện hành/hồ sơ nguồn trước, chưa tái xác minh
độc lập source ghim hoặc ELF**. Không nhận địa chỉ mã máy trong JSON là
kết quả disassembly của phiên này; người thực hiện phải xác nhận binding
và nhánh khởi tạo trên đúng binary trước mutation.

Hồ sơ chẩn đoán thực ở worktree H1, chỉ đọc:

- `/home/quanpham071204/soc-teleport-H1/SoC/reports/m6-l2/soc-T044-H1/drt0218-and-api-audit.json`, SHA `fce0b3d2c14f23b49d80f0e1c303c928311eec2d72e566636ac4f121c71414e0`.
- `/home/quanpham071204/soc-teleport-H1/SoC/reports/m6-l2/soc-T044-H1-alt/probe1-probe2-diagnosis.json`, SHA `6783ac3c3a3428cadaa07925a8970968d289eaf32e34e0c237bf054a01909000`.

Người thực hiện lưu manifest ánh xạ/nguồn vào reports H1 của mình; không
dẫn nhầm file alt thành file H1 chính hoặc nhận chúng đã ở cây hiện tại.

Log gốc T043 xác nhận `_08989_` chết DRT-0218 sau cảnh báo pin thiếu guide;
TSV cho 206/221 net ngoài target đổi master/location, không có kiểm orient.
JSON chẩn đoán nêu 17.467 cell đổi hướng và 145 net không còn chân chạm
GCell guide. Đây là cơ chế được nguồn DPL và hướng trong DEF hỗ trợ,
**chưa được phiên này tái đo từ ODB**. Hai số 26.659 (chữ ký orient) và
26.356 (pin geometry) chưa cùng định nghĩa/303 net chênh chưa giải thích;
không chọn một số rồi gọi là baseline thống nhất.

Trước Probe 1 xuất danh sách chung theo từng net với các cờ độc lập
`master_changed`, `location_changed`, `orient_changed`,
`pin_geometry_changed`; tính hợp/giao để giải thích chênh lệch. Không
cần đợi khẳng định “đã cô lập trọn vẹn” mới thiết kế cổng: mọi sai khác
ngoài target đều phải chặn. DRT giải quyết được congestion là giả thuyết
cần thử; allow_congestion không chứng minh DRT chắc chắn chạy hết.

## 3. Đo nền trước lượt đầu và chốt displacement duy nhất

### 3.1. Nền điện, tải và đường hold

Trước thực thi, kiểm hoàn tất d theo L54/L55, hash ODB42/51, SDC,
Liberty, resolved và SPEF tương ứng. Probe chỉ xuất phát từ **d42**;
đối chứng RCX mới ba RC + STA chín góc trên chính d42. Có thể dùng đối
chứng d42 của T043 khi chứng minh bằng hash đầy đủ cùng input/SDC/Liberty/
SPEF và 54 metric/4.536 hàng checks khớp; không trộn SPEF stage52 với
ODB42 chỉ vì cùng tag d. Không lấy góc kế thừa stage40 làm STA mới.

Xuất baseline CSV/JSON cho cả chip và 269 target: corner/check, pin/net
tên DB thật và tên chuẩn hóa, master/driver/tải, actual/limit/ratio,
excess, phân lớp `(1;1,25]`, `(1,25;2]`, `>2`, ngoại lệ slew, diode,
HPWL và chiều dài **từng nhánh**/lớp. Chọn top10 theo số chân lỗi và
top10 theo ratio cho slew/cap, đối chiếu snapshot39/41/42/51. Thiếu RCX
giữa các stage thì ghi chưa kiểm, không suy từ tổng dây ra trễ nhánh.

Kiểm lại đồ thị 269 driver, 0 BTerm, driver∩load=0 trước dùng chính sách
dont-touch tối thiểu. Hồ sơ DEF/rà trước cho 1.342 tải trực tiếp gồm
314 tải chức năng + 1.028 diode trên 221 net. **Tải điện** gồm diode;
**neo tương đương** bỏ diode. Ba driver `wire1977`, `wire3585`
(`dlymetal6s2s_1`) và `hold1936` (`dlygate4sd3_1`) là delay tổ hợp có
hàm A, không là ba thanh ghi; sửa cách phân loại 266+3 của alt. Kiểm
lại Liberty/đồ thị thật, không hardcode 269/1.342 nếu nguồn khác hash.

Lập `target-anchors.json`: driver và tải chức năng gốc, truy xuyên mọi
buffer mới, giữ parity không đảo, không vòng/đứt tải, UNMAPPED=0. Đồng
thời lập hold-paths chín góc **thực sự qua target**, không chỉ lấy path
tốt chung của input/macro: endpoint/startpoint, target đi qua, min data
delay, launch/capture clock latency, full-precision slack và query limit.
Đo riêng input/resetn, tới macro, toàn chip và root/lá clock để nhận biết
ký sinh clock ngoài phạm vi thay đổi. Report chọn lọc thiếu đường thì
query, không coi thiếu hàng là không có path hoặc actual=0.

### 3.2. Kết quả sàng lọc hình học trong phiên hợp nhất

Đã dùng Python chỉ đọc DEF d42 + LEF PDK ghim, không dùng OpenROAD/Docker.
Có 117.957 instance: 36.856 PLACED, 81.101 FIXED theo DEF. PLACED gồm
9.801 N, 9.634 FS, 8.721 FN, 8.700 S. DEF không phân biệt FIRM/LOCKED:
16 FIRM và 81.085 LOCKED là số dẫn từ hồ sơ ODB trước, chưa tái kiểm.
Có 3.707 đoạn row, site 0,460 × 2,720 µm, 95.754 khoảng trống sau trừ
bbox cell cũ. Không tháo filler từ stage51 để thay kết quả của stage42.

Phép đo cố định để chọn một giới hạn cho Probe 1:

1. Với mỗi target, lấy tâm bbox LEF của từng chân chức năng trực tiếp,
   biến đổi theo hướng DEF N/FS/FN/S, bỏ diode khỏi tập điểm.
2. Chọn seed là trung điểm hộp bao các tâm chân chức năng. Đây là
   **seed screening**, không nhận là vị trí Steiner thực mà resizer sẽ chọn.
3. Trừ toàn bộ cell cũ khỏi rows d42, thử origin nằm trên site cho cell
   một hàng. Tối thiểu hóa `max(abs(dx),abs(dy))`; hòa thì lần lượt chọn
   tổng Manhattan, y, x, tên row nhỏ hơn. Mỗi target xét độc lập.
4. Kiểm cả rộng 1,380 µm (buf_1) và rộng 10,120 µm (buf_16, rộng nhất
   trong tập buf/clkbuf LEF khảo sát, kể cả cell có thể bị dont-use).
   Dùng trường hợp rộng hơn để chọn displacement; không có nghĩa cho
   resizer quyền dùng cell vốn bị loại.

| Bề rộng khảo sát | Min / trung vị / p90 / max khoảng cách L∞, µm |
|---|---|
| 1,380 µm | 0,10875 / 218,7975 / 220,1575 / 220,2375 |
| 10,120 µm | 1,2025 / 218,7975 / 220,225 / **221,5975** |

Trường hợp max của bề rộng 10,120 là `net9095`: seed
`(1951,620; 885,2775)` µm; site origin `(2131,180; 663,680)` µm,
`ROW_240`, N. dx=179,560, dy=221,5975, Manhattan=401,1575 µm.
Seed trong vùng macro giải thích tại sao 50 µm không được phép mặc nhiên
coi là đủ. Đây không là phép đo dây mới hay DPL đã chạy.

**Chốt `T044_H1_MAX_DISPLACEMENT_UM = 225`, truyền scalar
`detailed_placement -max_displacement 225`.** Quy tắc chọn trước chạy:
`5 * ceil(221,5975 / 5) = 225 µm`, cùng một giới hạn cho X/Y. Khi quy
đổi lưới theo làm tròn xuống, 489 site=224,940 µm và 82 row=223,040 µm
vẫn vượt max screening. Phải đọc wrapper ghim để lưu cách làm tròn thật;
audit độc lập khoảng dịch thực ≤225 µm trên mỗi trục, không dựa riêng
vào cờ. Không truyền 0, không duy trì hai cặp 50/20 và 50/50 để chọn sau.

**Giới hạn:** chưa kiểm site đồng thời cho nhiều cell, exact pin geometry
trong ODB, seed/master thực sau khóa driver, padding/resolved mới, legalize
hoặc pin access. Cell resizer thực có thể khác seed screening; nếu DPL
không đặt được trong 225 hoặc checker không qua thì FAIL có tính lượt,
không tự nâng displacement. Probe 2 điện và full kế thừa vẫn giữ 225.
Muốn đổi chính displacement vì lỗi cô lập thì phải đăng ký là **duy nhất
một sửa đổi kỹ thuật**, rà lại đề, không kèm thay margin/length.

Hash input phép đo và mã tái lập chỉ đọc ở phụ lục; không lưu thêm file
trong phiên này. Đó là số sàng lọc đã tính, không phải số placement đạt.

## 4. Cơ chế bảo vệ và chuỗi guide duy nhất

### 4.1. Manifest và khóa theo instance (F1, F4)

Trước sửa lưu manifest **mọi instance cũ** theo tên DB nguyên gốc:
master, getLocation, getOrigin, orient, bbox cell/từng pin, placement
status, dont-touch gốc, và toàn bộ kết nối. Lưu cả net dont-touch gốc,
tập BTerm/ITerm, wire/via/guide canonical. Tên chuẩn hóa chỉ là khóa
phụ, phải ánh xạ 1–1; không ghép nhầm tên có dấu thoát ngoặc vuông.

- Chỉ đổi instance mà `placement_status_before == PLACED` sang FIRM,
  bằng binding OpenDB công khai `setPlacementStatus` đã xác minh. Dùng
  manifest để biết tập, không vòng theo số hardcode 36.856/117.941.
- Giữ nguyên FIRM/LOCKED/COVER/instance vật lý vốn fixed, macro và
  mọi trạng thái khác. Nếu có trạng thái bất ngờ thì dừng để phân loại.
- Trong audit giữa chuỗi, status hợp lệ là ánh xạ tạm PLACED→FIRM của
  đúng tập này; không đòi bằng trạng thái cuối khi đang khóa tạm.
- Khóa còn hiệu lực trong **mọi legalize**, kể cả internal GRT và
  block antenna bổ sung qua các tiến trình. Lưu manifest cùng snapshot
  trung gian; một bước mới phải đọc lại và kiểm khóa, không đoán theo
  tên PLACED của bước trước. Cell mới đã legal thì khóa FIRM khi đi vào
  vòng antenna sau để không tự trôi; diode mới phải legal rồi kiểm tiếp.
- Sau antenna cuối, khôi phục **từng instance cũ** về đúng status gốc;
  status_after=status_before cho 100% cell cũ. Cell mới có trạng thái
  hợp lệ đã khai riêng, không lấy danh sách cell mới để thay bản lưu.
  Kiểm lại placement, hướng, tọa độ và pin bbox sau khôi phục.
- Lỗi giữa chừng: giữ snapshot/exit lỗi trước, phục hồi trên bản làm
  việc nếu có thể để chẩn đoán, không xuất state thành công hoặc nuốt
  lỗi trong finally. Không ghi đè ODB nguồn.

Đây là đổi trạng thái công khai, không di chuyển cell hoặc sửa API nội
bộ. Không dùng place_cell trong công thức chính; nếu một đề sau dùng nó
phải giữ cảnh báo getOrigin≠getLocation ở hướng gương, không chép sai
tọa độ bbox vào setOrigin. Đề này không cấp hai lựa chọn thao tác status.

### 4.2. Dont-touch tối thiểu và nguồn

Đặt dont-touch trên 34.727 net tín hiệu/clock ngoài 269 target, gồm 578
clock; hai net nguồn VPWR/VGND được theo dõi riêng. Chỉ đặt dont-touch
instance trên **269 driver target**, không khóa toàn 116.615 instance
hay khóa 1.342 tải mù quáng. Cổng đồ thị trước chạy phải xác nhận driver
và tải không giao; nếu cascade khác thì dừng và sửa đề, không áp chính
sách cũ. Các net protected chặn resizer sửa mạng không thuộc H1, còn
driver dont-touch chặn resize cell lái target.

Không tự gỡ dont-touch vốn có trên tải để ép nhánh makeRepeater chạy.
Nếu cờ gốc làm công thức không áp dụng được, ghi chặn trước mutation.
Sau chuỗi, chỉ gỡ cờ do H1 thêm, khôi phục cờ gốc trên từng net/instance;
không unset_dont_touch hàng loạt làm mất ràng buộc của nền.

Net nguồn được phép thêm đúng chân VPWR/VPB, VGND/VNB của cell mới theo
global connections của nền. Không thêm dây PDN, không đổi chân nguồn
cell cũ. Kiểm cờ dont-touch không ngăn global_connections nối nguồn:
gỡ đúng cờ tạm tại thời điểm cần, audit rồi khôi phục; không bỏ audit
nguồn vì bước write_views còn ở sau. Mọi cell mới phải đủ nguồn trước
cổng DRT và kiểm lại sau antenna/filler.

### 4.3. Chuỗi P2 giữ dây/guide: giả thuyết cần kiểm (F3)

Chọn **một** chuỗi từ H1-alt. Không trộn write_guides/read_guides của A
với repair_antennas của B. Không cho collateral rồi chỉ ghi số.

1. Nạp d42 mới với cấu hình route/RC/SDC/Liberty đúng nền. Đối chứng
   điện theo mục 3; lưu/audit manifest, khóa status/dont-touch như trên.
2. Xác nhận antenna chi tiết 0/0. Gọi công khai **một lần**
   `repair_antennas <diode-master-của-nền> -iterations 1 -ratio_margin 0`
   làm ứng viên khởi tạo FastRoute. Audit tức thời: 0 diode/cell/net mới,
   0 thay đổi cell/kết nối/nguồn/wire/via/guide ngoài status/cờ tạm.
   Nếu có thay đổi vật lý hoặc không chứng minh đúng nguồn thì FAIL.
   Đây không là block sửa antenna thứ ba. Không gọi nguyên script
   T040 để khởi tạo vì script bỏ repair khi checker đã trả sạch.
3. `global_route -start_incremental -allow_congestion` trước mutation.
   Nạp RC placement như cha, `estimate_parasitics -placement`, lưu
   report annotation sau estimate để giải thích mọi driver chưa phủ.
   Không gọi estimate -global_routing, không vô tình import guide toàn
   chip. Đủ annotation cho target là cổng, không dùng số trung gian
   chưa link làm đầu vào sửa.
4. Đúng **một** `repair_design -max_wire_length 0 -slew_margin 40
   -cap_margin 40 -verbose`. Lưu ngưỡng thực RSZ-0058 (cha báo 6.335 µm),
   master/net/cell mới và seed ban đầu của từng cell mới trước legalize.
   Audit ngay sau repair; nếu cell cũ đổi master/vị trí/hướng hoặc
   ngoài target đổi kết nối thì abort trước placement/DRT.
5. `detailed_placement -max_displacement 225`, `check_placement -verbose`;
   chỉ cell mới được thay vị trí. Lưu delta từng cell mới trên mỗi
   trục; audit cell cũ gồm orient/pin geometry. Không rerun DPL với
   giới hạn lớn hơn trong cùng lượt.
6. `global_route -end_incremental -allow_congestion -verbose` khi cell
   cũ còn FIRM. Lưu congestion và tập net dirty/thực route có thể quan
   sát công khai. Kiểm trước DRT theo mục 5. Không gọi trực tiếp các
   helper C++ `initFastRoute`, `updateDirtyNets`, `getCongestionNets`,
   dbWire_destroy hoặc truy cập routes_ để cưỡng bức kết quả.
7. Qua cổng mới chạy một DRT chính với lớp/seed42/64 iteration như
   T040 → checker/disconnected/nguồn → block antenna T040 ≤4 vòng,
   margin0 → audit toàn bộ sau antenna → khôi phục status/cờ gốc →
   kiểm placement/nguồn/neo → RCX mới ba RC → STA mới đủ chín góc.

Call khởi tạo và cặp incremental phải chạy trong cùng router context
với mutation; không ghi ODB rồi khởi động một router mới giữa start/end.
Nếu không có binding công khai hoặc không thể giữ context thì dừng.
Các tên helper ở mục nguồn chỉ để tra cơ chế, không là API được phép gọi.

**P2 chưa được chứng minh no-op hoặc bảo toàn wire/guide trên d42.**
Không đổi sang GRT toàn chip/read_guides/set_nets_to_route khi gặp lỗi.
Không hiểu allow_congestion là nới giới hạn DRC: lưu overflow, yêu cầu
DRT hoàn tất/DRC0 và mọi checker cuối như cũ. Bất kỳ dây/guide ngoài
target bị đổi là FAIL của phiên bản giữ nguyên dây, không chuyển giữa
lượt sang chấp nhận collateral của bản A.

## 5. Cổng probe, dự đoán số và quy tắc mỗi lượt một thay đổi

### 5.1. Audit bắt buộc trước DRT và sau antenna

Các bất biến phải chạy tự động và trả lỗi cứng, không chỉ in số rồi đi
tiếp như T043. Audit sau khởi tạo, repair, placement, incremental GRT,
trước DRT, sau DRT, **sau từng vòng antenna và sau antenna cuối**:

- 0 instance cũ resize/move/flip; cell master/location/orient/pin bbox
  bất biến; 16 macro bất biến. Kết nối tại target được tách theo neo
  đã khai, còn ngoài target tập ITerm/BTerm/hướng chức năng bất biến.
- `outside_target_changed=0/34.727`; riêng danh sách 221 net T043 từng
  đổi là 0/221 và clock 0/578. Hai nguồn được chấm riêng, chỉ cho thêm
  chân mới đúng manifest, PDN và mọi chân cũ bất biến.
- Wire/via/guide chuẩn hóa ngoài target có **0 thay đổi hình học**, cả
  mất wire lẫn wire vẫn tồn tại nhưng đã reroute. So layer/rectangle/
  via/đầu nối; không so ID, con trỏ hoặc thứ tự serialization.
- Tập route được phép là 269 net gốc H1 cộng net mới truy từ chúng;
  không mở rộng bằng cách gọi net bị collateral là target mới. Mọi
  net gốc bị tách phải bỏ dbWire của trạng thái trước tách **trước khi
  vào DRT**; mọi net đa chân mới/đổi
  có guide nối được tới đúng pin. Không chỉ kiểm `guide_count > 0`.
- Cell mới legal, mỗi trục dịch không quá225, nguồn đủ; target neo và
  parity đúng, UNMAPPED=0, không multi-driver/loop/disconnected pins.
  Diode antenna mới chỉ thuộc hậu duệ target đã khai; đụng mạng ngoài
  H1 là FAIL phạm vi. Audit diode cũ theo cell cũ như mọi instance khác.

Trong lúc đang khóa cho phép đúng status tạm đã khai; **sau phục hồi**
mọi placement_status và dont-touch gốc phải khớp manifest theo instance/
net. Audit cuối sau antenna không được bỏ vì trước DRT đã sạch. Full
filler/tap mới được phân loại rõ; không miễn mọi cell mới dưới nhãn
“filler”. So sánh với baseline cùng stage khi kiểm vật lý/filler.

### 5.2. Dự báo cụ thể cho Probe 1 (F6)

Đây là **giả thuyết số đề xuất đã điền**, không là số đo sau sửa. Dựa
trên nền 350/229 của H1 ở max/SS, đặt giả thuyết thận trọng giảm khoảng
1–10% số chân ở góc đó. Lịch sử T043 có 36 net được buffer và 44 buffer
mới, nhưng còn resize 193 cell; khóa driver sẽ đổi hành vi, nên dùng
khoảng thử nửa đến gấp đôi cho số net/buffer, không chép 44 thành lời hứa.
Không dùng tổng +46 buffer T043 làm số cell mới: +2 là delay cell cũ bị
resize thành clkbuf; H1 cấm phép đó.

| Đại lượng, thời điểm chấm | Điểm/khoảng dự báo Probe 1 | Ngưỡng chấp nhận để mở full |
|---|---|---|
| DRT/GRT/RCX/STA sau sửa | Chuỗi hoàn tất, 0 lỗi công cụ | Hoàn tất thật; không lỗi GRT/DRT/DPL/RCX/STA |
| Cell cũ resize/move/flip; phạm vi/clock/wire/guide | 0 từng loại | 0 ở mọi mốc; status/cờ gốc khớp sau phục hồi |
| H1 slew max/SS sau RCX cuối | 315–346 chân (nền350) | ≤346; cải thiện nhiều hơn khoảng vẫn có thể qua cổng |
| H1 cap max/SS sau RCX cuối | 207–226 chân (nền229) | ≤226 |
| Toàn chip max/SS nếu nhóm H3 giữ lỗi cũ | 316–347 slew, 262–281 cap | ≤347 slew, ≤281 cap, không chân lỗi mới ngoài tập lỗi cha |
| Mỗi góc khác: toàn chip/target sau RCX | Không vượt từng hàng nền mục1 | Không góc nào xấu thêm; chấm riêng tên chân, không chỉ tổng |
| Net target gốc được tách chèn đệm | Điểm36; khoảng18–72/269 | 1–72; báo thêm số target đổi kết nối theo định nghĩa riêng |
| Buffer mới/tổng DB cuối, không inverter | Điểm+44/9.348; khoảng+22..88 / 9.326..9.392 | Tăng1..88, toàn bộ do cell mới, 0 resize cell cũ |
| Diode cuối/tăng do antenna | 2.499–2.587 / 0–88 | Không xóa/resize diode cũ; tổng≤2.587, khai mỗi vòng |
| Setupmin chín góc sau RCX | 4,0–5,5 ns | ≥4,0 ns và 0 path âm mỗi góc |
| Holdmin chín góc sau RCX | 0,010–0,060 ns | ≥0,010 ns và 0 path âm mỗi góc |
| Worst ratio H1 slew/cap, chín góc | ≤1,66282 / ≤1,43098 | Không vượt các giá trị này, không lỗi mới ở cell mới |
| Worst ratio cap toàn chip | ≤1,5837808417997097 | Không vượt nền; còn macro H3 không là ngoại lệ cap |
| Antenna, routing DRC, disconnected pins | 0 net/0 pin; 0; 0 | Bắt buộc 0 trên dây cuối |
| KLayout/LVS/Magic trên ứng viên | Dự báo full: 0/khớp/0 ngoài macro | Chưa chạy ở probe thì CHƯA KIỂM, không tự điền0 |

Khoảng diode là dự báo/ngưỡng ngân sách chọn ứng viên, không là suy luận
mỗi buffer chỉ cần một diode. Dự báo 1–10% là giả thuyết thực nghiệm có
thể sai, không được trình bày như kết quả tính RC. Mục tiêu dài hơn là
H1 sạch, nhưng không gán dự báo sạch269 khi placement chưa đủ mô hình.

Lưu thêm worst actual/limit ns/pF, đặc biệt nền worst slew1,247115 ns
và cap0,286196 pF; các ratio phải tính với giới hạn đúng từng chân.
Giới hạn từ CSV đã làm tròn cần đối chiếu report/Liberty đầy đủ trước
chốt, không nới threshold do làm tròn. Không exempt cap hay lỗi trên
buffer/diode mới. Các chặn setup/hold chặt hơn SPEC slack≥0, là điều
kiện chọn thử nghiệm, không sửa đặc tả/thư viện.

**Trước mỗi lượt:** đối chiếu phép đo nền đầy đủ ở mục3 với dự báo, ghi
nguồn, hash/script/config/manifest, cha, tag, một diff và bảng dự báo
trong commit cục bộ. Committer time phải trước started UTC; invocation
ghi HEAD thật và source hash lúc chạy/sau chạy. Nếu phép đo đọc thêm
bác giả thuyết, dừng và sửa/rà/commit đề trước started, không chạy xong
rồi sửa dự báo lịch sử. Phiên hợp nhất không commit; chưa có quan hệ
committer<started của lượt H1 mới để xác nhận.

Sau chạy chấm nguyên từng dự báo ĐÚNG/SAI/CHƯA KIỂM, **tách khỏi** PASS/
FAIL cổng và (a)–(e). Cải thiện vượt khoảng dự báo thì chấm dự báo SAI
nhưng có thể PASS ngưỡng; không xóa lịch sử để gọi mọi kết quả là đúng.

### 5.3. Cách dùng hai probe và tag

| Vai trò | Tag mới dự kiến | Nền snapshot/cha | Một thay đổi được phép |
|---|---|---|---|
| Probe 1 | soc-T044-H1-1 | d42; comparator tham số T043-probe2 | Module bảo vệ cell + guide đã định nghĩa ở mục4, margin40/40, length0, displacement225 |
| Probe 2, tùy cần | soc-T044-H1-2 | d42, công thức Probe1 làm comparator | Chỉ một sửa đổi kỹ thuật cô lập **hoặc** đúng một tham số điện |
| Full đầu, nếu được cấp | soc-T044-H1-3 | d | Mang đúng module/công thức probe đã qua cổng, không tuning thêm |
| Full sau, nếu được cấp | soc-T044-H1-4 | Cha đã hoàn tất được chỉ định | Diff riêng một thay đổi, duyệt và dự báo riêng |

Kiểm tag chưa tồn tại trước chạy; không resume/reuse tag gãy, không
sửa source trong lúc chạy. Nếu tag dự kiến đã dùng thì xin điều phối
chọn số chưa dùng trước đăng ký, không ghi đè. Vai trò probe/full ghi
trong invocation, số đuôi không thay sổ đếm ngân sách.

Probe1 là thay một **cơ chế tích hợp** sửa lỗi bảo vệ/guide của T043,
không tự nhận cả chuỗi có duy nhất một lệnh Tcl khác. Các tham số điện
của comparator thật giữ nguyên. Probe2 không được vừa tăng displacement
vừa đổi margin hay mở320. Nếu chuỗi Probe1 sạch nhưng hiệu quả chưa đủ,
ứng viên ưu tiên cho Probe2 là **chỉ max_wire_length 0→300 µm**, có số
HPWL/RCX/hold hỗ trợ trước đăng ký; cả hai margin40 và displacement225
giữ nguyên. Nếu số bác cách chọn đó thì chưa chạy Probe2, rà lại một
lựa chọn duy nhất. Không quét nhiều tham số hoặc lặp repair trong tag.

Nếu Probe1 gãy kỹ thuật, Probe2 chỉ sửa đúng một nguyên nhân đã cô lập,
được rà lại và có dự đoán riêng; nó thay lượt thử điện, không mở probe3.
Hai probe đều bắt đầu từ bản sao d42 :ro, không dựng lại d. Liệt kê
API/help/đo chỉ đọc không tính probe; mọi lượt đã gọi init có khả năng
sửa/repair/place/route thì tính dù fail sớm. Không tạo “probe cơ chế”
ngoài sổ để thử nhiều chuỗi rồi chỉ tính lần thành công.

Cổng full chỉ mở khi probe chạy trọn, scope/placement/nguồn/neo/guide
đạt, antenna/routing/disconnected0, RCX ba RC/STA chín góc mới đạt các
ngưỡng đã đăng ký. Exit2 chỉ có thể chấp nhận cho cổng kỹ thuật nếu
deferred slew/cap đúng tập đã giải thích, không lỗi công cụ và mọi
bước cần đo đã hoàn tất; vẫn không có nghĩa đạt (e). Exit2 do DRT
là FAIL. Gãy ở bước nào, mọi số sau bước ấy là **chưa kiểm**, không0.

## 6. Flow đầy đủ, bằng chứng hoàn tất và signoff

Chỉ chạy full khi probe qua cổng, có chữ phê duyệt tường minh của Claude
trong `AI/T044-H1-RASOAT-DE.md` gắn đúng bản merged/hash/công thức và
được cấp lượt/thứ tự trong bốn full chung. Bản rà cũ “cần sửa” không là
phê duyệt merged. Đưa bước H1 ngay sau `SoC.RepairAntennasPostDRT` gốc
(stage42), trước filler/signoff. Giữ T040 làm cha flow, toàn bộ RCX,
STA chín góc, streamout, KLayout, Netgen LVS và checker sau đó; lưu
step list/source/resolved để chứng minh không làm rơi bộ kiểm.

Tại điểm chèn kiểm signature/source/site/đồ thị so với manifest probe.
Không tái lập được nền thì dừng, lượt full ấy vẫn tính; không đổi vị
trí macro, nới displacement hay chọn thêm can thiệp trong full. Các
biến riêng mang tiền tố `T044_H1_*`, khai là biến H1, không gọi là biến
có sẵn OpenLane. Rewrite đường dẫn config để giữ nguồn input như cha;
diff resolved chỉ gồm module H1/đường dẫn tương đương đã chứng minh.

**Trần vòng từ bản chính:**

- Probe: một call khởi tạo phải no-op vật lý, một cặp incremental,
  đúng một repair_design, một DRT chính, một block antenna ≤4 vòng
  margin0, mỗi vòng một repair và một DRT. Tối đa5 DRT tường minh.
- Full: giữ block antenna gốc≤4 vòng, thêm một call khởi tạo phải no-op,
  một repair_design/DRT H1, block antenna bổ sung≤4 vòng. Tổng≤8 vòng
  antenna, ≤9 lần DRT thêm ngoài DRT gốc. Các iteration bên trong một
  DRT không là lượt flow mới; phải giữ số iteration/seed đã ghi.
- Không vòng điện thứ hai, không vòng sửa hold/route cứu ngầm. Gãy
  không restart cùng tag. Call init chèn diode/route là FAIL, không
  biến thành block antenna thứ ba hoặc ngân sách 4+4+1.

Trước đọc số: kiểm started/finished UTC, mã thoát gốc lưu trước collector,
dòng hoàn tất từng công cụ, report/state không rỗng, mtime trong bước,
hash input/output và kernel trước/sau. So nội dung OOM sau bỏ nhãn ctime
có thể đổi; không đọc được kernel thì ghi chưa kiểm OOM, không suy không
OOM. Collector và audit phải có nhánh thành công/thất bại đầy đủ.

Đọc STA sau antenna/reroute cuối và RCX mới ở cả chín góc, không metric
kế thừa state. Xét dấu bằng full precision. Lưu STA_MAX_VIOLATOR_COUNT
(d null, Tcl dùng999999999), query limit, số path thực xuất và nghĩa
`find_timing_paths -unique_paths_to_endpoint`/slack<0; không gọi đó là
mọi đường logic. Báo worst toàn chip và các tập target/input/resetn/
macro riêng, cùng min data delay/clock latency từng đường so d. Thêm
buffer có thể làm dữ liệu nhanh hơn hoặc đổi ký sinh, không đoán lợi hold.

Nếu timing âm bất kỳ góc: giữ hồ sơ, so data/launch/capture của đúng
path âm với d, quay về cha có timing dương; không thêm sửa hold trong
lượt đang chạy. Thử cứu hold cần lượt mới, một thay đổi, còn ngân sách
và phê duyệt riêng. H1 giữ clock cả hình học nhưng vẫn đo clock/STA
để không bỏ sót coupling hoặc audit thiếu.

Sau mỗi full, bắt buộc: antenna0 net/0 pin trên dây cuối, routing DRC0,
KLayout XML có248 category duy nhất/0 item và `Total elapsed`; Netgen
`Circuits match uniquely`, 0 khác biệt, `LVS Done`; đếm diode/buf/clkbuf
từ DB cuối, phân biệt cell mới và cell cũ, không dùng counter tiến
trình con của antenna. Lưu kết quả cả khi fail; không dùng số sạch d
thay số ứng viên. Báo cáo probe chưa chạy GDS check phải ghi chưa kiểm.

**Đạt H1 riêng:** 269 target và hậu duệ hết lỗi slew/cap đủ chín góc,
0 lỗi điện mới, mọi bất biến và timing/kiểm cuối đạt trên thiết kế mới.
Probe có cải thiện đủ ngưỡng chỉ là qua cổng nghiên cứu, không là H1
sạch hoặc chip đạt(e).

**Đạt(e):** toàn chip từng góc 0 slew ngoài ngoại lệ và 0 cap, kể cả
cell/diode mới. Ngoại lệ chỉ slew tại đúng208 tên addr0[0..8]/wmask0[0..3]
trên16 macro, giao đúng tên vi phạm từng góc; không trừ cứng208, không
miễn cap/clock/dout0/clk0. Giữ số slew thô lẫn ngoài ngoại lệ.

**Đạt tiêu chí10:** trên cùng thiết kế/GDS, thêm setup/hold≥0 và0 path
âm từng góc, antenna0, routing0, LVS khớp, KLayout0 và **Magic0 ngoài
macro trên chính GDS ứng viên**. Chỉ chạy Magic khi có ứng viên phù hợp,
kiểm RAM/swap, không chạy chồng flow/probe. Giữ `DRC Checking DONE`,
exit/mtime/hash và kiểm OOM; lấy outline16 macro từ DEF cuối, không bỏ
box cắt biên chỉ vì tâm trong macro. Chưa chạy xong thì(a) chưa kiểm đủ.
Giữ giới hạn Liberty macro TT-only dùng lại ss/ff, năm rule KLayout SRAM
được loại sẵn và Magic không kết luận bên trong macro; không thêm ngoại lệ.

## 7. Phạm vi file, worktree, tài nguyên và ngân sách (F9, F10)

Ba worktree H1/H2/H3 được kiểm hiện cùng commit gốc
`d791c9a85c3d9f2bd494635cb919c9f74ee545e1`, đang detached. Cây đang viết
đề có HEAD đầu phiên `29c67c589a27a0e15c209b10bed37779957362a0`; không coi HEAD này là
commit gốc chung. Khi được giao thực thi, dùng nhánh cục bộ riêng ở
`/home/quanpham071204/soc-teleport-H1` từ commit gốc đã điều phối, kiểm
lại hash/common-base và mang đúng đề merged được phê duyệt vào nguồn
thực thi. Không tự sửa/reset các worktree khác, main hoặc nguồn chung.

Mọi source mới H1 nằm dưới **`SoC/reports/m6-l2/soc-T044-H1/`**:

- `source/flow_t044_h1.py`, `run_t044_h1.sh`, `repair_electrical_t044_h1.tcl`,
  `repair_antennas_t044_h1.tcl`, `collect_t044_h1.py`, `audit_t044_h1.py`,
  script đo baseline và `config-T044-H1-*.json` trong source/.
- `baseline/`, `preflight/`, manifest/nguồn trích, `experiments-entry.md`,
  thư mục bằng chứng chọn lọc riêng từng tag và sổ tiêu lượt của hướng.
- Runtime/raw runs của H1 đặt trong thư mục tạm/ignored riêng dưới
  reports H1; không ghi đè `SoC/openlane/soc/runs/soc-25mhz-T042-d`.
  Không commit raw DB/DEF/SPEF/GDS, runs/ hoặc log>1MB.
- File AI chỉ `AI/T044-H1-*` được giao cho vai thực thi/rà; báo cáo
  `BAOCAO.md`/`RASOAT.md` riêng. Không tự viết thay kết quả rà độc lập.

Source wrapper được import flow T040 nguyên bản qua đường dẫn đã hash;
không sửa `SoC/openlane/soc/flow_t040.py`, config/Tcl T040/T042/T043 hay
thêm file vào thư mục dùng chung đó. Quyền thực thi chung không tự mở
rộng allowlist này. H1 chuẩn bị mục EXPERIMENTS trong
`experiments-entry.md` và commit cùng dự đoán trước started; người tích
hợp có quyền ghi file chung chép đúng mục/hash, ghi mốc tích hợp. Trước
chạy phải có ánh xạ mục T044-H1 đã đăng ký, hoặc quyết định tường minh
của người điều phối chấp nhận entry cô lập là hồ sơ đăng ký chờ tích
hợp; không giả vờ đã cập nhật EXPERIMENTS. H1 không tự sửa file chung
để giải quyết mâu thuẫn phạm vi của yêu cầu gốc.

Quy tắc tài nguyên áp cho phiên thực thi sau:

- Nguồn ODB d, PDK chung mount`:ro`, image ghim, `--network=none
  --pull=never --memory=8g` cho container đọc/probe; chỉ output H1 ghi.
- Điều phối hai slot container bằng **hai khóa chung do một người
  cấp**, giữ khóa suốt đời container; không chỉ docker ps rồi cùng
  khởi chạy gây đua. Không tự dừng container của hướng khác. Xác minh
  lịch container thực tế trước khi nhận slot; chưa triển khai khóa
  hoặc không có trạng thái chung thì chưa chạy song song.
- Full chỉ một/laptop, giữ `flock ~/.openlane.lock <runner-đã-duyệt>`
  suốt lượt và lưu bằng chứng lấy khóa. Magic cần chế độ độc quyền
  cùng cơ chế điều phối loại trừ cả probe nặng/full; Magic không chồng
  với bất kỳ flow. Không chỉ tạo khóa mới mà các phiên khác chưa dùng.
- Sổ chung do điều phối cập nhật/cấp lượt tuần tự trước start, gồm
  H1/H2/H3, tag/HEAD/role/started/số đã tiêu; sổ H1 dẫn về mục đã cấp.
  Không mặc định còn4 full vì chỉ thấy H1 chưa dùng.

Ngân sách **toàn T044:6 probe,2 mỗi hướng;4 full chung**. H1 không tự
giữ2 full vì có hai dòng full dự kiến. Mọi probe đã bắt đầu init/repair/
place/route, full gãy/site mismatch/cứu hold đều tính. Đo chỉ đọc không
tính probe; Magic trên GDS ứng viên không là full mới, vẫn chịu khóa.

Dừng H1 nếu thiếu nguồn/binding công khai, chuỗi không giữ phạm vi,
giả thuyết bị số bác hoặc hết2 probe/lượt full được cấp. Dừng riêng H1
không là dừng toàn T044 khi H2/H3 còn ngân sách/ứng viên. Dừng toàn đợt
khi có ứng viên đạt(e) và Magic ngoài macro đúng GDS hoàn tất, hoặc hết
ngân sách, hoặc cả ba hướng bị loại bằng số. Hai probe thất bại là
“cơ chế đã thử chưa đạt/hết ngân sách”, chưa là trần vật lý đã chứng minh.
Chưa đạt thì giữ d hoặc cha full đã kiểm timing dương/(b)–(d), nộp
bằng chứng để Quân quyết; không tự nới SPEC hay mở đợt mới.

## 8. Điều cấm, hồ sơ nộp và đối chiếu F1–F10

Cấm sửa RTL/firmware/SPEC/SDC/config mặc định, flow NNA; đổi khuôn3300×3100,
floorplan/macro/halo/obstruction/PDN; nới giới hạn Liberty/LEF, thêm ngoại
lệ/bỏ góc/tắt checker/giấu số thô; nâng image/binary/PDK hoặc sửa API nội
bộ/ECO không công khai (`rsz::repair_net_cmd`, `_db*`, journal). Không
chèn ECO thủ công H3 trong H1. Không commit runs/raw DB/DEF/SPEF/GDS hoặc
log>1MB, khóa/token/mật khẩu/dòng ghi công AI; không push, sửa main hoặc
hướng khác. Chỉ gọi API công khai đã xác minh, không trực tiếp gọi helper
nội bộ dù helper được nhắc trong nguồn. Không báo đạt khi chưa chạy.

Khi thực thi, nộp source thực dùng/config/resolved/step list, manifest
nguồn d42/51/SDC/Liberty/SPEF, phân loại/hold-path/neo, chẩn đoán và
measurement script; mỗi tag có prediction commit/HEAD/committer/started,
invocation, exit flow và collector riêng, finished/kernel, audit từng
mốc (kể cả cuối antenna/status/nguồn/wire/guide), ODB raw ngoài Git và
trích bằng chứng nhỏ, chín checks/CSV trước-sau, diode/buffer và mọi
checker đã chạy. Bảng prediction giữ nguyên lịch sử và chấm từng hàng.

`AI/T044-H1-BAOCAO.md` mở đầu≤10 dòng có kết quả, ngân sách, bản giữ và
trạng thái(a)–(e); phần chi tiết có lỗi/cách xử lý, bảng9 góc, đường hold,
lý do dừng, **đã kiểm/chưa kiểm**, bài học để Claude ghi sổ. Nộp mục
EXPERIMENTS theo quy tắc tích hợp trên. Phiên khác rà độc lập vào
`AI/T044-H1-RASOAT.md`; tự kiểm không thay rà độc lập, Claude duyệt cuối.

| Phát hiện bản rà | Cách xử lý trong đề hợp nhất |
|---|---|
| F1 | Manifest/status từng instance, chỉ PLACED→FIRM, phục hồi đúng từng cell sau antenna. |
| F2 | Giữ40/40,length0; displacement225 duy nhất từ screening; Probe2 chỉ một trường. |
| F3 | Chỉ nghiên cứu P2; audit no-op ngay sau init và0 collateral; không trộn read_guides. |
| F4 | Audit đầy đủ trước DRT, sau mọi antenna và sau khôi phục; nguồn tách khỏi34.727 net. |
| F5 | Dẫn hai JSON ở đúng worktree/thư mục-alt, manifest ánh xạ; cập nhật D3 hiện đã có. |
| F6 | Bảng dự báo số đã điền, phân biệt dự báo/ngưỡng/thực đo, commit trước started. |
| F7 | Hạ mức khẳng định chẩn đoán; giữ17.467/145 là dẫn lại, yêu cầu giải thích26.659/26.356. |
| F8 | Delay cell là tổ hợp; tải314+1.028 diode khác neo chức năng; đo lại đồ thị sau khóa. |
| F9 | Trần repair/antenna/DRT, lượt gãy tính; slot khóa/sổ chung; không tự giữ full. |
| F10 | Source trong reports H1, allowlist rõ; EXPERIMENTS qua tích hợp; common-base cụ thể; phân biệt dừng H1/toàn đợt/bất khả thi. |

## 9. Đã kiểm và chưa kiểm của phiên hợp nhất

**Đã kiểm:** đọc các tài liệu được giao, nguồn/hồ sơ ở mục2; tự đếm4.536
hàng CSV và bảng9 góc, nhóm H1/H3; kiểm margin cha từ input-config/Tcl;
đọc DEF/LEF và tính screening269 seed để chốt225; đếm trạng thái/hướng
DEF; băm ODB42/51, DEF, LEF, hai JSON và tài liệu đầu vào; kiểm đường
dẫn hiện có, common-base ba worktree. Các phép tính Python chỉ đọc,
không tạo ứng viên placement. Đã đọc tài liệu chính thức hiện hành;
nguồn ghim được dẫn lại có nêu giới hạn, không giả là tải lại thành công.

**Chưa kiểm:** binding Tcl trong binary ghim, chi tiết FIRM/LOCKED của
ODB, disassembly/17.467/145/chênh303 net, seed/master thực và site đồng
thời của resizer, annotation sau estimate, P2 no-op/bảo toàn guide/dây,
DRT/antenna/RCX/STA sau sửa, mọi signoff H1, clock/hold đường target đo
mới, tài nguyên/ngân sách thực toàn máy và chữ phê duyệt/cấp full. Chưa
có commit dự đoán trước started cho lượt H1 mới; không tuyên bố H1
khả thi hoàn toàn, bất khả thi hoặc đạt.

Lỗi gặp/cách xử lý: đường dẫn hồ sơ H1 trong cây hiện tại không có,
đã tìm đúng worktree và băm tại nguồn; web source ghim lỗi Cache miss/
shell DNS nên giữ kiểm binary ở chưa kiểm. Parser screening lần đầu
không nhận indentation DEF và khoảng trắng END của LEF macro, đã sửa
parser và đặt assert117.957 instance/269 net trước lấy số. Không lấy
kết quả rỗng của parser làm0 chỗ đặt. Không chạy kiểm RTL/flow vì chỉ
hợp nhất tài liệu và sàng lọc dữ liệu có sẵn.

## Phụ lục A. Dấu vết nguồn và phép đo displacement

| Nguồn | SHA-256 đã tự tính |
|---|---|
| ODB d42 | `0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4` |
| ODB d51 | `b153190a283e1837a6006ef52ed7318b37b0be125fda02faa0dbfc3635fd3200` |
| DEF d42 | `c372c7e32d340c33a961c6b302c73cf09b0652ed7cce310cb68a2095ed4ff08f` |
| sky130_fd_sc_hd.lef | `3a3ea4e9d0973402702764d897659e52fe3d413eb48c306cd811de40a75264fa` |
| sky130_ef_sc_hd.lef | `99e7fec7196b063ef5fdd485802bf4c819561bf71eb94598720eb2635e63c992` |
| SRAM macro LEF | `e35072ac14a991285619477f13c80fd3837e76ef7ed354ae6ab80d9232ce7a2e` |
| violations d | `4f1771ef6a7d55c0ef24a575ee8399d00ea0f9655c3702052ecc859046f4675e` |
| target-nets.json | `be8aa1da7d4862333cbbe1eca25b32438b46b104260a2a12949449c8bfcd5145` |
| T044-H1-DE.md | `3739041c398b5aca72b4b63344e25aca503de6139651cc247777817944fe9e4a` |
| T044-H1-DE-alt.md | `005dd1b60daad9210077b28aaaee02f6b1fae24c7beb295fcadbce926dc61b28` |
| T044-H1-RASOAT-DE.md | `0afb2e871d999424c8ce25f9e819ed584739e9565b65f088d39a20c34f7060c3` |

Danh sách kết quả screening được serialize bằng
`json.dumps(out,separators=(',',':'))` sau sort tuple như mã bên dưới:
SHA rộng1,380=`29dc1c7477a750e128bdf8b7d0ba75ee25c5601213ce37e45e77df041f6c41f7`;
rộng10,120=`34e6d16668ed03751ea5391aebd467ab494e5e3e3c18e2873810dce91235d9b9`.
Hash này là dấu vết phép tính, không thay signoff hoặc chứng minh site
độc lập có thể dùng đồng thời. Mã tái lập chỉ đọc, chạy từ gốc repo;
giữ nguyên thuật toán nếu đối chiếu hash. Không cần OpenLane/Docker:

```python
from pathlib import Path
import re,json,hashlib,math,collections,bisect
base=Path('SoC/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.def')
pdk=Path('/home/quanpham071204/m6-pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref')
files=[pdk/'sky130_fd_sc_hd/lef/sky130_fd_sc_hd.lef',pdk/'sky130_fd_sc_hd/lef/sky130_ef_sc_hd.lef',pdk/'sky130_sram_macros/lef/sky130_sram_2kbyte_1rw1r_32x512_8.lef']
masters={}; pins={}
for f in files:
 for m in re.finditer(r'^MACRO (\S+)\s*\n(.*?)^END\s+\1\s*$',f.read_text(),re.M|re.S):
  name,b=m.groups(); wh=re.search(r'SIZE ([\d.]+) BY ([\d.]+)',b)
  if not wh:continue
  masters[name]=tuple(round(float(x)*1000) for x in wh.groups())
  for pm in re.finditer(r'^\s*PIN (\S+)\s*\n(.*?)^\s*END \1\s*$',b,re.M|re.S):
   pn,pb=pm.groups();rr=[tuple(float(x)*1000 for x in r) for r in re.findall(r'RECT\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)',pb)]
   if rr:pins[name,pn]=((min(r[0] for r in rr)+max(r[2] for r in rr))/2,(min(r[1] for r in rr)+max(r[3] for r in rr))/2)
s=base.read_text();inst={};stat=collections.Counter();orient=collections.Counter()
for m in re.finditer(r'^\s*- (\S+) (\S+)(.*?);',s[s.index('COMPONENTS '):s.index('END COMPONENTS')],re.M|re.S):
 n,master,b=m.groups();a=re.search(r'\+ (PLACED|FIXED|COVER) \( (\d+) (\d+) \) (\w+)',b)
 if a:
  status,x,y,o=a.groups();inst[n.replace('\\','')]=(master,int(x),int(y),o);stat[status]+=1;orient[status+':'+o]+=1
rows=[]
for r in re.finditer(r'^ROW (\S+) unithd (\d+) (\d+) (\w+) DO (\d+) BY 1 STEP (\d+) 0',s,re.M):
 n,x,y,o,c,step=r.groups();rows.append((int(y),int(x),int(x)+int(c)*int(step),n,o))
occupied=collections.defaultdict(list);rowys=sorted(set(r[0] for r in rows))
for n,(m,x,y,o) in inst.items():
 w,h=masters[m]
 for ry in rowys[bisect.bisect_right(rowys,y-2720):bisect.bisect_left(rowys,y+h)]:occupied[ry].append((x,x+w))
free=[]
for y,x0,x1,n,o in rows:
 cursor=x0
 for a,b in sorted(occupied[y]):
  if b<=cursor or a>=x1:continue
  if a>cursor:free.append((y,cursor,min(a,x1),n,o))
  cursor=max(cursor,b)
  if cursor>=x1:break
 if cursor<x1:free.append((y,cursor,x1,n,o))
target=set(json.loads(Path('SoC/reports/m6-l2/soc-T043/baseline/target-nets.json').read_text())['probe1_data_nets']);seeds=[]
for m in re.finditer(r'^\s*- (\S+)(.*?);',s[s.index('\nNETS '):s.index('END NETS')],re.M|re.S):
 net,b=m.groups();net=net.replace('\\','')
 if net not in target:continue
 pts=[]
 for n,pn in re.findall(r'\( (\S+) (\S+) \)',b.split('+ ROUTED')[0]):
  n=n.replace('\\','');pn=pn.replace('\\','');master,x,y,o=inst[n]
  if '__diode_' in master:continue
  px,py=pins[master,pn];w,h=masters[master]
  if o in ('FN','S'):px=w-px
  if o in ('FS','S'):py=h-py
  assert o in ('N','FN','FS','S'),o
  pts.append((x+px,y+py))
 seeds.append((net,(min(p[0] for p in pts)+max(p[0] for p in pts))/2,(min(p[1] for p in pts)+max(p[1] for p in pts))/2))
assert len(inst)==117957 and len(seeds)==269,(len(inst),len(seeds))
print('state',dict(stat),'orient',dict(orient),'rows',len(rows),'targets',len(seeds),'free_intervals',len(free))
widths=sorted((w,n) for n,(w,h) in masters.items() if re.search(r'__(?:clk)?buf_\d+$',n))
for width in (1380,max(w for w,n in widths)):
 out=[]
 for net,sx,sy in sorted(seeds):
  best=None
  for ry,a,b,rn,ori in free:
   if b-a<width:continue
   last=b-width;k=max(0,min((last-a)//460,math.floor((sx-a)/460+0.5)));xx=a+k*460
   dx=abs(xx-sx);dy=abs(ry-sy);key=(max(dx,dy),dx+dy,ry,xx,rn)
   if best is None or key<best[0]:best=(key,(xx,ry,rn,ori))
  out.append((best[0][0]/1000,net,sx/1000,sy/1000,best[1],best[0][1]/1000))
 out.sort();vals=[x[0] for x in out]
 print('width',width,'min/median/p90/max',vals[0],vals[len(vals)//2],vals[math.ceil(.9*len(vals))-1],vals[-1], 'max_entry',out[-1])
 print('measurement_sha256',hashlib.sha256(json.dumps(out,separators=(',',':')).encode()).hexdigest())
for f in [base,*files]:print('source_sha256',str(f),hashlib.sha256(f.read_bytes()).hexdigest())
```
