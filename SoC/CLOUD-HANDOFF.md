# Bàn giao cho phiên cloud (2026-11-13)

## Codex kiểm tra nền trên máy Quân — 2026-11-13

- Phạm vi người dùng giao trực tiếp: 5 lệnh nền, sau đó M6 nếu nền đạt;
  chỉ nhánh `claude/keen-ptolemy-87e1d3`. HEAD trước lượt kiểm: `7370e88`,
  cây Git sạch. Đã đọc tài liệu bắt buộc và bảng khóa chung (không có khóa).
- `make check lint` chạy thật trong WSL Ubuntu bằng `bash -lc`, thất bại:
  mô hình C `ALL PASS`, so chéo `300/300`, đặc tả/bài tập `All checks passed`;
  `riscv64-unknown-elf-nm: not found` nhưng in PASS giả; lint dừng với
  `verilator: Not a directory`, `Error 127`. WSL trả mã 1.
- Chẩn đoán: PATH không chứa các bộ công cụ dưới `~/tools/`; xác nhận có
  thư mục `oss-cad-suite` và `riscv`. Makefile bỏ qua mã lỗi của `nm`.
  Chi tiết và hướng sửa ở sổ tay L31; chưa sửa PATH hay recipe.
- Theo yêu cầu dừng khi lệnh hỏng, chưa chạy `make rtl-test`, `make soc-test`,
  `make soc-mnist SOC_IMAGES=100 SOC_CIMAGES=2`, `make soc-synth` hoặc OpenLane.
  Chưa có số diện tích/Fmax/DRC/LVS/timing mới; UVM/formal chưa chạy lại.
- Không sửa `rtl/nna*.sv` hay `rtl/third_party/picorv32.v`.
- Lỗi công cụ phụ: sandbox không tạo được tiến trình (`setup refresh had
  errors`); các lệnh shell được chạy ngoài sandbox sau khi được cấp quyền.
- Codex trực tiếp làm, không dùng subagent; quota trước/sau không xác định.
- Claude (cloud) duyệt commit `456b687`: chỉ sửa sổ và nhật ký, chẩn đoán
  đúng. Đã sửa recipe `model-rv32` để hỏng khi `nm` không chạy (kiểm cả hai
  chiều trên cloud, `make check lint` mã 0). Việc còn lại trên máy Quân:
  nạp PATH (`~/tools/oss-cad-suite`, `~/tools/riscv`) rồi chạy lại từ
  `make check lint`; chưa làm.


Quân tắt máy và cho phép: push nhánh `claude/keen-ptolemy-87e1d3`, chạy tiếp
trên cloud, tải `picorv32.v`. File này dành cho phiên Claude chạy trên cloud.

## Trạng thái

- M0 đến M3 xong, đã duyệt (commit `650a76d` và các commit trước). Đặc tả
  `SPEC.md` v0.7. Sổ tay `SO-TAY-HOC.md` có L01–L24, mục 7.1–7.12, bài tập đến
  9.11.
- Việc tiếp theo: **M4** (ghép SoC), rồi M5 và M7. M6 (OpenLane) để sau, khi
  Quân bật máy và Docker.

## Khác với lúc chạy trên máy Quân

- Không có GPT qua 9router và không có `agy`: **Claude tự viết code**. Vẫn giữ
  nguyên tắc: không báo "đạt" khi chưa chạy lệnh thật; test qua ngay lần đầu
  thì tiêm lỗi để thử (L14); báo riêng điều đã kiểm và chưa kiểm.
- Không có Vivado xsim: **không chạy lại được UVM**. Nếu M4/M5 buộc phải sửa
  `rtl/nna*.sv`, ghi rõ trong sổ và trong báo cáo rằng UVM và formal phải chạy
  lại trên máy Quân. Tránh sửa RTL của bộ tăng tốc nếu không bắt buộc.
- `AI/_nhom` (bảng việc, khóa) nằm ngoài repo, cloud không thấy. Ghi việc đã
  làm vào cuối file này và vào sổ tay; Claude trên máy Quân sẽ đồng bộ lại.
- Thư mục `model/out/` không có trên cloud. Dữ liệu cần dùng đã được đưa vào
  `data/mnist/`: `mnist_params.bin` (5.384 byte), `mnist_cfg.h` (shift 9/9/8),
  `test_images_1000.bin` (1.000 ảnh đầu, 784.000 byte),
  `test_labels_1000.bin`, `ref_logits_1000.bin`. `make mnist-check` và
  `make rtl-mnist` trỏ vào `model/out/` nên trên cloud cần truyền đường dẫn
  khác hoặc thêm đích make mới; không chạy lại `make train` nếu không cần.

## Cài công cụ trên cloud (đề xuất)

```
sudo apt-get update && sudo apt-get install -y verilator yosys gcc-riscv64-unknown-elf make gcc g++ python3
```

Kiểm phiên bản Verilator: máy Quân dùng 5.053. Nếu bản apt cũ hơn và báo lỗi
cú pháp, cài OSS CAD Suite (cũng có SymbiYosys để chạy lại formal). GCC
RISC-V không có libgcc cho rv32: biên dịch với
`-march=rv32im -mabi=ilp32 -ffreestanding -nostdlib` và không dùng phép chia
64 bit trong firmware.

Kiểm nhanh sau khi cài: `make check lint` và `make rtl-test` phải đạt như
bảng kết quả trong sổ tay (mục 2) trước khi viết gì mới.

## M4 phải đạt gì (theo SPEC mục 4, 6, 10, 11)

1. Tải `picorv32.v` từ https://github.com/YosysHQ/picorv32 (giấy phép ISC),
   để ở `rtl/third_party/picorv32.v` kèm ghi chú nguồn và mã commit. Không
   sửa file này. Cấu hình RV32IM, `ENABLE_COUNTERS`, `ENABLE_IRQ`.
2. RTL mới trong `rtl/soc/`: cầu nối native sang APB, CPU RAM 32 KB, tensor
   RAM 64 KB với bộ chọn quyền (NNA giữ cổng khi `busy`; CPU truy cập tensor
   RAM lúc đó bị giữ lại), UART chỉ phát (thanh ghi theo SPEC mục 4), module
   đỉnh `soc_top`. Bản đồ địa chỉ theo SPEC mục 4. Ngắt NNA vào `irq[3]`.
3. Firmware trong `fw/`: mã khởi động, linker script, in qua UART, chạy MNIST
   hai lần cho mỗi ảnh (C thuần bằng `model/nna_ref.c`, và qua NNA), in chữ
   số dự đoán và số chu kỳ (`rdcycle`) của hai lượt. Trọng số nằm trong ảnh
   firmware và được chép vào tensor RAM một lần lúc khởi động.
4. Testbench Verilator cho cả SoC trong `sim/soc/`: nạp firmware, testbench
   được nạp thẳng ảnh kế tiếp vào tensor RAM (SPEC mục 4), bắt ký tự UART, so
   UART và vùng kết quả trong tensor RAM với mô hình C.
5. Tiêu chí 6: ít nhất 1.000 ảnh khớp mô hình C từng bit qua đường NNA. Chạy
   bản C thuần trên CPU cho 1.000 ảnh có thể quá lâu; được phép chạy bản C
   thuần trên ít ảnh hơn, nhưng phải ghi rõ con số.
6. Đích make mới (`soc-test`, `soc-mnist`), lint sạch cho RTL mới.
7. Tiêm lỗi vào RTL mới (bộ chọn quyền, cầu nối, UART) để thử testbench.

M5 sau đó: đo tăng tốc theo điều kiện đo ở SPEC mục 10 (báo đúng con số đo
được, dù có đạt 10 lần hay không), và lọc ảnh Sobel/blur.

## Sổ tay

Quân tự học từ sổ; việc của Claude là **ghi chi tiết**. Sau mỗi phần việc,
cập nhật `SO-TAY-HOC.md` theo đúng khuôn đang dùng: nhật ký và bảng kết quả ở
mục 2 (mỗi dòng kèm lệnh), lỗi mới L25 trở đi theo khuôn hiện tượng, vì sao,
xung đột, lý thuyết, ví dụ, cách sửa, bài học; lý thuyết mới ở mục 7 (viết
cho sinh viên đại học, có sơ đồ chữ); câu phỏng vấn song ngữ ở mục 8; bài tập
ở mục 9 kèm phép kiểm trong `tools/exercise_check.py`. Tiếng Việt, số liệu
nào cũng phải có lệnh hoặc phép tính đi kèm.

## Giới hạn

- Chỉ commit và push lên nhánh này. Không đụng `main`, không tạo repo mới,
  không mở PR khi Quân chưa yêu cầu.
- Không ghi khóa API, token, mật khẩu vào bất kỳ file nào.
- Không thêm dòng ghi công (attribution) vào commit.

## Nhật ký phiên cloud

(Phiên cloud ghi tiếp ở đây: ngày, việc đã làm, lệnh đã chạy, kết quả, điều
chưa kiểm.)

### Phiên 1 — 2026-11-13 (Claude tự viết code, không có GPT)

**Môi trường:** Ubuntu 24.04, Verilator 5.020 (apt; đọc được RTL, không cần
OSS CAD Suite), Yosys 0.33, riscv64-unknown-elf-gcc 13.2, 4 nhân. Không có
xsim, không có SymbiYosys.

**Đã làm**

| Việc | Lệnh | Kết quả |
|---|---|---|
| Trạng thái gốc | `make check lint`, `make rtl-test` | Đạt trước khi viết code mới |
| M4: RTL SoC (`rtl/soc/`), `picorv32.v` commit `ef203c2`, firmware (`fw/`), testbench (`sim/soc/tb_soc.cpp`) | `make lint`, `make soc-test` | Lint exit 0; `RESULT: PASS` |
| M4: tiêu chí 6 | `make soc-mnist SOC_IMAGES=1000 SOC_CIMAGES=20` | 1.000/1.000 ảnh khớp từng bit qua NNA; bản C thuần chạy trên **20 ảnh**; đúng nhãn 981 |
| M4: tiêm lỗi | `python3 tools/soc_mutations.py --jobs 3` | Vòng 1: 35 mô phỏng, bắt 24, lọt 11, 6 lỗi build. Sau khi thêm giám sát và phép thử: 40 mô phỏng, bắt 39, lọt 1 (B06, tương đương), 6 lỗi build |
| M5: tăng tốc | cùng lệnh `soc-mnist` | 33,59 lần so với mô hình chuẩn (16.070.463 chu kỳ); 12,17 lần so với C tối ưu tay `fw/mnist_fast.c` (5.825.509 chu kỳ); NNA 478.347 chu kỳ |
| M5: Sobel, blur | `make soc-test` | Khớp bản C từng byte; 45,7 và 43,9 lần |
| M7 | `README.md` | Hình kiến trúc, bảng kết quả, bước tái hiện, câu về AI |
| Sổ tay | `make spec-check` | L25–L30, mục 7.13–7.20, Q10–Q11, bài tập 9.12–9.13; 35 + 76 phép kiểm đạt |

**Không sửa** `rtl/nna.sv`, `rtl/nna_regs.sv`, `rtl/nna_engine.sv`
(`git diff 6b2110f -- rtl/nna.sv rtl/nna_regs.sv rtl/nna_engine.sv` rỗng).

**Chưa kiểm / chưa làm**

- UVM (`sim/uvm/run_uvm.sh`) và formal (`formal/*.sby`) không chạy lại được
  trên cloud. RTL bộ tăng tốc không đổi nên kết quả M3 vẫn áp dụng, nhưng đó
  là suy luận, chưa phải lượt chạy mới.
- Verilator trên cloud là 5.020, máy Quân là 5.053: chưa chạy `make soc-test`
  bằng 5.053.
- Lỗi tiêm U11 (UART nhận ghi ở pha SETUP) bị lint chặn và chưa có biến thể
  build được, nên chưa biết testbench có bắt được không.
- Bản C tối ưu tay đã viết và đo (L28, L30); chưa thử hợp ngữ và chưa thử `-O3`.
- Chưa tổng hợp `soc_top` bằng Yosys hay Vivado; chưa chạy netlist.
- M6 chưa bắt đầu. CI (GitHub Actions) chưa thêm đích `soc-test`.
- `SPEC.md` chưa sửa. Đề xuất cho v0.8 nằm ở mục 2 của sổ (chờ Quân duyệt).

**Việc cho Quân và cho Claude trên máy Quân**

1. `git pull` nhánh này; chạy `make check lint`, `make soc-test`,
   `make soc-mnist` bằng Verilator 5.053.
2. Chạy lại `sim/uvm/run_uvm.sh 1` và `cd formal && sby -f nna_safety.sby`
   để có lượt chạy mới sau M4 (không bắt buộc về logic, nhưng nên có).
3. Duyệt M4, M5, M7 theo quy tắc cuối mỗi mốc; quyết định ba đề xuất cho
   đặc tả v0.8 và kích thước CPU RAM của Level 2 (firmware 17,0 KB).
4. Chép `SO-TAY-HOC.md` ra `Desktop\SoC-So-tay\` và đồng bộ `AI/_nhom`
   (cloud không làm được hai việc này).
5. Tác giả các commit của phiên này hiện là tên mặc định của máy cloud
   (`Claude`), không phải tên Quân; đổi lại nếu cần trước khi công khai repo.

### Bàn giao cho Codex (khi Claude hết hạn mức)

Quân dặn: khi hạn mức 5 giờ của Claude đầy thì Codex chạy tiếp. Trạng thái
tại commit mới nhất của nhánh `claude/keen-ptolemy-87e1d3`:

- **Xong, có lệnh kiểm:** M4, M5 (kể cả bản C tối ưu tay), M7. Chạy
  `make check lint`, `make soc-test` (khoảng 15 giây), `make soc-mnist`
  (khoảng 3 phút), `python3 tools/soc_mutations.py --jobs 3` (khoảng 10
  phút) để tự xác nhận trước khi làm gì tiếp; kết quả mong đợi ở bảng trên.
- **Không có việc nào dang dở giữa chừng.** Cây làm việc sạch sau mỗi commit.
- **Việc còn mở, theo thứ tự đề nghị:**
  1. Thêm `make soc-test` vào GitHub Actions (đặc tả mục 8 yêu cầu lint và
     test hệ thống chạy trên CI). Chưa có file workflow nào cho `SoC/`.
  2. Viết biến thể build được cho lỗi tiêm U11 trong `tools/soc_mutations.py`
     và xem testbench có bắt không.
  3. Tổng hợp `soc_top` bằng Yosys để chắc RTL mới tổng hợp được (chưa thử).
  4. Trên máy Quân: chạy lại UVM và formal; M6 (OpenLane).
  5. Soạn đặc tả v0.8 từ ba đề xuất ở mục 2 của sổ, **sau khi Quân duyệt**.
- **Quy tắc giữ nguyên:** không sửa `rtl/nna*.sv` nếu không bắt buộc; không
  báo "đạt" khi chưa chạy lệnh; tách điều đã kiểm và chưa kiểm; ghi sổ theo
  khuôn (lỗi mới từ L31); chỉ push nhánh này, không mở PR, không đụng `main`.

### Sau phiên cloud — 2026-11-13, trên máy Quân (Claude duyệt)

Kéo 5 commit về, chạy lại bằng Verilator 5.053 và GCC RISC-V 16.1. Hai lỗi lộ
ra và đã sửa (sổ tay L29, L30): tên header Verilator đổi theo phiên bản
(`sim/soc/tb_soc.cpp`); phép tự thử CPU RAM ghi vào địa chỉ cứng `0x3800`, với
firmware 17 KB thì rơi vào bảng trọng số (`fw/main.c`, `fw/link.ld`). Sau khi
sửa: `make check lint rtl-test`, `make soc-test`, `make soc-mnist` (1.000/1.000,
34,62 lần), `tools/soc_mutations.py` (39 bắt, 1 lọt, 6 lỗi build), UVM và
formal đều đạt. Số liệu đầy đủ ở mục 2 của sổ tay. Bản sửa chưa được chạy lại
bằng bộ công cụ của cloud (Verilator 5.020, GCC 13.2).

**Ghi chú cho phiên cloud nếu còn chạy:** nhánh đã có commit gộp từ máy Quân.
`git pull` trước khi làm tiếp. Trong sổ tay, số **L29 và L30 đã dùng** (L29:
tên header Verilator; L30: phép tự thử ghi đè trọng số, đã gồm cả bản sửa của
cloud); bài mới đánh số từ **L31**. Bản gộp giữ bản sửa `T cram` của cloud.

### Phiên cloud chạy tiếp — 2026-11-13, sau bản gộp `8bb5db7`

Kéo bản gộp của máy Quân về và chạy lại trên Verilator 5.020, GCC 13.2:
`make check lint` và `make soc-test` đạt, tức bản sửa L29 (tên header) chạy
được trên cả hai phiên bản Verilator.

| Việc | Lệnh | Kết quả |
|---|---|---|
| Tổng hợp thử cả SoC | `make soc-synth` | Đạt: 22.751 cell, 1.741 flip-flop, 3 khối nhớ; chưa có timing |
| Biến thể U11b | `python3 tools/soc_mutations.py --only U11,U11b` | U11b lọt, xếp loại tương đương (sổ tay L27). Tổng: 47 lỗi, 41 mô phỏng, 39 bắt, 2 lọt, 6 lỗi build |
| CI | `.github/workflows/soc.yml` | Đã thêm. Lượt chạy đầu trên GitHub (commit `b54ac04`) thành công cả 5 bước, 2 phút 21 giây |

Lượt chạy đủ 47 lỗi tiêm trong một lần cũng đã xong và ra đúng các con số trên.

**Chưa kiểm:** `make soc-synth` trên máy Quân (Yosys bản khác).

**Còn mở:** M6 trên máy Quân; đặc tả v0.8 sau khi Quân duyệt. Lỗi mới trong
sổ đánh số từ L31.

