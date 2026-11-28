# T046 — phản biện vòng 2 của codexB
Ngày 2026-11-20. Đã đọc ba bản của codexA, agy, agy2; chỉ đọc báo cáo và tính Python nhẹ, không EDA/commit/push.
KẾT QUẢ: PASS về hoàn tất phản biện; tiêu chí 10(e) của T042-d vẫn CHƯA ĐẠT.
Nguồn viết tắt: `A=AI/T046-HOP-codexA.md`, `G=AI/T046-HOP-agy.md`, `G2=AI/T046-HOP-agy2.md`;
`B=SoC/reports/m6-l2/soc-T043/baseline`, `D3=SoC/reports/m6-l2/soc-T043-G/d3-notes.md`.

## (i) Đồng ý

- Đồng ý A:7–23, G:9–19, G2:5–8: cần tách dây dài, driver yếu, đầu ra macro và clock; chỉ tăng drive hoặc giảm diode không giải thích/sửa hết bài toán. Hình học hỗ trợ hướng chia dây theo tuyến thật, chưa chứng minh floorplan bất khả thi.
- Tự đếm `B/violations.csv:1`: 4.536 hàng, bỏ ngoại lệ còn 2.664 bộ qua chín góc, hợp 620 chân/324 net; max/SS có 351 slew trên 108 net và 284 cap trên 284 net. Giao hai tập là 15 chân/68 net.
- Đồng ý A:38–41, G:22–27, G2:11–13 về các điểm gãy T043–T045. H1 giảm tổng slew nhưng thêm 357 bộ/99 chân; cha07 T045 vẫn 296/285, không phải kết quả sửa ECO (`AI/T044-H1-BAOCAO.md:1877,1890`; `AI/T045-BAOCAO.md:389,395`).

## (ii) Sai hoặc thiếu căn cứ

- **G:9,14,67:** ghi nhóm dài/ngắn là 298/52 chân slew. Tự nối CSV với chiều dài `B/42-soc-repairantennaspostdrt-geometry.json:1`, ngưỡng 300 µm: đúng là **296/54**, cùng 250/19 net; nhóm ngắn gồm 46 chân cell chuẩn +8 diode. G2:6–7 đúng ở điểm này.
- **G:40:** biểu thức đã ghi cho kết quả **30–75**, không phải 15–45: `351−255−75−1+10=30`, `351−235−65−1+25=75`. Chân clock đã thuộc 271 chân trên tập giao slew/cap, nên còn phải làm rõ tập trừ để tránh đếm hai lần (`B/violations.csv:1`; G:5,19).
- **G2:21,45,57:** nhận “0/351 chân slew vượt Liberty” từ `liberty-lef.json` chưa đủ. Tôi đối chiếu đúng cell/pin/corner: chỉ **287/351** chân có thuộc tính `max_transition` trong bản trích; 64 chân SRAM còn lại thiếu thuộc tính, không được gán giới hạn của thư viện cell chuẩn (`B/liberty-lef.json:1905,1915`; mẫu `B/violations.csv:3366`).
- Chấp nhận phần số học cap của G2:21: **233 chân cell chuẩn /1.515 bộ qua chín góc** đều dưới `max_capacitance` Liberty, tỷ số lớn nhất 0,769917. Nhưng thuộc tính max không chứng minh mọi arc nằm trong miền bảng NLDM; bản trích không có bảng từng arc. Nhận định “không ngoại suy” ở G:70 và G2:46 **chưa kiểm** (`B/liberty-lef.json:1,1152`).
- **G:69–73; G2:46–49,52:** timing dương và D3 không đủ chứng minh “không ảnh hưởng chức năng” để miễn lỗi. 51 đầu ra macro hiện vẫn vượt 0,02756 pF; D3 chưa chèn buffer, chưa RCX/STA sau sửa và chính nguồn gọi phép nhân hệ số RC là tham khảo (`D3:161,171,189–191`). SRAM còn TT-only (`SoC/SPEC.md:461`).
- **G:31,37–43; G2:18,20,25,30–32:** xác suất, khoảng slack và số lỗi sau ECO đều là **suy đoán**, chưa có thử nghiệm hiệu chuẩn. Công thức `0,65C+Cin` giả định phân chia tải đúng tỷ lệ, chưa tính lại tuyến/coupling/Cin toàn cây; chỗ trống hình học không xác nhận một batch đặt/đi dây hợp lệ (`B/liberty-lef.json:2940`; `D3:189–191`).
- **G:48–50; G2:36–37:** đổi `set_max_fanout` trong RAM vẫn đổi ràng buộc của bước repair; phải ghi “cần Quân mở điều cấm SDC/ngưỡng”, dù khôi phục ở signoff (`AI/T046-HOP-DE.md:12–15`). Nới trần cap/slew của G2:19 cũng chỉ là đề xuất đổi tiêu chí, chưa giải quyết tiêu chí hiện hành (`SoC/SPEC.md:447`).
- **A:49–53:** 290 buffer và khoảng dự báo có ghi giả định đúng, nhưng chưa đủ để định cỡ ECO; binding/context và thử 3–5 phút chưa kiểm. Đặc biệt, dùng cha07 phải xử lý cả lỗi mới kế thừa so với d, không chỉ chứng minh không xấu thêm so với cha07 (`AI/T045-BAOCAO.md:395`).

## (iii) Chọn phương án của người khác

- Chọn **PA1 của codexA (A:46–53)** làm hướng nghiên cứu có điều kiện: manifest phân đoạn theo RCX, phủ dữ liệu/macro/clock, audit whitelist rõ và giữ nguyên ngưỡng. Ý tưởng đặt repeater trong hành lang của G:34/G2:29 đáng giữ; các tỷ lệ thành công của họ chưa đủ căn cứ để tiêu lượt cuối.
- Bài thử chỉ **một net `net10857` trên bản sao cha07**, như A:52: kiểm binding công khai, cờ khóa, connect/read-back và STA/router nhận topology trước. Chỉ route/RCX/STA mô hình nhỏ nếu nằm trong trần vài phút; vượt trần hoặc gãy cơ chế thì dừng, không gọi chạy cả chip là bài thử nhỏ. Thời gian và hiệu quả **chưa kiểm**.
- Guide ngắn là tiền kiểm hình học; không thay số điện cuối. Chỉ dùng suất full sau khi ECO có 0 cap và 0 slew ở đủ chín góc, chỉ loại đúng 208 ngoại lệ slew; giữ cổng timing/vật lý và kiểm lỗi mới so cả cha trực tiếp lẫn d (`A:51,53`; `AI/T044-H1-BAOCAO.md:1883–1885`; `SoC/SPEC.md:447,466`).

## (iv) Khuyến nghị sau phản biện

Tôi siết lại khuyến nghị theo A:63–69: **chốt artifact T042-d, ghi rõ (e) CHƯA ĐẠT; chưa nhận ngoại lệ mới**. Hướng đuổi tiếp chỉ còn ECO phân đoạn có manifest nếu bài một net chứng minh cơ chế; không chuyển sang miễn lỗi như G/G2 hoặc coi dưới 150/150 là đạt. Việc sửa SPEC cần Quân mở điều cấm, phiên này không sửa (`AI/T046-HOP-DE.md:12–16`; `SoC/SPEC.md:447`).

Đã kiểm: đọc ba bản vòng 1 và nguồn dẫn trên; Python chuẩn chỉ đọc CSV/JSON để đếm tập chân/net, nhóm chiều dài, thuộc tính Liberty và kiểm số học.
Chưa kiểm: mọi ECO/bài một net, binding thật, placement/route/RCX/STA/signoff mới, miền bảng NLDM từng arc và an toàn silicon; không chạy công cụ nặng, không commit/push.
HOP2-DONE
