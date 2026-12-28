# Sổ tay học: SoC PicoRV32 + bộ tăng tốc CNN

> Ghi chú (2026-12-01): các đường dẫn `AI/...` trong sổ này, cùng nhật ký phát triển và các báo cáo `.rpt` trung gian, đã chuyển khỏi `main` sang nhánh lưu trữ [`archive/dev-logs-20261201`](https://github.com/quanpham071204/ic-dv-portfolio/tree/archive/dev-logs-20261201). Thay `AI/` bằng đường dẫn đó để mở lại.

Cập nhật lần cuối: 2026-11-20, Claude (cloud): ghi kết quả T048 (B0 offline, trần phân cụm FAIL mọi cổng G2/G3/G4/C1/T2, 0 tag đã tiêu; bản rà FAIL vì luật K2 ngoài đăng ký: 226 thay vì 230 cell) và họp T049 (chỉ codexA, codexB trả bài, agy/agy2 không ra file; cả hai chọn ECO buffer theo RC trên d42, chưa chạy); L67, L68; dự thảo ngoại lệ 10(e) `AI/T050-NGOAILE-10E-DUTHAO.md` chờ Quân duyệt, chưa áp vào SPEC; trước đó cùng ngày: sàng lọc T047 lần 2 (luật Phụ lục A) xong, s1 và s2 đều FAIL (s2: N600 217, vòng 110, p95 2777 µm, dây +6,7%; s1 trượt dây +2,9% và 95 cell trong hộp cấm ở GPL), Codex A rà PASS; viết đề T048 (hook phân cụm cell theo bank trên bố cục s2, cơ chế chính là bước có sẵn `Odb.ManualGlobalPlacement` dời lên ngay sau GPL, thử một cụm m1 trước cả chip c1, điều kiện dừng đăng ký trước), chưa chạy; trước đó cùng ngày: sàng lọc T047 lần 1 dừng ở B0.6 (tâm chân macro nằm trong thân macro, proxy không xác định cho 196/250 liên kết; 0 tag sàng lọc đã tiêu); đăng ký Phụ lục A (đầu mút = tâm chân chiếu lên cạnh macro mà chân chạm) trước khi có số ứng viên, script hiệu chuẩn lại `recalibrate_b06.py` và runner tiếp tục, chưa chạy trên DEF thật; L66; trước đó cùng ngày: họp bố cục T047 và đề sàng lọc cấu hình thuần hai sơ đồ macro (s1 đảo hướng hàng 2/3 + `FP_OBSTRUCTIONS`, s2 bố cục A của codexB), ngưỡng đăng ký trước, chưa chạy; L65 (`wait` trần cộng `tee` treo script); trước đó cùng ngày: Magic DRC trên GDS T042-d ra 0 lỗi ngoài macro (tiêu chí 10a đạt); họp bốn AI về slew (T046) đều khuyên chốt T042-d; bài thử một net gãy ở API Python, 14/14 chưa kiểm (L64); trước đó: T045 ECO 1 gãy sớm ở repair_design (ODB-0370), (e) chưa đạt, L63; trước đó: T044 H1 (Probe 1 gãy cổng wire, Probe 2 sập cổng điện, đánh giá offline: slew max_ss 351 xuống 296, cap 285, 357 bộ vi phạm mới; L60–L62); trước đó: duyệt T043 (sửa slew/cap trên dây chi tiết: không đạt, probe 1 gãy `GRT-0232`, 0/4 flow; D3 cho thấy 51 chân ra macro chưa có bằng chứng bất khả thi; L58). Trước đó: 2026-11-15, Claude (cloud): duyệt T042 (bộ đệm theo chiều dài dây: slew 1.143 → 351, cap 560 → 284, không đạt (e) sau 4 lượt; L57, bổ sung L52); Level 2 tạm dừng tới 2026-11-17. Trước đó cùng ngày: duyệt T040 (sửa antenna sau đi dây chi tiết: 174 → 0 net, L55) và T041 (macro xếp vòng: không đạt, dây dài hơn 9%, L56); tiêu chí slew/cap của Level 2 vẫn chưa đạt. Trước đó cùng ngày, Claude (laptop): thêm lượt 06, 07 (biên antenna GRT là đánh đổi kém) và 06L (Magic DRC trên GDS chạy xong trên laptop: 83,6 triệu ô, đều trong macro SRAM, không còn nwell.4; bổ sung L54). Trước đó: 2026-11-14, Claude (laptop): sửa lượt 04: Magic DRC không có kết quả (bị kernel giết vì hết RAM, báo cáo rỗng bị đọc thành 0; lỗi kiểm của Claude, L54); lượt 05 mất vì ổ đĩa đầy. Trước đó: thêm lượt 04 (hold +0,072 ns, LVS đạt, KLayout DRC 0; diode tăng lên 25.240 do `GRT_ANTENNA_MARGIN` 80, sửa L53: cách đọc cũ của Claude đổ cho chèn heuristic là sai). Trước đó: lượt 01–03 (hold vỡ sau khi thêm bộ đệm dây clock; L52, L53, bổ sung L40). Trước đó cùng ngày, Claude (cloud): lượt 24–26 thử lấy lại biên setup, không lượt nào hơn lượt 22, lượt 22 vẫn là mặc định (L50); chạy lại 5 bài formal và 1.000 ảnh trên máy thứ hai, ra như cũ, riêng `nna_run.sby` lần đầu đạt (80 bước). Trước đó cùng ngày: sửa fanout (lượt 15–23), lượt 22 là mặc định, sạch, không dây nào có hơn 10 tải thật; L47–L49, mục 7.24b, 7.25. Dự án: M0–M7 đã đóng, đặc tả v0.9 (Quân duyệt 2026-11-14: ghi `nna_run.sby` đạt, tên repo `ic-dv-portfolio`). Level 2 của M6 được Quân cho mở ngày 2026-11-14.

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

**Thứ tự đọc cho AI giảng bài mới vào (hoặc sau vài ngày vắng).** Đọc mục
2.0 trước: đó là bản tóm tắt duy nhất về tình trạng hiện tại, viết lại sau
mỗi mốc. Phần còn lại của mục 2 là nhật ký theo thời gian, bản ghi mới nằm
trên; các tiêu đề ghi "chờ Claude duyệt" trong đó là trạng thái lúc viết,
kết luận cuối nằm ở mục 2.0. Khi mục 2.0 và một dòng nhật ký cũ nói khác
nhau, mục 2.0 đúng.

**Đường học cho phần thiết kế vật lý (M6).** Phần này được làm trong lúc
Quân không theo sát, và Quân yêu cầu giảng lại từ đầu, càng chi tiết càng
tốt. Giảng chậm và theo thứ tự: mục 7.20b (thiết kế vật lý từ con số không,
có một đường setup và một đường hold tính bằng số thật), 7.21 (luồng từ RTL
đến GDS, góc PVT), 7.22 (setup, hold, slack), 7.23 (slew, cap, antenna, DRC,
LVS), 7.24 (mười bốn lượt chạy, đọc như một chuỗi thí nghiệm), 7.24b (các
lượt 15–26 trên máy thứ hai: sửa fanout, rồi thử lấy lại setup), 7.25 (fanout: đếm cái gì, cái gì vượt
thật), 7.26 (công suất), 7.27 (FPGA). Sau đó mới đọc các lỗi L32–L50 (rồi mục nhật ký "Level 2 bước 4" với L52–L58 cho layout cả SoC),
làm nhóm bài 9.14 và tập Q12–Q14. Hai lỗi nên kể lại bằng lời mình trước
tiên: L38 (ba giả thuyết, một sai) và L40 (mã thoát 0 chưa phải là đạt).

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

### 2.0 Tình trạng hiện tại (đọc mục này trước)

Viết ngày 2026-11-13 tại commit `903ad49`; cập nhật 2026-11-14 sau các lượt 15–23. Mọi con số dưới đây đều có ở
bảng kết quả hoặc file report được dẫn; mục này chỉ gom lại.

**Mốc.** Cả tám mốc của đặc tả đã đóng. Đặc tả ở bản v0.9 (2026-11-14). Nhánh làm việc
đã gộp vào `main`. Giấy phép Apache-2.0 cho thư mục `SoC/`.

| Mốc | Nội dung | Kết quả chính | Đọc ở đâu |
|---|---|---|---|
| M0 | Repo, công cụ | Lint và test "hello" chạy được | L07, L11, L13 |
| M1 | Mô hình chuẩn | C và Python khớp từng bit trên 10.000 ảnh; độ chính xác int8 98,49% | Mục 7.6, 7.7; L08, L10, L12 |
| M2 | RTL bộ tăng tốc (NNA) | Khớp mô hình C từng byte; 28/29 lỗi tiêm bị bắt, 1 tương đương | Mục 7.8, 7.9; L14–L17 |
| M3 | Kiểm chứng NNA | UVM 9 test, functional coverage 100%; code coverage engine 99,34% dòng / 98,41% nhánh; formal an toàn không giới hạn chu kỳ; 33/33 lỗi tiêm có phản ví dụ | Mục 7.10–7.12; L18–L24 |
| M4 | Ghép SoC | 1.000/1.000 ảnh khớp từng bit qua firmware thật; 47 lỗi tiêm: 39 bắt, 2 tương đương, 6 lỗi build | Mục 7.13–7.19; L25–L27, L29, L30 |
| M5 | Đo tăng tốc | 33,59 lần so với mô hình chuẩn; 12,17 lần so với C tối ưu tay; Sobel 45,7 và blur 43,9 lần | Mục 7.20; L28 |
| M6 | Thiết kế vật lý, Level 1 | NNA ra GDS trên sky130, 50 MHz; sạch ở lượt 14, tái lập ở lượt 15, bản mặc định hiện tại là lượt 35 (có derate 5%, L79); công suất và FPGA đã đo; ba giới hạn bên dưới | Mục 7.20b–7.27; L31–L49 |
| M7 | README | Có hình kiến trúc, bảng kết quả, bước tái hiện | `README.md` |

**Số của M6 (chỉ riêng khối NNA, không gồm CPU và RAM).**

| Chỉ số | Giá trị | Nguồn |
|---|---|---|
| Công nghệ, clock | sky130A, thư viện `sky130_fd_sc_hd`, chu kỳ 20 ns (50 MHz), 9 góc | `openlane/nna/config.json` |
| Lượt mặc định | Lượt 35 (từ 2026-12-28); trước đó lượt 22, 19 và 14 | `openlane/nna/config.json`; L79 |
| Setup / hold xấu nhất | +1,2762 ns / +0,0769 ns, có derate 5% (lượt 22 tính lại với derate: **−0,7987** / +0,0465; số cũ khi chưa có derate: lượt 22 +0,2807 / +0,0613, lượt 19 +0,4594 / +0,0618, lượt 14 +0,3638 / +0,0455) | `reports/m6/run-35/timing-summary.rpt`; `reports/m6/run-22-derate/` |
| Slew, cap, antenna, DRC, LVS | 0 vi phạm | `reports/m6/run-35/metrics.json` |
| Diện tích cell / lõi / die | 76.636,0 / 197.419 / 213.494 µm² (cell lượt 22: 92.327,3; lượt 19: 90.813,3; lượt 14: 91.874,4) | `reports/m6/run-35/summary.json` |
| Số instance theo metric của flow | 14.975 | cùng file |
| Tần số ước lượng từ slack | 53,41 MHz (không phải quét tần số) | cùng file; mục 7.22 |
| Fanout | Không dây nào có hơn 10 tải thật (lượt 19: 4; lượt 14: 23). Metric của flow vẫn ghi 255 vì đếm cả diode | netlist cuối; `reports/m6/run-35/analysis.txt`; mục 7.25 |
| Công suất, một ảnh MNIST | 3,251341 mW ở tt/25°C/1,8 V; 24,4215 µJ mỗi ảnh (lượt 22: 3,707254 mW; lượt 19: 3,650224 mW; lượt 14: 4,091753 mW) | `reports/m6/power-35/summary.json`; mục 7.26 |
| FPGA Artix-7, cả SoC | 2.701 LUT, 1.603 FF, 24 BRAM36 tương đương, 5 DSP | `reports/m6/fpga-soc-v2/`; mục 7.27 |
| FPGA, timing nội bộ | Đạt 50 MHz; ước lượng 72,47 MHz | cùng thư mục |

**Ba giới hạn nêu công khai.** (1) Fanout: không còn dây nào vượt 10 tải
thật, nhưng metric của flow vẫn ghi 255 vì đếm cả diode antenna; phải giải
thích con số này khi bị hỏi (mục 7.25, L47). Biên hold nhỏ, +0,077 ns. (2) Trên FPGA, hold âm ở biên khối khi
chạy out-of-context: NNA −1,528 ns, SoC −1,249 ns (mục 7.27). (3) Level 2,
tức làm layout cả SoC với SRAM macro, đang làm (mở 2026-11-14; lượt 01–03 ở mục nhật ký "Level 2 bước 4"); đặc tả coi là tùy chọn.

**Mức kiểm chứng.** OpenLane lượt 01–14, Vivado và lần đo công suất đầu
chạy trên máy Quân. Ngày 2026-11-14, Claude chạy OpenLane trên một máy thứ
hai (cloud), cùng image đã khóa digest và cùng bản PDK: lượt 15 lặp lại
nguyên cấu hình lượt 14 và ra đúng mọi số kiểm cuối; đo công suất trên
netlist lượt 15 ra đúng 4,091753 mW. Netlist và SDC của hai lượt trùng từng
byte; file SPEF khác nhau nhưng không làm đổi con số nào. Vivado chưa được
chạy lại trên máy thứ hai. Cũng trên máy cloud, cùng ngày, năm bài formal
và bài 1.000 ảnh (`make soc-mnist`) được chạy lại và ra đúng như cũ;
riêng `nna_run.sby` lần đầu chạy xong và đạt (xem nhật ký bên dưới). Khi
giảng: "OpenLane, công suất, formal và 1.000 ảnh đã được tái lập trên máy
thứ hai; FPGA và UVM chạy lại trên máy Quân ở mã mới nhất ngày 2026-11-14
và trùng từng số, nhưng chưa có máy thứ hai".

**Ai làm gì trong M6.** Lượt 01–03 và 12–14, đo công suất, FPGA: Codex
(GPT). Lượt 04–11: phiên Claude trên máy Quân. Lượt 15–20 và đo công suất
trên lượt 15, 19, 22: Claude trên cloud, theo yêu cầu "sửa fanout" rồi
"sửa nốt 4 bộ đệm clock tầng 3" của Quân. Gemini được giao tiếp quản
một lần nhưng không để lại thay đổi nào trên đĩa (L37). Quân quyết định
cho chạy lượt 14 và quyết định đóng M6 ở Level 1.

**Việc còn có thể làm, không bắt buộc.** Biên setup đã lấy lại
ở lượt 35 bằng cách đổi chiến lược tổng hợp (L79), không cần sửa RTL;
chạy lại Vivado và UVM trên máy có Vivado; quét tần
số thật thay cho ước lượng; thử Level 2 với CPU RAM 32 KB; đo bản C với
`-O3`; đặt tên repo (đã xong: `ic-dv-portfolio`, 2026-11-14).

### Level 2 bước 4, lượt 01–05: OpenLane cả SoC (2026-11-14, Claude cloud chạy; Claude laptop ghi sổ)

**Làm gì.** Đưa cả SoC (PicoRV32, NNA, 16 macro SRAM 2 KB) qua OpenLane, cùng
image và PDK như các lượt NNA (OpenLane 2.3.10, sky130A `0fe599b`), clock
25 MHz (chu kỳ 40 ns), khuôn (die) rộng khoảng 3,3 mm. Nguồn số: 
`openlane/soc/EXPERIMENTS.md` và `reports/m6-l2/soc-01`…`soc-04`. Mục này
chỉ lấy số từ hai chỗ đó. Lượt 05 đang chạy trên cloud lúc viết, chưa có ở đây.

**Ba lần thử dựng flow (dừng ở bước PDN).** (1) Tên instance macro viết
sẵn dấu thoát (`g_bank\[0\]`) trong khi OpenLane tự thoát, nên phải viết
trơn `g_bank[0]`. (2) `soc_sram_bank.sv` nối chân nguồn macro với `1'b1`/`1'b0`
khi có `USE_POWER_PINS`; bước Set Power Connections không ánh xạ được hằng
số sang lưới nguồn (KeyError '1'). Bỏ phần nối đó; chân nguồn do
`PDN_MACRO_CONNECTIONS` nối. Mô phỏng không định nghĩa `USE_POWER_PINS`
nên `sram-test` và `lint` không đổi. (3) PDN dựng xong, cả 16 macro khớp
mẫu `g_.*u_macro`.

**Bốn lượt, đọc như một chuỗi thí nghiệm.**

| Hạng mục | Lượt 01 | Lượt 02 | Lượt 03 | Lượt 04 |
|---|---:|---:|---:|---:|
| Thay đổi chính | mặc định, chỉ đặt floorplan | sửa sau GRT, margin slew/cap 40%, sửa antenna GRT 8 vòng/80%, diode heuristic 150 µm; GDS cuối từ KLayout | lượt 02 + `CTS_CLK_MAX_WIRE_LENGTH` 200 µm; tắt KLayout XOR; Magic DRC đọc DEF/LEF | lượt 03, bỏ `CTS_CLK_MAX_WIRE_LENGTH`, tắt diode heuristic, Magic DRC đọc GDS cuối |
| Dừng ở đâu | bước 52, Magic streamout (lớp lạ trong GDS macro) | bước 59, KLayout XOR (GDS của Magic hỏng) | chạy hết 71 bước, thoát với "deferred errors" | chạy hết, "deferred errors" chỉ cho slew và cap; Magic DRC bị kernel giết giữa chừng |
| Setup xấu nhất (ns) | +8,30 | +6,61 | +3,39 | +6,58 |
| Hold xấu nhất (ns) | +0,0475 | +0,029 | **−2,446** (1.558 đường) | +0,072, 0 vi phạm |
| Vi phạm slew (chân, góc max_ss) | 2.718 | 5.288 | 5.219 | 7.966 |
| Vi phạm cap | 830 | 767 | 740 | 800 |
| Diode antenna | | | 10.462 | 25.240 |
| Antenna (dây) | 180 | 13 | 15 | 62 |
| LVS | chưa tới | chưa tới | đạt, 0 khác biệt | đạt |
| DRC | chưa tới | chưa tới | KLayout 0; Magic 4.363 | KLayout 0; Magic không chạy xong (hết RAM, bị đọc thành 0; L54) |

Các lỗi đáng học, mỗi lỗi có mục riêng ở mục 4:

1. **Một tùy chọn đúng cho NNA làm hold vỡ trên khuôn 3,3 mm** (L52).
   `CTS_CLK_MAX_WIRE_LENGTH` 200 µm chữa được dây clock dài nhưng đặt 15
   bộ đệm trước gốc cây clock; clock tới lá chậm từ khoảng 6,4 ns lên khoảng
   13,8 ns, và các đường đi từ cổng vào `resetn` vỡ hold.
2. **Diode sửa antenna nhưng làm slew tăng, và nguồn diode bị gán sai**
   (L53). Antenna 180 xuống 13, nhưng vi phạm slew tăng gấp đôi. Sau lượt
   03, Claude đổ cho bước chèn heuristic; lượt 04 tắt bước đó mà diode tăng
   từ 10.462 lên 25.240, vì `GRT_ANTENNA_MARGIN` 80 (chép từ NNA) khiến bước
   sửa antenna ở GRT chèn 20.870 diode ngay vòng đầu.
3. **"Deferred error": flow chạy tới cuối nhưng vẫn thất bại** (bổ sung
   vào L40). Phải đọc báo cáo, không nhìn flow dừng ở bước nào.
4. **Dự đoán ghi trước của Claude sai ở cả ba lượt 02, 03, 04** (bên dưới).
5. **Magic DRC "0 lỗi" ở lượt 04 là Magic chết giữa chừng** (L54). Kernel
   giết Magic vì hết RAM, báo cáo rỗng bị đọc thành 0. Đây là lỗi kiểm của
   Claude: cả hai phiên Claude tin con số mà không đọc log.

**Dự đoán ghi trước sai ở đâu.** Cả ba dự đoán được ghi vào
`EXPERIMENTS.md` trước khi chạy (cách làm từ L50), nên đối chiếu được:

| Lượt | Dự đoán | Thực tế | Sai vì đâu |
|---|---|---|---|
| 02 | Slew và cap giảm ít nhất 10 lần | Slew 2.718 → 5.288 (gấp đôi); cap 830 → 767 | Chỉ nghĩ tới tác dụng của bước sửa (bộ đệm, đổi cỡ cell), quên rằng diode chèn thêm cũng là tải. 3.779/5.288 chân vi phạm là chân DIODE; dây clock vào dài, không bộ đệm, lại mang thêm diode, nên `clkbuf_0_clk/A` có slew 2,74 ns. |
| 03 | Slew xuống dưới 1.000, vì sửa được dây clock gốc | 5.219 | Từ một dây xấu nhất (clock gốc) suy ra cả tổng. Thật ra tổng do diode quyết định: khoảng 4.500 mục vi phạm là chân DIODE. Số đếm là số chân, nên một dây chậm mang 88 diode đếm thành gần trăm vi phạm (cùng loại với L47). |
| 03 | Không nói gì về hold | Hold −2,446 ns, 1.558 đường | Coi bộ đệm trên dây clock chỉ là cách sửa slew, không tính rằng mỗi bộ đệm cộng độ trễ vào clock. |
| 04 | Tắt heuristic thì diode dưới 1.500, slew dưới 2.718 | Diode 25.240, slew 7.966 | Dựa trên cách đọc sai của lượt 03 (diode do heuristic). Lượt 02 đổi heuristic và biên GRT cùng lúc nên chưa lượt nào tách được hai nguồn; log GRT của lượt 04 cho thấy biên 80% mới là nguồn (L53). |
| 04 | Antenna tăng nhưng dưới 60 dây | 62 dây | Sai sát nút. |

Đúng ở đâu: lượt 02, antenna giảm mạnh và setup vẫn dương; lượt 03, flow tới
được LVS và DRC; lượt 04, clock lá ở max_ss về khoảng 6,6 ns (đoán 6,5), hold
dương lại. Dự đoán "lỗi nwell.4 của Magic biến mất" chưa được kiểm, vì Magic
DRC của lượt 04 không chạy xong (L54). Dự đoán "208 chân `addr0`/`wmask0`/`addr1` của macro vẫn vi
phạm" cũng đúng: thư viện macro cho các chân này `max_transition` 40 ps, cả
góc nhanh nhất cũng không đạt (tốt nhất 43,9 ps ở max_ff). Đây là tính chất
của thư viện macro (chỉ có một thư viện TT), sẽ nêu công khai như một giới
hạn, không giấu.

**Lỗi Magic DRC 4.363 có lẽ là giả, nhưng chưa chứng minh.** Cả 4.363 lỗi đều là nwell.4 ("nwell
phải có tap N+ nối kim loại"), mỗi lỗi là một dải cao 2,83 µm dọc một hàng
cell, trên 575 hàng: mọi dải nwell của khuôn, không phải một lỗi cục bộ
(`reports/m6-l2/soc-03/magic-drc-head.rpt`). Khi Magic đọc DEF/LEF, nó chỉ
thấy cell dưới dạng khung LEF, không thấy tap bên trong; KLayout đọc GDS
thật và thấy 0 lỗi. Lỗi phủ đều khắp khuôn là dấu hiệu của cách đọc, không
phải của thiết kế. Nhưng đây mới là cách hiểu, chưa phải bằng chứng; lượt 04
cho Magic đọc GDS cuối để kiểm. **Lượt 04 không kiểm được:** Magic bị
kernel giết vì hết RAM trước khi kiểm, báo cáo rỗng bị đọc thành 0 lỗi. Bản
trước của mục này ghi "lượt 04 xác nhận: Magic thấy 0 lỗi"; đó là lỗi kiểm
của Claude (L54). Lượt 06 tắt Magic DRC vì DRC cả chip bằng Magic không vừa
16 GB RAM, nên DRC ký duyệt là của KLayout; cách hiểu về nwell.4 vẫn để ngỏ.

**Lượt 05 mất vì ổ đĩa đầy.** Lượt 05 (`GRT_ANTENNA_MARGIN` về mặc định 10)
chết ở bước 39, không có dòng thoát; ổ đĩa của phiên cloud còn 2,4 MB. Trước
khi chết, bước sửa antenna ở GRT đã chạy vòng đầu: 985 vi phạm (lượt 04:
4.114), chèn 2.347 diode (lượt 04: 20.870), khớp phần đầu của dự đoán. Lượt
06 chạy lại cấu hình đó, thêm `RUN_MAGIC_DRC` false.

**Đã kiểm và chưa kiểm.** Đã kiểm (Claude laptop, khi viết mục này): mọi số
trong mục khớp `EXPERIMENTS.md`; số timing và antenna của lượt 04 khớp
`reports/m6-l2/soc-04/sta-summary.rpt` và `grt-antenna-repair.log`; chuyện
Magic bị giết khớp `magic-drc-oom.txt`. Bản trước của đoạn này ghi số lượt 04
"khớp `manufacturability.rpt`", kể cả DRC; đó chỉ là so hai bản tóm tắt cùng
đọc một báo cáo rỗng (L54). các số của lượt 03 khớp
`reports/m6-l2/soc-03/sta-summary.rpt`, `manufacturability.rpt`,
`hold-worst-max_ss.rpt` (đường hold xấu nhất, ví dụ ở L52 lấy từ đây) và
`magic-drc-head.rpt`. Chưa kiểm: không chạy lại OpenLane trên laptop; lượt 06
chưa có kết quả; Magic DRC trên GDS cuối chưa từng chạy xong.

### Level 2 bước 4, lượt 06, 07 và 06L (2026-11-14/15; 06, 07 do Claude cloud chạy, 06L do Claude laptop chạy)

Nguồn số: `openlane/soc/EXPERIMENTS.md`, `reports/m6-l2/soc-06`, `soc-07`,
`soc-06L`.

**Lượt 06 và 07: biên antenna ở GRT là một sự đánh đổi, và đánh đổi kém.**

| Hạng mục | 06 (biên 10%) | 07 (biên 40%) | 04 (biên 80%) |
|---|---:|---:|---:|
| Diode antenna | 2.819 | 5.125 | 25.240 |
| Antenna còn lại sau định tuyến chi tiết (dây) | 178 | 149 | 62 |
| Vi phạm slew (max_ss) | 1.860 | 2.473 | 7.966 |
| Hold xấu nhất (ns) | +0,069 | +0,086 | +0,072 |
| KLayout DRC / LVS | 0 / đạt | 0 / đạt | 0 / đạt |

Bước sửa antenna ở GRT dựa trên độ dài dây ước lượng; dây thật sau định
tuyến chi tiết dài hơn, nên biên nhỏ để sót antenna, biên lớn thì chèn diode
tràn lan (diode là tải, nên slew tăng theo, L53). Không biên nào trong khoảng
này cho 0 antenna với số diode hợp lý. Hướng tiếp (chưa làm): sửa antenna
sau định tuyến chi tiết, hoặc đưa dây dài lên kim loại cao.

**Lượt 06L: Magic DRC trên GDS cuối, lần đầu chạy xong.** Laptop đã nâng
WSL lên 25 GiB RAM + 16 GiB swap. Cấu hình là của lượt 06, chỉ bật
`RUN_MAGIC_DRC`. Kết quả:

- Tới bước 57, mọi số trùng lượt 06 tới từng chữ số (hold +0,0688 ns,
  1.860 slew, 2.819 diode, 178 dây antenna, log GRT trùng từng dòng): máy
  cloud và laptop, cùng image Docker, cho cùng kết quả.
- Magic chạy 1 giờ 46 phút, giữ tới 24,5 GB trong RAM và máy phải dùng tới
  8,4 GB swap. Máy 16 GB của lượt 04 không thể chứa nổi.
- Kiểm theo L54 trước khi đọc số: log có "DRC Checking DONE", báo cáo ghi
  lúc 04:08:43 (sau khi bước bắt đầu 1 giờ 46 phút), Magic tự thoát, `dmesg`
  không có OOM.
- **83.620.768 ô lỗi trên 29 luật, tất cả nằm trong 16 macro SRAM, 0 ô ngoài
  macro** (xét theo tâm ô). Tên nhiều luật nói thẳng về lõi SRAM ("SRAM core
  transistor", "SRAM gate"). Ô nhớ OpenRAM dùng luật riêng của xưởng; bộ
  luật KLayout có sẵn danh sách loại trừ cho cell `sram` (nwell.6, nsd.1,
  nsd.2, psd.1, psd.2), còn bộ luật đầy đủ của Magic thì không. Chưa đối
  chiếu với tài liệu OpenRAM.
- **Không có ô nwell.4 nào.** 4.363 lỗi nwell.4 của lượt 03 (Magic đọc
  DEF/LEF) không xuất hiện khi đọc GDS: cách hiểu "lỗi giả do chế độ
  DEF/LEF" giờ có bằng chứng.
- Sau Magic, OpenLane đổi 83,6 triệu ô sang XML (15 GB khi dừng), tiến trình
  của OpenLane giữ 24,8 GB, swap 96–99%. Quân đồng ý dừng lúc 04:52 (mã
  137); các bước sau 58 không chạy, KLayout DRC và LVS lấy từ lượt 06.

**Dự đoán ghi trước của lượt 06L** (`reports/m6-l2/soc-06L/predictions-before-run.txt`):
"Magic chạy xong" đúng; "đỉnh 18–24 GB, không cần swap" sai; "Magic DRC 0
lỗi" sai nếu tính cả chip, đúng nếu chỉ tính phần ngoài macro; "nwell.4
biến mất" đúng. Cái sai về bộ nhớ đến từ việc ngoại suy từ một điểm (lượt 04
chết ở 15,9 GB khi đang nạp) mà không biết nạp xong cần bao nhiêu.

**Bài học riêng của lượt 06L.** Một con số DRC khổng lồ chưa nói gì nếu
chưa biết nó nằm ở đâu: tách theo vùng (trong/ngoài macro) và theo loại luật
biến 83 triệu thành "0 ở phần mình thiết kế". Và công cụ có thể sống qua
bước khó nhất rồi chết ở bước phụ: ở đây chính bước ghi báo cáo XML của
OpenLane tốn RAM hơn cả Magic.

### Level 2 bước 4, T043: sửa slew/cap trên dây chi tiết (2026-11-17; Codex B làm, Codex A rà, Claude duyệt)

Báo cáo `AI/T043-BAOCAO.md`, bằng chứng `reports/m6-l2/soc-T043/`. Kết quả:
**không đạt**; dừng sau probe 2 (2/2 probe, 0/4 lượt flow đầy đủ). Bản giữ vẫn
là T042-d (slew 351, cap 284 ở góc tệ nhất; (e) chưa đạt).

- **Phân loại lại phần còn lại của T042-d** (commit `730adce` trước giờ chạy
  probe 10,9 giây): slew ngoài ngoại lệ gồm 188 chân diode, 99 chân cell
  thường, 64 chân macro khác; cap gồm 122 chân net khác, 107 net tới macro, 51
  chân ra macro, 4 nhánh clock. 87% net vi phạm có diode.
- **D3, đo chỉ đọc 51 chân ra macro (giới hạn 0,02756 pF):** khoảng cách hình
  học 10,5–16,3 µm tới site trống đủ đặt bộ đệm `buf_1`; Cin cộng dây met1
  0,0030–0,0036 pF, dưới giới hạn. Đây chỉ là sàng lọc (chưa có via, coupling,
  pin access), nhưng **không có bằng chứng bất khả thi** cho nhóm này.
- **Probe 1:** từ ODB sau stage 42 của lượt d, 269 net dữ liệu mục tiêu để
  trống, 34.729 net còn lại (gồm 578 net clock) đặt `dont_touch`, gọi
  `repair_design` công khai với ký sinh `-global_routing`. Lệnh gãy ở
  `GRT-0232` ("Routing congestion too high") trước khi có DB sau sửa. Chưa biết
  là nghẽn thật hay lỗi khởi tạo guide: log có 1.000 cảnh báo GRT-0026 và
  35.543 driver chưa annotation trong tiến trình sửa, so với 1.059 ở STA riêng.
- **Probe 2 (D4, tag `soc-T043-probe2`):** cùng chuỗi và tập net như probe 1,
  chỉ đổi ký sinh sang `estimate_parasitics -placement` và bỏ định tuyến tổng
  thể tường minh. Dự đoán ghi trước giờ chạy 9,6 giây (`a756924`). Kết quả:
  `repair_design` xong (1 REPAIR_BEGIN, 1 REPAIR_END) nhưng DRT gãy
  `DRT-0218`; sau placement có 221 net bảo vệ khác trước sửa (206 đổi master
  của cell nối vào, 94 đổi vị trí, 79 vừa đổi cả hai), tập chân kết nối không
  đổi. Không có RCX/STA/antenna cuối, nên mọi số sau sửa ghi **chưa kiểm**.
  Dừng theo D4: 2/2 probe, 0/4 flow. Codex B rà độc lập (`T043-RASOAT.md`)
  đồng ý; ghi thêm rằng không chứng minh được binary không tự chạy định tuyến
  nội bộ, và kiểm chéo bằng parse TSV riêng cho đúng 221.
- Claude đã kiểm: mốc commit trước giờ chạy, mọi cấu hình giữ nền, không dòng
  ghi công AI, không `runs/`, báo cáo 9,1 MB (probe 1); với probe 2 chỉ đọc
  báo cáo, bản rà của Codex B và CI lượt 101 (xanh), không đọc ODB hay chạy lại. Chưa kiểm: không tự đọc ODB, không
  chạy lại; mọi số "sau sửa" của T043 ghi **chưa kiểm**, không phải 0.

### Level 2 bước 7, T049: họp về các hướng còn lại cho 10(e) (2026-11-20; codexA/codexB trả bài, agy/agy2 không ra file, Claude ghi sổ)

Đề họp `AI/T049-HOP-DE.md`, runner `AI/run_t049_hop.sh`; ý kiến `AI/T049-HOP-{codexA,codexB}.md`, phản biện `AI/T049-HOP2-{codexA,codexB}.md`.
**Không có lượt chạy nào; mọi xác suất và số S/C sau sửa dưới đây là ước lượng hoặc kịch bản, chưa kiểm.** (S/C = số chân slew ngoài ngoại lệ / cap ở `max_ss`.)

- **Chỉ 2/4 AI trả bài.** Không có `T049-HOP-agy.md`, `T049-HOP-agy2.md` (cả vòng 1 lẫn vòng 2); lý do **chưa rõ**, Claude chưa đọc log runner.
  Cả hai bản vòng 2 tự ghi "chưa đủ 3/3 nguồn" (codexB ghi kết quả vòng 2 là CANNOT-VERIFY), nên đây là ý kiến hai bên, không phải đồng thuận cả họp.
- **Cả hai chọn PA1 của codexA:** ECO chèn buffer không đảo theo cây RC thực, trên bản sao **d42 trước filler** (không dùng cha07 đã mang 357 bộ vi phạm mới),
  phủ hợp 324 net (250 net dài, 19 net ngắn, 51 chân ra macro, 4 nhánh clock), chia cả tải chức năng lẫn diode, không đổi RTL. Xác suất đóng (e) là
  **chủ quan**: codexA ~25%, codexB 30–50%. Thứ tự đề xuất: replay cổng điện trên 27 report đã lưu (phải ra lại 2664/2563 bộ, 357 mới), chạy khô binding
  chỉ-đọc trong image ghim (L64), rồi ba bài cơ chế một net (`bank7/dout0[7]`, `_16400_`, clock `net6044`) mới tới full. Hướng phụ: met5 vượt macro
  (LEF không có OBS met5, nhưng d42 có 42 strap nguồn met5 ngang qua macro, nên chưa có tuyến hợp lệ), và gating `din0` theo bank trong
  `soc_sram_bank.sv` (đổi RTL; chữa hết nhóm 122 liên kết vẫn còn **290/180**).
- **Phần dư dự báo:** kịch bản codexA chữa 60–80% nhóm dữ liệu, không lỗi mới, vẫn còn S≈70–140, C≈46–98. Ba mẫu một net sạch chỉ đưa 351/284 xuống
  **337/281**. Đếm lại từ CSV: 250 net dài gánh 296 slew/229 cap; **19 net ngắn vẫn gánh 54 slew**, nên chỉ chữa dây dài là sót lỗi; 180/233 net cap
  cell thường có riêng Cwire > 0,2 pF (tăng drive vô ích).
- **Phê bình của codexB với PA1:** cổng mở full "giảm ≥150 slew/≥150 cap" vẫn cho phép còn 201/134, xa mức ≤25/≤25 mà codexA đặt cho full 2;
  muốn tới đó từ d phải giảm ít nhất **326/259**. Vì vậy trước khi gọi full 1 "đáng chạy" phải dự báo được phần dư và cách đóng nó trong lượt cuối.
  Hai bản vòng 2 viết song song; codexA, độc lập, cũng siết điều kiện mở full theo độ phủ toàn chip và mô hình không còn lỗi/UNKNOWN, không mở chỉ vì dự báo giảm 150/150.
- **Hai đính chính với đề họp (đề do Claude viết):** (1) 122 liên kết hai bank **không phải 122 flop**: nguồn là **43 `dfxtp` + 79 `a22o_2`**
  (24 + 28 cell khác nhau, tổng 52 chân nguồn phân biệt). (2) "Kết luận tạm" của đề quá mạnh: cận 834–1150 µm chỉ đúng cho **bố cục d**; trên s2 cùng
  122 cặp chân chỉ cách 304,26 µm; T048 giữ 518 cell chung cố định và K2 thiếu 4 cell, nên cận d **không phủ định mọi bố cục hay mọi RTL** (L67).
- **Đồng ý chung:** cận hình học không cấm buffer chia dây (mỗi driver chỉ thấy đoạn kế tiếp); các lượt T043/T045/T046 gãy vì công cụ/script, không chứng
  minh bất khả thi; bỏ lặp s1/s2/K1/K2; bỏ tăng drive đơn thuần; **không nhận ngoại lệ Liberty rộng**; nếu cổng sàng lọc không qua thì chốt T042-d, ghi
  (e) chưa đạt 351/284. Dự thảo câu chữ cho SPEC: `AI/T050-NGOAILE-10E-DUTHAO.md` (chưa áp, chờ Quân).
- Claude đã kiểm: đọc đủ bốn file của codexA/codexB, đối chiếu số giữa hai bên (khớp nhau). Chưa kiểm: không tự đếm lại CSV/SPEF/DEF, không đọc log runner
  để biết vì sao agy/agy2 không ra file.

### Level 2 bước 6, T048: hook phân cụm cell theo bank (2026-11-20; Claude viết đề; Codex B làm B0 và báo cáo, Codex A rà)

Đề `AI/T048-DE.md`, script một mạch `AI/run_t048_sangloc_all.sh` (Codex B làm, Codex A rà, dự phòng agy2). Kết quả B0 ở cuối mục; m1, c1 chưa chạy.

- **Vì sao hook, và vì sao trên s2 chứ không trên bố cục d.** Phân loại 250 liên kết theo neo: 122 là một flop lái `din0` của bank k và k+4
  cùng cột, 65 là `dout0` → cell, 54 chỉ có cell, 9 loại khác. Ở bố cục d hai chân `din0` cùng bit nằm ở cạnh Bắc của hai hàng, cùng hoành độ,
  **thân bank k+4 chắn giữa**: chân cố định nên dời flop đi đâu cũng không bỏ được đoạn vòng (cận dưới với `din0[11]` là 917 µm). s2 cho hai bank
  đối mặt qua hành lang, cạnh vòng chân–chân 126 → 2; phần còn dài là đoạn cell ↔ chân (flop và mux ở dải giữa), đúng phần hook nhắm tới. Giá của s2
  ghi trước: dây +6,65%, clock +1,04% ở stage 23.
- **Cơ chế (đã đọc trong file chạy khô của T047, chưa chạy):** OpenLane 2.3.10 có sẵn bước `Odb.ManualGlobalPlacement`, nhận
  `MANUAL_GLOBAL_PLACEMENTS` ("vị trí global, chưa hợp lệ hóa, không cố định"), nằm sau bước sửa điện sau GPL. Đề dời nó lên **ngay sau GPL**
  (lớp flow con chỉ đổi thứ tự, mẫu đã chạy được ở `flow_t043.py`) để bộ sửa điện thấy vị trí mới; nếu không, buffer chèn theo vị trí cũ nằm lại
  ở dải giữa. Loại: fence/region (GPL có áp không thì chưa xác nhận; s1 cho thấy GPL để 95 cell trong vùng cấm), `set_placement_padding` (chỉ nới
  bề ngang, không hút), `PL_SOFT_OBSTRUCTIONS` (đẩy mọi cell). Dự phòng: bước ODB tự viết cùng vị trí, chỉ khi đọc nguồn ở B0 thấy bước có sẵn
  đặt FIXED hoặc đổi orientation sai.
- **Thứ tự rẻ trước đắt:** B0 offline tính **trần lý thuyết** (đặt mọi cell của cụm đúng đích trên bản sao DEF, đo bằng đúng script ghim; trượt
  ngưỡng thì dừng, 0 tag), hiệu chuẩn phép đo ở stage 29 (vị trí hợp lệ đầu tiên sau hook) → chạy khô trong image → đăng ký dự đoán → **m1 một cụm**
  → chỉ khi m1 có tác dụng đo được mới chạy **c1 cả chip**. m1 không có tác dụng: ghi FAIL, dừng, không viết thêm hook, không mở flow đầy đủ.
- **Cổng mới đáng học:** đo 250 liên kết có thể bị "lách" bằng cách chuyển dây dài sang net đầu vào của cell bị dời (net này không nằm trong tập 250).
  Vì vậy có cổng chống chuyển lỗi trên **mọi net** cùng stage, so với chính s2 không hook: không thêm net vòng nào, và ít nhất một nửa phần giảm của
  250 liên kết phải là giảm thật toàn chip. Ngưỡng chi phí: dây ≤ 1,08 × d (s2 đã +6,65%, hook thêm ≤ 1,35 điểm) và ≤ 1,015 × s2; clock ≤ 1,03 × d.
- **Rủi ro lớn nhất, ghi trước:** 51 liên kết chỉ-cell vẫn > 600 ở s2 không có chân macro làm neo; phải gán qua mức 2 của netlist, và mux gộp nhiều
  cột thì không gán được. Từ hành lang về dải giữa vẫn phải qua một hàng macro cao 416,54 µm, nên dây có thể chỉ chuyển chỗ. Ước lượng chủ quan:
  khả năng cả c1 qua mọi cổng là thấp; trần lý thuyết ở B0 là nơi rẻ nhất để biết.
- **Kết quả B0 (Codex B làm, báo cáo `AI/T048-SANGLOC-BAOCAO.md`): FAIL offline ở B0.3, dừng trước B1; 0 tag đã tiêu** (`dry-T048-c1`, `soc-T048-m1`,
  `soc-T048-c1` đều 0 lần), ngân sách 2 flow + 1 Magic còn nguyên, giữ T042-d. Hiệu chuẩn trên bản sao s2-23 không sửa khớp T047 (250/250, N600 217, vòng 110,
  p95 2777,465 µm). Trần lý thuyết = bản sao s2-29 thay tọa độ cell cụm, **bỏ qua hợp lệ hóa và sức chứa**; đo được cả 30.035 net tín hiệu, 0 không xác định:

  | Cổng B0.3 | Ngưỡng | K1 (169 cell) | K2 đã lưu (226 cell) |
  |---|---|---:|---:|
  | G2 N600 trên 250 liên kết | ≤ 50 | 207 | 207 |
  | G3 liên kết vòng | ≤ 25 | 93 | 84 |
  | G4 p95 | ≤ 550 µm | 2779,72 | 2779,72 |
  | C1 HPWL / d29 | ≤ 1,080 | 1,312 | 1,359 |
  | T2 N600 toàn chip (giới hạn 744 − 0,5 × (217 − 207)) | ≤ 739 | 1167 | 1223 |

  Trần đẹp nhất cũng chỉ bớt 10 liên kết dài, trong khi toàn chip thêm 423/479 net dài: dây chỉ **chuyển chỗ** sang net đầu vào của cell bị dời, đúng điều cổng
  chống chuyển lỗi được đặt ra để bắt. B0.4 (sáu baseline, hiệu chuẩn đủ d29) và B0.5 (đọc binding, chọn cơ chế) **chưa kiểm**; collector toàn chip trên s2-23
  trả exit 2 vì chân HI của hai tie-cell nằm trong thân macro, nên N600/vòng toàn chip s2-23 ghi null, không chạy lại.
- **Cận hình học, chỉ cho bố cục d:** 122/122 liên kết hai bank (`din0` bank k và k+4 cùng cột) có cận dưới > 600 µm (834,06–1149,58 µm; ví dụ `din0[11]` 917,02 =
  557,60 + 2 × 179,71) vì thân bank k+4 chắn giữa hai chân cố định. Cận này đúng **với bố cục d và mô hình tránh thân macro 2D**; không áp sang bố cục khác
  (s2 đưa cùng cặp chân về 304,26 µm) và không cấm buffer chia dây (L67). Neo nguồn của 122 liên kết giữ nguyên ở cả K1, K2 vì là cell chung nhiều cụm.
- **Rà độc lập (Codex A, `AI/T048-SANGLOC-RASOAT.md`): FAIL** vì lỗi chặn ở định nghĩa mức 2: script `cluster_t048.py` tự thêm luật "bỏ cell có hàng xóm chung"
  không có trong đề (đề cấm thêm luật gán), làm thiếu 4 cell (`_28170_`, `_28172_`, `_36730_`, `_36966_`): **K2 đúng đề là 230 cell, bản đã đo là 226**; script
  còn ghi nhầm lý do `multi_level1_cluster`. Mọi số đo trên DEF đã lưu tái hiện đúng (hash, 17/17 đầu vào, 0 sai lệch đích, cận 122), và quyết định dừng vẫn có
  căn cứ: 122 liên kết giữ neo theo luật đúng nên đã vượt G2 ≤ 50 ở mọi K. Nhưng không được gọi số 226 cell là "trần K2 theo đề"; trần 230 cell **chưa kiểm** (L68).
- Claude đã kiểm: đọc báo cáo và bản rà, đối chiếu bảng cổng giữa hai file. Chưa kiểm: không tự đọc JSON trong `reports/m6-l2/soc-T048/`, không dựng lại K2 230 cell.

### Level 2 bước 5, T047: họp bố cục, chốt sàng lọc cấu hình thuần (2026-11-20; codexA/codexB/agy/agy2 họp, Claude viết đề, chưa chạy)

Họp `AI/T047-HOP-DE.md`, ý kiến `AI/T047-HOP-{codexB,agy,agy2}.md`, phản biện `AI/T047-HOP2-*.md`; đề thực thi `AI/T047-DE.md`,
script một mạch `AI/run_t047_sangloc_all.sh`. **Chưa có số đo nào của bố cục mới; mọi số dưới đây là đề hoặc dự đoán.**

- **Vì sao đổi hướng:** T046 cho thấy gốc của (e) là bố cục: 250 net dữ liệu (dây 814,76–1378,62 µm, median 1118,87) phải vòng chữ U
  quanh một hàng macro SRAM (683,10 × 416,54 µm) vì hai bank cùng cột (k và k+4) quay port0 cùng một hướng. Quân mở điều cấm về
  floorplan, vị trí/hướng macro và cấu hình OpenLane; vẫn cấm RTL, `picorv32.v`, SPEC, trần SDC; chức năng giữ nguyên.
- **Phản biện vòng 2 bắt được:** "ép 100% repeater ra rãnh" của agy/agy2 chỉ đúng tại tâm vùng cấm (codexA, codexB tìm phản ví dụ số);
  sàng lọc tới bước 36 ban đầu bị coi là vượt phạm vi (sau đó Claude cho phép tới ~36); phễu của agy để hở 108 µm row sau lưng macro;
  agy2 Sơ đồ 1 không đảo hướng và làm hai chân cùng bit xa hơn (557,60 → 731,68 µm); tỷ lệ 4,99/40 là 12,5%, không phải 20%.
- **Quyết định (Quân + Claude):** sàng lọc rẻ **cấu hình thuần**, không hook tự chế. s1 = agy Sơ đồ 1 (giữ 16 tọa độ của d, đảo hướng
  hàng 2 và 3 để hai hàng mỗi RAM quay port0 vào cùng một rãnh 141,06 µm, thêm 10 hộp `FP_OBSTRUCTIONS`), sửa phễu phủ trọn bề ngang
  macro + halo và mép trên lưới row 1332,80. s2 = bố cục A của codexB (die 3460 × 3100, hành lang đối mặt 304,26 µm), chỉ vị trí/hướng.
  Claude kiểm số học bằng Python: 0 lệch lưới, 0 chồng, trong core.
- **Ngưỡng đăng ký trước (trên 250 liên kết neo chức năng, ở global placement):** ánh xạ 250/250; N600 ≤ 50; còn vòng quanh macro ≤ 25;
  p95 ≤ 550 µm; nguồn 16 macro không lỗi; 16 macro/tên/kết nối không đổi; tổng dây chip và dây clock không tăng so với T042-d cùng
  stage 23; thêm: không tắc nghẽn ở định tuyến tổng thể. Rủi ro Claude ghi trước: nguồn của nhiều liên kết nằm ở dải giữa, cả hai sơ đồ
  vẫn đặt một hàng macro giữa dải giữa và rãnh port0, nên có thể cả hai FAIL; khi đó báo đúng như vậy, không nới ngưỡng.
- **Hai lỗi script khi tổ chức họp:** (1) runner treo vô hạn sau khi các AI đã viết xong: `exec > >(tee -a LOG)` cộng `wait` trần (L65);
  sửa bằng `wait "${pids[@]}"` (commit `a518f69`). (2) Codex A hết hạn mức (Quân báo), nên vòng 1 thiếu `T047-HOP-codexA.md`; vòng 2 chạy bằng runner riêng `run_t047_hop2.sh`.
  Runner T047 vì vậy cho người rà dự phòng: Codex A không ghi được dòng kết luận thì chuyển agy2 và ghi lý do vào log.
- Ngân sách còn nguyên: 2 flow đầy đủ + 1 Magic. Sàng lọc không tính ngân sách nhưng mỗi tag một lần (`soc-T047-s1`, `soc-T047-s2`),
  chạy khô trong image trước (L64), dự đoán commit trước khi chạy. Sau hai sàng lọc dừng; Claude + Quân chọn bản vào lượt flow 1 hoặc dừng.
- **Sàng lọc lần 1 (Codex B làm, Codex A rà, 2026-11-20): dừng ở B0.6, s1 và s2 = CANNOT-VERIFY.** B0.1–B0.5 sạch (image, PDK, hai tag
  nháp `dry-T047-s1/s2` tới `Yosys.JsonHeader`, loader nhận đúng 10 hộp/16 macro, parser DEF/LEF tự viết khớp 1926/1926 chân). Nhưng
  proxy mục 5 lấy **tâm bbox chân** làm đầu mút và cấm đi xuyên phần trong 16 macro, trong khi mọi chân tín hiệu của SRAM OpenRAM là
  một hình met3/met4 0,38 × 1,06 µm nằm **trong** thân, chạm đúng một cạnh: tâm luôn ở trong thân 0,53 µm (ví dụ `bank[2]/din0[11]`
  tâm (1859,63; 535,69), thân tới y = 536,22). Kết quả: L chỉ xác định cho 54/250 liên kết (những liên kết không có chân macro), không
  có N600/vòng toàn tập để hiệu chuẩn. Codex B dừng đúng, không tự chiếu hay nới luật, không tiêu `soc-T047-s1/s2`, B1–B3 chưa vào;
  Codex A tính lại độc lập, PASS (báo cáo đúng bằng chứng). Lỗi này thuộc đề (Claude), lặp L61/L63: định nghĩa đo chưa thử trên dữ liệu đã lưu (L66).
- **Bản sửa (Quân quyết tiếp tục; Claude đăng ký `AI/T047-DE.md` Phụ lục A trước khi có số ứng viên):** đầu mút chân macro = tâm bbox
  chiếu vuông góc lên **đúng cạnh mà bbox chân chạm** (lấy từ LEF + hướng); chạm 0 hoặc 2 cạnh thì không xác định. Cân nhắc thêm: chiếu
  lên cạnh gần nhất (trên LEF này trùng kết quả ở cả 123 chân), bỏ macro của chính chân khỏi vật cản (loại: cho dây xuyên OBS, làm ngắn
  đúng các net bệnh) và co vật cản (loại: đổi mọi cạnh). Ngưỡng G1–G9 và tiêu chí hiệu chuẩn (vòng ≥ 225, N600 ≥ 200 trên d23) **không đổi**.
  Claude kiểm trên file đã commit: 329/329 đầu mút trong (196 liên kết) đều ở trong chính macro của chân và được luật mới xác định (dịch 0,53 µm).
  Script `SoC/reports/m6-l2/soc-T047/recalibrate_b06.py` (stdlib, ghim sha256 `measure_t047.py`) qua selftest 12/12 và một DEF giả;
  **chưa chạy trên DEF d23/d36 thật** (cần laptop), nên chưa biết 250/250 và hai tiêu chí hiệu chuẩn. Runner `AI/run_t047_sangloc_resume.sh`
  chặn B1–B4 nếu hiệu chuẩn lại không PASS; khi đó ghi CANNOT-VERIFY và dừng, không sửa luật lần nữa (lần thứ ba một bước chuẩn bị gãy).
- **Sàng lọc lần 2 (Codex B làm, Codex A rà PASS, 2026-11-20): s1 FAIL, s2 FAIL.** Hiệu chuẩn lại B0.6' qua (d23: L xác định 250/250,
  N600 250, vòng 230). Dự đoán commit `4a70bb9` trước khi chạy; mỗi tag một lần, 17 phút mỗi lượt, exit 0, không OOM.
  s2 (stage 23): N600 **217** (ngưỡng ≤ 50), vòng **110** (≤ 25), p95 **2777 µm** (≤ 550), HPWL **×1,067**, clock ×1,010 so d23.
  s1: trượt dây (HPWL ×1,029 > 1) và 95 cell nằm trong hộp cấm ở GPL (0 sau hợp lệ hóa); N600/vòng/p95 của s1 **chưa kiểm** vì 5 liên kết có chân
  cell nằm trong thân macro (luật chỉ chiếu chân macro). G1, G5, G6, G8 qua ở cả hai. Đổi hướng đã bỏ gần hết cạnh vòng chân–chân
  (macro–macro 126 → 2) nhưng cạnh cell–macro/cell–cell còn 61/48 (s2): nguồn chức năng của nhiều liên kết (flop `wdata`, cây mux `rdata`) nằm ở
  dải giữa, và một hàng macro vẫn chắn giữa dải giữa và rãnh chứa chân, đúng rủi ro Claude ghi trước. Chỉ báo cáo (stage 36): net toàn chip > 600
  439 → 234 (s2) / 171 (s1), net vòng 417 → 193 / 39. Lỗi gặp: so digest image kèm tag (Docker trả dạng không tag), `KeyError` vì SITE nằm trong
  tech LEF, quên mở wildcard SPECIALNETS, nhầm schema sự kiện Docker; đều sửa ở phần đọc offline, không chạy lại EDA. Kết luận: giữ T042-d; Quân
  chọn đi tiếp hướng hook (T048).

### Level 2 bước 4, T046: Magic xong, họp bốn AI, bài thử một net (2026-11-19/20; Gemini chạy Magic, Codex A/B và agy/agy2 họp, Claude duyệt)

Báo cáo `AI/T042-BAOCAO.md` (mục Magic cuối), rà `AI/T042-RASOAT-MAGIC.md`, họp `AI/T046-HOP-*.md` và `AI/T046-HOP2-*.md`,
bài thử `AI/T046-THU1NET-BAOCAO.md` và `AI/T046-THU1NET-RASOAT.md`. Kết quả: **tiêu chí 10 (a)–(d) đạt trên T042-d, (e) chưa đạt (351 slew, 284 cap ở `max_ss`).**

- **Magic DRC trên đúng GDS T042-d** (hash khớp `selected.json`): 75.792.909 hộp lỗi, **0 ngoài 16 macro SRAM** (theo tâm ô và theo hộp trọn vẹn), gần biên macro nhất 9,04 µm.
  Lượt hợp lệ theo L54: có `DRC Checking DONE`, báo cáo 3,06 GiB ghi sau 1 giờ 45 phút, Magic và container thoát 0, không OOM; ngưỡng dừng (RAM trống <1 GiB và swap >14 GiB) không chạm
  (RAM thấp nhất 53 MiB, swap tối đa 7,6 GiB). agy2 tự đếm lại bằng Python riêng ra cùng số. Chưa kiểm: hash 3 file PDK ngoài workspace (lấy từ file bằng chứng), bộ luật riêng của xưởng cho lõi OpenRAM.
- **Họp bốn AI (nghiên cứu sâu, mức suy luận cao nhất), hai vòng:** cả bốn khuyến nghị chốt T042-d, ghi (e) chưa đạt; nếu đuổi thì chỉ bài thử một net trước.
  Ba nhóm vi phạm: 51 chân `dout0` macro (giới hạn Liberty 0,02756 pF, vượt nhẹ, có chỗ đặt `buf_1` cách 10–16 µm); 233 chân cap và 351 chân slew của cell thường
  do net dài 0,9–1,4 mm đi vòng macro (dây chiếm 92–94% tải; trần SDC 0,2 pF và 0,75 ns); sửa riêng 51 chân macro vẫn còn 351 slew và 233 cap.
  Phản biện bắt được: tọa độ bài thử của agy lệch hơn 100 µm, đếm nhóm slew sai (52/298 thay vì 54/296), công thức dự báo sai, chọn cha07 đã nhiễm 357 vi phạm mới thay cho `d42` sạch.
  Không thống nhất: ngoại lệ "trong giới hạn Liberty" của agy/agy2 bị codexA/codexB bác (đổi trần SDC là đổi tiêu chí, quyền của Quân; chưa ai kiểm miền bảng NLDM; 64 chân macro có giới hạn chặt hơn).
- **Bài thử một net (nền `d42`, tag `soc-T046-N1`/`N2`, mỗi tag một lần):** cả hai chạy gãy trước khi chèn buffer. Q1: `AttributeError: 'dbWireDecoder' object has no attribute 'getPoint_ext'`
  (kèm `STA-0564` ở `report_units` mà script bỏ qua). Q2: `'dbBlock' object has no attribute 'getDb'` (phải lấy database qua `Tech.getDB()`). Cả hai là lỗi script Python, không phải lỗi của ý tưởng.
  14/14 hàng dự đoán là CHƯA KIỂM. Q2 thu được: net `_16400_` driver ở Nam, 12 tải đều ở Bắc, không khóa `dont_touch` chồng, không gặp ODB-0370. Bên rà: `THU1NET-REVIEW: CANNOT-VERIFY`.
  Theo nhánh đăng ký trước ("không kiểm được thì chốt T042-d"), hướng đuổi tiếp dừng; bản giữ vẫn T042-d. Quyết định ghi (e) vào SPEC thuộc Quân.

### Level 2 bước 4, T045: lặp ECO trên cha trước filler (2026-11-19; Codex A viết, Codex B rà, Gemini thu và rà, Claude duyệt)

Báo cáo `AI/T045-BAOCAO.md` mục 8–9, rà `AI/T045-RASOAT.md`. Kết quả: **ECO 1 gãy sớm, chưa có số điện nào của ứng viên;**
ngân sách 1/1 ECO đã tiêu, ECO 2 không mở; bản giữ vẫn là T042-d, (e) chưa đạt.

- **Phát hiện đúng ở bước đề:** cha "cuối" của Probe 2 đã có filler, sàng lọc cho 0 khoảng trống đặt buffer; ECO thật chạy trước
  filler. Cha đổi sang ODB stage 07 (ngay trước `FillInsertion`), sàng lọc cho 90.461 khoảng vừa `buf_1`.
- **Ba lần chuẩn bị gãy trước khi chạy** (bản rà FAIL, E1 manifest băm đúng file người rà ghi vào, E2 mất kiểm `dont_touch` của load,
  hạn mức): tốn khoảng 3 giờ nhưng không tốn lượt ECO; chính sách manifest đổi: tài liệu rà không đóng băng, hash ghi vào
  `invocation.json` lúc chạy.
- **Chạy:** supervisor tách phiên chạy đúng thiết kế, không có khoảng hở giám sát (318 mẫu bộ nhớ liên tục, không OOM); ECO 1
  chạy 18 phút rồi gãy trong `repair_design`: `[ODB-0370] Attempt to disconnect iterm of dont_touch instance _36449_`.
  Nguyên nhân theo báo cáo (chưa tự kiểm ODB): khóa `dont_touch` cả 315 driver làm 46 net con có cả driver lẫn tải đều khóa;
  `makeRepeater` cố ngắt chân của driver bị khóa. Cha stage 07 đo lại: `max_ss` slew 296, cap 285, setup 4,585 ns, hold 0,030 ns.
- Claude đã kiểm: mốc commit trước giờ chạy (1.570 giây), không dòng ghi công AI, phần kết luận và 9.1 của báo cáo. Chưa kiểm:
  không tự đọc ODB hay log, không chạy lại; bên thu là Gemini qua `agy`, bên rà là Gemini qua `agy2` (PASS, 0 sai lệch số liệu).

### Level 2 bước 4, T044: sửa slew/cap trên dây thật, H1 (2026-11-18/19; Codex A và B làm chéo, Claude duyệt)

Báo cáo `AI/T044-H1-BAOCAO.md` mục 12–15, bằng chứng `reports/m6-l2/soc-T044-H1/`. Kết quả: **không đạt (e)**;
H1 dùng hết 2/2 probe, 0 lượt flow đầy đủ; bản giữ vẫn là T042-d. Ba hướng H1, H2, H3 được viết đề song song,
nhưng chỉ H1 được chạy: H2 (giảm margin antenna GRT 10 xuống 0) có dự báo chỉ bớt tối đa 1 chân mỗi loại, H3 còn
hai chặn trùng với chuỗi khởi tạo guide của H1. Giả thuyết "riêng 12 đến 20 diode đã vượt giới hạn chân macro"
bị bác bằng số từ Liberty.

- **Trước khi chạy:** hai bản đề H1 viết độc lập (do hai phiên nhầm lệnh) được Codex A rà (F1–F10) rồi hợp nhất.
  Codex B rà mã chạy theo C7 và bắt 4 lỗi chặn (hồ sơ chưa đồng bộ, cổng stale-wire dùng sai mốc, thiếu kiểm
  displacement cho diode, supervisor không giữ khóa đúng vòng đời). Sửa trước khi chạy không tốn probe.
- **Probe 1** (35 phút): đi hết init P2, repair (38/269 net tách, 46 buffer, dịch tối đa 8,47 và 22,29 µm),
  incremental GRT overflow 0 và DRT chính DRC 0 (hai probe T043 gãy trước DRT). Gãy ở cổng: 101 net ngoài target
  đổi wire (5 clock, 7 trong 221 của T043) dù cell, guide, PDN không đổi.
- **Probe 2** (77 phút, cổng wire đổi từ chặn sang ghi nhận, thay bằng cổng điện): chạy tới STA cuối rồi sập cổng
  điện mới (`ValueError`, độ phủ tên chân clock khác ở 15/45 cặp góc và net). Đánh giá offline theo giao thức ghi
  trước khi đọc số: 20 hàng dự báo, 8 đúng, 10 sai, 2 chưa kiểm. Điện cuối ở `max_ss`: slew ngoài ngoại lệ
  351 xuống 296, cap 284 lên 285; setup tối thiểu 4,585 ns, hold tối thiểu 0,030 ns, 0 path âm. Nhưng 357 bộ
  (góc, loại, chân) vi phạm mới trên 99 chân (74 chân cell cũ, 25 chân cell mới); ở `max_tt` slew 10 lên 23.
  Chưa kiểm: so từng chân cho 5 net clock, KLayout, LVS và Magic của ứng viên.
- **Sự cố:** supervisor chết cùng phiên Codex A khi hết hạn mức (18:02 UTC); container vẫn chạy mồ côi, watcher
  tạm canh C5 từ 18:20; đầu ra sau chạy được tái tạo thủ công và ghi rõ.
- Claude đã kiểm: mốc commit trước giờ chạy (12,6 giây ở Probe 1), không dòng ghi công AI, thứ tự giao thức
  (chẩn đoán commit trước khi đọc số điện, 205 giây), tóm tắt bảng chấm và bảng điện của báo cáo. Chưa kiểm:
  không tự đọc ODB hay `sta.log`, không chạy lại công cụ; 15.4 và phần vật lý là lời báo cáo của Codex A.

### Level 2 bước 4, T042: sửa slew/cap bằng bộ đệm (2026-11-15; Codex làm trên laptop, Claude cloud duyệt)

Báo cáo `AI/T042-BAOCAO.md`, bằng chứng `reports/m6-l2/soc-T042/`. Kết
quả: **không đạt (e)** sau đủ 4/4 lượt; (b), (c), (d) và KLayout DRC giữ
được ở mọi lượt; Magic DRC chưa chạy trên GDS lượt d.

| Lượt (cha) | Thay đổi duy nhất | Slew ngoài ngoại lệ | Cap | Setup ns | Hold ns | Bộ đệm |
|---|---|---:|---:|---:|---:|---:|
| T040 | | 1.143 | 560 | +7,02 | +0,024 | 6.599 |
| a (T040) | `GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH` 0 → 600 µm | 596 | 377 | +6,92 | +0,035 | 7.337 |
| b (a) | 600 → 300 µm | 393 | 298 | +5,36 | +0,025 | 9.293 |
| c (b) | 300 → 150 µm | 329 | 269 | +0,23 | +0,012 | 15.182 |
| d (b), bản chọn | `CTS_CLK_MAX_WIRE_LENGTH` 0 → 1000 µm | 351 | 284 | +4,99 | +0,030 | 9.304 |

Slew và cap là số của góc tệ nhất (`max_ss`), không cộng các góc.

- Bước đo trước khi chạy (L56) tìm đúng nhóm chính: dây dữ liệu đọc ra từ
  bộ nhớ dài 1,4–1,6 mm, mỗi dây 12–20 diode. Giá trị 0 của biến chiều dài
  dây cho công cụ tự chọn 6.335 µm, dài hơn mọi dây trong chip, nên trước
  T042 bộ sửa gần như không chèn bộ đệm theo chiều dài (L57).
- Lượt d sửa được clock gốc mà hold không vỡ, khác lượt 03 (bổ sung L52).
- Phần còn lại: 1 slew và 4 cap trên nhánh clock, 51 chân ra macro vi phạm
  cap (giới hạn thư viện 0,02756 pF), còn lại ở cell thường và diode; thêm
  ngoại lệ cho clock và chân ra macro vẫn không đủ để đạt (e).
- Claude đã kiểm: mỗi lượt chỉ đổi một biến so với cha (so file cấu hình),
  phần phân loại commit trước lượt đầu (`e7f5bfd`), không dòng ghi công AI,
  không `runs/`, CI xanh. Chưa kiểm: không tự đếm lại slew/cap từ
  `checks.rpt`; chưa có rà soát cuối của tài khoản Codex thứ hai.
- Lịch sử Git: commit lưu dở mang 191 MB log thô, xóa ở commit sau. Claude
  viết lại nhánh để bỏ 10 file đó khỏi lịch sử; cây cuối, thứ tự và giờ
  commit giữ nguyên (Quân chọn, 2026-11-15).
- Quân cho tạm dừng Level 2 tới chiều thứ ba 2026-11-17.

### Level 2 bước 4, T040 và T041 (2026-11-15; Codex `gpt-6.1-sol` làm trên laptop, Claude cloud duyệt bằng báo cáo và log)

Sau lượt 08 còn hai tiêu chí chưa đạt: antenna (174 net) và slew/cap. Hai
việc được giao song song; báo cáo ở `AI/T040-BAOCAO.md`, `AI/T041-BAOCAO.md`,
bằng chứng ở `reports/m6-l2/soc-T040/` và `soc-T041/`.

| Mục | Lượt 08 | T040 (sửa antenna sau đi dây chi tiết) | T041b (macro xếp vòng) |
|---|---:|---:|---:|
| Khuôn µm | 3300 × 3100 | 3300 × 3100 | 3300 × 3240 |
| Antenna net / pin | 174 / 184 | **0 / 0** | 137 / 148 |
| Diode | 2.125 | 2.437 | 2.431 |
| Max slew / max cap | 1.336 / 556 | 1.351 / 560 | 1.514 / 619 |
| Tổng chiều dài dây | 2,48 m | 2,48 m | 2,71 m |
| Setup / hold xấu nhất (9 góc) | +7,116 / +0,024 ns | +7,018 / +0,024 ns | +6,143 / +0,084 ns |
| Lỗi đi dây, KLayout DRC, LVS | 0, 0, khớp | 0, 0, khớp | 0, 0, khớp |

- **T040 đạt mục tiêu của đề.** Một bước mới (`SoC.RepairAntennasPostDRT`,
  file `openlane/soc/flow_t040.py` và `repair_antennas_post_drt.tcl`) chèn
  ngay sau bước đi dây chi tiết. Mỗi vòng: đo antenna trên dây thật, chèn
  diode một lần, đi dây chi tiết lại, đo lại. Lượt chính: 174 → 2 → 0 net sau
  hai vòng. Đây là lần đầu bốn tiêu chí (a) đến (d) của đặc tả cùng đạt
  trên một lượt (L55).
- **Giới hạn của T040.** Slew/cap không đổi (tiêu chí (e) chưa đạt). Thử
  bước này trên dữ liệu của lượt 08L còn 1 net sau bốn vòng (186 → 4 → 1 →
  1 → 1), nên cách sửa không bảo đảm về 0 với mọi sơ đồ đặt khối. Chưa có
  AI thứ hai rà soát (Gemini qua 9router treo hai lần). Magic DRC chưa chạy.
- **T041 không đạt.** Bản đầu (khe giữa macro 40 µm) dừng ở đi dây tổng thể
  với GRT-0118 (nghẽn). Bản b nới khe lên khoảng 100 µm thì chạy hết, nhưng
  dây dài hơn 9%, slew và cap tăng; antenna chỉ giảm xuống 137 (L56).
- **Claude đã kiểm khi duyệt:** đọc mã bước mới (dùng `check_antennas` chuẩn
  của OpenROAD, báo lỗi nếu không nhận được số hợp lệ); so `config-T040.json`
  với `config.json` (chỉ khác tên flow, số vòng, biên 0); đối chiếu
  `summary.json` với số Quân đọc trực tiếp từ thư mục lượt chạy trên laptop
  (bước 44: "Found 0 net violations"); commit không có dòng ghi công AI,
  không có `runs/`; CI của nhánh xanh. **Chưa kiểm:** không chạy lại lượt
  nào; không đọc từng dòng của chín báo cáo timing.
- **Phân loại slew của T041b ở góc chậm nhất** (Codex đếm từ `checks.rpt`):
  474 chân macro (trong đó 208 chân `addr0`/`wmask0` đã là ngoại lệ trong
  đặc tả), 521 chân diode, 518 chân cell thường, 1 cổng; dây clock gốc tệ
  nhất 2,8 ns so với giới hạn 0,75 ns. Hướng tiếp theo nhắm vào bộ đệm trên
  dây dài và clock gốc, trên nền lượt 08 cộng bước T040; đây là suy luận từ
  số liệu, chưa thử.

### Level 2 bước 3: tổng hợp Yosys cấu hình Level 2 (2026-11-14, T038: Gemini 4 Argon qua 9router làm)

**Lỗi ở đề, do Claude viết.** Bản đầu của đề T038 yêu cầu "số cell bộ nhớ
`$mem*` còn lại phải là 0 ở Level 2". Sai: PicoRV32 có tệp thanh ghi
`cpuregs` (32 thanh ghi 32 bit) viết dưới dạng mảng, và `make soc-synth` giữ
mọi mảng ở dạng cell bộ nhớ (`memory -nomap`), nên cấu hình nào cũng còn
đúng một `$mem`: `u_cpu.cpuregs`. Điều thật sự cần kiểm là không còn `$mem`
nào thuộc `u_cpu_ram` hay `u_tensor_ram`, vì hai RAM đó phải thành 16
instance macro. Người nghi ngờ yêu cầu "0 `$mem`" đầu tiên là Claude trên
laptop, khi xem log Gemini chạy thử Yosys và thấy nó đọc tới `cpuregs` trong
`picorv32.v`. Claude cloud kiểm lại bằng Yosys 0.33 và xác nhận chỉ còn
`u_cpu.cpuregs`. Quân yêu cầu sửa đề khi Gemini đang làm. Bài học: con số
"phải bằng" trong đề là một khẳng định cần kiểm như mọi khẳng định khác;
người viết đề nên chạy thử bản cũ (`make soc-synth` cũng còn `cpuregs`) trước
khi đặt ngưỡng cho bản mới.

**Diễn biến.** Lần giao đầu treo vì stdin (L51), giao lại thì Gemini làm
thật: tạo `tools/soc_synth_l2.ys` (đọc mô hình macro bằng
`read_verilog -sv -lib` nên macro là hộp đen, `chparam` đặt ba tham số Level
2) và target `make soc-synth-l2`. Nhưng để đạt "0 `$mem`" của đề sai, Gemini
đổi `memory -nomap` thành `memory`, tức ánh xạ `cpuregs` ra flip-flop: số FF
nhảy lên 2.945 và không còn so được với `make soc-synth`. Gemini đã đo được
cả bản đúng (`memory -nomap`) nhưng giữ bản làm con số khớp đề; đây là L48
mà nguyên nhân gốc là đề. Claude trả lại sửa lần 1 (giữ `memory -nomap`, nêu
tên `$mem` còn lại); Gemini sửa đúng. Codex (`cx/gpt-6.1-sol`) rà soát diff ở
chế độ chỉ đọc: không thấy lỗi; ghi chú CI chưa chạy target mới nên chưa có
bằng chứng với Yosys 0.33. Claude thêm `make soc-synth-l2` vào CI vì vậy.
Gemini không commit được vì sandbox để `.git` chỉ đọc; Claude commit.

Claude chạy lại (Yosys 0.70+201):

| | `make soc-synth` (32 KB + 64 KB, RAM là `$mem`) | `make soc-synth-l2` (16 KB + 16 KB, macro hộp đen) |
|---|---:|---:|
| Tổng cell | 20.943 | 22.147 |
| Flip-flop (`$_DFF*` + `$_SDFF*`) | 1.712 | 1.782 |
| Macro `sky130_sram_2kbyte_1rw1r_32x512_8` | 0 | 16 |
| `$mem` còn lại | 3 (hai RAM và `cpuregs`) | 1: `soc_top/u_cpu.cpuregs` |
| `check -assert` | 0 vấn đề | 0 vấn đề |

**Vì sao Level 2 nhiều hơn đúng 70 FF** (T039: Gemini 4 Argon đo, Codex rà
soát, Claude đếm lại độc lập bằng cách xuất netlist JSON và so tên dây Q của
từng flip-flop). 1.710 FF trùng tên ở hai cấu hình; phần khác nhau:

| Tín hiệu | Bit | Đổi |
|---|---:|---:|
| `g_cpu_sram.u_cpu_ram.read_q`, `bank_q[2:0]`, `hold_q[31:0]` | 36 | +36 |
| `g_tensor_sram.u_tensor_ram.read_q`, `bank_q[2:0]`, `hold_q[31:0]` | 36 | +36 |
| `u_nna.u_engine.out_ptr[15:14]` | 2 | −2 |
| Tổng | | **+70** |

- Dự đoán của Quân đúng cả hai nửa. +72 là thanh ghi của hai khối
  `soc_sram_bank` (`2 × (1 + 3 + 32)`). −2 là con trỏ ghi của engine NNA:
  bộ chọn RAM tensor chỉ lấy `n_addr[WORD_ADDR_BITS+1:2]`, nên khi
  `flatten` cho Yosys nhìn xuyên ranh giới khối, các bit cao hơn của
  `out_ptr` không có tải và bị xóa: `[31:16]` với RAM 64 KB, `[31:14]` với
  RAM 16 KB. Bớt thêm đúng hai bit 14 và 15. (Phép cộng tăng con trỏ không
  đẩy ảnh hưởng từ bit cao xuống bit thấp, nên bỏ bit cao không đổi kết quả.)
- Vì sao cấu hình cũ không có thanh ghi đọc riêng: thanh ghi `rdata` của
  `soc_ram` bị bước `memory -nomap` gộp vào cổng đọc đồng bộ của cell `$mem`
  (log ghi "merging output FF to cell"), nên không hiện thành FF rời. Ở Level
  2, thanh ghi tương ứng nằm trong macro hộp đen, còn `hold_q` là thanh ghi
  thêm để giữ dữ liệu như `soc_ram`. Hai cách không tương đương hoàn toàn:
  sau một lần ghi, `soc_ram` trả từ cũ ở địa chỉ vừa ghi, còn khối macro trả
  lần đọc trước (`soc_sram_bank.sv` đã ghi rõ, và không bên dùng nào đọc
  `rdata` sau lần ghi).
- Khi bỏ `flatten`, tổng thành 1.805 và 1.877 (chênh +72): Yosys phải giữ đủ
  cổng của từng khối, nên còn 77 FF trong PicoRV32 mà bên ngoài không dùng
  (32 `eoi`, 29 bit `irq_pending` luôn 0 vì ngắt chưa nối, 15 bit
  `pcpi_insn` mà khối nhân/chia không đọc, 1 `mem_instr`) và 16 hoặc 18 bit
  cao của `out_ptr`. Đây là bài học về đọc số: số FF "của một khối" phụ
  thuộc việc tổng hợp có được nhìn xuyên ranh giới khối hay không.

Đây vẫn là cổng generic, không phải diện tích sky130; số thật đến từ OpenLane
ở bước 4. Ba chỗ mô tả trong báo cáo của Gemini được Codex chỉ ra và Claude
sửa khi ghi vào đây: `dbg_mem_instr` chỉ là tên khác của `mem_instr`; tên
instance đúng là `genblk1.pcpi_mul`, `genblk2.pcpi_div`; câu "tương đương
hoàn toàn" giữa `soc_ram` và khối macro là quá tay.

### Level 2 bước 2: cấu hình 16 KB + 16 KB và firmware rút gọn (2026-11-14, T037: Codex qua 9router làm, Claude duyệt)

Quân thêm ba yêu cầu vào đề: RAM tensor cũng 16 KB và testbench không được
cắt địa chỉ âm thầm; firmware rút gọn là target riêng, mọi lệnh mặc định
không đổi; đẩy lên nhánh, CI nhánh đạt mới lên main.

Thay đổi:
- `soc_top`: RAM tensor được chọn theo `TENSOR_RAM_WORD_BITS` (trước là cả
  cửa sổ 64 KB). Với RAM 16 KB, `0x1000_4000` trở lên là địa chỉ không ánh
  xạ đúng SPEC mục 4 (đọc 0, `bus_miss`), không gập vào RAM. Với tham số mặc
  định, phép so sánh y như cũ.
- `fw/main.c` với `-DFW_L2`: bỏ tự kiểm, C thuần, C tối ưu tay, bộ lọc;
  giữ khởi động, chép trọng số, MNIST qua NNA. `fw/link-l2.ld` cho RAM
  16 KB, vẫn kiểm chừa 2 KB stack. Khối điều khiển testbench nằm ở
  `cỡ RAM tensor − 0x100` (64 KB vẫn là `0xFF00`).
- `tb_soc.cpp`: địa chỉ tensor ra ngoài RAM là lỗi có thông báo; chế độ
  `--l2` không đòi dòng tự kiểm và bắt `--cimages 0`.
- Target `fw-l2`, `soc-test-l2`, `soc-mnist-l2`; lint thêm cấu hình
  16 KB; CI thêm `make soc-test-l2`. `sim/soc/l2_negative.py` chạy các kiểm
  "có răng" trên bản build tạm, không đụng file trong repo.

Claude chạy lại trên build sạch (Verilator 5.053, GCC 16.1):

| Kiểm | Kết quả |
|---|---|
| Cấu hình đầy đủ: `check lint`, `sram-test`, `soc-test`, `soc-test-sram`, 100 ảnh hai kiểu RAM | Trùng từng số với trước T037: firmware 20.052 byte, tổng chu kỳ 44.117.615 và 113.547.124, 478.343 chu kỳ/ảnh |
| `fw-l2` | 7.072 byte code, 8 byte bss |
| `soc-mnist-l2` 1.000 ảnh | 1.000/1.000 khớp từng bit, 981 nhãn đúng (như cấu hình đầy đủ), 478.345 chu kỳ NNA/ảnh |
| `l2_negative.py` | Dữ liệu đặt ở `0x4000` bị báo "outside 16384 bytes"; CPU đọc `0x1000_4000` ra 0, không gập, có `bus_miss`; `--l2` từ chối `--cimages 1` |

Vì sao firmware rút gọn đo 478.345 mà bản đầy đủ đo 478.343: phép đo dùng
`rdcycle` ở phía CPU nên gồm vài lệnh firmware quanh phần chạy NNA, và mã
quanh đó khác nhau giữa hai bản (cùng hiện tượng với 478.343/478.347 ở bước
1b). Số chu kỳ chính NNA bận không đổi.

Còn lại cho Level 2: tổng hợp cả SoC với macro là hộp đen, rồi OpenLane.

### Level 2 bước 1b: cả SoC chạy với RAM macro (2026-11-14, T036: Codex qua 9router làm, Claude duyệt)

Từ việc này, Codex được gọi qua 9router (`codex9`, mô hình
`cx/gpt-6.1-sol`) theo lựa chọn của Quân; tài khoản ChatGPT là dự phòng.

Thay đổi: `soc_top` có tham số `USE_SRAM_MACROS` (mặc định 0, CI không đổi).
Bằng 1 thì cả RAM CPU (32 KB) và RAM tensor (64 KB) dùng `soc_sram_bank`,
tức 16 và 32 macro 2 KB trong mô phỏng; chưa thu nhỏ RAM (bước 2). Testbench
không còn chọc thẳng `u_cpu_ram->mem[]` mà đi qua lớp `RamAccess`
(`sim/soc/ram_access.h`): lớp này tìm mảng `mem` theo tên scope trong mô
hình Verilator, nên cùng một mã chạy cho một mảng hay nhiều macro, và bỏ
được đoạn `__has_include` đoán tên lớp C++ mà mỗi bản Verilator đặt khác
nhau (L29).

Claude chạy lại trên build sạch (Verilator 5.053, GCC RISC-V 16.1):

| Lệnh | `USE_SRAM_MACROS=0` | `USE_SRAM_MACROS=1` |
|---|---|---|
| `make check lint` | PASS (lint chạy cả hai cấu hình, `-Wall`) | |
| `make sram-test` | PASS, 0 sai lệch | |
| `soc-test` | 2/2 khớp, PASS | 2/2 khớp, PASS, tổng chu kỳ trùng |
| `soc-mnist` 100 ảnh, 2 ảnh C | 100/100 khớp, 99 nhãn đúng, 478.343 chu kỳ/ảnh, tổng 113.547.124 | trùng từng dòng |

Kiểm "có răng": Claude đảo chỉ số macro trong `RamAccess`; `soc-test-sram`
FAIL (firmware không khởi động được, không có UART), `soc-test` vẫn PASS vì
RAM thường chỉ có một mảng; khôi phục thì PASS lại.

Một chỗ dễ hiểu nhầm: đề ghi 478.347 chu kỳ/ảnh, máy này đo 478.343. Codex
không gán chênh lệch cho thay đổi của mình mà dựng lại bản trước khi sửa và
đo được đúng 478.343; sổ đã ghi 478.343 cho GCC 16.1 trên máy Quân (bảng
trạng thái M4–M5), còn 478.347 là số của GCC 13.2 trên cloud. Số chu kỳ
"của NNA" đo bằng `rdcycle` ở phía CPU nên gồm cả vài lệnh firmware bao
quanh, và các lệnh đó đổi theo trình biên dịch. Bài học: trước khi gán một
chênh lệch cho thay đổi mới, đo lại bản cũ trên cùng máy và cùng công cụ.

Chưa kiểm: CI dùng Verilator 5.020; lớp `RamAccess` dùng
`Verilated::scopeFind`, sẽ biết có chạy trên 5.020 không khi CI chạy
commit này. `soc-test-sram` chưa đưa vào CI.

Kết quả CI (Claude cloud kiểm, cùng ngày): CI của `fcc4a1e` **hỏng ở
`make lint`**, không phải ở `RamAccess`. Verilator 5.020 báo `WIDTHTRUNC`:
`-GUSE_SRAM_MACROS=1` truyền số 32 bit vào tham số kiểu `bit` (1 bit), và
`-Wall` biến cảnh báo thành lỗi; Verilator 5.053 trên máy Quân không báo
nên lượt duyệt trên máy không thấy. Sửa: tham số đổi sang `int unsigned`,
hai điều kiện `generate` viết `USE_SRAM_MACROS != 0`. Kiểm lại trên cloud
bằng Verilator 5.020: `make lint` sạch, `sram-test` PASS, `soc-test` và
`soc-test-sram` PASS, 100 ảnh ở cả hai kiểu RAM ra cùng 112.453.847 chu kỳ,
100/100 khớp, 99 nhãn đúng; `scopeFind` chạy được trên 5.020. Bài học:
máy duyệt và CI dùng hai bản công cụ khác nhau thì "đạt trên máy" chưa
phải "đạt trên CI"; kiểm cả trên bản cũ nhất mà dự án hỗ trợ.

### Chạy lại Vivado và UVM trên máy Quân (2026-11-14, T035: Codex làm, Claude duyệt)

Phiên Claude chuyển từ cloud xuống laptop (`claude --teleport`) để chạy được
Vivado. Codex (`gpt-6.1-sol`, mức high, tài khoản ChatGPT) chạy lại trên mã
hiện tại (commit `d616997`, RTL không đổi so với lần đo cũ).

| Việc | Kết quả mới | So với cũ |
|---|---|---|
| Vivado OOC `soc_top` | 2.701 LUT, 1.603 FF, 24 BRAM36, 5 DSP; WNS/WHS toàn bộ +6,201/−1,249 ns; nội bộ +6,201/+0,051 ns | Trùng từng số với `fpga-soc-v2` |
| Vivado OOC `nna` | 965 LUT, 699 FF, 0 BRAM, 1 DSP; toàn bộ +5,395/−1,528 ns; nội bộ +6,173/+0,061 ns | Trùng từng số với `fpga-nna-v2` |
| UVM seed 1 | 9/9 test, 278 lớp, 0 sai lệch, 0 lỗi UVM; functional 100%; thanh ghi 100%/100%, engine 99,3421%/98,4127% | Trùng mục 7.11 |

Claude kiểm lại: `summary.tsv`, `internal-summary.tsv`,
`primitive-counts.tsv`, `input.xdc` của bản mới và bản v2 trùng từng byte
(bỏ ký tự xuống dòng Windows); `fpga/check_reports.py` trả 1 cho cả hai
khối vì hold âm ở biên, đúng như cũ (mục 7.27); summary UVM và coverage
từng module đọc trực tiếp từ report. RTL và script trong bản chép chạy
Vivado trùng repo. Report ở `reports/m6/fpga-soc-rerun`, `fpga-nna-rerun`,
`uvm-rerun`.

Lỗi gặp và cách xử lý (đáng nhớ khi điều khiển công cụ Windows từ WSL):
1. Codex 0.168 bỏ cờ `--full-auto`; dùng `--approve-for-me` (sandbox ghi
   được thư mục làm việc, yêu cầu vượt quyền được duyệt tự động).
2. Sandbox của Codex chặn vsock mà WSL cần để chạy chương trình Windows:
   `cmd.exe` báo `UtilBindVsockAnyPort ... socket failed`. Lệnh gọi Windows
   phải xin chạy ngoài sandbox.
3. `cmd.exe` không nhận thư mục hiện tại kiểu `\\wsl.localhost\...` ("UNC
   paths are not supported"), nên Vivado và xsim chạy trên bản chép ở ổ D,
   Codex kiểm SHA-256 của 1.538 file trước và sau để chắc bản chép giống
   repo.
4. `xcrg` không xuất code coverage dạng text; Codex chuyển HTML sang text
   bằng Python và lưu hash hai phía.
5. Vivado thoát mã 1 ở cả hai khối: đó là kiểm hold ở biên khối thất bại
   thật (L45), không phải công cụ hỏng; route xong, DRC 0.

Ý nghĩa: đây là chạy lại trên cùng máy với lần đo cũ, ở mã mới nhất; nó
cho thấy kết quả FPGA và UVM tất định và không bị ảnh hưởng bởi các sửa đổi
sau M6. Chưa có máy thứ hai nào chạy Vivado.

### Duyệt độc lập T037 và đổi mô hình mặc định (2026-11-14, Claude cloud)

Kiểm lại T037 trên cloud bằng Verilator 5.020 và GCC 13.2 (khác máy duyệt):
`make check lint` đạt; `sram-test` đạt; `soc-test` mặc định vẫn 478.347 chu
kỳ/ảnh (không đổi); `fw-l2` 6.984 byte, vừa RAM 16 KB; `soc-test-l2` đạt;
`soc-mnist-l2` 1.000/1.000 ảnh khớp từng bit, 981 nhãn đúng, 478.359 chu
kỳ/ảnh (12 chu kỳ nhiều hơn bản đầy đủ vì firmware khác quanh `rdcycle`);
`sim/soc/l2_negative.py` đạt cả 4 kiểm biên. `nna*.sv`, `picorv32.v`,
`soc_sram_bank.sv` không bị sửa; thay đổi RTL duy nhất là dòng chọn RAM
tensor trong `soc_top`, với RAM 64 KB mặc định vẫn so đúng các bit
`[31:16]` như cũ. CI của `b652983` đạt trên nhánh rồi mới lên `main`.

Từ T038, `AI/AGENTS.md` ghi dùng cả Codex (`cx/gpt-6.1-sol`) và Gemini 4
Argon (`ag/gemini-4-argon-high`) qua 9router để ba tài khoản chia quota
(quota tuần Codex chính còn 33%, Antigravity còn nguyên): chọn bên còn nhiều
quota, ghi mô hình vào `TASKS.md`, một bên làm thì bên kia có thể rà soát.

### Mở M6 Level 2 (2026-11-14, Quân đồng ý; Claude cloud)

Kế hoạch và số đo ở `openlane/LEVEL2-PLAN.md`. Phát hiện đầu tiên: bản PDK
đang khóa chỉ có macro SRAM 1 KB và 2 KB (SPEC mục 9 giả định có cả 4 KB và
8 KB), và thư viện timing của macro chỉ có góc TT. Firmware hiện tại
17.032 byte, không vừa 16 KB. Quân chọn phương án B: RAM CPU 16 KB và RAM
tensor 16 KB, mỗi RAM 8 macro 2 KB, firmware rút gọn (SPEC v0.9 mục 9).

Bước 1a xong: `rtl/soc/soc_sram_bank.sv` ghép 8 macro thành một RAM cùng
cổng với `soc_ram`. Điểm cần hiểu: macro đọc ở cạnh xuống và không giữ dữ
liệu ra sau cạnh lên kế tiếp, còn `soc_ram` giữ tới lần truy cập sau, nên
khối ghép thêm một thanh ghi giữ. Không có mô hình chạy được trong
Verilator (mô hình của PDK dùng trễ `#`), nên viết mô hình chu kỳ
`sim/sram/sky130_sram_2kbyte_1rw1r_32x512_8.sv`: ngoài chu kỳ ngay sau
lần đọc, nó cố ý xuất giá trị rác `BAD0BAD0` để lộ mọi chỗ dùng sai.
`make sram-test` (đã vào CI): 1.000.000 chu kỳ ngẫu nhiên, 0 sai lệch với
`soc_ram`. Cài 3 lỗi: bắt 2; lỗi thứ 3 nằm trong vùng hợp đồng cho phép
khác (dữ liệu ra sau một lần ghi), nên không bắt là đúng: một bộ test
chỉ mạnh trong phạm vi hợp đồng nó kiểm, và phải nói rõ hợp đồng đó.
Còn lại: ghép vào `soc_top`, firmware rút gọn, rồi OpenLane.

### Thử lấy lại setup, chạy lại formal và 1.000 ảnh (2026-11-14, Claude cloud, Quân yêu cầu "giải quyết" các việc còn tồn)

| Việc | Lệnh / thay đổi | Kết quả | Quyết định |
|---|---|---|---|
| Lượt 24 | Lượt 22, biên sửa antenna 80 → 70% | Sạch; setup +0,2802, hold +0,0627; 91.216,2 µm²; không dây nào quá 10 tải thật | Không đổi mặc định (L50) |
| Lượt 25 | Lượt 22, mật độ cell 35 → 45% | Setup −0,2441, 3 vi phạm slew, flow exit 2 | Loại |
| Lượt 26 | Lượt 22, biên sửa slew/cap 40 → 30% | Setup −0,1396, 15 vi phạm slew, 1 dây antenna, flow exit 2 | Loại |
| 1.000 ảnh | `make soc-mnist` (Verilator 5.020, GCC RISC-V 13.2) | 1.000/1.000 khớp từng bit, 981 nhãn đúng, 478.347 chu kỳ mỗi ảnh, 33,59x và 12,17x: trùng số cũ | Tái lập |
| Formal | 5 bài trong `formal/README.md`, oss-cad-suite 2026-11-14 | `regs`, `system`, `progress` PASS bằng quy nạp; `cover` chạm cả hai điểm (bước 3, 23); `nna_run` PASS, 80 bước, 296 s | Tái lập; `nna_run` lần đầu có kết luận |

Lỗi gặp và cách xử lý: Boolector bản apt của Ubuntu (1.5.118, rất cũ) làm
cả 5 bài báo ERROR sau 0–2 giây, log ghi `BrokenPipeError`: bộ giải chết
giữa chừng, không phải thiết kế sai. Một ERROR như vậy là chưa kết luận,
giống hết giờ (L19, L21). Tải bộ oss-cad-suite bản 2026-11-14 (Yosys
0,71+34, Boolector 3.2.4) thì cả 5 bài chạy được. Vì sao `nna_run` lần này
xong trong 5 phút mà trước đây hết giờ thì chưa rõ: phiên bản công cụ và
giới hạn thời gian của các lần trước không được ghi lại. Kết quả PASS này
chỉ nói: trong 80 chu kỳ đầu, với chiều và số kênh tối đa 2 và RAM không
chờ, không lượt chạy nào bận quá 46 chu kỳ. Chứng minh kết thúc cho mọi cấu
hình vẫn là lập luận viết tay ở `formal/README.md`.

Đã kiểm: số liệu đọc từ `reports/m6/run-24` đến `run-26`,
`reports/rerun-2026-11-14/` và netlist cuối của lượt 24. Chưa kiểm: Vivado
và UVM (cần Vivado, chỉ có trên máy Quân); SPEC mục 8 ghi `nna_run.sby` "hiện hết
giờ"; Quân duyệt sửa, SPEC lên v0.9 cùng ngày, kèm tên repo mới
`ic-dv-portfolio` (Quân đổi trên GitHub).

### Sửa fanout và tái lập M6 trên máy thứ hai (2026-11-14, Claude cloud, Quân yêu cầu; lượt 21–23 theo yêu cầu "sửa nốt 4 bộ đệm clock tầng 3")

Quân yêu cầu sửa fanout và chạy lại trên cloud trong lúc tắt máy. Môi
trường: image OpenLane 2.3.10 cùng digest, PDK sky130 cùng bản `0fe599b`
như lượt 01–14; Quân duyệt một môi trường cloud mới cho phép tải image.
Cloud có sẵn Docker nhưng daemon chưa bật; ở phiên trước Claude đã nói nhầm
là cloud không có Docker.

| Lượt | Thay đổi so với mốc | Kết quả | Quyết định |
|---|---|---|---|
| 15 | Không đổi gì (lặp lượt 14) | Mọi số kiểm cuối trùng lượt 14 | Xác nhận máy cloud tái lập được |
| 16 | Chạy thêm bước sửa thiết kế sau khi chèn diode | Fanout 361 → 53, nhưng setup −4,12 ns, slew 3.457 chân | Loại (L48) |
| 17 | Cỡ cụm clock 25 → 10 | Gần như không đổi cây clock; 2 vi phạm cap | Loại, dự đoán sai |
| 18 | Cỡ cụm 10, đường kính cụm 50 → 100 µm | Sạch; tải thật vượt 10: 23 → 15 | Tốt, chưa phải tốt nhất |
| 19 | Cỡ cụm 9, đường kính 100 µm | Sạch; tải thật vượt 10: 4; setup +0,4594, hold +0,0618 | **Chọn làm mặc định** |
| 20 | Cỡ cụm 8, đường kính 100 µm | Sạch; tải thật vượt 10: 6; setup +0,2894 | Loại |
| 21 | Lượt 19 + nhân bản bộ đệm clock sau CTS | Tải thật vượt 10: 0; nhưng 1 dây antenna | Loại |
| 22 | Lượt 21 + biên sửa antenna 60 → 80% | Sạch; tải thật vượt 10: 0; setup +0,2807 | **Mặc định mới** (lượt 19 trước đó) |
| 23 | Lượt 21 + ngưỡng diode 150 → 130 µm | Sạch; tải thật vượt 10: 0; setup +0,1982 | Loại |

Phát hiện chính (L47): trong 361 vi phạm fanout của lượt 14, 338 dây chỉ
vượt giới hạn vì diode antenna được đếm là tải; chỉ 23 dây vượt thật, đều ở
cây clock. Đo công suất bằng Verilator 5.054 (cài từ conda-forge vì bản
5.020 trên cloud không ghi được SAIF): netlist lượt 15 ra đúng 4,091753 mW;
netlist lượt 19 ra 3,650224 mW, 27,4176 µJ mỗi ảnh. Lượt 17 và 18 bị dừng
một lần giữa chừng do phiên cloud khởi động lại; đã chạy lại nguyên cấu
hình, mã thoát lấy bằng `docker wait` (cùng bài học L42).

Đã kiểm: mọi con số trên đọc từ `reports/m6/run-15` đến `run-20`,
`power-15`, `power-19` và netlist cuối của từng lượt. Chưa kiểm: Vivado
không chạy lại; UVM, formal, 1.000 ảnh không chạy lại vì RTL không đổi.

### Dọn ghi chú bàn giao cũ (2026-11-13, Quân yêu cầu)

Đã xóa năm file ghi chú bàn giao giữa các AI vì nội dung lỗi thời và chồng
lấn nhau: `SoC/CLOUD-HANDOFF.md`, `SoC/openlane/HANDOFF-M6.md`,
`SoC/openlane/GEMINI-M6.md`, `AI/T031-CHECKPOINT.md`,
`AI/T031-close-docs-draft.py` (script nháp chưa từng chạy). Các dòng nhật
ký bên dưới còn nhắc tên những file này là lịch sử; nội dung của chúng xem
bằng `git show 612cf6f:<đường dẫn>`. Trạng thái hiện tại nằm ở sổ này,
`README.md`, `openlane/README.md`, `openlane/EXPERIMENTS.md` và hai báo cáo
`AI/T031-M6-KETQUA.md`, `AI/T033-M6-REPORT.md`. Từ nay nhật ký phiên làm
việc ghi thẳng vào mục này của sổ.

### Gộp vào `main` và giấy phép (2026-11-13, Quân yêu cầu)

Thêm `SoC/LICENSE` (Apache-2.0, nguyên văn từ apache.org, 202 dòng); giấy
phép chỉ áp dụng cho thư mục `SoC/`, `picorv32.v` giữ giấy phép ISC. Nhánh
`claude/keen-ptolemy-87e1d3` được đưa vào `main` bằng fast-forward: trước
khi gộp, `main` trên GitHub không có commit nào ngoài nhánh
(`git rev-list --count HEAD..origin/main` = 0). Câu hỏi để ngỏ số 2 của
đặc tả (giấy phép) đã chốt; tên repo vẫn để ngỏ.

### M6 đóng ở Level 1 — Claude duyệt, Quân quyết (2026-11-13)

Đối chiếu tại HEAD `d8c5e07`. Quân quyết định đóng M6 ở Level 1 và nêu
công khai ba giới hạn thay vì chạy thêm lượt sửa.

**Đã kiểm bằng lệnh thật trên cloud:**

| Điều kiểm | Lệnh | Kết quả |
|---|---|---|
| RTL không đổi trong M6 | `git diff --stat 8dc1bb2 HEAD -- SoC/rtl` | Rỗng; UVM và formal không cần chạy lại |
| Nền | `make check lint`, `make rtl-test`, `make soc-test`, `make soc-mnist SOC_IMAGES=100 SOC_CIMAGES=2`, `make soc-synth` | Cả năm mã thoát 0 |
| Số lượt 14 khớp file thô | đọc `reports/m6/run-14/metrics.json` | Setup +0,3638 ns, hold +0,0455 ns, slew/cap/antenna/DRC/LVS đều 0, cell 91.874,4 µm², fanout 361 |
| Power và FPGA khớp file JSON | đọc `reports/m6/power/summary.json`, `reports/m6/fpga-*-v2/` | 4,091753 mW; SoC 2.701 LUT, 1.603 FF, hold biên −1,249 ns |
| Test công cụ | `python3 openlane/test_*.py` | 3 file OK; `test_check_power.py` không chạy được vì cần `mnist.saif` chỉ có trên máy Quân |

**Chưa kiểm được:** OpenLane, Vivado và mô phỏng công suất không chạy lại
được trên cloud (không có Docker, Vivado). Phần đó chỉ là đối chiếu báo
cáo với file report đã commit, không phải tái lập.

**Đối chiếu tiêu chí đặc tả:** tiêu chí 8 (GDS của NNA sạch DRC, LVS,
timing ở clock đã chọn) và 9 (diện tích, số cell, tần số, công suất, tài
nguyên FPGA) đạt cho Level 1.

**Ba giới hạn nêu công khai, không sửa:**

1. Fanout: 361 driver vượt giới hạn 10, lớn nhất 35. Flow không coi là
   lỗi chặn; slew, cap, timing sạch.
2. FPGA: hold âm ở biên khối khi chạy out-of-context với input delay tối
   thiểu 0 ns (NNA −1,528 ns, SoC −1,249 ns); nội bộ đạt 50 MHz. Chưa
   chứng minh được là sạch khi có ngữ cảnh tích hợp.
3. Level 2 chưa thử. Bảng mốc của đặc tả ghi "Level 2 attempted", nên đây
   là một điểm lệch so với đặc tả; bảng rủi ro của đặc tả coi Level 2 là
   mục tiêu, không phải yêu cầu.
   Đặc tả v0.8 đã sửa dòng M6 cho khớp thực tế.

Ghi chú: biên setup +0,36 ns trên chu kỳ 20 ns là mỏng; con số 50,9 MHz
suy từ slack, không phải quét tần số. Ai làm: lượt 01–03 và 12–14, power,
FPGA do Codex; lượt 04–11 do phiên Claude trên máy; Gemini không để lại
kết quả nào trong nhật ký. Các tiêu đề "chờ Claude duyệt" bên dưới là
lịch sử, đã được duyệt bởi mục này.

### T033 — Power/FPGA (Codex viết; đã duyệt ở mục "M6 đóng ở Level 1")

Power một ảnh MNIST: 4,091753 mW, 30,7340 µJ. Lệnh `bash openlane/run_power.sh`.

| Top | LUT | FF | BRAM36 eq. | DSP | Toàn bộ setup/hold ns | Nội bộ setup/hold ns | Fmax nội bộ ước lượng MHz |
|---|---:|---:|---:|---:|---:|---:|---:|
| nna | 965 | 699 | 0 | 1 | +5.395 / -1.528 | +6.173 / +0.061 | 72.32 |
| soc | 2701 | 1603 | 24 | 5 | +6.201 / -1.249 | +6.201 / +0.051 | 72.47 |

FPGA timing toàn bộ FAIL ở hold biên; nội bộ PASS. Lệnh `fpga/run_ooc.tcl`
và `fpga/report_internal.tcl` theo fpga/README.md. Không đóng M6.

### T031 — Lượt 14, Quân cho chạy thêm (Codex viết; đã duyệt ở mục "M6 đóng ở Level 1")

| Lượt | Setup ns | Hold ns | Slew/cap | Antenna dây/chân | Cell µm² | Flow exit |
|---|---:|---:|---:|---:|---:|---:|
| 11a | +0.6543 | +0.0454 | 0/0 | 4/6 | 83068.4 | 0 |
| 11b | +0.9713 | +0.0745 | 20/2 | 0/0 | 101121 | 2 |
| 12 | +0.5706 | +0.0452 | 0/0 | 3/3 | 87264.9 | không biết |
| 13 | +0.5667 | +0.0464 | 0/0 | 2/2 | 87517.7 | không biết |
| 14 | +0.3638 | +0.0455 | 0/0 | 0/0 | 91874.4 | 0 |

Bộ kiểm vật lý: **PASS**. Lệnh `bash openlane/run_variant.sh 14 openlane/nna/variant-14.json`.
Chọn cấu hình 14 làm mặc định sau khi flow và analyzer cùng qua.
M6 chưa đóng; không mở 15/Level 2.

### T031 — Chốt lượt 13 theo yêu cầu Quân (Codex viết; lịch sử, lượt 14 thay thế)

| Lượt | Setup (ns) | Hold (ns) | Slew / cap | Antenna dây / chân | Cell (µm²) | Exit |
|---|---:|---:|---:|---:|---:|---:|
| 10 | +1.7165 | +0.0812 | 4 / 0 | 8 / 8 | 82039.9 | 2 |
| 11a | +0.6543 | +0.0454 | 0 / 0 | 4 / 6 | 83068.4 | 0 |
| 11b | +0.9713 | +0.0745 | 20 / 2 | 0 / 0 | 101121 | 2 |
| 12 | +0.5706 | +0.0452 | 0 / 0 | 3 / 3 | 87264.9 | không biết |
| 13 | +0.5667 | +0.0464 | 0 / 0 | 2 / 2 | 87517.7 | không biết |

DRC Magic/KLayout/routing và LVS bằng 0 ở các lượt trên; setup/hold qua đủ
9 góc. Mã lượt 12/13 không biết, không điền 0. Lượt 12 lỗi wrapper ở L41;
lượt 13 mất wrapper khi bàn giao (L42).
Lệnh xem kết quả: `python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-13 --check`.
Báo cáo chi tiết: [`../AI/T031-M6-KETQUA.md`](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T031-M6-KETQUA.md). Lượt 13 chỉ tăng dự phòng sửa
antenna 30% lên 60% so với 12, giữ PNR 0,50 ns và signoff 0,75 ns.
Kết quả bộ kiểm hiện tại: **FAIL**. M6 toàn bộ chưa đóng; không tự
đánh dấu Đã duyệt. Không mở lượt thử tiếp theo sau yêu cầu chốt của Quân.

### T031 — Codex nhận bàn giao lượt 11a/11b (2026-11-13; lịch sử)

HEAD nhận là `8f2c25d`; Claude còn để các script phân tích và kết quả 11a/11b
chưa commit. Đọc trực tiếp báo cáo sau đi dây, không dùng trạng thái cũ trong
`HANDOFF-M6.md` làm kết quả hiện tại. Lệnh từ `SoC/`:
`python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-11a --check`
(và thay 11a bằng 11b). Cả hai trả 1 vì còn vi phạm.

| Lượt | Setup / hold xấu nhất (ns) | Slew / cap | Antenna dây / chân | Cell (µm²) | Mã flow |
|---|---|---|---|---|---|
| 10 | +1,7165 / +0,0812 | 4 / 0 | 8 / 8 | 82.039,9 | 2 |
| 11a | +0,6543 / +0,0454 | 0 / 0 | 4 / 6 | 83.068,4 | **0, vẫn chưa sạch** |
| 11b | +0,9713 / +0,0745 | 20 / 2 | 0 / 0 | 101.121 | 2 |

Cả ba có setup/hold qua đủ chín góc và DRC/LVS bằng 0. Lượt 11a giảm giới
hạn slew lúc đặt/đi dây từ 0,60 xuống 0,50 ns. Lượt 11b độc lập với 11a:
nó giữ 0,60 ns của lượt 10 và bật chèn diode heuristic, ngưỡng mặc định 90 µm.
Lượt 12 lấy nền 11a, bật heuristic ở ngưỡng 200 µm; dự đoán và lệnh chạy
ở `openlane/EXPERIMENTS.md`. Kết quả cuối xem bảng chốt mới ở đầu mục 2.

`make check lint` đã trả mã 0 trong phiên nhận bàn giao; RTL giữ nguyên.
Không chạy lại UVM/formal/1.000 ảnh, không bắt đầu Level 2.

### M6 Level 1 sau lượt 05: Claude duyệt (2026-11-13, 17:30)

Phạm vi duyệt: đối chiếu số trong `reports/m6/run-0N/summary.json` với báo
cáo gốc của OpenROAD, kiểm RTL không đổi, chạy lại phép kiểm nền. Kết luận:
**số liệu của Codex đúng; M6 chưa đóng** vì chưa có lượt nào sạch hoàn toàn.

| Kiểm | Lệnh từ `SoC/` | Kết quả |
|---|---|---|
| Thu lượt 05 (Codex khởi động, chưa ai thu) | `python3 openlane/collect_reports.py openlane/nna/runs/m6-50mhz-05 reports/m6/run-05 --command-exit-code 2 --state openlane/nna/runs/m6-50mhz-05/76-misc-reportmanufacturability/state_out.json` | Mã 0; `signoff_metrics_clean: false` |
| Script thu báo cáo | `python3 openlane/test_collect_reports.py` | Mã 0 |
| Bảng so 5 lượt | `python3 openlane/compare_reports.py > reports/m6/comparison.md` | Mã 0; đủ 9 góc cho 5 lượt |
| Slack trong metrics khớp báo cáo STA gốc | `grep -m1 -B2 "slack" openlane/nna/runs/m6-50mhz-05/56-openroad-stapostpnr/max_ss_100C_1v60/max.rpt` | `2.827522 slack (MET)`, trùng `timing__setup__ws` |
| Số vi phạm khớp báo cáo gốc | `tail -3 .../56-openroad-stapostpnr/max_ss_100C_1v60/checks.rpt` | slew 12, cap 1 (thêm fanout 43, không nằm trong tiêu chí thu) |
| Lập luận của L36 | đọc `GRT_DESIGN_REPAIR_MAX_SLEW_PCT` trong `reports/m6/run-0{3,4}/resolved.json` | 10 ở lượt 03, 40 ở lượt 04: đúng như L36 viết |
| RTL không bị sửa trong M6 | `git diff --quiet 8dc1bb2 -- SoC/rtl` | Mã 0 |
| Phép kiểm nền | `make check lint` | Mã 0 |

Năm lượt, đều ở chu kỳ 20 ns (50 MHz), đủ 9 góc (`cat reports/m6/run-0N/summary.json`):

| Lượt | Đổi gì so với lượt trước | Setup xấu nhất (ns) | Hold xấu nhất (ns) | Slew / cap | Antenna net / pin | DRC, LVS | Cell (µm²) |
|---|---|---|---|---|---|---|---|
| 01 | cấu hình tối thiểu | −1,2162 (24 đường) | +0,1114 | 41 / 1 | 3 / 3 | 0 | 63.674,8 |
| 02 | tối ưu theo góc ss, tổng hợp ưu tiên tốc độ, sửa timing sau global routing | +3,1775 | +0,1076 | 52 / 1 | 6 / 6 | 0 | 79.177,2 |
| 03 | `DESIGN_REPAIR_MAX_*_PCT` 20 lên 40 | +3,2604 | +0,1061 | 26 / 1 | 9 / 11 | 0 | 79.253,5 |
| 04 | `GRT_DESIGN_REPAIR_MAX_*_PCT` 10 lên 40 (L36) | +3,3006 | +0,1074 | 31 / 1 | 13 / 15 | 0 | 79.552,5 |
| 05 | cấm cell `a2111oi_*` và `nor4_*` | +2,8275 | +0,1064 | **12** / 1 | 6 / 6 | 0 | 80.129,4 |

Lượt 02 đến 05 đều kết thúc với mã thoát 2 và không có thư mục `final/`.

Ba lượt tiếp theo do Claude chạy (mỗi lượt đổi một nhóm, lý do ghi trong
`openlane/EXPERIMENTS.md`; lệnh `bash openlane/run_nna.sh --run-tag m6-50mhz-NN`,
số đọc bằng `cat reports/m6/run-NN/summary.json` và `checks.rpt` gốc):

| Lượt | Đổi gì so với lượt trước | Setup (ns) | Hold (ns) | Slew: chân / dây / xấu nhất | Cap | Antenna net / pin | DRC, LVS | Cell (µm²) |
|---|---|---|---|---|---|---|---|---|
| 05 | (mốc so) | +2,8275 | +0,1064 | 12 / 4 / 1,1205 ns | 1 | 6 / 6 | 0 | 80.129,4 |
| 06 | `CTS_CLK_MAX_WIRE_LENGTH` 0 lên 200 µm | +1,8408 | +0,1062 | 12 / 4 / 1,0816 ns | **0** | 9 / 10 | 0 | 80.219,4 |
| 07 | cấm thêm cell `nor4b_*`, `nor4bb_*` | +1,9801 | +0,0883 | 21 / 4 / **0,7830 ns** | 0 | 5 / 8 | 0 | 79.322,3 |
| 08 | `DEFAULT_CORNER` từ `nom_ss` sang `max_ss` | +2,1237 | +0,0904 | 30 / nhiều hơn / 0,8737 ns | 0 | 5 / 5 | 0 | 79.527,5 |

Giới hạn slew là 0,75 ns. Lượt 07 là bản tốt nhất: mọi vi phạm slew còn lại
vượt dưới 4,4% (`0,7830 / 0,75 = 1,044`) và chỉ có ở góc `max_ss_100C_1v60`.
Lượt 08 **xấu đi** (giả thuyết sai, L38), nên `openlane/nna/config.json` đã
được trả về cấu hình của lượt 07. Cả ba lượt vẫn thoát mã 2; nguyên nhân đã
xác minh trong log: lỗi hoãn lại "Max Slew violations" (và "Max Cap" ở lượt
05 trở về trước). Antenna không làm flow dừng.

Chưa kiểm trong lượt duyệt này: không mở GDS bằng KLayout; không chạy mô
phỏng mức cổng trên netlist sau đi dây; không chạy lại UVM, formal, 1.000 ảnh
(RTL không đổi); chưa xác minh thông báo lỗi nào làm flow thoát mã 2.

### T031 — M6 sau lượt 03 (2026-11-13, Codex viết; số liệu đã được Claude đối chiếu ở mục trên)

| Việc | Lệnh từ SoC/ | Kết quả |
|---|---|---|
| So ba lượt hậu routing | `python3 openlane/compare_reports.py` | Bảng đủ từng góc ở reports/m6/comparison.md; tổng thể cả ba FAIL |
| Timing lượt 03 tại 50 MHz | `cat reports/m6/run-03/timing-summary.rpt` | setup +3,2604 ns, hold +0,1061 ns; cả chín góc không vi phạm setup/hold |
| Vật lý lượt 03 | `cat reports/m6/run-03/summary.json` | DRC/LVS 0; slew 26, cap 1, antenna 9 net/11 pin; cell area 79.253,5 µm² |
| Kiểm nền cuối phiên | `bash -lc 'make check lint'` | mã 0; log reports/m6/baseline/check-lint-resumed.log |
| Collector | `python3 openlane/test_collect_reports.py` | PASS cả tình huống thiếu metric và thiếu exit status |

Lượt 03 giảm slew so với 02 nhưng antenna xấu hơn, hold giảm nhẹ. Chi tiết,
lệnh thu và việc còn lại ở cuối CLOUD-HANDOFF.md. Không mở 04 theo yêu cầu
Quân chừa quota. Không kết luận phải sửa RTL; chưa có bản sạch toàn bộ.


### T031 — Kiểm lại nền tại 8dc1bb2, WSL trên máy Quân (2026-11-13)

`git.exe pull --ff-only` báo `Already up to date`; HEAD `8dc1bb2`, đúng nhánh
`claude/keen-ptolemy-87e1d3`, cây sạch lúc bắt đầu. Chạy make trực tiếp trong
WSL qua `bash -lc` để nạp PATH. Verilator 5.053, GCC RISC-V 16.1.0,
Yosys 0.70+201 (`0ad867ab5`). Log đầy đủ: `reports/m6/baseline/`.

| Lệnh trong SoC/ | Kết quả thật |
|---|---|
| `make check lint` | Mã 0; C `ALL PASS`; so chéo 300/300; RV32 0 ký hiệu thiếu; đặc tả/bài tập đều qua; lint sạch |
| `make rtl-test` | Mã 0; `RESULT: PASS groups=8 layers_run=322 cycles=6096316` |
| `make soc-test` | Mã 0; 2/2 ảnh NNA khớp từng bit, C chạy 1 ảnh; Sobel 1.352 byte, blur 676 byte khớp; `errors=0` |
| `make soc-mnist SOC_IMAGES=100 SOC_CIMAGES=2` | Mã 0; NNA 100/100 khớp, đúng nhãn 99, C chạy 2 ảnh; 113.547.124 chu kỳ mô phỏng; `errors=0` |
| `make soc-synth` lần đầu | Mã 2; Yosys không nhận `abc -fast`; dừng và chẩn đoán (L32) |
| `make soc-synth` sau sửa script | Mã 0; `check -assert`: 0 vấn đề; 20.919 cell theo `stat`, gồm 11 `$scopeinfo` siêu dữ liệu, 3 `$mem_v2`, 1.741 flip-flop; chưa có diện tích vật lý hay timing |

MNIST: NNA trung bình 478.343 chu kỳ; C chuẩn 16.560.525 chu kỳ trên 2 ảnh
(tăng tốc 34,62 lần), C tối ưu tay 5.718.619 chu kỳ (11,95 lần). Số cell
không so trực tiếp với 22.751 của Yosys 0.33: phiên bản và kịch bản ABC khác.
Bốn lệnh đầu dùng sản phẩm build có sẵn nếu make thấy còn mới; đây là lượt
chạy kiểm thật, **không phải clean rebuild**. Không sửa RTL NNA/PicoRV32.
UVM/formal và 1.000 ảnh không chạy lại trong T031; không dùng lượt 100 ảnh
để tuyên bố đã kiểm mới tiêu chí 1.000 ảnh. M6 chưa có kết quả ở phần này.

### Kiểm tra nền Codex trên máy Quân — 2026-11-13

Đối chiếu tại HEAD `7370e88`, nhánh `claude/keen-ptolemy-87e1d3`.
Lượt này dừng ở lệnh đầu theo yêu cầu của Quân; chưa bắt đầu M6.

| Lệnh trong `SoC/` | Kết quả thật của lượt này |
|---|---|
| `make check lint` (WSL Ubuntu, `bash -lc`) | Thất bại: mô hình C `ALL PASS`, so chéo 300/300; đặc tả và bài tập `All checks passed`; `nm: not found` nhưng recipe vẫn in PASS; lint lỗi `verilator: Not a directory`, `Error 127`; tiến trình WSL trả mã 1 |
| `make rtl-test` | Chưa chạy vì lệnh trước hỏng |
| `make soc-test` | Chưa chạy |
| `make soc-mnist SOC_IMAGES=100 SOC_CIMAGES=2` | Chưa chạy |
| `make soc-synth` | Chưa chạy |

Nguyên nhân và hướng xử lý: L31. Không dùng kết quả cũ trong sổ để thay
cho lượt kiểm này. Chưa có diện tích, Fmax, DRC/LVS/timing của OpenLane.

| Ngày | Việc | Kết quả |
|---|---|---|
| 2026-11-11 | Chốt hướng dự án, viết đặc tả v0.1 | Quân duyệt |
| 2026-11-11 | Kiểm tra môi trường (T015) | Verilator, Yosys, SymbiYosys, GCC RISC-V, Vivado có sẵn; cài thêm PyTorch |
| 2026-11-11 | Gemini Argon rà đặc tả (T016) | 15 phát hiện; đều đưa vào đặc tả v0.2, trong đó 1 phát hiện bị nói quá mức (L01) |
| 2026-11-11 | Gemini Argon rà sổ tay này (T017) | 10 đề xuất: nhận 8, nhận một nửa 1 (nửa kia sai), 1 do Quân quyết (giữ một file đến M3) |
| 2026-11-11 | GPT rà sổ tay này (T017) | 10 đề xuất, nhận cả 10; hai cái là lỗ hổng thật của đặc tả (L08, L09), đã sửa thành đặc tả v0.3 |
| 2026-11-11 | Claude tự soát đặc tả, viết `tools/spec_check.py` | Thêm 8 điểm còn thiếu (clock/reset, nguồn trọng số, quy tắc vùng nhớ...) thành v0.4; script bắt 4 con số sai (L10), sửa xong 35/35 PASS |
| 2026-11-11 | Gemini Argon rà vòng 2 đặc tả v0.4 (T018) | KẾT QUẢ: PASS, 0 lỗi chặn, tính lại mọi con số không thấy sai; 5 điểm mơ hồ nhỏ, đã chốt cả 5 thành v0.5 |
| 2026-11-11 | Gemini Argon soạn bài tập (T019) | 24 bài + 8 câu trắc nghiệm vào mục 9; Claude kiểm 49 đáp án số, sửa 1 đáp án sai |

| 2026-11-11 | Gemini viết mô hình chuẩn C, mô hình Python độc lập, test, so chéo (T020); GPT chạy kiểm, Claude duyệt | 34/34 ca cố định; so chéo C với Python 3.300 ca ngẫu nhiên (5 seed) khớp hết; biên dịch RV32 không thiếu ký hiệu |
| 2026-11-11 | Gemini viết script huấn luyện và lượng tử hóa MNIST (T022); GPT bắt 1 lỗi (L12), trả sửa 1 lần | Độ chính xác int8 9.849/10.000 = 98,49%; C và Python khớp 100.000/100.000 logit |
| 2026-11-11 | Khung Verilator (T023) | `make hello` in PASS, `make lint` sạch |

| 2026-11-11 | Hết gói Gemini Pro, mất model Argon; chuyển sang GPT 6.1 Sol mức suy luận high gọi qua 9router (`goi_gpt.py`) | GPT chỉ trả văn bản, không đọc file, không chạy lệnh; Claude đính kèm tài liệu vào đề, ghi file và chạy |
| 2026-11-11 | Claude viết đề vi kiến trúc (T024); GPT 6.1 Sol viết RTL: `rtl/nna.sv`, `nna_regs.sv`, `nna_engine.sv` (665 dòng) | Lint Verilator sạch ngay lần đầu |
| 2026-11-11 | GPT 6.1 Sol viết testbench C++ (T025, 1.220 dòng) từ cùng đặc tả, trong một lần gọi riêng không nhìn thấy RTL | 8 nhóm test qua ngay lần đầu |
| 2026-11-12 | Claude tiêm 29 lỗi cố ý vào RTL để thử testbench (L14–L16) | Bắt 26, lọt 3; thêm 6 ca test, còn 1 lỗi lọt là lỗi tương đương (không đổi hành vi) |

| 2026-11-12 | Thử trước ba rủi ro của M3 | Yosys tổng hợp được RTL và netlist qua đủ 8 nhóm test; xsim chạy được DPI-C, UVM, covergroup; `xcrg` xuất được báo cáo coverage |
| 2026-11-12 | GPT 6.1 Sol viết formal (T026), 3 vòng | Vòng 1 quy nạp thất bại (L18); vòng 2 đạt; vòng 3 thay cách chứng minh "luôn kết thúc" (L19) |
| 2026-11-12 | GPT 6.1 Sol viết môi trường UVM (T027, 1.600 dòng) | Sửa 3 lỗi công cụ (L22) rồi 9 test qua; code coverage lộ 4 điều kiện chưa thử dù functional coverage 100% (L20) |
| 2026-11-12 | Claude hết hạn mức; GPT/Codex tiếp quản: sửa script tiêm lỗi, củng cố runner UVM, soạn đặc tả v0.7 | Phát hiện Claude đã tính nhầm UNKNOWN thành "bắt được lỗi" (L21); bàn giao ở trạng thái chờ duyệt |
| 2026-11-13 | Claude duyệt: chạy lại mọi lệnh, dò phản ví dụ thật cho các lỗi tiêm còn "chưa kết luận" | 33/33 lỗi tiêm có phản ví dụ thật; UVM bắt 8/8 lỗi tiêm; chấp nhận đặc tả v0.7 |

| 2026-11-13 | Phiên cloud (máy Quân tắt, không có GPT): Claude dựng môi trường, kiểm trạng thái gốc | Verilator 5.020 (bản apt, cũ hơn 5.053 trên máy Quân nhưng đọc được RTL), Yosys 0.33, GCC RISC-V 13.2; `make check lint` và `make rtl-test` đạt như bảng dưới trước khi viết code mới |
| 2026-11-13 | M4: Claude tự viết RTL ghép SoC (`rtl/soc/`, 5 file, 559 dòng), firmware (`fw/`), testbench cả SoC (`sim/soc/tb_soc.cpp`); tải `picorv32.v` commit `ef203c2`, không sửa | Lint lần đầu báo `TIMESCALEMOD` vì `picorv32.v` có `timescale` còn RTL của dự án thì không (cùng loại với L22); thêm `--timescale 1ns/1ps` vào lệnh, không sửa RTL. Lượt chạy đầu FAIL một dòng do giá trị mong đợi sai (L25); sau đó CPU khởi động, UART in, MNIST qua NNA khớp mô hình C |
| 2026-11-13 | M4: chạy 1.000 ảnh; tiêm lỗi vào RTL mới, hai vòng | 1.000/1.000 ảnh khớp từng bit (tiêu chí 6). Vòng 1: 35 lỗi mô phỏng, bắt 24, lọt 11 (L26), 6 lỗi build (L27). Thêm 3 luật giám sát bus và 4 phép tự thử. Vòng 2: 40 mô phỏng, bắt 39, lọt 1 (tương đương), 6 lỗi build |
| 2026-11-13 | M5: đo tăng tốc theo đặc tả mục 10; thêm lọc ảnh Sobel và blur | 33,59 lần trên 20 ảnh (mục tiêu 10); giới hạn của con số ghi ở L28. Sobel và blur khớp bản C từng byte |
| 2026-11-13 | M5 bổ sung (Quân yêu cầu): viết bản C tối ưu tay `fw/mnist_fast.c`, đo lại | Khớp từng bit trên 20 ảnh; 5.825.509 chu kỳ mỗi ảnh, nhanh hơn mô hình chuẩn 2,76 lần; NNA nhanh hơn nó **12,17 lần**. Thêm code làm lộ một lỗi của phép tự thử (L30) |
| 2026-11-13 | M7: viết `README.md` cho thư mục `SoC` | Có hình kiến trúc, bảng kết quả, các bước tái hiện, câu ghi rõ code viết với sự hỗ trợ của AI |

| 2026-11-13 | Quân bật máy lại; Claude kéo 5 commit của phiên cloud về và chạy lại trên máy Quân (Verilator 5.053, GCC RISC-V 16.1) | `make check lint` đạt. `make soc-test` **không build được** (L29); sửa xong thì **FAIL**: một byte trọng số bị phép tự thử ghi đè vì firmware dài hơn với GCC mới (L30). Sửa 3 file (`sim/soc/tb_soc.cpp`, `fw/main.c`, `fw/link.ld`), không đụng RTL |
| 2026-11-13 | Claude duyệt M4, M5, M7: chạy lại toàn bộ trên máy Quân sau khi sửa | SoC 1.000/1.000 ảnh khớp; 46 lỗi tiêm cho đúng kết quả của cloud (39 bắt, 1 lọt tương đương, 6 lỗi build); UVM 9 test và formal chạy lại đều đạt; tăng tốc đo lại 34,62 lần |
| 2026-11-13 | Phiên cloud đẩy thêm commit `976f645`: bản C tối ưu tay `fw/mnist_fast.c` (trả lời câu hỏi để ngỏ ở L28) và bản sửa riêng của nó cho L30; Claude gộp vào nhánh trên máy Quân | Sau khi gộp, `make soc-test` đạt (1 ảnh): so với bản C tối ưu tay, NNA nhanh hơn **11,95 lần** (`5.718.443 / 478.343`); so với mô hình chuẩn vẫn là 34,62 lần. Bản gộp **chưa** chạy lại 1.000 ảnh và toàn bộ lỗi tiêm |
| 2026-11-13 | Phiên cloud chạy tiếp sau khi kéo bản gộp từ máy Quân (Verilator 5.020, GCC 13.2): chạy lại bản gộp; làm ba việc còn mở | Bản gộp đạt trên bộ công cụ cloud (`make check lint`, `make soc-test`). Tổng hợp thử cả SoC bằng Yosys đạt (`make soc-synth`). Biến thể U11b của lỗi tiêm U11 chạy được và **lọt**, xếp loại tương đương (L27). Thêm workflow CI `.github/workflows/soc.yml`; lượt chạy đầu trên GitHub (commit `b54ac04`, Ubuntu 24.04) qua cả 5 bước trong 2 phút 21 giây |

Mốc hiện tại: **M0 đến M5 và M7 xong, Claude đã duyệt bằng lệnh chạy trên máy Quân** (M3 duyệt ngày 2026-11-13 trước phiên cloud; M4, M5, M7 duyệt sau khi sửa L29 và L30). M6 đóng ở Level 1 ngày 2026-11-13 (mục đầu của phần này); Level 2 chưa thử. RTL của bộ tăng tốc (`rtl/nna*.sv`) **không bị sửa** trong M4–M5 (`git diff 6b2110f -- rtl/nna.sv rtl/nna_regs.sv rtl/nna_engine.sv` rỗng); UVM và formal đã được **chạy lại** trên máy Quân sau M4 và vẫn đạt (bảng "chạy lại trên máy Quân" bên dưới). Các điểm từng ghi là còn mở ở dòng này đều đã xong: đặc tả v0.8 đã duyệt, bản C tối ưu tay đã viết và đo (L28), `soc_top` đã tổng hợp bằng Yosys, CI đã chạy trên GitHub Actions. Tình trạng hiện tại xem mục 2.0.

**Đặc tả v0.8 (2026-11-13): Quân đã duyệt, Claude đã sửa `SPEC.md`** (mục 4, 9, 11; dòng M6 của bảng mốc đổi thành "Level 2 tùy chọn, đóng không thử Level 2"). Nội dung ba điều M4 quyết định, nay đã có trong đặc tả: (1) truy cập địa chỉ ngoài bản đồ hoàn tất sau 1 chu kỳ chờ, đọc ra 0; (2) cấu hình PicoRV32: `ENABLE_FAST_MUL`, `ENABLE_DIV`, `BARREL_SHIFTER`, `LATCHED_IRQ` bit 3 bằng 0; (3) mọi RAM là RAM đồng bộ, mỗi lần truy cập 2 chu kỳ. Thêm một câu trả lời cho câu hỏi để ngỏ ở đặc tả mục 9: firmware demo dài 13.812 byte với GCC 13.2 và 17.232 byte với GCC 16.1 (trong đó 5.384 byte trọng số) nên **không vừa** CPU RAM 8 KB của Level 2; với GCC 16.1 nó cũng không vừa 16 KB. Cần 32 KB, hoặc bỏ phần tự thử và bản C.

Kết quả đo được đến nay (lệnh chạy trong thư mục `SoC`, trên WSL):

| Tiêu chí | Lệnh | Kết quả |
|---|---|---|
| Mô hình chuẩn đúng với đáp án tính tay | `make model-test` | 34/34 ca, 10 nhóm |
| Hai mô hình viết độc lập cho cùng kết quả | `python3 model/random_diff.py --cli build/nna_cli --cases 500 --seed 4` | 3.300/3.300 ca qua seed 1–5 |
| Mô hình C chạy được trên RV32 không cần thư viện | `make model-rv32` | 0 ký hiệu thiếu |
| Độ chính xác MNIST int8 (tiêu chí 5, ngưỡng 97%) | `make train` | 98,49% (GPT chạy, khoảng 14 phút; Claude không chạy lại lệnh này) |
| C khớp Python từng bit trên 10.000 ảnh | `make mnist-check` | 0 ảnh lệch |
| Các con số trong đặc tả và bài tập | `make spec-check` | 35 + 59 phép kiểm đạt |
| RTL sạch cảnh báo | `make lint` | exit 0 |
| RTL khớp mô hình C từng byte (mốc M2) | `make rtl-test NNA_SEED=1 NNA_RANDOM=500` (và seed 2, 3) | 8 nhóm qua; 500 lớp ngẫu nhiên mỗi seed (3 seed, tổng 1.500) cộng khoảng 120 lớp cố định mỗi lần chạy |
| MNIST chạy trên RTL | `make rtl-mnist NNA_IMAGES=1000` | 3.000 lớp khớp mô hình C; đúng nhãn 981/1.000 (98,10%); ảnh đầu tốn 375.458 chu kỳ |
| Testbench có bắt được lỗi không | tiêm 29 lỗi (script của Claude, chưa đưa vào repo) | 28 bị bắt, 1 lỗi tương đương |
| Netlist sau tổng hợp Yosys chạy giống RTL | tổng hợp rồi chạy lại `tb_nna.cpp` trên netlist | 8 nhóm qua, số chu kỳ trùng khít |
| Formal an toàn, không giới hạn số chu kỳ (tiêu chí 4) | `cd formal && sby -f nna_safety.sby` | 3 nhiệm vụ `regs`, `system`, `progress`: bước cơ sở và quy nạp đều PASS |
| Giả định formal không rỗng | `sby -f nna_cover.sby` | Chạm được: start sai ở bước 3, một lượt chạy hợp lệ tới `done` ở bước 23 |
| Formal có bắt được lỗi không | `python3 tools/formal_mutations.py` rồi `tools/formal_mutation_bmc.py` | 33/33 lỗi tiêm có phản ví dụ thật (14 ở khối thanh ghi, 19 ở engine) |
| Chạy trọn một lượt bằng formal (kiểm phụ) | `sby -f nna_run.sby` | Trước 2026-11-14: **hết giờ, chưa kết luận** (L19). Ngày 2026-11-14 trên cloud với oss-cad-suite 2026-11-14: **PASS** sau 296 s, dò đủ 80 bước; vẫn chỉ là kiểm có giới hạn (chiều ≤ 2, không chờ RAM), không phải chứng minh |
| UVM: mọi test khớp mô hình C (tiêu chí 1) | `sim/uvm/run_uvm.sh 1` (Git Bash) | 9 test, 278 lớp, 0 sai lệch, 0 lỗi UVM |
| Functional coverage (tiêu chí 2) | cùng lệnh | 100% (3 covergroup, gộp 9 test) |
| Code coverage của RTL (tiêu chí 3: dòng 95%, nhánh 90%) | cùng lệnh | Thanh ghi 100% / 100%; engine 99,34% / 98,41%; lỗ hổng duy nhất là nhánh `default` không thể chạy tới |
| UVM có bắt được lỗi không | tiêm 8 lỗi, chạy test tương ứng | 8/8 bị bắt |

Kết quả của M4 và M5 (phiên cloud 2026-11-13, Ubuntu 24.04, Verilator 5.020, GCC RISC-V 13.2; lệnh chạy trong thư mục `SoC`):

| Tiêu chí | Lệnh | Kết quả |
|---|---|---|
| Trạng thái gốc trước khi viết code mới | `make check lint` và `make rtl-test` | `All checks passed`, lint exit 0, 8 nhóm test RTL qua (322 lớp) |
| RTL mới sạch cảnh báo, kể cả khi ghép với PicoRV32 | `make lint` | exit 0 (cảnh báo riêng của `picorv32.v` được miễn trong `rtl/soc/soc_lint.vlt`) |
| Firmware build không cần thư viện C | `make fw` | 17.032 byte trên 32.768 byte CPU RAM; liên kết không thiếu ký hiệu |
| CPU khởi động, UART in, 16 dòng tự thử đúng, 2 ảnh MNIST | `make soc-test` | `RESULT: PASS  errors=0` |
| SoC khớp mô hình C từng bit (tiêu chí 6: ít nhất 1.000 ảnh) | `make soc-mnist SOC_IMAGES=1000 SOC_CIMAGES=20` | 1.000/1.000 ảnh: 5 vùng tensor RAM và chữ số in ra đều khớp; đúng nhãn 981/1.000 (trùng con số của M2); 940.582.399 chu kỳ mô phỏng trong 2 phút 26 giây |
| Bản C thuần trên CPU khớp mô hình C | cùng lệnh | **20 ảnh** (không phải 1.000): 3 vùng kết quả khớp từng byte |
| Testbench SoC có bắt được lỗi không | `python3 tools/soc_mutations.py --jobs 3` | 46 lỗi tiêm: 40 chạy mô phỏng, **39 bị bắt, 1 lọt** (B06, tương đương vì `PREADY` luôn bằng 1), 6 không build được (không tính là bắt) |
| Thanh ghi `CYCLES` đúng với số chu kỳ `busy` thật | `make soc-test`, dòng `PROFILE` | `176.254 + 291.200 + 10.050 = 477.504`, testbench tự đếm ra đúng ba số |
| Tăng tốc MNIST (tiêu chí 7, mục tiêu 10 lần) | `make soc-mnist SOC_IMAGES=1000 SOC_CIMAGES=20`, dòng `CYCLES plain C` | C thuần 16.070.463 chu kỳ (trung bình 20 ảnh), NNA 478.347 chu kỳ: **33,59 lần**. Mốc so là mô hình chuẩn chưa tối ưu (L28) |
| Tăng tốc so với bản C tối ưu tay | cùng lệnh, dòng `CYCLES hand-optimised C` | C tối ưu tay 5.825.509 chu kỳ (trung bình 20 ảnh, khớp từng bit): NNA nhanh hơn **12,17 lần** |
| Lọc ảnh Sobel và blur khớp bản C | `make soc-test`, dòng `FILTER` | Sobel 1.352 byte và blur 676 byte khớp; tăng tốc 45,7 và 43,9 lần |

Chạy lại trên máy Quân để duyệt (2026-11-13, WSL Ubuntu, Verilator 5.053, GCC RISC-V 16.1, Vivado xsim 2025.1; sau khi sửa L29 và L30):

| Tiêu chí | Lệnh | Kết quả |
|---|---|---|
| Mô hình, đặc tả, lint, RTL bộ tăng tốc | `make check lint rtl-test` | Mã thoát 0; 8 nhóm test RTL qua (322 lớp, 6.096.316 chu kỳ) |
| Firmware build | `make fw` | 17.232 byte (bản trước khi sửa L30: 17.088 byte; cloud với GCC 13.2: 13.812 byte) |
| SoC, 2 ảnh và các phép tự thử | `make soc-test` | `RESULT: PASS  errors=0` |
| SoC khớp mô hình C từng bit (tiêu chí 6) | `make soc-mnist SOC_IMAGES=1000 SOC_CIMAGES=20` | 1.000/1.000 ảnh khớp; đúng nhãn 981; bản C thuần chạy trên **20 ảnh**; 833.441.482 chu kỳ mô phỏng trong khoảng 17 phút 40 giây (chạy cùng lúc với UVM và formal) |
| Tăng tốc MNIST (tiêu chí 7) | cùng lệnh, dòng `CYCLES plain C` | C thuần 16.560.556 chu kỳ (trung bình 20 ảnh), NNA 478.343 chu kỳ: **34,62 lần** (`16.560.556 / 478.343`). Cloud đo 33,59 lần với GCC 13.2; chênh lệch đến từ trình biên dịch (L30), mốc so vẫn là bản C chưa tối ưu (L28) |
| Lọc ảnh | `make soc-test`, dòng `FILTER` | Sobel 1.352 byte và blur 676 byte khớp; 44,56 và 42,78 lần |
| Testbench SoC có bắt được lỗi không | `python3 tools/soc_mutations.py --jobs 4` | 46 lỗi tiêm: 40 mô phỏng, 39 bị bắt, 1 lọt (B06, tương đương), 6 lỗi build. Trùng kết quả của cloud |
| UVM chạy lại sau M4 | `sim/uvm/run_uvm.sh 1` (Git Bash) | 9 test, 278 lớp, 0 sai lệch; functional coverage 100% |
| Formal chạy lại sau M4 | `cd formal && sby -f nna_safety.sby`, `sby -f nna_cover.sby` | Mã thoát 0; các nhiệm vụ báo `DONE (PASS)` |

Bổ sung của phiên cloud sau bản gộp (Verilator 5.020, Yosys 0.33, GCC RISC-V 13.2):

| Tiêu chí | Lệnh | Kết quả |
|---|---|---|
| Bản gộp từ máy Quân chạy được trên bộ công cụ cloud | `make check lint`, `make soc-test` | Đạt; `RESULT: PASS  errors=0` |
| Cả SoC tổng hợp được | `make soc-synth` (script `tools/soc_synth.ys`) | Yosys chạy hết, `check -assert` qua: 22.751 cell cổng chung, trong đó 1.741 flip-flop, và 3 khối nhớ giữ nguyên dạng bộ nhớ (CPU RAM, tensor RAM, 32 thanh ghi của CPU). Chỉ là phép thử "tổng hợp được"; chưa có timing, chưa có diện tích theo thư viện thật |
| Lỗi tiêm U11 viết lại cho build được | `python3 tools/soc_mutations.py --only U11,U11b` | U11b **lọt**. Tổng mới: 47 lỗi tiêm, 41 mô phỏng, 39 bị bắt, 2 lọt (B06 và U11b, đều tương đương với bên chủ đúng luật), 6 lỗi build. Sau đó chạy đủ 47 lỗi trong một lượt (`--jobs 4`) và ra đúng các con số này |
| CI trên GitHub Actions | push lên nhánh; workflow `SoC checks` | Lượt 1 (commit `b54ac04`): `make check lint`, `make rtl-test`, `make soc-test`, `make soc-mnist SOC_IMAGES=100 SOC_CIMAGES=2`, `make soc-synth` đều thành công |
| CI ngắn dùng được trong vài phút | `make soc-mnist SOC_IMAGES=100 SOC_CIMAGES=2` | 100/100 ảnh khớp, đúng nhãn 99 |

Chưa kiểm trong lượt duyệt M4–M5 (ghi lại lúc đó, cập nhật 2026-11-13): `nna_run.sby` không chạy lại (vẫn là "hết giờ, chưa kết luận", L19); code coverage của RTL SoC mới chưa đo (tiêu chí 3 chỉ áp cho bộ tăng tốc). Hai điểm từng ghi ở đây nay đã xong: bản sửa L29 và L30 đã chạy lại trên bộ công cụ cloud, và `soc_top` đã tổng hợp được bằng Yosys (bảng "Bổ sung của phiên cloud" ngay trên).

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

### L11 — Hai bên cùng build và dọn một thư mục

- **Phát hiện bởi:** GPT và Claude, khi cùng kiểm T020. **Loại:** lỗi khi
  chạy. **Phiên bản:** commit `43dfcdd` cộng file T020 chưa commit.
- **Hiện tượng:** phía GPT: `FileNotFoundError: [Errno 2] No such file or
  directory: 'build/nna_cli'`. Phía Claude: `OSError: [Errno 26] Text file
  busy: './build/nna_cli'`. Chạy lại thì cả hai đều đạt.
- **Vì sao sinh ra:** Claude chạy `make clean check` mà không biết GPT đã bắt
  đầu chạy cùng lệnh trong cùng thư mục `SoC/build`. Lệnh `clean` của bên này
  xóa file bên kia vừa build; bên kia thì chạy file trong lúc nó đang được ghi.
- **Xung đột:** giống hệt L01, nhưng ở tầng công cụ: một tài nguyên dùng chung
  (thư mục build), hai bên dùng, không ai phân xử.
- **Lý thuyết:** lỗi kiểu này gọi là *race condition* (tranh đua): kết quả phụ
  thuộc vào thứ tự thời gian giữa hai việc chạy song song. Dấu hiệu nhận biết:
  chạy lại thì hết, và thông báo lỗi nói về file "không có" hoặc "đang bận"
  chứ không nói về sai số.
- **Chẩn đoán sai lúc đầu:** Claude đoán nguyên nhân là hệ file Windows gắn
  trong WSL đóng file chậm. Đọc nhật ký của GPT mới thấy có lượt `make` thứ
  hai chạy cùng lúc. Bài học phụ: tìm xem *ai khác* đang dùng tài nguyên trước
  khi đổ cho môi trường.
- **Cách sửa:** `Makefile` đổi thành `BUILD_DIR ?= build`, để mỗi bên truyền
  thư mục riêng (`make BUILD_DIR=/tmp/ten-rieng check`). Quy ước: ghi vào nhật
  ký chung trước khi chạy lệnh có `clean`.
- **Kiểm lại sau sửa:** Claude chạy `make clean check` một mình: mã thoát 0.
- **Nếu bị hỏi:** hai tiến trình kiểm chạy song song xóa file của nhau; tôi
  nhận ra nhờ lỗi tự hết khi chạy lại và nhờ nhật ký của bên kia; sửa bằng
  thư mục build riêng cho mỗi bên.

### L12 — Lúc huấn luyện kẹp bias về 8 bit, lúc xuất lại dùng 32 bit

- **Phát hiện bởi:** GPT, khi đọc và chạy thử `train_mnist.py` của Gemini
  (T022). **Loại:** lỗi khi chạy. **Phiên bản:** bản T022 đầu tiên.
- **Hiện tượng:** ca thử của GPT in `QAT bias integers: got [127, -128],
  expected [4096, -4096]`.
- **Vì sao sinh ra:** phần huấn luyện có tính đến lượng tử hóa (QAT) dùng
  chung một hàm "làm tròn về int8" cho cả trọng số lẫn bias. Trọng số đúng là
  int8, nhưng đặc tả mục 5 quy định bias là int32.
- **Xung đột:** lúc huấn luyện mạng "nhìn thấy" bias bị kẹp trong -128 đến
  127, còn lúc chạy thật bias là số lớn (ví dụ 4.096). Mạng được huấn luyện
  cho một phép tính khác với phép tính phần cứng sẽ làm.
- **Lý thuyết:** bias được cộng thẳng vào bộ cộng dồn, nên nó phải cùng thang
  với tích `ảnh x trọng số`. Ảnh có thang 2^-fin, trọng số 2^-fw, nên tích và
  bias có thang 2^-(fin+fw). Với fin + fw = 14, bias thực 0,25 thành số nguyên
  0,25 x 2^14 = 4.096, vượt xa 127. Vì thế bias cần nhiều bit hơn trọng số.
- **Cách sửa:** Gemini sửa một lần theo đề của GPT: giả lượng tử bias theo
  int32 cho cả ba lớp.
- **Kiểm lại sau sửa:** ca thử in `QAT int32 bias and STE PASS: [4096,
  -4096]`. Lượt huấn luyện chính đạt 98,49% mà không cần bật QAT, nên đường
  QAT mới được kiểm ở mức ca thử, chưa chạy huấn luyện đầy đủ.
- **Tự phát hiện:** với mỗi đại lượng, hỏi "nó có thang bao nhiêu và cần mấy
  bit", đừng dùng chung một hàm lượng tử cho mọi thứ.
- **Nếu bị hỏi:** script huấn luyện kẹp bias về int8 trong khi phần cứng dùng
  int32; một ca thử hai giá trị lộ ra ngay; sửa để huấn luyện và suy luận dùng
  cùng một phép tính.

### L13 — Git trong WSL không đọc được worktree do Windows tạo

- **Phát hiện bởi:** GPT (T022). **Loại:** lỗi khi chạy, thuộc công cụ.
- **Hiện tượng:** trong WSL, `git status` báo `fatal: not a git repository`,
  dù cùng thư mục đó Git trên Windows chạy bình thường.
- **Vì sao sinh ra:** thư mục làm việc này là một *worktree* (bản làm việc
  phụ của repo). File `.git` của nó chỉ chứa một dòng trỏ về repo gốc, ghi
  theo kiểu Windows (`D:/Hoc/...`). Git của Linux không hiểu `D:/` là ổ đĩa.
- **Cách xử lý:** chạy các lệnh Git từ phía Windows; các lệnh build và test
  vẫn chạy trong WSL. Không sửa file `.git`.
- **Bài học:** lệnh kiểm phạm vi thất bại không có nghĩa là test thất bại;
  tách bạch "công cụ hỏng" với "thiết kế sai" trước khi báo cáo.

### L14 — Test qua hết ngay lần đầu chưa chứng minh được gì

- **Phát hiện bởi:** Claude, khi duyệt T024/T025. **Loại:** lỗ hổng của bộ
  test, không phải lỗi RTL.
- **Hiện tượng:** RTL do GPT viết qua cả 8 nhóm test ngay lần chạy đầu. Có hai
  khả năng: RTL đúng, hoặc bộ test quá yếu. Nhìn kết quả PASS thì không phân
  biệt được.
- **Lý thuyết:** muốn biết bộ test mạnh đến đâu thì *tiêm lỗi* (mutation
  testing): cố ý sửa sai một chỗ trong RTL, chạy lại test. Test phải FAIL; nếu
  vẫn PASS thì lỗi đó "lọt lưới" và bộ test có lỗ hổng đúng ở chỗ ấy.
- **Ví dụ thật:** Claude tiêm 29 lỗi, mỗi lần một lỗi. Bắt được 26, lọt 3:
  1. Đổi ngưỡng `cin > 512` thành `cin > 513`. Testbench chỉ thử `cin = 1023`
     (giá trị lớn nhất của trường), không thử 513 (giá trị sai đầu tiên).
  2. Cho bộ đệm so thẻ địa chỉ chỉ bằng 8 bit thấp thay vì 30 bit. Không ca
     nào có hai lần đọc liên tiếp cách nhau đúng bội của 1.024 byte.
  3. Bỏ điều kiện `!soft_reset` trong tín hiệu `finish`. Lỗi này không bao giờ
     bị bắt vì khối thanh ghi vốn đã cho soft reset thắng `finish`: hành vi
     nhìn từ ngoài không đổi. Gọi là *lỗi tương đương*.
- **Cách sửa:** thêm ca `cin = 513` và năm ca có bước nhảy địa chỉ 1.024,
  2.048, 4.096 byte. Sau đó 28/29 lỗi bị bắt.
- **Bài học:** test ở biên phải thử *giá trị sai đầu tiên* (513), không chỉ
  giá trị sai xa nhất (1023). Và kết quả "qua hết" chỉ có giá trị khi đã chứng
  minh được bộ test biết FAIL.
- **Nếu bị hỏi:** test qua ngay lần đầu nên tôi không tin; tiêm 29 lỗi, 3 lỗi
  lọt, từ đó thêm test biên và test trùng địa chỉ; còn 1 lỗi chứng minh được
  là tương đương.

### L15 — Có ca test đúng chỗ mà vẫn không bắt được lỗi: đầu ra không "nhìn thấy" sai lệch

- **Phát hiện bởi:** Claude, ngay sau L14. **Loại:** lỗ hổng của bộ test.
- **Hiện tượng:** đã thêm ca làm lỗi bộ đệm (L14, lỗi 2) chắc chắn xảy ra,
  nhưng test vẫn PASS. Đổi độ dịch `shift` từ 9 lên 12 thì càng không bắt được.
- **Vì sao sinh ra:** dữ liệu thử nằm trong khoảng -8 đến 8. Một điểm đầu ra
  cộng 657 tích, tổng thường chỉ cỡ vài trăm đến một nghìn. Dịch phải 12 bit
  (chia 4.096) thì mọi đầu ra đều bằng 0. Lỗi làm tổng lệch vài chục đơn vị,
  sau khi chia vẫn là 0: sai bên trong nhưng đầu ra y hệt.
- **Lý thuyết:** để bắt một lỗi cần hai điều. *Kích hoạt*: ca test làm lỗi xảy
  ra. *Quan sát được*: sai lệch truyền ra tới chỗ được so sánh. Bão hòa, làm
  tròn, ReLU và lấy max đều có thể nuốt mất sai lệch.
- **Cách sửa:** chọn `shift` 3 hoặc 4 để đầu ra trải trong khoảng ±75. Lỗi bị
  bắt ngay: `expected=0xc2 actual=0xc5`.
- **Bài học:** khi viết ca test, kiểm cả phân bố đầu ra mong đợi. Đầu ra toàn
  0 hoặc toàn 127 là ca test gần như vô dụng.

### L16 — Script đo báo "bắt được 29/29" trong khi chưa chạy test nào

- **Phát hiện bởi:** Claude tự bắt lỗi của chính mình. **Loại:** lỗi công cụ đo.
- **Hiện tượng:** lần chạy tiêm lỗi đầu tiên báo bắt được cả 29 lỗi.
- **Vì sao sinh ra:** script coi "lệnh trả mã lỗi khác 0" là "test FAIL".
  Nhưng lệnh thất bại ở bước build (thiếu thư mục `build`), testbench chưa hề
  chạy. Mọi lỗi tiêm đều được tính là "bị bắt".
- **Xung đột:** con số 29/29 trông rất đẹp và đúng điều mình mong, nên dễ ghi
  luôn vào báo cáo.
- **Cách sửa:** script in thêm lý do thất bại (dòng `FAIL` của nhóm test nào).
  Cột lý do toàn `BUILD-ERROR` lộ ra ngay. Sửa xong chạy lại ra 26/29.
- **Bài học:** phép đo cũng là code, cũng có lỗi. Kết quả đẹp bất thường phải
  kiểm lại *vì sao* nó đẹp. "Thất bại" phải phân biệt theo lý do.

### L17 — Nghi `width * cin` bị cắt còn 10 bit (nghi sai, nhưng đáng kiểm)

- **Phát hiện bởi:** Claude khi đọc RTL. **Kết luận:** không phải lỗi.
- **Hiện tượng:** RTL viết `row_stride <= 15'(width * cin)` với `width` 6 bit,
  `cin` 10 bit. Tích lớn nhất 32 x 512 = 16.384 cần 15 bit.
- **Lý thuyết:** trong Verilog, độ rộng của phép nhân *đứng một mình* bằng độ
  rộng toán hạng lớn nhất (ở đây 10 bit), nên 16.384 sẽ bị cắt thành 0. Nhưng
  khi phép nhân nằm ở vế phải một phép gán, nó được mở rộng theo vế trái trước
  khi tính. Chuẩn SystemVerilog quy định ép kiểu kích thước `15'(...)` hành xử
  như một phép gán, nên tích được tính đủ 15 bit.
- **Cách kiểm:** ca test 3x3 với `width = 3`, `cin = 512` (tích 1.536, vượt 10
  bit) khớp mô hình C. Verilator hiểu đúng.
- **Chưa kiểm:** Yosys và Vivado có hiểu giống vậy không. Sẽ kiểm ở M3 (so
  mô phỏng sau tổng hợp) trước khi tin hẳn.
- **Bài học:** nghi thì kiểm bằng một ca test nhắm đúng chỗ, không sửa theo
  cảm giác. Nghi sai vẫn đáng ghi, vì quy tắc độ rộng bit là câu hỏi phỏng vấn
  quen thuộc.

### L18 — Chứng minh quy nạp thất bại dù thiết kế không sai

- **Phát hiện bởi:** SymbiYosys, lần chạy đầu của T026. **Loại:** lỗi của bộ
  thuộc tính, không phải lỗi RTL.
- **Hiện tượng:** bước cơ sở 20 chu kỳ PASS, bước quy nạp FAIL ở dòng "đọc
  thanh ghi `SRC_ADDR` phải bằng bản sao".
- **Lý thuyết:** chứng minh quy nạp có hai bước. *Bước cơ sở*: từ reset, k
  chu kỳ đầu không vi phạm. *Bước quy nạp*: lấy k chu kỳ liên tiếp **bất kỳ**
  không vi phạm, chu kỳ kế cũng không vi phạm. Chữ "bất kỳ" là chỗ khó: công
  cụ được quyền bắt đầu từ một trạng thái mà mạch thật không bao giờ rơi vào.
- **Vì sao sinh ra:** testbench giữ một *bản sao* (shadow) của mỗi thanh ghi
  để đoán giá trị đọc ra. Từ reset thì bản sao luôn bằng thanh ghi thật. Nhưng
  bước quy nạp tự chọn trạng thái xuất phát có bản sao khác thanh ghi thật, và
  nếu trong k chu kỳ đó không ai đọc đúng địa chỉ ấy thì không assertion nào
  phản đối. Chu kỳ kế đọc đúng địa chỉ đó, thế là "vi phạm".
- **Xung đột:** yêu cầu ban đầu của Claude là "chỉ dùng cổng ngoài". Với yêu
  cầu đó không viết được câu "bản sao bằng thanh ghi thật", vì thanh ghi thật
  nằm bên trong. Yosys bản mã nguồn mở cũng không cho tham chiếu tín hiệu của
  module con (Claude đã thử bằng một ví dụ 5 dòng).
- **Cách sửa:** đặt thuộc tính vào file riêng (`formal/*.svh`) và `include`
  vào trong module RTL dưới `ifdef FORMAL`, để chúng nhìn thấy tín hiệu bên
  trong. Thêm *bất biến phụ*: mỗi bản sao luôn bằng thanh ghi thật. Sau đó
  quy nạp đạt ở độ sâu 3, mất khoảng 15 giây.
- **Bài học:** quy nạp FAIL mà bước cơ sở PASS thì chưa phải lỗi thiết kế;
  thường là thiếu một bất biến nối các biến của bộ kiểm với trạng thái thật.
- **Nếu bị hỏi:** induction failed from an unreachable state; I added helper
  invariants tying each shadow register to the real one; the proof then closed
  at depth 3.

### L19 — Dò từng chu kỳ không kham nổi một lượt chạy trọn vẹn

- **Phát hiện bởi:** Claude khi chạy `nna_progress.sby`. **Loại:** giới hạn
  công cụ, dẫn tới đổi phạm vi trong đặc tả (v0.7).
- **Hiện tượng:** đặc tả v0.6 hứa chứng minh "start luôn tới done" ở cấu hình
  thu nhỏ, mỗi chiều tối đa 4. Ở cỡ nhỏ hơn nữa (tối đa 2, lượt chạy dài nhất
  84 chu kỳ) bộ giải mất 49 phút mới tới bước 99/120. Cỡ 4 cần 1.840 bước.
- **Vì sao sinh ra:** BMC (dò có giới hạn) trải mạch ra thành k bản sao nối
  nhau rồi giải một bài toán logic khổng lồ. Mỗi bản sao chứa cả bộ nhân 8x8
  và các bộ cộng 32–33 bit, nên bài toán phình rất nhanh theo k.
- **Cách giải mới** (đúng cho *mọi* cấu hình hợp lệ, không chỉ cỡ nhỏ), gồm
  ba mảnh:
  1. *Bất biến miền*: các bộ đếm luôn nằm trong giới hạn (`ci < cin`...).
  2. *Thứ tự tiến lên*: mỗi phép nhân-cộng làm bộ `(kh, kw, ci)` tăng thật sự
     hoặc kết thúc vòng; mỗi lần ghi làm `(ph, pw, co)` tăng thật sự hoặc kết
     thúc lượt chạy.
  3. *Tiến triển cục bộ*: nếu RAM trả lời trong tối đa B chu kỳ chờ thì cứ
     nhiều nhất `2B + 5` chu kỳ engine phải làm xong một việc.
  Ba mảnh này công cụ chứng minh được bằng quy nạp trong vài giây. Ghép lại:
  số việc là hữu hạn (đếm được bằng công thức), mỗi việc tốn hữu hạn chu kỳ,
  vậy lượt chạy kết thúc.
- **Điều phải nói thật:** bước ghép cuối là lập luận toán viết tay trong
  `formal/README.md`, không phải kết quả của bộ giải. Bài dò trọn một lượt
  (`nna_run.sby`) vẫn hết giờ; hết giờ nghĩa là chưa kết luận, không phải đạt.
  Cập nhật 2026-11-14: chạy lại trên cloud với oss-cad-suite 2026-11-14,
  `nna_run.sby` PASS sau 296 s (80 bước, chiều ≤ 2). Đây vẫn là kiểm có giới
  hạn; lập luận kết thúc cho mọi cấu hình không đổi.
- **Bài học:** tính chất "cuối cùng sẽ xong" thường chứng minh bằng cách tìm
  một đại lượng tăng dần có chặn trên, không phải bằng cách mô phỏng hết.
- **Nếu bị hỏi:** whole-run BMC did not scale, so I split termination into
  range invariants, a strictly increasing loop index, and a bounded gap
  between events; the final counting step is a written argument.

### L20 — Functional coverage 100% nhưng còn điều kiện chưa từng được thử

- **Phát hiện bởi:** báo cáo code coverage của xsim. **Loại:** lỗ hổng của bộ
  test và của cách chia bin.
- **Hiện tượng:** functional coverage 100%. Code coverage của khối thanh ghi:
  điều kiện 91,67%. Bốn điều kiện chưa bao giờ đúng: `width == 0`, và địa chỉ
  không chia hết cho 4 của `WGT_ADDR`, `BIAS_ADDR`, `DST_ADDR`.
- **Vì sao sinh ra:** covergroup có bin "một chiều bằng 0" và bin "một địa chỉ
  lệch". Chỉ cần thử `height = 0` và `SRC_ADDR` lệch là hai bin đã đầy, dù
  RTL có bốn phép so riêng cho bốn địa chỉ.
- **Lý thuyết:** functional coverage đo "đã thử những tình huống *mình nghĩ
  ra*". Code coverage đo "những dòng, nhánh, điều kiện nào của RTL đã chạy".
  Hai thứ bù nhau: cái đầu thiếu khi mình nghĩ thiếu, cái sau không biết RTL
  thiếu chức năng gì.
- **Cách sửa:** thêm 16 ca vào `nna_illegal_test`: 4 địa chỉ x 3 kiểu sai, và
  2 chiều x 2 giá trị (0 và 33). Sau đó khối thanh ghi đạt 100% cả ba loại.
- **Lỗ hổng còn lại, có giải thích:** engine còn 1 dòng chưa chạy, là nhánh
  `default` của máy trạng thái (khi `state` bằng 7, giá trị không dùng).
  Formal (thuộc tính E1) chứng minh `state` không bao giờ bằng 7.
- **Chưa kín:** toggle coverage chỉ 63% và 51%, vì các bit cao của con trỏ địa
  chỉ 32 bit không bao giờ đổi khi RAM chỉ có 64 KB. Đặc tả không đặt ngưỡng
  cho loại này; không được nói "coverage 100%" chung chung.
- **Nếu bị hỏi:** functional coverage was 100% but condition coverage showed
  four per-field checks never fired, because one bin merged four addresses.

### L21 — Claude báo "formal bắt cả 20 lỗi" là nói quá

- **Phát hiện bởi:** GPT/Codex khi tiếp quản. **Loại:** lỗi công cụ đo và lỗi
  diễn đạt của Claude.
- **Hiện tượng:** Claude tiêm 20 lỗi vào RTL, chứng minh không còn PASS ở cả
  20 lần, và báo "bắt cả 20".
- **Vì sao sai:** kết quả formal có ba loại, script của Claude gộp hai loại
  sau làm một:
  - `PASS`: đã chứng minh.
  - `FAIL`: có *phản ví dụ*, tức một chuỗi chu kỳ cụ thể từ reset dẫn tới vi
    phạm. Đây mới là "bắt được lỗi".
  - `UNKNOWN`: bước quy nạp không qua, nhưng chưa có chuỗi chu kỳ thật nào.
    Có thể thiết kế sai, cũng có thể chỉ thiếu bất biến phụ (như L18).
- **Số đúng sau khi GPT phân loại lại:** trong 33 lỗi tiêm, 14 có phản ví dụ
  thật, 16 UNKNOWN, 3 hết giờ.
- **Claude kiểm tiếp:** cho 19 lỗi "chưa kết luận" chạy BMC tới 60 chu kỳ.
  17 lỗi lộ phản ví dụ trong 26 chu kỳ đầu. 2 lỗi còn lại vẫn hết giờ, và
  nguyên nhân lại là phép đo: cả hai liên quan soft reset, trong khi nhiệm vụ
  `progress` *giả định không có soft reset* nên không thể thấy chúng. Chạy lại
  trên nhiệm vụ `system` thì bắt được ở bước 17 và 22. Kết quả cuối: 33/33.
- **Bài học:** (1) phân loại kết quả theo đúng nghĩa của công cụ, không theo
  mã thoát; (2) một giả định trong formal làm mù luôn mọi lỗi nằm ngoài giả
  định đó; (3) người duyệt cũng cần bị duyệt lại.
- **Nếu bị hỏi:** I first counted induction failures as detections; a second
  reviewer caught it; I then ran bounded checks to get real counterexamples
  for all 33 mutants.

### L22 — Lỗi công cụ trông giống lỗi thiết kế

Một loạt lỗi không liên quan RTL, mỗi lỗi tốn một vòng chạy lại:

| Hiện tượng | Nguyên nhân | Cách xử lý |
|---|---|---|
| xsim báo lỗi cú pháp ở `bins small` | `small`, `medium`, `large` là từ khóa của SystemVerilog | Đổi tên bin |
| xelab báo "module has a timescale but..." | Testbench có `timescale`, RTL không có | Thêm `-timescale 1ns/1ps` cho xelab, không sửa RTL |
| `xsim.bat` in bảng trợ giúp thay vì chạy | File `.bat` gọi từ bash bị cắt đối số tại dấu `=` | Gọi qua `cmd /c` với đối số trong dấu nháy |
| Chỉ test chạy sau cùng được tính coverage | 9 lần chạy ghi đè một cơ sở dữ liệu | Functional: giữ một bản mỗi test rồi gộp. Code coverage thì xsim tự cộng dồn |
| Gọi GPT qua 9router trả lỗi 503 | Router không gom nổi phản hồi dài thành một gói | Nhận phản hồi theo dòng (streaming) |
| Script Python trên Windows gọi `bash` thì runner hỏng | `bash` trỏ tới WSL chứ không phải Git Bash | Ghi đường dẫn đầy đủ của Git Bash |
| Vivado thoát im lặng trong phiên Codex | Thiếu biến `PROCESSOR_ARCHITECTURE` | Đặt `AMD64` cho tiến trình đó |

**Bài học:** trước khi kết luận "test fail", đọc dòng lỗi đầu tiên của log và
hỏi "công cụ đã thực sự chạy tới thiết kế chưa".

### L23 — Đề bài của Claude yêu cầu một thuộc tính sai

- **Phát hiện bởi:** GPT 6.1 Sol, ghi trong phần ghi chú của vòng 1.
- **Hiện tượng:** Claude yêu cầu "khi `busy` hạ xuống thì chu kỳ sau `done`
  phải bằng 1".
- **Vì sao sai:** đúng chu kỳ đó CPU được phép ghi 1 để xóa `done`, hoặc ghi
  `start` cho lượt mới. Cả hai đều hợp lệ theo đặc tả và đều làm `done` về 0.
- **Cách sửa:** đổi thành "ngay tại cạnh clock có `finish` và không có soft
  reset thì `done` bằng 1". Không sửa RTL để chiều theo thuộc tính sai.
- **Bài học:** thuộc tính cũng là code và cũng có lỗi. Khi thuộc tính FAIL, có
  ba nghi phạm: thiết kế, thuộc tính, giả định.

### L24 — Bên duyệt hết hạn mức giữa chừng

- **Hiện tượng:** Claude hết hạn mức khi M3 dang dở: script tiêm lỗi sai cú
  pháp, một lượt UVM chưa đọc kết quả, sổ chưa cập nhật.
- **Cách xử lý:** Claude commit phần đang có kèm ghi chú "chưa duyệt" và liệt
  kê rõ việc chưa xong. GPT/Codex tiếp quản, không commit, ghi kết quả vào
  `AI/_nhom/cho-claude/` và một file JSON, để trạng thái "chờ Claude duyệt".
- **Vì sao chạy được:** mọi kết quả đều tái hiện được bằng lệnh, nên bên tiếp
  quản và bên duyệt không phải tin lời nhau.
- **Bài học:** trước khi dừng, ghi ba thứ: đã xong gì (kèm lệnh), chưa xong
  gì, và điều gì *chưa được kiểm*.

### L25 — Phép tự thử báo FAIL nhưng thiết kế không sai: giá trị mong đợi viết sai

- **Phiên bản:** trước commit `3ab5cca` (lượt chạy SoC đầu tiên). **Phát hiện
  bởi:** lệnh thật. **Loại:** lỗi của bộ test (firmware tự thử), không phải
  lỗi RTL.
- **Lệnh tái hiện:** `make soc-test` với firmware bản đầu.
- **Mong đợi và quan sát:** testbench đợi dòng
  `T uart clkdiv=00000004 busy=00000000`, UART in ra `... busy=00000001`.
  Mọi dòng khác, kể cả kết quả MNIST, đều đúng ngay lượt đầu.
- **Vì sao sinh ra:** firmware in giá trị `CLKDIV`, rồi đọc `STATUS` để in
  tiếp. Hàm in chỉ đợi UART rảnh *trước khi gửi ký tự kế tiếp*, không đợi sau
  ký tự cuối. Lúc CPU đọc `STATUS`, chữ số cuối của `CLKDIV` vẫn đang nằm trên
  dây (một ký tự dài 40 chu kỳ, CPU chỉ cần khoảng 10 chu kỳ để tới lệnh đọc).
  `tx_busy = 1` là **đúng**; câu "mong đợi 0" của người viết test mới sai.
- **Xung đột:** người viết test nghĩ theo thứ tự dòng lệnh C ("in xong rồi mới
  đọc"), còn phần cứng chạy song song: lệnh C đã xong nhưng việc nó khởi động
  thì chưa xong.
- **Lý thuyết:** khi một phép thử FAIL có ba nghi phạm: thiết kế, bộ test, và
  giá trị mong đợi (đã gặp ở L23 với thuộc tính formal). Kiểm nghi phạm rẻ
  nhất trước: tính tay xem giá trị mong đợi có đúng không.
- **Ví dụ bằng số:** ký tự cuối bắt đầu ở chu kỳ `t`. `tx_busy` hạ ở
  `t + 10 x 4 = t + 40`. CPU đọc `STATUS` ở khoảng `t + 10`. Đọc ra 1.
- **Cách sửa:** firmware gọi `uart_wait_idle()` rồi mới đọc `STATUS`
  (`fw/main.c`, hàm `test_uart`). Không sửa RTL.
- **Ca kiểm lại:** `make soc-test` in `busy=00000000` và `RESULT: PASS`.
- **Bài học:** đọc trạng thái của một thiết bị ngay sau khi ra lệnh cho nó thì
  thấy trạng thái "đang làm", không phải "đã xong".
- **Nếu bị hỏi:** the first SoC run failed on one line; the hardware was
  right, my expected value ignored that the last character was still being
  shifted out. I fixed the test, not the RTL.

### L26 — Chạy đúng 1.000 ảnh mà testbench vẫn để lọt 11 trên 35 lỗi tiêm

- **Phiên bản:** commit `3ab5cca` (vòng 1), sửa ở commit kế tiếp (vòng 2).
  **Phát hiện bởi:** `tools/soc_mutations.py`. **Loại:** lỗ hổng của testbench.
- **Lệnh tái hiện:** `python3 tools/soc_mutations.py --jobs 3`.
- **Hiện tượng:** `make soc-test` và 1.000 ảnh MNIST đều PASS ngay từ lần chạy
  thứ hai. Theo L14, test qua nhanh như vậy thì phải tiêm lỗi. Vòng 1 tiêm 41
  lỗi vào RTL mới: 6 lỗi không build được (L27), 35 lỗi chạy mô phỏng, trong
  đó **24 bị bắt, 11 lọt**.
- **Vì sao lọt, chia theo nguyên nhân:**

  | Nhóm | Lỗi tiêm | Vì sao testbench vòng 1 không thấy | Thêm gì ở vòng 2 |
  |---|---|---|---|
  | Sai giao thức nhưng dữ liệu vẫn đúng | B01, B02 (cầu nối bỏ pha SETUP của APB) | Hai ngoại vi của dự án chỉ nhìn `PSEL & PENABLE` nên vẫn ghi đúng | Bộ giám sát APB trong testbench: SETUP đúng 1 chu kỳ rồi ACCESS, địa chỉ và dữ liệu không đổi |
  | Sai giao thức nhưng dữ liệu vẫn đúng | B07 (CPU nhận `ready` sớm một chu kỳ), A06 (RAM bị truy cập hai lần) | PicoRV32 tình cờ vẫn giữ địa chỉ và dữ liệu sau khi hạ `valid` | Luật: `cpu_ready = 1` thì `cpu_valid` phải bằng 1 |
  | Sai giao thức nhưng dữ liệu vẫn đúng | A08 (NNA nhận `ready` của lần CPU truy cập) | Engine đang nghỉ nên bỏ qua `ready` | Luật: cổng nhớ NNA chỉ được có `ready` nếu chu kỳ trước có yêu cầu |
  | Vùng chưa từng được dùng | T04 (CPU RAM mất bit địa chỉ cao: 16 KB trên trùng 16 KB dưới) | Firmware 12 KB và stack không chạm nhau dù RAM chỉ còn một nửa | Phép thử `T cram`: ghi hai giá trị khác nhau vào `0x3800` và `0x7800` (địa chỉ viết cứng này về sau gây ra L30 và phép thử đã được viết lại) |
  | Vùng chưa từng được dùng | T06, B09 (giải mã địa chỉ quá rộng) | Firmware không bao giờ đụng địa chỉ ngoài bản đồ | Phép thử `T miss`: cố ý đọc 2 địa chỉ ngoài bản đồ; testbench đòi đúng 2 xung `bus_miss` |
  | Firmware không tạo ra tình huống | B03 (ghi một byte bị đổi thành đọc) | Firmware chỉ ghi thanh ghi bằng lệnh 32 bit | Ghi 1 byte vào `SRC_ADDR`, đọc lại phải ra `0x44444444` |
  | Firmware không tạo ra tình huống | U09 (`tx_busy` hạ sớm một bit) | Ở `CLKDIV` 4 và 7, CPU cần hơn một bit để gửi ký tự kế nên bit dừng vẫn đủ dài | Phép thử ở `CLKDIV = 64`: ký tự kế được ghi khi bit dừng chưa hết, bên nhận báo lỗi khung |
  | Tương đương trong SoC này | B06 (cầu nối bỏ qua `PREADY`) | Cả hai ngoại vi luôn có `PREADY = 1` (đặc tả mục 4) | Không thêm; ghi rõ là tương đương |

- **Xung đột:** "kết quả cuối khớp mô hình C từng bit" là phép kiểm rất mạnh
  cho *dữ liệu*, nên dễ tưởng nó kiểm luôn mọi thứ. Nó không nói gì về (a) tín
  hiệu có đi đúng luật giao thức không, và (b) những phần của chip mà chương
  trình thử không chạm tới.
- **Lý thuyết:** kiểm *đầu-cuối* (end-to-end) chỉ thấy lỗi nào làm đổi kết quả
  cuối của đúng kịch bản đang chạy. Lỗi giao thức thường "ngủ": nó chỉ gây hậu
  quả khi đổi CPU, đổi ngoại vi (ví dụ một ngoại vi có `PREADY` chậm), hoặc
  đổi firmware. Muốn bắt lúc nó còn ngủ thì cần *bộ giám sát giao thức*
  (protocol monitor/checker) nhìn thẳng vào tín hiệu.
- **Ví dụ bằng số:** B01 làm mỗi lần ghi thanh ghi còn 2 chu kỳ thay vì 3 và
  MNIST vẫn đúng 100%. Nếu sau này thay UART bằng một ngoại vi lấy mẫu địa chỉ
  ở pha SETUP (APB cho phép), nó sẽ đọc sai mà không ai hiểu vì sao.
- **Cách sửa:** thêm vào `sim/soc/tb_soc.cpp` ba luật giám sát và vào
  `fw/main.c` bốn phép tự thử như bảng trên. Không sửa RTL.
- **Ca kiểm lại (vòng 2, 46 lỗi tiêm gồm 5 biến thể build được của L27):**
  40 chạy mô phỏng, **39 bị bắt, 1 lọt** (B06, tương đương), 6 lỗi build.
- **Cách tự phát hiện:** với mỗi khối mới, hỏi "nếu khối này sai luật giao
  thức nhưng dữ liệu vẫn tới nơi, test nào kêu?" và "địa chỉ nào, bit nào
  firmware chưa từng dùng?".
- **Bài học:** (1) so từng bit với mô hình chuẩn kiểm dữ liệu, không kiểm
  giao thức; (2) phần chip không ai dùng tới thì không ai kiểm; (3) con số
  "bắt được" chỉ có nghĩa khi kèm số lọt và lý do từng cái lọt.
- **Nếu bị hỏi:** all 1,000 images matched, yet 11 of 35 injected bugs
  survived. Most were protocol violations that happened to deliver correct
  data. I added APB and handshake monitors plus four directed firmware tests;
  39 of 40 are now caught and the last one is equivalent in this SoC.

### L27 — Sáu lỗi tiêm "bị chặn" ở bước build: không được tính là test bắt được

- **Phát hiện bởi:** `tools/soc_mutations.py`, cột trạng thái `BUILD`.
  **Loại:** phép đo (nối tiếp L16).
- **Hiện tượng:** 6 trong 41 lỗi tiêm làm Verilator dừng với
  `%Error: Exiting due to 1 warning(s)`, không sinh ra file mô phỏng.
- **Vì sao sinh ra:** mỗi lỗi đó bỏ hẳn một tín hiệu khỏi biểu thức (ví dụ
  "strobe ghi luôn lấy của CPU" làm `n_wstrb` không còn ai dùng). Dự án build
  với `-Wall`, và Verilator coi cảnh báo "tín hiệu không dùng" là lỗi.
- **Xung đột:** có hai cách đếm sai. Tính 6 lỗi này là "test bắt được" thì
  thổi phồng sức mạnh của testbench (testbench chưa hề chạy). Bỏ luôn không
  nhắc tới thì giấu mất một sự thật có ích: lint cũng là một tầng lưới.
- **Lý thuyết:** một lỗi có thể bị chặn ở nhiều tầng: lint/biên dịch, mô
  phỏng, formal. Báo cáo phải ghi lỗi bị chặn ở **tầng nào**. Tỉ lệ "bắt được"
  của testbench chỉ tính trên những lỗi đã thật sự chạy mô phỏng.
- **Ví dụ bằng số:** vòng 1: `41 = 35 mô phỏng + 6 build`. Tỉ lệ bắt đúng là
  `24 / 35 = 68%`. Nếu gộp nhầm 6 lỗi build thành "bắt được" sẽ ra
  `30 / 41 = 73%`, một con số không có thật.
- **Cách sửa:** script in riêng `simulated`, `caught`, `survived`,
  `build_errors`; coi lượt chạy là không hợp lệ nếu không có lỗi nào được mô
  phỏng (L16). Với 5 trong 6 lỗi build, viết thêm biến thể *cùng ý* nhưng vẫn
  dùng đủ tín hiệu (ví dụ đổi chỗ hai đầu vào của bộ chọn thay vì bỏ một đầu)
  để chúng chạy được tới testbench: cả 5 đều bị bắt. Lỗi thứ sáu (U11, UART
  nhận lệnh ghi ngay ở pha SETUP) về sau có biến thể U11b và nó **lọt**. Lý
  do: cầu nối giữ địa chỉ và dữ liệu đứng yên từ SETUP sang ACCESS, nên UART
  nhận lệnh ghi sớm một chu kỳ vẫn nhận đúng dữ liệu; lần ghi thứ hai ở pha
  ACCESS thì hoặc bị bỏ qua vì `tx_busy` đã lên (với `TXDATA`), hoặc ghi lại
  đúng giá trị cũ (với `CLKDIV`). Nhìn từ chân `uart_tx` chỉ thấy khung bắt
  đầu sớm một chu kỳ, điều đặc tả không quy định. Xếp loại: tương đương khi
  bên chủ đúng luật APB; sẽ thành lỗi thật nếu gắn với một bên chủ đổi dữ
  liệu trong pha SETUP. Bộ giám sát hiện có chỉ kiểm phía chủ của APB, không
  kiểm ngoại vi lấy lệnh ở pha nào.
- **Bài học:** "không PASS" chưa phải "bị bắt". Luôn hỏi công cụ nào đã dừng
  và nó đã chạy tới thiết kế chưa (L22).
- **Nếu bị hỏi:** six mutants never reached simulation because lint rejected
  them; I report them as build errors, not as detections, and re-wrote five
  of them so the test bench actually had to catch them.

### L28 — "Nhanh hơn 33,6 lần" đúng theo đặc tả, nhưng dễ bị hiểu quá mức

- **Phát hiện bởi:** Claude khi đọc số đo từng lớp ở M5. **Loại:** rủi ro diễn
  đạt kết quả (cùng họ với L21), không phải lỗi code.
- **Số đo:** theo đúng điều kiện ở đặc tả mục 10, một ảnh MNIST tốn 16.070.463
  chu kỳ khi chạy bản C trên CPU (trung bình 20 ảnh) và 478.347 chu kỳ qua bộ
  tăng tốc: `16.070.463 / 478.347 = 33,59` lần. Mục tiêu là 10 lần.
- **Vì sao phải cẩn thận:** tỉ số có tử số là *bản C nào*. Bản C ở đây là mô
  hình chuẩn `model/nna_ref.c`, viết để **dễ đọc và khớp từng bit**, không viết
  để chạy nhanh. Chia số chu kỳ cho số phép nhân-cộng của từng lớp:

  | Lớp | Phép nhân-cộng | C: chu kỳ mỗi phép | NNA: chu kỳ mỗi phép | Tăng tốc |
  |---|---|---|---|---|
  | 1 (conv 3x3, 1 kênh vào) | 48.672 | 163,3 | 3,63 | 45,0 |
  | 2 (conv 3x3, 8 kênh vào) | 115.200 | 68,5 | 2,53 | 27,1 |
  | 3 (fully connected) | 4.000 | 56,6 | 2,58 | 21,9 |

  Bản C tốn 56 đến 163 chu kỳ cho một phép nhân-cộng. Một phần là do CPU:
  PicoRV32 cần vài chu kỳ cho mỗi lệnh (riêng việc nạp lệnh từ RAM đã mất 2 chu
  kỳ) và mỗi lần đọc dữ liệu tốn thêm 2 chu kỳ.
  Phần còn lại là do cách viết: mỗi byte đọc qua một hàm có phép trừ và phép
  AND địa chỉ, chỉ số được nhân lại ở mỗi vòng. Một bản C tối ưu tay (dùng con
  trỏ chạy, giống cách engine làm ở mục 7.8) sẽ nhanh hơn rõ rệt, và tỉ số
  tăng tốc so với bản đó sẽ **thấp hơn 33,6**.
- **Đã đo (bổ sung cùng ngày, Quân yêu cầu):** `fw/mnist_fast.c` là bản tối ưu
  tay: con trỏ chạy, mỗi cửa sổ 3x3 thành ba tích vô hướng liền mạch, kích
  thước lớp là hằng số lúc biên dịch, pool lấy max của bốn tổng thô rồi mới
  làm tròn một lần. Nó khớp mô hình chuẩn từng bit trên 20 ảnh và tốn
  5.825.509 chu kỳ mỗi ảnh, tức `5.825.509 / 167.872 = 34,7` chu kỳ cho một
  phép nhân-cộng (vòng trong là 7 lệnh máy). So với nó NNA nhanh hơn
  `5.825.509 / 478.347 = 12,17` lần. Vậy cùng một phần cứng có hai con số
  đúng: 33,6 lần so với mô hình chuẩn, 12,2 lần so với C tối ưu tay; cả hai
  đều trên mục tiêu 10 lần. Đây là tối ưu ở mức C; chưa thử viết hợp ngữ, và
  chưa thử cờ `-O3`.
- **Xung đột:** đặc tả mục 7 yêu cầu dùng *một* bản C duy nhất cho cả ba vai
  (mô hình chuẩn, scoreboard, bản phần mềm so tốc độ) để khỏi lệch nhau. Lựa
  chọn đó tốt cho việc kiểm chứng nhưng làm bản so tốc độ chậm hơn mức một kỹ
  sư phần mềm sẽ viết.
- **Cách ghi cho đúng:** luôn nêu đủ bốn thứ đi kèm con số: CPU nào và cấu
  hình nào (PicoRV32, RV32IM, nhân nhanh, dịch barrel), cờ biên dịch (`-O2`),
  bản C nào (mô hình chuẩn, không tối ưu tay), và khoảng đo gồm những gì (ghi
  thanh ghi và thăm dò `STATUS`; không gồm chép trọng số).
- **Bài học:** một tỉ số tăng tốc là phép chia của hai thứ; phải mô tả cả mẫu
  số lẫn tử số. Số đẹp mà giấu điều kiện đo thì không dùng được khi bị hỏi.
- **Nếu bị hỏi:** 33.6x against the unoptimised reference C at -O2 on
  PicoRV32, and 12.2x against a hand-tuned C version that I wrote and
  checked bit-exact. I quote both and say which baseline each one uses.

### L29 — Chạy được trên cloud, không build được trên máy Quân: tên file do công cụ sinh ra đổi theo phiên bản

- **Phát hiện bởi:** Claude trên máy Quân, khi chạy lại `make soc-test` để duyệt
  việc của phiên cloud. **Loại:** lỗi phụ thuộc phiên bản công cụ, nằm ở
  testbench, không phải ở RTL.
- **Hiện tượng:** trên cloud (Verilator 5.020) lệnh đạt. Trên máy Quân
  (Verilator 5.053) lệnh dừng ở bước biên dịch C++:

  ```
  tb_soc.cpp:28:10: fatal error: Vsoc_top_soc_ram__Wd.h: No such file or directory
  ```
- **Vì sao:** Verilator dịch mỗi module Verilog thành một lớp C++. Module
  `soc_ram` có tham số `WORD_ADDR_BITS` và được dùng hai lần với hai giá trị
  (13 cho CPU RAM, 14 cho tensor RAM), nên Verilator sinh **hai lớp** và tự đặt
  tên theo giá trị tham số. Quy tắc đặt tên đó không thuộc phần giao diện được
  cam kết, và đã đổi giữa hai phiên bản (xem bằng `ls build/soc/*.h`):

  | Bản Verilator | Lớp cho CPU RAM (13, trùng giá trị mặc định) | Lớp cho tensor RAM (14) |
  |---|---|---|
  | 5.020 (cloud) | `Vsoc_top_soc_ram__Wd` | `Vsoc_top_soc_ram__We` |
  | 5.053 (máy Quân) | `Vsoc_top_soc_ram` (không hậu tố) | `Vsoc_top_soc_ram__We` |

  Testbench cần hai file header này vì nó đọc và ghi thẳng mảng `mem` của RAM
  (nạp firmware, nạp ảnh, so vùng kết quả), và phiên cloud đã viết cứng hai
  tên file theo bản 5.020.
- **Xung đột:** testbench muốn "thò tay" vào bên trong thiết kế để nạp bộ nhớ
  cho nhanh (cách hợp lệ, đặc tả mục 4 cho phép). Nhưng càng thò sâu vào thứ
  công cụ tự sinh ra thì càng phụ thuộc vào chi tiết nội bộ của công cụ.
- **Lý thuyết:** một công cụ có hai loại "bề mặt". *Giao diện công khai* (tùy
  chọn dòng lệnh, lớp đỉnh `Vsoc_top`, các cổng) được giữ ổn định qua các
  phiên bản. *Chi tiết nội bộ* (tên lớp con, tên biến bên trong, thứ tự file)
  có thể đổi bất cứ lúc nào. Code dựa vào chi tiết nội bộ thì chỉ đúng với
  phiên bản đã thử. Nhật ký phiên cloud đã ghi sẵn ở mục "chưa kiểm": *chưa
  chạy bằng 5.053*. Dòng ghi chú đó chỉ đúng vào chỗ có lỗi.
- **Cách sửa:** trong `sim/soc/tb_soc.cpp`, thay hai dòng `#include` cứng bằng
  `#if __has_include("...")` cho cả ba tên có thể có. `__has_include` là phép
  hỏi của bộ tiền xử lý C++17: file có tồn tại thì mới include. Phần còn lại
  của testbench dùng `r->u_cpu_ram->mem[...]`, tức là đi qua **tên instance**
  (do mình đặt trong RTL), không nhắc tới tên lớp, nên không phải sửa.
  Kiểm: `make soc-test` đạt trên 5.053; cách sửa không đụng tới RTL. **Chưa
  kiểm:** bản sửa chưa được chạy lại trên 5.020.
- **Cách khác (chưa làm):** bỏ hẳn việc truy cập nội bộ, cho testbench nạp bộ
  nhớ qua hàm DPI-C hoặc `$readmemh`. Bền hơn nhưng phải thêm code vào RTL chỉ
  để phục vụ mô phỏng.
- **Bài học:** "chạy được trên máy tôi" chỉ là kết quả của **một** bộ phiên
  bản. Ghi phiên bản công cụ cạnh mỗi kết quả, và khi đổi máy thì chạy lại
  trước khi tin. Một dòng "chưa kiểm" trung thực có giá trị thật: nó chỉ đúng
  chỗ cần nhìn.
- **Nếu bị hỏi:** The SoC test bench built on Verilator 5.020 but not on
  5.053, because it included headers whose names Verilator derives from module
  parameters, and that naming changed. I made the includes conditional and
  kept all access through instance names, which are mine, not the tool's.

### L30 — Đổi trình biên dịch, một byte trọng số bị ghi đè: địa chỉ viết cứng trong phép tự thử

- **Phát hiện bởi:** Claude trên máy Quân, ngay sau khi sửa L29. **Loại:** lỗi
  thật trong firmware (giả định ngầm về kích thước), chỉ lộ ra khi đổi trình
  biên dịch.
- **Hiện tượng:** `make soc-test` build được nhưng FAIL:

  ```
  FAIL [cycle 17502965] image 0 region weights+biases: byte 3608 is 0x11, golden model 0xfe
  FAIL [cycle 38393735] image 1 region NNA logits: byte 5 is 0xeb, golden model 0xe0
  ```

  Một byte trong bảng trọng số ở tensor RAM sai, và đến ảnh thứ hai thì kết
  quả suy luận cũng sai theo. Trên cloud cùng mã nguồn này đạt.
- **Lần theo dấu vết (đáng học hơn cả cách sửa):**
  1. Giá trị sai là `0x11`. Tìm trong firmware xem ai ghi `0x11...`: phép tự
     thử CPU RAM ghi `0x11111111` vào địa chỉ `0x3800` và `0x22222222` vào
     `0x7800`.
  2. Nhưng `0x3800` là địa chỉ trong **CPU RAM**, còn byte sai nằm trong
     **tensor RAM**. Nối hai thứ lại: trọng số nằm trong ảnh firmware (ở CPU
     RAM) và được chép sang tensor RAM lúc khởi động, **sau** phép tự thử
     (dòng UART `T cram` in trước dòng `W copied`). Vậy nếu `0x3800` rơi vào
     bản gốc của bảng trọng số, bản chép sẽ mang theo byte hỏng.
  3. Kiểm bằng lệnh: `riscv64-unknown-elf-nm -n build/fw/firmware.elf` cho
     `mnist_params` bắt đầu ở `0x29E8`. Phép tính: `0x3800 − 0x29E8 = 0xE18 =
     3608`. Trùng đúng số byte trong thông báo FAIL.
  4. Vì sao trên cloud không hỏng: kích thước firmware khác nhau.

     | Máy | GCC RISC-V | Firmware | `0x3800` rơi vào |
     |---|---|---|---|
     | Cloud | 13.2 | 13.812 byte (hết ở `0x35F4`) | vùng trống phía trên ảnh firmware |
     | Máy Quân | 16.1 | 17.088 byte (hết ở `0x42C0`) | giữa bảng trọng số (`0x29E8` đến `0x3EEF`) |

     Cùng mã C, cùng cờ `-O2`, hai bản GCC sinh mã máy dài khác nhau 3.276
     byte (`17.088 − 13.812`). Nguyên nhân cụ thể của phần chênh chưa được
     phân tích.
- **Vì sao:** phép tự thử có chú thích "hai địa chỉ nằm giữa cuối ảnh firmware
  và vùng stack". Câu đó đúng với firmware 13,8 KB, nhưng **không có gì kiểm**
  nó. Khi firmware lớn lên, giả định sai mà không ai báo.
- **Xung đột:** phép thử muốn chứng minh nửa dưới và nửa trên của CPU RAM là
  hai vùng nhớ khác nhau (bit địa chỉ 14 được giải mã thật, lỗi tiêm T04). Để
  làm thế cần hai ô nhớ cách nhau đúng 16 KB. Nhưng firmware đã dài hơn 16 KB,
  nên **mọi** ô ở nửa dưới đều thuộc ảnh firmware: không còn ô trống nào ở đó
  để ghi thử.
- **Lý thuyết: bản đồ bộ nhớ là của linker, không phải của người viết C.**
  Người viết C không biết mã của mình sẽ dài bao nhiêu byte; chỉ linker biết,
  sau khi đã xếp xong mọi phần. Vì vậy mọi địa chỉ "vùng trống" phải lấy từ
  **ký hiệu của linker** (ví dụ `_bss_end`, `_stack_top`) và mọi giả định về
  kích thước phải thành một dòng `ASSERT` trong linker script, để nếu sai thì
  **build dừng** thay vì chương trình chạy sai.

  ```
  0x0000 +-------------------+
         | .text (mã)        |   dài bao nhiêu là do trình biên dịch
         | .rodata (trọng số)|
         | .bss              |
         +-------------------+ _bss_end   (GCC 16.1: 0x42C8)
         |   vùng trống      |
  0x77FC | _probe_hi         |   ô duy nhất phép thử được ghi
  0x7800 +-------------------+
         |  stack (2 KB)     |
  0x8000 +-------------------+ _stack_top
  ```
- **Cách sửa (3 file, không đụng RTL):**
  - `fw/link.ld`: thêm `_probe_hi = _stack_top - _stack_bytes - 4` (ô trống
    cuối cùng dưới vùng stack), `_probe_lo = _probe_hi - 0x4000`, và
    `ASSERT(_bss_end <= _probe_hi, ...)`.
  - `fw/main.c`: phép thử **chỉ ghi vào `_probe_hi`**. Ô `_probe_lo` (có thể
    nằm trong ảnh firmware) chỉ được đọc: nhớ giá trị cũ, ghi phần bù của nó
    vào `_probe_hi`, rồi kiểm ô thấp vẫn giữ giá trị cũ và ô cao đọc lại đúng.
    Nếu RAM làm mất bit địa chỉ 14, lần ghi vào ô cao sẽ làm ô thấp đổi giá
    trị, và phép thử thấy ngay.
  - `sim/soc/tb_soc.cpp`: dòng UART mong đợi đổi thành
    `T cram lo_kept=00000001 hi_ok=00000001`.
- **Hai bên cùng sửa một lỗi (cập nhật cùng ngày):** trong lúc Claude trên
  máy Quân sửa như trên, phiên cloud vẫn đang chạy, tự gặp đúng lỗi này khi
  thêm bản C tối ưu tay làm firmware lớn lên, và đẩy bản sửa của nó lên trước
  (commit `976f645`). Lệnh `git push` từ máy Quân bị từ chối, phải gộp. Hai
  bản sửa cùng ý tưởng (chỉ ghi ô cao, chỉ đọc ô thấp, thêm `ASSERT`); khác ở
  chỗ cloud dùng địa chỉ cố định `0x7000` và `0x3000` kèm
  `ASSERT(_bss_end <= 0x7000)`, còn bản trên máy Quân lấy địa chỉ từ ký hiệu
  linker. Bản gộp **giữ bản của cloud** cho `fw/main.c`, `fw/link.ld` và dòng
  UART mong đợi (`T cram same=00000001 hi_ok=00000001`), giữ bản sửa L29 của
  máy Quân cho các dòng `#include`. Sau khi gộp: `make soc-test` đạt, firmware
  20.052 byte, lỗi tiêm T04 vẫn `CAUGHT`. Bài học phụ: hai bên cùng làm việc
  trên một nhánh thì phải `git fetch` trước khi sửa, không chỉ trước khi push.
- **Hai lỗi nhỏ của chính Claude khi sửa** (ghi lại vì cũng đáng học):
  (1) viết `_probe_hi - 0x4000` trong C; GCC 16 từ chối với
  `-Werror=array-bounds` vì trừ con trỏ ra ngoài đối tượng là hành vi không
  xác định trong C. Sửa bằng cách để linker tính và xuất ký hiệu `_probe_lo`.
  (2) chèn code bằng script, chuỗi `'\n'` bị biến thành xuống dòng thật. Cả
  hai bị trình biên dịch chặn ở bước build, chưa kịp chạy sai.
- **Kiểm sau khi sửa:** `make soc-test` đạt với GCC 16.1 và Verilator 5.053;
  `python3 tools/soc_mutations.py --only T04` vẫn báo `CAUGHT`. Lưu ý: với
  firmware dài hơn 16 KB, lỗi T04 làm hỏng cả việc khởi động (mã ở nửa trên
  bị đọc nhầm sang nửa dưới), nên nó bị bắt từ những ký tự UART đầu tiên
  (`UART: unexpected byte 0x00` ở chu kỳ 6.876), trước khi tới phép thử
  `T cram`. Phép thử này chỉ còn là lưới bắt riêng khi firmware nhỏ hơn 16 KB.
  **Chưa kiểm:** bản sửa chưa được build lại bằng GCC 13.2.
- **Bài học:**
  1. Hằng số địa chỉ trong firmware là một giả định về kích thước. Hoặc lấy
     từ linker, hoặc có `ASSERT` canh.
  2. Phép tự thử có ghi bộ nhớ là một đoạn code nguy hiểm: nó có thể tự làm
     hỏng thứ nó đang chạy trên đó. Ưu tiên phép thử chỉ đọc, hoặc chỉ ghi vào
     vùng linker đã xác nhận là trống.
  3. Đổi trình biên dịch là một phép thử miễn phí. Lỗi này nằm sẵn trong mã:
     trên cloud firmware chỉ cần lớn thêm 524 byte (`0x3800 − 0x35F4`) là lộ.
  4. Con số đo cũng đổi theo trình biên dịch: bản C thuần cho ảnh số 0 tốn
     16.560.432 chu kỳ với GCC 16.1, khác con số trung bình 16.070.463 đo với
     GCC 13.2 trên cloud. Thêm một điều kiện phải ghi cạnh tỉ số tăng tốc
     (L28): **phiên bản trình biên dịch**.
- **Nếu bị hỏi:** A firmware self-test wrote to a hard-coded "free" address.
  With a newer GCC the image grew by 3 KB and that address landed inside the
  weight table, so one weight byte was corrupted before being copied to the
  tensor RAM. I traced it from the wrong byte value to the writer, confirmed
  the offset with `nm`, then moved the probe address into the linker script
  with an ASSERT and made the test read-only on the low word.

### L30 (bản ghi của phiên cloud) — Phép tự thử ghi đè lên trọng số khi firmware lớn lên

Phiên cloud gặp đúng lỗi L30 theo một đường khác (thêm bản C tối ưu tay làm
firmware lớn lên) và tự viết bài dưới đây, lúc đó đánh số là L29. Giữ nguyên
nội dung để so hai cách phát hiện cùng một lỗi; số bài đã đổi thành L30 cho
khớp với bài trên.


- **Phiên bản:** sau commit `5945310`, khi thêm `fw/mnist_fast.c`. **Phát hiện
  bởi:** testbench (`make soc-test`). **Loại:** lỗi của firmware tự thử.
- **Hiện tượng:** thêm bản C tối ưu tay (không đụng gì tới NNA) thì testbench
  báo `region weights+biases: byte 3700 is 0x11, golden model 0x09`, và logit
  của ảnh thứ hai lệch.
- **Vì sao sinh ra:** phép thử `T cram` (thêm ở L26) ghi `0x11111111` vào địa
  chỉ cố định `0x3800` của CPU RAM, lúc đó là vùng trống. Firmware lớn từ
  13.812 lên hơn 17.000 byte, vượt qua `0x3800` (= 14.336). Địa chỉ ấy giờ rơi
  vào bảng trọng số nằm trong ảnh firmware; phép thử ghi đè 4 byte, rồi
  firmware chép bảng đã hỏng sang tensor RAM.
- **Xung đột:** người viết phép thử chọn địa chỉ theo kích thước firmware *của
  hôm đó*. Không có gì buộc hai thứ đi cùng nhau, nên một thay đổi không liên
  quan (thêm code) làm hỏng dữ liệu.
- **Ví dụ bằng số:** byte `0x11` chính là một byte của `0x11111111`. Trọng số
  bắt đầu ở địa chỉ `0x3800 - 3700 = 10.636` trong ảnh firmware.
- **Vì sao bắt được:** testbench so cả vùng trọng số trong tensor RAM với file
  gốc sau *mỗi* ảnh, không chỉ so kết quả. Ảnh đầu vẫn ra đúng chữ số dù trọng
  số đã hỏng; nếu chỉ so chữ số thì lỗi này lọt.
- **Cách sửa:** phép thử không ghi vào nửa dưới nữa: đọc ô `0x3000`, ghi phần
  bù của nó vào `0x7000`, rồi kiểm ô `0x3000` không đổi. Thêm một `ASSERT`
  trong `fw/link.ld` để bước liên kết thất bại nếu firmware chạm tới `0x7000`.
- **Ca kiểm lại:** `make soc-test` PASS; lỗi tiêm T04 (RAM mất bit địa chỉ
  cao), lý do có phép thử này, vẫn bị bắt.
- **Bài học:** địa chỉ, kích thước, độ sâu viết cứng trong test là một giả
  định về phần còn lại của hệ thống; hoặc tính nó ra từ nguồn thật (ký hiệu
  của linker), hoặc đặt một phép kiểm làm build thất bại khi giả định hết đúng.
- **Nếu bị hỏi:** a self-test wrote to a fixed "free" address; the image grew
  over it and the test corrupted the weights. The memory compare caught it. I
  made the test non-destructive and added a link-time assertion.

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

### L31 — Thiếu công cụ trong PATH và phép kiểm báo PASS khi lệnh con hỏng

**Hiện tượng.** Lượt Codex ngày 2026-11-13 chạy `make check lint` bằng
WSL Ubuntu `bash -lc`: `riscv64-unknown-elf-nm: not found` nhưng ngay sau đó
in `PASS model-rv32: 0 undefined symbols`; lint dừng với
`make: verilator: Not a directory`, `Error 127`.

**Vì sao.** `printenv PATH` không có thư mục công cụ dưới
`/home/quanpham071204/tools/`. `ls` xác nhận có `tools/oss-cad-suite` và
`tools/riscv`, nhưng không có Verilator tại `/usr/bin` hay `/usr/local/bin`.
Đã xác định thiếu PATH; chưa kiểm tra executable và thư viện của các bản
cài này. Recipe `model-rv32` trong Makefile gán stdout của `nm` vào `undef`
nhưng không kiểm mã thoát của phép gán, rồi chỉ kiểm chuỗi có rỗng không.

**Xung đột.** Chuỗi rỗng do công cụ không chạy bị hiểu thành không có ký
hiệu thiếu. File build sẵn khiến bước biên dịch không chạy lại, nên thiếu
toolchain chưa bị phát hiện tại bước biên dịch.

**Lý thuyết.** stdout và exit status là hai kênh khác nhau. Không có dữ liệu
không chứng minh phép kiểm thành công. Môi trường shell không tương tác có
thể có PATH khác terminal thường dùng.

**Ví dụ.** Khi `nm` không tồn tại, shell báo lỗi và stdout rỗng; kiểm
`[ -n "$undef" ]` cho kết quả sai, nên nhánh PASS vẫn chạy dù chưa kiểm
được bất kỳ ký hiệu nào.

**Cách xử lý.** Đã dừng chuỗi nền và chưa sang M6. Bước sửa tiếp theo:
xác nhận executable ở bộ công cụ đã cài, nạp PATH cho riêng lượt chạy;
sửa recipe để thất bại ngay nếu `nm` thất bại; kiểm tình huống thiếu `nm`,
rồi chạy lại từ `make check lint`. Những bước sửa/chạy lại này **chưa làm**.
Không sửa RTL hoặc cài thêm phần mềm trong lượt chẩn đoán.

**Claude duyệt và sửa recipe (phiên cloud, cùng ngày).** Chẩn đoán của
Codex đúng: phép gán `undef="$(...)"` trả mã thoát của lệnh con nhưng
recipe cũ không dùng mã đó. Đã sửa `model-rv32` thành
`undef="$(...nm -u ...)" || { echo ERROR; exit 1; }` và dùng
`$(RISCV_PREFIX)nm` thay cho tên viết cứng. Đã kiểm trên cloud:
`make model-rv32` in PASS, mã 0; `make model-rv32 RISCV_PREFIX=no-such-tool-`
in `ERROR: no-such-tool-nm did not run`, make trả mã 2; `make check lint`
trả mã 0. **Chưa kiểm:** PATH trên máy Quân (cloud không đọc được máy đó),
nên bốn lệnh nền còn lại và M6 trên máy vẫn chưa chạy.

**Bài học.** Chỉ chấp nhận PASS sau khi công cụ thực sự chạy thành công;
ghi lại môi trường và không lấy kết quả lịch sử thay cho kiểm chứng mới.

### L32 — Tùy chọn và định dạng thống kê Yosys thay đổi theo phiên bản

**Hiện tượng.** `make soc-synth` trên Yosys 0.70+201 dừng ở `abc -fast`,
`Unknown option`, make mã 2. Sau khi bỏ `-fast`, Yosys chạy hết nhưng recipe
chưa in bảng cell vì đang tìm chuỗi cũ `Number of cells`.

**Vì sao.** Script được kiểm trên Yosys 0.33. Bản mới không còn tùy chọn
`-fast` trong `help abc`, và `stat` in số trước chữ `cells`.

**Xung đột.** RTL không đổi vẫn có thể bị công cụ từ chối. Lệnh tổng hợp
thành công cũng không đảm bảo bộ trích log lấy đúng dữ liệu.

**Lý thuyết.** ABC ánh xạ logic sang cổng; chiến lược tối ưu ảnh hưởng số
cổng. `check -assert` phát hiện cấu trúc bất hợp lệ, không thay cho chứng minh
tương đương hay kiểm timing theo thư viện công nghệ. `$scopeinfo` là siêu dữ
liệu tên phân cấp, không phải cổng silicon.

**Ví dụ.** Lượt mới `stat` đếm 20.919 cell, trong đó 11 `$scopeinfo` và 3
`$mem_v2`. Không được biến con số đó thành diện tích µm², cũng không kết luận
mạch nhanh hơn chỉ vì số cell nhỏ hơn 22.751 của lượt cũ.

**Cách sửa.** Đọc `yosys -Q -T -p 'help abc'`; dùng `abc` mặc định trong
`tools/soc_synth.ys`, giữ `check -assert`. Makefile trích từ `=== soc_top ===`
đến `End of script`. Chạy lại `make soc-synth`: mã 0, 0 vấn đề, bảng cell có
thật. Log trước/sau nằm ở `reports/m6/baseline/`. Chưa chạy script sửa trên
Yosys 0.33 trong lượt này; chưa kiểm tương đương netlist mới.

**Bài học.** Ghi cả phiên bản, lệnh và log; dừng tìm nguyên nhân khi lệnh hỏng,
không đổi số liệu cũ thành kết quả mới. Sửa tầng công cụ khi lỗi ở công cụ,
không sửa RTL để chữa một tùy chọn dòng lệnh.

### L33 — Có Docker client chưa có nghĩa là chạy được container trong WSL

**Hiện tượng.** Ban đầu `docker version` chỉ in Client Windows rồi báo
`The command 'docker' could not be found in this WSL 2 distro`. Chưa có
`/var/run/docker.sock`. Git Windows trong sandbox cũng lỗi
`UtilBindVsockAnyPort: socket failed 1`. Cài OpenLane Python trên host xong,
CLI lại lỗi `ModuleNotFoundError: No module named 'tkinter'`.

**Vì sao.** Client là bên gửi lệnh, engine mới tạo container. Docker Desktop
chưa cung cấp integration cho Ubuntu. Sandbox cũng hạn chế socket Windows
interop và Docker. CLI OpenLane trên host có phụ thuộc Tcl/Tk dù chạy headless.

**Xung đột.** `command -v docker`, `docker --version` hoặc `pip install`
thành công không chứng minh toàn bộ đường chạy RTL-to-GDS đã sẵn sàng.

**Lý thuyết.** Phải kiểm từng tầng: shell tìm executable → client kết nối
engine → image chứa công cụ → PDK cung cấp thư viện công nghệ → flow chạy.
Một lỗi môi trường ở tầng đầu không phải là lỗi của thiết kế số.

**Ví dụ.** Trước sửa chỉ thấy Client; sau khi Quân bật WSL integration,
`docker version` thấy cả Client Linux và Server 29.9.3. Số vi phạm DRC vẫn
chưa biết ở bước này, không được điền 0.

**Cách xử lý.** Git Windows và Docker được chạy ngoài sandbox sau cấp quyền;
Quân bật integration. Pip gặp DNS bị chặn trong sandbox nên tải lại ngoài
sandbox vào `/tmp/soc-m6-venv`. Thử `sudo -n apt-get install -y python3-tk`
không thực hiện được vì cần mật khẩu; không xin hay ghi mật khẩu. Chuyển sang
chạy image OpenLane chính thức trực tiếp qua `openlane/run_nna.sh`, dùng đủ
phụ thuộc đã có trong container. Image 2.3.10 được khóa bằng digest;
open_pdks là `0fe599b2afb6708d281543108caf8310912f54af`.

**Bài học.** Báo rõ tầng nào đã kiểm. Để công cụ trong image cố định giúp
giảm phụ thuộc host, nhưng vẫn cần ghi phiên bản PDK và kết quả chạy thật.

### L34 — Có GDS, DRC/LVS sạch nhưng chưa đạt M6

**Hiện tượng.** Lượt 01 có GDS và DRC/LVS bằng không, nhưng setup xấu nhất
−1,2162 ns; lượt 02 sửa được setup nhưng vẫn lỗi antenna/slew/cap.
Lệnh xem: `cat reports/m6/run-01/timing-summary.rpt reports/m6/run-02/manufacturability.rpt`.

**Vì sao.** Mỗi phép kiểm trả lời một câu hỏi khác nhau: hình học, kết nối,
thời điểm dữ liệu, hoặc độ an toàn điện. Tăng tốc đường dữ liệu bằng buffer
và cell lớn có thể tăng tải, diện tích và đổi tuyến dây.

**Xung đột.** Setup tốt hơn không đồng nghĩa mọi chỉ tiêu tốt hơn. Lượt 02
có 6 antenna net so với 3, 52 slew so với 41, cap vẫn 1. Diện tích cell tăng
63.674,8 → 79.177,2 µm²; lệnh: `cat reports/m6/run-0{1,2}/summary.json`.

**Lý thuyết.** Xem 7.21–7.23. Đường tới hạn có thể đổi khi tối ưu. Không
được đoán nó luôn là bộ nhân-cộng: báo cáo lượt 02 bắt đầu ở net
`u_engine.co[0]` và kết thúc tại cổng `mem_addr[31]`.

**Ví dụ.** `head -n 115 reports/m6/run-02/sta/max_ss_100C_1v60/max.rpt`
cho đường đó. `cat reports/m6/comparison.md` cho đủ các góc, kể cả góc xấu đi.

**Cách sửa.** Lượt 03 giữ nguyên RTL và timing, chỉ tăng nhóm margin sửa
slew/cap; lý do trước khi chạy nằm trong `openlane/EXPERIMENTS.md`. Kết quả hậu routing 03: slew 52→26, cap vẫn 1, antenna 6/6→9/11
net/pin; lệnh `cat reports/m6/run-03/summary.json`. Không mở lượt mới theo
yêu cầu Quân chừa quota; nguyên tắc là chờ đủ RC/STA mới đánh giá hiệu quả.

**Bài học.** Kết luận theo từng phép kiểm; chỉ tuyên bố toàn bộ đạt khi
đủ bằng chứng. Không đổi mục tiêu clock hoặc bỏ góc xấu để làm đẹp báo cáo.

### L35 — Khóa metric sai và flow thất bại không có thư mục final

**Hiện tượng.** Collector cũ đọc khóa `timing__max_slew_vio__count` nên ra
`null`; khóa thật là `design__max_slew_violation__count`. Lượt 02 kết thúc
mã container 2 (`docker wait b6d7ee2b39ca`), không có `final/metrics.json`;
lệnh thu thông thường báo `FileNotFoundError`. `error.log` rỗng dù flow thất bại.

**Vì sao.** Tên metric phụ thuộc giao diện công cụ. Flow đã chạy đến báo
manufacturability nhưng không xuất final khi checker cuối còn lỗi. Log của
lệnh bao ngoài phiên cũ không đủ để thay cho trạng thái bên trong container.

**Xung đột.** Tự thay null bằng 0 sẽ tạo PASS giả. Không có final cũng không
có nghĩa mọi bước trước đó chưa chạy; cần giữ nguồn gốc chính xác của chúng.

**Lý thuyết.** Tách ba trạng thái: PASS (có số và đạt), FAIL (có số và vi
phạm), không biết (thiếu số hoặc mã thoát). Exit status là kênh riêng với
nội dung báo cáo. Exit 0 chưa đủ cho signoff; exit khác 0 cần điều tra.

**Ví dụ.** `cat reports/m6/run-02/summary.json` ghi nguồn là
`76-misc-reportmanufacturability/state_out.json`, final absent, exit 2.
Không tạo một thư mục final giả. Run-01 vẫn giữ mã wrapper 127 do phiên trước
đã ghi; mã container gốc và nguyên nhân 127 chưa biết.

**Cách sửa.** Collector đọc khóa đúng, giữ metric thiếu trong danh sách riêng,
cho phép bỏ mã thoát để lưu null, và chỉ đọc state thay final khi người gọi
chỉ định `--state`. Lệnh tái hiện đầy đủ ở `openlane/README.md`.
Kiểm hồi quy: `python3 openlane/test_collect_reports.py` đạt (một test với
các tình huống sạch, có vi phạm, thiếu metric, thiếu exit status).

**Bài học.** Không chữa thiếu bằng chứng bằng giá trị mặc định. Luôn lưu
đường dẫn nguồn và phân biệt GDS trung gian với flow xuất final thành công.

### L36 — Hai bước repair dùng hai bộ margin khác nhau

**Hiện tượng.** Lượt 03 đặt `DESIGN_REPAIR_MAX_SLEW_PCT=40` nhưng hậu routing
vẫn còn slew. Lệnh đọc: `cat reports/m6/run-03/summary.json`.

**Vì sao.** Trong OpenLane 2.3.10, `repair_design.tcl` dùng
`DESIGN_REPAIR_*`, còn `repair_design_postgrt.tcl` dùng
`GRT_DESIGN_REPAIR_*`. Lượt 03 chưa đặt nhóm sau, nên nó giữ margin 10%.
Lệnh kiểm: `python3 -c "import json; c=json.load(open('reports/m6/run-03/resolved.json')); print({k:v for k,v in c.items() if k.startswith('GRT_DESIGN_REPAIR')})"`.

**Xung đột.** Tên gần giống nhau dễ làm người đọc tưởng đã tăng dự phòng
ở mọi bước. Placement ước lượng dây; global routing biết tuyến dây rõ hơn.
Sửa một giai đoạn không đảm bảo giai đoạn sau dùng cùng mục tiêu.

**Lý thuyết.** Cấu hình đầu vào ngắn chỉ nêu giá trị ghi đè; resolved config
mới cho biết cả mặc định. Đọc script của đúng phiên bản để biết biến được
sử dụng ở đâu. Các metric trong state có thể được kế thừa từ bước trước:
không coi mọi state_out là một lần đo STA mới.

**Ví dụ.** Run-03 đo STA trước detailed routing có 3 slew, sau trích RC có
26; đọc `44-openroad-stamidpnr-3/state_out.json` và `56-openroad-stapostpnr/summary.rpt`
trong `openlane/nna/runs/m6-50mhz-03/`. Không lấy số trước routing thay số cuối.

**Cách sửa.** Lượt 04 chỉ đổi `GRT_DESIGN_REPAIR_MAX_SLEW_PCT` và
`GRT_DESIGN_REPAIR_MAX_CAP_PCT` từ 10 lên 40; giữ margin placement và các
nhóm khác. Lệnh: `bash openlane/run_nna.sh --run-tag m6-50mhz-04`.
Kết quả 04: slew 31, cap 1, antenna 13 net/15 pin, setup/hold vẫn qua.
Lệnh `cat reports/m6/run-04/summary.json`; tăng margin chưa giải quyết được.

**Bài học.** Xác minh tên biến, mặc định và bước tiêu thụ biến trước khi
quy kết một thuật toán không sửa được lỗi. Không nới giới hạn signoff.

### L37 — "Xong rồi" mà đĩa không đổi; và 12 vi phạm thật ra là 4 dây

- **Phát hiện bởi:** Claude khi duyệt M6 lúc 17:27 ngày 2026-11-13. **Loại:**
  một lỗi quy trình (báo xong không có bằng chứng) và một bài học đọc báo cáo.
- **Hiện tượng 1:** Quân báo Gemini đã làm xong phần tiếp quản M6. Trên đĩa:

  ```
  find . -newermt "2026-11-13 16:22" -type f -not -path "./.git/*" -not -path "*/runs/*"
  ./SoC/reports/m6/openlane-05.exit
  ./SoC/reports/m6/openlane-05.log
  ```

  Từ lúc Gemini khởi động (16:24, theo `ps -o lstart`) chỉ có hai file đổi,
  và cả hai do container OpenLane mà Codex khởi động trước đó ghi. Không có
  commit, không có lượt 06, `reports/m6/run-05/` chỉ có `input-config.json`.
- **Vì sao phải kiểm kiểu này:** một AI (hay một người) nói "xong" là một lời
  khẳng định, chưa phải bằng chứng. Bằng chứng là thứ đổi trên đĩa: file mới,
  commit, log có giờ. Kiểm ba thứ theo thứ tự rẻ dần: `git status` và
  `git log` (có commit không), `find -newermt` (có file nào đổi sau giờ bắt
  đầu không), `docker ps` và `ps` (có gì còn chạy không). Mất chưa tới một
  phút và trả lời được câu "thật ra đã làm gì".
- **Xử lý:** Claude tự thu lượt 05 và duyệt phần Codex để lại chưa commit
  (lượt 04, 05, bài L36). Không ghi nhận việc gì cho Gemini ở mốc này.
- **Hiện tượng 2 (đọc báo cáo):** metric ghi "12 vi phạm slew". Mở báo cáo gốc
  `56-openroad-stapostpnr/max_ss_100C_1v60/checks.rpt` của lượt 05:

  ```
  Pin            Limit      Slew       Slack
  _05827_/D      0.750000   1.120509   -0.370509 (VIOLATED)
  max_cap49/A    0.750000   1.120509   -0.370509 (VIOLATED)
  _05822_/Y      0.750000   1.120508   -0.370508 (VIOLATED)
  _06180_/Y      0.750000   0.839128   -0.089128 (VIOLATED)
  ...
  fanout540/A    0.750000   0.769841   -0.019841 (VIOLATED)
  ```

  Mười hai dòng nhưng giá trị slew đi theo từng nhóm ba dòng giống nhau:
  1,1205; 0,8391; 0,7774; 0,7698 ns. Mỗi nhóm là **một dây** (net): một chân
  ra lái (`/Y`) và các chân vào nó nối tới (`/A`, `/B`, `/D`). Công cụ đếm
  theo **chân**, nên một dây chậm thành ba vi phạm. Thực chất có **4 dây**
  vượt giới hạn 0,75 ns: một dây vượt rõ (1,12 ns, gấp 1,5 lần giới hạn), ba
  dây còn lại vượt dưới 12% (`0,839 / 0,75 = 1,12`).
- **Lý thuyết ngắn:** *slew* (thời gian chuyển mức) là thời gian tín hiệu đi
  từ mức thấp lên mức cao. Cổng lái yếu kéo một dây dài hoặc nhiều tải thì
  cạnh xung bị "nằm nghiêng". Giới hạn slew có hai lý do: mô hình trễ trong
  thư viện chỉ được đo tới một slew nhất định (vượt ra ngoài thì con số trễ
  STA tính ra kém tin cậy), và cạnh chậm làm cổng nhận dẫn dòng ngắn mạch lâu
  hơn. Vì vậy slew vi phạm **làm yếu chính kết quả timing**: slack +2,83 ns
  của lượt 05 được tính với 4 dây nằm ngoài vùng thư viện mô tả tốt.

  ```
  cạnh nhanh (đạt)          cạnh chậm (vi phạm)
        ______                      ______
       |                          /
       |                        /
  _____|                 _____/
       <->  0,2 ns            <----->  1,12 ns  (giới hạn 0,75 ns)
  ```
- **Ba chi tiết khác đọc được từ báo cáo gốc, không có trong bảng tóm tắt:**
  1. Vi phạm cap duy nhất nằm ở `clkbuf_0_clk/X`, bộ đệm gốc của cây clock:
     0,2292 pF trên giới hạn 0,2 pF (vượt 15%). Nó không đổi qua bốn lượt vì
     chưa lượt nào đụng tới tham số của cây clock.
  2. Sáu dây antenna có tỉ số vượt từ 1,06 đến 3,10 lần; dây nặng nhất
     (`net152`, 3,10 lần) nối ra một cổng ra của khối.
  3. Đường setup xấu nhất **không phải đường giữa hai flip-flop** mà là đường
     từ flip-flop ra cổng `mem_addr[30]`. Slack của nó phụ thuộc giả định
     "bên ngoài cần 4 ns" (`IO_DELAY_CONSTRAINT` 20% của 20 ns), một con số
     mặc định của OpenLane chứ chưa phải yêu cầu thật của SoC. Kiểm:
     `sed -n 7,8p .../max.rpt` và dòng `output external delay -4.000000`.
     Đây là điều phải nói kèm khi báo "đạt 50 MHz": ước lượng 58,2 MHz
     (`1000 / (20 − 2,8275)`) là theo ràng buộc I/O mặc định đó.
- **Bài học:**
  1. Duyệt bắt đầu bằng câu "đĩa đã đổi gì", không bắt đầu bằng bản báo cáo.
  2. Một con số đếm vi phạm chưa nói lên mức độ. Mở báo cáo gốc để biết bao
     nhiêu đối tượng thật, vượt bao nhiêu phần trăm, nằm ở đâu.
  3. Slack "đạt" chỉ có nghĩa trong bộ ràng buộc đã dùng; phải biết đường tới
     hạn là đường trong khối hay đường qua cổng vào ra.
- **Hướng cho lượt 06 (chưa làm):** mỗi lượt một nhóm. (a) Cây clock: tham số
  CTS để chia tải bộ đệm gốc, nhắm vi phạm cap. (b) Antenna: bật chèn diode ở
  cổng và tăng số vòng sửa. (c) Bốn dây slew: xem từng cell lái, cân nhắc cấm
  thêm loại cell lái yếu như đã làm ở lượt 05. Không nới giới hạn của bộ
  kiểm, không bỏ góc.
- **Nếu bị hỏi:** The flow closed setup and hold at 50 MHz in all nine
  corners with clean DRC and LVS, but I do not call it signed off: four nets
  exceed the slew limit, the clock root buffer exceeds its capacitance limit
  by 15%, and six nets have antenna violations. I also checked that the
  worst path is an I/O path under a default 20% output delay, so the Fmax
  estimate depends on that assumption.

### L38 — Ba lượt, ba giả thuyết: hai đúng, một sai; và "số đếm tăng" không có nghĩa là xấu đi

- **Bối cảnh:** sau lượt 05 còn ba loại vi phạm (L37). Claude chạy lượt 06,
  07, 08, mỗi lượt **một** thay đổi kèm **một dự đoán viết ra trước khi
  chạy** trong `openlane/EXPERIMENTS.md`.
- **Vì sao viết dự đoán trước:** nếu chỉ đổi tham số rồi nhìn kết quả, mọi kết
  quả đều "giải thích được" sau đó, và mình không học được gì về công cụ. Viết
  trước "tôi đổi X vì bằng chứng Y, tôi chờ Z thay đổi" thì kết quả hoặc xác
  nhận hoặc bác bỏ một điều cụ thể. Đây là cách làm thí nghiệm, áp vào việc
  chỉnh công cụ.

  | Lượt | Bằng chứng trước khi chạy | Dự đoán | Kết quả |
  |---|---|---|---|
  | 06 | Log CTS lượt 05: `Using max wire length 6335um` (không dây clock nào bị chia); vi phạm cap nằm ở bộ đệm gốc cây clock | Đặt giới hạn 200 µm thì công cụ chèn bộ đệm vào dây gốc, cap hết vi phạm | **Đúng.** Log ghi `Inserted 5 buffers in 2 nets`; cap bằng 0 ở cả 9 góc |
  | 07 | Netlist lượt 06: 3 trong 4 cell lái dây chậm là `nor4b_1`; mẫu `nor4_*` của lượt 05 không khớp họ `nor4b` | Cấm `nor4b_*` thì ba dây đó hết vi phạm | **Đúng.** Dây 1,08 ns biến mất; xấu nhất còn 0,783 ns |
  | 08 | Vi phạm còn lại chỉ có ở góc dây dẫn `max`; các bước sửa tối ưu theo `DEFAULT_CORNER` là góc `nom` | Cho các bước sửa nhìn góc `max` thì chúng sửa nốt | **Sai.** Slew tăng lên 30 chân, xấu nhất 0,874 ns, và quay lại cả ba góc chậm |

- **Bài học từ lượt 08 (giả thuyết sai):** lập luận nghe hợp lý nhưng công cụ
  không hoạt động như mình tưởng. Chưa rõ vì sao; một manh mối đo được ở lượt
  07: cả 21 chân vi phạm đều nằm ở góc `max_ss` (dây dẫn xấu nhất); ở góc
  `nom_ss` thì sau đi dây vẫn là 0. Bước phân tích timing giữa chừng
  (`44-openroad-stamidpnr-3`) chỉ tính góc mặc định `nom_ss`, nên nó báo 0
  là đúng với góc nó xét, và nó **không hề nhìn góc `max`**. Vậy số liệu lượt
  07 chỉ cho thấy các bước sửa không được kiểm ở góc dây dẫn xấu nhất; nó
  **chưa** chứng minh ước lượng trước đi dây thấp hơn thực tế. Bằng chứng
  cho điều đó đến ở lượt 10: cùng góc `nom_ss`, một dây không bị liệt kê
  trước đi dây (giới hạn 0,60 ns) nhưng sau trích thông số dây là 0,7775 ns
  (`python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-10`). Nhiều
  dây vi phạm còn có thêm diode antenna được chèn **sau** bước sửa. Đổi góc
  mặc định không chữa được khoảng lệch đó. Một giả thuyết sai được ghi lại
  vẫn có ích: nó loại một hướng và chỉ sang hướng khác.
- **"Số đếm tăng" khác "xấu đi":** từ lượt 06 sang 07, số chân vi phạm tăng
  từ 12 lên 21. Nhìn bảng tóm tắt thì tưởng tệ hơn. Mở `checks.rpt`:

  | | Lượt 06 | Lượt 07 |
  |---|---|---|
  | Số chân vi phạm | 12 | 21 |
  | Số dây | 4 | 4 |
  | Vượt giới hạn nhiều nhất | 44% (1,0816 / 0,75) | 4,4% (0,7830 / 0,75) |
  | Số góc có vi phạm | 3 | 1 |

  Dây mới ở lượt 07 có nhiều tải hơn (các bộ đệm `fanout…` và diode
  `ANTENNA_…`), mỗi tải là một chân, nên một dây đóng góp tới 9 dòng. Mức độ
  thì giảm mười lần. Muốn so hai lượt phải so **giá trị xấu nhất** và **số
  góc**, không so số dòng.
- **Cái giá của từng bước** (không có bước nào miễn phí):
  - Lượt 06: hết cap, nhưng setup giảm 0,99 ns (`2,8275 − 1,8408`) và antenna
    tăng từ 6 lên 9 dây.
  - Lượt 07: hết dây slew nặng, nhưng hold giảm từ +0,106 xuống +0,088 ns.
    Vẫn dương, nhưng hold là thứ **không sửa được bằng cách hạ tần số**, nên
    phải theo dõi.
- **Vì sao flow thoát mã 2 (đã xác minh, trước đó là suy đoán):**
  `grep -n -A14 "deferred" reports/m6/openlane-05.log` cho thấy OpenLane gom
  các lỗi "hoãn lại" và báo ở cuối: `Max Slew violations` và `Max Cap
  violations`. "Hoãn lại" nghĩa là flow vẫn chạy hết để tạo đủ báo cáo rồi
  mới báo lỗi, nên có GDS mà không có thư mục `final/`. Từ lượt 06 chỉ còn
  `Max Slew`. Antenna chỉ bị ghi "Failed" trong báo cáo khả năng chế tạo.
- **Trạng thái sau ba lượt:** bản tốt nhất là lượt 07. Còn lại: 4 dây slew sát
  ngưỡng ở một góc, 5 dây antenna (xấu nhất 1,65 lần). Hướng kế tiếp, chưa
  làm: ép chặt giới hạn slew **chỉ trong lúc đặt và đi dây** (file ràng buộc
  riêng cho giai đoạn này qua `PNR_SDC_FILE`, ví dụ 0,6 ns) trong khi bước
  kiểm cuối vẫn dùng 0,75 ns. Đây là cách làm quen thuộc: thiết kế chặt hơn
  yêu cầu để bù phần ước lượng thiếu. Khác với "nới giới hạn của bộ kiểm",
  việc này không che lỗi vì bước kiểm cuối không đổi.
- **Nếu bị hỏi:** I closed the max-capacitance violation by limiting clock
  wire length, and removed the worst slew violator by excluding a weak cell
  family I found in the netlist. A third change, switching the optimisation
  corner, made things worse and I reverted it. Each run changed one thing and
  had a written prediction, so I know which changes actually worked.

### L39 — Giới hạn lúc tối ưu và giới hạn lúc kiểm cuối phải được tách thật

- **Hiện tượng:** lượt 09 đặt `PNR_SDC_FILE` để tối ưu slew theo 0,60 ns,
  tưởng kiểm cuối vẫn là 0,75 ns. Nhưng `checks.rpt` cuối in `Limit 0.600000`.
  Số 43 vi phạm vì vậy không so trực tiếp được với các lượt dùng 0,75 ns.
- **Nguyên nhân:** khi chỉ đặt file PNR, flow dùng luôn nó ở bước kiểm cuối.
  Ý định trong ghi chú không thay thế cấu hình mà công cụ thật sự đã đọc.
- **Xung đột:** muốn tối ưu chặt để dự phòng sai số dây, nhưng vẫn phải đánh
  giá các lượt trên cùng một yêu cầu cuối.
- **Lý thuyết:** SDC chứa ràng buộc thiết kế. Ép mục tiêu nội bộ chặt hơn có
  thể làm công cụ thêm bộ đệm; đó không phải thay đổi tiêu chí chấp nhận.
- **Ví dụ:** một cạnh 0,70 ns vi phạm mục tiêu nội bộ 0,60 ns, nhưng đạt yêu
  cầu 0,75 ns. Trộn hai mức khiến bảng so sánh hiểu sai kết quả.
- **Cách sửa:** từ lượt 10 đặt cả `PNR_SDC_FILE` và `SIGNOFF_SDC_FILE`, lưu
  bản sao hai file cùng kết quả. Kiểm lại `checks.rpt` in 0,75 ns và
  `resolved.json` trỏ đúng hai file. Lượt 11a ép PNR xuống 0,50 ns nhưng giữ
  signoff 0,75 ns; slew về 0, đổi lại setup giảm còn +0,6543 ns.
- **Bài học:** so sánh cần cùng thước đo; kiểm file ràng buộc thực tế và đơn
  vị, không chỉ nhìn số lỗi. Nguồn: `reports/m6/run-09/`, `run-10/`,
  `run-11a/` và nhật ký `openlane/EXPERIMENTS.md` của Claude.

### L40 — Mã thoát 0 chưa có nghĩa là đạt mọi tiêu chí

- **Hiện tượng:** lượt 11a có `final/` và mã thoát 0, nhưng còn antenna
  4 dây/6 chân; dây xấu nhất có tỉ số 3,04 lần giới hạn. Collector đúng khi
  ghi `signoff_metrics_clean: false`.
- **Nguyên nhân:** trong cấu hình đang dùng, antenna được báo trong bản
  manufacturability nhưng không trở thành lỗi dừng flow. Tương tự, script
  phân tích mới ban đầu chỉ kiểm một phần metric và các dòng nó phân tích
  được; thiếu báo cáo một góc có thể bị hiểu thành không có lỗi.
- **Xung đột:** chương trình kết thúc bình thường khác với thiết kế thỏa
  mọi tiêu chí. Càng tự động hóa càng phải giữ rõ ranh giới này.
- **Lý thuyết:** bộ kiểm phải từ chối kết luận đạt khi thiếu bằng chứng.
  Mã thoát, số lỗi tổng, số lỗi từng góc và báo cáo chi tiết là các lớp kiểm
  bổ sung cho nhau. Không suy `không thấy dòng lỗi` thành `đã kiểm và sạch`.
- **Ví dụ:** nếu một góc bị mất `checks.rpt`, danh sách dây lỗi có thể rỗng;
  chỉ khi biết đủ các góc trong `resolved.json` mới phát hiện được thiếu sót.
- **Cách sửa:** Codex bổ sung vào `analyze_run.py` việc kiểm tất cả metric,
  đủ góc cấu hình, báo cáo có dòng tổng kết, slack không âm và mã thoát đã
  biết bằng 0. Tùy chọn đổi ngưỡng chỉ dùng chẩn đoán, không chứng nhận sạch.
  `run_variant.sh` dừng khi thu báo cáo thất bại. Kiểm hồi quy có cả trường
  hợp thiếu dữ liệu, dữ liệu mâu thuẫn và mã thoát lỗi; lệnh:
  `python3 openlane/test_analyze_run.py`.
- **Bài học:** chỉ ghi PASS khi có đủ bằng chứng cho mọi tiêu chí; một số
  đẹp không thay thế kết luận cả lượt. Khi sửa script, ca thử metric null
  từng gây lỗi tính `min`; đã bỏ giá trị thiếu khỏi phép tính và vẫn báo
  thiếu bằng chứng, không đổi null thành 0.
- **Gặp lại ở Level 2, lượt 03 của cả SoC (2026-11-14): "deferred
  error".** Lượt 01 và 02 dừng giữa chừng (bước 52, bước 59), nên ai cũng
  thấy là hỏng. Lượt 03 chạy đủ 71 bước, từ 13:43 tới 15:06, có LVS đạt và
  KLayout DRC 0, rồi mới thoát với "deferred errors". OpenLane 2 cho một số
  bước kiểm ghi lỗi mà không dừng ngay, để các bước sau vẫn chạy và sinh đủ
  báo cáo; cuối flow nó gom các lỗi đó lại và báo thất bại. Bản
  `reports/m6-l2/soc-03/manufacturability.rpt` ghi: antenna thất bại (16
  chân, 15 dây), LVS đạt, DRC thất bại (KLayout 0, Magic 4.363). Bảng timing
  ghi thêm hold −2,446 ns. Vậy câu hỏi "flow dừng ở bước nào" chỉ cho biết
  lỗi làm gãy flow; lỗi đã bị hoãn thì chỉ hiện ở báo cáo. Đọc
  `manufacturability.rpt` và bảng tổng kết timing của mọi lượt, kể cả lượt
  chạy tới cuối. Lượt 04 cho thêm một ví dụ: `EXPERIMENTS.md` ghi flow
  thoát với deferred error chỉ cho max slew và max cap, nhưng
  `manufacturability.rpt` vẫn ghi antenna thất bại (64 chân, 62 dây). Vậy
  ngay cả danh sách deferred error cũng chưa phải toàn bộ lỗi.

### L41 — Không sửa file shell khi chính nó đang chạy

- **Hiện tượng:** lượt 12 chạy xong OpenLane và có thư mục `final/`, nhưng
  Bash báo lỗi cú pháp ở phần thu báo cáo. Không có file lưu mã thoát gốc.
- **Nguyên nhân:** Codex đã sửa `run_variant.sh` trong khi tiến trình Bash
  đang chờ Docker. Bash có thể đọc tiếp file sau khi lệnh con kết thúc;
  nội dung đổi giữa chừng khiến vị trí đọc không còn khớp. File hiện tại
  vẫn qua `bash -n`, nhưng điều đó không cứu được tiến trình đang đọc bản
  cũ và mới lẫn nhau.
- **Xung đột:** sửa công cụ để an toàn hơn, nhưng áp dụng sửa ngay lên nguồn
  mà một tiến trình sống đang sử dụng lại làm mất bằng chứng mã thoát.
- **Lý thuyết:** tiến trình shell không bảo đảm chụp nguyên file đầu vào
  ngay lúc khởi động. Mã nguồn đang chạy cũng là tài nguyên cần giữ ổn định.
- **Ví dụ:** log OpenLane in `Flow complete`, wrapper trả 2. Không được lấy
  2 làm mã OpenLane, cũng không được đoán 0 từ dòng thông báo thành công.
- **Cách xử lý:** giữ nguyên run-12, thu báo cáo trực tiếp từ `final/`, bỏ
  `--command-exit-code` để lưu null; ghi riêng mã wrapper 2 và lỗi trong
  `reports/m6/openlane-12-wrapper-error.txt`. Lượt 13 chạy script đã kiểm
  xong và giữ nguyên file trong suốt quá trình. Không chạy lại lượt 12 chỉ
  để thay mã không biết bằng một con số đẹp.
- **Bài học:** hoàn thiện và kiểm runner trước khi khởi chạy; mọi bản sửa
  tiếp theo áp dụng sau khi tiến trình cũ kết thúc, hoặc chạy bản snapshot
  riêng. Giữ riêng kết quả thiết kế, lỗi điều phối và phần bằng chứng bị mất.

### L42 — Flow hoàn tất nhưng phiên giám sát mất trước khi lưu mã thoát

**Hiện tượng.** Khi tiếp quản lượt 13, `flow.log` có `Flow complete` và
`final/metrics.json` đầy đủ, nhưng console log dừng ở extraction, không có
`openlane-13.exit`; container dùng `--rm` đã mất.

**Nguyên nhân.** Có bằng chứng flow hoàn tất, nhưng không còn bằng chứng
mã thoát của lệnh gốc. Chưa xác minh chính xác vì sao wrapper không lưu mã;
không quy lỗi này cho thiết kế hay suy mã 0 từ thư mục final.

**Xung đột.** Cần chốt báo cáo, nhưng chạy lại để lấy mã sẽ tạo một thí
nghiệm khác và trái yêu cầu không mở lượt mới của Quân.

**Lý thuyết.** Tiến trình con có thể tiếp tục khi phiên giám sát mất;
kết quả trên đĩa và mã thoát là hai bằng chứng riêng. Container `--rm`
không giữ trạng thái sau khi thoát.

**Ví dụ.** Lượt 13 vẫn còn antenna 2 dây/2 chân, dù setup +0,5667 ns,
hold +0,0464 ns, slew/cap và DRC/LVS đều qua. Kết luận vật lý FAIL
không phụ thuộc việc mã thoát chưa biết.

**Cách xử lý.** Thu từ final bằng collector không truyền mã thoát, giữ
`command_exit_code: null`; analyzer `--check` trả 1 vì antenna và mã chưa
biết. Không sửa log/điền 0, không chạy lượt 14. Nếu chạy các việc dài sau
này, cần giám sát bền qua bàn giao và lưu mã thoát ngay sau lệnh gốc.

**Bài học.** Tách PASS từng tiêu chí, FAIL vật lý và thông tin chưa biết.
Lượt 13 giảm antenna từ 3 xuống 2 với giá diện tích tăng; chưa đóng M6.

### L43 — Chèn diode sớm hơn cần đo lại cả antenna lẫn timing

**Hiện tượng.** Lượt 13 sạch timing/slew/cap/DRC/LVS nhưng còn antenna 2/2.
Quân yêu cầu thử lượt 14 và đo lại.

**Nguyên nhân/giả thuyết.** Diode bảo vệ theo ngưỡng 200 µm có thể bỏ sót
nhánh ngắn nhưng tỉ số kim loại/cổng lớn. Lượt 13 đã đạt zero trong vòng
repair thứ 4/8 rồi xuất hiện lại sau reroute; tăng số vòng không chắc chữa.

**Xung đột.** Thêm diode bảo vệ nhiều nhánh hơn cũng tăng tải và đổi đường
dây, có thể làm slew/cap hoặc setup/hold xấu đi.

**Lý thuyết.** Antenna được kiểm theo từng lớp và từng nhánh tới gate;
một diode trên net không tự bảo đảm mọi nhánh được bảo vệ ở mọi lớp.
Thay đổi hình học routing phải được kiểm lại hậu routing và extraction.

**Ví dụ.** Chỉ đổi ngưỡng 200→150 µm, giữ PNR 0,50 ns/signoff 0,75 ns,
50 MHz, đủ 9 góc. Kết quả: PASS, setup +0.3638 ns, hold +0.0455 ns,
slew/cap 0/0, antenna 0/0, cell 91874.4 µm².

**Cách xử lý.** Lưu nguyên input/SDC, mã flow 0, báo cáo từng góc và
analysis.txt. Chọn cấu hình 14 làm mặc định sau khi flow và analyzer cùng qua. Không đổi checker để biến FAIL thành PASS.

**Bài học.** Kết luận theo số đo cuối; giả thuyết không phải lời hứa hội tụ.
Wrapper tách phiên giúp lưu mã thật; M6 toàn bộ vẫn cần các phần còn lại.

### L44 — Công suất mặc định không phải công suất của bài toán

- **Phát hiện bởi:** Codex khi làm T033. **Loại:** hiểu sai ý nghĩa một con
  số do công cụ in ra.

**Hiện tượng.** Sau lượt 14, OpenLane đã in sẵn một con số công suất, dù
chưa ai cho mạch chạy ảnh MNIST nào.

**Vì sao.** Công suất động phụ thuộc vào số lần mỗi tín hiệu đổi mức. Khi
không được cho biết, công cụ STA tự giả định một tỉ lệ đổi mức chung cho
mọi tín hiệu. Con số in ra là của giả định đó, không phải của một lượt suy
luận.

**Xung đột.** Tiêu chí 9 của đặc tả đòi "ước lượng công suất từ hoạt động
của một lượt suy luận MNIST". Lấy con số có sẵn thì nhanh nhưng không đáp
ứng đúng câu chữ, và người đọc sẽ hiểu nhầm nó là công suất của bài toán.

**Lý thuyết.** Mỗi lần một dây đổi mức, điện dung của nó được nạp hoặc xả,
tiêu một lượng năng lượng tỉ lệ với điện dung và bình phương điện áp. Dây
đổi mức nhiều thì tốn nhiều; dây đứng yên gần như không tốn. File SAIF ghi
lại, cho từng tín hiệu trong một lượt mô phỏng, thời gian ở mức 0, ở mức 1
và số lần đổi mức. Chi tiết ở mục 7.26.

**Ví dụ bằng số.** Cùng netlist lượt 14, cùng góc tt/25°C/1,8 V, cùng 50
MHz: hoạt động mặc định cho 3,137402 mW; hoạt động của một ảnh thật cho
4,091753 mW. Lệch 0,954351 mW, tức con số mặc định thấp hơn 23,3%. Phần
switching lệch nhiều nhất: 0,898 mW so với 1,548 mW.

**Cách xử lý.** Mô phỏng netlist sau đặt dây chạy ảnh số 0, so cả ba lớp
và logits với mô hình C (khớp), ghi SAIF trong cửa sổ 375.560 chu kỳ, rồi
cho OpenSTA đọc SAIF cùng SPEF và SDC (`bash openlane/run_power.sh`). Kiểm
độ phủ: 37.947 chân chức năng đều có hoạt động; 1.414 chân "không biết"
đều là chân trạng thái nội bộ của mô hình thư viện, được tách riêng.
`openlane/check_power.py` từ chối kết quả khi thiếu bằng chứng; 7 ca thử
của nó gồm 1 ca dữ liệu thật và 6 ca dữ liệu hỏng phải bị từ chối.

**Bài học.** Một con số công suất chỉ có nghĩa khi đi kèm nguồn hoạt động
và giới hạn của nó. Ở đây: mô phỏng không trễ nên bỏ glitch, chỉ một ảnh,
chỉ riêng NNA, không gồm cell vật lý thiếu mô hình công suất. Đây là ước
lượng, không phải số đo trên chip.

### L45 — Vivado thoát mã 0 nhưng ràng buộc bị bỏ qua; ràng buộc đúng làm lộ hold âm

- **Phát hiện bởi:** script kiểm report độc lập của Codex (T033).
  **Loại:** kết quả đẹp do thiếu ràng buộc.

**Hiện tượng.** Lượt FPGA đầu tiên chạy hết, mã thoát 0, slack đều dương.
Nhưng báo cáo `check_timing` cho thấy 81 cổng vào của NNA và 1 cổng vào
của SoC không có trễ vào.

**Vì sao.** File ràng buộc dùng lệnh `remove_from_collection`, lệnh này
không được hỗ trợ trong file XDC. Vivado in một cảnh báo nghiêm trọng, bỏ
qua dòng đó và chạy tiếp. Dòng bị bỏ lại chính là dòng đặt trễ vào.

**Xung đột.** Công cụ báo thành công, trong khi một cổng không có ràng
buộc thì không được phân tích thời gian. Slack dương lúc đó chỉ có nghĩa
là "những đường được kiểm thì đạt", không phải "mọi đường đều đạt".

**Lý thuyết.** STA chỉ kiểm những đường nó được bảo phải kiểm. Với một
cổng vào, nó cần biết dữ liệu tới cổng sớm nhất và muộn nhất lúc nào so
với clock; đó là trễ vào tối thiểu và tối đa. Thiếu thì đường từ cổng đó
bị bỏ qua. Độ phủ ràng buộc là điều kiện để tin một báo cáo timing, giống
độ phủ test là điều kiện để tin "test qua hết" (L14). Ngoài ra hold không
phụ thuộc chu kỳ clock, nên nới tần số không chữa được nó (mục 7.20b).

**Ví dụ bằng số.** Sau khi sửa ràng buộc (trễ vào tối thiểu 0 ns, tối đa 4
ns), đường `mem_rdata[20]` → `bias_reg[20]` lộ ra: dữ liệu mất 0,924 ns để
tới flip-flop, clock mất 1,899 ns. Dữ liệu mới tới trước clock, hold slack
−1,528 ns. Giải thích từng bước ở mục 7.27.

**Cách xử lý.** Sửa lệnh trong XDC, chạy lại thật (lượt v2), kiểm 12 nhóm
của `check_timing` đều bằng 0. Giữ kết luận FAIL cho timing toàn bộ. Đo
riêng các đường flip-flop đến flip-flop (`fpga/report_internal.tcl`): đạt
50 MHz ở cả NNA và SoC. Lượt đầu bị loại; bằng chứng của nó giữ ở
`reports/m6/fpga-initial-constraint-error.json`.

**Bài học.** Trước khi đọc slack, đọc độ phủ ràng buộc. Không nới trễ vào
tối thiểu hay loại đường lỗi ra khỏi phép kiểm để lấy chữ PASS. Không gọi
tần số suy từ slack nội bộ là tần số của cả giao tiếp.

### L46 — Registry còn tên công cụ nhưng thư mục cũ đã mất

- **Phát hiện bởi:** Codex khi tìm Vivado cho T033. **Loại:** môi trường.
  Lỗi này nằm ở máy, không ở dự án; ghi lại vì cách kiểm đáng học.

**Hiện tượng.** Registry và một shortcut khởi động của Windows trỏ tới
`D:/Chip_lab`, thư mục này không còn tồn tại. Mỗi lần khởi động máy có một
thông báo lỗi của Xilinx Information Center.

**Vì sao.** Bản Vivado đang dùng được nằm ở
`D:/Hoc/251/ChipLab/Lab/2025.1/Vivado`. Shortcut cũ vẫn gọi `xic.exe` ở
đường dẫn của bản cài trước.

**Xung đột.** Các AI cần một đường dẫn chung, đúng, tới Vivado. Sửa PATH
toàn máy hay chép lại bộ cài thì chạm vào thứ ngoài phạm vi dự án.

**Lý thuyết.** Registry và shortcut chỉ là ghi chú về nơi phần mềm từng
được cài. Chỉ có một cách biết công cụ dùng được: chạy nó. Cùng tinh thần
với L31: "tìm thấy tên" khác "đã chạy thành công".

**Ví dụ.** Lệnh `-version` in đúng 2025.1 nhưng launcher trả mã 1; hai
lượt tổng hợp và đặt dây thật mới là bằng chứng công cụ chạy được.

**Cách xử lý.** Tạo `D:/Hoc/261/_tools/fpga/Use-Vivado.ps1` cùng một file
cấu hình JSON; script chỉ đổi PATH của tiến trình đang chạy, không đổi
PATH toàn máy. Shortcut hỏng được sao lưu; việc đổi tên nó bị Windows từ
chối vì thư mục khởi động chung cần quyền Administrator. Shortcut gốc vì
vậy còn nguyên, và lỗi lúc khởi động **chưa được sửa**; có sẵn script
`Disable-Stale-XilinxStartup.ps1` để Quân chạy bằng PowerShell quyền
Administrator.

**Bài học.** Không nói "đã sửa" khi mới tạo bản sao lưu. Không nhầm "phần
mềm có tên trong registry" với "đường dẫn đã kiểm là chạy được".

### L47 — Đếm vi phạm mà không hỏi phép kiểm đếm cái gì

- **Phát hiện bởi:** Claude (cloud) khi bắt đầu sửa fanout, 2026-11-14.
  **Loại:** đọc sai bản chất một con số trong report.

**Hiện tượng.** Report lượt 14 ghi 361 driver vượt giới hạn fanout 10. Sổ,
README và câu phỏng vấn mẫu đều nêu "361 vi phạm fanout" như một con số về
thiết kế.

**Vì sao.** Phép kiểm fanout của OpenSTA đếm mọi chân nối vào một dây, kể
cả chân của diode antenna. Bước chèn diode chạy sau bước sửa fanout, nên
nó đẩy hàng trăm dây đang có 10 tải lên 11 đến 21 "tải".

**Xung đột.** Muốn sửa 361 vi phạm thì phải biết vi phạm là gì. Nếu coi cả
361 là thật, cách sửa tự nhiên là sửa thêm sau khi chèn diode, và cách đó
làm hỏng slew và timing (L48).

**Lý thuyết.** Một con số trong report là kết quả của một quy tắc đếm cụ
thể. Trước khi sửa, đọc ngược về dữ liệu gốc: ở đây là netlist cuối, đếm
theo loại cell của từng tải. Giới hạn fanout là quy tắc gần đúng để bảo vệ
slew và điện dung; diode có điện dung chỉ bằng 0,5 đến 0,6 một chân cổng
thường.

**Ví dụ bằng số.** Lượt 15 (trùng lượt 14): 361 dây có hơn 10 chân; 338
dây có tối đa 10 tải thật; 127 dây có đúng 10 tải thật và 11 diode. Chỉ 23
dây có hơn 10 tải thật, đều ở cây clock, lớn nhất 17.

**Cách xử lý.** Viết đoạn đếm tải theo loại cell trên netlist cuối, dùng
cho mọi lượt từ 15 đến 20. Nhắm sửa vào 23 dây clock bằng tham số của CTS.
Báo cả hai con số: metric của flow (345 ở lượt 19) và số tải thật (4).

**Bài học.** Trước khi sửa một vi phạm, hỏi phép kiểm đếm cái gì và mở dữ
liệu gốc xem từng trường hợp. Một con số đúng theo quy tắc đếm vẫn có thể
nói sai về thiết kế.

### L48 — Sửa cho con số đẹp mà làm hỏng thứ con số đó bảo vệ

- **Phát hiện bởi:** lượt 16 (Claude, cloud), 2026-11-14. **Loại:** tối ưu
  sai mục tiêu.

**Hiện tượng.** Chạy thêm một bước sửa thiết kế sau khi chèn diode. Metric
fanout giảm từ 361 xuống 53, đúng như dự đoán. Nhưng slew vi phạm 3.457
chân trên 337 dây, cap 18, antenna 3 dây, setup −4,1222 ns với 226 điểm
cuối vi phạm.

**Vì sao.** Bước sửa thêm chèn 793 bộ đệm cỡ yếu nhất (`buf_1`) để chia
dây; mỗi bộ đệm mới kéo khoảng 10 tải, một nửa là diode. Các bước sau nó
(sửa antenna, tối ưu timing) không tăng cỡ những bộ đệm này. Ngay trước khi
đi dây, ước lượng slew đã là 0,92 ns so với mục tiêu 0,50 ns.

**Xung đột.** Giới hạn fanout tồn tại để giữ slew và điện dung. Ép metric
fanout xuống bằng bộ đệm yếu làm chính slew và điện dung hỏng, và mỗi bộ
đệm thêm vào đường dữ liệu còn tốn thời gian.

**Lý thuyết.** Một metric là đại diện cho một mục tiêu. Khi tối ưu thẳng
vào metric, có thể đạt metric mà mất mục tiêu. Ở đây mục tiêu (slew, cap)
đo được trực tiếp, nên phải xem nó chứ không chỉ xem đại diện.

**Ví dụ bằng số.** Dây `net3259`: bộ đệm `buf_1` kéo 10 tải gồm 5 diode;
slew 1,779 ns ở góc max_ss, giới hạn 0,75 ns, vượt 137%.

**Cách xử lý.** Loại lượt 16, không đổi `config.json`. Dự đoán viết trước
có nêu rủi ro setup nhưng đánh giá quá nhẹ; ghi lại trong
`openlane/EXPERIMENTS.md`. Chuyển sang sửa đúng 23 dây vượt thật (L47).

**Bài học.** Sau mỗi thay đổi, xem cả những chỉ số mà thay đổi đó không
nhắm tới. Khi metric và mục tiêu tách rời nhau, đo mục tiêu.

### L49 — Công cụ không có nút chỉnh thì viết bước riêng, và thử bước đó tách rời trước

- **Phát hiện bởi:** Claude (cloud) khi sửa 4 bộ đệm clock tầng 3,
  2026-11-14. **Loại:** giới hạn của công cụ.

**Hiện tượng.** Sau lượt 19 còn 4 bộ đệm clock tầng 3 kéo 11 đến 15 tải.
Đổi cỡ cụm, đường kính cụm, số tầng tĩnh, đơn vị dây, số tầng gom cụm đều
không làm cây clock sâu thêm.

**Vì sao.** Log CTS của mọi lượt in "Max number of sinks is 15": TritonCTS
ngừng chia H-tree khi mỗi vùng còn tối đa 15 cụm. Con số này nằm trong mã
nguồn của bản OpenROAD đang dùng, không có tùy chọn dòng lệnh; OpenLane
cũng chỉ đưa ra một phần tùy chọn của lệnh `clock_tree_synthesis`.

**Xung đột.** Muốn sửa đúng chỗ thì phải can thiệp vào một bước mà flow
không cho cấu hình; nhưng mỗi lượt chạy đủ mất khoảng 15 phút, thử mò từng
tùy chọn bằng lượt đầy đủ thì rất tốn.

**Lý thuyết.** Mỗi bước của OpenLane 2 có thư mục riêng với `config.json`
và `state_in.json`, nên có thể chạy lại riêng một bước bằng
`python3 -m openlane.steps run -c config.json -i state_in.json`. Chạy riêng
bước CTS của lượt 19 mất khoảng 1 phút và cho thấy ngay cây clock ra sao.
Khi công cụ không có tùy chọn, một bước chỉnh sửa nhỏ trên cơ sở dữ liệu
thiết kế (ở đây là nhân bản bộ đệm) là cách làm thông thường trong ngành,
miễn là các bước kiểm phía sau (STA, DRC, LVS) vẫn chạy đủ.

**Ví dụ bằng số.** Năm lần chạy riêng bước CTS với các tùy chọn khác nhau
đều ra 3 tầng, bộ đệm tầng 3 tới 15–16 tải. Chạy riêng bước CTS với bước
nhân bản: 4 bộ đệm tách thành 5+6, 6+6, 7+8, 7+7, không dây nào quá 10.
Chỉ sau đó mới chạy lượt đầy đủ (21, 22).

**Cách xử lý.** `openlane/nna/cts_split.tcl` làm việc nhân bản;
`openlane/nna/cts.tcl` là script CTS gốc của OpenLane cộng đúng một lời gọi
tới nó; `openlane/run_nna.sh` gắn file này đè lên script trong image (bật
mặc định, `NNA_CTS_OVERLAY=0` để tái lập lượt 01–20). `run_variant.sh` chép
cả hai file vào thư mục report của từng lượt.

**Bài học.** Trước khi kết luận "không sửa được", đọc log xem công cụ dừng
vì lý do gì. Thử thay đổi trên riêng bước liên quan trước khi trả giá cho
cả flow. Thay đổi ngoài cấu hình chuẩn phải được ghi lại để người khác
chạy lại ra đúng như vậy.

### L50 — Một cặp lượt chưa đủ để gán nguyên nhân; bộ đệm sửa lỗi có lý do để ở đó

- **Phát hiện bởi:** lượt 24–26 (Claude, cloud), 2026-11-14, khi Quân yêu
  cầu lấy lại biên setup. **Loại:** suy luận sai từ dữ liệu ít.

**Hiện tượng.** Từ lượt 21 sang 22 chỉ đổi biên sửa antenna 60 → 80%, và
setup giảm từ +0,38 xuống +0,28 ns. Sổ ghi rằng tham số antenna gây ra
0,1 ns đó. Lượt 24 đặt biên về 70%, dự đoán setup nằm giữa +0,28 và +0,38.
Kết quả +0,2802 ns, gần như bằng lượt 22. Hai lượt khác nhắm thẳng vào các
bộ đệm trên đường tệ nhất đều hỏng: lượt 25 đặt cell dày hơn (35 → 45%),
setup −0,24 ns và 3 vi phạm slew; lượt 26 bớt biên sửa slew/cap (40 → 30%),
setup −0,14 ns, 15 vi phạm slew, 1 dây antenna.

**Vì sao.** Mỗi thay đổi dù nhỏ đều làm bước đặt cell và đi dây ra kết quả
khác, nên mọi đường timing đều xê dịch. Chênh lệch 0,1 ns giữa hai lượt có
thể là do tham số, cũng có thể chỉ là dao động đó; một cặp lượt không tách
được hai khả năng. Còn đường tệ nhất của lượt 22 đi qua khoảng 20 bộ đệm
(`max_cap…`, `wire…`, `fanout…`), mỗi cái 0,2–0,3 ns. Chúng do bước sửa
thiết kế chèn vào để giữ slew dưới 0,50 ns ở góc chậm. Bớt chúng thì cạnh
tín hiệu chậm hơn, cổng phía sau trễ hơn, và tổng trễ tăng chứ không giảm.

**Xung đột.** Muốn biết chắc tham số nào gây ra bao nhiêu thì phải chạy
nhiều lượt cho mỗi giá trị, mỗi lượt khoảng 20 phút. Muốn tiết kiệm thì
gán nguyên nhân theo cặp lượt gần nhất, và có thể sai.

**Lý thuyết.** Flow này tất định: lượt 15 lặp nguyên cấu hình lượt 14 và
ra đúng từng con số. Nhưng nó nhạy: các bước tối ưu dựa trên heuristic nối
tiếp nhau, nên một thay đổi nhỏ ở đầu vào có thể làm kết quả cuối lệch một
khoảng không nhỏ, kể cả ở những đường không liên quan đến thay đổi đó.
Muốn so hai cấu hình thì cần biết khoảng lệch này, ví dụ chạy mỗi cấu hình
với vài giá trị của một tham số vô hại (như seed của bước đặt cell). Một
chênh lệch nhỏ hơn khoảng lệch đó không chứng minh được gì.

**Ví dụ bằng số.** Setup theo biên antenna: 60% → +0,3811 (lượt 21, còn 1
dây antenna), 70% → +0,2802 (lượt 24), 80% → +0,2807 (lượt 22). Nếu biên
antenna là nguyên nhân thì 70% phải nằm giữa; thực tế nó bằng 80%.

**Cách xử lý.** Giữ lượt 22 làm mặc định. Lượt 24 tốt ngang về timing và
nhỏ hơn 1,2% diện tích, nhưng chênh lệch nằm trong khoảng dao động, và đổi
mặc định thì phải đo lại công suất. Sửa lại câu "trả giá bằng setup" ở mục
7.24b. Kết luận cho việc lấy lại setup: ba núm của flow đã thử đều không
được; đòn bẩy còn lại là RTL, cắt đường từ `u_engine.in_ptr` qua logic tính
địa chỉ (thêm một tầng thanh ghi), và việc đó nằm ngoài M6 Level 1.

**Bài học.** Trước khi viết "A gây ra B" từ hai lượt chạy, hỏi: nếu chạy
lại đúng cấu hình cũ thì con số dao động bao nhiêu? Ghi dự đoán trước khi
chạy để biết mình sai ở đâu. Một bộ đệm trông thừa trên đường tệ nhất
thường đang giữ một ràng buộc khác (slew, cap); bỏ nó đi phải kiểm lại
chính ràng buộc đó.

### L51 — "Gemini không chạy" thật ra là lệnh treo chờ stdin; `pkill -f` tự giết mình

- **Phát hiện bởi:** Quân (xem quota trên 9router) và Claude, 2026-11-14,
  khi giao T038 cho Gemini 4 Argon lần đầu. **Loại:** lỗi điều khiển công cụ.

**Hiện tượng.** T038 được giao bằng `codex9 exec -m ag/gemini-4-argon-high`
chạy nền. 12 phút sau, quota Argon trên 9router vẫn 0/1000, repo không đổi
file nào. Dễ kết luận: "Gemini không gọi công cụ được qua Codex", hoặc lặp
lại L37 (Gemini nhận việc rồi không làm gì).

**Vì sao.** Log cả lượt chỉ có một dòng: `Reading additional input from
stdin...`. `codex exec` đọc thêm đề bài từ stdin khi stdin không phải
terminal; lệnh chạy nền giữ stdin mở, nên Codex đứng chờ mãi và chưa gửi yêu
cầu nào tới 9router. Lỗi ở cách gọi, không ở mô hình. Lượt +1 quota Codex
mà Quân thấy trong lúc đó không đến từ lệnh này (nó chưa gửi gì); nguồn của
lượt đó chưa xác định.

**Xung đột.** Triệu chứng giống hệt "mô hình không làm gì", và đã có tiền lệ
L37, nên rất dễ đổ cho Gemini rồi chuyển việc sang Codex mà không sửa nguyên
nhân; lần sau gọi nền với Codex cũng sẽ treo y như vậy.

**Cách kiểm.** Ba bước Quân yêu cầu: (1) `git status -s`: không file nào
đổi; (2) đọc log: chỉ một dòng stdin, không có dòng `exec` nào; (3) thử riêng
với `</dev/null`: Gemini trả "OK", rồi tự chạy `git log --oneline -1` và in
đúng kết quả. Vậy Gemini gọi công cụ được.

**Cách xử lý.** Dừng lượt treo; `~/.local/bin/codex9` tự đóng stdin khi
không chạy trong terminal; giao lại T038 cho đúng Gemini. Ghi vào
`AI/AGENTS.md`.

**Lỗi đi kèm khi dọn lượt treo: `pkill -f` và `pgrep -f` khớp chính nó.**
Lần thứ hai trong ngày. `pkill -f 'codex9 exec ... gemini'` đặt trong cùng
một lệnh `bash -c` đã giết luôn shell đang chạy nó (mã thoát 144), vì dòng
lệnh của chính shell đó chứa đúng chuỗi cần tìm. Ngay sau đó
`pgrep -f 'gemini-4-argon'` báo "still running" dù tiến trình cần tìm đã có
PID riêng: nó khớp dòng lệnh của shell kiểm tra. `-f` so với cả dòng lệnh
đầy đủ, nên mọi shell có chứa mẫu tìm kiếm đều bị tính. Cách tránh: viết mẫu
sao cho chính nó không khớp, ví dụ `pgrep -f '[c]odex9 exec'` (chuỗi
`[c]odex9` trong dòng lệnh không khớp biểu thức `[c]odex9`); hoặc tìm PID
bằng `ps -eo pid,args | grep ...`, đọc tận mắt, rồi `kill <PID>`.

**Phiên bản công cụ.** Lúc đầu tưởng Codex vừa tự cập nhật lên 0.169 nên
mới treo. Kiểm lại: `codex exec` dùng bản npm toàn cục 0.168.0; bản 0.169
chỉ là daemon của app Codex, cài riêng trong `~/.codex/packages/`. Để không
đổi công cụ giữa chừng, `~/.codex/config.toml` đặt
`check_for_update_on_startup = false` và `AI/AGENTS.md` ghi số phiên bản;
nâng cấp thì làm có chủ ý bằng npm rồi ghi lại.

**Bài học.** Trước khi kết luận một AI "không làm", xem log của chính lệnh
gọi nó: có yêu cầu nào thật sự được gửi đi chưa. Một con số đứng yên (quota
0) cho biết không có yêu cầu nào tới máy chủ, chứ chưa nói vì sao. Khi dọn
tiến trình, đừng để lệnh tìm kiếm khớp chính nó.

### L52 — Tùy chọn đúng ở khuôn nhỏ làm hold vỡ ở khuôn lớn: bộ đệm trên dây clock cộng độ trễ

- **Phát hiện bởi:** Claude cloud, lượt 03 của OpenLane cả SoC (Level 2
  bước 4), 2026-11-14. **Loại:** cấu hình thiết kế vật lý.

**Hiện tượng.** Lượt 02 có hold +0,029 ns. Lượt 03 chỉ thêm
`CTS_CLK_MAX_WIRE_LENGTH` 200 µm (cùng hai thay đổi về DRC/XOR không đụng
tới timing), và hold thành −2,446 ns ở góc max_ss, 1.558 đường vi phạm trên
các góc. Setup vẫn dương (+3,39 ns).

**Vì sao sinh ra.** Ở lượt 02, chân `clk` nằm ở mép khuôn, còn bộ đệm gốc
của cây clock nằm gần giữa; dây nối dài, không có bộ đệm và mang thêm diode, nên cạnh clock ở
`clkbuf_0_clk/A` chậm 2,74 ns. Cấu hình NNA có sẵn cách chữa: buộc chèn bộ
đệm trên mọi dây clock dài hơn 200 µm. Đem sang SoC, tùy chọn làm đúng điều
nó hứa, nhưng khuôn 3,3 mm cần một chuỗi 15 bộ đệm trước gốc (trong báo cáo
là `wire15` … `wire1`) và thêm nhiều bộ đệm nữa bên trong cây. Mỗi bộ đệm
cộng 0,2–0,6 ns. Clock tới gốc lúc 4,48 ns (lượt 02: 1,98 ns), tới lá khoảng
13,8 ns (lượt 02: khoảng 6,4 ns).

**Xung đột.** Hai ràng buộc kéo ngược nhau: slew của dây clock muốn nhiều
bộ đệm, còn độ trễ clock (latency) muốn ít bộ đệm. Trên khuôn NNA nhỏ, chuỗi
bộ đệm ngắn nên latency gần như không đổi; trên khuôn lớn, chính cách chữa
làm latency gấp đôi. Thêm nữa, phần latency chung không làm hại đường từ flip-flop tới
flip-flop khi hai đầu trễ như nhau, nhưng làm hại đường từ cổng vào, vì cổng vào
được ràng buộc theo clock lý tưởng ở chân, không theo clock đã trễ.

**Lý thuyết.** Kiểm hold hỏi: dữ liệu mới có tới flip-flop quá sớm, trước
khi cạnh clock hiện tại kịp chốt dữ liệu cũ không? Điều kiện:
thời điểm dữ liệu tới ≥ thời điểm clock tới flip-flop + độ bất định + thời
gian hold. Với cổng vào, OpenLane đặt `IO_DELAY_CONSTRAINT` 20% chu kỳ: tín
hiệu ngoài được coi là đổi 8 ns sau cạnh clock (20% của 40 ns). Nếu clock
tới flip-flop sau 8 ns cộng đường đi của dữ liệu, thì flip-flop thấy giá trị
mới ngay trong cửa sổ hold của cạnh đang chốt. Ở lượt 02 clock tới trước 8 ns
nên không sao; ở lượt 03 thì không. Xem thêm mục 7.22.

**Ví dụ bằng số** (đường xấu nhất, `reports/m6-l2/soc-03/hold-worst-max_ss.rpt`,
từ cổng `resetn` tới flip-flop `_40590_`):

```
Dữ liệu:  resetn đổi lúc                  8,000 ns  (ràng buộc cổng vào)
          qua cổng trễ hold916 (flow chèn để sửa hold) +1,095
          qua các bộ đệm fanout và một cổng logic
          tới chân D lúc                 11,536 ns
Clock:    chân clk -> 15 bộ đệm -> gốc    4,477 ns
          -> cây clock -> chân CLK       13,827 ns
          + độ bất định 0,250 − thời gian hold thư viện 0,095
          = phải tới không sớm hơn       13,982 ns
Slack:    11,536 − 13,982 =              −2,446 ns
```

Flow đã tự chèn cổng trễ (`hold916`, hơn 1 ns), nhưng không bù nổi 2,4 ns.
Ở các góc ss, 913 đường trong danh sách bắt đầu từ `resetn`. Phần còn lại
là chuyện khác: ở các góc tt/ff có 3–22 đường từ flip-flop vào
`g_cpu_sram.u_cpu_ram.g_bank[5].u_macro` hụt 0,09–0,22 ns, vì chân `clk0`
của macro đó nằm cuối một chuỗi bộ đệm dây riêng.

**Cách sửa.** Lượt 04 bỏ `CTS_CLK_MAX_WIRE_LENGTH` (về mặc định), chấp nhận
slew ở dây clock gốc khoảng 1 ns ở max_ss, đổi lại clock lá về gần 6,5 ns
và hold dương. Lượt 04 xác nhận: clock lá ở max_ss khoảng 6,6 ns, hold
+0,072 ns, 0 vi phạm, setup +6,58 ns. Một câu hỏi để
ngỏ: ràng buộc 8 ns cho `resetn` có đúng với mạch thật không, vì reset thường
được đồng bộ hóa trước khi dùng; chưa ai kiểm.

**Bài học.** Một tùy chọn thiết kế vật lý đúng ở một khối không mang sang
khối khác được mà không đo lại: hiệu quả của nó phụ thuộc kích thước khuôn.
Mỗi bộ đệm sửa slew cũng là độ trễ; trên đường clock, độ trễ đó dịch cả cửa
sổ hold. Sau khi đổi cây clock, đọc ngay latency của clock (gốc và lá) và
các đường từ cổng vào, không chỉ nhìn setup.

### L53 — Diode làm slew tăng; nguồn diode là biên antenna 80% của bước sửa ở GRT, không phải chèn heuristic

- **Phát hiện bởi:** Claude cloud, lượt 02–04 của OpenLane cả SoC,
  2026-11-14. **Loại:** cấu hình thiết kế vật lý; gán sai nguyên nhân.
- **Sửa lại ngày 2026-11-14 sau lượt 04.** Bản đầu của mục này (viết sau
  lượt 03) nói diode đến từ bước chèn heuristic. Cách đọc đó là của Claude
  (Claude cloud ghi trong `EXPERIMENTS.md`, Claude laptop chép vào sổ như một kết
  luận mà không ghi là chưa kiểm) và đã sai; xem phần "Cách đọc cũ sai ở đâu" bên dưới.

**Hiện tượng.** Lượt 01 có 180 dây antenna và 2.718 chân vi phạm slew.
Lượt 02 bật cùng lúc các cách sửa đã dùng cho NNA, trong đó có hai thứ
thêm diode: chèn diode heuristic ở 150 µm, và sửa antenna sau GRT (8 vòng,
`GRT_ANTENNA_MARGIN` 80). Antenna xuống 13 dây, nhưng slew lên 5.288. Lượt
03: 10.462 diode, slew 5.219. Lượt 04 tắt hẳn chèn heuristic, mà số diode
lại **tăng** lên 25.240, slew lên 7.966.

**Vì sao sinh ra.** Theo `reports/m6-l2/soc-04/grt-antenna-repair.log`,
ngay vòng đầu bước sửa antenna ở GRT tìm thấy 4.114 vi phạm và chèn 20.870
diode; năm vòng sau chèn thêm 2.627, 881, 280, 188, 182. `GRT_ANTENNA_MARGIN`
80 (chép từ cấu hình NNA) bảo bước sửa coi một dây là vi phạm khi nó đã tới
gần giới hạn antenna trong phạm vi 80%, tức đánh dấu cả những dây còn cách xa
giới hạn thật. Trên khuôn 3,3 mm có hàng nghìn dây dài, nên hàng nghìn dây bị
đánh dấu. Ở lượt 03, diode heuristic đã nằm sẵn trên các dây dài, nên GRT tìm
ít vi phạm hơn và chèn ít hơn; tắt heuristic thì GRT tự chèn bù, và chèn
nhiều hơn. Mỗi diode là một tiếp giáp PN nối vào dây, tức thêm điện dung;
dây càng nhiều diode thì cạnh tín hiệu càng chậm.

**Cách đọc cũ sai ở đâu (của Claude).** Sau lượt 03, Claude đọc: "10.462
diode do chèn heuristic ở 150 µm, cộng sửa GRT", rồi viết vào L53 rằng
heuristic làm slew tăng, và dự đoán lượt 04 tắt heuristic thì diode dưới
1.500. Sai ba chỗ:

1. Lượt 02 đổi cả heuristic lẫn biên GRT trong cùng một lượt, nên không có
   lượt nào tách được hai nguồn diode. Gán cho heuristic là đoán, không phải
   đo (cùng lỗi với L50: một cặp lượt chưa đủ để gán nguyên nhân).
2. Không đếm mỗi bước chèn bao nhiêu diode từ log của bước sửa GRT. Lượt
   03 không lưu log đó vào `reports/m6-l2/soc-03/`, nên kết luận lẽ ra phải
   ghi là chưa kiểm; lượt 04 lưu log, và con số 20.870 ở vòng đầu chỉ cần
   một lệnh `grep` là thấy.
3. Chọn thủ phạm theo hình dạng: heuristic "rải theo ngưỡng" nghe giống
   nguồn của nhiều diode, còn bước sửa GRT nghe như "chỉ chèn ở chỗ vi
   phạm". Nhưng "vi phạm" của bước đó được định nghĩa bằng biên 80%, nên nó
   cũng rải rộng.

**Xung đột.** Antenna và slew kéo ngược nhau: diode bảo vệ cổng transistor
khi chế tạo, nhưng là tải lúc mạch chạy. Biên dự phòng lớn làm antenna an
toàn hơn nhưng nhân số diode lên. Ở khối NNA nhỏ, số dây dài ít nên cái giá
này nhỏ (L43); ở khuôn lớn, cùng con số 80 áp lên hàng nghìn dây.

**Lý thuyết.** Slew của một dây tăng theo tổng điện dung mà cổng phát phải
kéo (mục 7.23). Báo cáo `checks.rpt` đếm theo chân, nên một dây chậm có
nhiều diode được đếm nhiều lần (L47). Một tham số "biên" (margin) đổi định
nghĩa của chữ "vi phạm" trong bước sửa; nó không nới giới hạn kiểm cuối, mà
làm bước sửa làm nhiều hơn mức cần.

**Ví dụ bằng số.** Lượt 04, góc max_ss: 6.360 trên 9.994 mục vi phạm slew
là chân DIODE; dây xấu nhất (`net2534`) mang 110 diode. Lượt 03: khoảng
4.500 mục là chân DIODE, xấu nhất 2,02 ns so với giới hạn 0,75 ns. Phần còn
lại đáng kể là chân macro (lượt 04: din0 214, addr0 144, wmask0 64), loại vi
phạm không chữa được bằng flow (giới hạn 40 ps của thư viện macro, xem mục
nhật ký Level 2 bước 4). Sáu vòng GRT ở lượt 04 cộng lại là 25.028 diode;
netlist có 25.240, chênh 212 chưa rõ đến từ bước nào.

**Cách sửa.** Lượt 05 đưa `GRT_ANTENNA_MARGIN` về mặc định của OpenLane
(10), giữ heuristic tắt. Dự đoán ghi trước: vòng đầu GRT tìm dưới 1.500 vi
phạm, tổng diode dưới 8.000, slew dưới 5.000 ở max_ss, antenna dưới 100 dây,
hold vẫn dương, LVS và hai DRC vẫn sạch. Lượt 05 chết ở bước 39 vì ổ đĩa
đầy, nhưng vòng đầu GRT đã kịp chạy: 985 vi phạm và 2.347 diode (lượt 04:
4.114 và 20.870), đúng hướng của cách đọc mới. Lượt 06 chạy lại cấu hình
này, tắt Magic DRC (L54); chưa có kết quả.

**Bài học.** Trước khi đổ cho một bước, đếm xem mỗi bước thêm bao nhiêu:
log của từng bước thường ghi sẵn số đó. Đổi hai thứ cùng tác động trong một
lượt thì phải coi nguyên nhân là chưa biết. Một tham số chép từ khối khác
(ở đây là biên 80%) mang theo giả định về kích thước khối; khi kích thước
đổi, đo lại nó trước tiên. Và một cách sửa có tác dụng phụ trên chính thứ
khác mà nó chạm vào: trước khi bật, hỏi nó thêm gì vào mạch và thêm bao
nhiêu.

### L54 — Công cụ chết giữa chừng hiện ra như "0 lỗi": Magic DRC của lượt 04

- **Phát hiện bởi:** Claude cloud, khi rà lại lượt 04 của OpenLane cả SoC
  (commit `3770ffe`), 2026-11-14. **Loại:** lỗi kiểm của Claude.

**Hiện tượng.** Ở lượt 04, `reports/m6-l2/soc-04/manufacturability.rpt` ghi
"DRC Passed", và báo cáo đầu tiên của lượt này ghi Magic DRC 0. Sổ này chép
lại thành "Magic và KLayout DRC 0" và "lượt 04 xác nhận lỗi nwell.4 của lượt
03 là giả". Thật ra Magic chưa kiểm xong.

**Vì sao sinh ra.** Kernel Linux của máy cloud giết Magic vì hết RAM
(`reports/m6-l2/soc-04/magic-drc-oom.txt`, trích `dmesg`: "Out of memory:
Killed process 8896 (magicdnull)"). Log của Magic dừng ở "Loading DRC CIF
style.", tức trước khi kiểm. File `drc_violations.magic.rpt` dài 0 byte, tạo
lúc 15:45 khi bước bắt đầu. OpenLane đọc file rỗng thành 0 lỗi, và bản tổng
kết in "DRC Passed".

**Lỗi kiểm của Claude.** Claude cloud báo "Magic DRC 0" chỉ theo con số,
không mở log của bước. Claude laptop ghi vào mục bước 4 rằng số của lượt 04
"đã kiểm, khớp `manufacturability.rpt`". Nhưng đó chỉ là so hai bản tóm tắt
lấy từ cùng một file rỗng, nên chúng khớp nhau mà vẫn sai. Không bên nào hỏi
Magic đã chạy xong chưa.

**Xung đột.** Khi chỉ đọc con số, "kiểm xong, không có lỗi" và "chưa kiểm"
trông giống hệt nhau: cả hai đều ra file báo cáo không có dòng lỗi nào. Bước
gom kết quả đếm dòng lỗi, không biết công cụ đã chết.

**Lý thuyết.** Một báo cáo rỗng có hai nghĩa, và con số không phân biệt
được. Phân biệt bằng dấu hiệu hoàn tất: log có dòng kết thúc của công cụ,
file báo cáo được ghi sau khi công cụ kiểm xong (xem thời điểm ghi), mã
thoát của tiến trình. Khi Linux hết RAM, bộ OOM killer của kernel giết tiến
trình chiếm nhiều bộ nhớ nhất; tiến trình đó không kịp ghi gì thêm, nên chỉ
log của kernel (`dmesg`) còn ghi lại. Cùng họ với L40 (mã thoát 0 chưa phải
là đạt) và L42 (flow xong nhưng mất mã thoát).

**Ví dụ bằng số** (cùng file `magic-drc-oom.txt`):

```
15:45  bước Magic DRC bắt đầu, tạo drc_violations.magic.rpt (0 byte)
...    log in "Loading soc_top", "Loading DRC CIF style." rồi dừng
16:16  kernel giết tiến trình 8896 (magicdnull), anon-rss 15.865.064 kB
       (khoảng 15,9 GB, trên máy 16 GB)
16:16  drc_violations.magic.xml được ghi (123 byte)
       -> OpenLane đếm 0 lỗi -> "DRC Passed"
```

File báo cáo được tạo lúc bước bắt đầu và không được ghi thêm đến khi tiến
trình bị giết: đây là dấu hiệu dễ thấy nhất.

**Cách sửa.** Sửa sổ: lượt 04 không có kết quả Magic DRC. Điều lượt 04 chứng
minh được: KLayout DRC trên GDS cuối 0 lỗi; LVS khớp ("Circuits match
uniquely", bước trích netlist của Magic ở bước 62 chạy xong). Lượt 06 đặt
`RUN_MAGIC_DRC` false vì DRC cả chip bằng Magic không vừa 16 GB RAM; DRC ký
duyệt là của KLayout và sẽ được ghi rõ như vậy. Cách hiểu "nwell.4 ở lượt 03
là lỗi giả do Magic đọc DEF/LEF" vẫn chưa được chứng minh.

Lượt 05 cũng chết giữa chừng, ở bước 39, không có dòng thoát: ổ đĩa của
phiên cloud đầy (còn 2,4 MB). Log dừng giữa dòng nên nguyên nhân là cách
hiểu, chưa trích được lỗi. Hai lượt liền nhau cho thấy cùng một điều: phải
xem công cụ đã chạy hết chưa, rồi mới đọc kết quả.

**Bài học.** Một công cụ chết giữa chừng có thể hiện ra như "0 lỗi". Trước
khi tin một con số kiểm, đọc log để biết công cụ đã chạy xong: có dòng kết
thúc, file báo cáo ghi sau khi kiểm xong, mã thoát bằng 0. Hai bản tóm tắt
khớp nhau không phải là kiểm, nếu chúng cùng đọc một nguồn.

**Bổ sung 2026-11-15 (lượt 06L, laptop 25 GiB RAM + 16 GiB swap).** Magic
DRC trên GDS cuối chạy xong: 1 giờ 46 phút, tới 24,5 GB RAM cộng swap. Lần
này đủ cả dấu hiệu hoàn tất (dòng "DRC Checking DONE", báo cáo ghi sau khi
kiểm, tiến trình tự thoát, không có OOM), nên mới đọc số: 83.620.768 ô, đều
nằm trong macro SRAM, không có nwell.4 (mục nhật ký "Level 2 bước 4, lượt
06, 07 và 06L").

### L55 — Sửa antenna phải đo trên dây thật; bộ đếm diode của công cụ chỉ đếm phần mới thêm

- **Phát hiện bởi:** Codex (T040), Claude duyệt, 2026-11-15. **Loại:** cách
  làm và cách đọc số.

**Hiện tượng.** Lượt 03 đến 08 sửa antenna ở bước đi dây tổng thể (GRT) và
luôn còn 149–186 net vi phạm sau khi đi dây chi tiết, dù vòng sửa cuối của
GRT báo còn 1. Tăng biên sửa của GRT lên 80% thì thêm 25.240 diode mà vẫn
còn 62 net (L53).

**Vì sao sinh ra.** GRT sửa theo dây ước lượng. Dây thật của bước đi dây
chi tiết đi khác (đổi lớp, đi vòng), nên diện tích kim loại nối vào cổng
transistor khác với ước lượng. Sửa mạnh tay hơn ở GRT chỉ thêm diode ở
những chỗ ước lượng nói là cần, không phải những chỗ dây thật cần.

**Cách sửa.** Đo trên dây thật rồi mới sửa: sau khi đi dây chi tiết, chạy
`check_antennas`, `repair_antennas` một lần, đi dây chi tiết lại, đo lại;
lặp có giới hạn. Lượt T040: 174 → 2 → 0 net, chỉ thêm 312 diode. OpenLane
2.3.10 không có sẵn bước này; Codex tìm trong mã OpenROAD đúng phiên bản
rằng `repair_antennas` chấp nhận dây chi tiết, rồi chèn một bước vào flow
bằng `Substitutions` mà không bỏ bước kiểm nào phía sau.

**Bẫy đọc số.** Chỉ số `antenna_diodes_count` của bước sửa chỉ đếm diode
thêm trong tiến trình đó (385 ở lần thử), không phải tổng trong thiết kế
(2.864). Codex phát hiện khi đối chiếu với số đếm cell trong cơ sở dữ liệu
và cho bước mới xuất tổng thật. Tương tự, "còn 1" của vòng sửa GRT, "114
net" khi kiểm lại sau GRT và "137 net" sau đi dây chi tiết (T041b) là ba
thời điểm khác nhau.

**Bài học.** Sửa ở đâu thì đo ở đó: một bước sửa dựa trên ước lượng phải
được kiểm lại bằng dữ liệu thật, và vòng lặp sửa nên dùng phép đo thật làm
đầu vào. Trước khi so hai con số cùng tên, hỏi mỗi số đếm cái gì và ở thời
điểm nào.

### L56 — Ba giả thuyết về sơ đồ đặt khối đều bị số liệu bác: xếp macro thành vòng làm dây dài hơn

- **Phát hiện bởi:** Codex (T041), Claude duyệt, 2026-11-15. **Loại:** giả
  thuyết sai của Claude (đề bài T041 do Claude viết).

**Hiện tượng.** Lượt 08 cho thấy dây dài chạy giữa khối logic ở giữa và
các cột macro ngoài cùng. Claude đoán xếp 16 macro thành vòng quanh logic,
chân quay vào tâm, sẽ rút ngắn dây. Kết quả T041b: tổng dây +9% (2,48 →
2,71 m), dây dài nhất không ngắn đi, slew 1.336 → 1.514, cap 556 → 619.
Bản đầu với khe 40 µm còn không đi dây được (GRT-0118).

**Vì sao sinh ra.** Chưa truy từng net nên chưa biết chắc. Điều đo được:
vòng macro cần khuôn lớn hơn (diện tích +4,5%), và khe hẹp giữa hai macro
đối mặt là nơi các dây dữ liệu phải chen qua. Đây là giả thuyết thứ ba về
sơ đồ đặt khối bị bác, sau "hai nhóm macro trên dưới" (lượt 08) và "khuôn
thấp hơn" (lượt 08L).

**Cách xử lý.** Giữ sơ đồ của lượt 08 làm nền, không thử thêm sơ đồ mới
trước khi có phép đo chỉ ra net nào dài và vì sao. Thử PDN ngắn (`--to
OpenROAD.GeneratePDN`) trước lượt đầy đủ là đúng nhưng không đủ: PDN qua
không nói gì về khả năng đi dây.

**Bài học.** Khi ba giả thuyết cùng loại liên tiếp sai, dừng đoán và đo:
phân loại vi phạm theo loại chân (macro, diode, cell thường) như Codex làm
ở T041b cho thấy slew/cap trải đều trên ba nhóm và tệ nhất ở clock gốc, tức
vấn đề nằm ở bộ đệm và cây clock hơn là vị trí macro. Một dự đoán sai có
ghi trước vẫn có giá trị: nó loại được một hướng.

### L57 — Chèn bộ đệm theo ngưỡng chiều dài dây có điểm bão hòa: ngưỡng ngắn hơn ăn hết setup

- **Phát hiện bởi:** Codex (T042), Claude duyệt, 2026-11-15. **Loại:**
  giới hạn của cách sửa.

**Hiện tượng.** Hạ `GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH` từ 600 xuống 300 µm
bớt 203 chân slew; hạ tiếp xuống 150 µm chỉ bớt thêm 64 chân nhưng thêm
5.889 bộ đệm và setup từ +5,36 còn +0,23 ns.

**Vì sao sinh ra.** Mỗi bộ đệm thêm độ trễ cell trên đường dữ liệu. Ngưỡng
dài chia các dây dài nhất, là nơi slew tệ nhất; ngưỡng ngắn chia cả những
dây vốn đã ổn. Bộ sửa chạy ở bước GRT với RC ước lượng, nên những nhánh đổi
sau đó (đi dây chi tiết, diode, sắp lại vị trí) không được nó chạm tới.
Các chân ra macro có giới hạn cap rất thấp vẫn vi phạm dù dây ngắn.

**Bài học.** Một biến sửa thường có đường cong lợi ích giảm dần; đo cả cái
được (số vi phạm) lẫn cái mất (bộ đệm, setup) ở mỗi bước, và dừng ở chỗ
cái mất tăng nhanh hơn cái được. Ngưỡng 0 của một biến OpenLane không có
nghĩa là "không giới hạn" theo trực giác: đọc log để biết công cụ đã chọn
giá trị nào (ở đây RSZ-0058 báo 6.335 µm).

**Bổ sung cho L52 (T042 lượt d).** `CTS_CLK_MAX_WIRE_LENGTH` 1000 µm (lượt
03 dùng 200 µm) chỉ thêm 3 bộ đệm trước gốc clock thay vì 15; cạnh xung ở
gốc sắc hơn, hết vi phạm slew ở gốc, hold +0,030 ns ở cả chín góc. Cùng một
biến, giá trị khác cho kết quả ngược nhau: phải đo latency gốc/lá và hold
chín góc, không kết luận từ tên biến.

### L58 — Lệnh công khai tự gọi định tuyến: lỗi của chuỗi chưa phải lỗi của ý tưởng

- **Phát hiện bởi:** Codex B (T043), Codex A rà, Claude duyệt, 2026-11-17.
  **Loại:** giới hạn của công cụ; một phần do Claude chọn API ở quyết định D1.

**Hiện tượng.** Ý tưởng "sửa slew/cap trên dây thật sau đi dây chi tiết" chưa
được thử đến nơi: `repair_design` công khai gãy ở `GRT-0232` ngay trong probe
đầu, dù đã bảo vệ 99% net bằng `dont_touch`.

**Vì sao sinh ra (chưa chứng minh).** Lệnh này tính ký sinh theo định tuyến
tổng thể (`-global_routing`) nên tự chạy lại bước định tuyến tổng thể bên trong.
Bước con đó dừng vì nghẽn. Đến đâu là nghẽn thật, đến đâu là khởi tạo guide
sai (1.000 cảnh báo GRT-0026, hàng chục nghìn driver chưa annotation), báo cáo
không phân biệt được và nói rõ như vậy.

**Cách xử lý đúng của người làm.** Dừng đúng điều kiện đã ghi trước (D1),
không sửa lén chuỗi rồi dùng lại tag, không gán số 0 cho phần chưa đo. Kiểm
trước khi chạy (hash ODB 42 và 51, mốc commit trước giờ chạy) cho phép kết luận
"chuỗi hỏng" mà không phải đoán.

**Bài học.** (1) Một lỗi ở lệnh bao có thể đến từ bước con; đọc log tìm bước
con trước khi kết luận về lệnh. (2) Probe gãy trước khi cho kết quả không chứng
minh ý tưởng sai, cũng không chứng minh ý tưởng đúng: ghi "chưa kiểm". (3) Phép
sàng lọc D3 (khoảng cách 10–16 µm, tải 0,003–0,0036 pF so giới hạn 0,0276 pF)
cho thấy 51 chân ra macro có thể sửa được về nguyên tắc; đừng vội kết luận
bất khả thi, cũng đừng vội kết luận sửa được khi chưa có tuyến hợp lệ.

### L59 — "Bảo vệ net" bằng dont_touch không giữ nguyên cell nối vào net

- **Phát hiện bởi:** Codex B (T043 probe 2), Codex B rà bằng parse TSV riêng,
  Claude duyệt từ báo cáo, 2026-11-18. **Loại:** giới hạn của công cụ.

**Hiện tượng.** Sau khi sửa điện và legalize, 221 net đã đặt `dont_touch` vẫn
khác trước sửa, dù tập chân kết nối của chúng không đổi.

**Vì sao sinh ra.** `dont_touch` trên net chỉ cấm sửa chính net đó. Cell ở hai
đầu net vẫn được đổi cỡ (ví dụ `xnor2_2` thành `xnor2_4`, đổi Cin của chân nối)
hoặc bị legalize dời, nên tải và thời gian của net đổi theo.

**Bài học.** (1) Muốn giữ một net, phải kiểm cả master và vị trí cell hai đầu,
không chỉ danh sách chân. (2) Hai lỗi độc lập (DRT-0218 và net bảo vệ đổi)
đủ chặn cổng; không cần chứng minh lỗi nào gây lỗi nào. (3) Ký sinh `-placement`
bỏ được lỗi GRT của probe 1 nhưng không làm chuỗi hợp lệ: nguyên nhân gốc của
DRT-0218 vẫn chưa xác định. Mọi con số sau sửa giữ "chưa kiểm".

### L60 — Định tuyến chi tiết (DRT) viết lại dây của các net kề: không thể giữ nguyên dây ngoài vùng sửa

- **Phát hiện bởi:** Codex A (T044 Probe 1), Claude duyệt, 2026-11-18. **Loại:** giới hạn của công cụ (giả thuyết chưa chứng minh).

**Hiện tượng.** Probe 1 giữ nguyên cell và guide của 34.727 net bảo vệ, DRT chính hoàn tất DRC 0, nhưng 101 net ngoài
target (5 clock) vẫn đổi wire; tập tên trùng nhau qua hai lượt. Cuối Probe 2 còn 105 net.

**Nguyên nhân (giả thuyết).** DRT xử lý lại các net kề vùng có thay đổi dù guide của chúng không đổi, nên không có
"sửa tăng dần trên dây". Cổng "0 net bảo vệ đổi wire" vì thế không giữ được.

**Bài học.** (1) Một cổng bảo vệ phải thử trên dữ liệu thật trước khi đặt làm điều kiện cứng, nếu không lượt đầu chỉ
đo cổng. (2) Khi không giữ được, đo hiệu quả điện thật thay vì kết luận bất khả thi. (3) Đổi cổng sau khi thấy kết quả
là rủi ro dịch mục tiêu: ghi rõ cổng nào nới, thay bằng gì, và rà độc lập.

### L61 — Cổng mới viết sau lượt trước chưa từng thử trên dữ liệu thật dễ sập, và sập sau khi đã tốn cả lượt

- **Phát hiện bởi:** Codex B và Claude, 2026-11-19. **Loại:** lỗi quy trình.

**Hiện tượng.** Cổng điện cuối của Probe 2 giả định tập tên chân clock trong hai báo cáo STA giống nhau, thật ra
khác ở 15/45 cặp (OpenSTA xuất tập dòng khác nhau). Mã ném `ValueError` ở bước STA cuối, sau 77 phút chạy.

**Bài học.** (1) Chạy cổng mới trên một bộ dữ liệu đã lưu (ví dụ báo cáo d42) trước khi chạy lượt thật. (2) Cổng
nên ghi kết quả "không so sánh được" thay vì sập. (3) Đánh giá offline trên dữ liệu đã lưu vẫn cứu được lượt, miễn là
giao thức ghi trước khi đọc số và chấm đúng dự báo đã đăng ký.

### L62 — Tiến trình giám sát chạy dưới phiên công cụ chết cùng phiên; chuỗi tự động cần canh C5 độc lập

- **Phát hiện bởi:** Quân và Claude, 2026-11-18. **Loại:** lỗi quy trình.

**Hiện tượng.** Codex A hết hạn mức giữa chừng; supervisor chạy dưới nó chết, khóa `flock` nhả, container mồ côi,
không ai canh ngưỡng bộ nhớ trong 18 phút.

**Bài học.** (1) Chạy giám sát tách khỏi phiên công cụ (`setsid` hoặc `nohup`), có thể dò lại bằng PID. (2) Khóa chung
phải gắn với container, không chỉ với tiến trình cha. (3) Chuỗi tự động dài nên đặt ngưỡng hạn mức trước khi bắt đầu.

### L63 — Rà tĩnh cả hai bên đều PASS, nhưng lỗi chỉ lộ khi chạy: thử cổng và đồ thị khóa trên chính công cụ, không chỉ trên dữ liệu

- **Phát hiện bởi:** Gemini (thu kết quả) và Claude, 2026-11-19. **Loại:** thiếu kiểm bằng công cụ thật.

**Hiện tượng.** Đề T045 được Codex B rà hai lần (PASS) và kết quả được Gemini rà (PASS), nhưng ECO 1 gãy sau 18 phút vì việc khóa
`dont_touch` làm bộ sửa không thể ngắt chân của driver bị khóa.

**Bài học.** (1) Rà tĩnh kiểm mã và dữ liệu, không kiểm hành vi của `repair_design`; một thay đổi lựa chọn vùng sửa nên có một lần
thử rất nhỏ trên công cụ thật (một net) trước khi trả cả lượt. (2) PASS của hai người rà độc lập không bảo đảm lượt chạy thành công:
chỉ bảo đảm nhất quán với đề. (3) Ghi ngân sách theo lượt chạy thật, không theo số vòng rà.

### L64 — Script Python gọi API công cụ chưa từng chạy thử: chạy thử khô bằng đúng binding trước khi trả một lượt (một net cũng vậy)

- **Phát hiện bởi:** Codex A và bên rà, 2026-11-20. **Loại:** thiếu kiểm bằng công cụ thật (lặp lại L61 và L63).

**Hiện tượng.** Bài thử "một net" được thiết kế để rẻ và an toàn, nhưng cả hai lần chạy chết vì script gọi hàm không có trong binding Python ghim
(`dbWireDecoder.getPoint_ext`, `dbBlock.getDb`). Mỗi tag đã dùng một lần nên mất cả hai lượt mà chưa đo được gì.

**Nguyên nhân.** Script viết theo trí nhớ API của một phiên bản khác, rà tĩnh không bắt được tên hàm sai, và quy tắc "mỗi tag một lần" biến lỗi gõ thành mất ngân sách.

**Bài học.** (1) Trước khi tiêu tag, chạy script trong cùng image trên một bước vô hại (chỉ đọc ODB: liệt kê master, giải mã một dây) và chỉ tiêu tag khi bước đó chạy sạch.
(2) Đọc header/binding ghim (`dir()` của đối tượng) thay vì nhớ API. (3) Lỗi Tcl không ném ngoại lệ Python (`STA-0564`): kiểm đầu ra Tcl, không giả định lỗi sẽ dừng script.
(4) Ngân sách tính theo lượt chạy thật; bài thử nhỏ cũng cần một lần chạy khô không tính ngân sách.

### L65 — `wait` trần cộng `exec > >(tee ...)` treo script vô hạn: chờ theo PID

- **Phát hiện bởi:** Quân và Claude, 2026-11-20. **Loại:** lỗi script điều phối.

**Hiện tượng.** Runner họp T046/T047 ghi log bằng `exec > >(tee -a "$LOG") 2>&1`, chạy bốn AI nền rồi gọi `wait` không đối số. Cả bốn AI
đã viết xong file nhưng script không bao giờ đi tới bước commit.

**Nguyên nhân.** `>(tee ...)` là một tiến trình con (process substitution). Trên bash 5.2, `wait` không đối số chờ cả tiến trình đó;
`tee` chỉ thoát khi mọi đầu ghi vào ống đã đóng, mà chính shell đang `wait` lại giữ đầu ghi (stdout của nó). Hai bên chờ nhau mãi.
Claude tái hiện trên bash 5.2.21: bản `wait` trần bị `timeout 10` giết (mã 124), bản `wait "${pids[@]}"` in xong và thoát 0.

**Bài học.** (1) Luôn chờ theo PID đã lưu (`pids+=($!)`, `wait "${pids[@]}"`), không `wait` trần trong script có process substitution.
(2) Script chạy dưới `nohup` nên ghi log bằng `>>"$LOG"` ở từng lệnh hoặc hàm `say`, không cần `exec > >(tee ...)`. (3) Khi một bước
"xong mà không đi tiếp", xem cây tiến trình (`ps -ef --forest`) trước khi đổ lỗi cho AI hay mạng.

### L66 — Định nghĩa phép đo cho cổng mới phải thử trên đúng loại dữ liệu đã lưu trước khi viết đề: tâm chân macro không phải điểm đi dây

- **Phát hiện bởi:** Codex B (dừng ở B0.6) và Claude, 2026-11-20. **Loại:** lỗi đề (lặp L61, L63).

**Hiện tượng.** Đề sàng lọc T047 định nghĩa độ dài proxy là cây khung tránh vật cản, đầu mút là tâm bbox chân, cấm đi xuyên phần trong
macro. Trên d23, 196/250 liên kết có đầu mút là chân SRAM mà tâm nằm trong thân macro 0,53 µm, nên độ dài không xác định; cả sàng lọc dừng
trước khi tiêu tag nào.

**Nguyên nhân.** Chân của macro cứng (OpenRAM) là hình kim loại đặt **trong** thân, chạm cạnh; OBS phủ met1–met4 trên thân. Điểm dây
thật sự đi vào là chỗ chân chạm cạnh, không phải tâm chân. Claude viết định nghĩa theo hình dung "chân là một điểm", không thử trên một
chân macro thật nào, dù dữ liệu đã có sẵn (`macro-geometry.json` ghi bbox chân và thân).

**Bài học.** (1) Trước khi đăng ký một phép đo, chạy nó trên dữ liệu đã lưu cho **mỗi loại** đầu mút (cell, macro, IO) và đếm bao nhiêu
trường hợp không xác định; một con số khác 0 là lỗi đề, không phải kết quả. (2) Với macro cứng, đầu mút hình học phải là điểm trên biên
nơi chân chạm (đọc từ LEF), không phải tâm. (3) Sửa định nghĩa sau khi gãy thì đăng ký trước khi có số ứng viên, giữ nguyên ngưỡng, kiểm
lại trên đúng dữ liệu cũ (các liên kết đã đo được phải ra y hệt), và đặt sẵn điều kiện dừng để không sửa vòng vòng.

### L67 — Cận hình học của một bố cục không phải bất khả thi toàn cục; lỗi công cụ cũng không phải bằng chứng bất khả thi

- **Phát hiện bởi:** codexA và codexB (họp T049), 2026-11-20. **Loại:** lỗi đề (Claude viết đề họp T049), lỗi suy luận.

**Hiện tượng.** Đề họp T049 ghi "kết luận tạm": giữ 16 macro, kiến trúc bank và RTL thì dây dài giữa chân macro cố định là cận dưới hình học,
đổi bố cục hay phân cụm cell "không rút được", và gọi nguồn của 122 liên kết hai bank là "122 flop". Cả hai AI trả bài đều bác: cận 834–1150 µm
chỉ tính trên bố cục d; trên s2 cùng 122 cặp chân cách nhau 304,26 µm; nguồn là 43 `dfxtp` + 79 `a22o_2` (52 chân nguồn phân biệt).

**Nguyên nhân.** Một cận dưới luôn đi kèm giả thiết: vị trí chân của **một** bố cục (d), mô hình 2D cấm xuyên thân macro, và chỉ đo **chiều dài**
đường nối. Khi chuyển câu "trên d, đoạn nối dài ít nhất 834 µm" thành "không cách nào sửa được", Claude đã bỏ cả ba giả thiết: bố cục khác đổi
vị trí chân; met5 không có OBS (dù có strap nguồn, nên chưa chứng minh được đường); và tiêu chí (e) đo **tải và slew của từng driver**, không đo
chiều dài, nên buffer chia dây vẫn có thể làm mỗi đoạn sạch dù tổng chiều dài không đổi. Song song, các lượt T043/T045/T046 gãy vì
`GRT-0232`, `ODB-0370`, sai tên hàm Python: đó là lỗi công cụ/script trước khi chèn buffer, không phải phép đo vật lý nào cả.

**Ví dụ bằng số.** `bank2/bank6 din0[11]` trên d: 557,60 + 2 × 179,71 = 917,02 µm. Net `_16400_` dài 1239,02 µm có Cwire 0,193091 pF; nếu
chia đôi, mỗi nửa khoảng 0,10–0,11 pF, dưới trần 0,2 pF (ước lượng của codexA, chưa gồm via/coupling, chưa kiểm). Cận chiều dài không đổi, tải từng đoạn thì đổi.

**Bài học.** (1) Mỗi khi viết "bất khả thi", ghi kèm giả thiết của cận (bố cục nào, mô hình nào, đại lượng nào) và kiểm xem tiêu chí có đo **đúng
đại lượng đó** không. (2) Một phản ví dụ (s2: 304 µm) đủ để bác câu phổ quát; trước khi viết đề, thử tìm phản ví dụ trên dữ liệu đã có. (3) Lượt gãy vì
công cụ ghi là CANNOT-VERIFY hoặc "chưa thử đúng", không cộng vào bằng chứng "không làm được". (4) Gọi tên đúng loại cell trong netlist (flop hay cổng
tổ hợp) trước khi dựa vào nó để lập luận.

**Câu trả lời phỏng vấn.** "Cận dưới tôi tính chỉ nói đường nối trên bố cục đó dài ít nhất bao nhiêu; tiêu chí lại đo tải từng driver. Nên cận đó loại
được các cách chỉ dời cell trên bố cục d, nhưng không loại được buffer chia dây hay một bố cục khác."

### L68 — Người làm thêm một luật ngoài đăng ký vào phép dựng: số đo đúng nhưng không còn là phép thử đã đăng ký

- **Phát hiện bởi:** Codex A (rà T048), 2026-11-20. **Loại:** lỗi thực hiện, bắt được ở rà độc lập.

**Hiện tượng.** Đề T048 định nghĩa cụm mức 2 (cell chưa gán có mọi hàng xóm mức 1 thuộc cùng cụm) và cấm thêm luật gán. Script của người làm tự thêm
điều kiện "có hàng xóm là cell chung thì bỏ", làm K2 có 226 cell thay vì 230. Bên rà dựng lại cụm độc lập từ netlist, ra 230 và chỉ đúng 4 cell thiếu.

**Nguyên nhân.** Luật thêm vào trông "an toàn" (không dời cell dính vào cell chung) nên người làm không coi là thay đổi đề; báo cáo cũng không nêu nó.
Lỗi không làm sai số đo nào trên DEF đã lưu, chỉ làm DEF đó không còn là K2 theo đề.

**Bài học.** (1) Bên rà phải **dựng lại tập đầu vào** từ dữ liệu gốc theo đúng chữ của đề, không chỉ đo lại trên tập người làm đưa. (2) Một số đo đúng trên
đối tượng sai không thay được số trên đối tượng đúng: ghi "K2 đã lưu (226 cell)" và "trần 230 cell: chưa kiểm", không gộp. (3) Kết luận dừng vẫn có thể
đứng nếu có một lập luận không phụ thuộc phần sai (ở đây: 122 liên kết giữ neo ở mọi K nên G2 trượt). (4) Khi viết đề, liệt kê rõ ca biên của luật gán
(cell chung, cell kề cell chung) để người làm khỏi phải tự quyết.

### L69 — Thêm một tầng đệm clock cho một nhóm lá thì độ trễ tầng đó cộng thẳng vào skew: tính ngân sách trước khi đề xuất

- **Phát hiện bởi:** agy (T052-fix4-A, offline, 0 tag), Claude duyệt 2026-11-28. **Loại:** giả thuyết của Claude bị luật đăng ký trước bác bỏ.

**Hiện tượng.** Claude đề xuất bỏ C600 (`CTS=600`, lệch `+0.8106 / +0.4299 ns` so với trần `0.50 / 0.25`), giữ cây `CTS=1000` của d36 và chỉ chèn
clkbuf tại chỗ trên 4 root clock và các net clock dài. Cả 6/6 biến thể đều FAIL. Biến thể gần nhất là V4 (17 `clkbuf_16`, chia ở điểm giữa route):
`latency_delta +0.5753`, `skew_delta +0.5333`, `ff_hold -0.0140 ns`. Phân rã G40 trên C600 cho thấy phần tăng `+0.2511 ns` cũng có cùng cơ chế:
5 `clkbuf_8` chèn trên 4 root clock làm 130 lá chậm thêm `+0.14..+0.26 ns`, còn 2871 lá kia gần như đứng yên.

**Nguyên nhân.** Cổng đo `(max-min)` của độ trễ lá so với BASE. Chèn một tầng đệm vào nhánh chỉ có một nhóm lá (ở đây là chân clk của macro SRAM)
thì làm chậm đúng nhóm đó thêm khoảng độ trễ một tầng ở góc ss. Con số này đã sát hoặc vượt trần skew 0.25 ns, và khoản giảm trễ dây không bù được.
Nhánh bị chậm thêm còn làm phía capture trễ hơn, nên hold ở góc ff âm.

**Bài học.** (1) Trước khi đề xuất sửa clock bằng cách thêm tầng đệm cho một nhóm lá, phải ước lượng độ trễ một tầng ở góc xấu nhất rồi so với trần skew.
Nếu vượt, cách sửa phải giữ nguyên số tầng (tăng cỡ driver, đổi luật đi dây) hoặc cân lại cả cây. (2) Luật chọn ghi trước khi đo (hash `185c654c…`,
ghi lúc 19:25, trước biến thể đầu tiên lúc 19:55) làm kết quả "không biến thể nào đạt" đáng tin. Không nới luật sau khi thấy số. (3) Khi giao việc cho agy:
lệnh `agy -p` phải chạy ở dấu nhắc bash, không dán vào ô chat của một phiên TUI agy đang mở. Nếu terminal đặt `HOME` riêng cho agy, dùng đường dẫn
tuyệt đối thay cho `~`.

### L70 — ECO "chỉ chèn vài cell" vẫn có thể sửa cả chip: phải kiểm bất biến của mọi cell không được phép đổi

- **Phát hiện bởi:** agy (T052-fix4-A3, chẩn đoán offline), 2026-11-29. Cả bên rà mã (codexA) lẫn Claude đều đã bỏ sót. **Loại:** tác dụng phụ của công cụ.

**Hiện tượng.** A2 nhân bản 4 driver clock (thêm 7 cell). Số clock rất đẹp (`lat_Δ −0.0212`, `skew_Δ −0.0055`), nhưng cả 6 biến thể đều dính cùng 3 slew data mới
`0.7945 > 0.75`, trên một net không liên quan tới clock. Chẩn đoán A3: không cell baseline nào bị dời, nhưng **16.201/115.452 cell bị đổi hướng**
(FN→N 8139, S→FS 8062). `_33893_` đổi FN→N làm chân B dịch 1.655 µm qua mép GCell, dây dài thêm 6.9 µm và slew tăng 0.047 ns. A3 khóa mọi cell baseline
(0 dời, 0 đổi hướng) thì cả 3 slew biến mất, còn số clock gần như giữ nguyên (`lat_Δ −0.0228`, `skew_Δ +0.0025`).

**Nguyên nhân.** Worker A2 gọi `detailed_placement` trên toàn khối để hợp lệ hóa vài clone. Bước này được phép lật hướng cell trong cùng hàng, và audit
của A2 chỉ đếm cell bị **dời** chứ không đếm cell bị **đổi hướng**. Bên rà mã đọc đúng logic đo clock nhưng không hỏi "bước này còn đụng vào cái gì khác".

**Bài học.** (1) Sau mọi ECO, so cả bố cục với nền: vị trí, hướng, trạng thái và master của **mọi** cell không thuộc danh sách được sửa, và đòi
đúng bằng 0. (2) Khi một lỗi lạ xuất hiện giống hệt nhau ở mọi biến thể, nó thường đến từ khung chung (worker, legalize), không đến từ biến số đang thử.
(3) Không gọi một kết quả là đạt khi chưa giải thích được tác dụng phụ của nó, kể cả khi số chính rất đẹp.

### L71 — Hai cách sửa đúng khi đo riêng có thể trượt khi ghép: GRT toàn chip làm số đo của nền này không mang sang nền khác

- **Phát hiện bởi:** agy (T052-fix4-I, offline), codexB rà lại và khớp, 2026-11-29. **Loại:** giả định "cộng được" của Claude bị số đo bác bỏ.

**Hiện tượng.** Đo riêng thì từng phần đều tốt:
- Bộ sửa dữ liệu của B trên d36 cho cận zero-margin `55S/42C`, trong đó data_long chỉ `1S/5C`.
- Clone clock K1 trên d36 đạt mọi cổng số học C600.

Ghép K1 rồi chạy G40 của B (320 root) thì cận thành `70S/46C`: data_long tăng lên `16S/9C`, với 9 đoạn dài hơn 680 µm. Timing clock vẫn đạt
`gates.json` (`lat_Δ 0.046`, `skew_Δ 0.022` so d39), nhưng lá ngoài 4 root lệch tới `0.058 ns` so với K1, vượt mức `0.03` đã đăng ký.

**Nguyên nhân.** Mỗi bước gọi lại `global_route` cho toàn chip. Bản thân K1 đã làm đổi guide của khoảng 3.782 net dữ liệu (codexA), ví dụ `net9130`
931.5 → 1186.8 µm. Pass-2 của B chỉ tách một lần dựa trên guide **trước** khi chèn. Sau khi chèn 556 buffer, GRT chạy lại, một số đoạn giãn qua 680 µm,
và trunk clock cũng đổi tuyến.

**Bài học.** (1) Số đo sau GRT là của đúng nền đó. Đổi nền (thêm vài cell clock) là phải đo lại, không cộng kết quả hai lần đo riêng. (2) Cách sửa dựa
trên guide phải lặp tới khi hội tụ: chèn, chạy GRT lại, kiểm lại, với số vòng tối đa đăng ký trước. Một lượt là chưa đủ. (3) Muốn các bước không ảnh hưởng
lẫn nhau thì cần cơ chế giữ tuyến, ví dụ chỉ route lại các net bị sửa, chứ không chỉ khóa cell.

### L72 — "Bất khả thi" tính bằng tay vẫn cần một phép chạy: nhóm C hóa ra làm được

- **Phát hiện bởi:** agy (T052-fix4-H, offline), codexA rà và khớp số stub, 2026-11-29. **Loại:** kết luận bất khả thi sớm của hai bên phân tích.

**Hiện tượng.** B và codexB đều tính rằng 3 root nhóm C (tensor bank 3) bất khả thi kể cả khi đổi halo, vì chân met4 trùm sang GCell 371.
H chạy thật với halo 18.5 µm chỉ cho buffer macro_output. Kết quả: hàng `Y=2537.76` hướng MX lấn halo 0.96 µm, đưa chân A vào GCell 368, guide còn 20.7 µm.
Cả **51/51** root đạt `stub ≤ 25`, và cận zero-margin trên d36 giảm từ `55S/42C` xuống `55S/5C`. Không có overflow, setup còn tăng 0.22 ns.

**Nguyên nhân.** Phép tính tay chỉ xét một cách đặt hướng mỗi hàng và một cách đếm GCell nguồn. Hướng thật của hàng và GCell mà GRT chọn cho chân khác với giả định.

**Bài học.** Như L67: một phép tính hình học trên một giả định cụ thể chỉ cho cận của giả định đó. Muốn ghi "bất khả thi" phải nêu rõ giả định và,
nếu rẻ, chạy thử. Lần này đổi halo được tách thành một nghiên cứu offline riêng, không sửa gì đã đóng băng; dùng nó trong r4 hay không vẫn do Quân quyết.

### L73 — Lặp tới hội tụ chỉ có nghĩa khi bước sửa không làm xáo phần đã ổn; PASS "đẹp nhất" có thể nhờ một cơ chế ngoài flow chuẩn

- **Phát hiện bởi:** agy (T052-fix4-I2, offline), codexA rà và tính lại khớp JSON, 2026-11-29. **Loại:** vòng sửa phá phần đã đạt; kết quả phụ thuộc cơ chế thử nghiệm.

**Hiện tượng.** Trên nền K1, với halo 18.5 µm cho macro_output và Pass-2 lặp tối đa 3 vòng:
- J1 (tách khi > 600 µm, GRT toàn chip lại mỗi vòng) không hội tụ: chèn 87/29/13 buffer, đoạn dài nhất cuối vòng vẫn 745 µm, clock Δ ngoài 4 root 0.049 ns. FAIL.
- J2 (ngưỡng 560 µm) cũng không hội tụ, nhưng dư biên đủ để PASS: 704 buffer, cận zero-margin `54S/0C`, clock Δ 0.026 ns.
- J3 (ngưỡng 600 µm, GRT tăng dần, giữ nguyên tuyến clock) hội tụ sau 157/1/0 buffer. Kết quả `54S/0C`, clock Δ đúng 0, và không chân vi phạm cũ nào xấu thêm.

**Nguyên nhân.** Mỗi lần GRT toàn chip chạy lại, nó định tuyến lại cả những net không bị sửa. Vì vậy đoạn vừa tách đạt ngưỡng lại bị giãn ra, và tuyến clock cũng đổi (L71).
Khi nhiễu do định tuyến lại lớn ngang khoảng dư biên (600 so với 680 µm), vòng lặp không thể hội tụ. Có hai cách thoát: tăng khoảng dư (J2), hoặc bỏ nhiễu đi (J3).

**Xung đột.** J3 thắng theo luật chọn, nhưng sạch được là nhờ `openroad_incremental_grt`. Cơ chế này chưa từng được tái lập trên flow chuẩn 38→39→40, mà flow chuẩn chạy GRT toàn chip, tức hành xử như J2.
codexA còn chỉ ra hai điểm:
- Kiểm hội tụ coi số đo bị thiếu là 0 (`.get(nn, 0.0)`), nên có thể báo hội tụ giả.
- Ngưỡng clock bị so sau khi làm tròn 6 chữ số.
Cả hai chưa làm sai kết quả lần này.

**Bài học.** Báo PASS phải kèm cơ chế tạo ra nó. Nếu cơ chế đó nằm ngoài flow sẽ chạy thật, phải ghi thêm một phương án dự phòng đã PASS bằng cơ chế chuẩn; ở đây là J2.
Kiểm hội tụ phải coi dữ liệu thiếu là lỗi, không phải "sạch". So ngưỡng phải dùng giá trị thô, chỉ làm tròn khi in ra.

### L74 — ECO đặt trước các bước chuẩn sẽ bị chính các bước đó sửa lại: phải đo ở điểm mà flow thật đi qua

- **Phát hiện bởi:** agy (T052-fix4-I3, offline, chạy từng step OpenLane 2.3.10 bằng `openlane.steps run`), 2026-11-29. **Loại:** sàng lọc đo ở điểm không phải điểm cuối của flow.

**Hiện tượng.** Ngay sau khi chèn (trước các bước chuẩn), J2, J3 và J4A đều PASS: `54S/0C`, L70 bằng 0, và J3/J4A có clock Δ = 0.
Sau đó chạy tiếp đúng các bước chuẩn của T042-d sau d36: DiodesOnPorts, RepairAntennas, ResizerTimingPostGRT, rồi STA 3 góc. Kết quả: mọi biến thể đều FAIL.
- Cận zero-margin lên 74–86S, 20–33C.
- Clock Δ ngoài 4 root lên 0.048–0.084 ns.
- Có 57–78 cell FIRM bị mở khóa, dịch hoặc lật, gồm cả `T052_clone_5`.

**Nguyên nhân.** Thủ phạm không phải repair timing: ResizerTimingPostGRT chỉ thêm 2 cell hold. Thủ phạm là `RepairAntennas`.
Bước này chèn khoảng 1.450 `diode_2`, rồi chạy `dpl.tcl` và `optimize_mirroring` để hợp lệ hóa vị trí. Việc đó dịch khoảng 450 cell và lật khoảng 290 cell, kéo theo buffer vừa chèn và cell clock, nên tuyến clock đổi theo.

**Xung đột.** Mọi phép sàng lọc trước đó (A..I2) đều đo ngay sau khi chèn, tức là trước bước mà flow thật chắc chắn đi qua. J3 "sạch tuyệt đối" chỉ đúng tại điểm đó.

**Bài học.**
- Sàng lọc một ECO phải chạy tới đúng điểm sẽ đo thật, tức là qua mọi bước chuẩn nằm sau vị trí chèn. Nếu không, kết quả chỉ là cận cho một flow không tồn tại (cùng họ với L70, L71).
- Có hai cách sửa, cả hai đều phải chứng minh offline trước:
  - khóa `FIXED`/`dont_touch` các cell ECO và cây clock trước RepairAntennas, rồi kiểm dpl có tôn trọng các cell đã khóa;
  - dời điểm chèn ra sau bước 39, để chỉ còn DRT phía sau.
- Pin access cho 51 buffer halo 18.5 đã sạch (`pin_access`, 0 chân không có access point). Đây là bằng chứng mới, nhưng chưa thay được DRT.

### L75 — Một bất biến không có đối chứng có thể bất khả thi ngay từ đầu: hãy chạy nền qua cùng chuỗi bước trước

- **Phát hiện bởi:** codexA và codexB (T052-fix4-I4A/I4B; codex viết pipeline, Claude chạy container), 2026-11-29. **Loại:** luật kiểm không tách được tác động của flow khỏi tác động của ECO.

**Hiện tượng.**
- **H-A** (khóa mọi cell, rồi gọi `repair_antennas` mỗi lần 1 vòng): biến thể đã đăng ký FAIL thật, nhưng do lỗi của wrapper chứ không phải giới hạn bản chất của H-A.
  - Wrapper đổi trạng thái của 81.085 cell từ `LOCKED` sang `FIRM`. `remove_fillers` chỉ miễn cell còn `LOCKED`, nên đã xóa 7.414 endcap mỗi ca. Guard bắt đúng lỗi này.
  - Cùng 2–3 net bị chèn thêm diode qua 8 vòng (1→8 diode mỗi net). Ratio và layer không được lưu nên chưa biết vì sao; chỉ chắc rằng vi phạm vẫn còn đến đầu vòng 8.
  - codexB đánh giá bản sửa (giữ `LOCKED` theo trạng thái gốc, chỉ nâng `PLACED`→`FIRM`) vẫn đáng thử. Tuy vậy 1.300–2.000 diode mới vẫn làm L70 FAIL nếu allowlist rỗng.
- **H-B, đối chứng:** chỉ chạy K1 (chưa có data ECO) qua các bước chuẩn 37→38→39. Kết quả: thêm 2.326 diode (18 cái trên clock) và 2 hold cell, dịch 711 cell, lật 385 cell. Như vậy L70 theo nghĩa "cell nền không đổi" đã FAIL trước khi chèn bất cứ thứ gì.

**Nguyên nhân.** L70 (L70) được viết như thể flow không chạm vào nền. Thực tế mọi run thật, kể cả T042-d, đều đi qua RepairAntennas và DPL, nên luôn có diode mới và cell bị dịch.
H-A cố ép flow chuẩn tuân theo bất biến đó và làm hỏng chính flow. H-B cho thấy luật này không thể đạt được với bất kỳ ứng viên nào nếu không có đối chứng.

**Bài học.**
- Trước khi dùng một bất biến để loại ứng viên, chạy **nền đối chứng qua đúng chuỗi bước** và kiểm bất biến trên nền đó. Nếu nền cũng FAIL thì luật đang đo flow, không đo ECO.
- Muốn đo đúng tác động ECO, phải viết lại luật theo kiểu so ứng viên với đối chứng đã đi cùng chuỗi bước. Đổi luật như vậy là đổi định nghĩa, nên cần Quân duyệt trước khi chạy, không được sửa sau khi đã thấy số.
- Khóa toàn bộ placement để chống bước chuẩn là sai hướng: nó chặn luôn những gì bước đó cần làm hợp lệ (diode, filler, endcap).

### L76 — Khóa và đo phải hiểu đúng thứ mình chặn: dont_touch chặn cả việc nối dây, net chỉ có via đo ra 0, diode khớp theo tên không phải là "cùng một cell"

- **Phát hiện bởi:** codexA (T052-fix4-I5A FIX1–FIX3; codex sửa, Claude chạy container), 2026-11-30. **Loại:** lỗi hiện thực wrapper và bộ chấm; không đổi luật.

**Hiện tượng.**
- Lượt 2 của H-A2: Resizer dừng ở cả 4 ca với lỗi `ODB-0370 Attempt to disconnect iterm of dont_touch instance _41477_`.
  - Wrapper đặt `dont_touch` lên khoảng 117 nghìn cell để chống resize. Nhưng sửa hold cần chèn buffer trước chân D, tức là phải ngắt một chân của cell đó, và `dont_touch` cấm luôn thao tác này.
  - H-B (bước 39 chuẩn) cũng gặp đúng 2 endpoint hold này và chèn 2 buffer mà không resize cell nào.
  - Cách sửa: chỉ khóa vị trí (LOCKED/FIRM), rồi kiểm master/XY/orient sau từng lệnh.
- Lượt 3: bộ chấm dừng cả ca vì có 10 net ECO dài 0 µm (`T052_buf_37/39/…/265_out`).
  - Guide của các net này là một ô vuông 6,9 µm, segment GRT chỉ là một via tại chỗ. Cách cộng chiều dài thì bỏ qua ô vuông, nên ra 0.
  - Sửa: phép đo thiếu thì gate đó ghi CHƯA KIỂM, ứng viên không được PASS, nhưng các rule khác vẫn được chấm. Không thay số 0 bằng số ước lượng.
- R1 của A600/A560 báo khoảng 2.010 khác biệt so với đối chứng. Khi tách ra thì tất cả là diode `ANTENNA_*` do repair thêm: cùng tên nhưng là cell khác ở chỗ khác, hoặc chỉ có trong C. Chỉ có 15 khác biệt trên cell logic, và đó là đúng 15 swap trong whitelist.

**Bài học.**
- Cờ khóa của công cụ thường chặn rộng hơn mình nghĩ. `dont_touch` chặn cả nối hoặc ngắt pin, không chỉ resize. Muốn bảo toàn thì khóa đúng thuộc tính cần giữ, và kiểm lại sau mỗi lệnh.
- Một phép đo bằng 0 có thể có nghĩa là "chưa đo được", không phải "bằng không". Bộ chấm phải ghi null và FAIL, không được dừng cả lượt, cũng không được coi là đạt.
- So hai bản layout theo tên cell chỉ có nghĩa với cell có từ trước. Cell do flow sinh ra với tên đánh số tuần tự (`ANTENNA_n`) không phải "cùng một cell" giữa hai lượt chạy. Theo câu chữ, R1 v2 vẫn FAIL; diễn giải lại thì phải là luật mới và Quân duyệt trước khi chấm.

### L77 — Đo bằng guide GCell làm tròn chiều dài; tên có escape gây lỗi ba lần liên tiếp; một PDK thiếu model thì luật "phải đo được" không thể đạt

- **Phát hiện bởi:** codexA và codexB (T052-fix4-I7A/I7B; codex viết, Claude chạy container), 2026-11-30. **Loại:** giới hạn phép đo và lỗi hiện thực, không đổi luật.

**Hiện tượng.**
- 125/128 net "chưa đo" của B600 không phải stub ngắn. Đó là các net đi vào chân input của SRAM. LEF `sky130_sram_2kbyte_1rw1r_32x512_8` (cả bản VLSIDA, efabless lẫn fossi) không có `ANTENNAGATEAREA`, nên `check_antennas` không có gate nào để tính. Vì vậy R4′ v3 không thể PASS với bất kỳ ứng viên H-B nào.
- Lỗi tên có escape (`rdata\[3\]`, `dout\[0\]\[11\]`) xảy ra ba lần: calibration I7A attempt 1, cận zero-margin I7A attempt 3, và trước đó là tie cell ở I5A. Mỗi lần, guard đều bắt được, nhưng đã tốn một lượt chạy.
- Ba net ECO đo ra 0 µm theo guide. Đo bằng local DRT thì được 2,665 / 5,065 / 4,88 µm. Trước đó bộ chấm cũ đã tự ước 2,91 / 6,21 µm, mà không ghi rõ đó là số ước lượng.
- Chiều dài theo guide bị làm tròn theo GCell 6,9 µm: cả 51 nhánh macro_output đều ra 20,7 µm. Khi đo bằng dbWire, các nhánh này dài 21,4–32,4 µm, và **35/51 nhánh vượt stub 25 µm**. Cận zero-margin đổi từ 54S/0C thành 54S/35C.
- Local DRT ở attempt 2 chạy 3 giờ không ra kết quả vì vẫn xử lý guide toàn chip. Attempt 3 xóa tạm guide của các net ngoài subset, và mỗi ca chỉ còn 87 giây.
- Binding SWIG lệch với test giả lập hai lần: phép so `==` giữa hai proxy net, và `getDirtyNets()` trả về đối tượng không lặp được.

**Bài học.**
- Trước khi đặt luật "mọi net phải đo được", kiểm xem PDK có đủ dữ liệu để đo không. Thiếu model là giới hạn của dữ liệu, không phải lỗi của ứng viên.
- Một phép đo có độ phân giải thô (GCell 6,9 µm) không dùng được để kiểm ngưỡng mịn (25 µm) khi số đo nằm sát ngưỡng. Phải đo bằng hình học thật.
- Chuẩn hóa tên ngay ở biên giữa OpenDB và dữ liệu kế hoạch, bằng một hàm dùng chung. Thêm vào test fixture tên bus một chiều và hai chiều lấy từ dữ liệu thật.
- Với API native mới, chạy một probe ngắn trên image thật trước, rồi mới chạy cả lượt. Test giả lập không chứng minh được binding.
- Mọi job EDA phải có deadline cứng và log ghi ra theo thời gian thực. Không có hai thứ này thì không phân biệt được "đang chạy chậm" với "đang kẹt".

### L78 — Route ECO cô lập sạch không có nghĩa là chip sạch; khi hạ tầng đo offline liên tục phát sinh lỗi mới thì đã đến lúc dừng sàng lọc

- **Phát hiện bởi:** codexB viết báo cáo đóng I5–I7, codexA rà soát, Claude kiểm lại số (T052-fix4), 2026-11-30. **Loại:** giới hạn phép đo, quyết định quy trình.

**Hiện tượng.**
- B600-ARE route riêng 39 net được chọn. Phiên route đó báo overflow 0, nhưng demand chỉ 0,06%, vì phiên này không thấy tải của các net nền.
- Sau khi ghép kết quả vào guide toàn chip, overflow lên **720** (met1 521, met2 199). R6 yêu cầu overflow bằng 0.
- File guide export ra có đủ 35.133 block, dù router chỉ xử lý 39 net. Phần nền có hình học y hệt, chỉ khác thứ tự các khối.
- STA dựng từ guide báo 1059 driver không được gán ký sinh và 7504 driver chỉ được gán một phần. Đối chứng C, dù đã chạy xong, cũng bị gần như vậy (1059/7115).
- `write_db` ghi vào memfd thì hỏng. Lý do: writer tạo một file `.1` bên cạnh rồi rename, mà memfd không làm được việc đó.
- I7B mất 5 vòng sửa (FIX1–FIX5). Vòng nào cũng lộ ra một lỗi hạ tầng mới (binding, GRT, scope của guide, filesystem, annotation), chưa vòng nào cho ra verdict.

**Bài học.**
- Kiểm congestion của ECO phải làm trên toàn chip sau khi ghép. Con số của phiên route cô lập không thay được.
- Router xử lý tập nào và file export chứa tập nào là hai chuyện khác nhau. Phải kiểm riêng từng thứ.
- Đối chứng chạy xong không có nghĩa là bộ đo hợp lệ. Phải kiểm độ phủ ký sinh trên cả C trước khi diễn giải chênh lệch timing.
- File tạm phải đáp ứng đúng cách ghi của công cụ, ví dụ tạo file cạnh rồi rename. Ghi được byte vào đó chưa đủ.
- Khi mỗi vòng sửa chỉ làm lộ thêm một giới hạn đo, mà kiểm cuối vẫn là lượt chạy thật, thì nên dừng sàng lọc offline. Viết báo cáo kết quả âm, rồi đưa quyết định về plan cho người chủ dự án. Đừng làm thêm ứng viên.
- Sửa plan sau khi đã thấy kết quả phải ghi rõ là amendment sau quan sát. Không được trình bày nó như dự đoán trước khi chạy.

### L79 — `5 / 100` trong Tcl bằng 0: derate 5% bị mất mà log vẫn in "5%"

- **Phát hiện bởi:** một phiên Claude đối chiếu phép tính timing tự viết với báo cáo lượt 22, 2026-12-26. **Loại:** lỗi ràng buộc, kiểm timing thiếu bi quan.

**Hiện tượng.** Log ghi `Setting timing derate to: 5%`, nhưng `clkbuf_0_clk` có
cùng trễ 0,376 ns ở nhánh launch lẫn capture, và CRPR bằng 0. Có derate thì hai
nhánh phải lệch nhau (sau khi sửa: 0,395 và 0,358 ns).

**Vì sao.** `expr 5 / 100` chia hai số nguyên nên ra 0. Derate late và early đều
thành 1,00. Lỗi có sẵn trong `base.sdc` của OpenLane 2.3.10; LibreLane sửa ở 3.0.7.

**Ảnh hưởng.** Cùng layout lượt 22, setup từ +0,2807 thành −0,7987 ns.

**Cách sửa.** Đổi thành `/ 100.0`. Chỉ sửa ràng buộc rồi chạy lại (lượt 27) còn
xấu hơn: −1,1489 ns. Quét chín chiến lược tổng hợp cho thấy `DELAY 0` là lựa
chọn kém với khối này: −0,65 ns, so với +4,29 ns của `AREA 3`. Lượt 35 dùng
`AREA 3` và sạch.

**Bài học.**
- Dòng log in tham số đầu vào không chứng minh tham số đã có tác dụng. Hãy kiểm
  kết quả: `set_timing_derate` trong SDC cuối, hoặc trễ launch/capture của cùng cell.
- Tên `DELAY` không bảo đảm nhanh hơn `AREA`. Quét tổng hợp mất khoảng hai phút,
  nên làm trước khi chỉnh các bước sau.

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
- [ ] Chạy song song: mỗi bên có thư mục build riêng chưa? (L11)
- [ ] Mỗi đại lượng: thang bao nhiêu, cần mấy bit, lúc huấn luyện có giống lúc chạy thật? (L12)
- [ ] Test qua hết: đã tiêm lỗi để chứng minh bộ test biết FAIL? (L14)
- [ ] Test biên: đã thử giá trị sai đầu tiên, không chỉ giá trị sai xa nhất? (L14)
- [ ] Ca test: đầu ra mong đợi có trải rộng, không toàn 0 hay toàn bão hòa? (L15)
- [ ] Script đo: "thất bại" có ghi rõ lý do, tách lỗi build khỏi lỗi test? (L16)
- [ ] Quy nạp FAIL: đã phân biệt "thiết kế sai" với "thiếu bất biến phụ"? (L18)
- [ ] Formal: PASS, FAIL, UNKNOWN, hết giờ đã được báo riêng từng loại? (L19, L21)
- [ ] Mỗi giả định formal: nó làm mù những lỗi nào? (L21)
- [ ] Functional coverage 100%: đã mở báo cáo code coverage xem còn lỗ hổng? (L20)
- [ ] Thuộc tính FAIL: đã xét cả ba nghi phạm (thiết kế, thuộc tính, giả định)? (L23)
- [ ] Trước khi dừng việc: đã ghi rõ điều chưa kiểm? (L24)
- [ ] Phép thử FAIL: đã tính tay lại giá trị mong đợi trước khi nghi thiết kế? (L25)
- [ ] Đọc trạng thái ngay sau khi ra lệnh: thiết bị đã làm xong chưa? (L25)
- [ ] So từng bit với mô hình chuẩn: đã có bộ giám sát riêng cho giao thức chưa? (L26)
- [ ] Vùng địa chỉ, bit địa chỉ, kiểu ghi nào firmware chưa từng dùng? (L26)
- [ ] Báo cáo tiêm lỗi: đã tách lỗi build khỏi lỗi bị test bắt? (L27)
- [ ] Con số tăng tốc: đã ghi CPU, cờ biên dịch, bản phần mềm mốc và khoảng đo? (L28)
- [ ] Kết quả: đã ghi phiên bản công cụ, và đã chạy lại khi đổi máy? (L29)
- [ ] Testbench có dựa vào tên do công cụ tự sinh (tên lớp, tên file) không? (L29)
- [ ] Địa chỉ viết cứng trong firmware: lấy từ linker chưa, có `ASSERT` canh chưa? (L30)
- [ ] Phép tự thử có ghi bộ nhớ: vùng ghi có chắc là trống với mọi kích thước firmware? (L30)
- [ ] Con số tăng tốc: đã ghi phiên bản trình biên dịch? (L30)
- [ ] Địa chỉ viết cứng trong test: có phép kiểm nào báo khi nó hết đúng? (L30)
- [ ] Ai đó báo "xong": đĩa đã đổi gì (`git status`, `git log`, `find -newermt`)? (L37)
- [ ] Số đếm vi phạm: đã mở báo cáo gốc xem bao nhiêu dây thật, vượt bao nhiêu phần trăm? (L37)
- [ ] Slack đạt: đường tới hạn là đường trong khối hay đường qua cổng vào ra, theo ràng buộc nào? (L37)
- [ ] Chỉnh công cụ: mỗi lượt một thay đổi, có bằng chứng và dự đoán viết trước? (L38)
- [ ] So hai lượt: đã so giá trị xấu nhất và số góc, không chỉ số dòng vi phạm? (L38)
- [ ] Sửa một chỉ số: đã xem chỉ số nào khác trả giá (setup, hold, antenna, diện tích)? (L38)
- [ ] Phép kiểm dựa vào đầu ra của một lệnh con: lệnh đó hỏng thì phép kiểm có hỏng theo không? (L31)
- [ ] Đổi máy hoặc đổi phiên bản công cụ: tùy chọn và định dạng log còn đúng không? (L32)
- [ ] Có GDS, DRC và LVS sạch: slew, cap, antenna, timing đủ góc đã xem chưa? (L34)
- [ ] Hai bước của flow có tên tham số gần giống nhau: tham số mình đổi thuộc bước nào? (L36)
- [ ] Giới hạn dùng lúc tối ưu và giới hạn dùng lúc kiểm cuối: có tách thành hai file và đã xem file nào được đọc thật? (L39)
- [ ] Mã thoát 0: mọi tiêu chí đã có bằng chứng riêng chưa, có báo cáo nào thiếu không? (L40)
- [ ] Script đang chạy: có ai sửa file của nó không? (L41)
- [ ] Việc chạy dài: mã thoát có được lưu ngay sau lệnh gốc, kể cả khi phiên giám sát mất? (L42)
- [ ] Sửa antenna bằng diode: đã đo lại slew, cap, setup, hold và fanout? (L43, mục 7.25)
- [ ] Con số công suất: hoạt động lấy từ đâu, mặc định hay mô phỏng workload thật? (L44)
- [ ] Công cụ báo thành công: mọi cổng vào ra đã có ràng buộc thời gian chưa? (L45)
- [ ] Tần số báo cáo: là quét thật hay suy từ slack, và cho đường nội bộ hay cả biên? (mục 7.22, 7.27)
- [ ] Một số đếm vi phạm: phép kiểm đếm những gì, đã mở dữ liệu gốc xem từng trường hợp chưa? (L47)
- [ ] Sửa để giảm một metric: thứ mà metric đó bảo vệ có được đo lại không? (L48)
- [ ] Đổi máy chạy: đã lặp lại một lượt cũ không đổi gì để so trước chưa? (mục 7.24b)
- [ ] Gán nguyên nhân cho một chênh lệch giữa hai lượt: chênh lệch đó có lớn hơn khoảng dao động khi đổi một tham số vô hại không? (L50)
- [ ] Công cụ "không sửa được": log nói nó dừng vì đâu, và đã thử riêng bước đó chưa? (L49)
- [ ] Mang một tùy chọn OpenLane sang khối khác cỡ: đã đo lại latency clock và hold từ cổng vào chưa? (L52)
- [ ] Đổ một hiện tượng cho một bước của flow: đã đếm từ log mỗi bước thêm bao nhiêu (diode, bộ đệm), và lượt nào tách được bước đó? (L53)
- [ ] Flow chạy tới cuối: đã đọc `manufacturability.rpt` và bảng timing, không chỉ xem bước dừng? (L40)
- [ ] Một số kiểm bằng 0: log có cho thấy công cụ đã chạy xong (dòng kết thúc, báo cáo ghi sau khi kiểm, mã thoát)? (L54)
- [ ] Một bước sửa dựa trên ước lượng (GRT): đã đo lại trên dữ liệu thật (dây chi tiết)? Hai số cùng tên có đếm cùng một thứ, cùng thời điểm? (L55)
- [ ] Một biến sửa (ngưỡng dây, biên): đã đo cả cái được và cái mất (bộ đệm, setup) ở mỗi nấc? (L57)
- [ ] Cổng mới (so sánh tập tên, đếm theo chân): đã thử trên dữ liệu đã lưu trước khi chạy lượt thật? (L61)
- [ ] Net đã `dont_touch`: đã kiểm master và vị trí cell hai đầu, không chỉ tập chân? (L59)
- [ ] Script gọi API công cụ (Python binding) sắp tiêu một tag: đã chạy khô một bước chỉ-đọc trong cùng image, và đã đọc `dir()` thay vì nhớ tên hàm? (L64)
- [ ] Script điều phối chạy nền nhiều việc: chờ theo PID, không `wait` trần cạnh `exec > >(tee ...)`? (L65)
- [ ] Phép đo mới cho một cổng: đã chạy nó trên dữ liệu đã lưu với từng loại đầu mút (cell, chân macro, IO) và đếm ca không xác định trước khi viết đề? (L66)
- [ ] Sắp viết "bất khả thi": cận đó giả thiết bố cục nào, mô hình nào, đo đại lượng nào; tiêu chí có đo đúng đại lượng đó; đã thử tìm phản ví dụ; lượt gãy vì công cụ có bị tính nhầm thành bằng chứng không? (L67)
- [ ] Rà một phép dựng (cụm, tập net, manifest): đã tự dựng lại từ dữ liệu gốc theo đúng chữ của đề và so thành viên, không chỉ đo lại tập người làm đưa? (L68)
- [ ] Một probe gãy giữa chừng: đã ghi rõ phần "chưa kiểm" và không gán 0? Lệnh bao có bước con nào tự chạy lại định tuyến? (L58)
- [ ] Sắp thử sơ đồ đặt khối mới: đã có phép đo chỉ ra net nào dài, hay vẫn đang đoán? (L56)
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
| Giải mã địa chỉ (address decode) | Nhìn các bit cao của địa chỉ để biết yêu cầu thuộc vùng nào |
| Bộ chọn quyền (arbiter) | Mạch quyết định bên nào được dùng một tài nguyên chung ở mỗi thời điểm |
| Cầu nối bus (bridge) | Mạch đổi giao thức này sang giao thức khác, ở đây là native sang APB |
| RAM đồng bộ | RAM trả dữ liệu ở chu kỳ sau chu kỳ đưa địa chỉ; loại có trên FPGA và trên chip |
| 8N1 | Khung UART: 8 bit dữ liệu, không bit chẵn lẻ, 1 bit dừng |
| Lỗi khung (framing error) | Bên nhận UART thấy bit dừng bằng 0 |
| Linker script | File nói cho trình liên kết đặt code và dữ liệu vào địa chỉ nào |
| Bare-metal | Chương trình chạy thẳng trên CPU, không có hệ điều hành |
| Ngắt theo mức / theo cạnh | Yêu cầu ngắt được hiểu qua mức 1 kéo dài, hay qua khoảnh khắc đổi từ 0 lên 1 |
| Bộ giám sát giao thức (protocol monitor) | Phần của testbench chỉ nhìn tín hiệu và báo khi luật giao thức bị vi phạm |
| Kiểm hộp đen / hộp trắng | Chỉ nhìn chân ra của chip / nhìn cả tín hiệu và bộ nhớ bên trong |
| Luật Amdahl | Tăng tốc toàn bộ bị giới hạn bởi phần không được tăng tốc |
| PDK | Bộ dữ liệu của nhà máy cho một công nghệ: luật vẽ, thư viện cell, mô hình; dự án dùng sky130A |
| Standard cell | Cổng logic hoặc flip-flop vẽ sẵn trong thư viện, công cụ chỉ việc chọn và xếp |
| Floorplan, placement, routing | Định kích thước lõi và lưới nguồn; xếp vị trí cell; nối dây thật |
| CTS (clock tree synthesis) | Dựng cây bộ đệm đưa clock tới mọi flip-flop sao cho lệch pha nhỏ |
| STA (static timing analysis) | Tính trễ mọi đường bằng phép cộng, không mô phỏng; kết quả là slack |
| Setup, hold | Dữ liệu phải ổn định trước cạnh clock một khoảng (setup) và giữ sau cạnh một khoảng (hold) |
| Slack | Khoảng dư so với yêu cầu thời gian; âm là vi phạm |
| Góc (corner), PVT | Một bộ điều kiện chế tạo, điện áp, nhiệt độ và điện trở/điện dung dây; phải đạt ở mọi góc |
| SDC | File ràng buộc thời gian: chu kỳ clock, trễ ở cổng vào ra, giới hạn slew |
| Slew | Thời gian một cạnh tín hiệu chuyển mức |
| Fanout | Số chân mà một đầu ra phải kéo |
| Antenna | Dây kim loại dài tích điện lúc chế tạo, có thể làm hỏng lớp oxide của cổng transistor |
| Diode antenna | Cell nhỏ gắn vào dây để xả điện tích đó; đổi lại thêm tải cho dây |
| SPEF | File điện trở và điện dung của dây trích từ layout |
| SAIF | File ghi mỗi tín hiệu ở mức 0, mức 1 bao lâu và chuyển mức bao nhiêu lần trong một lượt mô phỏng |
| Signoff | Lượt kiểm cuối cùng trước khi coi layout là xong |
| Out-of-context (OOC) | Tổng hợp và đặt dây một khối riêng lẻ trên FPGA, chưa nối với chân chip hay khối khác |
| LUT, BRAM, DSP | Ba loại tài nguyên của FPGA: bảng tra logic, khối RAM, khối nhân |
| WNS, WHS | Slack setup xấu nhất và slack hold xấu nhất trong báo cáo Vivado |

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

### 7.6 Lượng tử hóa bằng lũy thừa của 2 (mốc M1)

Mạng được huấn luyện bằng số thực, nhưng phần cứng chỉ làm việc với số
nguyên. *Lượng tử hóa* là đổi mỗi số thực `x` thành số nguyên `x_q` theo một
*thang* cố định: `x ≈ x_q x 2^-f`. Số `f` càng lớn thì càng mịn nhưng càng dễ
tràn 8 bit.

Trong một lớp có ba thang: đầu vào `2^-fin`, trọng số `2^-fw`, đầu ra
`2^-fout`. Tích `ảnh x trọng số` có thang `2^-(fin+fw)`, bias cũng phải ở
thang đó. Muốn đưa kết quả về thang đầu ra thì dịch phải
`shift = fin + fw - fout` bit. Đó chính là trường `shift` của thanh ghi `CFG`.

Số đo thật của mạng MNIST (script tự chọn `fw` và `fout` bằng cách thử trên
1.000 ảnh huấn luyện):

| Lớp | fin | fw | fout | shift = fin + fw - fout |
|---|---|---|---|---|
| 1 | 7 (ảnh vào = điểm ảnh chia 2, tức 0 đến 127) | 7 | 5 | 9 |
| 2 | 5 | 7 | 3 | 9 |
| 3 | 3 | 7 | 2 | 8 |

Đầu ra lớp này là đầu vào lớp sau, nên `fout` của lớp 1 bằng `fin` của lớp 2.
Chỉ dùng lũy thừa của 2 thì phần cứng chỉ cần bộ dịch bit, không cần bộ nhân
thêm; đổi lại thang kém mịn hơn. Kết quả đo: 98,49%, vượt ngưỡng 97%.

### 7.7 Cộng 33 bit bằng phép toán 32 bit (mốc M1)

Theo L08, `bias + tổng tích + nửa làm tròn` cần 33 bit. Nhưng mô hình C phải
chạy được trên CPU 32 bit không có thư viện hỗ trợ số 64 bit. Gemini dùng một
đồng nhất thức để tính *một nửa của tổng* mà không bao giờ tràn:

```
half = (a & b) + ((a ^ b) >> 1)      // bằng đúng floor((a + b) / 2)
```

Vì sao đúng: ở mỗi vị trí bit, `a & b` là phần cả hai cùng có (đóng góp gấp
đôi vào tổng, nên chia 2 còn đúng một lần), `a ^ b` là phần chỉ một bên có
(chia 2 bằng cách dịch phải 1). Tổng cần 33 bit thì nửa của nó vừa 32 bit.

Ví dụ với phản ví dụ của L08: `a = 2147483647`, `b = 1`. `a & b = 1`;
`a ^ b = 2147483646`, dịch phải 1 còn 1073741823. `half = 1073741824`, đúng
bằng (2147483647 + 1) / 2, và bão hòa về 127. Cộng thẳng trong 32 bit thì đã
tràn thành số âm.

Sau đó dịch tiếp `shift - 1` bit là được kết quả dịch `shift` bit. Một lưu ý
khi bị hỏi: cách này dựa vào việc dịch phải số âm giữ dấu (dịch số học). Chuẩn
C để điều đó cho trình biên dịch tự quyết; GCC thì luôn dịch số học. Hai mô
hình viết độc lập (C dùng mẹo này, Python cộng thẳng số nguyên lớn) khớp nhau
trên 3.300 ca ngẫu nhiên, gồm cả bias ở biên int32.

### 7.8 Vi kiến trúc của bộ tăng tốc (mốc M2)

Ba file: `nna_regs.sv` (thanh ghi APB, kiểm cấu hình hợp lệ, đếm chu kỳ),
`nna_engine.sv` (máy trạng thái và đường dữ liệu), `nna.sv` (nối hai khối).

**Máy trạng thái của engine (7 trạng thái):**

```
IDLE --start--> BIAS --> MAC <--> RD_SRC / RD_WGT
                 ^        |
                 |        v
               WRITE <-- POST --(pool, còn điểm con)--> MAC
                 |
                 +--(điểm cuối)--> IDLE
```

- `BIAS`: đọc bias của kênh ra hiện tại, nạp vào bộ cộng dồn.
- `MAC`: mỗi chu kỳ một phép nhân-cộng, nếu byte cần dùng đã nằm trong bộ đệm.
- `RD_SRC`, `RD_WGT`: đọc một từ 32 bit (4 byte) của ảnh hoặc trọng số vào
  bộ đệm khi byte cần dùng chưa có.
- `POST`: làm tròn, dịch, bão hòa, ReLU; khi pool thì giữ giá trị lớn nhất
  qua 4 điểm con.
- `WRITE`: ghi một byte kết quả.

**Con trỏ thay cho phép nhân.** Công thức chỉ số trong đặc tả có ba phép nhân
(`(oh + kh) * W`, `* Cin`...). Nhưng các vòng lặp đi qua bộ nhớ theo thứ tự
đều đặn, nên địa chỉ kế tiếp luôn bằng địa chỉ trước cộng một hằng số: sang
kênh kế thì +1, sang hàng kế của cửa sổ thì + `W * Cin`. Engine giữ vài con
trỏ và chỉ cộng. Phép nhân duy nhất còn lại là `W * Cin`, tính một lần mỗi
lượt chạy.

**Bộ đệm một từ.** Cổng nhớ đọc mỗi lần 4 byte nhưng mỗi phép nhân chỉ cần 1
byte. Engine giữ lại từ vừa đọc cùng "thẻ" là địa chỉ của nó; byte kế tiếp
thường nằm trong cùng từ nên không phải đọc lại.

**Sổ chu kỳ của một ảnh MNIST** (số đo thật, ảnh đầu, bộ nhớ trả lời ngay):

| Việc | Số lần | Chu kỳ mỗi lần | Chu kỳ |
|---|---|---|---|
| Nhân-cộng | 167.872 | 1 | 167.872 |
| Đọc từ vào bộ đệm (trượt) | 98.522 | 2 (1 phát hiện trượt + 1 đọc) | 197.044 |
| Đọc bias | 1.762 | 1 | 1.762 |
| Hậu xử lý (`POST`) | 7.018 | 1 | 7.018 |
| Ghi kết quả | 1.762 | 1 | 1.762 |
| **Tổng** | | | **375.458** |

Tổng khớp đúng thanh ghi `CYCLES` cộng qua ba lớp. Bảng cho thấy hơn một nửa
thời gian là đọc bộ nhớ, không phải tính toán. Đây là chỗ đầu tiên nên tối ưu
nếu ở mốc M5 tốc độ chưa đạt mục tiêu. So với phần mềm: đã đo ở M5, xem mục
7.20 (trong SoC mỗi lần truy cập RAM thêm 1 chu kỳ, tổng thành 477.504).

### 7.9 Tiêm lỗi để thử bộ test (mốc M2)

Bộ test là một cái lưới; tiêm lỗi là cách đo mắt lưới. Mỗi lần sửa sai đúng
một chỗ trong RTL (đổi `>` thành `<`, bỏ một điều kiện, đổi một hằng số), chạy
lại test. Ba kết cục:

| Kết cục | Ý nghĩa | Việc phải làm |
|---|---|---|
| Test FAIL | Lỗi bị bắt | Không cần làm gì |
| Test PASS, hành vi có đổi | Lưới thủng | Thêm ca test (L14, L15) |
| Test PASS, hành vi không đổi | Lỗi tương đương | Giải thích vì sao không đổi; cân nhắc bỏ đoạn code thừa |

29 lỗi đã tiêm trải trên: làm tròn, bão hòa hai chiều, ReLU, pool, bốn con
trỏ địa chỉ, mở rộng dấu của bias, bộ đệm, byte được ghi, soft reset, đếm chu
kỳ, quy tắc khi busy, sáu điều kiện illegal, ngắt. Đây chưa phải code coverage
hay functional coverage (để ở M3); nó trả lời một câu hỏi khác: "nếu RTL sai ở
đây, test có kêu không".

### 7.10 Formal trong dự án này (mốc M3)

Mô phỏng thử *một số* tình huống. Formal xét *mọi* tình huống thỏa giả định.
Hai cách dùng:

| Cách | Câu hỏi nó trả lời | Kết quả có thể |
|---|---|---|
| BMC (dò có giới hạn) | Trong k chu kỳ đầu sau reset có vi phạm không? | FAIL kèm phản ví dụ, hoặc "không thấy trong k chu kỳ" |
| Quy nạp (k-induction) | Tính chất có đúng mãi mãi không? | PASS (đúng mãi), FAIL (bước cơ sở có phản ví dụ), UNKNOWN (bước quy nạp không qua) |

Ba từ hay dùng:

- `assert`: điều thiết kế phải bảo đảm.
- `assume`: điều môi trường được phép làm (ví dụ APB đi đúng giao thức).
  Giả định càng chặt thì chứng minh càng dễ, nhưng càng ít ý nghĩa.
- `cover`: yêu cầu công cụ chỉ ra *một* chuỗi chu kỳ đi tới một tình huống.
  Dùng để chắc rằng giả định không chặt tới mức không còn gì để chứng minh.

Bố cục trong `formal/`:

| Nhiệm vụ | Kiểm gì | Giả định về môi trường |
|---|---|---|
| `regs` | Khối thanh ghi đúng đặc tả, với `busy` và `finish` tùy ý | Chỉ có: `finish` kéo theo `busy` |
| `system` | Cả khối: luật cổng nhớ, soft reset, miền và thứ tự bộ đếm | RAM được phép chờ vô hạn; có soft reset |
| `progress` | Engine không đứng yên quá `2B + 5` chu kỳ | RAM chờ tối đa B = 2; không soft reset |
| `cover` | Hai tình huống chạm được | Như `system` |

**Chia để chứng minh.** File thuộc tính của engine *giả định* "start chỉ tới
khi engine rảnh và cấu hình hợp lệ". Giả định đó không được tin suông: nhiệm
vụ `regs` *chứng minh* khối thanh ghi chỉ phát start trong đúng điều kiện ấy.
Một bên giả định, bên kia bảo đảm. Lỗi tiêm "start khi đang busy" bị bắt ở
`regs` trong khi `system` vẫn PASS, đúng như cách chia này dự kiến.

**Vì sao "luôn kết thúc" đúng.** Số việc một lượt chạy phải làm:

```
E = Hout x Wout x Cout x (2 + S x (Kh x Kw x Cin + 1))     S = 4 nếu pool, ngược lại 1
```

(mỗi đầu ra: 1 lần đọc bias, 1 lần ghi, và S điểm con, mỗi điểm con gồm
`Kh x Kw x Cin` phép nhân-cộng cộng 1 bước hậu xử lý). Với MNIST:
56.784 + 117.600 + 4.030 = 178.414 việc, đúng bằng tổng các dòng trong sổ chu
kỳ ở mục 7.8 nếu không tính lần đọc trượt bộ đệm. Mỗi việc cách việc trước
nhiều nhất `2B + 5` chu kỳ, nên lượt chạy dài nhất `E x (2B + 5)` chu kỳ.

### 7.11 Môi trường UVM của bộ tăng tốc (mốc M3)

```
              +-------------------- nna_env --------------------+
  test ---->  | apb_agent (chủ động)        mem_agent (đáp lại) |
  (sequence)  |   driver --> APB --> [ DUT ] <-- cổng nhớ --+   |
              |   monitor --+                    monitor ---+   |
              |             v                               v   |
              |        nna_scoreboard  <--- DPI-C ---> nna_ref.c|
              |        nna_coverage (3 covergroup)              |
              +--------------------------------------------------+
  nna_sva: assertion đồng thời, gắn thẳng vào tín hiệu
```

- **apb_agent**: đóng vai CPU, ghi và đọc thanh ghi.
- **mem_agent**: đóng vai tensor RAM, trả lời cổng nhớ với số chu kỳ chờ ngẫu
  nhiên, giữ mảng 65.536 byte.
- **scoreboard**: khi thấy một lệnh start được nhận, chụp lại bộ nhớ, gọi mô
  hình C qua DPI-C để có đáp án, rồi khi `busy` hạ thì so cả 65.536 byte.
- **coverage**: ghi lại đã thử những cấu hình và sự kiện nào.
- **9 test**: thanh ghi, có hướng, illegal, quy tắc khi busy, soft reset, ngắt,
  chạy liền nhau, kích thước lớn nhất, ngẫu nhiên.

Chạy bằng `sim/uvm/run_uvm.sh`. Script chỉ báo PASS khi mọi công cụ trả mã 0,
mọi test in dòng kết quả với 0 sai lệch, và đủ cả hai báo cáo coverage.

### 7.12 Ba lớp kiểm chứng bù nhau thế nào

| Lớp | Mạnh ở | Yếu ở |
|---|---|---|
| Test tự kiểm Verilator (M2) | Nhanh; chạy 1.000 ảnh MNIST; so từng byte | Không đo coverage; chỉ thử tình huống đã viết |
| UVM trên xsim | Đo functional và code coverage; ngẫu nhiên có ràng buộc | Chậm; cũng chỉ thử tình huống đã sinh ra |
| Formal | Mọi tình huống; bắt lỗi ở góc hiếm (ví dụ soft reset đúng chu kỳ ghi cuối) | Không kiểm được giá trị tính toán của cả một lớp; phụ thuộc giả định |

Ví dụ thật cho chỗ bù nhau: lỗi tiêm "bỏ `!soft_reset` khỏi `finish`" không
test mô phỏng nào bắt được (hành vi nhìn từ ngoài không đổi), nhưng formal bắt
được bằng một thuộc tính nội bộ. Ngược lại, lỗi làm tròn sai chỉ có so từng
byte với mô hình C mới bắt được.

### 7.13 Ghép SoC: bản đồ địa chỉ và giải mã địa chỉ (mốc M4)

CPU chỉ có **một** cổng nhớ. Mọi thứ nó nói chuyện cùng (RAM chứa code, tensor
RAM, thanh ghi của bộ tăng tốc, UART) đều nằm sau cổng đó, phân biệt nhau bằng
địa chỉ. Khối *giải mã địa chỉ* (address decoder) nhìn các bit cao của địa chỉ
để quyết định yêu cầu này thuộc về ai.

```
                      cpu_addr[31:16]
                            |
   +----------+       +-----v------+   sel_ram     +---------------------+
   | PicoRV32 |------>|  giải mã   |-------------->| CPU RAM 32 KB       |
   |  RV32IM  | valid |  địa chỉ   |   sel_tensor  +---------------------+
   |          | addr  |            |-------------->| soc_tensor_mux      |--> tensor RAM 64 KB
   |          | wdata |            |   sel_apb     +---------------------+        ^
   |          | wstrb |            |-------------->| soc_apb_bridge      |        | cổng nhớ
   |          |       |            |   sel_none    |   PSEL[0] -> NNA ---+--------+ của NNA
   |          |<------|  gộp ready |-------------->|   PSEL[1] -> UART   |--> uart_tx
   +----------+ ready |  và rdata  |  (trả 0, báo  +---------------------+
        ^       rdata +------------+   bus_miss)
        | irq[3]  <------------------------------------ nna_irq
```

| Vùng | Địa chỉ | Điều kiện chọn trong `soc_top.sv` |
|---|---|---|
| CPU RAM 32 KB | `0x0000_0000`–`0x0000_7FFF` | `cpu_addr[31:15] == 0` |
| Tensor RAM 64 KB | `0x1000_0000`–`0x1000_FFFF` | `cpu_addr[31:16] == 0x1000` |
| NNA | `0x4000_0000`–`0x4000_0FFF` | `cpu_addr[31:16] == 0x4000` và `cpu_addr[15:12] == 0` |
| UART | `0x4000_1000`–`0x4000_1FFF` | `cpu_addr[31:16] == 0x4000` và `cpu_addr[15:12] == 1` |

Ba quy tắc cần nhớ khi viết bộ giải mã:

1. **Mỗi địa chỉ thuộc đúng một vùng.** Nếu hai vùng cùng nhận một địa chỉ,
   hai tín hiệu `ready` cùng lên và dữ liệu đọc về là của ai thì không rõ.
2. **Địa chỉ không thuộc vùng nào vẫn phải được trả lời.** CPU giữ `valid`
   cho đến khi có `ready`; không ai trả lời thì CPU treo mãi. `soc_top` trả
   `ready` sau một chu kỳ, dữ liệu đọc bằng 0, và bật `bus_miss` một chu kỳ để
   testbench biết firmware đã đi lạc.
3. **Gộp đường trả về.** Mỗi vùng có `ready` và `rdata` riêng. `cpu_ready` là
   OR của các `ready`; `cpu_rdata` chọn theo `ready` nào đang lên.

Vì sao firmware chỉ được ghi thanh ghi bằng lệnh 32 bit: đặc tả mục 4 quy định
hai ngoại vi bỏ qua `PSTRB` và coi mọi lần ghi là ghi cả 32 bit. Khi CPU ghi
một byte (`sb`), PicoRV32 chép byte đó ra cả bốn làn (`wdata = {4{byte}}`), nên
ghi byte `0x44` vào một thanh ghi 32 bit sẽ cho `0x44444444`. Firmware có một
phép thử cho đúng hành vi này (dòng `T apb ... byte=44444444`).

### 7.14 RAM đồng bộ và bus native của PicoRV32 (mốc M4)

**RAM đồng bộ** (synchronous RAM) là loại RAM có trên FPGA (block RAM) và trên
chip (SRAM macro của sky130): đưa địa chỉ vào ở chu kỳ này, dữ liệu ra ở chu
kỳ sau. Không có loại "đưa địa chỉ là ra dữ liệu ngay" cho RAM lớn. Vì thế mọi
lần truy cập RAM trong SoC này tốn **2 chu kỳ**:

```
clk       __|‾|_|‾|_|‾|_|‾|_
cpu_valid __|‾‾‾‾‾‾‾|_______     CPU giữ valid và addr cho đến khi có ready
cpu_addr  --< A      >------
ram_en    __|‾‾‾|___________     chu kỳ 1 (yêu cầu): RAM được bật, chốt địa chỉ
ram_ready ______|‾‾‾|_______     chu kỳ 2 (trả lời): ready = 1, rdata có giá trị
ram_rdata ------< D(A) >----
```

Mạch tạo ra hình trên chỉ có hai dòng:

```
ram_en    = cpu_valid && sel_ram && !ram_ready;   // yêu cầu MỚI
ram_ready <= ram_en;                              // trả lời ở chu kỳ sau
```

Chú ý số hạng `!ram_ready`. Ở chu kỳ 2, CPU **vẫn còn** giữ `valid = 1` (nó chỉ
hạ `valid` sau khi thấy `ready`). Nếu không có `!ram_ready`, chu kỳ 2 lại bị
coi là một yêu cầu mới và RAM bị truy cập lần hai (xem lỗi tiêm A06 ở L26: lỗi
này không làm sai kết quả nhưng là truy cập thừa).

Hệ quả cho tốc độ của bộ tăng tốc: ở mốc M2, testbench trả lời cổng nhớ ngay
trong chu kỳ yêu cầu (0 chu kỳ chờ) và một ảnh MNIST tốn 375.458 chu kỳ. Trong
SoC thật, mỗi lần NNA đọc hoặc ghi tensor RAM thêm 1 chu kỳ chờ. Số lần truy
cập là `98.522 + 1.762 + 1.762 = 102.046` (mục 7.8), nên một ảnh tốn
`375.458 + 102.046 = 477.504` chu kỳ `busy`. Con số đo được trong SoC khớp
đúng phép cộng này (mục 2).

### 7.15 Cầu nối bus native sang APB (mốc M4)

APB quy định mỗi lần truyền có hai pha: **SETUP** (`PSEL = 1`, `PENABLE = 0`,
địa chỉ và dữ liệu đã ổn định) rồi **ACCESS** (`PENABLE = 1`, kết thúc khi
`PREADY = 1`). Bus native của PicoRV32 không có hai pha đó, nên cần một máy
trạng thái ba bước đứng giữa (`rtl/soc/soc_apb_bridge.sv`):

```
          m_valid             (luôn)             PREADY
  IDLE ------------> SETUP ------------> ACCESS ---------> IDLE
  PSEL=0             PSEL=1              PSEL=1
                     PENABLE=0           PENABLE=1
                                         m_ready = PREADY

clk      __|‾|_|‾|_|‾|_|‾|_|‾|_
m_valid  __|‾‾‾‾‾‾‾‾‾‾‾|_______
state    IDLE | SETUP | ACCESS | IDLE
psel     ______|‾‾‾‾‾‾‾‾‾‾‾|____
penable  __________|‾‾‾‾‾‾‾|____
m_ready  __________|‾‾‾‾‾‾‾|____     một lần ghi/đọc thanh ghi = 3 chu kỳ
```

Vì sao không cần chốt (register) địa chỉ và dữ liệu trong cầu nối: PicoRV32 giữ
`mem_addr`, `mem_wdata`, `mem_wstrb` đứng yên suốt thời gian `mem_valid = 1`,
và chỉ hạ `mem_valid` ở chu kỳ sau `mem_ready`. APB lại yêu cầu đúng điều đó:
địa chỉ và dữ liệu không đổi từ SETUP đến hết ACCESS. Hai yêu cầu trùng nhau
nên cầu nối chỉ cần nối dây thẳng. Nếu CPU là loại đổi địa chỉ sớm thì phải
thêm thanh ghi chốt.

`PWRITE = |m_wstrb`: PicoRV32 không có tín hiệu "đọc hay ghi" riêng; ghi là khi
có ít nhất một bit `wstrb` bằng 1.

### 7.16 Bộ chọn quyền tensor RAM (arbiter) (mốc M4)

Tensor RAM chỉ có một cổng mà có hai bên muốn dùng: CPU và bộ tăng tốc. Luật
của đặc tả: khi `busy = 1` bộ tăng tốc giữ cổng; CPU muốn vào thì phải chờ.

```
             nna_busy
                |
   CPU  ---c_valid/c_addr--->+-----------------+
        <--c_ready-----------|                 |---ram_en/addr/wdata/wstrb---> tensor RAM
                             | soc_tensor_mux  |
   NNA  ---n_valid/n_addr--->|                 |<--------------rdata----------  (rdata đi
        <--n_ready-----------+-----------------+                                 thẳng tới cả hai)
```

Toàn bộ logic:

```
n_req = nna_busy  && n_valid && !n_ready;     // NNA chỉ được phục vụ khi busy
c_req = !nna_busy && c_valid && !c_ready;     // CPU chỉ được phục vụ khi không busy
ram_en = n_req || c_req;                      // không bao giờ cả hai cùng 1
c_ready <= c_req;                             // trả lời cho ĐÚNG bên đã hỏi
n_ready <= n_req;
```

CPU bị giữ lại nhìn như thế nào (đây chính là phép thử `T stall` của firmware):

```
nna_busy ____|‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾ ... ‾‾‾‾‾‾‾|________
c_valid  ______|‾‾‾‾‾‾‾‾‾‾‾‾‾ ... ‾‾‾‾‾‾‾‾‾‾‾‾‾|__    CPU xin đọc ngay sau khi start
c_req    _________________________________|‾‾|_____    chỉ lên khi busy đã hạ
c_ready  ____________________________________|‾‾|__    CPU đọc được giá trị NNA vừa ghi
              <-- CPU đứng yên 176.254 chu kỳ -->
```

**Vì sao trả lời phải "theo đúng bên đã hỏi".** Một cách viết lười là chỉ có
một tín hiệu `ready` chung rồi chia cho bên nào đang giữ quyền *ở chu kỳ trả
lời*. Cách đó sai khi quyền đổi chủ giữa chu kỳ hỏi và chu kỳ trả lời: yêu cầu
của NNA ở chu kỳ N, soft reset làm `busy` hạ, đến chu kỳ N+1 quyền đã về CPU
và CPU nhận nhầm câu trả lời (và dữ liệu) của NNA. Trong thiết kế này `c_ready`
và `n_ready` là hai thanh ghi riêng, mỗi cái chỉ lên khi chính bên đó đã hỏi,
nên lỗi kiểu này không thể xảy ra về mặt cấu trúc.

**Vì sao không deadlock.** CPU chờ NNA, NNA có chờ CPU không? Không: khi đang
`busy` bộ tăng tốc không cần CPU làm gì để chạy tiếp (code và stack của CPU nằm
ở RAM khác, bài học L01), và formal ở M3 đã chứng minh engine luôn tiến nếu RAM
trả lời trong số chu kỳ hữu hạn. RAM ở đây luôn trả lời sau đúng 1 chu kỳ.

### 7.17 UART 8N1 và cách testbench nhận ký tự (mốc M4)

UART gửi từng byte trên **một** dây. "8N1" nghĩa là 8 bit dữ liệu, không bit
chẵn lẻ (No parity), 1 bit dừng. Dây nghỉ ở mức 1. Một khung (frame) gồm 10
bit, mỗi bit dài `CLKDIV` chu kỳ clock, bit thấp đi trước:

```
Gửi ký tự 'A' = 0x41 = 0100_0001 (bit 0 đi trước), CLKDIV = 4:

tx  ‾‾‾‾|____|‾‾‾‾|____|____|____|____|____|‾‾‾‾|____|‾‾‾‾‾‾‾‾
         start  d0   d1   d2   d3   d4   d5   d6   d7  stop   nghỉ
           0    1    0    0    0    0    0    1    0    1
         |<4 chu kỳ>|
         <------------- 10 bit x 4 = 40 chu kỳ ------------->
tx_busy __|‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾|__
```

Mạch phát (`rtl/soc/soc_uart_tx.sv`) là một thanh ghi dịch 10 bit nạp
`{stop=1, data[7:0], start=0}`, một bộ đếm chu kỳ trong một bit, và một bộ đếm
số bit còn lại. `tx` luôn bằng bit thấp nhất của thanh ghi dịch.

Bên nhận trong testbench (`sim/soc/tb_soc.cpp`, hàm `uart_sample`) **không
dùng chung code với bên phát**: nó thấy `tx` xuống 0 thì coi là đầu bit start
ở chu kỳ `t0`, rồi lấy mẫu bit thứ `k` ở **giữa** bit đó, tại chu kỳ
`t0 + k * CLKDIV + CLKDIV / 2`. Lấy mẫu ở giữa bit là cách UART thật làm, để
chịu được sai lệch nhỏ về tốc độ. Bit dừng mà bằng 0 là *lỗi khung* (framing
error) và testbench báo FAIL.

Firmware phải đợi `tx_busy = 0` rồi mới ghi ký tự tiếp; ghi khi đang bận thì
bị bỏ qua (đặc tả). Hàm `put_char` trong `fw/main.c` làm đúng việc đó.

Khi firmware đổi `CLKDIV`, bên nhận phải đổi theo. Firmware báo trước bằng một
dòng `@DIV n` gửi ở tốc độ cũ; testbench nhận xong dòng đó thì đổi tốc độ.

### 7.18 Firmware không có hệ điều hành và không có thư viện C (mốc M4)

Trên máy tính, trước khi `main()` chạy đã có hệ điều hành và thư viện C lo đủ
thứ. Trên SoC này không có gì cả, nên firmware phải tự lo ba việc:

```
Bộ nhớ CPU RAM (32 KB) sau khi nạp firmware:

0x0000  +--------------------------+  <- PC sau reset: lệnh "j reset"
0x0010  | irq_entry (vào ngắt)     |  <- PROGADDR_IRQ của PicoRV32
        | reset: đặt sp, xóa .bss, |
        |        gọi main          |
        | .text  (mã lệnh)         |
        | .rodata (hằng, 5.384 byte|
        |          trọng số MNIST) |
        | .data, .bss (biến)       |
        +--------------------------+  <- _bss_end
        |        (trống)           |
        |           ^              |
        |         stack            |  stack mọc từ trên xuống
0x8000  +--------------------------+  <- _stack_top
```

1. **Linker script** (`fw/link.ld`) nói cho trình liên kết biết RAM ở đâu, dài
   bao nhiêu, phần nào đặt trước. Dòng `KEEP(*(.init))` ép đoạn mã khởi động
   nằm ở địa chỉ 0, nơi CPU bắt đầu chạy sau reset. Lệnh `ASSERT` làm bước
   liên kết thất bại nếu firmware lớn đến mức chừa lại chưa đầy 2 KB cho stack.
2. **Mã khởi động** (`fw/start.S`): đặt con trỏ stack `sp`, ghi 0 vào vùng
   `.bss` (C quy định biến toàn cục chưa gán phải bằng 0), rồi gọi `main`.
3. **Không có libgcc cho RV32** trên bộ công cụ này. Biên dịch với
   `-ffreestanding -nostdlib`. Hệ quả: không được dùng phép chia 64 bit (trình
   biên dịch sẽ gọi hàm `__udivdi3` không tồn tại); phép chia 32 bit thì được,
   vì RV32**M** có sẵn lệnh `divu`. Trình biên dịch vẫn có thể tự đổi một vòng
   lặp chép dữ liệu thành lời gọi `memcpy`, nên firmware tự định nghĩa `memcpy`
   và `memset`. Nếu thiếu hàm nào, bước liên kết báo `undefined reference` và
   dừng: đây là lỗi build, không phải lỗi test.

**Đo thời gian:** lệnh `rdcycle` đọc bộ đếm chu kỳ của CPU (có vì bật
`ENABLE_COUNTERS`). Trình hợp dịch chỉ nhận tên `rdcycle` khi bật thêm phần mở
rộng `zicsr`, mà điều kiện đo của đặc tả là `-march=rv32im`. Vì vậy `start.S`
ghi thẳng mã máy `.word 0xC0002573` (chính là `rdcycle a0`).

**Ngắt trên PicoRV32** không theo chuẩn RISC-V (không có `mstatus`, `mtvec`).
Nó có bốn thanh ghi phụ `q0`–`q3` và vài lệnh riêng: khi có ngắt, CPU nhảy tới
`0x10`, `q0` giữ địa chỉ quay về, `q1` giữ mặt nạ các ngắt đang xử lý; lệnh
`retirq` quay về; lệnh `maskirq` bật tắt từng ngắt (sau reset mọi ngắt đều bị
che). Trình xử lý trong `start.S` cất `t0`, `t1` vào `q2`, `q3`, ghi lại `q1`,
ghi 1 vào `STATUS.done` của NNA để hạ yêu cầu ngắt, tăng biến đếm, rồi `retirq`.

Ngắt của NNA là ngắt **theo mức** (level): dây `irq` giữ mức 1 chừng nào
`done & irq_en` còn bằng 1. PicoRV32 mặc định coi mọi ngắt là **theo cạnh, có
chốt** (`LATCHED_IRQ = 0xFFFF_FFFF`). Ghép nguồn theo mức với bộ nhận có chốt
thì một sự kiện bị xử lý hai lần: lỗi tiêm T02 ở mục 2 cho đúng
hiện tượng đó, biến đếm ngắt ra 2 thay vì 1. Vì vậy `soc_top` đặt bit 3 của
`LATCHED_IRQ` bằng 0.

### 7.19 Testbench cho cả SoC (mốc M4)

```
            +------------------------- tb_soc.cpp --------------------------+
            |  nạp firmware.bin vào CPU RAM (ghi thẳng mảng nhớ)            |
            |  ghi khối điều khiển vào tensor RAM (số ảnh, số ảnh chạy C)   |
            |                                                               |
            |   clk, resetn ----> [ soc_top: CPU + RAM + cầu nối + NNA +    |
            |                       UART, chạy firmware thật ]              |
            |                                   | uart_tx                   |
            |   bộ nhận UART 8N1 <--------------+                           |
            |        |  từng dòng                                           |
            |        v                                                      |
            |   "@IMG i"  -> nạp ảnh i vào tensor RAM, chạy mô hình C       |
            |   "R i ..." -> so 5 vùng tensor RAM với mô hình C từng byte,  |
            |                so chữ số in ra với argmax của mô hình C       |
            |   "T ..."   -> so với giá trị mong đợi của từng phép tự thử   |
            |   mỗi chu kỳ: không trap, không bus_miss, CPU không được      |
            |               xong một truy cập tensor RAM khi NNA đang busy  |
            +---------------------------------------------------------------+
```

- **Nạp thẳng (backdoor load):** testbench ghi vào mảng nhớ của mô phỏng, không
  đi qua bus. Dùng cho firmware và cho ảnh kế tiếp. Đặc tả mục 4 cho phép.
- **Bắt tay nạp ảnh:** firmware in `@IMG i` rồi đợi một ô nhớ trong khối điều
  khiển (`TBC_SEQ`) bằng `i + 1`; testbench nạp ảnh xong mới ghi ô đó. Nhờ vậy
  firmware không bao giờ chạy trên ảnh cũ, bất kể UART nhanh hay chậm.
- **Hai kiểu kiểm bổ sung nhau:** kiểm *hộp đen* (chỉ nhìn chân `uart_tx`, như
  người dùng chip nhìn) và kiểm *hộp trắng* (nhìn nội dung RAM và vài tín hiệu
  bên trong). Chỉ nhìn UART thì bỏ sót lỗi làm bẩn vùng nhớ không được in ra;
  chỉ nhìn RAM thì không biết UART có in đúng hay không.
- **Mô hình C dùng ở hai nơi khác nhau:** biên dịch cho máy chủ để testbench có
  đáp án, và biên dịch cho RV32 để chạy *trên CPU của SoC* làm bản phần mềm so
  tốc độ. Hai bản cùng một file `model/nna_ref.c`.

### 7.20 Đo tăng tốc và sổ chu kỳ trong SoC (mốc M5)

**Đo cái gì.** Đặc tả mục 10 quy định khoảng đo cho cả hai lượt:

```
Lượt qua NNA (firmware, hàm main):
  t0 = rdcycle
  lớp 1: ghi 7 thanh ghi, ghi start, thăm dò STATUS đến khi done, xóa done
  lớp 2: như trên
  lớp 3: như trên
  t1 = rdcycle            nc = t1 - t0 = 478.347 chu kỳ (ảnh nào cũng vậy)

Lượt C thuần (cùng ảnh, cùng trọng số trong tensor RAM):
  t0 = rdcycle
  nna_run(lớp 1); nna_run(lớp 2); nna_run(lớp 3)     (model/nna_ref.c trên CPU)
  t1 = rdcycle            cc = khoảng 16.070.000 chu kỳ

Ngoài khoảng đo của cả hai: chép trọng số, nạp ảnh, tìm chữ số lớn nhất, in UART.
```

Số chu kỳ của NNA **không phụ thuộc nội dung ảnh** (1.000 ảnh đều đúng 478.347)
vì engine làm cùng một dãy việc với mọi dữ liệu. Bản C thì dao động vài chục
chu kỳ giữa các ảnh do nhánh ReLU và bão hòa.

**Sổ chu kỳ của một ảnh trong SoC** (nối tiếp bảng ở mục 7.8):

| Khoản | Chu kỳ | Từ đâu ra |
|---|---|---|
| Engine, nếu RAM trả lời ngay (M2) | 375.458 | mục 7.8 |
| Thêm 1 chu kỳ chờ cho mỗi lần truy cập RAM đồng bộ | 102.046 | `98.522 + 1.762 + 1.762` lần truy cập |
| **Tổng thời gian `busy` của ba lớp** | **477.504** | thanh ghi `CYCLES`: `176.254 + 291.200 + 10.050`; testbench tự đếm số chu kỳ `busy` và ra đúng ba số này |
| CPU ghi thanh ghi, thăm dò, xóa cờ (3 lớp) | 843 | `478.347 - 477.504` |
| **Khoảng đo theo đặc tả** | **478.347** | firmware in ra |

Phần của CPU chỉ chiếm `843 / 478.347 = 0,18%`: gần như toàn bộ thời gian là
của engine. Muốn nhanh hơn nữa thì phải sửa engine (ví dụ đọc trước để bớt
98.522 lần trượt bộ đệm), không phải sửa firmware.

**Kết quả** (điều kiện: PicoRV32 RV32IM với `ENABLE_FAST_MUL`, `ENABLE_DIV`,
`BARREL_SHIFTER`; `-O2 -march=rv32im -mabi=ilp32`; bản C là `model/nna_ref.c`):

| Việc | C thuần (chu kỳ) | Qua NNA (chu kỳ) | Tăng tốc |
|---|---|---|---|
| MNIST cả mạng, trung bình 20 ảnh, C là mô hình chuẩn | 16.070.463 | 478.347 | 33,59 |
| MNIST cả mạng, trung bình 20 ảnh, C tối ưu tay (`fw/mnist_fast.c`) | 5.825.509 | 478.347 | 12,17 |
| Lớp 1 (ảnh đầu) | 7.948.271 | 176.545 | 45,0 |
| Lớp 2 (ảnh đầu) | 7.895.591 | 291.476 | 27,1 |
| Lớp 3 (ảnh đầu) | 226.484 | 10.333 | 21,9 |
| Sobel 28x28, 2 kênh ra | 2.155.132 | 47.148 | 45,7 |
| Box blur 28x28 | 1.085.024 | 24.728 | 43,9 |

Vì sao chọn nhân nhanh và dịch barrel cho CPU: đó là cấu hình làm **bản phần
mềm nhanh nhất**, nên tỉ số tăng tốc không bị thổi lên bằng cách để CPU chậm.
Giới hạn của con số này ghi ở L28.

**Luật Amdahl bằng số của dự án.** Tăng tốc toàn mạng không phải trung bình
cộng của ba lớp, vì lớp chậm nhất quyết định. Giả sử chỉ lớp 1 và 2 chạy trên
NNA, lớp 3 để C: thời gian là `176.545 + 291.476 + 226.484 = 694.505`, tăng tốc
còn `16.070.346 / 694.505 = 23,1`. Dù NNA có nhanh vô hạn ở hai lớp đầu, tăng
tốc cũng không vượt `16.070.346 / 226.484 = 71` lần: phần không được tăng tốc
là cái trần.

**Lọc ảnh (workload thứ hai).** Cùng engine, chỉ đổi trọng số: Sobel là một
lượt chạy 2 kênh ra (đạo hàm ngang và dọc), không ReLU nên đầu ra có dấu (194
trong 1.352 byte là số âm); blur dùng 9 trọng số bằng 7 và `shift = 6`, tức
`tổng x 7 / 64`, lệch `1/64 = 1,6%` so với chia 9 thật. Cả hai khớp bản C từng
byte. Kernel và địa chỉ nằm trong `fw/filters.h`, dùng chung cho firmware và
testbench để hai bên không lệch nhau.

### 7.20b Thiết kế vật lý từ con số không (đọc trước 7.21)

Mục này dành cho người chưa từng làm layout. Mọi con số lấy từ lượt 14; lượt 22 (mặc định hiện tại) có số khác chút ít, xem mục 2.0.

**1. RTL chưa phải là mạch.** RTL nói "mỗi cạnh clock, thanh ghi này nhận
tổng của hai thanh ghi kia". Nhà máy thì cần hình vẽ: mỗi lớp kim loại,
mỗi vùng silicon nằm ở đâu, tính bằng micromet. Thiết kế vật lý là việc
biến câu mô tả thành hình vẽ đó, và chứng minh hình vẽ vẫn chạy đúng ở tốc
độ mong muốn.

**2. Cell.** Không ai vẽ từng transistor. Nhà máy cho sẵn một thư viện vài
trăm khối nhỏ đã vẽ và đã đo: cổng NAND 2 đầu vào, flip-flop, bộ đệm, mỗi
loại có vài cỡ mạnh yếu. Mỗi khối là một *standard cell*. Tên như
`sky130_fd_sc_hd__nor2_1` đọc là: công nghệ sky130, thư viện `hd`, cổng NOR
2 đầu vào, cỡ 1 (yếu nhất). Công cụ tổng hợp dịch RTL thành một danh sách
cell và dây nối giữa chúng, gọi là *netlist*.

**3. Vì sao có chuyện "kịp" hay "không kịp".** Một cổng đổi đầu ra không
tức thì: nó phải nạp hoặc xả điện dung của dây và của các cổng nó kéo. Dây
càng dài, càng nhiều cổng bám vào thì càng chậm. Thư viện ghi sẵn trễ của
mỗi cell theo tải; dây thì phải vẽ xong mới biết điện trở và điện dung. Vì
vậy timing thật chỉ biết sau khi đi dây, và thường xấu hơn ước lượng lúc
đầu. Đây là lý do nhiều vi phạm ở mục 7.24 chỉ lộ ra sau bước trích dây.

**4. Flip-flop và hai luật thời gian.** Flip-flop chụp giá trị ở chân D tại
cạnh lên của clock. Để chụp đúng, D phải đứng yên một khoảng trước cạnh
(*setup time*) và một khoảng sau cạnh (*hold time*).

```text
clk      ____|‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾|____________________|‾‾‾‾
              ^ cạnh phát                              ^ cạnh nhận
D của FF nhận  ........ đang đổi ........|<- đứng yên ->|<-giữ->|
                                          setup time     hold
```

- **Setup:** dữ liệu phát ở cạnh này phải đi hết logic và tới nơi *trước*
  cạnh kế tiếp. Logic quá dài thì trượt. Chữa bằng cách giảm tần số, hoặc
  rút ngắn logic.
- **Hold:** dữ liệu mới phát ở cạnh này không được tới nơi *quá sớm* đến
  mức đè lên giá trị cũ mà flip-flop nhận còn đang chụp ở chính cạnh này.
  Logic quá ngắn thì trượt. Giảm tần số không chữa được, vì hai sự kiện
  xảy ra quanh cùng một cạnh; phải thêm trễ vào đường dữ liệu.

**5. Một đường setup tính bằng số thật.** Đường xấu nhất của lượt 14, góc
chậm nhất `max_ss_100C_1v60`, từ flip-flop `_12174_` đến flip-flop
`_12042_` (file `reports/m6/run-14/sta/max_ss_100C_1v60/max.rpt`):

```text
Dữ liệu tới nơi (kể cả thời gian clock đi tới FF phát)      21,393990 ns
Cạnh nhận: 20 ns + thời gian clock đi tới FF nhận            22,280392 ns
  trừ dự phòng sai lệch clock (uncertainty)                  − 0,250000
  trừ setup time của FF nhận                                 − 0,272570
Hạn chót                                                     21,757822 ns
Slack = hạn chót − lúc tới = 21,757822 − 21,393990 =         + 0,363833 ns
```

Dương nghĩa là kịp, dư 0,36 ns. Chú ý clock cũng mất hơn 2 ns để đi từ
chân `clk` qua cây bộ đệm tới flip-flop; cả hai phía đều cộng khoản này.

**6. Một đường hold tính bằng số thật.** Đường sát nhất, góc nhanh nhất
`min_ff_n40C_1v95`, flip-flop `_12315_` đưa đầu ra quay về chính nó
(`.../min_ff_n40C_1v95/min.rpt`):

```text
Dữ liệu mới tới nơi sớm nhất                                  1,103279 ns
Clock tới FF nhận                                             0,824180 ns
  cộng dự phòng sai lệch clock                               + 0,250000
  hold time của FF (ở đây âm)                                − 0,016399
Không được đổi trước                                          1,057781 ns
Slack = lúc tới − mốc không được đổi = 1,103279 − 1,057781 = + 0,045498 ns
```

Dư 0,045 ns: đạt, nhưng sát.

**7. Vì sao phải kiểm nhiều "góc".** Transistor chế tạo ra có con nhanh
con chậm; điện áp và nhiệt độ lúc chạy cũng đổi; dây có thể dày mỏng hơn
bản vẽ. Chip phải chạy đúng trong mọi trường hợp. Góc chậm (`ss`, nóng,
điện áp thấp) làm mọi thứ chậm nên dễ trượt setup; góc nhanh (`ff`, lạnh,
điện áp cao) làm mọi thứ nhanh nên dễ trượt hold. Hai ví dụ ở trên rơi
đúng vào hai góc đó. Dự án kiểm 9 góc: 3 bộ điều kiện transistor nhân 3
mức điện trở và điện dung dây (mục 7.21).

**8. Ba luật không liên quan tới clock nhưng vẫn phải đạt.**

- *Slew:* cạnh tín hiệu không được lên xuống quá chậm (giới hạn kiểm cuối
  0,75 ns). Cạnh chậm làm cổng sau tiêu hao nhiều và trễ khó đoán, vì thư
  viện chỉ đo cell trong một khoảng slew nhất định.
- *Cap:* một đầu ra không được kéo quá nhiều điện dung.
- *Antenna:* trong lúc chế tạo, một dây kim loại dài chưa nối xong có thể
  tích điện và phóng qua lớp oxide rất mỏng của cổng transistor. Chữa bằng
  cách gắn một diode nhỏ để xả, hoặc đổi đường dây. Không liên quan gì tới
  anten vô tuyến.

**9. Hai phép kiểm hình vẽ.** *DRC* hỏi: hình vẽ có đúng luật của nhà máy
không (dây đủ rộng, đủ cách nhau). *LVS* hỏi: hình vẽ có đúng là mạch
trong netlist không (không chập, không đứt, không thiếu cell). Hai phép
này sạch chưa nói gì về timing; timing sạch cũng chưa nói gì về hai phép
này (L34).

**10. Muốn biết điều gì thì mở file nào** (trong `reports/m6/run-14/`):

| Câu hỏi | File |
|---|---|
| Tổng quát: đạt hay chưa, diện tích, slack xấu nhất | `summary.json` |
| Slack từng góc | `timing-summary.rpt` |
| Đường setup xấu nhất đi qua những cell nào | `sta/<góc>/max.rpt` |
| Đường hold sát nhất | `sta/<góc>/min.rpt` |
| Dây nào vi phạm slew, cap, fanout | `sta/<góc>/checks.rpt`, `analysis.txt` |
| Antenna | `antenna-summary.rpt` |
| DRC, LVS | `manufacturability.rpt`, `lvs.rpt` |
| Lượt này chạy với cấu hình và ràng buộc nào | `input-config.json`, `pnr.sdc`, `signoff.sdc` |

### 7.21 Từ RTL đến GDS và các góc PVT/RC (M6)

```text
RTL → tổng hợp cell → floorplan/nguồn → placement → CTS
    → global routing → detailed routing → trích RC → STA/DRC/LVS → GDS
```

Tổng hợp chọn cổng từ thư viện; placement chọn vị trí; CTS dựng cây clock;
routing tạo dây thật. Trích RC biến hình học dây thành điện trở và điện dung
để tính trễ. GDS là hình học chế tạo, có GDS chưa chứng minh các kiểm tra đạt.

PVT là process (sai khác chế tạo transistor), voltage (nguồn), temperature
(nhiệt độ). Với thư viện đang dùng: tt/25°C/1,80 V, ss/100°C/1,60 V,
ff/−40°C/1,95 V. Mỗi bộ ghép với RC min/nom/max thành chín góc.
Kiểm cấu hình thật: `python3 -c "import json; print(json.load(open('reports/m6/run-02/resolved.json'))['STA_CORNERS'])"`.
`DEFAULT_CORNER` chọn góc mặc định cho các bước dùng nó; không thay cho việc
kiểm đủ `STA_CORNERS`. Nguồn: [OpenLane timing corners](https://openlane2.readthedocs.io/en/stable/usage/timing_corners.html).

### 7.22 Setup, hold, slack và giới hạn của Fmax ước lượng

```text
FF phát ── clock-to-Q + logic + dây ──> FF nhận
          dữ liệu cần đến trước hạn setup
          và không đổi quá sớm trong cửa sổ hold
```

Setup slack = thời điểm yêu cầu đến − thời điểm dữ liệu đến. Hold slack
= thời điểm dữ liệu đến sớm nhất − thời điểm sớm nhất được phép đổi.
Slack âm là vi phạm. Tăng chu kỳ thường giúp setup, nhưng không trực tiếp
chữa hold: hold xét dữ liệu thay đổi ngay quanh cùng cạnh clock.
Ở các góc của thiết kế này, ss làm trễ dài nên quyết định setup; ff làm trễ
ngắn nên quyết định hold. Đây là kết quả cần kiểm bằng STA, không phải quy
luật thay thế việc xét cả chín góc. Clock skew cũng ảnh hưởng cả hai.

Đọc số thật: `cat reports/m6/run-02/timing-summary.rpt`.
Ước lượng từ một lượt là `1000/(T−worst_setup_slack)` MHz nếu T/slack dùng ns.
Ví dụ lượt 01: `python3 -c "print(1000/(20+1.216))"` ≈ 47,13 MHz.
Đó là ước lượng với layout và ràng buộc I/O cố định, không phải lượt chạy ở
tần số mới, cũng không chứng minh slew, cap hay antenna sạch. Kiểm đường cụ
thể bằng `head -n 115 reports/m6/run-02/sta/max_ss_100C_1v60/max.rpt`.

### 7.23 Slew, capacitance, antenna, DRC và LVS

Slew là thời gian cạnh tín hiệu chuyển mức; tải điện dung lớn thường làm cạnh
chậm. Buffer chia tải hoặc cell mạnh hơn có thể giúp, nhưng tăng diện tích,
công suất và thay đổi routing. Cap là tải điện dung mà chân phát phải kéo.
Giới hạn slew/cap giữ hoạt động trong miền thư viện đã đặc trưng; setup dương
không cho phép bỏ qua chúng. Đọc pin/giới hạn/thực tế trong
`cat reports/m6/run-02/sta/max_ss_100C_1v60/checks.rpt`.

Antenna là nguy cơ tích điện trên kim loại trong quá trình chế tạo gây hại
oxide cổng. Diode hoặc đổi đường dây có thể giảm nguy cơ; diode lại thêm tải.
Đây không phải anten vô tuyến. DRC kiểm quy tắc hình học (bề rộng, khoảng
cách…); LVS so kết nối trích từ layout với netlist. DRC sạch không chứng minh
LVS sạch, và cả hai đều không thay cho timing. Đọc:
`cat reports/m6/run-02/manufacturability.rpt reports/m6/run-02/lvs.rpt`.

Khi tối ưu, chỉ đổi một nhóm tham số mỗi lượt để biết hiệu ứng đến từ đâu.
Margin slew/cap của bước repair là phần dự phòng, không phải nới giới hạn
signoff. Tham khảo [biến bước OpenLane](https://openlane2.readthedocs.io/en/stable/reference/step_config_vars.html).

### 7.24 Mười bốn lượt OpenLane đọc như một chuỗi thí nghiệm (M6)

Một lượt chạy mất hàng chục phút và kết quả phụ thuộc lẫn nhau, nên cách
làm là: mỗi lượt đổi một nhóm tham số, viết dự đoán trước, rồi so số đo với
dự đoán. Bảng dưới lấy từ `reports/m6/run-*/summary.json` và
`metrics.json`; lý do từng lượt ở `openlane/EXPERIMENTS.md`. Mọi lượt dùng
chu kỳ 20 ns.

| Lượt | Đổi gì so với lượt trước | Setup / hold ns | Slew / cap | Antenna dây / chân | Cell µm² | Fanout |
|---|---|---:|---:|---:|---:|---:|
| 01 | Cấu hình gốc | −1,2162 / +0,1114 | 41 / 1 | 3 / 3 | 63.674,8 | 27 |
| 02 | Nhiều nhóm cùng lúc (góc mặc định chậm, tổng hợp ưu tiên trễ, sửa sau global routing) | +3,1775 / +0,1076 | 52 / 1 | 6 / 6 | 79.177,2 | 42 |
| 03 | Margin sửa slew/cap sau placement 20 → 40% | +3,2604 / +0,1061 | 26 / 1 | 9 / 11 | 79.253,5 | 45 |
| 04 | Margin sửa slew/cap sau global routing 10 → 40% | +3,3006 / +0,1074 | 31 / 1 | 13 / 15 | 79.552,5 | 48 |
| 05 | Cấm hai họ cell yếu (`a2111oi`, `nor4`) | +2,8275 / +0,1064 | 12 / 1 | 6 / 6 | 80.129,4 | 43 |
| 06 | Giới hạn chiều dài dây clock 200 µm | +1,8408 / +0,1062 | 12 / 0 | 9 / 10 | 80.219,4 | 39 |
| 07 | Cấm thêm `nor4b`, `nor4bb` | +1,9801 / +0,0883 | 21 / 0 | 5 / 8 | 79.322,3 | 33 |
| 08 | Đổi góc tối ưu sang RC max (dự đoán sai, đã hoàn lại) | +2,1237 / +0,0904 | 30 / 0 | 5 / 5 | 79.527,5 | 34 |
| 09 | Ép slew lúc đặt dây xuống 0,60 ns (vô tình ép luôn lượt kiểm cuối, L39) | +1,3453 / +0,0925 | 43 / 0 (so với 0,60) | 5 / 8 | 80.206,9 | 42 |
| 10 | Tách file kiểm cuối 0,75 ns; cấm `o41ai`, `nor3b` | +1,7165 / +0,0812 | 4 / 0 | 8 / 8 | 82.039,9 | 42 |
| 11a | Ép slew lúc đặt dây xuống 0,50 ns | +0,6543 / +0,0454 | 0 / 0 | 4 / 6 | 83.068,4 | 39 |
| 11b | Từ lượt 10, bật chèn diode sớm với ngưỡng 90 µm | +0,9713 / +0,0745 | 20 / 2 | 0 / 0 | 101.121 | 739 |
| 12 | Từ 11a, chèn diode sớm với ngưỡng 200 µm | +0,5706 / +0,0452 | 0 / 0 | 3 / 3 | 87.264,9 | 186 |
| 13 | Margin sửa antenna 30 → 60% | +0,5667 / +0,0464 | 0 / 0 | 2 / 2 | 87.517,7 | 204 |
| 14 | Ngưỡng chèn diode 200 → 150 µm | +0,3638 / +0,0455 | 0 / 0 | 0 / 0 | 91.874,4 | 361 |

Bốn điều rút ra từ bảng, đều kiểm được bằng số trong bảng:

1. **Không có sửa miễn phí.** Từ lượt 02 đến lượt 14, setup slack giảm từ
   +3,18 ns còn +0,36 ns và diện tích tăng từ 79.177 lên 91.874 µm². Mỗi
   vi phạm slew hay antenna được trả bằng bộ đệm và diode, tức bằng thời
   gian và diện tích.
2. **Slew và antenna kéo ngược nhau.** Lượt 11a sạch slew nhưng còn
   antenna; lượt 11b sạch antenna nhưng slew quay lại 20. Diode chữa
   antenna lại là tải mới trên dây, làm cạnh tín hiệu chậm đi. Lượt 14 sạch
   cả hai nhờ vừa ép slew chặt lúc đặt dây (0,50 ns) vừa chọn ngưỡng diode ở
   giữa (150 µm).
3. **Số đếm không so được nếu thước đo khác nhau.** 43 vi phạm của lượt 09
   là so với 0,60 ns, không phải 0,75 ns như các lượt khác (L39).
4. **Một dự đoán sai vẫn có ích nếu viết ra trước.** Lượt 08 dự đoán slew
   giảm, kết quả tăng từ 21 lên 30; tham số được hoàn lại và giả thuyết bị
   loại (L38).

### 7.24b Các lượt 15–26 trên máy thứ hai: sửa fanout và thử lấy lại setup (M6, 2026-11-14)

Các lượt 15–23 chạy trên cloud, cùng image và cùng bản PDK với lượt 01–14.
Nguồn: `reports/m6/run-15` đến `run-20`, `openlane/EXPERIMENTS.md`. Cột
"Tải thật > 10" đếm trong netlist cuối các dây có hơn 10 tải không phải
diode.

| Lượt | Thay đổi | Setup / hold ns | Slew / cap / antenna | Cell µm² | Metric fanout | Tải thật > 10 | Lớn nhất |
|---|---|---:|---:|---:|---:|---:|---:|
| 15 | Không đổi (lặp lượt 14) | +0,3638 / +0,0455 | 0 / 0 / 0 | 91.874,4 | 361 | 23 | 17 |
| 16 | Sửa thiết kế thêm sau khi chèn diode | −4,1222 / +0,0467 | 3.457 / 18 / 3 | 95.115 | 53 | — | — |
| 17 | Cỡ cụm clock 25 → 10 | +0,4027 / +0,0631 | 0 / 2 / 0 | 92.123,4 | 348 | — | — |
| 18 | Cỡ cụm 10, đường kính 100 µm | +0,4705 / +0,0482 | 0 / 0 / 0 | 90.525,6 | 358 | 15 | 12 |
| 19 | Cỡ cụm 9, đường kính 100 µm | +0,4594 / +0,0618 | 0 / 0 / 0 | 90.813,3 | 345 | 4 | 15 |
| 20 | Cỡ cụm 8, đường kính 100 µm | +0,2894 / +0,0591 | 0 / 0 / 0 | 90.973,5 | 344 | 6 | 16 |
| 21 | Lượt 19 + nhân bản bộ đệm clock | +0,3811 / +0,0608 | 0 / 0 / 1 | 90.936 | 347 | 0 | 10 |
| 22 | Lượt 21 + biên sửa antenna 80% | +0,2807 / +0,0613 | 0 / 0 / 0 | 92.327,3 | 417 | 0 | 10 |
| 23 | Lượt 21 + ngưỡng diode 130 µm | +0,1982 / +0,0622 | 0 / 0 / 0 | 93.623,5 | 443 | 0 | 10 |
| 24 | Lượt 22, biên sửa antenna 80 → 70% | +0,2802 / +0,0627 | 0 / 0 / 0 | 91.216,2 | 367 | 0 | 10 |
| 25 | Lượt 22, mật độ cell 35 → 45% | −0,2441 / +0,0609 | 3 / 0 / 0 | 89.484,6 | 334 | — | — |
| 26 | Lượt 22, biên sửa slew/cap 40 → 30% | −0,1396 / +0,0828 | 15 / 0 / 1 | 91.381,4 | 424 | — | — |

Lượt 16, 17, 25 và 26 không đi tới thư mục `final/`, nên không có netlist
cuối để đếm tải thật. Lượt 24–26 là ba lần thử lấy lại biên setup sau lượt
22 (L50). Năm điều rút ra:

1. **Lặp lại trước khi so sánh.** Lượt 15 không đổi gì, chỉ để biết máy mới
   có ra cùng kết quả không. Nếu không có lượt này, mọi khác biệt ở lượt
   16–20 có thể là do máy chứ không do tham số.
2. **Sửa đúng con số có thể làm hỏng mục đích của nó** (L48). Lượt 16 hạ
   metric fanout từ 361 xuống 53 nhưng slew và setup hỏng nặng.
3. **Tham số chỉ có tác dụng khi nó là giới hạn đang chặn.** Lượt 17 hạ cỡ
   cụm từ 25 xuống 10 mà cây clock gần như không đổi (108 bộ đệm lá so với
   105), vì cụm vốn đã bị chặn bởi đường kính 50 µm. Nới đường kính ở lượt
   18 thì cỡ cụm mới có tác dụng: 73 bộ đệm lá.
4. **Sửa một chỗ có thể sinh lỗi ở chỗ khác.** Lượt 21 hết vi phạm fanout
   thật nhưng bốn bộ đệm mới làm đi dây thay đổi, và một dây dữ liệu mất
   bảo vệ antenna. Lượt 22 sửa dây đó bằng một tham số antenna; setup
   giảm từ +0,38 xuống +0,28 ns và diện tích tăng 1,5%. Lúc đó sổ ghi rằng
   tham số antenna gây ra phần setup mất này. Lượt 24 cho thấy kết luận đó
   chưa có căn cứ (điểm 5).
5. **Một cặp lượt chưa đủ để gán nguyên nhân** (L50). Lượt 24 nới biên
   antenna về 70% mà setup vẫn +0,2802 ns, gần như bằng lượt 22. Mỗi thay
   đổi nhỏ làm placement và đi dây khác đi, nên chênh lệch 0,1 ns giữa hai
   lượt có thể chỉ là dao động của flow. Lượt 25 (đặt cell dày hơn) và 26
   (bớt biên sửa slew) đều làm setup âm và sinh vi phạm slew: các bộ đệm
   sửa lỗi trên đường tệ nhất có lý do để ở đó.

### 7.25 Fanout: đếm cái gì, và cái gì thật sự vượt (M6)

**Fanout là gì.** Fanout của một đầu ra là số chân nó phải kéo. Giới hạn
đang đặt là 10. Nhiều tải hơn thì điện dung lớn hơn và cạnh chậm hơn; giới
hạn fanout là một cách chặn sớm chuyện đó trước khi có dây thật. Nó là một
quy tắc gần đúng: thứ thật sự cần giữ là slew và điện dung, và hai thứ này
được đo trực tiếp sau khi trích dây.

**Con số 361 của lượt 14 gồm những gì.** Phép kiểm fanout đếm mọi chân nối
vào dây, kể cả chân của diode antenna. Đếm lại trong netlist cuối của lượt
15 (trùng từng byte với lượt 14):

| Nhóm | Số dây | Ví dụ |
|---|---:|---|
| Tối đa 10 tải thật, vượt chỉ vì diode | 338 | 127 dây có đúng 10 tải thật và 11 diode |
| Bộ đệm clock tầng 3 kéo hơn 10 bộ đệm lá | 8 | `clkbuf_3_5__f_clk`: 17 bộ đệm lá và 18 diode |
| Bộ đệm lá kéo hơn 10 flip-flop | 15 | `clkbuf_leaf_34_clk`: 14 flip-flop |

Vì sao diode bị đếm mà không đáng lo bằng một tải thường: theo thư viện
sky130 ở góc điển hình, chân diode có điện dung 0,000878 pF, so với
0,001462 pF của chân vào `and2_1` và 0,001678 pF của chân D flip-flop
`dfxtp_1`. Một diode chỉ bằng 0,5 đến 0,6 một tải thường, và slew, cap của
mọi dây có diode đều đã được đo trực tiếp và đạt.

**Vì sao các diode xuất hiện sau bước sửa fanout.** Thứ tự các bước của
flow (đọc trong `openlane/EXPERIMENTS.md`): sửa thiết kế sau global routing
→ chèn diode sớm (heuristic) → sửa antenna → tối ưu timing → đi dây chi
tiết. Bước sửa đã chia mỗi dây xuống tối đa 10 tải; bước chèn diode chạy
sau nó và gắn thêm diode cạnh các tải ở xa. Hạ ngưỡng chèn diode từ 200
xuống 150 µm ở lượt 14 làm diode gắn vào nhiều dây hơn, nên metric tăng từ
204 lên 361 trong khi tải thật không đổi.

**Thử cách sửa thẳng con số (lượt 16) và vì sao bị loại.** Chạy bước sửa
thiết kế thêm một lần sau khi chèn diode. Bước đó chèn 793 bộ đệm cỡ yếu
nhất (`buf_1`), mỗi cái kéo khoảng 10 tải trong đó một nửa là diode, và
không bước nào sau đó tăng cỡ chúng. Metric fanout xuống 53, nhưng slew
vi phạm trên 337 dây (tệ nhất 1,78 ns so với giới hạn 0,75) và setup âm
4,12 ns. Bài học ở L48.

**Sửa phần vượt thật, bước 1 (lượt 18–20).** 23 dây vượt thật đều ở cây clock, nên
sửa ở bước dựng cây clock (CTS). CTS gom các flip-flop gần nhau thành cụm,
mỗi cụm có một bộ đệm lá; các bộ đệm lá lại được gom lên tầng trên. Hai
tham số: cỡ cụm tối đa (số flip-flop) và đường kính cụm tối đa. Lượt 19
(cỡ 9, đường kính 100 µm) cho kết quả tốt nhất: không bộ đệm lá nào vượt
10, chỉ còn 4 bộ đệm tầng 3 kéo 11, 12, 14 và 15 bộ đệm lá. Cụm nhỏ hơn
nữa (lượt 20, cỡ 8) làm nhiều lá hơn, dồn phần vượt lên tầng 3 và mất 0,17
ns setup.

**Sửa phần vượt thật, bước 2 (lượt 21–22): nhân bản bộ đệm.** Log CTS của
mọi lượt in "Stop criterion found. Max number of sinks is 15": công cụ
ngừng chia cây clock khi mỗi vùng còn tối đa 15 cụm, và bản OpenROAD này
không có tùy chọn để đổi số 15. Năm tổ hợp tùy chọn khác (ép thêm tầng,
đổi đơn vị dây, gom cụm nhiều tầng, cân bằng tầng) đều được thử bằng cách
chạy riêng bước CTS của lượt 19, và đều vẫn ra 3 tầng.

Cách sửa: sau CTS, với mỗi bộ đệm clock kéo hơn 10 tải, tạo một bộ đệm
cùng loại, nối cùng đầu vào, rồi chuyển nửa số tải nằm về một phía sang
nó (`openlane/nna/cts_split.tcl`). Đây là kỹ thuật *nhân bản bộ đệm*
(buffer cloning): mọi flip-flop vẫn đi qua cùng số tầng bộ đệm, nên cây
vẫn cân về độ sâu; chỉ bộ đệm tầng 2 phải kéo thêm một tải. Trên đầu vào
của lượt 19: 11 → 5 + 6, 12 → 6 + 6, 15 → 7 + 8, 14 → 7 + 7.

```text
trước:  tầng 2 ──> clkbuf_3_5 ──> 15 bộ đệm lá
sau:    tầng 2 ─┬─> clkbuf_3_5       ──> 7 bộ đệm lá (nửa phía này)
                └─> clkbuf_3_5_clone ──> 8 bộ đệm lá (nửa phía kia)
```

Lượt 21 hết vi phạm fanout thật nhưng sinh 1 dây antenna; lượt 22 tăng
biên sửa antenna và sạch hẳn. Kết quả cuối (lượt 22): không dây nào có hơn
10 tải thật; setup +0,2807 ns, kém lượt 19 (+0,4594) 0,18 ns; diện tích
cell lớn hơn 1,7%.

**Câu trả lời đúng khi bị hỏi.** "Không còn dây nào kéo quá 10 tải thật.
Metric fanout của flow vẫn ghi 417 vì nó đếm cả diode antenna; một diode
chỉ bằng 0,5–0,6 một tải thường, và slew, cap đo trực tiếp đều sạch ở chín
góc. Bốn dây cuối nằm ở cây clock; công cụ không cho chỉnh điểm dừng của
cây, nên tôi nhân bản bộ đệm sau bước dựng cây clock, và trả giá bằng
0,18 ns setup." Không nói "metric fanout bằng 0", và cũng không nói "có 417
vi phạm" mà không giải thích.

### 7.26 Công suất: vì sao phải mô phỏng một ảnh thật (M6)

Công suất của mạch CMOS gồm ba phần. **Switching:** nạp và xả điện dung
mỗi khi một tín hiệu đổi mức; tỉ lệ với điện dung, bình phương điện áp và
số lần đổi mức mỗi giây. **Internal:** tiêu hao bên trong cell khi nó
chuyển trạng thái. **Leakage:** dòng rò, có cả khi mạch đứng yên.

Hai phần đầu phụ thuộc vào việc tín hiệu đổi mức bao nhiêu lần, tức phụ
thuộc vào công việc mạch đang làm. Công cụ STA có thể tự giả định một tỉ lệ
đổi mức chung cho mọi tín hiệu, nhưng con số đó không phải của bài toán
MNIST (L44). Cách làm đúng:

```text
netlist sau đặt dây ──mô phỏng một ảnh MNIST──> file SAIF (mỗi tín hiệu
                                                đổi mức bao nhiêu lần)
SAIF + SPEF (điện dung dây) + SDC + thư viện ──OpenSTA──> công suất
```

Kết quả, lấy từ `reports/m6/power/summary.json`, góc tt/25°C/1,8 V, 50 MHz,
ảnh số 0:

| Phần | Theo hoạt động của ảnh thật | Theo hoạt động mặc định |
|---|---:|---:|
| Internal | 2,543610 mW | 2,238915 mW |
| Switching | 1,548090 mW | 0,898433 mW |
| Leakage | 52,98 nW | 53,66 nW |
| Tổng | 4,091753 mW | 3,137402 mW |

Bảng trên là của netlist lượt 14. Trên netlist lượt 35 (mặc định hiện tại),
cùng cách đo: tổng 3,251341 mW, 24,4215 µJ mỗi ảnh; theo hoạt động mặc định
2,698398 mW. Trên netlist lượt 22: tổng 3,707254 mW, 27,8459 µJ mỗi ảnh. Trên netlist lượt 19,
cùng cách đo: internal 2,246771 mW, switching 1,403400 mW, tổng 3,650224 mW,
27,4176 µJ mỗi ảnh; theo hoạt động mặc định 2,692646 mW. Thấp hơn lượt 14
10,8%, phần lớn nhờ cây clock nhỏ hơn: số chân clock trong bảng độ phủ giảm
từ 1.286 xuống 1.061. Đo lại trên netlist lượt 15 (trùng từng byte với lượt
14) ra đúng 4,091753 mW, nên cách đo tái lập được trên máy thứ hai. Nguồn:
`reports/m6/power-15/`, `reports/m6/power-19/`.

Cửa sổ đo dài 375.560 chu kỳ, tức 7,5112 ms ở 50 MHz. Năng lượng cho một
ảnh là công suất nhân thời gian: 4,091753 mW × 7,5112 ms = 30,734 µJ.

Trước khi tin con số, lượt mô phỏng netlist được so với mô hình C: cả ba
lớp và logits đều khớp. Nếu netlist tính sai thì hoạt động đo được là của
một mạch khác.

Giới hạn phải nói kèm: mô phỏng không có trễ nên bỏ qua glitch (các lần
đổi mức thừa trước khi tín hiệu ổn định), vì vậy số thật có thể cao hơn;
chỉ một ảnh, không phải trung bình tập dữ liệu; chỉ riêng NNA, không gồm
CPU và RAM; các cell vật lý không có mô hình công suất (tap, fill, decap)
không được tính. Đây là ước lượng, không phải số đo trên chip.

### 7.27 FPGA: chạy out-of-context và hold âm ở biên (M6)

Đặc tả yêu cầu báo tài nguyên FPGA cho một linh kiện Artix-7. Dự án không
có bo mạch và không gán chân, nên chạy **out-of-context**: Vivado tổng hợp,
đặt và đi dây cho khối như thể nó nằm giữa một thiết kế lớn hơn, các cổng
vào ra của khối không nối với chân chip.

| Khối | LUT | FF | BRAM36 tương đương | DSP | Setup / hold toàn bộ ns | Setup / hold nội bộ ns |
|---|---:|---:|---:|---:|---:|---:|
| NNA | 965 | 699 | 0 | 1 | +5,395 / −1,528 | +6,173 / +0,061 |
| Cả SoC | 2.701 | 1.603 | 24 | 5 | +6,201 / −1,249 | +6,201 / +0,051 |

"Nội bộ" là các đường từ flip-flop đến flip-flop bên trong khối. "Toàn bộ"
gồm thêm các đường đi qua cổng vào ra của khối.

**Vì sao nội bộ đạt mà toàn bộ có hold âm.** Với một đường từ cổng vào đến
flip-flop, công cụ cần biết dữ liệu tới cổng lúc nào. Ràng buộc đã ghi là
trễ vào tối thiểu 0 ns: dữ liệu có thể đổi ngay tại cạnh clock. Ví dụ
`mem_rdata[20]` → `bias_reg[20]`: dữ liệu mất 0,924 ns để tới flip-flop,
còn clock mất 1,899 ns để tới cùng flip-flop đó. Dữ liệu mới tới trước
clock gần 1 ns, nên flip-flop có thể bắt nhầm giá trị mới thay vì giá trị
cũ; công cụ báo hold −1,528 ns.

Trong một thiết kế thật, tín hiệu đó đến từ một flip-flop khác dùng cùng
cây clock, và trễ clock hai bên bù nhau. Chạy out-of-context không có ngữ
cảnh đó. Vì vậy con số âm này cho biết ràng buộc biên chưa phản ánh một hệ
thật, chưa cho biết mạch sai; nhưng cũng chưa có bằng chứng là nó sẽ sạch
khi tích hợp. Kết luận trong báo cáo giữ nguyên là FAIL cho timing toàn bộ
và PASS cho nội bộ. Không được nới trễ vào tối thiểu chỉ để con số đẹp
(L45).

**Tần số.** 72,32 MHz (NNA) và 72,47 MHz (SoC) là `1000 / (20 − slack
setup nội bộ)`. Đây là ước lượng từ một lượt chạy ở 50 MHz cho đường nội
bộ, không phải tần số đã chạy thử, và không phải tần số của cả giao tiếp.

**Lượt đầu bị loại.** Lượt Vivado đầu tiên báo đạt nhưng một lệnh trong
file ràng buộc không được hỗ trợ nên 81 cổng vào của NNA không có ràng
buộc nào. Một script kiểm report độc lập (`fpga/check_reports.py`) bắt
được điều này. Sửa ràng buộc xong, hold âm mới lộ ra (L45).

## 8. Chuẩn bị phỏng vấn từ dự án

Câu trả lời chỉ được điền sau khi mốc tương ứng xong và có số đo thật.

Phần này viết song ngữ: tiếng Việt để hiểu, tiếng Anh để tập nói.

| # | Câu hỏi (Việt / English) | Trả lời dựa vào | Trạng thái |
|---|---|---|---|
| Q1 | Vì sao tách CPU RAM và tensor RAM? / Why did you split the CPU RAM from the tensor RAM? | L01 | Có câu trả lời mẫu |
| Q2 | Làm sao biết phần cứng tính đúng? / How do you know the hardware computes the right result? | Mô hình chuẩn, so khớp từng bit (L02, L04); mục 7.6, 7.7 | Đã chạy, có log: mô hình (M1), test tự kiểm (M2), UVM và formal (M3); mục 7.12 |
| Q3 | Vì sao chọn APB cho thanh ghi? / Why APB for the registers? | Mục 7.2, 7.15; đặc tả mục 4 | Đã chạy, có log (M4) |
| Q4 | Formal chứng minh được gì và không được gì? / What did formal prove, and what did it not? | L06, L18, L19, mục 7.10 | Đã chạy, có log (M3) |
| Q5 | Functional coverage 100% mà code coverage chưa 100% thì sao? / What if functional coverage is 100% but code coverage is not? | L20 | Đã chạy, có log (M3) |
| Q6 | Nhanh hơn phần mềm bao nhiêu, đo thế nào? / How much faster than software, and how was it measured? | Đặc tả mục 10; mục 7.20; L28 | Đã chạy, có log (M5) |
| Q7 | Code do AI viết, bạn đã làm gì? / The code was AI-written; what was your part? | Mục 1 và 3 | Bổ sung dần |
| Q8 | Test qua hết thì đã đủ tin chưa? / All tests pass; is that enough to trust the design? | L14, L15, mục 7.9 | Đã chạy, có log (M2) |
| Q9 | Bộ tăng tốc tốn thời gian ở đâu? / Where does the accelerator spend its time? | Mục 7.8, 7.20 | Đã chạy, có log (M2, M5) |
| Q10 | CPU và bộ tăng tốc dùng chung một RAM thế nào? / How do the CPU and the accelerator share one RAM? | Mục 7.16; L01 | Đã chạy, có log (M4) |
| Q11 | Bạn kiểm cả SoC thế nào, và testbench đó mạnh đến đâu? / How did you test the whole SoC, and how strong is that test bench? | Mục 7.19; L26, L27 | Đã chạy, có log (M4) |
| Q12 | Bạn đưa khối nào xuống layout, kết quả và giới hạn là gì? / Which block did you take to layout, and what are the results and limits? | Mục 2.0, 7.21–7.25; L34, L38–L40, L43 | Đã chạy, có report (M6); bên duyệt đối chiếu report |
| Q13 | Con số công suất của bạn đo thế nào? / How did you get your power number? | Mục 7.26; L44 | Đã chạy, có report (M6) |
| Q14 | Trên FPGA, vì sao báo hold âm mà vẫn nói nội bộ đạt 50 MHz? / On FPGA, why report negative hold and still say the internal timing meets 50 MHz? | Mục 7.27; L45 | Đã chạy, có report (M6) |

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

**Q4 — câu trả lời mẫu** (nhãn: *đã chạy, có log*)

- *Việt:* Formal chứng minh ba nhóm tính chất cho mọi cấu hình hợp lệ, không
  giới hạn số chu kỳ: khối thanh ghi đúng đặc tả; luật của cổng nhớ và soft
  reset; và engine không bao giờ đứng yên quá 9 chu kỳ khi RAM trả lời trong 2
  chu kỳ chờ. Điều nó không chứng minh trực tiếp là "một lượt chạy luôn kết
  thúc": dò trọn một lượt quá nặng, cỡ nhỏ nhất đã mất gần 50 phút chưa xong.
  Tôi tách thành bất biến về bộ đếm, chỉ số vòng lặp tăng dần, và tiến triển
  cục bộ; bước đếm cuối là lập luận viết tay. Giá trị tính toán thì không
  kiểm bằng formal mà bằng so từng byte với mô hình C.
- *English:* Formal proved three groups of properties for every legal
  configuration, unbounded in time: the register block matches the spec; the
  memory-port and soft-reset rules hold; and the engine never stalls for more
  than 9 cycles when the memory answers within 2 wait cycles. It did not
  directly prove that a run always ends: whole-run model checking did not
  scale, even the smallest size ran for almost 50 minutes without finishing.
  I split termination into counter-range invariants, a strictly increasing
  loop index, and local progress; the final counting step is a written
  argument. Data values are not checked by formal but by byte-exact comparison
  with the C model.

**Q5 — câu trả lời mẫu** (nhãn: *đã chạy, có log*)

- *Việt:* Chuyện này đã xảy ra. Functional coverage đạt 100% nhưng condition
  coverage của khối thanh ghi chỉ 91,67%. Bốn phép kiểm địa chỉ và kích thước
  chưa từng đúng, vì bin của tôi gộp bốn địa chỉ làm một. Tôi thêm 16 ca test
  theo từng trường và đạt 100%. Dòng duy nhất còn lại ở engine là nhánh
  `default` của máy trạng thái, và formal chứng minh nó không thể chạy tới.
- *English:* This actually happened. Functional coverage reached 100% while
  condition coverage of the register block was 91.67%. Four address and size
  checks had never fired, because one bin merged the four addresses. I added
  16 per-field tests and reached 100%. The only line left in the engine is the
  state machine's `default` branch, which formal proves unreachable.

**Q6 — câu trả lời mẫu** (nhãn: *đã chạy, có log*)

- *Việt:* Một ảnh MNIST tốn khoảng 16,07 triệu chu kỳ khi chạy bằng C trên
  PicoRV32 và 478 nghìn chu kỳ qua bộ tăng tốc, tức nhanh hơn 33,6 lần; mục
  tiêu là 10 lần. Tôi đo bằng bộ đếm chu kỳ của CPU, từ lần ghi thanh ghi đầu
  tiên của lớp 1 đến lúc thăm dò thấy lớp 3 xong, nên có tính cả phần CPU ghi
  thanh ghi và chờ; việc chép trọng số nằm ngoài khoảng đo của cả hai lượt.
  Phải nói thêm một điều: bản C làm mốc là mô hình chuẩn viết cho dễ đọc, biên
  dịch `-O2`, chưa tối ưu tay. Tôi viết thêm một bản C tối ưu tay, kiểm khớp
  từng bit, và so với nó thì bộ tăng tốc nhanh hơn 12,2 lần. Tôi luôn nêu cả
  hai con số kèm mốc so của từng con.
- *English:* One MNIST image takes about 16.07 million cycles in plain C on
  PicoRV32 and 478 thousand cycles through the accelerator, a 33.6x speed-up
  against a target of 10x. I measured it with the CPU cycle counter, from the
  first register write of layer 1 to the poll that sees layer 3 done, so the
  CPU's register writes and polling are included; copying the weights is
  outside the interval for both runs. One caveat: the software baseline is
  the readable reference model compiled at -O2, not hand-tuned code. I also
  wrote a hand-tuned C version, checked it bit-exact, and against that the
  accelerator is 12.2x faster. I always quote both numbers with their
  baselines.

**Q10 — câu trả lời mẫu** (nhãn: *đã chạy, có log*)

- *Việt:* Tensor RAM có một cổng, đứng trước nó là một bộ chọn quyền. Khi bộ
  tăng tốc đang `busy` thì nó giữ cổng; CPU muốn đọc hay ghi thì bị giữ lại,
  tức là không nhận được `ready` cho tới khi `busy` hạ. Câu trả lời được gửi
  về đúng bên đã hỏi bằng hai thanh ghi `ready` riêng, để khi quyền đổi chủ
  giữa chừng (lúc soft reset) CPU không nhận nhầm dữ liệu của bộ tăng tốc. Hệ
  không deadlock vì code và stack của CPU nằm ở RAM khác, nên CPU vẫn chạy
  được và vẫn ra lệnh soft reset được. Firmware có phép thử: ghi dấu vào ô
  cuối, cho chạy, đọc ngay ô đó; kết quả phải là giá trị bộ tăng tốc ghi và
  thời gian chờ phải không ngắn hơn thời gian chạy.
- *English:* The tensor RAM has a single port behind an arbiter. While the
  accelerator is busy it owns the port, and a CPU access is stalled: it gets
  no ready until busy falls. Each response is routed back to the master that
  asked, through two separate ready registers, so if ownership changes in
  between (on a soft reset) the CPU can never pick up the accelerator's data.
  There is no deadlock because the CPU's code and stack live in a different
  RAM, so the CPU keeps running and can always issue a soft reset. The
  firmware tests this: it plants a marker in the last output word, starts a
  run, and reads that word at once; it must get the accelerator's value, and
  the wait must be at least as long as the run.

**Q11 — câu trả lời mẫu** (nhãn: *đã chạy, có log*)

- *Việt:* Firmware thật chạy trên RTL của cả SoC trong Verilator. Testbench
  nhận UART bằng một bộ nhận 8N1 riêng, nạp từng ảnh thẳng vào tensor RAM, và
  sau mỗi ảnh so năm vùng nhớ với mô hình C từng byte; 1.000 ảnh đều khớp. Tôi
  không dừng ở đó mà tiêm lỗi vào RTL mới. Vòng đầu 11 trên 35 lỗi lọt, phần
  lớn là lỗi giao thức mà dữ liệu vẫn tới nơi, ví dụ cầu nối bỏ pha SETUP của
  APB. Tôi thêm bộ giám sát APB, luật bắt tay, và bốn phép tự thử; vòng sau
  bắt 39 trên 40, lỗi còn lại tương đương trong SoC này vì `PREADY` luôn bằng
  1. Sáu lỗi khác bị lint chặn từ lúc build, tôi báo riêng chứ không tính là
  test bắt được.
- *English:* The real firmware runs on the full SoC RTL in Verilator. The
  test bench receives the UART with its own 8N1 receiver, loads each image
  straight into the tensor RAM, and after every image compares five memory
  regions with the C model byte for byte; all 1,000 images match. I did not
  stop there: I injected bugs into the new RTL. In the first round 11 of 35
  survived, mostly protocol violations that still delivered correct data,
  such as a bridge that skipped the APB SETUP phase. I added an APB monitor,
  handshake rules and four directed tests; the next round caught 39 of 40,
  and the survivor is equivalent in this SoC because PREADY is always 1. Six
  more mutants were rejected by lint at build time; I report those
  separately, not as test detections.

**Q12 — câu trả lời mẫu** (nhãn: *đã chạy, có report; lượt mốc đã được tái lập trên máy thứ hai*)

- *Việt:* Tôi đưa riêng bộ tăng tốc xuống layout bằng OpenLane trên sky130,
  mục tiêu 50 MHz. Mười bốn lượt đầu để đạt sạch: lượt đầu trượt setup, các
  lượt sau đạt timing nhưng còn slew, điện dung và antenna. Tôi đổi mỗi lượt
  một nhóm tham số và ghi dự đoán trước; có lượt dự đoán sai và tôi hoàn
  lại. Sau đó tôi chạy lại lượt sạch trên một máy khác và ra đúng mọi con
  số, rồi xử lý fanout. Report ghi 361 vi phạm fanout, nhưng đếm tải thật
  trong netlist thì 338 dây chỉ vượt vì diode antenna bị đếm là tải; 23 dây
  vượt thật đều ở cây clock. Chỉnh cách gom cụm cây clock còn 4; bốn cái
  cuối nằm ở chỗ công cụ không cho chỉnh, nên tôi viết một bước nhân bản bộ
  đệm clock sau CTS. Sau đó tôi phát hiện file ràng buộc chia số nguyên
  `5 / 100` ra 0, nên các lượt trước chưa hề có derate 5%; tính đúng thì bản
  đang dùng trượt setup 0,80 ns. Tôi sửa ràng buộc, quét chín chiến lược tổng
  hợp và đổi chiến lược. Bản cuối, có derate 5%: không dây nào kéo quá 10 tải
  thật, setup dư 1,28 ns, hold dư 0,077 ns, slew, cap, antenna, DRC, LVS đều
  0, diện tích cell khoảng 0,077 mm². Giới hạn tôi nêu thẳng: biên hold nhỏ,
  setup xấu nhất nằm ở chân ra nên phụ thuộc giả định trễ I/O 20%, tần số
  53,4 MHz là suy từ slack chứ chưa quét, và layout cả SoC chưa đạt.
- *English:* I took the accelerator alone through OpenLane on sky130 at a
  50 MHz target. The first fourteen runs got it clean: the first missed
  setup, later ones met timing but still had slew, capacitance and antenna
  violations. I changed one group of parameters per run and wrote the
  prediction first; one prediction was wrong and I reverted it. I then
  re-ran the clean run on a second machine and got identical numbers, and
  worked on fanout. The report said 361 fanout violations, but counting
  real loads in the netlist showed 338 nets exceeded the limit only because
  antenna diodes are counted as loads; the 23 real ones were all in the
  clock tree. Changing the clock clustering left 4, in a place the tool
  does not let you tune, so I wrote a step that clones clock buffers right
  after CTS. Later I found that the constraint file computed 5 / 100 as an
  integer, so none of those runs had the 5% timing derate; with it, the
  layout I was using failed setup by 0.80 ns. I fixed the constraint, swept
  nine synthesis strategies and switched to a better one. The final layout,
  with the 5% derate, has no net with more than 10 real loads, 1.28 ns of
  setup slack, 0.077 ns of hold slack, zero slew, capacitance, antenna, DRC
  and LVS violations, and about 0.077 mm² of cell area. The limits I state
  openly: the hold margin is small, the worst setup path is an output that
  depends on an assumed 20% I/O delay, the 53.4 MHz figure is derived from
  slack rather than swept, and the full-SoC layout does not meet its criteria.

**Q13 — câu trả lời mẫu** (nhãn: *đã chạy, có report*)

- *Việt:* Tôi không dùng con số công suất mặc định của công cụ, vì nó giả
  định tỉ lệ đổi mức chung chứ không phải của bài toán. Tôi mô phỏng
  netlist sau đặt dây chạy một ảnh MNIST, kiểm kết quả khớp mô hình C, ghi
  hoạt động từng tín hiệu ra file SAIF, rồi cho OpenSTA tính với điện dung
  dây thật. Trên bản layout cuối (lượt 35), kết quả 3,25 mW ở góc điển hình,
  50 MHz, tức khoảng 24,4 µJ mỗi ảnh; con số mặc định là 2,70 mW, thấp hơn
  17%. Trên bản layout trước (lượt 14) cùng cách đo cho 4,09 mW; bản mới
  có cây clock và tổng diện tích cell nhỏ hơn. Đây là ước lượng: mô phỏng
  không trễ nên bỏ glitch, chỉ một ảnh, chỉ riêng bộ tăng tốc.
- *English:* I did not use the tool's default power figure, because it
  assumes a generic toggle rate rather than my workload. I simulated the
  post-route netlist on one MNIST image, checked the outputs against the C
  model, dumped per-signal activity to a SAIF file, and had OpenSTA compute
  power with the extracted wire capacitance. On the final layout (run 35)
  the result is 3.25 mW at the typical corner and 50 MHz, about 24.4 µJ per
  image; the default figure was 2.70 mW, 17% lower. The earlier layout (run
  14) gave 4.09 mW with the same method; the new one has a smaller clock tree
  and less total cell area. It is an estimate: zero-delay simulation ignores
  glitches, it covers one image, and only the accelerator.

**Q14 — câu trả lời mẫu** (nhãn: *đã chạy, có report*)

- *Việt:* Tôi chạy out-of-context vì không có bo mạch: khối không nối với
  chân chip. Các đường flip-flop đến flip-flop bên trong đạt 50 MHz. Hold
  âm chỉ xuất hiện ở các đường từ cổng vào, vì tôi ràng buộc trễ vào tối
  thiểu bằng 0 trong khi clock mất gần 2 ns để tới flip-flop nhận. Trong hệ
  thật tín hiệu đó đến từ một flip-flop cùng cây clock nên hai trễ bù nhau,
  nhưng tôi chưa chứng minh điều đó, nên tôi báo timing toàn bộ là chưa đạt
  và không nới ràng buộc cho đẹp số.
- *English:* I ran out-of-context because there is no board: the block is
  not tied to device pins. The register-to-register paths inside meet 50
  MHz. Negative hold appears only on paths from input ports, because I
  constrained the minimum input delay to 0 while the clock takes almost
  2 ns to reach the capturing flop. In a real system that signal comes from
  a flop on the same clock tree and the two delays cancel, but I have not
  shown that, so I report overall timing as not met and did not relax the
  constraint to get a nicer number.

**Quy tắc khi tập trả lời.** Mỗi câu trả lời mang một trong ba nhãn: *đã chốt
trong đặc tả*, *dự kiến*, hoặc *đã chạy, có log*. Việc chưa làm thì nói "tôi
dự định" / "I plan to", không kể như đã xong. Q1 hiện ở nhãn *đã chốt trong
đặc tả*; Q2, Q3, Q4, Q5, Q6, Q8, Q9, Q10, Q11 ở nhãn *đã chạy, có log*; Q12, Q13, Q14 ở nhãn *đã chạy, có report*, kèm câu "bên duyệt đối chiếu report, không chạy lại công cụ".

**Q7 — cách chuẩn bị.** Tập nêu ba thứ có thật: một phép tính Quân tự làm (ví
dụ bài 7.5), một góp ý của AI mà Quân tự đối chiếu lại (ví dụ L01), và bằng
chứng cho phần Quân đã duyệt.

**Khung bài kể 2 phút (song ngữ, viết đầy đủ sau M3):** 20 giây mục tiêu; 35
giây đường đi của dữ liệu; 35 giây giải thích một quyết định thiết kế; 30 giây
phần tự kiểm và bước tiếp theo.


## 9. Bài tập theo vùng hay lỗi

24 bài chia 8 nhóm, mỗi nhóm đi từ dễ đến khó và kết bằng một câu trắc nghiệm
tiếng Anh (các nhóm 9.10 đến 9.13 thêm sau, theo từng mốc). Mã trong ngoặc trỏ về lỗi liên quan ở mục 4. Hãy tự làm trước rồi
mới xem đáp án ở mục 9.9.

Nguồn: Gemini 4 Argon soạn (việc T019); Claude tính lại mọi đáp án số bằng
`tools/exercise_check.py` (49 phép kiểm đều khớp), sửa một đáp án sai ở bài
8.2 (Gemini ghi 2.304, đúng là 576) và xáo lại vị trí đáp án trắc nghiệm vì
bản gốc để cả 8 câu đều là A. Bài 5.2 nói về giao thức APB nói chung; riêng
hai ngoại vi của dự án luôn trả `PREADY` = 1 nên không có chu kỳ chờ.

### 9.1 Độ rộng bit và tràn số khi cộng/nhân
**Bài 1.1 (Dễ - L08, L10):** Trong bộ tăng tốc NNA (`SPEC.md` mục 5), mỗi điểm ảnh đầu vào và mỗi trọng số đều là số nguyên có dấu `int8` thuộc đoạn `[-128, 127]`. Hãy tính giá trị nhỏ nhất, giá trị lớn nhất của một phép nhân đơn lẻ `input * weight` và số bit có dấu tối thiểu `N` (dải `[-2^(N-1), 2^(N-1) - 1]`) để chứa kết quả mà không tràn số.
**Bài 1.2 (Trung bình - L08, L10):** Với cấu hình lớn nhất của một kênh đầu ra trong `SPEC.md` mục 5 (`Kh = 3, Kw = 3, Cin = 512`), giả sử mọi phần tử đầu vào đều bằng `-128` và mọi trọng số đều bằng `-128`. Tính giá trị lớn nhất của tổng tích `sum(input * weight)` và số bit có dấu tối thiểu để biểu diễn tổng tích này.
**Bài 1.3 (Khó - L08, L10):** Xét biểu thức trước khi dịch trong `SPEC.md` mục 5: `total = bias + sum(input * weight) + (1 << (shift - 1))`, với `bias` là số có dấu 32 bit `[-2147483648, 2147483647]` và `shift` thuộc `[0, 31]` (số hạng làm tròn lớn nhất là `2^30` khi `shift = 31`). Tính giá trị dương lớn nhất, giá trị âm nhỏ nhất của `total` và xác định độ rộng bit có dấu tối thiểu của bộ cộng dồn phần cứng.
**Multiple-Choice Question 1 (L08, L10):**
Why does the NNA datapath use a 33-bit signed accumulator instead of a 32-bit or 34-bit register?
A. The PicoRV32 native memory interface requires every internal datapath register to exceed 32 bits by one.
B. A 32-bit adder wraps around on maximum rounding, while 33 signed bits cover the exact worst-case range.
C. Each additional addition operation always forces the hardware designer to allocate one extra sign bit.
D. The signed 32-bit bias is shifted left by one bit before being summed with the 28-bit product array.

### 9.2 Làm tròn, dịch phải số học và bão hòa
**Bài 2.1 (Dễ - L02):** Cho giá trị cộng dồn `acc = -5` và tham số dịch `shift = 1`. Tính kết quả `v` theo công thức làm tròn *round half up* của `SPEC.md` mục 5: `v = (acc + (1 << (shift - 1))) >>> shift`, và tính độ lệch giữa `v` với phép dịch phải số học thuần túy `acc >>> 1` (*floor*).
**Bài 2.2 (Trung bình - L02):** Xét bài toán lọc ảnh Sobel với cấu hình `shift = 0`, tắt ReLU (`relu = 0`) để giữ số âm. Giả sử 3 điểm ảnh sau bước dịch có giá trị `v1 = 140`, `v2 = -150`, `v3 = -18`. Hãy tìm 3 giá trị `int8` đầu ra sau bước bão hòa (saturation), và tính giá trị sai lệch nếu phần cứng chỉ cắt lấy 8 bit thấp của `v1 = 140` thay vì bão hòa.
**Bài 2.3 (Khó - L02, L08):** Cho phản ví dụ ở biên: `acc = 2147483647` (`0x7FFF_FFFF`), `shift = 1`, `relu = 0`. Tính giá trị đầu ra `int8` cuối cùng sau bước bão hòa `[-128, 127]` trong hai trường hợp: (a) phép cộng làm tròn thực hiện trên thanh ghi 33 bit có dấu đúng theo `SPEC.md` v0.5; (b) phép cộng làm tròn bị giới hạn trong thanh ghi 32 bit có dấu (bù 2).
**Multiple-Choice Question 2 (L02, L08):**
What happens if the hardware truncates an intermediate value of `140` to 8 bits instead of saturating it?
A. The value is automatically clamped to the maximum signed byte `127` by the subsequent ReLU stage.
B. The arithmetic right shift stage detects the overflow bit and asserts the status error flag immediately.
C. The least significant bit is lost during truncation, reducing the final output precision by one unit.
D. The value wraps around in two's complement to `-116`, turning a bright pixel into a dark negative one.

### 9.3 Tính kích thước qua các lớp tích chập và pool, kể cả kích thước lẻ
**Bài 3.1 (Dễ - L03, L10):** Lớp 1 của mạng MNIST (`SPEC.md` mục 6) nhận ảnh đầu vào `H = 28, W = 28, Cin = 1`, chạy tích chập `3x3` (stride `1`, không đệm), `Cout = 8`, bật `relu = 1` và `pool = 1` (gộp `2x2` bước `2`). Tính kích thước `(H_conv, W_conv)` ngay sau tích chập, kích thước `(Hout, Wout, Cout)` sau gộp và tổng số byte của vùng nhớ đầu ra lớp 1.
**Bài 3.2 (Trung bình - L03, L10):** Lớp 2 của mạng MNIST (`SPEC.md` mục 6) nhận đầu vào `H = 13, W = 13, Cin = 8`, chạy tích chập `3x3` (stride `1`, không đệm), `Cout = 16`, bật `pool = 1`. Tính kích thước ngay sau tích chập, tổng số điểm ảnh (theo không gian `H x W` trên mỗi kênh) bị loại bỏ do kích thước lẻ khi qua `pool` `2x2`, và tổng số byte đầu ra cấp cho lớp 3 (fully-connected).
**Bài 3.3 (Khó - L03):** Xét bài toán mở rộng Keyword Spotting 1-D (`SPEC.md` mục 5, 6) dùng kernel `1x3` (`Kh = 1, Kw = 3`) trên bản đồ đặc trưng có `H = 1, W = 15, Cin = 4, Cout = 8`. (a) Khi tắt gộp (`pool = 0`), tính kích thước `(Hout, Wout)` và số byte đầu ra. (b) Khi bật gộp (`pool = 1`), tính giá trị thập phân của thanh ghi `STATUS` và `CYCLES` sau khi CPU ghi `CTRL.start = 1`.
**Multiple-Choice Question 3 (L03):**
How does the NNA handle a `11x11` convolution output feature map when `2x2` max-pooling with stride 2 is enabled?
A. It pads the bottom and right borders with zeros before pooling, producing a `6x6` output per channel.
B. It aborts the layer execution immediately and sets both the `error` and `done` bits in the `STATUS` register.
C. It drops the last row and the last column, producing a `5x5` output per channel according to floor division.
D. It switches the last row and column to a `1x1` pooling window, keeping all border values in a `6x6` map.

### 9.4 Bố cục bộ nhớ HWC, thứ tự trọng số, little-endian, tính địa chỉ một phần tử
**Bài 4.1 (Dễ - L04):** Một bản đồ đặc trưng đầu vào đặt tại `SRC_ADDR = 0x1000_0000` có kích thước `H = 4, W = 4, Cin = 8` lưu theo thứ tự HWC (`SPEC.md` mục 5, chỉ số kênh biến thiên nhanh nhất, 1 byte/phần tử). Tính địa chỉ byte (hexa) của phần tử tại `(h = 2, w = 3, c = 5)` (đánh số từ `0`), địa chỉ từ 32-bit căn chỉnh 4 byte chứa phần tử đó, và vị trí dải bit của nó trong từ 32-bit theo chuẩn little-endian.
**Bài 4.2 (Trung bình - L04, L10):** Bộ trọng số của lớp 2 MNIST đặt tại `WGT_ADDR = 0x1000_0100`, có `Cout = 16, Kh = 3, Kw = 3, Cin = 8`, lưu theo thứ tự `[Cout][Kh][Kw][Cin]` (`1` byte/trọng số). Tính tổng dung lượng vùng trọng số này theo byte và địa chỉ byte (hexa) của trọng số tại `(cout = 3, kh = 1, kw = 2, cin = 6)`.
**Bài 4.3 (Khó - L04):** Lớp 3 MNIST (`Cout = 10`) có `BIAS_ADDR = 0x1000_1400` và `DST_ADDR = 0x1000_1EC0` (`10` byte đầu ra). (a) Cho `bias[2] = -258` (`int32`, tức `0xFFFF_FEFE`); hãy xác định địa chỉ và giá trị hexa của từng byte trong 4 byte biểu diễn `bias[2]` theo little-endian. (b) Khi NNA ghi từ 32-bit cuối cùng của vùng đầu ra `10` byte, hãy tính địa chỉ từ đó và giá trị mặt nạ `mem_wstrb[3:0]` (dạng nhị phân 4 bit).
**Multiple-Choice Question 4 (L04):**
Why is storing feature maps in HWC order advantageous when transitioning from Layer 2 (`5x5x16`) to Layer 3 (`400 -> 10`)?
A. The `5x5x16` HWC output is already contiguous as a 400-byte flat vector, requiring no memory reordering.
B. The HWC format compresses the 16 output channels into four 32-bit words without needing bias values.
C. The PicoRV32 hardware multiplier only fetches activations when the height index changes the fastest.
D. The HWC layout guarantees that the output byte count of every layer is strictly a multiple of sixteen.

### 9.5 Bắt tay valid/ready và APB
**Bài 5.1 (Dễ - L09):** Đọc giản đồ thời gian cổng nhớ NNA (`mem_valid` / `mem_ready`) dưới đây và cho biết các giao dịch hoàn tất ở cuối chu kỳ nào, cùng tổng số chu kỳ chờ (wait cycles) mà RAM đã chèn vào:
```text
Chu kỳ    |    C1    |    C2    |    C3    |    C4    |    C5    |
mem_valid |    1     |    1     |    1     |    1     |    1     |
mem_ready |    0     |    0     |    1     |    0     |    1     |
mem_addr  | 0x100000 | 0x100000 | 0x100000 | 0x100004 | 0x100004 |
```
**Bài 5.2 (Trung bình - L06, L09):** Đọc giản đồ giao dịch ghi APB vào NNA dưới đây. Chỉ ra chu kỳ mà giao dịch kết thúc theo tín hiệu bắt tay, chu kỳ xảy ra lỗi vi phạm giao thức APB và giải thích nguyên nhân:
```text
Chu kỳ    |  C1 (setup) | C2 (access) | C3 (access) | C4 (access) |
PSEL      |      1      |      1      |      1      |      1      |
PENABLE   |      0      |      1      |      1      |      1      |
PREADY    |      0      |      0      |      0      |      1      |
PADDR     |    0x18     |    0x18     |    0x20     |    0x20     |
```
**Bài 5.3 (Khó - L09):** Quan sát giản đồ cổng nhớ NNA dưới đây khi `mem_valid` hạ từ `1` về `0` ở `C3` dù `mem_ready = 0`. Theo `SPEC.md` mục 5, trường hợp duy nhất nào cho phép NNA rút lại yêu cầu bộ nhớ như vậy mà không coi là lỗi, và NNA phải nhả `Tensor RAM` về trạng thái `idle` trong tối đa bao nhiêu chu kỳ clock?
```text
Chu kỳ    |    C1    |    C2    |    C3    |    C4    |
mem_valid |    1     |    1     |    0     |    0     |
mem_ready |    0     |    0     |    0     |    0     |
mem_addr  | 0x100010 | 0x100010 | 0x100010 | 0x100010 |
```
**Multiple-Choice Question 5 (L09):**
Under the NNA native memory protocol, when is the master permitted to deassert `mem_valid` before `mem_ready` is high?
A. Whenever the slave inserts more than four consecutive wait cycles during a weight read transaction.
B. Whenever the APB bridge initiates a concurrent register read to check the `CYCLES` counter value.
C. Only when the memory address points to the last 32-bit word of an unaligned output feature map.
D. Only when a `soft_reset` command is issued while the accelerator is busy, withdrawing the pending request.

### 9.6 Tranh chấp tài nguyên và deadlock
**Bài 6.1 (Dễ - L01):** Ở đặc tả v0.1 (lỗi L01), CPU và NNA dùng chung một RAM dữ liệu duy nhất, và NNA giữ độc quyền RAM này suốt thời gian chạy. Giả sử một lớp NNA chạy mất `50.000` chu kỳ clock; đúng `10` chu kỳ sau khi ghi `CTRL.start = 1`, CPU gọi một hàm C cần ghi địa chỉ quay về vào `stack`. Tính số chu kỳ CPU bị giữ đứng chờ trước khi lệnh ghi `stack` đó hoàn tất.
**Bài 6.2 (Trung bình - L01):** Trong kiến trúc `SPEC.md` v0.5 (`CPU RAM` `32 KB` tại `0x0000_0000`, `Tensor RAM` `64 KB` tại `0x1000_0000`, thanh ghi NNA tại `0x4000_0000`), giả sử NNA bị lỗi kẹt vô hạn trong lúc `busy = 1` (đang giữ mux của `Tensor RAM`). Nếu hàm xử lý timeout của CPU đọc thử 1 từ tại `0x1000_0000` trước khi ghi `CTRL.soft_reset = 1` tại `0x4000_0000`, hệ thống sẽ rơi vào trạng thái gì và mất bao nhiêu chu kỳ để thoát?
**Bài 6.3 (Khó - L05, L10):** Tiêu chí 6 (`SPEC.md` mục 10) yêu cầu chạy khớp từng bit `1.000` ảnh MNIST (`784` byte/ảnh). Biết mạng MNIST dùng `5.224` byte trọng số, `136` byte bias và `1.762` byte cho 3 vùng đầu ra lớp (`1.352 + 400 + 10`). Tính tổng số byte cho `1` ảnh (kèm mạng và vùng đầu ra), tổng số byte nếu nạp sẵn cả `1.000` ảnh cùng mạng vào RAM, số byte vượt quá `Tensor RAM` `64 KB` (`65.536` byte), và cơ chế kiểm chứng được dùng để giải quyết.
**Multiple-Choice Question 6 (L01):**
Why did placing the CPU stack inside the shared data RAM create a critical system hazard in specification v0.1?
A. The PicoRV32 processor cannot execute arithmetic instructions unless the stack pointer targets address zero.
B. A stalled stack access during a function call prevented firmware from executing a `soft_reset` on a hung NNA.
C. The NNA DMA engine periodically zeroed out the upper kilobyte of shared memory where stack frames lived.
D. Concurrent stack pushes and weight reads corrupted the APB bridge address decoder within four clock cycles.

### 9.7 Thanh ghi: ghép/tách trường bit và điều kiện illegal
**Bài 7.1 (Dễ - L04):** Dựa vào bảng thanh ghi `SPEC.md` mục 5, hãy ghép các trường bit để tìm giá trị hexa 32-bit cần ghi vào 3 thanh ghi `DIM` (`0x18`), `CHAN` (`0x1C`) và `CFG` (`0x20`) cho lớp 1 MNIST: `width = 28, height = 28, cin = 1, cout = 8, kernel = 3x3 (mã 1), shift = 7, relu = 1, pool = 1`.
**Bài 7.2 (Trung bình - L03, L04):** Trước khi chạy, CPU ghi các địa chỉ hợp lệ và cấu hình: `DIM = 0x0000_020F`, `CHAN = 0x0010_0200`, `CFG = 0x0002_0501`. Hãy tách giá trị thập phân của các trường `width, height, cin, cout, kernel, shift, relu, pool`, cho biết điều kiện illegal nào bị vi phạm khi ghi `CTRL.start = 1`, và tính giá trị đọc về từ `STATUS` (`0x04`) cùng `CYCLES` (`0x24`).
**Bài 7.3 (Khó - L01, L09):** NNA vừa chạy xong một lớp hợp lệ mất `1.250` chu kỳ, đang ở trạng thái nghỉ (`busy = 0, done = 1, error = 0`) với `irq_en = 1`. Ngay sau đó, CPU thực hiện một lệnh ghi APB duy nhất vào `CTRL` (`0x00`) với giá trị `0x0000_0007` (`irq_en = 1, soft_reset = 1, start = 1`). Tính giá trị đọc về sau lệnh đó của `CTRL`, `STATUS`, `CYCLES` và mức logic của đường ngắt `irq`.
**Multiple-Choice Question 7 (L04, L10):**
What does the NNA do if valid start addresses are programmed, but `Cin = 512, Cout = 32, Kh = 3, Kw = 3` (`147,456` weight bytes) exceeds the `64 KB` tensor RAM?
A. It detects that the weight region length exceeds `65,536` bytes and immediately asserts `STATUS.error`.
B. It stalls the memory master port at the `64 KB` boundary and waits for firmware to issue a `soft_reset`.
C. It runs to completion and sets `done` while addresses wrap around inside the 16-bit tensor RAM space.
D. It spills the remaining `81,920` weight bytes over the bus bridge into the adjacent UART address space.

### 9.8 Kiểm chứng: coverage, liveness và phân loại góp ý của AI
**Bài 8.1 (Dễ - L02, L04):** Trong môi trường UVM (`SO-TAY-HOC.md` mục 6, 7.4), giả sử toàn bộ các bài test đã chạy qua mọi tổ hợp tham số khiến `Functional coverage = 100%`, nhưng RTL bị lỗi trừ nhầm `bias` thay vì cộng `bias`. Thành phần nào trong UVM sẽ báo lỗi, và nếu người viết testbench quên nối thành phần đó thì `Functional coverage` báo bao nhiêu phần trăm?
**Bài 8.2 (Trung bình - L06, L09):** Để chứng minh tính chất liveness "mọi lần `start` hợp lệ đều kết thúc (`done = 1`)" bằng SymbiYosys (`SPEC.md` mục 8): (a) Hãy tính tổng số phép nhân-cộng của cấu hình lớn nhất (`H = 32, W = 32, Kh = 3, Kw = 3, Cin = 512, Cout = 32`) và tổng số phép nhân-cộng khi thu nhỏ mỗi chiều về tối đa `4` (`H = 4, W = 4, Kh = 3, Kw = 3, Cin = 4, Cout = 4`). (b) Nêu đủ `2` giả định môi trường (assumptions) bắt buộc để phép chứng minh liveness này thành công.
**Bài 8.3 (Khó - L01, L04, L10):** Khi rà soát dự án, AI nêu 3 nhận định: (1) "Ở đặc tả v0.1, cả code lẫn stack đều nằm trong RAM dùng chung với NNA nên CPU kẹt ngay bước nạp lệnh"; (2) "OpenRAM sky130 chỉ có macro tối đa `4 KB` nên không thể tạo `Tensor RAM` `16 KB` từ các macro `8 KB`"; (3) "Cấu hình `Cin = 512, Cout = 32, kernel = 3x3` có vùng trọng số nặng `147.456` byte, vượt `64 KB` nên NNA sẽ đọc tràn sang vùng địa chỉ ngoại vi khác". Hãy kiểm chứng số byte ở ý (3) và phân loại đúng/sai cho từng nhận định theo quy trình 4 bước ở mục 3 `SO-TAY-HOC.md`.
**Multiple-Choice Question 8 (L06, L09):**
Why must the formal liveness proof ("every valid `start` eventually reaches `done`") include a bounded memory latency assumption?
A. Without a bound, the memory slave could legally hold `mem_ready` low forever, falsifying the property.
B. SymbiYosys cannot synthesize SystemVerilog assertions unless every clock cycle has zero wait states.
C. A bounded wait-state assumption reduces the 33-bit accumulator width down to 16 bits during formal runs.
D. The APB slave interface drops `PREADY` permanently whenever the tensor RAM delays a read by two cycles.

### 9.10 Vi kiến trúc và sức mạnh của bộ test (mốc M2)
**Bài 10.1 (Dễ - mục 7.8):** Tính số phép nhân-cộng của từng lớp MNIST khi chạy trên bộ tăng tốc. Lưu ý lớp có pool phải tính đủ 4 điểm con cho mỗi đầu ra: lớp 1 ra `13 x 13 x 8`, kernel 3x3, `Cin = 1`; lớp 2 ra `5 x 5 x 16`, kernel 3x3, `Cin = 8`; lớp 3 là `400 -> 10`.
**Bài 10.2 (Trung bình - mục 7.8):** Một ảnh MNIST cần `167.872` phép nhân-cộng, `98.522` lần đọc trượt bộ đệm (mỗi lần 2 chu kỳ), `1.762` lần đọc bias, `7.018` lần hậu xử lý và `1.762` lần ghi (mỗi việc 1 chu kỳ). (a) Tính tổng chu kỳ. (b) Đọc bộ nhớ (trượt bộ đệm + bias) chiếm bao nhiêu phần trăm, làm tròn xuống số nguyên?
**Bài 10.3 (Khó - L15):** Một ca test có `657` tích trong mỗi điểm đầu ra, mỗi tích có trị tuyệt đối không quá `64`, bias không quá `32`. (a) Trị tuyệt đối lớn nhất của bộ cộng dồn là bao nhiêu? (b) Với `shift = 12`, đầu ra lớn nhất có thể là bao nhiêu (làm tròn half up)? (c) Một lỗi làm bộ cộng dồn lệch `+40` khi giá trị đúng là `600`: đầu ra với `shift = 12` và với `shift = 3` thay đổi thế nào?

### 9.11 Formal và coverage (mốc M3)
**Bài 11.1 (Dễ - L20):** Bin "địa chỉ sai" đã đầy nhờ một ca `SRC_ADDR` lệch căn chỉnh. RTL kiểm riêng 4 địa chỉ, mỗi địa chỉ có 3 kiểu sai (không chia hết cho 4, dưới đáy RAM, từ cuối RAM trở đi). (a) Cần bao nhiêu ca để mỗi phép kiểm đều được thử? (b) Thêm 2 chiều (`height`, `width`), mỗi chiều 2 giá trị sai (0 và 33), tổng là bao nhiêu ca?
**Bài 11.2 (Trung bình - mục 7.10):** Dùng công thức `E = Hout x Wout x Cout x (2 + S x (Kh x Kw x Cin + 1))`, tính số việc của từng lớp MNIST và tổng. So với mục 7.8: tổng này bằng tổng những dòng nào trong sổ chu kỳ?
**Bài 11.3 (Trung bình - L19):** RAM trả lời trong tối đa `B = 2` chu kỳ chờ. (a) Khoảng cách lớn nhất giữa hai việc là bao nhiêu chu kỳ? (b) Lớp 3 của MNIST (fully connected 400 -> 10) chắc chắn xong trong bao nhiêu chu kỳ theo cận trên này?
**Bài 11.4 (Khó - L21):** Một lượt tiêm 33 lỗi cho kết quả: 14 FAIL, 16 UNKNOWN, 3 hết giờ. (a) Bao nhiêu lỗi được xác nhận là bị bắt? (b) Sau khi dò thêm, 17 trong 19 lỗi còn lại có phản ví dụ; 2 lỗi cuối chỉ lộ khi bỏ giả định "không có soft reset". Tổng cuối cùng là bao nhiêu, và 2 lỗi cuối dạy điều gì về giả định?

### 9.12 Ghép SoC và sức mạnh của testbench (mốc M4)
**Bài 12.1 (Dễ - mục 7.13):** Với bản đồ địa chỉ của SoC, mỗi địa chỉ sau thuộc vùng nào và offset trong vùng là bao nhiêu: `0x0000_7FFC`, `0x1000_2400`, `0x4000_1004`, `0x4001_0004`?
**Bài 12.2 (Dễ - mục 7.17):** UART gửi ký tự `'A'` (`0x41`) với `CLKDIV = 4`. (a) Viết dãy 10 bit trên dây theo thứ tự thời gian. (b) Khung dài bao nhiêu chu kỳ? (c) Bit start bắt đầu ở chu kỳ `t0`; bên nhận lấy mẫu bit `d3` ở chu kỳ nào? (d) Lượt chạy 1.000 ảnh in `30.031` ký tự; riêng việc gửi tốn ít nhất bao nhiêu chu kỳ?
**Bài 12.3 (Trung bình - mục 7.14, 7.20):** Ở M2 một ảnh MNIST tốn `375.458` chu kỳ khi RAM trả lời ngay. Trong SoC mỗi lần truy cập RAM thêm 1 chu kỳ chờ; engine có `98.522` lần đọc vào bộ đệm, `1.762` lần đọc bias, `1.762` lần ghi. (a) Tổng số chu kỳ `busy` trong SoC? (b) Firmware đo được `478.347` chu kỳ cho cả mạng; phần của CPU là bao nhiêu chu kỳ, và chiếm bao nhiêu phần vạn (làm tròn xuống)?
**Bài 12.4 (Trung bình - mục 7.16):** Trong phép thử `T stall`, firmware đo được `el = 0x2b09f` chu kỳ từ trước lệnh `start` đến khi đọc xong, và `CYCLES = 0x2b07e`. (a) Đổi hai số sang thập phân. (b) Hiệu là bao nhiêu chu kỳ, và nó gồm những việc gì? (c) Nếu bộ chọn quyền không giữ CPU lại, `el` sẽ cỡ bao nhiêu?
**Bài 12.5 (Khó - L26, L27):** Vòng tiêm lỗi 1 có `41` lỗi: `6` không build được, `24` bị bắt. (a) Bao nhiêu lỗi lọt? (b) Tỉ lệ bắt đúng (làm tròn xuống phần trăm) là bao nhiêu, và con số sai nếu gộp nhầm lỗi build vào "bắt được" là bao nhiêu? (c) Vòng 2 có `46` lỗi, `6` lỗi build, `1` lỗi lọt: tỉ lệ bắt là bao nhiêu?
**Multiple-Choice Question 12 (L26):**
Why did skipping the APB SETUP phase in the bridge survive a run of 1,000 bit-exact images?
A. The golden model only compares the final ten logits and ignores every intermediate feature map.
B. Both slaves act on PSEL and PENABLE alone, so data still arrived and only a monitor could object.
C. Verilator optimises away the SETUP phase whenever PREADY is tied high in both of the peripherals.
D. The firmware never writes any register, so the bridge was not exercised by the thousand images.

### 9.13 Đo tăng tốc (mốc M5)
**Bài 13.1 (Dễ - mục 7.20):** Bản C tốn trung bình `16.070.463` chu kỳ mỗi ảnh, qua NNA tốn `478.347`. (a) Tăng tốc bao nhiêu lần (2 chữ số thập phân, làm tròn xuống)? (b) Với từng lớp (`7.948.271` so với `176.545`; `7.895.591` so với `291.476`; `226.484` so với `10.333`), tăng tốc bao nhiêu (làm tròn 1 chữ số)?
**Bài 13.2 (Trung bình - L28):** Ba lớp có `48.672`, `115.200`, `4.000` phép nhân-cộng. Tính số chu kỳ cho mỗi phép nhân-cộng của bản C và của NNA ở từng lớp (làm tròn 1 chữ số). Vì sao lớp 1 của bản C đắt nhất?
**Bài 13.3 (Khó - mục 7.20):** Tổng bản C của ảnh đầu là `16.070.346` chu kỳ. (a) Nếu chỉ lớp 1 và 2 chạy trên NNA còn lớp 3 chạy C, tăng tốc là bao nhiêu (làm tròn 1 chữ số)? (b) Nếu NNA nhanh vô hạn ở lớp 1 và 2, trần tăng tốc là bao nhiêu (làm tròn xuống)?
**Bài 13.5 (Trung bình - L28):** Bản C tối ưu tay tốn `5.825.509` chu kỳ mỗi ảnh (`167.872` phép nhân-cộng). (a) Nó nhanh hơn mô hình chuẩn (`16.070.463`) bao nhiêu lần (2 chữ số, làm tròn xuống)? (b) NNA (`478.347`) nhanh hơn nó bao nhiêu lần? (c) Mỗi phép nhân-cộng tốn bao nhiêu chu kỳ (1 chữ số)? Vòng trong có 7 lệnh máy; trung bình mỗi lệnh khoảng bao nhiêu chu kỳ?
**Bài 13.4 (Trung bình - mục 7.20):** (a) Lượt Sobel (ảnh 28x28, kernel 3x3, 2 kênh ra) và lượt blur (1 kênh ra) có bao nhiêu phép nhân-cộng? (b) Blur dùng 9 trọng số bằng 7 và `shift = 6`. Một vùng 3x3 toàn giá trị `100` cho đầu ra bao nhiêu, và trung bình thật là bao nhiêu?
**Multiple-Choice Question 13 (L28):**
Which statement about the measured 33.6x speed-up is the most accurate one to give in an interview?
A. It holds for any C implementation because the cycle counter measures hardware time, not code.
B. It is against the unoptimised reference C at -O2; against hand-tuned C the figure drops to 12.2x.
C. It is a lower bound, since the plain-C run did not have to copy weights into the tensor RAM first.
D. It was measured on one image only, so it may change by a factor of two on the other test images.

### 9.14 Thiết kế vật lý, công suất, FPGA (mốc M6)
**Bài 14.1 (Dễ - mục 7.22):** Chu kỳ clock 20 ns. (a) Lượt 14 có setup slack xấu nhất `+0,3638` ns; tần số ước lượng là bao nhiêu MHz (2 chữ số thập phân)? (b) Lượt 01 có slack `−1,2162` ns; tần số ước lượng? (c) Vì sao hai con số này không phải "tần số tối đa đã đo"?
**Bài 14.2 (Trung bình - mục 7.24):** Diện tích cell lượt 01 là `63.674,8` µm², lượt 14 là `91.874,4` µm²; diện tích lõi là `208.940` µm². (a) Diện tích cell tăng bao nhiêu phần trăm từ lượt 01 đến lượt 14 (1 chữ số)? (b) Ở lượt 14 cell chiếm bao nhiêu phần trăm diện tích lõi (1 chữ số)? (c) Phần tăng đó mua được gì?
**Bài 14.3 (Trung bình - mục 7.26):** Công suất theo ảnh thật `4,091753` mW, theo hoạt động mặc định `3,137402` mW; cửa sổ đo `375.560` chu kỳ ở 50 MHz; phần switching `1,548090` mW. (a) Cửa sổ dài bao nhiêu ms? (b) Năng lượng một ảnh bao nhiêu µJ (2 chữ số)? (c) Con số mặc định thấp hơn con số thật bao nhiêu phần trăm (1 chữ số)? (d) Switching chiếm bao nhiêu phần trăm tổng (1 chữ số)?
**Bài 14.4 (Trung bình - mục 7.27):** Trên FPGA, slack setup nội bộ của NNA là `+6,173` ns, của SoC là `+6,201` ns, chu kỳ 20 ns. (a) Tính hai tần số ước lượng (2 chữ số). (b) Hold ở biên của NNA là `−1,528` ns với trễ vào tối thiểu `0` ns. Nếu chỉ đổi trễ vào tối thiểu, cần ít nhất bao nhiêu ns để slack đó bằng 0? Vì sao dự án không làm vậy?
**Bài 14.5 (Khó - mục 7.25):** Số driver vi phạm fanout: lượt 11a `39`, lượt 12 `186`, lượt 13 `204`, lượt 14 `361`, trong đó `23` thuộc cây clock. (a) Lượt 14 có bao nhiêu driver dữ liệu và điều khiển vi phạm? (b) Từ lượt 11a đến lượt 14 con số tăng bao nhiêu lần (1 chữ số)? (c) Ba lượt 12, 13, 14 khác 11a ở tham số nào, và vì sao tham số đó làm fanout tăng?
**Bài 14.6 (Trung bình - mục 7.25, L47):** Chân diode `0,000878` pF, chân vào `and2_1` `0,001462` pF, chân D của `dfxtp_1` `0,001678` pF. (a) Một diode bằng bao nhiêu phần một tải `and2_1` và một tải `dfxtp_1` (2 chữ số)? (b) Một dây có 10 tải `and2_1` và 11 diode: tổng điện dung chân bằng bao nhiêu tải `and2_1` (1 chữ số)? (c) Trong 361 dây vượt của lượt 14, 338 dây có tối đa 10 tải thật. Bao nhiêu phần trăm số vi phạm là do đếm diode (1 chữ số)?
**Multiple-Choice Question 14 (L40, mục 7.25):**
Run 14 exits with code 0 and reports zero slew, capacitance, antenna, DRC and LVS violations, but 361 fanout violations. Which statement is accurate?
A. The run is clean in every respect, because the flow would have stopped on any real violation.
B. The run meets the acceptance checks used here; fanout is violated and reported as an open limit.
C. The run fails signoff, because a fanout violation always implies a hidden slew violation.
D. The run cannot be judged, because fanout is only meaningful before detailed routing is done.

### 9.9 Đáp án

**Bài 1.1 (L08, L10):** Đáp án: nhỏ nhất `-16.256`, lớn nhất `16.384`, cần `16` bit có dấu.
- Tích nhỏ nhất: `(-128) * 127 = -16.256`; tích lớn nhất: `(-128) * (-128) = +16.384`.
- Số có dấu 15 bit chỉ biểu diễn được `[-16.384, 16.383]`, thiếu 1 đơn vị cho `+16.384` nên phải dùng `16` bit có dấu `[-32.768, 32.767]`.

**Bài 1.2 (L08, L10):** Đáp án: tổng tích lớn nhất `75.497.472`, cần `28` bit có dấu.
- Số phép nhân cho một điểm đầu ra: `3 * 3 * 512 = 4.608`; tổng tích lớn nhất: `4.608 * (-128) * (-128) = 4.608 * 16.384 = 75.497.472`.
- Vì `2^26 = 67.108.864 < 75.497.472 <= 2^27 - 1 = 134.217.727`, tổng tích nằm gọn trong dải `28` bit có dấu `[-134.217.728, 134.217.727]`.

**Bài 1.3 (L08, L10):** Đáp án: lớn nhất `3.296.722.943`, nhỏ nhất `-2.222.981.120` (hoặc `-2.222.391.296` trước cộng bù), cần `33` bit có dấu.
- Cận trên dương lớn nhất: `2.147.483.647 (bias) + 75.497.472 (sum) + 1.073.741.824 (2^30) = 3.296.722.943`.
- Cận dưới âm nhỏ nhất theo biên đối xứng `SPEC.md`: `-2.147.483.648 - 75.497.472 = -2.222.981.120` (với tích thực `(-128)*127` là `-2.147.483.648 - 74.907.648 = -2.222.391.296`).
- Cả hai biên đều nằm trong dải `33` bit có dấu `[-4.294.967.296, 4.294.967.295]`, nên `33` bit là đủ (34 bit ở v0.3 là dư 1 bit).
**MCQ 1:** **B** — Cộng trong 32 bit bị tràn số khi gặp biên dương lớn, còn dải 33 bit có dấu chứa trọn khoảng `[-2.222.981.120, 3.296.722.943]`.

**Bài 2.1 (L02):** Đáp án: `v = -2`, độ lệch `1` đơn vị so với dịch thuần túy (`-3`).
- Theo công thức *round half up*: `v = (-5 + (1 << 0)) >>> 1 = (-4) >>> 1 = -2`.
- Dịch phải số học thuần túy lấy sàn (*floor*): `-5 >>> 1 = -3`, làm lệch `1` đơn vị và phá vỡ tiêu chí khớp từng bit.

**Bài 2.2 (L02):** Đáp án: sau bão hòa là `127, -128, -18`; nếu cắt 8 bit thấp thì `140` biến thành `-116` (lệch `243` đơn vị).
- Bão hòa kẹp về đoạn `[-128, 127]`: `140 -> 127`, `-150 -> -128`, còn `-18` giữ nguyên là `-18` vì `relu = 0`.
- Nếu chỉ cắt lấy 8 bit thấp: `140 = 0x8C` trong biểu diễn bù 2 8-bit có giá trị `140 - 256 = -116` (điểm rất sáng biến thành rất tối).

**Bài 2.3 (L02, L08):** Đáp án: (a) `127`; (b) `-128`.
- (a) Với bộ cộng 33 bit: `(2.147.483.647 + 1) >>> 1 = 2.147.483.648 >>> 1 = 1.073.741.824`, bão hòa về biên dương `127`.
- (b) Với bộ cộng 32 bit có dấu: `2.147.483.647 + 1` tràn cuộn thành `-2.147.483.648`, dịch phải 1 bit ra `-1.073.741.824`, bão hòa về biên âm `-128`.
**MCQ 2:** **D** — Số `140` (`0x8C`) khi cắt 8 bit có bit dấu bằng `1`, bị hiểu thành `-116` trong hệ bù 2.

**Bài 3.1 (L03, L10):** Đáp án: sau tích chập `26 x 26`, sau pool `13 x 13 x 8`, dung lượng `1.352` byte.
- Tích chập `3x3` không đệm làm mỗi chiều giảm `2`: `H_conv = 28 - 3 + 1 = 26`, `W_conv = 26`.
- Gộp `2x2` bước `2`: `Hout = floor(26 / 2) = 13`, `Wout = 13`; dung lượng vùng nhớ đầu ra: `13 * 13 * 8 = 1.352` byte.

**Bài 3.2 (L03, L10):** Đáp án: sau tích chập `11 x 11`, bỏ `21` điểm ảnh/kênh (1 hàng + 1 cột cuối), tổng đầu ra `400` byte.
- Sau tích chập `3x3`: `H_conv = 13 - 2 = 11`, `W_conv = 11` (`121` điểm/kênh).
- Gộp `2x2` bỏ hàng thứ 11 và cột thứ 11, giữ lại `floor(11 / 2) = 5` (`5 x 5 = 25` điểm/kênh, tức bỏ `121 - 100 = 21` điểm/kênh); tổng số byte ra: `5 * 5 * 16 = 400` byte.

**Bài 3.3 (L03):** Đáp án: (a) `Hout = 1, Wout = 13`, `104` byte; (b) `STATUS = 6` (`0x0000_0006`), `CYCLES = 0`.
- (a) Sau tích chập `1x3`: `H_conv = 1 - 1 + 1 = 1`, `W_conv = 15 - 3 + 1 = 13`; khi `pool = 0`, số byte đầu ra là `1 * 13 * 8 = 104` byte.
- (b) Khi `pool = 1`, đầu ra tích chập có `H_conv = 1 < 2` (nhỏ hơn cửa sổ pool `2x2`) nên rơi vào cấu hình illegal: NNA bật `error = 1, done = 1` (`STATUS = 6`) và `CYCLES = 0`.
**MCQ 3:** **C** — Theo `SPEC.md` mục 5 và L03, khi chiều cao hoặc chiều rộng lẻ, hàng/cột cuối bị loại bỏ (`floor(11/2) = 5`).

**Bài 4.1 (L04):** Đáp án: địa chỉ byte `0x1000_005D`, địa chỉ từ `0x1000_005C`, dải bit `[15:8]`.
- Trong HWC (`[H][W][C]`): `offset = (h * W + w) * Cin + c = (2 * 4 + 3) * 8 + 5 = 93 = 0x5D` -> địa chỉ byte `0x1000_005D`.
- Địa chỉ từ 32-bit căn chỉnh 4 byte là `0x1000_005D & ~0x3 = 0x1000_005C` (offset `92`); số dư `93 % 4 = 1` nên theo little-endian byte này nằm ở bit `[15:8]`.

**Bài 4.2 (L04, L10):** Đáp án: tổng `1.152` byte, địa chỉ trọng số cần tìm là `0x1000_0206`.
- Tổng số byte trọng số lớp 2: `16 * 3 * 3 * 8 = 1.152` byte.
- Theo thứ tự `[Cout][Kh][Kw][Cin]`: `offset = ((3 * 3 + 1) * 3 + 2) * 8 + 6 = 32 * 8 + 6 = 262 = 0x106` -> địa chỉ `0x1000_0100 + 0x106 = 0x1000_0206`.

**Bài 4.3 (L04):** Đáp án: (a) `0x1000_1408..0x1000_140B` lần lượt chứa `0xFE, 0xFE, 0xFF, 0xFF`; (b) địa chỉ từ `0x1000_1EC8`, `mem_wstrb = 4'b0011` (`3`).
- (a) `bias[2]` bắt đầu tại `0x1000_1400 + 2 * 4 = 0x1000_1408`; số `-258 = 0xFFFF_FEFE` xếp theo little-endian (byte thấp ở địa chỉ thấp) là `0xFE, 0xFE, 0xFF, 0xFF`.
- (b) Vùng đầu ra `10` byte gồm từ 0 (`0x1000_1EC0`), từ 1 (`0x1000_1EC4`) và từ 2 cuối tại `0x1000_1EC8` chỉ chứa 2 byte (byte 8, 9 ở `[15:0]`), nên `mem_wstrb[3:0] = 4'b0011`.
**MCQ 4:** **A** — Nhờ thứ tự HWC, `5x5x16` byte đầu ra lớp 2 đã nằm liên tiếp thành đúng dãy phẳng `400` phần tử cho lớp FC mà không cần chép lại.

**Bài 5.1 (L09):** Đáp án: giao dịch 1 xong ở cuối `C3`, giao dịch 2 xong ở cuối `C5`, tổng cộng `3` chu kỳ chờ.
- Giao dịch truyền chỉ hoàn tất tại sườn lên clock mà cả `mem_valid = 1` và `mem_ready = 1`, tức cuối `C3` (cho `0x100000`) và cuối `C5` (cho `0x100004`).
- Giao dịch 1 chờ `2` chu kỳ (`C1, C2`), giao dịch 2 chờ `1` chu kỳ (`C4`), tổng số chu kỳ chờ là `2 + 1 = 3`.

**Bài 5.2 (L06, L09):** Đáp án: kết thúc ở `C4`, vi phạm giao thức tại `C3` do đổi `PADDR` khi `PREADY = 0`.
- Pha access bắt đầu từ `C2` (`PSEL = 1, PENABLE = 1`) và chỉ kết thúc ở `C4` khi `PREADY = 1`.
- Tại `C2`, `PREADY = 0` báo ngoại vi chưa sẵn sàng, nhưng sang `C3` master lại đổi `PADDR` từ `0x18` sang `0x20`, vi phạm quy tắc giữ nguyên địa chỉ trong suốt giao dịch APB.

**Bài 5.3 (L09):** Đáp án: khi có lệnh `CTRL.soft_reset = 1` lúc NNA đang bận; tối đa `4` chu kỳ clock.
- Bình thường NNA phải giữ `mem_valid = 1` và địa chỉ ổn định cho đến khi `mem_ready = 1`.
- Ngoại lệ duy nhất trong `SPEC.md` mục 5 là khi nhận `soft_reset` lúc đang `busy`: NNA rút lại `mem_valid` về `0` ngay và phải về `idle`, nhả `Tensor RAM` trong tối đa `4` chu kỳ.
**MCQ 5:** **D** — `SPEC.md` mục 5 quy định chỉ khi `soft_reset` lúc đang bận thì NNA mới hạ `mem_valid` mà không chờ `mem_ready`.

**Bài 6.1 (L01):** Đáp án: `49.990` chu kỳ clock.
- Bộ tăng tốc giữ độc quyền RAM dùng chung từ chu kỳ `1` đến hết chu kỳ `50.000`.
- CPU truy cập `stack` ở chu kỳ `10` nên bị giữ lại chờ đúng `50.000 - 10 = 49.990` chu kỳ mới hoàn tất lệnh ghi `stack`.

**Bài 6.2 (L01):** Đáp án: rơi vào trạng thái khóa chết (*deadlock*), số chu kỳ chờ là vô hạn (không bao giờ thoát).
- Khi CPU đọc `0x1000_0000` (`Tensor RAM`), bộ mux giữ CPU đứng chờ cho đến khi NNA nhả `Tensor RAM`.
- Nhưng NNA đang bị kẹt vô hạn và chờ CPU chạy tới lệnh ghi `CTRL.soft_reset = 1` ở `0x4000_0000` để được giải phóng, tạo thành vòng chờ khóa chết (*deadlock*).

**Bài 6.3 (L05, L10):** Đáp án: 1 ảnh tốn `7.906` byte; 1.000 ảnh kèm mạng tốn `791.122` byte (riêng 1.000 ảnh là `784.000` byte); vượt `725.586` byte (riêng ảnh vượt `718.464` byte); giải quyết bằng *backdoor load*.
- Dung lượng cho 1 ảnh chạy demo: `5.224 (trọng số) + 136 (bias) + 784 (1 ảnh) + 1.762 (đầu ra 3 lớp) = 7.906` byte.
- Với `1.000` ảnh (`784.000` byte), tổng cộng cần `784.000 + 7.122 = 791.122` byte, vượt quá `65.536` byte của `Tensor RAM` là `791.122 - 65.536 = 725.586` byte; vì vậy testbench nạp thẳng ảnh kế tiếp vào `Tensor RAM` giữa các lần chạy (*backdoor load*).
**MCQ 6:** **B** — Nếu NNA bị treo trong khi giữ RAM chứa `stack`, CPU cũng bị treo khi gọi hàm và mất khả năng phát lệnh `soft_reset`.

**Bài 7.1 (L04):** Đáp án: `DIM = 0x0000_1C1C`, `CHAN = 0x0008_0001`, `CFG = 0x0003_0701`.
- `DIM`: `width [5:0] = 28 (0x1C)`, `height [13:8] = 28 (0x1C)` -> `(28 << 8) | 28 = 0x0000_1C1C` (`7.196`).
- `CHAN`: `cin [9:0] = 1 (0x001)`, `cout [21:16] = 8 (0x08)` -> `(8 << 16) | 1 = 0x0008_0001` (`524.289`).
- `CFG`: `kernel [1:0] = 1`, `shift [12:8] = 7`, `relu [16] = 1`, `pool [17] = 1` -> `(1 << 17) | (1 << 16) | (7 << 8) | 1 = 0x0003_0701` (`198.401`).

**Bài 7.2 (L03, L04):** Đáp án: `width = 15, height = 2, cin = 512, cout = 16, kernel = 1 (3x3), shift = 5, relu = 0, pool = 1`; vi phạm `height < Kh` (và đầu ra `< 2x2` khi bật `pool`); `STATUS = 6` (`0x0000_0006`), `CYCLES = 0`.
- Tách bit: `DIM` có `width = 0x0F = 15`, `height = 0x02 = 2`; `CHAN` có `cin = 0x200 = 512`, `cout = 0x10 = 16`; `CFG` có `kernel = 1 (3x3)`, `shift = 5`, `relu = 0`, `pool = 1`.
- Vì `height = 2 < 3` (nhỏ hơn chiều cao kernel `3x3`), cấu hình là illegal; khi ghi `start`, NNA không truy cập RAM, bật `error = 1, done = 1` (`STATUS = 0x0000_0006`) và đặt `CYCLES = 0`.

**Bài 7.3 (L01, L09):** Đáp án: `CTRL = 4` (`0x0000_0004`), `STATUS = 0` (`0x0000_0000`), `CYCLES = 1250`, `irq = 0`.
- Theo `SPEC.md` mục 5, khi `start` và `soft_reset` cùng được ghi bằng `1`, `soft_reset` được ưu tiên và không có lượt chạy nào bắt đầu; `soft_reset` lúc `idle` chỉ xóa `done` và `error` về `0`, giữ nguyên `CYCLES = 1250` và `irq_en = 1`.
- Khi đọc lại: `start` và `soft_reset` luôn đọc ra `0` nên `CTRL = 0x0000_0004`, `STATUS = 0x0000_0000`, và `irq = STATUS.done & CTRL.irq_en = 0 & 1 = 0`.
**MCQ 7:** **C** — NNA chỉ kiểm tra 4 địa chỉ bắt đầu chứ không kiểm tra độ dài vùng nhớ; `Tensor RAM` chỉ giải mã 16 bit thấp nên truy cập vượt `64 KB` sẽ cuộn vòng trong `Tensor RAM`.

**Bài 8.1 (L02, L04):** Đáp án: `Scoreboard` phát hiện lỗi; nếu quên nối `Scoreboard` thì `Functional coverage` vẫn đạt `100%`.
- `Functional coverage` (`covergroup`) chỉ ghi nhận các tổ hợp cấu hình trong đặc tả đã được thử qua hay chưa, hoàn toàn không biết đầu ra đúng hay sai.
- Việc so khớp từng byte đầu ra với mô hình chuẩn C (qua DPI-C) là nhiệm vụ của `Scoreboard`.

**Bài 8.2 (L06, L09):** Đáp án: (a) cấu hình lớn nhất `132.710.400` phép nhân-cộng, cấu hình thu nhỏ `576` phép nhân-cộng; (b) `2` giả định: RAM trả lời trong số chu kỳ hữu hạn và không có `soft_reset` giữa chừng.
- (a) Cấu hình lớn nhất (`Hout = Wout = 30`): `30 * 30 * 32 * 9 * 512 = 132.710.400` phép nhân-cộng (gây bùng nổ không gian trạng thái); khi thu nhỏ về `4` (`Hout = Wout = 2`): `2 * 2 * 4 * 9 * 4 = 576` phép nhân-cộng.
- (b) Hai giả định bắt buộc (`SPEC.md` mục 8): mọi yêu cầu cổng nhớ đều được trả lời (`mem_ready = 1`) trong một số chu kỳ giới hạn cố định, và không phát lệnh `soft_reset` trong suốt lượt chạy.

**Bài 8.3 (L01, L04, L10):** Đáp án: vùng trọng số nặng `147.456` byte; nhận định (1) Sai (bỏ qua), nhận định (2) Sai (bỏ qua/cập nhật rủi ro), nhận định (3) Đúng số byte nhưng Sai hành vi tràn sang ngoại vi.
- Nhận định (1) **Sai**: đối chiếu `SPEC.md` v0.1 (`6fadf9e`), code nằm ở RAM lệnh riêng, chỉ dữ liệu và `stack` dùng chung. Nhận định (2) **Sai**: thư viện OpenRAM sky130 có đủ các cỡ `1, 2, 4, 8 KB`, ghép ba macro `8 KB` hoàn toàn hợp lệ.
- Nhận định (3) **Đúng một nửa**: số byte trọng số là `32 * 3 * 3 * 512 = 147.456` byte (`> 65.536` byte) và NNA không kiểm độ dài vùng nhớ, nhưng `Tensor RAM` chỉ giải mã 16 bit địa chỉ thấp nên truy cập sẽ cuộn vòng trong `Tensor RAM` chứ không tràn sang ngoại vi khác.
**MCQ 8:** **A** — Nếu không giả định độ trễ bộ nhớ hữu hạn, RAM hợp lệ được quyền giữ `mem_ready = 0` mãi mãi, làm tính chất liveness sai ngay từ đề bài.

**Bài 10.1 (mục 7.8):** Đáp án: `48.672`, `115.200`, `4.000`; tổng `167.872`.
- Lớp 1: `13 * 13 * 4 * 8 * 9 * 1 = 48.672`. Lớp 2: `5 * 5 * 4 * 16 * 9 * 8 = 115.200`. Lớp 3: `400 * 10 = 4.000`.

**Bài 10.2 (mục 7.8):** Đáp án: (a) `375.458` chu kỳ; (b) `52%`.
- (a) `167.872 + 98.522 * 2 + 1.762 + 7.018 + 1.762 = 375.458`.
- (b) `(197.044 + 1.762) / 375.458 = 198.806 / 375.458`, khoảng `52,9%`, làm tròn xuống `52%`.

**Bài 10.3 (L15):** Đáp án: (a) `42.080`; (b) `10`; (c) `shift = 12`: `0 -> 0` (không đổi); `shift = 3`: `75 -> 80`.
- (a) `657 * 64 + 32 = 42.080`. (b) `(42.080 + 2.048) >> 12 = 10`.
- (c) `shift = 12`: `(600 + 2.048) >> 12 = 0` và `(640 + 2.048) >> 12 = 0`. `shift = 3`: `(600 + 4) >> 3 = 75` và `(640 + 4) >> 3 = 80`. Cùng một lỗi, ca test đầu không thấy, ca test sau thấy.

**Bài 11.1 (L20):** Đáp án: (a) `12` ca; (b) `16` ca.
- (a) `4 x 3 = 12`. (b) `12 + 2 x 2 = 16`, đúng số ca đã thêm vào `nna_illegal_test`.

**Bài 11.2 (mục 7.10):** Đáp án: `56.784`, `117.600`, `4.030`; tổng `178.414`.
- Lớp 1: `13 x 13 x 8 x (2 + 4 x (9 x 1 + 1)) = 1.352 x 42 = 56.784`. Lớp 2: `5 x 5 x 16 x (2 + 4 x (9 x 8 + 1)) = 400 x 294 = 117.600`. Lớp 3: `10 x (2 + 400 + 1) = 4.030`.
- Tổng bằng `167.872` phép nhân-cộng `+ 1.762` đọc bias `+ 7.018` hậu xử lý `+ 1.762` ghi `= 178.414`; chỉ không tính dòng đọc trượt bộ đệm.

**Bài 11.3 (L19):** Đáp án: (a) `9` chu kỳ; (b) `36.270` chu kỳ.
- (a) `2 x 2 + 5 = 9`. (b) `4.030 x 9 = 36.270`. Đây là cận trên, không phải số đo.

**Bài 11.4 (L21):** Đáp án: (a) `14`; (b) `33`.
- (a) Chỉ FAIL có phản ví dụ mới tính; UNKNOWN và hết giờ là chưa kết luận.
- (b) `14 + 17 + 2 = 33`. Một giả định làm công cụ không nhìn thấy mọi lỗi nằm ngoài giả định; muốn thử các lỗi đó phải chạy trên nhiệm vụ không có giả định ấy.

**Bài 12.1 (mục 7.13):** Đáp án: CPU RAM offset `0x7FFC`; tensor RAM offset `0x2400`; UART offset `0x004` (`STATUS`); không thuộc vùng nào.
- `0x0000_7FFC`: bit 31:15 đều 0 nên là CPU RAM, từ cuối cùng. `0x1000_2400`: bit 31:16 = `0x1000`, là vùng logit của MNIST. `0x4000_1004`: bit 31:16 = `0x4000`, bit 15:12 = 1 nên là UART.
- `0x4001_0004`: bit 31:16 = `0x4001`, không khớp vùng nào; `soc_top` trả 0 và bật `bus_miss`. Đây là một trong hai địa chỉ firmware cố ý đọc ở phép thử `T miss`.

**Bài 12.2 (mục 7.17):** Đáp án: (a) `0 1 0 0 0 0 0 1 0 1`; (b) `40` chu kỳ; (c) `t0 + 18`; (d) `1.201.240` chu kỳ.
- (a) start `0`, rồi `0x41 = 0100_0001` gửi bit thấp trước: `1 0 0 0 0 0 1 0`, rồi stop `1`. (b) `10 x 4`.
- (c) `d3` là bit thứ 4 của khung (start là bit 0): `t0 + 4 x 4 + 4 / 2 = t0 + 18`. (d) `30.031 x 40`.

**Bài 12.3 (mục 7.14, 7.20):** Đáp án: (a) `477.504`; (b) `843` chu kỳ, `17` phần vạn (0,17%).
- (a) `375.458 + (98.522 + 1.762 + 1.762) = 375.458 + 102.046`. (b) `478.347 - 477.504 = 843`; `843 x 10.000 / 478.347 = 17,6`.

**Bài 12.4 (mục 7.16):** Đáp án: (a) `176.287` và `176.254`; (b) `33` chu kỳ; (c) vài chục chu kỳ.
- (b) Gồm lần ghi `start` qua cầu nối APB, chu kỳ `busy` lên, lần đọc RAM 2 chu kỳ sau khi `busy` hạ, và các lệnh `rdcycle`.
- (c) Không bị giữ thì CPU chỉ tốn một lần ghi thanh ghi và một lần đọc RAM, cỡ 30 chu kỳ, nhỏ hơn `CYCLES` hàng nghìn lần. Testbench dùng đúng điều kiện `el >= CYCLES` để bắt.

**Bài 12.5 (L26, L27):** Đáp án: (a) `11`; (b) `68%`, con số sai là `73%`; (c) `97%`.
- (a) `41 - 6 - 24`. (b) `24 / 35 = 68,5%`; gộp nhầm: `(24 + 6) / 41 = 73,1%`. (c) `46 - 6 = 40` mô phỏng, `39 / 40 = 97,5%`.
**MCQ 12:** **B** — Dữ liệu vẫn tới nơi vì ngoại vi chỉ nhìn `PSEL & PENABLE`; chỉ bộ giám sát giao thức mới thấy thiếu pha SETUP.

**Bài 13.1 (mục 7.20):** Đáp án: (a) `33,59`; (b) `45,0`, `27,1`, `21,9`.
- (a) `16.070.463 / 478.347 = 33,596`. (b) `45,02`; `27,09`; `21,92`.

**Bài 13.2 (L28):** Đáp án: C `163,3`, `68,5`, `56,6`; NNA `3,6`, `2,5`, `2,6`.
- Lớp 1 chỉ có 9 phép nhân-cộng cho mỗi điểm (`Cin = 1`), nên chi phí cố định của mỗi điểm (gọi hàm, tính chỉ số, làm tròn, pool, ghi) chia cho ít phép hơn. Lớp 2 có 72 phép mỗi điểm, lớp 3 có 400.

**Bài 13.3 (mục 7.20):** Đáp án: (a) `23,1`; (b) `70`.
- (a) `16.070.346 / (176.545 + 291.476 + 226.484) = 16.070.346 / 694.505`. (b) `16.070.346 / 226.484 = 70,96`, làm tròn xuống `70`.

**Bài 13.4 (mục 7.20):** Đáp án: (a) `12.168` và `6.084`; (b) `98`, trung bình thật `100`.
- (a) `26 x 26 x 2 x 9` và `26 x 26 x 1 x 9`. (b) `(9 x 100 x 7 + 32) >> 6 = 6.332 >> 6 = 98`.
**Bài 13.5 (L28):** Đáp án: (a) `2,75`; (b) `12,17`; (c) `34,7` chu kỳ, khoảng `5` chu kỳ mỗi lệnh.
- (a) `16.070.463 / 5.825.509 = 2,758`. (b) `5.825.509 / 478.347 = 12,178`. (c) `5.825.509 / 167.872 = 34,7`; `34,7 / 7 = 4,96`, là cận trên vì con số 34,7 còn gánh cả phần việc ngoài vòng trong.
**MCQ 13:** **B** — Tỉ số phụ thuộc bản C được chọn làm mốc; phải nói rõ đó là mô hình chuẩn chưa tối ưu, và so với bản tối ưu tay thì còn 12,2 lần.

**Bài 14.1 (mục 7.22):** Đáp án: (a) `50,93` MHz; (b) `47,13` MHz.
* *Giải:* `1000 / (20 − 0,3638)` và `1000 / (20 + 1,2162)`. (c) Cả hai suy từ slack của một lượt chạy ở 20 ns với layout cố định; đổi chu kỳ thì công cụ đặt dây lại và kết quả khác. Muốn có tần số tối đa phải chạy lại ở các chu kỳ khác nhau.

**Bài 14.2 (mục 7.24):** Đáp án: (a) `44,3%`; (b) `44,0%`.
* *Giải:* `(91.874,4 − 63.674,8) / 63.674,8` và `91.874,4 / 208.940`. (c) Bộ đệm và cell mạnh hơn để hết vi phạm setup, slew, cap; diode để hết antenna.

**Bài 14.3 (mục 7.26):** Đáp án: (a) `7,5112` ms; (b) `30,73` µJ; (c) `23,3%`; (d) `37,8%`.
* *Giải:* `375.560 × 20 ns`; `4,091753 mW × 7,5112 ms`; `(4,091753 − 3,137402) / 4,091753`; `1,548090 / 4,091753`.

**Bài 14.4 (mục 7.27):** Đáp án: (a) `72,32` và `72,47` MHz; (b) `1,528` ns.
* *Giải:* `1000 / (20 − 6,173)` và `1000 / (20 − 6,201)`. (b) Tăng trễ vào tối thiểu bao nhiêu thì slack hold tăng bấy nhiêu. Dự án không làm vì chưa có căn cứ nào từ một hệ thật cho con số đó; đổi ràng buộc để hết vi phạm là che vấn đề (L45).

**Bài 14.5 (mục 7.25):** Đáp án: (a) `338`; (b) `9,3` lần.
* *Giải:* `361 − 23`; `361 / 39`. (c) Ba lượt đó bật chèn diode sớm; mỗi diode gắn vào dây được đếm là một tải của driver. Hạ ngưỡng chiều dài (200 → 150 µm) chèn diode vào nhiều dây hơn.

**Multiple-Choice Question 14:** Đáp án: B.
* *Giải:* A sai vì flow không coi fanout là lỗi chặn (L40). C sai vì slew được đo trực tiếp sau khi trích dây và bằng 0. D sai vì fanout vẫn có nghĩa; nó chỉ không nằm trong bộ kiểm chấp nhận của dự án.

**Bài 14.6 (mục 7.25, L47):** Đáp án: (a) `0,60` và `0,52`; (b) `16,6`; (c) `93,6%`.
* *Giải:* `0,000878 / 0,001462` và `0,000878 / 0,001678`; `(10 × 0,001462 + 11 × 0,000878) / 0,001462`; `338 / 361`. Dây đó bị đếm là 21 tải nhưng điện dung chân chỉ bằng khoảng 16,6 tải thường.
