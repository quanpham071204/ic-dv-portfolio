# T051 — Báo cáo dừng sàng lọc, codexA

Ngày 2026-11-22. Vai người làm: codexA; chưa có kết luận rà độc lập hay duyệt cuối trong hồ sơ này.
**Chuỗi: CANNOT-VERIFY.** Lý do runner: `file verdict blocks dry (see all failed/missing gates)`.
Nguồn: `/home/quanpham071204/t051-sangloc.log:75327–75351`; [hồ sơ R](../SoC/reports/m6-l2/soc-T051/).
Giữ `soc-25mhz-T042-d`: **351 slew / 284 cap**, 10(e) **chưa đạt**. Chưa mở quỹ **2 full + 1 Magic**.
Phiên báo cáo chỉ đọc chứng cứ và ghi báo cáo/danh sách hồ sơ; không chạy EDA, mở tag, sửa mã/cổng/chứng cứ, commit/push hoặc gọi mô hình/dịch vụ khác.

**B0–B5 và tag**

`null — CHƯA KIỂM` chỉ số chưa đo; không thay bằng 0. PASS dưới đây là trạng thái file đã có, không là tự duyệt.

| Bước | Tag | Kết quả hiện có | Cổng áp dụng | Phút thực |
|---|---|---|---|---|
| B0 offline | Không có tag | PASS theo file B0/verdict.json | H8 | ≈10,60, thời gian worker trong log |
| B1 | dry-T051 | CANNOT-VERIFY; container exit=1 | H1,H5,H8 | 0,120529126 |
| B2 | soc-T051-BASE, chưa chạy | null — CHƯA KIỂM | H1,H3,H8 | null — CHƯA KIỂM |
| B3 | soc-T051-C600, chưa chạy | null — CHƯA KIỂM | H1,H3,H5,H6,H8 | null — CHƯA KIỂM |
| B4/QS | soc-T051-QS, chưa chạy | null — CHƯA KIỂM | H1–H6,H8 | null — CHƯA KIỂM |
| B4/QU | soc-T051-QU, chưa chạy | null — CHƯA KIỂM | H1–H6,H8 | null — CHƯA KIỂM |
| B4/QC | soc-T051-QC, chưa chạy | null — CHƯA KIỂM | H1–H6,H8 | null — CHƯA KIỂM |
| B5 | soc-T051-G40, chưa chạy | null — CHƯA KIỂM; chưa có mô hình | H1,H2,H3,H5–H9 | null — CHƯA KIỂM |

Chỉ một tag đã dùng: dry-T051; không retry/fallback/tag cứu. Sáu thư mục run sau dry và bốn file started/finished/measure/verdict tương ứng đều chưa tồn tại khi kiểm báo cáo.
B0 dựng lại **324 root / 620 chân**, đúng **208 tên ngoại lệ slew**, không miễn cap; whitelist **16 logic + 3 delay**.
Replay d→d: **2664 bộ / 0 mới / 0 mất**; d→P2: **2563 bộ / 357 mới / 99 chân mới / 458 bộ nền mất**.
**15/45 cặp clock lịch sử UNKNOWN**, có hai tập tên; không phải UNKNOWN ứng viên hay unknown=16 của dry.
Đối chiếu **46 giao khóa**, collector **1909 đầu mút**: 1725 cell, 176 macro dữ liệu, 3 macro clk0, 5 IO; **0 đầu mút chưa định nghĩa**.
Manifest d36/d39 đủ324 neo; `_16400_` d36 chỉ `_36213_/X` và `wire1563/A`, không mang11 diode d42 vào phép sửa.
Nguồn: R/B0/{measure,verdict,replay,state-manifests,endpoints}.json; whitelist.json; manifest-324.json.
B0/validation.json lưu **365 tự kiểm PASS**, 314 hash đầu vào; đây là kết quả người làm đã lưu, không phải rà độc lập.
Bank5 trong36 report cũ: latency/skew/hold=`null — CHƯA KIỂM`, pending B2; QC vẫn trong plan, chưa được phép skip.

**Đăng ký, vòng đời dry và lỗi thực**

Commit đăng ký do runner tạo trước phiên báo cáo: `b36119fba73fa5c584a2c88ec7988f6344af4254`.
Đăng ký **05:27:43 UTC < started 05:27:58.758466 < finished 05:28:05.989606 UTC**, ngày 2026-11-22.
15 file đăng ký và hashes.json trùng blob commit; gates.json bằng JSON `bash AI/run_t051_sangloc_all.sh --contract`.
Seal SHA256: `7870b225d19ad644e1f55c169a2ba61d197930c546f77849d575f3c0c17ab899`.
Parser SHA256: `95c7f84327123e6334a7615bf6bac4e0a822fbe266c64f32898a090bb83ee5cd`.
started/finished/parents ghi cùng76 hash cha, audit đối chiếu registry; parent là d36 đã đăng ký, không phải d42 dựng lại.
Kiểm báo cáo băm lại nguồn đã liệt kê trong measure: **B0 299/299, dry 37/37 khớp**; không chạy lại replay/collector/EDA.
Nguồn provenance: R/hashes.json, input-hashes.json, dry/{collection-audit,started,finished,parents}.json; log:64554.

Lỗi gốc lưu: **`Bad branch loads`**, `SoC/openlane/soc/insert_t051.py:225`, gọi tại `dryrun_t051.py:156`.
Guard yêu cầu loads không rỗng, mỗi terminal cùng net và không phải OUTPUT. Log không ghi từng toán hạng: nguyên nhân sâu hơn=`null — CHƯA KIỂM`.
Nguồn trực tiếp: `SoC/openlane/soc/runs/dry-T051/scratch/source0/error.json`, openroad.log; bản chẩn đoán nhỏ trong R/dry/collection-audit.json.
source0 d36 chưa có worker.json hoàn tất; d42/source1 chưa có output; observations.json/marker hoàn tất không tồn tại.
File capability/dir() có thật không chứng minh probe, flow-ID, guide, reload hay xuất/nạp view đã hoàn tất.
Container **exit=1**, stopped=true; timed_out=false, OOMKilled=false, kernel_oom=false, c5_stopped=false; reason=null không xóa lỗi exit.
Parser offline trước đó exit=0 chỉ là thu được kết quả thiếu, không phải dry PASS.

**H1–H9 theo applicability**

CV=CANNOT-VERIFY; CK=`null — CHƯA KIỂM` do bước chưa chạy; “—”=`CHUA-KIEM` vì không áp dụng ở phase đó.
H7/H9 chỉ xét tại B5; H4 chỉ áp dụng QS/QU/QC sau route. Không có PASS antenna/DRT cho C600/G40.

| Cổng | B0 | dry | BASE | C600 | QS/QU/QC | G40 |
|---|---|---|---|---|---|---|
| H1 API/marker/lifecycle | — | CV | CK | CK | CK | CK |
| H2 bộ V mới | — | — | — | — | CK | CK |
| H3 timing/clock/coverage | — | — | CK | CK | CK | CK |
| H4 antenna/DRT/open | — | — | — | — | CK | — |
| H5 placement/PG/topology/guide | — | CV | — | CK | CK | CK |
| H6 ngưỡng mẫu/clock | — | — | — | CK | CK | CK |
| H7 mô hình/phủ/giảm150/150 | — | — | — | — | — | CK |
| H8 hash/replay/nguồn | PASS | PASS | CK | CK | CK | CK |
| H9 cận trên60/60 | — | — | — | — | — | CK |

H1/H5 thiếu chứng cứ hoàn tất; H8 PASS được giữ đúng file/parser và giới hạn ở nguồn/hash/replay, không suy ra mô hình hay topology PASS.
Các chẩn đoán runner phải giữ đủ, không che bằng lỗi công cụ (log:75329–75348):
- verdict.status=CANNOT-VERIFY; verdict.unknown=16 chặn chuỗi; H1.status/H5.status chưa PASS.
- **FAIL: metrics.unknown=16, yêu cầu eq0**; đây là số mục thiếu của parser, không phải16 root lỗi vật lý.
- 15 metric probe=`null — CHƯA KIỂM`: api_errors, tcl_errors, context_errors, decoder_errors, pg_errors,
  reload_errors, swap_reconnect_errors, placement_status_errors, view_sync_errors, guide_annotation_errors,
  flow_id_errors, standard_steps_missing, tail_forbidden_steps, hook_occurrences, post_drt_antenna_occurrences.
- finished.exit=1 chặn cổng; observations/worker hoàn tất thiếu. Tổng hợp vẫn **CANNOT-VERIFY** do thiếu phép đo/lượt không hợp lệ.
measure.failed/verdict.reasons.numeric_failures đang rỗng theo parser; không dùng hai mảng đó để bỏ dòng FAIL unknown=16 của runner.
Parser đếm16 mục thiếu vì gồm placeholder unknown và15 probe; không diễn giải thành phép đo vật lý đủ số mà trượt SPEC.

**Dự đoán và số đo — chấm riêng với verdict**

Nguồn dự đoán khóa: R/prediction.md; mọi ô chưa có số ứng viên dưới đây là `null — CHƯA KIỂM`, không là0.
ĐÚNG/SAI so khoảng dự đoán; cổng PASS/FAIL so gates.json và mục6–7 đề. Các số B0 là đối chứng, không hiệu chuẩn ứng viên.

| Đại lượng | Dự đoán/mong đợi trước chạy | Số hiện có / nguồn | Chấm dự đoán |
|---|---|---|---|
| Replay d→d; P2 | 2664/0 mới; 2563/357 mới/99 chân | Đúng các số trên; B0/replay.json | ĐÚNG, đối chứng B0 |
| Cell/site/nhánh,16upsize+3dly | buf_2/clkbuf_8; site/nhánh theo plan khóa | null; dry lỗi trước hoàn tất, mẫu chưa chạy | CHƯA KIỂM |
| QS stub / Cmacro | 15–25µm / 0,006–0,012pF | null; chưa QS | CHƯA KIỂM |
| QS phía sau C / slew | 0,035–0,055pF / 0,20–0,60ns | null; chưa QS | CHƯA KIỂM |
| QU đoạn dây / C / slew | 550–670µm; ≈0,100697/0,109748pF; 0,35–0,60ns | null; chưa QU | CHƯA KIỂM |
| QC đoạn dây / C / slew | ≤550µm; 0,095–0,125pF; 0,40–0,60ns | null; chưa QC | CHƯA KIỂM |
| C600/G40 TT setup / hold | 12–14 / 0,15–0,26ns | null; chưa C600/G40 | CHƯA KIỂM |
| C600/G40 TT rise latency / skew | 2,8–3,2 / 0,50–0,65ns | null; chưa C600/G40 | CHƯA KIỂM |
| C600/G40 SS/FF Δlatency / Δskew | −0,20..+0,40 / −0,05..+0,05ns | null; chưa C600/G40 | CHƯA KIỂM |
| QC Δlatency / Δskew, đủ hai cạnh | −0,10..+0,30 / −0,05..+0,05ns | null; chưa QC; bank5 nền mới chưa đo | CHƯA KIỂM |
| QS / QU / QC toàn chip S/C | 351/283; 338/283; 350/283 nếu chỉ mẫu sạch | null; chưa có STA9 ứng viên | CHƯA KIỂM |
| Mẫu antenna/DRT DRC/open/V mới | 0/0/0/0 | null; chưa route mẫu | CHƯA KIỂM |
| Net kề/cell/diode mới, upstream/hold | Phải đo đủ, chưa có số hiệu chuẩn | null; chưa mẫu/G40 | CHƯA KIỂM |
| Phần dư/cận/sai số/xác suất | null, chưa hiệu chuẩn | null; chưa mô hình324 | CHƯA KIỂM |
| Phút dry | 10–20 | 0,120529126 đến lỗi; dry/finished.json | SAI về thời gian đến dừng; hoàn tất probe chưa kiểm |
| Phút BASE / C600 / mỗi mẫu / G40 | 5–10 / 8–15 / 20–30 / 8–15+mô hình | null; các tag chưa chạy | CHƯA KIỂM |
| Phút chuỗi hoàn tất | 90–150 | null; chuỗi dừng sớm, xem ngân sách bên dưới | CHƯA KIỂM |
| RAM đỉnh dự đoán | null, chưa có khoảng dự đoán | dry RSS lấy mẫu359,19921875MiB; ứng viên=null | CHƯA KIỂM |

**Phần dư và điều kiện xét full**

| Nhóm | Root nền | S/C nền max_ss lịch sử | Phần dư ứng viên / cận trên S,C |
|---|---|---|---|
| Dữ liệu dài | 250 | 296/229 | null — CHƯA KIỂM |
| Dữ liệu ngắn | 19 | 54/0 | null — CHƯA KIỂM |
| Output macro | 51 | 0/51 | null — CHƯA KIỂM |
| Clock | 4 | 1/4 | null — CHƯA KIỂM |
| Tổng | 324 | 351/284 | null — CHƯA KIỂM |

Đây là nền giữ lại, không là số mô hình ứng viên; S+C không phải số chân phân biệt (620 chân).
H7: phủ324 root/hậu duệ/net kề/cell mới,0 UNKNOWN/0 lỗi mới và giảm≥150 S/150 C: **null — CHƯA KIỂM**.
H9: cận trên≤60 S **và**≤60 C cần giảm≥291/224; về25/25 cần giảm≥**326/259**: **null — CHƯA KIỂM**.
337/281 nếu ba mẫu chỉ xóa14/3 và không lỗi mới là số học giả định, không phải phép đo/hiệu chuẩn.
Mô hình GRT→RCX, tái hiện351/284, sai số từng nhóm, UNKNOWN ứng viên, collateral/timing/clock và kế hoạch đóng từng lỗi bằng full2 đều **null — CHƯA KIỂM**.
Không đủ căn cứ xét full1; không suy60/60 đảm bảo25/25 hoặc0/0. Quỹ2full+1Magic vẫn chưa mở.

**Ngân sách, RAM và quota**

Runner hiện hành: B0 worker05:17:05→05:27:41 UTC ≈10,60phút; COLLECT-dry05:28:06→05:33:35 ≈5,48phút.
Đồng hồ runner tại dừng05:33:39: remaining_seconds=8006/9000, đã tính≈**16,57phút** gồm offline/tag/thu hồ sơ và ranh giới; báo cáo/rà nằm ngoài đồng hồ này.
Không cộng riêng15,61giây parser B0 vào16,57 vì đã nằm trong B0. Parser B0 có max_rss=1880292KiB≈1836,223MiB; đây không phải RAM đỉnh toàn B0.
Log còn các phiên trước dừng quota: 2026-11-21T17:13:34 (còn8999s), 2026-11-22T04:38:48 (còn8369s).
Các đoạn ngân sách có số cộng≈**27,10phút**; tổng đo đầy đủ xuyên mọi phiên=`null — CHƯA KIỂM`, không dùng đồng hồ phiên cuối để tự xác nhận trần150phút toàn lịch sử.
Các lần dừng trước không cung cấp mẫu ứng viên; phiên báo cáo không chạy lại B0/tag hay reset đồng hồ. Liên tục ngân sách qua các lần khởi động chưa được xác nhận.
Dry elapsed=7,231747534s <2400s/tag; giới hạn2400s/tag và9000s/chuỗi giữ nguyên, chưa có thời gian hoàn tất các tag sau.
Dry RSS đỉnh **lấy mẫu2s**=359,19921875MiB; container memory đỉnh lấy mẫu=279,8MiB; không coi là high-water mark liên tục.
Hai mẫu: MemAvailable thấp nhất25579843584byte, SwapUsed cao nhất0byte; C5 không kích hoạt. Hai snapshot kernel bằng nhau,0 dòng OOM mới.
Inspect lưu image đúng digest ghim; memory8GiB, network=none, user1000:1000, rootfs chỉ đọc; /work,/pdk chỉ đọc, chỉ /out được ghi.
Startup log: MemAvailable25699307520byte≥10GiB; B0/preflight:25611358208byte; không dùng các số này dự đoán RAM DRT.
Quota snapshot do runner cung cấp, source=codex-official: **A88% / B71%**, floor20%; tại ranh giới dry05:27:46 snapshot05:27:28 PASS.
Tại ranh giới REPORT05:33:43.896792 snapshot05:32:56 PASS; nguồn log:64555,75351, B0/preflight.json.
Quota thực còn lại sau báo cáo=`null — CHƯA KIỂM`; không truy vấn dịch vụ hoặc coi snapshot cũ là số hiện tại.
Tổng đã chạy theo hồ sơ: **1 dry, 0 full, 0 Magic**; BASE/C600/QS/QU/QC/G40 chưa mở, phút/RAM tương ứng=null — CHƯA KIỂM.

**Lỗi gặp và cách xử lý**

Lỗi dry: giữ mã/đăng ký/tag đã dùng, bảo toàn traceback và dừng trước BASE; không retry/fallback, đổi gate hoặc thêm mẫu cứu.
Hướng xử lý chưa thực hiện: cần việc riêng ghi rõ tên/ID terminal, net và kiểu pin tại guard để xác định toán hạng sai; chưa có bằng chứng kết luận SWIG hay topology hỏng.
B0/offline-errors.json ghi các sửa trước đăng ký: so cache thật thay len(vd-vd); dựng giao drivers/loads thay hiểu số đếm là tập; giữ đủ session shell; lỗi harness xuất null/CANNOT-VERIFY để tránh PASS cũ.
Thu dry từng gặp đếm lại unknown khi ghép hồ sơ; assertion phát hiện, đầu vào finish unknown=null giữ kết quả collect gốc16 mục thiếu; không sửa parser/cổng hoặc thử lại tag (collection-audit.json).
Trong phiên báo cáo, trình đọc validation ban đầu nhầm checks là danh sách; đã đọc đúng checks=365 và len(passed)=365, không thay file nguồn.
Các STOP quota cũ được ghi như lịch sử; không sửa runner, làm mới quota hay khởi động chuỗi trong phiên này.

**Đã kiểm**

Đọc AI/AGENTS.md, toàn bộ T051-DE.md, T051-RUNNER-DE.md và runner; lấy contract bằng chế độ chỉ in JSON.
Đọc B0/dry, traceback thật và các mốc log; kiểm hash15 file đăng ký/blob/seal, nguồn measure299+37, applicability và lifecycle đã lưu.
Đối chiếu số học291/224,326/259, nhóm nền, dự đoán với số thực; kiểm sự vắng mặt sáu tag sau và lifecycle tương ứng.
COMMIT-LIST.txt liệt kê34 hồ sơ nhỏ có thật trong R, từng file<1MiB; không runs/ODB/DEF/SPEF/GDS; kiểm mẫu khóa/token không phát hiện giá trị bí mật.

**Chưa kiểm**

Probe dry hoàn tất/API/Tcl/context/PG/reconnect/site/mirroring/reload/đồng bộ view/guide/flow-ID; nguyên nhân sâu guard; giữ waypoint thực và equivalence ứng viên.
STA nền mới bank5/resetn/macro/sink đủhai cạnh; CTS600/checkpoint36/sink-map324; QS/QU/QC/DRT/RCX/STA9/collateral/antenna/DRC/open; G40/mô hình/cận/H7/H9/full2.
RAM/thời gian ứng viên, tổng đo đầy đủ xuyên phiên, quota sau báo cáo, chức năng/LVS/Magic/GDS ứng viên, rà codexB và duyệt Claude/Quân: **null — CHƯA KIỂM**.
Giữ T042-d351/284; 10(e) chưa đạt, không tự duyệt. Chưa mở2full+1Magic; không tạo marker cho tag chưa chạy.

T051-BAOCAO: DONE
