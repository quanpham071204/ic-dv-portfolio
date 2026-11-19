# T045 — rà độc lập đề và dữ liệu đã lưu, 2026-11-19

KẾT QUẢ: **FAIL cho việc cho phép chuyển đề hiện tại sang chuẩn bị thực thi.**
Đề chưa cập nhật cha trước FillInsertion, số nền và ngân sách chỉ ECO 1 theo yêu cầu cuối của Claude.
Đã tìm đúng ODB cha mới ở stage **07**, tồn tại và băm được; sàng lọc DEF/LEF có **90.461 khoảng vừa hình chữ nhật buf_1**.
Đếm độc lập khớp **357 bộ/99 chân**, gồm **214 bộ/74 chân cell cũ** và **143 bộ/25 chân cell mới**; đúng **10 chân mới vi phạm cap**.
Phép kiểm chỉ dùng Python/thao tác đọc trên host; **0 Docker, 0 OpenLane/OpenROAD, 0 ECO, 0 full**.
Chỉ tạo file rà này; không sửa đề, dữ liệu, NOTES/TASKS/LOCK; không commit/push.

## 1. Phạm vi và căn cứ

Đã đọc `AI/AGENTS.md`, toàn bộ `AI/T045-YEUCAU.md` gồm **Cập nhật yêu cầu** cuối file,
toàn bộ `AI/T045-DE.md`, mục 12–15 của `AI/T044-H1-BAOCAO.md`, L60–L62 trong
`SoC/SO-TAY-HOC.md`. Đọc thêm state/log/snapshot/report/SPEF và mã phân tích có liên quan
để kiểm bằng dữ liệu thật, không chỉ tin bảng tổng hợp của người soạn.
Đã đọc README/TASKS/LOCK tại `/mnt/d/Hoc/261/AI/_nhom/`; LOCK trống.
Chỉ thị trực tiếp của Quân giới hạn đầu ra ở file rà này, nên không ghi nhật ký hay khóa nhóm.

Bản rà gắn với HEAD `67f418a851e4a60455631e2187b4b2bf14ee839c`, nhánh
`claude/keen-ptolemy-87e1d3`, và hai hash SHA-256 sau:

| Tài liệu | SHA-256 |
|---|---|
| `AI/T045-DE.md` | `eecb07416475e36f6629844e1e3795d648abdf8e47d42f57399f360192118d23` |
| `AI/T045-YEUCAU.md` | `5e72327a316ef940d255305f9d5a675958812098b6a58bd2922bc82814420b83` |

Số dòng dẫn dưới đây là của đúng bản đề 676 dòng này. Yêu cầu cuối file YEUCAU,
dòng 63–74, thay các quy định gốc về cha và ngân sách. FAIL này là kết quả rà đề;
không kết luận ECO bất khả thi và không đổi trạng thái lịch sử **Probe 2 FAIL do sập cổng**.

## 2. Xác định đúng cha trước FillInsertion và kiểm tính toàn vẹn

Đặt `R = SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/`.
Chuỗi view trong các state đã lưu là:

```text
03-soc-t044h1repair: DRT chính → antenna vòng 1 → restored → write_views
  ...
07-odb-reportdisconnectedpins: xuất soc_top.odb và soc_top.def
09-odb-reportwirelength: chuyển tiếp view stage 07
10-checker-wirelength: chuyển tiếp view stage 07, không có ODB riêng
11-openroad-fillinsertion/state_in.json: đọc đúng view stage 07
```

**Cha chính xác:** `R/07-odb-reportdisconnectedpins/soc_top.odb`.
Không chọn `10-checker-wirelength/soc_top.odb` vì file đó không tồn tại; cũng không chọn
đầu ra stage 11 hoặc 13. Cả `10-checker-wirelength/state_out.json` và
`11-openroad-fillinsertion/state_in.json` trỏ `odb`/`def` vào stage 07;
SDC trỏ `03-soc-t044h1repair/soc_top.sdc`.
Log `11-openroad-fillinsertion/openroad-fillinsertion.log` xác nhận đã đọc đúng ODB stage 07
trong lượt gốc rồi mới chèn **432.618** instance hoàn thiện.

| File dưới R | Byte | SHA-256 tính trực tiếp trong phiên rà |
|---|---:|---|
| `07-odb-reportdisconnectedpins/soc_top.odb` | 73.680.956 | `88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835` |
| `07-odb-reportdisconnectedpins/soc_top.def` | 44.063.334 | `3692926a736e2160ccdc397bb2806bf2c2980a35f1e3f70a4517ed719818d9e1` |
| `03-soc-t044h1repair/soc_top.odb` | 73.680.956 | `88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835` |
| `03-soc-t044h1repair/soc_top.def` | 44.063.334 | `3692926a736e2160ccdc397bb2806bf2c2980a35f1e3f70a4517ed719818d9e1` |
| `03-soc-t044h1repair/restored.odb` | 73.680.842 | `a1e9cb97848689290bed57555412e36a6b4a06336ac8ea02cd040b10ad17e502` |

Đã xác nhận:

- Các file cha mới đọc/băm toàn bộ được; ODB và DEF stage 07 có hash và kích thước
  giống hệt hai view tương ứng stage 03. Không thấy bằng chứng mất/cắt cụt/sai bản sao.
- Hash `restored.odb` khớp chính xác `source_sha256` trong `restored.json.gz` đã lưu.
  Hash `antenna-final.odb` cũng khớp snapshot tương ứng:
  `bc310f25922239ecd9eb1eeb5154ce9f6248b412b7d15e8a454655cb47811851`.
- DEF stage 07 có **118.009 component**, đúng toàn bộ tên instance snapshot restored;
  so đủ master, tọa độ placement và hướng của 118.009 instance: **0 chênh**.
  Ánh xạ hướng DEF N/FS/FN/S sang OpenDB R0/MX/MY/R180; không lẫn `origin` với `location`.
- Snapshot restored có **35.044 net, 9.350 buffer/clkbuf, 2.505 diode**.
  So dictionary instance restored với snapshot final sau filler: không mất instance cha,
  **0 instance cha khác nội dung snapshot**. Điều này cho phép dùng snapshot restored
  cho phân tích thành phần/đồ thị trước filler.

**Giới hạn tính toàn vẹn:** không tìm thấy hash lịch sử riêng của chính
`07-.../soc_top.odb` trong hồ sơ hash đã đối chiếu. Hash `8877…0835` là mốc băm của lần rà này;
hai view trùng hash là kiểm nhất quán bản sao hiện có, chưa phải chứng minh độc lập rằng
chính file stage 07 bất biến từng byte từ ngày chạy. `restored.odb` có hash lịch sử,
nhưng khác view `soc_top.odb` 114 byte; không gọi hai ODB này tương đương nhị phân.
Chưa nạp ODB bằng OpenDB hoặc xác minh mọi wire/guide của stage 07 từ nhị phân.
Kết quả là **đã xác nhận tồn tại, bản sao khớp và các đối chiếu đã lưu nêu trên**;
kiểm nội dung ODB bằng công cụ thiết kế vẫn là tiền kiểm khi được giao thực thi.
Không có căn cứ dựng lại cha bằng flow đầy đủ.

## 3. Sàng lọc hình chữ nhật DEF/LEF: cha mới có khoảng trống

Dùng Python độc lập, không chạy script T045 có tác dụng ghi reports. Parse DEF,
kiểm DBU = **1.000/µm**, tất cả 3.707 đoạn row là `unithd`, bước site **460 DBU**,
chiều cao hàng **2.720 DBU**. Parse SIZE và ORIGIN từ ba LEF PDK ghim dưới
`~/m6-pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/`:

| LEF | SHA-256 đã tính lại |
|---|---|
| `sky130_fd_sc_hd/lef/sky130_fd_sc_hd.lef` | `3a3ea4e9d0973402702764d897659e52fe3d413eb48c306cd811de40a75264fa` |
| `sky130_fd_sc_hd/lef/sky130_ef_sc_hd.lef` | `99e7fec7196b063ef5fdd485802bf4c819561bf71eb94598720eb2635e63c992` |
| `sky130_sram_macros/lef/sky130_sram_2kbyte_1rw1r_32x512_8.lef` | `e35072ac14a991285619477f13c80fd3837e76ef7ed354ae6ab80d9232ce7a2e` |

Mọi component đều có master/placement/hướng được nhận diện; các ORIGIN LEF đã dùng
đều bằng 0, các hướng N/S/FN/FS không hoán đổi rộng/cao. Chiếu bbox mọi component,
kể cả macro/tap/decap, lên từng row có giao phần trong hình chữ nhật; hợp các đoạn chiếm
chỗ rồi lấy phần bù trong đoạn row. Chỉ đếm một khoảng vừa `buf_1` nếu có điểm bắt đầu
trên lưới site của row sao cho chứa đủ **1.380 × 2.720 DBU** (ba site ngang).
Đây là đếm **khoảng**, không phải số cell có thể chèn hợp lệ.

| Đại lượng | Cha mới: stage 07 | Đối chứng sau filler: stage 13 |
|---|---:|---:|
| Component | 118.009 | 550.627 |
| Đoạn row | 3.707 | 3.707 |
| Khoảng trống hình chữ nhật | 95.764 | 0 |
| Tổng chiều rộng trống, cộng trên các row | 1.746.057,420 µm | 0 µm |
| Chiều rộng khoảng lớn nhất | 25,300 µm | 0 µm |
| Khoảng vừa `buf_1` sau căn lưới site | **90.461** | **0** |

Một vị trí ứng viên cụ thể là `ROW_0`, DEF `(6900,10880)`, hướng N, tức
`(6,900; 10,880) µm`. Chỉ nhận đây là vị trí vừa hình chữ nhật trong phép sàng lọc.
DEF cuối stage 13 có SHA-256
`af53199d293ce01f9bba43ed879927714f98e99b881921098c58d994b89eb628`;
phép tính độc lập tái xác nhận kết quả 0 của đề cũ trên **đúng cha cũ**.

**Điểm phải giữ:** cha mới không có master `__fill_*`, nhưng vẫn có **7.414
`sky130_fd_sc_hd__decap_3` cũ**. Không diễn giải “trước filler” thành không còn bất kỳ
decap nào; không cần và không được tự tháo các decap đã tồn tại này.
Filler/decap *sinh sau ECO* là phần hoàn thiện theo cập nhật của Claude, không đưa chúng
vào tập cell cha rồi đòi phải tồn tại trước khi chèn. Chức năng, tap/endcap và các cell
đã có của cha tiếp tục phải được bảo vệ đúng phạm vi.

**Chưa được chứng minh bởi phép sàng lọc:** khả năng legalize; pin access theo shape/lớp;
spacing/padding/well/rail/nguồn; va chạm routing/PDN; vị trí seed và giới hạn dịch chuyển
225 µm quanh từng buffer cần sửa; khả năng đặt mọi master buffer lớn hơn `buf_1`.
Không có các section BLOCKAGES/REGIONS/GROUPS trong hai DEF đã xét, nhưng không suy
rằng mọi ràng buộc trong ODB hoặc cấu hình đều đã được xét. Các khoảng trên toàn chip
chỉ bác chặn toàn cục “không có chỗ chứa hình chữ nhật buf_1”; không bảo đảm ECO chạy được.

## 4. Đếm độc lập 357 bộ lỗi và kiểm lựa chọn 46 net con

### 4.1. Nguồn và phương pháp

Parse độc lập **18** `h1-p2-checks.rpt` của stage 02 và 15, đủ chín góc mỗi phía.
Kiểm marker `H1_P2_CHECKS_COMPLETE`, tính duy nhất `(check,pin)`, số Decimal hữu hạn,
quan hệ actual/limit với MET/VIOLATED và ánh xạ tên chân vào snapshot. Chỉ loại slew
bằng đúng tập **208 tên** trong `soc-T043/baseline/exceptions.json`; cap không loại.
Chuẩn hóa escape theo map đầy đủ, kiểm không trùng tên sau chuẩn hóa.
Phân cell cũ/mới từ snapshot d42 và final, không suy từ tiền tố instance.
Tập mới tính trực tiếp khớp toàn bộ danh sách trong
`soc-T044-H1/offline-probe2/electrical-audit.json` và `soc-T045/new-violation-trace.json`.

| Phép đếm lịch sử d42 → Probe 2 cuối | Kết quả |
|---|---:|
| Bộ `(corner,check,pin)` trước / sau | 2.664 / 2.563 |
| Giữ / hết / mới | 2.206 / 458 / **357** |
| Bộ mới slew / cap | 238 / 119 |
| Cell cũ: bộ / tên chân | **214 / 74** |
| Cell mới: bộ / tên chân | **143 / 25** |
| Hợp tên chân mới | **99**, hai lớp cũ/mới rời nhau |

Tổng giảm 101 nhưng tập sau không là tập con. Max/FF cap cùng tổng 282 ở hai phía
vẫn có **13 bộ mới**. Các số này là kết quả **sau filler lịch sử**, hợp lệ để truy nguyên
Probe 2 và làm fixture; chưa phải V0 đo trên cha mới trước filler.

### 4.2. Đúng 25 chân cell mới, chỉ 10 chân có cap

| Lớp chân mới | Tên chân duy nhất | Bộ slew mới | Bộ cap mới |
|---|---:|---:|---:|
| A của buffer/clkbuf | 13 | 33 | 0 |
| X của buffer/clkbuf | 11 | 32 | 75 |
| `ANTENNA_2505/DIODE` | 1 | 3 | 0 |
| Tổng | **25** | **68** | **75** |

Danh sách và số góc vi phạm cap của 11 đầu ra X:

| Chân | Số bộ cap mới |
|---|---:|
| `fanout53/X` | 9 |
| `fanout57/X` | 9 |
| `fanout58/X` | 9 |
| `fanout59/X` | 6 |
| `fanout65/X` | **0** |
| `fanout66/X` | 9 |
| `fanout78/X` | 6 |
| `fanout80/X` | 3 |
| `fanout87/X` | 9 |
| `fanout90/X` | 9 |
| `fanout92/X` | 6 |

13 chân A còn lại là `fanout100/A`, `fanout107/A`, `fanout42/A`, `fanout55/A`,
`fanout56/A`, `fanout77/A`, `fanout78/A`, `fanout80/A`, `fanout86/A`, `fanout90/A`,
`fanout91/A`, `fanout95/A`, `max_cap102/A`. Cùng diode và 11 chân X, đây là đủ 25 tên.
Cả 25 có slew mới ở ít nhất một góc; tập cap 10 tên nằm trong tập 25 này.
Do đó cách sửa diễn giải trong đề mục 3.1 là **đúng dữ liệu**. Câu gốc YEUCAU
“25 chân là buffer mới tự vi phạm cap” không đúng nghĩa đen: có một diode và chỉ 10 chân cap.

Ví dụ `fanout57/X`: actual/limit cap max/SS là
`0.25458803772926331 / 0.20000000298023224 pF`, ở **`net10857`**.
Đã đọc lại SPEF max: điện dung net `0.247322 pF` đã vượt limit 0,2 pF,
chưa cộng cap chân Liberty (`PIN_CAP NONE`). Fanout thấp không đủ bảo đảm tải nhỏ.

### 4.3. Đếm đúng 74 chân cell cũ và bốn lớp rời nhau

Phân lớp từ net gắn với chân, terminal và hash wire trong snapshot d42/final,
theo thứ tự ưu tiên trong bảng để tránh đếm trùng:

| Lớp | Chân | Bộ mới | Phân bố |
|---|---:|---:|---|
| Đổi sang net khác | 54 | 162 | 162 slew |
| Giữ net, terminal đổi | 4 | 15 | 15 cap |
| Giữ net/terminal, wire đổi | 1 | 3 | 3 cap |
| Giữ net/terminal/wire | 15 | 34 | 8 slew + 26 cap |
| Tổng | **74** | **214** | **170 slew + 44 cap** |

Bốn tên lớp terminal đổi là `_37241_/X`, `_37253_/X`, `_37259_/X`, `wire430/X`.
Tên lớp chỉ đổi wire là `wire4744/X`.
15 tên giữ topology/wire gồm `ANTENNA_698/DIODE`, `wire3444/X`, `wire3485/X`,
`wire35/X`, `wire4869/X`, `wire4878/X`, `wire4884/X`, `wire5209/A`, `wire5285/X`,
`wire611/X` và năm chân macro:

```text
g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/din0[27]
g_cpu_sram.u_cpu_ram.g_bank[6].u_macro/din0[10]
g_tensor_sram.u_tensor_ram.g_bank[6].u_macro/din0[11]
g_tensor_sram.u_tensor_ram.g_bank[6].u_macro/din0[14]
g_tensor_sram.u_tensor_ram.g_bank[6].u_macro/din0[20]
```

Đọc lại và băm **sáu SPEF** stage 01/14, đủ nom/min/max; các cap net trích độc lập
khớp `spef-trace.json` (31 net trước, 42 net sau mỗi RC), sáu hash cũng khớp.
**34/34 bộ trên 15 chân lớp cuối** có cap SPEF thay đổi. Ví dụ net3485 max
`0.190543 → 0.204629 pF`; không đổi terminal/hash wire không có nghĩa cap không đổi.
Chưa chứng minh riêng đóng góp coupling hoặc từng đoạn dây; không chấp nhận diễn giải
“74 chân đều được nối lại”.

### 4.4. Một can thiệp selector có căn cứ

Kiểm trên **snapshot restored trước filler**: 269 root H1 + đúng **46 net
`net10849`…`net10894`** = **315 net**, 315 instance driver; giao driver–load là **46**.
Mỗi net có đúng một driver; lần ngược X→A của buffer/clkbuf trên 46 net con đều tới
một root trong 269 root, không vòng. Cả 10 chân cap mới/75 bộ cap nằm trên 46 net con.
Không cần thay số 315 khi đổi từ cha sau filler sang cha trước filler.

Mục 4 của đề chọn **chỉ đổi selector**, giữ margin 40/40, length 0, displacement 225,
placement parasitics, seed 42/64 và số repair: phù hợp yêu cầu một biến mỗi lượt.
Việc đổi cha là chỉ thị mới, cần ghi tách khỏi can thiệp selector. Không được thêm resize
cell cũ, tăng margin hoặc đổi ký sinh sửa trong cùng lượt. Các buffer/diode Probe 2
đều trở thành cell cũ của T045. Phép kiểm trên đây xác nhận thành phần và đường về root;
chưa thay audit neo/parity/khóa và khả năng resizer chèn tầng khi driver cũ bị khóa.

## 5. Những chỗ đề còn dùng cha/số nền cũ phải đổi

Không yêu cầu xóa kết quả lịch sử đúng; cần tách nhãn **Probe 2 sau filler lịch sử**
với **cha T045 trước filler** và không dùng số cũ làm oracle của cha mới.

| Vị trí trong `AI/T045-DE.md` | Nội dung cần sửa |
|---|---|
| Dòng 1, 25; mục 8, dòng 526–567 | Bỏ ngân sách mặc định hai vòng; hiện chỉ cấp ECO 1. Mọi ECO 2 cần duyệt mới và điều kiện co tập/không lỗi mới trên cell cũ. |
| Dòng 5–9; mục 1 dòng 27–50; tiêu đề mục 2 dòng 53 | Đổi “cha ODB cuối” thành view stage 07 tại đầu ra Checker.WireLength. V0 phải là kết quả RCX/STA mới của view này; 357 bộ kế thừa hiện chỉ là số lịch sử đã phân tích. |
| Mục 2.1, dòng 60–78 | Hai ODB stage 13 không còn là cha. Ghi đường dẫn/hash stage 07, DEF/SDC tương ứng và giới hạn hash lịch sử ở mục 2 của bản rà. Các hash stage 13 chỉ giữ làm truy vết lịch sử. |
| Mục 2.2, dòng 92–123 | Bảng chín góc, 296/285, setupmin 4,585189…/holdmin 0,030370… và tập 2.563 phải gắn nhãn sau filler. Cha trước filler **chưa đo điện**. Đổi count instance cha từ 550.627 sang 118.009; 35.044 net/9.350 buffer/2.505 diode giữ được theo snapshot đã kiểm. |
| Toàn bộ mục 2.3, dòng 125–146; mục 4.1 dòng 270–273 | Chặn “0 site trên cha có filler”, cấm dùng cha trước filler và yêu cầu xin đổi phạm vi đã lỗi thời. Thay bằng sàng lọc cha mới có khoảng trống, giữ rõ giới hạn vật lý; không cấp ngoại lệ tháo cell. |
| Mục 4.2, dòng 277–289 | Gắn phép đếm/forest với restored/cha stage 07 thay snapshot sau filler; xác nhận lại neo/khóa đúng tập 118.009 instance. Không sao chép assert 269/disjoint. |
| Mục 4.3 bước 1, dòng 293–297 | Không bắt RCX/STA cha mới khớp chính xác 54 metric **của cha sau filler** rồi dừng vì khác. Đo baseline mới, ghi chênh lệch thật với số lịch sử; baseline tái lập trên cùng view mới vẫn cần kiểm nhất quán. |
| Mục 4.3 bước 7, dòng 315–318; mục 5.1 dòng 329–353 | Ghi tường minh chuỗi kết thúc bằng **FillInsertion chuẩn**, rồi audit/RCX/STA trên view hoàn thiện. Định danh cell cha chức năng/tap/endcap và cell vật lý đã có; filler/decap mới là phần hoàn thiện, không so như cell đã có trong cha. Giữ 7.414 decap cũ; kiểm nguồn/placement/các audit sau filler. |
| Mục 4.3 dòng 320–323 | Không chuẩn bị mặc định ECO 2 từ ODB cuối ECO 1 đã có filler: sẽ tái tạo đúng chặn chỗ đặt cũ. Hiện ECO 2 chưa được cấp; cha và giao thức vòng sau phải nằm trong duyệt mới. |
| Mục 5.2 dòng 391–405, nhất là “cha2.563” dòng 395 | Khoảng dự báo là giả thuyết, phải ghi cha điện chưa đo; không cố định V0 = 2.563. Các count buffer/diode đã đối chiếu trước filler có thể giữ. Không dùng 105 làm trần wire mới. |
| Mục 6 ca 2 dòng 439–440 | Probe 2 tự so 2.563 chỉ là fixture lịch sử. Thêm ca đúng cha mới tự so sau khi có baseline mới; không gọi fixture cũ là kiểm mốc điện cha mới. |
| Mục 6 ca 5 dòng 448–451 | Tách hai fixture: DEF **sau filler** phải cho 0/chặn; DEF **cha mới trước filler** phải có khoảng trống theo sàng lọc. Không bắt cha mới thất bại với expected 0. |
| Mục 10 dòng 632–640, 656–661, 672–676 | Bổ sung kiểm cha mới, chuyển hash/site cũ thành lịch sử; bỏ “giải quyết chặn filler” như việc chưa có quyết định. Cập nhật phần chưa kiểm điện/gate/runner theo cha mới, không tuyên bố đã đo. |

`soc-T045/parent-integrity.json`, `parent-site-screen.json`, script `screen_parent_sites.py`
và các phân tích hiện trỏ stage 13. Không được dùng chúng nguyên trạng làm manifest/
tiền kiểm cha mới. Có thể giữ nguyên làm bằng chứng lịch sử rồi tạo hồ sơ cha mới khi
được giao chuẩn bị; phiên rà này không sửa chúng. `analysis-summary.json`/trace357/SPEF
cũng phải giữ nhãn lịch sử, không tự đổi chúng thành RCX/STA của stage 07.

## 6. Đối chiếu từng yêu cầu bắt buộc

“Có trong đề” dưới đây chỉ chấm quy định viết ra; không đồng nghĩa mã T045 đã được thử.

| YEUCAU | Đối chiếu đề / dữ liệu | Kết quả rà |
|---|---|---|
| Gốc 1: câu hỏi co tập theo tên chân/từng góc; đo mới và dự báo rộng | Mục 1, 5.2 có tập `(corner,check,pin)`, retained/removed/added và thừa nhận chưa biết. Phải đổi V0 sang baseline cha mới. | Đạt cách đo; chưa đạt mốc cha. |
| Gốc 2: phân tích 357 bộ trước khi chọn thay đổi | Mục 3 phân đủ 143/25 và 214/74, giải thích cap mới/tải/dây. Đếm độc lập xác nhận; sửa diễn giải “25 cap” là đúng. | **Đạt phân tích dữ liệu lịch sử.** |
| Gốc 2: một thay đổi cô lập | Mục 4 mở duy nhất 46 net con, closure315, giữ tham số; forest đếm lại trên restored khớp. | **Đạt ở mức đề**; chưa chạy cơ chế sửa. |
| Gốc 3: P2.2 cell cũ/terms/ports/guide/PDN/antenna0/DRC0/đủ audit | Mục 5.1 giữ các cổng, stale wire theo từng vòng và nguồn cứng. Phải đổi tập cell cha và cách kiểm filler như cập nhật. | Đạt nguyên tắc; chưa đạt cập nhật cha. |
| Gốc 3: P2.3 timing và không lỗi tên chân mới | Ngưỡng 4,0 ns / 0,010 ns, 0 path âm từng góc, 0 bộ mới kể cả cell vừa sinh, Decimal không tolerance, đúng 208 ngoại lệ slew. | **Đạt quy định**; số nền mới chưa đo. |
| Gốc 3/L61: clock không sập khi khác tập | Mục 5.1 ghi không so được, đủ tập chênh, không biến UNKNOWN thành PASS. Parse độc lập 90 report clock xác nhận 15/45 cặp khác phủ; 30 cặp còn lại có 105 bộ so/56 xấu đi như hồ sơ. | **Đạt cách xử lý**; chưa có gate T045 để chứng nhận thực thi. |
| Gốc 4/L60: không giữ wire ngoài vùng = 0 sau DRT | Mục 5.1 nới đúng sau DRT, trước DRT chính/PDN vẫn cứng, ghi tên/hash/clock. | **Đạt.** |
| Gốc 4/L61: thử mọi gate mới trên dữ liệu đã lưu trước lượt thật | Mục 6 yêu cầu chính gate/collector sắp dùng, report thật Probe 2, expected/actual, hash/exit, ca lỗi dữ liệu và không chỉ AST. Replay E3 đã lưu không được gọi là gate T045. Ca site/mốc cha phải sửa. | Đủ yêu cầu thử; **chưa kiểm gate T045 thật**, không lấy 59/59 fixture cũ thay thế. |
| Gốc 4/L62: supervisor tách phiên, PID, khóa theo container, quota | Mục 7 có setsid/nohup, stdin đóng, PID/PGID/SID/start-time/owner, guard giữ fd khóa thừa kế, heartbeat/C5/cleanup/reconcile và kiểm quota trước start. Ca host giả được yêu cầu trước EDA. | **Đạt thiết kế bằng văn bản**; chưa có mã/đầu ra lifecycle T045 để xác nhận. |
| Gốc 5 và cập nhật 4: ngân sách/điều kiện ECO 2 | Mục 8 còn cấp tối đa hai vòng, cho xét vòng 2 khi điện FAIL/tổng giảm dù thêm bộ mới. Không tương đương “co tập và không mới trên cell cũ; DUYỆT mới”. | **FAIL, lỗi chặn B3.** |
| Gốc 6: điều cấm | Mục 4, 9 giữ cấm RTL/firmware/SPEC/SDC/config mặc định/floorplan/macro, giới hạn thư viện/checker/API nội bộ, dữ liệu lớn/khóa/dòng ghi công. | **Đạt quy định.** |
| Gốc 7: signoff đúng ứng viên đạt (e) | Mục 9 có Magic ngoài macro đúng GDS, KLayout/LVS, swap_used >14 GiB, marker/exit/OOM và soc-test nếu ngoài vật lý. | **Đạt quy định**, chưa chạy signoff. |
| Gốc 8: tài nguyên | Mục 7 có image digest/PDK ghim, WSL, nhánh đúng, overlay0, flock, none/never/8g, nguồn ro, một container; Magic riêng. | **Đạt quy định**, không kiểm trạng thái live. |
| Gốc 9: đầu ra | Mục 9 có reports T045, EXPERIMENTS, BAOCAO/RASOAT; không mặc nhiên kế thừa entry cô lập T044. | **Đạt quy định nộp**; chưa phải hồ sơ thực thi. |
| Cập nhật 1: cha trước FillInsertion, kết thúc bằng FillInsertion | Đề vẫn phủ định cha trước filler. Đúng cha stage07 đã xác định ở bản rà này, nhưng chưa được đưa vào đề. | **FAIL, B1.** |
| Cập nhật 2: tập cell cha, filler/decap mới chỉ hoàn thiện | Đề còn dùng mọi cell của cha stage13 và blocker tháo filler. Cần bảo vệ cell cha mới, giữ decap cũ, kiểm phần mới đúng vai trò. | **FAIL, thuộc B1.** |
| Cập nhật 3: RCX/STA đối chứng cha mới, ghi chênh lệch | Mục 4.3 có đối chứng nhưng vẫn đòi khớp 54 metric cha cuối; mục 2.2/5.2/6 dùng điện cuối làm nền. | **FAIL, B2.** |
| Cập nhật 5: chưa biết hội tụ, ngưỡng 150, dự báo thấp nhất không tới thì báo mua thông tin | Có “chưa biết”, có ngưỡng cùng <150; khoảng max/SS thấp nhất là **180/180**, hoàn toàn chưa chạm ngưỡng. Thiếu câu kết luận trực tiếp về giá trị thông tin. | Cần bổ sung N2; không được trình khoảng này như hứa đạt ngưỡng. |

## 7. Lỗi chặn, lỗi nhẹ và điều kiện rà lại

**B1 — Cha và phạm vi cell chưa cập nhật.** Đề vẫn chọn stage13 sau filler, dùng
550.627 cell và giữ blocker/cấm cha trước filler, trái quyết định cuối của Claude.
Cần dùng đúng stage07/hash ở mục 2, đưa sàng lọc cha mới vào đề, định danh cell cha và
FillInsertion cuối chuỗi. Đây là lỗi đồng bộ đề sau cập nhật, không quy lỗi cho việc
người soạn đã làm đúng theo cha cuối trong yêu cầu gốc.

**B2 — Chưa tách baseline cha mới khỏi số cuối lịch sử.** Không được dùng
296/285, V0=2.563 hay 54 metric cuối sau filler làm kết quả điện cha trước filler.
Đề cần yêu cầu đo RCX ba RC/STA chín góc đối chứng đúng cha stage07 khi được duyệt
thực thi và ghi chênh lệch; xử lý metric/SPEF kế thừa trong state.
State vào FillInsertion còn mang metric từ STA nền d42, nên đọc state này cũng
không tạo ra baseline điện mới. Không thể lấp thiếu phép đo bằng phiên rà chỉ đọc.
Không bắt kết quả đo view mới bằng số view cũ rồi coi mọi delta là hỏng đối chứng.

**B3 — Quyền ECO 2 rộng hơn cập nhật cuối.** Dòng 535–548 cho xét vòng 2 với dữ liệu
hợp lệ, điện FAIL và tổng giảm dù có lỗi mới trên cell cũ. Ví dụ tập giảm từ 2.563
xuống 2.500 nhưng thêm một bộ lỗi trên cell cũ không đáp ứng cập nhật 4.
Phải ghi ngân sách hiện tại **chỉ ECO 1**; ECO 2 chỉ trình xin duyệt mới sau khi
ECO 1 có tập lỗi co lại theo từng tên/góc và không thêm vi phạm trên cell cũ.
Giữ báo cáo quan hệ tập con cùng tổng giảm; không dùng tổng giảm thay co tập.
Giữ cổng P2.3 không lỗi mới trên cả cell cũ và cell mới; không tự mở vòng tiếp hoặc full.

**N1 — Tên net trong văn bản sai dạng tên DB.** Dòng 172, 250 và một số ví dụ viết
`net 10849`/`net 10857` có khoảng trắng; tên thực là **`net10849`/`net10857`**.
Sửa cách ghi và yêu cầu selector tra trúng đủ từng net. Hiện đây là lỗi văn bản vì
chưa có runner T045; nếu chép nguyên tên sai vào selector sẽ thành lỗi chặn thực thi.

**N2 — Nói rõ lượt mua thông tin.** Khoảng dự báo max/SS 180–340 slew và 180–310 cap
có cả hai cận dưới 180 >150. Câu “không bảo đảm dưới 150” chưa nói hết: **ngay kết quả
tốt nhất trong khoảng dự báo cũng chưa đạt ngưỡng**. Cần ghi rõ ECO 1 chủ yếu mua
thông tin về co tập/hội tụ, chưa biết có hội tụ và ngưỡng <150 không phải đạt (e).

**N3 — Fixture/nhãn bằng chứng chưa theo cha mới.** Sửa ca site0/mốc cha ở mục 6,
phân biệt hồ sơ sau filler lịch sử với manifest mới. Chưa có mã gate/runner ở giai đoạn
viết đề không tự nó là lỗi của đề; **sau khi được giao chuẩn bị**, chính mã đó phải
được replay trên dữ liệu thật, rà mã/đầu ra và thử supervisor host trước lượt EDA.
Không cấp PASS thực thi chỉ từ bảng yêu cầu hoặc replay audit E3 cũ.

Để rà lại đề, cần xử lý B1–B3 và đồng bộ các vị trí ở mục 5, bổ sung N1–N3.
Không cần và không được chạy EDA để sửa các mâu thuẫn văn bản trong phiên này.
Việc đưa hash vào chính `AI/T045-DE.md` thuộc bên sửa đề; người rà chỉ ghi hash ở đây
theo giới hạn một file Quân giao.

## 8. Đã kiểm, chưa kiểm và lỗi trong phiên rà

**Đã kiểm trực tiếp:** đọc các tài liệu chỉ định; state chain stage03→07→10→11;
băm toàn bộ ODB/DEF nêu ở mục 2 và ba LEF; khớp hash lịch sử của restored/antenna-final;
118.009 component khớp master/location/orient snapshot; phép sàng lọc hai DEF;
18 report điện/90 report clock; các tập lỗi và lớp cũ/mới; 315 net/315 driver/giao46
và đường về root trên snapshot restored; sáu SPEF/hash và 34 bộ đổi cap khi wire giữ;
đối chiếu từng yêu cầu và rà toàn bộ các chỗ cha/ngân sách trong đề.

Các lệnh dùng `cat`, `sed`, `nl`, `rg`, `ls`, `sha256sum`, `git status/rev-parse/branch`
và `python3 -B` với chương trình truyền qua stdin. Chương trình tự viết chỉ đọc
`Path.open/read_text`, gzip/JSON/report/LEF/DEF/SPEF; tính SHA-256 bằng hashlib,
tập hợp và Decimal trong RAM; kết quả phép tính in ra terminal rồi ghi chọn lọc vào
file rà này. Không chạy các script `analyze_saved_probe2.py`, `trace_saved_spef.py`,
`screen_parent_sites.py` vì chúng sẽ ghi thêm file ngoài phạm vi được giao.

Lệnh băm cha có thể tái lập từ gốc repo:

```bash
sha256sum SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/07-odb-reportdisconnectedpins/soc_top.odb
sha256sum SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/07-odb-reportdisconnectedpins/soc_top.def
```

**Chưa kiểm:** nạp ODB bằng OpenDB, bất biến lịch sử từng byte của riêng stage07 nếu
không có hash cũ độc lập; wire/guide nhị phân so snapshot; RCX/STA baseline cha mới,
delta điện trước/sau filler, mọi số dự báo ECO1; pin access/DPL/DRT/antenna/PDN mới;
gate/collector T045 thực thi; runner/guard/khóa/C5/quota/container live; signoff
KLayout/LVS/Magic hoặc chức năng trên ứng viên T045. Không tái chạy EDA, không bù
khoảng thiếu giám sát lịch sử của Probe 2. Không tuyên bố đạt (a)–(e).

Lỗi thao tác trong phiên: truy vấn `AI/_nhom` không có tại repo, đã tìm đúng bản nhóm
ở `/mnt/d/Hoc/261/AI/_nhom`; file rà chưa tồn tại trước phiên. Helper DEF ban đầu
chỉ nhận dòng bắt đầu `-`, bỏ khoảng thụt đầu dòng nên assert số component thất bại;
đã sửa nhận whitespace và tính lại đủ cả hai DEF. Helper kiểm forest ban đầu dùng
tên `net 10849` có khoảng trắng theo đề, assert thất bại; đã sửa tên DB thật và kiểm
lại đạt315/315/giao46/không vòng. Một helper chẩn đoán có nhánh có thể in thừa nhiều
instance được dừng bằng TERM vào đúng PID Python, sau đó chạy lại bản gọn thành công.
Không sửa dữ liệu nguồn để vượt assert, không coi các lệnh lỗi là phép kiểm đạt.

Trước rà tracked tree sạch; các untracked T042 Magic/T043-G/T044 có sẵn không thuộc
phiên này. Đầu ra duy nhất là `AI/T045-RASOAT-DE.md`; không cập nhật file dùng chung,
không commit. Kết luận hiện tại giữ **FAIL** cho phép chuẩn bị thực thi từ bản đề này.

## 9. Rà chuẩn bị ECO 1 — Codex B, 2026-11-19

KẾT QUẢ: **FAIL — còn hai lỗi chặn E1/E2 trong gói chuẩn bị.**
B1–B3/N1–N3 của đề cũ đã được xử lý ở mức chuẩn bị; điện cha mới vẫn **CHƯA ĐO**.
Manifest trước khi nối bản rà khớp **1.333/1.333 file**, không thiếu file.
Kiểm trong RAM bao phủ **24/25 nhóm regression chính**, manifest **10/10**, C5 **5/5**.
Không chạy lại nhóm collector dùng fixture symlink hoặc lifecycle tạo tiến trình host.
**0 Docker/OpenLane/OpenROAD/ECO/full; không commit; chỉ nối file rà này.**
Kết luận này chưa cho phép gỡ blocker hay khởi chạy `soc-T045-1`.

### 9.1. Mốc rà và bảo toàn bản cũ

Rà diff commit mới nhất `9faf1344984e51fd4c986269b6984a2cbd1e9a5a` so với cha
`31ccf3ab69d52056fc6d984c437f6c2ce4dde014`: 62 file, trên nhánh
`claude/keen-ptolemy-87e1d3`. Đọc toàn bộ `AI/AGENTS.md`, `AI/T045-YEUCAU.md`
kể cả cập nhật cuối của Claude, đề đã sửa, bản rà cũ đến hết mục 8, báo cáo chuẩn bị,
entry, source/config/manifest và các bằng chứng offline liên quan. Trước khi nối,
file rà chỉ có bản cũ, chưa có mục rà chuẩn bị mới hơn.

| Tài liệu trước khi nối | SHA-256 |
|---|---|
| `AI/T045-YEUCAU.md` | `5e72327a316ef940d255305f9d5a675958812098b6a58bd2922bc82814420b83` |
| `AI/T045-DE.md` | `c54f5617aab677fb9229a572c1640953ba6bab19b0690d42906c28d854a99c71` |
| Bản rà cũ, đúng 32.023 byte | `d9e28ff40f314d686bd7e9d29a22597af3ce9d07a498e5ca200d45833ece84ab` |

Bản rà cũ khớp từng byte với blob trong HEAD và được giữ nguyên làm tiền tố.
Đã đọc quy tắc nhóm và LOCK tại `/mnt/d/Hoc/261/AI/_nhom/`; khóa hiện có thuộc
project khác. Theo phạm vi Quân giao, không ghi NOTES/TASKS/LOCK hay file khác.
Tracked tree đầu phiên sạch; các untracked T042 Magic/T043-G/T044 có sẵn được giữ nguyên.

### 9.2. E1 — Đường refresh manifest không nhận đúng file rà được giao

**Lỗi chặn bàn giao sau rà.** `source/manifest_t045.py:9` đặt
`REVIEW='AI/T045-RASOAT.md'`; `allocation.json:18` cũng trỏ bản rà độc lập vào file đó.
Trong khi đó, `manifest_t045.py:28` đưa **`AI/T045-RASOAT-DE.md`** vào danh sách
input cố định. `refresh_review()` ở dòng 59–61 chỉ miễn kiểm hash cũ cho `REVIEW`
và allocation, nên chính thao tác nối bản rà theo yêu cầu Quân sẽ làm refresh thất bại.

Đã gọi **hàm refresh thật**, chỉ mô phỏng hash của file rà-DE sau khi nối trong RAM;
mọi `Path.write_text` bị chặn. Kết quả tái hiện:

```text
AssertionError: ('Frozen T045 input changed', 'AI/T045-RASOAT-DE.md')
```

Trước mô phỏng, toàn bộ 1.333 hash thật đều khớp. Vì vậy đây không phải input cha
bị hỏng: đường refresh đang cho phép nối sai tài liệu. Sau khi nối mục này, manifest
cũ sẽ lệch đúng ở file rà-DE; đó là hệ quả đã dự báo của E1, không phải lý do để
băm lại toàn bộ nguồn một cách tùy tiện. Chuỗi bàn giao trong `AI/chain_t045_eco1.sh`
cũng đọc marker cuối **file rà-DE**, rồi yêu cầu dùng đường refresh của gói ở bước 3;
hai đường này không nối được với nhau bằng mã hiện tại.

Cần thống nhất file rà được điều phối đọc, trường `independent_review.report` và
giao thức append-only của manifest; bảo vệ nguyên tiền tố cũ, giữ hash source/
prediction/input cố định, rồi thêm regression cho **đúng đường file thật**. Bộ 10 ca
manifest hiện có thay `REVIEW` bằng `review.md` trong fixture nên không phát hiện lệch này.
Không khắc phục bằng cách xóa manifest, bỏ assert hoặc chấp nhận mọi hash mới.

### 9.3. E2 — Mất invariant `Preexisting load dont-touch` khi thay graph bằng forest

**Không đáp ứng điều kiện “không assert nào bị gỡ” của lần rà này.**
`soc-T044-H1/source-probe2/audit_t044_h1.py:157` có cổng:

```python
assert not any(insts[n]['dont_touch'] for n in loads), 'Preexisting load dont-touch'
```

Bản T045 thay toàn bộ `graph()` tại `source/audit_t045.py:145–150` bằng lời gọi
`forest()`. `source/selector_t045.py:5–42` giữ kiểm tên, số driver, cascade, parity,
vòng và status, nhưng **không có cổng tương đương kiểm cờ dont_touch của load**.
Kiểm `n['dont_touch']` ở dòng 16 là cờ của **net**, không thay được cờ instance load.

Tái hiện trên snapshot restored thật trong RAM: giữ nguyên mọi trường khác, chỉ
đặt `instances['ANTENNA_1175']['dont_touch']=True` cho một load không thuộc tập
driver. Hàm forest thực trả `passed=True`; assert cũ sẽ chặn chính dữ liệu này.
Đây là thiếu cổng trong bản sao mã mới; file source-probe2 gốc không bị sửa.
Không suy rằng cha hiện tại đã có lỗi dont-touch hoặc ECO chắc chắn thất bại.

Việc thay assert **269 driver/giao rỗng** bằng **315 driver/giao46** là thích nghi
đúng yêu cầu, không tính là lỗi. Invariant kiểm cờ load có trước mutation không
phụ thuộc phép đếm đó và chưa có quyết định miễn. Cần phục hồi kiểm tương đương
trên snapshot cha trước khóa, giữ cờ cũ, và thêm ca mutation nêu trên phải FAIL có tên.
Không tháo dont-touch hoặc hạ cổng để ép resizer chạy.

### 9.4. Đối chiếu từng phát hiện cũ và tính nhất quán của gói

| Điểm rà | Kết quả kiểm lần này |
|---|---|
| B1: cha stage 07, view/hash và filler | Đề mục 2.1/2.3, initial state, parent manifest và runner cùng chọn `07-odb-reportdisconnectedpins/soc_top.odb`. Băm trực tiếp qua vòng kiểm manifest khớp ODB `88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835`, DEF `3692926a736e2160ccdc397bb2806bf2c2980a35f1e3f70a4517ed719818d9e1`. Stage10/state_out và stage11/state_in khớp nhau, cùng trỏ view07. |
| B1: tập cell và hoàn thiện | Snapshot cha 118.009 instance, 35.044 net, 9.350 buffer, 2.505 diode; giữ 7.414 decap cũ. Audit thật trên snapshot restored→sau filler giữ cell cha và nhận 432.618 cell hoàn thiện mới. Flow có assert đúng một FillInsertion trước final audit/RCX/STA. |
| B1/N3: site | Chạy lại chính hàm screening chỉ đọc: stage07 có 118.009 component/3.707 row/95.764 khoảng trống/**90.461 khoảng vừa buf_1**; stage13 có 550.627 component và **0** khoảng. Chỉ là sàng lọc hình chữ nhật, chưa phải DPL/pin access/nguồn. |
| B2: số nền điện | Đề ghi rõ V0 chưa đo, 296/285 và 2.563 bộ chỉ là sau filler lịch sử. `initial_state()` bỏ metrics/SPEF/SDF/lib cũ. `T045Parent` không xuất lại view, kiểm hash cha; baseline RCX/STA đứng trước repair; `T045Repair.prepare_env()` đòi registration fresh PASS và 54 metric không đổi. Registration ghi delta metric/tập lỗi với lịch sử, không ép điện hai view bằng nhau. Đã kiểm mã và fixture, **chưa đo RCX/STA cha07 thật**. |
| B3: ngân sách | Đề mục 8, allocation và authorization cùng 1 ECO/0 full, tag `soc-T045-1`, chưa tiêu lượt; ECO2=false, không tag2/runner vòng2. ECO2 chỉ trình duyệt mới khi strict subset/không lỗi mới cell cũ; full cần duyệt riêng. |
| N1: tên DB và selector | Đúng 269 root + `net10849`…`net10894` =315; forest trên restored thật cho 315 driver/giao46, đủ ánh xạ về root. Thiếu con, parity sai, vòng, đa driver và tên chuẩn hóa trùng đều bị chặn trong các ca đã kiểm. Còn thiếu invariant E2. |
| N2: dự báo | Khoảng max/SS 180–340 slew/180–310 cap có trong đề và prediction.md/JSON. Đã nói rõ cả cận dưới180 cũng chưa <150; chủ yếu mua thông tin, chưa biết hội tụ. Không dùng dự báo dương làm miễn cổng điện. |
| N3/L61: nhãn và fixture | Hồ sơ stage07 tách khỏi dữ liệu stage13 lịch sử; tự so Probe2 chỉ là fixture, không giả baseline cha07. Gate T045 thực được replay trên report thật; chi tiết mục 9.5. |
| Runner/config/tag/entry | Runner và lệnh dự kiến dùng `soc-T045-1`, source/config riêng, initial state cha07. Entry T045 đã có trong EXPERIMENTS và khớp nội dung entry cô lập. Allocation còn chặn rà/DUYỆT/quota. **Chưa nhất quán đường báo cáo/refresh: E1.** |
| Một can thiệp, tham số | So config T045 với config Probe2 chỉ khác `meta.flow` và khai tường minh `DRT_OPT_ITERS=64`; resolved Probe2 vốn là64. Tcl chỉ mở selector315, giữ placement parasitics, margin40/40, length0, displacement225µm, seed42, một repair điện, antenna≤4/DRT≤5. Không thêm resize/move cell cha hoặc đổi macro/clock. |
| Dự báo trong commit trước started | Prediction.md/JSON và nguồn/config/allocation/manifest khớp blob HEAD từng byte. Committer time thật được đọc là `2026-11-19T18:39:28+07:00` (epoch1795088368). Không có started/raw run T045; mã preflight/controller có so committer<started. **Chưa có lượt thật để xác nhận quan hệ thời gian thực tế.** |
| Giữ assert/cổng | Các cổng hình học/nguồn/terms/guide/stale-wire/diode/displacement vẫn có, L60 chỉ quan sát wire sau DRT, không đặt trần105. Thay cổng baseline d42 bằng tự so fresh cha07 là đúng cập nhật. Riêng invariant load dont-touch bị thiếu: **E2**. |

Không phát hiện diff sửa RTL/firmware/SPEC/SDC/config mặc định hoặc source-probe2 gốc
trong commit mới nhất. Không có dòng ghi công trong thông điệp commit đã đọc.
Đã kiểm AST 16 file Python, `bash -n` runner và `git diff --check HEAD^ HEAD`: qua.
`steps-plan.json` vẫn ghi rõ chỉ là kế hoạch host, chưa được OpenLane resolve.

### 9.5. Cổng điện và regression chỉ trong RAM

Đã chạy lại chính parser/comparator/evaluate/audit của T045 trên dữ liệu đã lưu,
không dùng JSON tổng hợp làm oracle duy nhất. Kết quả d42→Probe2:

- 2.664→2.563 bộ; retained2.206, removed458, added357 trên99 tên;
  214 bộ trên74 chân cell cũ và143 bộ trên25 chân cell mới.
- Max/FF cap282→282 vẫn tìm13 bộ mới. Clock45 cặp:15 khác độ phủ được ghi
  “không so sánh được”, đủ tập hai phía và hiệu chênh;30 cặp còn lại có105 bộ so,
  56 quan sát xấu đi. Gate trả FAIL bình thường, không sập vì lệch tập.
- Fixture chỉ lệch phủ clock trả UNKNOWN, không PASS; Probe2 tự so2.563 bộ,
  added0/removed0, không strict subset. Biên4ns/0,010ns và thấp hơn10^-24 qua đủ9 góc.
- Đã thử số không hữu hạn, trùng pin/thiếu góc/marker, snapshot geometry/status/
  khóa/terms/ports/guide/PDN bị sửa trong RAM; baseline registration54 delta;
  từ chối SPEF baseline thay final; authorization còn chặn trước launch.
- Thân `T045FinalSTA.run()` thật được chạy với superclass/ranh giới EDA thay fixture:
  lưu FAIL/15 chênh clock và DATA_ERROR, không mất state vì exception độ phủ.
  Collector thiếu dữ liệu vẫn lưu chẩn đoán/exit1 trong RAM.

Cách chạy: Python `-B` qua stdin, `sys.addaudithook` chặn mở file để ghi, tạo/xóa/
đổi tên thư mục và child process; `Path.write_text/read_text` và thư mục tạm chuyển
sang dictionary trong RAM. Kiểm Tcl dùng trực tiếp libtcl8.6 của host; khóa đường
thư viện sẵn có để không gọi tiến trình dò thư viện. Không import/chạy OpenLane/OpenDB.

**Phạm vi và mã thoát được phân biệt rõ:**

- Lượt harness đầu hoàn tất13 nhóm đầu, rồi exit1 ở assert `collection.json.is_file()`:
  harness đã giữ file trong RAM nhưng thiếu mô phỏng `Path.is_file()`. Đây là lỗi
  harness của bên rà, không phải bằng chứng collector hỏng; không gọi lượt đó PASS.
- Đã bổ sung mô phỏng `is_file`, chạy lại phần bị ảnh hưởng và các assertion còn lại
  bằng AST của hàm test, không sửa nguồn hay assertion sản xuất: **9 nhóm PASS**.
  Trong đó một nhóm marker trùng với phần đã chạy; hai nhóm thân STA cuối và kiểm
  inventory/hash đã hoàn tất. Chạy riêng **3 nhóm Tcl/forest PASS**.
  Hợp các nhóm đã kiểm là **24/25**, không tuyên bố nguyên lệnh regression25/25 exit0.
- Nhóm chưa chạy lại là `actual_collector_saved_STA_missing_final_audit_and_original_failure_preserved`:
  fixture gốc tạo symlink/thư mục thật. Chỉ đọc kết quả đã commit của nhóm đó.
- Chạy cả **10/10 ca manifest** trong filesystem giả lập bằng RAM: qua, không đổi
  allocation thật. Ca bổ sung dùng đúng đường rà-DE phát hiện E1 như mục9.2.
- Inventory T044 trước/sau phần kiểm hoàn tất khớp **1.047 file**;
  **133 input** tiêu thụ được băm lại khớp. File thật không được sửa để vượt assert.

### 9.6. Supervisor, khóa và C5

Đã rà mã: launcher `setsid`, stdin đóng/log riêng/PID; `--status` đối chiếu
PID/start_ticks/boot_id/PGID/SID. Controller lấy flock trước Docker; guardian
`start_new_session=True` và thừa kế **cùng open-file-description** qua `pass_fds`,
không mở khóa độc lập. Owner/active marker được ghi trước launch; inspect kiểm
label/CID; lỗi daemon/owner/stop giữ chặn, không suy lỗi inspect thành container vắng.
Heartbeat, takeover cleanup và reconcile có mã; cleanup chỉ nhắm owner đã đăng ký.

`lifecycle_t045.py:39–43` dùng byte: `swap_used=SwapTotal−SwapFree`,
**`available<1 GiB AND swap_used>14 GiB`**. Chạy hàm `memory()` thật với5 fixture
`/proc/meminfo` trong RAM: thấp RAM/cao swap dừng; RAM đúng1GiB không dừng;
swap đúng14GiB không dừng; RAM thấp nhưng swap mới dùng2GiB không dừng;
RAM2GiB/swap15GiB không dừng. **5/5 qua**, không nhầm swap đã dùng với còn trống.
Magic được đề giữ điều kiện riêng swap_used>14GiB, không chạy trong phiên này.

Đã đọc source và báo cáo lifecycle đã commit **13/13 ca**, manifest regression
đã commit10/10 và hồ sơ blocked-launch. **Không chạy lại lifecycle tạo process/file
host**, không gọi runner launch, Docker daemon hay lệnh container. Do đó tách phiên,
flock/owner/C5/cleanup thật trên Docker vẫn **CHƯA KIỂM** bởi bên rà; chỉ xác nhận
thiết kế mã và bằng chứng host đã lưu, không chứng nhận khả năng sống qua mất máy.

### 9.7. Chưa kiểm và điều kiện rà lại

**Chưa kiểm:** RCX/STA thật cha07, V0/54 delta điện thực; nạp ODB và wire/guide
nhị phân; resolve/import flow/config trong image ghim; init/repair/DPL/GRT/DRT/
antenna/FillInsertion/RCX/STA của ECO1; pin access/nguồn/timing/hold path ứng viên;
quota chính chủ hiện tại; daemon/container/khóa/giám sát/cleanup thật; nhóm collector
symlink và lifecycle nêu trên; started thật và so giờ commit với lượt chạy;
mọi khoảng dự báo, KLayout/LVS/Magic/chức năng trên ứng viên T045. Không có ứng viên
T045 mới, không kết luận đạt(a)–(e), không sửa trạng thái lịch sử Probe2 FAIL.

Điện cha mới chưa đo là nghĩa vụ trước mutation khi được giao chạy EDA, không được
điền bằng số lịch sử trong phiên chỉ đọc này. Các blocker DUYỆT/quota hiện còn bật
là đúng trạng thái chuẩn bị, không phải quyền để bên rà tự gỡ.

Trước khi xét PASS chuẩn bị cần sửa **E1** (đúng file/giao thức refresh append-only)
và **E2** (phục hồi invariant load dont-touch), chạy regression liên quan và rà lại
diff/bằng chứng mới. Giữ nguyên selector315/46 con, tham số, prediction và lịch sử rà;
không hợp thức hóa bằng cách bỏ assert hay băm lại mọi input. Phiên này chỉ nối
`AI/T045-RASOAT-DE.md`, không sửa nguồn, manifest, allocation hoặc file khác; không commit.

T045-FINAL: FAIL


## 10. Rà lại E1 và E2 — Codex B, 2026-11-19

KẾT QUẢ: **PASS trong phạm vi sửa E1/E2 của gói chuẩn bị.** Hai lỗi chặn tại
mục 9 đã được sửa theo **Cập nhật yêu cầu lần 2** của Claude. Kết quả này không
là DUYỆT thực thi ECO 1, không xác nhận điện cha mới hoặc tiêu chí (a)–(e).
Giữ nguyên toàn bộ bản rà cũ, kể cả mục 9 FAIL và marker FAIL phía trên.
**0 Docker/OpenLane/OpenROAD/ECO/full; không commit; chỉ nối file rà này.**

### 10.1. Mốc và phạm vi đã kiểm

Đã đọc `AI/AGENTS.md`, toàn bộ `AI/T045-YEUCAU.md` **kể cả cả hai mục cập nhật
của Claude**, toàn bộ đề và bản rà cũ. Chỉ rà diff commit mới nhất
`503967688f462a07edeb5475a234a30d6a54eb44` so với cha
`2f61f4deea095e8e4b9e893ce8bcd1295398b43f`, nhánh
`claude/keen-ptolemy-87e1d3`: 16 file; lần theo mã manifest, supervisor,
forest/graph/audit và regression liên quan E1/E2. Đã đọc quy tắc nhóm/LOCK;
chỉ thị một file của Quân được ưu tiên, không ghi NOTES/TASKS/LOCK.

| Tài liệu trước khi nối | SHA-256 |
|---|---|
| Yêu cầu T045 | `8d1ef7df827bdc2fc828fffa827b0654e59a914190c544711112c98ca0ed1f3a` |
| Đề T045 | `c54f5617aab677fb9229a572c1640953ba6bab19b0690d42906c28d854a99c71` |
| Bản rà cũ, 48.570 byte | `5eaf638c4978f9bd62dc315036f33cdcd1cbcfdaf55f695ded61528e593e8c7d` |

Bản rà trước nối khớp blob HEAD từng byte; giữ nguyên làm tiền tố. Tracked tree
đầu phiên sạch; untracked T042 Magic/T043-G/T044 có sẵn được giữ nguyên.

### 10.2. E1 — PASS theo chính sách manifest mới

`DECISION_DOCUMENTS` chứa đúng năm tài liệu Claude chỉ định: rà-DE, rà thực thi,
yêu cầu, đề và báo cáo T045. Cả registration lẫn manifest hiện tại đều không đưa
chúng vào `files`. `REVIEW`, `review_path` và `independent_review.report` thống nhất
`AI/T045-RASOAT-DE.md`. `record_invocation()` ghi hash hiện tại của cả năm tài liệu
vào `invocation.json`; controller gọi trước `started.txt` và trước guardian.
Đây là dấu vết lúc chạy, không được dùng làm cổng hash tài liệu.

Đã băm trực tiếp **1.330/1.330 input đóng băng: khớp**. So manifest trước/sau:
**1.317 input giữ nguyên hash**, 12 input đổi liên quan sửa lỗi/kết quả kiểm,
thêm `offline-gates/e1-e2-verification.json`; bỏ đúng bốn tài liệu từng được
đóng băng. Báo cáo BAOCAO vốn chưa có trong manifest cũ và nay cũng nằm ngoài
như chính sách năm tài liệu. Không bỏ input cố định khác hoặc xóa manifest.

Đã chạy **hàm refresh thật trên đúng gốc repo và đầy đủ manifest thật**, với
filesystem phủ trong RAM: giữ nguyên `ROOT`, `REVIEW`, mọi đường tương đối và
hàm băm; chỉ chuyển thao tác ghi sang RAM. Nối kết luận vào chính đường
`AI/T045-RASOAT-DE.md` cho refresh thành công, verifier qua, toàn bộ `files`
không đổi. Không thay tên bằng `review.md` hoặc fixture khác.

Trên cùng đường thực đó, sửa riêng từng input trong RAM đều bị chặn có tên:
source `source/selector_t045.py`, `prediction.md`, `config-soc-T045-1.json`,
nội dung ODB cha `07-odb-reportdisconnectedpins/soc_top.odb`. Đổi trường
`parent_sha256` trong manifest bị chặn bằng `Frozen parent ODB hash changed`.
Bộ regression manifest còn kiểm đổi `parent-stage07.json`, thiếu source,
đã-started/tag đã dùng, ECO2, sai đường rà và gỡ chặn thiếu DUYỆT: đều bị chặn.
Nối/sửa năm tài liệu được chấp nhận đúng chính sách mới; hàm ghi invocation thật
lưu đúng hash hiện tại sau thay đổi, kể cả phần kết luận vừa nối trong RAM.
**Không refresh manifest, allocation hay tạo invocation/started trên đĩa thật.**

### 10.3. E2 — PASS, phục hồi cổng load trước khóa và giữ cờ cũ

`source/selector_t045.py:31–32` đã phục hồi kiểm tương đương
`assert not any(insts[n]['dont_touch'] for n in loads)`, kèm danh sách load lỗi.
`loads` được thu trước khi bỏ qua diode nên không bỏ lọt load diode. Cổng không
gán lại cờ; graph/audit dùng snapshot `before`. Đường parent snapshot gọi graph
trước baseline RCX/STA và trước bước repair khóa cell; audit các mốc sau vẫn
đối chiếu cờ cha và phục hồi như cũ. Không kiểm nhầm cờ net hoặc cờ driver sau khóa.

Đã chạy lại trên snapshot restored thật chỉ đọc: **315 driver, giao driver–load46**.
Xác nhận `ANTENNA_1175` là load ngoài tập driver, chỉ đổi cờ của nó sang True
trong RAM. Cả **forest, graph và audit-init** thực đều FAIL đúng thông báo:

```text
('Preexisting load dont-touch', ['ANTENNA_1175'])
```

Snapshot gốc vẫn có cờ False. Ca khóa hợp lệ và ca gỡ khóa trái phép trong
regression lần lượt qua/bị chặn. Không tháo dont-touch để ép ECO chạy.

### 10.4. Không hạ cổng khác, không đổi can thiệp

Đối chiếu diff và AST các assert: selector chỉ thêm cổng E2; regression chính
chỉ thêm mutation B. Vòng assert hash của preflight được chuyển vào
`verify_frozen()`, vẫn kiểm từng input; refresh chỉ miễn allocation như trước.
Assert fixture nguồn cố định được mở rộng thành so toàn bộ dictionary input
ngoài allocation. **Không phát hiện assert/cổng khác bị bỏ hoặc nới.** Riêng
assert tiền tố/hash của tài liệu được bỏ đúng quyết định mới về E1, không phải
miễn kiểm source/config/prediction/cha. `create()` vẫn chặn ghi đè manifest;
refresh vẫn chặn started/tag/ngân sách/DUYỆT, không tự nhận mọi hash mới.

Đối chiếu từng byte với cha commit: prediction.md/JSON, config, selector/neo/
net Tcl, parent-stage07, initial state, flow, audit vật lý và Tcl parent/repair
không đổi. Giữ **46 net con thuộc315**, margin40/40, length0, displacement225µm,
placement parasitics, seed42/64, cha stage07/hash
`88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835`, chỉ1 ECO/0 full.
Allocation chỉ đổi đường báo cáo; cả ba blocker rà/DUYỆT/quota vẫn nguyên.
Các thay đổi còn lại là tài liệu, manifest và bằng chứng kiểm cho hai lỗi;
không sửa RTL/firmware/SPEC/SDC/config mặc định hay nguồn Probe2 gốc.
Bản kết quả lifecycle đổi nguyên nhân quan sát khi chạy lại, không đổi mã lifecycle;
ca cycle/đa driver/trùng tên vẫn có trong regression chính dù hồ sơ bổ sung đổi
sang năm ca C5. Không tìm thấy thay đổi hành vi ngoài E1/E2 trong diff này.

### 10.5. Regression đã chạy và giới hạn của harness

Dùng Python `-B` qua stdin; `sys.addaudithook` chặn ghi/mkdir/xóa/đổi tên/symlink
thật và tạo child process. Đọc file thật, mọi output/thư mục/symlink fixture nằm
trong dictionary RAM; writer JSON vẫn chạy qua open/replace của lớp phủ RAM.
Tcl chỉ dùng libtcl8.6 của host, không import/chạy OpenLane/OpenDB.

- **Manifest: 18/18 ca**, chạy `main()` thật trong RAM, qua; đủ registration,
  refresh/verifier và invocation writer. Các ca E1 đúng gốc repo ở mục10.2 là
  kiểm bổ sung trên toàn bộ manifest, không chỉ tập input rút gọn của regression.
- **Regression chính: bao phủ đủ26/26 nhóm qua hai lượt**, không tuyên bố một
  lượt nguyên lệnh exit0. Lượt đầu qua22 nhóm đến hết Tcl/forest, rồi dừng trong
  collector do harness chưa mô phỏng `stat()` của symlink RAM. Sau bổ sung,
  chạy lại chính `test_final_sta()` và collector: **3/3 nhóm qua**, lưu FAIL và
  DATA_ERROR đúng, ca thiếu audit cuối giữ lỗi gốc. Kiểm inventory/hash cuối
  thêm **1 nhóm qua**, đủ **1.047 file T044** không đổi và **133 input khớp hash**.
  Lượt bổ sung kết thúc **exit0**, không có sự kiện ghi/process OS bị chặn.
- Replay vẫn tìm357 bộ mới/99 tên, 13 cap mới dù tổng max/FF bằng282; clock
  khác phủ ghi không so sánh được, không sập. Các ca biên timing, dữ liệu lỗi,
  khóa/geometry/terms/guide/PDN và baseline/SPEF giữ cổng như trước.
- AST đủ16 Python, `bash -n` runner và `git diff --check HEAD^ HEAD`: qua.

Lỗi của bên rà: harness ban đầu còn bỏ sót `Path.touch()` và sau đó `Path.stat()`
cho fixture symlink. Audit hook đã chặn lần định ghi của touch; không ghi file
ngoài phạm vi. Đã bổ sung mô phỏng rồi chạy lại phần bị ảnh hưởng, không sửa mã
sản xuất/assert hay dữ liệu để vượt kiểm. Không tính hai lượt harness lỗi là PASS.

### 10.6. Chưa kiểm

Không chạy lại lifecycle13 ca tạo process host hoặc C5 vì mã không đổi và phạm vi
là E1/E2; chỉ đọc diff/bằng chứng đã lưu. Chưa gọi controller/guardian/khóa/Docker
thật, chưa tạo invocation ở lượt thật hoặc kiểm quota hiện tại. Chưa nạp ODB,
resolve flow trong image, đo RCX/STA cha stage07/V0/54 delta điện thực; chưa chạy
init/repair/DPL/GRT/DRT/antenna/FillInsertion/RCX/STA ECO1, signoff hoặc chức năng
ứng viên, chưa kiểm dự báo hay quan hệ committer time với started thật.
Không suy phép kiểm RAM thành PASS EDA hoặc đổi Probe2 FAIL thành PASS.

Đầu ra duy nhất của phiên là phần nối này; không cập nhật file khác, không commit.
PASS này xử lý riêng E1/E2; quyền DUYỆT thực thi và tiền kiểm quota vẫn thuộc
bước điều phối tiếp theo, bên rà không tự gỡ blocker hay khởi chạy ECO.

T045-FINAL: PASS

## Quyết định duyệt ECO 1, Claude, 2026-11-19 (sau commit `7c52475`)

Căn cứ: bản rà chuẩn bị của Codex B kết luận `T045-FINAL: PASS` (nguồn `5039676`); `AI/T045-BAOCAO.md` mục 8
(runner dừng đúng ở hai blocker, 0 ECO tiêu, tag chưa dùng); `supervise_t045.py` `check_authorization` và `preflight`.
Claude đã đọc mục 8.1–8.2 của báo cáo và hai hàm trên; chưa chạy lại regression hay ca tái hiện.

**DUYỆT_ECO1: duyệt đúng một lượt ECO 1 (tag `soc-T045-1`, cha stage 07 `88777821...`), không ECO 2, không flow đầy đủ,
không H2/H3/Magic.** Điều kiện:
- Q1. Xác nhận miễn delta diode: chỉ cho diode antenna được đăng ký trong lượt; delta của mọi buffer sinh ra (seed)
  và trần 225 µm vẫn bắt buộc. Cùng nội dung quyết định B3 của T044, áp dụng riêng cho `soc-T045-1`.
- Q2. Tiêu chí "đủ hạn mức" (Claude đặt vì mã không tự đo được): người điều phối đọc `/status` chính thức của hai tài khoản
  Codex (worker và review) ngay trước khi chạy; `sufficient_remaining=true` khi cả hai còn ít nhất 20% hạn mức cửa sổ 5 giờ
  và hạn mức tuần không bằng 0, và cửa sổ 5 giờ của cả hai còn ít nhất 2 giờ trước khi reset. Giá trị ghi vào
  `runtime/quota.json` phải là số đọc thật; không điền giá trị để vượt cổng. Supervisor tách phiên nên hết hạn mức giữa
  lượt không giết ECO; thu kết quả có thể do tài khoản nào còn hạn mức làm sau.
- Q3. `quota.json` được ghi ngay trước `--launch` (quá 5 phút thì ghi lại). `runtime/` không đưa vào commit.
- Q4. Các cổng, ngưỡng và dự báo của đề giữ nguyên; mọi số sau điểm gãy là CHƯA KIỂM; không dùng lại tag nếu có `started`.
- Q5. Thu kết quả sau khi container dừng: một phiên Codex hoặc người điều phối, theo giao thức đánh giá offline (chạy cổng
  mới trên dữ liệu đã lưu, chấm từng hàng dự báo, nêu khoảng hở giám sát nếu có).

### Sửa Q2 và Q5, Claude, 2026-11-19 (sau khi Quân đề nghị dùng hai tài khoản `agy`)

Phát hiện: số thật trên trang theo dõi hạn mức lúc đó là codexA còn 17% (reset sau 1 giờ 6 phút), codexB còn 71% (reset sau
1 giờ 33 phút). Điều kiện Q2 "cửa sổ còn ít nhất 2 giờ trước khi reset" tôi chép từ mã của gói (`window_remaining_seconds>=7200`)
mà không kiểm ý nghĩa: cửa sổ sắp reset là tin tốt, rủi ro thật là hết hạn mức trước khi reset. Cổng giữ nguyên trong mã
(đổi mã tốn thêm một vòng rà), nên chọn không chờ Codex mà đổi bên thu kết quả.

Q2' (thay thế Q2 cho lượt này): `worker_account` và `review_account` trong `runtime/quota.json` có thể là hai tài khoản Gemini
của `agy` và `agy2`, với điều kiện: (a) số ghi là số đọc thật từ trang hạn mức của đúng tài khoản đó, (b) mỗi tài khoản còn
ít nhất 20% hạn mức cửa sổ 5 giờ và cửa sổ còn ít nhất 7200 giây, (c) `official_source` nêu đúng nguồn đã đọc, kể cả khi là trang
theo dõi của bên thứ ba (không ghi "official" cho thứ không phải của nhà cung cấp), (d) tài khoản ghi là worker thực sự sẽ là bên
thu kết quả. Không dùng nhãn Codex cho số của Gemini hoặc ngược lại.

Q5' (thu kết quả): bên thu kết quả là `agy` (worker) với `agy2` (rà); hạn mức Codex có thể đã reset lúc đó và Claude có quyền
đổi sang Codex nếu `agy` thu không đạt giao thức. Khuyến cáo: giao thức đánh giá offline (E1–E6 của T044, áp dụng tương tự) và
cổng mới phải chạy trên dữ liệu đã lưu trước; mọi điểm không chắc ghi CHƯA KIỂM; Claude đọc báo cáo trước khi coi kết quả hợp lệ.
