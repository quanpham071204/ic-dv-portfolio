# T052-fix4-I6B — codexB, H-B theo luật v3

- Gốc `2632e6c`; chỉ thêm 5 module I6B/v3 và báo cáo này; mọi file đã commit giữ nguyên, kể cả NOTES theo lệnh cấm sửa file cũ của phiên này.
- Luật v3 đã khớp SHA `6ce8d95c6fc7a4449052dcb33e8d2764dba7d1abde625456208ee5c4c3b35c47`; đây là luật đổi **sau khi thấy số**. I5B/v2 giữ nguyên **FAIL**, không tuyên bố lại.
- Scratch duy nhất: `~/t052-fix4-I6B-scratch/`; I4B/I5B/I4-ref/nguồn upstream/bằng chứng chỉ đọc. Không gọi Docker/EDA/socket, không tag/full/DRT/Magic.
- Runner `run_fix4_i6b.py`: `prepare`, `measure-c`, `measure-b600`, `measure-b560`, `evaluate`, `report`, `self-test`; có `--stage all --dry-run`.
- Guard `fix4_i6b_common.py`, worker `container_exec_i6b.py`, evaluator `evaluate_fix4_v3.py`, self-test `test_fix4_i6b.py`; không sửa evaluator/worker cũ.
- Tái dùng đúng ODB B600/B560 lượt4, không chèn lại; kiểm output-seal cả cây và SHA từng view/guide. C là K1_39 SHA `13bb788457980ec6b315f0fc7890f35e09915cdec15218f51fed420ba0eed129`.
- Guide chọn cố định `sta/nom_ss_100C_1v60/fresh.guide` của từng ODB, đã được worker replay cũ ghi vào source_hashes và niêm phong; không dùng guide GRT toàn chip phụ I5B.
- **Phép đo vật lý mới chỉ là antenna I6B**. R1–R3/R5/R6 được tính lại bằng nguyên hàm production v2 trên audit/STA đã niêm phong; không giả là STA mới.
- Tập kiểm B600=995 net (642 output+353 nền), B560=1076 (723+353); C=353 tên còn tồn tại trong hợp hai tập. Không net nào bị bỏ vì thiếu guide/không có số.
- Rút tập từ 320 mapping, toàn bộ buffer input/output, journal insert và delta terminal; thêm mọi net tín hiệu nối 15 cell swap vì đổi master có thể đổi cap đầu vào dù topology giữ nguyên.
- Pre-spec ghi **đủ tên và lý do từng net**, SHA mapping/journal/ODB/guide/mã/luật, UTC và protocol trước container đầu; sidecar SHA; worker kiểm lại trước/sau tác vụ và request SHA trước OpenROAD.
- Pre-spec execution SHA `51a580c223bb7132bc8ffbc58313af058384728f45e0bd60710312944c0b2ac9`, UTC `2026-11-29T17:32:42.241965+00:00`; đã ghi, chưa container nào chạy.
- Đăng ký **0 biến thể bổ sung**, không có B600-ARE; không repair diode hay reroute. Không đổi tập sau số đo; biến thể không đăng ký bị từ chối.
- Quy trình: nạp ODB → đặt routing layers giống nguồn → `read_guides` → xuất native segments trước → `check_antennas -verbose -report_file` → native segments sau → bỏ phiên RAM.
- **Chứng minh nguồn**: commit `edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6`; ba C++ đã kiểm SHA với provenance tại `~/t052-fix4-I4A-scratch/attempts/attempt-2/fix2-analysis/sources/`.
- `GlobalRouter.cpp:1938` readGuides chỉ dựng segment từ box, cập nhật via/merge/usage; `:1857` initGridAndNets dựng metadata; không gọi `globalRoute/findRouting` là đường tìm route tại `:259/:441`.
- `GlobalRouter.cpp:2241` tái tạo dbGuide từ đúng box đầu vào trong RAM; `:226/:2030` haveRoutes/loadGuidesFromDB dùng route có sẵn. `global_route -guide_file` là **xuất guide sau route**, không là nạp guide, nên không dùng.
- `AntennaChecker.cc:1046` chọn GRT có sẵn, gọi makeNetWires rồi destroyNetWires; `GlobalRouter.cpp:408` và `RepairAntennas.cpp:142` mã hóa segment/pin-access thành dây tạm, không chạy router.
- Như vậy phép đo không tìm lại route ngoài ECO. Runtime bắt buộc so **toàn bộ** native segments trước/sau (kể cả ngoài ECO), cell snapshot/topology và SHA input; sai khác là ERROR. Không xuất ODB/views mới.
- **Hạn chế:** box guide mất một phần chi tiết route nội bộ; readGuides tái dựng via/merge và ghi lại guide trong RAM, không chứng minh segment tái dựng giống từng bit route nội bộ cũ. Đây là phép đo GRT từ guide, không là DRT/signoff.
- `AntennaChecker.cc:740` với verbose+report_file ghi cả net sạch; dùng flag `(VIOLATED)` do engine tính trước làm tròn, không tự so tỷ số in hai chữ số. [CLI chính thức](https://openroad.readthedocs.io/en/latest/main/src/ant/README.html).
- Một net thiếu guide/native segment/Pin/Layer/tỷ số hữu hạn → giá trị null/CHƯA KIỂM và R4′ FAIL; chỉ một ECO vi phạm cũng FAIL. Nền ngoài tập và C chỉ tham khảo, không cứu ECO vi phạm.
- Evaluator giữ R1–R3/R5/R6/ngưỡng float thô, L70 gốc và clock so K1 để tham khảo; R4′ mới không dùng phép tập-con antenna v2. Không xuất verdict v3 nếu chưa có measurement mới đúng pre-spec.
- Container ghim digest OpenLane2.3.10, kiểm binary OpenROAD `edf00dff`; `flock ~/.openlane.lock`, `--read-only --network=none --pull=never`, chỉ `/out` trong scratch I6B được rw; bind thiếu nguồn thì lỗi, không tự tạo nguồn cũ.
- Sau container kể cả exit lỗi và khi kết thúc: kiểm mã/input, luật, protected4/evidence9, seal nguồn; seal output và cả kết quả chấm. Thiếu/đổi tệp hoặc lỗi pipeline vô hiệu verdict, xuất `results.json/md` cùng lỗi.
- **Đã kiểm:** self-test **30/30 mới +23/23 v2**, gọi production R4′ với 1 ECO vi phạm, thiếu 1 net, nền vi phạm; thêm ca tỷ số làm tròn, NaN, alias/thiếu section, đổi route/hash/tập, preview và lỗi hash cuối dry-run.
- **Đã kiểm:** `py_compile` **5/5**, không ghi cache vào repo; kiểm symbol worker/evaluator; 4.048 file tracked gốc không đổi SHA; hash luật, protected và evidence khớp.
- **Đã kiểm:** production non-antenna trên B600/B560 thật đều R1/R2/R3/R5/R6=True; chỉ là kiểm dữ liệu niêm phong, `offline_v3_pass=null`. Chi tiết trong `checks/non-antenna-only.json`.
- Dry-run cuối exit0: **1661 input +191 host hash**, protected4/evidence9 khớp; in đúng3 lệnh container, không chạy Docker. Log `checks/{dry-run,prepare}.*.log`; pre-spec execution tại `registration/pre_spec.json` và `.sha256`.
- Lỗi gặp: gọi test I5B trực tiếp đụng đường dẫn temp ghi cứng sang scratch cũ, bị EROFS chặn; sửa harness mới import suite và chuyển cả temp root/reporter sang I6B, giữ mã cũ và log lỗi nguyên vẹn.
- Lỗi phòng ngừa/sửa: return sớm dry-run có thể che lỗi hash trong finally → trả mã sau finally; kết quả chấm chưa seal có thể bị báo lại → thêm score-seal và kiểm trước report; section bị cắt → null/FAIL.
- Preview v1 đã lưu nguyên tại `checks/preview-v1/` trước hoàn thiện guard; không phải registration execution, chưa có container nào chạy. Chứng minh nguồn tại `checks/source-proof.json`.
- **CHƯA KIỂM:** binding/runtime OpenROAD mới, giá trị/coverage antenna I6B, native invariance thực, kết quả v3 chính thức, pin-access/SRAM API, DRT/RCX/Magic, antenna sau DRT và mô hình hiệu chuẩn.
- PASS v3 chỉ là sàng lọc offline, không là PASS `gates.json`; H-B còn xung đột `plan.json:529`. Kiểm sau DRT vẫn bắt buộc tại r4.
- Commit qua `GIT_INDEX_FILE=~/t052-fix4-I6B-scratch/I6B.index`, commit-tree/update-ref bằng git common `~/soc-teleport/.git`; không thêm đề I4 untracked, không dòng ghi công AI, không push.
- **Một lệnh chính xác Claude chạy:**
```bash
python3 -B /home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/openlane/soc/t052fix4/run_fix4_i6b.py --stage all
```

DONE-codexB-I6B

## I6B-FIX1 — parser sau lượt 1 thật

- HEAD nhận việc `1878a30`; lỗi lượt 1 ở `_00482_`: tìm chuỗi con `nan` trên toàn section khớp master `sky130_fd_sc_hd__nand3_1`. C đã chạy `check_antennas`: **186 net / 191 pin vi phạm**, chưa có measurement hoàn chỉnh hay verdict I6B.
- Chỉ sửa parser I6B và self-test: parse token của từng trường ratio/area bằng `float` rồi `number`/`math.isfinite`; không xét tên net/pin/master/layer. Trường số lỗi, âm, NaN/Inf hoặc overflow vẫn bị từ chối, kể cả trường chưa ghép đủ cặp; section thiếu/rỗng vẫn null.
- Rà cả parser report/geometry và các guard JSON/number dùng chung: không còn kiểm NaN/Inf trên toàn thân report; geometry chỉ kiểm token tọa độ, JSON/number kiểm giá trị số. Phát hiện thêm bẫy tên master `(VIOLATED)`: chỉ đọc cờ engine từ dòng `Required ratio`, giữ nguyên quyết định trước làm tròn của engine.
- Ca mới: ba master nand thật; tên `info`/`inf`/`infinity`/`nan` ở cả net/pin/master/layer; NaN/Inf có dấu/hoa thường, overflow `1e999`, token lỗi/âm, trường số rời, số hữu hạn dạng exponent và tên master `VIOLATED`. Các ca âm vẫn FAIL.
- Đã lưu nguyên lượt 1 vào `~/t052-fix4-I6B-scratch/attempts/attempt-1/`: **47 tệp / 117549235 byte** runtime/registration/checks/results, thêm **107 tệp nguồn** khớp SHA đăng ký và bản sao `T052-I6B-run1.log`. Không xóa bằng chứng cũ; manifest SHA `abf42171e761ae6b89c67d294fc1e0c328517bb2d0aac5edb0d63fdad88d9dc3`.
- Parse lại **offline** báo cáo C đã lưu: 30134 section, đúng **186 net vi phạm**; before/after.segments bằng nhau từng byte. Có **657 section rỗng** vẫn null, gồm ba tên trong tập C tham khảo (`net9827`, `net9834`, `net9841`). Không tái sử dụng báo cáo cũ thành measurement mới; không suy ra PASS ứng viên.
- Bắt buộc pre-spec mới do khóa SHA mã: `144fababa04a1bc8a8e5531aa416ffc3bc27b5596012182ee05f1e40e86e4ca1`, UTC `2026-11-29T17:42:06.057899+00:00`. So với lượt 1 chỉ đổi UTC, HEAD lúc đăng ký và SHA **hai tệp mã**. **Toàn bộ khối measurements giữ nguyên byte**, SHA `db5dd86197b6efb7aae04f607e5cbd023b33ec5870348a14e5e8393f5fd06650`; B600=995/B560=1076/C=353, tên/lý do/nguồn/guide/ngưỡng/luật/policy không đổi. Chứng cứ: `checks/fix1-registration-diff.json`.
- Đã kiểm: self-test **35/35 I6B +23/23 v2**, `py_compile` **5/5**, parse báo cáo thật offline, prepare và **dry-run exit0: 1661 input +191 host hash**, protected4/evidence9 và seal nguồn khớp; in đúng ba lệnh container. Log `checks/fix1-*`; không gọi Docker/EDA/socket. Commit qua `GIT_INDEX_FILE=~/t052-fix4-I6B-scratch/I6B-FIX1.index`, metadata chung, không chạm index mặc định/đề I4 untracked, không push.
- **CHƯA KIỂM:** runtime parser sửa trong container, measurement mới C/B600/B560 và verdict v3; DRT/RCX/Magic/signoff vẫn chưa kiểm. Giữ FAIL I5B/v2, xung đột plan.json:529 và mọi cổng cũ.
- **Lệnh chính xác Claude chạy lại** (lượt 1 đã archive, pre-spec mới đã đóng băng; runner sẽ đo lại C rồi B600/B560):
```bash
python3 -B /home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/openlane/soc/t052fix4/run_fix4_i6b.py --stage all
```

DONE-codexB-I6B-FIX1
