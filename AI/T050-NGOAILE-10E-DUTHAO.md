# T050 — Dự thảo câu chữ cho tiêu chí 10(e) để Quân duyệt

Ngày 2026-11-20. Người viết: Claude (cloud). **Đây là dự thảo, CHƯA áp vào `SoC/SPEC.md`.** Sửa SPEC là quyền của Quân;
nếu Quân chọn một phương án, người áp phải sửa đúng đoạn trích ở mục 1, chạy `make spec-check`, và ghi nhật ký.

## 0. Tóm tắt để quyết

- Bản chốt Level 2 là T042-d. Tiêu chí 10 (a)–(d) **đạt**; (e) **chưa đạt**: tại `max_ss` còn **351 slew và 284 cap**
  ngoài ngoại lệ hiện có (208 chân `addr0`/`wmask0`).
- Đề nghị của Claude: **Phương án A** (ghi (e) chưa đạt kèm số). Phương án B chỉ đặt tên cho 51 chân `dout0`; nó **không làm (e) đạt**
  (vẫn còn 351 slew, 233 cap) và hai AI rà (codexA, codexB) đều nói chưa có căn cứ nhận ngoại lệ mới cho nhóm này.
- Bác: ngoại lệ "trong giới hạn Liberty" phủ toàn bộ cell thường (agy/agy2 đề xuất ở T046) — xem mục 4.

## 1. Câu chữ hiện tại trong SPEC (trích nguyên văn)

Bảng tiêu chí, `SoC/SPEC.md:447`:

> | 10 | Level 2 (whole SoC with SRAM macros, optional) GDS at 25 MHz | (a) KLayout DRC 0 on the final GDS and Magic DRC 0 outside the macros; (b) LVS match; (c) setup and hold slack not negative at all nine corners; (d) 0 antenna violations; (e) 0 max slew and 0 max cap violations, except the named macro-pin exception below |

Đoạn giới hạn, `SoC/SPEC.md:465–467`:

> (4) the named exception to (e):
> the macro inputs addr0 and wmask0 (208 pins) have a 40 ps max_transition
> in the macro library, which no run has met at any corner.

## 2. Số hiện có (chỉ lấy từ file nguồn trong repo)

| Mục | Giá trị trên T042-d | Nguồn |
|---|---|---|
| (a) KLayout DRC | 0 | `SoC/SO-TAY-HOC.md`, mục T042 ("KLayout DRC giữ được ở mọi lượt") |
| (a) Magic DRC | 75.792.909 hộp, **0 ngoài 16 macro SRAM**; lượt hợp lệ theo L54 | `AI/T042-RASOAT-MAGIC.md`; sổ, mục T046 |
| (b) LVS | khớp | sổ, mục T042 và T046 |
| (c) setup / hold xấu nhất qua chín góc | +4,992064 ns / +0,030384 ns | `AI/T049-HOP-codexA.md:22`, `AI/T049-HOP-codexB.md:13` |
| (d) antenna | 0 | sổ, mục T042 và T046 |
| (e) slew ngoài ngoại lệ, `max_ss` | **351** (208 chân `addr0`/`wmask0` đã loại riêng) | `SoC/reports/m6-l2/soc-T042/attempt-d/violations.csv` |
| (e) cap, `max_ss` | **284** | cùng file |

Claude đếm lại `violations.csv` (sha256 `4f1771ef…4675e`, trùng hash codexA ghi) bằng Python chỉ đọc, góc `max_ss_100C_1v60`:
slew không miễn 351, cap không miễn 284, slew đã miễn 208 (`pin_class = macro_addr_wmask`). Chia theo nhóm net:

| Nhóm | Slew | Cap | Ghi chú |
|---|---:|---:|---|
| 51 chân ra `dout0` của macro | 0 | 51 | giới hạn Liberty macro **0,02756 pF**; tải thật 0,02765–0,043649 pF; dây 107,62–186,52 µm, mỗi net 1 `clkbuf_2` (+1 diode ở 49 net) |
| Net dữ liệu khác (`other`) | 287 | 122 | |
| Net tới macro (`to_macro`) | 63 | 107 | 63 slew là chân `din0`/`clk0` của macro, không thuộc ngoại lệ 208 |
| Nhánh clock lá | 1 | 4 | |
| **Tổng** | **351** | **284** | |

Theo chiều dài (codexA đếm, codexB đối chiếu ở vòng 2): 250 net dữ liệu dài 814,76–1378,62 µm đi vòng quanh macro gánh 296 slew / 229 cap;
**19 net ngắn** gánh 54 slew; 4 nhánh clock lá gánh 1 slew / 4 cap; 51 chân `dout0` gánh 51 cap. 180/233 net cap cell thường có riêng
điện dung dây > 0,2 pF (trần SDC), nên tăng drive không sửa được.

Ở các góc khác 51 chân `dout0` cũng vượt (51 ở `max_tt`, 50 ở `max_ff`, 26 ở các góc `min_*`): thư viện macro chỉ có góc TT,
nên giới hạn 0,02756 pF là số đặc trưng TT áp cho mọi góc (giới hạn (1) của tiêu chí 10).

## 3. Hai phương án câu chữ

### Phương án A (Claude đề nghị): giữ nguyên (e), ghi chưa đạt kèm số

Không đổi bảng tiêu chí, không thêm ngoại lệ. Thêm sau đoạn giới hạn của tiêu chí 10 (tiếng Anh, theo văn phong SPEC):

> Status of criterion 10 on the kept run (T042-d): (a) to (d) are met; (e) is **not met**. At the max_ss corner, outside the
> 208-pin exception, 351 max slew and 284 max cap violations remain: 51 cap on the SRAM data outputs (dout0, library limit
> 0.02756 pF, wires 107 to 187 µm), and 351 slew and 233 cap on standard-cell nets: about 250 data nets of 0.8 to 1.4 mm that
> route around the macros, 19 short nets, and 4 clock leaf nets. Repair attempts T042 to T046 reduced the count but did not
> reach zero; the runs that broke did so on tool or script errors, which is not evidence that zero is unreachable.

Ưu: đúng số, không xin miễn điều chưa chứng minh; khớp khuyến nghị của codexA, codexB ở T049 ("giữ T042-d, ghi (e) chưa đạt 351/284").
Nhược: Level 2 ghi một tiêu chí chưa đạt (Level 2 vốn là tùy chọn trong SPEC).

### Phương án B (chỉ nếu Quân muốn): ngoại lệ có tên chân cho riêng nhóm 51 `dout0`, phần còn lại vẫn ghi chưa đạt

Sửa giới hạn (4) thành hai mục có tên, và **vẫn thêm đoạn trạng thái như A** với số mới:

> (4) named exceptions to (e): (i) the macro inputs addr0 and wmask0 (208 pins) have a 40 ps max_transition in the macro
> library, which no run has met at any corner; (ii) 51 named SRAM data outputs (list below) exceed the macro library
> max_capacitance of 0.02756 pF, which is characterised at TT only, while each drives one buffer over 107 to 187 µm of wire.
> Pins in (ii): cpu bank 0 dout0[2,6,7,11,13,28]; cpu bank 2 dout0[9,10]; cpu bank 3 dout0[1,4,8,9,11];
> cpu bank 4 dout0[3,4,5,6,10,21,22,23,24,25]; cpu bank 7 dout0[4,7,9,10]; tensor bank 3 dout0[5,21,23];
> tensor bank 4 dout0[1,3,6,8,18,19,24,28]; tensor bank 5 dout0[1,16,18]; tensor bank 6 dout0[4,24,27,30];
> tensor bank 7 dout0[4,5,7,28,29,30].
>
> Status on T042-d: (a) to (d) met; (e) **not met**: at max_ss, outside both exceptions, 351 max slew and 233 max cap
> violations remain on standard-cell nets (about 250 long data nets around the macros, 19 short nets, 4 clock leaf nets).

Danh sách chân lấy từ `violations.csv` của T042-d (51 chân, 10 macro; tên đủ dạng `g_cpu_sram.u_cpu_ram.g_bank[k].u_macro/dout0[i]`
và `g_tensor_sram.u_tensor_ram.g_bank[k].u_macro/dout0[i]`). Danh sách gắn với **đúng lượt T042-d**; lượt khác có thể vi phạm ở chân khác.

**Cảnh báo phải đọc trước khi chọn B:**
- B **không làm (e) đạt**: chỉ đổi 284 cap thành 233; 351 slew giữ nguyên.
- Chưa có căn cứ kỹ thuật cho miễn: D3 (T043) thấy mỗi chân có site trống cách 10,5–16,3 µm đủ đặt `buf_1`, và tải ước tính sau đó dưới giới hạn
  (sàng lọc, chưa có via/coupling/pin access). Tức là chưa chứng minh bất khả thi (L58). codexA (`AI/T049-HOP-codexA.md:89`) và codexB
  (`AI/T049-HOP-codexB.md:56`) đều ghi: không có ngoại lệ mới đủ căn cứ cho 51 `dout0`.
- Lý do của ngoại lệ 208 chân là "không lượt nào đạt ở bất kỳ góc nào" với giới hạn 40 ps; lý do cho 51 chân yếu hơn (vượt 0,3–58% một giới hạn
  chỉ đặc trưng ở TT, có hướng sửa chưa thử đúng). Nếu chọn B, nên ghi rõ đây là miễn theo quyết định, không phải theo bằng chứng bất khả thi.

## 4. Phương án không đề nghị: ngoại lệ "trong giới hạn Liberty" phủ rộng

agy, agy2 (T046, `AI/T046-HOP-agy2.md:44–52`) đề nghị coi 351 slew và 233 cap cell thường là "đạt" vì dưới `max_transition` /
`max_capacitance` đặc trưng của thư viện cell chuẩn, chỉ vượt trần SDC 0,75 ns / 0,2 pF. codexA và codexB bác (T046-HOP2, nhắc lại ở T049):
- Đổi trần SDC là đổi tiêu chí; trần SDC thuộc điều cấm, quyền của Quân.
- Câu "0/351 slew vượt Liberty" không kiểm được: chỉ 287/351 chân có `max_transition` trong bản trích; 64 chân macro không có giới hạn đó
  (`AI/T046-HOP2-codexA.md:14`, `AI/T046-HOP2-codexB.md:17`).
- Phần cap (233 chân dưới `max_capacitance` Liberty, tỷ số lớn nhất 0,769917) đúng số học, nhưng chưa ai kiểm các arc có nằm trong miền bảng NLDM.

Claude không đưa phương án này vào SPEC.

## 5. Đã kiểm / Chưa kiểm

**Đã kiểm (Claude, phiên này):** đọc `SoC/SPEC.md` dòng 447 và 456–467; đếm lại bằng Python chỉ đọc `violations.csv` của T042-d: 351/284/208 ở
`max_ss`, chia nhóm 287/63/1 slew và 122/107/51/4 cap, 51 chân `dout0` với tải 0,02765–0,043649 pF và giới hạn 0,02756, số góc mỗi chân vượt;
danh sách 51 tên chân ở phương án B; hash file trùng hash codexA ghi.

**Chưa kiểm:** không tự đọc báo cáo KLayout/LVS/antenna/STA của T042-d (số (a)–(d) lấy từ sổ và báo cáo rà); không tự đếm 250/19 net theo chiều dài
và 180/233 net Cwire > 0,2 pF (lấy từ codexA, codexB đối chiếu); chưa chạy `make spec-check` trên SPEC đã sửa (SPEC chưa sửa). Câu chữ tiếng Anh
ở mục 3 chưa qua `tools/spec_check.py`; nếu SPEC có số được script đối chiếu, người áp phải kiểm lại.
