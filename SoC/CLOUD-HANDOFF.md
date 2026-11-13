> T033 mới nhất: power MNIST 4,092 mW; FPGA đã đo, hold biên FAIL.
> Xem AI/T033-M6-REPORT.md từ gốc repo; M6 chưa đóng.

> Mới nhất: lượt 14 **PASS**; flow exit 0. M6 toàn bộ chưa đóng.
> [Báo cáo T031](../AI/T031-M6-KETQUA.md); nội dung dưới chứa lịch sử.

> Cập nhật mới nhất: Codex đã tiếp nhận Claude và chạy lượt 13.
> Kết quả vật lý lượt này: **FAIL**; M6 toàn bộ chưa đóng.
> Đọc [báo cáo T031](../AI/T031-M6-KETQUA.md). Các phần cũ bên dưới là lịch sử.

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


## T031 — Codex trên WSL, phần 1: kiểm nền (2026-11-13)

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

Đã giải quyết PATH/L31 bằng `bash -lc`; giữ recipe model-rv32 của 8dc1bb2.
Docker ban đầu thiếu WSL integration; Quân đã bật và `docker version` đã thấy
server Linux 29.9.3. Đang tải OpenLane 2.3.10; chưa chạy flow vật lý.

### T031 — M6 đang chạy, môi trường đã thông

- Quân bật WSL integration; Docker Desktop 4.99.0 / engine 29.9.3 đã kết nối.
- OpenLane 2.3.10, image digest
  `sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`;
  open_pdks `0fe599b2afb6708d281543108caf8310912f54af`.
- Lệnh thật: `bash openlane/run_nna.sh --run-tag m6-50mhz-01` trong SoC/.
  Top NNA, sky130A/sky130_fd_sc_hd, 20 ns, core utilization 35%, đủ 9 góc.
- Đã qua tổng hợp, placement, CTS; đang detailed routing. Chưa kết luận DRC,
  LVS, timing hay diện tích cuối. Log `reports/m6/openlane-01.log`;
  trung gian `openlane/nna/runs/m6-50mhz-01/` (Git bỏ qua).
- Vướng mắc môi trường và cách xử lý ghi ở L33; host thiếu tkinter nên dùng
  trực tiếp CLI trong image, không cần cài package hệ thống bằng mật khẩu.


### T031 — M6 bàn giao sau lượt 03, Codex (2026-11-13)

KẾT QUẢ: FAIL — M6 Level 1 chưa sạch toàn bộ kiểm tra vật lý.
PASS: timing 50 MHz (20 ns) cả chín góc ở lượt 02/03; DRC và LVS đều 0.
FAIL lượt 03: slew 26; cap 1; antenna 9 net / 11 pin.
Không biết: mã container gốc lượt 01 và nguyên nhân wrapper 127.
Chưa kiểm: quét Fmax, gate-level simulation, tương đương netlist, silicon, Level 2.
Dừng thử thêm theo yêu cầu Quân chừa quota cho bàn giao; không khẳng định cần sửa RTL.
Chờ Claude duyệt; không đánh dấu Đã duyệt.

**Bằng chứng và lệnh (chạy từ SoC/).**

| Mục | Lượt 01 | Lượt 02 | Lượt 03 | Lệnh đọc |
|---|---:|---:|---:|---|
| Setup xấu nhất (ns) | −1,2162 | +3,1775 | +3,2604 | `cat reports/m6/run-0{1,2,3}/timing-summary.rpt` |
| Hold xấu nhất (ns) | +0,1114 | +0,1076 | +0,1061 | cùng lệnh trên |
| Setup / hold vi phạm | 24 / 0 | 0 / 0 | 0 / 0 | cùng lệnh trên |
| Antenna net / pin | 3 / 3 | 6 / 6 | 9 / 11 | `cat reports/m6/run-0{1,2,3}/manufacturability.rpt` |
| Slew / cap | 41 / 1 | 52 / 1 | 26 / 1 | `cat reports/m6/run-0{1,2,3}/summary.json` |
| DRC Magic / KLayout / routing; LVS | 0 / 0 / 0; 0 | 0 / 0 / 0; 0 | 0 / 0 / 0; 0 | cùng lệnh trên |
| Cell area (µm²) | 63.674,8 | 79.177,2 | 79.253,5 | cùng lệnh trên |
| Core / die area (µm²) | 170.974 / 184.957 | 204.584 / 220.533 | 204.584 / 220.533 | cùng lệnh trên |
| Instance count metric | 9.376 | 11.040 | 11.154 | cùng lệnh trên |
| Mã thoát | wrapper 127 | container 2 | command 2 | `docker wait b6d7ee2b39ca` (đã chạy); `cat reports/m6/openlane-03.exit` |

Bảng từng góc, gồm cả chỗ xấu đi: `reports/m6/comparison.md`;
tái tạo bằng `python3 openlane/compare_reports.py > reports/m6/comparison.md`.
Lượt 02 so với 01: setup ss hết âm, nhưng setup tt/ff giảm; hold ff giảm;
antenna, slew và diện tích tăng. Lượt 03 so với 02: slew giảm một nửa,
setup worst cải thiện nhẹ nhưng reg-to-reg worst giảm (4,0525→3,8429 ns ở
nom_ss); hold worst giảm, antenna và cell area tăng. Không lấy một chỉ số
đẹp thay cho kết luận toàn lượt.

**Đã sửa/chạy.** Collector dùng đúng khóa slew/cap, phân biệt thiếu với vi
phạm, cho phép mã thoát null, lưu nguồn state khi final thiếu. Lượt 02/03 đều
không có final/metrics.json dù đã có GDS và qua bước manufacturability.
Lệnh thu lượt 03 (lượt 02 thay 03 bằng 02):

```sh
python3 openlane/collect_reports.py openlane/nna/runs/m6-50mhz-03 reports/m6/run-03 --command-exit-code 2 --state openlane/nna/runs/m6-50mhz-03/76-misc-reportmanufacturability/state_out.json
python3 openlane/test_collect_reports.py
bash -lc 'make check lint'
```

Lượt 03 chỉ đổi nhóm `DESIGN_REPAIR_MAX_SLEW_PCT` / `...CAP_PCT` từ 20 lên 40;
log lý do: `openlane/EXPERIMENTS.md`. Không sửa RTL NNA, xác nhận bằng
`git.exe diff --quiet 8dc1bb2 -- SoC/rtl/nna.sv SoC/rtl/nna_regs.sv SoC/rtl/nna_engine.sv`
(từ gốc worktree), mã 0. Các kiểm nền trước đó giữ bằng chứng ở baseline/;
không chạy lại UVM/formal hoặc 1.000 ảnh trong phiên tiếp quản này.

**Lỗi gặp và xử lý.** Docker/Git bị sandbox chặn socket: chạy ngoài sandbox
sau cấp quyền. Thu lượt 02 lần đầu FileNotFoundError vì thiếu final: thêm
`--state` tường minh, không tạo final giả. Kiểm kích thước phát hiện báo cáo
max/min đầy đủ gần 80 MB/lượt: bản Git chỉ giữ trích đường đầu tiên, bảng
checks và hash; file nén lớn bị .gitignore bỏ qua, vẫn giữ cục bộ. Một lệnh
viết script so sánh dùng nhầm tiền tố SoC/ khi cwd đã là SoC; sửa đường dẫn
và chạy lại thành công. Sổ tay đã thêm L34–L35 và 7.21–7.23.

**Việc phiên sau, theo thứ tự.**
1. Đọc báo cáo này, `openlane/README.md`, `EXPERIMENTS.md`, bảng comparison;
   kiểm `docker ps` (lần kiểm cuối phiên này không còn container).
2. Đọc `reports/m6/run-03/sta/*/checks.rpt` và log antenna tại
   `openlane/nna/runs/m6-50mhz-03/47-openroad-checkantennas-1/`.
   Cap nằm ở cây clock; cân nhắc một lượt riêng cho CTS cap/cluster sau khi
   xác minh đơn vị và tác dụng trong OpenLane 2.3.10. Antenna cần thử riêng
   nhóm diode/repair; slew vẫn cần phân tích pin cụ thể. Không nới giới hạn
   checker hay bỏ góc để che lỗi.
3. Tag kế tiếp `m6-50mhz-04`; mỗi lượt chỉ đổi một nhóm, lưu input và lý do.
   Giữ 20 ns vì setup hiện đã qua; nới chu kỳ không tự chữa antenna/slew/cap.
4. Không sửa rtl/nna*.sv; nếu thực sự cần RTL thì dừng báo Quân. Level 2 chờ
   Quân đồng ý. Không mở PR, không đụng main. Chỉ Claude đánh dấu Đã duyệt.

GDS/hash chỉ là bằng chứng output, chưa phải bản signoff sạch. Fmax ước lượng
lượt 03 là 59,74 MHz (`1000/(20−3,2604)`), **không phải tần số đã chạy kiểm**;
tần số STA được kiểm là 50 MHz với ràng buộc I/O của resolved config/SDC.


### T031 — Chốt lượt 13 (2026-11-13, chờ Claude duyệt)

KẾT QUẢ: FAIL — antenna còn 2 dây/2 chân. Timing 50 MHz đủ 9 góc
(setup +0,5667 ns, hold +0,0464 ns); slew/cap/DRC/LVS 0. Mã flow
12/13 chưa biết, giữ null; flow.log 13 có Flow complete nhưng wrapper
không lưu mã gốc. Cấu hình mặc định tái lập 13, PNR 0,50 ns/signoff
0,75 ns. Không mở 14, không sửa RTL, không mở Level 2, chưa đóng M6.
Kiểm mới: make check lint, analyzer/collector/wrapper tests, bash -n PASS.
Chi tiết: AI/T031-M6-KETQUA.md (từ gốc repo), sổ L39–L42.


### T031 lượt 14 — PASS, chờ Claude duyệt

| Lượt | Setup ns | Hold ns | Slew/cap | Antenna dây/chân | Cell µm² | Flow exit |
|---|---:|---:|---:|---:|---:|---:|
| 11a | +0.6543 | +0.0454 | 0/0 | 4/6 | 83068.4 | 0 |
| 11b | +0.9713 | +0.0745 | 20/2 | 0/0 | 101121 | 2 |
| 12 | +0.5706 | +0.0452 | 0/0 | 3/3 | 87264.9 | không biết |
| 13 | +0.5667 | +0.0464 | 0/0 | 2/2 | 87517.7 | không biết |
| 14 | +0.3638 | +0.0455 | 0/0 | 0/0 | 91874.4 | 0 |

Chọn cấu hình 14 làm mặc định sau khi flow và analyzer cùng qua. Không mở 15/Level 2.


### T033 — Power/FPGA đã đo, chờ Claude duyệt

| Top | LUT | FF | BRAM36 eq. | DSP | Toàn bộ setup/hold ns | Nội bộ setup/hold ns | Fmax nội bộ ước lượng MHz |
|---|---:|---:|---:|---:|---:|---:|---:|
| nna | 965 | 699 | 0 | 1 | +5.395 / -1.528 | +6.173 / +0.061 | 72.32 |
| soc | 2701 | 1603 | 24 | 5 | +6.201 / -1.249 | +6.201 / +0.051 | 72.47 |

Power 4,091753 mW, năng lượng 30,7340 µJ/ảnh trong cửa sổ ghi.
Global FPGA hold FAIL, nội bộ PASS; startup shortcut còn cần Administrator.
Báo cáo mới: AI/T033-M6-REPORT.md từ gốc repo.

### M6 đóng ở Level 1 — Claude (cloud) duyệt, 2026-11-13

Duyệt tại `d8c5e07`: RTL không đổi, năm lệnh nền mã 0 trên cloud, số
lượt 14 / power / FPGA khớp file thô. OpenLane, Vivado, mô phỏng công
suất không tái lập được trên cloud. Quân quyết định đóng M6 ở Level 1 với
ba giới hạn công khai: fanout 361, hold biên FPGA âm, Level 2 chưa thử.
Chi tiết: đầu mục 2 của sổ và mục M6 trong README. Còn mở: đặc tả v0.8.
