# Truy vấn riêng hold từ cổng vào T040

Chỉ đọc netlist/SPEF cuối T040 bằng OpenSTA trong đúng image ghim, ba góc
RC `max` với ss/tt/ff. Không gọi flow, repair, place hay route; `/work` và
`/pdk` mount chỉ đọc. `invocations.json` giữ lệnh và hash file env; Tcl
nguồn và hash được lưu cùng repo. Mỗi report có marker hoàn tất riêng,
mã STA 0; `summary.json` lấy slack từ report đó. Các latency lá trùng
bản STA T040 gốc (với độ chính xác in khác nhau).

Đường resetn xấu nhất trong cả ba góc kết thúc tại `_39392_`; cũng là
đường từ mọi input xấu nhất được truy. Slack ss/tt/ff tương ứng là
+2,374599695 / +4,634246826 / +5,585207939 ns. Đây không phải hold nhỏ
nhất toàn thiết kế và chưa phải bằng chứng cho sáu góc còn lại. Không dùng
các số này để thay kiểm chín góc của ứng viên mới.

Báo cáo `min.rpt`/`max.rpt` mặc định chỉ xuất group_count 1000
(`scripts/openroad/sta/corner.tcl:58–68`), không có resetn trong phần
T040 đã xuất. Chỉ số path vi phạm lại dùng truy vấn khác với
STA_MAX_VIOLATOR_COUNT (null, mặc định 999999999). Không lẫn hai giới hạn.

Lần đầu truy thất bại trước khi đọc thiết kế: file `_env_Thread...tcl`
không giữ các biến process như SCRIPTS_DIR và _CURRENT_CORNER_NAME. File
được ghi lại cho helper filter_unannotated sau STA, nên không coi nó là
bản sao đầy đủ env của lệnh STA gốc. Giữ log lỗi, không coi là query đạt.
Lượt tra lại dùng các biến chung từ file env, phục hồi corner, danh sách
liberty, SPEF và SDC đúng tên trong `sta.log` gốc. Cách đọc được đối chiếu
với `steps/openroad.py` và `scripts/openroad/common/io.tcl:147–225`;
SDC vẫn là file signoff gốc, không sửa bất kỳ ràng buộc nào.
