# T042 — yêu cầu gốc để viết đề (Claude ghi, 2026-11-15)

File này KHÔNG phải đề bài. Đây là yêu cầu để hai AI viết chéo ra đề
`AI/T042-DE.md` (bên A viết bản 1, bên B liệt kê lỗi rồi viết lại bản 2,
Claude duyệt cuối). Chưa ai được chạy OpenLane ở bước viết đề.

## Mục tiêu của T042

Đạt tiêu chí (e) của Level 2 trong `SoC/SPEC.md` (tiêu chí 10): 0 vi phạm
max slew và max cap ở cả chín góc, trừ ngoại lệ đã ghi tên (208 chân
`addr0`/`wmask0` của macro SRAM), mà không làm hỏng (a) đến (d).

## Nền và số liệu đã có

- Nền: cấu hình lượt 08 (`SoC/openlane/soc/config.json`) cộng bước sửa
  antenna sau đi dây chi tiết của T040 (`flow_t040.py`, `config-T040.json`,
  `run_t040.sh`). Lượt T040: antenna 0, lỗi đi dây 0, KLayout DRC 0, LVS
  khớp, setup +7,018 ns, hold +0,024 ns (góc `max_ff`), slew 1.351, cap 560.
- Phân loại slew ở T041b, góc `max_ss`: 474 chân macro, 521 chân diode, 518
  chân cell thường, 1 cổng; dây clock gốc tệ nhất 2,8 ns so với giới hạn
  0,75 ns. Chưa có phân loại tương tự cho lượt T040.
- Đã thử và hỏng: `CTS_CLK_MAX_WIRE_LENGTH 200` làm hold vỡ (L52); ba sơ đồ
  đặt khối không rút ngắn dây (L56); biên antenna GRT cao làm diode và slew
  tăng (L53). Đọc `SoC/openlane/soc/EXPERIMENTS.md`, `AI/T040-BAOCAO.md`,
  `AI/T041-BAOCAO.md` và L52–L56 trong `SoC/SO-TAY-HOC.md`.

## Điều đề bài phải có

1. **Đo trước, sửa sau (L56).** Bước đầu của người làm là phân loại vi
   phạm slew/cap của lượt T040 từ chín `checks.rpt` trong
   `SoC/reports/m6-l2/soc-T040/sta/`: theo loại chân, theo net (clock, dữ
   liệu tới macro, net có diode), theo mức vượt; chỉ ra nhóm nào chiếm phần
   lớn và nguyên nhân có bằng chứng. Không chạy OpenLane ở bước này.
2. **Giả thuyết và dự đoán ghi trước mỗi lượt**, có số, trong
   `EXPERIMENTS.md`.
3. **Mỗi lượt đổi một thứ**, tag mới, dùng một lần. Người viết đề tự tra
   các biến của OpenLane 2.3.10 trong image đã ghim (sửa thiết kế sau đi dây
   tổng thể, chiều dài dây tối đa trước khi chèn bộ đệm, biên slew/cap của
   bước sửa, cây clock) và nêu tên biến có thật; không đoán tên biến.
4. **Hold đang chỉ dư 0,024 ns**: đề phải yêu cầu kiểm hold ở cả chín góc
   sau mỗi lượt và nêu cách xử lý nếu bộ đệm mới làm hold âm.
5. **Điều cấm:** sửa `SoC/rtl/nna*.sv`, `SoC/rtl/third_party/picorv32.v`;
   nới giới hạn slew/cap, sửa SDC hay tắt bộ kiểm để hết vi phạm; sửa
   `SPEC.md`; đổi cấu hình mặc định `config.json`; commit thư mục `runs/`;
   ghi khóa/token; thêm dòng ghi công AI vào commit; báo "đạt" khi chưa
   chạy lệnh thật.
6. **Tiêu chí đạt và tiêu chí dừng** bằng số. Nêu rõ khi nào dừng và báo
   "không đạt" (ví dụ sau tối đa bốn lượt đầy đủ), và báo cáo gì khi đó.
7. **Kiểm theo L54 và L55** trước khi đọc số (công cụ chạy xong, số đếm
   cái gì, ở thời điểm nào).
8. **Sản phẩm bàn giao:** `SoC/reports/m6-l2/soc-T042/` (đã chọn lọc), mục
   "T042" trong `EXPERIMENTS.md`, `AI/T042-BAOCAO.md` (có mục lỗi đã gặp,
   đã kiểm, chưa kiểm), `AI/T042-RASOAT.md` cho bên rà soát.
9. **Môi trường:** laptop WSL, image OpenLane 2.3.10 đã ghim, PDK ở
   `~/m6-pdk`, `NNA_CTS_OVERLAY=0`, một lượt OpenLane tại một thời điểm,
   nhánh `claude/keen-ptolemy-87e1d3`, không push `main`.

Khuôn trình bày: theo `AI/T040-DE.md`. Viết bằng tiếng Việt, câu đủ ý,
người mới đọc hiểu được; code và chú thích trong code bằng tiếng Anh.
