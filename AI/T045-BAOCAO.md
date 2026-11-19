# T045 — sửa đề và chuẩn bị ECO 1, 2026-11-19

KẾT QUẢ: **PASS tự kiểm gói chuẩn bị; CHƯA RÀ ĐỘC LẬP, CHƯA CHO CHẠY EDA.**
Đã sửa B1–B3/N1–N3, cha stage07/hash B; chỉ ECO1 tag `soc-T045-1`.
Regression chính **25/25 nhóm**, lifecycle host **13/13**, manifest **10/10**, exit0.
Cổng mới replay Probe2:357 bộ mới/99 chân,15/45 cặp clock không so sánh được, không sập.
Điện cha stage07 **chưa đo**; RCX3RC/STA9góc đối chứng mới là bước bắt buộc trước mutation.
Ngân sách đã tiêu0 ECO/0 full; allocation giữ chặn rà độc lập và DUYỆT thực thi.
Không Docker/OpenLane/OpenROAD/Probe/Magic, không push; commit cục bộ đúng nhánh.
Chưa có started; không nhận đã kiểm được quan hệ giờ commit với một lượt thật.

## 1. Sửa đề theo từng phát hiện

Đã đọc toàn bộ tài liệu Quân chỉ định, gồm cập nhật cuối YEUCAU, bản rà FAIL,
báo cáo T044-H1 mục12–15, L60–L62 và toàn bộ source-probe2. Đọc quy tắc nhóm,
LOCK trống; ghi khóa trước sửa. HEAD đầu phiên `31ccf3ab69d52056fc6d984c437f6c2ce4dde014`,
nhánh `claude/keen-ptolemy-87e1d3`. Tracked tree đầu phiên sạch; các untracked
T042 Magic/T043-G/lượt T044 có sẵn được giữ nguyên.

Bảng đối chiếu chi tiết từng vị trí của bản rà nằm tại `AI/T045-DE.md` mục10:

| Phát hiện | Thay đổi đã làm |
|---|---|
| B1 | Dùng stage07 ngay trước FillInsertion; bỏ blocker site0 của cha cũ;118.009 cell cha, giữ7.414 decap cũ; FillInsertion chuẩn cuối ECO và audit sau filler. |
| B2 | Tách số sau filler lịch sử khỏi V0; initial state bỏ mọi metric/SPEF/SDF/lib STA cũ; đối chứng fresh trước mutation, ghi54 delta và so tập với lịch sử, không ép khớp số sau filler. |
| B3 | Chỉ ECO1/tag soc-T045-1; không runner/tag2 mặc định; ECO2 cần tập con chặt,0 mới trên cell cũ và DUYỆT mới. |
| N1 | Tên DB đúng net10849…net10894, net10857; selector tra đủ315 tên,315 driver/giao46. |
| N2 | Giữ nguyên khoảng dự báo;180/180 vẫn >150/150, nói rõ chủ yếu mua thông tin, chưa biết hội tụ. |
| N3 | Hồ sơ stage07 riêng; hai fixture site trước/sau filler; hồ sơ cũ giữ nhãn lịch sử; replay chính gate T045 và kiểm lifecycle thực trên host. |

Không sửa 46 net con/315 target, margin40/40, length0, displacement225µm,
placement parasitics, seed42/64, số repair/antenna. Config chỉ đổi tên flow và
khai rõ DRT_OPT_ITERS64 vốn bằng resolved cũ; không đổi config mặc định, RTL,
firmware, SPEC, SDC, floorplan/macro hay thư viện/checker.

## 2. Cha và gói chạy đã chuẩn bị

`SoC/reports/m6-l2/soc-T045/` có source runner/flow/Tcl/audit/collector,
config riêng, entry đã tích hợp `SoC/openlane/soc/EXPERIMENTS.md`, allocation,
prediction.md/JSON, initial state, selector/forest/anchors, hồ sơ stage07 và manifest.
`AI/T045-RASOAT.md` chỉ là chỗ bàn giao **chờ rà**, không phải kết luận của Codex B.

Cha `runtime/runs/soc-T044-H1-2/07-odb-reportdisconnectedpins/soc_top.odb`:
SHA-256 `88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835`;
DEF `3692926a736e2160ccdc397bb2806bf2c2980a35f1e3f70a4517ed719818d9e1`.
Băm lại khớp B, state stage10/stage11 cùng trỏ view07, SDC stage03 được băm riêng.
118.009 component DEF khớp tên/master/location/orient snapshot restored;
restored.odb có hash lịch sử nhưng khác view07 114 byte. Không nhận đây là
chứng minh stage07 bất biến từng byte từ ngày chạy hoặc đã nạp OpenDB.

Sàng lọc DEF/LEF có90.461 khoảng vừa buf_1 sau căn lưới trên cha mới;
đối chứng stage13 sau filler có0. Chỉ là sàng lọc hình chữ nhật toàn chip,
chưa chứng minh placement/pin access/nguồn trong225µm. Forest qua315 net,
315 driver/giao46, không dùng assert269/disjoint cũ.

Bước T045Parent chỉ snapshot, không xuất lại ODB/DEF/SDC; đối chứng dùng đúng
view stage07. RCX3RC/STA9góc mới và baseline-registration phải hoàn tất trước
repair. Tách hoàn toàn khỏi54 metric và2.563 bộ lịch sử sau filler.
Baseline ghi chênh54 metric và tập tên so lịch sử; collector so cả cha trực tiếp
và T042-d. Cha điện vẫn CHƯA ĐO trong phiên này vì Quân cấm EDA.

Đối chiếu khai báo input/output trong [source OpenLane2.3.10 ghim](https://raw.githubusercontent.com/efabless/openlane2/2.3.10/openlane/steps/openroad.py)
chỉ bằng đọc source: lớp parent nhận ODB, RCX nhận DEF/xuất SPEF. Không import
hay chạy OpenLane để resolve flow/config trong phiên này; steps-plan chỉ là kế hoạch host.

## 3. Cổng L61 đã chạy trên báo cáo thật

Chính `audit_electrical_t045.py`/`evaluate_t045.py` được STA cuối và collector gọi.
Các report, snapshot và log đã lưu là đầu vào chỉ đọc; không tái chạy STA.
`offline-gates/expected.json` ghi expected trước replay; actual/hash/console lưu cùng thư mục.

- d42→Probe2: giữ2.206, hết458, thêm357 bộ/99 chân;214 bộ/74 chân cell cũ,
  143 bộ/25 chân cell mới. Max/FF cap282→282 vẫn phát hiện13 bộ mới.
- Clock45 cặp:15 cặp trả “không so sánh được”, đủ hai tập/check-pin và hiệu chênh;
  30 cặp còn lại có105 bộ so/56 quan sát xấu đi. Không ném lỗi vì khác độ phủ.
- Ca chỉ khác độ phủ, mọi số khác qua: trả UNKNOWN, không PASS. Thiếu report/góc/
  marker, duplicate/NaN/Infinity/tên không ánh xạ trả DATA_ERROR, không điền0.
- Probe2 tự so:2.563 bộ,0 thêm/0 hết, không tiến bộ. Đây là fixture lịch sử,
  không gán thành baseline điện stage07. Baseline fresh tự so được kiểm bằng
  fixture cùng view;54 delta với lịch sử được giữ, không đòi bằng nhau.
- Đã chạy thân run() STA cuối thật với superclass/đường dẫn EDA thay bằng fixture,
  và collector thật trên report đã lưu. STA giữ JSON và state_out khi không đạt;
  collector trả exit1 khi gate FAIL/UNKNOWN/thiếu audit cuối, giữ lỗi flow gốc.
  Không có chuỗi signoff sau STA trong flow này để lọt qua kết quả UNKNOWN.
- Snapshot trước/sau filler thật qua audit T045: giữ đủ118.009 cell cha,
  nhận432.618 instance hoàn thiện mới, không nhầm filler mới thành cell cha.
- Kiểm master/location/orient/status/terms/ports/guide/PDN/khóa trên bản trong RAM;
  forest thiếu net, đảo parity, chu trình/đa driver/tên chuẩn hóa trùng bị chặn.
  Biên4ns/0,010ns và thấp hơn10^-24 được thử đủ9 góc bằng Decimal.

Regression chính25 nhóm;2 nhóm bổ sung (forest/C5, forest cũng có trong lượt chính),
kiểm so tập lịch sử hai chiều và runner thật bị chặn trước launch.133 input tiêu thụ
được băm lại khớp; inventory1.047 file T044 giữ nguyên size/mtime. Không gọi59/59
fixture lịch sử của T044 là bằng chứng gate T045. Hash code và bằng chứng mới nằm
trong manifest T045; input-hashes cũ ở gốc reports vẫn thuộc phân tích lịch sử.

## 4. Supervisor L62 và kiểm host

Runner setsid/stdin đóng/log riêng/PID; --status dò PID/start_ticks/boot_id/PGID/SID.
Controller và guardian độc lập thừa kế cùng open-file-description flock.
Guardian giữ khóa qua create/start/running/cleanup; inspect/owner/stop lỗi không
được coi container đã dừng. C5/heartbeat/timeout và cleanup chỉ đúng owner;
controller mất thì guard dọn, guard mất thì controller tiếp quản. Marker active
bền bắt reconcile dưới khóa nếu cả hai mất; không tự coi marker cũ là đã dọn.

13 ca bằng **process host thật, container giả**: bình thường, TERM/INT, SIGKILL
controller, SIGKILL guardian/tiếp quản, mất heartbeat, TERM lúc create chưa xong,
inspect lỗi, sai owner, stop lỗi, C5, timeout và lỗi ghi đĩa giả lập.
Đã xác nhận SID/PID độc lập, khóa còn giữ khi container giả còn sống hoặc cleanup
chưa xác nhận; chỉ nhả sau cleanup. Kiểm thêm biên C5 theo byte với điều kiện AND.
Không coi ca lỗi đĩa giả là đã làm đầy đĩa thật hoặc các ca này là kiểm Docker daemon.

Quota chính chủ phải có mẫu≤5phút, đủ cửa sổ2giờ và tài khoản làm/rà trước launch;
không tạo số quota giả. Chặn rà vẫn bật: gọi runner --launch thực tế trả exit1
ngay ở authorization, không gọi Docker, không tạo PID/started.

## 5. Lệnh và kết quả

Từ gốc repo, chỉ host:

```bash
python3 -B SoC/reports/m6-l2/soc-T045/source/prepare_t045.py
python3 -B SoC/reports/m6-l2/soc-T045/source/regression_t045.py
python3 -B SoC/reports/m6-l2/soc-T045/source/regression_lifecycle_t045.py
python3 -B SoC/reports/m6-l2/soc-T045/source/regression_manifest_t045.py
bash -n SoC/reports/m6-l2/soc-T045/source/run_t045.sh
```

Đã chạy tất cả; regression chính25/25, lifecycle13/13, manifest10/10 exit0.
Các kiểm bổ sung và cú pháp/hash có JSON riêng. Refresh manifest được thử trên
fixture: rà chỉ nối đuôi; không đổi source/input cố định, không mất input, không
refresh sau started/runtime đã dùng, không ECO2 hoặc gỡ chặn thiếu duyệt.
Manifest thật tạo sau khi nguồn/dự báo/kết quả tự kiểm đã ổn định; không gỡ blocker.

Lỗi/cách xử lý: sàng lọc đầu tiên đòi LEF có ORIGIN tường minh, SRAM bỏ ORIGIN
nên bị chặn; sửa nhận mặc định0 theo LEF, tính lại đúng90.461/0, không sửa nguồn.
Host không có tkinter; dùng libtcl8.6 qua ctypes để kiểm Tcl, không cài package.
Một lượt regression đang phát triển được dừng TERM vào đúng PID khi nhận ra
fixture dùng tập lỗi final với pin-map d42 không phù hợp; sửa dùng snapshot cùng
view cho ca self/UNKNOWN, rồi chạy lại thành công. Các lượt bị dừng/lỗi host không
là ECO và không được tính PASS. Không sửa dữ liệu T044 hay hạ gate để vượt test.

## 6. Chưa kiểm

- Điện cha stage07 bằng RCX/STA thật,54 delta điện thực và V0; mọi dự báo ECO1.
- Resolve/import gói mới trên image ghim; nạp ODB/OpenDB, init/repair/DPL/GRT/DRT/
  antenna/FillInsertion/RCX/STA thực, pin access/nguồn/timing/hold path ứng viên.
- Quota chính chủ hiện tại; Docker daemon/container/owner/khóa/C5/cleanup thật,
  signal/race/đĩa đầy thật trên daemon; giám sát sống qua mất máy/cả hai tiến trình.
- Rà độc lập gói mới, DUYỆT thực thi, started và so giờ committer với started thật.
- KLayout/LVS/Magic/chức năng trên ứng viên T045 hoặc đạt(a)–(e). Không có ứng viên mới.

Commit cục bộ trên nhánh yêu cầu, không push và không dòng ghi công. Không đặt/lùi
thời gian commit. Code kiểm committer epoch < started trước container; vì chưa
có started, không tạo mốc giả để tuyên bố đã đối chiếu lượt thật.

Kiểm staged lần đầu còn bắt một dòng trắng dư cuối prediction.md. Đã bỏ đúng một newline,
không đổi bảng/giá trị; manifest ghi rõ hash trước/sau trong precommit_format_correction,
băm lại đủ1.333 file trước commit. Không dùng refresh-review để nhận thay đổi dự báo.
