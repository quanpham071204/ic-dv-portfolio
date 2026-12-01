# OpenLane cho cả SoC (M6 Level 2, bước 4)

> Ghi chú (2026-12-01): trên `main` chỉ giữ `reports/m6-l2/soc-T042/` (lượt được giữ).
> Thư mục báo cáo của các lượt và thử nghiệm khác đã chuyển sang nhánh lưu trữ
> [`archive/dev-logs-20261201`](https://github.com/quanpham071204/ic-dv-portfolio/tree/archive/dev-logs-20261201/SoC/reports/m6-l2), cùng đường dẫn.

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

T040 dùng flow `SoCT040` (OpenLane 2.3.10), thêm bước
`SoC.RepairAntennasPostDRT` ngay sau detailed routing, trước tháo routing
obstruction, filler, RCX và signoff. `config-T040.json` giữ nguyên cấu hình
lượt 08, thêm tên flow và giới hạn bốn vòng sửa, margin 0%. Mỗi vòng đo
antenna từ detailed wires, gọi `repair_antennas -iterations 1`, rồi
`detailed_route` và đo lại. Dừng sớm khi không còn net lỗi. Không gọi lại
`global_route` trước khi đo/sửa vì cần giữ thông tin dây thật.

Chạy từ `SoC/`, với tag mới cho mỗi lượt:

    NNA_PDK_ROOT=$HOME/m6-pdk NNA_CTS_OVERLAY=0 bash openlane/soc/run_t040.sh --run-tag TAG

Lưu mã thoát ngay sau lệnh trên, kể cả khi bằng 2 (deferred errors). Lượt
T040 chính dùng tag `soc-25mhz-T040`; không dùng lại tag này. Báo cáo chọn
lọc ở `../../reports/m6-l2/soc-T040/`, gồm nguồn API đã tra và bằng chứng
kết thúc từng công cụ. Script `collect_t040.py RUN OUT` kiểm bộ báo cáo
hoàn tất; `OUT` cần có `exit.txt`, `finished.txt`, `dmesg-before.txt` và
`dmesg-after.txt` do supervisor lưu. Nó kiểm tiêu chí riêng T040; slew/cap
còn lỗi sẽ được báo riêng và vẫn làm flow thất bại.

Giới hạn cách gọi: image này không có cờ `detailed_route -incremental`.
`repair_antennas` cập nhật guide cho các net đã đổi; bước mới gọi lại
detailed router với guide và ODB còn lại. Không cam kết chỉ các net đổi
được route lại. Các kiểm connectivity, DRC, LVS và timing sau đó vẫn giữ.

T041 thử xếp macro thành vòng, giữ flow Classic và toàn bộ thiết lập của
lượt 08 ngoài `DIE_AREA` và vị trí/hướng macro. Bản đầu `config-T041.json`
(3100 × 2940 µm, khe khoảng 40 µm) qua PDN nhưng dừng vì congestion tại
global routing. Bản sửa `config-T041b.json` (3300 × 3240 µm, khe 97–100 µm)
giữ hướng N/S/FN/FS theo góc, đưa cả hai cạnh port0 về tâm. Ghi dự đoán và
kết quả từng lượt trong `EXPERIMENTS.md`; không dùng kết quả PDN thay signoff.

Chạy từ `SoC/`, dùng tag mới, chỉ khi không có flow OpenLane đang chạy:

    python3 openlane/soc/check_t041.py openlane/soc/config-T041b.json
    NNA_CONFIG=openlane/soc/config-T041b.json NNA_PDK_ROOT=$HOME/m6-pdk NNA_CTS_OVERLAY=0 bash openlane/run_nna.sh --run-tag TAG --to OpenROAD.GeneratePDN

Sau probe thành công, chạy full bằng tag mới khác, bỏ `--to`. Các tag
`probe-T041`, `soc-25mhz-T041`, `probe-T041b`, `soc-25mhz-T041b` đã dùng.
`check_t041.py --def FILE` kiểm thêm macro trong DEF khớp cấu hình;
`collect_t041.py RUN OUT` chỉ thu signoff khi có bằng chứng kết thúc, exit,
log kernel trước/sau và đủ báo cáo. Collector thu thành công không có
nghĩa vật lý sạch: xem `physical_clean` và từng mục trong `summary.json`.
Báo cáo chọn lọc ở `../../reports/m6-l2/soc-T041/`; lượt hỏng đầu ở
`attempt-a/`. Magic DRC vẫn tắt, cùng phạm vi KLayout deck như lượt 08.
