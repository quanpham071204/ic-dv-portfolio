**codexA giữ phương án (iii): đóng T052 với kết luận chưa tìm được ứng viên đạt, giữ T042-d; chỉ mở thí nghiệm đo riêng khi Quân muốn tiếp tục.** Hai bên gần như thống nhất về hành động trước mắt.

**Chỗ codexB kết luận mạnh hơn bằng chứng:**

- Câu “H-B cần cải thiện cơ chế đặt buffer” nên đổi thành giả thuyết cần kiểm. Tôi tính lại đúng **35/51 stub >25 µm**, khoảng **21,447–32,447 µm**; nhưng đây là dbWire dựng từ GRT, chưa phải cận dưới bắt buộc của dây DRT. Chính codexB cũng thừa nhận DRT có thể làm ngắn lại. Chưa đủ bằng chứng để coi đổi placement là điều kiện cần. [codexB-V1:7](/home/quanpham071204/t052-fix4-R-scratch/THAOLUAN-codexB-V1.md:7), [báo cáo đóng:102](/home/quanpham071204/t052-fix4-R-scratch/T052-I5I7-DONG.md:102).
- Đề xuất đặt buffer gần chân rồi đo DRT còn thiếu phép so để phân biệt nguyên nhân: nếu đổi placement trước, kết quả mới không trả lời được DRT có cứu **B600 cũ** hay không. Muốn kết luận tác động của placement, cần đăng ký so vị trí cũ/mới với các yếu tố khác giữ nguyên. [codexB-V1:27](/home/quanpham071204/t052-fix4-R-scratch/THAOLUAN-codexB-V1.md:27).

**Điểm codexB đúng mà tôi cần bổ sung:**

- Mốc thời gian tường của bốn bước là **907,318 giây = 0,252 giờ**, tính lại khớp. Số **0,338 giờ** tôi nêu là tổng runtime các tiến trình, gồm RCX/STA chạy song song; hai số không mâu thuẫn. Nên dùng 0,252 giờ làm mốc thời gian của bốn bước nền, vẫn chưa phải ETA H-B. [codexB-V1:57](/home/quanpham071204/t052-fix4-R-scratch/THAOLUAN-codexB-V1.md:57).
- “Chỉ đo” không tự tạo thêm ngân sách; phải ghi cách tính lượt đó vào quỹ. Tôi đã thiếu yêu cầu này trong khuyến nghị vòng 1. [gates.json:916](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/reports/m6-l2/soc-T052/gates.json:916).

**Lý do giữ lập trường:** amendment sửa được thứ tự hợp đồng, nhưng chưa cung cấp coverage antenna, hiệu chuẩn hay closure vật lý. Ngược lại, các FAIL hiện tại cũng chưa chứng minh H-B chắc chắn thất bại sau DRT. Đóng kết quả âm có giới hạn là phù hợp với cả hai điều đó. [báo cáo đóng:191](/home/quanpham071204/t052-fix4-R-scratch/T052-I5I7-DONG.md:191), [gates.json:920](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/reports/m6-l2/soc-T052/gates.json:920).

**Khuyến nghị cho Quân, theo thứ tự:**

1. Chốt hồ sơ hiện tại; giữ plan, dự đoán, gates, r1/r2 và T042-d. Ghi rõ tiêu chí 10(e) vẫn chưa đạt.
2. Nếu tiếp tục học, chuẩn bị đăng ký phép đo trên B600 cũ và đối chứng: đủ 51 stub sau DRT, cap/clock sau RCX, guard annotation, phạm vi antenna, ngân sách và điều kiện dừng.
3. **Quân cần đồng ý riêng trước tag mới, full flow hoặc Magic**; amendment về hook cũng cần Quân quyết riêng. Đây là yêu cầu của hồ sơ quyết định. [báo cáo đóng:199](/home/quanpham071204/t052-fix4-R-scratch/T052-I5I7-DONG.md:199).
4. Dùng kết quả đo để chọn hướng tiếp theo; antenna SRAM thiếu model vẫn CHƯA KIỂM, kết quả thăm dò tốt không tự thành PASS T052.

Phiên này chỉ đọc và tính lại bằng Python; không tạo/sửa file hay chạy EDA.

DONE-codexA-V2