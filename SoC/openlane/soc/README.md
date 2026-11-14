# OpenLane cho cả SoC (M6 Level 2, bước 4)

Cấu hình `config.json`: top `soc_top` với `USE_SRAM_MACROS=1`, RAM CPU và RAM
tensor mỗi cái 16 KB = 8 macro `sky130_sram_2kbyte_1rw1r_32x512_8` (blackbox
cho tổng hợp: `sram_blackbox.v`; LEF/GDS/LIB lấy từ PDK). Khuôn 3300 × 3100 µm,
clock 40 ns (25 MHz) cho lượt đầu.

Đặt macro bằng tay: 4 hàng × 4 macro, hướng N. Chân port 0 (dữ liệu, địa chỉ,
điều khiển) nằm ở cạnh dưới và cạnh trái của macro, nên dưới mỗi hàng chừa một
dải khoảng 300 µm cho cell và dây; giữa các cột chừa khoảng 97 µm. Hàng 1–2:
RAM tensor (bank 0–7), hàng 3–4: RAM CPU. Nguồn macro (`vccd1`/`vssd1`) nối vào
lưới `VPWR`/`VGND` bằng `PDN_MACRO_CONNECTIONS`.

Giới hạn đã biết: thư viện timing của macro chỉ có góc TT 1,8 V 25 °C; ở các
góc ss/ff, STA dùng lại số TT cho macro.

Chạy từ `SoC/`:

    NNA_CONFIG=openlane/soc/config.json NNA_CTS_OVERLAY=0 bash openlane/run_nna.sh --run-tag TAG
