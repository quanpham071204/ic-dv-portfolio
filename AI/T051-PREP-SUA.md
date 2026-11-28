# T051 — Sửa PREP theo bản rà độc lập hiện tại

Ngày 2026-11-22 (Asia/Bangkok); kiểm nguồn lúc 2026-11-21T19:14:25Z.
Vai người sửa; repo `/home/quanpham071204/soc-teleport`, nhánh `claude/keen-ptolemy-87e1d3`.
HEAD `7354f17d4398ec6444ea5f7403770b51b74ccda5`, giữ nguyên.
**KẾT QUẢ: F01 đã sửa và kiểm offline; F02/F03 giữ hợp đồng đề gốc vì bản rà nêu mâu thuẫn. Chưa kết luận PREP/sàng lọc PASS.**
Plan thật và cả tám gate thật trả exit 3, CANNOT-VERIFY vì thiếu chứng cứ.
Báo cáo này thay nội dung cũ của cùng file; không dùng số kiểm của phiên trước làm kết quả phiên này.

## Phạm vi và đầu vào

Đã đọc `AI/AGENTS.md`, bản `AI/T051-PREP-RASOAT.md` hiện tại, đề T051/runner và README/TASKS/LOCK nhóm. LOCK đang trống; không sửa hồ sơ nhóm ngoài phạm vi.
Đầu phiên đã có bốn Python và `plan.json` sửa chưa commit; hai báo cáo PREP là untracked. Giữ nguyên mọi thay đổi có sẵn.
Phiên này chỉ sửa `SoC/openlane/soc/flow_t051.py` và báo cáo này. Không sửa NOTES vì phạm vi giao chỉ gồm chín PREP, runner và báo cáo kết quả.
Không gọi Docker/OpenLane/OpenROAD/Magic, không mở tag thật, không commit/push trong repo, không sửa RTL hoặc ghi khóa.

## Xử lý từng mục trong bản rà

| Mục | Thay đổi và giới hạn |
|---|---|
| F01 — nested state path ngoài mount | Đã sửa tối thiểu tại `flow_t051.py:51`: mọi chuỗi view, kể cả trong dict/list, phải qua `source_path()` trước khi gọi `is_file()`. Dùng lại luật mount/traversal/symlink sẵn có; giữ ánh xạ `/out` của C600 và xóa metric/derived view cũ. Delta phiên này: thay một dòng điều kiện, thêm một dòng gọi kiểm đường dẫn. |
| F02 — dữ liệu dùng buf_2 | Chưa đổi cell. Bản rà tự nêu mâu thuẫn: đề `AI/T051-DE.md` mục 2/4/6 khóa QU/data_long=clkbuf_8, data_short=buf_4; runner cũng khóa QU=clkbuf_8. Yêu cầu hiện tại không chốt hợp đồng cell mới. Giữ plan, insert, prediction và runner để tránh tự đổi thử nghiệm đã đăng ký. Không nhận F02 là đã sửa hoặc thỏa điều kiện “mọi dữ liệu=buf_2”. |
| F03 — giới hạn /work,/out | Chưa bỏ `/pdk` hoặc ánh xạ `~/m6-pdk`: đề T051 mục 3 cho phép `/pdk:ro`, runner đang mount như vậy. Giữ nguồn PDK theo đề gốc; F01 chặn view ngoài hai mount nguồn được phép `/work`, `/pdk`. Không nhận là đã thỏa giới hạn tuyệt đối chỉ `/work`,`/out` trong bản rà. |

Không đổi ngưỡng đã đăng ký; `gates.json` và runner giữ nguyên từng byte so đầu phiên. Không cập nhật hash thuật toán trong plan vì `insert_t051.py` không đổi trong phiên này.
Báo cáo cũ của cùng file dùng F01–F03 cho một danh sách khác; danh sách hiện tại lấy đúng mục 5 của `AI/T051-PREP-RASOAT.md`, không trộn hai phiên.

## Đã kiểm — lệnh thật trong phiên này

Các lệnh chạy từ gốc repo với `PYTHONDONTWRITEBYTECODE=1`. ROOT dưới đây là `/home/quanpham071204/soc-teleport`.

| Lệnh | Kết quả thực |
|---|---|
| `bash -n AI/run_t051_sangloc_all.sh SoC/openlane/soc/run_t051_tag.sh` | exit 0, không diagnostic. |
| `shellcheck -S warning AI/run_t051_sangloc_all.sh SoC/openlane/soc/run_t051_tag.sh` | exit 0, không diagnostic; ShellCheck 0.9.0. |
| `bash AI/run_t051_sangloc_all.sh --self-test` | exit 0, **418 fixture/mock cases**, không Docker/EDA executable. |
| `python3 /tmp/t051-prep-fix-m3yriajm/regression-f01.py` | exit 0, **76 ca F01**; mock kiểm tồn tại file và bốn ca mock symlink resolve. Không cần tạo mount hoặc gọi EDA. |
| `bash AI/run_t051_sangloc_all.sh --check-plan ROOT` | exit **3**: `CANNOT-VERIFY: missing/empty source: SoC/reports/m6-l2/soc-T051/manifest-324.json`. Đã chạy thật, chưa xác nhận plan đạt. |
| `bash AI/run_t051_sangloc_all.sh --check-gate ROOT B0 ''` | exit **3**: thiếu `B0/verdict.json`, `B0/measure.json`; các cổng chưa có chứng cứ. |
| `bash AI/run_t051_sangloc_all.sh --check-gate ROOT PHASE ''` — gọi riêng từng phase `dry BASE C600 QS QU QC G40` | Đủ **7 lần gọi thật**, exit tương ứng **3/3/3/3/3/3/3**. Thiếu `hashes.json`, manifest, verdict/measure/lifecycle từng phase; G40 còn thiếu hồ sơ C600. Đối số đăng ký rỗng vì chưa có đăng ký, không bịa timestamp. |
| `bash AI/run_t051_sangloc_all.sh --contract` rồi JSON-compare với `gates.json` | exit 0, bằng toàn bộ cấu trúc hợp đồng. |
| `compile()` bốn module Python trong RAM; parse config/plan/gates; kiểm SHA thuật toán trong plan | exit 0; 4 module hợp lệ, 3 JSON hợp lệ, SHA insert khớp. Không chạy entrypoint EDA. |
| `bash SoC/openlane/soc/run_t051_tag.sh --print-command PHASE` | Đủ 7 phase, exit 0 từng lần, JSON argv khớp runner; chỉ in, không thực thi argv. |
| `git diff --check` | exit 0. |
| So snapshot đầu phiên, HEAD và index | Chỉ flow và báo cáo này đổi trong phiên; runner, tám PREP còn lại, bản rà giữ nguyên byte; HEAD/index giữ nguyên. |

Self-test nguyên văn:

```text
PASS: 418 fixture/mock cases; no Docker/EDA executable called
Groups: {"N1:": 31, "N2:": 30, "R1:": 141, "R2:": 22, "R3:": 22, "R4:": 22, "gate": 90, "plan:": 1, "quota:": 8, "skip-prep:": 51}
```

Trước sửa đã chạy lại tái hiện F01 từ bản rà: cả năm view nhận đường dẫn config thật ngoài mount. Sau sửa, 76 ca kiểm đường ngoài mount cho từng view, traversal, tiền tố giả, relative, kiểu sai, hỗ trợ lồng dict/list, symlink thoát mount; đối chứng hợp lệ `/work`, `/pdk`, `SoC/` và ánh xạ `/out` C600. Ca âm kiểm rằng đường không hợp lệ bị từ chối trước kiểm tồn tại file. Fixture không chứng minh mount/binding runtime thật.
Self-test sẵn có dùng commit trong repo Git fixture tạm tự xóa; không commit trong repo làm việc.
Log plan/tám gate và lint nằm tại `/tmp/t051-prep-fix-m3yriajm/{plan,B0,dry,BASE,C600,QS,QU,QC,G40,bash-n,shellcheck}.log`; argv/exit lưu trong `results.json`. Snapshot đầu phiên và harness bổ sung cũng ở thư mục này; file `/tmp` không phải hồ sơ B0.
SHA256 flow sau sửa: `1935b36d306e0beb49f1e51f96b696cdc8e52e41d2b2a2095f3217cb41204cd0`.

## Chưa kiểm / chưa đạt căn cứ kết luận

- Chưa kiểm plan/gate PASS trên hồ sơ thật: đã gọi lệnh nhưng thiếu manifest B0, đăng ký/hash và đo mới. Không tạo bằng chứng giả để vượt cổng.
- Chưa kiểm Docker idle/nhãn/image/flock, quota chính chủ/RAM lúc khởi chạy, main runner, B0/replay/registration mới.
- Chưa kiểm binding OpenLane/OpenROAD/Tcl, checkpoint/factory, site/PG/topology/equivalence sau 38/39/42, STA/CTS600/GRT/DRT/RCX/DRC/antenna, mô hình/phần dư hoặc thời gian thật.
- F02/F03 vẫn là mâu thuẫn hợp đồng chưa được chốt theo yêu cầu tuyệt đối trong bản rà; không tự nhận đã xử lý hết ba mục.
- Không có PASS sàng lọc, quyền mở full, signoff hoặc đạt 10(e).

## Trạng thái Git đầu/cuối phiên

Cùng danh sách đầu và cuối phiên; nội dung flow và báo cáo thay đổi như mô tả trên:

```text
 M SoC/openlane/soc/dryrun_t051.py
 M SoC/openlane/soc/flow_t051.py
 M SoC/openlane/soc/insert_t051.py
 M SoC/openlane/soc/measure_t051.py
 M SoC/reports/m6-l2/soc-T051/plan.json
?? AI/T051-PREP-RASOAT.md
?? AI/T051-PREP-SUA.md
```
