# T051 — Dự đoán trước đăng ký

Vai làm: codexA. Các dự đoán ứng viên: **CHƯA KIỂM**; B0 offline được ghi riêng,
chưa đăng ký commit, chưa tag. Đây là giả thuyết khóa trước chạy, không phải kết quả hay cho phép mở full.
Nguồn quyết định: `AI/T051-DE.md` mục 3–8; ngưỡng máy đọc trong `gates.json`
lấy nguyên hợp đồng `bash AI/run_t051_sangloc_all.sh --contract`.

Nền lịch sử T042-d: 351 slew / 284 cap tại max_ss ngoài đúng 208 tên ngoại lệ slew;
324 root, 620 chân; nhóm dài/ngắn/macro/clock 250/19/51/4 mang
296/229, 54/0, 0/51, 1/4. B0 T051 dựng lại từ nguồn và replay, đối chiếu
nguồn T050. Nền bank5 mới, mọi số ứng viên, phút/tag và RAM đỉnh ứng viên
hiện **null — CHƯA KIỂM**; snapshot quota B0 ghi riêng trong `B0/preflight.json`.

| Phép đo | Khoảng dự đoán trước chạy | Cổng bất biến | Số đo / chấm dự đoán |
|---|---|---|---|
| QS stub | 15–25 µm; Cmacro 0,006–0,012 pF | ≤25 µm, ≤0,010 pF; macro limit 0,02756 | null / CHƯA KIỂM |
| QS sau buf_2 | C 0,035–0,055 pF; slew 0,20–0,60 ns | C≤min(0,12;0,8×limit thực), slew SS≤0,60 | null / CHƯA KIỂM |
| QU từng đoạn | 550–670 µm; C≈0,100697/0,109748; slew 0,35–0,60 | ≤680 µm; cùng cổng C/slew | null / CHƯA KIỂM |
| QC từng đoạn | ≤550 µm; C 0,095–0,125; slew 0,40–0,60 | cùng cổng C/slew; đủ bank5 | null / CHƯA KIỂM |
| C600/G40 TT | setup 12–14; hold 0,15–0,26; rise latency 2,8–3,2; rise skew 0,50–0,65 ns | setup≥12; hold≥0,150; latency≤min(3,197331;nền+0,50) | null / CHƯA KIỂM |
| C600/G40 SS/FF | Δlatency −0,20..+0,40; Δskew −0,05..+0,05 ns | 3 PVT setup≥4/hold≥0,020; nom_ff hold≥0,035; SS resetn hold≥0,30 | null / CHƯA KIỂM |
| Clock cả hai cạnh | QC Δlatency −0,10..+0,30 ns | SS≤min(7;nền+0,50); mọi góc/cạnh Δlatency≤0,50; Δskew≤0,05 | null / CHƯA KIỂM |
| QS toàn chip | 351/283 S/C nếu chỉ mẫu sạch | 0 bộ V mới; 9 góc setup≥4/hold≥0,020 | null / CHƯA KIỂM |
| QU toàn chip | 338/283 S/C nếu chỉ mẫu sạch | như QS | null / CHƯA KIỂM |
| QC toàn chip | 350/283 S/C nếu chỉ mẫu sạch | như QS, clock so nền RCX đúng góc | null / CHƯA KIỂM |
| Mỗi mẫu sau route | antenna/DRT DRC/open/V mới 0/0/0/0 | tất cả bằng 0, kể cả cell/diode/net kề mới | null / CHƯA KIỂM |
| G40 phần dư/cận/sai số/xác suất | null, chưa có hiệu chuẩn | H7 giảm≥150/150; H9 cận trên≤60/60; 0 UNKNOWN/0 lỗi mới | null / CHƯA KIỂM |

Đơn vị: pF, ns, µm; C gồm dây+pin+diode; limit thực=min(SDC,Liberty).
Skew=max−min latency lá, tách clock/PVT/RC/cạnh, so cùng nền bất biến.
WS lấy nhỏ nhất có dấu, không lấy WNS bị chặn về 0. Không dùng SS/FF kế thừa.
ĐÚNG/SAI theo khoảng dự đoán và PASS/FAIL theo cổng là hai kết luận riêng.

Plan có đúng bảy phase. Dry chỉ probe d36/d42 trên scratch, không trả state ứng viên.
BASE đọc d36/d39 GRT danh định ba PVT và d42/d52 RCX chín góc, không ghi DB nguồn.
C600 từ d29, CTS600, insertion tắt. QS/QU/QC độc lập d36 CTS1000, mỗi mẫu đúng
một buffer tương ứng buf_2/clkbuf_8/clkbuf_8. G40 lấy `C600:checkpoint36`
chỉ sau C600 PASS; ordinal và net CTS600 được đo, không đoán đường dẫn/tên.

Thuật toán khóa tại `insert_t051.py`, hàm top-level `map_by_functional_sinks`,
SHA256 trong plan. Dùng toàn bộ neo T050; dữ liệu theo driver chức năng,
clock theo sink và tổ tiên buffer không đảo. Site xét bbox master/hướng/row/grid,
mọi cell đã đặt, tap/decap, blockage, halo macro; tie theo khoảng cách/y/x/hướng.
Không đổi sang buf_1 khi thiếu site. Nhánh chia theo tải đang có kể cả diode,
trung vị trục dài nhất, thêm tầng khi đường proxy dài; không coi proxy là RCX.
Chỉ 16 driver whitelist cùng họ hàm được tăng cỡ; giữ wire1977/wire3585/hold1936,
thêm buf_4 sau output. Buffer co lại phải khôi phục đủ tập nối trước sửa;
swap phải giữ hàm/pin map. Audit PG thực VPWR/VPB→VPWR, VGND/VNB→VGND.
Hậu kiểm sau38/39/42 giữ master/vị trí/nhánh và thu đủ cell/diode sinh thêm.
Thiếu chứng minh hay phép đo thì dừng CANNOT-VERIFY, không suy sạch.

Tail khóa đúng ID factory lưu trong T047 và config run d, giữ37/38/39 và antenna42
một lần; giữ filler/disconnected/RCX/STA. Không streamout/LVS/Magic.
Đường /out của checkpoint C600 được resolve sang mount nguồn /work theo state đo.
Mọi ghi runtime nằm /out; nguồn /work và /pdk chỉ đọc; không dịch vụ ngoài.

Mô hình dùng cặp GRT/RCX cùng lớp root/master/fanout/nhánh/layer, cận sai số
theo lớp và cộng collateral toàn chip. Lớp không đủ root hiệu chuẩn độc lập,
thiếu tải/diode/net kề/cell mới hoặc chưa có cận sai số: null + CHƯA KIỂM.
Không fit ba mẫu thành độ phủ324. Tái hiện351/284 riêng trước xét H7/H9;
mọi phần dư phải có hành động cụ thể cho full2. Cổng60/60 cần giảm291/224;
về25/25 cần326/259. Ba mẫu chỉ xóa14/3 thì vẫn337/281 nếu không lỗi mới.

Chi phí dự toán, chưa đo: dry10–20, BASE5–10, C6008–15,
QS/QU/QC20–30 mỗi mẫu, G40 8–15 phút cộng mô hình offline.
Trần≤40 phút/tag, tổng đo B0+tag+mô hình≤150 phút; dự toán chung90–150.
RAM đỉnh dự đoán=null — CHƯA KIỂM; runner memory8GiB, startup≥10GiB khả dụng,
C5 MemAvailable<1GiB VÀ SwapUsed>14GiB. Quota dùng snapshot chính chủ do runner kiểm.
0 full, 0 Magic; quỹ chung2 full+1Magic chưa mở. Dừng thì giữ T042-d351/284.

Lỗi/cách xử lý PREP: launcher T050 nhắc file dry/ECO không có; viết entrypoint mới,
không import launcher để tránh tự chạy Docker. Binding/Tcl chưa chạy: kiểm trong
dry do runner quản lý; không thay thiếu số bằng0, không thử công cụ trong PREP.
Chưa kiểm tại PREP: B0/replay/hash đầu vào mới; binding/flow/runtime; site/access;
BASE bank5; CTS600; ba mẫu/G40; DRT/RCX/điện/hold/collateral; mô hình/phần dư;
thời gian/RAM/quota/equivalence thực. Không tự duyệt hay báo đạt10(e).

Kiểm PREP thực tế: bốn module qua AST/compile trong RAM; JSON đọc được;
`bash -n` và shellcheck adapter không báo lỗi; bảy `--print-command` khớp chính
xác argv runner; gates bằng hợp đồng. `check_plan` dùng manifest B0 ảo trong RAM
trỏ nguồn T050 để kiểm schema/ID/neo, không phải B0 thật. Lần fixture đầu thiếu
chặn `local()` của runner nên dừng ở file manifest chưa tồn tại; đã sửa fixture
trong RAM, không tạo manifest sớm. Tại PREP chỉ chín file được ghi; không NOTES,
BAOCAO, RASOAT, collector/replay hay tag. Kiểm này không chứng minh runtime.

Bổ sung trước đăng ký tại B0 (2026-11-22): dựng lại manifest324/620 và
whitelist16+3; đối chiếu kết nối d36/d39 với neo d42 trong
`B0/state-manifests.json`. `_16400_` d36 có hai terminal và không diode.
Replay dùng report thật d/cache/P2 và giữ riêng 15/45 UNKNOWN clock lịch sử,
kèm cả hai tập tên. Parser so d/cache thật, không lấy hiệu một tập với chính nó.
Collector lưu bbox/cạnh pin cell/macro/IO/clk0 trong `B0/endpoints.json`;
mọi nguồn cổng, helper import nội bộ, state/view và Liberty/LEF nằm trong
`input-hashes.json`. Tự kiểm offline không thay dry/binding hoặc rà độc lập.
Không đổi bất kỳ khoảng dự đoán/cổng nào sau B0; không sinh số ứng viên.
