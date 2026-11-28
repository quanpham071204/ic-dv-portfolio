# Tiếp tục hướng (e) sau T045 (ghi chú của Claude, 2026-11-19)

Trạng thái khi tạm dừng: bản giữ là T042-d (`max_ss` slew 351, cap 284); (b), (c), (d) và KLayout DRC đạt, (a) còn thiếu Magic,
(e) chưa đạt. T043 (hai probe), T044 H1 (hai probe), T045 ECO 1 đã tiêu; chưa có kết quả hoàn chỉnh tốt hơn T042-d.
Kết quả hoàn chỉnh duy nhất (T044 Probe 2, chấm offline): `max_ss` slew 296, cap 285, setup 4,585 ns, hold 0,030 ns, nhưng
357 bộ vi phạm mới trên 99 chân.

## Cái đã có và dùng lại được
- Cha: ODB stage 07 của Probe 2 (`SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/07-odb-reportdisconnectedpins/soc_top.odb`,
  SHA-256 `88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835`), có 90.461 khoảng vừa `buf_1`. ODB cuối sau filler
  không dùng được (0 khoảng trống).
- Chuỗi ECO chạy được tới STA cuối (Probe 2): init P2, repair, placement, incremental GRT, DRT, antenna, FillInsertion, RCX, STA.
- Quy trình: giao thức đánh giá offline (`AI/T044-H1-RASOAT-DE.md`), supervisor tách phiên, `AI/run_t045_eco1_all.sh` làm khung
  một mạch; cổng quota; hai tài khoản `agy`, `agy2` thu và rà, Codex A và B viết và rà.

## Cái phải sửa trước khi chạy lượt sau
1. Lỗi T045: khóa `dont_touch` cả 315 driver làm 46 net con có cả driver lẫn tải bị khóa, `repair_design` gãy `ODB-0370`.
   Lượt sau phải đổi cách chọn vùng sửa và thử trước trên MỘT net nhỏ bằng công cụ thật (L63).
2. 357 bộ vi phạm mới của Probe 2 (25 chân cell mới trong đó 10 chân vi phạm cap, 74 chân cell cũ): cần giảm trước khi lặp.
3. Cổng quota trong mã đòi cửa sổ còn ≥ 2 giờ; ý nghĩa đã được bàn lại (xem bản rà T045), có thể sửa nếu cần.
4. Mỗi tag một lần; lượt tiếp theo dùng tag mới (ví dụ `soc-T046-1`).

## Quyết định của Quân cần có trước khi tiếp tục
- Có tiếp tục đuổi (e) không, hay chốt T042-d và ghi (e) chưa đạt trong SPEC (ngoại lệ có căn cứ).
- Ngân sách mới: số lượt ECO và số lượt flow đầy đủ; ngưỡng "có đường tới 0" (đã đặt 150 slew và 150 cap ở `max_ss`).
- Có mở điều cấm của T044 (RTL, floorplan, vị trí macro) hay không; hiện giữ nguyên.

## Đừng xóa
Các thư mục `runtime/` của T044-H1 và T045, và `SoC/openlane/soc/runs/soc-25mhz-T042-d/` trên laptop (không nằm trong Git).
