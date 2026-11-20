# T051 — Họp bốn AI: kế hoạch cho hướng chèn buffer TRƯỚC DRT (tiêu chí 10(e))

Ngày 2026-11-21. Đây là đề họp; kết quả cuối là một đề thực thi `AI/T051-DE.md` do codexA viết và codexB rà (vòng 3).
Quota Claude gần hết: bốn AI làm chính, Claude chỉ duyệt cuối. Dùng mức suy luận cao nhất.

## Bối cảnh (đọc kỹ, đã có đủ bốn bài T049)
- Đọc: `AI/AGENTS.md`; `AI/T049-HOP-{codexA,codexB,agy,agy2}.md`, `AI/T049-HOP2-{codexA,codexB,agy,agy2}.md`; `AI/T050-DE.md`, `AI/T050-BAOCAO.md`,
  `SoC/reports/m6-l2/soc-T050/prev-run-1/` (nếu có) hoặc `SoC/reports/m6-l2/soc-T050/` (B0 lượt đầu); `SoC/SO-TAY-HOC.md` L54, L60–L68.
- Nền: T042-d tại max_ss 351 slew / 284 cap (đã loại 208 ngoại lệ slew); (a)–(d) đạt; ngân sách còn 2 flow + 1 Magic, chưa tiêu.
- Ba lượt ECO sau DRT (T043–T046) gãy vì công cụ (khóa dont_touch, guide cũ, API), chưa chứng minh bất khả thi vật lý.
- **Hướng mới từ agy và agy2 (độc lập, cả hai đặt ưu tiên 1 sau vòng 2):** chèn buffer ở một bước mới GIỮA stage 36 (`RepairDesignPostGRT`)
  và stage 38 (`RepairAntennas`), hạ `CTS_CLK_MAX_WIRE_LENGTH` 1000→600, `clkbuf_8`/`buf_8` trên rãnh dọc cho ~250 net vòng macro,
  `buf_2` cho 51 `dout0`, xử lý 19 net ngắn (16 cổng yếu `_1/_2` + 3 cell `dly*`), 4 net clock. Cả bốn AI đã loại cầu met5 và gating AND (xem T049).
- Điểm yếu cần soi: xác suất 55–70% của Gemini chưa hiệu chuẩn; dự báo 0–10 slew mâu thuẫn phản biện codexB (cần giảm 326/259);
  chưa ai chạy khô binding hay STA; các khẳng định mới (42 strap met5, `and2_1` bị loại khỏi tổng hợp, 0/19 net ngắn) chưa có người thứ hai tự kiểm.

## Điều cấm (giữ nguyên)
Không sửa `SoC/SPEC.md`, SDC (0,2 pF/0,75 ns), Liberty, ngoại lệ 208 tên, `picorv32.v`, `nna*.sv`; không ghi đè run `soc-25mhz-T042-d`;
không docker/openlane/magic trong cuộc họp; không commit/push (runner làm). RTL không cần đổi cho hướng này; nếu đề xuất đổi RTL thì nêu kế hoạch chứng minh tương đương.

## Vòng 1 — mỗi AI viết `AI/T051-HOP-<tên>.md` (< 150 dòng, tiếng Việt)
1. **Tự kiểm bằng Python/ lệnh chỉ đọc** bốn khẳng định mới: (a) 42 strap met5 ngang chắn mọi cột macro; (b) `and2_1` có trong `SYNTH_EXCLUDED_CELL_FILE`; (c) 0/19 net ngắn có thượng nguồn trong 324 net; (d) số Cin của `clkbuf_8`/`buf_2` so `buf_8`/`buf_1`. Ghi ĐÚNG/SAI/CHƯA KIỂM kèm đường dẫn.
2. **Cơ chế chèn pre-DRT có làm được không?** Đọc `SoC/openlane/soc/flow_t040.py`, các flow/config T042–T046 và mã OpenLane trong image ghim (đọc mã nguồn trong file/ thư mục đã chép; không chạy container): bước nào sinh `36/state_out.json`, thứ tự bước thật (36, 38, 39, 40, 41…), cách chèn một step Python tùy chỉnh, và state nào cần để chạy `--from/--to`. Chỉ ra rủi ro API/binding cụ thể (L64).
3. **Kế hoạch sàng lọc rẻ** (không flow đầy đủ): các bước, tag, thời gian ước lượng, **dự đoán số cụ thể + ngưỡng PASS đăng ký trước** (stub `dout0[7][7]`, net `_16400_`, net `net6044`, và `CTS_CLK_MAX_WIRE_LENGTH=600` tại stage 40: hold/latency/skew). Cổng dừng cứng.
4. **Dự báo phần dư trung thực** (S/C còn lại sau một lượt, so với mức cần 326/259 giảm), và **điều kiện mở full 1** (đã chốt trước: phần dư dự báo ≤ 60 slew và ≤ 60 cap, không UNKNOWN).
5. **Hướng khác ngoài danh sách** (nếu có) và **hướng nên bỏ**, mỗi hướng có xác suất kèm cách tính, không dùng số lạc quan chưa hiệu chuẩn.
6. Mục **Đã kiểm / Chưa kiểm** tách riêng; số không đo được là CHƯA KIỂM, không bao giờ 0.

## Vòng 2 — mỗi AI viết `AI/T051-HOP2-<tên>.md` (< 70 dòng)
Đọc ba bài còn lại. (i) đồng ý (trích dòng); (ii) sai/thiếu căn cứ (tự kiểm số); (iii) chọn kế hoạch sàng lọc cuối cùng (một, có thể ghép) và nêu ngưỡng nào bất đồng; (iv) cuối: `HOP2-DONE`.

## Vòng 3 — viết đề (tuần tự, sau vòng 2)
- codexA: viết `AI/T051-DE.md` (khuôn như `AI/T050-DE.md`, ≤ 250 dòng) từ phần đồng thuận; chỗ bất đồng chọn phương án chặt hơn và ghi rõ. Dòng cuối `T051-DE: DONE`.
- codexB: rà `AI/T051-DE.md` theo bốn bài vòng 1 và vòng 2, ghi `AI/T051-DE-RASOAT.md`; dòng cuối `T051-DE-REVIEW: PASS|FAIL|CANNOT-VERIFY`. Không sửa DE.
