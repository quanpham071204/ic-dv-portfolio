# T049 — Ý kiến codexA, vòng 1

Ngày 2026-11-20. Nghiên cứu chỉ đọc; các sàng lọc/flow bên dưới là ĐỀ XUẤT, chưa thực hiện. Không sửa RTL, SDC, SPEC hay bản d; không commit/push.
Đường dẫn tính từ gốc repo: `R=SoC/reports/m6-l2`, `D=SoC/openlane/soc/runs/soc-25mhz-T042-d`, `B=R/soc-T043/baseline`, `P=R/soc-T044-H1/runtime/runs/soc-T044-H1-2`, `K=R/soc-T048`.
S/C = số chân slew ngoài ngoại lệ / cap tại **max_ss**; V = tập (corner,check,pin) qua chín góc. Không cộng S+C thành số chân phân biệt; không dùng proxy N600 làm số lỗi điện.

## 1. Hiểu lại bài toán từ số đo

Tôi tự parse các bảng VIOLATED của chín checks mỗi lượt, giao đúng 208 tên ngoại lệ chỉ cho slew; đối chiếu toàn bộ CSV d. Tự giải mã ROUTED/NEW và tọa độ `*` trong DEF51, so terminal/master của 532 net với connectivity, so chiều dài của đủ 334 net đã có geometry. Không chạy/import analyzer của người làm. Nguồn: `R/soc-T042/attempt-d/sta/*/checks.rpt:221`, `R/soc-T042/attempt-d/violations.csv:1`, `D/51-odb-cellfrequencytables/soc_top.def:1`.

| Nhóm phân rời theo net | Slew chân/net | Cap chân/net | Dây các net cap, min–max µm |
|---|---:|---:|---:|
| Dữ liệu/logic khác | 287/44 | 122/122 | 936,28–1378,62 |
| Tới macro | 63/63 | 107/107 | 877,50–1310,32 |
| Từ macro | 0/0 | 51/51 | 107,62–186,52 |
| Clock | 1/1 | 4/4 | 892,14–1352,40 |

Slew gồm 188 diode +99 chân cell chuẩn +64 chân macro; cap gồm 233 output cell chuẩn giới hạn 0,2 pF +51 dout0 giới hạn 0,02756 pF. Hợp 620 tên chân/324 net; giao slew–cap 15 chân/68 net. 269 net dữ liệu =250 dài >600 µm, gánh 296 slew/229 cap, cộng 19 ngắn gánh **54 slew**. Vì vậy chỉ chữa dây dài sẽ sót lỗi. [CSV/DEF trên; `B/target-anchors.json:1`; Liberty macro [M-LIB].]

250 net dài có min/median/max/tổng dây 814,76/1118,87/1378,62/278423,405 µm; 170 driver buf_8, 47 buf_6, 33 loại khác. Trên toàn bộ 108 net slew, 71 do buf_6/buf_8 lái; trên 233 net cap cell chuẩn, 200 thuộc hai loại này. Đọc trực tiếp SPEF max: **180/233 net riêng Cwire đã >0,2 pF**; tăng drive không xóa tải dây hay nâng trần SDC. [`B/42-soc-repairantennaspostdrt-geometry.json:1`; connectivity d; `D/52-openroad-rcx/max/soc_top.max.spef:1`; `D/42-soc-repairantennaspostdrt/soc_top.sdc:27`.]

Đối chiếu độc lập T040→a→b→c→d: S/C=1143/560→596/377→393/298→329/269→351/284. C tăng buffer tới 15182 và chỉ còn setup +0,234536 ns; d dùng 9304 buffer/2499 diode, setup +4,992064 ns, hold +0,030384 ns. Không hạ ngưỡng dây toàn chip tiếp một cách mù. [`R/soc-T042/attempt-{a,b,c,d}/sta/*/checks.rpt:1`; `AI/T042-BAOCAO.md:14`.]

**Cận đúng, nhưng phải giữ giả thiết:** tải nối hai chân cố định cần một đường nối giữa chúng; trên d, mô hình tránh toàn thân macro cho 122 cặp din0 có cận 834,06–1149,58 µm, độc lập vị trí cell nguồn. Tôi tính lại đủ 122 bằng DEF23 và LEF upstream **trùng SHA** e35072ac…ce7a2e. Ví dụ bank2/bank6 din0[11]: hai điểm thoát (1859,63;536,22)/(1859,63;1093,82); cận =557,60+2×179,71=917,02 µm. [`K/cluster-map.json:1`, khóa d_two_bank_lower_bounds; [M-LEF].]

**Hai đính chính cần giữ:** (i) neo nguồn của 122 liên kết là **43 dfxtp và 79 a22o**, tổng 52 chân nguồn phân biệt, không phải 122 flop; (ii) trên **s2**, cùng 122 cặp chân chỉ cách nhau **304,26 µm**, nằm đối mặt qua rãnh trống. Vì vậy cận d không chứng minh mọi bố cục với 16 macro đều bất khả thi; T048 còn giữ các nguồn chung 4/8 cụm, và “trần” chỉ tối ưu các cell được phép dời. [`B/target-anchors.json:1`; `K/cluster-map.json:1`; DEF23 d và `SoC/openlane/soc/runs/soc-T047-s2/23-openroad-globalplacement/soc_top.def:1`; tự tính với [M-LEF].]

Cận đường liên tục cũng **không cấm buffer**: chuỗi repeater vẫn dài ≥cận nhưng tải/R mỗi driver có thể giảm. Thêm nữa, LEF cùng hash khai OBS met1–met4, không có OBS met5: mô hình 2D cấm xuyên mọi lớp không phải bằng chứng đã loại đường met5. Khả năng pin access/via/PDN thực tế vẫn **chưa kiểm**. [[M-LEF]; cơ chế chia dây trong [RSZ].]

OpenLane2.3.10 sau GRT gọi estimate_parasitics -global_routing trước repair_design; T043 P2/H1/T045 dùng placement estimate. Hai mô hình này không thay RCX dây cuối; max_wire_length=0 ở các probe được binary đổi thành6335 µm, không ép cắt dây1,2 mm. [[OL]; [RSZ]; `AI/T043-BAOCAO.md:34,181`.]

Các lượt chưa thử đúng: T043 P1 gãy GRT-0232, P2 gãy DRT-0218/guide và sai phạm vi; T045 gãy ODB-0370 do driver và tải nối tiếp cùng dont_touch; T046 Q1 lỗi report_units/decoder, Q2 lỗi dbBlock.getDb, đều trước chèn. Không coi các lỗi này là thất bại vật lý. [`AI/T043-BAOCAO.md:12,150`; `AI/T045-BAOCAO.md:387`; `AI/T046-THU1NET-BAOCAO.md:33`; mã ghim [ODB], [REPEATER].]

T044 P2 thực sự có số sau route: S/C=296/285; |V|2664→2563, giữ2206/hết458/**mới357 bộ trên99 chân**. Tôi tự so chín report P2 với d; cha07 T045 cho cùng tập/từng giá trị report, không phải hiệu quả ECO T045. Tổng giảm không đủ; giữ wire cũng không bảo đảm giữ RC môi trường. [`P/{02-soc-t044h1baselinesta,15-openroad-stapostpnr}/*/h1-p2-checks.rpt:1`; `AI/T044-H1-BAOCAO.md:1813`; [RCX].]

## 2. Tối đa ba phương pháp, xếp theo xác suất

P dưới đây là **ước lượng chủ quan, chưa kiểm**, về đóng đủ 10(e) trong tối đa hai full, có cả sửa phần dư; không phải tần suất thống kê. Các khoảng S/C là **kịch bản tính từ d**, không phải kết quả hay khoảng tin cậy; mọi tỷ lệ chữa sạch giả định đều ghi rõ, lỗi mới có thể làm kết quả ngoài khoảng.

**PA1 — ECO có hướng, phân hoạch tải theo RC và vị trí thực; P≈25%, ưu tiên.**

- Dùng bản sao **d42 trước filler**, không cha07 đã mang 357 lỗi mới. Lập manifest cho hợp324 net: 250 dài,19 ngắn,51 output macro,4 clock. Chèn buffer không đảo ở site hợp lệ trong hành lang/góc macro; chia cả tải chức năng **và diode theo nhánh**. Sửa tiếp upstream của 19 net ngắn theo slew đầu vào; giữ các delay cell phục vụ hold trừ khi có STA chứng minh thay được. Macro cần stub ngắn; clock sửa riêng bốn nhánh, giữ giải pháp root d. [`B/target-nets.json:1`; cơ chế buffer [RSZ]; hàm buffer [HD8].]
- File mới dự kiến: `SoC/openlane/soc/{eco_t049.py,flow_t049.py,run_t049.sh,config-T049-eco.json}` và collector/manifest riêng trong `R/soc-T049/`. **Không đổi RTL.** Dùng OpenDB công khai trên whitelist chân/net; mở tạm đúng cờ cần reconnect rồi khôi phục, không gọi resizer toàn chip trong lúc mở khóa. Kiểm đồ thị trước/sau, master/hàm/parity/nguồn/đủ tải cũ và cell cũ bất biến. C++ có API nhưng binding/đồng bộ STA-router của binary **chưa kiểm**. [[ODB]; [REPEATER].]
- Chọn tải đoạn mục tiêu **≤0,12 pF**, còn phải thấp hơn limit từng driver; không chọn cứng một buffer/net. Ước lượng bỏ qua Cin/vị trí: Σ(ceil(Cactual/0,12)−1)=**290** repeater trên233 net cap chuẩn (176 net hai đoạn,57 ba đoạn); thêm51 stub macro và phần chỉ slew. Đây là quy mô sàng lọc, không phải số buffer đủ để đạt.
- Ví dụ `_16400_`: driver a221o_4,1 tải chức năng+11 diode, dây1239,02 µm (met1 638,34+met2 600,68), Cwire0,193091 pF, Ctotal STA≈0,206293 pF. Giả định chia đều Cwire: nửa đầu +Cin buf_8 rise0,007156 ≈0,10370 pF, nửa tải cũ≈0,10975 pF; **chưa gồm via/coupling/reroute**. NLDM SS buf_8 nội suy ở C=0,12 pF, input0,75–1,25 ns cho output rise0,314–0,318 ns, nhưng slew tại tải sau dây vẫn chưa kiểm. [`B/top-net-loads.csv:1`; `R/soc-T046/soc-T046-N2/parent-rcx-0-metrics.tsv:1`; DEF/SPEF trên; [HD8].]
- Dự báo kịch bản đầu: nếu chữa60–80% của350 slew dữ liệu và229 cap dữ liệu,90–100% của51 cap macro,75–100% bốn cap clock, sạch một slew clock, **không sinh lỗi mới**: S≈70–140; C≈46–98. Các tỷ lệ là giả định, chưa hiệu chuẩn; không lấy phép chia C làm chứng minh những tỷ lệ ấy. Vòng sửa phần dư phải đo, không hứa lượt2 sẽ0/0.
- Rủi ro (a)–(d): DRC/via và antenna quanh macro **cao**; setup thêm tầng buffer **vừa**, hold từ biên30 ps/clock skew **cao**, LVS phải kiểm sau reconnect. Ước lượng 1,5–3 giờ/full, tối đa2 full=3–6 giờ; engineering/binding chưa tính. Diện tích ít nhất thay đổi theo vài trăm buffer, phải đo tổng sau legalization/antenna; không có thêm chu kỳ kiến trúc.

**PA2 — Đổi đường đi theo lớp, khảo sát cầu met5 qua macro; P≈10% khi kết hợp sửa phần dư PA1. Đây là hướng ngoài danh sách gợi ý.**

- Giữ RTL/macro/SDC; thử guide met5 cho một net vòng, lên/xuống lớp ngoài OBS và tránh lưới nguồn; sau đó mới xét nhóm250. Đường pin-pair ví dụ có Manhattan557,60 thay cận tránh thân917,02; `_16400_` HPWL483,37 so dây1239,02. **Không suy met5 chắc giảm C**, không dùng NDR tăng bề rộng làm thuốc cap. [`R/soc-T046/soc-T046-N2/measurement.json:1`; [M-LEF], [RCX].]
- File mới: `SoC/openlane/soc/{route_t049.tcl,flow_t049_route.py,config-T049-route.json}` và guide riêng. [GRT] công bố read_guides/set_nets_to_route ở commit ghim; [DRT] có giới hạn lớp/pin access. **Không tìm thấy per-net layer-range công khai trong Tcl GRT đã đọc**, không bịa lệnh set_nets_routing_layer; nhập guide/met5 có được DRT giữ hay không là cổng thử, chưa kiểm. Netlist logic phải trùng byte trước/sau routing, thêm kiểm kết nối dây/LVS; 0 chu kỳ, không chủ ý thêm cell.
- Dự báo riêng phần đổi lớp: mô hình C′=Cactual−(1−r)Cwire, giữ tải chân, với **r giả định0,6–0,8** trên229 cap dữ liệu, tự tính còn0–32 lỗi dữ liệu, cộng55 macro/clock chưa đụng ⇒ C≈55–87. Với giả định chữa30–60% của296 slew trên dây dài, giữ55 chân còn lại ⇒ S≈173–263. Đây chưa đủ đường tới0 nếu thiếu PA1; không thay RCX bằng hệ số r.
- Rủi ro: DRC/pin access/antenna/PDN **cao nhất**; setup có thể tốt/xấu theo R/C/via, hold có thể mất biên do đường nhanh hơn; các dấu chưa kiểm. Sàng lọc20–60 phút, full dự kiến1,5–3 giờ/lượt; chỉ dùng cùng quỹ2 full, không cộng hai lượt mới cho PA2. Cap phụ thuộc môi trường theo [RCX], nên cả net kề phải đo.

**PA3 — Gating din0 theo bank, giữ nguyên độ trễ, rồi mới buffer upstream; P≈5% trong quỹ hiện tại.**

- Chỉ sửa `SoC/rtl/soc/soc_sram_bank.sv:47–60`: mỗi bank nhận `wdata & {32{en && bank==i && is_write}}`; giữ csb/web/wmask/addr, bank_q/read_q/hold_q. Khi macro ghi, dữ liệu không đổi; ngoài lúc ghi, din0 không quyết định nội dung RAM. Căn cứ là điều kiện write của model upstream [M-V], không phải giả định đổi dữ liệu lúc đọc luôn vô hại với mọi macro.
- Có đổi RTL; 16×32=512 cổng AND là ước lượng cấu trúc trước tối ưu, khoảng **3203,072 µm²** nếu đều and2_1; chưa gồm buffer select/data và legalization. 0 flop/0 chu kỳ mới theo đề xuất, điện năng chưa kiểm. Place cổng theo bank; nếu synthesis gộp hoặc placement kéo lại thì loại. [HD-AND]; wrapper nguồn trên. Bus tới đầu vào các cổng vẫn cần PA1, nên gating không tự xóa dây quảng bá.
- Chứng minh trước/sau: miter hai wrapper với cùng trạng thái RAM khởi đầu, so cycle-accurate dữ liệu đọc hợp lệ và hold qua mọi bank/byte-mask/back-to-back/idle; thêm `sram-test`, bản SRAM và L2 đúng8 bank. Chạy toàn bộ test cứng của đề; firmware/địa chỉ/latency giữ nguyên. Không sửa nna*/picorv32; formal/UVM/mutation NNA hiện có chưa chứng minh wrapper mới, nên cần miter riêng, không nhận kế thừa là tương đương đã chứng minh. [`SoC/sim/sram/sram_bank_equiv.sv:1`; `SoC/Makefile:20,110,174`.]
- Phạm vi số: 122 net hai bank hiện mang61 slew/104 cap tại max_ss (tự giao tên với CSV). Kịch bản chỉ chữa50–90% các chân ấy, không lỗi mới: **S≈296–321, C≈190–232**; dù chữa hết nhóm vẫn290/180. Phải xử lý nhóm khác bằng PA1, chưa có dự báo tổ hợp đã hiệu chuẩn. Rủi ro setup do thêm AND, hold do đổi đường, antenna/DRC và fanout bank-select đều cao; 1–3 giờ sàng lọc mô phỏng/synthesis/GPL, full1,5–3 giờ/lượt trong cùng quỹ2, chưa đáng tiêu full riêng.

## 3. Sàng lọc rẻ cho từng phương pháp — đề xuất đăng ký trước lượt mới

**Cổng chung L61–L66:** L61 replay d→d=2664 bộ/0 mới và d→P2=357 mới/99 chân; clock thiếu độ phủ trả UNKNOWN, không PASS và không sập. L63 kiểm đồ thị khóa gồm cả46 giao driver–load của T045 trước mutation; L64 chạy khô **chỉ đọc** trong image ghim: dir/capability, tìm master qua đúng Tech/DB, giải mã dây, Tcl catch/kiểm lỗi. Không coi đọc header là binding đã chạy. [`SoC/SO-TAY-HOC.md:3394–3438`; [ODB].]

L66 hiệu chuẩn phép đo trên d, thử cell/macro/IO, dùng cạnh bbox chân thật; không sửa quy tắc sau khi xem ứng viên. N600 chức năng xuyên buffer vẫn có thể cao dù từng đoạn điện đã sạch: với PA1 phải đo **tải/slew mỗi đoạn và toàn chip**, không ép ngưỡng N600≤50 của phép thử bố cục cũ lên chuỗi buffer. [`AI/T047-DE.md:321`; [RSZ].]

L62 supervisor/guardian độc lập phiên AI, giữ flock đến xác nhận container dừng, kiểm C5 bằng byte, có exit/finished/OOM; L65 chờ PID tường minh, không wait trần cạnh tee. Mỗi tag một lần, input d read-only, prediction/hash/cổng cố định trước started; số thiếu=null/chưa kiểm. Phiên này không chạy các tiền kiểm ấy. [`SoC/SO-TAY-HOC.md:3405,3439–3469`.]

**PA1:** sau dry-run, hai tag riêng đều đọc lại d42: Q-stub bank7/dout0[7] rồi Q-U `_16400_`, không lấy failure làm cha. Đăng ký stub cap0,003–0,010 pF, dây≤30 µm, limit vẫn0,02756; Q-U chia tải gồm11 diode, mỗi đoạn C≤0,12 pF và slew≤0,65 ns sau RCX/STA9góc. Số 0,003–0,010 là screen rộng từ D3, chưa phải tuyến hợp lệ. [`B/macro-51-screening.csv:1`; `AI/T046-THU1NET-BAOCAO.md:75`.]

PA1 đo cả cell lái/nhận, đường hold target và clock, mọi chân mới; cổng0 lỗi mới qua9góc, antenna/DRC/disconnected0, setup≥4,0 ns, hold≥0,020 ns. Gãy binding/guide/annotation, macro stub không legal hoặc một phía vẫn vượt limit ⇒ dừng, không vá rồi dùng lại tag. Sau hai mẫu qua, lập phân hoạch **đủ324 net và net kề**; mô hình đã hiệu chuẩn phải dự báo ít nhất giảm150 slew và150 cap toàn chip, không lỗi mới, rồi mới đáng full1. Hai mẫu không đại diện mọi cây nhiều nhánh; thiếu phủ phải ghi chưa kiểm và chưa mở full.

**PA2:** chạy trên cùng `_16400_`, cùng RCX/SDC/driver; đăng ký dây≤700 µm, Cwire≤0,1352 pF (=0,7×0,193091), slew≤0,65 ns; kiểm guide/đường thật met5, pin access, PDN, antenna, DRC và hold. Không giữ được guide hoặc C không giảm≥30% ⇒ bỏ hướng, không quảng bá thành công từ HPWL. Đáng full chỉ khi đo từng loại nhánh và mô hình toàn chip sau kết hợp PA1 qua cùng cổng giảm150/150,0 mới; N600 theo mô hình tránh thân cũ không dùng chấm đường vượt thân bằng met5.

**PA3:** trước place, miter/default tests+SRAM tests phải qua; sau synthesis cần thấy din0 của hai bank có driver cục bộ khác nhau, tách các cặp chân của122 liên kết; đo cả upstream/select/clock. Đăng ký ≥50% giảm L cục bộ nhóm122 nhưng HPWL chip không tăng, tải đường vào không xấu đi; báo riêng cell/buffer tăng. G1 cũ theo tên/parity không áp nguyên xi sau RTL: định nghĩa ánh xạ theo bank-pin/điều kiện write trước synthesis, hiệu chuẩn lại; đo hình học đúng stage như T047/T048. Chưa qua cổng giảm150/150 bằng mô hình hiệu chuẩn thì không đáng full; sai cycle/mask, synthesis tái gộp hoặc chuyển lỗi sang upstream ⇒ dừng.

**Quỹ:** các bài nhỏ là sàng lọc đã giới hạn, không lách thành ECO toàn chip “miễn phí”. Dành full1 cho PA1 khi đủ cổng; chỉ full2 sửa phần dư của ứng viên đã đo, ưu tiên khi ≤25 slew/≤25 cap,0 lỗi mới và timing còn biên; nếu chưa gần0 thì dừng để giữ ngân sách. Một Magic duy nhất dành cho GDS ứng viên tốt nhất sau điện0/0 và KLayout/LVS/antenna/timing qua; bản d không bị ghi đè. Full cuối phải0/0 **mọi chín góc**, không chỉ max_ss. [`SoC/SPEC.md:447`.]

Test chức năng bắt buộc trước/sau mọi thay đổi được chọn: `make check lint`, `make rtl-test`, `make soc-test`, `make soc-mnist SOC_IMAGES=100 SOC_CIMAGES=2`, `make soc-synth`, `make spec-check`; PA3 bổ sung các target SRAM/L2 và miter nói trên. PA1/PA2 vẫn cần chứng minh netlist/kết nối và kiểm timing, không dùng RTL tests thay LVS. Các lệnh này **chưa chạy** trong phiên nghiên cứu.

## 4. Phương pháp nên bỏ hẳn trong đợt ngân sách này

Bỏ việc chạy lại **đúng** s1/s2 hoặc hook K1/K2 cũ để chữa10e: tự cộng lại250 hàng cho d23=250/230/p95 3015,741; s2=217/110/2777,465; K1=207/93/2779,7225; K2 đã lưu=207/84/2779,7225. HPWL K1/K2 so d29 tăng31,22%/35,89%; net dài toàn chip tăng423/479. s1 còn95 cell trong hộp cấm và HPWL+2,93%. Không đủ cổng để trả full. [`R/soc-T047/{recalibration-b06-d23.json,s2/recal-stage23.json}:1`; `K/ideal-K{1,2}.json:1`; `AI/T047-SANGLOC2-BAOCAO.md:50`; `AI/T048-SANGLOC-BAOCAO.md:80`.]

Giữ đính chính: K2 đã đo226 cell, đúng luật phải230; chưa kiểm trần230. Các số207 không phải chứng minh tối ưu của mọi cách cụm/bố cục. Bỏ công thức cũ, không tuyên bố mọi floorplan hay RTL đều bất khả thi. [`AI/T048-SANGLOC-RASOAT.md:15–47`.]

Bỏ tăng strength đơn thuần/đổi trần trong RAM/miễn rộng Liberty; 180 net đã quá cap chỉ riêng dây. Bỏ pipeline đơn độc không có kế hoạch đặt/tách tải: thêm thanh ghi không tự giảm C đoạn nối chân macro, còn phải sửa giao thức và chứng minh latency; đổi macro/bank cần view được đặc trưng, chưa kiểm trong quỹ này. Không có căn cứ nhận ngoại lệ mới cho51 dout0 hoặc64 input macro từ việc STA hiện tại dương. [[RSZ]; [M-LIB]; `SoC/SPEC.md:458`.]

## 5. Khuyến nghị một dòng

**Đuổi tiếp duy nhất sàng lọc PA1 trên d42 trước; chỉ trả full nếu qua cổng phủ toàn chip, nếu không chốt T042-d với (e) chưa đạt351/284 — chưa có ngoại lệ mới đủ căn cứ.**

[RSZ]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/README.md#repair-design
[OL]: https://github.com/chipfoundry/openlane2/blob/2.3.10/openlane/scripts/openroad/repair_design_postgrt.tcl#L27-L44
[REPEATER]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/RepairDesign.cc#L1752-L1856
[ODB]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/src/db/dbITerm.cpp#L386-L538
[GRT]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.tcl#L330-L357
[DRT]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/drt/README.md
[RCX]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rcx/README.md#openrcx
[M-LEF]: https://github.com/efabless/sky130_sram_macros/blob/ebfbf5775c8cd433ad38a4d825e46c2275231511/sky130_sram_2kbyte_1rw1r_32x512_8/sky130_sram_2kbyte_1rw1r_32x512_8.lef
[M-LIB]: https://github.com/efabless/sky130_sram_macros/blob/ebfbf5775c8cd433ad38a4d825e46c2275231511/sky130_sram_2kbyte_1rw1r_32x512_8/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
[M-V]: https://github.com/efabless/sky130_sram_macros/blob/ebfbf5775c8cd433ad38a4d825e46c2275231511/sky130_sram_2kbyte_1rw1r_32x512_8/sky130_sram_2kbyte_1rw1r_32x512_8.v#L50-L103
[HD8]: https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/ac7fb61f06e6470b94e8afdf7c25268f62fbd7b1/cells/buf/sky130_fd_sc_hd__buf_8__ss_100C_1v60.lib.json
[HD-AND]: https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/ac7fb61f06e6470b94e8afdf7c25268f62fbd7b1/cells/and2/sky130_fd_sc_hd__and2_1__ss_100C_1v60.lib.json

## 6. Đã kiểm / Chưa kiểm

**Đã kiểm:** đọc báo cáo thực hiện/rà soát T040–T048, cả các mục kết quả nối cuối; Python chuẩn chỉ đọc tự đếm report/CSV, master/terminal/độ dài DEF, D_NET SPEF, tập lỗi xuyên các lượt; tính lại122 cận và cặp chân s2, nội suy NLDM buf_8 và diện tích AND. Macro LEF/Lib upstream có SHA trùng dữ liệu d: e35072ac…ce7a2e /86563847…5ed03ba. Đọc mã ghim OpenROAD/OpenLane và nguồn sky130 dưới đây qua mạng; không đọc PDK/worktree ngoài repo.

Hash input đã tự băm: violations d `4f1771ef6a7d55c0ef24a575ee8399d00ea0f9655c3702052ecc859046f4675e`; DEF51 `1410a4f19d63489816d0141c122b8e1cf7985da5a3ba7e66f242119c8e309bc2`; max SPEF52 `475caa1e21545c56887b5d6b21ad0136fe6783831da027915531d174e5571b55`.

Lỗi đọc đã xử lý: regex DEF ban đầu thiếu khoảng trắng đầu dòng; geometry334 net không có mọi chân neo, nên tính cận bằng LEF upstream trùng hash và DEF thật. Vài URL ReadTheDocs/latest hoặc tên file Tcl trả404; đã đọc đúng nguồn commit/tag dưới đây, không nhận URL lỗi là đã kiểm. Chỉ ghi file báo cáo này rồi dừng.

**Chưa kiểm:** mọi PA/probability/giờ máy/tỷ lệ chữa lỗi; runtime binding/route/RCX/STA/signoff/test mới, pin access/via/met5/PDN ứng viên, macro SS/FF và an toàn waiver. Magic d có rà0 ngoài macro ở `AI/T042-RASOAT-MAGIC.md:77`, phiên này không quét lại3,28 GB báo cáo; các trạng thái Magic chưa kiểm ở header cũ đã lỗi thời. Ngân sách dùng trong phiên:0 full/0 Magic/0 EDA.
