# Đăng ký dự báo Probe 2 — soc-T044-H1-2

Cha: T042-d stage42, ODB SHA-256
`0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4`.
Comparator: Probe 1 `soc-T044-H1-1`. Giữ nguyên 269 target, 40/40,
length 0, displacement 225 µm, DRT seed 42, 64 iteration; một chuỗi P2.
Chỉ đổi chính sách cổng theo P2.1–P2.3; không đổi tham số điện hay chuỗi sửa.
Dự báo là giả thuyết trước chạy, không phải kết quả đo. Commit trước started.

Bảng 5.2 cũ dưới đây được giữ nguyên từng byte để chấm đủ các hàng lịch sử.
Riêng hàng “0 từng loại” vẫn là dự báo lịch sử, dự kiến SAI ở wire;
ngưỡng wire=0 đã được P2.1 thay thế, không dùng nó để chặn Probe 2.
Các ngưỡng khác giữ nguyên. Cột “mở full” chỉ là điều kiện nghiên cứu;
không cấp quyền full tự động dù Probe 2 qua tất cả cổng.

| Đại lượng, thời điểm chấm | Điểm/khoảng dự báo Probe 1 | Ngưỡng chấp nhận để mở full |
|---|---|---|
| DRT/GRT/RCX/STA sau sửa | Chuỗi hoàn tất, 0 lỗi công cụ | Hoàn tất thật; không lỗi GRT/DRT/DPL/RCX/STA |
| Cell cũ resize/move/flip; phạm vi/clock/wire/guide | 0 từng loại | 0 ở mọi mốc; status/cờ gốc khớp sau phục hồi |
| H1 slew max/SS sau RCX cuối | 315–346 chân (nền350) | ≤346; cải thiện nhiều hơn khoảng vẫn có thể qua cổng |
| H1 cap max/SS sau RCX cuối | 207–226 chân (nền229) | ≤226 |
| Toàn chip max/SS nếu nhóm H3 giữ lỗi cũ | 316–347 slew, 262–281 cap | ≤347 slew, ≤281 cap, không chân lỗi mới ngoài tập lỗi cha |
| Mỗi góc khác: toàn chip/target sau RCX | Không vượt từng hàng nền mục1 | Không góc nào xấu thêm; chấm riêng tên chân, không chỉ tổng |
| Net target gốc được tách chèn đệm | Điểm36; khoảng18–72/269 | 1–72; báo thêm số target đổi kết nối theo định nghĩa riêng |
| Buffer mới/tổng DB cuối, không inverter | Điểm+44/9.348; khoảng+22..88 / 9.326..9.392 | Tăng1..88, toàn bộ do cell mới, 0 resize cell cũ |
| Diode cuối/tăng do antenna | 2.499–2.587 / 0–88 | Không xóa/resize diode cũ; tổng≤2.587, khai mỗi vòng |
| Setupmin chín góc sau RCX | 4,0–5,5 ns | ≥4,0 ns và 0 path âm mỗi góc |
| Holdmin chín góc sau RCX | 0,010–0,060 ns | ≥0,010 ns và 0 path âm mỗi góc |
| Worst ratio H1 slew/cap, chín góc | ≤1,66282 / ≤1,43098 | Không vượt các giá trị này, không lỗi mới ở cell mới |
| Worst ratio cap toàn chip | ≤1,5837808417997097 | Không vượt nền; còn macro H3 không là ngoại lệ cap |
| Antenna, routing DRC, disconnected pins | 0 net/0 pin; 0; 0 | Bắt buộc 0 trên dây cuối |
| KLayout/LVS/Magic trên ứng viên | Dự báo full: 0/khớp/0 ngoài macro | Chưa chạy ở probe thì CHƯA KIỂM, không tự điền0 |

Dự báo bổ sung cho Probe 2, đo sau DRT chính và sau audit cuối:

| Đại lượng | Dự báo số | Cổng chấp nhận |
|---|---|---|
| Net bảo vệ đổi wire tại post-drt | **101 net**, gồm **5 clock + 96 không-clock** | Ghi đủ tên/cờ clock/hash trước-sau; so số lượng và tập tên với Probe 1. Khác 101 chỉ làm dự báo SAI, không tự gây FAIL. |
| Net bảo vệ đổi wire cuối sau antenna/filler | **101 net**, gồm **5 clock + 96 không-clock** | Tiếp tục ghi nhận từng mốc, không bỏ các cổng hình học khác. |
| Chân vi phạm slew/cap mới qua chín góc | **0 chân**, **0 bộ (corner, check, pin)** trên net bảo vệ/cell cũ; **0** trên cell mới | So tên chân riêng từng góc/check với d42; tổng giảm vẫn FAIL nếu có chân lỗi mới. Chỉ miễn đúng 208 tên slew; cap không miễn. |
| Năm net clock đổi wire ở Probe 1 | **0 bộ (corner, check, pin)** có actual tăng hoặc limit đổi | Mọi chân có kiểm slew/cap, kể cả MET, phải có cùng tên/limit và actual ≤d42; không thay thiếu dữ liệu bằng 0. |
| Cell cũ; terms/ports/guide/PDN và cờ gốc | **0 thay đổi** ngoài khóa status/cờ tạm đã khai | Cổng cứng như Probe 1; khôi phục đúng trạng thái từng cell. |

Dự báo đúng 101 có cơ sở từ kết quả Probe 1 và seed 42 cố định, không là
bảo đảm DRT xác định tuyệt đối. Không có căn cứ số để đăng ký “khác 101”.
Giữ dự báo điện 315–346/207–226 của bảng cũ: Probe 1 chưa có RCX/STA cuối
để sửa các khoảng này. Chấm dự báo ĐÚNG/SAI/CHƯA KIỂM riêng với PASS/FAIL.

P2.3 chạy sau antenna, audit cuối sau filler, RCX mới ba RC và STA chín góc:
setupmin ≥4,0 ns, holdmin ≥0,010 ns, 0 path âm ở mỗi góc; không chân
lỗi mới; năm clock so từng chân với d42. Thêm báo cáo chỉ đọc ở chính hai
bước STA sẵn có để lấy cả chân MET ở clock, không thêm repair/route/STA.
B3 chỉ miễn delta diode sinh có đăng ký trong antenna; giữ năm điều kiện
đã quyết, tổng diode ≤2.587 và buffer phải có seed/delta ≤225 µm.

Dừng ngay khi cổng cứng lỗi; mọi hàng sau điểm gãy CHƯA KIỂM. KLayout,
LVS, Magic trên ứng viên không chạy trong Probe 2. Không Probe 3/full/H2/H3.
