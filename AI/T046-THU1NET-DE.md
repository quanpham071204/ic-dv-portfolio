# T046 bài thử NHỎ (một net) — đề cho Codex A (làm) và Codex B (rà), Claude duyệt

Ngày 2026-11-20. Quân chọn đuổi tiếp (e) bằng bài thử nhỏ; KHÔNG chạy flow đầy đủ, KHÔNG chạy ECO toàn chip. Điều cấm giữ nguyên
(RTL, firmware, floorplan, vị trí macro, SDC, `SPEC.md`, `nna*.sv`, `picorv32.v`): bài thử chỉ đọc ODB cha và ghi ODB/log MỚI.
Cha: ODB stage 42 của `soc-25mhz-T042-d` (SHA ODB d42 `0ff64527…e64cd4`, tự băm lại trước khi dùng). Không đụng ODB cha, runtime T044/T045, run T042-d.

## Mục đích
Trả lời bằng công cụ thật hai câu hỏi mà bốn AI họp T046 đang đoán:
- **Q1 (macro):** trên ODB d42, một `buf_1` đặt sát chân `g_tensor_sram.u_tensor_ram.dout[7][7]` có định tuyến hợp lệ (pin access, via, DRT sạch)
  và kéo cap tại chân macro xuống ≤ 0,027560 pF ở SS (dự đoán của họp: stub+buf_1 ≈ 0,003–0,0036 pF)?
- **Q2 (net vòng macro):** với net `_16400_` (HPWL 483 µm, dây 1.239 µm), một repeater đặt bằng tay/`repair_design` đặt ở đâu và dây sau cắt đôi
  còn bao nhiêu µm, Cwire max, slew SS? (họp nghi: legalizer kéo repeater về mép macro, không cắt được dây vòng.)

## Sửa theo phản biện vòng 2 họp T046 (bắt buộc)
- **Nền là `d42` (ODB stage 42 của T042-d), KHÔNG dùng cha07 của T044 Probe 2** (cha07 mang 357 bộ vi phạm mới và đã trượt cổng clock).
- **Mỗi lần chạy đúng MỘT net**: Q1 một lần chạy một net (`dout[7][7]`), Q2 một lần chạy một net (`_16400_`). Không gộp hai net vào một lần chạy.
- **Tọa độ Q1 lấy từ `soc-T043-G/.../d3-macro-output-pins.csv` (dòng bank7/dout0[7])**, không dùng tọa độ của bản họp: chân thật ở
  (2690,110; 2002,450) µm, site `buf_1` D3 ở (2689,160; 1985,600) µm, hướng MY, dây hình học ≈ 14,965 µm. Codex A tự mở file đối chiếu trước khi dùng;
  nếu file lệch số này thì dừng và báo, không tự chọn.
- **Q2 phải phân tích cả hai phía macro**: liệt kê tải của `_16400_` ở phía Bắc/Nam macro, chỗ nào repeater rơi (`location_dbu`), có nằm ở rãnh dọc giữa cột macro hay bị kéo về mép macro;
  một repeater có thể chưa đủ (họp: 55 net cap > 0,24 pF cần ≥ 2 buffer), nên ghi đủ: nửa dây còn lại sau cắt, Cwire max, slew SS từng nửa.
- **Chống ODB-0370 (L63):** trước khi chạy, kiểm không khóa `dont_touch` đồng thời driver và tải của cùng net; khóa tối thiểu hoặc không khóa. Chạy thử khô trên chính net đó bằng công cụ thật là chính bài thử này.
- Tiêu chí cơ chế cho Q2 (từ họp): mỗi nửa guide sau incremental GRT < 680 µm thì "cắt được"; ngược lại "không cắt được". Q1: Cap chân macro ≤ 0,027560 pF ở SS và DRT cục bộ sạch.
- Bài thử KHÔNG thể chứng minh (e) đạt: theo họp, dù sửa 51 chân macro vẫn còn ~351 slew/233 cap; không báo "có đường tới 0" từ bài này.

## Giao thức (viết TRƯỚC khi đọc số, như T044 E1–E6)
1. Codex A ghi `SoC/reports/m6-l2/soc-T046/prediction.md` trước khi chạy: với mỗi Q, kết quả dự đoán (số) và điều kiện để gọi ĐÚNG/SAI.
   Tiêu chí "có đường tới 0" đã đặt: giảm ≥ 150 slew và ≥ 150 cap ở `max_ss` trên toàn chip; bài một net chỉ chứng minh CƠ CHẾ, không chứng minh đạt (e).
2. Chạy một container OpenROAD tại một thời điểm (`flock ~/.openlane.lock`, `--network=none --pull=never --memory=8g`, nguồn `:ro`, image ghim
   `sha256:37c3bd4e…2624e`), tag mới `soc-T046-N1` (mỗi tag một lần). Mỗi Q tối đa 1 lần chạy; lỗi công cụ (như ODB-0370) thì chẩn đoán, KHÔNG thử lại âm thầm.
3. Sau chạy: RCX một net (hoặc `estimate_parasitics -global_routing`), STA SS max chỉ trên net/chân đó; ghi vị trí buffer mới (`location_dbu`), độ dài dây trước/sau,
   Cwire, slew, DRT/DRC cục bộ. Số không đo được ghi CHƯA KIỂM, không ghi 0.
4. Báo cáo `AI/T046-THU1NET-BAOCAO.md`: dự đoán vs thực tế (ĐÚNG/SAI/CHƯA KIỂM), lỗi gặp, đã kiểm/chưa kiểm. Codex B rà độc lập
   (`AI/T046-THU1NET-RASOAT.md`, dòng cuối `THU1NET-REVIEW: PASS|FAIL|CANNOT-VERIFY`). Không commit dòng ghi công AI.

## Quyết định sau bài thử (của Claude + Quân)
- Q1 ĐÚNG và Q2 cho thấy cắt dây được: lên kế hoạch ECO có hướng (T046-1), ngân sách 1 ECO.
- Q1 ĐÚNG, Q2 SAI: macro sửa được nhưng 584 chân còn lại không; (e) không đạt dưới điều cấm hiện tại → chốt T042-d, ghi ngoại lệ hai hạng mục.
- Cả hai SAI hoặc không kiểm được: chốt T042-d.
