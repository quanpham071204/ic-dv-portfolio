# T045 — yêu cầu gốc: lặp ECO sửa slew/cap trên dây thật tới hội tụ (Claude ghi, 2026-11-19)

File này KHÔNG phải đề bài. Codex A viết `AI/T045-DE.md`, Codex B rà (`AI/T045-RASOAT-DE.md`), Claude duyệt trước khi
chạy. Ở bước viết đề không chạy flow, Docker hay OpenROAD.

## Quyết định của Quân (2026-11-19)

Tiếp tục Level 2 theo hướng khác về bản chất so với T044 (một vòng ECO): **lặp ECO tới hội tụ**, giữ chip nguyên chức
năng, chạy thuận lợi, đạt chuẩn nếu đạt được. Quân giao Claude chọn phương án; Claude chọn giữ mọi điều cấm của T044.

## Mục tiêu

Đạt tiêu chí (e) (0 max slew ngoài 208 chân ngoại lệ, 0 max cap, chín góc) giữ (a)–(d). Nếu không hội tụ trong ngân
sách, nộp bằng chứng để Quân quyết (ngoại lệ SPEC hoặc dừng); không tự sửa SPEC.

## Nền

- Nền chuẩn vẫn là T042-d. Cha vật lý của vòng ECO đầu là **ODB cuối của Probe 2 (`soc-T044-H1-2`)** trong
  `SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/` (xác nhận còn nguyên và băm trước; nếu không còn thì
  nêu rõ và dừng, không dựng lại bằng flow đầy đủ khi chưa có chữ DUYỆT).
- Kết quả cha (Probe 2, chấm offline): `max_ss` slew ngoài ngoại lệ 296, cap 285; 357 bộ vi phạm mới trên 99 chân
  (74 chân cell cũ, 25 chân cell mới); setupmin 4,585 ns, holdmin 0,030 ns, 0 path âm; 105 net bảo vệ đổi wire.
- Đọc: `AI/T044-H1-BAOCAO.md` mục 12–15, `AI/T044-H1-RASOAT-DE.md`, `AI/T044-H1-RASOAT-CHAY.md`, L52–L62 trong
  `SoC/SO-TAY-HOC.md`, chuỗi và mã trong `SoC/reports/m6-l2/soc-T044-H1/source-probe2/`.

## Điều đề bài phải có

1. **Câu hỏi chính:** vòng ECO thứ hai trên cha có làm tập vi phạm từng chân (tên chân, từng góc) co lại và không sinh
   chân mới trên cell cũ không? Đo cả hai, không chỉ tổng. Nêu dự báo có khoảng rộng và thừa nhận "chưa biết".
2. **Cách xử lý vi phạm mới của Probe 2 (bắt buộc phân tích trước khi viết chuỗi):** 25 chân là buffer mới tự vi phạm cap
   ở một số góc (ví dụ `fanout57/X`), 74 chân là cell cũ bị đổi tải. Đề phải chỉ ra từng lớp nguyên nhân bằng số
   (từ báo cáo đã lưu, chỉ đọc) và chọn một thay đổi có cô lập để kiểm. Một biến mỗi lượt.
3. **Cổng cứng giữ nguyên** như T044 P2.2 (cell cũ, terms/ports/guide/PDN của net bảo vệ, 0 net/pin antenna cuối,
   DRC 0, đủ audit); cổng điện P2.3 giữ ngưỡng (setupmin ≥4,0 ns, holdmin ≥0,010 ns, 0 path âm, không chân vi phạm mới
   theo tên). Cổng so tập chân clock **không được sập** (L61): ghi "không so sánh được" kèm danh sách chênh.
4. **Bài học phải áp dụng từ T044:** (L61) mọi cổng mới phải được chạy thử trên dữ liệu đã lưu (báo cáo STA của
   Probe 2) trước khi chạy lượt thật; (L62) supervisor chạy tách khỏi phiên công cụ (`setsid` hoặc `nohup`), có thể
   dò lại bằng PID, khóa gắn với container; chuỗi tự động phải kiểm hạn mức Codex trước khi bắt đầu; (L60) không đặt
   cổng giữ nguyên wire của net ngoài vùng sửa (DRT viết lại net kề).
5. **Ngân sách:** tối đa **2 vòng ECO** (mỗi vòng một lượt chạy khoảng 1,3 giờ). Chỉ mở vòng 2 nếu vòng 1 có kết quả
   hợp lệ (cổng cứng qua, không sập). **Dừng hẳn** nếu một vòng cho thêm chân vi phạm mới ở cell cũ mà không giảm tập,
   hoặc nếu cả hai vòng không đưa `max_ss` xuống dưới 150 slew và 150 cap (ngưỡng "có đường tới 0" do Claude đặt, có
   thể bàn lại). Không chạy flow đầy đủ nếu chưa qua cổng và chưa có chữ DUYỆT của Claude.
6. **Điều cấm giữ nguyên:** sửa RTL (`SoC/rtl/`), firmware, `SPEC.md`, SDC, `config.json` mặc định, floorplan và vị trí
   macro; nới giới hạn thư viện; tắt bộ kiểm; API nội bộ/ECO không công khai của OpenROAD; commit `runs/`, ODB, log
   thô lớn hơn 1 MB; khóa/token; dòng ghi công AI trong commit. Không sửa `nna*.sv` và `picorv32.v`.
7. **Ứng viên đạt (e):** chạy Magic DRC ngoài macro trên chính GDS đó (laptop, riêng một mình, ngưỡng dừng dựa vào swap
   đã dùng trên 14 GiB; xem L54 và mục Magic trong `AI/T042-BAOCAO.md`), KLayout DRC, LVS; chạy lại kiểm chứng chức năng
   `make soc-test` nếu có bất kỳ thay đổi nào ngoài phần vật lý.
8. Tài nguyên: laptop WSL, image ghim, `~/m6-pdk`, `NNA_CTS_OVERLAY=0`, một container một lúc qua `flock
   ~/.openlane.lock`, `--network=none --pull=never --memory=8g`, nguồn `:ro`, nhánh `claude/keen-ptolemy-87e1d3`.
9. Nộp: `SoC/reports/m6-l2/soc-T045/` (chọn lọc), mục "T045" trong `SoC/openlane/soc/EXPERIMENTS.md`,
   `AI/T045-BAOCAO.md`, `AI/T045-RASOAT.md`.

Khuôn: theo `AI/T042-DE.md` và `AI/T044-H1-DE-merged.md`. Tiếng Việt, câu đủ ý; code và chú thích tiếng Anh.

## Cập nhật yêu cầu, Claude, 2026-11-19 (sau khi đọc `AI/T045-DE.md` mục 2.3, 4.1, 5.2; commit `5230ef7`)

Căn cứ: sàng lọc DEF/LEF trên ODB cuối của Probe 2 (sau `FillInsertion`) cho 0 khoảng trống đặt `buf_1` vì filler
và decap đã lấp mọi site. Đây là hệ quả của cách yêu cầu gốc viết "cha là ODB cuối", không phải lỗi thiết kế của đề.
Claude chưa tự kiểm lại phép sàng lọc; bên rà phải kiểm.

1. **Cha của T045 là ODB ngay trước bước `OpenROAD.FillInsertion` của Probe 2** (cuối `Checker.WireLength`, sau DRT chính
   và vòng antenna). Bên rà xác định đúng thư mục stage (số thứ tự trong `runtime/runs/soc-T044-H1-2/`), băm và ghi vào đề.
   ODB cuối sau filler không còn là cha. Chuỗi ECO kết thúc bằng bước `FillInsertion` như flow chuẩn; không có
   ngoại lệ tháo filler nào vì cha mới không có filler.
2. Cổng cell cũ P2.2 áp dụng cho mọi cell chức năng và tap/endcap của cha mới; filler/decap sinh sau ECO là bước
   hoàn thiện, không so với cha.
3. Số nền điện của cha mới phải được đo lại bằng một lượt RCX/STA đối chứng trên cha mới (như baseline của T044),
   không dùng số của ODB cuối sau filler; nêu rõ chênh lệch nếu có.
4. **Ngân sách:** chỉ **ECO 1**. ECO 2 chỉ mở khi ECO 1 co tập vi phạm từng chân (tên, từng góc) và không sinh vi phạm mới
   trên cell cũ; cần chữ DUYỆT mới của Claude.
5. Dự báo ECO 1 phải thừa nhận chưa biết hội tụ; điều kiện dừng 150 slew và 150 cap giữ nguyên; nếu ngay khoảng dự báo
   thấp nhất không tới ngưỡng, ghi rõ để Quân biết lượt này chủ yếu mua thông tin về hội tụ.

## Cập nhật yêu cầu lần 2, Claude, 2026-11-19 (sau bản rà chuẩn bị `f6ca2d5`, T045-FINAL: FAIL, lỗi chặn E1 và E2)

Căn cứ: `AI/T045-RASOAT-DE.md` mục 9 (E1, E2). Claude đã đọc phần kết luận và mô tả E1, E2; chưa chạy lại ca tái hiện.

1. **E1, chính sách manifest (thay đổi quy tắc, Claude quyết định):** tài liệu rà và quyết định (`AI/T045-RASOAT-DE.md`,
   `AI/T045-RASOAT.md`, `AI/T045-YEUCAU.md`, `AI/T045-DE.md`, `AI/T045-BAOCAO.md`) **không thuộc tập đầu vào đóng băng**
   của manifest. Nguồn, config, prediction.md và hash ODB cha vẫn đóng băng và vẫn bị chặn nếu đổi. Hash của các tài liệu
   trên được ghi vào `invocation.json` lúc bắt đầu chạy để giữ dấu vết, không dùng làm cổng. Không xóa manifest, không
   bỏ assert nào khác, không chấp nhận mọi hash mới. Thêm ca kiểm vào regression chạy đúng đường file thật (không thay
   tên file bằng fixture), gồm: nối kết luận vào file rà không làm refresh sập; đổi source hay prediction hay hash ODB cha
   vẫn bị chặn.
2. **E2:** phục hồi kiểm tương đương `assert not any(insts[n]['dont_touch'] for n in loads)` trên snapshot cha trước khi
   khóa, giữ cờ cũ, và thêm ca mutation B đã nêu (đặt `dont_touch` lên một load không thuộc tập driver) phải FAIL có tên.
   Việc đổi 269 driver sang 315 driver giữ nguyên.
3. Không đổi gì khác: thay đổi cô lập (46 net con thuộc 315), tham số, cha stage 07, dự báo, ngân sách chỉ ECO 1.
