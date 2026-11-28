# T043 — báo cáo thực hiện theo D1–D4

KẾT QUẢ: KHÔNG ĐẠT; probe2 theo D4 gãy DRT-0218, không qua cổng full.
Bản giữ: T042-d; không có ứng viên full T043 mới.
Ngân sách: 0/4 full, 2/2 probe; dừng toàn bộ T043, không chạy thêm.
Probe2: repair/placement xong, nhưng net bảo vệ bị đổi master/vị trí và DRT gãy.
Sau sửa: chưa có antenna/RCX/STA chín góc hoàn tất; không kết luận điện/hold.
Bản d giữ (b)–(d), KLayout 0; Magic GDS d chưa kiểm, (e) không đạt 351/284.
Prediction probe2 đã commit riêng a756924 trước started 9,639866 giây.
Nhánh claude/keen-ptolemy-87e1d3; không push; rà D4 CLI bị chặn, chưa thực hiện.

## Probe2 theo D4: kết quả hiện tại

D4 thay điều kiện probe2 nội bộ/ECO của D1; Quân trực tiếp giao chạy probe2.
Những đoạn dừng theo D1 ở phần lịch sử bên dưới không còn là quyết định
cho probe2. Đã dùng đúng tag mới `soc-T043-probe2` một lần, từ d stage42,
không dựng lại d, không sửa tag cũ. Không mở a–d vì probe2 không qua cổng.

Commit prediction **a7569244e7cf923ae4869b548b917d340232d646**, lúc
2026-11-17 18:34:07 UTC. Started **18:34:16.639866 UTC**, finished
**18:36:26.888119 UTC**, cùng ngày; chạy 130,248253 giây. Invocation ghi
đúng HEAD; nguồn config/flow/Tcl/target/RTL/firmware đã hash lúc đầu vẫn
trùng sau chạy. Flow gốc exit **2**, collector exit **1**; giữ hai mã riêng.
Đây là lỗi công cụ DRT, không phải exit2 chỉ do deferred slew/cap.

### Đúng can thiệp D4

Config probe2 trùng probe1 ngoài biến **T043 tự thêm**
`T043_PLACEMENT_PARASITICS=true` để chọn Tcl riêng; không trình bày nó như
biến có sẵn của OpenLane. Tcl probe1 không sửa. Diff lệnh thực thi chỉ có:
đổi `estimate_parasitics -global_routing` thành **`-placement`** và marker
nguồn; bỏ hai lời gọi `global_route -start_incremental/-end_incremental`
quanh legalize để đáp ứng cấm GRT của D4. Không còn lời gọi GRT tường minh
trong chuỗi probe. Log không có marker GRT; không dùng sự vắng marker để
khẳng định mọi hành vi nội bộ của binary. Không API nội bộ/ECO.

Giữ 269 target dữ liệu, cùng file `baseline/probe1-nets.tcl`, 34.729 net
bảo vệ gồm 578 clock, margin 40/40 và `-max_wire_length 0`; binary vẫn báo
ngưỡng thực 6335 µm. Đúng 1 repair điện, 1 block antenna ≤4 vòng/margin 0;
83 step ID không đổi. Chuỗi thực tế đi qua RCX/STA đối chứng → repair →
detailed_placement/check_placement → bắt đầu DRT rồi gãy; tới 0 block antenna.
Không sửa source khi đang chạy, không chạy vòng điện/route cứu lỗi.

**Giới hạn mô hình:** placement không dùng dây đã đi. Sửa dựa trên ước
lượng theo vị trí; không gọi kết quả là sửa theo RC thật. Quyết định điện
cuối phải do reroute/RCX/STA chín góc trên dây thật; probe này chưa tới đó.
Sau đọc SPEF log còn 35.543 driver unannotated và không report annotation
lại sau estimate, nên annotation của context resizer chưa được chứng minh.

### Những phép đo đã hoàn tất

RCX ba RC và STA trước sửa đủ 9 góc; 54 metric slew/cap/slack/path và các hàng
pin/limit/actual trong cả 9 checks trùng đúng d. Đây là đối chứng cùng
snapshot của probe, không thay cho số sau sửa. Audit chỉ đọc xác nhận
before-repair giữ kết nối, master, vị trí, hướng, macro/khuôn của d42;
chỉ cờ dont-touch đổi đúng như khai báo.

| Phép đo từ DB đã lưu | Trước sửa | Sau repair | Sau legalize |
|---|---:|---:|---:|
| Net gốc mục tiêu đổi signature | 0 | 202 | 205 |
| Net gốc ngoài mục tiêu đổi signature | 0 | 206 | 221 |
| Net clock đổi signature | 0 | 0 | 0 |
| Buffer tổng (`__buf_*`/`__clkbuf_*`) | 9304 | 9350 | 9350 |
| Diode tổng | 2499 | 2499 | 2499 |
| Instance mới / net mới | — | 44 / 44 | 44 / 44 |
| Instance cũ đổi master / vị trí | — | 193 / 70 | 193 / 225 |

Signature gồm kết nối/master/vị trí chân cell. Trong net bảo vệ, kết nối
chân vẫn giữ nguyên, nhưng 206 net bị đổi master; 73 net bị tác động vị trí
sau repair, 94 sau legalize. Hợp các thuộc tính này là 206/221, không cộng
các nhóm chồng nhau. Ví dụ `_06396_` và `_06397_` bị tác động khi
`_23460_` đổi xnor2_2→xnor2_4 và dời vị trí. Vì vậy dont-touch trên net
không đủ giữ master/tải/vị trí của mọi cell nối tới net được bảo vệ;
**cổng phạm vi không đạt**. 578 clock giữ signature ở hai DB đã lưu;
16 macro/khuôn và nguồn cấp của instance cũ không đổi. Không suy các kiểm
trên snapshot trước DRT thành signoff cuối hoặc chứng minh tương đương.

Log RSZ báo 44 buffer được chèn và 208 lượt resize. DB có 44 instance mới,
193 instance cũ đổi master; 208 là số thao tác, không phải số cell khác nhau.
Tổng buffer tăng **46**, gồm 44 mới và 2 instance từ cell delay sang clkbuf_2:
`hold1936`: dlygate4sd3_1→clkbuf_2; `wire3585`: dlymetal6s2s_1→clkbuf_2.
Các thay đổi này có thể tác động hold; chưa có STA sau sửa để định lượng.
44 cell mới còn chân nguồn chưa nối trong snapshot trung gian vì chuỗi gãy
trước write_views; không báo đã bảo toàn nguồn cấp của kết quả cuối.

Cả 44 net mới đều 0 guide và không có dây chi tiết sau repair/placement.
Placement/check_placement đã trả về thành công, DB after-placement tồn tại.
DRT cảnh báo pin thiếu guide, `_08989_` có 2 pin không được thăm với 3 guide,
rồi **`DRT-0218: Guide is not connected to design`** tại Tcl dòng 102.
Đây là bằng chứng guide hiện có không tương thích với thiết kế sau sửa;
chưa quy mọi cảnh báo cho riêng 44 net mới hoặc khẳng định nguyên nhân gốc
đã được cô lập. Không có after-electrical-reroute.odb/state_out của bước
sửa, không có antenna/RCX/STA cuối. Không dùng DB trung gian làm ứng viên.

### Prediction, cổng và quyết định dừng

Giữ nguyên prediction đã commit trong EXPERIMENTS và
`probe2-preflight/prediction.json`. Điểm dự đoán 50 net thực đổi/100 buffer
thêm không khớp quan sát sau repair 202 net/+46 buffer; 202 vượt khoảng kỳ vọng
1–150, còn +46 nằm trong 0–400 (chặn buffer 0–800). Đây là so sánh tại DB
**trung gian**, không chấm các số sau signoff vốn chưa có. Chặn 0 thay đổi
ngoài target sai ngay tại 206 net sau repair/221 sau placement. Điện toàn
chip/target/ratio/timing/antenna/routing cuối đều **chưa kiểm**; không gán 0
và không chấm từ baseline. `prediction-comparison.json` lưu cách chấm này.

Chuỗi kỹ thuật **không hợp lệ**, cổng chuyển full **FAIL** do DRT gãy và
phạm vi không giữ. D2: thực tế 1 repair bắt đầu/kết thúc, 1 DRT bắt đầu/0 kết
thúc, 0 vòng antenna; không chạm trần rồi lặp thêm. D4 đã dùng 2/2 probe;
**dừng toàn bộ T043**, không mở full, không resume/reroute để chữa lỗi.
Giữ d có setup/hold dương; tiêu chí 10 vẫn không đạt, không sửa SPEC hoặc
đề xuất ngoại lệ mới. Các kết luận D3 về 51 chân ra macro vẫn là screening, không
có chứng minh bất khả thi.

Kernel trước/sau đọc được; collector đối chiếu toàn bộ nội dung/thứ tự
bản tin sau bỏ nhãn ctime do WSL chỉnh giờ, không có OOM mới. Có marker lỗi,
console kết thúc và mã thoát thật. Không có phép đo KLayout/LVS/Magic của
probe; số sạch của d chỉ áp dụng d. Không chạy lại RTL/UVM/MNIST vì nguồn
chức năng không đổi. Không sửa sổ tay; Claude duyệt cuối và ghi bài học.

Hồ sơ mới: `SoC/reports/m6-l2/soc-T043/probe2/`, có invocation, source/hash,
input/resolved, stages/checks/exit/kernel/log nhỏ, auditDB/source đã dùng,
decision và prediction-comparison. Không commit ODB/DEF/SPEF/GDS/runs hay
log thô >1 MB. Lệnh chạy thêm duy nhất:

```bash
python3 SoC/openlane/soc/supervise_t043.py probe2
python3 SoC/openlane/soc/collect_t043.py probe2   # exit1, KHÔNG ĐẠT
# audit_t043_probe2.py chạy read-only bằng openroad -exit -python trong image ghim
python3 SoC/openlane/soc/summarize_t043_probe2.py # exit0, xác minh hồ sơ FAIL
```

Lỗi thu hồ sơ đã xử lý: Git/Docker cần quyền ngoài sandbox; chưa commit
trước đó nên chỉ chạy sau commit thành công. Query config cần State rỗng
và tách marker khỏi 83 step. Audit cần Python nhúng của OpenROAD (python3
thường không có odb); warning ORD-0039 trước JSON giữ nguyên trong execution
log và tách khỏi JSON đã parse. Không lỗi nào được dùng để chạy thêm probe.

Rà độc lập D4 bằng Codex A CLI chưa thực hiện: bộ duyệt tự động từ chối
vì lệnh có thể gửi source/log/report của repo tới dịch vụ ngoài. Wrapper và
config cho thấy tài khoản A dùng provider OpenAI mặc định; 9router chỉ còn
khai báo cũ, không được chọn. Đã xin Quân quyền gửi rõ tới OpenAI; không
thử đường vòng. Tự kiểm không được coi là rà độc lập, Claude còn duyệt cuối.

## Hồ sơ probe1 theo D1–D3 (lịch sử trước D4)

Phần dưới giữ nguyên nội dung báo cáo sau probe1 và phản hồi R1–R7.
Các câu “không dùng probe2”/“không có yêu cầu chạy thêm” là quyết định theo
D1 tại mốc đó; **D4 và kết quả probe2 ở trên thay cho quyết định ấy**.

## Kết quả và quyết định dừng

Commit riêng `730adcef4f7fc83a9be6317b350f42bee46d661d` lúc
2026-11-17 17:33:49 UTC chứa phân loại/script/CSV/trích nguồn, bảng D3,
lựa chọn và prediction. Probe bắt đầu 17:33:59.914343 UTC, sau commit
10,914343 giây, kết thúc 17:36:21.334431 UTC. Invocation ghi đúng HEAD,
image digest/PDK/overlay 0/4 jobs và không có container khác.

Probe đi từ ODB42 của d, không dựng lại nền. RCX đối chứng và STA đủ 9 góc
hoàn tất; 54 khóa đếm slew/cap, setup/hold slack và path vi phạm trùng
**đúng bằng** STA cuối d. Bước sửa để 269 net mục tiêu không bảo vệ và đặt dont-touch cho
34.729 net còn lại, gồm clock; snapshot có 5.152 guide mục tiêu.
Nguồn resizer khai báo rõ global_routing. API thực gọi đúng 1 lần
repair_design với margin 40/40 và max_wire_length 0. Binary tự đổi 0 thành
6335 um (RSZ0058); không nhầm 0 là tắt mọi sửa chiều dài.

Lần sửa gãy trong Tcl dòng 87 vì `GRT-0232`, trước REPAIR_END. Dòng tiến
độ cuối (iteration 3500) ghi resized 1/buffer 1/nets repaired 2; đó là bộ đếm
trung gian, **không** là tổng cell hoặc hiệu quả cuối. Không có
state_out/after-repair.odb, chưa tới audit scope hay các lệnh placement/
DRT tường minh sau repair và chưa tới block antenna/RCX/STA cuối. Không
loại trừ placement hoặc routing nội bộ đã xảy ra bên trong repair_design. Không biết clock/net ngoài
target có đổi trong process gãy; không báo 0 hoặc nói đã bảo toàn.

D1 chỉ cho probe2 API nội bộ/ECO khi probe1 hợp lệ về chuỗi nhưng thiếu
phủ target. Điều kiện đó chưa có. Không sửa lén chuỗi rồi dùng lại tag,
không dùng probe2 làm lượt chữa lỗi khởi tạo, không mở full với API chưa
chứng minh. Đây là điều kiện dừng của đề; ngân sách tối đa không phải
số lượt buộc chạy hết. Giữ d là phương án có timing dương, không đề xuất
sửa SPEC. Không đạt riêng (e), cũng không đạt toàn tiêu chí 10.

## Chín góc: nền d, cha và bản giữ

Cha = d, bản giữ = d, cùng snapshot/GDS, không trộn thiết kế. Bảng dưới là
số **d đã hoàn tất**, cũng bằng STA đối chứng trước sửa của probe. Không
có số sau sửa hoặc ứng viên T043; dấu “chưa kiểm” không là 0.

| Góc | d/cha/bản giữ: slew thô / ngoài ngoại lệ | Cap | Setup ns | Hold ns | Probe sau sửa |
|---|---:|---:|---:|---:|---|
| nom_tt_025C_1v80 | 210 / 2 | 228 | 11.834249470895 | 0.223063573926 | chưa kiểm |
| nom_ss_100C_1v60 | 455 / 247 | 229 | 5.288242882166 | 0.707657064088 | chưa kiểm |
| nom_ff_n40C_1v95 | 208 / 0 | 226 | 14.631578140996 | 0.041751492334 | chưa kiểm |
| min_tt_025C_1v80 | 208 / 0 | 116 | 12.119859237039 | 0.231463077478 | chưa kiểm |
| min_ss_100C_1v60 | 382 / 174 | 118 | 5.784802134382 | 0.732031789239 | chưa kiểm |
| min_ff_n40C_1v95 | 208 / 0 | 114 | 14.881303721612 | 0.051286532028 | chưa kiểm |
| max_tt_025C_1v80 | 218 / 10 | 283 | 11.640466697805 | 0.207313949653 | chưa kiểm |
| max_ss_100C_1v60 | 559 / 351 | 284 | 4.992063792529 | 0.685482356946 | chưa kiểm |
| max_ff_n40C_1v95 | 208 / 0 | 282 | 14.402598632494 | 0.030384362553 | chưa kiểm |

D: setupmin +4,99206379252862 ns tại max_ss, holdmin +0,030384362552664818 ns
tại max_ff, 0 path setup/hold vi phạm từng góc. STA_MAX_VIOLATOR_COUNT=null,
Tcl dùng 999999999; không gọi đây là tổng mọi đường logic. Probe trước sửa
có đúng các số này; không dùng chúng thay STA sau sửa đang thiếu.

## Phân loại và D3

Hàng checks/chân khác nhau/metric khớp cả 9 góc. Mỗi góc giao đúng 208 tên
ngoại lệ addr0/wmask0 và chỉ slew; cap không miễn. Hợp lỗi: slew 559 chân/
316 net, ngoài ngoại lệ 351 chân/108 net; cap 284 chân/284 net. Target cố định
108 net slew/284 net cap, hợp 324 net. Probe nhắm 269 net dữ liệu; loại 4 clock
và 51 net có driver macro. Anchors giữ driver/tải chức năng, hướng/master/
parity qua buffer/inverter/delay; diode không làm neo. Chưa có kiểm
UNMAPPED sau sửa vì không có DB sau sửa.

Tại max_ss, ngoài ngoại lệ 188 diode + 99 cell thường + 64 macro khác = 351 chân.
Theo net: khác 287 chân/44 net, tới macro 63/63, clock 1/1. Cap: khác 122,
tới macro 107, từ macro 51, clock 4. Dấu mang diode 312 chân slew/87 net và
248 net cap là thuộc tính trùng. CSV có severity(1;1,25],(1,25;2],>2,
limit/actual/excess/ratio, ns/pF, cell/master/driver/net và nguồn ODB/report.

Top 10 theo số chân và top 10 theo ratio cho từng loại được truy đủ,
thêm top 10 ratio ngoài ngoại lệ;42 net khác nhau. Bốn snapshot GRT39,
DRT41, antenna42, DB STA51 có pin/driver/load/master/diode/guide/wire/via
và chiều dài từng nhánh. CPU rdata[26]:15 diode, nhánh5,14–1189,52 um;
_16400_:11 diode, nhánh1216,86–1230,46 um. Diode DB 2169→2169→2499→2499;
buffer 9304. Pin attachment dùng bbox, không thay kiểm pin access lớp.
Cin theo Liberty baPVT và D_NET dây baSPEF52 tách riêng trong CSV tải.
Không có RCX riêng giữa DRT41 và antenna42: chưa xác định thời điểm sinh
mọi vi phạm điện; không ghép SPEF cuối với ODB trước antenna. Hướng probe
chỉ phụ thuộc RCX cuối có diode đã đo và chuỗi đối chứng trên 42.

D3 là phép đo chỉ đọc đủ 51 pin trên ODB42 d trước filler. Có pin shapes,
macro bbox, site aligned trống chứa buf_1, khoảng trống row và obstruction
kim loại gần pin; giữ nguyên halo/floorplan, pad 0, mọi cell có sẵn là vật
cản. Buf_1 nhỏ nhất diện tích trong họ buf và không thuộc PNR dont-use;
buf_2 có Cin nhỏ hơn nên không coi buf_1 là nhỏ nhất Cin.
Khoảng cách hình học 10,5–16,32 um; 51×3 PVT×3 RC hàng Cin bảo thủ+dây met1
0,003014801248–0,00364100536832 pF <0,02756 pF. Đây là screening, chưa gồm
via/coupling và chưa chứng minh tuyến pin access hợp lệ. **Không có bằng
chứng bất khả thi hoặc hồ sơ giới hạn thư viện.** Không thêm ngoại lệ.

Bảng bổ sung sau chạy `macro-51-current-and-screen.csv` nối đủ 459 hàng:
tải dây RCX hiện tại, Cin chân/diode, tên và vị trí tải, site trống và
screen buffer gần chân. Tổng dây cộng Cin scalar là phép sàng lọc, có
thể khác tải STA do rise/fall; chỉ cột actual lấy từ checks quyết định
vi phạm. Hash SPEF và source phân tích bổ sung được lưu riêng.

## Prediction, D2 và kiểm hoàn tất

Giữ nguyên prediction lịch sử trong EXPERIMENTS/commit mốc. Chặn chuỗi
kỹ thuật FAIL; toàn bộ prediction số sau sửa (điện, target, timing,
diode/buffer,antenna/DRC/scope) **chưa kiểm**. Không chấm đúng từ số d
hoặc từ bộ đếm trung gian. `probe1/prediction-comparison.json` lưu riêng.
Collector bản đầu exit 0 chỉ thu báo cáo. Bản cuối đã kiểm chín góc
đối chứng và giao ngoại lệ theo tên, trả **exit 1**, criterion_10_met=false
vì probe không có signoff sau sửa; mã flow gốc vẫn giữ 2.

D2 khai báo 1 lần repair điện và 1 block antenna tối đa 4 vòng/margin 0 cho
probe; thực tế bắt đầu 1 repair điện, hoàn tất 0, tới 0 antenna/DRT tường minh.
Nếu có full sẽ giữ 2 block antenna, tối đa 8 vòng và 9 lần reenter DRT ngoài
DRT gốc; không có full đã chạy. Source flow và constructed-flow chứng
minh không bỏ các bước T040/RCX/STA/DRC/LVS. Không sửa file đang chạy.

Kernel trước/sau exit 0, đều 543 dòng. `dmesg --ctime` đổi nhãn khoảng 13–14 giây khi
WSL chỉnh giờ: so byte ban đầu không khớp nên collector đầu ghi chưa
kiểm. Đã đối chiếu toàn bộ 543 nội dung và thứ tự sau bỏ nhãn giờ, trùng
hoàn toàn, không dòng mới/không OOM mới. Giữ hai log thô nhỏ và ghi rõ
phương pháp ở diagnostics/collection; không che sự khác nhãn thời gian.

Flow exit 2 là lỗi công cụ cụ thể GRT0232, không thuộc trường hợp có thể
chấp nhận2 chỉ do deferred slew/cap. Có console kết thúc, error marker,
exit/finished thật. State_out có ở2bước đối chứng, thiếu đúng bước lỗi;
không có signoff sau sửa. KLayout/LVS/antenna/routing0 chỉ thuộc d;
Magic ngoài macro trên chính GDS d chưa kiểm. Không chạy Magic vì chưa
có ứng viên full đạt(e). Các mục(a)–(e) của probe đều chưa kiểm signoff.

## Lỗi gặp, cách xử lý và giới hạn

- Docker Desktop chưa chạy sau khởi động WSL; mở dịch vụ đã cài, kiểm lại
  đúng image/binary digest trước probe. Không tải/nâng công cụ/PDK.
- Query Tcl đọc tên net ban đầu dùng môi trường resizer thiếu biến PNR;
  lỗi trước mutation. Đổi thành đọc DB trực tiếp;34998 net đều resolve,
  gồm 2 nguồn cấp. Query này không repair/place/route, không tính probe.
- Join CSV ban đầu thiếu wildcard PVT, manifest có prefix gds; sửa parser
  rồi chạy lại trước commit. Chỉ lưu path hold đầu/hash full report,
  không commit 9 MB min.rpt. Parser hold đã lấy đúng cột time của CLK.
- Probe phát 1.000 warning GRT0026 rồi chạm giới hạn in. Dòng annotation
  trước estimate ghi 35.543 unannotated drivers; không coi read_spef hoặc
  guide_count tự chứng minh annotation hợp lệ ở mọi corner của resizer.
  Đối chứng STA riêng9 góc vẫn khớp d; annotation của bước sửa chưa chứng
  minh. GRT0232 là lỗi chuỗi/API thực, chưa phân biệt congestion thật
  với vấn đề khởi tạo/import guide. Tra upstream đúng commit ở
  `SoC/reports/m6-l2/soc-T043/upstream-analysis.md`; không suy quá log.
- Không có finalDB nên không thể kết luận scope, nguồn cấp, parity,
  clock,placement,routing,antenna,RCX hoặc timing sau sửa. Không gán0.

Audit chỉ đọc bổ sung `probe1/input-odb-audit.txt` kiểm toàn bộ 34.996
net tín hiệu: kết nối, master và vị trí trên d42, d51 và before-repair
trùng nhau. Đúng 34.729 net được bảo vệ, gồm 578 net clock, còn đúng
269 target không bảo vệ; 16 macro không đổi. Đây là kiểm **trước** sửa.
`d-input-query-audit.json` xác minh 9 query input/resetn/macro đã có của d,
marker/exit và hash môi trường/source khớp: hold nhỏ nhất input/resetn
+4,443036079 ns, vào macro +0,449871719 ns. Không thay worst hold toàn chip.

Nguồn RTL/firmware/SPEC/SDC/floorplan/config mặc định và flow NNA không
đổi. Macro TT được dùng lại ở ss/ff, chưa đặc trưng ss/ff; KLayout loại
5 rule SRAM nwell.6/nsd.1/nsd.2/psd.1/psd.2; Magic không kết luận trong
macro. Chưa kiểm silicon/formal equivalence vật lý; không chạy lại
RTL/UVM/MNIST vì không đổi nguồn chức năng. Không sửa sổ tay của Claude.

## Hồ sơ và tái kiểm

`SoC/reports/m6-l2/soc-T043/` có baseline bất biến đã commit, probe1
riêng, config/resolved/manifest/hash/exit/kernel/checks, trích log và
budget/selected. Giữ d đã có timing dương; selected-config trùng byte d.
Không commit runs/ODB/DEF/SPEF/GDS hoặc log thô>1MB. CSV/JSON phân tích
lớn là bảng có cấu trúc, không phải log thô. Lệnh đã chạy:

```bash
python3 SoC/openlane/soc/analyze_t043.py
# measure_t043.py chạy read-only trong image ghim; liberty/summarize chạy host
python3 SoC/openlane/soc/supervise_t043.py probe1
python3 SoC/openlane/soc/collect_t043.py probe1
```

Tag probe1 đã tiêu, không chạy lại. Runner riêng có thể tái lập trên
snapshot d bằng tag mới khi Quân giao đề tiếp: chỉ định configT043 probe1,
with-initial-state42, fromSoC.T043BaselineRCX/toOpenROAD.STAPostPNR.
Không thực hiện như probe2 hoặc lượt full trong T043. Codex A CLI chính chủ đã rà độc lập, CLI exit 0; kết quả nguyên văn
ở AI/T043-RASOAT.md. Bảy ý được phản hồi bên dưới; Claude duyệt cuối.

Bài học để Claude ghi sổ: có help và guide trong DB chưa đủ để chứng
minh cập nhật routing tăng dần hoạt động; cần đối chứng trước sửa và
probe trọn chuỗi. Mã 2 do lỗi công cụ khác mã 2 chỉ do deferred errors; bộ đếm đang chạy
không là thiết kế cuối. Dữ liệu hình học và Cin thấp hơn limit không
chứng minh tuyến khả thi, càng không là bằng chứng bất khả thi.

Lệnh runner để tái lập chuỗi với tag mới **thuộc đề tiếp theo**, không
thực hiện thêm trong ngân sách T043 đã dừng:

```bash
NNA_PDK_ROOT="$HOME/m6-pdk" NNA_CTS_OVERLAY=0 \
NNA_T043_CONFIG=openlane/soc/config-T043-probe1.json \
bash SoC/openlane/soc/run_t043.sh --run-tag TAG_MOI_THUOC_DE_TIEP \
  --with-initial-state /work/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/state_out.json \
  --from SoC.T043BaselineRCX --to OpenROAD.STAPostPNR --condensed
```


## Phản hồi rà độc lập R1–R7

Codex A đã rà bằng CLI chính chủ, sandbox chỉ đọc; không chạy thêm flow
hoặc query ODB. Đã kiểm lại bằng DEF/LEF/SPEF/report gốc, không gọi tự
kiểm của người làm là rà độc lập. File RASOAT giữ nguyên văn. Các bổ sung
sau đây do người làm thực hiện sau rà, chưa được Codex A rà lại; Claude
còn duyệt cuối. Chúng không sửa prediction hoặc kết quả probe lịch sử.

- **R1 — nhận.** Chuỗi vẫn không hợp lệ, annotation sau estimate chưa
  chứng minh, nguyên nhân gốc còn mở. Sửa cách diễn đạt: chưa tới lệnh
  placement/DRT **tường minh sau repair**; router/resizer có thể đã sửa
  placement/routing nội bộ. Trần 5/9 là lời gọi DRT tường minh. Giữ
  nguyên nguồn chạy để bảo toàn bằng chứng, không chạy lại hoặc dùng probe2.
- **R2 — nhận và bổ sung phần có sẵn.** `post-review/grt40-checks.rpt`
  và `grt40-scope.json` chứng minh report mới của stage40 chỉ là nom_tt
  trên ODB39, ký sinh GRT ước lượng: 208 slew thô, 0 ngoài ngoại lệ,
  0 cap. Các metric ss/ff còn trong state là **kế thừa**, không đo mới.
  `top-net-grt40-electrical.csv` có 84 hàng (42 net × 2 check) với tên
  pin, limit/actual/ratio của hàng vi phạm; không có hàng không có nghĩa
  actual bằng 0. So với nom_tt RCX cuối d: 210 thô/2 ngoài ngoại lệ,
  228 cap. Thiếu RCX/STA DRT41 nên phần truy nguyên điện qua các stage
  vẫn chưa hoàn thành; không quy chênh lệch cho diode chỉ từ hai mô hình RC.
- **R3 — nhận giới hạn.** Bbox cell chưa là pin A của buffer; cả 51 pin
  macro ở met4, tuyến chuyển met4–met1/via chưa đo. Hệ số met1 ở ba
  TLEF giống nhau; ba cột RC của screen không là ba RCX tuyến ứng viên.
  Hành lang, spacing và pin access còn chưa xác định. Không kết luận
  khả thi hoặc bất khả thi, không thêm ngoại lệ hoặc sửa SPEC.
- **R4 — nhận thiếu sót trước chạy.** `hold-risk.json` ban đầu chỉ có
  worst path toàn thiết kế và không cắt target. Đã đọc lại min.rpt d để
  chọn đường qua target ở từng góc: `post-review/target-hold-risk.json`
  và chín trích report. Đây là bổ sung **sau probe**, chỉ là đường xấu
  nhất trong các path đã được report có target và clock mở rộng, không
  là mọi đường logic. Max_ff có _41380_→_41380_ qua CPU rdata[28],
  launch/capture đều 2,387527 ns, arrival 2,743631 ns, data delay
  0,356104 ns và hold +0,131250 ns, khớp ví dụ bên rà. Không đổi mốc
  prediction hay suy rằng timing sau sửa dương.
- **R5 — nhận.** Collector/audit hiện đủ ghi nhận probe gãy, chưa là bộ
  kiểm trọn vẹn cho ứng viên thành công. Chưa có nhánh full signoff,
  truy neo/net mới/parity/nguồn cấp hoặc hình học dây sau sửa; Tcl chỉ
  ghi outside counters, chưa tự chặn khi khác 0. Không gọi phần này đã
  chứng minh tương thích hoặc sẵn sàng mở full. Bản collector cuối trả
  1 và giữ mọi tiêu chí probe chưa kiểm; không có false pass. Phần còn
  thiếu phải hoàn thiện theo đề tiếp theo trước khi dùng một chuỗi thành công.
- **R6 — sửa số.** XML KLayout d có **248 category duy nhất, 0 item**.
  JSON có 249 khóa vì thêm `total: 0`; số “249 rule” ghi lúc đầu là đếm
  lẫn khóa tổng. Không sửa artifact gốc hoặc lịch sử đã commit; đã ghi
  đính chính trong EXPERIMENTS. KLayout vẫn 0 lỗi, Magic vẫn chưa kiểm.
- **R7 — sửa số.** Trong 543 dòng kernel, 342 dòng có nhãn ctime lệch
  +13 giây và 201 dòng +14 giây. Cả 543 nội dung/thứ tự vẫn trùng,
  không bản tin mới/OOM mới. Đã cập nhật diagnostics và mô tả; không
  thay hai log gốc.

Kết luận sau phản hồi không đổi: **KẾT QUẢ: KHÔNG ĐẠT**, giữ d, 0/4 full
và 1/2 probe. Không có yêu cầu hợp lệ để chạy thêm trong T043. Bài học
bổ sung cho Claude: metric ở state có thể được kế thừa qua corner chưa
đo; đếm rule phải bỏ khóa total; “chưa tới lệnh tường minh” không loại
trừ hoạt động bên trong API. Sổ tay giữ nguyên để Claude cập nhật sau duyệt.


Kết luận hiện tại sau D4: KHÔNG ĐẠT, giữ T042-d; 2/2 probe, 0/4 full. Không chạy thêm.
