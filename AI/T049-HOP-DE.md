# T049 HỌP: còn phương pháp nào khả quan cho tiêu chí 10e? — đề chung cho bốn AI

Ngày 2026-11-20. Quân triệu tập; Claude điều phối và duyệt cuối. Dự: codexA, codexB, agy, agy2. Họp bằng file, hai vòng như T046/T047.
Chế độ nghiên cứu sâu, mức suy luận cao nhất; mỗi khẳng định kỹ thuật có nguồn (file:dòng hoặc tài liệu chính thức) hoặc ghi "suy đoán".

## Bằng chứng ĐO THẬT mới (đọc và kiểm lại bằng Python chỉ đọc trước khi dùng)
- T042-d: 351 slew + 284 cap ở `max_ss`; nhóm: 51 chân `dout0` macro (giới hạn Liberty macro 0,02756 pF), 233 cap + 351 slew của cell thường trên net vòng macro dài 0,8–1,4 mm (trần SDC 0,2 pF/0,75 ns).
- T040–T046: vá bằng buffer (đặt theo chiều dài dây, ECO sau DRT) giảm được một phần (351→296 slew ở T044 P2) nhưng sinh vi phạm mới (357 bộ); các lượt T043/T045/T046 gãy vì lỗi công cụ/script, KHÔNG chứng minh bất khả thi.
- T047 (sàng lọc bố cục thuần cấu hình, đo thật stage 23): s2 (cặp hàng đối mặt, die 3460×3100) chỉ đưa N600 từ 250 xuống 217 (cần ≤50), tổng dây +6,7%; s1 trượt G7 (+2,9%) và G9 (95 cell trong hộp cấm).
- T048 (phân cụm cell theo bank, B0 offline, "trần lý thuyết" đặt mọi cell đúng đích bỏ qua legalization): vẫn N600=207 (≤50), vòng 84–93 (≤25), p95 2780 µm (≤550), HPWL +31–36%, N600 toàn chip +423..+479. **122/122 liên kết hai bank** (flop lái chân `din0` của bank k và k+4 cùng cột) vẫn >600 µm: cận dưới hình học do vị trí chân macro cố định (ví dụ `din0[11]` ≥917 µm). Bản đồ cụm có `d_two_bank_lower_bounds`.
- Tâm chân macro nằm trong thân macro (OBS li1..met4), đầu mút phải chiếu lên cạnh (Phụ lục A của AI/T047-DE.md). Báo cáo/bản rà: AI/T047-SANGLOC2-*.md, AI/T048-SANGLOC-*.md. Lưu ý bản rà T048 FAIL vì người làm thêm luật mức 2 (226 thay 230 cell), số đo vẫn tái hiện đúng.
=> Kết luận tạm: nếu giữ nguyên 16 macro, kiến trúc bank và đường dữ liệu RTL, thì dây dài giữa chân macro cố định là cận dưới hình học; đổi bố cục/cụm cell không rút được. Các hướng còn lại phải đổi **điều gì đó khác**: buffer đúng cách trên dây dài, hoặc đổi cách dữ liệu đi (RTL), hoặc đổi cách chia macro.

## Ràng buộc
- **Chức năng giữ nguyên là điều kiện cứng:** `make check lint`, `make rtl-test`, `make soc-test`, `make soc-mnist SOC_IMAGES=100 SOC_CIMAGES=2` (độ chính xác MNIST như cũ), `make soc-synth`, tự kiểm `make spec-check`; formal/UVM/mutation nếu động chạm khối đã kiểm bằng chúng (nêu rõ).
- **Điều cấm mới mở, CÓ ĐIỀU KIỆN:** RTL (`SoC/rtl/soc/*`, `nna*.sv`) được phép đổi CHỈ nếu mỗi thay đổi có kế hoạch chứng minh tương đương chức năng (kiểm trước/sau bằng test hiện có + mô phỏng so sánh cycle-accurate hoặc ghi rõ thay đổi độ trễ và vì sao firmware/độ chính xác không đổi), và nêu cái giá (số chu kỳ, diện tích). Đổi số bank/cách chia macro cũng thuộc nhóm này. `picorv32.v` (bên thứ ba) vẫn cấm.
- **Vẫn cấm:** trần SDC (0,2 pF/0,75 ns) và `SoC/SPEC.md` (đổi trần là đổi tiêu chí, quyền của Quân). Ngoại lệ Liberty rộng của agy/agy2 ở T046 chưa được nhận.
- **Ngân sách:** 2 lượt flow đầy đủ + 1 lượt Magic (chưa tiêu lượt nào), T042-d giữ nguyên làm bản chốt, không ghi đè. Sàng lọc rẻ không tính ngân sách nhưng phải theo giao thức T047/T048 (chạy khô chỉ-đọc trong cùng image, đăng ký dự đoán số trước khi chạy, hiệu chuẩn phép đo trên dữ liệu T042-d, mỗi tag một lần, ngưỡng và cổng đăng ký trước).
- Chỉ đọc báo cáo trong repo và viết ý kiến; KHÔNG chạy docker/openlane/magic, KHÔNG commit/push, KHÔNG ghi khóa/token. Dự đoán gọi là dự đoán; không báo "đạt" khi chưa chạy.

## Hướng gợi ý (không bắt buộc, được đề xuất hướng khác, nên có ít nhất một hướng KHÔNG nằm trong danh sách này)
1. **Buffer đúng cách trên bố cục T042-d** (ECO có hướng ở các điểm quanh góc macro): các lượt trước gãy vì công cụ, chưa chứng minh vật lý bất khả thi; cận dưới hình học không cấm buffer chia dây (nó chỉ cấm dây ngắn). Cần một cơ chế không sinh 357 vi phạm mới và không gãy `ODB-0370`/API.
2. **Chèn thanh ghi/pipeline** trên đường dữ liệu bank↔lõi (RTL): cắt dây dài thành các chặng ngắn, mỗi chặng có buffer; cái giá là độ trễ.
3. **Đổi giao diện bank** (ví dụ tách `din0` hoặc ghép dữ liệu để chân hai bank cùng cột không phải nối cùng một flop; hoặc bank có thanh ghi cục bộ ở phía macro).
4. **Đổi cách chia macro** (ví dụ ít bank hơn nhưng bus rộng hơn, hoặc ghép CPU/tensor khác), nêu cái giá diện tích/điện.
5. Kết hợp, hoặc hướng khác (nêu rõ cơ chế, không chạm cấm cứng).

## Mỗi người trả lời đúng khuôn này (tiếng Việt, dưới 130 dòng)
1. **Hiểu lại bài toán từ số đo:** cận dưới hình học là gì, vì sao nó (không) cấm buffer chia dây, cái gì thật sự chưa được thử đúng (ghi rõ lượt nào gãy vì công cụ).
2. **Tối đa 3 phương pháp, xếp theo xác suất** (xác suất là ước lượng, kèm căn cứ số, không bịa): làm gì cụ thể, chạm file nào, có đổi RTL không, kế hoạch chứng minh chức năng giữ nguyên, dự báo slew/cap `max_ss` sau đó (con số kèm cách tính từ dữ liệu), rủi ro mất (a)–(d) (setup 4,99 ns, hold 0,03 ns, antenna, DRC quanh macro), giờ máy và số lượt flow.
3. **Sàng lọc rẻ cho mỗi phương pháp** (không tính ngân sách): chạy gì, đo gì, ngưỡng "đáng chạy flow đầy đủ", dự đoán đăng ký trước, điều kiện dừng sớm, bài học L61–L66 áp dụng thế nào (thử cổng trên dữ liệu đã lưu, chạy khô binding, định nghĩa đo thử trước).
4. **Phương pháp nào nên bỏ hẳn** và vì sao (dựa trên số đo T047/T048).
5. **Khuyến nghị một dòng**: đuổi tiếp (phương pháp nào trước) hay chốt T042-d; nếu chốt, ngoại lệ có căn cứ nào đủ.
6. Cuối file: Đã kiểm / Chưa kiểm.

## Vòng 2 (phản biện)
Đọc ba file `AI/T049-HOP-<tên>.md` của người khác; ghi `AI/T049-HOP2-<tên>.md` dưới 60 dòng: (i) đồng ý, (ii) sai/thiếu căn cứ (trích dòng, kiểm số bằng Python chỉ đọc), (iii) phương pháp nào của người khác bạn chọn, (iv) có đổi khuyến nghị không. Cuối file một dòng `HOP2-DONE`.
