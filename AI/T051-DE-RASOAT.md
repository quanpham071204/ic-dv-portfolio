# T051 — Rà đề Vòng 3, codexB

Ngày 2026-11-21. **KẾT QUẢ: PASS trong phạm vi rà đề.** Đề phản ánh đủ tám bài T051, tiếp thu các đính chính Vòng 2 và chốt các bất đồng theo phương án chặt hơn.
Không phát hiện lỗi chặn cần sửa trong đề đã đọc. Các phép thử T051 vẫn **CHƯA KIỂM**; chưa có căn cứ mở full 1 hoặc công nhận 10(e).
Giữ T042-d: **351 slew / 284 cap tại max_ss**, ngoài đúng 208 ngoại lệ slew; quỹ **2 full + 1 Magic** chưa tiêu trong phiên rà.

## 1. Đối tượng và cách rà

- Đối tượng: `AI/T051-DE.md`, **220 dòng**, kết thúc `T051-DE: DONE`.
- SHA-256 đề khi rà: `0aeec06df4ca4c37b634c31fbeecbb6541ec36f15fe554f4d8fee4f0dc83c3df`.
- Đã đọc `AI/AGENTS.md`, `AI/T051-HOP-DE.md`, đủ `AI/T051-HOP-{codexA,codexB,agy,agy2}.md` và `AI/T051-HOP2-{codexA,codexB,agy,agy2}.md`.
- Đối chiếu thêm đề/báo cáo/rà T050, hồ sơ B0 T050, `SoC/SO-TAY-HOC.md` L54/L60–L68, flow/config d và nguồn SequentialFlow đã chép từ image ghim.
- Ký hiệu dưới đây: **DE** là đề đang rà; **A/B/G/G2** là bài Vòng 1 của codexA/codexB/agy/agy2; **A2/B2/G2v2/Z2** lần lượt là bốn bài Vòng 2. Số sau dấu `:` là dòng.
- Chỉ đọc file và chạy Python stdlib tự viết qua stdin; không import/chạy collector người làm, không Docker/OpenLane/OpenROAD/STA/Magic, không test thiết kế, commit/push.
- Chỉ tạo báo cáo rà này theo phạm vi Vòng 3; không sửa DE, các bài họp, NOTES hoặc thiết kế. Đã đọc hồ sơ/khóa nhóm; không giao thêm AI hay khởi runner.

## 2. Đối chiếu phần đồng thuận và các bất đồng

| Hạng mục | Kết quả rà và căn cứ |
|---|---|
| Một chuỗi duy nhất | **Đạt.** DE:11–15,107–145 chọn offline → dry → BASE → C600 → QS → QU → QC → G40. Khớp A2:35–41, B2:27–32 và khung G2v2:27–32; không trộn nhánh cứu của Z2:24–25. |
| Mẫu thực sự tiền-DRT | **Đạt.** DE:87,133–138 dùng d36/CTS1000, qua38/39 rồi DRT/antenna/RCX9 góc; từng mẫu độc lập. B2:15,30 đã rút d42; G2v2:11,30 đồng ý. Đề bác lựa chọn d42/local DRT còn giữ ở Z2:25, có nêu lý do và tính chi phí DRT cả chip. |
| CTS600 và cha G40 | **Đạt.** DE:86–94,130–142 bắt đầu C600 từ d29, lưu state36 mới; G40 lấy đúng state36 ấy. Không đổi config trên d36 cũ rồi nhận đã thử CTS600. Clock map theo sink/bank/CLK; kiểm cả nhánh HPWL<600 nhưng route dài. Khớp A2:14,37–41 và B2:29–31. |
| Nền clock thiếu của T050 | **Đạt.** DE:53,114,124–128 cấp rõ phép STA nền mới: GRT3 PVT trên d36/d39 và RCX9 góc trên d42. Đủ sink/cạnh/đường bank5/resetn; thiếu thì UNKNOWN và dừng. Không kế thừa cửa QC SKIPPED để mở full. Khớp A2:35, B2:28, G2v2:12,28. |
| Cổng điện mẫu | **Đạt, chọn chặt.** DE:49–50,154–157: QS stub≤25 µm/Cmacro≤0,010 pF; phía sau và QU/QC≤min(0,12;0,8×limit thực), slew SS≤0,60 ns; QU≤680 µm/đoạn. Khớp A2:45–47, B2:38–40, G2v2:36; bác mức0,018/0,022/0,16/0,175/0,65/700 của G2/Z2. |
| Cổng clock và timing | **Đạt, chọn chặt.** DE:158–166 giữ TT setup≥12/hold≥0,150; nom_ff GRT hold≥0,035; nom_ss resetn≥0,30; SS latency≤min(7;nền+0,50), Δskew≤+0,05; RCX9 góc setup≥4/hold≥0,020. Khớp A2:49–51, B2:41–44; chặt hơn G2v2:37 và Z2:31. FF0,035 được gọi đúng là chính sách GRT mới, không tráo thành max_ff RCX đã đo. |
| PASS và dừng | **Đạt.** DE:52,69–70,173–186 dùng một bộ cổng; C600 trượt thì dừng toàn chuỗi, không fallback1000/700/800/s1. CTS1000 của ba mẫu là đối chứng đã định trước, chỉ mở sau C600 PASS. Không còn PASS lỏng hơn HARD STOP ở G:42,48/G2:45–46; bất đồng với G2v2:38/Z2:24 được chốt rõ. |
| Cơ chế và binding | **Đạt ở mức đề.** DE:80–103,119–122 giữ hook sau36, bước37/38/39 và antenna hậu-DRT đúng một lần; dùng ID đã xác minh thay ordinal. Bắt dry-run API/Tcl/context/PG, xuất ODB/DEF/NL/PNL đồng bộ, bỏ parasitic/metric cũ, dựng lại GRT/guide; thiếu thì dừng. Khớp A:29–39, B:49–59 và các đính chính Vòng 2. |
| Site, nguồn, net ngắn | **Đạt.** DE:93–103 không mang diode d42 sang d36; nối VPWR/VGND thực, không dùng vccd1/vssd1 làm net; không nhận39/51 hay32/51 hốc d42 là site d36. Giữ16 driver theo whitelist và3 dly, kiểm Cin/nón xa/hold/equivalence. Khớp A2:10–12,18–22; B2:14–18,45; G2v2:10,17. Không nhận FIRM hoặc LVS thay proof giữ topology/hàm. |
| Phần dư và full | **Đạt.** DE:37–39,143–145,179–187 giữ xác suất/phần dư hiệu chuẩn=null; sửa tổng G2 thành8–38/8–34, không lấy các khoảng ấy mở full. Mô hình phải phủ324 root/hậu duệ/net kề/cell mới, tái hiện351/284,0 UNKNOWN/0 lỗi mới; **cận trên≤60/60** và có kế hoạch full2 mới trình xét full1. Khớp A2:24–26,57; B2:20–21,46; G2v2:13,32; Z2:26. |
| Chi phí và tính hợp lệ | **Đạt.** DE:69–74,191–203 giới hạn bảy tag, một lần/tag,≤40 phút/tag, tổng150 phút; có supervisor tách phiên, flock tới container dừng, C5, PID tường minh, started/finished/exit/OOM/RAM. B2:32 đã rút trần90 phút cũ. Prediction/cổng/parser/thuật toán phải khóa trước dry; kết quả prediction và verdict chấm riêng. |

Đề đã ghi rõ ở DE:56–57 rằng các ngưỡng chặt có thể loại ứng viên vẫn đạt SPEC. Đây là lựa chọn sàng lọc theo luật Vòng 3; không phải bằng chứng hướng vật lý bất khả thi và không phải lý do nới cổng sau số đo.

## 3. Tự kiểm nhẹ trên nguồn hiện có

Các gốc: `R=SoC/reports/m6-l2`, `D=SoC/openlane/soc/runs/soc-25mhz-T042-d`; đường dẫn tương đối từ gốc repo.

| Phép đối chiếu tự chạy | Kết quả |
|---|---|
| CSV `R/soc-T042/attempt-d/violations.csv` | Tách đúng corner và chỉ bỏ ngoại lệ slew: max_ss **351/284**; toàn9 góc **2664 bộ** `(corner,check,pin)`, hợp **324 net/620 chân**; danh sách ngoại lệ có **208 tên**. Không cộng số vi phạm chín góc thành số max_ss. |
| Nhóm trong `R/soc-T050/manifest-324.json` | Cộng lại dài250=296/229; ngắn19=54/0; macro51=0/51; clock4=1/4. Đây là đối chiếu manifest với CSV, không nhận là đã dựng lại toàn bộ bộ chọn ứng viên T051. |
| Ba net mẫu trong CSV max_ss | QS **0/1**, QU **13/1**, QC **1/1**. Phép trừ14/3 cho **337/281** chỉ là giả thiết ba mẫu cùng sạch, không lỗi mới; không phải số đo ứng viên. |
| Số học cổng | 351−60=**291**,284−60=**224**; về25/25 cần **326/259**. Cộng lại năm nhóm G2:52 cho slew **8–38**, không8–36. Khớp DE. |
| `D/42-*/soc_top.def`, SPECIALNETS + bbox macro trong `R/soc-T044-H1/runtime/d42-manifest.json.gz` | **42** stripe met5 đều ngang:40 x=5,28..3294,30 µm;2 x=21,04..3251,54. **12 macro bị6 stripe,4 macro bị4 stripe**. Xác nhận mô hình chướng ngại đã nêu, không kiểm mọi đường3D/via/spacing. |
| `R/soc-T043/baseline/liberty-lef.json` | `and2_1` và `clkbuf_8` có trong SYNTH exclusion, không trong PNR exclusion. Cin rise SS clkbuf_8/buf_8=**0,004151/0,007156**, buf_2/buf_1=**0,001753/0,002125 pF**. Đây là snapshot đã lưu, không là lần đọc Liberty PDK gốc mới. |
| Net ngắn và PG trong snapshot d42 | Từ19 driver của manifest, tự lấy **42 chân INPUT**: **0** net nối trực tiếp thuộc tập324; VPWR/VGND có thật, vccd1/vssd1 không có trong tập net. Kết quả4/19 nón xa được đối chiếu từ A2:10/B2:14/G:10, không nhận là đã BFS lại trong phiên này. |
| Section NETS của DEF36/42 | d36 có **0** tín hiệu `+ ROUTED`, d42 có **34484**. `_16400_` ở36 có2 terminal; ở42 có13, gồm11 diode ANTENNA_51..61. Không có cơ sở dùng fixed-route context d42 cho d36. |
| State08/29/36/39/40 | nom_ff hold **0,034301201738742536** và nom_ss setup **4,013816947976835 ns** còn nguyên qua các checkpoint. Không dùng chúng làm STA mới; đề đã chặn và yêu cầu đo bổ sung. |
| Hash checkpoint d36 | State36 **5d3d6e8870d693be3a462cb46309ade7cb2cd5abd1d8359ec0063774f8b7c039**; ODB36 **6587e8eca8e180bcfd8f7980f43ecb9f8a2fd5a40f6be6b6eb0bb5921d81d915**, đều khớp DE:110–111. Chỉ băm ODB, không nạp bằng EDA. |
| `flow_t040.py`, config-d, nguồn `sequential.py` trong `R/soc-T047/dryrun-sources.json` | Config d là CTS1000. `+` đổi mode thành append tại162–164 và chèn `i+1` tại205–206; subclass sao chép danh sách bước đã kế thừa trước áp substitution. Có căn cứ giữ antenna hậu-DRT của SoCT040, vẫn phải kiểm danh sách ID thật khi triển khai. |

Lưu ý phép đếm đã xử lý: lượt đếm `ROUTED` đầu trên toàn DEF gồm thêm2 bản ghi PG; đã giới hạn đúng section **NETS** bằng neo đầu dòng rồi mới dùng số0/34484. Không sửa file nguồn hay harness thiết kế.

Đã đối chiếu `preflight-b0.json.hashes` của T050 có đủ bốn đầu vào ghim mà DE:109 yêu cầu dùng làm chuẩn. Phiên rà chỉ băm lại checkpoint d36 nêu trên; **không nhận đã băm lại cả bốn đầu vào hoặc toàn bộ run d**. Replay P2=2563/357 mới/99 chân và15/45 clock UNKNOWN được so với hồ sơ/rà T050, không chạy lại parser27/90 report trong phiên này.

## 4. Các giới hạn vẫn phải giữ khi thực thi

1. **Ba mẫu không chứng minh đủ324 net.** DE:143–145 đã xử lý đúng:16 cổng,3 dly, cây nhiều nhánh và ba clock còn lại thiếu căn cứ thì UNKNOWN, dừng; không được fit ba mẫu rồi gán sạch hoặc mở mẫu cứu. PASS rà đề không bảo đảm mô hình cuối sẽ qua H7/H9.
2. **Các cổng clock chỉ có nghĩa khi cùng PVT/RC/cạnh và đủ phủ.** BASE phải đo mới, gồm bank5; clock metric SS/FF kế thừa, report cực trị chung và số RCX lịch sử không thay được nền GRT. Đề đã tách rõ GRT3 góc với RCX9 góc và không cho UNKNOWN PASS.
3. **Tail chưa phải mã đã kiểm.** Trước tag mẫu phải in danh sách ID thật, giữ bước DB/nguồn/filler/disconnected cần thiết và loại streamout/LVS/Magic như DE:136–138; `--to STAPostPNR` đơn độc chưa chứng minh tránh các bước cấm. Binding, PG, giữ waypoint và view đồng bộ phải được dry-run/audit theo đề, không suy từ lần rà tĩnh này.
4. **Ngân sách tương lai cần runner thực thi đúng.** Dự toán90–150 phút không phải thời gian đã đo cho T051. Trần150 phút, khóa prediction trước dry, một lần/tag và không fallback vẫn áp dụng dù ứng viên chỉ trượt ngưỡng chính sách.

Các điểm trên đã có cổng chặn trong đề; không phải yêu cầu bổ sung tag, nới ngưỡng hoặc cấp phép chạy công cụ trong phiên rà.

## 5. Đã kiểm / Chưa kiểm và phạm vi thay đổi

**Đã kiểm:** đủ tám bài T051; tính nhất quán phần đồng thuận/bất đồng, thứ tự/cha/tag/ngưỡng/phần dư/chi phí của đề; các phép đọc, đếm và hash nhẹ ghi tại mục3. Đề≤250 dòng, marker đúng; không có yêu cầu sửa RTL/SPEC/SDC/Liberty/208 ngoại lệ hoặc ghi đè d.

**Chưa kiểm:** mã/flow/runner T051 thật; binding/Tcl/STA runtime, BASE/bank5 mới; CTS600, site/pin-access/FIRM/FIXED/waypoint sau38/39/42; mọi QS/QU/QC/G40, điện/RCX/hold/collateral ứng viên; mô hình/sai số/phần dư/UNKNOWN/xác suất/giờ máy; equivalence/test chức năng/LVS/DRC/Magic ứng viên. Mọi số chưa đo tiếp tục **null — CHƯA KIỂM**.

Git đầu phiên: DE chưa được track, báo cáo rà chưa có, NOTES đã có thay đổi từ trước. Git cuối phiên: chỉ thêm `AI/T051-DE-RASOAT.md`; giữ nguyên hash DE, đủ tám bài họp, đề họp và NOTES so đầu phiên. Không dùng thay đổi có sẵn làm kết quả của mình.

Phiên rà **0 tag/0 full/0 Magic**, không commit/push. Filesystem hiện không có run T051 hoặc `R/soc-T051`; không gọi Docker để suy trạng thái container. Đề có thể được trình Claude/Quân duyệt để giao thực thi sàng lọc; **chưa mở full 1**, chưa công nhận10(e).

T051-DE-REVIEW: PASS
