# Sổ tay học: SoC PicoRV32 + bộ tăng tốc CNN

Cập nhật lần cuối: 2026-11-11 (sau việc T016, đặc tả v0.2). Người giữ sổ: Claude.

## 0. Sổ này dùng thế nào

**Dành cho Quân:** đây là nơi ghi lại dự án được làm ra như thế nào, mỗi lỗi
sinh ra từ đâu và được xử lý ra sao, để học lại và trả lời được khi phỏng vấn.

**Dành cho AI giảng bài (GPT):** khi Quân hỏi về dự án, hãy dùng sổ này làm
nguồn. Quy tắc giảng:

- Quân là sinh viên năm 4 Kỹ thuật Máy tính, chưa chuyên sâu IC. Giảng từ cơ
  bản, định nghĩa mọi thuật ngữ lần đầu xuất hiện.
- Mỗi lỗi giảng theo đúng thứ tự trong mục 4: hiện tượng, vì sao sinh ra,
  xung đột với cái gì, lý thuyết đứng sau, ví dụ bằng số, cách sửa, bài học.
- Có hình hoặc timing diagram khi nói về tín hiệu. Cuối mỗi phần hỏi lại 2–3
  câu trắc nghiệm tiếng Anh để kiểm tra.
- Chỉ nói những gì sổ này và `SPEC.md` ghi. Điều chưa có trong sổ thì nói rõ
  là chưa có, không tự bịa số liệu hay kết quả.

**Quy tắc cập nhật (cho Claude):** sửa sổ này mỗi khi (a) một việc trong
`AI/_nhom/TASKS.md` được duyệt, (b) một AI rà soát tìm ra lỗi, (c) một lệnh
thật thất bại vì lý do đáng học, (d) xong một mốc. Mỗi lần sửa thì đổi dòng
"Cập nhật lần cuối", thêm dòng vào mục 2 và thêm mục lỗi vào mục 4.

## 1. Quy trình tạo ra thành phẩm

Thành phẩm cuối là một repo chứa: RTL của SoC, môi trường kiểm chứng, firmware,
bản vẽ chip (GDS) và bảng số liệu. Đường đi từ ý tưởng đến đó:

```
Ý tưởng -> Đặc tả -> Rà đặc tả -> Mô hình chuẩn -> RTL -> Kiểm chứng
                                                             |
        Bản ghi kết quả <- Thiết kế vật lý <- Ghép SoC <-----+
```

| Bước | Làm gì | Vì sao phải có | Trong dự án này |
|---|---|---|---|
| Đặc tả | Viết ra chip làm gì, giao tiếp thế nào, thế nào là xong | Mọi người (và mọi AI) cùng xây một thứ | `SPEC.md` |
| Rà đặc tả | Người khác đọc để tìm chỗ mơ hồ, mâu thuẫn | Sửa trên giấy rẻ hơn sửa RTL hàng chục lần | Việc T016 |
| Mô hình chuẩn | Viết phần mềm tính ra đáp án đúng | Có cái để so khi kiểm chứng phần cứng | Mốc M1 |
| RTL | Mô tả mạch bằng SystemVerilog | Đây là thiết kế thật | Mốc M2 |
| Kiểm chứng | UVM, assertion, formal, coverage | Chứng minh mạch làm đúng đặc tả | Mốc M3 |
| Ghép SoC | Nối CPU, RAM, bộ tăng tốc, UART; chạy firmware | Khối đúng riêng lẻ chưa chắc đúng khi ghép | Mốc M4, M5 |
| Thiết kế vật lý | Tổng hợp, đặt và đi dây, kiểm DRC/LVS/timing | Biến RTL thành hình học sản xuất được | Mốc M6 |
| Ghi kết quả | README, bảng số liệu, cách chạy lại | Người khác kiểm lại được | Mốc M7 |

Cách phân công (từ 11/11/2026):

| Bên | Vai trò |
|---|---|
| Claude | Giám sát: viết đề bài có tiêu chí hoàn thành, duyệt bằng lệnh thật, giữ sổ này |
| Gemini 4 Argon | Rà đặc tả, viết code nháp theo đề |
| GPT/Codex | Chạy lệnh, build, test; giảng bài cho Quân từ sổ này |
| Gemini 3.8 Flash | Đọc và tóm tắt tài liệu dài |
| Quân | Duyệt từng mốc, quyết định việc cần hỏi (push, cài đặt, xóa) |

Vòng lặp của một việc: Claude viết đề -> AI làm -> AI nộp báo cáo có dòng
`KẾT QUẢ: PASS/FAIL` -> Claude chạy lại lệnh để kiểm -> đạt thì duyệt, chưa
đạt thì trả lại (tối đa 2 lần) -> ghi bài học vào sổ.

## 2. Nhật ký tiến độ

| Ngày | Việc | Kết quả |
|---|---|---|
| 2026-11-11 | Chốt hướng dự án, viết đặc tả v0.1 | Quân duyệt |
| 2026-11-11 | Kiểm tra môi trường (T015) | Verilator, Yosys, SymbiYosys, GCC RISC-V, Vivado có sẵn; cài thêm PyTorch |
| 2026-11-11 | Gemini Argon rà đặc tả (T016) | 15 phát hiện; đều đưa vào đặc tả v0.2, trong đó 1 phát hiện bị nói quá mức (L01) |

Mốc hiện tại: chưa bắt đầu M0.

## 3. Xử lý kết quả rà soát của AI thế nào

AI rà soát gần như lần nào cũng trả về một danh sách lỗi. Trong nghề, việc
này gọi là *review triage* (phân loại góp ý), và làm với góp ý của đồng nghiệp
cũng y như vậy. Không sửa ngay theo danh sách, mà đi qua bốn bước:

1. **Kiểm lại từng phát hiện có thật không.** Đọc lại đặc tả hoặc chạy lệnh.
   AI có thể sai, hoặc đúng hướng nhưng nói quá mức (xem L01).
2. **Xếp loại.** Chặn thiết kế (phải sửa trước khi đi tiếp), mơ hồ (phải chốt
   một lựa chọn), rủi ro (ghi lại và có phương án lùi), hoặc bỏ qua (kèm lý do).
3. **Sửa ở đúng tầng.** Lỗi của đặc tả thì sửa đặc tả trước, rồi mới đến code.
   Sửa thẳng trong code mà không sửa đặc tả thì hai bên lệch nhau.
4. **Ghi lại.** Phát hiện nào, quyết định gì, vì sao. Điều chưa kiểm chứng
   được thì ghi rõ là chưa kiểm chứng.

Kết quả phân loại T016:

| Loại | Số lượng | Ví dụ |
|---|---|---|
| Chặn thiết kế | 3 | L01 chia RAM, L02 làm tròn, L03 kích thước lẻ |
| Mơ hồ cần chốt | 9 | L04 bố cục bộ nhớ, vị trí bit thanh ghi, giao thức cổng nhớ |
| Rủi ro | 3 | L06 formal, kích thước SRAM macro (chưa kiểm chứng) |
| Bỏ qua | 0 | |

Một quy tắc rút ra từ các kỳ trước của nhóm: AI viết code đúng nhưng hay tự
tính sai đáp án test vì không chạy được lệnh. Vì vậy code của AI nào cũng phải
được một bên khác **chạy thật** rồi mới duyệt.

## 4. Sổ lỗi

Mỗi lỗi ghi theo cùng một khuôn. Mã lỗi `Lxx` dùng để nhắc lại về sau.

### L01 — CPU và bộ tăng tốc tranh nhau một RAM

- **Phát hiện bởi:** Gemini Argon, rà đặc tả (T016). **Tầng:** kiến trúc.
- **Hiện tượng:** đặc tả v0.1 có một RAM dữ liệu dùng chung. Khi bộ tăng tốc
  (NNA) chạy, nó giữ độc quyền RAM đó, CPU truy cập vào thì bị giữ lại chờ.
- **Vì sao sinh ra:** người viết chỉ nghĩ đến dữ liệu của mạng nơ-ron (ảnh,
  trọng số) mà quên rằng *stack* của CPU cũng nằm trong RAM dữ liệu. Stack là
  vùng nhớ chương trình C dùng để lưu biến cục bộ và địa chỉ quay về mỗi lần
  gọi hàm, nên gần như lệnh nào cũng đụng tới.
- **Xung đột:**

  ```
  CPU: ghi CTRL.start -> gọi hàm chờ -> cần stack -> RAM đang bị NNA giữ -> đứng
  NNA: ............... đang chạy, giữ RAM .................... xong -> nhả RAM
  ```

  Gemini gọi đây là "treo CPU". Kiểm lại thì chính xác hơn là: CPU **đứng cho
  đến khi NNA xong**, rồi chạy tiếp. Chỉ treo vĩnh viễn nếu NNA không bao giờ
  xong (cấu hình sai hoặc có lỗi), vì lúc đó CPU không thể chạy lệnh ghi
  `soft_reset` để cứu. Hậu quả thật gồm: mất đường thoát khi có sự cố, vòng
  chờ và ngắt trở nên vô nghĩa, CPU không làm được việc gì song song.
- **Lý thuyết:** đây là *tranh chấp tài nguyên dùng chung* (resource
  contention). Khi hai bên cùng cần một tài nguyên, có ba cách: tách tài
  nguyên, chia thời gian qua bộ phân xử (arbiter), hoặc cho một bên chờ. Cho
  chờ chỉ an toàn khi bên chờ không nắm thứ mà bên kia cần để kết thúc; nếu có
  thì thành *deadlock* (khóa chết: hai bên chờ nhau mãi).
- **Ví dụ đời thường:** bếp chỉ có một cái thớt. Phụ bếp mượn thớt để thái cả
  rổ rau; đầu bếp cần thớt cho từng thao tác nhỏ nên đứng chờ. Nếu phụ bếp bị
  kẹt, đầu bếp cũng không với được cái chuông gọi người vì chuông để trên thớt.
- **Cách sửa (đặc tả v0.2, mục 4):** tách hai RAM. *CPU RAM* chứa code, biến
  và stack; *tensor RAM* chỉ chứa ảnh, trọng số, kết quả trung gian và là thứ
  duy nhất NNA được giữ. Firmware không được đụng tensor RAM khi NNA đang chạy.
- **Bài học:** với mỗi tài nguyên dùng chung, liệt kê *mọi* bên dùng nó, kể cả
  bên dùng ngầm như stack. Và khi nhận góp ý của AI, kiểm lại mức độ trước khi
  tin nguyên văn.

### L02 — "Làm tròn" không đủ rõ để khớp từng bit

- **Phát hiện bởi:** Gemini Argon (T016). **Tầng:** đặc tả số học.
- **Hiện tượng:** v0.1 ghi "dịch phải có làm tròn" mà không ghi công thức.
- **Vì sao sinh ra:** với người đọc, "làm tròn" nghe đã đủ. Nhưng phần cứng và
  mô hình chuẩn do hai bên viết, mỗi bên có thể chọn một kiểu.
- **Xung đột:** tiêu chí của dự án là RTL khớp mô hình chuẩn **từng bit**. Lệch
  1 đơn vị ở một lớp là mọi phép so sánh phía sau đều báo sai.
- **Lý thuyết:** mạng dùng số nguyên 8 bit (lượng tử hóa int8). Sau khi nhân
  và cộng dồn, kết quả là số 32 bit, phải chia cho `2^shift` để về lại 8 bit.
  Chia bằng dịch phải số học (`>>>`) thì luôn làm tròn *xuống*; muốn làm tròn
  đến số gần nhất thì cộng thêm một nửa trước khi dịch.
- **Ví dụ bằng số** (`shift = 1`, tức chia 2):

  | acc | Cắt cụt `acc >>> 1` | Cộng nửa rồi dịch `(acc + 1) >>> 1` |
  |---|---|---|
  | 5 | 2 | 3 |
  | -5 | -3 | -2 |

- **Cách sửa (v0.2, mục 5):** ghi hẳn công thức
  `v = (acc + (1 << (shift-1))) >>> shift`, và `shift = 0` thì giữ nguyên.
- **Bài học:** chỗ nào hai bên phải ra cùng một con số thì đặc tả ghi công
  thức, không ghi bằng lời.

### L03 — Kích thước lẻ khi gộp 2x2

- **Phát hiện bởi:** Gemini Argon (T016). **Tầng:** đặc tả thuật toán.
- **Hiện tượng:** lớp 2 nhận ảnh 13x13, tích chập 3x3 cho ra 11x11, rồi gộp
  (max-pool) 2x2. v0.1 ghi đầu ra 5x5 mà không nói hàng và cột thứ 11 đi đâu.
- **Lý thuyết:** tích chập 3x3 không đệm làm mỗi chiều giảm 2 (13 -> 11). Gộp
  2x2 bước 2 lấy giá trị lớn nhất của mỗi ô 2x2, nên mỗi chiều chia đôi. 11
  không chia hết cho 2, phải chọn: bỏ phần dư, hoặc đệm thêm.
- **Cách sửa (v0.2, mục 5):** bỏ hàng và cột cuối, kích thước ra bằng phần
  nguyên của một nửa: `floor(11 / 2) = 5`.
- **Bài học:** tính tay kích thước qua từng lớp trước khi viết bất cứ gì, và
  nêu rõ cách xử lý phần dư.

### L04 — Thiếu bố cục dữ liệu trong bộ nhớ

- **Phát hiện bởi:** Gemini Argon (T016). **Tầng:** giao diện phần cứng với
  phần mềm.
- **Hiện tượng:** v0.1 không nói một ảnh nhiều kênh nằm trong RAM theo thứ tự
  nào, trọng số xếp ra sao, số 32 bit lưu byte nào trước.
- **Xung đột:** script xuất trọng số (Python), firmware (C) và RTL do ba bên
  viết. Mỗi bên chọn một thứ tự thì dữ liệu đúng mà kết quả sai hoàn toàn, và
  rất khó lần ra.
- **Lý thuyết:** ảnh cao H, rộng W, C kênh có thể xếp kiểu HWC (các kênh của
  một điểm ảnh nằm cạnh nhau) hoặc CHW (hết kênh này mới đến kênh kia).
- **Cách sửa (v0.2, mục 5):** chốt HWC, trọng số `[Cout][Kh][Kw][Cin]`, số
  nhiều byte theo little-endian, địa chỉ chia hết cho 4. Chọn HWC còn có lợi:
  đầu ra 5x5x16 của lớp 2 chính là dãy 400 phần tử cho lớp fully-connected,
  không phải sao chép lại.
- **Bài học:** mọi thứ đi qua ranh giới giữa hai khối do hai bên viết phải
  được chốt bằng bảng trong đặc tả.

### L05 — Bộ nhớ không đủ cho bài kiểm 1.000 ảnh

- **Phát hiện bởi:** Gemini Argon (T016). **Tầng:** kế hoạch kiểm chứng.
- **Hiện tượng:** tiêu chí yêu cầu chạy 1.000 ảnh trên SoC, nhưng 1.000 ảnh
  cần 784 x 1.000 = 784.000 byte, trong khi tensor RAM chỉ 64 KB và UART chỉ
  có chiều phát.
- **Cách sửa (v0.2, mục 4):** testbench nạp thẳng ảnh kế tiếp vào RAM giữa các
  lần chạy (gọi là *backdoor load*). Đây là tiện ích của mô phỏng, không phải
  một phần của chip.
- **Bài học:** với mỗi tiêu chí thành công, tự hỏi "dữ liệu vào bằng đường
  nào, ra bằng đường nào".

### L06 — Yêu cầu chứng minh formal quá rộng

- **Phát hiện bởi:** Gemini Argon (T016). **Tầng:** kế hoạch kiểm chứng.
- **Hiện tượng:** v0.1 đòi chứng minh "mọi lần start đều kết thúc" cho cấu
  hình lớn nhất.
- **Lý thuyết:** công cụ formal xét *mọi* trạng thái mạch có thể rơi vào. Một
  lần chạy lớn nhất có tới hàng chục triệu bước, số trạng thái tăng nhanh đến
  mức công cụ không xét nổi (gọi là *bùng nổ không gian trạng thái*).
- **Cách sửa (v0.2, mục 8):** chứng minh đầy đủ cho phần nhỏ (giao thức APB,
  đường soft reset); phần "start luôn kết thúc" chứng minh trên cấu hình thu
  nhỏ (mỗi chiều tối đa 4), còn cấu hình lớn để mô phỏng lo.
- **Bài học:** formal mạnh ở khối điều khiển nhỏ, mô phỏng lo phần dữ liệu lớn.

### L07 — Lệnh WSL chạy từ Git Bash bị mất biến

- **Phát hiện bởi:** Claude, khi kiểm tra môi trường (T015). **Tầng:** công cụ.
- **Hiện tượng:** lệnh `wsl -- bash -lc '... $t ...'` in ra toàn dòng trống và
  báo `--version: command not found`.
- **Vì sao sinh ra:** chuỗi lệnh đi qua hai lớp shell. Lớp ngoài đã thay `$t`
  bằng chuỗi rỗng trước khi lớp trong kịp chạy.
- **Cách sửa:** ghi lệnh vào một file `.sh` rồi gọi `wsl -- bash file.sh`.
- **Bài học:** kết quả kiểm tra rỗng chưa chắc là "không có"; đọc cả thông báo
  lỗi trước khi kết luận. Lần đầu lệnh này báo thiếu gần hết công cụ, trong khi
  thực tế chúng đã được cài sẵn ở thư mục riêng.

## 5. Điều cần tránh (danh sách kiểm nhanh)

- [ ] Tài nguyên dùng chung: đã liệt kê mọi bên dùng, kể cả stack? (L01)
- [ ] Phép tính phải khớp từng bit: đã ghi công thức thay cho lời? (L02)
- [ ] Đã tính tay kích thước qua từng lớp, kể cả trường hợp lẻ? (L03)
- [ ] Dữ liệu qua ranh giới hai khối: đã chốt thứ tự và căn chỉnh? (L04)
- [ ] Mỗi tiêu chí thành công: dữ liệu vào và ra bằng đường nào? (L05)
- [ ] Formal: phạm vi có đủ nhỏ để chứng minh được? (L06)
- [ ] Góp ý của AI: đã kiểm lại mức độ trước khi sửa? (mục 3)
- [ ] Code của AI: đã có bên khác chạy thật? (mục 3)

## 6. Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| SoC | Hệ thống trên một chip: CPU, bộ nhớ và ngoại vi nằm chung |
| RTL | Mô tả mạch số ở mức thanh ghi và logic giữa chúng |
| NNA | Tên bộ tăng tốc mạng nơ-ron của dự án |
| APB | Giao thức bus đơn giản của ARM, dùng cho thanh ghi ngoại vi |
| Mô hình chuẩn (golden model) | Phần mềm tính đáp án đúng để so với phần cứng |
| Lượng tử hóa int8 | Đổi trọng số số thực sang số nguyên 8 bit để phần cứng nhỏ |
| Tích chập (convolution) | Trượt một cửa sổ trọng số trên ảnh, mỗi vị trí nhân rồi cộng |
| Max-pool | Thu nhỏ ảnh bằng cách lấy giá trị lớn nhất mỗi ô |
| UVM | Phương pháp dựng môi trường kiểm chứng bằng SystemVerilog |
| SVA | Assertion: câu khẳng định về tín hiệu mà mạch không được vi phạm |
| Formal | Chứng minh bằng toán rằng một tính chất đúng với mọi trạng thái |
| Coverage | Đo xem việc kiểm chứng đã chạm tới bao nhiêu tình huống |
| GDS | File hình học cuối cùng gửi cho nhà máy sản xuất chip |
| DRC, LVS | Kiểm luật hình học của nhà máy; kiểm bản vẽ khớp với mạch |
| Stack | Vùng nhớ lưu biến cục bộ và địa chỉ quay về khi gọi hàm |
| Deadlock | Hai bên chờ nhau mãi, không bên nào tiến được |
