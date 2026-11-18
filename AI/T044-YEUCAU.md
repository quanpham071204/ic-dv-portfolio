# T044 — yêu cầu gốc: làm tiếp tới khi đạt (e), ba hướng chạy song song (Claude ghi, 2026-11-18)

File này KHÔNG phải đề bài. Mỗi hướng do một phiên `agy` (Gemini Carbon 4 High)
viết đề `AI/T044-<H>-DE.md` trong worktree riêng, một phiên khác rà
(`AI/T044-<H>-RASOAT-DE.md`), Claude duyệt trước khi chạy. Ở bước viết đề không
chạy flow OpenLane.

## Quyết định của Quân (2026-11-18)

Tiếp tục Level 2 tới khi đạt (e), được chạy nhiều kịch bản song song bằng nhiều
phiên Gemini Carbon High để tăng xác suất. Quy tắc dừng T043 (D1, D4) chỉ áp
dụng cho T043; T044 là đợt mới với ngân sách riêng bên dưới.

## Mục tiêu và nền

Như `AI/T043-YEUCAU.md` (tiêu chí (e): 0 max slew ngoài 208 chân ngoại lệ, 0 max
cap, chín góc; giữ (a)–(d)). Nền vẫn là T042-d (slew 351, cap 284 ở `max_ss`).
Đọc: `AI/T042-BAOCAO.md`, `AI/T043-BAOCAO.md`, `AI/T043-RASOAT.md` (mục "Rà
độc lập probe2 theo D4"), `SoC/reports/m6-l2/soc-T043-G/d3-notes.md` nếu đã có,
L52–L59 trong `SoC/SO-TAY-HOC.md`.

Dữ kiện mới cần tận dụng: probe 1 gãy `GRT-0232`; probe 2 (ký sinh `-placement`,
không GRT tường minh) sửa xong nhưng DRT gãy `DRT-0218` và 221 net đặt
`dont_touch` vẫn đổi (206 đổi master của cell nối vào, 94 đổi vị trí). Nguyên
nhân gốc của `DRT-0218` chưa xác định. D3 sàng lọc: 51 chân ra macro có thể
chứa `buf_1` cách 10–16 µm.

## Ba hướng (mỗi hướng đổi một cơ chế; người viết đề được thu hẹp hoặc loại hướng của mình sau khi tra nguồn, ghi lý do)

- **H1 — Sửa trên dây chi tiết nhưng giữ nguyên cell hai đầu.** Chẩn đoán
  `DRT-0218` từ log probe 2 trước; thử bảo vệ theo instance (không chỉ theo
  net) và giới hạn dịch chuyển khi legalize; kiểm trước khi chạy DRT rằng 221 net
  không còn đổi.
- **H2 — Giảm tải diode.** Giả thuyết cần kiểm bằng số (chưa kiểm): 87% net vi
  phạm có diode, 12–20 diode mỗi dây 1,4–1,6 mm, nên riêng tải diode có thể đã
  vượt giới hạn 0,02756 pF của chân macro. Tra điện dung chân diode trong
  Liberty; tra cách sửa antenna ít diode hơn (nhảy lớp, bộ đệm cắt dây trước khi
  đi dây, loại diode nhỏ hơn) và tác động lên T040.
- **H3 — Nhóm nhỏ còn lại.** 51 chân ra macro và 5 nhánh clock (1 slew, 4 cap):
  đo từng chân, chèn bộ đệm có chủ đích với vị trí cố định, đo trước khi đổi biến
  CTS.

## Điều đề của mỗi hướng phải có

1. Đo và phân loại lại phần còn lại của T042-d cho nhóm của mình trước lượt đầu;
   commit cùng giả thuyết và dự đoán có số trước giờ chạy (như D4: committer
   time trước `started`).
2. Mỗi lượt đổi một thứ so với cha; tag mới `soc-T044-<H>-<n>`, dùng một lần.
3. Cổng trước flow đầy đủ: probe chỉ trên snapshot ODB của T042-d, có điều kiện
   đạt ghi trước (net bảo vệ không đổi, DRT chạy hết, không GRT/DRT lỗi). Một
   probe gãy thì ghi "chưa kiểm" phần sau, không gán 0 (L58, L59).
4. Hold ở chín góc, antenna 0, routing DRC 0, KLayout 0, LVS khớp sau mỗi flow
   đầy đủ; kiểm theo L54, L55.
5. Điều cấm: như T043 mục 6 (RTL, firmware, `SPEC.md`, SDC, `config.json` mặc
   định, floorplan và vị trí macro, nới giới hạn, tắt bộ kiểm, `runs/`, log thô
   lớn hơn 1 MB, khóa/token, dòng ghi công AI) và không sửa API nội bộ/ECO không
   công khai của OpenROAD.
6. Báo cáo nêu riêng "đã kiểm" và "chưa kiểm"; không báo đạt khi chưa chạy.

## Chạy song song: quy tắc tài nguyên

- Mỗi hướng một worktree (`~/soc-teleport-G1`, `-G2`, `-G3`, tách từ cùng một
  commit), nhánh cục bộ riêng, không push, không sửa `main`. Mỗi phiên chỉ ghi
  trong thư mục của hướng mình (`SoC/reports/m6-l2/soc-T044-<H>/`, `AI/T044-<H>-*`).
  Nguồn dùng chung (ODB của T042-d, `~/m6-pdk`) gắn `:ro`.
- Đo/probe chỉ đọc ODB (Docker, `--network=none`, `--pull=never`) được chạy song
  song, tối đa 2 container một lúc, mỗi container `--memory=8g`.
- **Flow OpenLane đầy đủ chỉ một lượt một lúc trên laptop**, qua khóa chung:
  `flock ~/.openlane.lock <lệnh chạy>`. Thứ tự do Claude duyệt; không phiên nào
  tự chạy flow đầy đủ khi chưa có chữ "DUYỆT" của Claude trong `AI/T044-<H>-RASOAT-DE.md`.
- Magic DRC (khoảng 24,5 GB + swap) không chạy song song với bất kỳ flow nào.

## Ngân sách và điều kiện dừng ("tới khi đạt" cần một đáy)

Tổng cộng: tối đa 6 probe (2 mỗi hướng) và 4 lượt flow đầy đủ cho cả ba hướng.
Dừng sớm khi: có ứng viên đạt (e) và đã chạy Magic DRC ngoài macro trên chính GDS
đó; hoặc ngân sách hết; hoặc cả ba hướng bị loại bằng số. Hết ngân sách mà chưa
đạt thì nộp bằng chứng để Quân quyết (ngoại lệ SPEC hay làm tiếp); không tự sửa
SPEC.

## Nộp

`SoC/reports/m6-l2/soc-T044-<H>/` (chọn lọc), mục "T044" trong
`SoC/openlane/soc/EXPERIMENTS.md`, `AI/T044-<H>-BAOCAO.md`, `AI/T044-<H>-RASOAT.md`.
Môi trường như T042/T043 (laptop WSL, image ghim, `NNA_CTS_OVERLAY=0`).
Tiếng Việt, câu đủ ý; code và chú thích tiếng Anh.
