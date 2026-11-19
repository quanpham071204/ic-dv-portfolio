# Dự báo đăng ký ECO 1 — soc-T045-1

Cha stage07/hash trong parent-stage07.json. Chưa đo điện cha mới; không có started.
Chỉ một biến selector315; giữ margin40/40, length0, displacement225, placement parasitics, seed42/64, một repair.
Không sửa dự báo sau started. Chấm từng hàng ĐÚNG/SAI/CHƯA KIỂM riêng cổng PASS/FAIL.

### 5.2. Dự báo ECO 1 có khoảng rộng, không phải cổng chấp nhận

Các khoảng dưới đây là giả thuyết trước chạy **nếu tiền kiểm và chuỗi
đặt/route thực hiện được**, chưa phải số tính ra từ mô hình RC mới.
Probe 2 hết 458 nhưng thêm 357 bộ, nên không ngoại suy tuyến tính rằng
thêm một vòng sẽ hết lỗi. Chỉ mở thêm 46 nhánh chưa chạm51 output macro
và các clock ngoài H1; vẫn có nhóm lỗi không được phép sửa trong lượt.

| Đại lượng sau RCX/STA cuối | Khoảng dự báo ECO 1 | Cổng/ý nghĩa |
|---|---|---|
| max/SS slew / cap ngoài ngoại lệ | 180–340 / 180–310 chân | Cận dưới180 vẫn >150; lượt mua thông tin |
| nom/TT, nom/SS, nom/FF slew / cap | 0–30 / 150–260; 130–280 / 150–270; 0–10 / 150–260 | Chấm từng góc, không gộp |
| min/TT, min/SS, min/FF slew / cap | 0–15 / 50–150; 80–230 / 50–160; 0–10 / 50–150 | Chấm từng góc, không gộp |
| max/TT, max/FF slew / cap | 0–45 / 180–310; 0–10 / 180–310 | Không thay cổng không lỗi mới |
| Tập Vi, số bộ qua 9 góc | 1.600–2.800 bộ; V0 cha mới chưa đo | Tính cả retained/removed/added |
| Bộ lỗi mới trên cell cha / tên chân | 0–180 bộ / 0–70 tên | Cổng P2.3 vẫn0, dự báo dương không là quyền miễn |
| Bộ lỗi trên cell vừa sinh / tên chân | 0–180 bộ / 0–60 tên | Cổng P2.3 vẫn0 |
| Buffer mới / tổng buffer | 0–88 / 9.350–9.438 | 0 có thể là cơ chế không tác động; không gọi thành công |
| Net thuộc315 bị tách thêm | 0–72 | Không mở thêm nhóm gốc |
| Diode mới / tổng diode | 0–82 / 2.505–2.587 | Trần giữ ≤ 2.587 |
| Setupmin / holdmin chín góc | 3,8–4,8 ns / 0,005–0,060 ns | Có thể FAIL ngưỡng 4,0/0,010; phải dừng/chấm thật |
| Worst ratio slew / cap trong vùng sửa | 1,0–2,3 / 1,0–1,7 | Quan sát, không nới Liberty |
| Net bảo vệ đổi wire so cha sau DRT/cuối | 0–220, trong đó0–15 clock | Không dùng105 làm trần hoặc cam kết tính xác định |
| Cổng cell cũ/terms/guide/PDN | Dự báo0 sai khác bị cấm | Bắt buộc0, không hợp thức hóa fail |
| Antenna/routing/disconnected cuối | Dự báo0/0;0;0 | Bắt buộc checker hoàn tất và 0 |
| GRT/DRT/RCX/STA và signoff | Chưa biết hoàn tất; kỳ vọng hoàn tất nếu qua tiền kiểm | Thiếu bước giữ CHƯA KIỂM |

**Chưa biết hội tụ. Ngay kết quả tốt nhất của khoảng dự báo max/SS (180 slew,
180 cap) cũng chưa tới ngưỡng <150/<150. ECO 1 chủ yếu mua thông tin về co tập/hội tụ**,
không hứa đạt ngưỡng hay (e). Cha điện mới chưa đo; không cố định V0=2.563.
ECO 2 chưa cấp, không có dự báo/runner tag2 mặc định; muốn mở phải duyệt mới.

Sau mỗi lượt chấm nguyên từng hàng ĐÚNG/SAI/CHƯA KIỂM và tách khỏi
PASS/FAIL cổng. Kết quả tốt hơn khoảng vẫn là dự báo SAI. Lượt gãy
thì số sau điểm gãy CHƯA KIỂM; không hồi tố sửa dự báo/manifest.
