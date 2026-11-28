# T051 — Vòng 2, codexA

Ngày 2026-11-21. **KẾT QUẢ: hoàn tất đối chiếu 3/3; chưa đủ căn cứ mở full 1.** Chỉ đọc file/Python stdlib trong RAM; không Docker/OpenLane/OpenROAD/Magic/test thiết kế, không commit/push.
Đã đọc đủ `AI/T051-HOP-{codexB,agy,agy2}.md`; ký hiệu **B/G/Z:N** lần lượt là dòng N của ba file ấy; A là bản Vòng1 của codexA. `R=SoC/reports/m6-l2`, `D=SoC/openlane/soc/runs/soc-25mhz-T042-d`; S/C là chân slew ngoài đúng 208 ngoại lệ / cap tại max_ss, không phải số net.

## (i) Đồng ý, có tự kiểm

- **B:31,40–44; G:19–22; Z:19–20,29:** nền 351/284, 324 net; nhóm dài/ngắn/macro/clock là 250/19/51/4 net, mang 296/229, 54/0, 0/51, 1/4 S/C. Tự cộng CSV và manifest T050 khớp. Metric `nom_ff hold=0,034301201739` và `nom_ss setup=4,013816947977` không đổi từ state08 qua36 tới40; log40 chỉ có nom_tt. Phải đo lại SS/FF, không lấy metric kế thừa làm PASS.

- **G:10; Z:11; B:15–16:** tự duyệt snapshot `R/soc-T044-H1/runtime/d42-manifest.json.gz`: 0/19 net ngắn có đầu vào driver thuộc 324 net, nhưng 4/19 có tổ tiên xa: `_11765_`, `_11781_`, `_11796_`, `_16958_`. Vì vậy rút hướng mặc định chữa upstream của cả19; whitelist16 driver, giữ3 dly rồi thử buffer sau output, đo lại hold và Cin upstream.

- **B:26,58–59; G:12–13:** ưu tiên clkbuf_8/buf_2 có căn cứ Cin, nhưng site D3 cho buf_1 không chứng minh buf_2 vừa; FIRM/FIXED không thay kiểm site và hậu kiểm38/39. LVS với netlist PNR cần thêm audit tương đương topology/hàm, không tự chứng minh netlist sửa khớp chức năng gốc.

- **G:31–32; Z:42:** tự tính từ bbox chân snapshot được HPWL `clknet_5_17_0_clk=479,1975 µm`, nhỏ hơn600; CTS600 không bảo đảm chữa nhánh vòng macro. Theo dõi clock bằng sink/bank/CLK, không giữ cứng tên net/buffer sau CTS mới.

## (ii) Sai / thiếu căn cứ và đính chính

- **G:23 nối nguồn SAI theo snapshot:** net cấp cell là **VPWR/VGND**; `vccd1/vssd1` không tồn tại trong tập net snapshot, là tên chân macro. Đoạn `R/soc-T046/source/run_one_net.py:355–358` cũng tìm sai hai net này; đúng cảnh báo **B:57**. Phải tìm nguồn thực, assert khác null, audit đủ VPWR/VPB/VGND/VNB; đây là lỗi mã tiềm ẩn, chưa quan sát runtime chạy tới đó.

- **Z:34 gọi DRT “cục bộ” từ d36 thiếu context:** tự parse DEF36 có **0** bản ghi tín hiệu `+ ROUTED`, so DEF42 có34.484. `fixed_route_context()` T046 chỉ khóa dây đã ROUTED; không thể lấy dây lân cận hoàn chỉnh từ d36 như d42. **B:66/G:43** thử trên d42 hợp lý cho cơ chế hậu-DRT, nhưng không kiểm hook tiền-DRT. Chọn mẫu từ d36 đi qua38/39 và DRT thật; ghi rõ có thể route toàn chip, không hứa6–8 phút.

- **B:85 và Z:50 đều đúng, khác mẫu số:** tự lọc CSV được **55/229** net cap thuộc data_long có Cactual>0,24 pF; tính cả4 clock là **57/233**. Tổng repeater lý tưởng lần lượt284/290, bỏ Cin/vị trí. Không coi 55 và57 là lỗi nhau; không ép một buffer/net hoặc suy mọi net nặng cần đúng hai buffer.

- **Z:52–53 sai cộng cận slew:** `(3–14)+(0–2)+(0–5)+(0–2)+(5–15)` là **8–38**, không phải8–36; cap8–34 đúng. Mức giảm tương ứng313–343 S/250–276 C. Các tỷ lệ chữa và collateral chưa đo nên ngay khoảng đã sửa vẫn chưa là mô hình hiệu chuẩn. **G:56–64** cộng đúng20–85/18–69, nhưng cận85/69 trượt60/60; điểm giữa thấp không mở được full.

- **G:68–72; Z:58–60:** nhân các Pi chủ quan không tạo hiệu chuẩn; chưa có số thử tiền-DRT hợp lệ để suy24%/48% hoặc giả thiết độc lập. Giữ xác suất thành công và phần dư đã hiệu chuẩn **null — CHƯA KIỂM**. Giữ70–140/46–98 của A/B làm kịch bản độ nhạy, không phải khoảng tin cậy hoặc số đo ứng viên.

- **G:42,46–48; Z:45–46:** không ghép nhánh PASS với ngưỡng dừng lỏng hơn, không tự thử CTS1000 hay s1 sau khi600 trượt; QC bị SKIPPED vẫn thiếu phủ clock, chặn full. Các nhánh dự phòng cần đề riêng. Tương tự, 42 strap chỉ loại mô hình cầu dọc xuyên thân với PDN/OBS giữ nguyên; không suy thành chứng minh mọi đường3D bất khả thi (**B:12,93**, G:75/Z:62).

## (iii) Chọn đúng một kế hoạch cuối: pre-DRT trên d, CTS600 tách riêng trước

Ghép **khung đo/cổng B:64–88**, **phép tách CTS của G:39–47** và mẫu tiền-DRT của A; dùng clkbuf_8 trong rãnh, buf_2 sát dout0, whitelist16 cổng + buffer sau3 dly. Không đổi RTL/SPEC/SDC/Liberty/208 tên; không ghép s1. Tất cả dưới đây là đề xuất cho runner sau họp, chưa chạy.
Hook kế thừa SoCT040, `Substitutions={"+OpenROAD.RepairDesignPostGRT": InsertChannelWaypoints}` (**B:49–55/G:23**); giữ antenna hậu-DRT. Trả ODB/DEF/NL/PNL đồng bộ, bỏ SPEF/SDF/metric cũ sau mutation, nạp lại context/SDC/propagated clock và dựng GRT/guide mới; chọn bước bằng ID vì ordinal dịch sau chèn.

1. **Offline → dry-T051 → nền có mục tiêu**: replay d→d2664/0 mới, d→P2 mới357/99 chân; nhánh thiếu clock phải trả UNKNOWN. Sau đó introspection/Tcl catch/PG/decoder/nạp lại context trong image ghim, kiểm đủ ba kiểu đầu mút. Đề T051 phải cấp rõ phép STA nền mới chỉ đọc trên d36/39 và d42, bank5 + mọi sink/cạnh/đường launch-capture-resetn; d42 dùng RCX đủ9 góc. Thiếu nền thì dừng, không hợp thức hóa bằng SKIPPED.

2. **soc-T051-C600**: từ **d29**, `--from OpenROAD.CTS` tới ID STA sau timing39, waypoint tắt; lưu state36 mới. Đo mới TT/SS/FF với RC GRT nom, cùng phép đo trên nền; gắn nhãn ESTIMATE, không gọi là signoff9 góc hoặc max_ff RCX. Dự đoán chưa kiểm: TT setup12–14 ns, hold0,18–0,26 ns, rise max latency2,8–3,2 ns, rise skew0,50–0,65 ns; khoảng dự đoán có thể trượt cổng, không phải cam kết PASS.

3. **soc-T051-QS → QU → QC**: chỉ khi C600 PASS; mỗi mẫu độc lập đọc lại **d36/CTS1000**, chèn đúng một root rồi chạy38/39→DRT→antenna hậu-DRT→RCX3RC/STA9góc; dừng trước streamout/LVS/Magic. Đây là ba phép cô lập topology, không lấy mẫu trước làm cha; manifest dựng từ state36 thực: `_16400_` có2 terminal/0 diode, d42 có13/11. Kiểm thêm mọi diode do38/42 sinh ra.

4. **soc-T051-G40**: khi ba mẫu PASS, từ **state36 mới của C600**, dựng lại ánh xạ theo sink/chức năng và áp quy tắc toàn bộ nhóm tới STA sau39. Chia tải theo nhánh/diode, thêm tầng khi từng đoạn vượt mục tiêu; kiểm đủ19 ngắn,4 clock, net mới/net kề và waypoint sau38/39. Hiệu chuẩn GRT→RCX theo lớp/tải/kiểu cây; ba mẫu không đủ đại diện nhóm nào thì nhóm đó UNKNOWN, dừng, không tự thêm mẫu cứu.

**Ngưỡng được chọn trước started; bất đồng đều ghi rõ:**

- **QS:** stub≤25 µm, Cmacro≤0,010 pF; chọn chặt hơn **Z:36** (0,022). Sau buf_2 dùng C≤min(0,12;0,8×limit thực)=0,12 pF, chặt hơn **B:70/G:44** (0,1589432). Mọi tải slew SS≤0,60 ns, chặt hơn Z0,65. Dự đoán Cmacro0,006–0,010 pF là chưa kiểm; phép `0,001753+25×0,000262149=0,008306725` chưa tính via/coupling mới nên không bảo đảm qua.

- **QU/QC:** mọi đoạn C≤min(0,12 pF;0,8×limit driver), slew SS≤0,60 ns; QU dây mỗi đoạn≤680 µm. Chọn chặt hơn **Z:38–40** (0,175/0,65/700). Dự đoán QU0,100697/0,109748 pF, QC khoảng0,095–0,125 pF chỉ là chia C cũ; phải đo cả hai phía, diode và driver upstream.

- **C600/G40:** TT setup≥12,0 ns/hold≥0,150 ns; TT rise max latency≤3,197331 ns. Cả3 góc mới setup≥4,0/hold≥0,020 ns; thêm **nom_ff hold≥0,035 ns là ngưỡng chính sách mới**, không gọi nó là `max_ff GRT` của Z:45. SS resetn hold≥0,30 ns; max leaf latency SS≤min(7,0 ns,nền cùng GRT+0,50 ns); leaf skew rise/fall≤nền cùng góc/cạnh+0,05 ns. Đây là lựa chọn chặt hơn B/G về TT hold, SS latency và delta skew; không trộn skew metric có CRPR với max−min latency lá.

- **QS/QU/QC RCX:** setup≥4,0/hold≥0,020 ns đủ9 góc, QC có đủ bank5/clock/latency/skew so nền RCX cùng góc và biên SS/delta skew như trên. Không nhận riêng Δhold≥−0,020 của Z:40 nếu hold tuyệt đối trượt. Chung: placement/PG/parity/topology đúng, overflow0; sau route antenna/DRT DRC/disconnected0, **0 bộ `(corner,check,pin)` mới**, kể cả cell/diode/net kề. Số trượt→FAIL; thiếu API/Tcl/guide/annotation/baseline/corner, OOM/timeout→CANNOT-VERIFY; cả hai đều dừng chuỗi.

- **Chi phí:** dự toán90–150 phút cả chuỗi, mỗi tag≤40 phút, trần tổng150 phút; không áp trần90 phút của B:79 cho ba mẫu có DRT toàn chip. Đăng ký hash/dự đoán/cổng trước started, tag mỗi tên một lần, nguồn read-only, supervisor/flock/C5/exit/OOM/RAM và wait theo PID. Không nới ngưỡng hay đổi state khi trượt.

## (iv) Quyết định ngân sách và phạm vi đã kiểm

**Chỉ xét full1** khi toàn chuỗi PASS và mô hình tái hiện351/284, phủ324 root/hậu duệ/net kề/cell mới, **0 UNKNOWN**, 0 bộ lỗi mới dự báo, **cận trên phần dư≤60 S VÀ≤60 C**; phải giảm≥291/224. Mức≤25/≤25 cần giảm326/259, vẫn phải có kế hoạch sửa từng lỗi cho full2; qua60/60 không chứng minh lượt cuối đủ. Hiện chưa có mô hình/mẫu nên **giữ T042-d, 10(e) chưa đạt351/284; quỹ2 full+1 Magic nguyên vẹn**.

**Đã kiểm ở vòng này:** đọc đủ ba bài; Python chỉ đọc CSV/manifest/snapshot, truy cone ngắn, kiểm nguồn, đếm ROUTED/terminal DEF36/42, HPWL pin clock, đối chiếu metric08/36/40/log40, số học phần dư/ngưỡng; đọc mã helper và L54/L60–L68. Lỗi parser ban đầu bỏ thụt dòng trước `-` trong DEF; đã sửa regex và assert tên net trước khi nhận số. Chỉ ghi bài này, nối NOTES và cập nhật hồ sơ việc/khóa; không sửa bài của người khác hay thiết kế.

**Chưa kiểm:** runtime binding/helper/flow T051, site buf_2 trên ứng viên, CTS600/STA nền mới/bank5, pin-access, độ giữ waypoint, RCX/điện/hold/collateral, equivalence/LVS/DRC/Magic/chức năng ứng viên, xác suất và thời gian thật. Ngân sách phiên họp0 tag/0 full/0 Magic. **Dừng ở Vòng2, chưa viết T051-DE (Vòng3).**

HOP2-DONE
