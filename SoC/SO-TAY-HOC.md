# Sổ tay học: SoC PicoRV32 + bộ tăng tốc CNN

Cập nhật lần cuối: 2026-11-11 (sau việc T017 phần Gemini: rà chính sổ này). Người giữ sổ: Claude.

## 0. Sổ này dùng thế nào

**Dành cho Quân:** đây là nơi ghi lại dự án được làm ra như thế nào, mỗi lỗi
sinh ra từ đâu và được xử lý ra sao, để học lại và trả lời được khi phỏng vấn.

**Dành cho AI giảng bài (GPT):** khi Quân hỏi về dự án, hãy dùng sổ này làm
nguồn. Quy tắc giảng:

- Quân là sinh viên năm 4 Kỹ thuật Máy tính, chưa chuyên sâu IC. Giảng từ cơ
  bản, định nghĩa mọi thuật ngữ lần đầu xuất hiện.
- Mỗi lỗi giảng theo đúng thứ tự trong mục 4: hiện tượng, vì sao sinh ra,
  xung đột với cái gì, lý thuyết đứng sau, ví dụ bằng số, cách sửa, bài học.
- Có hình hoặc timing diagram khi nói về tín hiệu (mục 7 có sẵn vài hình).
- Cuối mỗi phần hỏi lại 2–3 câu trắc nghiệm tiếng Anh, 4 lựa chọn A–D có độ
  dài và cấu trúc tương đương nhau, xoáy vào bẫy thiết kế hoặc kiểm chứng.
  Câu mẫu:

  > Why was the CPU stack moved out of the RAM shared with the accelerator?
  > A. The stack was too large to fit beside the weights in that memory.
  > B. The CPU could not run reset code while the accelerator held it.
  > C. The accelerator overwrote stack frames when writing its outputs.
  > D. The shared memory was too slow for function calls and returns.
  >
  > Đáp án: B.
- Chỉ nói những gì sổ này và `SPEC.md` ghi. Điều chưa có trong sổ thì nói rõ
  là chưa có, không tự bịa số liệu hay kết quả.

**Quy tắc cập nhật (cho Claude):** sửa sổ này mỗi khi (a) một việc trong
`AI/_nhom/TASKS.md` được duyệt, (b) một AI rà soát tìm ra lỗi, (c) một lệnh
thật thất bại vì lý do đáng học, (d) xong một mốc. Mỗi lần sửa thì đổi dòng
"Cập nhật lần cuối", thêm dòng vào mục 2 và thêm mục lỗi vào mục 4. Sau mỗi
lần sửa, chép sổ ra `Desktop\SoC-So-tay\`.

**Quy ước đã chốt với Quân (2026-11-11):** giữ sổ trong một file cho đến hết
mốc M3, sau đó mới xét tách theo mốc. Phần phỏng vấn (mục 8) viết song ngữ
Việt và Anh.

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
| 2026-11-11 | Gemini Argon rà sổ tay này (T017) | 10 đề xuất: nhận 8, nhận một nửa 1 (nửa kia sai), 1 chờ Quân quyết; phần của GPT chưa có |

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

Ví dụ thứ hai về AI nói sai (T017): khi rà sổ này, Gemini viết rằng ở đặc tả
v0.1 "cả code lẫn stack đều nằm trong RAM dùng chung nên CPU kẹt ngay bước nạp
lệnh". Đối chiếu lại `SPEC.md` v0.1 (commit `6fadf9e`) thì code nằm ở RAM lệnh
riêng, chỉ dữ liệu và stack dùng chung. Đề xuất đó bị loại, kèm lý do. Cách
kiểm: mở đúng phiên bản tài liệu mà AI đang nói tới, không dựa vào trí nhớ.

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
  Dịch phải số học (`>>>`) luôn làm tròn về phía âm vô cùng (*floor*): -2,5
  thành -3. Công thức của dự án cộng thêm một nửa trước khi dịch; kiểu này gọi
  là *round half up*: số nằm đúng giữa (phần lẻ 0,5) được làm tròn lên phía
  dương vô cùng, nên -2,5 thành -2 và 2,5 thành 3. Khi phỏng vấn, nói rõ tên
  kiểu làm tròn, đừng chỉ nói "làm tròn gần nhất".
- **Bão hòa (saturation), bước ngay sau làm tròn:** kết quả phải nằm trong một
  byte có dấu, từ -128 đến 127. Số vượt ngoài thì *kẹp* về biên: 140 thành
  127, -150 thành -128. Nếu không kẹp mà chỉ cắt lấy 8 bit thấp thì 140 thành
  -116, tức một điểm rất sáng biến thành rất tối.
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
- **Lý thuyết:** ảnh và trọng số là số 1 byte (int8); chỉ bias là số 4 byte
  (int32). Ảnh cao H, rộng W, C kênh có thể xếp kiểu HWC (các kênh của một
  điểm ảnh nằm cạnh nhau) hoặc CHW (hết kênh này mới đến kênh kia). Ví dụ ảnh
  2x2 có 2 kênh a và b, điểm ảnh đánh số 0–3:

  | Địa chỉ | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
  |---|---|---|---|---|---|---|---|---|
  | HWC | a0 | b0 | a1 | b1 | a2 | b2 | a3 | b3 |
  | CHW | a0 | a1 | a2 | a3 | b0 | b1 | b2 | b3 |

  *Little-endian* nghĩa là byte thấp nằm ở địa chỉ thấp. Nó quyết định 4 byte
  của một bias xếp thế nào, và byte ở địa chỉ nào nằm ở bit nào khi bộ tăng
  tốc đọc cả từ 32 bit: byte địa chỉ thấp nhất nằm ở bit 7:0.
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

### Tự phát hiện và kể lại từng lỗi

Từ lỗi L08 trở đi, hai trường này ghi ngay trong mục lỗi.

| Lỗi | Cách tự phát hiện hoặc tái hiện | Nếu bị hỏi khi phỏng vấn (tình huống, xung đột, cách giải, kết quả) |
|---|---|---|
| L01 | Vẽ bảng "tài nguyên x bên dùng", thêm cả stack và ngắt | RAM dùng chung chứa cả stack; CPU không chạy nổi lệnh reset khi bộ tăng tốc kẹt; tách CPU RAM và tensor RAM; CPU luôn giữ được quyền điều khiển |
| L02 | Cho mô hình Python và mô hình C chạy cùng một số âm có phần lẻ 0,5 rồi so kết quả | Đặc tả chỉ ghi "làm tròn"; hai cách hiểu lệch 1 đơn vị làm hỏng so khớp từng bit; ghi công thức round half up; hai mô hình khớp |
| L03 | Tính tay kích thước từng lớp: 28, 26, 13, 11, 5 | Đầu ra 11x11 không chia hết cho 2; chưa rõ phần dư; quy định bỏ hàng và cột cuối; phần cứng và mô hình cùng ra 5x5 |
| L04 | Nạp ảnh thử có giá trị bằng chính địa chỉ của nó rồi xem phần cứng đọc ra thứ tự nào | Ba bên viết ba phần dễ chọn ba thứ tự; chốt HWC và little-endian bằng bảng; lớp cuối dùng thẳng đầu ra lớp trước |
| L05 | Nhân số ảnh với kích thước ảnh, so với dung lượng RAM | 1.000 ảnh cần 784 KB, RAM có 64 KB; dùng testbench nạp thẳng từng ảnh; chip không phải thêm bộ nhớ chỉ để kiểm |
| L06 | Ước số bước của một lần chạy lớn nhất trước khi viết property | Formal không xét nổi cấu hình lớn; chứng minh đủ cho khối điều khiển, thu nhỏ cho phần còn lại; nêu rõ phạm vi từng chứng minh |
| L07 | Chạy `wsl -- bash -lc 'echo $HOME'` từ Git Bash và xem có in ra gì không | Kết quả kiểm tra rỗng do lớp shell ngoài nuốt biến; chuyển sang chạy file script; phát hiện công cụ thật ra đã cài sẵn |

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
| Unbounded proof | Chứng minh formal đúng mãi mãi, không giới hạn số chu kỳ |
| BMC (bounded model checking) | Formal chỉ kiểm trong N chu kỳ đầu; không thấy lỗi trong N chu kỳ chưa phải là chứng minh đầy đủ |
| Code coverage | Công cụ tự đo: bao nhiêu dòng và nhánh RTL đã được chạy qua |
| Functional coverage | Kỹ sư tự viết (`covergroup`): bao nhiêu tình huống trong đặc tả đã được kiểm |
| DPI-C | Cách để SystemVerilog gọi thẳng hàm C; dự án dùng để scoreboard gọi mô hình chuẩn |
| Bão hòa (saturation) | Kẹp giá trị vượt ngưỡng về biên thay vì để tràn số |
| Backdoor load | Testbench ghi thẳng vào bộ nhớ mô phỏng, không đi qua bus của chip |
| GDS | File hình học cuối cùng gửi cho nhà máy sản xuất chip |
| DRC, LVS | Kiểm luật hình học của nhà máy; kiểm bản vẽ khớp với mạch |
| Stack | Vùng nhớ lưu biến cục bộ và địa chỉ quay về khi gọi hàm |
| Deadlock | Hai bên chờ nhau mãi, không bên nào tiến được |

## 7. Kiến thức nền

Phần này giảng trước những thứ mà sổ lỗi và code sẽ dùng tới. Mỗi mốc bổ sung
thêm phần của mốc đó.

### 7.1 Bắt tay valid/ready (cổng nhớ của bộ tăng tốc)

Bên gửi yêu cầu (bộ tăng tốc) kéo `mem_valid` lên khi có yêu cầu. Bên trả lời
(RAM) kéo `mem_ready` lên khi đã xong. Việc truyền chỉ tính là xong ở sườn lên
của clock mà **cả hai** cùng bằng 1.

```
chu kỳ      |  C1   |  C2   |  C3   |  C4   |
mem_valid  __/‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾\________
mem_ready  __________________/‾‾‾‾‾‾\________
mem_addr   --<  A, phải giữ nguyên  >--------
                              ^ xong ở cuối C3
```

C1 và C2 là chu kỳ chờ: RAM chưa sẵn sàng. Trong lúc chờ, bên gửi phải giữ
nguyên `mem_valid` và địa chỉ. Testbench sẽ cố ý chèn số chu kỳ chờ ngẫu
nhiên để xem bộ tăng tốc có giữ đúng luật này không.

### 7.2 Một lần ghi thanh ghi qua APB

APB chia mỗi lần truy cập thành hai pha. Pha *setup*: `PSEL` = 1, `PENABLE` =
0, địa chỉ và dữ liệu đã đặt sẵn. Pha *access*: `PENABLE` = 1; lần truy cập
kết thúc ở chu kỳ mà `PREADY` = 1.

```
chu kỳ     | setup | access |
PSEL     ___/‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾\___
PENABLE  ___________/‾‾‾‾‾‾‾\___
PREADY   ___________/‾‾‾‾‾‾‾\___   (giữ 0 nếu ngoại vi cần thêm thời gian)
PADDR    --< địa chỉ giữ nguyên >--
```

CPU dùng APB để ghi cấu hình một lớp (địa chỉ, kích thước, kiểu nhân) vào
thanh ghi của bộ tăng tốc rồi ghi `CTRL.start`.

### 7.3 Một lần chạy của bộ tăng tốc

1. CPU ghi các thanh ghi cấu hình, rồi ghi `start`.
2. Bộ tăng tốc kiểm cấu hình; sai thì báo `error` và dừng, không đụng bộ nhớ.
3. Với mỗi điểm đầu ra: đọc ảnh và trọng số, nhân từng cặp, cộng dồn, cộng bias.
4. Làm tròn và dịch (L02), bão hòa về int8, ReLU, gộp 2x2 (L03).
5. Ghi kết quả vào tensor RAM, bật `done`. CPU đọc `STATUS` thấy `done`.

### 7.4 Khung UVM cho bộ tăng tốc (chi tiết bổ sung ở mốc M3)

```
Sequence -> Driver -> [ DUT: bộ tăng tốc ] -> Monitor -> Scoreboard
(kịch bản)  (lái tín hiệu)                   (quan sát)   (so đáp án)
                                                              ^
                                             mô hình chuẩn bằng C, gọi qua DPI-C
```

- *DUT* là thiết kế đang được kiểm. *Sequence* là kịch bản thử; *driver* biến
  kịch bản thành tín hiệu; *monitor* chỉ quan sát; *scoreboard* so kết quả
  với mô hình chuẩn.
- Một *agent* là bộ driver, monitor, sequencer cho một giao diện. Bộ tăng tốc
  có hai giao diện nên cần hai agent: agent APB chủ động ghi thanh ghi; agent
  bộ nhớ đóng vai RAM, trả lời yêu cầu đọc ghi và chèn chu kỳ chờ ngẫu nhiên.

## 8. Chuẩn bị phỏng vấn từ dự án

Câu trả lời chỉ được điền sau khi mốc tương ứng xong và có số đo thật.

Phần này viết song ngữ: tiếng Việt để hiểu, tiếng Anh để tập nói.

| # | Câu hỏi (Việt / English) | Trả lời dựa vào | Trạng thái |
|---|---|---|---|
| Q1 | Vì sao tách CPU RAM và tensor RAM? / Why did you split the CPU RAM from the tensor RAM? | L01 | Có câu trả lời mẫu |
| Q2 | Làm sao biết phần cứng tính đúng? / How do you know the hardware computes the right result? | Mô hình chuẩn, so khớp từng bit (L02, L04) | Chờ M1–M3 |
| Q3 | Vì sao chọn APB cho thanh ghi? / Why APB for the registers? | Mục 7.2; đặc tả mục 4 | Chờ M2 |
| Q4 | Vì sao formal chỉ chạy cấu hình nhỏ? / Why is the formal proof limited to a small configuration? | L06 | Có câu trả lời mẫu |
| Q5 | Functional coverage 100% mà code coverage chưa 100% thì sao? / What if functional coverage is 100% but code coverage is not? | Mục 6; kết quả M3 | Chờ M3 |
| Q6 | Nhanh hơn phần mềm bao nhiêu, đo thế nào? / How much faster than software, and how was it measured? | Đặc tả mục 10 | Chờ M5 |
| Q7 | Code do AI viết, bạn đã làm gì? / The code was AI-written; what was your part? | Mục 1 và 3 | Bổ sung dần |

**Q1 — câu trả lời mẫu**

- *Việt:* Bản đặc tả đầu để CPU và bộ tăng tốc dùng chung một RAM dữ liệu, và
  bộ tăng tốc giữ độc quyền RAM đó khi chạy. Stack của CPU cũng nằm trong RAM
  ấy, nên CPU bị giữ lại cho đến khi bộ tăng tốc xong. Nếu bộ tăng tốc bị kẹt
  thì CPU không chạy nổi lệnh reset. Tôi tách thành hai RAM: một cho code và
  stack, một chỉ cho dữ liệu của mạng, để CPU luôn giữ được quyền điều khiển.
- *English:* In the first spec the CPU and the accelerator shared one data
  RAM, and the accelerator owned it exclusively while running. The CPU stack
  lived in that same RAM, so the CPU stalled until the accelerator finished.
  If the accelerator ever hung, the CPU could not even run the reset code. I
  split the memory in two: one RAM for code and stack, one only for network
  data, so the CPU always stays in control.

**Q4 — câu trả lời mẫu**

- *Việt:* Công cụ formal phải xét mọi trạng thái mạch có thể rơi vào. Một lần
  chạy ở cấu hình lớn nhất kéo dài hàng chục triệu bước, số trạng thái quá lớn
  để chứng minh. Vì vậy tôi chứng minh đầy đủ cho phần điều khiển nhỏ (giao
  thức APB và đường soft reset), chứng minh "start luôn kết thúc" trên cấu
  hình thu nhỏ, và dùng mô phỏng cho cấu hình đầy đủ. Tôi ghi rõ phạm vi của
  từng chứng minh. (Kết quả thật sẽ bổ sung sau mốc M3.)
- *English:* A formal tool has to consider every state the design can reach.
  One run at the largest configuration takes tens of millions of steps, so the
  state space is too large to prove. I therefore prove the small control parts
  completely (the APB protocol and the soft-reset path), prove "a start always
  finishes" on a reduced configuration, and rely on simulation for the full
  size. I state the scope of each proof explicitly. (Real results are added
  after milestone M3.)

Bài kể dự án trong 2 phút (song ngữ) sẽ viết khi có kết quả M3, để không kể
điều chưa đo.
