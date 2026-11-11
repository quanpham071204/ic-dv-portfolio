# Sổ tay học: SoC PicoRV32 + bộ tăng tốc CNN

Cập nhật lần cuối: 2026-11-11 (đặc tả v0.4; Claude tự soát và chạy script kiểm số). Người giữ sổ: Claude.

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
  > B. A blocked stack access could stop firmware from issuing a reset.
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

**Giữ sổ gọn:** chỉ mở mã lỗi mới khi có bài học riêng; lỗi cùng nguyên nhân
thì gộp vào mục đã có. Sổ chỉ giữ ví dụ nhỏ; log đầy đủ và waveform để ở
đường dẫn dẫn chứng.

**Bản đồ cho người mới.** Cả dự án xoay quanh ba đường tín hiệu:

```
(1) CPU --APB--> thanh ghi của bộ tăng tốc     CPU ra lệnh: làm lớp nào, ở đâu
(2) bộ tăng tốc <--cổng nhớ--> tensor RAM      bộ tăng tốc tự đọc ảnh, ghi kết quả
(3) CPU <--STATUS / ngắt-- bộ tăng tốc         CPU biết khi nào xong
```

Đường học đề nghị: xem bản đồ này, làm bài tự tính ở mục 7.5, chỉ ra thời
điểm "xong" trên hình ở mục 7.1 và 7.2, rồi thử kể lại lỗi L01 bằng lời mình.
Sơ đồ đầy đủ nằm ở `SPEC.md` mục 4.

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
| 2026-11-11 | Gemini Argon rà sổ tay này (T017) | 10 đề xuất: nhận 8, nhận một nửa 1 (nửa kia sai), 1 do Quân quyết (giữ một file đến M3) |
| 2026-11-11 | GPT rà sổ tay này (T017) | 10 đề xuất, nhận cả 10; hai cái là lỗ hổng thật của đặc tả (L08, L09), đã sửa thành đặc tả v0.3 |
| 2026-11-11 | Claude tự soát đặc tả, viết `tools/spec_check.py` | Thêm 8 điểm còn thiếu (clock/reset, nguồn trọng số, quy tắc vùng nhớ...) thành v0.4; script bắt 4 con số sai (L10), sửa xong 35/35 PASS |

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
| Rủi ro | 3 | L06 formal, kích thước SRAM macro (đã tra lại: có loại 1, 2, 4, 8 KB; Gemini nói tối đa 4 KB là thiếu) |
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
  gọi hàm. Không phải lệnh nào cũng đụng stack (biến có thể nằm trong thanh
  ghi của CPU), nhưng chỉ cần một lần gọi hàm là đủ để CPU cần tới nó.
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

  | acc | Dịch số học, lấy sàn `acc >>> 1` | Cộng nửa rồi dịch `(acc + 1) >>> 1` |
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
  lần chạy lớn nhất (ảnh 32x32, 512 kênh vào, 32 kênh ra, kernel 3x3) cần
  30 x 30 x 32 x 9 x 512 = 132.710.400 phép nhân-cộng, số trạng thái tăng
  nhanh đến mức công cụ không xét nổi (gọi là *bùng nổ không gian trạng thái*).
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

### Khuôn ghi lỗi từ L08 trở đi

Ngoài các trường của L01–L07, mỗi lỗi mới ghi thêm: phiên bản hoặc commit;
loại phát hiện (rà đặc tả hay lỗi khi chạy); lệnh hoặc bước tái hiện; mong đợi
và quan sát được; ca kiểm lại sau khi sửa; cách tự phát hiện; câu trả lời khi
bị hỏi phỏng vấn. Lỗi tìm ra từ đặc tả thì ghi mục liên quan và một phản ví dụ.

### L08 — Phép cộng làm tròn có thể tràn 32 bit

- **Phát hiện bởi:** GPT, khi rà sổ này (T017). **Loại:** rà đặc tả.
  **Phiên bản:** đặc tả v0.2, mục 5.
- **Hiện tượng:** v0.2 ghi cộng dồn "trong 32 bit" rồi mới cộng nửa để làm
  tròn, nhưng không nói phép cộng đó rộng bao nhiêu bit.
- **Vì sao sinh ra:** khi sửa L02, mình chỉ chốt *kiểu* làm tròn mà quên hỏi
  "kết quả trung gian lớn nhất là bao nhiêu".
- **Phản ví dụ** (GPT đã tính bằng PowerShell): `acc = 2147483647`, `shift =
  1`. Cộng đủ rộng: (2147483647 + 1) / 2 = 1073741824, kẹp về 127. Cộng trong
  32 bit: tổng cuộn thành số âm, dịch ra -1073741824, kẹp về -128. Cùng một
  đầu vào mà hai cách hiện thực ra hai biên ngược nhau.
- **Lý thuyết:** số có dấu N bit chứa được từ -2^(N-1) đến 2^(N-1) - 1. Cộng
  hai số N bit có thể cần N + 1 bit. Người thiết kế phải tính giá trị lớn nhất
  ở *từng bước*, không chỉ ở kết quả cuối.
- **Tính độ rộng:** tổng tích lớn nhất là 9 x 512 x 128 x 128 = 75.497.472,
  cần 28 bit có dấu. Bias là 32 bit. Bias cộng tổng tích cộng nửa làm
  tròn lớn nhất (2^30) nằm trong khoảng -2.222.981.120 đến 3.296.722.943,
  vừa trong số có dấu 33 bit (từ -2^32 đến 2^32 - 1).
- **Cách sửa (v0.3, mục 5):** quy định tính *chính xác, không cuộn*; phần cứng
  dùng bộ cộng dồn 33 bit có dấu, mô hình C dùng số 64 bit. (Bản v0.3 ghi 34
  bit là tính ẩu; script kiểm số bắt được, xem L10.)
- **Kiểm lại sau sửa:** chưa chạy. Phản ví dụ trên sẽ thành test biên của mô
  hình C (M1) và RTL (M2).
- **Tự phát hiện:** với mỗi phép cộng hoặc nhân trong đặc tả, ghi giá trị lớn
  nhất và nhỏ nhất của kết quả bên cạnh.
- **Nếu bị hỏi:** đặc tả chưa ghi độ rộng trung gian; một đầu vào biên cho hai
  kết quả ngược dấu tùy cách hiện thực; tôi tính độ rộng từng bước và chốt 33
  bit; phản ví dụ thành test biên.

### L09 — Chứng minh "luôn kết thúc" thiếu giả định về môi trường

- **Phát hiện bởi:** GPT (T017). **Loại:** rà đặc tả. **Phiên bản:** v0.2,
  mục 4 và 8.
- **Hiện tượng:** mục 8 đòi chứng minh mọi lần start đều tới `done`, trong khi
  mục 4 cho phép RAM chèn *bao nhiêu chu kỳ chờ cũng được*.
- **Xung đột:** nếu RAM được phép không bao giờ trả lời thì bộ tăng tốc không
  bao giờ xong, và tính chất cần chứng minh là sai ngay từ đề bài.
- **Lý thuyết:** tính chất kiểu "cuối cùng sẽ xảy ra" gọi là *liveness*. Nó
  chỉ chứng minh được khi kèm *giả định công bằng* về môi trường: bên kia rồi
  cũng sẽ trả lời. Giả định phải ghi rõ, vì kết luận chỉ đúng khi nó đúng.
- **Ví dụ đời thường:** "gọi món thì chắc chắn sẽ có đồ ăn" chỉ đúng nếu giả
  định bếp không đóng cửa giữa chừng.
- **Cách sửa (v0.3, mục 5 và 8):** ghi hai giả định: mỗi yêu cầu bộ nhớ được
  trả lời trong một số chu kỳ giới hạn, và không có soft reset giữa chừng.
  Đồng thời quy định khi soft reset, yêu cầu bộ nhớ đang chờ sẽ bị rút lại.
- **Kiểm lại sau sửa:** chưa chạy; thuộc mốc M3.
- **Tự phát hiện:** với mỗi tính chất "cuối cùng sẽ...", hỏi "nó dựa vào ai
  khác phải làm gì", rồi ghi điều đó thành giả định.
- **Nếu bị hỏi:** tính chất tiến triển mâu thuẫn với việc RAM được chờ vô hạn;
  tôi thêm giả định RAM trả lời trong giới hạn và nêu rõ trong báo cáo.

### L10 — Con số trong đặc tả do tính nhẩm mà sai

- **Phát hiện bởi:** script `tools/spec_check.py` do Claude viết để tự soát.
  **Loại:** lỗi khi chạy lệnh. **Phiên bản:** đặc tả v0.3 và bản nháp v0.4.
- **Hiện tượng:** lần chạy đầu, script báo 4 dòng FAIL trên 35 phép kiểm.

  | Con số | Đặc tả ghi | Tính lại |
  |---|---|---|
  | Số byte trọng số MNIST | 5.232 | 72 + 1.152 + 4.000 = 5.224 |
  | Trọng số cộng bias | 5.366 | 5.224 + 136 = 5.360 |
  | Tensor RAM mà demo dùng | 7.912 | 7.906 |
  | Độ rộng bộ cộng dồn | 34 bit | 33 bit |

- **Vì sao sinh ra:** các số này do Claude tính nhẩm khi viết. Riêng độ rộng
  34 bit là suy luận "cứ thêm một phép cộng là thêm một bit", đúng cho trường
  hợp xấu nhất nói chung nhưng thừa ở đây vì hai số hạng thêm vào nhỏ hơn
  nhiều so với bias.
- **Lý thuyết:** độ rộng cần thiết quyết định bởi *khoảng giá trị thật*, không
  phải bởi số phép cộng. Tính giá trị nhỏ nhất và lớn nhất rồi tìm N nhỏ nhất
  sao cho khoảng đó nằm trong -2^(N-1) đến 2^(N-1) - 1.
- **Cách sửa (v0.4):** sửa bốn con số; giữ script trong repo để mỗi lần đổi
  đặc tả đều chạy lại.
- **Tái hiện:** `python3 tools/spec_check.py` (trong thư mục `SoC`). Mong đợi
  dòng cuối "All checks passed.".
- **Kiểm lại sau sửa:** đã chạy lại, 35/35 PASS.
- **Tự phát hiện:** con số nào trong tài liệu cũng nên có một dòng lệnh tính
  ra nó. Tính nhẩm thì kể cả người (hay AI) viết đặc tả cũng sai.
- **Nếu bị hỏi:** tôi không tin số tính nhẩm trong đặc tả; tôi viết script
  kiểm 35 con số, nó bắt được 4 số sai, kể cả độ rộng bộ cộng dồn bị dư 1 bit.

### Tự phát hiện và kể lại từng lỗi (L01–L07)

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
- [ ] Mỗi phép cộng, nhân: đã tính giá trị lớn nhất ở từng bước trung gian? (L08)
- [ ] Tính chất "cuối cùng sẽ...": đã ghi giả định về môi trường? (L09)
- [ ] Con số trong tài liệu: đã có lệnh tính ra nó chưa? (L10)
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
| Functional coverage | Kỹ sư tự viết (`covergroup`): bao nhiêu tình huống trong đặc tả đã được thử tới; không nói kết quả đúng hay sai |
| Liveness | Tính chất kiểu "cuối cùng sẽ xảy ra"; cần giả định về môi trường mới chứng minh được (L09) |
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
2. Bộ tăng tốc kiểm cấu hình; sai thì bật cả `error` lẫn `done` rồi dừng,
   không đụng bộ nhớ. Firmware vì thế phải đọc cả hai cờ.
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
- Theo một ca cụ thể (bài 7.5): sequence ghi cấu hình qua APB; agent bộ nhớ
  chèn hai chu kỳ chờ; monitor ghi lại các lần truyền đã xong; scoreboard so
  byte đầu ra với mô hình C; assertion kiểm địa chỉ không đổi trong lúc chờ.
- Coverage không nói đúng hay sai. Nó chỉ ghi nhận tình huống nào *đã được
  thử*. Tình huống "kernel 1x1, bật pool" có thể đã được thử mà scoreboard vẫn
  báo sai byte. Đúng sai là việc của scoreboard và assertion.

### 7.5 Bài tự tính (đáp án ở cuối mục)

Một kênh vào, một kênh ra. Ảnh 2x2:

```
 1  -5
 5   7
```

Kernel 1x1 có trọng số 2, bias -1, `shift = 1`, bật ReLU và pool.

1. Tính giá trị cộng dồn `acc` của 4 điểm.
2. Làm tròn và dịch theo công thức ở L02, rồi bão hòa về int8.
3. Áp dụng ReLU, rồi gộp 2x2. Byte cuối cùng là bao nhiêu?
4. CPU biết lúc nào được đọc byte đó?
5. Nếu tắt ReLU thì kết quả có đổi không?

Đáp án:

1. `acc` = 2x1-1, 2x(-5)-1, 2x5-1, 2x7-1 = 1, -11, 9, 13.
2. (1+1)>>>1 = 1; (-11+1)>>>1 = -5; (9+1)>>>1 = 5; (13+1)>>>1 = 7. Đều nằm
   trong -128 đến 127 nên không bị kẹp.
3. ReLU: 1, 0, 5, 7. Gộp lấy số lớn nhất: 7.
4. Sau khi đọc `STATUS` thấy `done` = 1 và `error` = 0.
5. Không: số lớn nhất vẫn là 7. ReLU chỉ đổi kết quả khi mọi giá trị trong ô
   đều âm.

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

Trạng thái: **dự kiến** (chưa chạy formal; đổi sang thì quá khứ sau mốc M3).

- *Việt:* Công cụ formal phải xét mọi trạng thái mạch có thể rơi vào. Một lần
  chạy ở cấu hình lớn nhất cần hơn 130 triệu phép nhân-cộng, số trạng thái quá
  lớn để chứng minh. Vì vậy tôi dự định chứng minh đầy đủ cho phần điều khiển
  nhỏ (giao thức APB và đường soft reset), chứng minh "start luôn kết thúc"
  trên cấu hình thu nhỏ với giả định RAM trả lời trong giới hạn, và dùng mô
  phỏng cho cấu hình đầy đủ.
- *English:* A formal tool has to consider every state the design can reach.
  One run at the largest configuration needs over 130 million multiply-adds,
  so the state space is too large to prove. I plan to prove the small control
  parts completely (the APB protocol and the soft-reset path), prove "a start
  always finishes" on a reduced configuration under an explicit assumption
  that the memory answers within a bound, and rely on simulation for the full
  size.

**Quy tắc khi tập trả lời.** Mỗi câu trả lời mang một trong ba nhãn: *đã chốt
trong đặc tả*, *dự kiến*, hoặc *đã chạy, có log*. Việc chưa làm thì nói "tôi
dự định" / "I plan to", không kể như đã xong. Q1 hiện ở nhãn *đã chốt trong
đặc tả*.

**Q7 — cách chuẩn bị.** Tập nêu ba thứ có thật: một phép tính Quân tự làm (ví
dụ bài 7.5), một góp ý của AI mà Quân tự đối chiếu lại (ví dụ L01), và bằng
chứng cho phần Quân đã duyệt.

**Khung bài kể 2 phút (song ngữ, viết đầy đủ sau M3):** 20 giây mục tiêu; 35
giây đường đi của dữ liệu; 35 giây giải thích một quyết định thiết kế; 30 giây
phần tự kiểm và bước tiếp theo.
