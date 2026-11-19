# T045 — trạng thái mới nhất sau rà PASS, 2026-11-19

KẾT QUẢ: **DỪNG Ở TIỀN KIỂM RUNNER; CHƯA CHẠY ECO 1.**
Refresh manifest đúng đường đã sửa; gỡ riêng quyết định chặn rà độc lập theo T045-FINAL: PASS.
Commit chuẩn bị cục bộ `e347107`; nguồn/config/prediction không đổi, không push.
Docker ps trống; RAM available23GiB, swap used0GiB theo free -g.
Runner gọi đúng một lần, exit1 ở authorization: còn chặn duyệt thực thi và quota.
Không started/PID/container/raw run; đã tiêu0/1ECO,0full; giữ T042-d, chưa có ứng viên T045.
Mọi phép đo EDA và cả16 hàng dự báo **CHƯA KIỂM**; không kết luận(a)–(e). Chi tiết mục8 cuối file.

---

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


## 7. Sửa riêng E1/E2 theo Cập nhật yêu cầu lần 2 — 2026-11-19

KẾT QUẢ: **PASS tự kiểm hai bản sửa; CHƯA RÀ ĐỘC LẬP LẠI, CHƯA CHO CHẠY EDA.**
Bản rà độc lập hiện vẫn kết thúc `T045-FINAL: FAIL`; không sửa lịch sử rà,
không tự gỡ ba blocker trong allocation. Chỉ sửa E1/E2 theo yêu cầu mới của Quân.

### 7.1. E1 — tài liệu không đóng băng, ghi dấu vết lúc bắt đầu chạy

Loại cả năm tài liệu `AI/T045-RASOAT-DE.md`, `AI/T045-RASOAT.md`,
`AI/T045-YEUCAU.md`, `AI/T045-DE.md`, `AI/T045-BAOCAO.md` khỏi `manifest.files`.
Hash tài liệu không còn là cổng; bỏ kiểm tiền tố/hash riêng của tài liệu theo chính
sách mới. Giữ nguyên cổng hash của mọi nguồn/config/dự báo/đầu vào vật lý khác.
`REVIEW` trong manifest và `independent_review.report` trong allocation cùng trỏ
`AI/T045-RASOAT-DE.md`; đây là thay đổi duy nhất trong allocation.

Controller ghi `invocation.json` trước `started.txt` và trước khi mở guardian:
HEAD, tag, giờ bắt đầu, committer epoch và hash hiện tại của đủ năm tài liệu.
Không dùng những hash này để chấm cổng. Phiên này chỉ kiểm chính hàm ghi trên
thư mục tạm; **chưa tạo invocation hay started của lượt thật**.

Regression mới dùng chính registration/refresh/verifier/writer, giữ nguyên các
đường tương đối thật `AI/T045-…`, không đổi REVIEW thành `review.md`.
Nối kết luận vào đúng đường rà-DE và sửa cả năm tài liệu đều refresh được;
đổi source, config, prediction.md, nội dung ODB cha, hồ sơ cha hoặc hash ODB cha
trong manifest đều bị chặn. Ca đã-started/đã-dùng-tag/ECO2/gỡ chặn thiếu duyệt/
sai đường rà vẫn bị chặn. Writer ghi đúng hash tài liệu hiện tại sau thay đổi.
Toàn bộ thao tác fixture nằm dưới gốc tạm; tài liệu rà thật và dữ liệu T044 chỉ đọc.

Tạo lại manifest **1.330 file**, không xóa manifest và không dùng refresh để
chấp nhận source đổi. Trước khi thay bản đăng ký, băm lại **1.317 input giữ nguyên**;
chỉ nhận **12 input thay đổi được liệt kê tường minh** cho E1/E2 và kết quả kiểm.
Bốn tài liệu đã có trong manifest cũ được bỏ; báo cáo BAOCAO vốn chưa có và nay
cũng bị loại theo cùng danh sách năm tài liệu. Không bỏ input cố định nào khác.
Hash manifest cũ, từng hash trước/sau được lưu trong
`offline-gates/e1-e2-verification.json`; giữ ghi chú sửa newline lịch sử của prediction.
Không thêm đường tự động nhận mọi hash mới; CLI create vẫn từ chối ghi đè manifest.

### 7.2. E2 — phục hồi kiểm load dont-touch trên snapshot cha

Forest kiểm tương đương `assert not any(insts[n]['dont_touch'] for n in loads)`
trên snapshot cha trước khóa; thông báo `Preexisting load dont-touch` kèm danh sách
load có cờ. Không xóa hoặc đổi cờ cũ. Cổng này cũng được gọi từ graph/audit thực tế;
không kiểm nhầm cờ net hay chỉ kiểm tập driver đã khóa.

Mutation B giữ nguyên snapshot restored đã đối chiếu DEF cha stage07, chỉ đặt
`instances['ANTENNA_1175']['dont_touch']=True` trong RAM. Đã xác nhận load này
không thuộc tập driver; cả forest, graph và audit init đều ném lỗi có đúng tên
`ANTENNA_1175`. Snapshot gốc vẫn có cờ False. Ca khóa hợp lệ vẫn PASS với
315 driver/giao46; ca gỡ khóa trái phép vẫn bị chặn.

### 7.3. Đã kiểm bằng lệnh thật

Từ gốc repo, chỉ host; tất cả lệnh sau kết thúc exit0:

```bash
python3 -B SoC/reports/m6-l2/soc-T045/source/prepare_t045.py
python3 -B SoC/reports/m6-l2/soc-T045/source/regression_t045.py
python3 -B SoC/reports/m6-l2/soc-T045/source/regression_lifecycle_t045.py
python3 -B SoC/reports/m6-l2/soc-T045/source/regression_manifest_t045.py
bash -n SoC/reports/m6-l2/soc-T045/source/run_t045.sh
```

- Regression chính **26/26**, gồm ca collector thật với symlink/thư mục tạm,
  thân STA cuối, mutation B, replay báo cáo đã lưu và invariant vật lý.
- Manifest **18/18**; lifecycle **13/13**, process host thật với container giả;
  bổ sung hàm C5 thật trên năm fixture biên RAM/swap: **5/5**.
- AST đủ **16 file Python**, cú pháp Bash/Tcl và `git diff --check` qua.
  Băm lại **133 input tiêu thụ**; inventory **1.047 file T044** giữ size/mtime.
- Chuẩn bị cha stage07 qua, 315 target, 90.461 khoảng trống hình chữ nhật;
  đối chứng stage13 có0. Không thay đây cho kiểm placement bằng EDA.
- Prediction.md/JSON, config, selector/neo, hồ sơ cha/initial state, Tcl sửa điện
  và flow giữ nguyên từng byte so HEAD đầu phiên. Giữ46 net con thuộc315,
  margin40/40, length0, displacement225µm, placement parasitics, seed42/64,
  cha stage07/hash `88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835`.
  Ngân sách vẫn chỉ1 ECO/0 full, đã tiêu0; không sửa dự báo hoặc mở ECO2.

Lỗi thao tác đã xử lý: lệnh prepare tái sinh đường dẫn source tuyệt đối trong
wire-reference.json; đã hoàn trả đúng byte HEAD, không để thay đổi này trong diff.
Không sửa dữ liệu T044 hoặc hạ cổng để vượt regression. Các kết quả host không
được dùng để đổi trạng thái FAIL lịch sử của Probe2.

### 7.4. Chưa kiểm

Chưa rà độc lập lại E1/E2 hoặc có DUYỆT thực thi; chưa quota chính chủ hiện tại,
Docker daemon/container/khóa/cleanup/C5 thật, resolve flow trong image ghim,
nạp ODB/OpenDB, đo RCX/STA mới của cha stage07 và54 delta điện thực.
Chưa chạy init/repair/DPL/GRT/DRT/antenna/FillInsertion/RCX/STA ECO1,
chưa kiểm pin access/nguồn/timing/hold path ứng viên, mọi dự báo, KLayout/LVS/Magic
hay chức năng trên ứng viên T045; không kết luận đạt(a)–(e).
Chưa có started thật để kiểm quan hệ committer time với lượt chạy thực tế.
**0 Docker/OpenLane/OpenROAD/Probe/Magic/ECO/full trong phiên này.**
Commit cục bộ trên `claude/keen-ptolemy-87e1d3`, không push, không dòng ghi công AI;
không đặt/lùi giờ commit. Các untracked T042/T043-G/T044 có sẵn được giữ nguyên.


### 7.5. Kiểm manifest sau khi nối báo cáo

Đã chạy thật `python3 -B SoC/reports/m6-l2/soc-T045/source/manifest_t045.py --refresh-review`
sau khi nối báo cáo: exit0, không thực thi ECO. Băm lại **1.330/1.330 file khớp**;
đường rà nhất quán, đủ năm tài liệu nằm ngoài tập đóng băng, blocker còn nguyên.
Bằng chứng tại `offline-gates/manifest-verification.json`; prefix báo cáo cũ giữ nguyên.


## 8. Thực hiện sau T045-FINAL: PASS — dừng trước ECO 1

### 8.1. Refresh và commit đúng phạm vi

Đã đọc AGENTS, toàn bộ YEUCAU, DE, RASOAT-DE kết thúc T045-FINAL: PASS và BAOCAO.
Bản rà tại HEAD đầu phiên `e6dabad` xác nhận sửa E1/E2 của nguồn
`503967688f462a07edeb5475a234a30d6a54eb44`; bản rà nói rõ PASS chuẩn bị, chưa là DUYỆT thực thi.
Tracked tree đầu phiên sạch; untracked T042 Magic/T043-G/T044 có sẵn giữ nguyên.

Chạy đúng `python3 -B SoC/reports/m6-l2/soc-T045/source/manifest_t045.py --refresh-review`:
exit0 trước khi đổi allocation và exit0 sau khi đồng bộ kết quả rà. Không tạo lại/xóa manifest.
Allocation chỉ đổi **một quyết định logic: rà độc lập đã PASS**: bỏ
`T045_INDEPENDENT_REVIEW_PENDING`, đặt result PASS_NO_BLOCKERS, reviewed_head nguồn
5039676 và state INDEPENDENT_REVIEW_PASS_EXECUTION_BLOCKED. Giữ nguyên mọi trường khác,
kể cả execution_authorized=false, hai blocker còn lại, cha/hash, ngân sách1ECO/0full và ECO2=false.
Không sửa source/config/prediction hoặc nới cổng để chạy.

Băm lại **1.330/1.330 input khớp** bằng verify_frozen thật; tập đường dẫn giữ nguyên,
chỉ hash allocation đổi. Đủ năm tài liệu quyết định nằm ngoài manifest.files đúng chính sách mới.
Không chạy lại regression đã PASS vì không đổi mã/cổng; phép kiểm ở phiên này là refresh,
verify_frozen, so phạm vi diff và git diff --check.

Commit chuẩn bị `e347107715e7aa2d214cf6e95c578c90e10c72cb` trên
claude/keen-ptolemy-87e1d3, committer time thật **2026-11-19T19:39:50+07:00**,
epoch1795091990, không đặt/lùi giờ. Không push, không dòng ghi công AI.
Chưa có started thật nên quan hệ committer<started **CHƯA KIỂM**, không thay bằng giờ tiền kiểm.

### 8.2. Tiền kiểm thật và điểm dừng

Thời điểm bắt đầu thu tiền kiểm: **2026-11-19T12:40:07.893622+00:00**.
Từ đúng gốc `/home/quanpham071204/soc-teleport`, lần lượt:

```text
docker ps: exit0, chỉ có header, không container đang chạy.
free -g: exit0.
Mem total25, used1, free16, shared0, buff/cache7, available23.
Swap total16, used0, free15.
bash SoC/reports/m6-l2/soc-T045/source/run_t045.sh --launch: exit1.
ValueError: T045 blocked: ['CLAUDE_EXECUTION_APPROVAL_PENDING', 'OFFICIAL_QUOTA_PREFLIGHT_REQUIRED']
```

Các số free -g là hiển thị làm tròn của lệnh, không suy thành mẫu byte C5 hoặc bằng chứng
không OOM. Runner chỉ được gọi **một lần**, không retry/resume. Lỗi xảy ra tại
check_authorization trong preflight, trước quota lookup, Docker và trước dòng setsid của launcher.
Không có runtime/soc-T045-1/started.txt, runtime/runs/soc-T045-1 hoặc
runtime/supervisor-launch.pid. Không khởi động supervisor/guardian, không tạo container,
không có PID để ghi hay container để chờ bằng sleep60. Không tạo started/PID/exit flow giả.
Mã1 là **mã runner tiền kiểm**, không phải exit ECO/flow/supervisor/collector.

Quân đã yêu cầu thực hiện ECO1 ở phiên này, nhưng đồng thời giới hạn allocation chỉ
gỡ chặn rà độc lập và yêu cầu dừng khi bị chặn/mâu thuẫn. Mã hiện tại còn đòi mọi
blocker trống, execution_authorized=true và claude_approval.result=DUYET_ECO1;
allocation không có bản ghi DUYET_ECO1. Ngoài ra runtime/quota.json chưa có; chưa
xác minh được quota chính chủ đủ cửa sổ2giờ và mẫu không quá5phút theo DE mục7.
Không tự xóa thêm blocker, gán duyệt hoặc bịa quota. **Dừng tại đây theo chỉ thị Quân.**

Bằng chứng thô nhỏ giữ ở `SoC/reports/m6-l2/soc-T045/runtime/preflight-20261119/`:
preflight.json, docker-ps.txt, free-g.txt, runner.txt; không đưa runtime vào commit.
Không chạy ECO2/full/H2/H3/Magic. Ngân sách vẫn **0/1 ECO đã tiêu, 0 full**.

### 8.3. Chấm nguyên từng hàng dự báo đã đăng ký

Điểm dừng trước toàn bộ EDA. Mỗi hàng dưới đây là **CHƯA KIỂM** vì chưa có
phép đo ứng viên; không dùng fixture hay số lịch sử Probe2 để điền số T045.
Các khoảng sao từ prediction.md giữ nguyên; không hồi tố sửa dự báo.

| Đại lượng | Khoảng dự báo đã đăng ký | Kết quả thật sau tiền kiểm | Chấm |
|---|---|---|---|
| max/SS slew / cap ngoài ngoại lệ | 180–340 / 180–310 chân | CHƯA KIỂM | CHƯA KIỂM |
| nom/TT, nom/SS, nom/FF slew / cap | 0–30 / 150–260; 130–280 / 150–270; 0–10 / 150–260 | CHƯA KIỂM | CHƯA KIỂM |
| min/TT, min/SS, min/FF slew / cap | 0–15 / 50–150; 80–230 / 50–160; 0–10 / 50–150 | CHƯA KIỂM | CHƯA KIỂM |
| max/TT, max/FF slew / cap | 0–45 / 180–310; 0–10 / 180–310 | CHƯA KIỂM | CHƯA KIỂM |
| Tập Vi, số bộ qua 9 góc | 1.600–2.800 bộ; V0 cha mới chưa đo | CHƯA KIỂM | CHƯA KIỂM |
| Bộ lỗi mới trên cell cha / tên chân | 0–180 bộ / 0–70 tên | CHƯA KIỂM | CHƯA KIỂM |
| Bộ lỗi trên cell vừa sinh / tên chân | 0–180 bộ / 0–60 tên | CHƯA KIỂM | CHƯA KIỂM |
| Buffer mới / tổng buffer | 0–88 / 9.350–9.438 | CHƯA KIỂM | CHƯA KIỂM |
| Net thuộc315 bị tách thêm | 0–72 | CHƯA KIỂM | CHƯA KIỂM |
| Diode mới / tổng diode | 0–82 / 2.505–2.587 | CHƯA KIỂM | CHƯA KIỂM |
| Setupmin / holdmin chín góc | 3,8–4,8 ns / 0,005–0,060 ns | CHƯA KIỂM | CHƯA KIỂM |
| Worst ratio slew / cap trong vùng sửa | 1,0–2,3 / 1,0–1,7 | CHƯA KIỂM | CHƯA KIỂM |
| Net bảo vệ đổi wire so cha sau DRT/cuối | 0–220, trong đó0–15 clock | CHƯA KIỂM | CHƯA KIỂM |
| Cổng cell cũ/terms/guide/PDN | Dự báo0 sai khác bị cấm | CHƯA KIỂM | CHƯA KIỂM |
| Antenna/routing/disconnected cuối | Dự báo0/0;0;0 | CHƯA KIỂM | CHƯA KIỂM |
| GRT/DRT/RCX/STA và signoff | Chưa biết hoàn tất; kỳ vọng hoàn tất nếu qua tiền kiểm | CHƯA KIỂM | CHƯA KIỂM |

Tổng chấm: **0 ĐÚNG, 0 SAI, 16 CHƯA KIỂM**. Đây là trạng thái dự báo,
không phải PASS điện hoặc bằng chứng thí nghiệm thất bại vật lý.

### 8.4. Đã kiểm và chưa kiểm

**Đã kiểm:** marker rà PASS cuối file; đúng nhánh; refresh thật hai lần exit0;
verify_frozen1.330/1.330; chỉ allocation đổi hash và một quyết định rà được gỡ;
source/config/prediction giữ nguyên; commit chuẩn bị thật; docker ps trống/free-g;
runner một lần exit1 trước detachment/container; không có started/raw run/PID.

**Chưa kiểm:** quota chính chủ hiện tại, các cổng preflight sau authorization,
committer time so started thật, image/PDK trong lượt chạy, detached supervisor/PID/
guardian/flock/owner/C5/cleanup trên Docker thật, kernel/OOM, nạp ODB/forest thật,
RCX3RC/STA9góc cha stage07/V0/54delta, init/repair/DPL/GRT/DRT/antenna/
FillInsertion/RCX/STA cuối, mọi audit ứng viên và mọi số sau điểm dừng.
Vi/V0, lỗi mới trên cell cũ/mới, clock từng chân, hội tụ, timing, routing/antenna/
disconnected, KLayout/LVS/Magic/chức năng và(a)–(e) đều CHƯA KIỂM trong phiên này.
Không sửa trạng thái Probe2 FAIL lịch sử và không mở vòng kế tiếp.

Lỗi gặp/cách xử lý: các lệnh dò ban đầu gặp đường AI/_nhom hoặc preflight_t045.py
không tồn tại; đã đọc nhóm ở /mnt/d/Hoc/261/AI/_nhom và tìm đúng preflight trong
supervise_t045.py. Lỗi chính là cổng authorization thật còn chặn; xử lý bằng dừng,
giữ nguyên cổng và lưu bằng chứng, không vá source hay dùng số giả để vượt kiểm.


## 9. Kết quả ECO 1 (`soc-T045-1`) — thu offline theo giao thức, 2026-11-19

KẾT QUẢ: **FAIL — Lượt ECO 1 (`soc-T045-1`) gãy tại `repair_design` ở bước `04-soc-t045repair` do lỗi `[ODB-0370] Attempt to disconnect iterm of dont_touch instance _36449_`.**
Bên thu kết quả: **Gemini qua `agy` theo quyết định Q5'** tại `/home/quanpham071204/soc-teleport/AI/T045-RASOAT-DE.md`; áp dụng giao thức đánh giá offline E1–E6 của `/home/quanpham071204/soc-teleport/AI/T044-H1-RASOAT-DE.md`.
Ngân sách đã tiêu: **1/1 lượt ECO** (tag `soc-T045-1` đã tiêu), còn **0 lượt ECO**; **0/0 flow đầy đủ**; ECO 2 không mở.
Ứng viên giữ: **`T042-d`** (`soc-25mhz-T042-d`); chưa có ứng viên T045 hoàn chỉnh.
Tiêu chí SPEC mục 10 `(a)–(e)` trên ứng viên T045: **CHƯA KIỂM** (nền `T042-d` giữ `(b)–(d)`, chưa đạt `(e)`, Magic trên GDS `d` lịch sử chưa kiểm đủ để kết luận `(a)`).
Lý do dừng: khóa `dont_touch` cả `315` driver làm `46` net cha trong cây (`38` root + `8` child) có cả driver lẫn tải trực tiếp đều mang `dont_touch`; tại root net `_16611_` (driver `_36449_/Y`, tải khóa `max_cap102/A` lái `net10884`), `makeRepeater` của `repair_design` giữ nhánh tải `dont_touch` và cố ngắt kết nối chân của driver `_36449_` nên bị OpenDB chặn (`ODB-0370`). Đúng mục 4.2 của `/home/quanpham071204/soc-teleport/AI/T045-DE.md`: ghi thất bại cơ chế, không gỡ khóa trong cùng lượt.
Đã đo được mốc điện đối chứng mới của cha stage 07 (`V0`) ở bước `02-soc-t045baselinercx` và `03-soc-t045baselinesta`: **`2.563` bộ vi phạm** trên `560` tên chân/`327` net (`max_ss` slew ngoài 208 ngoại lệ = **`296`**, cap = **`285`**; `setupmin = 4,585189246956795 ns`, `holdmin = 0,030370595786770115 ns`; `0` bộ vi phạm mới khi tự so cha stage 07; `357` bộ vi phạm mới trên `99` chân khi so `V0` với `T042-d`).
Mọi số điện, vật lý và signoff của ứng viên sau điểm gãy tại `04-soc-t045repair` và cả **16/16 hàng dự báo** trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/prediction.md` là **CHƯA KIỂM** (không gán `0`).
Tuân thủ giao thức (1): **0 lần chạy lại ECO, 0 container mở thêm, 0 lệnh Magic/OpenROAD/OpenLane, 0 sửa đổi dữ liệu trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/`.**

### 9.1. Xác nhận kết thúc lượt chạy từ `docker inspect`, `started.txt`, `invocation.json` và log (Giao thức bước 2)

Đã kiểm trực tiếp các file đã lưu trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/` và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/`:

- **Hạn mức tiền chạy (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/quota.json`):** `checked_at = 2026-11-19T13:44:19.447029+00:00` (~12,3 giây trước `started`), `worker_account = "agy"`, `review_account = "agy2"`, `window_remaining_seconds = 21540` (5 giờ 59 phút ≥ 7.200 giây), `sufficient_remaining = true`, `reset_at = 2026-11-19T19:43:19.447029+00:00`, `official_source = "http://localhost:20128/dashboard/quota (read by the operator)"` (đúng điều kiện Q2').
- **Dấu vết gọi lượt và quan hệ thời gian (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/invocation.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/started.txt`):**
  - `tag = "soc-T045-1"`, `head = "2f3fcc964c3242a0c9005a003c0655ae549d0314"`.
  - `committer_epoch = 1795094301` (`2026-11-19T13:18:21+00:00`, tức `20:18:21+07:00`).
  - `started = "2026-11-19T13:44:31.771887+00:00"` (epoch `1795095871,771887`). Quan hệ `committer_epoch < started` đã được kiểm trên lượt thật: commit đứng trước `started` đúng **`1.570,771887` giây** (~26 phút 10,77 giây).
  - Hash SHA-256 của 5 tài liệu quyết định tại thời điểm `started` được lưu đầy đủ trong `invocation.json`:
    - `AI/T045-RASOAT-DE.md`: `e57abaeeb829e2a992ca93c09ff37e04e9f670c69d437de342a674798603d069`
    - `AI/T045-RASOAT.md`: `c595510859e4bf157fbbef072fb4089d53ca64d52923be96054f0ac2d1753201`
    - `AI/T045-YEUCAU.md`: `8d1ef7df827bdc2fc828fffa827b0654e59a914190c544711112c98ca0ed1f3a`
    - `AI/T045-DE.md`: `c54f5617aab677fb9229a572c1640953ba6bab19b0690d42906c28d854a99c71`
    - `AI/T045-BAOCAO.md`: `3bc001f0b1323d1a643dfa1ab9680fff4eab6dc87d4af51396bfb99d61271e05`
- **Container và mã thoát (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/container-inspect.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/container-id.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/flow-exit.txt`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/supervisor-exit.txt`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/collector-exit.txt`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/finished.txt`):**
  - Container ID: `30cb813418dd40c374c7ef6bfca3eb5ce20e9293dfe97e08044e803c39cec65f`, Name: `/t045-e5dcc534cc4147da83941acf25c08ab7`, Label `t045.owner = "e5dcc534cc4147da83941acf25c08ab7"`.
  - Image ghim: `ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e` (`Image = sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`), OpenROAD `edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6`, PDK Volare `0fe599b2afb6708d281543108caf8310912f54af`.
  - Ràng buộc container: `NetworkMode = "none"`, `Memory = 8589934592` (8 GiB), `NNA_CTS_OVERLAY=0`, `--jobs 4`, bind mount `/home/quanpham071204/soc-teleport/SoC:/work:ro`, `/home/quanpham071204/m6-pdk:/pdk:ro`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime:/out:rw`.
  - Thời gian container: `Created = 2026-11-19T13:44:32.235165529Z`, `StartedAt = 2026-11-19T13:44:33.787919876Z`, `FinishedAt = 2026-11-19T14:02:46.409535559Z` (thời gian chạy container: `1.092,62` giây ≈ `18` phút `12,62` giây).
  - Trạng thái thoát trong `container-inspect.json`: `Status = "exited"`, `Running = false`, `Paused = false`, `Restarting = false`, **`OOMKilled = false`**, `Dead = false`, **`ExitCode = 2`**, `Error = ""`.
  - Mã thoát riêng từng thành phần: `flow-exit.txt = 2` (`original_exit = 2`), `supervisor-exit.txt = 1` (`supervisor_exit = 1`), `collector-exit.txt = 1` (`collector_exit = 1`).
  - Thời điểm supervisor kết thúc (`finished.txt`): `2026-11-19T14:02:58.363280+00:00`.
- **Giám sát tách phiên, khóa, bộ nhớ C5 và kernel OOM (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/controller.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/guardian.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/client.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/guardian-result.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/supervisor-result.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/memory.jsonl`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/kernel-before.txt`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/kernel-after.txt`):**
  - Controller PID `1147` (`sid = 1147`, `start_ticks = 13365002`), guardian PID `1201` (`sid = 1201`, `start_ticks = 13365552`, `lock_fd = 3`), docker client PID `1202` (`sid = 1202`, `start_ticks = 13365568`). Kiểm `bash /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/source/run_t045.sh --status` xác nhận cả ba đã dừng (`alive_same_process = false`), `container_shutdown_confirmed = true`, `lock_held_through_cleanup = true`, `telemetry_failed = false`, `cause = null`, marker `~/.openlane-t045-active.json` đã được xóa sạch.
  - Khác với Probe 2 của T044, lượt `soc-T045-1` **không có khoảng hở giám sát** và mọi file kết thúc (`finished.txt`, `guardian-result.json`, `supervisor-result.json`, `collection.json`) đều là đầu ra gốc do supervisor/collector tự ghi: `memory.jsonl` có **`318` mẫu** liên tục từ `13:44:31.975827+00:00` đến `14:02:48.393583+00:00`, khoảng cách giữa hai mẫu liên tiếp từ `3,194` giây đến tối đa `6,036` giây; `available_bytes` thấp nhất là `22.481.506.304` byte (`20,938` GiB, luôn `≥ 1` GiB), `swap_used_bytes` cao nhất là `3.215.360` byte (`0,003` GiB ≈ `3,07` MiB, luôn `≤ 14` GiB), `stop = false` ở cả `318/318` mẫu.
  - `kernel_before_exit = 0`, `kernel_after_exit = 0`; `kernel-before.txt` và `kernel-after.txt` trùng khít từng byte (`76.607` byte) và có **`0` dòng OOM / `Out of memory` / `Killed process`**.
- **Diễn biến các bước và điểm gãy (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/console.log`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/runs/soc-T045-1/flow.log`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/runs/soc-T045-1/error.log`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/runs/soc-T045-1/04-soc-t045repair/soc-t045repair.log`):**
  1. `01-soc-t045parent` (`SoC.T045Parent`, `13:44:39–13:47:09 UTC`): nạp ODB cha stage 07 (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/07-odb-reportdisconnectedpins/soc_top.odb`, SHA-256 `88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835`), xuất `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/parent.json.gz` (`118.009` instance, `35.044` net, `9.350` buffer/clkbuf, `2.505` diode), `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/parent.json` và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/clock-nets.tcl`; in `T045_PARENT_SNAPSHOT_COMPLETE`.
  2. `02-soc-t045baselinercx` (`SoC.T045BaselineRCX`, `13:47:09–13:48:24 UTC`): trích xuất SPEF mới cho đủ 3 góc RC trên cha stage 07:
     - `nom/soc_top.nom.spef`: `41.655.172` byte, SHA-256 `433ec0ffbdcf30e7795ca45ded45d6c312e5411f8bcc7871be9ed12eaacae289`
     - `min/soc_top.min.spef`: `40.837.930` byte, SHA-256 `5bdd0c5f81c3b5b529deff47fcbfc8eb1e7ba37076cea7035048fa194a796a1b`
     - `max/soc_top.max.spef`: `43.794.358` byte, SHA-256 `98eaa55bf45c68c9329e1a83f44b745cea9fd7c387855f9e3aec85ec0c5fbb33`
  3. `03-soc-t045baselinesta` (`SoC.T045BaselineSTA`, `13:48:24–13:51:31 UTC`): chạy STA đối chứng đủ 9 góc trên 3 SPEF mới của cha stage 07, hoàn tất `baseline-registration.json` (`origin = "FRESH_STAGE07_RCX_STA"`, `status = "PASS"`).
  4. `04-soc-t045repair` (`SoC.T045Repair`, `13:51:31–14:02:46 UTC`):
     - Khóa `315` driver (`dont_touch = true`), khóa các net tín hiệu/clock ngoài `315` target, chuyển cell `PLACED -> FIRM` tạm thời; qua cổng `H1_GATE_PASS locked` (`locked.odb` `73.680.956` B, SHA-256 `0939ba52e774b1994ee682ae78c7a81a204116f2e69e0a8f0614319ba155f525`).
     - Kiểm antenna cha: `H1_ANTENNA baseline 0` (`Found 0 net violations`, `Found 0 pin violations`).
     - Khởi tạo router context P2 bằng một lời gọi `repair_antennas ... -iterations 1 -ratio_margin 0`: `Found 0 antenna violations`, qua cổng `H1_GATE_PASS init` (`init.odb` `75.046.316` B, SHA-256 `3debb703f7ab5b43e70f88a003a9c8ef860975a901569490d1485089dfc5a45f`).
     - Chạy `global_route -start_incremental -allow_congestion`, `estimate_parasitics -placement`, kiểm `annotation-after-estimate.rpt` (`Found 0 partially unannotated drivers`, đủ `315` driver), qua cổng `H1_GATE_PASS before-repair` (`before-repair.odb` `75.046.316` B, SHA-256 `3debb703f7ab5b43e70f88a003a9c8ef860975a901569490d1485089dfc5a45f`).
     - Bắt đầu `repair_design -max_wire_length 0 -slew_margin 40 -cap_margin 40 -verbose` (`[INFO RSZ-0058] Using max wire length 6335um.`). Từ `Iteration 0` (`Remaining = 35589`) chạy tới `Iteration 25000` (`Resized = 1 | Buffers = 1 | Nets repaired = 6 | Remaining = 10589`).
     - Lúc `14:02:40 UTC` (dòng 291–293 của `04-soc-t045repair/soc-t045repair.log`), `repair_design` gãy tại lỗi:
       `[ERROR ODB-0370] Attempt to disconnect iterm of dont_touch instance _36449_`
       Khối `catch` trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/source/repair_electrical_t045.tcl` in `H1_TERMINAL_FAILURE ODB-0370`, ghi hai ODB chẩn đoán `failure.odb` (`75.046.798` B, SHA-256 `ca2a0230c51a4ec3581f0d751e453303fa0cdc675f6c91aff6a647f64ca11fe0`) và `failure-status-restored.odb` (`75.046.798` B, SHA-256 `9b83c0a41086fa263d580f4cebf4a2b427d8e1f259fb63cfba2f9bc0fe381b29`), rồi thoát với mã `2`.
     - **Giải thích cơ chế tại điểm gãy `_36449_`:** Trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/parent.json.gz` và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/forest-stage07.json`, `_36449_` (`sky130_fd_sc_hd__nor4_1`) có chân ra `Y` lái root net `_16611_` (thuộc 269 root H1) nên thuộc tập `315` driver và bị đặt `dont_touch = true`. Hai tải chức năng trực tiếp trên `_16611_` là `_36450_/A_N` và `max_cap102/A`; trong đó `max_cap102` là bộ đệm do Probe 2 chèn, có chân ra `X` lái net con `net10884` (thuộc 46 net con mới mở trong selector `315`). Vì `max_cap102` là driver của `net10884`, nó nằm trong giao `46` instance vừa là driver vừa là load (`driver_load_overlap = 46`) và cũng bị đặt `dont_touch = true`. Trên toàn bộ `315` net mục tiêu, có `46` net cha (`38` root net và `8` child net) có tải trực tiếp mang cờ `dont_touch = true`. Khi `repair_design` (`RepairDesign.cc`, `makeRepeater`) chèn bộ đệm trên `_16611_`, nhánh chứa tải `dont_touch` (`max_cap102/A`) được giữ lại trên net cũ và thuật toán cố ngắt kết nối (`dbITerm::disconnect`) phía còn lại (gồm chân nguồn `_36449_/Y`), dẫn tới lỗi `ODB-0370` do `_36449_` cũng mang `dont_touch = true`.

### 9.2. Kiểm cổng mới, collector và validate chỉ đọc trên dữ liệu đã lưu (Giao thức bước 2 & 3)

Trước khi đọc các bảng số điện chi tiết, đã chạy các phép kiểm chỉ đọc (mọi output kiểm tra ghi vào `tempfile.TemporaryDirectory()` dưới `/tmp`, không sửa bất kỳ file nào trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/` hay repo):

1. **Kiểm cổng điện mới (`audit_electrical_t045.py` / `evaluate_t045.py`) trên dữ liệu đã lưu:**
   - Replay `d42 -> Probe 2` (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/02-soc-t044h1baselinesta` so với `15-openroad-stapostpnr`): cổng không sập, trả `status = "FAIL"`, `new_violation_count = 357` trên `99` tên chân (`214` trên cell cũ, `143` trên cell mới), `clock_status = "không so sánh được"` với `15/45` cặp góc-net khác độ phủ được ghi nhận đầy đủ hai tập và hiệu đối xứng, `105` cặp chân so được và `56` xấu đi.
   - Chạy cổng điện mới trên báo cáo STA đối chứng vừa đo của cha stage 07 (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/runs/soc-T045-1/03-soc-t045baselinesta` tự so): trả `status = "PASS"`, `measured_count = 2.563`, `added = 0`, `removed = 0`, `clock_status = "PASS"`, `clock_comparison_count = 156`, `clock_regression_count = 0`, `clock_coverage_changed = false`.
   - Chạy lại `register_baseline()` chỉ đọc vào thư mục tạm: đầu ra JSON khớp từng byte (`568.514` byte, SHA-256 `b7ddf431927b2c9824212d9adc771ba32d2e07e22dfd62b5421621b57606e227`) với `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/runs/soc-T045-1/03-soc-t045baselinesta/baseline-registration.json`.
2. **Kiểm validate đồ thị và cổng vật lý (`selector_t045.py`, `audit_t045.py`, `check_annotation_t045.py`) chỉ đọc trên dữ liệu runtime T045:**
   - `forest()` trên `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/parent.json.gz`: `passed = true`, `315` target, `315` driver, `driver_load_overlap = 46`, `0` load mang `dont_touch` trước khi khóa.
   - `check_annotation_t045.py` trên `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/runs/soc-T045-1/04-soc-t045repair/annotation-after-estimate.rpt`: `315/315` driver được chú thích ký sinh, `Found 0 partially unannotated drivers`.
   - `audit_t045.audit()` chạy lại chỉ đọc trên cả 3 snapshot đã sinh trước điểm gãy (`locked.json.gz`, `init.json.gz`, `before-repair.json.gz` trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/runs/soc-T045-1/04-soc-t045repair/`): cả 3 đều `passed = true`, `errors = []`, `counts = {"instances": 118009, "nets": 35044, "diodes": 2505, "buffers": 9350}`, `outside_target_changed = 0`, `clock_changed = 0`, khớp toàn bộ với `locked.json`, `init.json`, `before-repair.json`.
3. **Chạy `collect_t045.collect()` chỉ đọc và kiểm manifest:**
   - Gọi `collect(out_tmp, RAW)` với `out_tmp` trong `/tmp`: trả `status = "INCOMPLETE"`, `collector_exit = 1`, `error = "ValueError: Missing unique *-openroad-stapostpnr"`, `missing_audits = ["antenna-final", "final", "placement", "post-drt", "pre-drt", "repair", "restored"]`, `failed_audits = []`, `audits` gồm `locked`, `init`, `before-repair` đều `passed = true`, `baseline_stage07` giữ nguyên hồ sơ `PASS`, `predictions` có đủ `21/21` khóa đều `CHUA_KIEM`. Nội dung khớp 100% (trừ nhãn giờ `collected`) với `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/soc-T045-1/collection.json` (`638.416` byte, SHA-256 `04882ab429bc8442698f66c6f0456546b65142b5f5fd269964a3b7b8e7d0015a`).
   - Toàn vẹn input đóng băng (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/manifest.json`): `supervisor-result.json` đã băm lại đủ `1.330/1.330` file ngay sau khi container dừng và ghi `changed_inputs = []`. Trong sandbox của phiên thu kết quả, đã băm lại trực tiếp `399/399` file thuộc repo `/home/quanpham071204/soc-teleport`: khớp 100% (`931` file còn lại nằm dưới `/home/quanpham071204/m6-pdk/` ngoài phạm vi đọc của sandbox phiên thu).

### 9.3. Chấm từng hàng dự báo trong `prediction.md` (Giao thức bước 3 & E4)

Theo `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/prediction.md`, cả 16 hàng dự báo đều định nghĩa cho trạng thái sau RCX/STA cuối hoặc cuối chuỗi ECO. Do lượt `soc-T045-1` gãy giữa chừng trong `repair_design` ở bước `04-soc-t045repair` (trước khi sinh `repair.json.gz`, chưa qua DPL, GRT kết thúc, DRT chính, antenna, `FillInsertion`, `T045FinalAudit`, `OpenROAD.RCX` cuối và `OpenROAD.STAPostPNR` cuối), mọi số sau điểm gãy đều là **CHƯA KIỂM**, không gán `0`:

| # | Đại lượng sau RCX/STA cuối (theo `prediction.md`) | Khoảng dự báo ECO 1 | Kết quả ứng viên ECO 1 sau điểm gãy (và trạng thái trung gian trước khi gãy) | Chấm |
|---:|---|---|---|---|
| 1 | `max/SS` slew / cap ngoài ngoại lệ (`max_ss_100C_1v60`) | 180–340 / 180–310 chân | **CHƯA KIỂM** (chưa tới RCX/STA cuối; nền cha stage 07 `V0` vừa đo: `296` slew / `285` cap) | **CHƯA KIỂM** |
| 2 | `nom/TT`, `nom/SS`, `nom/FF` slew / cap | 0–30 / 150–260; 130–280 / 150–270; 0–10 / 150–260 | **CHƯA KIỂM** (nền cha stage 07 `V0`: `10 / 223`; `231 / 225`; `0 / 220`) | **CHƯA KIỂM** |
| 3 | `min/TT`, `min/SS`, `min/FF` slew / cap | 0–15 / 50–150; 80–230 / 50–160; 0–10 / 50–150 | **CHƯA KIỂM** (nền cha stage 07 `V0`: `0 / 103`; `177 / 103`; `0 / 101`) | **CHƯA KIỂM** |
| 4 | `max/TT`, `max/FF` slew / cap | 0–45 / 180–310; 0–10 / 180–310 | **CHƯA KIỂM** (nền cha stage 07 `V0`: `23 / 284`; `0 / 282`) | **CHƯA KIỂM** |
| 5 | Tập `Vi` (`V1`), số bộ qua 9 góc | 1.600–2.800 bộ; `V0` cha mới chưa đo lúc đăng ký | **CHƯA KIỂM** cho `V1` (mốc `V0` cha stage 07 đã đo xong trước mutation = `2.563` bộ) | **CHƯA KIỂM** |
| 6 | Bộ lỗi mới trên cell cha / tên chân (`new_old`) | 0–180 bộ / 0–70 tên | **CHƯA KIỂM** (chưa có STA cuối của `V1`) | **CHƯA KIỂM** |
| 7 | Bộ lỗi trên cell vừa sinh / tên chân (`new_new`) | 0–180 bộ / 0–60 tên | **CHƯA KIỂM** (chưa có STA cuối của `V1`) | **CHƯA KIỂM** |
| 8 | Buffer mới / tổng buffer (`buffers`) | 0–88 / 9.350–9.438 | **CHƯA KIỂM** (gãy trong `repair_design` ở Iteration 25000+ khi counter log RSZ đang ở `Buffers = 1, Resized = 1`; chưa hoàn tất repair) | **CHƯA KIỂM** |
| 9 | Net thuộc 315 bị tách thêm (`split`) | 0–72 | **CHƯA KIỂM** (counter log RSZ trước khi gãy ghi `Nets repaired = 6`, nhưng bước repair gãy, chưa có snapshot `repair.json.gz`/`final.json.gz`) | **CHƯA KIỂM** |
| 10 | Diode mới / tổng diode (`diodes`) | 0–82 / 2.505–2.587 | **CHƯA KIỂM** (chưa chạy tới vòng sửa antenna sau DRT; ở `before-repair` vẫn là `0 / 2.505`) | **CHƯA KIỂM** |
| 11 | `Setupmin` / `holdmin` chín góc (`timing`) | 3,8–4,8 ns / 0,005–0,060 ns | **CHƯA KIỂM** (chưa có STA cuối; ở cha stage 07 `V0`: `4,585189246956795 ns` / `0,030370595786770115 ns`) | **CHƯA KIỂM** |
| 12 | Worst ratio slew / cap trong vùng sửa (`ratios`) | 1,0–2,3 / 1,0–1,7 | **CHƯA KIỂM** (chưa có STA cuối; ở cha stage 07 `V0` trong vùng 315 net: `1,85845390955607096` / `1,350946704284150836853137775`) | **CHƯA KIỂM** |
| 13 | Net bảo vệ đổi wire so cha sau DRT/cuối (`protected_wire`) | 0–220, trong đó 0–15 clock | **CHƯA KIỂM** (chưa chạy tới DRT; tại 3 mốc trước DRT `locked`/`init`/`before-repair` là `0 / 0`) | **CHƯA KIỂM** |
| 14 | Cổng cell cũ/terms/guide/PDN (`hard_invariants`) | Dự báo 0 sai khác bị cấm | **CHƯA KIỂM** ở cuối chuỗi (đã PASS `0` sai khác tại 3 mốc `locked`, `init`, `before-repair`; còn 7 mốc từ `repair` đến `final` chưa chạy) | **CHƯA KIỂM** |
| 15 | Antenna/routing/disconnected cuối (`final_clean`) | Dự báo 0/0; 0; 0 | **CHƯA KIỂM** (antenna baseline cha = `0/0`; chưa chạy tới `CheckAntennas`, `Checker.TrDRC`, `Checker.DisconnectedPins` cuối) | **CHƯA KIỂM** |
| 16 | GRT/DRT/RCX/STA và signoff (`chain`, `signoff`) | Chưa biết hoàn tất; kỳ vọng hoàn tất nếu qua tiền kiểm | **CHƯA KIỂM** (đã qua tiền kiểm, `T045Parent`, `T045BaselineRCX`, `T045BaselineSTA` và `GRT -start_incremental`; gãy tại `repair_design` trước `DPL/GRT-end/DRT/RCX/STA/signoff`) | **CHƯA KIỂM** |

Tổng hợp chấm 16 hàng của `prediction.md` (và 21 khóa của `prediction.json` trong `collection.json`): **`0` ĐÚNG, `0` SAI, `16` CHƯA KIỂM**.

### 9.4. Số điện đối chứng cha stage 07 (`V0`) và so sánh tập vi phạm từng chân với cha stage 07 và với `T042-d` (Giao thức bước 4)

#### 9.4.1. So sánh ứng viên sau ECO 1 (`V1`) với cha stage 07 (`V0`) và với `T042-d`

Do lượt `soc-T045-1` gãy tại `repair_design` trong bước `04-soc-t045repair` và chưa chạy tới `OpenROAD.RCX` / `OpenROAD.STAPostPNR` cuối:

- Tập vi phạm sau ECO 1 (`V1`): **CHƯA KIỂM** (không tồn tại báo cáo STA cuối của ứng viên `soc-T045-1`; không gán `0`).
- So `V1` với cha trực tiếp stage 07 (`V0`): các tập `V1 ∩ V0`, `V0 − V1`, `V1 − V0`, hiệu số bộ `|V0| − |V1|`, quan hệ tập con `V1 ⊂ V0`, số bộ vi phạm mới trên cell cũ (`new_on_old_cells`) và trên cell mới (`new_on_new_cells`), số chân slew/cap ở `max_ss` và 9 góc, `setupmin`, `holdmin`, và trạng thái 5 net clock của `V1` đều là **CHƯA KIỂM**.
- So `V1` với nền `T042-d`: các tập `V1 ∩ V_d42`, `V_d42 − V1`, `V1 − V_d42`, quan hệ co tập hay sinh vi phạm mới của `V1` so với `T042-d` đều là **CHƯA KIỂM**.

#### 9.4.2. Kết quả đo mới trên cha stage 07 (`V0`, từ `02-soc-t045baselinercx` và `03-soc-t045baselinesta`) và đối chiếu với cha stage 07 / Probe 2 lịch sử / `T042-d`

Bước `02-soc-t045baselinercx` và `03-soc-t045baselinesta` đã hoàn tất trọn vẹn trước khi bước `04-soc-t045repair` gãy, cung cấp phép đo RCX 3 góc RC và STA 9 góc thật cho cha stage 07 (`V0`, lưu tại `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/runs/soc-T045-1/03-soc-t045baselinesta/baseline-registration.json` và `5.211` file report trong `03-soc-t045baselinesta/`):

- **Các con số chính của `V0` (cha stage 07):**
  - Tại góc `max_ss_100C_1v60`: slew thô = **`504`**, slew ngoài 208 ngoại lệ = **`296`** (trong vùng sửa 315 net: **`293`**), cap = **`285`** (trong vùng sửa 315 net: **`227`**).
  - Tổng số bộ `(corner, check, pin)` vi phạm ngoài 208 ngoại lệ slew qua 9 góc: **`|V0| = 2.563` bộ** (`737` bộ slew + `1.826` bộ cap), trên **`560` tên chân duy nhất** và **`327` tên net duy nhất**.
  - Timing 9 góc của `V0`: **`setupmin = 4,585189246956795 ns`** (tại `max_ss_100C_1v60`, ngưỡng ≥ `4,0 ns`), **`holdmin = 0,030370595786770115 ns`** (tại `max_ff_n40C_1v95`, ngưỡng ≥ `0,010 ns`), **`0` path setup âm và `0` path hold âm** ở cả 9 góc.

Bảng chi tiết 9 góc của cha stage 07 (`V0`) từ `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/runs/soc-T045-1/03-soc-t045baselinesta/`:

| Góc | Slew thô | Slew ngoài 208 ngoại lệ (trong 315 net) | Cap toàn chip (trong 315 net) | Setup slack (ns) | Hold slack (ns) | Worst slew ngoài ngoại lệ: chân, actual / limit ns (ratio) | Worst cap toàn chip: chân, actual / limit pF (ratio) | Worst cap trong 315 net: chân, actual / limit pF (ratio) |
|---|---:|---:|---:|---:|---:|---|---|---|
| `nom_tt_025C_1v80` | 218 | 10 (10) | 223 (174) | `11,820937452364491` | `0,2230471426244718` | `g_tensor_sram.u_tensor_ram.g_bank[6].u_macro/din0[26]`: `0,82703179121017456 / 0,75` (`1,102709054946899413333333333`) | `g_tensor_sram.u_tensor_ram.g_bank[7].u_macro/dout0[7]`: `0,04226034507155418 / 0,02755999937653542` (`1,533394268054107159171311222`) | `wire4572/X`: `0,26695975661277771 / 0,20000000298023224` (`1,334798763173837010386031086`) |
| `nom_ss_100C_1v60` | 439 | 231 (230) | 225 (176) | `4,912113521639746` | `0,7076281982889464` | `g_tensor_sram.u_tensor_ram.g_bank[6].u_macro/din0[26]`: `1,32776665687561035 / 0,75` (`1,7703555425008138`) | `g_tensor_sram.u_tensor_ram.g_bank[7].u_macro/dout0[7]`: `0,04234534502029419 / 0,02755999937653542` (`1,536478446234908532688673065`) | `wire4572/X`: `0,26670077443122864 / 0,20000000298023224` (`1,333503852285387336274454898`) |
| `nom_ff_n40C_1v95` | 208 | 0 (0) | 220 (171) | `14,51653949246597` | `0,04173905783584886` | Không có (0 chân) | `g_tensor_sram.u_tensor_ram.g_bank[7].u_macro/dout0[7]`: `0,04220234602689743 / 0,02755999937653542` (`1,531289803396312922088708618`) | `wire4572/X`: `0,26715677976608276 / 0,20000000298023224` (`1,335783878925682891767116410`) |
| `min_tt_025C_1v80` | 208 | 0 (0) | 103 (74) | `12,096418431523496` | `0,23160740647564243` | Không có (0 chân) | `g_tensor_sram.u_tensor_ram.g_bank[7].u_macro/dout0[7]`: `0,03855092078447342 / 0,02755999937653542` (`1,398799769832203592254407951`) | `wire4572/X`: `0,24781779944896698 / 0,20000000298023224` (`1,239088978780970286041382275`) |
| `min_ss_100C_1v60` | 385 | 177 (177) | 103 (74) | `5,551793848453887` | `0,7320073643315752` | `g_tensor_sram.u_tensor_ram.g_bank[6].u_macro/din0[26]`: `1,20166945457458496 / 0,75` (`1,602225939432779946666666667`) | `g_tensor_sram.u_tensor_ram.g_bank[7].u_macro/dout0[7]`: `0,03863592073321342 / 0,02755999937653542` (`1,401883948013004602927059118`) | `wire4572/X`: `0,24755881726741791 / 0,20000000298023224` (`1,237794067892520611929806087`) |
| `min_ff_n40C_1v95` | 208 | 0 (0) | 101 (72) | `14,766378759923034` | `0,05127609593170974` | Không có (0 chân) | `g_tensor_sram.u_tensor_ram.g_bank[7].u_macro/dout0[7]`: `0,03849292173981667 / 0,02755999937653542` (`1,396695305174409355171805347`) | `wire4572/X`: `0,24801479279994965 / 0,20000000298023224` (`1,240073945521206487868484106`) |
| `max_tt_025C_1v80` | 231 | 23 (23) | 284 (226) | `11,644491922516645` | `0,20729574199481993` | `g_tensor_sram.u_tensor_ram.g_bank[6].u_macro/din0[26]`: `0,85942757129669189 / 0,75` (`1,145903428395589186666666667`) | `g_tensor_sram.u_tensor_ram.g_bank[7].u_macro/dout0[7]`: `0,04356410354375839 / 0,02755999937653542` (`1,580700454617893143837220951`) | `wire4572/X`: `0,26999232172966003 / 0,20000000298023224` (`1,349961588532304905472053196`) |
| `max_ss_100C_1v60` | 504 | 296 (293) | 285 (227) | `4,585189246956795` | `0,6854508266110253` | `g_tensor_sram.u_tensor_ram.g_bank[6].u_macro/din0[26]`: `1,39384043216705322 / 0,75` (`1,85845390955607096`) | `g_tensor_sram.u_tensor_ram.g_bank[7].u_macro/dout0[7]`: `0,04364910721778870 / 0,02755999937653542` (`1,583784767968882625983920881`) | `wire4572/X`: `0,26973330974578857 / 0,20000000298023224` (`1,348666528632245501806494260`) |
| `max_ff_n40C_1v95` | 208 | 0 (0) | 282 (225) | `14,356429340575245` | `0,030370595786770115` | Không có (0 chân) | `g_tensor_sram.u_tensor_ram.g_bank[7].u_macro/dout0[7]`: `0,04350610449910164 / 0,02755999937653542` (`1,578595989960098906754618348`) | `wire4572/X`: `0,27018934488296509 / 0,20000000298023224` (`1,350946704284150836853137775`) |

- **So tập vi phạm của `V0` (cha stage 07) với các mốc tham chiếu:**
  1. **So `V0` với chính cha stage 07 (self-check trong `baseline-registration.json`):** `|V0 ∩ V0| = 2.563`, `|V0 − V0| = 0` (removed `0`, added `0`), `new_violation_count = 0` (`new_on_old_cells = 0`, `new_on_new_cells = 0`), `strict_subset = false`, `clock_status = "PASS"` (`156` phép so trên `5` net clock, `0` xấu đi, `0` lệch độ phủ).
  2. **So `V0` (cha stage 07 trước `FillInsertion`) với Probe 2 sau `FillInsertion` lịch sử (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/15-openroad-stapostpnr/`):** Dù 3 file SPEF mới của cha stage 07 nhỏ hơn ~10,3 MB mỗi file và khác SHA-256 so với 3 file SPEF sau filler (do chưa có `432.618` cell hoàn thiện không nối net tín hiệu), toàn bộ **`54/54` metric STA có `delta_from_historical = 0`** và hai tập vi phạm trùng khít tuyệt đối (`reference_count = 2.563`, `measured_count = 2.563`, `retained = 2.563`, `removed = 0`, `added = 0`, `strict_subset = false`).
  3. **So `V0` (cha stage 07) với nền `T042-d` (`/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/02-soc-t044h1baselinesta/`, `|V_d42| = 2.664` bộ):**
     - `|V_d42| = 2.664`, `|V0| = 2.563`, mức giảm tổng số bộ `|V_d42| − |V0| = 101` bộ.
     - `|V0 ∩ V_d42|` (giữ lại): **`2.206` bộ**.
     - `|V_d42 − V0|` (hết vi phạm so với `T042-d`): **`458` bộ**.
     - `|V0 − V_d42|` (sinh vi phạm mới so với `T042-d`): **`357` bộ** trên **`99` tên chân duy nhất** (`238` bộ slew + `119` bộ cap), gồm **`214` bộ trên `74` tên chân thuộc cell cũ của `T042-d`** (`170` bộ slew/`61` chân + `44` bộ cap/`13` chân) và **`143` bộ trên `25` tên chân thuộc cell mới do Probe 2 sinh ra** (`68` bộ slew/`25` chân + `75` bộ cap/`10` chân đầu ra `X`).
     - Kết luận so tập `V0` với `T042-d`: **`V0 ⊂ V_d42` là SAI (`strict_subset = false`)** — tổng số bộ vi phạm giảm `101` nhưng không co tập thuần túy mà sinh `357` bộ vi phạm mới trên `99` chân.

### 9.5. Đã kiểm, chưa kiểm và lỗi gặp phải trong phiên thu kết quả (Giao thức bước 5)

**Đã kiểm (bằng đọc trực tiếp file và chạy Python chỉ đọc, bên thu kết quả là Gemini qua `agy` theo quyết định Q5'):**
- Đọc toàn bộ `/home/quanpham071204/soc-teleport/AI/AGENTS.md`, `/home/quanpham071204/soc-teleport/AI/T045-YEUCAU.md`, `/home/quanpham071204/soc-teleport/AI/T045-DE.md`, `/home/quanpham071204/soc-teleport/AI/T045-RASOAT-DE.md` (gồm quyết định `DUYỆT_ECO1` và mục *"Sửa Q2 và Q5"*), `/home/quanpham071204/soc-teleport/AI/T045-BAOCAO.md`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/prediction.md` và giao thức E1–E6 tại `/home/quanpham071204/soc-teleport/AI/T044-H1-RASOAT-DE.md`.
- Xác nhận trạng thái kết thúc của `soc-T045-1` từ `container-inspect.json`, `started.txt`, `finished.txt`, `invocation.json`, `quota.json`, `supervisor-result.json`, `guardian-result.json`, `flow-exit.txt` (`2`), `supervisor-exit.txt` (`1`), `collector-exit.txt` (`1`), `memory.jsonl` (`318` mẫu liên tục, không khoảng hở, không chạm ngưỡng C5), `kernel-before.txt`/`kernel-after.txt` (`0` dòng OOM, `OOMKilled = false`), `console.log`, `flow.log`, `error.log` và `04-soc-t045repair/soc-t045repair.log`.
- Xác nhận quan hệ thời gian `committer_epoch (1795094301) < started (1795095871,771887)` trên lượt chạy thật.
- Xác nhận điểm gãy chính xác tại `repair_design` trong bước `04-soc-t045repair` (`[ERROR ODB-0370] Attempt to disconnect iterm of dont_touch instance _36449_`) và truy nguyên cấu trúc nhánh cascade `_16611_` (driver `_36449_/Y`, tải khóa `max_cap102/A` lái `net10884`) trong `parent.json.gz` và `forest-stage07.json`.
- Chạy chỉ đọc (vào thư mục tạm `/tmp`) cổng điện mới `audit_electrical_t045.py` / `evaluate_t045.py`, `register_baseline()`, `selector_t045.forest()`, `check_annotation_t045.py`, `audit_t045.audit()` (trên 3 snapshot `locked`, `init`, `before-repair`) và `collect_t045.collect()`; xác nhận cổng mới không sập và tái lập khớp 100% với `baseline-registration.json`, `locked.json`, `init.json`, `before-repair.json` và `collection.json`.
- Kiểm SHA-256 của `399/399` file đóng băng thuộc repo trong `manifest.json`, SHA-256 của 3 file SPEF baseline mới (`02-soc-t045baselinercx`) và 5 file ODB trong `04-soc-t045repair`.
- Đếm và kiểm đầy đủ 54 metric STA, bảng 9 góc toàn chip và trong vùng 315 net, cùng các phép so tập của `V0` (cha stage 07) với chính nó, với Probe 2 sau filler lịch sử và với `T042-d`.

**Chưa kiểm (mọi mục sau điểm gãy hoặc ngoài phạm vi chỉ đọc trong sandbox được giữ nguyên là `CHƯA KIỂM`, không gán `0`):**
- Toàn bộ các bước trong `04-soc-t045repair` sau điểm gãy `ODB-0370` tại `repair_design`: hoàn tất `repair_design`, snapshot/audit `repair`, `detailed_placement -max_displacement 225`, `check_placement`, audit `placement`, `global_route -end_incremental`, audit `pre-drt`, `detailed_route` (DRT chính), audit `post-drt`, kiểm và sửa antenna sau DRT, audit `antenna-final`, `h1_restore`, audit `restored` và `write_views`.
- Toàn bộ các bước OpenLane sau `04-soc-t045repair`: `OpenROAD.CheckAntennas`, `Checker.TrDRC`, `Odb.ReportDisconnectedPins`, `Checker.DisconnectedPins`, `Odb.ReportWireLength`, `Checker.WireLength`, `OpenROAD.FillInsertion`, `Odb.CellFrequencyTables`, `SoC.T045FinalAudit`, `OpenROAD.RCX` cuối và `OpenROAD.STAPostPNR` (`T045FinalSTA`) cuối.
- Tập vi phạm `V1` sau ECO 1, mọi phép so tập của `V1` với `V0` và với `T042-d`, câu hỏi `V1` có co tập (`V1 ⊂ V0`) hay sinh vi phạm mới không, và cả **16/16 hàng dự báo** trong `prediction.md`.
- Nội dung bên trong hai file ODB chẩn đoán `failure.odb` và `failure-status-restored.odb` bằng OpenDB/OpenROAD (vì giao thức cấm mở container/OpenROAD; chỉ băm SHA-256 và kiểm kích thước trên host).
- Băm lại trực tiếp `931` file dưới `/home/quanpham071204/m6-pdk/` từ bên trong sandbox của phiên thu kết quả (sandbox chặn đọc ngoài workspace; phần này chỉ ghi nhận theo `changed_inputs = []` mà supervisor host đã kiểm trong `supervisor-result.json`, còn tự kiểm trực tiếp trong sandbox là **CHƯA KIỂM**).
- Signoff KLayout DRC, Netgen LVS, Magic DRC ngoài macro, kiểm chứng chức năng `make soc-test` trên ứng viên T045 và việc đạt tiêu chí `(a)–(e)`.

**Lỗi đã gặp trong phiên thu kết quả và cách xử lý:**
1. Gọi `verify_frozen(manifest)` trực tiếp trong sandbox của `agy` gặp `FileNotFoundError` tại `/home/quanpham071204/m6-pdk/volare/.../sky130_ef_io.lef` vì sandbox tiêu chuẩn chỉ cho phép đọc trong workspace `/home/quanpham071204/soc-teleport` và `/tmp`. Đã xử lý bằng cách không vượt sandbox, tách kiểm trực tiếp `399/399` file thuộc workspace (khớp 100%), đối chiếu `changed_inputs = []` của supervisor host và ghi rõ `931` file ngoài workspace là `CHƯA KIỂM` trực tiếp từ sandbox.
2. Khi chạy một-liner Python ban đầu kiểm `_36449_` trong `selector.json`, gặp `KeyError: 'drivers'` vì danh sách `drivers` và `loads` được lưu trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/forest-stage07.json` (còn `selector.json` lưu `roots`, `children`, `targets`). Đã đọc đúng `forest-stage07.json` và `target-anchors.json`.
3. Khi so trực tiếp đối tượng dict trả về trong RAM của `register_baseline()` với `json.loads(baseline-registration.json)`, gặp `AssertionError` do danh sách bộ vi phạm trong RAM là `tuple` còn đọc từ JSON là `list`. Đã so nội dung file JSON xuất ra thư mục tạm với `baseline-registration.json` và xác nhận trùng khít từng byte (`568.514` byte).
