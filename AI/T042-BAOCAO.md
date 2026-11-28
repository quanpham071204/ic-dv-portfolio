# T042 — báo cáo kết quả

KẾT QUẢ: KHÔNG ĐẠT; đã dùng đủ 4/4 lượt, không mở lượt thứ năm.
Bản chọn d (cha b): slew ngoài ngoại lệ 351 chân, cap 284 ở góc xấu nhất.
(b)–(d) đạt: timing chín góc dương, antenna/routing DRC 0, LVS khớp duy nhất.
(a): KLayout DRC 0; Magic ngoài macro trên chính GDS d chưa kiểm.
Setupmin +4,99206379252862 ns; holdmin +0,030384362552664818 ns.
Giữ nguyên SPEC/RTL/firmware/SDC/floorplan/cấu hình mặc định; không push.
Người viết là người làm; chờ tài khoản kia rà độc lập, Claude duyệt cuối.

## Kết quả cuối và bản bàn giao

| Lượt (cha) | Slew ngoài ngoại lệ max | Cap max | Setupmin ns | Holdmin ns | Diode | Buffer |
|---|---:|---:|---:|---:|---:|---:|
| T040 | 1143 | 560 | 7,018002378 | 0,024446668 | 2437 | 6599 |
| a (T040) | 596 | 377 | 6.917584923 | 0.035065729 | 1843 | 7337 |
| b (a) | 393 | 298 | 5.356316431 | 0.024774405 | 2640 | 9293 |
| c (b) | 329 | 269 | 0.234535953 | 0.012309709 | 2641 | 15182 |
| d (b) | 351 | 284 | 4.992063793 | 0.030384363 | 2499 | 9304 |

Slew/cap là số lớn nhất một góc trong chín góc, không cộng các góc.
Chọn d vì biên timing và mức vượt tốt hơn c, dùng ít hơn 5878 buffer/
142 diode; giữ c vì số chân lỗi thấp hơn. Không trộn số liệu hoặc GDS.
selected.json trỏ đúng attempt-d, hash GDS/summary/config; selected-config.json
trùng byte input d. comparison-corners.csv giữ đủ 45 hàng T040+a/b/c/d;
selected-corners.csv giữ chín góc d. Danh sách chân còn lỗi/giới hạn có
CSV và bản tên pin đầy đủ trong mục D bên dưới.

D hoàn tất 15:44:29 UTC, flow 2 chỉ deferred slew/cap; collector 1 vì chưa
đạt T042, không thiếu hồ sơ. Kernel trước/sau đọc được và không OOM mới.
KLayout 249 rule/0 item, 1325,190 s; LVS khớp duy nhất/0 khác biệt/LVS Done;
antenna cuối 0 net/0 pin/routing DRC 0. Magic ngoài macro chưa kiểm trên
GDS d; không lấy 06L thay. (e) chưa đạt, dù các chặn prediction d đều đúng
trừ clock cap 4>3. Clock gốc hết lỗi nhưng còn 1 slew và 4 cap ở nhánh clock,
51 output macro cap và nhiều lỗi cell thường/diode. **Không thể chỉ thêm
ngoại lệ clock/output macro rồi coi đã đạt. Không sửa SPEC.**

Đã kiểm: hoàn tất/exit/mtime/STA cuối 9 góc/đường hold và setup xấu nhất,
query input-resetn-macro 9 góc, ngoại lệ theo tập 208 tên, giao thực từng góc và chỉ slew,
metric ↔ hàng checks ↔ số path violator, diode/buffer DB, target xuyên
buffer/neo/parity, antenna sau reroute, KLayout/LVS, 16 SDC sinh trùng byte,
16 macro FIXED và khuôn không đổi, nguồn bảo vệ không đổi, hash nguồn
phân tích/collector từng phiên bản, 4 tag riêng, log thô lớn đã bỏ.
STA_MAX_VIOLATOR_COUNT=null; Tcl dùng 999999999. Số đường vi phạm là
find_timing_paths -unique_paths_to_endpoint với slack<0, không phải mọi
đường logic có thể có; cả 9 góc đều 0 path setup/hold và 0 path thực xuất.
Min/max chỉ lưu path chọn lọc, có query riêng để khắc phục R3 về input.

Chưa kiểm: Magic trên GDS d, silicon hoặc PVT macro ss/ff thực (chỉ có
Liberty TT), formal equivalence vật lý. Không chạy lại RTL/UVM/formal/MNIST
vì chỉ đổi cấu hình vật lý, RTL/firmware và netlist tổng hợp giữ nguyên.
Không sửa sổ tay; các bài học chờ Claude duyệt và ghi theo vai trò.

Lệnh đã dùng: supervise_t042.py c/d; analyze_t042_run.py a/b/c/d (đọc ODB),
query_t042.py cho các lượt, collect_t042.py trên a/b/c/d, compare_t042.py
chấm prediction và clock_t042.py đọc clock. Compile Python và diff --check
nguồn/tài liệu qua; validation-core.json cùng các manifest/corner CSV
là dấu vết kiểm nhẹ cho tài khoản rà. Đây là tự kiểm của người làm.

Tái lập bản chọn khi Quân mở đợt khác, dùng tag mới:

```bash
NNA_PDK_ROOT=$HOME/m6-pdk NNA_CTS_OVERLAY=0 \
NNA_T042_CONFIG=openlane/soc/config-T042-d.json \
bash SoC/openlane/soc/run_t042.sh --run-tag TAG_MOI --condensed
```

Ngân sách T042 hiện tại đã hết; không thực hiện lệnh trên như lượt thứ 5.
Không nới giới hạn thư viện/SDC hay thêm ngoại lệ để đổi kết quả.

## Bài học bàn giao để Claude ghi sổ

- Ngưỡng dữ liệu 600→300→150 tăng mạnh buffer, giảm lỗi điện nhưng có thể
  lấy gần hết setup: c còn +0,234536 ns. Ngưỡng không phải ràng buộc cứng cho
  mọi nhánh sau DRT/diode/legalization; không suy từ tổng chiều dài net rằng
  mọi nhánh sẽ được bộ sửa chạm đúng.
- Clock 1000 µm có 3 repeater trước root trên path được truy, so 15 ở 200 µm
  của L52. Cạnh root sắc hơn làm delay cell giảm, tổng latency có thể giảm;
  phải đo root/lá/input/macro và 9 góc, không kết luận từ số buffer.
- Còn 18 target slew cũ ở c không nghĩa chỉ còn 18 lỗi: toàn thiết kế còn 329
  chân ngoài ngoại lệ. Theo target cũ và kiểm mọi lỗi mới là hai phép khác nhau.
- File raw log lớn không cần đưa vào Git để kiểm: giữ checks/CSV/metrics,
  excerpt có nguồn/hash/marker và bản source thực dùng. Exit collector 1,
  flow 2 và tiêu chí chưa đạt phải phân biệt; Magic chưa chạy không là 0 lỗi.

## Nhật ký tiếp nhận và diễn biến (giữ các mốc lịch sử)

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

Ở A/B, mỗi góc giao đúng 208 tên ngoại lệ slew; cap không được miễn. C có hai góc fast giao 207, xem kiểm cuối. Số ở bảng là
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

## D: STA cuối đã xong, signoff toàn flow đang chờ

| Góc | Slew thô / ngoài ngoại lệ | Cap | Setup ns | Hold ns |
|---|---:|---:|---:|---:|
| nom_tt_025C_1v80 | 210 / 2 | 228 | 11.834249471 | 0.223063574 |
| nom_ss_100C_1v60 | 455 / 247 | 229 | 5.288242882 | 0.707657064 |
| nom_ff_n40C_1v95 | 208 / 0 | 226 | 14.631578141 | 0.041751492 |
| min_tt_025C_1v80 | 208 / 0 | 116 | 12.119859237 | 0.231463077 |
| min_ss_100C_1v60 | 382 / 174 | 118 | 5.784802134 | 0.732031789 |
| min_ff_n40C_1v95 | 208 / 0 | 114 | 14.881303722 | 0.051286532 |
| max_tt_025C_1v80 | 218 / 10 | 283 | 11.640466698 | 0.207313950 |
| max_ss_100C_1v60 | 559 / 351 | 284 | 4.992063793 | 0.685482357 |
| max_ff_n40C_1v95 | 208 / 0 | 282 | 14.402598632 | 0.030384363 |

D có setupmin +4,99206379252862 ns ở max_ss, CPU bank[4]→`_39703_`;
holdmin +0,030384362552664818 ns ở max_ff, `_39529_`→`_39400_`.
Chưa kết luận toàn flow khi KLayout/LVS chưa xong. Diode DB 2499, buffer
9304 (+11 so b); target còn 70/267 slew, 233/501 cap, unmapped=0.
Macro/neo/hướng/parity được đối chiếu như A/B/C, netlist tổng hợp giữ SHA nền.

Nếu signoff cuối đủ, ưu tiên d làm bản bàn giao vì clock gốc đã sạch,
biên setup/hold và mức vượt điện tốt hơn c, với ít hơn 5878 buffer và
142 diode. C giữ làm phương án ít lỗi điện hơn: 329/269 so d 351/284.
Không gọi d trội hơn c về mọi đại lượng. D có slew ngoài ngoại lệ tệ nhất
1,247115 ns (wire182/A, limit 0,75) và cap lớn nhất 0,286196 pF
(wire3499/X, limit 0,2); tỷ số vượt lớn nhất là 1,66282 lần slew và
1,583780842 lần cap. Không còn nhóm >2 lần **ngoài ngoại lệ** ở d;
208 chân ngoại lệ vẫn được giữ đủ trong các checks/CSV thô.

### Clock: số đo và các chân còn lỗi ở D

13 buffer clock mới trên 7 net; so DEF B/D lấy đúng tập instance mới,
không gom mọi instance tên wire*. Cả 20 net chạm các buffer mới mang USE
CLOCK. Trên đường hold max_ss cùng nguồn `_39529_` và đích `_39400_`, có
3 buffer mới trước clkbuf_0_clk: wire3→wire2→wire1 (L52 ở 200 µm có 15).
Không suy rằng mọi clock branch đều có ba buffer.

Root input slew B→D: 2,579788→0,275655 ns; delay qua cell root:
1,037345→0,446583 ns, dù tải root output 0,137125→0,142916 pF. Thời điểm
root A/X: B 1,859887/2,897232 ns, D 1,836006/2,282589 ns; latency lá
rise max B 7,157719→D 6,461084 ns. Đây là số đo trên path đã ghi và
clock.rpt, không là chặn mọi root latency. Kết quả phù hợp việc chia dây
làm cạnh ở input root sắc hơn, giảm delay qua cell đủ bù số repeater;
không được suy từ lượt 200 µm thất bại rằng mọi cách sửa clock đều làm
latency tăng. `clock-root-b-vs-d.json` và clock-latency-selected.json giữ nguồn.

Cổng clk và root clkbuf_0_clk không còn lỗi slew/cap ở chín góc. Clock
vẫn còn các chân dưới đây; giới hạn từ chính checks, không là ngoại lệ:

| Kiểm | Chân | Limit | Actual tệ nhất | Góc |
|---|---|---:|---:|---|
| Slew ns | g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0 | 0,75 | 0,860001 | max_ss |
| Cap pF | clkbuf_6_42__f_clk/X | 0,2 | 0,272568 | max_ss |
| Cap pF | clkbuf_6_20__f_clk/X | 0,2 | 0,255003 | max_ff |
| Cap pF | clkbuf_5_17_0_clk/X | 0,2 | 0,222456 | nom_ss |
| Cap pF | max_length6/X | 0,2 | 0,208078 | max_tt |

max_length6 là repeater thuộc nhánh clknet_6_0__leaf_clk, không ở chuỗi
trước root trên path đã truy. Phần sửa hold sau CTS: B/D cùng 1920 endpoint,
1961/1960 hold buffer; sau GRT cả hai cùng 2 endpoint/2 buffer. Không
đổ toàn bộ số buffer hold vốn có cho 13 buffer clock mới. Collector D
bổ sung log/state bước 32 chọn lọc; bản trích B riêng có SHA để đối chiếu.
Đây là phép thu bổ sung, không sửa flow/config đang chạy.

### Macro output và phần không được phép bỏ qua

D có 51 chân output macro vi phạm cap trong hợp chín góc; mọi chân dưới
đây có limit Liberty **0,02756 pF**, không được miễn. Tỷ số tệ nhất:
tensor bank[7]/dout0[7] = 0,043649/0,02756 = 1,583780842. Model macro chỉ
TT dùng lại ss/ff; không có model macro ss/ff đã đặc trưng. Bản trích
Liberty/SHA ở macro-library-limits.txt; CSV riêng giữ từng góc/actual/limit.

```text
g_cpu_sram.u_cpu_ram.g_bank[0].u_macro: dout0[2], dout0[6], dout0[7], dout0[11], dout0[13], dout0[28]
g_cpu_sram.u_cpu_ram.g_bank[2].u_macro: dout0[9], dout0[10]
g_cpu_sram.u_cpu_ram.g_bank[3].u_macro: dout0[1], dout0[4], dout0[8], dout0[9], dout0[11]
g_cpu_sram.u_cpu_ram.g_bank[4].u_macro: dout0[3], dout0[4], dout0[5], dout0[6], dout0[10], dout0[21], dout0[22], dout0[23], dout0[24], dout0[25]
g_cpu_sram.u_cpu_ram.g_bank[7].u_macro: dout0[4], dout0[7], dout0[9], dout0[10]
g_tensor_sram.u_tensor_ram.g_bank[3].u_macro: dout0[5], dout0[21], dout0[23]
g_tensor_sram.u_tensor_ram.g_bank[4].u_macro: dout0[1], dout0[3], dout0[6], dout0[8], dout0[18], dout0[19], dout0[24], dout0[28]
g_tensor_sram.u_tensor_ram.g_bank[5].u_macro: dout0[1], dout0[16], dout0[18]
g_tensor_sram.u_tensor_ram.g_bank[6].u_macro: dout0[4], dout0[24], dout0[27], dout0[30]
g_tensor_sram.u_tensor_ram.g_bank[7].u_macro: dout0[4], dout0[5], dout0[7], dout0[28], dout0[29], dout0[30]
```

Ở max_ss còn 287 chân slew nhóm khác, 63 tới macro, 1 clock; cap 122
nhóm khác, 107 tới macro, 51 từ macro, 4 clock. Vì vậy **không chỉ còn
clock gốc và cap output macro**: vẫn có 350 chân slew ngoài clock và 229
cap ở driver cell thường ngoài clock. Không có căn cứ kết luận một biến
không bao giờ chạm output macro: c đã giảm nhóm output xuống 36, còn d 51.
Các số này được bàn giao để Quân quyết phạm vi việc tiếp theo; thêm riêng
ngoại lệ clock/output macro không đủ đưa điện về 0. **Không sửa SPEC.**

Đã đối chiếu 16 file SDC sinh chung của T040/A/B/C/D: trùng byte toàn bộ;
STA cuối cả năm lượt đọc cùng base.sdc trong image ghim. DEF cuối cả năm
lượt giữ nguyên 16 macro FIXED, tọa độ/hướng và khuôn 3300×3100 µm.
Bằng chứng: timing-constraints-check.json và frozen-floorplan-check.json.

Lỗi tra cứu bổ sung: một lệnh lấy mọi instance tên wire* làm buffer
clock mới nên gom cả buffer dữ liệu có sẵn, xuất nhiều dòng; đã dừng đúng
session chỉ đọc đó bằng Ctrl-C, không dừng OpenLane, không dùng kết quả.
Đã sửa cách truy bằng hiệu tập component D−B ở stage30, nhận đúng 13
instance và kiểm 20 net CLOCK. Không tính lệnh đọc này là một lượt flow.

Query riêng D đủ chín góc/exit0/marker, không dùng input hold thay global hold:

- input: +4.443036079 ns ở max_ss_100C_1v60, resetn (input port clocked by clk) → _39392_ (rising edge-triggered flip-flop clocked by clk).
- macro: +0.449871719 ns ở min_ff_n40C_1v95, _40310_ (rising edge-triggered flip-flop clocked by clk) → g_cpu_sram.u_cpu_ram.g_bank[2].u_macro.


## D hoàn tất; dừng T042 — 2026-11-15T15:51:41.387630+00:00

D chạy 14:42:48.555058–15:44:29.071958 UTC, mã flow gốc 2; chỉ deferred
max slew/max cap, không có dòng deferred khác. Collector T042 exit 1 vì
(e) chưa đạt và (a) còn thiếu Magic. Kernel trước/sau exit0, nối tiếp,
không OOM mới. Antenna sau reroute cuối 0 net/0 pin, routing DRC 0;
KLayout đủ 249 rule/0 item, Total elapsed 1325,190 s; LVS khớp duy nhất,
0 khác biệt, có LVS Done. Metric STA cuối trùng stage53 đủ 9 góc, số path
setup/hold vi phạm và thực xuất đều 0. Không mượn signoff của b/c.

D: slew 559 thô/351 ngoài 208 ngoại lệ ở max_ss, cap 284; setupmin
+4,99206379252862 ns tại max_ss (CPU bank[4]→_39703_), holdmin
+0,030384362552664818 ns tại max_ff (_39529_→_39400_), hơn T040
+0,005937694948229745 ns. Diode 2499; buffer 9304 (+11 so b).
Target cố định T040 còn 70/267 slew, 233/501 cap, unmapped 0; không đổi neo/
hướng/parity. Query input holdmin +4,443036079 ns, macro +0,449871719 ns.

Chấm prediction d: mọi chặn đã ghi đúng, **trừ clock cap 4>3 chân/góc**.
Cụ thể slew 351≤450, cap 284≤300, target 70≤90/233≤250, slew tệ nhất
1,247115≤1,50ns, cap 0,286196≤0,35pF, setup≥3/hold≥0,005ns,
diode≤3000, buffer+11 nằm [-300,+800], clock slew1≤3; input≥1/macro≥0ns;
root input/output 1,836006/2,282589≤4/5ns, leaf rise max 6,461084≤9,5ns;
antenna/DRC/LVS đạt số 0 đã hứa. Xem prediction-comparison.json nguyên vẹn.

**KẾT QUẢ: KHÔNG ĐẠT. Dùng đủ 4/4 lượt; không chạy lượt thứ 5.**
Chọn d làm bản bàn giao: giữ (b)–(d) và KLayout, clock gốc sạch, biên
setup/hold lớn hơn c, ít hơn 5878 buffer và 142 diode, không còn nhóm vượt
>2 lần ngoài ngoại lệ. C giữ làm phương án ít chân lỗi hơn (329/269 so
351/284); không nói d tốt hơn c về mọi đại lượng. Cấu hình mặc định, RTL,
firmware, SDC, SPEC và floorplan không đổi. selected.json ghi rõ lựa chọn/
GDS fingerprint; selected-config.json trùng input d, không đổi config nền.

(a) chưa kiểm đủ: Magic ngoài macro chưa chạy trên GDS này, không dùng
06L thay. (e) không đạt cả mục tiêu về 0; còn lỗi driver cell thường/diode,
không chỉ clock/output macro. Clock còn 1 slew và 4 cap trên các chân cụ thể
đã ghi BAOCAO/CSV; macro output còn 51 cap, Liberty limit 0,02756 pF.
Thêm riêng ngoại lệ clock gốc hoặc cap macro không đủ đạt; không tự sửa SPEC.
Giới hạn TT-only macro/năm rule SRAM bị loại/Magic không kết luận bên
trong macro vẫn giữ. Không báo đóng T042 hoặc Level 2; chờ tài khoản còn
lại rà độc lập cuối, Claude duyệt cuối. Không push.


## Làm rõ giao ngoại lệ ở kiểm cuối

Tập đủ điều kiện ngoại lệ vẫn đúng 208 tên addr0/wmask0 và chỉ slew.
C ở nom_ff và min_ff chỉ có 207 tên trong bảng slew vi phạm: chân
`g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/addr0[2]` (xem danh sách thực
trong exception-intersections.json) không được tự động tính là một lỗi
đã miễn nếu không có hàng vi phạm. Mỗi góc ấy raw 210, giao 207, ngoài
ngoại lệ 3; không phải 210−208=2. Collector/CSV/corner table đã dùng giao
theo tên và có đúng số 3 trước khi kiểm cuối; không sửa các số kết quả.
Lệnh tự kiểm cuối ban đầu giả định mọi góc luôn giao 208 nên assert dừng;
đã thay bằng so đúng tập tên thực và lưu số giao từng góc. A/B/D thực tế
giao 208 ở cả chín góc. Cap không có ngoại lệ ở bất kỳ góc nào.


## Xác nhận bàn giao

Kiểm nhất quán cuối đã qua sau khi sửa giả định audit về giao ngoại lệ C.
Bằng chứng: final-validation.json, validation-core.json, exception-intersections.json,
selected.json và hai CSV corner. Không còn Docker flow/query hoạt động khi
kiểm sau kết thúc. Chỉ compile/check nhẹ và đọc bằng chứng, không mở thêm flow.
Bộ báo cáo hiện khoảng 38 MB theo du (gồm đủ bốn lượt), không còn log thô
>1 MB; đã bỏ 191.059.081 byte log cũ, không viết lại lịch sử Git.
Chỉ commit trên claude/keen-ptolemy-87e1d3, không ghi công AI, không push.
Rà độc lập kết quả cuối vẫn để tài khoản kia làm; không tự đóng Level 2.

## Kiểm bổ sung Magic DRC GDS lượt d — 2026-11-18, 10:32 +07:00

**KẾT QUẢ: CHƯA KIỂM DRC.** Đã xác nhận hash đầu vào đúng lượt d;
không khởi động được Docker nên Magic chưa chạy. **Số lỗi ngoài macro:
chưa xác định (`null`), không phải 0.** Tiêu chí (a) vẫn chưa kiểm đủ.

Đã đọc `AI/AGENTS.md`, L54 và phần bổ sung 06L trong `SoC/SO-TAY-HOC.md`.
L54 yêu cầu kiểm dấu kết thúc, thời điểm ghi báo cáo, mã thoát và OOM trước
khi tin số lỗi. 06L từng dùng 24,5 GB RAM và 8,4 GB swap; bước đổi báo cáo
sang XML sau đó lại làm swap lên 96–99%. Không lấy kết quả 06L thay lượt d.

**Đã kiểm:** `selected_attempt=d`, `selected_tag=soc-25mhz-T042-d`;
SHA-256 tính trực tiếp từ cả ba file khớp từng mục `final_gds_sha256`
trong `SoC/reports/m6-l2/soc-T042/selected.json` (Python assert, exit 0):

| File dưới `SoC/openlane/soc/runs/soc-25mhz-T042-d/` | SHA-256 |
|---|---|
| `56-klayout-streamout/soc_top.gds` (đầu vào dự kiến) | `074a42300c44b12fdd857fa53f1349654d1cc2ba8408c5732583a7b10965d289` |
| `56-klayout-streamout/soc_top.klayout.gds` | `074a42300c44b12fdd857fa53f1349654d1cc2ba8408c5732583a7b10965d289` |
| `55-magic-streamout/soc_top.magic.gds` | `3349a6b0e99203509cb7b008acc2af526861e0e2be2f5beb35d287933d4051f5` |

Các lệnh tiền kiểm đã chạy từ gốc repo:

```bash
sha256sum SoC/openlane/soc/runs/soc-25mhz-T042-d/56-klayout-streamout/soc_top.gds SoC/openlane/soc/runs/soc-25mhz-T042-d/56-klayout-streamout/soc_top.klayout.gds SoC/openlane/soc/runs/soc-25mhz-T042-d/55-magic-streamout/soc_top.magic.gds
free -g
cat /proc/meminfo
df -h . /tmp
docker ps --no-trunc
docker image ls --digests --no-trunc
```

Đối chiếu tự động ngoài `sha256sum` cũng đã chạy bằng lệnh sau, exit 0:

```bash
python3 - <<'PY'
import hashlib, json
from pathlib import Path
s=json.loads(Path('SoC/reports/m6-l2/soc-T042/selected.json').read_text())
assert s['selected_attempt']=='d'
for key,expected in s['final_gds_sha256'].items():
    path=Path('SoC')/key.split(':/work/',1)[1]
    h=hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
    print(json.dumps({'path':str(path),'sha256':h,'expected':expected,'matches_selected':h==expected},ensure_ascii=False))
    assert h==expected
PY
```

Hai lần `free -g` đều cho RAM tổng 25 GiB, khả dụng 23 GiB; swap tổng
16 GiB, dùng 0 GiB, còn 16 GiB. Mẫu `/proc/meminfo` đầu:
`MemAvailable=24989488 kB`, `SwapTotal=16777216 kB`,
`SwapFree=16777216 kB`. Đĩa còn 848 GiB. Chưa chạm ngưỡng dừng RAM khả
dụng dưới 1 GB hoặc swap đầy; đây chỉ là mẫu tiền kiểm, chưa có theo dõi
trong lúc DRC vì DRC chưa khởi động.

**Lỗi gặp và cách xử lý:** cả hai lệnh Docker bị từ chối truy cập socket:

```text
permission denied while trying to connect to the docker API at unix:///var/run/docker.sock
```

Chạy riêng lại `docker ps --no-trunc` xác nhận exit 1. Phiên có chính sách
`approval_policy=never`, không thể xin nâng quyền chạy ngoài sandbox;
dừng phần chạy tại đây, không tìm cách vượt giới hạn. Không có lệnh
`docker run` hoặc Magic nào được thực thi. Do không liệt kê được container,
chưa xác nhận được Docker đang rảnh hoặc trạng thái các container khác.

**Chưa kiểm:** image ghim có sẵn/đúng digest tại thời điểm chạy, chế độ
`--network=none`, mount nguồn `:ro`, chỉ một container hoạt động; Magic DRC
và phân loại lỗi trong/ngoài 16 macro; dấu `DRC Checking DONE`, báo cáo sau
khi kiểm, exit của Magic, OOM và RAM/swap trong khi chạy. Image yêu cầu theo
đề T042 là
`ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`;
chưa xác minh image qua daemon được.

Không chạy flow OpenLane, không sửa GDS/cấu hình/selected.json, không tạo
log DRC lớn, không commit/push. Trước khi làm, `git status --short` chỉ có
`?? SoC/reports/m6-l2/soc-T043-G/`; giữ nguyên thư mục này. Đã đọc bàn nhóm
ở `/mnt/d/Hoc/261/AI/_nhom/` và thấy LOCK trống; không ghi TASKS/LOCK ngoài
repo vì đường dẫn đó ngoài phạm vi được phép ghi của phiên.


## Magic DRC lượt d đã chạy, dừng theo ngưỡng RAM — 2026-11-18

**KẾT QUẢ: CHƯA KIỂM XONG. Số hộp lỗi ngoài macro: chưa xác định
(`null`), không phải 0.** Magic thực sự đọc GDS lượt d và chạy
`drc(full)`, nhưng bị dừng có chủ ý khi RAM khả dụng xuống dưới ngưỡng.
Không báo đạt tiêu chí (a), không đóng T042 hoặc Level 2; (e) vẫn không đạt
như kết luận trước. Không dùng kết quả 06L thay cho lượt này.

**Đã kiểm:** đọc `AI/AGENTS.md`, L54/06L và mục Magic cuối báo cáo;
Docker truy cập được, hai lần `docker ps --no-trunc` ngay trước tạo và
khởi động lại container đều trống. Image ghim có sẵn; không tải image.
Magic 8.3 revision 489, công nghệ sky130A 1.0.493, bộ luật `drc(full)`,
`drc euclidean on`. Chạy trực tiếp Tcl DRC nguyên bản trong image,
**không chạy flow OpenLane**.

Bằng chứng và mọi file sinh thêm nằm trong:
`SoC/reports/m6-l2/soc-T042/magic-d-20261118/`.

### Đầu vào và giới hạn ghi

GDS kiểm: `SoC/openlane/soc/runs/soc-25mhz-T042-d/56-klayout-streamout/soc_top.gds`.
SHA-256 trước và sau chạy đều là:

```text
074a42300c44b12fdd857fa53f1349654d1cc2ba8408c5732583a7b10965d289
```

Cả ba GDS trong `selected.json` đều được băm trực tiếp trước/sau và khớp
lượt d: `soc_top.klayout.gds` cùng hash trên;
`soc_top.magic.gds` là
`3349a6b0e99203509cb7b008acc2af526861e0e2be2f5beb35d287933d4051f5`.
`selected.json`, resolved config, Magic rc/tech và Tcl DRC cũng giữ nguyên
hash. Xem `input-hashes.json`, `supporting-input-hashes.json`,
`verification.json`. Nguồn run và PDK gắn `:ro`; chỉ đầu ra `/out` gắn
`:rw`, root filesystem `--read-only`. `docker inspect` xác nhận
`NetworkMode=none`, đúng ba mount và quyền tương ứng.

Lệnh tạo **duy nhất một container do phiên này tạo**:

```bash
docker run --name t042-magic-d-20261118 --network=none --pull=never --read-only --cap-drop=ALL --security-opt=no-new-privileges --user 1000:1000 -v /home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d:/input:ro -v /home/quanpham071204/m6-pdk:/pdk:ro -v /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261118:/out:rw -e HOME=/out/home -e TMPDIR=/out/tmp -e PYTHONDONTWRITEBYTECODE=1 -w /out ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e python3 /out/container.py
```

Container: `t042-magic-d-20261118`, ID
`2cc0fcca7842394fea1b2b7d4aa0bd68714986870c01fd97a36d87ac7fb9512a`.
`container.py` đợi file `GO` để cho phép đọc Tcl trong image trước khi
chạy. Sau lỗi khởi động nêu dưới, đã khởi động lại **cùng ID**, không tạo
container thứ hai:

```bash
docker ps --no-trunc
docker start -a t042-magic-d-20261118
```

Lệnh Magic bên trong container:

```bash
magic -dnull -noconsole -rcfile /pdk/sky130A/libs.tech/magic/sky130A.magicrc /out/check.tcl
```

`check.tcl` chỉ đặt đầu vào GDS, tên `soc_top`, thư mục đầu ra và gọi
`source /out/reference-drc.tcl` trong `catch`; bản `reference-drc.tcl`
được chép nguyên byte từ `openlane/scripts/magic/drc.tcl` của image.
Không gọi bộ điều phối flow hay đổi cấu hình thiết kế. HOME/TMPDIR đều
trong đầu ra; symlink PDK mặc định dưới HOME cũng chỉ nằm trong đầu ra.
Toàn bộ script tái lập và lệnh đầy đủ được lưu tại đó.

### Thời gian, RAM/swap và dừng

| Mốc | UTC ngày 2026-11-18 | Giờ +07:00 |
|---|---|---|
| Tạo container lần đầu | 03:40:33.866 | 10:40:33.866 |
| Khởi động lại cùng container để chạy DRC | 03:41:48.474 | 10:41:48.474 |
| Bộ giám sát phát hiện ngưỡng và gọi stop | 04:47:58.357 | 11:47:58.357 |
| Container dừng | 04:48:02.726 | 11:48:02.726 |

Thời gian lượt container chạy DRC: **3.974,252 s = 1 giờ 06 phút 14,252 s**.
Đây là thời gian container, chưa có thời điểm Magic hoàn tất vì chưa hoàn tất.

Bộ giám sát host ghi `/proc/meminfo` với mục tiêu mỗi giây và chạy
`free -g` mỗi 10 giây. Ngưỡng dùng đơn vị GiB của `free -g`:
`MemAvailable < 1.048.576 KiB` hoặc swap có tổng >0 và `SwapFree == 0`.
Mẫu gây dừng:

```text
MemAvailable = 1.022.516 KiB = 0,975 GiB
SwapTotal    = 16.777.216 KiB
SwapFree     = 16.775.668 KiB
SwapUsed     = 1.548 KiB (swap chưa đầy)
```

Đã thực thi đúng container:

```bash
docker stop t042-magic-d-20261118
```

`docker stop` exit 0; container exit **137**, `OOMKilled=false`.
Đọc `dmesg --time-format iso` trước/sau đều exit 0, không có dòng OOM hay
killed process. Sau dừng `docker ps --no-trunc` trống; RAM khả dụng trở về
23 GiB. Không khởi động lại sau khi chạm ngưỡng.
Bằng chứng: `run-result.json`, `resource-stop.json`, `memory.jsonl`,
`free-g.log`, `container-inspect-end.json`, `docker-ps-after.txt`,
`kernel-oom-before.json`, `kernel-oom-after.json`.

### Lỗi gặp và giới hạn của lượt chạy

1. Lần khởi động đầu, dòng ghi thời gian trong wrapper dùng Tcl `clock`
   bị Magic từ chối: `invalid command name "clock"`. Magic trả exit 0
   dù Tcl báo lỗi; không có `DRC Checking DONE`, nên không coi là đạt.
   Đã lưu nguyên bằng chứng trong `startup-error/`, bỏ riêng dòng ghi
   thời gian trong script đầu ra rồi khởi động lại cùng container. Không
   sửa GDS, PDK hoặc cấu hình thiết kế. Thời gian lấy từ host/Docker.
2. Bộ giám sát lần khởi động lại gặp race: `docker inspect` còn thấy
   container ở trạng thái dừng trước khi `docker start` có hiệu lực,
   làm assert về `docker ps` dừng bộ giám sát. Đã kiểm thủ công
   `free -g`, xác nhận Magic đang nạp GDS rồi nối `supervise.py` vào
   **container đang chạy**, không tạo/chạy lại container khác. Nhật ký
   có 3.725 mẫu, khoảng trống đầu 33,291 s; sau nối lại, khoảng cách mẫu
   lớn nhất thực tế 12,945 s do thời gian gọi CLI. Không khẳng định đã
   lấy mẫu đều đặn mỗi giây xuyên suốt. Ngưỡng RAM được phát hiện và
   lệnh stop đã thực hiện như trên.
3. Kiểm hậu kỳ `docker events` cho thấy **27 container khác** đã được
   tạo/chạy ngắn hạn trong khoảng Magic hoạt động, cùng image OpenLane2;
   chúng không thuộc các lệnh tạo container của phiên này. Ví dụ
   `suspicious_knuth` tạo lúc 03:46:49.646 UTC, `zen_lehmann` tạo lúc
   04:26:49.480 UTC. Không suy đoán ai chạy hoặc nội dung bên trong,
   không đụng hay dừng các container đó. Phiên này tạo đúng một ID
   (`create=1`, `start=2` cho cùng ID), nhưng **điều kiện toàn daemon
   chỉ một container xuyên suốt không được giữ**. Các mẫu `docker ps`
   trước/trong/sau chỉ là ảnh chụp tại thời điểm lấy mẫu; lời cập nhật
   "chỉ có container này" chỉ đúng ở các thời điểm đã xem, không chứng
   minh độc quyền daemon cả lượt. Xem `docker-events.jsonl` và
   `docker-event-audit.json`. Không quy toàn bộ RAM máy cho riêng Magic.

### Chưa kiểm

Log cuối dừng ở `Loading DRC CIF style.`, không có `DRC Checking DONE`
hoặc `[INFO] COUNT:`. `reports/drc_violations.magic.rpt` **0 byte**, mtime
03:42:41.142 UTC (lúc bắt đầu kiểm, không phải sau kiểm). Không có mã
thoát tự nhiên của Magic ở lượt DRC; mã 137 là của container bị dừng.
Đúng L54, báo cáo rỗng này **không chứng minh 0 lỗi**.

Đã trích outlines của 16 macro từ DEF cuối stage51 và kích thước LEF,
có hash DEF/LEF trong `macro-outlines.json`. Bộ phân loại dự kiến chỉ miễn
hộp lỗi nằm hoàn toàn trong một macro; hộp ngoài hoặc cắt biên vẫn tính
ngoài macro, không xét riêng tâm. **Chưa chạy phân loại** vì không có báo
cáo hoàn tất; tổng hộp, hộp ngoài/cắt biên và số theo luật đều chưa xác định.
Không kết luận DRC bên trong SRAM; các giới hạn TT-only và năm rule SRAM
bị KLayout loại vẫn giữ nguyên. Không chạy lại LVS/STA/antenna/KLayout
trong phiên Magic này.

Chỉ ghi đầu ra Magic và **nối mục này ở cuối** `AI/T042-BAOCAO.md`.
Không sửa `AI/NOTES.md` hay sổ tay; băm trước/sau xác nhận các file đó
không đổi. Không đọc/sửa worktree H1/H2/H3/G; không sửa GDS/cấu hình,
không chạy flow OpenLane, không commit/push, không commit log >1 MB.


## Thu kết quả Magic DRC GDS lượt d hoàn tất — 2026-11-20, 00:22 +07:00 (Gemini qua agy)

- **Bên thu kết quả:** Gemini qua `agy` (chỉ đọc dữ liệu đã hoàn tất trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/`, không chạy lại Magic, không mở container, không sửa dữ liệu trong thư mục đó).
- **KẾT QUẢ MAGIC DRC TRÊN GDS LƯỢT D (`soc-25mhz-T042-d`):** **HỢP LỆ THEO L54; 0 hộp lỗi ngoài 16 macro SRAM** (cả khi xét theo tâm ô `outside_by_center = 0` lẫn khi xét theo hình chữ nhật đóng nguyên vẹn `outside_including_crossing = 0`, `crossing = 0`); toàn bộ **75.792.909 hộp lỗi** (trên 30 chuỗi tiêu đề luật của Magic, cùng tập luật với lượt 06L; không có `nwell.4`) đều nằm hoàn toàn bên trong 16 macro SRAM (`inside_by_center = 75.792.909`, `inside = 75.792.909`).
- **Trạng thái chung của T042:** Tiêu chí (a) trên GDS lượt d đạt DRC ngoài macro (KLayout DRC 0; Magic DRC ngoài 16 macro SRAM 0 hộp lỗi). Tổng thể T042 vẫn **KHÔNG ĐẠT** vì tiêu chí (e) còn 351 chân slew ngoài ngoại lệ và 284 chân cap ở góc xấu nhất như đã ghi ở đầu báo cáo.

### 1. Kiểm tính hợp lệ theo L54 trước khi đọc số lỗi

Tất cả điều kiện hoàn tất theo L54 trong `/home/quanpham071204/soc-teleport/SoC/SO-TAY-HOC.md` đã được đối chiếu từ hồ sơ tại `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/`:

1. **Dòng kết thúc `DRC Checking DONE` trong log Magic:**
   - File `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/magic.log` (80.244 byte, 850 dòng) có đủ các dòng kết thúc ở dòng 846–850, không có `T042_MAGIC_ERROR`:
     ```text
     [INFO] COUNT: 75792909
     [INFO] Should be divided by 3 or 4
     [INFO] DRC Checking DONE (/out/reports/drc_violations.magic.rpt)
     [INFO] Saving mag view with DRC errors (/out/views/soc_top.drc.mag)
     [INFO] Saved
     ```
2. **Báo cáo DRC được ghi sau khi bước bắt đầu:**
   - Container `t042-magic-d-20261119` (ID `74a6f40158f67f7d76b327a42bce09bcacffd70f6c1f117e5c7bbea842ec306a`) khởi chạy lúc `2026-11-19T15:23:52.188219387Z` (`22:23:52.188 +07:00`); tiến trình Magic bắt đầu lúc `2026-11-19T15:23:52.504826+00:00`.
   - Báo cáo `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/reports/drc_violations.magic.rpt` có kích thước **3.284.066.836 byte** (~3,06 GiB), thời điểm ghi cuối (`mtime`) là **`2026-11-19T17:09:02.855319+00:00`** (`2026-11-20 00:09:02.855318877 +07:00`), tức ghi xong **sau khi bước bắt đầu 6.310,351 giây (~1 giờ 45 phút 10 giây)**, và kết thúc bằng `[INFO] COUNT: 75792909`.
   - File `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/views/soc_top.drc.mag` (117.579.580 byte) ghi xong lúc `2026-11-19T17:09:12.433743+00:00`.
3. **Magic tự thoát (`exit`):**
   - `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/magic-exit.json` ghi nhận tiến trình Magic hoàn tất lúc `2026-11-19T17:09:14.504515+00:00` với `exit_code: 0` (tự thoát qua `exit 0` ở cuối `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/reference-drc.tcl`).
   - `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/run-result.json` và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/container-inspect-end.json` ghi nhận container thoát lúc `2026-11-19T17:09:14.821993422Z` với `docker_run_exit: 0`, `container_exit: 0` (`State.Status = "exited"`, `State.ExitCode = 0`), tổng thời gian `elapsed_s = 6496.571` giây (~1 giờ 48 phút 16,571 giây).
4. **`dmesg` và `docker inspect` không có OOM:**
   - `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/container-inspect-end.json` và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/run-result.json` xác nhận `State.OOMKilled = false`, `State.Error = ""`, `State.ExitCode = 0`.
   - `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/kernel-oom-before.json` (`15:23:51.951873+00:00`) và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/kernel-oom-after.json` (`17:09:17.276188+00:00`) đều có `exit_code: 0`, `oom_line_count: 0`, `oom_lines: []`.
   - Phiên Gemini qua `agy` chạy trực tiếp `dmesg --time-format iso` khi thu kết quả cũng cho `exit_code: 0`, `oom_line_count: 0`.
5. **Bộ giám sát có dừng container hay không và vì ngưỡng nào:**
   - Bộ giám sát `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/monitor.py` (PID `2635`) đặt ngưỡng dừng kết hợp (`AND`): chỉ dừng container khi **`MemAvailable < 1.048.576 KiB` (1 GiB) VÀ `SwapUsed > 14.680.064 KiB` (14 GiB)**.
   - Theo `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/run-result.json` và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/supervise-daemon.log`, trong lượt chạy `MemAvailable` thấp nhất xuống `54.760 KiB` (~53,48 MiB), nhưng `SwapUsed` cao nhất chỉ đạt **`7.952.428 KiB` (~7,584 GiB)** (`SwapFree` thấp nhất `8.824.788 KiB` trên tổng `16.777.216 KiB`), chưa bao giờ vượt ngưỡng `SwapUsed > 14.680.064 KiB`.
   - Vì vậy **bộ giám sát KHÔNG dừng container** (`resource_stop: null`, không có `resource-stop.json`), để Magic chạy trọn vẹn tới khi tự thoát với mã 0.

### 2. Phân loại hộp lỗi ngoài và trong 16 macro SRAM

Khi container thoát với mã 0, `monitor.py` đã tự động gọi `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/classify.py` (`17:09:17.395482+00:00` → `17:14:09.581864+00:00`) xuất ra `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/classification.json` và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/classify.log`. Sau khi `monitor.py` kết thúc, phiên Gemini qua `agy` cũng đã thực thi lại chính mã nguồn `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/classify.py` ở **chế độ chỉ đọc trong bộ nhớ** (chặn thao tác ghi file bằng `io.StringIO` và kiểm tra snapshot `size`/`mtime_ns`/`sha256` toàn thư mục trước–sau không đổi). Hai kết quả khớp tuyệt đối từng trường:

- **Tổng số hộp lỗi (`total`, khớp `[INFO] COUNT:`):** `75.792.909` (đơn vị: hộp lỗi của Magic, không phải số lỗi vật lý riêng biệt; so với lượt 06L là `83.620.768`).
- **Xét theo tâm ô (`by_center`, cùng quy ước với 06L trong `/home/quanpham071204/soc-teleport/SoC/SO-TAY-HOC.md`):**
  - Ngoài 16 macro SRAM (`outside_by_center`): **`0`**
  - Trong 16 macro SRAM (`inside_by_center`): **`75.792.909`**
- **Xét theo hình chữ nhật lỗi đóng nguyên vẹn (`complete closed error rectangle`):**
  - Ngoài 16 macro SRAM, kể cả cắt biên (`outside_including_crossing`): **`0`**
  - Cắt biên macro (`crossing`): **`0`**
  - Nằm hoàn toàn trong một macro SRAM (`inside`): **`75.792.909`**
- **Mẫu hộp lỗi ngoài macro (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/outside-boxes-sample.jsonl`):** `0` mẫu (0 byte).

#### Phân bố theo từng luật (30 chuỗi tiêu đề luật trong báo cáo Magic, sắp giảm dần theo số hộp lỗi)

| Luật trong `drc_violations.magic.rpt` | Tổng hộp lỗi | Trong macro (theo tâm ô) | Ngoài macro (theo tâm ô) | Trong macro (trọn hộp) | Ngoài/cắt biên (trọn hộp) |
|---|---:|---:|---:|---:|---:|
| `N-Diffusion spacing to N-well < 0.34um (diff/tap.9)` | 8.253.830 | 8.253.830 | 0 | 8.253.830 | 0 |
| `Local interconnect width < 0.17um (li.1)` | 6.228.095 | 6.228.095 | 0 | 6.228.095 | 0 |
| `poly overlap of poly contact < 0.05um (licon.8)` | 5.057.531 | 5.057.531 | 0 | 5.057.531 | 0 |
| `poly overhang of SRAM core transistor < 0.11um (poly.8)` | 5.006.932 | 5.006.932 | 0 | 5.006.932 | 0 |
| `Diffusion width < 0.15um (diff/tap.1)` | 4.978.162 | 4.978.162 | 0 | 4.978.162 | 0 |
| `N-diffusion overlap of N-diffusion contact < 0.04um (licon.5a)` | 4.821.444 | 4.821.444 | 0 | 4.821.444 | 0 |
| `poly contact spacing to diffusion < 0.19um (licon.14)` | 4.646.165 | 4.646.165 | 0 | 4.646.165 | 0 |
| `Via1 width < 0.26um (via.1a + 2 * via.4a)` | 4.365.234 | 4.365.234 | 0 | 4.365.234 | 0 |
| `poly spacing to Diffusion < 0.075um (poly.4)` | 3.664.464 | 3.664.464 | 0 | 3.664.464 | 0 |
| `N-diffusion contact width < 0.17um (licon.1)` | 2.761.914 | 2.761.914 | 0 | 2.761.914 | 0 |
| `Local interconnect spacing < 0.17um (li.3)` | 2.525.509 | 2.525.509 | 0 | 2.525.509 | 0 |
| `N-well overlap of N-tap < 0.18um (diff/tap.10)` | 2.487.647 | 2.487.647 | 0 | 2.487.647 | 0 |
| `poly contact width        < 0.17um (licon.1)` | 2.453.190 | 2.453.190 | 0 | 2.453.190 | 0 |
| `Metal1 overlap of local interconnect contact < 0.03um (met1.4)` | 2.300.570 | 2.300.570 | 0 | 2.300.570 | 0 |
| `poly overlap of poly contact < 0.08um in one direction (licon.8a)` | 1.853.250 | 1.853.250 | 0 | 1.853.250 | 0 |
| `P-tap overlap of P-tap contact < 0.12um in one direction (licon.7)` | 1.839.220 | 1.839.220 | 0 | 1.839.220 | 0 |
| `Core local interconnect spacing < 0.14um (li.c2)` | 1.810.744 | 1.810.744 | 0 | 1.810.744 | 0 |
| `Diffusion contact to SRAM gate < 0.04um (licon.11)` | 1.722.552 | 1.722.552 | 0 | 1.722.552 | 0 |
| `This layer can't abut or partially overlap between subcells` | 1.363.576 | 1.363.576 | 0 | 1.363.576 | 0 |
| `P-diffusion overlap of P-diffusion contact < 0.04um (licon.5a)` | 1.358.290 | 1.358.290 | 0 | 1.358.290 | 0 |
| `nFET cannot abut P-diffusion (diff/tap.3)` | 1.149.170 | 1.149.170 | 0 | 1.149.170 | 0 |
| `P-diffusion contact width < 0.17um (licon.1)` | 1.135.692 | 1.135.692 | 0 | 1.135.692 | 0 |
| `Local interconnect overlap of diffusion contact < 0.08um in one direction (li.5)` | 908.332 | 908.332 | 0 | 908.332 | 0 |
| `P-Transistor in SRAM core width < 0.14um (diff/tap.2)` | 905.372 | 905.372 | 0 | 905.372 | 0 |
| `poly spacing < 0.21um (poly.2)` | 805.896 | 805.896 | 0 | 805.896 | 0 |
| `P-tap minimum area < 0.07011um^2 (psd.10b)` | 688.670 | 688.670 | 0 | 688.670 | 0 |
| `N-tap contact width     < 0.17um (licon.1)` | 678.600 | 678.600 | 0 | 678.600 | 0 |
| `N-diffusion overlap of N-diffusion contact < 0.06um in one direction (licon.5c)` | 15.020 | 15.020 | 0 | 15.020 | 0 |
| `N-Diffusion overhang of nFET < 0.25um (poly.7)` | 7.670 | 7.670 | 0 | 7.670 | 0 |
| `N-well overlap of Deep N-well < 0.4um outside, 1.03um inside (nwell.5a, 7)` | 168 | 168 | 0 | 168 | 0 |
| **Tổng cộng** | **75.792.909** | **75.792.909** | **0** | **75.792.909** | **0** |

#### Phân bố theo từng macro trong 16 macro SRAM

| Macro instance | Hộp lỗi trong macro (theo tâm ô) | Hộp lỗi trong macro (trọn hộp) |
|---|---:|---:|
| `g_cpu_sram.u_cpu_ram.g_bank[0].u_macro` | 5.577.489 | 5.577.489 |
| `g_cpu_sram.u_cpu_ram.g_bank[1].u_macro` | 5.576.603 | 5.576.603 |
| `g_cpu_sram.u_cpu_ram.g_bank[2].u_macro` | 5.577.497 | 5.577.497 |
| `g_cpu_sram.u_cpu_ram.g_bank[3].u_macro` | 5.576.601 | 5.576.601 |
| `g_cpu_sram.u_cpu_ram.g_bank[4].u_macro` | 5.575.338 | 5.575.338 |
| `g_cpu_sram.u_cpu_ram.g_bank[5].u_macro` | 5.574.458 | 5.574.458 |
| `g_cpu_sram.u_cpu_ram.g_bank[6].u_macro` | 5.575.346 | 5.575.346 |
| `g_cpu_sram.u_cpu_ram.g_bank[7].u_macro` | 5.574.456 | 5.574.456 |
| `g_tensor_sram.u_tensor_ram.g_bank[0].u_macro` | 3.812.000 | 3.812.000 |
| `g_tensor_sram.u_tensor_ram.g_bank[1].u_macro` | 3.297.417 | 3.297.417 |
| `g_tensor_sram.u_tensor_ram.g_bank[2].u_macro` | 3.812.000 | 3.812.000 |
| `g_tensor_sram.u_tensor_ram.g_bank[3].u_macro` | 4.276.334 | 4.276.334 |
| `g_tensor_sram.u_tensor_ram.g_bank[4].u_macro` | 3.736.490 | 3.736.490 |
| `g_tensor_sram.u_tensor_ram.g_bank[5].u_macro` | 4.293.701 | 4.293.701 |
| `g_tensor_sram.u_tensor_ram.g_bank[6].u_macro` | 3.736.490 | 3.736.490 |
| `g_tensor_sram.u_tensor_ram.g_bank[7].u_macro` | 4.220.689 | 4.220.689 |
| **Tổng cộng (16 macro)** | **75.792.909** | **75.792.909** |

### 3. Đã kiểm và chưa kiểm

- **Đã kiểm:**
  - Đọc `/home/quanpham071204/soc-teleport/AI/AGENTS.md`, L54 và mục 06L trong `/home/quanpham071204/soc-teleport/SoC/SO-TAY-HOC.md`, các mục Magic cuối `/home/quanpham071204/soc-teleport/AI/T042-BAOCAO.md`, và toàn bộ hồ sơ trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/`.
  - Tính trực tiếp SHA-256 trên đĩa và đối chiếu khớp với `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/selected.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/input-hashes.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/supporting-input-hashes.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/macro-outlines.json` cho mọi file trong workspace:
    - `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/56-klayout-streamout/soc_top.gds`: `074a42300c44b12fdd857fa53f1349654d1cc2ba8408c5732583a7b10965d289` (`92.632.876` byte)
    - `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/56-klayout-streamout/soc_top.klayout.gds`: `074a42300c44b12fdd857fa53f1349654d1cc2ba8408c5732583a7b10965d289` (`92.632.876` byte)
    - `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/55-magic-streamout/soc_top.magic.gds`: `3349a6b0e99203509cb7b008acc2af526861e0e2be2f5beb35d287933d4051f5` (`162.795.964` byte)
    - `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/reference-drc.tcl`: `b251d57c8e90a00a4a7364ba577308a9c579c67291309ff5c121a5789ce41e99`
    - `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/selected.json`: `f5dd751618fa53915c3d000bd3a03c071031685b3d4d5187787ca7539a13faad`
    - `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/resolved.json`: `38fd9a2bc75bbcbcfd188362fca823382b672157de470faccff0aed5bbd25b77`
    - `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/51-odb-cellfrequencytables/soc_top.def`: `1410a4f19d63489816d0141c122b8e1cf7985da5a3ba7e66f242119c8e309bc2`
  - Kiểm đủ 5 dấu hiệu L54 (dòng `DRC Checking DONE`, kích thước/thời điểm ghi `drc_violations.magic.rpt` sau lúc bắt đầu 1 giờ 45 phút 10 giây, mã thoát 0 của Magic và container, `OOMKilled=false` và `dmesg` 0 dòng OOM trước/sau/hiện tại, `resource_stop=null` với ngưỡng dừng `MemAvailable < 1.048.576 KiB` và `SwapUsed > 14.680.064 KiB`).
  - Thực thi độc lập `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/classify.py` ở chế độ chỉ đọc trong bộ nhớ, đối chiếu khớp 100% với `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/classification.json` và xác nhận snapshot toàn bộ thư mục `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/` không thay đổi.
- **Chưa kiểm:**
  - Trong sandbox của phiên `agy` không có binary `docker` và không gắn `/home/quanpham071204/m6-pdk`, nên trạng thái `docker inspect`/`docker ps` và hash của 3 file PDK ngoài workspace (`sky130A.magicrc`, `sky130A.tech`, `sky130_sram_2kbyte_1rw1r_32x512_8.lef`) được kiểm qua các file bằng chứng do `monitor.py` đã thu trên host (`container-inspect-start.json`, `container-inspect-running.json`, `container-inspect-end.json`, `docker-ps-before.txt`, `docker-ps-after.txt`, `supporting-input-hashes.json`, `macro-outlines.json`), không gọi lại daemon Docker trực tiếp từ trong sandbox.
  - Không đối chiếu bộ luật riêng của xưởng cho lõi OpenRAM SRAM (75.792.909 hộp lỗi đều nằm trong 16 macro SRAM); các giới hạn Liberty macro TT-only và 5 rule SRAM bị KLayout loại trừ vẫn giữ nguyên như đặc tả.
  - Không chạy lại Magic, không mở container, không chạy lại flow OpenLane hay STA/LVS/KLayout/RTL, không sửa `/home/quanpham071204/soc-teleport/SoC/SO-TAY-HOC.md` hay `/home/quanpham071204/soc-teleport/AI/NOTES.md`, không commit, không push.
