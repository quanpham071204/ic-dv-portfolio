# T044-H3 — rà đề, 2026-11-18

KẾT QUẢ: ĐỦ CÁC ĐẦU MỤC BẮT BUỘC; CHƯA ĐỦ ĐIỀU KIỆN THỰC THI.
Hai chặn binding DB và khởi tạo/cập nhật guide vẫn mở; không coi đề là đã chạy được.
Có thể thử đóng cả hai trong Probe M có tính ngân sách, theo chuỗi cơ chế dưới đây.
Đề có dự đoán số rõ ràng, khác với việc chỉ chép mục tiêu 0 lỗi.
Không thấy yêu cầu sửa các đối tượng bị cấm; API DB công khai không tự nó là ECO nội bộ.
Cần bổ sung chuỗi API cụ thể, đối chứng khởi tạo không đổi thiết kế và quy tắc khóa qua antenna.
Đây là rà kỹ thuật, không phải phê duyệt thực thi của Claude.
Phiên này chỉ đọc/đếm hồ sơ; không OpenLane, Docker, OpenROAD, probe, commit hoặc push.

## 1. Phạm vi, phiên bản và nguồn đã tra

Đã đọc theo thứ tự Quân giao: `AI/AGENTS.md`, `AI/T044-YEUCAU.md`,
`AI/T044-H3-DE.md`, rồi hai đề H1 và bản rà H1. Đọc thêm yêu cầu T043 mục 6,
báo cáo/rà T042–T043, L52–L59, SPEC tiêu chí 10, Tcl antenna T040,
`flow_t040.py`, trích API binary trong `soc-T043/baseline/pinned-api.txt`,
`soc-T042/image-source-excerpts.txt` và hai file D3 mới ở
`SoC/reports/m6-l2/soc-T043-G/`.

Đã đọc bàn nhóm tại `/mnt/d/Hoc/261/AI/_nhom/`; LOCK không có khóa project.
Chỉ thị trực tiếp chỉ cho ghi hai file của phiên này được giữ nguyên; không
ghi NOTES/TASKS/LOCK hay EXPERIMENTS. HEAD cây hiện tại là
`29c67c589a27a0e15c209b10bed37779957362a0`. Ba worktree H1/H2/H3 cùng ở
`d791c9a85c3d9f2bd494635cb919c9f74ee545e1`, đang detached, chưa phải nhánh
thực thi. Không sửa chúng.

| Nguồn | Kết luận được phép rút ra |
|---|---|
| [OpenDB, mục Directory structure/Database API/Python](https://openroad.readthedocs.io/en/latest/main/src/odb/README.html) | `include/odb/db.h` là giao diện công khai, khác biểu diễn nội bộ `src/db`; Python có cơ chế liệt kê binding bằng `dir`. Trang hiện hành không chứng minh binding trong image ghim. |
| [Global Routing, mục global_route](https://openroad.readthedocs.io/en/latest/main/src/grt/README.html) | start incremental bật listener; end incremental route các net đổi; allow_congestion cho xuất kết quả còn congestion. Không bảo đảm khởi tạo router từ ODB42 hay bảo toàn dây. |
| [Detailed Placement](https://openroad.readthedocs.io/en/latest/main/src/dpl/README.html) và `pinned-api.txt` | Có giới hạn displacement và checker placement. Không dùng các cờ/engine mới của trang hiện hành cho binary cũ. |
| `AI/T044-H1-RASOAT-DE.md`, mục 2/F1/F3/F4 | Hồ sơ rà trước dẫn nguồn đúng commit cho setPlacementStatus, cơ chế DPL và nhánh khởi tạo qua repair_antennas; đồng thời đã cảnh báo chưa thử toàn chuỗi. Đây là bằng chứng dẫn lại. |
| Hai JSON chẩn đoán H1 trong worktree H1, đường dẫn ở dưới | Cung cấp giả thuyết lỗi hướng cell và guide cũ/net mới. Đã đọc và băm file, chưa tái đọc ODB hoặc giải mã ELF. |

Đường dẫn JSON thực có trong phiên này là
`/home/quanpham071204/soc-teleport-H1/SoC/reports/m6-l2/soc-T044-H1/drt0218-and-api-audit.json`
và `.../soc-T044-H1-alt/probe1-probe2-diagnosis.json`; chúng chưa có dưới
reports H1 của cây hiện tại. Không dẫn nhầm thành file đã được tích hợp.

Đã thử lấy trực tiếp các file đúng commit
`edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6`: [db.h](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/include/odb/db.h),
[GlobalRouter.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp),
[Opendp.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/dpl/src/Opendp.cpp).
Web trả `Cache miss`, shell urllib lỗi DNS. Vì vậy phiên này **không xác nhận
độc lập nội dung các dòng nguồn ghim** đã được các phiên trước dẫn. Kết luận
về chuỗi mới bên dưới là phương án cần kiểm, không phải hành vi đã đo.

## 2. Đối chiếu yêu cầu bắt buộc

| Yêu cầu T044-YEUCAU | Đánh giá đề H3 |
|---|---|
| 1. Phân loại trước lượt đầu; giả thuyết/dự đoán commit trước started | Có. Phân biệt D3 đã có với STA/site/clock còn phải đo; yêu cầu commit nguồn, manifest, dự đoán và HEAD. Chưa có mốc commit thực thi để xác nhận. |
| 2. Một thay đổi so cha, tag mới dùng một lần | Có công thức M rồi C; tag `soc-T044-H3-1..4`. C replay M từ d42 theo manifest, chỉ một lô và một chuỗi route cuối. Cha điện phải là M đã hoàn tất; full C cần full M hợp lệ. Không ghép ngầm H1/H2. |
| 3. Probe trên snapshot d, cổng trước full, abort/net bảo vệ/DRT | Có; cổng bao gồm vị trí, hướng, master, dây/guide, nguồn, DRC, antenna, RCX/STA. Hai chặn tích hợp chưa đóng nên chưa mở mutation. |
| 4. Hold chín góc; antenna/routing/KLayout 0; LVS; L54/L55 | Có; có truy vấn input/resetn/macro, kiểm hoàn tất, exit/mtime/OOM và Magic đúng GDS. Probe không chạy KLayout/LVS/Magic thì ghi chưa kiểm. |
| 5. Điều cấm T043, không API nội bộ/ECO không công khai | Có danh sách đầy đủ; còn cấm đổi CTS, PDN, halo và đổi image. Cần chứng minh binding/chuỗi dùng thật đúng giao diện đã tra. |
| 6. Tách đã kiểm/chưa kiểm, không nhận đạt khi chưa chạy | Có rõ ở đầu/cuối, không nhận TLEF là RCX hoặc riêng H3 là đạt (e). |
| Worktree, :ro, RAM/slot, flock và Magic | Có đủ chính sách. Nên thi hành bằng slot khóa chung thay vì các phiên tự quan sát máy rảnh. Chưa kiểm lịch container/tài nguyên. |
| 6 probe/2 mỗi hướng, 4 full chung, điều kiện dừng/nộp | Có; không tự giữ hai full cho H3; lượt gãy tính ngân sách; có nội dung EXPERIMENTS giao người tích hợp. |

**Đủ bố cục không đồng nghĩa đủ hồ sơ để chạy.** Đặc biệt C chưa có master,
site, nhóm tải chuyển và latency tuyệt đối; chưa đủ để phê duyệt can thiệp C.
M có cơ sở hình học/điện tốt hơn nhưng vẫn thiếu binding và guide.

## 3. Số nền và dự đoán có thể chấm

Đã đếm lại 4.536 hàng `soc-T042/attempt-d/violations.csv`. Bảng chín góc
của đề khớp; slew miễn theo cột ngoại lệ/tập tên, cap không miễn. Hợp nhóm
clock là bốn net, không phải năm net. D3 có 51 dòng, nối đủ pin/net/actual
với 51 cap macro ở max/SS. Dữ liệu D3 hiện đã tồn tại; không giữ nhận xét
“chưa có D3” của bản rà H1 cũ làm sự thật hiện tại.

| Góc | Nền slew/cap | Macro cap | Clock slew/cap | Dự đoán M slew/cap | Dự đoán M+C slew/cap |
|---|---:|---:|---:|---:|---:|
| nom/TT | 2/228 | 45 | 0/3 | 2/183 | 2/180 |
| nom/SS | 247/229 | 45 | 1/3 | 247/184 | 246/181 |
| nom/FF | 0/226 | 45 | 0/3 | 0/181 | 0/178 |
| min/TT | 0/116 | 26 | 0/3 | 0/90 | 0/87 |
| min/SS | 174/118 | 26 | 0/3 | 174/92 | 174/89 |
| min/FF | 0/114 | 26 | 0/3 | 0/88 | 0/85 |
| max/TT | 10/283 | 51 | 0/4 | 10/232 | 10/228 |
| max/SS | 351/284 | 51 | 1/4 | 351/233 | 350/229 |
| max/FF | 0/282 | 50 | 0/4 | 0/232 | 0/228 |

Hai cột dự đoán là phép trừ nhóm đích, có điều kiện không phát sinh lỗi
mới; đề dùng làm chặn trên. Đó chưa phải STA sau can thiệp. Ngay trường
hợp lý tưởng M+C vẫn còn 350 slew/229 cap tại max/SS, nên riêng H3 chưa
giải quyết toàn chip.

Đề còn dự đoán: M thêm đúng 51 instance/net, buffer 9.304→9.355; tải mỗi
macro sau RCX ≤0,010 pF và 0 cap qua chín góc; C thêm 1–8 buffer, bốn
output clock ≤0,190 pF, clk0 ≤0,700 ns, thay đổi root edge ≤0,020 ns và
latency sink ≤0,100 ns; setupmin ≥4,0 ns, holdmin ≥0,010 ns; diode sau
antenna 2.499–2.550. Có thêm chặn không xuất hiện tên chân lỗi mới và
worst slew/cap không vượt nền. **Có dự đoán số thật, có thể bác bỏ**;
không phải toàn bộ chỉ là mục tiêu 0. Tuy nhiên bảng C cần bổ sung trị
tuyệt đối từng góc trước chạy, và dự đoán phải commit cùng nguồn trước
started. Phiên này không đăng ký/commit thay người thực hiện.

D3 screening 0,003286–0,003728 pF thấp hơn 0,027560 pF hỗ trợ giả thuyết
M, nhưng không phải cận trên RCX/coupling. Tọa độ 51 hộp không chồng nhau
chưa chứng minh pin access/DRC sau insertion. Không suy có site là có route.

## 4. Hai chặn và một probe cơ chế có thể đóng chúng

### B1 — Binding chèn cell, nối chân, tọa độ và STA

Header C++ công khai không đủ để viết sẵn tên lệnh Tcl/Python rồi nhận nó
chạy trong image. Đầu tiên, trong phiên thực thi được giao, chỉ đọc
`help`/`dir`/chữ ký từ binary ghim: create instance/net, tìm ITerm,
connect/disconnect, orient/location/status và nguồn. Chỉ chọn **một**
ngôn ngữ/binding đã xác nhận; không bịa `insert_buffer -location`.

Phương án phù hợp listener là mutation bằng binding Tcl OpenDB trong cùng
tiến trình OpenROAD đang giữ router/STA. Nếu chỉ có Python binding thì
phải chứng minh cách giữ cùng router và context STA; không tự làm Python
ghi ODB rồi khởi động Tcl mới và tưởng listener còn nhớ các thay đổi.
Thiếu cách công khai để đồng bộ DB với STA thì giữ B1 mở, không gọi API
network/ECO nội bộ để lấp chỗ trống.

Trong **Probe M**, lần chèn thật đầu tiên kiểm A/X/power và tọa độ theo
manifest, sau đó hoàn tất cùng lô 51 cell, không thêm một route trung
gian. Với cell có hướng gương, kiểm lại bbox/pin đã biến đổi trong DB;
phân biệt setLocation (bbox) và setOrigin, thứ tự orient/tọa độ. Sau ghi
và đọc lại ứng viên, kiểm 51 net ngắn đúng macro→A, X→net cũ, một driver,
không vòng/đứt tải và STA nhận đúng 51 cell/net mới với Liberty liên kết.
Thiếu annotation hoặc topology khác là FAIL trước DRT.

Liệt kê binding không sửa thiết kế không tính probe. **Mọi thử chèn/đặt
trên bản sao ODB42, kể cả “smoke test” hoặc thất bại cell đầu, đều tính
một probe H3**. Không thêm lượt chèn thử miễn phí trước Probe M.

### B2 — Khởi tạo router từ ODB42, guide cho net mới và dây ngoài target

Ứng viên đáng kiểm là P2 của bản H1-alt, chưa phải lời giải đã chứng minh:

1. Nạp d42 vào tiến trình mới; nạp cấu hình route/SDC/Liberty như nền,
   audit canonical cell, kết nối, dây/via và guide toàn block; xác nhận
   antenna trên dây chi tiết là 0/0. Lưu từng trạng thái placement gốc.
2. Tạm chuyển đúng cell cũ PLACED sang FIRM; macro/FIRM/LOCKED cũ giữ
   nguyên. Gọi công khai `repair_antennas <diode-master> -iterations 1
   -ratio_margin 0` **đúng một lần** làm ứng viên khởi tạo FastRoute.
   Đòi 0 diode mới, không cell/net/nguồn/dây/guide nào đổi ngoài cờ khóa
   tạm đã khai. Nếu không phải no-op vật lý thì dừng ngay. Không gọi
   trọn script T040 để khởi tạo: script bỏ repair khi antenna đã sạch.
3. `global_route -start_incremental -allow_congestion` **trước** mọi
   create/connect/disconnect/move của lô M; chèn theo binding B1 trong
   cùng tiến trình, khóa cell mới tại vị trí manifest; audit placement,
   nguồn, neo. Đóng bằng `global_route -end_incremental
   -allow_congestion -verbose`; không nạp toàn bộ guide bằng read_guides
   và không GRT toàn chip. Lưu congestion thật.
4. Đòi mọi net target bị đổi kết nối đã bỏ dây chi tiết cũ, có guide
   liên thông tới đúng chân mới; net đa chân mới không thiếu guide.
   Có ít nhất một rectangle guide chưa đủ chứng minh nối được thiết kế.
   So hình học chuẩn hóa của **mọi** wire/via/guide ngoài target: 0 đổi,
   gồm toàn bộ clock trong M. Có collateral là FAIL, không chỉ ghi số.
5. Chỉ khi audit trước DRT qua mới chạy một DRT chính → block antenna
   T040 ≤4 vòng/margin 0 → audit lại → RCX mới/STA chín góc. Kiểm DRT
   hoàn tất, DRC 0, disconnected pins 0, antenna 0/0 và các chặn số.

Cần tra lại đúng nhánh source/binary P2 trước lần chạy được giao. Không
dùng `initFastRoute`, `loadGuidesFromDB`, `updateDirtyNets` hoặc truy cập
`routes_` như lệnh can thiệp trực tiếp; đây chỉ là tên hàm để hiểu nguồn.
Nếu P2 không giữ guide/dây thì không tự chuyển sang read_guides hay
set_nets_to_route giữa lượt. Không có kết quả thì B2 vẫn mở.

**Bổ sung cần ghi vào đề trước chạy:** khóa placement cell cũ và cell M
phải còn hiệu lực qua mọi lần legalize của antenna; khôi phục từng
instance từ manifest sau antenna cuối rồi audit lại. Không trả đồng loạt
về PLACED. Đếm nguồn riêng: cho thêm chân nguồn cell mới, giữ PDN và chân
nguồn cũ. Phép no-op khởi tạo ở trên cũng phải có audit tức thời, không
chỉ audit sau insertion.

Trần Probe M vẫn một lô insertion, một cập nhật guide, một DRT chính và
tối đa bốn DRT do antenna. Call khởi tạo không được chèn diode/route và
phải được ghi riêng; nó không mở vòng sửa antenna thứ năm. Probe M gãy
thì phần sau “chưa kiểm”. Probe thứ hai có thể dùng sửa đúng một nguyên
nhân chuỗi sau rà lại đề, nhưng khi ấy mất lượt C; không tự thêm probe
để giữ cả M sửa lỗi lẫn C trong ngân sách 2/H3.

## 5. Điều cấm và các giới hạn cần giữ

Không thấy đề yêu cầu sửa RTL/firmware/SPEC/SDC/config mặc định, macro,
floorplan, thư viện hay bỏ checker. Thao tác qua OpenDB công khai để tạo
cell/net/nối chân không tự vi phạm cấm **ECO không công khai**; phải chứng
minh binding thật thuộc API công khai. Không được dùng `_db*`, journal
nội bộ, resizer ECO nội bộ hoặc sửa/nâng binary để làm được việc.

allow_congestion không tự là tắt checker cuối: vẫn bắt buộc lưu overflow,
DRT hoàn tất/DRC 0, antenna và STA/LVS. Không lấy cờ đó làm bằng chứng
route khả thi. Full phải giữ checker gốc và giữ (a)–(d); Magic chỉ được
công nhận trên đúng GDS cuối. Giới hạn TT-only macro, năm rule SRAM của
KLayout và phạm vi Magic ngoài macro phải giữ nguyên.

Nguồn ODB/PDK :ro, container none/never/8g, tối đa hai slot chung, full
qua flock và phân bổ 4 lượt chung vẫn bắt buộc ở phiên thực thi. Không
tự dành hai full cho M/C. Mỗi lượt đã bắt đầu mutation/full đều tính,
kể cả no-op khởi tạo thất bại trong probe hoặc full không tái lập site.
Hai probe thất bại chỉ bác chuỗi đã thử trong ngân sách, chưa chứng minh
bất khả thi vật lý của H3.

## 6. Đã kiểm và chưa kiểm

**Đã kiểm trực tiếp trong phiên này:** đọc các nguồn/hồ sơ nêu trên;
đếm lại bảng chín góc, 51 khóa D3 và bốn net clock; kiểm hash CSV/ODB
nguồn (hash ODB không phải đọc nội dung ODB); đọc Tcl T040 và API đã lưu;
đọc tài liệu chính thức hiện hành và nêu giới hạn phiên bản; kiểm đường
dẫn JSON H1 và trạng thái worktree. Không thực thi lệnh thiết kế.

**Chưa kiểm:** binding insertion trong binary, đồng bộ STA sau mutation,
nhánh khởi tạo P2 thực tế/guide bảo toàn; legalize/pin access/nguồn/DRT,
antenna/RCX/STA sau chèn; cell/site/latency chi tiết của C; signoff H3;
Magic trên GDS ứng viên; lịch tiêu ngân sách/tài nguyên toàn máy. Chưa
đóng B1/B2, chưa phê duyệt probe/full, chưa kết luận H3 đạt hoặc bất khả thi.

Lỗi tra cứu gặp: nguồn ghim không tải được qua web và DNS shell. Cách
xử lý là dẫn rõ hồ sơ nguồn trước, dùng tài liệu hiện hành cho khái niệm,
giữ hành vi binary ở “chưa kiểm”; không dùng Docker để vượt phạm vi.

| Đầu vào | SHA-256 tự kiểm |
|---|---|
| T044-H3-DE.md | `89723f24b17c20d5623fcc4bc18b595a02439f9af98ee719eda1155a5f5e157e` |
| T044-YEUCAU.md | `d502f78fcc342c0a8cdb45b907aab1edfe279b84d3cccc2165f2160def131b75` |
| D3 CSV | `758a3ca1b4510174271977a4a05e0b0c7bc06a7bd99ef61376e3c3797eabaf8e` |
| violations d | `4f1771ef6a7d55c0ef24a575ee8399d00ea0f9655c3702052ecc859046f4675e` |
| ODB d42 | `0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4` |

Kết quả rà đề: giữ H3 là giả thuyết có cơ sở để thử sau khi bổ sung các
cổng trên; không mở flow từ nhận xét này. Claude quyết định cuối.
