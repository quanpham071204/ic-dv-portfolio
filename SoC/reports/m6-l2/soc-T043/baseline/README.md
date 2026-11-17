# Nền T043 và giới hạn của phép đo

Đo lại T042-d trước mọi mutation T043. `completion-audit.json` kiểm hash
ODB cuối stage51, state STA53, ba SPEF52, config, selected/GDS, raw-report
manifest và marker/mtime/exit/kernel của d. `classification.json` và CSV
đếm riêng chín góc; hàng báo cáo = chân khác nhau = metric, không có chênh.
Ngoại lệ slew giao theo đúng tập 208 tên; cap không có ngoại lệ.

`target-nets.json`: hợp lỗi ngoài ngoại lệ qua chín góc, 108 net slew,
284 net cap, hợp 324 net. 269 net dữ liệu được probe1 sửa; loại 4 clock
và 51 driver macro. `target-anchors.json` giữ driver chức năng và tải,
master/hướng/parity, xuyên buffer/inverter/delay, không dùng diode làm neo.
Các helper T042 được dùng lại đúng phiên bản Git nền; không sửa chúng.

`top-nets.json` giữ ít nhất 10 net theo số chân, 10 theo ratio cho mỗi
loại kiểm, thêm 10 ratio ngoài ngoại lệ. Bốn JSON geometry có kết nối,
master/strength, số diode, guide, wire/via theo lớp và từng nhánh
centerline driver–load. Điểm nối chân dùng bbox, chưa phải kiểm pin access
chi tiết. `top-net-stages.csv` so bốn snapshot. GRT chưa có detailed wire;
RCX cuối không đổi topology stage42→51 (filler không là tải tín hiệu).
`top-net-loads.csv` tách Cin, diode Cin, D_NET dây từ ba SPEF cuối.
Không gán SPEF52 cho topology trước antenna. Điện sau DRT trước antenna
chưa có RCX riêng, nên không kết luận thời điểm sinh mọi vi phạm điện chỉ
từ hình học. Probe chọn theo lỗi RCX cuối có cả diode, không phụ thuộc
một kết luận về thời điểm sinh lỗi chưa đo được.

D3: `macro-geometry.json` đo đủ 51 pin trên ODB42 của d (trước filler),
site aligned trống chứa buf_1, row bị cắt giữ nguyên halo, mọi instance
đang có đều là vật cản, pad0 như resolved. Có khoảng trống row, pin shapes,
macro bbox, obstruction kim loại gần pin. Không di chuyển/xóa cell.
`macro-51-screening.csv` có 51×3PVT×3RC hàng: Cin bảo thủ + dây met1 ngắn
hình học. Khoảng cách 10,5–16,32 um, screen 0,003014801248–0,00364100536832
pF <0,02756 pF. Buf_1 không thuộc PNR dont-use. Via/coupling và tuyến
pin access hợp lệ chưa chứng minh. Không có hồ sơ bất khả thi thư viện;
không đề xuất sửa SPEC hoặc ngoại lệ mới.

`hold-baseline/*/min.rpt` chỉ trích đường đầu, hash full report ở manifest.
`hold-risk.json` ghi launch/capture và min data delay; các query riêng
input/resetn/macro của d ở hồ sơ T042 được kiểm cùng nguồn snapshot.
Đây là tự kiểm người làm, không gọi là rà độc lập.
