# M6 Level 2: kế hoạch (mở ngày 2026-11-14, Quân đồng ý)

Mục tiêu theo SPEC mục 9: làm layout cả SoC (PicoRV32 + bus + UART + NNA +
RAM) bằng OpenLane trên sky130A, RAM là macro SRAM thay cho RAM tổng hợp
từ flip-flop. Level 1 (chỉ NNA) giữ nguyên, không bị thay.

## Sự thật đã đo (2026-11-14, Claude, cloud)

1. **Bản PDK đang khóa (`0fe599b`) chỉ có macro 1 KB và 2 KB**, không có
   4 KB hay 8 KB như SPEC mục 9 giả định. Trong
   `sky130A/libs.ref/sky130_sram_macros/`:

   | Macro | Cỡ (µm) | Diện tích mm² | mm² mỗi KB |
   |---|---|---:|---:|
   | `sky130_sram_1kbyte_1rw1r_32x256_8` | 479,78 × 397,5 | 0,191 | 0,191 |
   | `sky130_sram_2kbyte_1rw1r_32x512_8` | 683,1 × 416,54 | 0,285 | 0,142 |

   Macro 2 KB đặc hơn, nên dùng nó. So sánh: cả lõi NNA ở lượt 22 có
   0,092 mm² cell.
2. **Thư viện timing của hai macro này chỉ có góc TT 1,8 V 25 °C.** Ở các
   góc ss/ff, STA không có số thật cho macro. Đây là giới hạn phải nói rõ
   khi báo kết quả, không sửa được trong bản PDK này.
3. **Hành vi đọc ghi khớp `soc_ram`**: macro chốt địa chỉ ở cạnh lên, ghi
   và đọc ở cạnh xuống, dữ liệu ra trước cạnh lên kế tiếp, tức RAM đồng bộ
   trễ một chu kỳ như RAM hiện tại. Cái giá: đường đọc chỉ có nửa chu kỳ
   (10 ns ở 50 MHz) cho macro cộng logic phía sau.
4. **Firmware hiện tại 17.032 byte** (`riscv64-unknown-elf-size`, GCC 13.2),
   cộng stack. RAM CPU phải có ít nhất 32 KB nếu giữ nguyên firmware, vì
   tham số `CPU_RAM_WORD_BITS` là lũy thừa của 2.

## Quyết định cần Quân chọn

| | Phương án A | Phương án B |
|---|---|---|
| RAM CPU | 32 KB = 16 macro 2 KB | 16 KB = 8 macro 2 KB |
| Firmware | giữ nguyên (tự kiểm, C baseline, bộ lọc) | bản rút gọn chỉ chạy MNIST qua NNA; phải viết và đo lại |
| RAM tensor | 16 KB = 8 macro (SPEC) | 16 KB = 8 macro |
| Tổng macro | 24, khoảng 6,8 mm² | 16, khoảng 4,6 mm² |
| Rủi ro | khuôn lớn, đi dây lâu, đĩa và thời gian chạy | thêm việc firmware và kiểm lại firmware |

**Quân chọn B (2026-11-14).** Đề xuất của Claude lúc đó cũng là **B**, vì khuôn nhỏ hơn một phần ba, lượt chạy nhanh
hơn, và bản firmware rút gọn vẫn chứng minh được tiêu chí chính (ảnh MNIST
khớp từng bit qua NNA). Bản firmware đầy đủ vẫn chạy được trên RTL gốc.

## Các bước (mỗi bước có lệnh kiểm riêng)

1. Bọc macro: module `soc_sram_bank` ghép N macro 2 KB thành một RAM, cùng
   cổng với `soc_ram`. Chọn RAM tổng hợp hay macro bằng tham số, để RTL gốc
   và CI không đổi. Kiểm: Verilator với mô hình hành vi của macro, chạy
   `soc-test` và 100 ảnh.
   **1a xong (2026-11-14):** `rtl/soc/soc_sram_bank.sv`, mô hình chu kỳ
   của macro `sim/sram/sky130_sram_2kbyte_1rw1r_32x512_8.sv`, và
   `make sram-test` (thêm vào CI) so khối ghép 8 macro với `soc_ram` từng
   chu kỳ: 200.000 chu kỳ seed 1 và 1.000.000 chu kỳ seed 7, 0 sai lệch.
   Cài 3 lỗi vào khối ghép: bắt 2 (bỏ thanh ghi giữ, chọn bank chưa
   chốt); lỗi thứ 3 (coi lần ghi như lần đọc) chỉ đổi `rdata` sau một lần
   ghi, đúng vùng hợp đồng cho phép khác, nên test không bắt là đúng.
   **1b xong (2026-11-14, T036: Codex qua 9router làm, Claude duyệt):**
   tham số `USE_SRAM_MACROS` trong `soc_top` (mặc định 0) chọn
   `soc_sram_bank` cho cả RAM CPU và RAM tensor; testbench truy cập RAM qua
   `sim/soc/ram_access.h` (tìm mảng `mem` theo tên scope, dùng được cho cả
   hai kiểu RAM); `make soc-test-sram`, `soc-mnist-sram`. 100 ảnh: hai kiểu
   RAM trùng từng dòng, kể cả tổng chu kỳ 113.547.124.
2. (Phương án B) firmware rút gọn và đo kích thước; kiểm 1.000 ảnh.
   **Xong (2026-11-14, T037: Codex qua 9router làm, Claude duyệt):**
   cấu hình RAM CPU 16 KB + RAM tensor 16 KB, cả hai 8 macro; firmware
   rút gọn `make fw-l2` 7.072 byte (GCC 16.1), còn trống khoảng 7 KB sau
   khi chừa 2 KB stack; `make soc-mnist-l2 SOC_IMAGES=1000`: 1.000/1.000 ảnh
   khớp từng bit, 981 nhãn đúng, 478.345 chu kỳ NNA mỗi ảnh. Bộ giải mã địa
   chỉ RAM tensor theo tham số; testbench báo lỗi khi địa chỉ tensor ra
   ngoài RAM thay vì gập vào; `make soc-test-l2` vào CI.
3. Tổng hợp cả SoC với macro là hộp đen; đếm cell, xem đường dài nhất.
4. OpenLane cho cả SoC: đặt macro bằng tay (file vị trí), PDN cho macro,
   halo quanh macro. Bắt đầu ở 25 MHz để có một layout sạch trước, rồi mới
   đẩy lên 50 MHz.
5. Kiểm cuối như Level 1: DRC, LVS, antenna, setup/hold ở các góc có số
   thật, và nói rõ giới hạn TT-only của macro.

Không sửa `rtl/nna*.sv` và `rtl/third_party/picorv32.v`.
