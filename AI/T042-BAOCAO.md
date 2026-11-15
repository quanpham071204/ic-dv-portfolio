# T042 — báo cáo thực hiện và tiếp nhận

KẾT QUẢ: ĐANG THỰC HIỆN, chưa đạt T042/Level 2.
Tiếp nhận ngày 2026-11-15 từ HEAD `bdb2353`, nhánh `claude/keen-ptolemy-87e1d3`.
Đã dùng 3/4 lượt: `soc-25mhz-T042-a`, `-b`, `-c`; còn tối đa d.
A/B/C đã thu đủ kết quả; d chuẩn bị với cha b và ngưỡng clock 1.000 µm.
Người viết từ phiên này là người làm; tài khoản còn lại rà kết quả cuối, Claude duyệt cuối.
Không sửa SPEC, RTL, SDC, floorplan hoặc cấu hình nền; không push.

## Trạng thái tiếp nhận — 2026-11-15 12:48 UTC

Đã đọc `AI/AGENTS.md`, đề T042, mục T042 trong EXPERIMENTS, file rà soát,
git log/status và danh sách `SoC/openlane/soc/runs/` trước khi sửa.
Commit `e7f5bfd` lưu phân loại/prediction trước a; `bdb2353` lưu a xong và b
chuẩn bị. Cây đầu phiên chỉ có 7 file chưa track thuộc hồ sơ đầu lượt b:
console, dmesg-before và exit của nó, input-config, invocation, source hash,
started. Không có chỉnh sửa tracked từ bên khác.

Theo thông tin bàn giao Quân đã chạy b bằng supervisor. Kiểm thực tế lúc
12:47–12:48 UTC: b có stage 41 detailed routing, console cuối 12:36:19,
chưa có exit/finished/dmesg-after và chưa có STA sau RCX. Docker còn một
container OpenLane `dbf4acabcf80` (`kind_buck`). Vì vậy coi b **đã tiêu một
lượt nhưng chưa hoàn tất**, không tự tạo mã thoát hay chạy lại tag. Sẽ chờ
và kiểm lại bằng chứng cuối trước collector, không chạy chồng flow.

Đã đọc bàn nhóm ở `/mnt/d/Hoc/261/AI/_nhom`: khóa cũ thuộc Codex A cho
chính T042. Chỉ dẫn trực tiếp của Quân trong phiên này chuyển vai người
làm cho tài khoản hiện tại; ghi bàn giao tại đây, không sửa bàn nhóm ngoài
workspace. Phần rà nền/giữa chừng ở `AI/T042-RASOAT.md` giữ giá trị lịch sử,
không coi tự kiểm của người làm là rà độc lập cuối.

Việc tiếp theo: bỏ log thô lớn >1 MB khỏi Git (giữ checks, CSV, tóm tắt và
báo cáo chọn lọc), sửa collector T042 tránh sao chép log thô; giữ nguồn gốc
trong runs và manifest hash. Sau đó thu b, chấm nguyên prediction trước
lượt, phân loại lỗi còn lại rồi quyết định c/d theo bằng chứng và đề.

## Kết quả a và STA b (flow b chưa xong lúc ghi)

| Góc | T040 slew ngoài ngoại lệ / cap | A slew / cap | B slew / cap | A setup / hold ns | B setup / hold ns |
|---|---:|---:|---:|---:|---:|
| nom_tt_025C_1v80 | 151 / 528 | 3 / 312 | 4 / 246 | 12.927845826 / 0.243105987 | 12.182742271 / 0.212232016 |
| nom_ss_100C_1v60 | 869 / 529 | 403 / 315 | 246 / 246 | 7.207894929 / 0.742823157 | 5.648214500 / 0.708570112 |
| nom_ff_n40C_1v95 | 22 / 526 | 3 / 310 | 3 / 241 | 15.212866064 / 0.035065729 | 14.750617145 / 0.024774405 |
| min_tt_025C_1v80 | 51 / 438 | 3 / 187 | 3 / 125 | 13.194175015 / 0.255170337 | 12.459420515 / 0.219349878 |
| min_ss_100C_1v60 | 498 / 438 | 233 / 186 | 186 / 128 | 7.616488988 / 0.764120344 | 6.099426914 / 0.722500746 |
| min_ff_n40C_1v95 | 7 / 438 | 3 / 186 | 3 / 123 | 15.455015483 / 0.048964389 | 14.990526578 / 0.025095260 |
| max_tt_025C_1v80 | 251 / 560 | 18 / 376 | 9 / 296 | 12.696365207 / 0.233375104 | 11.976652897 / 0.225726999 |
| max_ss_100C_1v60 | 1143 / 560 | 596 / 377 | 393 / 298 | 6.917584923 / 0.730467707 | 5.356316431 / 0.718522151 |
| max_ff_n40C_1v95 | 59 / 559 | 3 / 374 | 4 / 293 | 14.975878739 / 0.044757310 | 14.551563921 / 0.044100058 |

Mỗi góc giao đúng 208 tên ngoại lệ slew; cap không được miễn. Số ở bảng là
chân vi phạm theo góc, không cộng chín góc thành chân vật lý. Tất cả metric
STA cuối có setup/hold violation count bằng 0 ở cả A và B. Dùng số đầy đủ
trong JSON để xét dấu, bảng chỉ làm tròn chín chữ số sau dấu phẩy.

A hoàn tất 11:08:43.238545–12:15:14.378611 UTC, flow 2 vì deferred slew/cap;
collector 1 là không đạt T042, đã thu đủ bằng chứng. (b), (c), (d) đạt,
KLayout 249 rule/0 item, LVS khớp duy nhất/0 khác biệt; (a) chưa đủ Magic;
(e) không đạt. Diode 1843 và buffer 7337 (+738 so T040 6599). Tất cả dự
đoán a đúng, nhưng chặn dự đoán chưa phải yêu cầu điện về 0. So T040,
holdmin tăng +0,010619061486262269 ns. Query riêng A đủ chín góc: input
holdmin +3,106101274 ns, macro holdmin +0,156174183 ns (đã khắc phục R3).

B đã xong stage53 sau RCX nhưng flow/signoff còn chạy. Setupmin
+5,3563164308904465 ns ở max_ss, holdmin +0,02477440545057348 ns ở nom_ff,
chỉ hơn T040 khoảng +0,000327738 ns. Target T040 còn lỗi 71/267 slew và
237/501 cap, so A 155/337. Không target mất neo, không đổi master theo
chức năng khi bỏ drive strength, không đổi parity inverter trên đường.
Hai netlist tổng hợp T040/A/B cùng SHA, phép này chưa thay formal equivalence.
Diode DB 2640, buffer 9293 (+1956 so A): b cải thiện điện nhưng không đạt
prediction diode/buffer, cap, target cap hoặc setup ≥6 ns. Chưa kết luận
signoff cuối khi chưa có exit và report cuối của b.

Ở max_ss của B vẫn còn 280 chân slew nhóm khác, 103 tới macro và 10 clock;
cap 128 khác, 107 tới macro, 53 từ macro và 10 clock. Không đủ cơ sở nói
chỉ còn clock gốc và cap output macro. Cấu hình c chuẩn bị duy nhất ngưỡng
300→150 µm để chạm 375/383 chân slew dữ liệu còn trên net >150 µm;
prediction có timestamp ở EXPERIMENTS trước chạy. Không mở c khi b chưa xong.

## Dọn báo cáo và nguồn thu

Đã bỏ 10 log thô >1.000.000 byte, tổng 191.059.081 byte, khỏi cây Git hiện
tại; không viết lại lịch sử. Bộ dữ liệu còn khoảng 13,5 MB trước khi thêm
b. Giữ nguyên checks.rpt, CSV và dữ liệu phân loại/target; log gốc vẫn ở
runs không track. `raw-log-removal.json` giữ từng đường nguồn, số byte,
SHA và trích đoạn thay thế (đã so byte trước xóa). Collector giữ T040 nguyên
vẹn; T042 chỉ lưu trích đoạn giới hạn số dòng cho log STA/stage, có hash nguồn và
số dòng; vẫn mở log gốc để kiểm mtime/dấu hoàn tất, không suy từ trích đoạn
rằng không có warning. Các log signoff chọn lọc như T040 vẫn được giữ.
Thêm ignore cho log STA/stage thô để tránh đưa lại vào Git.

Bộ truy target bổ sung so chức năng/hướng chân neo và parity inverter;
A đếm lại vẫn 155/337, unmapped=0. `analyze_t042_run.py` lấy đường ODB từ
state_in STA, kiểm netlist tổng hợp trùng nền và xuất provenance chỉ đọc.
`compare_t042.py` chấm prediction gốc, không sửa dự đoán cho hợp số đo.

## Lỗi gặp và giới hạn kiểm

- Docker trong sandbox bị permission denied; đã dùng quyền chạy ngoài
  sandbox cho kiểm Docker và truy snapshot được giao, không thay quyền socket.
- Lệnh truy A đầu tiên gõ sai tên stage 51, OpenROAD dừng trước khi đọc
  được DB; đã lấy đúng đường `51-odb-cellfrequencytables` từ state_in STA
  và chạy lại thành công. Không tính là lượt flow, không repair/place/route.
- Helper phân tích mới có lỗi thiếu ngoặc JSON lúc đầu; py_compile phát
  hiện/sửa rồi chạy A thành công. Một phép chấm tạm đọc trúng summary đang
  được collector nền ghi nên KeyError; bỏ kết quả tạm và chỉ chấm lại sau
  collector xong. Không dùng summary trung gian làm kết quả T042.
- Đã đọc giới hạn SPEC: macro chỉ có TT tái dùng cho ss/ff; KLayout loại
  năm rule trong SRAM; chưa có Magic trên GDS A/B, không lấy 06L thay thế.
- Không chạy RTL/formal/UVM vì không đổi RTL/firmware; rà độc lập kết quả
  cuối còn do tài khoản kia làm. Chưa tự sửa SPEC hoặc sổ tay.

## Clock và giới hạn thư viện đã đo trên B

`clock-latency-selected.json` của A/B giữ latency lá rise/fall từ clock.rpt
đủ chín góc; thời điểm gốc chỉ lấy trên đường hold đầu tiên của từng góc,
có tên đầu/cuối và hash phần nguồn. Không gọi một đường là chặn trên mọi
latency. Ví dụ max_ss, clock rise gốc input/output: T040
2,143755/3,250707 ns, A 2,024635/3,102697 ns, B 1,859887/2,897232 ns.
Latency lá rise min–max: T040 6,050095–7,462473, A 5,855050–7,232174,
B 5,688550–7,157719 ns. Không đổi biến CTS vẫn có thể đổi ký sinh/placement
gián tiếp; không dùng khác biệt ấy để nói đã trực tiếp sửa clock.

Query riêng B đủ chín góc, exit 0 và marker hoàn tất: input/resetn hold
nhỏ nhất +3,785827398 ns tại max_ss, resetn→`_40931_`; vào macro nhỏ nhất
+0,464979410 ns ở min_ff, `_40310_`→CPU bank[2]. Đây là tập con riêng,
không thay worst hold toàn thiết kế +0,02477440545057348 ns.

`attempt-b/clock-and-macro-output-violations.csv` ghi đúng các hàng/góc,
chân/net, limit/actual/tỷ số của nhóm clock và từ macro ngoài ngoại lệ;
hợp có 72 tên chân, gồm 53 chân cap ở output macro. Danh sách đầy đủ các
lỗi khác vẫn ở violations.csv. `macro-library-limits.txt` trích trực tiếp
Liberty TT, SHA `8656384775f5e10b44bed97b7193dd3188ce8cd60b7c8e02a5a4ad9e35ed03ba`:
time_unit 1 ns, capacitive_load_unit 1 pF, dout0/dout1 max_capacitance
0,027559999999999998 pF (bảng STA in 0,02756). Ví dụ B max_ss tensor
bank[7]/dout0[4] là 0,046456 pF trên net dài 186,13 µm, kéo một diode và
clkbuf_2; không có quyền nới limit này hoặc miễn nó khỏi cap.
Clock gốc `clkbuf_0_clk/A` ở B max_ss có slew 2,579788 ns so limit 0,75 ns;
clock lá `clkbuf_6_0__f_clk/X` cap 0,484892 pF so 0,2 pF. Không chỉ clock
gốc còn lỗi: còn các lá và nhiều chân dữ liệu/điều khiển. Vì vậy hiện chưa
có cơ sở coi thêm ngoại lệ clock gốc/output macro là đủ đạt tiêu chí (e).


## B hoàn tất và chấm dự đoán — 2026-11-15T13:35:12.040010+00:00

B chạy 12:22:58.885185–13:32:09.271100 UTC, flow exit 2; toàn bộ deferred
errors chỉ max slew/max cap, không còn dòng lỗi chưa phân loại. Collector
T042 exit 1 vì (e) không đạt và (a) chưa kiểm Magic, không phải thiếu hồ sơ.
Antenna cuối 0 net/0 pin, routing DRC 0; KLayout 249 rule/0 item,
Total elapsed 1351,570 s; LVS khớp duy nhất, 0 khác biệt, có LVS Done.
Log kernel trước/sau nối tiếp, không OOM mới. STA metric cuối trùng stage53
cả chín góc; số path setup/hold vi phạm và số path thực xuất đều 0.
Đạt (b)–(d) và KLayout, (a) chưa đủ Magic, (e) không đạt.

Giữ nguyên prediction b. So với chặn cả chín góc: slew 393≤450 ĐÚNG;
cap 298>250 SAI; target slew 71≤120 ĐÚNG, target cap 237>230 SAI;
slew tệ nhất 2,579788≤3,10 ns ĐÚNG, cap 0,484970≤0,49 pF ĐÚNG;
setupmin 5,3563164308904465<6 ns SAI; holdmin
0,02477440545057348≥0,010 ns ĐÚNG; diode 2640>2000 SAI;
buffer tăng 1956>1500 so a SAI; antenna/DRC/LVS đúng các số 0 đã hứa.
Chi tiết máy đọc: attempt-b/prediction-comparison.json. Các dự đoán sai
không biến timing dương thành âm; ngược lại, điện vẫn chưa về 0.

Resolved A→B chỉ khác đúng ngưỡng 600→300. Nguồn flow/RTL/SDC/floorplan
không đổi; hai file collector/target-trace được sửa sau giờ b bắt đầu chỉ
phục vụ thu/đối chiếu, không phải script mà flow gọi để sửa thiết kế.
Lưu phiên bản nguồn collector theo SHA riêng từng lần thu, không giả định
hash lúc chạy flow phải bằng hash công cụ phân tích được bổ sung sau đó.
B được giữ làm phương án quay về có timing/signoff đạt các phần đã kiểm;
chưa dùng nó để báo đạt T042. Đủ điều kiện chạy c theo prediction đã ghi
trước đó; tag c vẫn chưa dùng tại mốc chấm này.

## C: STA cuối đã xong, toàn flow đang chờ signoff (14:17 UTC)

| Góc | Slew thô / ngoài ngoại lệ | Cap | Setup ns | Hold ns |
|---|---:|---:|---:|---:|
| nom_tt_025C_1v80 | 211 / 3 | 213 | 9.382244580 | 0.175764297 |
| nom_ss_100C_1v60 | 311 / 103 | 216 | 0.796358557 | 0.641528626 |
| nom_ff_n40C_1v95 | 210 / 3 | 211 | 12.845286087 | 0.018180125 |
| min_tt_025C_1v80 | 211 / 3 | 110 | 9.978272713 | 0.223458147 |
| min_ss_100C_1v60 | 226 / 18 | 112 | 1.863728780 | 0.722698366 |
| min_ff_n40C_1v95 | 210 / 3 | 109 | 13.249858474 | 0.046328276 |
| max_tt_025C_1v80 | 211 / 3 | 269 | 9.058915652 | 0.166882513 |
| max_ss_100C_1v60 | 537 / 329 | 269 | 0.234535953 | 0.641075655 |
| max_ff_n40C_1v95 | 211 / 3 | 265 | 12.609005752 | 0.012309709 |

C có setupmin +0,2345359528528236 ns, max_ss, tensor SRAM bank[1]
→`_40115_`; holdmin +0,012309709155976236 ns, max_ff,
`_40141_`→`_41554_`. Dương ở cả chín góc nhưng biên setup giảm hơn 5,12 ns
so b. Diode 2641; buffer 15182 (+5889 so b), vượt prediction +1000…4500;
stage36 chèn 8776 buffer (b 2836), stage39 sửa 18 endpoint và thêm 18
hold buffer theo ước lượng GRT. Không coi số này là đã kiểm đủ toàn flow.

Target T040 còn lỗi: 18/267 slew (đúng chặn ≤55), 222/501 cap (sai ≤190),
unmapped=0, không đổi chức năng/hướng neo hoặc parity. Slew toàn thiết kế
329>280 và cap269>220 sai prediction. Nhóm tới macro đã giảm mạnh,
nhưng vẫn có 318 chân slew nhóm khác (đa số diode/cell thường), 2 tới macro,
9 clock ở max_ss; cap 224 khác, 36 từ macro, 9 clock. C không chỉ còn
clock gốc/output macro, nên thêm riêng các ngoại lệ ấy không đủ đạt (e).
Cũ sạch không đồng nghĩa toàn bộ các đoạn mới sạch; chấm toàn thiết kế
và target riêng, không thay định nghĩa target để kết quả đẹp hơn.

Query riêng c đủ chín góc/exit0/marker: input/resetn holdmin
+4,927060127 ns (max_ss), macro holdmin +0,532196283 ns (min_ff).
Clock max_ss trên đường hold đầu: root input/output 1,954430/3,017400 ns;
latency lá rise 5,819305–7,348372 ns. `clock_t042.py` tái xuất cùng phép đo
A/B/C, thêm SHA nguồn; A/B giữ nguyên các số và hash report đã đo trước.

D dự kiến là lượt cuối, **cha b**, không tích lũy c: giữ maxwire dữ liệu
300 µm để có setup +5,356 ns, chỉ đổi CTS_CLK_MAX_WIRE_LENGTH 0→1000 µm.
Không hạ tiếp 150→75 khi c đã gần hết setup margin. Biến CTS đã tra trong
đúng image; prediction có giờ ở EXPERIMENTS (14:12:39 UTC), gồm cả latency
gốc/lá, input/macro hold và lỗi clock. Không lặp 200 µm từng hỏng ở L52.
D chưa chạy; chỉ chạy sau khi c kết thúc/thu đủ. Nếu d âm timing, giữ riêng
và quay về ứng viên b/c còn giữ các kiểm, không có lượt thứ năm.

Sửa một trường hợp khởi tạo của helper phân tích: khi whole flow đã xong
nhưng thư mục thu chưa có metrics.json, lấy metrics STA làm đầu vào phân
loại trước collector đầy đủ; trước đây helper bỏ qua trường hợp này.
Đã compile và chạy helper mới trên snapshot c; bản nguồn A/B đã dùng được
lưu riêng và khớp SHA cũ, C tự chụp nguồn phân tích. Đây là công cụ đọc/
phân tích bổ sung sau khởi chạy, không đổi script flow đang chạy.


## C hoàn tất và chấm prediction — 2026-11-15T14:41:42.584598+00:00

C chạy 13:35:47.249686–14:39:14.506359 UTC, flow exit 2 chỉ deferred
slew/cap; collector T042 exit 1 vì (e) không đạt và Magic chưa kiểm,
không phải thiếu bằng chứng. Antenna cuối 0 net/0 pin, routing DRC 0,
KLayout 249 rule/0 item với Total elapsed 1316,350 s, LVS khớp duy nhất/
0 khác biệt và LVS Done. Kernel trước/sau nối tiếp, không OOM mới.
STA cuối đủ chín góc, 0 path setup/hold vi phạm khớp số path thực xuất.
C giữ (b)–(d) và KLayout; (a) chưa đủ Magic, (e) không đạt.

Chấm nguyên prediction c: slew 329>280 SAI; cap 269>220 SAI;
target slew 18≤55 ĐÚNG, target cap 222>190 SAI; worst slew
2,710904≤3,10 ns và cap0,474844≤0,49 pF ĐÚNG; setupmin
0,2345359528528236<3 ns SAI; holdmin 0,012309709155976236≥0,005 ns ĐÚNG;
diode 2641≤4000 ĐÚNG; buffer tăng 5889>4500 SAI; antenna/DRC/LVS đúng
các số 0 đã hứa. Chi tiết: attempt-c/prediction-comparison.json.
So T040 holdmin giảm 0,012136958448458838 ns; không làm tròn thành 0
hoặc lấy input holdmin +4,927 ns để thay worst hold toàn thiết kế.

C cap output macro còn 36 chân (b 53), nên không khẳng định biến dữ liệu
hoàn toàn không chạm output macro. Tuy nhiên còn 224 driver cell thường
và 318 chân slew nhóm khác ở max_ss; không có cơ sở thêm riêng ngoại lệ
clock gốc/output macro rồi coi đạt toàn thiết kế. Danh sách chính xác
chân/limit/actual/góc có trong CSV chọn riêng và macro-output-cap-pins.txt.
Floorplan-check trên DEF cuối T040/A/B/C khớp toàn bộ 16 macro FIXED,
tọa độ/hướng và khuôn 3300×3100 µm; nguồn RTL/firmware/SDC/SPEC không đổi.

D đã có cấu hình/prediction trước chạy, cha b để có biên setup rộng hơn;
chỉ đổi CTS_CLK_MAX_WIRE_LENGTH 0→1000, giữ ngưỡng dữ liệu 300. Tới mốc
này chưa dùng tag d, ngân sách 3/4. Không mở lượt thứ 5 dù d không đạt.
