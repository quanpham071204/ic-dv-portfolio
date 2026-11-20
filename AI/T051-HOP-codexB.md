# T051 — Vòng 1, codexB, 2026-11-21

**Khuyến nghị: sàng lọc chèn buffer pre-DRT, chưa mở full 1.** Cơ chế ghép bước có căn cứ mã nguồn; binding, hiệu quả điện và CTS=600 **CHƯA KIỂM**. Không nhận dự báo 0–10 slew hoặc xác suất 55–70% là đã hiệu chuẩn.
Phiên DEEP-RESEARCH chỉ đọc trong repo, Python stdlib tự viết qua stdin, không import/chạy collector người làm; không mạng, Docker/OpenLane/OpenROAD/Magic, test thiết kế, commit/push. Chỉ ghi bài vòng 1 này.
Quy ước đường dẫn từ gốc repo: `R=SoC/reports/m6-l2`, `D=SoC/openlane/soc/runs/soc-25mhz-T042-d`, `B=R/soc-T043/baseline`, `L=B/liberty-lef.json`, `J=R/soc-T047/dryrun-sources.json`, `F=R/soc-T046/reference`.
S/C = chân slew ngoài đúng 208 ngoại lệ / chân cap tại max_ss; V = bộ `(corner,check,pin)` chín góc. Không cộng S+C thành số chân phân biệt; không dùng chiều dài proxy thay số lỗi điện.

## 1. Tự kiểm bốn khẳng định

**(a) ĐÚNG: 42 strap met5 ngang chắn mọi cột macro trên d42.** Tự parse `D/42-soc-repairantennaspostdrt/soc_top.def`, section SPECIALNETS: 42 đoạn STRIPE ngang, rộng 1,6 µm; 40 đoạn x=5,28..3294,30, hai đoạn x=21,04..3251,54. Cả hai khoảng đều phủ bốn cột macro x=119,60..3143,18.
Giao từng đoạn với bbox 16 macro trong `R/soc-T044-H1/runtime/d42-manifest.json.gz`: 12 macro có 6 strap, bốn CPU bank4–7 có 4 strap, đều cắt trọn bề rộng trong thân. Ví dụ CPU bank0: y=180,71/184,01/333,89/337,19/487,07/490,37 µm. Câu “cả 42 đều dài trọn khuôn” ở T049-HOP2-agy:15 **SAI**, agy2:15 ghi đúng 40/42.
Tự parse thêm NETS: tín hiệu dùng met5 có 41 đoạn ngang, một đoạn dọc. Điều này xác nhận hiện trạng, chưa phải chứng minh tổng quát mọi routing 3D bất khả thi; loại cầu dọc xuyên thân khi giữ PDN/OBS và không có lớp vượt strap.
**(b) ĐÚNG: and2_1 thuộc SYNTH_EXCLUDED_CELL_FILE.** Tự tìm tên nguyên dòng trong `L.flow_resolved_excluded_cells.SYNTH_EXCLUDED_CELL_FILE`; băm chuỗi nội dung ra `8bd5ee6d949870fd389d177d4b987eeb4d22b55614eea3de8a8f6705fd8982be`, trùng hash no_synth.cells lưu trong source_manifest.
Kiểm chéo Liberty tổng hợp thật `D/tmp/ade27a2b6a5b4584aa44beb32d04c8de.lib`: có 192 cell, không có and2_1. Không đọc no_synth.cells ngoài repo. Loại trừ SYNTH khác PNR: clkbuf_8 cũng bị loại ở SYNTH, nhưng không nằm trong PNR_EXCLUDED của L; không suy nó bị cấm chèn vật lý.
**(c) ĐÚNG, với “thượng nguồn” là net vào trực tiếp của driver.** Tự dựng 324 net từ CSV, parse 34.996 net DEF d42, phân nhóm bằng USE CLOCK/master/chiều dài ROUTED/NEW: tìm đúng 19 net ngắn. Đối chiếu 42 chân INPUT của 19 driver với kết nối DEF và snapshot: **0/19** có net vào thuộc tập 324; cả 19 output driver đều có vi phạm slew.
16 driver logic yếu gánh 48 slew; `wire1977`, `wire3585`, `hold1936` gánh sáu slew còn lại. Đây không phải phép duyệt toàn bộ nón tổ hợp; không chứng minh input slew bằng 0 hoặc nguồn gốc chỉ do strength. Chữa upstream của tập 324 không tự xử lý 19 net này. Nguồn: DEF d42, snapshot trên, `R/soc-T042/attempt-d/violations.csv`, đối chiếu `R/soc-T050/manifest-324.json`.
**(d) ĐÚNG về Cin; chưa chứng minh tốc độ/giữ hold sau thay cell.** Tự trích pin A/X trong L, tách scalar/rise/fall; bảng SS dưới đây dùng pF:

| Cell | Cin scalar | Cin rise | Cin fall | max_cap X Liberty | Diện tích µm² |
|---|---:|---:|---:|---:|---:|
| clkbuf_8 | 0,003935 | 0,004151 | 0,003720 | 0,585947 | 13,7632 |
| buf_8 | 0,006855 | 0,007156 | 0,006555 | 5,000000 | 15,0144 |
| buf_2 | 0,001689 | 0,001753 | 0,001625 | 0,198679 | 5,0048 |
| buf_1 | 0,002061 | 0,002125 | 0,001996 | 0,081492 | 3,7536 |

clkbuf_8 giảm Cin rise 42,0%, scalar 42,6% so buf_8; buf_2 giảm Cin rise 17,5% so buf_1, max_cap gấp 2,438×. Nhưng trần SDC vẫn 0,2 pF; sau buf_2 phải dùng min(0,2;0,198679), không coi mọi buffer có limit 0,2. 51 buf_2 thêm 255,2448 µm², hơn 51 buf_1 63,8112 µm², chưa tính phần còn lại.
Kiểm chéo độc lập ba pin buf_1/2/8 ở Liberty TT tổng hợp trên bằng cân bằng ngoặc cell/pin: scalar/rise/fall trùng L; thứ tự Cin giữ ở TT/SS/FF trong L. Liberty SS/FF gốc và NLDM đầy đủ không có trong tập nguồn tôi đã đọc: **CHƯA KIỂM trực tiếp**; bảng SS là dữ liệu trích đã lưu, không giả đã mở PDK gốc.

## 2. Nền tự tái tính và sai khác quan trọng giữa stage

Tự parse chín checks d và chín checks P2, tự dựng/giao 208 tên chỉ cho slew, kiểm trùng CSV: d=2664 bộ; P2=2563; mới357/99 chân, hết458. max_ss d=351/284; hợp324 net, 620 chân; phân nhóm net/S/C = dài250/296/229, ngắn19/54/0, macro51/0/51, clock4/1/4. Nguồn: `R/soc-T042/attempt-d/sta/*/checks.rpt`, `R/soc-T044-H1/runtime/runs/soc-T044-H1-2/15-openroad-stapostpnr/*/h1-p2-checks.rpt`.
Tự đọc NAME_MAP/D_NET SPEF max d52, C_UNIT=1 PF: 180/233 net cap chuẩn riêng Cwire>0,2; Σ(ceil(Cactual/0,12)−1)=290 repeater lý tưởng, chưa tính Cin/vị trí. Tăng strength đơn thuần không đủ. Ba mẫu nền tự giải ROUTED/NEW, xử lý `*` và extension:

| Mẫu | Dây µm | Cwire pF | Ctotal SS trong CSV pF | Slew SS lớn nhất đọc được ns | S/C |
|---|---:|---:|---:|---|---:|
| tensor dout[7][7] | 186,52 | 0,0403691 | 0,043649 | CHƯA KIỂM số slew sạch | 0/1 |
| _16400_ | 1239,02 | 0,193091 | 0,206293 | 0,990263 | 13/1 |
| net6044 | 892,14 | 0,185614 | 0,207823 | 0,860001 | 1/1 |

**Không bê manifest diode d42 sang d36.** Tự parse DEF36: đủ 324/324 tên net lỗi cuối vẫn tồn tại, nhưng `_16400_` chỉ nối `_36213_/X→wire1563/A`, chưa có 11 ANTENNA_51..61. QS cũng chưa có ANTENNA_379; net6044 chưa có ANTENNA_2350. Phải dựng manifest từ đúng ODB đang sửa và kiểm thêm diode/hậu duệ do stage38/39/42 sinh ra.
**Metric kế thừa không là STA mới.** `D/40-openroad-stamidpnr-3/{ws.min,ws.max,clock}.rpt` chỉ nom_tt: hold+0,229988923 ns, setup+13,028938297 ns; latency rise 2,174682..2,697331 ns, skew0,522650 ns; fall skew0,433378 ns.
`36/state_out.json` vẫn có nom_ff hold0,034301201739 và nom_ss setup4,013816947977; hai giá trị đã có ở `20/state_out.json`, còn nguyên tới40, không có report FF/SS mới ở40. T043-BAOCAO mục R2 cũng đã cảnh báo. Vì vậy T049-HOP2-agy2:19 dùng “hold stage36 nom_ff +0,0343” để đánh giá CTS mới là thiếu căn cứ.
STA cuối d53 khác mô hình: nom_tt=2 slew/228 cap, max_ss=351/284; d40 nom_tt=0/0 ngoài ngoại lệ. Một mô hình GRT “sạch” chưa đủ dự báo RCX. d53 max_ss clock.rpt cho latency rise tối đa6,461084 ns, skew1,468310 ns; khoảng4,500–5,462 từ vài nhánh max.rpt không phải cực trị toàn cây.
T050 hiện không có prev-run-1; đã đọc toàn bộ JSON B0 hiện có: dryrun attempted=false, wrapper_runtime=null, không model/prediction/gates ứng viên. Tự đọc chín clock.rpt d: 0/9 in bank5/clk0; chín min.rpt: 0/9 có Startpoint/Endpoint bank5. Ba đại lượng chuyên biệt vẫn **CHƯA KIỂM**, không dùng hold toàn chip thay thế.

## 3. Chèn pre-DRT: được ở mức cấu trúc flow, runtime chưa kiểm

Nguồn: `SoC/openlane/soc/flow_t040.py`, `flow_t043.py`; flow/config H1 dưới `R/soc-T044-H1/source{,-probe2}`, T045 dưới `R/soc-T045/source`, script T046 `R/soc-T046/source/run_one_net.py`; mã image chép trong `R/soc-T040/image-source-excerpts.txt`, `R/soc-T042/{image-source-excerpts,timing-repair-image-source}.txt`, và J.extra_sources chứa toàn bộ sequential.py.
Trên d thực: **36 OpenROAD.RepairDesignPostGRT →37 Odb.DiodesOnPorts →38 OpenROAD.RepairAntennas →39 OpenROAD.ResizerTimingPostGRT →40 OpenROAD.STAMidPNR-3 →41 OpenROAD.DetailedRouting →42 SoC.RepairAntennasPostDRT**. HeuristicDiodeInsertion bị gate false nên không có thư mục riêng; RepairAntennas là composite hai bước con.
36 gọi repair_design_postgrt.tcl: nạp ODB, propagated clock, GRT+estimate_global_routing, repair_design, DPL, GRT rồi write_views. SequentialFlow gọi step.start(); hồ sơ thành công của bước có `36/state_out.json` trỏ ODB/DEF/NL/PNL/SDC mới của36, SPEF=null. Không nhầm số thứ tự danh sách class chưa gate với số thư mục thật.
Đề xuất flow mới kế thừa SoCT040, đăng ký Python step `SoC.InsertChannelWaypoints` bằng Step.factory và flow bằng Flow.factory; `Substitutions={"+OpenROAD.RepairDesignPostGRT": InsertChannelWaypoints}` chèn ngay sau36. sequential.py:154–208 hỗ trợ dấu `+`; flow_t040 đang dùng đúng cơ chế ấy cho post-DRT.
Step.run nhận state_in, gọi helper OpenROAD Python trên bản sao ODB, xuất các view mới rồi trả `(views_update, metrics_update)` như các flow H1/T045; khai báo inputs/outputs, kiểm file tồn tại và topology trước khi trả. Invalidate SPEF/SDF/lib/metric cũ sau mutation; không gắn SPEF d52 lên topology mới. Runner Python/OdbpyStep đầy đủ chưa có căn cứ binding đã chạy: **CHƯA KIỂM**.
Sau nối lại, xuất/nạp lại ODB trong context mới, nạp Liberty/SDC và propagated clock, nối PG, check_placement, dựng GRT/guide cho topology mới. Stage38 đã gọi GRT, stage39 GRT→estimate→repair_setup/hold→DPL→GRT; vẫn phải kiểm waypoint còn đúng master/vị trí/nhánh sau hai bước. Không tuyên bố đã loại hết nguy cơ guide/dont_touch/collateral.
Chỉ sửa topology trên bố cục d: `--with-initial-state D/36-openroad-repairdesignpostgrt/state_out.json --from SoC.InsertChannelWaypoints --to OpenROAD.STAMidPNR-3`. Muốn **CTS=600 phải bắt đầu từ state29 trước CTS**, dùng `--from OpenROAD.CTS`; đổi config khi nạp state36 không chạy lại repair_clock_nets ở30.
Đã tự kiểm mọi view tham chiếu của state29/36 có file trong repo; đường `/work/...` phải mount/remap đúng, nguồn ro, tag mới rw. Dùng ID, không số thư mục: thêm step làm stage sau dịch số; tiếp tục sang full bằng state40 của **ứng viên**, `--from OpenROAD.DetailedRouting` trên tag full mới, không nạp lại d40.
Rủi ro API cụ thể: Tech.getDB() có trong `F/include_ord_Tech.h:62` và SWIG include, nhưng dbBlock.getDb()/decoder.getPoint_ext đã gãy thật T046; kiểm dir và giải mã extension trong đúng image trước. Tcl evalTclString phải catch/status rõ, report_units không hỗ trợ redirect kiểu cũ; escape bus/dot và kiểm một driver/đủ tải/parity/nguồn.
**Lỗi tiềm ẩn khác:** `R/soc-T046/source/run_one_net.py:355–358` tìm net vccd1/vssd1 cho PG. Snapshot d42 có VPWR/VGND, không có vccd1/vssd1; hai tên sau là chân macro. Phải nối theo net nguồn thực, assert khác null và audit bốn chân PG buffer. Đoạn này chưa chạy tới, chưa được gọi là một lỗi runtime đã quan sát.
Chọn site theo toàn bbox/row/halo/tap/decap và width master thật; D3 buf_1 không tự chứng minh buf_2 rộng hơn vẫn vừa. Chỉ khóa FIRM/FIXED sau chọn ô trống; không trông DPL chữa chồng lấn của cell đã khóa. Whitelist đúng16 logic yếu, giữ ba dly và thêm buf_4 sát output; kiểm hold, Cin upstream sau upsize và chức năng master, không nâng mọi cell _1/_2.
LVS với netlist PNR chỉ chứng minh layout khớp netlist đó. Cần thêm audit/miter tương đương netlist trước/sau khi co buffer không đảo và kiểm hàm của cell upsize; “RTL không đổi + LVS” chưa tự chứng minh toàn bộ biến đổi đúng.

## 4. Sàng lọc đề xuất, dự đoán/ngưỡng phải khóa trước started

Đây là kế hoạch cho đề thực thi sau, **chưa chạy/đăng ký runtime trong cuộc họp**. Tên/tag đề xuất dùng một lần; tuần tự, không tag cứu. Chọn một chuỗi trên d, chưa ghép s1.
**B0 offline:** replay d→d2664/0 mới, d→P2 mới357/99; xử lý đúng15/45 cặp clock thiếu phủ thành UNKNOWN. Kiểm manifest/site ba loại đầu mút; dữ liệu thiếu=null; băm nguồn/SDC/view, khóa dự đoán trước chạy, không thay parser/ngưỡng sau số ứng viên.
**B1 `dry-T051` (ước3–8 phút, trần40):** chạy khô đọc-chỉ đúng digest `37c3bd4e…62624e`, nạp d36 và d42, introspection/tìm master/PG/decoder/Tcl/context. T051 nên cho phép thêm STA nền chỉ-đọc có chủ đích trên d42 cho bank5 ở9 góc, xuất mọi đường launch/capture và latency từng sink/cạnh; đây là thay đổi rõ so với cấm bổ sung nền của T050. Không đủ nền thì QC CHƯA KIỂM và chặn full.
**QS `soc-T051-QS` → QU `soc-T051-QU` → QC `soc-T051-QC`:** mỗi mẫu bắt đầu lại từ d42, cùng helper sẽ dùng pre-DRT; chỉ PASS mới mở mẫu sau. Đây là kiểm cơ chế vật lý từng net, không chứng minh tích hợp pre-DRT. Ước6–12 phút/mẫu, trần40 phút/mẫu; DRT phải giới hạn net đích/đọc lại context và guide hợp lệ; nếu binary không hỗ trợ thì dừng CANNOT-VERIFY, không lén route toàn chip.

| Mẫu | Dự đoán trước chạy, chưa hiệu chuẩn | Ngưỡng PASS đề xuất |
|---|---|---|
| QS dout[7][7], buf_2 gần chân | Stub15–25 µm; Cmacro0,006–0,012 pF; tải sau buf khoảng0,035–0,055 pF | Dây≤25 µm; Cmacro≤0,010 pF; C sau buf≤0,8×0,198679=0,1589432 pF; mọi tải slew SS≤0,60 ns |
| QU _16400_, clkbuf_8 trong rãnh | Chia đều Cwire: C đầu0,1006965, cuối0,1097475 pF; slew tải0,35–0,60 ns là phỏng đoán | Mỗi đoạn C≤min(0,12;0,8×limit thực), slew SS≤0,60 ns; dây mỗi đoạn≤680 µm; đủ cả11 diode cũ ở d42 |
| QC net6044, chia clock không đảo | Chia đều Cwire: khoảng0,096958/0,115016 pF; slew0,35–0,60 ns; hold chip có thể0,010–0,050 ns | C≤min(0,12;0,8×limit); slew≤0,60 ns; setup≥4,0/hold≥0,020 ns ở9 góc; có số bank5 và0 UNKNOWN |

Dự đoán QS: 0,001753+25×0,000262149=0,008306725 pF; cộng khoản via/coupling giả định0,004 thành0,012306725 nên **không hứa qua0,010**. QU/QC là phép chia C cũ, không thay RCX. Nguồn số: bảng nền mục2 và Cin mục1. Sau mỗi mẫu phải có RCX/STA9góc, antenna/DRC/disconnected0, check_placement sạch, không bộ V mới; số chỉ đo trên mẫu không thay audit toàn chip.
**PRE `soc-T051-PRE` (ước8–15 phút, trần40):** từ d29, CTS=600, hook sau36 trên manifest ứng viên, chạy tới ID STAMidPNR-3; không DRT/Magic. Dựng lại324 root/hậu duệ, chia nhánh đa tải gồm diode thực, thêm tầng nếu tải vượt mục tiêu, không ép một buffer/net. Kiểm waypoint/PG/placement/overflow và xuất audit clock mới trước/sau39.
**Dự đoán stage40 nom_tt:** setup12–14 ns, hold0,05–0,25 ns, latency rise cực đại2,8–3,2 ns, skew rise0,50–0,65 ns; chỉ là phỏng đoán từ d40, chưa là số đo. PASS nom_tt: setup≥12,0, hold≥0,050, latency≤3,197331 (=d+0,5), skew≤0,622650 (=d+0,1) ns; cả hai cạnh và skew theo đường phải được báo.
**Bắt buộc audit mới SS/FF tại checkpoint40:** xuất report đúng corner/RC ước lượng trên ODB ứng viên và baseline cùng cách, hold≥0,020/setup≥4,0 ns, từng đường resetn và bank5 không âm; max latency SS≤7,5 ns, skew không tăng quá0,10 ns so baseline cùng góc/cạnh. Dự đoán số SS/FF pre-DRT cụ thể **CHƯA KIỂM**; không lấy metric kế thừa hoặc khoảng nhánh4,5–5,462 làm nền. Stage40 TT thường không đủ.
**Cổng dừng cứng:** lỗi API/Tcl/annotation/guide, thiếu baseline/corner/đầu mút, topology/PG sai, waypoint mất/chồng, overflow>0, timeout/OOM/log chưa xong → dừng; có số vật lý trượt → FAIL, thiếu phép đo → CANNOT-VERIFY. Không nới cổng, không thử600→700 sau khi trượt, không coi ba mẫu sạch là full PASS.
Supervisor tương lai giữ flock tới process/container dừng, chờ PID tường minh, ghi started/finished/exit/OOM/RAM/C5; nguồn ro, từng tag≤40 phút, trần tổng90 phút máy cho chuỗi. Ước toàn chuỗi29–59 phút chưa gồm công viết mã, không quảng cáo3–8 phút cho cả RCX/STA/route; chi phí thật phải ghi riêng dù không có full/Magic.

## 5. Phần dư và điều kiện mở full 1

Dự báo đã hiệu chuẩn hiện tại **S=null/C=null — CHƯA KIỂM**. Kịch bản độ nhạy T049 codexA, không lỗi mới: chữa60–80% của350 slew/229 cap dữ liệu,90–100% của51 cap macro,75–100% bốn cap clock và sạch một slew clock → **70–140 S /46–98 C**. Python tính lại đúng; đây là giả thiết, không khoảng tin cậy/kết quả pre-DRT.
Ngay đầu tốt70/46 chỉ giảm281/238, còn thiếu45 slew/21 cap để đạt mức25/25 (cần326/259). H9≤60/60 cần giảm291/224, tức82,91% S/78,87% C; đích25/25 cần92,88%/91,20%. Bỏ19 ngắn thì riêng54 slew đã dùng gần hết ngân sách60, và không thể đạt25. Bỏ ba dly cũng còn ít nhất6 slew trong kịch bản không đổi các net ấy.
Ba mẫu riêng cùng sạch và không lỗi mới chỉ cho phép phép trừ337/281; CTS mới thay tên/nhánh nên phải ánh xạ theo sink/chức năng, không trừ cứng từ tên net6044. 57 net cap chuẩn>0,24 cần ít nhất ba đoạn theo mô hình0,12 chưa tính Cin; một QU toàn tải ở một phía không đại diện các cây hai phía.
**Chỉ xem xét full1** khi B1/ba mẫu/PRE đều PASS; mô hình tái hiện351/284 và độ chênh GRT→RCX, phủ324 root, mọi hậu duệ/net kề/cell mới và19 ngắn/bốn clock, không UNKNOWN; cận phần dư bảo thủ **≤60 S và≤60 C**, không bộ V mới, timing/clock qua cổng. Không dùng điểm dự báo≤60 khi cận trên còn vượt60.
Mô hình phải kiểm chéo theo nhóm, không fit ba mẫu rồi suy sạch toàn bộ; nhóm chưa có mẫu/Liberty/đường đi đủ tin cậy vẫn UNKNOWN. Chưa có cơ sở thực nghiệm để tự gán tỉ lệ chữa của nhóm đó là100%. Nếu muốn thêm mẫu theo lớp bệnh phải đăng ký trong đề trước chạy, không mở mẫu cứu khi cổng đã trượt.
Hiện **chưa đủ điều kiện full1**; giữ nguyên2 full+1 Magic. Full2 chỉ xét theo phần dư đo được và kế hoạch đóng từng lỗi; cuối vẫn0/0 chín góc cùng(a)–(d), Magic trên đúng GDS hoàn tất L54. Qua sàng lọc chỉ là căn cứ để Claude+Quân quyết, không tự động cho phép tiêu flow.

## 6. Hướng khác, hướng bỏ và xác suất

Không thêm hướng mới ngoài danh sách: chưa có dữ liệu để xếp nó cao hơn phép thử pre-DRT. Với hướng chính, số thử pre-DRT hợp lệ đến signoff **n=0**; likelihood nhị thức `p^0(1−p)^0=1`, nên P thành công chưa xác định, miền còn **0–100%**. Không lấy các lỗi công cụ T043/T045/T046 làm n thất bại vật lý, không tái dùng25%/30–50%/55–70% làm xác suất đo được.
**Bỏ cầu met5 dọc xuyên thân với PDN/OBS giữ nguyên:** P=0% **có điều kiện** nếu bắt buộc tuyến ở trong thân và không được dùng lớp vượt/đường vòng; strap cắt mọi cột nên số tuyến hợp lệ của mô hình này=0. Khả năng mọi routing3D khác: CHƯA KIỂM; không mở rộng chứng minh.
**Bỏ tăng drive đơn thuần khi Cwire giữ nguyên:** P=0% có điều kiện đóng10(e), vì ít nhất180 output cap chuẩn vẫn có Cwire>0,2 pF trước khi cộng Cin. Không áp số0 cho phương án có chia dây/reroute.
**Bỏ gating AND như thuốc chữa riêng và lặp s1/s2/K1/K2 cũ:** xác suất đóng trong hai full **CHƯA KIỂM, miền0–100%** vì không có mẫu signoff tương ứng để tính k/n; không bịa5%/10%. Căn cứ loại về quyết định ngân sách: and2_1 bị SYNTH loại, bus đầu vào còn dài; các sàng lọc cũ đã trượt, K2 đúng230 cell chưa kiểm. s1 ghép ECO/CTS là ứng viên khác cần đề riêng, số417→39 không dự báo351→0.

## 7. Đã kiểm / Chưa kiểm

**Đã kiểm:** đọc đủ tám bài T049 vòng1/2, T050-DE/BAOCAO/RASOAT và B0 hiện có; kết quả/rà T043–T046, kết quả T042/T047/T048 và lỗi K2; sổ L54,L60–L68 và L52; các flow/config, mã image/các header nêu trên. Tự parse18 checks, CSV, DEF36/42, SPEF max, snapshot, Cin/exclusion và state29/36/40; không lấy bảng tổng kết thay số thô đã nêu.
Hash tự tính: DEF42=`c372c7e3…ed4ff08f`, SPEFmax52=`475caa1e…e5571b55`; state36=`5d3d6e8870d693be3a462cb46309ade7cb2cd5abd1d8359ec0063774f8b7c039`; ODB36=`6587e8eca8e180bcfd8f7980f43ecb9f8a2fd5a40f6be6b6eb0bb5921d81d915`; L=`d8f28da5…024b311a`. Chỉ băm nhị phân, không đọc ODB bằng EDA.
Lỗi Python gặp/xử lý trong RAM: regex đầu thiếu khoảng trắng DEF; escape bus/dot gây KeyError khi nối SPEF/snapshot; một JSON là list thay vì dict. Đã sửa nhận dạng, chuẩn hóa có kiểm tên/kết nối rồi chạy lại; các số ở trên lấy từ lần assert thành công. Không sửa dữ liệu gốc/harness repo.
**Chưa kiểm:** binding/dryrun/nạp lại STA thật; Liberty SS/FF gốc/NLDM; site buf_2 và waypoint trên ứng viên; biến đổi sau38/39; mọi QS/QU/QC/PRE, CTS600/latency/skew/hold bank5; mô hình phần dư/ảnh hưởng net kề; equivalence/chức năng, DRT/RCX/STA9góc/LVS/DRC/Magic ứng viên; xác suất/giờ máy dự kiến. Không tự quét lại báo cáo Magic nhiều GB; dùng kết luận đã duyệt của d, không gọi đó là kiểm Magic mới.
Ngân sách phiên họp: **0 tag EDA,0 full,0 Magic**. Chỉ hoàn thành Vòng1; dừng tại đây.
