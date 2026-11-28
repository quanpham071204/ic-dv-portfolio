KẾT QUẢ RÀ D4: xác nhận KHÔNG ĐẠT; dừng T043, giữ T042-d, 2/2 probe và 0/4 full.
Probe2 bám can thiệp D4 về nguồn ký sinh, tham số, tập net và prediction trước chạy.
Kết quả probe2 không hợp lệ: DRT-0218 và 221 net bảo vệ đổi master hoặc vị trí.
Báo cáo phân biệt số trước sửa, DB trung gian và các kiểm cuối chưa thực hiện.
Rà độc lập hồ sơ đã thực hiện trong phiên này; chi tiết ở mục “Rà độc lập probe2 theo D4” cuối file.
Chỉ sửa file rà soát này; không chạy OpenLane, không commit. Claude còn duyệt cuối.

## Lịch sử rà probe1 trước D4

Các nhận xét và trạng thái dưới đây giữ nguyên theo thời điểm ghi; quyết định hiện tại nằm ở mục rà D4 cuối file.

KẾT QUẢ: KHÔNG ĐẠT; probe1 không hợp lệ về chuỗi, không có thiết kế cuối T043.  
Dừng ở 0/4 full, 1/2 probe **tuân thủ D1**; không được dùng probe2/full để chữa chuỗi probe1.  
Phạm vi: đề D1–D3, báo cáo, EXPERIMENTS, diff `582d888..730adce`, file T043 chưa commit và artifact gốc.  
Chặn công nhận đạt/chuyển full: R1; hồ sơ đo và phần triển khai còn thiếu ở R2–R5.  
R6–R7 là sai số trình bày cần đính chính, không đổi kết luận điện/timing.  
Không có phát hiện buộc phải chạy thêm; có thể kết thúc T043 với kết quả KHÔNG ĐẠT và giữ d.  
Rà chỉ đọc; không chạy/import analyzer người làm, không repair/place/route, không mở flow/probe hoặc sửa file.

**R1 — Chuỗi sửa điện thất bại thật; nguyên nhân gốc và annotation trong process sửa chưa được chứng minh. Mức: chặn kỹ thuật.**

Nguồn: [repair_electrical_t043.tcl:77](/home/quanpham071204/soc-teleport/SoC/openlane/soc/repair_electrical_t043.tcl:77), [trích log sửa:25](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe1/stages/03-soc-t043repairelectrical/soc-t043repairelectrical.excerpt.txt:25).

Log gốc xác nhận:

- `TARGETS 269 PROTECTED 34729`, có 5.152 guide thuộc target.
- Sau đọc SPEF, annotation báo **35.543 unannotated drivers**, 0 partially unannotated.
- `estimate_parasitics -global_routing` phát đúng 1.000 cảnh báo `GRT-0026 Missing route to pin`, rồi bị giới hạn in.
- Có **1 `REPAIR_BEGIN`, 0 `REPAIR_END`**; lỗi `GRT-0232` tại Tcl dòng 87.
- Thiếu `state_out.json`, `after-repair.odb` và mọi DB sau sửa. Console kết thúc bằng lỗi công cụ; flow exit **2**.

Script không kiểm annotation lại sau estimate, cũng không có chặn trước mutation khi guide/pin attachment đã phát nhiều cảnh báo. STA đối chứng thành công ở process trước **không chứng minh** context resizer sau khi nạp lại ODB/Liberty và thay ký sinh bằng GRT là hợp lệ. Đây là khả năng lỗi tích hợp cần giữ mở; chưa đủ bằng chứng quy lỗi cho congestion vật lý, thư viện hay bản thân API công khai.

Nguồn đúng commit cho thấy cập nhật routing nội bộ có thể mở rộng tập net và gọi `detailedPlacement` trước khi phát lỗi 232. Vì vậy câu “chưa chạy đến detailed placement” trong báo cáo chỉ đúng với **lệnh tường minh sau repair**; không chứng minh process chưa thực hiện placement/routing nội bộ. [GlobalRouter.cpp, commit edf00dff](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp#L4330). Estimate GRT cũng thay ký sinh hiện có, nên SPEF đã đọc không còn là bằng chứng về mô hình repair đang dùng. [EstimateWireParasitics.cc](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/EstimateWireParasitics.cc#L263).

**Xử lý:** giữ kết luận chuỗi không hợp lệ và nguyên nhân gốc chưa xác định; bổ sung giới hạn về placement/routing nội bộ. Muốn sửa khởi tạo, chặn annotation hoặc kiểm lại chuỗi phải thuộc đề tiếp theo. **Không chạy lại tag, không dùng probe2/full trong T043.** D1 đã duyệt chỉ cho probe2 nội bộ/ECO khi probe1 hợp lệ toàn chuỗi nhưng thiếu phủ target; điều kiện này chưa xảy ra.

**R2 — Phân loại cuối d đúng, nhưng so sánh điện qua các stage chưa hoàn thành bước 1 của đề. Mức: thiếu hồ sơ phân tích.**

Nguồn: [đề:118](/home/quanpham071204/soc-teleport/AI/T043-DE.md:118), [summarize_t043.py:58](/home/quanpham071204/soc-teleport/SoC/openlane/soc/summarize_t043.py:58), [baseline/README:15](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline/README.md:15).

Bốn snapshot 39/41/42/51 có connectivity và hình học; `top-net-stages.csv` chủ yếu so số diode, fanout, guide, dây/via. Đây chưa phải bảng **limit/actual/ratio từng top net ở từng mốc** để xác định vi phạm có sẵn sau GRT, phát sinh sau DRT hay tăng sau antenna.

Cụ thể:

- GRT39 không có detailed wire; các nhánh được ghi `NO_DETAILED_WIRES`.
- Không có RCX/STA riêng cho DRT41 trước antenna.
- SPEF52 và bảng tải cuối không chứng minh điện ở topology trước antenna.
- Report có sẵn tại stage40 chưa được đưa vào bảng đối chiếu điện T043. Ít nhất góc nom_tt có 208 slew và 0 cap theo report/metric GRT, khác kết quả cuối d là 210/228; khác mô hình RC nên chưa thể quy nguyên nhân chỉ từ hai số này.

Báo cáo đã thừa nhận thiếu RCX trung gian, nên không có kết luận sai rằng diode gây mọi lỗi. Tuy nhiên, không nên coi bước truy nguyên qua các stage đã hoàn tất.

**Xử lý:** bổ sung phần có thể lấy từ report sẵn có và ghi rõ RC/model của từng mốc. Phần thiếu RCX/STA đúng snapshot phải giữ “chưa kiểm”; không dựng lại nền hoặc mở lượt mới để lấp chỗ thiếu. Hướng thử chỉ dựa trên lỗi RCX cuối đã đo không bị phủ nhận bởi thiếu sót này.

**R3 — Bảng 51×9 hợp lệ về số hàng và phép tính screening; chưa chứng minh đường ngắn hợp lệ hoặc giới hạn thư viện. Mức: giới hạn D3, chặn mọi kết luận khả thi/bất khả thi.**

Nguồn: [measure_t043.py:119](/home/quanpham071204/soc-teleport/SoC/openlane/soc/measure_t043.py:119), [liberty_t043.py:88](/home/quanpham071204/soc-teleport/SoC/openlane/soc/liberty_t043.py:88), [bảng bổ sung](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/macro-51-current-and-screen.csv).

Kiểm độc lập xác nhận:

- Đủ **51 pin × 9 tổ hợp = 459 hàng**, không trùng khóa pin/góc.
- Tọa độ bbox của cả 51 pin khớp macro LEF và phép biến đổi N/FS trong DEF42.
- Cả 51 hình chữ nhật ứng viên `buf_1` đều khớp kết quả tìm site aligned trống gần nhất trong mô hình row/cell rectangle; khoảng cách **10,5–16,32 µm**.
- `buf_1` có kích thước 1,38×2,72 µm, nhỏ nhất diện tích trong họ buf và không nằm trong PNR dont-use đã lưu.
- Cin bảo thủ của `buf_1/A`: TT 0,002191; SS 0,002125; FF 0,002258 pF. `buf_2` có Cin nhỏ hơn nhưng diện tích lớn hơn.
- Hệ số met1 đúng là  
  `2×40,567e-6 + 0,14×25,7784e-6 = 8,4742976e-5 pF/µm`.
- Phép cộng cho khoảng **0,003014801248–0,00364100536832 pF** khớp bảng.
- Bảng bổ sung sau probe có đủ tải dây RCX hiện tại, Cin chân/diode và actual vi phạm; các giá trị đã đối chiếu raw SPEF/Liberty/checks.

Giới hạn còn lại có ý nghĩa vật lý:

1. Khoảng cách được đo từ bbox pin tới **bbox cell**, chưa tới pin A theo orientation của buffer.
2. Cả 51 pin SRAM nằm trên **met4**, trong khi phép tính dùng đoạn met1; chưa đo tuyến chuyển lớp/via.
3. Danh sách obstruction gần macro và khoảng trống row chưa chứng minh hành lang dây, spacing, pin access và tránh các dây đang có.
4. Hệ số met1 của ba TLEF giống nhau. Ba cột RC vì vậy không phải ba phép trích RCX độc lập cho tuyến ứng viên.
5. Cin bảo thủ cộng chiều dài hình học này không phải cận trên/cận dưới RCX đã được chứng minh.

**Xử lý:** giữ đúng nhãn screening, ghi tuyến hợp lệ/tải ứng viên là “chưa xác định”. Báo cáo hiện đã đúng khi không kết luận bất khả thi và không đề xuất ngoại lệ SPEC. Không cần và không được chạy thêm route/probe để biến screening thành chứng minh trong T043.

**R4 — Đo rủi ro hold trước probe chưa chọn đường dữ liệu thực sự đi qua target. Mức: thiếu phân tích tiền nghiệm, không chứng minh đã gây lỗi timing.**

Nguồn: [summarize_t043.py:73](/home/quanpham071204/soc-teleport/SoC/openlane/soc/summarize_t043.py:73), [hold-risk.json:1](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline/hold-risk.json:1), [đề:412](/home/quanpham071204/soc-teleport/AI/T043-DE.md:412).

Cả chín record trong `hold-risk.json` có `target_nets_on_reported_path=[]`. Script chỉ lấy đường đầu mỗi `min.rpt`. Các đường đó hữu ích để giữ worst hold toàn thiết kế và đánh giá nguy cơ clock RC thay đổi, nhưng chưa đo trực tiếp đường data có thể nhanh lên do sửa 269 target.

Raw report có sẵn chứa đường phù hợp. Ví dụ tại max_ff:

- `_41380_ → _41380_`, qua `g_cpu_sram.u_cpu_ram.rdata[28]`, là target.
- Launch/capture CLK đều 2,387527 ns.
- Arrival 2,743631 ns; data delay từ launch CLK khoảng **0,356104 ns**.
- Hold slack được xuất **+0,131250 ns**.

Bằng chứng tại [min.rpt:14461](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/53-openroad-stapostpnr/max_ff_n40C_1v95/min.rpt:14461); dòng net 14516 và slack 14569.

**Xử lý:** có thể bổ sung phân tích các đường target từ raw report hiện có bằng phép đọc. Phải ghi đây là bổ sung sau probe, không sửa lịch sử prediction hoặc nhận rằng đo tiền nghiệm đã đầy đủ. Không suy timing sau sửa từ các slack dương của d.

**R5 — Collector và audit scope hiện chỉ đủ ghi nhận probe thất bại; chưa là bộ kiểm đầy đủ cho một ứng viên thành công. Mức: phần triển khai chưa kiểm/hoàn thiện, không chặn kết thúc thất bại.**

Nguồn: [collect_t043.py:73](/home/quanpham071204/soc-teleport/SoC/openlane/soc/collect_t043.py:73), [collect_t043.py:109](/home/quanpham071204/soc-teleport/SoC/openlane/soc/collect_t043.py:109), [repair_electrical_t043.tcl:30](/home/quanpham071204/soc-teleport/SoC/openlane/soc/repair_electrical_t043.tcl:30).

Collector cuối đã đọc chín checks **trước sửa**, giao ngoại lệ theo tên và tách rõ chúng khỏi final STA. `collector-exit.txt=1`, `criterion_10_met=false`; báo cáo đã phân biệt với collector đầu exit 0 chỉ thu hồ sơ. Flow exit vẫn là 2.

Tuy nhiên:

- Các mục (a)–(e) vẫn được khởi tạo `CHUA_KIEM`; chưa có nhánh thực sự chấm full signoff sau sửa.
- Audit Tcl chỉ duyệt net có trong snapshot trước, so master/kết nối/vị trí. Nó chưa kiểm toàn bộ net mới, thay đổi hình học dây, chức năng/parity hay nguồn cấp.
- `outside_repair`/`outside_place` chỉ được ghi ra; bản thân script không dừng khi chúng khác 0.
- Bảng neo chức năng là dữ liệu nền, chưa có kết quả kiểm neo sau sửa.

Không có false pass trong lượt này: thiếu DB sau sửa đã khiến mọi kết luận hậu sửa giữ chưa kiểm.

**Xử lý:** mô tả đúng phạm vi collector/audit hiện tại. Nếu có đề tiếp theo, phải hoàn thiện kiểm trước khi dùng một lượt thành công để mở full; không chạy thêm trong T043 để thử các nhánh chưa tới.

**R6 — “KLayout 249 rule” đếm lẫn khóa tổng. Mức: thấp, cần đính chính số liệu.**

Nguồn: [EXPERIMENTS.md:1079](/home/quanpham071204/soc-teleport/SoC/openlane/soc/EXPERIMENTS.md:1079), [XML KLayout gốc](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/59-klayout-drc/reports/drc_violations.klayout.xml).

Đếm XML thật có **248 category duy nhất, 0 item**. JSON có 249 khóa vì thêm khóa **`total: 0`**, không phải rule thứ 249. Log có `Total elapsed: 1325.190s`.

**Xử lý:** đính chính thành “248 category/rule được báo cáo, 0 item; JSON gồm thêm khóa total”. Không thay artifact gốc. Sai số này không đổi kết luận KLayout 0 lỗi, cũng không bổ sung được Magic còn thiếu.

**R7 — Nhãn ctime thay đổi 13–14 giây, không đồng loạt 13 giây. Mức: thấp.**

Nguồn: [báo cáo:124](/home/quanpham071204/soc-teleport/AI/T043-BAOCAO.md:124), [diagnostics.json:73](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe1/diagnostics.json:73).

Cả hai kernel log có 543 dòng và exit 0. So byte khác nhau; sau bỏ riêng tiền tố ctime, **543 nội dung và thứ tự trùng hoàn toàn**, không có dòng mới. So từng timestamp: **342 dòng lệch +13 giây, 201 dòng lệch +14 giây**.

**Xử lý:** đổi mô tả thành “nhãn ctime lệch khoảng 13–14 giây”. Kết luận không có bản tin OOM mới giữa hai lần chụp vẫn được bằng chứng hỗ trợ.

**Các kết quả đã kiểm độc lập**

Đếm riêng hai bảng điện từ raw checks, rồi so từng khóa `(góc, loại kiểm, pin, limit, actual)` với CSV: **4.536 hàng khớp**, không trùng hàng/chân trong từng bảng. Ratio, excess, đơn vị và severity cũng khớp.

| Góc | Slew thô | Slew ngoài ngoại lệ | Cap | Setup ns | Hold ns |
|---|---:|---:|---:|---:|---:|
| nom_tt | 210 | 2 | 228 | 11,834249471 | 0,223063574 |
| nom_ss | 455 | 247 | 229 | 5,288242882 | 0,707657064 |
| nom_ff | 208 | 0 | 226 | 14,631578141 | 0,041751492 |
| min_tt | 208 | 0 | 116 | 12,119859237 | 0,231463077 |
| min_ss | 382 | 174 | 118 | 5,784802134 | 0,732031789 |
| min_ff | 208 | 0 | 114 | 14,881303722 | 0,051286532 |
| max_tt | 218 | 10 | 283 | 11,640466698 | 0,207313950 |
| max_ss | 559 | 351 | 284 | 4,992063793 | 0,685482357 |
| max_ff | 208 | 0 | 282 | 14,402598632 | 0,030384363 |

Mỗi góc giao **đúng cùng 208 tên** addr0/wmask0 và chỉ áp dụng cho slew. Không miễn cap. Hợp qua chín góc:

- Slew: 559 pin/316 net; ngoài ngoại lệ 351 pin/108 net.
- Cap: 284 pin/284 net.
- Target hợp: 324 net; loại 4 clock và 51 driver macro còn đúng 269 net dữ liệu.

Tại max_ss, các nhóm khớp: slew ngoài ngoại lệ gồm 188 diode + 99 cell thường + 64 macro khác. Theo net: khác 287 pin/44 net, tới macro 63/63, clock 1/1. Cap: khác 122, tới macro 107, từ macro 51, clock 4. Dấu mang diode là thuộc tính trùng: 312 pin slew/87 net và 248 net cap, không được cộng thành nhóm riêng.

Top 10 theo số pin hợp và top 10 theo ratio của mỗi loại, cùng top ratio ngoài ngoại lệ, đều đạt ngưỡng thứ hạng khi tính lại; hợp thành **42 net**. Connectivity/master/vị trí của 334 net được đo khớp DEF51. Dựng graph độc lập từ DEF+LEF cho **324/324 target** khớp source, sink chức năng, master/hướng và parity nền; không dùng diode làm neo.

Giải mã dây từ DEF51 cho 42 top net khớp tổng chiều dài theo lớp, số via và **212 nhánh theo phương pháp gắn vào bbox**:

| Net | Diode | Dây tổng µm | Via | Nhánh driver–load µm |
|---|---:|---:|---:|---:|
| CPU `rdata[26]` | 15 | 1.208,00 | 27 | 5,14–1.189,52 |
| `_16400_` | 11 | 1.239,02 | 25 | 1.216,86–1.230,46 |

Đây vẫn là phép đo nối bbox; chưa chứng minh attachment đúng lớp pin. Không lấy tổng dây thay chiều dài nhánh.

Đếm master trực tiếp từ DEF cho diode/buffer:

| Stage | Diode | Buffer `__buf_*`/`__clkbuf_*` |
|---|---:|---:|
| GRT39 | 2.169 | 9.304 |
| DRT41 | 2.169 | 9.304 |
| Antenna42 | 2.499 | 9.304 |
| DB STA51 | 2.499 | 9.304 |

Không tính inverter vào buffer.

**Provenance, hoàn tất và giới hạn kết luận**

Commit `730adcef4f7fc83a9be6317b350f42bee46d661d` có committer timestamp **17:33:49 UTC**, trước started **17:33:59.914343 UTC**, chênh 10,914343 giây. Invocation ghi đúng HEAD. Kiểm lại 62 hash preprobe, 6 hash can thiệp, 59 hash nguồn lúc chạy và 39 nguồn completion-audit không có sai khác. Config probe chỉ thêm flow T043 và ba biến T043 đã khai báo; selected-config trùng byte config d.

ODB42 có hash `0ff64527…e64cd4`, ODB51 có hash `b153190a…fd3200`, đúng hai mốc khác nhau của đề. RCX đối chứng thật sự đọc DEF42, trích đủ nom/min/max, mỗi log kết thúc 34.996 nets finished. Hai bước đối chứng có state_out; logs/checks/state được kiểm có mtime trong khoảng chạy.

STA đối chứng chín góc khớp **54 khóa metric** của d và khớp toàn bộ tên/limit/actual/thứ tự bảng điện. Annotation STA này là 1.059 unannotated, filtered count 0, giống d; phải phân biệt với 35.543 unannotated trong process repair. Setupmin nền là **+4,99206379252862 ns**, holdmin **+0,030384362552664818 ns**, 0 path setup/hold vi phạm mỗi góc theo cách đếm của STA. Các query d sẵn có cho input/resetn/macro cũng dương; chúng không thay số sau sửa.

Tcl dùng API công khai `repair_design`, nguồn `-global_routing`, một lần gọi; không thấy API sửa net nội bộ/ECO hoặc tracker thủ công lồng quanh repair. `max_wire_length 0` được binary đổi thành **6.335 µm**, đúng log RSZ-0058. Dòng tiến độ iteration 3500 resized 1/buffer 1/nets repaired 2 **không phải kết quả cuối**.

Kiểm tĩnh flow và danh sách bước đã dựng cho thấy block antenna T040 gốc, block antenna sau điện, RCX/STA và DRC/LVS phía sau được giữ. Trần khai báo là một repair điện; probe có một block antenna tối đa bốn vòng/margin 0. Thực tế chưa tới block đó. Các con số 5/9 lần reenter DRT là trần lời gọi tường minh, không chứng minh mọi hoạt động nội bộ của router.

Bản giữ d có antenna cuối 0 net/0 pin, routing DRC 0, KLayout 0 item và LVS `Circuits match uniquely`/`LVS Done`, 0 khác biệt; các hash GDS đã khớp selected. **Magic ngoài macro trên chính GDS d chưa kiểm.** Không có ứng viên full T043 đạt (e), nên không phát sinh yêu cầu chạy Magic ứng viên mới.

Không có DB sau sửa để kiểm clock, scope, nguồn cấp, functional parity, placement, routing, antenna hoặc timing cuối probe. Mọi mục này phải giữ **chưa kiểm**, không gán 0. Việc dừng là phù hợp quyết định D1 đã duyệt, dù phần văn bản cũ bên dưới đề có câu rộng hơn về probe2 chữa vấn đề kỹ thuật.

Sandbox từ chối truy cập Docker socket; host không có OpenROAD/module `odb`. Vì vậy phiên rà **không query trực tiếp ODB hoặc chạy lại help/ELF**. Hash ODB, state provenance và đối chiếu DEF/LEF/netlist/SPEF đã thực hiện; `input-odb-audit.txt` vẫn là artifact query của người làm, không được nhận thành phép query ODB độc lập của phiên rà.

Git tại thời điểm rà vẫn HEAD `730adce`, index không có staged diff; chỉ thấy một tag chạy T043 là `soc-T043-probe1`. Không có file `runs/` hoặc raw log >1 MB trong tập T043 tracked/staged. Diff không chạm RTL, firmware, SPEC, SDC nền, floorplan, cấu hình mặc định, flow NNA, T040/T042 hoặc sổ tay. Kiểm whitespace source T043 sạch; kiểm toàn bộ artifact báo khoảng trắng/CRLF trong report và CSV, không được tự chuẩn hóa làm đổi hash bằng chứng.

Mốc đọc báo cáo: **2026-11-17 18:06 UTC**, SHA-256 `17709aaffc4fd4029dd692e28f352b2aa3ec146d08ee36ea5b3791df5e300b34`. Các bảng bổ sung và collector cuối được đọc sau khi chúng xuất hiện trong phần chưa commit; không coi chúng đã tồn tại trong commit prediction trước probe.

## D4 — trạng thái rà probe2 (2026-11-17T18:55:11.397226+00:00)

Phần R1–R7 ở trên là rà độc lập probe1 theo D1–D3, trước khi Quân cho
probe2 bằng D4. Quyết định không dùng probe2 theo D1 không áp dụng sau D4.

**Chưa có rà độc lập probe2.** Codex B đã tự kiểm hồ sơ chỉ đọc và cập nhật
AI/T043-BAOCAO.md; không coi đó là rà của tài khoản A. Lệnh gọi Codex A CLI
đã bị bộ duyệt tự động từ chối trước khi khởi chạy vì khả năng gửi source,
log và report của repo tới dịch vụ ngoài, chưa có quyền gửi dữ liệu/nơi nhận
rõ ràng. Wrapper chỉ đặt CODEX_HOME cho tài khoản A; config chọn OpenAI
mặc định, không chọn provider9router cũ. Đã hỏi Quân quyền gửi chọn lọc tới
OpenAI; chưa có trả lời tại mốc này, không thử đường vòng. Trạng thái máy
đọc được: probe2/independent-review-status.json, cli_exit=null.

Kết quả **người làm báo**, chưa được A rà: probe2 exit2 DRT-0218,1repair
đã xong nhưng DRT gãy; net bảo vệ đổi master/vị trí206/221 ở các DB trung
gian; không có RCX/STA/antenna cuối. Giữ KHÔNG ĐẠT, dừng2/2probe+0/4full,
giữT042-d. Claude còn duyệt cuối. Không mở lượt sửa để phục vụ rà.

## Rà độc lập probe2 theo D4 — 2026-11-18, giờ Việt Nam

**Kết luận:** đồng ý với kết quả **KHÔNG ĐẠT**, không mở flow đầy đủ, dừng T043 sau **2/2 probe, 0/4 full** và giữ **T042-d**. Can thiệp được khai báo và thực chạy bám D4; điều đó không đồng nghĩa probe đạt cổng kỹ thuật. Có hai bằng chứng độc lập đủ chặn cổng: DRT kết thúc bằng lỗi **DRT-0218** và net ngoài mục tiêu đã đổi master/vị trí. Không phát hiện cơ sở để công nhận đạt hoặc chạy thêm trong T043.

Mốc nguồn: HEAD `f16c079faf524ca205d50ef93f6240f96f9d93bd`; nhánh `claude/keen-ptolemy-87e1d3`. Đã đọc toàn bộ `AI/T043-DE.md`, gồm D4, toàn bộ `AI/T043-BAOCAO.md`, hồ sơ `probe2/` và đối chiếu thêm prediction/commit, Tcl/config/flow cùng log/state có sẵn trong `runs/`. SHA-256 đề: `0b84a0a20abc6e523dcc295e1906da83f3a8318749fb1d03939270b9f40675e9`; báo cáo: `6eae0459140b7691933976c4ee7ae7507f4e62ea055d1f9823d0c7bd4ccf725a`.

### 1. Probe2 có đúng D4 không?

**Có về can thiệp, tham số và mốc dự đoán; không đạt về kết quả chuỗi.**

- Config probe2 so với probe1 chỉ thêm `T043_PLACEMENT_PARASITICS=true`. Đây là biến T043 tự khai báo để chọn Tcl riêng; các cấu hình còn lại bằng nhau. Hash target file trùng mốc trước probe1: `7d5fb9c2bceb64b0869905a71b636da5f55767518b0116be552641e9e2b26404`.
- Diff hai Tcl đúng như `probe2-preflight/probe1-to-probe2.diff`: đổi `estimate_parasitics -global_routing` sang `-placement`, đổi marker tương ứng và bỏ hai lệnh `global_route -start_incremental/-end_incremental` quanh legalize. Bỏ hai lời gọi này đáp ứng yêu cầu cấm GRT của D4, không phải thay thêm margin/CTS hoặc dùng một hướng ECO khác. Không có API sửa net nội bộ/ECO trong Tcl probe2.
- Giữ 269 net dữ liệu mục tiêu, bảo vệ 34.729 net gồm clock, dùng lại `baseline/probe1-nets.tcl`; log ghi `TARGETS 269 PROTECTED 34729`, 5.152 guide mục tiêu. Con số 578 clock được lưu trong audit của người làm; TSV thay đổi không có tên net nào thuộc tập clock bị audit báo đổi.
- Giữ một lần `repair_design -verbose -max_wire_length 0 -slew_margin 40 -cap_margin 40`. `_env.tcl` và config bước xác nhận margin 40/40; log `RSZ-0058` xác nhận giá trị 0 được binary chuyển thành **6.335 µm**, không có nghĩa tắt sửa chiều dài. DRT giữ seed 42, 64 iteration, lớp met1–met5. Block antenna kế thừa T040 giữ tối đa 4 vòng/margin 0; thực tế chưa tới block này.
- Chuỗi nguồn vẫn là RCX/STA đối chứng → repair → detailed placement/check → DRT → antenna → RCX/STA cuối. Lệnh chạy bắt đầu từ snapshot **d stage42**, đúng tag mới `soc-T043-probe2`, không chạy lại d. Flow tĩnh giữ các bước phía sau; phiên rà không dựng lại flow bằng OpenLane để xác minh độc lập con số 83 step ID trong preflight.
- Thực chạy có **1 REPAIR_BEGIN/1 REPAIR_END**, audit sau repair và placement rồi bắt đầu DRT; không có marker hoàn tất bước điện hoặc state_out của bước này. Log không có marker GRT, không lặp lại GRT-0232 của probe1. Bằng chứng này hỗ trợ việc không gọi GRT tường minh; **không chứng minh tuyệt đối binary chưa thực hiện bất kỳ hành vi GRT nội bộ nào**. Không nên diễn giải lỗi lần này thành “repair_design lại tự GRT rồi gãy”; lỗi quan sát được ở DRT sau repair.

Nguồn: [D4 trong đề](/home/quanpham071204/soc-teleport/AI/T043-DE.md:42), [Tcl probe2](/home/quanpham071204/soc-teleport/SoC/openlane/soc/repair_electrical_t043_probe2.tcl:50), [flow](/home/quanpham071204/soc-teleport/SoC/openlane/soc/flow_t043.py:42), [log thực chạy](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe2/repair-complete-and-drt-failure.log:25).

**Prediction có thật trong commit riêng trước chạy.** Đọc trực tiếp Git xác nhận commit `a7569244e7cf923ae4869b548b917d340232d646` chứa `probe2-preflight/prediction.json`, Tcl probe2, hash/diff và mục prediction trong `EXPERIMENTS.md`. Invocation ghi đúng HEAD đó. Committer time **2026-11-17 18:34:07 UTC**, started **18:34:16.639866 UTC**, chênh **9,639866 giây**; finished **18:36:26.888119 UTC**. Đây là kiểm theo lịch sử Git và timestamp đã lưu, không phải xác thực đồng hồ bên ngoài.

Prediction JSON hiện tại trùng byte blob trong commit. Mục EXPERIMENTS tại chính commit đã có dự đoán **50 net mục tiêu thực đổi**, **100 buffer thêm**, khoảng kỳ vọng **1–150 net / 0–400 buffer**, cùng toàn bộ chặn điện/timing/scope/antenna trước khi chạy. Các chặn giữ từ probe1: slew ngoài ngoại lệ ≤260 và cap ≤220 chân/góc, setupmin ≥4 ns, holdmin ≥0,005 ns, 0 path âm, ngoài target/clock đổi bằng 0. Không phát hiện prediction được ghi lùi sau chạy. EXPERIMENTS hiện có thêm phần kết quả sau chạy; không dùng phần đó để chứng minh dự đoán tiền nghiệm.

Kiểm hash bằng lệnh chỉ đọc: **8/8** mục intervention trước chạy, **65/65** nguồn lúc chạy, **41/41** mục evidence-manifest và **6/6** additional-manifest đều khớp file hiện có. Ba ODB trung gian cũng khớp SHA trong snapshot-audit. Hash khớp chứng minh tính nhất quán của hồ sơ hiện có, không tự chứng minh thuật toán hoặc kết quả signoff đúng.

Nguồn: [prediction](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe2-preflight/prediction.json:1), [EXPERIMENTS](/home/quanpham071204/soc-teleport/SoC/openlane/soc/EXPERIMENTS.md:1237), [invocation](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe2/invocation.json:1).

### 2. KHÔNG ĐẠT và dừng có khớp DRT-0218 cùng 221 net không?

**Khớp.** Đã tự parse hai TSV bằng đoạn Python chỉ đọc, tách riêng tập chân kết nối, master và tọa độ từng chân cell; không gọi/import script phân tích của người làm. Kết quả khớp từng tập tên của `snapshot-audit.json`:

| So với before-repair | Sau repair | Sau placement |
|---|---:|---:|
| Net gốc đổi signature | 408 | 426 |
| Net mục tiêu đổi | 202 | 205 |
| Net ngoài mục tiêu đổi | 206 | 221 |
| Net ngoài mục tiêu đổi tập chân kết nối | 0 | 0 |
| Net ngoài mục tiêu có chân đổi master | 206 | 206 |
| Net ngoài mục tiêu có chân đổi vị trí | 73 | 94 |
| Giao hai nhóm master/vị trí ngoài mục tiêu | 73 | 79 |

Vì vậy sau placement, **206 + 94 − 79 = 221 net khác nhau**. Đây không phải 221 cell, 221 kết nối bị đổi hoặc 221 net mới. Ví dụ `_06396_` và `_06397_` vẫn giữ các chân nối nhưng cell `_23460_` đổi `xnor2_2 → xnor2_4`, tọa độ `(1839080,1803360) → (1834940,1803360)` DBU. Đổi master có thể đổi Cin của chân nối tới net bảo vệ; `dont_touch` trên net không giữ nguyên mọi thuộc tính của cell nối vào nó. Cổng yêu cầu net bảo vệ không đổi nên đã thất bại, dù không phát hiện đổi tập chân kết nối ở nhóm này.

Nguồn: [TSV sau repair](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe2/stages/03-soc-t043repairelectrical/changed-repair.tsv:1), [TSV sau placement](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe2/stages/03-soc-t043repairelectrical/changed-placement.tsv:1), [snapshot-audit](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe2/snapshot-audit.json:1).

Log hoàn tất repair báo chèn **44 buffer**, **208 lượt resize**; không dùng 208 làm số cell khác nhau. TSV độc lập cho thấy **193 instance cũ đổi master**, khớp audit. Audit DB của người làm ghi 44 instance/net mới, buffer tổng **9.304 → 9.350 (+46)**, diode **2.499 → 2.499**; hai cell delay đổi sang clkbuf giải thích +46 khác 44. Phiên rà đã kiểm sự nhất quán của JSON và source audit, chưa query trực tiếp master/tổng cell từ ODB.

Log dòng 396–407 xác nhận repair xong, placement trả về và ghi audit `426 OUTSIDE_TARGET 221`. Sau đó DRT cảnh báo pin thiếu guide; `_08989_` có 2 pin chưa được thăm và 3 guide, rồi dòng 1531–1532 ghi **`[ERROR DRT-0218] Guide is not connected to design`**, tại Tcl dòng 102. Console kết thúc bằng OpenLane quit; **flow exit 2**, **collector exit 1**. Chỉ hai bước đối chứng có state_out; không có state_out bước điện hoặc `after-electrical-reroute.odb`, không có bước STA cuối.

44 net mới đều được audit báo 0 guide/không có dây ở hai DB trung gian. Điều này phù hợp với chuỗi chưa tạo guide thích hợp cho thiết kế đã đổi, nhưng **chưa cô lập nguyên nhân gốc hoặc chứng minh riêng 44 net này gây DRT-0218**. Không quy lỗi cho congestion hoặc thư viện từ log hiện có. Số “remaining 0” ở bảng RSZ cũng không phải bằng chứng điện cuối sạch; vẫn thiếu reroute/RCX/STA.

Nguồn: [repair/placement hoàn tất](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe2/repair-complete-and-drt-failure.log:390), [lỗi DRT](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe2/repair-complete-and-drt-failure.log:1526), [collection](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe2/collection.json:1).

D4 còn yêu cầu toàn chuỗi hoàn tất, scope đúng, antenna 0, RCX/STA chín góc mới, hold không âm và cải thiện đo được trước khi mở full. Probe2 thiếu các kiểm cuối và đã sai scope, nên không qua cổng bất kể có chứng minh được GRT nội bộ hay không. Đã tiêu hai probe; không có căn cứ cho probe3, resume/reroute cứu lỗi hoặc mở full. `budget.json` và hai tag hiện có khớp **2/2 probe, 0/4 full**. Giữ d là phương án quay về có timing dương, không công nhận đạt tiêu chí 10; không suy từ việc hết probe ra bất khả thi của 51 chân macro hoặc thư viện.

**Điểm triển khai còn hạn chế, đã được báo cáo thừa nhận:** Tcl chỉ ghi `outside_repair/outside_place`, không tự abort khi chúng khác 0; vì thế vẫn gọi DRT sau khi đã biết scope sai. Đây là giới hạn kiểm tự động kế thừa R5, không làm kết luận FAIL thành PASS và không phải lý do chạy thêm để thử sửa trong T043.

### 3. Báo cáo có tách điều đã kiểm và chưa kiểm không?

**Có, đủ để tránh nhận nhầm số nền hoặc DB trung gian thành kết quả cuối.** Phần D4 của báo cáo, đặc biệt dòng 44–118, nêu riêng:

- **Đã hoàn tất trước sửa:** RCX ba RC và STA chín góc đối chứng. Rà độc lập so state có **54 metric bằng d**, parse riêng hai bảng điện của chín checks được **4.536 hàng** bằng d theo pin/limit/actual và thứ tự. Đây chỉ là đối chứng trước sửa.
- **Đã quan sát sau repair/placement:** có DB trung gian, bảng net đổi, repair xong, placement/check trả về; clock/macro/khuôn/nguồn cấp instance cũ được người làm audit trên chính DB trung gian. Báo cáo giới hạn rõ chúng ở trước DRT và không nhận thành signoff/tương đương chức năng.
- **Chưa kiểm sau sửa cuối:** không có antenna cuối, routing DRC hoàn tất, RCX/STA chín góc cuối, hold/setup cuối, điện toàn chip/target/ratio, neo chức năng/parity/UNMAPPED cuối. Không gán những mục này bằng 0 hoặc lấy số d thay thế.
- **Giới hạn mô hình và signoff:** sửa dùng placement estimate, không dùng dây đã đi; annotation context resizer sau estimate chưa được chứng minh. Không có KLayout/LVS/Magic của probe. Số sạch thuộc d; **Magic ngoài macro trên chính GDS d vẫn chưa kiểm**, (e) của d vẫn không đạt. 51 chân macro chỉ được screening, không có chứng minh bất khả thi.
- **Prediction:** 202 net thực đổi sau repair vượt khoảng 1–150; +46 buffer khác điểm dự đoán +100 nhưng nằm trong khoảng 0–400. Chặn 0 net ngoài target sai; mọi dự đoán cần signoff cuối giữ chưa kiểm. Cách chấm ở báo cáo và `prediction-comparison.json` phù hợp với bằng chứng trung gian.

Nguồn: [phần kết quả D4 của báo cáo](/home/quanpham071204/soc-teleport/AI/T043-BAOCAO.md:44), [prediction-comparison](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/probe2/prediction-comparison.json:1).

**Ghi chú trình bày, mức thấp:** báo cáo dòng 10 và 138–142, `independent-review-status.json` cùng đoạn trạng thái D4 cũ trong file rà này ghi “chưa rà độc lập”. Chúng mô tả mốc trước phiên rà hiện tại, không phải lỗi kết quả probe; phần rà này thay trạng thái đó về mặt hồ sơ đánh giá. Các câu 1/2 probe/không dùng probe2 trong phần lịch sử đã được báo cáo đánh dấu bị D4 thay thế. Không sửa báo cáo hoặc artifact lịch sử trong phiên này.

### Phạm vi xác minh của phiên rà

Đã dùng `cat`/`sed`/`rg`, `git show/log/diff/status`, `sha256sum` và Python tự viết chạy trong bộ nhớ để đọc/so sánh JSON, timestamp, hash, bảng điện, TSV và log có sẵn. Không chạy OpenLane/OpenROAD/Docker, không import hoặc chạy collector/analyzer của người làm, không repair/place/route, không mở flow/probe. Kernel trước/sau có **562/562 dòng**, nội dung/thứ tự trùng sau bỏ tiền tố ctime; không có bản tin OOM mới trong khoảng hai lần chụp đã lưu. Không kiểm kernel sống ngoài khoảng đó.

Chưa query trực tiếp ODB trong phiên này; các số 578 clock, macro/khuôn, nguồn cấp, tổng buffer/diode và 44 net mới không có guide vẫn có nguồn gốc là audit DB của người làm, đã đối chiếu hash/source và nhất quán với log/TSV trong phạm vi nêu trên. Không kiểm lại binary/help/ELF, không chứng minh toàn bộ hành vi nội bộ GRT hoặc tính hợp lệ pin access/guide/hình học dây bằng công cụ thiết kế. Không có kết quả cuối để kiểm cải thiện điện hay an toàn timing sau sửa.

`git status --short` trước rà rỗng. Chỉ ghi nhận xét vào `AI/T043-RASOAT.md`; không sửa NOTES, bàn nhóm, báo cáo, code hay artifact, theo phạm vi người dùng giao. Không commit. Việc rà không thay quyền duyệt cuối của Claude và không đóng Level 2.
