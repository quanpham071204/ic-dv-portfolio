# T046 — ý kiến codexA, vòng 1
Ngày 2026-11-20. Chỉ nghiên cứu; không chạy EDA/container, không commit/push, không sửa SPEC.
Quy ước đường dẫn tương đối gốc repo: `R=SoC/reports/m6-l2`; `B=R/soc-T043/baseline`; `P=R/soc-T044-H1/runtime/runs/soc-T044-H1-2`; `D=SoC/openlane/soc/runs/soc-25mhz-T042-d`; `E=R/soc-T045`. `:n` chỉ dòng nguồn.

## 1. Nguyên nhân gốc

**Kết luận:** tải dây dài chưa được chia đủ trên kết quả RCX cuối là vấn đề chính có bằng chứng; diode góp tải nhưng không giải thích hết; chưa cô lập được đóng góp từng bước DRT/antenna. Tôi tự parse report/DEF/SPEF bằng Python chuẩn, không chạy/import analyzer của người làm.
Tại `max_ss`, 559 chân slew thô giao đúng 208 tên ngoại lệ còn **351 chân/108 net**; cap **284 chân/284 net**. Slew gồm **188 diode + 99 chân cell thường + 64 chân macro khác**; cap gồm **233 output cell thường + 51 output macro**. Hai tập slew/cap giao 15 tên, hợp 620 chân, không phải 635 chân riêng. [B/violations.csv:1; P/02-soc-t044h1baselinesta/max_ss_100C_1v60/h1-p2-checks.rpt:1,565]

| Nhóm net, phân rời nhau | Slew: chân/net | Cap: chân/net | Tổng đoạn dây của các net cap: nhỏ nhất–lớn nhất, µm |
|---|---:|---:|---:|
| Khác, chủ yếu dữ liệu/logic | 287/44 | 122/122 | 936,28–1.378,62 |
| Tới macro | 63/63 | 107/107 | 877,50–1.310,32 |
| Từ macro | 0/0 | 51/51 | 107,62–186,52 |
| Clock | 1/1 | 4/4 | 892,14–1.352,40 |

Tôi giải mã `ROUTED/NEW`, khôi phục tọa độ `*`, cộng Manhattan theo lớp trong **DEF stage42**: khớp toàn bộ 334 net của `B/42-soc-repairantennaspostdrt-geometry.json:1`; DEF còn xác nhận 2.499 diode/9.304 buffer. Độ dài trên là tổng đoạn, không phải đường ngắn nhất driver→sink hay bằng chứng pin access.
- **Không chỉ do cell yếu/fanout lớn:** 71/108 net slew do `buf_6`/`buf_8` lái; 200/233 output cell thường lỗi cap cũng thuộc hai master đó. `rdata[26]`: `_36358_/X`, `a22o_4`, 2 tải chức năng +15 diode, dây 1.208,00 µm; `_16400_`: `_36213_/X`, `a221o_4`, 1 tải chức năng +11 diode, dây 1.239,02 µm. [D/42-soc-repairantennaspostdrt/soc_top.def:1; B/violations.csv:1; B/top-net-stages.csv:1]
- **Dây chi phối hai ví dụ:** SPEF max cho Cwire/Cpin lần lượt `0,222992/0,018354` và `0,193091/0,012852 pF`: dây chiếm **92,40%/93,76%** tổng sàng lọc; diode chỉ **6,10%/5,24%**. Tôi đọc `*D_NET` và `PIN_CAP NONE`, nối Cin SS theo chân; không đồng nhất tổng scalar này với effective load của STA. [P/01-soc-t044h1baselinercx/max/soc_top.max.spef:1; B/liberty-lef.json:1; [diode SS][diode]]
- **Nút thắt cap cụ thể:** SDC đặt `0,75 ns/0,2 pF`; **233/233** output cell thường lỗi cap bị giới hạn 0,2 pF, trong đó **180 net riêng Cwire đã >0,2 pF** (177 dữ liệu, 3 clock). OpenSTA lấy giới hạn chặt nhất: tăng drive strength không tự nâng trần SDC hay làm mất C dây. [D/42-soc-repairantennaspostdrt/soc_top.sdc:27; [OpenSTA][sta]; [SDC OpenLane][sdc]]
- **Macro là bài toán khác:** 51 `dout0` giới hạn **0,02756 pF**; 49 net có một diode, 2 không có. Ngay giả định bỏ Cin diode SS mà giữ nguyên dây, **46/51 vẫn lỗi**. Screen 51×9 cho stub + `buf_1` khoảng **0,003015–0,003641 pF**, khoảng cách bbox 10,50–16,32 µm: có lý do thử, chưa có tuyến/via hợp lệ để kết luận sửa được hoặc bất khả thi. [B/macro-51-screening.csv:1; B/liberty-lef.json:1; [Liberty SRAM][sram]]
- **Khoảng cách mô hình sửa–kiểm:** stage40 chỉ đo mới nom/TT bằng GRT, 0 cap ngoài ngoại lệ; RCX cuối cùng góc có 228 cap. T043 Probe2/H1/T045 sửa bằng placement estimate, không phải RC dây chi tiết; `length=0` thực chọn **6335 µm**, quá dài để ép chia ví dụ 1,35 mm. [AI/T043-BAOCAO.md:364; E/runtime/runs/soc-T045-1/04-soc-t045repair/soc-t045repair.log:37; [RSZ][rsz]; [parser ghim][parser]; [OpenLane post-GRT][postgrt]]
**Suy đoán có giới hạn:** sai khác RC ước lượng, tuyến thật và thay đổi sau repair khiến sửa chưa đủ; chưa có RCX riêng trước/sau antenna để chia tỷ lệ trách nhiệm. Dữ liệu không chứng minh floorplan bất khả thi. Cha stage07 có **90.461 khoảng vừa hình chữ nhật buf_1**: tôi tái tính bằng ROW DEF + bbox 118.009 instance snapshot, không đọc LEF ngoài repo; chỗ trống chưa bảo đảm nguồn/pin access. [P/07-odb-reportdisconnectedpins/soc_top.def:7; E/runtime/parent.json.gz:1; AI/T045-RASOAT-DE.md:86]

Đối chiếu tự đếm report đủ chín góc; mỗi ô là **slew ngoài ngoại lệ/cap**, T042-d → H1 Probe2 cuối:

| RC | TT | SS | FF |
|---|---|---|---|
| nom | 2/228 → 10/223 | 247/229 → 231/225 | 0/226 → 0/220 |
| min | 0/116 → 0/103 | 174/118 → 177/103 | 0/114 → 0/101 |
| max | 10/283 → 23/284 | 351/284 → 296/285 | 0/282 → 0/282 |

Nguồn: `P/{02-soc-t044h1baselinesta,15-openroad-stapostpnr}/*/h1-p2-checks.rpt:1`. Qua chín góc **2.664→2.563 bộ (góc,loại,chân)**: giữ 2.206, hết 458, mới 357/99 chân =214 bộ/74 chân cell cũ +143 bộ/25 chân cell mới. Chỉ **10/25 chân mới** có cap; không phải 25 buffer lỗi cap. Tôi tự đối chiếu tên với snapshot instance, không suy cũ/mới từ tiền tố.
SPEF `net3485` tăng **0,190543→0,204629 pF** dù terminal/hash wire giữ nguyên; vì vậy giữ wire không bảo đảm giữ tải. OpenRCX xét cả môi trường dây lân cận; quy riêng thay đổi này cho coupling nào là **chưa kiểm**. [P/01-soc-t044h1baselinercx/max/soc_top.max.spef:1; P/14-openroad-rcx/max/soc_top.max.spef:1; R/soc-T044-H1/runtime/d42-manifest.json.gz:1; P/13-soc-t044h1finalaudit/final.json.gz:1; [RCX][rcx]]

## 2. Vì sao ba lượt trước không đạt

- **T043:** Probe1 gãy GRT-0232 trong repair; Probe2 gãy DRT-0218 và 221 net bảo vệ đổi master/vị trí, nên chưa có điện cuối để đánh giá ý tưởng. [AI/T043-BAOCAO.md:12,150; AI/T043-RASOAT.md:245]
- **T044 H1:** Probe1 vướng 101 wire ngoài target đổi; Probe2 tới RCX/STA nhưng sập cổng độ phủ clock, rồi đánh giá offline còn xác nhận 357 bộ lỗi mới và 296/285, nên vẫn không đạt (e). [AI/T044-H1-BAOCAO.md:678,1048,1881]
- **T045:** khóa 315 driver trên cây có 46 instance vừa driver vừa load; tại `_16611_`, tải khóa `max_cap102/A` khiến makeRepeater giữ phía tải và ngắt driver `_36449_/Y` cũng bị khóa, gây ODB-0370; không có số ứng viên sau ECO. [E/runtime/parent.json.gz:1; E/source/repair_electrical_t045.tcl:115; E/runtime/runs/soc-T045-1/04-soc-t045repair/soc-t045repair.log:291; [makeRepeater][repeater]; [OpenDB][disconnect]]
**Bài học chung:** thử đúng đồ thị khóa/binding trên một net trước; dùng RCX/STA sau route để chấm mọi hậu duệ và tên chân mới. T045 đo mới cha07 vẫn **296/285**, tập và 54 metric bằng Probe2 sau filler: đó là đối chứng, không phải hiệu quả ECO; tôi chuẩn hóa số bằng `Decimal(str(v))` vì JSON tái dựng dùng chuỗi. [E/runtime/runs/soc-T045-1/03-soc-t045baselinesta/state_out.json:1; R/soc-T044-H1/offline-probe2/metrics-reconstructed.json:1]

## 3. Hai phương án, xếp theo khả năng đóng (e) trong ngân sách

Các số dưới là **dự báo kịch bản, chưa kiểm**, không phải khoảng tin cậy hay cam kết; thời gian máy cũng là dự đoán. Hai phương án thay thế nhau, không cộng thành hai lượt ECO.
**Hạng 1 — một ECO có manifest phân đoạn theo dây thật, phủ dữ liệu + macro + clock.** Có cơ chế tác động đủ nhóm; khả năng về 0 trong một lượt vẫn thấp (nhận định, chưa đo xác suất).
- **Làm cụ thể:** từ cha07 `88777821…0835`, chọn toàn bộ 327 net đang lỗi qua chín góc và closure buffer liên quan; lập manifest cell/site/nhóm tải theo RCX, gồm 51 stub macro và bốn net clock; dùng C dự kiến≤0,12 pF để chọn đoạn, giữ nguyên SDC/checker và giới hạn từng pin. Dùng OpenDB công khai tạo buffer không đảo, net và connect/disconnect; mở tạm cờ đúng instance/pin cần nối, phục hồi cờ, giữ nguyên master/vị trí/hướng cell cũ; không gọi resizer khi mở khóa. Đây là cơ chế mới, cần audit whitelist thay cổng khóa cũ, không phải xóa assert của T045. [[API công khai][dbapi]; [buffer][buf2]]
- **Điều cấm:** không sửa RTL/firmware/SPEC/SDC/ngưỡng/floorplan/vị trí macro; logic dự kiến tương đương qua buffer không đảo, **delay/clock skew có đổi**, chức năng vật lý và hold phải kiểm lại. Binding và đồng bộ STA/router của cách này trong binary ghim **chưa kiểm**; thiếu binding công khai thì loại, không dùng API nội bộ.
- **Quy mô sàng lọc:** trên 233 output cap của d, `Σ(ceil(Cactual/0,12)−1)=290` buffer theo giả định chia đều tải cũ (176 net hai đoạn, 57 net ba đoạn); thêm 51 stub macro và còn 40 net chỉ slew. Đây không phải số buffer chắc đủ: Cin mới, R phân bố, nhánh và vị trí legal còn thiếu. [B/violations.csv:1]
- **Dự báo bảo thủ để quyết ngân sách:** từ cha07 296/285, giả sử giải đủ macro/clock, xóa được x chân slew (0≤x≤75), y chân cap (0≤y≤13) mới tại max/SS, không sinh lỗi khác: **S=296−1−x=220–295; C=285−51−4−y=217–230**. Các tập 75/13 tự đếm từ hiệu report P2−d; không giả định một net thử đại diện toàn chip. Dự báo chưa đạt cả mốc 150/150, càng chưa có căn cứ hứa 0/0; thực tế có thể ngoài khoảng.
- **Chi phí/rủi ro:** tối đa **1 ECO +1 full xác nhận**, dự kiến 3–6 giờ máy nếu đi hết, gồm Magic đúng GDS; rủi ro lớn nhất là lỗi mới do route/RC và hold chỉ còn khoảng 30 ps. Chỉ dùng suất full khi ECO đã cho 0/0 ngoài 208 tên ở đủ chín góc và giữ các cổng vật lý/timing; dưới 150 chưa đủ. [AI/T044-H1-BAOCAO.md:1853; AI/T042-BAOCAO.md:751]
- **Bài thử nhỏ trước:** đúng **net10857**, driver `fanout57/X` clkbuf_4, 2 tải chức năng +3 diode, dây **1.349,06 µm**, Cwire **0,247322 pF**, Cactual SS **0,254588 pF**; trên bản sao cha07 thử hai buffer `buf_2`, ba đoạn, kiểm connect/read-back/STA nhận topology khi tải `fanout56` cũng thuộc tập driver. Ước tính đều tải `0,254588/3+0,001753≈0,086616 pF/đoạn` chỉ để sàng lọc. [P/07-odb-reportdisconnectedpins/soc_top.def:1; P/14-openroad-rcx/max/soc_top.max.spef:1; P/15-openroad-stapostpnr/max_ss_100C_1v60/h1-p2-checks.rpt:526; [Cin SS][buf2]]
- **Trần bài nhỏ 3–5 phút:** trước hết kiểm cơ chế khóa/kết nối/placement; bài một net cô lập giữ tọa độ/lớp/vật cản rồi route–RCX–STA phải có C≤0,12 và slew≤0,75 trên cả ba đoạn, không ODB-0370. Thời gian và kết quả **chưa kiểm**; đạt trên mô hình nhỏ không chứng minh coupling/route toàn chip. Tính mutation nhỏ vào cùng suất ECO; gãy thì dừng, không mở lượt toàn chip cứu lỗi. Khi triển khai incremental, listener phải bao mutation trong cùng context. [[GRT ghim][grt]]

**Hạng 2 — chỉ chèn buffer sát 51 output macro (H3 thu hẹp).** Có căn cứ hình học hơn, nhưng xác suất đóng toàn (e) bằng riêng phạm vi này bằng 0 trong giả định không tác động nhóm khác.
- **Làm/điều cấm:** từ d42, thêm 51 `buf_1` vào site screen đã có, macro→A là stub ngắn, X lái tải cũ; giữ nguyên macro/RTL/SDC, không mở điều cấm; hàm buffer giữ logic, delay thay đổi và chức năng sau layout **chưa kiểm**. [B/macro-51-screening.csv:1; [buf_1][buf1]]
- **Dự báo/cách tính:** nếu cả 51 stub qua RCX và không thêm lỗi, **351 slew / (284−51)=233 cap**; lý tưởng sửa thêm clock cũng chỉ **350/229**, chưa đủ (e). Chi phí **1 ECO, 0 full khuyến nghị**, khoảng 1–2 giờ; không đáng dùng lượt cuối nếu mục tiêu giữ nguyên là 0/0. [B/violations.csv:1; AI/T044-H3-RASOAT-DE.md:80]
- **Rủi ro/bài nhỏ:** thử một net `g_tensor_sram.u_tensor_ram.dout[7][7]` có Cactual 0,043649 pF; đặt một `buf_1` theo screen, kiểm đường met4→row/via, stub≤0,010 pF, output buffer≤0,081492 pF tại SS và slew≤0,75. Trần cơ chế 3–5 phút, route/timing mô hình nhỏ **chưa kiểm**; nếu cần cả chip thì không giả gọi đó là thử vài phút. Site bbox không chứng minh pin access. [B/macro-51-screening.csv:1; [buf_1 SS][buf1]]
**Không chọn thêm phương án:** H1 riêng dù lý tưởng vẫn còn **1 slew/55 cap**; giảm diode không chữa 180 net Cwire>0,2; hạ wire length toàn flow đã có đối chứng b→c: chỉ bớt 64 slew/29 cap, thêm 5.889 buffer, setup 5,356→0,235 ns. Không có cơ sở tiếp tục giảm mù hoặc nới SDC. [AI/T042-BAOCAO.md:251; B/violations.csv:1]

## 4. Phương án “chốt trung thực”

**Ngoại lệ mới đủ bằng chứng “không ảnh hưởng chức năng”: 0 chân.** Giữ đúng ngoại lệ 208 addr0/wmask0 đã có; không suy TT-only, timing dương hoặc hết ngân sách thành bằng chứng an toàn của 51 cap macro, 4 cap clock hay 163 chân slew không phải diode. Giới hạn 0,02756 pF còn là đầu mút bảng tải SRAM. [SoC/SPEC.md:447,459; [SRAM][sram]]
188 chân DIODE không có output logic, nhưng **cả 188 nằm trên 32 net cũng có chân chức năng vi phạm slew**; bỏ đếm diode còn **163 slew/284 cap**, không giải quyết rủi ro trên net. Cin diode SS 0,000981 pF cũng là tải thật. Không đề nghị ngoại lệ diode để công nhận đạt. [B/violations.csv:1; B/42-soc-repairantennaspostdrt-geometry.json:1; [diode][diode]]
Đề nghị câu ghi nhận, **cần Quân mở điều cấm sửa SPEC nếu chọn áp dụng**: “Bản giữ T042-d đạt (a)–(d) trong giới hạn mô hình đã nêu; (e) chưa đạt: max/SS còn 351 chân slew/108 net và 284 chân cap, ngoài 208 ngoại lệ slew; setupmin 4,992064 ns, holdmin 0,030384 ns. Không chứng nhận an toàn điện/silicon từ kết quả mô phỏng chức năng.” Đây là ghi trạng thái, không phải miễn lỗi; không đổi chức năng hay cấu hình thời gian. [AI/T042-BAOCAO.md:444,751; AI/T042-RASOAT-MAGIC.md:96]

## 5. Khuyến nghị một dòng

**Chốt artifact T042-d và ghi (e) chưa đạt; chỉ giữ PA1 cho nghiên cứu tiếp nếu bài một net chứng minh được cơ chế, không tiêu lượt full cuối chỉ vì tổng lỗi giảm.**

Nguồn chính thức đã mở qua mạng trong phiên này (OpenROAD ghim `edf00dff…`, OpenSTA ghim `b5f3a02…`, OpenLane 2.3.10; SkyWater/OpenRAM nhánh main chỉ đối chiếu thuộc tính, không chứng minh trùng toàn bộ PDK ghim):
[sta]: https://github.com/The-OpenROAD-Project/OpenSTA/blob/b5f3a02b33b8ae1739ace8a329fde94434711dd6/search/CheckCapacitanceLimits.cc#L130-L207
[sdc]: https://github.com/efabless/openlane2/blob/2.3.10/openlane/scripts/base.sdc#L20-L26
[rsz]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/README.md#repair-design
[parser]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/Resizer.tcl#L702-L716
[postgrt]: https://github.com/efabless/openlane2/blob/2.3.10/openlane/scripts/openroad/repair_design_postgrt.tcl#L24-L40
[repeater]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/RepairDesign.cc#L1699-L1759
[disconnect]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/src/db/dbITerm.cpp#L484-L505
[dbapi]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/include/odb/db.h#L3202-L3212
[grt]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/README.md#global-route
[rcx]: https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rcx/README.md
[diode]: https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/main/cells/diode/sky130_fd_sc_hd__diode_2__ss_100C_1v60.lib.json
[buf1]: https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/main/cells/buf/sky130_fd_sc_hd__buf_1__ss_100C_1v60.lib.json
[buf2]: https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/main/cells/buf/sky130_fd_sc_hd__buf_2__ss_100C_1v60.lib.json
[sram]: https://github.com/VLSIDA/sky130_sram_macros/blob/main/sky130_sram_2kbyte_1rw1r_32x512_8/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib

## 6. Đã kiểm / Chưa kiểm

- **Đã kiểm:** đọc đầy đủ báo cáo kết quả T042–T045 và các bản rà liên quan, gồm lịch sử/đính chính/cuối file; L54–L63, SPEC 10, đề họp/tiếp tục; Python chỉ đọc tự đếm raw checks T042 a/b/c/d, report chín góc d/P2/cha07, nhóm pin/net/master/tải, tập mới/cũ, DEF 334 net, SPEF max, đồ thị 315 driver/giao46 và site cha07; đối chiếu nguồn chính thức nêu trên. Magic 0 ngoài macro là kết quả hồ sơ đã hoàn tất, không phải phép chạy của phiên này.
- **Đã kiểm nguồn:** cha07 SHA-256 `88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835`; `B/violations.csv` SHA-256 `01598d7c41f15710b128b7103b5347a160a19bc35bf8bf17dc627b956ceeeea4`. Lỗi truy vấn đã xử lý: nhầm schema `pins`/tên net escape, so chuỗi với số trước chuẩn hóa Decimal; không sửa dữ liệu để vượt lỗi.
- **Chưa kiểm:** mọi bài một net và dự báo PA1/PA2, binding/đồng bộ context mới, route/RCX/STA/hold/chức năng/signoff ứng viên mới; phân bổ nguyên nhân theo stage, R từng nhánh/coupling cụ thể, silicon và macro SS/FF thực; binary/PDK ngoài repo và phân loại lại báo cáo Magic thô 3,28 GB. Hai URL tài liệu latest/tag không tải được đã được thay bằng nguồn raw đúng commit/tag đọc thành công; nội dung chưa xác minh vẫn không được coi đã kiểm. Không đọc file ngoài repo, không EDA/Docker/Magic/STA, không commit/push; chỉ ghi file này rồi dừng.
