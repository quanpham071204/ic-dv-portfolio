# T051 — Rà soát độc lập PREP và cờ bỏ PREP

Ngày rà: 2026-11-22 (Asia/Bangkok; lệnh chốt nguồn: 2026-11-21T19:03:03Z).
Repo: `/home/quanpham071204/soc-teleport`; nhánh `claude/keen-ptolemy-87e1d3`; HEAD `7354f17d4398ec6444ea5f7403770b51b74ccda5`.

Phạm vi: đã đọc `AI/AGENTS.md`, `AI/T051-DE.md` mục 3–8, toàn bộ `AI/T051-RUNNER-DE.md`, diff `771c2d6..HEAD` của runner và đủ chín file PREP. Rà mã PREP trong worktree hiện có, không đồng nhất nó với bản HEAD. Trước phiên đã có bốn Python và plan.json sửa chưa commit, cùng hai file untracked `AI/T051-PREP-RASOAT.md`, `AI/T051-PREP-SUA.md`.

Chỉ ghi đè báo cáo này; không sửa mã, NOTES, hồ sơ nhóm; không commit/push/tag trong repo đích; không gọi Docker/OpenLane/OpenROAD/Magic. `--self-test` sẵn có tạo/xóa fixture trong `/tmp`, gồm commit fixture ở repo Git tạm (runner:1877–1889); không tạo commit trong repo đích. Các phép thử bổ sung dùng RAM, chặn hàm ghi hoặc mock các tác vụ dịch vụ.

**Kết quả chính:** nhánh bỏ PREP giữ các cổng bắt buộc; kiểm tĩnh và 418 ca self-test qua. Chưa thể xác nhận PREP đạt toàn bộ yêu cầu: có lỗi kiểm đường dẫn lồng trong state đã tái hiện; yêu cầu cell/đường dẫn phiên này khác đề đã đăng ký; lệnh plan/gate trên repo thật đều đang bị chặn vì chưa B0/đăng ký/đo runtime. Không coi fixture PASS là sàng lọc PASS hoặc giấy phép mở full.

## 1. Bằng chứng runner và T051_SKIP_PREP

Lệnh đã đọc thật: `git diff 771c2d6..HEAD -- AI/run_t051_sangloc_all.sh` (178 dòng thêm, 6 dòng bỏ). Runner trong worktree không có thay đổi ngoài HEAD.

| Mục | Kết quả | Bằng chứng |
|---|---|---|
| Cờ không đặt giữ luồng cũ | ĐÚNG trong kiểm tĩnh và hồi quy mock | Runner:89 mặc định 0; các nhánh mới chỉ mở khi bằng chuỗi `1`. Đã lấy mã cũ bằng `git show 771c2d6:AI/run_t051_sangloc_all.sh`, thực thi `main()` cũ/mới với cùng mock đến B0: cả ba trường hợp unset/0/2 có 22 sự kiện giống nhau, cả hai đồng hồ còn trong (8990,9000] s. Phần `main` từ quota trước B0 đến hết chuỗi giống từng byte, 85 dòng. |
| Bỏ kiểm tồn tại REP khi =1 | ĐÚNG | Runner:2058 chỉ nới `! -e $REP`; vẫn cấm `$BAOCAO` và `$RASOAT`. Runner:733–751 kiểm đủ chín blob HEAD/index/worktree, mode thực thi và chỉ cho ba tài liệu PREP trong REP. Không nới thành tái sử dụng kết quả B0/tag. |
| Bỏ agent PREP và phần chỉ phục vụ PREP | ĐÚNG | Runner:2067–2072 bỏ mkdir REP khi =1; 2074–2079 bỏ agent PREP và `py scope` của PREP. `py scope` B0 và collector vẫn còn ở 2092,2130. Việc bỏ gán DRUN không đổi hành vi: bản cũ chỉ có một lần xuất hiện, không có nơi đọc biến. |
| Các kiểm bổ sung khi =1 | ĐÚNG | Không chỉ bớt lệnh: còn thêm `prep-check` trước startup và sau preflight (2050–2052,2067–2069), thêm idle/RAM trước B0 (2083–2086). Đây là bảo vệ bổ sung. |
| Cây sạch, nhánh đúng | ĐÚNG về guard | Runner:2049,2053–2057 kiểm nhánh và status gồm untracked trước/sau fetch/ff-only; self-test:1991–1992 chặn untracked ngoài PREP; 1967–1973 chặn thiếu/dirty/staged/index/mode/symlink/assume-unchanged. Không khẳng định cây hiện tại sạch. |
| idle / khóa rảnh | ĐÚNG về guard; CHƯA KIỂM trạng thái Docker thật | Runner:920–924,2061,2084; kiểm lại trước B0 khi skip. Self-test:1982–1987 kiểm thứ tự và các ca idle thất bại đều chặn B0. Không chạy `docker ps` hay flock thật trong phiên này. |
| ram_ok | ĐÚNG về guard; CHƯA KIỂM RAM khởi chạy thật | Runner:941–947,2064,2085: MemAvailable ≥10 GiB; self-test:1985 thử thất bại ở cả hai lần RAM. |
| quota_ok | ĐÚNG về guard; CHƯA KIỂM snapshot quota thật | Runner:706–728,2065,2087,2112; self-test có 8 ca quota và ca quota trước B0 thất bại (1985). Không đọc tài khoản/credential để lấy quota. |
| Tag chưa dùng, no_later_tags | ĐÚNG về guard | Runner:925–940,2060,2080,2095,2118–2124. Self-test:1982–1987 thử unused:QS và no_later_tags:B0 thất bại. Kiểm filesystem thật thấy cả bảy thư mục tag chưa tồn tại; CHƯA KIỂM nhãn container vì không gọi Docker. |
| Đồng hồ tổng 9000 s | ĐÚNG về mã và mock | Runner:2082 đặt wall+monotonic đúng một lần sau PREP/trước B0; 903–905 lấy min hai đồng hồ; gates.json:896–897 giữ 2400 s/tag,9000 s/tổng. Self-test R2 có 22 ca; startup mock kiểm trực tiếp hai deadline ở B0 (1948–1951). Không chờ 9000 s thật. |
| B0/hash/đăng ký/chuỗi sau PREP | ĐÚNG về bảo toàn mã | Runner:2090–2142 vẫn gate B0 → đăng ký → dry/BASE/C600/QS/QU/QC/G40; các phần này không đổi trong diff; không có skip H1–H9 hoặc mở full mới. |

Trace hồi quy cũ/mới (ba ca, đến agent B0): mkdir khóa → fetch → merge → unused đủ7phase → idle → image-inspect mock → dmesg mock → RAM → quota → preflight → mkdir REP → agent PREP → scope → no_later_tags:B0 → quota → agent B0. Các tác vụ Git mutation/agent/Docker/network đều mock; `git show` chỉ đọc. Không diễn giải trace này là đã chạy chuỗi thật.

## 2. Lệnh đã chạy và kết quả thật

Các lệnh dưới chạy từ gốc repo. ROOT trong bảng chính là `/home/quanpham071204/soc-teleport`.

| Lệnh | Kết quả quan sát |
|---|---|
| `bash -n AI/run_t051_sangloc_all.sh` | ĐÚNG: exit 0, không diagnostic. |
| `shellcheck -S warning AI/run_t051_sangloc_all.sh` | ĐÚNG: exit 0, không diagnostic; ShellCheck 0.9.0. |
| `PYTHONDONTWRITEBYTECODE=1 bash AI/run_t051_sangloc_all.sh --self-test` | ĐÚNG: exit 0; đúng **418 fixture/mock cases**, không Docker/EDA executable. |
| `PYTHONDONTWRITEBYTECODE=1 bash AI/run_t051_sangloc_all.sh --check-plan "$PWD"` | CHƯA KIỂM được PASS plan thật: exit **3**, `CANNOT-VERIFY: missing/empty source: SoC/reports/m6-l2/soc-T051/manifest-324.json`. |
| `bash AI/run_t051_sangloc_all.sh --contract` + Python so JSON | ĐÚNG: exit 0; gates.json bằng nguyên cấu trúc contract, **8 phase kể B0, 204 metric**. |
| `bash -n SoC/openlane/soc/run_t051_tag.sh` và `shellcheck -S warning SoC/openlane/soc/run_t051_tag.sh` | ĐÚNG: không diagnostic, exit 0. |
| Python `compile()` bốn module ngay trong RAM | ĐÚNG: 4/4; không tạo pycache, không import EDA. |
| `bash SoC/openlane/soc/run_t051_tag.sh --print-command PHASE` | ĐÚNG: 7/7 phase trả đúng JSON argv; chỉ in lệnh, không thực thi argv. |

Output self-test nguyên văn:

```text
PASS: 418 fixture/mock cases; no Docker/EDA executable called
Groups: {"N1:": 31, "N2:": 30, "R1:": 141, "R2:": 22, "R3:": 22, "R4:": 22, "gate": 90, "plan:": 1, "quota:": 8, "skip-prep:": 51}
```

Đã gọi CLI thật cho từng phase bằng Python subprocess, argv tương đương `bash AI/run_t051_sangloc_all.sh --check-gate "$PWD" PHASE ''`. Đối số đăng ký rỗng vì chưa có đăng ký; không bịa UTC. Kết quả:

| Phase | Exit | Đánh giá và diagnostic chính |
|---|---|---|
| B0 | 3 | CHƯA KIỂM: thiếu B0/verdict.json, B0/measure.json. |
| dry | 3 | CHƯA KIỂM: thiếu hashes.json, manifest-324.json, verdict/measure/started/finished. |
| BASE | 3 | CHƯA KIỂM: cùng nhóm thiếu chứng cứ của phase. |
| C600 | 3 | CHƯA KIỂM: cùng nhóm thiếu chứng cứ; chưa có checkpoint36. |
| QS | 3 | CHƯA KIỂM: cùng nhóm thiếu chứng cứ của phase. |
| QU | 3 | CHƯA KIỂM: cùng nhóm thiếu chứng cứ của phase. |
| QC | 3 | CHƯA KIỂM: cùng nhóm thiếu chứng cứ của phase. |
| G40 | 3 | CHƯA KIỂM: cùng nhóm thiếu chứng cứ, C600 parent/sink-map/model chưa có. |

ĐÚNG về schema với fixture bổ sung: đã gọi đầy đủ hàm `check_plan()` của runner trên chính plan/code hiện tại, chỉ thay ánh xạ file manifest B0 còn thiếu sang manifest nguồn T050 trong RAM; kết quả qua. Không ghi manifest giả ra đĩa. Đây là fixture cấu trúc, **không thay kết quả CLI thật exit 3**. Trong 418 ca, 8 ca `gate CLI valid PHASE` thật sự gọi CLI trên fixture tạm (runner:1518–1522); không phải hồ sơ ứng viên.

ĐÚNG về chặn worktree bẩn: gọi hàm `check_prep()` thật, chỉ đọc Git, trả `CANNOT-VERIFY: PREP worktree differs from HEAD: SoC/openlane/soc/flow_t051.py` (runner:746). Điều kiện khởi chạy skip-PREP hiện chưa thỏa; các file sửa/untracked đã có trước phiên, và báo cáo này cũng không làm cây sạch.

## 3. Đối chiếu đủ chín file PREP

Đường viết tắt `soc/` = `SoC/openlane/soc/`; `R/` = `SoC/reports/m6-l2/soc-T051/`.

| File | Đánh giá và bằng chứng |
|---|---|
| soc/flow_t051.py | ĐÚNG về cấu trúc hook:163–165 kế thừa SoCT040, thêm hook sau RepairDesignPostGRT, thay STA; 167–178 kiểm đoạn step với plan và cấm tail Magic/streamout/LVS; 123–136 xuất/invalidate view; 193–194,213–235 audit sau38/39/42. **SAI** kiểm path lồng tại43–56, xem F01. Binding/factory thật CHƯA KIỂM. |
| soc/insert_t051.py | ĐÚNG:223–257 chỉ tạo buffer/net/reconnect, nối đủ PG, khôi phục dont_touch; 121–169 chọn site theo row/bbox/halo/occupied; 74–118 map theo sink; 391 chọn master. Clock dùng clkbuf_8, macro_output dùng buf_2. **SAI** nếu yêu cầu mọi dữ liệu đều buf_2, xem F02. Module không tự chọn stage; vị trí stage do flow/plan khóa. Vị trí/hàm/PG thực sau OpenROAD CHƯA KIỂM. |
| soc/measure_t051.py | ĐÚNG trong kiểm nguồn và 10 ca RAM:362–418 đổi thiếu/invalid thành null, CANNOT-VERIFY/CHƯA KIỂM; 428 khởi tạo metric None; 440–444 giữ lỗi; 666–668 chỉ đặt unknown=0 khi đủ số/không lỗi; 124–130 clock thiếu tập tên trả UNKNOWN/null; 715–737 mô hình thiếu hiệu chuẩn giữ cận null. Đo vật lý CHƯA KIỂM. |
| soc/dryrun_t051.py | ĐÚNG tĩnh:24–39 chặn output ngoài /out, chỉ gọi OpenROAD ở worker;118–202 probe scratch;205–289 STA từng góc/bank5/hai cạnh;355–426 audit topology/PG/placement;445–487 dry chỉ khởi tạo/probe. Chưa chạy các binding này: CHƯA KIỂM. Có /pdk theo F03. |
| soc/run_t051_tag.sh | ĐÚNG:4–8 chỉ nhận --print-command và đúng7phase;9–16 chỉ json.dumps argv; 7 lệnh in thật đã đối chiếu. Không có Docker/exec argv. |
| soc/config-T051.json | ĐÚNG: so JSON thật với config-T042-d.json, chỉ khác meta.flow SoCT040→SoCT051 (190–192). Giữ macro/floorplan/PDN/repair/CTS1000 (23–28,31–166,178–196). Runtime C600/G40 chỉ override CTS600 ở flow:313–314. Việc tải config trong image CHƯA KIỂM. |
| R/prediction.md | ĐÚNG:3–12 phân biệt nền/giả thuyết/đo null;14–32 dự đoán riêng với cổng;34–55 nêu phase/topology;57–69 phần dư/chi phí/quỹ;74–84 nêu giới hạn fixture. Cell QU và /pdk khớp đề cũ nhưng khác yêu cầu phiên này (37,47,55; F02/F03). |
| R/gates.json | ĐÚNG: so toàn bộ JSON với --contract thật, 204 metric khớp; H9 60/60 ở886–892, unknown=0 ở738–740 và842–844; H7 giảm150/150 ở878–884 đúng đề:179. Phải ghép kiểm nhất quán H7/H9 của runner:695–700 để ép giảm291/224; không đọc riêng H7 thành quyền mở full. |
| R/plan.json | ĐÚNG cấu trúc:3,17,78,102,134,166,198 có đủ7phase;79 parent d29,103/135/167 parent d36,199 G40=C600:checkpoint36;528–537 G40 dừng ở STA3 và CTS600;867–870 hash thuật toán khớp file worktree. 324 root/group khớp manifest T050 bằng Python thật. CHƯA KIỂM được CLI PASS vì thiếu B0 manifest. |

## 4. Kiểm riêng các điều kiện được yêu cầu

| Điều kiện | Đánh giá và bằng chứng |
|---|---|---|
| Mở-full cần giảm ít nhất291 slew/224 cap | ĐÚNG trong hệ cổng: đề:39,181; prediction:61; gates:886–892 ≤60/60 và runner:695–700 yêu cầu reduction≥351−residual_slew, ≥284−residual_cap. H7=150/150 là cổng riêng, không thay H9. Self-test G40 hợp lệ dùng291/224,60/60 (runner:1474–1477). Chưa có số ứng viên để xét full. |
| Còn trên60 slew HOẶC trên60 cap thì dừng | ĐÚNG: gates:886–892; runner:640–654 so từng metric; self-test:1545–1550 thử riêng61 slew,61 cap và model_unknown=1 đều bị chặn. Không dùng điểm giữa thay cận trên. |
| 0 UNKNOWN | ĐÚNG về cổng: gates:64,162,228,266,368,494,612,738 và842; runner:621,640–654 không chấp nhận null/bool/NaN/thiếu số. 15 UNKNOWN clock lịch sử của replay là metric riêng B0, không phải UNKNOWN ứng viên (đề:112–114; measure:345,374–377). |
| Chỉ chèn giữa stage36 và38 | ĐÚNG tĩnh: flow:163 thêm sau OpenROAD.RepairDesignPostGRT; plan:90–95 và109–114 lần lượt Repair36→Insert→Diodes37/heuristic tắt→RepairAntennas38→Resizer39. G40 tương tự528–534. Runtime/factory thật CHƯA KIỂM. |
| Clock dùng clkbuf_8 | ĐÚNG tĩnh: plan:196 QC; insert:391 mặc định clock clkbuf_8, không đảo A→X tại245; contracted:204–206 chỉ co buf/clkbuf. Chưa đo clock/hold thực. |
| Dữ liệu dùng buf_2 | SAI theo yêu cầu phiên này: QS đúng buf_2 (plan:132), nhưng QU dữ liệu `_16400_` dùng clkbuf_8 (plan:139,164,552); G40 data_long mặc định clkbuf_8, data_short buf_4 (insert:391). Đề:100,134 lại yêu cầu chính các lựa chọn đó; xem F02. |
| Không met5 bridge | ĐÚNG trong mã đã đọc: insert:223–312 chỉ đặt cell/tách net, không tạo wire/bridge; dryrun:67–72 có met5 trong cấu hình RC/routing thông thường, không phải cầu met5 cưỡng bức. Không coi sự có mặt chữ met5 là lỗi. Geometry route thật CHƯA KIỂM. |
| Không AND-gating | ĐÚNG tĩnh: insert:391 chỉ chọn buf_2/buf_4/clkbuf_8;223–257 tạo cell cùng A/X; whitelist395–420 chỉ upsize cùng họ/hàm. Không thấy đường tạo AND-gating. Hậu biến đổi thực CHƯA KIỂM. |
| Đo thiếu là null=CHƯA KIỂM, không phải0 | ĐÚNG trong reducer đã thử: 10 ca RAM gồm missing/null/bool/NaN→null+CANNOT-VERIFY; số0 thật→FAIL nếu trượt ngưỡng; đồng thời thiếu và trượt vẫn giữ cả missing+failed; clock thiếu/hai tập rỗng→UNKNOWN/null; clock đủ không hồi quy→0 thật. Các hàm read/write được thay trong RAM, không tạo measure/verdict. Parser report của EDA thật CHƯA KIỂM. |
| Không đọc/ghi khóa hay mật khẩu | ĐÚNG trong mã trực tiếp đã rà: không có API/client dịch vụ, credential reader hay ghi secret; rg các mẫu password/passwd/secret/token/auth.json/.aws/.ssh/API key không tìm đường truy cập trong sáu mã. flow:259 và dryrun:35 truyền môi trường cho worker, insert:447 chỉ lấy T051_REQUEST; không in môi trường. Không đọc tệp khóa/mật khẩu trong phiên. Thư viện phụ thuộc/runtime chưa chạy: CHƯA KIỂM. |
| Không có đường dẫn ngoài /work và /out | SAI theo nguyên văn yêu cầu: có /pdk và ánh xạ ~/m6-pdk (F03); còn có lỗ hổng kiểm nested view (F01). ĐÚNG hẹp hơn: launcher in /work,/out; wrapper output flow:255,dryrun:24–27,insert:448–449 chặn ghi runtime ngoài /out. Không suy từ wrapper rằng mọi input đều đã bị chặn. |
| Không gọi Docker ngoài ý | ĐÚNG trong PREP: adapter:9–16 chỉ in JSON; flow:261 và dryrun:37 chỉ spawn openroad trong entrypoint; flow:321–324 gọi CLI OpenLane không có --dockerized. Không có lệnh Docker trong sáu mã. Phiên rà chỉ chạy lint/fixture/CLI đọc, không chạy main/supervisor/argv EDA. |

## 5. Lỗi và khác biệt yêu cầu — mỗi mục một dòng

- F01 — SAI, lỗi kiểm đường dẫn đã tái hiện: `SoC/openlane/soc/flow_t051.py:43–56` chỉ kiểm tồn tại cho năm nested view odb/def/nl/pnl/sdc; đường tuyệt đối không bắt đầu /work hoặc /pdk không bị từ chối và được trả lại nguyên vẹn; có thể đi tiếp tới `insert_t051.py:336,350–353` đọc DB/Liberty/SDC ngoài mount nếu file tồn tại. Cần kiểm miền đường dẫn từng view trước khi mở; chưa sửa trong phiên rà.
- F02 — SAI so yêu cầu dữ liệu=buf_2 hiện tại, nhưng không phải sai so đề cũ: `plan.json:164,552` đặt QU/data_long dùng clkbuf_8; `insert_t051.py:391` đặt data_long=clkbuf_8, data_short=buf_4; `AI/T051-DE.md:100,134` và runner:382 lại khóa đúng lựa chọn này. Không thể xác nhận đồng thời hai hợp đồng; đổi QU thành buf_2 sẽ bị runner hiện tại từ chối.
- F03 — SAI so giới hạn chỉ /work,/out hiện tại, nhưng /pdk là nguồn được đề cũ cấp phép: `flow_t051.py:29–31,304,322`, `dryrun_t051.py:451,461`, `insert_t051.py:446`, `measure_t051.py:74–82,435` dùng /pdk hoặc ~/m6-pdk; `AI/T051-DE.md:72` quy định mount /pdk:ro. Không quy kết các truy cập PDK này là đọc credential; cần thống nhất phạm vi để chấm yêu cầu tuyệt đối.

Tái hiện F01 bằng lệnh chỉ đọc/kiểm metadata dưới đây; đây là file config đã biết, không phải credential. Lệnh đã chạy với state có cả năm view trỏ file này; kết quả hàm chấp nhận và trả lại cả năm path /home/..., không import EDA, không mở nội dung năm view:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 - <<'CHECK'
from pathlib import Path
import sys
root = Path.cwd()
sys.path.insert(0, str(root/'SoC/openlane/soc'))
from flow_t051 import container_state
known = str(root/'SoC/openlane/soc/config-T051.json')
state = {k: known for k in ['odb','def','nl','pnl','sdc']}
result = container_state(state, Path('/work/source/state_out.json'))
assert all(result[k] == known for k in state)
print('Accepted nested paths outside /work, /out and /pdk')
CHECK
```

Đối chứng bổ sung ĐÚNG: gọi `source_path('/etc/t051-review-not-read')` và `source_path('/work/../etc/t051-review-not-read')` đều bị ValueError, không đọc nội dung. Vì vậy F01 nằm ở nested view, không phải thiếu kiểm đường dẫn state ngoài cùng.

## 6. Điều đã kiểm và chưa kiểm

**Đã kiểm:** diff runner đúng mốc; 3 ca hồi quy mã cũ/mới với mock; bảo toàn85dòng phần chuỗi; bash -n; ShellCheck warning; 418 ca self-test (51 skip-PREP); contract204metric; JSON/schema/hash/324neo; 7 argv adapter; compile4module;10 ca reducer RAM; CLI plan thật và8CLI gate thật đều được ghi exit; F01 tái hiện; chỉ metadata thư mục cho7tag; check_prep chặn worktree đang bẩn. Số ca bổ sung không cộng vào418ca self-test.

**Chưa kiểm:** Docker idle/nhãn/image/flock thật, quota chính chủ/RAM lúc khởi chạy, B0/replay mới và input-hashes/registration; lệnh plan/gate PASS trên chứng cứ thật; binding OpenLane/OpenROAD/Tcl, thứ tự factory trong image, legal site/pin access/PG/equivalence sau38/39/42, baseline bank5/clock hai cạnh, CTS600/mẫu/G40/RCX/DRC/antenna, mô hình/cận phần dư/UNKNOWN, thời gian9000s và2400s thật. Không chạy các việc này để tuân thủ phạm vi; không tạo chứng cứ giả để làm CLI xanh.

Không coi thiếu B0 trong phiên PREP là một lỗi thuật toán mới; đó là lý do chưa thể báo PASS kiểm plan/gate thật. Trạng thái cây bẩn cũng là đầu vào có sẵn, không phải runner bỏ guard. Kết luận FAIL của lần rà này dựa trên F01 và các điều kiện hiện tại chưa đáp ứng/khác hợp đồng F02–F03; không phải kết luận ứng viên vật lý đã thất bại.

## 7. Dấu vân tay nguồn được rà

Các SHA256 dưới khớp ở đầu và cuối phần kiểm; HEAD không đổi. Bốn Python và plan.json là bản sửa có sẵn trong worktree.

| File | SHA256 |
|---|---|
| AI/run_t051_sangloc_all.sh | d2d9dfe1f777c1416e9cfd4dbd49fb7c4a8bea839310b5e18c298aa917fc64bc |
| soc/flow_t051.py | c4c1c9d83d653a6ca9b616f68f67c5e644edf743fd00a8d8fc62fb05ba09a1ca |
| soc/insert_t051.py | 515d8583dfa157d444fd786ca98386afc565012f383b6fddba7cc70212f0d9a3 |
| soc/measure_t051.py | 23f1eb67d57454d7e725808ba602e5bcc8fe47ea10cc9ddc1b449925df2808e6 |
| soc/dryrun_t051.py | 3ed4828ced6bfe32474ffb956ee95dd7b6bc5c7b883072fddf820f241590a20c |
| soc/run_t051_tag.sh | 5abc75919288a107e695d3292aacc106eb2bc76a7ce416231689bc16c507c0b6 |
| soc/config-T051.json | 410cd11823a6cad0df054e3c3d6846d92a92ac178339784f9b21791baebef44d |
| R/prediction.md | 5f811d8f3d92fbbf2bd1e7d2cce0a65cdf0dab35c6f5fa814d19c26ac8210863 |
| R/gates.json | dbde7c354425a6cc422e7d5cc180a37b927357091c8e561145ed821f1c8d0b80 |
| R/plan.json | 8b094d079a7976138e55ec7aa70a50dc78e110050328697ccf2abd7b4c5aa038 |

KET LUAN: FAIL
