# T051 — Vòng 2, codexB

Ngày 2026-11-21. **KẾT QUẢ: PASS phạm vi phản biện Vòng 2 (đã đọc đủ 3/3 bài); chưa đủ căn cứ mở full 1.**
Tham chiếu: `A=AI/T051-HOP-codexA.md`, `G=AI/T051-HOP-agy.md`, `G2=AI/T051-HOP-agy2.md`; số sau dấu `:` là dòng. `R=SoC/reports/m6-l2`, `D=SoC/openlane/soc/runs/soc-25mhz-T042-d`, `M=R/soc-T050/manifest-324.json`, `L=R/soc-T043/baseline/liberty-lef.json`. S/C là số chân slew ngoài đúng 208 ngoại lệ / cap tại max_ss.

## (i) Đồng ý, có dẫn dòng

- **A:29–38, G:19–25, G2:19–29:** hook ngay sau RepairDesignPostGRT36, giữ stage37/38/39 và sửa antenna hậu-DRT; CTS600 phải khởi từ state29. `+` thực sự chèn sau bước, đã đối chiếu `sequential.py:162–164,205–206` trong `R/soc-T047/dryrun-sources.json`; đây mới là khả thi về cấu trúc, chưa phải binding chạy được.
- **G:9–13, G2:10–12, A:12–24:** phân biệt cấm SYNTH/PNR, Cin scalar/rise và trần SDC. Tự đọc L: and2_1/clkbuf_8 bị loại SYNTH, không bị loại PNR; Cin rise SS clkbuf_8/buf_8=0,004151/0,007156, buf_2/buf_1=0,001753/0,002125 pF. Không suy Cin nhỏ thành bảo đảm slew/hold.
- **A:65–69, G:63–64, G2:54:** giữ cổng toàn chip ≤60 S VÀ ≤60 C, 0 UNKNOWN. Tự nối CSV `R/soc-T042/attempt-d/violations.csv` với M: 351/284 trên324 net; nhóm dài250=296/229, ngắn19=54/0, macro51=0/51, clock4=1/4. Ba mẫu sạch chỉ trừ14/3, còn337/281 nếu không lỗi mới.

## (ii) Sai hoặc thiếu căn cứ — tự kiểm offline

- **G:10, G2:11 đúng khi tách bậc:** tự BFS snapshot `R/soc-T044-H1/runtime/d42-manifest.json.gz`, dừng tại FF/macro: 42 input trực tiếp của19 driver không thuộc324 net, nhưng4/19 có tổ tiên xa vi phạm: `_11765_`, `_11781_`, `_11796_`, `_16958_`. Ba rdata[29..31] và net524 xuất hiện ở bậc4; không được diễn giải 0/19 thành cả nón sạch.
- **G:43–46 và chính đề xuất Vòng1 mục4 của tôi:** mẫu từ d42 kiểm hậu-DRT, không kiểm được tích hợp hook mới. Tôi rút lựa chọn ấy, nhận A:47 dùng d36 và chạy lại38/39. Tự đọc DEF: `_16400_` ở36 chỉ `_36213_/X→wire1563/A`; 11 ANTENNA_51..61 chỉ có ở42. Không mang danh sách tải/diode d42 sang36.
- **G2:29,41–45:** không gọi phép GRT danh định là RCX max_ff/max_ss. Tự so state08/40: hold nom_ff=0,034301201739 và setup nom_ss=4,013816947977 ns y nguyên; log40 chỉ nom_tt. Phải đo mới ba PVT trên RC GRT được khai báo, rồi đo9 góc RCX ở mẫu; số kế thừa không được chấm PASS.
- **G:41:** nền d53 nom_ss max leaf latency không phải5,907 ns: `53-*/nom_ss_100C_1v60/clock.rpt` cho rise6,197267/fall5,365079 ns; max_ss tương ứng6,461084/5,543708. Hold max_ff=0,030384363, nom_ff=0,041751492 ns từ hai `ws.min.rpt`; không tráo góc hoặc cực trị từng nhánh với toàn cây.
- **G:13 — 39/51 vị trí vừa buf_2 chưa tái hiện cùng quy tắc neo:** CSV `R/soc-T043/macro-51-current-and-screen.csv` có51 bbox ứng viên max_ss đều rộng1,38 µm. Giữ đúng góc trái dưới rồi mở sang phải thành1,84 µm, tự giao bbox d42 được32 không giao/19 giao cell. Đổi neo có thể cải thiện; các số này chỉ là hình học d42, chưa chứng minh site legal/pin-access trên d36.
- **G2:50,63 không mâu thuẫn số57/122 của tôi/A:** tự đếm55 net data_long cap>0,24 pF cộng2 clock=57; mọi net chạm din0 là125 mang63/107, còn122 là tập liên kết hai bank đã dùng trước đó. Phải ghi phạm vi, không thay mẫu số hay coi55/57 là hiệu quả sửa đã đo.
- **G2:52–53:** cộng đúng các khoảng đã nêu cho S là(3+0+0+0+5)..(14+2+5+2+15)=**8–38**, không8–36; C=8–34 đúng. Các tỷ lệ chữa từng nhóm vẫn chưa hiệu chuẩn, nên cả8–38/8–34 lẫn G:61 khoảng20–85/18–69 chưa là cận dự báo được phép mở full.
- **G:70 và G2:58–60:** 24%/48% vẫn từ các thừa số chủ quan; chưa có mẫu pre-DRT hợp lệ để hiệu chuẩn, các khâu còn chung rủi ro hold/route. Không dùng phép nhân đó làm xác suất thực nghiệm hay căn cứ tiêu ngân sách.
- **G:42,46–48; G2:45–46:** PASS và HARD STOP đang khác ngưỡng; còn đề nghị CTS1000 cứu sau CTS600 trượt/QC SKIPPED. Chọn một cổng duy nhất, trượt hoặc UNKNOWN đều dừng; không fallback trong cùng đề và không cho QC thiếu phủ mở full.

## (iii) Chọn một kế hoạch cuối cùng và chốt bất đồng

**Chọn chuỗi A:43–61 trên bố cục d**, ghép kiểm nón xa/site/clock vắt macro của G/G2; giữ đúng16 driver logic cần xem xét và ba dly, không upsize đại trà. Tất cả dưới đây là đề xuất cho runner tương lai; phiên này không chạy tag.
1. **Offline → dry-T051:** replay2664/0 mới và P2=2563/357 mới/99 chân theo giao thức; kiểm15/45 cặp clock thiếu phủ trả UNKNOWN. Introspection đúng image: Tech.getDB, decoder/getPoint, Tcl catch, context/corner/annotation, swapMaster/khóa vị trí trên bản sao tạm; audit logic và mọi view mới trước khi trả state.
2. **soc-T051-BASE:** cho phép STA nền chỉ đọc mới trên checkpoint d39/GRT và d42/RCX, ghi corner/RC/hash/marker; đủ mọi sink/cạnh, bank5 launch/capture/resetn. Đây là phép bổ sung cần ghi rõ trong đề T051 để gỡ chặn nền của T050; thiếu số → dừng, không tạo 0 giả.
3. **soc-T051-C600:** từ d29, waypoint tắt, CTS→sau timing39 và STA3 PVT mới; chỉ PASS mới mở mẫu tiếp. Giữ state36 mới của nhánh này cho bước5. Không suy heuristic600 bảo đảm nhánh clock đi vòng macro≤600.
4. **soc-T051-QS → QU → QC:** ba tag độc lập, mỗi tag nạp lại d36 CTS1000, chèn tại hook mới rồi38/39→DRT→repair antenna hậu-DRT→RCX3 RC/STA9 góc. Không ghép ba net trong một mẫu, không phụ thuộc API route cục bộ chưa chứng minh. DRT có thể chạy cả chip, chi phí phải ghi thật.
5. **soc-T051-G40:** dùng state36 mới của C600, dựng lại manifest/clock theo sink, áp chính sách toàn chip rồi38/39 và STA3 PVT mới; kiểm waypoint/master/PG sau mỗi bước, mọi nhánh/diode/net kề/cell mới. Hiệu chuẩn GRT→RCX theo lớp bệnh; nhóm không đủ dữ liệu vẫn UNKNOWN, không suy từ ba mẫu thành sạch324 net.
Chi phí đăng ký theo A: khoảng90–150 phút cả chuỗi, không giữ trần90 phút cũ của tôi; từng tag≤40 phút, một lần/tag. Tự đọc runtime d:41+42+52+53 đã907,318 s≈15,12 phút, chưa38/39; không nhận6–8 phút cho toàn bộ mẫu có tail này (G2:34).

**Một bộ ngưỡng PASS, cũng là cổng dừng** (C tính pF; thời gian/slew tính ns; chiều dài µm). Các dự đoán là giả thuyết chưa đo, không phải khoảng tin cậy:

| Hạng mục | Dự đoán đăng ký đề xuất, CHƯA KIỂM | Ngưỡng chọn khi bất đồng |
|---|---|---|
| QS dout[7][7] | Stub15–25; Cmacro0,006–0,012; slew tải0,25–0,60 | Stub≤25, Cmacro≤0,010; phía sau≤min(0,12;0,8×limit thực); slewSS≤0,60. Chọn chặt hơn G2:36 (0,022/0,65) và cổng0,1589 cũ của tôi. |
| QU _16400_ | Đoạn550–670; C≈0,100–0,122; slew0,35–0,60 | Từng đoạn≤680 và C≤min(0,12;0,8×limit); slewSS≤0,60 mọi tải/diode thực. Không nhận G2:38 (700/0,175/0,65). |
| QC net6044 | Đoạn≤550; C0,095–0,125; slew0,40–0,60; Δlatency−0,10..+0,30 | C≤min(0,12;0,8×limit), slew≤0,60, đủ bank5/0 UNKNOWN; setup≥4,0/hold≥0,020 đủ9 góc, latency/skew so RCX cùng góc/cạnh. Không dùng Δhold≥−0,020 riêng lẻ. |
| C600/G40 TT | Setup12–14; hold0,15–0,25; latency max2,8–3,2; skew0,50–0,65 | Setup≥12,0, hold≥0,150; latency≤min(3,197331;nền GRT mới+0,50); skew từng cạnh≤nền+0,05. Siết cổng A:57 và cổng TT cũ của tôi theo G2:45. |
| C600/G40 SS/FF | Δlatency−0,20..+0,40; Δskew−0,05..+0,05 so nền cùng GRT; chưa có số tuyệt đối đã hiệu chuẩn | Setup≥4,0/hold≥0,020 cả3 góc; riêng FF hold≥0,035 và SS resetn hold≥0,30. SS max latency≤min(7,0;nền+0,50), skew≤nền+0,05; chọn7,0 thay7,5/8,0 và0,035 thay cổng GRT0,020. |

QS/QU/QC phải có0 bộ V mới toàn chip9 góc, setup≥4,0/hold≥0,020 (bác mức RCX0,015 ở G2:54), antenna/DRT DRC/disconnected=0; mọi bước placement/PG/logic đúng, overflow GRT=0. G40 chưa DRT không được tự nhận DRC/antenna hậu-DRT PASS. Cổng số trượt=FAIL; thiếu API/guide/annotation/corner/baseline hoặc timeout/OOM=CANNOT-VERIFY; đều dừng, không vá/ngưỡng mới/tag cứu.
**Bổ sung bắt buộc về PG:** G:23 dùng tên net vccd1/vssd1 và T046/run_one_net.py:355–358 tìm hai net đó. Tự kiểm snapshot/DEF36: net nguồn thực là VPWR/VGND, không có net vccd1/vssd1 (đó là tên chân macro). Phải lấy net nguồn thực, assert không null và kiểm đủ VPWR/VPB/VGND/VNB của cell mới; binding này chưa chạy tới trong T046.
**Mở full1:** chỉ xem xét khi mọi bước PASS, mô hình tái hiện351/284, phủ324 root và mọi hậu duệ/net kề/19 ngắn/4 clock/cell mới, 0 UNKNOWN, 0 bộ lỗi mới dự báo, cận phần dư bảo thủ≤60/≤60 (giảm≥291/224). Qua cổng vẫn cần kế hoạch đóng phần dư trong full2; đích≤25/≤25 cần giảm326/259, cuối cùng0/0 chín góc. Hiện phần dư hiệu chuẩn=null, không mở full từ các khoảng chủ quan; giữ d và2 full+1 Magic.

## Đã kiểm / Chưa kiểm

**Đã kiểm:** đủ ba bài và bài Vòng1 của mình; Python stdlib qua stdin chỉ đọc CSV/JSON/gzip/DEF, tự tính nhóm/ba mẫu/55+2 cap/nón xa/bbox/PG/Cin/số học phần dư; đối chiếu mã flow đã chép, state08/40 và report clock/hold/runtime gốc. Không import/chạy collector của người khác.
**Chưa kiểm:** binding/runtime, Liberty SS/FF gốc/NLDM, site/pin-access ứng viên, hiệu lực FIRM/FIXED, CTS600/STA nền bank5 mới, mọi số điện/RCX/mô hình/tương đương/DRT/LVS/Magic ứng viên và xác suất thành công. Số chưa đo giữ null/CHƯA KIỂM. Phiên này0 tag/0 full/0 Magic; không công cụ nặng, commit/push; không làm Vòng3.
Phạm vi ghi: bài này và nối AI/NOTES.md; hồ sơ TASKS/LOCK cập nhật theo quy tắc nhóm. git đầu phiên: bài đích chưa có, NOTES sạch; git sau: ?? bài đích, M NOTES, giữ nguyên phần của người khác và mọi untracked có sẵn.

HOP2-DONE
