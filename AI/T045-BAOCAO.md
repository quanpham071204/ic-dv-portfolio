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
