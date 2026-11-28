T051 — Rà soát độc lập PREP

Ngày 2026-11-22 (Asia/Bangkok). Repo `/home/quanpham071204/soc-teleport`, nhánh `claude/keen-ptolemy-87e1d3`, HEAD `7354f17d4398ec6444ea5f7403770b51b74ccda5`.
Đã đọc `AI/AGENTS.md`, `AI/T051-DE.md` mục 3–8 và `AI/T051-RUNNER-DE.md`; đối chiếu mã hiện có trong worktree, không chỉ bản commit. Số dòng dưới đây thuộc worktree tại thời điểm rà.
Kết quả: phần cờ bỏ PREP đúng trong phạm vi kiểm offline; toàn bộ checklist PREP chưa đạt. Có hai điều kiện trong yêu cầu hiện tại khác đề gốc và không được mã hiện tại đáp ứng. Plan/gate thật chưa qua vì thiếu bằng chứng B0/đo/đăng ký.

Phiên này chỉ ghi đè báo cáo này; không sửa mã/NOTES, không commit trong repo làm việc, không fetch/merge/push, không gọi Docker/OpenLane/OpenROAD/STA/Magic, không mở tag. Self-test bắt buộc có tạo/commit repo Git fixture trong thư mục tạm rồi tự xóa (`runner:1876–1891,1900–1904`); không dùng repo làm việc để commit. Ngoài fixture do self-test tự tạo, kiểm bổ sung chỉ dùng Python trong RAM và stdout.

Đầu phiên đã có thay đổi sau; giữ nguyên toàn bộ:

```text
 M SoC/openlane/soc/dryrun_t051.py
 M SoC/openlane/soc/flow_t051.py
 M SoC/openlane/soc/insert_t051.py
 M SoC/openlane/soc/measure_t051.py
 M SoC/reports/m6-l2/soc-T051/plan.json
?? AI/T051-PREP-RASOAT.md
?? AI/T051-PREP-SUA.md
```

Việc 1 — Đã đọc nguyên diff `git diff 771c2d6..HEAD -- AI/run_t051_sangloc_all.sh` (178 dòng thêm, 6 dòng bỏ). `git diff --exit-code HEAD -- AI/run_t051_sangloc_all.sh` trả 0, nên runner worktree đúng bản HEAD được đối chiếu.

| Mục | Chấm | Bằng chứng và giới hạn |
|---|---|---|
| Cờ không đặt giữ luồng cũ | ĐÚNG | `runner:89` mặc định 0; chỉ chuỗi `1` bật bỏ PREP. Python đọc `git show 771c2d6:AI/run_t051_sangloc_all.sh`, chọn nhánh else của bốn khối SKIP_PREP, trả biểu thức REP về dạng cũ, bỏ comment ShellCheck và chuẩn hóa thụt lề: toàn bộ `main()` bằng nguyên văn bản cũ. Biến DRUN bị bỏ chỉ xuất hiện một lần ở bản cũ, không được dùng. Self-test `runner:1996–2004` chạy 6 ca: unset/0/2 × REP đã có/cây mới; giữ PREP và scope trên cây mới, chặn REP cũ. Chưa chạy main trên dịch vụ thật. |
| Khi `T051_SKIP_PREP=1`, chỉ bỏ các thao tác PREP đã nêu | ĐÚNG | `runner:2058` chỉ bỏ vế `! -e REP`, vẫn chặn BAOCAO/RASOAT; `2067–2072` bỏ mkdir REP; `2074–2079` bỏ agent PREP và scope ngay sau PREP. Không bỏ scope B0/collector (`2092,2130`), preflight, đăng ký, gate hay supervisor. Có thêm hai prep-check và idle/RAM trước B0 để siết điều kiện. |
| Chín PREP phải đúng HEAD/index, cấm chứng cứ cũ | ĐÚNG | `runner:733–751` kiểm regular blob, index stage 0, SHA worktree, executable bit và chỉ cho ba file dự thảo trong REP; `172–178` chặn symlink/file thiếu/rỗng. Hai lần gọi tại `2051,2069`, trước và sau merge/preflight. Ca thật fixture tại `1966–1979,1991–1995` thử thiếu/dirty từng file, staged/index-only/untracked/not-at-head/rỗng/mode/symlink/assume-unchanged và chứng cứ cũ. |
| Cây sạch, đúng nhánh và merge sạch | ĐÚNG | `runner:2049,2053–2057` giữ kiểm nhánh, status gồm untracked trước/sau fast-forward. `1991–1992` kiểm untracked ngoài PREP vẫn chặn. Nhánh khóa thư mục và trap giữ tại `2041–2044`. Cây hiện tại đang dirty, không được nhận là sẵn sàng chạy. |
| idle, RAM, quota, input preflight | ĐÚNG | Giữ `runner:2061–2066`; thêm idle/RAM `2083–2085`; quota trước B0 `2087`. `idle:920–924` kiểm Docker rỗng và flock; `ram_ok:941–946` yêu cầu ≥10 GiB; quota tại `706–728,902`. Các ca chặn tại `1985–1990` có idle/RAM/quota cả hai ranh giới và preflight. Đây là thực thi mock, không phải xác nhận máy hiện tại idle/quota/RAM đạt. |
| Tag chưa dùng, no_later_tags | ĐÚNG | `runner:2060,2080` giữ nguyên; hàm `925–939` kiểm run directory, marker và nhãn container. Self-test trace tại `1982–1984` giữ đủ bảy unused và no_later_tags:B0; lỗi unused:QS/no_later_tags chặn B0 tại `1985–1987`. Không truy vấn Docker thật. |
| Đồng hồ tổng 9000 s không reset | ĐÚNG | `runner:2082` vẫn chốt wall và monotonic ngay trước B0; `903–905` lấy min hai deadline; `2021` truyền nguyên sang supervisor. Ca `1947–1950` assert cả hai còn trong (8990,9000] khi tới B0. Không chạy chờ 9000 s thật. |

Các lệnh kiểm cú pháp/lint/self-test đã chạy trong phiên:

| Lệnh thật | Kết quả |
|---|---|
| `bash -n AI/run_t051_sangloc_all.sh` | ĐÚNG — exit 0, không diagnostic. |
| `bash -n SoC/openlane/soc/run_t051_tag.sh` | ĐÚNG — exit 0, không diagnostic; gọi riêng để Bash kiểm đúng file này. |
| `shellcheck -S warning AI/run_t051_sangloc_all.sh SoC/openlane/soc/run_t051_tag.sh` | ĐÚNG — exit 0, không diagnostic, ShellCheck 0.9.0. |
| `bash AI/run_t051_sangloc_all.sh --self-test` | ĐÚNG — exit 0, **418 fixture/mock cases**, trong đó **51 skip-prep**. Không phải 418 phép đo EDA. |

Đầu ra self-test nguyên văn:

```text
PASS: 418 fixture/mock cases; no Docker/EDA executable called
Groups: {"N1:": 31, "N2:": 30, "R1:": 141, "R2:": 22, "R3:": 22, "R4:": 22, "gate": 90, "plan:": 1, "quota:": 8, "skip-prep:": 51}
```

Việc 2 — Đối chiếu đủ chín file PREP. Chấm dưới đây tách kiểm mã/schema khỏi kết quả đo chưa tồn tại.

| File / mục | Chấm | Bằng chứng |
|---|---|---|
| `flow_t051.py` — thứ tự hook, giữ 37/38/39 | ĐÚNG | Dòng `120–137,160–173`: kế thừa SoCT040, hook `+OpenROAD.RepairDesignPostGRT`, thay STA sau ResizerTimingPostGRT; không áp lại substitution cha. Plan `90–96,109–128,528–534` đặt hook sau 36, trước DiodesOnPorts/RepairAntennas38, giữ ResizerTiming39. Audit sau 38/39/42 tại flow `185–195,215–236`. Factory/binding thật chưa chạy. |
| `flow_t051.py` — state, view, cha CTS600 | ĐÚNG | Dòng `24–63` kiểm nguồn cả dict/list lồng nhau, giải /out C600, xóa SPEF/SDF/lib và metrics kế thừa; `71–83` đòi C600 PASS/seal/checkpoint đúng step; `124–137` trả ODB/DEF/NL/PNL/SDC đồng bộ và invalidate view dẫn xuất. 17 ca AST từ chối đường ngoài mount/traversal/tiền tố giả, kể cả dict/list lồng nhau; file-existence mock. Đường /pdk có vấn đề theo F02. |
| `insert_t051.py` — clock dùng clkbuf_8 | ĐÚNG | Dòng `391`: default nhóm clock là clkbuf_8; plan QC `196` khóa clkbuf_8. Hàm `223–250` nối buffer A→X và đủ bốn PG thực. `74–118` map clock bằng functional sinks/ancestor, không hardcode CTS600 net. Chưa chứng minh physical runtime. |
| `insert_t051.py` — dữ liệu dùng buf_2 theo yêu cầu hiện tại | SAI | Dòng `391` chỉ macro_output chọn buf_2; data_short chọn buf_4, data_long rơi vào clkbuf_8; `392–421` còn upsize 16 driver. QU plan `164` khóa clkbuf_8. Xem F01. |
| `insert_t051.py` — không met5 bridge, không AND-gating | ĐÚNG | Đã đọc toàn bộ 458 dòng: các mutation là insert_buffer/split_tree (`223–312`) và whitelist swap (`392–421`), không có tạo dây cầu met5 hoặc AND gate; buffer có A/X, co đồ thị tại `194–212,429`. `dryrun:67–68` chỉ cấu hình RC các lớp met1–met5 cho GRT chuẩn, không phải bridge met5. Không cấm sự tồn tại của cell AND gốc trong netlist. |
| `insert_t051.py` — vị trí/PG/tải/hàm | CHƯA KIỂM | Mã có site/row/bbox/halo/occupied (`121–169`), chọn đúng master không fallback, tải sống (`268–270`), giữ/khôi phục khóa đúng đối tượng (`230–257`), kiểm function/pin-map (`404–418`), export/reload (`429–442`). Chưa chạy OpenROAD nên chưa chứng minh legal site/đủ tải/equivalence/giữ waypoint qua 38/39/42. |
| `measure_t051.py` — thiếu phép đo là null + CHƯA KIỂM | ĐÚNG | `428` khởi tạo từng metric=None; `440–444` giữ lỗi; `362–381` đổi số thiếu/bool/NaN/Inf thành None, ghi missing và CANNOT-VERIFY; `124–132` clock thiếu phủ trả UNKNOWN, regression_count=None. `666–668` chỉ đặt unknown=0 khi không lỗi và đủ metric. Kiểm AST độc lập 16 ca trong RAM: 8 phase thiếu toàn bộ, 5 kiểu thiếu/giá trị sai QS, 1 đối chứng số 0 thực, 2 clock UNKNOWN; không import collector, không gọi b0/collect/model. |
| `dryrun_t051.py` — scratch và STA nguồn | ĐÚNG | Dòng `24–40` ràng buộc output /out; `118–202` probe trên DB RAM và scratch; `205–289` đo STA/context/corner, hai cạnh, bank5/macro/resetn; `445–487` probe d36/d42 và kiểm ID. Đây là rà mã; kết quả probe/STA thật CHƯA KIỂM. |
| `run_t051_tag.sh` — chỉ in argv, không tự Docker | ĐÚNG | Toàn bộ dòng `1–16`: chỉ kiểm phase rồi Python in JSON. Đã gọi riêng đủ dry/BASE/C600/QS/QU/QC/G40: **7/7 exit 0**, JSON argv bằng đúng hợp đồng runner `814–816`. Không thực thi argv vừa in. |
| `config-T051.json` — giữ cấu hình nền | ĐÚNG | JSON parse không khóa trùng; so cấu trúc với config-T042-d chỉ khác `meta` (flow=SoCT051, dòng `190–192`); CTS mặc định 1000 (`196`). Override riêng CTS600 khóa tại plan `98–100,536–538` và flow `314–315`. Các tùy chọn streamout/Magic nền không được coi là bước đã chạy: flow `173` cấm segment chứa chúng. |
| `prediction.md` — tách dự đoán và đo | ĐÚNG | Dòng `3–12,14–32,64–76` ghi dự thảo/chưa B0/chưa đăng ký, số đo null, khoảng dự đoán riêng với cổng, dự toán riêng với phút thật; `60–62` nêu 291/224 và 326/259. Cell và đường /pdk tại `37,46,55` cùng lệch điều kiện hiện tại theo F01/F02. |
| `gates.json` — đúng ngưỡng đăng ký | ĐÚNG | Đã chạy `--contract` và JSON-compare: bằng toàn bộ cấu trúc. `gates:737–744,838–892` có unknown=0, model_unknown=0, đủ324 root, H7 giảm150/150 và H9 cận trên≤60/60. Không diễn giải riêng H7 thành quyền mở full: `runner:695–700` còn buộc reduction≥351−upper_slew và ≥284−upper_cap, do đó H9 buộc giảm≥291/224; measure `738–742` tính đúng phép trừ. Upper=61 ở bất kỳ S/C đều trượt H9. Khớp đề `179–185`; không yêu cầu thay H7 riêng thành 291/224. |
| `plan.json` — bảy phase, neo và hash | ĐÚNG | Đọc/parse đủ872 dòng; keys đúng dry,BASE,C600,QS,QU,QC,G40 (`3,17,78,102,134,166,198`). G40 đủ324 root duy nhất và root_groups khớp manifest T050 250/19/51/4 (`202–527,539–864`); hash insert và hàm top-level `867–870` khớp mã hiện tại. Dry/BASE có step_ids rỗng; C600 từ d29 insertion=false; mẫu độc lập d36; G40 là C600:checkpoint36, không đoán ordinal. Chưa thay manifest B0 thiếu bằng nguồn T050 để giả PASS lệnh thật. |
| Plan/gate phải qua lệnh runner trên hồ sơ thật | CHƯA KIỂM | Đã chạy thật, **không qua**: --check-plan exit 3; cả tám phase gate exit 3. Chi tiết bên dưới. Thiếu manifest/đăng ký/đo là tình trạng chưa có bằng chứng, chưa kết luận lỗi thuật toán hay FAIL vật lý. |
| Không đọc/ghi khóa hoặc mật khẩu | ĐÚNG | Rà tĩnh cả chín file và tìm `auth.json/credentials/password/passwd/api_key/access_token/.ssh/.aws/curl/wget/requests/socket`: không thấy truy cập credential hay dịch vụ mạng. Các read/write phục vụ state/config/report/Liberty; không mở file đăng nhập, không in môi trường. Chưa kiểm hành vi thư viện/công cụ runtime. |
| Chỉ đường dẫn /work và /out | SAI | Flow `29–32,305,323`, insert `446`, dryrun `451,461` cho phép hoặc yêu cầu /pdk; measure `74–82,435–438` ánh xạ nguồn PDK sang ~/m6-pdk ngoài repo. Ca AST source_path('/pdk/example.lib') chấp nhận (không đọc file); xem F02. |
| Không gọi Docker ngoài ý | ĐÚNG | Hai subprocess trong chín PREP chỉ gọi OpenROAD trong entrypoint container: flow `253–263`, dryrun `30–40`; flow `322–325` gọi CLI không --dockerized. Adapter chỉ in lệnh; không import launcher T050. Các lệnh phiên rà không gọi entrypoint EDA. Docker thật và image chưa kiểm. |

Lệnh thật trên hồ sơ hiện có (ROOT là đường dẫn repo tuyệt đối nêu đầu báo cáo):

```text
bash AI/run_t051_sangloc_all.sh --check-plan /home/quanpham071204/soc-teleport
exit 3
CANNOT-VERIFY: missing/empty source: SoC/reports/m6-l2/soc-T051/manifest-324.json
```

Gọi `bash AI/run_t051_sangloc_all.sh --check-gate /home/quanpham071204/soc-teleport PHASE ''` riêng từng phase. Tham số đăng ký để rỗng vì chưa có đăng ký thật. Mỗi phase gọi hai lượt (lượt sau thu diagnostic gọn): **16/16 lần gọi exit 3**, không phải PASS.

| PHASE | Chấm | Thiếu bằng chứng được runner báo |
|---|---|---|
| B0 | CHƯA KIỂM | B0/verdict.json, B0/measure.json; H1–H9/metrics không sẵn có. |
| dry | CHƯA KIỂM | hashes.json, manifest-324.json, dry/verdict.json, measure.json, started.json, finished.json. |
| BASE | CHƯA KIỂM | hashes/manifest và verdict/measure/started/finished của BASE. |
| C600 | CHƯA KIỂM | hashes/manifest, verdict/measure/lifecycle và producing checkpoint36 của C600. |
| QS | CHƯA KIỂM | hashes/manifest và verdict/measure/started/finished của QS. |
| QU | CHƯA KIỂM | hashes/manifest và verdict/measure/started/finished của QU. |
| QC | CHƯA KIỂM | hashes/manifest và verdict/measure/started/finished của QC. |
| G40 | CHƯA KIỂM | hashes/manifest, verdict/measure/lifecycle/model; hồ sơ C600 gate/checkpoint36/sink-map cũng thiếu. |

Chạy riêng hàm check_prep hiện tại bằng helper runner trích AST, bỏ entrypoint main (chỉ đọc HEAD/index/worktree): exit 3, `CANNOT-VERIFY: PREP worktree differs from HEAD: SoC/openlane/soc/flow_t051.py`. Đúng với trạng thái dirty đầu phiên; không chạy main thật để thử vượt cổng.

Mỗi lỗi xác nhận dưới đây ghi một dòng; không sửa lỗi trong phiên rà:

- F01 — SAI theo yêu cầu hiện tại “dữ liệu dùng buf_2”: `SoC/openlane/soc/insert_t051.py:391` chọn data_short=buf_4, data_long=clkbuf_8; `SoC/reports/m6-l2/soc-T051/plan.json:164` khóa QU=clkbuf_8. Đề gốc `AI/T051-DE.md:100,134` và runner `382` lại yêu cầu buf_4 sau ba dly/QU clkbuf_8; đây là bất nhất với checklist mới, không tự ý thay cell hay sửa đề để nhận đạt.
- F02 — SAI theo yêu cầu hiện tại “không có đường dẫn ngoài /work và /out”: `SoC/openlane/soc/flow_t051.py:29,305,323` cho phép/bắt buộc /pdk; `SoC/openlane/soc/measure_t051.py:74–82` còn dùng ~/m6-pdk. Đề gốc `AI/T051-DE.md:72` cho phép /pdk:ro; ca AST xác nhận /pdk được chấp nhận. Bản sửa chặn nested path ngoài mount tại flow:51–53 đã đúng trong 17 ca âm, không xóa được bất nhất /pdk này.

Đã kiểm: diff/luồng mặc định và cờ=1; cú pháp hai shell; lint; 418 self-test; 4 Python compile trong RAM; 3 JSON không khóa trùng; contract/gates; plan7phase/324neo/hash; 7 argv adapter; 16 ca null/UNKNOWN và 18 ca path AST (17 từ chối đường sai, 1 xác nhận cho phép /pdk). Các ca bổ sung độc lập với con số 418. Đã gọi plan thật và tám loại gate thật, tất cả dừng thiếu bằng chứng. `git diff --check` exit 0.
Lỗi harness trong phiên: lần so nguyên văn main đầu tiên assert trượt vì còn thụt lề hai dấu cách của nhánh else; đã kiểm diff và chuẩn hóa đúng phần thụt lề, so lại bằng nguyên văn. Không sửa runner và không coi lỗi harness là lỗi sản phẩm.
Chưa kiểm: plan/gate PASS trên hồ sơ B0 và đo mới; main thật, quota chính chủ/RAM/idle/flock/image thật; đăng ký trước dry; API/factory/binding/Tcl; STA nền đủ góc/cạnh/bank5; CTS600, QS/QU/QC/G40; placement/PG/tải/equivalence/giữ waypoint; GRT/DRT/RCX/antenna/DRC/disconnected; mô hình/cận/sai số/phần dư; thời gian/RAM/OOM thật. Không có kết quả sàng lọc hay căn cứ mở full/Magic/đạt10(e).
Đối chiếu SHA256 trước/sau: runner, chín PREP, hai đề và AI/T051-PREP-SUA.md giữ nguyên; HEAD, byte index, git tags và danh sách git status giữ nguyên. Chỉ nội dung AI/T051-PREP-RASOAT.md được ghi đè.

KET LUAN: FAIL
