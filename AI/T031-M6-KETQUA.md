# T031 — Lượt 14 xử lý antenna (2026-11-13)

KẾT QUẢ: PASS — bộ kiểm vật lý NNA lượt 14; analyzer exit 0, flow exit 0.
Quân cho phép chạy 14 sau khi chốt 13, rồi cho tự tiếp tục khi rời laptop.
Chỉ giảm HEURISTIC_ANTENNA_THRESHOLD 200→150 µm so với 13; không sửa RTL.
Giữ 50 MHz, đủ 9 góc, PNR slew 0,50 ns/signoff 0,75 ns, GRT margin 60%.
M6 toàn bộ chưa đóng: power theo hoạt động MNIST, FPGA và phạm vi Level 2 còn mở.
Không chạy thêm 15 hay Level 2. Chờ Claude duyệt; không tự đánh dấu Đã duyệt.

| Lượt | Setup ns | Hold ns | Slew/cap | Antenna dây/chân | Cell µm² | Flow exit |
|---|---:|---:|---:|---:|---:|---:|
| 11a | +0.6543 | +0.0454 | 0/0 | 4/6 | 83068.4 | 0 |
| 11b | +0.9713 | +0.0745 | 20/2 | 0/0 | 101121 | 2 |
| 12 | +0.5706 | +0.0452 | 0/0 | 3/3 | 87264.9 | không biết |
| 13 | +0.5667 | +0.0464 | 0/0 | 2/2 | 87517.7 | không biết |
| 14 | +0.3638 | +0.0455 | 0/0 | 0/0 | 91874.4 | 0 |

Setup/hold là giá trị xấu nhất trong chín góc. DRC/LVS lượt 14:
`{"magic__drc_error__count": 0, "klayout__drc_error__count": 0, "route__drc_errors": 0, "design__lvs_error__count": 0}`.
Diện tích cell so với 13 đổi +4356.7 µm².
Chọn cấu hình 14 làm mặc định sau khi flow và analyzer cùng qua.

Hai dây lỗi ở 13 là _02503_ và _04480_; chỉ đối chiếu cùng tên nếu netlist
giữ tên đó, không coi số dây giảm là chứng minh hai nhánh cũ đều đã sạch.
Phân tích đầy đủ các dây hiện tại: reports/m6/run-14/analysis.txt.
Fanout: 361 chân vượt giới hạn (lượt 13: 204), được ghi riêng; chưa được
chứng nhận bởi bộ kiểm này. Không gọi đây là mọi ràng buộc điện đều sạch.

Đã đo bằng flow RTL→GDS và collector, đối chiếu metric và báo cáo từng góc.
Lệnh: `bash openlane/run_variant.sh 14 openlane/nna/variant-14.json`;
`python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-14 --check`.
Wrapper tách khỏi phiên tương tác, lưu log và mã wrapper riêng; mã flow
đọc thật từ openlane-14.exit, không suy từ thư mục final hay Flow complete.
Không sửa runner/config/SDC đang dùng trong khi chạy.

Kiểm nền trước commit: make check lint; xem reports/m6/run-14/baseline-check.log.
Không chạy lại UVM/formal/1.000 ảnh vì RTL giữ nguyên; không gọi số cũ là kiểm mới.
Chưa kiểm: quét Fmax, gate-level simulation, tương đương netlist, silicon,
power theo hoạt động, FPGA, Level 2. PASS nếu có chỉ áp dụng bộ kiểm vật lý nêu trên.

Lỗi và xử lý: lượt 12/13 mất mã thoát khi wrapper lỗi/mất phiên (L41–L42).
Lượt 14 dùng giám sát tách phiên, lưu mã flow và wrapper riêng; giữ nguyên
bằng chứng 12/13 là null. Nếu còn vi phạm, báo đúng số từ hậu routing;
không nới giới hạn hay bỏ góc. Sổ L43 ghi kết quả giả thuyết ngưỡng 150 µm.

Bằng chứng: reports/m6/run-14/summary.json, metrics.json, resolved.json,
input-config.json, pnr.sdc/signoff.sdc, sta/, analysis.txt, artifacts.json,
flow-tail.log và antenna-summary.rpt. GDS và báo cáo nén đầy đủ giữ cục bộ.
Snapshot workspace 261 trước/sau: AI/T031-status-resume-before.txt và
AI/T031-status-resume-after.txt (cục bộ); không sửa project khác.
