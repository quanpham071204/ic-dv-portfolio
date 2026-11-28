# Phân loại T040 trước khi chạy T042

Nguồn duy nhất: `soc-25mhz-T040`, sau sửa antenna/reroute cuối và RCX.
Đã chạy lại collector T040 vào `/tmp/t042-recheck-T040`, mã 0;
`completion-recheck.txt` giữ kết quả. Đây là kiểm bằng chứng hoàn tất và
tiêu chí T040, không phải phép xét đạt T042. Tất cả 55 SHA-256 trong
manifest T040 khớp. Mã flow gốc 2, chỉ deferred max slew/max cap; KLayout
249 rule/0 item có `Total elapsed`, LVS có `Circuits match uniquely` và
`LVS Done`; state_out và mtime đã kiểm lại, không OOM mới trong log kernel
trước/sau. Magic chưa kiểm trên GDS T040.

`classification.json` chứa từng góc và hợp tên chân; `violations.csv`
chỉ lấy hàng trong bảng `max slew`/`max capacitance`. Số hàng = số chân
khác nhau = metric ở cả 18 bảng. Không cộng chín góc thành số chân vật lý.
`exceptions.json` là đúng 208 tên từ 16 instance của resolved config;
ngoại lệ được giao theo tên và chỉ áp dụng slew. Mỗi góc thực tế giao đủ
208 tên. Đơn vị slew ns, cap pF. `severity` phân ba khoảng như đề bài.

`connectivity.json` lấy từ đúng ODB mà STA cuối dùng (stage 51). Giữa
reroute cuối stage 42 và ODB đó chỉ có dọn obstruction, kiểm và chèn fill,
không có sửa thiết kế/routing khác. Các tên DEF có escape được giải mã
để đối chiếu tên OpenSTA. `source-sha256.json` ghi hash ODB, netlist,
SPEF và báo cáo gốc. Truy cứu chỉ gọi `odb.read_db`, không ghi DB hoặc
repair/place/route. `wire-lengths.csv` trích đúng các net được truy từ
stage 48; CSV gốc in độ dài với 3–6 chữ số có nghĩa, không phải độ chính
xác tuyệt đối. `spef-wire-cap-pf.json` giữ tổng điện dung ký sinh từ
`*D_NET` của ba SPEF cuối, đơn vị `*C_UNIT 1 PF`; đây không phải tổng
tải chân cộng dây mà STA kiểm tại output driver.

Nhóm net được phân theo kết nối trực tiếp trong snapshot: clock ưu tiên
trước, rồi output macro, input macro, khác. Net từ output mux đọc RAM
`g_cpu_sram.u_cpu_ram.rdata[*]` thuộc nhóm khác vì driver là cổng logic,
không phải chân output macro. Dấu có diode độc lập, có thể trùng mọi nhóm;
không cộng nó vào các nhóm loại trừ nhau. Buffer cắt một đường logic thành
nhiều net, nên không suy rộng nhóm của một đoạn ra toàn đường logic.

`top-nets.json` lưu riêng 10 net theo số chân lỗi trong hợp chín góc và
10 theo tỷ số vượt lớn nhất cho mỗi kiểm, cùng driver/cell, toàn bộ tải,
fanout, chiều dài, diode, góc/chân tệ nhất. Các net cap đều có đúng một
chân driver vi phạm nên hòa theo số chân được xếp theo tên; bảng tỷ số
vẫn lấy đủ 10 net tệ nhất. Có thêm top tỷ số ngoài ngoại lệ, tránh để 208
chân ngoại lệ che mất nhóm cần chữa.

Đo được ở max_ss:

- Slew 1.351 chân/533 net: macro addr/wmask 208/208, macro khác 290/178,
  diode 526/86, cell thường 326/148, cổng 1/1. Các số net giữa loại chân
  có thể trùng; tổng chân không trùng. Ngoài ngoại lệ 1.143 chân.
- Nhóm net: khác 849 chân/146 net (62,84% thô; 74,28% ngoài ngoại lệ),
  tới macro 488/383, clock 14/4. Có diode: 766 chân/114 net (56,70% thô).
- Cap 560 chân/560 net: tới macro 265 (47,32%), khác 236 (42,14%), từ
  macro 50 (8,93%), clock 9 (1,61%). Có diode 266/560 net (47,50%).
- 994/1.143 chân slew ngoài ngoại lệ trên 267 net không phải clock dài
  hơn 600 µm; cap có 501/560 net thuộc cùng điều kiện. Vì vậy D1 không
  bắt dừng: biến bộ đệm có thể chạm nhóm chính mà không đổi floorplan.
- Slew nhiều chân nhất: rdata[19], 23 chân lỗi, 22 tải trong đó 20 diode,
  dây 1.500,605 µm; rdata[8], 20 chân, 19 tải/17 diode, 1.437,88 µm.
  Đây là bằng chứng về dây và tải, chưa tách được bao nhiêu trễ do từng
  thành phần. Không khẳng định diode là nguyên nhân duy nhất.
- Cap tệ nhất: clknet_6_0__leaf_clk, 0,474252/0,2 pF, 3.065,89 µm,
  8 tải; data net5243, 0,450845/0,2 pF, 1.911,73 µm, 2 tải, 0 diode.
- Slew ngoài ngoại lệ tệ nhất là clock gốc: clkbuf_0_clk/A 2,926948 ns
  /0,75 = 3,9026 lần. Clock vào gốc lúc 2,143755 ns (rise, đường hold
  được xuất); clock.rpt max_ss cho latency lá rise 6,050095–7,462473 ns.
  Các file `clock/*/{clock,min,max}.rpt` giữ bằng chứng đủ chín góc.
- Slew thô tỷ số lớn nhất 9,1539 là addr0 ngoại lệ, dây chỉ 51,41 µm;
  không lấy lỗi này làm lý do chữa dây dài cho toàn thiết kế.
- Tổng diode DB 2.437 khớp metric và log antenna; tổng cell buffer
  `__buf_*`/`__clkbuf_*` 6.599. Con số này là tổng DB, không phải số
  buffer mới thêm trong một process; inverter không nằm trong phép đếm.

Giả thuyết được chọn: ép ngưỡng chèn bộ đệm dữ liệu sau GRT xuống 600 µm
(nền 0 tự chọn 6.335 µm, log RSZ-0058) sẽ chia một phần dây 1–2 mm,
giảm tải dây và số diode tập trung trên net. Biến có thật và truyền trực
tiếp cho repair_design; xem `../image-source-excerpts.txt`. Bộ sửa chạy
trước diode GRT và repair timing; dựa trên RC ước lượng nên chưa biết
giữ được hiệu quả sau DRT/T040 hay không. Không dự đoán nó sửa clock,
và không dùng việc giảm riêng nhóm dữ liệu làm bằng chứng đạt toàn (e).

Lệnh tái lập từ gốc repo:

```bash
python3 SoC/openlane/soc/analyze_t042.py SoC/reports/m6-l2/soc-T040 \
  --pins /tmp/t042-pins.json
# In the pinned image, openroad -exit -no_splash -python:
# extract_t042.py <T040 stage-51 ODB> <pins.json> <connectivity.json>
python3 SoC/openlane/soc/analyze_t042.py SoC/reports/m6-l2/soc-T040 \
  --snapshot SoC/reports/m6-l2/soc-T042/baseline/connectivity.json \
  --wires SoC/reports/m6-l2/soc-T042/baseline/wire-lengths.csv \
  --out /tmp/t042-reclassification
```

Lỗi gặp khi phân tích: image Python thường không có module `odb`, phải
dùng `openroad -python`; tên instance trong ODB giữ escape `\[` khác tên
OpenSTA; CSV độ dài dùng cả `mm` và `µm`. Đã sửa đường đọc và đối chiếu
lại đủ số metric, không đổi dữ liệu T040.
