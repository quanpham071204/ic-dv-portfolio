# T046 — ý kiến codexB, nghiên cứu sâu, 2026-11-20

Chỉ đọc dữ liệu trong repo và nguồn chính thức qua HTTPS; Python tự viết tính trong RAM. Không EDA/Docker/Magic/STA, không commit/push; chỉ ghi file này. Đây là vòng “Mỗi người trả lời”, chưa làm vòng 2.
Quy ước nguồn: `R=SoC/reports/m6-l2`, `D=SoC/openlane/soc/runs/soc-25mhz-T042-d`, `P=R/soc-T044-H1/runtime/runs/soc-T044-H1-2`; đường rút gọn tính từ gốc repo. S/C = chân slew/cap ngoài ngoại lệ; số bộ = `(corner,check,pin)`.

1. **Nguyên nhân gốc**

- **Dây và tải phân bố, cộng sai khác mô hình sửa–mô hình kiểm; chưa có bằng chứng “trần công nghệ”.** Python parse toàn bộ bảng điện, nối chân với snapshot, giải mã đoạn ROUTED/NEW trong DEF và đọc `*D_NET` trong SPEF; không lấy summary làm đầu vào đếm. Các suy luận nhân quả được ghi riêng dưới đây.
- Tại `max_ss`, S=351/108 net: **188 chân diode + 99 chân cell thường + 64 chân macro**; theo net là other 287/44, tới macro 63/63, clock 1/1. C=284/284 net: **233 output cell thường + 51 output macro**, gồm other 122/tới macro 107/từ macro 51/clock 4. Hợp hai kiểm qua chín góc là **324 net =269 H1+51 từ macro+4 clock**. [R/soc-T043/baseline/violations.csv:1; P/02-soc-t044h1baselinesta/*/h1-p2-checks.rpt]
- Driver của 108 net slew có **36 buf_8, 35 buf_6**, phần còn lại gồm a22o_4(11), a21o_4(5), nor2_2(4), nor2_1(3), o21ai_2(3), delay(3)…; 284 net cap có **170 buf_8, 30 buf_6, 51 SRAM** và 33 driver khác. Không thể giải thích cả tập bằng “chỉ cell nhỏ/yếu”. [R/soc-T044-H1/runtime/d42-manifest.json.gz, instances/nets; CSV trên]
- Tổng chiều dài đoạn dây mỗi net slew: **38,20–1.342,18 µm, trung vị 1.028,91 µm**; net cap: **107,62–1.378,62 µm, trung vị 1.096,6625 µm**. Cả hai nhóm có 1–18 tải INPUT/net, trung vị 3; tổng dây không phải chiều dài một nhánh. [D/42-soc-repairantennaspostdrt/soc_top.def, NETS; đếm độc lập]

| Net ở d42 | Driver | Tải INPUT, gồm diode | Tổng dây µm | C dây max, pF |
|---|---|---:|---:|---:|
| `_16400_` | `_36213_/X`, a221o_4 | 12, gồm 11 | 1.239,02 | 0,193091 |
| CPU `rdata[17]` | `_36966_/X`, a22o_4 | 3, gồm 1 | 1.286,465 | 0,267423 |
| CPU `rdata[26]` | `_36358_/X`, a22o_4 | 17, gồm 15 | 1.208,00 | 0,222992 |
| tensor `dout[7][7]` | bank7 macro/dout0[7] | 2, gồm 1 | 186,52 | 0,0403691 |

Nguồn bảng: DEF trên:364184,426832,427179,430972; `D/52-openroad-rcx/max/soc_top.max.spef`:1012543,1174823,1175750,1184036; driver/tải đối chiếu snapshot d42.
- `_16400_`: Cin SS=0,012852 pF, diode=0,010791; dây chiếm **93,76%**, diode **5,24%** của C dây+Cin. `rdata[26]`: Cin=0,018354, diode=0,014715; dây **92,40%**, diode **6,10%**. Đây là tổng sàng lọc scalar; tải STA rise/fall có thể khác. **Diode làm tăng số chân báo lỗi và tải, nhưng không phải toàn bộ nguyên nhân điện.** [R/soc-T043/baseline/pin-loads.csv:1; SPEF trên; O3/O6]
- 233 cap cell thường đều bị giới hạn thiết kế **0,2 pF**; slew thông thường **0,75 ns**. OpenSTA lấy giới hạn chặt hơn giữa SDC/Liberty: tăng drive strength không tự gỡ cap 0,2 pF. Các buffer mạnh vẫn kéo dây quá tải; phải giảm/chia tải. [D/42-soc-repairantennaspostdrt/soc_top.sdc:27; P/02-soc-t044h1baselinesta/max_ss_100C_1v60/h1-p2-checks.rpt:576; O2]
- 51 output macro có limit **0,02756 pF**, mỗi net chỉ kéo **một clkbuf_2**, 49 net thêm một diode; dây 107,62–186,52 µm, trung vị149,42. Ví dụ tensor bank7/dout0[7]: actual **0,0436491072 pF =1,583784768×limit**. Ngay giả định bỏ hết diode mà dây giữ nguyên, **46/51 vẫn vượt**. [report trên:722; R/soc-T043-G/d3-macro-output-pins.csv:1; O7]
- **Suy luận:** sửa theo placement/GRT chưa kiểm soát đủ RC cuối. H1 gọi `estimate_parasitics -placement`, length0 thực thành **6.335 µm**, chỉ tách 38/269 root; không hề áp trần dây300 µm ở lượt ECO này. Tài liệu xác nhận placement không dự đoán chính xác dây routed; RCX còn phụ thuộc dây lân cận. Chưa có RCX trung gian đúng d41 để quy toàn bộ lỗi cho bước antenna. [R/soc-T044-H1/source-probe2/repair_electrical_t044_h1.tcl:123; R/soc-T045/runtime/runs/soc-T045-1/04-soc-t045repair/soc-t045repair.log:37; O1/O3/O4]
- D3 cho tuyến ứng viên macro→buf_1/A dài11,485–17,305 µm, C theo TLEF+Cin khoảng0,003286–0,003728 pF. Đây **chỉ là sàng lọc**, chưa là route hợp lệ hoặc cận trên RCX; không đủ miễn 51 cap. [R/soc-T043-G/d3-notes.md:122; AI/T044-H3-DE.md:95]

2. **Vì sao ba lượt trước không đạt**

- **T043:** probe1 gãy GRT-0232 trong repair; probe2 sửa xong nhưng gãy DRT-0218 và 221 net bảo vệ đổi master/vị trí, nên chưa có điện sau sửa. [R/soc-T043/probe1/stages/03-soc-t043repairelectrical/soc-t043repairelectrical.excerpt.txt:130; probe2/repair-complete-and-drt-failure.log:1531; AI/T043-BAOCAO.md:44]
- **T044 H1:** probe1 gãy cổng101 wire bảo vệ; probe2 sập mã cổng clock, còn đánh giá offline cho thấy S 351→296 nhưng C 284→285, thêm357 bộ/99 chân, nên cải thiện tổng không thành co tập lỗi. [AI/T044-H1-BAOCAO.md:707,1828]
- **T045:** khóa315 driver tạo46 net có tải cũng bị khóa (38 root+8 child); `_16611_` có driver `_36449_/Y` và tải `max_cap102/A` cùng dont_touch, `makeRepeater` giữ phía tải rồi cố ngắt driver, gây ODB-0370; chưa có điện V1. [R/soc-T045/source/repair_electrical_t045.tcl:107; runtime/runs/soc-T045-1/04-soc-t045repair/soc-t045repair.log:291; O4]

Đối chiếu độc lập toàn chín góc, theo thứ tự TT/SS/FF trong mỗi hàng:

| RC | S d→Probe2 | C d→Probe2 |
|---|---|---|
| nom | 2/247/0 →10/231/0 | 228/229/226 →223/225/220 |
| min | 0/174/0 →0/177/0 | 116/118/114 →103/103/101 |
| max | 10/351/0 →23/296/0 | 283/284/282 →284/285/282 |

- Tập d 2664→P2 2563 bộ: giữ 2206, hết 458, mới 357=238slew+119cap; **214 bộ/74 chân cell cũ, 143 bộ/25 chân cell mới; chỉ 10 chân mới có cap**. Riêng max_ss hết 130/thêm 75 slew, hết 12/thêm 13 cap. Cùng 108 net slew; diode 188→122, cell thường 99→111, macro 64→63. [P/{02-soc-t044h1baselinesta,15-openroad-stapostpnr}/*/h1-p2-checks.rpt; hai snapshot]
- Hậu duệ `net10857`, fanout57=clkbuf_4: C dây **0,247322 pF**, riêng dây đã quá0,2; STA cap0,254588. Cũng có 15 chân cũ giữ net/terminal/wire mà C thay đổi, ví dụ net3485 **0,190543→0,204629 pF**. **Suy luận** tương tác môi trường dây phù hợp O3; chưa tách riêng coupling/ground từng đoạn. [P/14-openroad-rcx/max/soc_top.max.spef:1268303,1434915; D/52-openroad-rcx/max/soc_top.max.spef:1429493]
- Bài học chung: thử đúng cơ chế khóa/chèn/route trên một net; xét cả hậu duệ và toàn chip theo tên chân/chín góc; giữ riêng lỗi công cụ, lỗi cổng và lỗi điện. Số đếm trước reroute không chứng minh điện cuối sạch.

3. **Phương án, xếp theo khả năng tiến tới toàn bộ (e)**

Không có dữ liệu để gán phần trăm thành công. PA1 có phạm vi phủ toàn bộ lỗi; PA2 chỉ chữa một nhóm. Các con số dưới đây là **dự đoán có điều kiện**, không phải kết quả hoặc khoảng tin cậy.

**PA1 — Chia tải theo RC thực, chèn buffer chủ đích từ d42; ưu tiên nếu vẫn đuổi.**

- Lập manifest cho 324 net và hậu duệ: 269 dữ liệu, 51 macro, 4 clock; dùng cây R/C SPEF, Cin theo PVT và site cụ thể để chia đoạn. Nhắm C mỗi đoạn ≤80% limit (0,16 pF cell thường;0,022048 pF macro), kiểm slew theo Liberty; đây là dự trữ thiết kế, giữ nguyên SDC/ngưỡng chấm. Macro dùng buf_1 sát chân; cell lái các đoạn dài chọn theo tải, không mặc định buf_1.
- Dùng create/connect/disconnect **OpenDB công khai**, trong cùng context STA/router; giữ master/vị trí/hướng cell cũ, khóa placement độc lập với dont_touch. Không gọi repair_design đại trà, không khóa các chân cần nối lại. Binding và đồng bộ STA thật **chưa kiểm**, phải chặn trước mở rộng lô nếu không chứng minh được. [O5; AI/T044-H3-RASOAT-DE.md:112]
- **Điều cấm:** không cần sửa RTL/firmware/floorplan/macro/SDC/limit; thay netlist vật lý bằng buffer không đảo phải kiểm neo/parity và timing mới. Cần trình lại phạm vi T044 cũ để cho sửa đủ 324 net, kể cả clock; không tự kế thừa quyền H1 chỉ 269 net.
- **Dự đoán/tính:** nếu chữa hết 320 net không-clock và không lỗi mới: **S=351−350=1, C=284−280=4**; chữa thêm 4 clock thì 0/0. Nếu chỉ lặp hiệu quả H1 đã quan sát, vẫn 296/285. Vì vậy **0/0 là kịch bản thiết kế có điều kiện, dự báo điểm toàn lô chưa có căn cứ**; không bịa khoảng xác suất. Để riêng vượt cổng<150 đã phải hết ít nhất 202 slew/135 cap, lớn hơn hẳn lợi ích55/−1 đã đo.
- **Bài nhỏ:** ở đầu ECO duy nhất, thử `_16400_`: chia dây 1.239,02 µm bằng các buffer tại site xác định; chạy nối chân/placement/guide/route/RCX/STA, xét mọi đoạn mới và 13 chân slew+1 cap cũ. Dự đoán lý tưởng riêng net này: chip **338/283=351−13/284−1**, không thêm lỗi. Đặt thời gian kiểm cơ chế vài phút; phần signoff chín góc lâu hơn phải ghi thật, không bỏ. Gãy thì lượt đã tiêu; không thử lại miễn phí.
- **Chi phí dự toán:**1 ECO + tối đa 1 full replay manifest/signoff, khoảng 4–6 giờ máy gồm Magic mới nếu cần; dự toán chưa kiểm, tham chiếu lượt H1≈77 phút, full d≈62 phút, Magic≈108 phút. **Rủi ro lớn nhất:** chưa có binding/route đã thử cho lô này, clock skew và RC lân cận sinh lỗi mới; một net qua không bảo đảm324 net qua. Chỉ mở full sau kết quả điện cuối 0/0 đủ chín góc và các cổng còn lại qua. [AI/T044-H1-RASOAT-DE.md:351; AI/T042-BAOCAO.md:448,751]

**PA2 — Chỉ thêm 51 buf_1 sát dout0 theo D3, nếu mục tiêu là học/chữa nhóm macro.**

- Từ d42 trước filler, mỗi macro output chỉ kéo A buffer gần chân; chuyển clkbuf_2/diode/tải cũ sang X. API và khóa như PA1; không cần mở RTL/floorplan/macro/SDC/limit. Hàm Boolean dự kiến giữ, độ trễ thay đổi phải đo. [AI/T044-H3-DE.md:102; O5/O7]
- **Dự đoán:** thêm 51 buffer/net, tổng9304→9355; S≈351, C≈**233=284−51**, nếu các nhóm khác giữ nguyên và không sinh lỗi mới. Lấy hệ số C dây lớn nhất tự tính trên 51 net cũ 0,000262149 pF/µm, với đoạn mới≤25 µm: **0,002258+25×0,000262149≈0,008812 pF<0,02756**; ngoại suy này chưa là cận trên RCX mới. Riêng PA2 không đạt <150 và không đóng (e). [R/soc-T043-G/d3-macro-output-pins.csv:1; D/52-openroad-rcx/max/soc_top.max.spef; O8]
- **Bài nhỏ:** tensor bank7/dout0[7], site D3 `(2689,160;1985,600) µm`, hướngMY, đường hình học14,965 µm; thử một buffer, kiểm DPL/guide/route và C macro cùng C/slew đầu ra buffer trước khi làm 50 chân còn lại. Bài nhỏ vài phút ở đầu cùng ECO, không coi site sàng lọc là DRC đã qua. [R/soc-T043-G/d3-macro-output-pins.csv:2]
- **Chi phí/rủi ro:**1 ECO khoảng 1–2 giờ, không dành full cho riêng phương án chưa đạt (e); giờ máy là dự toán chưa kiểm. Rủi ro pin access/coupling, buffer nhỏ tự vi phạm hoặc timing xấu đi. Không ghép PA2 thành ECO thứ hai sau PA1 trong ngân sách hiện tại.

4. **Phương án “chốt trung thực”**

- Giữ T042-d, ghi **(a)–(d) có hồ sơ đạt; (e) chưa đạt 351/284**, kèm TT-only macro. Magic ngày19 đã hoàn tất/exit0, hồ sơ phân loại ghi 0 hộp ngoài macro; không dùng trạng thái “chưa kiểm” trong header cũ hoặc T046-TIEPTUC thay cập nhật cuối. Phiên này đọc log/JSON, không tự quét lại 3,3 GB hộp Magic. [AI/T042-BAOCAO.md:751; AI/T042-RASOAT-MAGIC.md:89; R/soc-T042/magic-d-20261119/magic.log:846]
- **Ngoại lệ hẹp có lý do để trình:** đúng 188 chân `diode_2/DIODE` vi phạm slew của d, tên lấy từ CSV; không miễn cả net hoặc cap. Diode chỉ có input, không output/arc timing, max_transition native1,5 ns ở nguồn TT/SS và FF CCSnoise đã tra; actual diode lớn nhất trong d≈1,247099 ns. Đây là cơ sở xem xét miễn kiểm slew của phần tử bảo vệ, không phải chứng minh mọi điện/timing trên net an toàn. [CSV trên; O6]
- Thay đổi này chỉ đổi cách ghi nhận, không đổi mạch/hàm Boolean; **khớp đầy đủ model diode của PDK ghim và mọi căn cứ signoff cho waiver còn chưa kiểm**. Sau miễn vẫn **163=351−188 chân slew chức năng và284 cap**, nên không thể ghi đạt (e). Sửa SPEC/thêm ngoại lệ **cần Quân mở điều cấm**; phiên này không sửa.
- Không có căn cứ miễn 51 output macro,4 clock cap hoặc 163 slew còn lại: có tải thật và đường dữ liệu/clock; D3 còn gợi ý sửa được. Timing dương theo mô hình hiện có không tự chứng minh an toàn chức năng ngoài giới hạn điện, nhất là macro SS/FF chưa đặc trưng. [SoC/SPEC.md:458; O2/O7]

5. **Khuyến nghị một dòng:** **Chốt T042-d với (e) chưa đạt; nếu Quân vẫn muốn đuổi, chọn PA1 và trả tiền kiểm cơ chế một net trước, không tiêu full cho một phép thử chỉ chữa nhóm 51 macro.**

Nguồn chính thức đã đọc; O1–O8 dùng cho các khẳng định cơ chế, số thiết kế lấy từ file:dòng ở trên:

- **O1:** [OpenROAD resizer, placement estimates/repair](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/README.md#L190), [Resizer.tcl:760, length0 chọn giá trị tự động](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/Resizer.tcl#L760).
- **O2:** [OpenSTA cap limit/loadCap:142](https://github.com/The-OpenROAD-Project/OpenSTA/blob/b5f3a02b33b8ae1739ace8a329fde94434711dd6/search/CheckCapacitanceLimits.cc#L142), [slew limit:245](https://github.com/The-OpenROAD-Project/OpenSTA/blob/b5f3a02b33b8ae1739ace8a329fde94434711dd6/search/CheckSlewLimits.cc#L245).
- **O3:** [OpenRCX, RC phụ thuộc môi trường dây](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rcx/README.md#L8).
- **O4:** [makeRepeater:1791–1856](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/RepairDesign.cc#L1791), [dbITerm.cpp:523, ODB-0370](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/src/db/dbITerm.cpp#L523), [OpenLane2.3.10 repair sau GRT](https://github.com/efabless/openlane2/blob/2.3.10/openlane/scripts/openroad/repair_design_postgrt.tcl#L27).
- **O5:** [OpenDB public/private API](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/README.md#L24), [db.h create/net/instance/connect](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/include/odb/db.h#L3378).
- **O6:** sky130 chính thức [diode TT](https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/main/cells/diode/sky130_fd_sc_hd__diode_2__tt_025C_1v80.lib.json), [SS](https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/main/cells/diode/sky130_fd_sc_hd__diode_2__ss_100C_1v60.lib.json), [FF CCSnoise](https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/main/cells/diode/sky130_fd_sc_hd__diode_2__ff_n40C_1v95_ccsnoise.lib.json).
- **O7:** [OpenRAM macro Liberty, bus dout0:147–151](https://github.com/VLSIDA/sky130_sram_macros/blob/main/sky130_sram_2kbyte_1rw1r_32x512_8/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib#L147).

- **O8:** sky130 [buf_1 SS, Cin](https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/main/cells/buf/sky130_fd_sc_hd__buf_1__ss_100C_1v60.lib.json), [buf_1 FF CCSnoise](https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/main/cells/buf/sky130_fd_sc_hd__buf_1__ff_n40C_1v95_ccsnoise.lib.json).

6. **Đã kiểm / Chưa kiểm**

- **Đã kiểm:** đọc toàn văn báo cáo/rà T042 (kể cả Magic mới), T043, T044-H1, T045; các bản rà H2/H3, D3, T046-TIEPTUC, L54–L63; tự parse điện 27 report chính xác của d/P2/cha T045, CSV/DEF/SPEF/snapshot và đồ thị khóa. Bốn đối chứng T043-P1/P2,T044-P1/P2 đều có 9 checks trùng byte d; cha stage07 T045 trùng tập/actual P2, **54/54 metric** trùng log cuối P2. SHA ODB d42 `0ff64527…e64cd4`, cha07 `88777821…0835` tự băm khớp snapshot.
- **Đã kiểm:** nguồn chính thức đúng OpenROAD `edf00dff…`, OpenSTA `b5f3a02…`, OpenLane2.3.10 qua HTTPS; macro upstream SHA `86563847…3ba` khớp SHA trích thư viện trong repo. Lỗi phân tích gặp: helper metric nối hậu tố corner hai lần, sửa parser rồi khớp 54/54; URL diode FF NLDM trả 404, kiểm được bản FF CCSnoise, không nhận hai bản là đã khớp PDK.
- **Chưa kiểm:** mọi thử EDA/binding/route/điện/timing/signoff của PA1/PA2, xác suất/giờ máy và dự đoán toàn lô; RCX trung gian d41; đóng góp coupling từng đoạn; an toàn waiver/silicon/equivalence vật lý, model SRAM SS/FF, PDK ngoài repo. Không chạy/import runner/analyzer có ghi file; không tự gọi số hồ sơ thành phép đo EDA mới.
