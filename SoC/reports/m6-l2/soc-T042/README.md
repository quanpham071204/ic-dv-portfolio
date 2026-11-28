# T042 — báo cáo chọn lọc cuối

**KẾT QUẢ: KHÔNG ĐẠT. Đã dùng đủ 4/4 lượt, dừng, không mở lượt thứ năm.**
Chọn d làm bản bàn giao; c còn giữ như phương án ít lỗi điện hơn.
D còn 351 chân slew ngoài ngoại lệ và 284 cap ở góc xấu nhất.

| Lượt (cha) | Slew ngoài ngoại lệ max | Cap max | Setupmin ns | Holdmin ns | Diode | Buffer |
|---|---:|---:|---:|---:|---:|---:|
| T040 | 1143 | 560 | 7,018002378 | 0,024446668 | 2437 | 6599 |
| a (T040) | 596 | 377 | 6.917584923 | 0.035065729 | 1843 | 7337 |
| b (a) | 393 | 298 | 5.356316431 | 0.024774405 | 2640 | 9293 |
| c (b) | 329 | 269 | 0.234535953 | 0.012309709 | 2641 | 15182 |
| d (b) | 351 | 284 | 4.992063793 | 0.030384363 | 2499 | 9304 |

selected.json trỏ đúng summary/GDS fingerprint của d; selected-config.json
trùng byte input d. comparison-corners.csv giữ đủ T040 và a/b/c/d × chín
góc; selected-corners.csv là chín góc d. Không trộn signoff giữa các lượt.

D giữ (b)–(d): setupmin +4,99206379252862 ns, holdmin
+0,030384362552664818 ns, 0 path vi phạm ở chín góc; antenna 0 net/0 pin,
routing DRC 0, LVS khớp duy nhất/0 khác biệt. KLayout 249 rule/0 item,
1325,190 s. (a) chưa đủ Magic trên chính GDS này; không lấy 06L thay thế.
(e) không đạt; 208 ngoại lệ chỉ áp dụng slew đúng tên addr0/wmask0,
cap không được miễn. Macro chỉ có TT dùng lại ở ss/ff; KLayout loại năm
rule SRAM theo SPEC; Magic không kết luận bên trong macro.

Mỗi attempt giữ lệnh/HEAD/SHA/config đầu vào và resolved, giờ/exit gốc,
kernel trước/sau, metrics, chín checks.rpt, timing/clock report chọn lọc,
query resetn/input/macro đủ chín góc. Original flow exit đều 2, chỉ deferred
slew/cap; collector-exit 1 là chưa đạt T042, không phải lỗi thu dữ liệu.
Các path vi phạm đếm theo unique_paths_to_endpoint, không là mọi đường
logic; STA_MAX_VIOLATOR_COUNT=null, Tcl dùng 999999999. Report min/max
chọn lọc không thay query riêng input/macro.

Prediction gốc có timestamp/commit trước chạy, parent rõ ràng; từng
prediction-comparison.json chấm đủ số thật, không sửa lại chặn cũ.
D có cha b: chỉ CTS_CLK_MAX_WIRE_LENGTH 0→1000, giữ data maxwire 300;
không tích lũy c 150. Target 267/501 T040 giữ cố định, truy nguồn/tải qua
buffer/inverter/delay, kiểm master/hướng/parity; mọi lượt unmapped=0.

D hết lỗi ở cổng clk/root clkbuf_0_clk, còn 1 slew tại CPU bank[5]/clk0,
4 cap trên driver nhánh clock và 51 output macro cap. Chi tiết tên chân,
limit/actual/corner ở attempt-d/clock-and-macro-output-violations.csv và
macro-output-cap-pins.txt. Liberty dout0/dout1 max cap 0,02756 pF có nguồn/
SHA ở macro-library-limits.txt. Còn 350 slew dữ liệu/điều khiển và 229 cap
ở driver cell thường ngoài clock tại max_ss; thêm riêng ngoại lệ clock/
macro không đủ đạt (e). Không sửa SPEC hoặc nới thư viện/SDC.

validation-core.json chứng minh bốn tag khác nhau, một biến theo cha,
RTL/FW/SPEC/default/flow/runner nguồn không đổi. timing-constraints-check
xác nhận 16 SDC sinh trùng byte toàn bộ với T040, STA đọc cùng base.sdc;
frozen-floorplan-check xác nhận 16 macro FIXED và khuôn giữ nguyên.

Đã bỏ 10 raw log >1.000.000 byte, tổng 191.059.081 byte, khỏi cây Git hiện
tại; không viết lại lịch sử. Nguồn còn ở runs bị ignore; trích đoạn có
hash/đường nguồn. Giữ checks, CSV, JSON, signoff chọn lọc và source snapshots
của công cụ phân tích/collector theo SHA từng phiên bản thực dùng.
A/B/C/D đều giữ snapshot riêng, không sửa hash đầu flow cho hợp mã bổ sung.

Xem AI/T042-BAOCAO.md và mục T042 của SoC/openlane/soc/EXPERIMENTS.md.
Đây là báo cáo người thực hiện; rà độc lập cuối do tài khoản còn lại làm,
Claude duyệt cuối. Không gọi T042 hay Level 2 đã đóng; không push.

Kiểm cuối: exception-intersections.json ghi đúng giao thực từng góc; c/nom_ff
và c/min_ff giao 207, raw 210−207=3, không trừ cứng 208. final-validation.json
là kiểm nhất quán bằng chứng của người làm, không là PASS T042 hay rà độc lập.
Bộ báo cáo sau thêm đủ bốn lượt khoảng 38 MB theo du; không còn raw log >1 MB.
