# Đăng ký dự báo Probe 1 — soc-T044-H1-1

Cha vật lý: T042-d stage42, ODB SHA-256
`0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4`.
Comparator tham số: T043-probe2, 40/40 và length0.
Một thay đổi: module bảo vệ instance và guide P2 của mục 4 merged;
269 target, displacement225. Không thay điện H2/H3 hoặc CTS/hold.

Bảng sau sao đúng mục 5.2 của đề. Dự báo chưa phải thực đo.
Chấm từng hàng ĐÚNG/SAI/CHƯA KIỂM, độc lập với PASS/FAIL cổng.
Mọi hàng điện sau điểm gãy là CHƯA KIỂM; không thay bằng 0.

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

Giữ nguyên bảng sau chạy. Slew/cap dự báo tại max/SS là số chân,
không phải số net. Ngoại lệ chỉ slew, giao đúng 208 tên được phép;
không trừ cứng 208. Các góc khác so từng hàng nền trong đề và tên chân.
Không mở full dù Probe 1 qua cổng: phạm vi được giao dừng sau một probe.
