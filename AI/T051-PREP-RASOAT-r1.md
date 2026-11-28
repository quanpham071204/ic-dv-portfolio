# T051 — Rà soát độc lập runner skip-PREP và chín file PREP

Ngày rà: 2026-11-22. Repo `/home/quanpham071204/soc-teleport`, nhánh `claude/keen-ptolemy-87e1d3`.
HEAD đã rà: `7354f17d4398ec6444ea5f7403770b51b74ccda5`; mốc diff `771c2d6`.
**Kết quả: FAIL phần PREP; thay đổi skip-PREP qua các kiểm tra offline bên dưới.** Chưa chạy sàng lọc, không có kết quả vật lý T051.
Đã đọc `AI/AGENTS.md`, toàn bộ `AI/T051-DE.md` (đối chiếu mục 3–8), `AI/T051-RUNNER-DE.md`, diff runner và đủ chín file được giao.
Đầu phiên `git status --short --branch` sạch. Chỉ tạo/ghi đè báo cáo này; không sửa mã, NOTES, index, nhánh hoặc HEAD; không Docker/OpenLane/OpenROAD/Magic, không mở tag thật.
Self-test theo yêu cầu có tạo Git fixture/commit trong thư mục tạm rồi tự xóa; không commit vào repo đang rà. Không gọi dịch vụ hay đọc tệp khóa/mật khẩu.

## 1. Các lỗi và điểm không khớp — mỗi mục một dòng

- F01 — SAI, chặn đường dẫn chưa kín: `SoC/openlane/soc/flow_t051.py:26–30` trả về ngay với tiền tố `SoC/`, bỏ qua kiểm `..`; probe AST thực cho `source_path('SoC/../../escape').resolve()` trả `/escape`, không thuộc `/work` (chỉ tạo đối tượng Path, không mở/ghi đường đó); cần áp cùng kiểm containment cho nhánh này trước khi có thể xác nhận giới hạn mount.
- F02 — SAI, thiếu kiểm constrained coverage: `SoC/openlane/soc/dryrun_t051.py:235` tạo `coverage.rpt`, nhưng `SoC/openlane/soc/measure_t051.py:459–498` không đọc/chấm nội dung ấy; probe chính hàm `report_integrity` bằng dữ liệu giả trong RAM có cảnh báo 99 unconstrained endpoints vẫn cho `coverage_missing=0`, `marker_hash_errors=0`, `guide_annotation_errors=0`; đây là lỗ hổng phép kiểm, chưa phải số đo ứng viên (đề `AI/T051-DE.md:126–128,173–175`).
- F03 — SAI, hậu kiểm chưa chứng minh giữ nhánh: `SoC/openlane/soc/flow_t051.py:217–221` chỉ so master/vị trí/hướng qua `got[:3]`; payload `SoC/openlane/soc/dryrun_t051.py:367` không mang kết nối, kiểm topology ở `:384–391` chỉ đếm một driver; không đối chiếu input_net/output_net/loads đã lưu tại `SoC/openlane/soc/insert_t051.py:303–306` sau 38/39/42, và proof equivalence tại `flow_t051.py:208–209` vẫn là proof trước các bước đó (đề `AI/T051-DE.md:98,102–103,142`).
- F04 — SAI nếu áp nguyên văn yêu cầu hiện tại “dữ liệu dùng buf_2” cho mọi dữ liệu: `SoC/openlane/soc/insert_t051.py:390` chọn macro_output=buf_2, data_short=buf_4, data_long/clock=clkbuf_8; `SoC/reports/m6-l2/soc-T051/plan.json:164` đăng ký QU=clkbuf_8; đây là khác biệt giữa câu yêu cầu hiện tại và đề, vì `AI/T051-DE.md:100,134` chủ động yêu cầu buf_4 cho ba delay và clkbuf_8 cho QU, không phải lỗi làm trái đề ở hai trường hợp ấy.

## 2. Việc 1 — diff `771c2d6..HEAD`, cờ `T051_SKIP_PREP`

Đã chạy thật `git diff 771c2d6..HEAD -- AI/run_t051_sangloc_all.sh` và đọc bản cũ bằng `git show 771c2d6:AI/run_t051_sangloc_all.sh`.
Trong phần này, số dòng không kèm tên là dòng của `AI/run_t051_sangloc_all.sh` hiện tại.

| Mục | Kết quả | Bằng chứng |
|---|---|---|
| Cờ không đặt giữ luồng cũ | ĐÚNG trong phạm vi tĩnh và fixture đã chạy | `:89` mặc định 0; `:2050–2052,2067–2079,2083–2086` chỉ vào nhánh mới nếu bằng chuỗi `1`; fixture `:1996–2004` kiểm không đặt/0/2, REP cũ bị chặn và cây mới vẫn chạy PREP → scope → B0 theo trace cũ. |
| Chỉ bỏ kiểm REP phải chưa tồn tại | ĐÚNG | `:2058` chỉ miễn `! -e $REP`; BAOCAO/RASOAT vẫn bắt buộc chưa có. `:733–751` còn chặn mọi bằng chứng trong REP ngoài prediction/gates/plan. |
| Bỏ agent PREP và phần chỉ phục vụ PREP | ĐÚNG | `:2071` mkdir chỉ nhánh cũ; `:2074–2079` bỏ PREP và scope riêng PREP. Không bỏ scope sau B0/collector (`:2092,2130`). Xóa biến DRUN không dùng; thêm chú thích ShellCheck không đổi hành vi. |
| Chín file thật đã tracked, sạch và đúng HEAD/index | ĐÚNG | Đã gọi đúng `check_prep(root)` trích từ helper trong RAM trên repo thật: PASS; `:736–747` kiểm file thường, blob/mode HEAD, index stage 0, SHA nội dung và executable bit. Không phải chỉ dựa `git status`. |
| Kiểm lại sau merge/preflight | ĐÚNG | `:2051,2069` kiểm hai lần; fixture `:1993–1995` sửa PREP trong mock preflight rồi xác nhận dừng trước B0. |
| Giữ cây/index sạch, kể cả untracked | ĐÚNG | `:2053,2056`; ca `:1991–1992` vẫn chặn untracked ngoài PREP. Cây thật sạch trước khi ghi báo cáo này. |
| Giữ kiểm tag chưa dùng | ĐÚNG về mã/fixture | `:2060`; `unused` ở `:925–931` kiểm run, marker/measure/verdict và container label. Chưa kiểm Docker thật. |
| Giữ idle và khóa chung | ĐÚNG về mã/fixture | `:2061`, thêm `:2084`; hàm `:920–924` không đổi, kiểm Docker trống và flock. Chưa gọi idle thật. |
| Giữ ram_ok và quota_ok | ĐÚNG về mã/fixture | `:2064–2065,2085,2087`; quota helper `:902`, RAM ≥10 GiB tại `:941–947`; chưa xác nhận RAM/quota nguồn chính chủ phiên chạy. |
| Giữ no_later_tags | ĐÚNG về mã/fixture | `:2080`; hàm `:933–939` không đổi; ca chặn `:1985–1990`. |
| Giữ đồng hồ tổng 9000 giây | ĐÚNG về mã/fixture | Chốt wall+monotonic trước B0 tại `:2082`; `remaining` lấy min hai đồng hồ tại `:903–905`; fixture `:1947–1950` assert cả hai còn >8990 và ≤9000 giây. |
| Không đổi các cổng/supervisor và chuỗi sau B0 | ĐÚNG | Python chỉ đọc đã so nguyên văn khối từ `quota_ok() {` tới trước `self_test() {`, và từ `if ! quota_ok; then status=CANNOT-VERIFY;` tới cuối main: hai khối bằng bản 771c2d6; toàn bộ prefix 367 ca cũ cũng nguyên văn. |
| Khi skip vẫn chặn các cổng lỗi | ĐÚNG về fixture | `:1982–1990` assert đúng thứ tự các cổng và từng lỗi unused/idle/RAM/quota/preflight/no_later_tags ngăn agent B0; dịch vụ đều mock. |

Không diễn giải “chỉ bỏ ba thứ” thành không được thêm kiểm: diff còn thêm hai prep-check và kiểm lại idle/RAM trước B0; đây là kiểm bổ sung, không phải gỡ cổng.

Các lệnh đã chạy lại, không lấy số từ NOTES/báo cáo cũ:

| Lệnh | Kết quả thực |
|---|---|
| `bash -n AI/run_t051_sangloc_all.sh` | ĐÚNG — exit 0, không output. |
| `shellcheck -S warning AI/run_t051_sangloc_all.sh` | ĐÚNG — exit 0, không cảnh báo; ShellCheck 0.9.0. |
| `bash AI/run_t051_sangloc_all.sh --self-test` | ĐÚNG — exit 0; `PASS: 418 fixture/mock cases; no Docker/EDA executable called`. |

Phân nhóm output thật: N1=31, N2=30, R1=141, R2=22, R3=22, R4=22, gate=90, plan=1, quota=8, skip-prep=51. Tổng **418 = 367 cũ + 51 mới**.
51 ca mới gồm 18 thiếu/dirty từng file, 8 biến thể index/mode/symlink/ẩn dirty, 7 bằng chứng cũ, 1 đường skip hợp lệ, 9 lỗi cổng, 1 untracked ngoài PREP, 1 sửa sau preflight và 6 trường hợp cờ cũ.
Các test này không chứng minh Docker/EDA/quota/lock thật hoạt động; không chạy main của runner.

## 3. Việc 2 — ngưỡng, plan và lệnh runner thật

| Mục | Kết quả | Bằng chứng |
|---|---|---|
| gates.json bằng hợp đồng runner hiện tại | ĐÚNG | Đã chạy `bash AI/run_t051_sangloc_all.sh --contract`, JSON-compare với gates.json: bằng toàn bộ, **204 metric rules** trên B0 và bảy phase. |
| Dừng khi cận trên slew hoặc cap >60 | ĐÚNG về luật | `SoC/reports/m6-l2/soc-T051/gates.json:886–892` đặt cả hai ≤60; runner `:640–653` kiểm từng vế; đề `AI/T051-DE.md:181`. |
| Mở xét full phải giảm ít nhất 291 slew và 224 cap | ĐÚNG về luật kết hợp, chưa có phép đo | gates `:878–885` giữ H7 ≥150/150 đúng đề `:179`; H9 ≤60/60 cộng kiểm nhất quán `AI/run_t051_sangloc_all.sh:695–700` buộc giảm≥351−60=291 và≥284−60=224. Không coi con số 150 là ngưỡng đủ mở full. |
| 0 UNKNOWN | ĐÚNG về luật | gates có unknown=0 ở mọi phase, G40 model_unknown=0 tại `gates.json:842–844`; runner `:621,640–653` chặn UNKNOWN/thiếu/null. |
| Đủ bảy phase | ĐÚNG về cấu trúc | Đã parse toàn plan: dry,BASE,C600,QS,QU,QC,G40; `plan.json:3,17,78,102,134,166,198`. |
| State/CTS/insertion/tail đăng ký | ĐÚNG về cấu trúc | dry/BASE 0 step; C600 d29/600/insertion off/13 ID; QS/QU/QC d36/1000/1 buffer/19 ID mỗi mẫu; G40 C600:checkpoint36/600/324 root/6 ID; xem `plan.json:4–99,103–199`. |
| G40 đủ neo/nhóm và khóa thuật toán | ĐÚNG | Đối chiếu độc lập T050: 324/324 neo và root_groups bằng nhau; `plan.json:202–864`; SHA insert thực khớp `:867–870`, hàm top-level có thật. |
| Hook nằm sau 36, trước 37/38; giữ 37/38/39 | ĐÚNG về mã/plan, CHƯA KIỂM binding thật | `flow_t051.py:161–163` dùng `+OpenROAD.RepairDesignPostGRT`; plan C600 `:90–96`, mẫu `:110–115`, G40 tail tương ứng; đã kiểm mỗi ID đúng một lần và thứ tự. |
| Tail không streamout/LVS/Magic | ĐÚNG về plan/mã | Đã kiểm toàn bộ step_ids không có ID cấm; mẫu giữ DRT, antenna42, disconnected, filler, RCX, STA (`plan.json:116–128`); runtime còn kiểm tại `flow_t051.py:167–170`. |
| `--check-plan` trên repo thật đã PASS | CHƯA KIỂM đạt — lệnh thật đang bị chặn | Lệnh và output ngay dưới; thiếu manifest B0, không thay bằng manifest T050 trên đĩa. |
| `--check-gate` trên hồ sơ thật đã PASS | CHƯA KIỂM đạt — cả tám phase bị chặn | B0 chưa có measure/verdict; phase sau thiếu thêm đăng ký/lifecycle. Không dùng 418 fixture để báo hồ sơ thật PASS. |

Lệnh thật đã chạy:

```text
bash AI/run_t051_sangloc_all.sh --check-plan /home/quanpham071204/soc-teleport
exit 3
CANNOT-VERIFY: missing/empty source: SoC/reports/m6-l2/soc-T051/manifest-324.json

bash AI/run_t051_sangloc_all.sh --check-gate /home/quanpham071204/soc-teleport B0 ''
exit 3
CANNOT-VERIFY: gate diagnostics for B0:
verdict.json / measure.json: No such file or directory
```

Đã gọi thật cùng `--check-gate ROOT PHASE 2026-11-22T00:00:00Z` cho từng dry/BASE/C600/QS/QU/QC/G40: **7/7 exit 3, CANNOT-VERIFY**; timestamp chỉ là tham số kiểm offline, không phải đăng ký thật.
Không có manifest/measure/verdict B0 là đúng trạng thái chưa chạy; không ghi lỗi này thành FAIL vật lý hay tự tạo hồ sơ để làm lệnh qua.
Kiểm phụ trong RAM: trích đúng helper, chỉ thay đọc đường manifest B0 chưa có bằng nội dung manifest T050; `check_plan` trả thành công, xác nhận schema/ID/neo trong điều kiện fixture. Đây **không phải** `--check-plan` PASS trên repo thật, không phải B0/replay mới.
Runner chỉ cung cấp căn cứ xét full; đề `AI/T051-DE.md:14–15,186–187` không cấp phép mở full/Magic.

## 4. Đối chiếu riêng chín file và các yêu cầu an toàn

| File/mục | Kết quả | Bằng chứng |
|---|---|---|
| `flow_t051.py` | SAI ở F01/F03; cấu trúc phase ĐÚNG | Runtime chỉ vào main; kế thừa SoCT040 và hook đúng đoạn (`:107–193`); G40 kiểm C600 PASS/seal/checkpoint (`:63–82`); vẫn thiếu guard nhánh đường dẫn và hậu kiểm kết nối. |
| `insert_t051.py` | ĐÚNG về cơ chế tĩnh; CHƯA KIỂM topology/site thật | Map theo functional sinks (`:74–118`), site/halo/row (`:121–169`), reconnect và PG (`:223–257`), proof co buffer tại `:423–431`; chỉ được flow gọi ở hook nêu trên, dry thử trên scratch theo đề. |
| Clock dùng clkbuf_8 | ĐÚNG về lựa chọn | `insert_t051.py:390`; QC `plan.json:196`; clock map theo sink, không hardcode max_length6 (`insert_t051.py:109–117`). |
| Dữ liệu macro/QS dùng buf_2 | ĐÚNG | `insert_t051.py:390`; `plan.json:132`; không fallback buf_1 tại `insert_t051.py:169`. Nếu đòi mọi dữ liệu buf_2 thì SAI như F04. |
| Không cầu met5, không thêm AND-gating | ĐÚNG về mã tĩnh | Toàn insert chỉ tạo buf/clkbuf (`:204,223–245,390`), swap cùng họ theo whitelist/hàm Liberty (`:391–419`); không có lệnh tạo cầu/routing cưỡng bức hay AND mới. `dryrun_t051.py:67–68` cho met5 trong RC routing thông thường, không phải cầu met5 xuyên macro. Chưa chạy chứng minh runtime. |
| `measure_t051.py`: thiếu đo=null | ĐÚNG ở reducer đã thử; không chứng nhận mọi coverage | Khởi tạo toàn metric=None (`:428`), bắt lỗi (`:440–444`), finish null/CANNOT-VERIFY/CHƯA KIỂM (`:362–418`); bốn probe AST với antenna thiếu/null/bool/NaN đều giữ null và chặn; write được thay bằng dict RAM, không ghi hồ sơ. F02 là trường hợp thiếu coverage chưa được nhận diện. |
| Clock thiếu hai tập không giả 0 | ĐÚNG ở phép đã thử | `measure_t051.py:124–132`; gọi `clock_pair({}, {})` thật trong namespace AST trả UNKNOWN, regression_count=null, CHƯA KIỂM. |
| `dryrun_t051.py` | SAI phần kiểm kết quả coverage F02; CHƯA KIỂM API thật | Probe DB/Tcl/decoder/swap/DPL/PG/view (`:118–202`), STA (`:205–287`), audit (`:353–394`); chưa chạy bất kỳ OpenROAD worker nào. |
| `run_t051_tag.sh` | ĐÚNG | Đã chạy bảy `--print-command PHASE`, JSON argv khớp chính xác hợp đồng runner 7/7; `bash -n` và `shellcheck -S warning` adapter đều exit 0; `:9–16` chỉ in JSON, không launch. |
| `config-T051.json` | ĐÚNG so cấu hình d về nội dung | JSON diff độc lập với config-T042-d chỉ khác meta.flow SoCT040→SoCT051 (`:190–192`); CTS mặc định1000 (`:196`), C600/G40 override600 riêng tại `flow_t051.py:299–300`. Không dùng meta streamout để suy tail có chạy streamout. |
| `prediction.md` | ĐÚNG tách dự đoán khỏi kết quả, CHƯA KIỂM đo thật | `:3–12,14–32,57–76` ghi null/CHƯA KIỂM, H7/H9 và chi phí; `:78–84` tự nêu plan fixture, không phải lệnh thật trên repo. Không có dự báo nào được xác nhận bằng ứng viên. |
| `gates.json` | ĐÚNG so hợp đồng hiện tại | Đã đọc đủ902 dòng qua JSON; 204 luật bằng output `--contract`, ngưỡng nêu tại mục3; chưa phải verdict đo được. |
| `plan.json` | ĐÚNG về bảy phase/schema trong fixture; CHƯA KIỂM đạt lệnh thật | Đã đọc đủ872 dòng qua JSON, hash thuật toán/324 neo/tail khớp; lệnh thật exit3 do thiếu B0 như mục3. |
| Không đọc/ghi khóa hoặc mật khẩu | ĐÚNG trong phạm vi tĩnh chín file | Đọc toàn bộ mã và rà lời gọi I/O/process: không có đường auth/token/password/credential, client mạng hay đọc secret file; `insert_t051.py:441` chỉ đọc request do runner chỉ định, env con không được dump. Không suy kết luận này thành audit thư viện/EDA chưa chạy. |
| Không đường dẫn ngoài /work và /out | SAI nếu hiểu tuyệt đối | Ngoài F01, mã còn chủ động đọc `/pdk` (`flow_t051.py:29,290`, `insert_t051.py:440`) và parser host map sang `~/m6-pdk` (`measure_t051.py:74–82`); /pdk:ro được đề cho phép rõ tại `AI/T051-DE.md:72`, nên không gọi riêng việc đọc PDK là vi phạm đề. Không thể xác nhận câu tuyệt đối chỉ hai root. |
| Giới hạn ghi runtime /out | ĐÚNG về guard trực tiếp; CHƯA KIỂM toàn bộ runtime | `dryrun_t051.py:24–38,419`, `flow_t051.py:240–248,290`, `insert_t051.py:439–443`; HOME/TMPDIR con đặt /out. Hàm write chung/parser host không có sandbox /out riêng, phải phân biệt host collection với entrypoint container. |
| Không gọi Docker ngoài runner | ĐÚNG về mã trực tiếp/adapter đã chạy | AST bốn module: chỉ hai subprocess.run, cả hai gọi executable openroad trong worker (`flow_t051.py:247`, `dryrun_t051.py:37`); measure/insert không gọi subprocess, adapter chỉ Python in JSON. OpenLane CLI nhập trễ ở `flow_t051.py:307–310`, chưa kiểm runtime của thư viện. |

## 5. Bằng chứng bổ sung và giới hạn kết luận

ĐÚNG — Bốn file Python compile trong RAM 4/4 bằng `compile(source, filename, 'exec')`, không tạo pycache; ba JSON parse được, adapter lint/cú pháp và bảy argv đã kiểm thật. Không import module collector người làm; các probe reducer chỉ trích hàm bằng AST, cô lập I/O trong RAM.
ĐÚNG — Trước khi ghi báo cáo, Python chỉ đọc kiểm cả bảy thư mục run T051 đều chưa tồn tại; không kiểm Docker label thật. Đúng check_prep đã chạy xác nhận chín file khớp HEAD/index, REP chỉ có đúng ba dự thảo.
ĐÚNG — Các lỗi F01/F02 là phản ví dụ từ mã đang rà, không phải sửa rồi thử lại; F03 là thiếu chứng cứ xác định từ payload/so sánh hiện có. Không sửa lỗi trong phiên rà.

Đã kiểm: diff/mặc định và skip qua fixture; 418 ca runner; cú pháp/ShellCheck; hợp đồng204 luật; cấu trúc plan/324 neo/hash thuật toán; tám lệnh gate và một lệnh plan thật đều dừng; lựa chọn master; guard/coverage/hậu kiểm tĩnh; các probe null và đường dẫn nêu trên.
Chưa kiểm: main runner trên môi trường dịch vụ; idle/flock/RAM/quota/image thật; B0/replay mới/hash toàn bộ đầu vào/đăng ký; dry binding/OpenLane/OpenROAD/STA; BASE bank5/corner/constrained coverage thật; CTS600/QS/QU/QC/G40; site/PG/giữ nhánh/equivalence sau các bước thật; DRT/RCX/điện/clock/annotation/collateral; mô hình324/cận sai số/UNKNOWN/full2; lifecycle/C5/40phút/9000giây trên container thật; signoff/10(e).
Không có PASS sàng lọc hay cho phép mở full/tag từ bản rà này. F01–F03 và hai điểm lệch câu yêu cầu hiện tại ngăn kết luận PREP PASS; hồ sơ B0 còn thiếu nên không báo plan/gate thật đã qua.
KET LUAN: FAIL
