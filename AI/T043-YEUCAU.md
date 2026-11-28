# T043 — yêu cầu gốc để viết đề (Claude ghi, 2026-11-17)

File này KHÔNG phải đề bài. Hai tài khoản Codex viết chéo ra `AI/T043-DE.md`
(một bên viết bản 1, bên kia liệt kê lỗi và viết bản 2), Claude duyệt cuối.
Ở bước viết đề không chạy flow OpenLane; được đọc nguồn trong image đã ghim.

## Mục tiêu

Đạt tiêu chí (e) của tiêu chí 10 trong `SoC/SPEC.md` ở 25 MHz (0 max slew
ngoài 208 chân ngoại lệ, 0 max cap, cả chín góc) mà giữ (a)–(d). Nếu chứng
minh được là không thể với thư viện sky130 hiện có cho một nhóm chân cụ
thể, nộp bằng chứng để Quân quyết có thêm ngoại lệ vào SPEC; không tự sửa.

## Nền và số liệu

- Nền: T042 lượt d (`SoC/openlane/soc/config-T042-d.json`, runner
  `run_t042.sh`, flow T040 có bước sửa antenna sau đi dây chi tiết).
  Góc `max_ss`: slew ngoài ngoại lệ 351, cap 284; setup +4,99 ns, hold
  +0,030 ns (`max_ff`); antenna 0, DRC 0, LVS khớp; diode 2.499; bộ đệm 9.304.
- Phần còn lại theo `AI/T042-BAOCAO.md`: nhánh clock 1 slew và 4 cap; 51
  chân ra macro vi phạm cap (giới hạn thư viện 0,02756 pF); phần lớn còn lại
  ở cell thường và diode.
- Đọc: `AI/T042-BAOCAO.md`, `AI/T042-RASOAT.md`, mục T042 trong
  `SoC/openlane/soc/EXPERIMENTS.md`, L52–L57 trong `SoC/SO-TAY-HOC.md`.

## Hướng cần người viết đề đánh giá (tra nguồn trước, không đoán)

1. **Sửa slew/cap trên dây thật sau đi dây chi tiết**, theo cách T040 làm
   với antenna (L55, L57: bộ sửa ở GRT dùng RC ước lượng, không chạm các
   nhánh đổi sau đó). Tra trong binary OpenROAD `edf00dff` của image: có
   tính ký sinh từ dây chi tiết hoặc đọc SPEF được không; `repair_design`
   chạy được khi đã có dây chi tiết không; sau đó đặt lại vị trí và đi dây
   lại phần bị đổi thế nào; thứ tự với bước sửa antenna của T040 (sửa
   slew/cap rồi sửa antenna, hay lặp).
2. **Diode làm tăng tải.** Tra `repair_antennas` của binary đó có cách sửa
   antenna bằng nhảy lớp kim loại thay vì diode không; nếu có, đánh giá
   ảnh hưởng tới các net đang vi phạm vì diode.
3. **51 chân ra macro (giới hạn 0,02756 pF).** Tính từ Liberty: điện dung
   vào của bộ đệm nhỏ nhất sky130 cộng một đoạn dây ngắn nhất có vượt giới
   hạn không. Nếu không vượt, tìm vì sao bộ sửa không chèn được (vật cản
   quanh macro, khoảng cách). Nếu vượt, đó là bằng chứng cho đề xuất ngoại lệ.
4. **Nhánh clock còn lại** (1 slew, 4 cap): đo trước, chỉ đổi biến CTS nếu
   phép đo chỉ ra đúng nhánh đó.

Người viết đề chọn thứ tự thử dựa trên nhóm nào chiếm nhiều chân nhất, và
ghi rõ hướng nào bị loại sau khi tra nguồn.

## Điều đề bài phải có

1. Đo và phân loại lại phần còn lại của T042-d (theo nhóm, driver, net)
   trước lượt đầu; commit phần này cùng giả thuyết và dự đoán trước giờ chạy.
2. Mỗi lượt đổi một thứ so với cha; tag mới, dùng một lần; dự đoán có số.
3. Ngân sách: tối đa 4 lượt flow đầy đủ. Được thêm tối đa 2 lượt thử chỉ
   chạy bước mới trên snapshot của T042-d (như probe của T040 trên 08L),
   ghi riêng, không dùng làm số signoff.
4. Hold ở chín góc sau mỗi lượt; cách xử lý nếu hold âm (L52).
5. Kiểm theo L54 và L55 trước khi đọc số.
6. Điều cấm: sửa RTL (`SoC/rtl/`), firmware, `SPEC.md`, SDC, `config.json`
   mặc định, floorplan và vị trí macro; nới giới hạn thư viện; tắt bộ kiểm;
   commit `runs/` hay log thô lớn hơn 1 MB; khóa/token; dòng ghi công AI.
7. Nếu có ứng viên đạt (e): chạy Magic DRC ngoài macro trên chính GDS đó
   (laptop, xem L54 về RAM).
8. Nộp: `SoC/reports/m6-l2/soc-T043/` (chọn lọc), mục "T043" trong
   `EXPERIMENTS.md`, `AI/T043-BAOCAO.md`, `AI/T043-RASOAT.md`.
9. Môi trường như T042: laptop WSL, image ghim, `~/m6-pdk`,
   `NNA_CTS_OVERLAY=0`, một lượt OpenLane một lúc, nhánh
   `claude/keen-ptolemy-87e1d3`, không push.

Khuôn: theo `AI/T042-DE.md`. Tiếng Việt, câu đủ ý; code và chú thích tiếng Anh.
