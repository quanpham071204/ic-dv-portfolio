# Bàn giao Codex cho phiên sau và Claude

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
