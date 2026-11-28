# T047 HỌP: làm lại bố cục để dây ngắn, giải quyết slew/cap (tiêu chí 10e) — đề chung cho bốn AI

Ngày 2026-11-20. Quân triệu tập; Claude điều phối và duyệt cuối. Dự: codexA, codexB, agy, agy2. Họp bằng file, hai vòng như T046.
Chế độ nghiên cứu sâu, mức suy luận cao nhất; mỗi khẳng định kỹ thuật có nguồn (file:dòng hoặc tài liệu chính thức) hoặc ghi "suy đoán".

## Bài toán và vì sao đổi hướng
T042-d đạt 10 (a)–(d), chỉ còn (e): 351 slew + 284 cap ở `max_ss`. Họp T046 kết luận gốc là bố cục: 16 macro SRAM (mỗi khối 683,10 × 416,54 µm) chặn kim loại,
250 net dữ liệu đi vòng chữ U dài 0,8–1,4 mm (gấp 2,4–2,6 lần HPWL), dây chiếm 92–94% tải; vá bằng buffer (T042-c, T044, T045) không đủ.
Quân quyết định: **làm lại từ đầu phần vật lý, được phép vi phạm các điều cấm bố cục, nhưng chip phải giữ nguyên chức năng.**

## Được phép đổi (đã mở)
Vị trí/hướng macro, floorplan, tỷ lệ lấp đầy và kích thước die, lưới nguồn (PDN), halo, pin placement, mọi cấu hình OpenLane/OpenROAD
(placement, routing layers/giới hạn, repair, CTS), tách tầng, ràng buộc vị trí cell. Bài T041 (macro xếp vòng, dây dài hơn 9%) là phản chứng đã có: đọc nó, đừng lặp lại.

## KHÔNG được đổi (vẫn cấm)
- RTL: `SoC/rtl/nna*.sv`, `SoC/rtl/soc/`, firmware, mô hình. Nếu một AI cho rằng đổi RTL là cần thiết, ghi riêng "cần Quân mở" kèm bằng chứng tương đương; không tính vào phương án chính.
- `SoC/rtl/third_party/picorv32.v`.
- `SoC/SPEC.md` và trần SDC (`set_max_capacitance 0.2`, `set_max_transition 0.75`): đổi trần là đổi tiêu chí, không phải sửa thiết kế.
- Số liệu chức năng: 25 MHz, MNIST như cũ.

## Giữ nguyên chức năng nghĩa là
`make check lint`, `make soc-test`, `make soc-mnist SOC_IMAGES=100 SOC_CIMAGES=2` vẫn đạt (RTL không đổi nên chủ yếu kiểm số macro/kết nối không đổi);
LVS khớp netlist; số macro, tên instance, địa chỉ bộ nhớ không đổi. Bố cục mới phải đạt lại (a) KLayout DRC 0 và Magic ngoài macro 0, (b) LVS, (c) setup/hold ≥ 0 ở 9 góc, (d) antenna 0,
rồi mới tính (e).

## Ngân sách (cứng)
- **Tối đa 2 lượt flow đầy đủ** (OpenLane từ đầu tới signoff, vài giờ mỗi lượt) + **1 lượt Magic** cho bản tốt nhất. Một flow tại một thời điểm trên laptop (25 GB RAM + 16 GB swap).
- Bản dự phòng: **T042-d giữ nguyên, không ghi đè** (hash GDS `074a4230…`). Nếu cả hai lượt đều không tốt hơn, chốt T042-d.
- Được thêm **sàng lọc rẻ KHÔNG tính ngân sách** (chỉ chạy tới global placement hoặc floorplan, đo độ dài net vòng macro), với điều kiện: script đã chạy khô một bước chỉ-đọc
  trong cùng image trước khi tiêu tag (L64: API đọc từ `dir()` của binding ghim, không từ trí nhớ), mỗi tag một lần, đã đăng ký dự đoán số trước khi chạy.

## Mỗi người trả lời đúng khuôn này (tiếng Việt, dưới 130 dòng)
1. **Bố cục hiện tại** (từ báo cáo, không từ trí nhớ): tọa độ 16 macro, die, lấp đầy, hàng rãnh; net nào đi vòng và vì sao. Đối chiếu T041 và các lượt cũ đã đổi gì, vì sao dây không ngắn.
2. **Tối đa 2 sơ đồ bố cục/cấu hình** (xếp hạng theo xác suất): cụ thể đổi file nào, tham số nào (tọa độ macro, `FP_*`, `PL_*`, `GRT_*`, PDN, die, utilization), dự báo
   độ dài và số net vòng macro (số kèm cách tính từ dữ liệu), dự báo slew/cap `max_ss`, rủi ro mất (a)–(d) (đặc biệt setup 4,99 ns, hold 0,03 ns, antenna, DRC quanh macro), thời gian máy.
3. **Sàng lọc rẻ** cho mỗi sơ đồ: chạy gì (tới bước nào), đo gì, đăng ký dự báo, ngưỡng "đáng chạy flow đầy đủ" (ví dụ: net > 600 µm giảm từ 250 xuống bao nhiêu).
4. **Kế hoạch dùng 2 lượt flow:** lượt 1 chạy gì, lượt 2 chạy gì dựa vào kết quả lượt 1; khi nào dừng sớm.
5. **Điều kiện chốt:** nếu 2 lượt vẫn không tới (e) thì ngoại lệ nào ghi SPEC (như T046).
6. **Khuyến nghị một dòng** và danh sách Đã kiểm / Chưa kiểm.

## Vòng 2 (phản biện)
Đọc ba file `AI/T047-HOP-<tên>.md` của người khác; ghi `AI/T047-HOP2-<tên>.md` dưới 60 dòng: (i) đồng ý, (ii) sai/thiếu căn cứ (trích dòng, kiểm số bằng Python chỉ đọc),
(iii) sơ đồ nào của người khác bạn chọn, (iv) có đổi khuyến nghị không. Cuối file một dòng `HOP2-DONE`.

## Ràng buộc chung
Chỉ đọc báo cáo trong repo và viết ý kiến; KHÔNG chạy docker/openlane/magic, KHÔNG commit/push, KHÔNG ghi khóa/token. Mọi dự đoán gọi là dự đoán; không báo "đạt" khi chưa chạy.
