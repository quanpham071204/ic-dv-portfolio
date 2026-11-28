# T033 — Power MNIST, FPGA và công cụ Vivado chung

KẾT QUẢ: FAIL về đóng timing biên FPGA; phần đo power và báo cáo tài nguyên đã hoàn tất.
Power NNA PASS: 4.091753 mW tại TT/25°C/1,8 V, 50 MHz, ảnh MNIST số 0.
Vivado 2025.1 OOC trên xc7a100tcsg324-1: route/DRC và timing nội bộ qua; hold tại biên còn âm.
NNA ASIC lượt 14 giữ nguyên: timing/slew/cap/antenna/DRC/LVS qua; fanout 361 driver còn vượt giới hạn.
Đã tạo _tools/fpga dùng chung; Vivado thực ở D:/Hoc/251/ChipLab/Lab/2025.1/Vivado.
Shortcut startup cũ đã sao lưu; Windows từ chối đổi tên vì thiếu Administrator, nên lỗi startup chưa được sửa.
Không sửa RTL, không chạy OpenLane15, không mở Level2; M6 chưa tự đóng. Chờ Claude duyệt.

## Power theo hoạt động MNIST

Netlist hậu routing 14 được mô phỏng với cell model sky130; cả ba lớp
khớp C và logits đã xuất. Dùng SAIF thật, nominal SPEF, final SDC và
TT Liberty. Chạy `bash openlane/run_power.sh` từ SoC/.

- Internal: 2.543610 mW; switching: 1.548090 mW; leakage: 52.982 nW.
- Cửa sổ 375,560 chu kỳ = 7.5112 ms, gồm cấu hình/polling APB của một inference; phần engine busy 375.458 chu kỳ.
- Năng lượng: 30.7340 µJ; không gồm CPU và RAM ngoài.
- 36.657 chân từ SAIF, 1.286 clock, 4 constant; 37.947 chân không phải trạng thái nội bộ có activity đầy đủ. 1.414 unknown đều là Liberty internal state pins, tách riêng.
- Default-activity TT power 3.137402 mW chỉ là đối chứng, không gọi là power MNIST.

Giới hạn: mô phỏng functional zero-delay, chưa có glitch/SDF; một ảnh,
không phải trung bình dataset hay số đo silicon. Các tap/fill/decap thiếu
Liberty power model bị loại khỏi ước lượng, không tính thành leakage 0
của phần vật lý đầy đủ. Log liệt kê bốn loại blackbox: tapvpwrvgnd_1,
sky130_ef_sc_hd__decap_12, fill_1, fill_2.
Hash netlist/SPEF/SDC/ảnh/trọng số/SAIF: reports/m6/power/summary.json.
SAIF 14 MB và full build log giữ cục bộ; hướng dẫn ở sim/power/README.md.

## FPGA đã đo

| Top | LUT | FF | BRAM36 eq. | DSP | Toàn bộ setup/hold ns | Nội bộ setup/hold ns | Fmax nội bộ ước lượng MHz |
|---|---:|---:|---:|---:|---:|---:|---:|
| nna | 965 | 699 | 0 | 1 | +5.395 / -1.528 | +6.173 / +0.061 | 72.32 |
| soc | 2701 | 1603 | 24 | 5 | +6.201 / -1.249 | +6.201 / +0.051 | 72.47 |

LUT lấy từ utilization resource table, không dùng số primitive LUT (LUT
ghép có thể đếm trùng). BRAM36 eq. là đơn vị tài nguyên tương đương.
SoC dùng RAM chuẩn 32 KB CPU + 64 KB tensor, chưa phải cấu hình Level2.

Hai run v2 đều flow exit 1, validator exit 1: global hold FAIL. Nội bộ
đọc lại routed.dcp bằng report_internal.tcl, command exit 0 ở cả hai.
Toàn bộ 12 nhóm check_timing bằng 0; route hoàn tất, DRC error 0.
Clock OOC giả định BUFGCTRL_X0Y0, uncertainty 0,1 ns; input max/min 4/0 ns,
output max/min 4/0 ns. Không nới input min để che hold âm.

Ví dụ NNA: mem_rdata[20]→bias_reg[20]/D, đường data 0,924 ns,
clock capture 1,899 ns; min input 0 ns dẫn tới hold −1,528 ns.
OOC không có HD.PARTPIN_LOCS nên routing/skew của biên chưa thể coi là
mạch giao tiếp vật lý hoàn chỉnh. Muốn đóng biên cần ngữ cảnh tích hợp/
vị trí cổng và timing nguồn hợp lệ. Không gọi Fmax nội bộ là tần số toàn
thiết kế đã đạt: đó là `1000/(20 - internal setup slack)`, không quét tần số.
Chi tiết: fpga/README.md, reports/m6/fpga-*-v2/validation.json và internal-summary.tsv.

Lượt đầu bị loại dù tool exit 0: `remove_from_collection` không được hỗ
trợ trong XDC, input delay bị bỏ qua. Bộ kiểm report độc lập bắt được
81 input NNA và 1 input SoC thiếu constraint. Bằng chứng nhỏ giữ ở
fpga-initial-constraint-error.json; lượt v2 sửa lệnh, kiểm đầy đủ và bộc
lộ hold âm thật. Không lấy bảng PASS cũ làm kết luận.

## Fanout và phần còn lại

Lượt ASIC14 còn 361 driver vi phạm (361 unique, lặp ở chín góc): 23 clock
và 338 data/control. Limit 10, lớn nhất 35. Ví dụ clock driver tải 17
clock buffer + 18 diode; một driver dữ liệu tải 16 diode + 10 logic.
Slew/cap/timing sạch không đồng nghĩa thỏa fanout. Hướng thử tiếp: repair
fanout sau chèn diode trước detailed routing, xử lý clock riêng rồi kiểm
lại toàn bộ; chưa chạy thử này, không kết luận nó chắc chắn chữa được.
M6 còn fanout công khai, timing biên FPGA và Level2 chưa thử; không đánh
dấu Đã duyệt. Tiêu chí 9 nay có báo cáo power/FPGA định lượng, kèm giới hạn.

## Công cụ chung và startup

Entry point: D:/Hoc/261/_tools/fpga/Use-Vivado.ps1; các AI nạp script này
trong PowerShell. Config JSON giữ đường dẫn bộ cài; không sao chép SDK,
không sửa PATH toàn máy. `-version` in đúng 2025.1 nhưng launcher trả 1;
hai batch synthesis/implementation thực đã xác nhận công cụ chạy được.

Nguồn lỗi lúc khởi động: Common Startup/Xilinx Information Center.lnk
trỏ D:/Chip_lab/xic/xic.exe -c -t, target đã mất. Đã sao lưu vào
_tools/fpga/backups. Rename bị Access denied; shortcut gốc còn nguyên.
Script Disable-Stale-XilinxStartup.ps1 kiểm đúng target và giữ backup,
cần chạy bằng PowerShell Administrator để hoàn tất. Không đụng startup khác.

## Kiểm chứng và bàn giao

- make check lint PASS; testbench regression 8 nhóm/142 lớp PASS (random20 seed1).
- Gate-level một ảnh: 3 lớp bit-exact, logits khớp; 7 ca kiểm chứng evidence PASS,
  gồm dữ liệu thật và 6 ca lỗi/biên bị từ chối.
- Vivado v2: báo cáo đầy đủ, flow1/validator1 đúng vì hold âm; query nội bộ0.
- UVM/formal/1.000 ảnh không chạy lại vì RTL không đổi; không gọi kết quả cũ là kiểm mới.
- Hai subagent: reviewer chỉ đọc power/fanout; worker viết/rà luồng FPGA.
  Codex chính chạy lệnh thật và tổng hợp, không tự phê duyệt.
- Lỗi đã gặp: include path tương đối khi build C++ (đổi tuyệt đối); runner cũ
  đòi dataset10.000 ảnh trong khi repo có1.000 (thêm lựa chọn rõ và kiểm logits);
  Docker bị sandbox chặn (chạy quyền đã cấp); XDC bị bỏ qua; startup cần admin.
- Snapshot git workspace261 trước/sau ở AI/T033-status-before.txt và -after.txt,
  cục bộ. Thay đổi của phiên khác giữ nguyên. Không đo được quota.
