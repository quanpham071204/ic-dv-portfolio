# T042 — rà độc lập phần phân loại nền T040

KẾT QUẢ: PASS phần đối chiếu phân loại nền; chưa kết luận kết quả T042.
Người rà: Codex B, phiên riêng với bên thực hiện; ngày 2026-11-15.
Đối tượng: checkpoint `e7f5bfdbc965ecc4b940a28a7fa05a6af1994be5`.
Không phát hiện lỗi đếm, miễn sai ngoại lệ, dùng nhầm lượt hoặc sai kết nối trong phạm vi đã kiểm.
Commit phân loại và prediction có trước `attempt-a/started.txt`.
Ngưỡng 600 µm có cơ sở để thử; chưa chứng minh hiệu quả thực tế tại GRT/RCX.
Đây mới là rà phần phân loại; **phần kết quả flow chờ bổ sung**, không phải duyệt đóng T042/Level 2.

## Phạm vi và cách rà

Đã đọc `AI/AGENTS.md` trước khi làm, đề T042 bản được duyệt và D1,
yêu cầu gốc, đề/báo cáo T040, báo cáo T041, SPEC tiêu chí 10, L52–L56,
EXPERIMENTS và mã phân tích/trích snapshot/runner/flow liên quan. Đã đọc
README/TASKS/LOCK ở `/mnt/d/Hoc/261/AI/_nhom`; khóa SoC thuộc Codex A.
Theo phạm vi user giao trực tiếp, chỉ tạo file rà soát này, không sửa
NOTES/TASKS/LOCK hoặc bất kỳ file thực hiện nào.

Các phép kiểm dưới đây dùng Python chuẩn chạy inline, chỉ đọc và in ra
stdout. Không chạy lại `analyze_t042.py`, extractor hay collector của
người làm để coi đó là kiểm độc lập. `validation.txt` và
`completion-recheck.txt` của người làm chỉ là tài liệu tham khảo; kết luận
ở đây dựa trên phép đếm và đối chiếu riêng với nguồn gốc.

Không gọi Docker/OpenROAD/OpenLane, không chạy repair/place/route, không
gọi subagent, không commit/push. Với attempt-a chỉ đọc các hồ sơ đầu lượt
đã lưu: `started.txt`, `invocation.json`, `input-config.json` và manifest
nguồn; không đọc kết quả đang sinh hoặc ghi vào thư mục lượt chạy.

## Mốc commit, nguồn chạy và prediction

| Mốc | UTC ngày 2026-11-15 |
|---|---|
| Timestamp prediction trong EXPERIMENTS | 11:08:11.004189 |
| Committer date của `e7f5bfd` | 11:08:33 |
| `attempt-a/started.txt` | 11:08:43.238545 |

Commit đứng trước started **10,238545 giây**. `invocation.json` ghi
`git_head=e7f5bfdbc965ecc4b940a28a7fa05a6af1994be5`, tag
`soc-25mhz-T042-a`, overlay 0, PDK `/home/quanpham071204/m6-pdk` và không
có container khác trong bản ghi kiểm đầu lượt. Đây là bằng chứng lưu đầu
lượt, không phải kiểm độc lập trạng thái container tại thời điểm lịch sử.

Đã đọc trực tiếp `git show e7f5bfd:SoC/openlane/soc/EXPERIMENTS.md`:
giả thuyết và toàn bộ bảng prediction nằm trong commit đó, không chỉ có
timestamp tự ghi. So byte cả **46 file** thuộc checkpoint với bản làm việc:
đều trùng tại lúc rà. Cả **28 hash** trong manifest nguồn attempt-a khớp
file hiện có; config đầu lượt trùng byte với `config-T042-a.json`.
Đối chiếu JSON với `config-T040.json` chỉ có một khóa thêm:
`GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH=600`; resolved T040 xác nhận nền là 0.

Runner giữ image digest
`37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`,
sky130A, 4 jobs và gọi `flow_t040.py`. Cấu hình giữ nguyên macro/floorplan,
clock 40 ns, biên slew/cap 40%, antenna tối đa 4 vòng/margin 0 và timing
repair. Không có thay đổi CTS trong diff cấu hình này.

Prediction đã ghi đủ: slew ngoài ngoại lệ ≤1.000 chân/góc, cap ≤450/góc,
net mục tiêu còn lỗi ≤220/≤400, slew/cap tệ nhất ≤3,10 ns/≤0,49 pF,
setup/hold ≥6,0/0,010 ns và 0 path vi phạm, diode tổng ≤2.600, buffer tổng
tăng 200–1.500 so với 6.599, antenna 0/0, routing/KLayout DRC 0 và LVS
khớp duy nhất/0 khác biệt. Chặn trên áp dụng cả chín góc theo đề. Không
đổi clock nên đề không bắt prediction latency mới; latency nền vẫn được
ghi. Chưa đối chiếu prediction với kết quả attempt-a.

## Đếm lại chín báo cáo và ngoại lệ theo tên

Nguồn: chín `SoC/reports/m6-l2/soc-T040/sta/*/checks.rpt`. Parser riêng chỉ
nhận hàng `(VIOLATED)` trong bảng `max slew` hoặc `max capacitance`, đóng
bảng tại `max fanout`/vạch mục; không lấy các dòng timing phía trước/sau.
Đã kiểm không trùng khóa `(corner, check, pin)`.

Danh sách góc khớp đúng tích 3 RC × 3 PVT và `resolved.json`. Ngoại lệ được
dựng theo miền tên cố định: tám `g_cpu_sram.u_cpu_ram.g_bank[0..7].u_macro`
và tám `g_tensor_sram.u_tensor_ram.g_bank[0..7].u_macro`, mỗi instance có
`addr0[0..8]`, `wmask0[0..3]`. Danh sách này khớp config, netlist và
`baseline/exceptions.json`: **144 + 64 = 208 tên khác nhau**. Giao với bảng
slew từng góc thực tế đủ 208 tên; từng chân có limit 0,040 ns. Cap không
được miễn, kể cả khi tên chân nằm trong danh sách trên.

| Góc | Slew thô | Giao ngoại lệ slew | Slew ngoài ngoại lệ | Net slew | Cap thô = ngoài ngoại lệ = số net |
|---|---:|---:|---:|---:|---:|
| nom_tt_025C_1v80 | 359 | 208 | 151 | 240 | 528 |
| nom_ss_100C_1v60 | 1077 | 208 | 869 | 428 | 529 |
| nom_ff_n40C_1v95 | 230 | 208 | 22 | 224 | 526 |
| min_tt_025C_1v80 | 259 | 208 | 51 | 221 | 438 |
| min_ss_100C_1v60 | 706 | 208 | 498 | 311 | 438 |
| min_ff_n40C_1v95 | 215 | 208 | 7 | 213 | 438 |
| max_tt_025C_1v80 | 459 | 208 | 251 | 292 | 560 |
| max_ss_100C_1v60 | 1351 | 208 | 1143 | 533 | 560 |
| max_ff_n40C_1v95 | 267 | 208 | 59 | 252 | 559 |

Ở cả 18 bảng: số hàng = số tên chân khác nhau = metric tương ứng. Đã đối
chiếu cả `summary.json`, `metrics.json`, state STA cuối và state cuối flow,
không chỉ so hai bản tổng hợp. Hợp chín góc là **1.351 chân/533 net slew**
và **560 chân/560 net cap**; số lớn nhất theo góc cũng bằng các số đó trong
nền này. Không coi 9.499 hàng qua nhiều góc là 9.499 chân vật lý.

Đã so cả **9.499 hàng** `violations.csv` với report gốc: tên, loại kiểm,
limit, actual, hiệu actual−limit, tỷ số, đơn vị ns/pF, corner, cell/net,
phân nhóm, dấu diode, ngoại lệ và ba khoảng mức vượt đều khớp. Đã đối
chiếu các bảng nhóm, cực đại và hợp tên trong `classification.json`.

Ví dụ max_ss, số chân/số net:

- Slew theo loại chân: addr/wmask 208/208, macro khác 290/178, diode
  526/86, cell thường 326/148, cổng 1/1. Số net giữa các loại chân có thể
  trùng, không cộng thành tổng net.
- Slew theo nhóm net: khác 849/146, tới macro 488/383, clock 14/4. Nhóm
  khác chiếm 62,84% thô hoặc 74,28% ngoài ngoại lệ. Dấu có diode độc lập:
  766 chân trên 114 net; không cộng dấu này vào ba nhóm net.
- Cap: tới macro 265, khác 236, từ macro 50, clock 9; tương ứng
  47,32%, 42,14%, 8,93%, 1,61%. Có diode trên 266/560 net (47,50%).
- Mức vượt slew `(1;1,25]` / `(1,25;2]` / `>2`: 726/410/215 chân;
  cap: 185/367/8 chân. Không gộp lỗi macro khác vào ngoại lệ.

## Connectivity, top-nets và đúng snapshot/SHA

Đã tính lại **55/55 hash** trong manifest T040 và **57/57 hash** trong
`baseline/source-sha256.json`: không thiếu, không lệch. Hash ODB thực:

```text
51-odb-cellfrequencytables/soc_top.odb
cd73c753b43a91556626d3398799ccbada2579e12f5bb0a13a0799a1f694671e
```

Hash này trùng `connectivity.json` và `classification.json`.
`53-openroad-stapostpnr/state_in.json` thực sự trỏ vào đúng ODB stage 51,
netlist stage 50 và ba SPEF stage 52 đã được hash, không lấy T041b hay
snapshot trước sửa antenna.

Máy không có OpenROAD/odb dùng trực tiếp ngoài container. Do không dùng
Docker, **chưa tự mở và trích lại ODB nhị phân**. Thay vào đó đã kiểm độc
lập bằng hai biểu diễn gốc cùng state:

- Đọc DEF stage 51: cả 547.664 instance và số lượng từng master khớp
  `cell_counts`; cả 848 net trong connectivity khớp tập terminal và USE.
  Tổng cộng 3.698 terminal. Hướng chân đối chiếu LEF chuẩn/macro theo
  đường dẫn trong resolved config; hướng cổng lấy từ DEF. Cell, hướng,
  chia driver/load, fanout và diode count đều khớp.
- Đọc netlist stage 50: số lượng từng master vẫn khớp toàn bộ; cả 848 tập
  terminal và cell đều khớp connectivity, kể cả giải vector ghép các cổng
  SRAM theo bit. Toàn bộ 1.863 tên chân cần truy khớp trace-pins và hợp
  tên trong các bảng vi phạm.
- Phần NETS gồm 32.290 net trong DEF stage 42 sau reroute cuối, DEF stage
  46 mà bước đo wirelength stage 48 thực sự dùng, và DEF stage 51 trùng
  byte; SHA-256 phần nội dung NETS là
  `d9452959c89edce78825c8f05b4cebea22872227fa63b3ead02394eb9d8a92fb`.
  Vì vậy độ dài và kết nối ở đây không bị lấy trước lần sửa dây cuối.
- Cả 848 độ dài trong CSV rút gọn khớp CSV stage 48 sau đổi mm/µm/um;
  kiểm cả các độ dài gắn trong top-nets. Giữ giới hạn số chữ số in của
  CSV, không gọi là phép đo có độ chính xác tuyệt đối.
- Cả 848 × 3 giá trị `spef-wire-cap-pf.json` khớp `*D_NET` của ba SPEF
  cuối, `*C_UNIT 1 PF`. Đây là điện dung ký sinh dây, không thay tổng tải
  chân cộng dây của STA.

Đã tự xếp lại top 10 theo **hợp tên chân lỗi** và theo **tỷ số lớn nhất**
cho slew/cap, thêm top tỷ số ngoài ngoại lệ: khớp các danh sách lưu.
Cả 27 net slew và 20 net cap được lưu trong hợp các danh sách này đều
khớp connectivity, tải/driver, fanout/diode, độ dài, chân/góc tệ nhất và
số hàng từng góc. Cap hòa theo số chân thì thứ tự tên là hợp lệ; top tỷ
số vẫn đủ 10. Một số đối chứng:

| Net/kiểm | Driver | Tải | Diode | Dây µm | Bằng chứng lỗi |
|---|---|---:|---:|---:|---|
| rdata[19] của CPU / slew | `_36998_/X`, a22o_4 | 22 | 20 | 1500,605 | 23 chân lỗi trong hợp chín góc |
| clk / slew | cổng clk | 2 | 1 | 3044,43 | clkbuf_0_clk/A = 2,926948/0,75 ns tại max_ss |
| clknet_6_0__leaf_clk / cap | clkbuf_6_0__f_clk/X | 8 | 0 | 3065,89 | 0,474252/0,2 pF tại max_ss |
| net5243 / cap | wire5243/X, buf_12 | 2 | 0 | 1911,73 | 0,450845/0,2 pF tại max_ss |

Tổng diode 2.437 và buffer `__buf_*`/`__clkbuf_*` 6.599 khớp số đếm lại
từ DEF/netlist. Đây là tổng cell của snapshot cuối, không phải số mới
thêm; không tính inverter vào buffer.

## Đánh giá ngưỡng 600 µm và các điểm cần giữ rõ

**Không phát hiện lỗi chặn việc dùng bộ phân loại này làm nền.** Có cơ sở
về hướng thử: tại max_ss, 994/1.143 chân slew ngoài ngoại lệ (**86,96%**)
trên 267 net và 501/560 net cap (**89,46%**) thuộc các net không phải clock
có tổng dây cuối >600 µm. Các net rdata có nhiều tải diode và dài khoảng
1,4–1,6 mm; net5243 có cap lớn dù không có diode. Vì vậy không có cơ sở
đổ mọi lỗi cho macro hoặc chỉ diode; biến sửa dữ liệu có đối tượng cụ thể
để thử trong D1 mà không đổi floorplan.

Trích nguồn đã lưu ở `soc-T042/image-source-excerpts.txt`: khai báo biến
ở `steps/openroad.py:2210–2217`, đơn vị µm; Tcl
`repair_design_postgrt.tcl:27–38` ước lượng RC GRT và truyền trực tiếp
`-max_wire_length`. Log T040 gốc
`36-openroad-repairdesignpostgrt/openroad-repairdesignpostgrt.log:76`
ghi `Using max wire length 6335um.`. Do đó 0 của nền không được diễn giải
đơn giản là tắt toàn bộ sửa/chèn đệm. Không xác minh lại package bên trong
image ở phiên này; đã đọc bản trích lưu và đối chứng hành vi nền bằng log.

Hai giới hạn dưới đây là **chỗ chưa chứng minh**, chưa phải lỗi số liệu:

1. **Ảnh hưởng trung bình tới cách diễn giải phạm vi tác động.**
   `baseline/README.md:53–55` và `EXPERIMENTS.md:733–741` dùng số net dài
   cuối để biện luận ngưỡng sau GRT chạm nhóm chính. Các số 994/267/501
   đúng, nhưng đo **tổng dây DRT cuối**, còn bộ sửa chạy bằng ước lượng
   GRT trước antenna/timing/DRT. Chưa có phép truy net mục tiêu tại đầu
   bước 36 hoặc log bộ sửa với 600 để chứng minh toàn bộ tập này thực sự
   được chia dây; tổng chiều dài net cũng chưa cho riêng chiều dài từng
   nhánh/đường driver–load. Vì thế có thể chấp nhận 600 là giả thuyết thử,
   không coi 86,96%/89,46% là tỷ lệ lỗi chắc chắn được bộ sửa xử lý, hoặc
   coi 600 là tối ưu đã chứng minh. Người làm đã ghi rõ hiệu quả sau DRT
   chưa biết; giữ nguyên phân biệt đo được/giả thuyết này.
2. **Ảnh hưởng thấp hiện tại, có thể ảnh hưởng chấm prediction sau lượt.**
   `EXPERIMENTS.md:751` ghi ≤220/≤400 net mục tiêu còn vi phạm, nhưng chưa
   định nghĩa cách theo dõi net khi buffer chia/đổi tên. Khi bổ sung kết
   quả cần nêu rõ đếm cùng tập 267/501 net nền hay các đoạn hậu duệ; không
   chỉ lọc lại điều kiện dây mới >600 rồi gọi các net đã ngắn đi là hết
   lỗi. Dữ liệu nền đủ để tái dựng tập mục tiêu; đây là yêu cầu làm rõ cách
   so sánh, không phải lý do sửa lại prediction đã commit.

Clock gốc và cap clock lá còn lỗi nên ngay cả đạt prediction dữ liệu cũng
chưa có nghĩa đạt (e). Clock nền max_ss: gốc input/output
2,143755/3,250707 ns trên đường hold được xuất; latency lá rise
6,050095–7,462473 ns. Các giá trị khớp bản gốc. Không suy rộng một đường
đã xuất thành mọi latency gốc/lá hoặc khẳng định buffer dữ liệu không thể
ảnh hưởng gián tiếp placement/timing.

## Bằng chứng hoàn tất của nền và phần chưa kiểm

Đã đọc bằng chứng T040 gốc, không mở flow:

- Flow bắt đầu 07:53:16.378705, kết thúc 08:50:58.971598 UTC, exit 2.
  Console có deferred errors **max slew/max cap** rồi dòng quit; không
  biến exit 2 thành 0. Có state_out không rỗng của các bước repair, STA,
  KLayout, LVS và cuối flow. Chín checks bản chọn lọc trùng byte bản run
  gốc, mtime sau state_in của STA.
- KLayout có `Writing report database`/`Total elapsed: 1222.590s`,
  XML đủ 249 rule và 0 item; LVS có `Circuits match uniquely` và
  `LVS Done`. Mtime hai report sau state_in tương ứng. Các dấu này xác
  nhận bằng chứng nền, không được chép thành signoff cho attempt-a.
- Setup nhỏ nhất +7,018002377875741 ns tại max_ss; hold nhỏ nhất
  +0,024446667604435073 ns tại max_ff. Số path setup/hold vi phạm bằng 0
  từng góc khớp metric STA/final. `STA_MAX_VIOLATOR_COUNT=null`; bản trích
  Tcl dùng 999999999 và `-unique_paths_to_endpoint`, không phải phép liệt
  kê mọi đường logic khả dĩ.
- Log kernel T040 đã lưu trước/sau nối tiếp, phần mới không có mẫu
  OOM/killed process. Không đọc kernel hiện tại để thay bằng chứng lịch sử.
  Tổng diode cuối được đối chiếu từ DEF/netlist, không tin riêng bộ đếm
  chèn diode của process. Summary/log nền ghi antenna cuối 0 net/0 pin và
  routing DRC 0; không chạy lại checker antenna/DRC.
- Magic trên GDS T040 chưa kiểm; `RUN_MAGIC_DRC=false`. Không dùng 06L
  thay cho T040/T042. Giới hạn TT-only của macro, năm rule SRAM bị loại
  trong deck KLayout và Magic không kết luận bên trong macro vẫn áp dụng.

**Chưa kiểm:** kết quả bất kỳ flow T042 nào; exit/hoàn tất/OOM của
attempt-a; config resolved và SHA artifact cuối của lượt đó; chín góc
sau RCX, prediction đúng/sai, antenna cuối, DRC/LVS/GDS cuối và Magic
ngoài macro của ứng viên. Chưa tự trích lại ODB nhị phân hoặc chạy STA,
DRC/LVS/Magic. Không có kết luận đạt toàn T042, chọn ứng viên hay đề nghị
mở thêm lượt từ báo cáo phân loại này. Tự kiểm của bên thực hiện T040/T041
hoặc T042 không được gọi là rà độc lập.

## Lệnh kiểm và lỗi thao tác của phiên rà

Đã chạy `git status --short`, `git show --format=fuller e7f5bfd`,
`git show e7f5bfd:<path>`, `git diff-tree --no-commit-id --name-only -r
e7f5bfd`, cùng các khối `python3 - <<'PY'` chỉ đọc để kiểm hash, parse
bảng/CSV/JSON, DEF/netlist/LEF và SPEF như mô tả ở trên. Các kết quả chính
đã ghi số lượng và hash trong báo cáo này; không tạo script kiểm ngoài
phạm vi được phép. Không dùng lệnh tự kiểm của người làm làm bằng chứng
độc lập.

Một lệnh đọc thử dùng nhầm thư mục repair stage 34; đã tìm lại đúng stage
36 bằng `rg --files`. Một khối kiểm dừng vì giả định stage 48 có DEF riêng;
đã sửa cách tra **trong lệnh inline**, theo state_in/state_out tới DEF
stage 46, rồi xác nhận NETS khớp stage 42/51. Đây là lỗi đường dẫn của
phiên rà, không phải thiếu artifact hay lỗi của bộ phân loại. Không sửa
script/config để xử lý hai lỗi thao tác này.

Trạng thái đầu phiên:

```text
?? SoC/openlane/soc/collect_t042.py
?? SoC/reports/m6-l2/soc-T042/attempt-a/
```

File mới duy nhất do phiên rà tạo là `AI/T042-RASOAT.md`. Các file
untracked nêu trên thuộc công việc đang chạy của bên thực hiện, giữ nguyên.

Kiểm cuối: `git diff --no-index --check /dev/null AI/T042-RASOAT.md`
không in lỗi whitespace (exit 1 trong phép so no-index với file mới);
kiểm riêng bằng Python không có trailing whitespace, có newline cuối file
và không có dòng trống dư ở EOF, exit 0. Bốn hash config/flow/antenna
Tcl/runner T040 vẫn khớp manifest runtime.
`git status --short` lúc cuối có thêm thay đổi đồng thời ở NOTES:

```text
 M AI/NOTES.md
?? AI/T042-RASOAT.md
?? SoC/openlane/soc/collect_t042.py
?? SoC/reports/m6-l2/soc-T042/attempt-a/
```

Phiên rà không ghi `AI/NOTES.md`; không thu thay đổi đồng thời này vào
kết quả chỉnh sửa của mình và không can thiệp công việc của phiên khác.

## Phản hồi người làm trước kết quả RCX — 2026-11-15T11:26:02.307879+00:00

1. Nhận giới hạn tác động: tỷ lệ 994/1.143 và 501/560 chỉ là nhóm đo trên dây cuối T040, không phải tỷ lệ hứa sẽ được bộ sửa GRT chữa. Log a ở bước 36 đã ghi tác động có thật (881 buffer so 143 nền), nhưng chưa chứng minh chính xác mọi net mục tiêu được chia hoặc được chữa sau RCX. Giữ nguyên dự đoán và phân biệt đo/giả thuyết.
2. Nhận điểm chưa rõ về net đổi tên. Bổ sung script tra cứu `trace_t042_targets.py`; giữ nguyên con số và bảng dự đoán đã commit. Trước khi có RCX a, quy tắc vận hành được chốt như sau: giữ tập 267 net slew/501 net cap nền tại max_ss (không clock, ngoài ngoại lệ, dây >600 µm); truy ngược qua buffer/inverter/delay tới nguồn chức năng ổn định và xuôi tới các tải chức năng gốc (không dùng diode làm mốc). Ở ứng viên, theo các đường qua buffer tới đúng các tải đó; một target còn chưa sạch nếu bất kỳ đoạn trên đường ấy còn lỗi cùng loại. Đây là phép đếm bảo thủ: lỗi trên đoạn khác cùng đường cũng giữ target chưa sạch. Mất nguồn/tải hoặc target không có tải chức năng thì ghi UNMAPPED, không coi đã sạch. Báo từng góc và hợp; không lọc lại >600 µm của dây mới để giả định target hết lỗi. Số net dài mới, nếu báo, là phép đo bổ sung riêng. Nếu không truy đủ, prediction này ghi chưa đánh giá được, không chấm đúng.

## Bổ sung rà độc lập target-trace và STA stage 53 A — 2026-11-15

KẾT QUẢ PHẠM VI NÀY: số target và STA stage 53 khớp kiểm độc lập.
Giữ nguyên toàn bộ phần rà trước và phản hồi người làm ở trên.
Slew lớn nhất 804 thô/596 ngoài 208; cap lớn nhất 377, vẫn chưa đạt (e).
Hold nhỏ nhất +0,03506572909069734 ns; setup +6,917584922904446 ns.
Có một thiếu sót bằng chứng đường input A trong collector, ghi R3 bên dưới.
**Chưa kết luận toàn flow A; chưa kiểm exit/KLayout/LVS cuối của A.**

Phần bổ sung chỉ đọc mã/evidence; không chạy script của người làm, STA,
Docker, flow, repair/place/route hoặc subagent. Chỉ nối thêm file này.
Các số ở đây là snapshot đã hoàn tất của stage 53 sau RCX, không là số
signoff kế thừa từ T040 hay kết quả flow đang chạy.

### Target cũ được truy lại bằng parser riêng

Đã đọc mới `trace_t042_targets.py`, `target-trace-selfcheck.json` và
`attempt-a/target-trace.json`. Tự dựng graph từ **hai netlist stage 50**
T040/A, phân giải chân vector/ghép bus, hướng chân từ LEF trong resolved
config và cổng từ khai báo Verilog. Không dùng `connectivity.json` làm
graph đầu vào cho phép truy độc lập này.

Tập target được dựng lại từ CSV nền: max_ss, ngoài ngoại lệ, không clock,
dây nền >600 µm. Có 267 target slew/501 target cap, hợp hai loại là 527
net. Với từng target, tự truy ngược qua cell buffer/inverter/delay để tìm
nguồn chức năng; truy xuôi từ target nền để lấy tải chức năng gốc, bỏ
diode. Trong A, truy từ nguồn chức năng tới đúng các tải cũ rồi xét toàn
bộ các đoạn net trên đường đó. Đã so **mọi bản ghi** của cả hai JSON:
nguồn, tập tải, missing_sinks, trạng thái, current_path_nets, giao lỗi
từng góc, hợp và tổng đếm đều khớp.

| Góc | Selfcheck T040: target slew còn lỗi | A: target slew còn lỗi | Selfcheck T040: target cap còn lỗi | A: target cap còn lỗi |
|---|---:|---:|---:|---:|
| nom_tt_025C_1v80 | 46 | 0 | 480 | 282 |
| nom_ss_100C_1v60 | 214 | 111 | 480 | 283 |
| nom_ff_n40C_1v95 | 28 | 0 | 478 | 281 |
| min_tt_025C_1v80 | 20 | 0 | 429 | 180 |
| min_ss_100C_1v60 | 112 | 50 | 430 | 179 |
| min_ff_n40C_1v95 | 8 | 0 | 429 | 179 |
| max_tt_025C_1v80 | 107 | 8 | 501 | 337 |
| max_ss_100C_1v60 | 267 | 155 | 501 | 337 |
| max_ff_n40C_1v95 | 57 | 0 | 500 | 334 |
| Hợp chín góc | 267 | **155** | 501 | **337** |

Selfcheck trả lại toàn bộ 267/501 target còn lỗi; cả selfcheck và A đều
**unmapped=0** cho hai loại. Đây là phép đếm target cũ chưa sạch, không
phải số net vật lý A khác nhau hoặc số chân A vi phạm. Hai target có thể
chung nguồn hoặc chung đoạn net và cùng bị giữ lại vì một lỗi.

Hai ví dụ đã truy riêng trong graph:

- Target `_16360_`: nguồn `_36165_/X`, tải `_36167_/B1`; trong A đường
  gồm `_16360_` và `net8410`, không đoạn nào còn lỗi slew ở chín góc.
  Net đổi/chia tên vẫn được theo, không dựa vào độ dài mới để chấm sạch.
- Target `g_cpu_sram.u_cpu_ram.rdata[11]`: nguồn `_37279_/X`, tải gốc
  `_26165_/A2` và `_41363_/D`; các đoạn A là rdata[11] và `net8052`.
  Target vẫn còn lỗi slew tại nom_ss/min_ss/max_ss do đoạn rdata[11].

Tính bảo thủ là có thật: đường A được xét từ nguồn chức năng, có thể
bao gồm đoạn trước ranh giới target nền. Một lỗi cùng loại trên bất kỳ
net của đường đó, kể cả lỗi tại diode/tải khác cùng net, giữ target chưa
sạch. Không khẳng định lỗi nằm đúng tải gốc hoặc đúng đoạn net cũ. Phép
truy A có từ 1 tới 27 đoạn net/target; selfcheck có từ 1 tới 18. Cách này
có thể đếm target chưa sạch nhiều hơn cách chỉ xét tải gốc, phù hợp quy
tắc vận hành đã làm rõ, không phải bằng chứng mọi lỗi toàn thiết kế đã
được bao phủ.

**Giới hạn về nhận dạng nguồn/tải:** `trace_t042_targets.py:95–105,115–122`
khớp theo tên chân; bản thân script không so master/chức năng của cell
neo hoặc parity inverter giữa hai lượt. Tên khớp chưa tự đủ chứng minh
neo không bị tái sử dụng khi tổng hợp/topology đổi. Với **chính T040/A**,
đã kiểm độc lập cả **1.520 chân neo khác nhau**: còn đúng tên/hướng,
master giữ cùng chức năng khi bỏ hậu tố drive strength; không có đổi
parity inverter trên đường nguồn–tải được đối chiếu, không gặp đường
trùng/không xác định trong graph truy. Hai netlist tổng hợp stage 02 còn
trùng byte, kể cả bản JSON. Vì vậy **không phát hiện nhận nhầm neo trong
bộ dữ liệu này**. Đây chưa phải formal equivalence và không tự bảo đảm
cho một ứng viên khác; `UNMAPPED=0` riêng nó không thay các đối chiếu này.

Hash hai ODB thực trùng manifest target-trace và state_in STA:

```text
T040 stage51: cd73c753b43a91556626d3398799ccbada2579e12f5bb0a13a0799a1f694671e
A    stage51: 857f7cc7da330e0a9be78fe9ac75c96e075a4f21be97f36f70455320ec95ad30
```

Không tự mở ODB nhị phân. Đã đối chiếu bổ sung connectivity A với DEF
stage 51: cả 647 net được lưu, 1.157 chân lỗi, tập terminal và cell đều
khớp; số lượng từng master toàn DEF cũng khớp `cell_counts`.

### Chín checks A đối chiếu metric đúng stage 53

Đã parse riêng đúng hai bảng slew/cap, giao ngoại lệ theo 208 **tên** cố
định như phần nền. Cả chín góc có đủ 208 tên slew ngoại lệ, limit 0,040 ns;
cap không được miễn. Cả **5.760 hàng CSV** khớp report về tên, loại kiểm,
limit/actual/hiệu/tỷ số và cờ ngoại lệ; pin→cell/net khớp connectivity và
DEF. Danh sách net_group được tính lại theo kết nối, khớp CSV.

| Góc | Slew thô | Slew ngoài ngoại lệ | Cap | Hold ns | Setup ns |
|---|---:|---:|---:|---:|---:|
| nom_tt_025C_1v80 | 211 | 3 | 312 | +0,243105987 | +12,927845826 |
| nom_ss_100C_1v60 | 611 | 403 | 315 | +0,742823157 | +7,207894929 |
| nom_ff_n40C_1v95 | 211 | 3 | 310 | +0,035065729 | +15,212866064 |
| min_tt_025C_1v80 | 211 | 3 | 187 | +0,255170337 | +13,194175015 |
| min_ss_100C_1v60 | 441 | 233 | 186 | +0,764120344 | +7,616488988 |
| min_ff_n40C_1v95 | 211 | 3 | 186 | +0,048964389 | +15,455015483 |
| max_tt_025C_1v80 | 226 | 18 | 376 | +0,233375104 | +12,696365207 |
| max_ss_100C_1v60 | 804 | 596 | 377 | +0,730467707 | +6,917584923 |
| max_ff_n40C_1v95 | 211 | 3 | 374 | +0,044757310 | +14,975878739 |

Số hàng/tên khác nhau khớp metric tương ứng trong
`53-openroad-stapostpnr/state_out.json`, bản metrics lưu sơ bộ và
classification. Setup/hold violation count bằng 0 cả chín góc, khớp số
dòng path vi phạm thực xuất trong `violator_list.rpt`. Xét dấu bằng metric
đầy đủ, không bằng số làm tròn trong bảng trên.

Hold nhỏ nhất thuộc **nom_ff**, không phải max_ff:
`+0.03506572909069734 ns`, từ `_39970_` tới `_39267_`. Setup nhỏ nhất tại
max_ss: `+6.917584922904446 ns`, từ CPU SRAM bank[7] tới `_39703_`.
Các path gốc in +0,035066 và +6,917585, khớp độ chính xác in. Biên hold
so T040 tăng khoảng 0,010619 ns, vẫn là kết quả của STA snapshot này.

Đã kiểm state_out stage 53 không rỗng, runtime 59,745 s; log từng góc có
`Writing timing models for the <corner> corner`. Chín checks sao lưu
trùng byte bản run gốc và có mtime sau state_in. State_in STA sau
state_out RCX và repair antenna cuối, trỏ đúng ODB stage 51/netlist stage
50/SPEF stage 52 A. Đây đủ để dùng số **stage 53 đã hoàn tất**, không
chứng minh KLayout/LVS hoặc toàn flow đã xong.

### Rà phục hồi query input từ envfile và log T040

Đã đọc mới `query_t042_inputs.tcl` và toàn bộ hồ sơ
`baseline/input-queries`. Script phục hồi `_TCL_ENV_IN`, SCRIPTS_DIR,
corner, hai liberty đúng corner, SPEF và SDC; chỉ đọc timing/parasitic và
gọi report, không sửa snapshot. Các invocation lưu image ghim, mount
`/work`/`/pdk` chỉ đọc và entrypoint STA. Phiên rà **không thực thi lại**
các invocation này.

Đã tự so từng invocation với `sta.log` T040 gốc: cùng netlist stage 50,
lib chuẩn ss/tt/ff tương ứng cộng lib macro TT, SPEF max stage 52 và
**base.sdc** đúng đường dẫn package mà STA gốc thực sự đọc. Không lấy
`state_in.sdc` làm lý do đổi sang một SDC khác với transcript gốc.
Các dòng clock/delay/load/uncertainty/transition/derate trong transcript
query trùng log STA gốc. Ba envfile có cùng SHA-256
`9752265b31729ef9999244ba700e5ae890da9176239dd562452749f61e4d79a8`,
khớp invocation; file đó thiếu corner process variables và SCRIPTS_DIR,
đúng lý do cần phục hồi từ log, không phải nguồn env STA đầy đủ tự thân.

Mỗi report có exit 0 và marker kết thúc; slack parse riêng khớp summary:

| Query T040 | Resetn hold ns | Worst input hold ns | Endpoint |
|---|---:|---:|---|
| max_ss_100C_1v60 | +2,374599695 | +2,374599695 | `_39392_` |
| max_tt_025C_1v80 | +4,634246826 | +4,634246826 | `_39392_` |
| max_ff_n40C_1v95 | +5,585207939 | +5,585207939 | `_39392_` |

Startpoint đều là resetn. Latency lá rise/fall trong query khớp clock.rpt
gốc theo độ chính xác sáu chữ số đã in. Lần query đầu lỗi thiếu SCRIPTS_DIR
được giữ riêng, `accepted=false`, không có STA exit/marker hoàn tất;
không bị tính thành query thành công.

Không thấy đổi ràng buộc: cả **16 cặp SDC sinh ở các stage chung** giữa
T040 và A trùng byte; SDC stage 50 hai lượt cùng SHA-256
`84ed30f1a144edd9e551f92484d976ab3b281131a0f4fba7a5958f6367290a9f`.
Resolved config T040/A chỉ khác ngưỡng 0→600. Với base.sdc nằm trong image,
đã kiểm cùng image/path/transcript, chưa tự đọc/hash lại nội dung package
trong phiên này. Chưa tự chạy STA để tái tính slack query.

Các query trên là **T040, ba góc RC max**; không là hold minimum toàn
thiết kế, không là dữ liệu input của A hoặc của sáu góc T040 còn lại.

### R3 — collector chưa bảo đảm xuất được đường resetn/input A

**Mức ảnh hưởng: trung bình, thiếu bằng chứng phân tích đường input của
ứng viên; không làm sai các số setup/hold stage 53 đã đối chiếu.**

Bằng chứng mã: `collect_t042.py:19–40` chỉ chọn các path sẵn có trong
min/max.rpt; dòng 34 chỉ ghi mục khi có candidate, dòng 36 chỉ bắt buộc
`worst`, không bắt `resetn` hoặc `input` và không tự query bổ sung. Kiểm
độc lập chín `min.rpt` gốc A thấy **mỗi file có 1.000 Startpoint, không
có resetn và không có path từ input port**. Vì vậy trên chính dữ liệu A
hiện có, collector sẽ không tạo được hai mục hold đó từ min.rpt.

Đây là thiếu sót cụ thể của phần bàn giao/phân tích, không phải bằng
chứng hold input âm: metric hold minimum cả thiết kế đã dương và số path
vi phạm đã kiểm. Tuy nhiên đề T042 còn yêu cầu đọc đường input/resetn để
phân tích tác động buffer theo L52. Không thể dùng ba query T040 ở trên
để nói đã làm phần ấy cho A, hoặc dùng việc thiếu mục `input` để coi đã
kiểm input. Khi hoàn thiện phân tích A, cần bằng chứng query đúng snapshot
A hoặc ghi rõ chưa kiểm được đường input riêng. Phiên rà không sửa
collector hay mở query để khắc phục.

Các phần khác của collector đã đọc: nó yêu cầu hồ sơ finished/exit/kernel
và các bước cuối qua collector nền, kiểm lại metric timing với state STA,
ghi (a)–(e) riêng và giữ (a) chưa đủ khi chưa có Magic. Không chạy nó trên
A chưa kết thúc để tạo một summary giả hoàn tất. Việc chọn path từ bản
report bị giới hạn cũng không phải chứng minh đã xét mọi đường trong
nhóm input/macro; con số vi phạm dùng truy vấn khác với giới hạn report.

### Cơ sở lượt b dự kiến và giữ nguyên prediction a

Đã đếm lại từ CSV A đã đối chiếu report, connectivity và CSV wirelength
stage 48: tại max_ss, ngoài ngoại lệ, không clock, có **529/584 chân slew**
trên dây >300 µm (196 net) và **312/368 chân cap** trên dây >300 µm
(312 net). Tương ứng khoảng 90,58% và 84,78%. Đây là phép đo dây cuối A,
tách biệt phép theo dõi 267/501 target T040; không đổi tập target cũ sang
tập lọc 300 mới để chấm prediction a.

`config-T042-b.json` so config đầu A chỉ đổi đúng
`GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH: 600→300`. Các số trên hỗ trợ tiếp tục
giả thuyết chia dây dữ liệu; chưa chứng minh ngưỡng 300 sẽ chữa đúng mọi
nhánh, giữ hold hoặc sạch clock. Không dùng sự cải thiện của A để hứa
chắc kết quả b. Phần prediction a trong EXPERIMENTS vẫn chứa nguyên đoạn
đã commit ở e7f5bfd, không sửa lại cho khớp A.

Lúc kiểm metadata **11:53:05 UTC**, A chưa có `exit.txt`/`finished.txt`;
b chưa có `started.txt`/`invocation.json`. Thư mục attempt-b đã xuất hiện
trong status không tự là bằng chứng đã mở flow. **Không chạy b trước khi
A kết thúc** và có hồ sơ hoàn tất theo đề; phiên rà không khởi chạy b.

### Giới hạn kết luận và dấu vết kiểm

Chưa kiểm exit gốc/finished/kernel sau flow A, DRC routing/antenna signoff
cuối toàn flow, KLayout/LVS/GDS cuối hoặc Magic ngoài macro; chưa chấm
toàn bộ prediction a (bao gồm diode/buffer và các kiểm cuối), chưa rà
kết quả b. Chưa tự trích ODB, chạy STA hay chứng minh formal equivalence.
R3 về đường input A còn chờ bổ sung. Dữ liệu stage 53 cho thấy điện vẫn
còn lỗi ngoài ngoại lệ; **không có kết luận đạt flow A/T042/Level 2**.

Các hash ghi nhận để phân biệt đúng phiên bản mã/evidence đã rà:

```text
collect_t042.py: c24dede7f091cd362845a2955505a59122852c0af56eff3f2ce8613954d49c8c
trace_t042_targets.py: 8c7775139487d01ab03c3150ff093d8294d150aa14ac809b69ad982f69d9414d
query_t042_inputs.tcl: 970cce00eacc68255fc5bb45d621f680fdf6f5d5c30e74355d4b7d996eedce80
baseline/target-trace-selfcheck.json: 081d2239efddf0eda76f4342ac4e79e3ed1596793d99de317c3b0d7f55035664
attempt-a/target-trace.json: cfd299fad58186d1b949b6dda8090170e7818c48134027fd0047777f799d52c3
baseline/violations.csv: 18ccac67694473c13f334fb4dc74df6b5e59dac7d9a5c9bff8ab9eef14e3a20e
attempt-a/violations.csv: d87dab98874bc3be4cf259b8fe2ec434ff4e4ff6a3f7af422e783ee73f55039e
A stage53/state_out.json: 4084a6d9a7d3da13ca8a88b4e598042e040be1f0196bcc2e301c3b31c59b17c2
```

Lệnh kiểm là các khối Python chuẩn inline chỉ đọc netlist/LEF/DEF,
report/JSON/CSV/SDC và hash, cộng git show/status; không import/chạy mã
phân tích của người làm. Một assert của lệnh rà ban đầu đã gõ nhầm tổng
hàng A thành 6.010 nên dừng; đã bỏ số gõ tay, đếm lại độc lập và nhận đúng
**5.760 = số hàng CSV = số khóa report khác nhau**. Không có lỗi dữ liệu
nguồn từ lần dừng này. Không tạo script kiểm ngoài file được phép.

Đã giữ nguyên 20.595 byte đầu, gồm phần rà trước và phản hồi người làm,
SHA-256 `42c161cc87b06c556df3af565f89b8597ba81f7175bdd3dc31c9b33a4eb4089a`.
Chỉ append phần bổ sung này; không ghi vào file đang chạy, NOTES,
EXPERIMENTS, mã/config hay hồ sơ attempt. Không commit/push.

## Phản hồi R3 — 2026-11-15T12:01:23.798900+00:00

Nhận R3. Đã thêm `query_t042.py` và wrapper `query_t042_full.tcl`, dùng đúng netlist, liberty, SPEF và SDC trong log STA A để truy riêng resetn, mọi input và input macro ở đủ chín góc. Tất cả query chỉ đọc, mount work/PDK read-only; hoàn tất/exit0, mỗi report có marker riêng. Bằng chứng: `SoC/reports/m6-l2/soc-T042/attempt-a/input-queries/`, có summary, invocation, bản source dùng và SHA. Hold input nhỏ nhất +3,106101274 ns tại max_ss; hold vào macro nhỏ nhất +0,156174183 ns tại max_ff. Đây là số A, không lấy ba query T040 thay thế.

Collector đã yêu cầu summary đúng run, đúng tích chín góc, kiểm marker/exit/hash source truy vấn và kiểm slack các tập con không nhỏ hơn worst hold toàn thiết kế (dung sai theo chữ số report). Collector cũng ghi riêng nội dung deferred errors, không cho qua dòng lỗi chưa phân loại để sau này kết luận đạt theo ngoại lệ. Chưa gọi A đạt toàn flow khi KLayout/LVS còn chạy. Phần đã rà trước vẫn giữ nguyên; thay đổi collector sau hash c24d... sẽ cần bên rà kiểm lại khi rà kết quả cuối.
