# Bàn giao cho phiên cloud (2026-11-13)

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
