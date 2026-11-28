# T046 HỌP: giải quyết slew (tiêu chí 10e) — đề chung cho bốn AI

Ngày 2026-11-19. Người triệu tập: Quân. Điều phối và duyệt cuối: Claude. Bốn người dự: codexA, codexB, agy (Gemini), agy2 (Gemini).
Đây là cuộc họp BẰNG FILE: mỗi người viết ý kiến vào file của mình, vòng 2 đọc ý kiến người khác và phản biện, Claude tổng hợp.

## Bài toán
Bản giữ T042-d: tiêu chí 10 (a)-(d) đạt (Magic ngoài macro 0 sau lượt 2026-11-19), chỉ còn (e): 351 chân max slew và 284 chân max cap
vi phạm ở góc `max_ss` (ngoài 208 chân macro được nêu tên). Đã thử và KHÔNG đạt: T043 (hai probe), T044 H1 (Probe 2 tốt nhất: slew 351->296,
cap 284->285, nhưng thêm 357 bộ vi phạm mới), T045 ECO 1 (gãy ODB-0370, không có số liệu điện).

## Ràng buộc (không thương lượng)
- Chip giữ nguyên chức năng: không sửa `SoC/rtl/nna*.sv`, `SoC/rtl/third_party/picorv32.v`, firmware, `SPEC.md`. Mọi đề xuất chạm RTL, floorplan,
  vị trí macro, SDC, ngưỡng, phải ghi riêng là "cần Quân mở điều cấm" và nói chức năng/thời gian có đổi không.
- Không ghi khóa API/token/mật khẩu. Không commit, không push, không chạy OpenLane/Docker/Magic/STA: CHỈ đọc báo cáo trong repo và viết ý kiến.
- Không báo "đạt" khi chưa chạy lệnh thật; mọi dự đoán gọi là dự đoán, nêu riêng điều đã kiểm (có số liệu đọc được) và chưa kiểm.
- Còn lượt thử rất ít: tối đa 1 lượt ECO + 1 lượt flow đầy đủ nữa. Một đề xuất phải kèm bài thử NHỎ (một net, vài phút) chạy trước.

## Tài liệu nên đọc (đọc những gì cần, không bắt buộc hết)
`AI/T046-TIEPTUC.md`, `AI/T044-H1-BAOCAO.md` (mục 9-15), `AI/T044-H1-RASOAT-DE.md`, `AI/T045-BAOCAO.md`, `AI/T045-RASOAT-DE.md`, `AI/T043-*`,
`SoC/SO-TAY-HOC.md` (L54-L63), `SoC/reports/m6-l2/soc-T042/`, `SoC/reports/m6-l2/soc-T044-H1/`, `SoC/reports/m6-l2/soc-T045/`.

## Mỗi người trả lời đúng khuôn này (tiếng Việt, ngắn, dưới 120 dòng)
1. **Nguyên nhân gốc** của 351 slew và 284 cap, dựa trên số liệu đọc được (loại net, độ dài dây, ai lái, số tải, cell nào). Ghi rõ cái nào là suy đoán.
2. **Vì sao ba lượt trước không đạt** (một câu mỗi lượt) và bài học chung.
3. **Tối đa 3 phương án**, xếp theo xác suất thành công. Mỗi phương án: làm gì cụ thể; có chạm điều cấm không; dự đoán số slew/cap sau đó và vì sao
   (con số kèm cách tính); chi phí (số lượt ECO/flow, giờ máy); rủi ro lớn nhất; bài thử nhỏ một net để kiểm trước.
4. **Phương án "chốt trung thực"**: nếu (e) không đạt được, ngoại lệ có căn cứ nào đủ để ghi vào SPEC (nêu số chân, lý do vật lý, vì sao không ảnh hưởng chức năng).
5. **Khuyến nghị một dòng**: nên đuổi tiếp hay chốt? Nếu đuổi, phương án nào trước?
6. Cuối file: danh sách "Đã kiểm" và "Chưa kiểm".

## Vòng 2 (phản biện)
Đọc ba file ý kiến còn lại `AI/T046-HOP-<tên>.md`, viết `AI/T046-HOP2-<tên>.md`: (i) chỗ nào đồng ý, (ii) chỗ nào sai hoặc thiếu căn cứ (trích dòng),
(iii) phương án nào của người khác bạn sẽ chọn và vì sao, (iv) bạn có đổi khuyến nghị không. Dưới 60 dòng.
Cuối file một dòng: `HOP2-DONE`.

## Chế độ nghiên cứu sâu (Quân yêu cầu)
Dùng mức suy luận cao nhất của mô hình. Đọc nguồn gốc, không chỉ tóm tắt; tự rút số liệu thô bằng Python chỉ đọc; mỗi khẳng định kỹ thuật có nguồn (file:dòng hoặc tài liệu chính thức) hoặc ghi 'suy đoán'. Giới hạn 120 dòng vẫn giữ: sâu ở phân tích, gọn ở trình bày.
