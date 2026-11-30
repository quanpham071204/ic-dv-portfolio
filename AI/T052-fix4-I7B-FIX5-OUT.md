# T052-fix4-I7B-FIX5 — codexB

Đã sửa handoff checkpoint và đóng băng **attempt 6** từ HEAD `6b62aab1e4a0ca6cf06105956592adf1e4c10f09`. Giữ lịch sử **probe 5 FAIL / attempt 5 NOT_EXECUTED**. Phiên này không gọi Docker, socket hay OpenROAD; native probe và lượt thật attempt 6 còn **CHƯA KIỂM**.

Traceback gốc xác nhận `write_db {/proc/13/fd/4}` thất bại khi mở `/proc/13/fd/4.1`. Writer cần tạo file phụ cạnh đích rồi rename; ghi trực tiếp vào memfd không kiểm được hợp đồng này. Test FIX4 cũ chỉ dùng `Path.write_bytes()` nên bỏ lọt lỗi. Regression mới dùng đúng thao tác file phụ + rename trên filesystem thật; đây là mô phỏng hợp đồng writer, không phải chạy OpenROAD/ghi ODB native.

`repair_eco_i7b.route_input()` nay dùng thư mục tạm thật do `mkdtemp` tạo bên trong session, ví dụ `/out/probe/mutation/route-checkpoint-*/route-input.odb`; replay SS dùng cùng cơ chế dưới `/out/probe/end-to-end/sta/nom_ss_100C_1v60/`. Native writer có thể tạo `<path>.1` và rename. Child vẫn là process mới.

Trước khi giao child, parent hash ODB và ghi `route-input-integrity.json`; request ràng buộc SHA. Cả dispatcher và selected worker bắt buộc đường dẫn tuyệt đối, file thường thật, không symlink, đúng mount `/out` và đúng session. Child không nhận `/proc/*/fd/*` hoặc `/dev/fd/*`. Sau khi child trả về, parent hash lại, yêu cầu bằng SHA trước. File đổi hoặc mất làm dừng phiên.

Chính sách lưu giữ đã đưa vào pre-spec:

- Handoff probe thành công và SHA khớp: xóa riêng thư mục checkpoint tạm, giữ hai SHA trong manifest cùng request, selection proof và log. Vì vậy guard probe thành công vẫn yêu cầu không còn ODB trên đĩa và không có final views/verdict.
- Lỗi writer, lỗi child hoặc SHA thay đổi: giữ thư mục checkpoint, cả file phụ `.1` nếu có, manifest và log để archive. Không tự ghi đè hoặc thử lại. Nếu probe lỗi ở bước sau một handoff đã thành công thì checkpoint của handoff đó đã được xóa theo chính sách trên.
- Lượt thật: giữ `route-input.odb` thật tại session như trước, bổ sung manifest SHA trước/sau; archive output giữ file đó.

Đã rà toàn bộ Python/Tcl trong `SoC/` cho memfd, `/proc/.../fd` và `/dev/fd`, đồng thời đọc các đường native liên quan. Mã thực thi hiện tại không còn dùng fd pseudopath làm tên file OpenROAD. Những chuỗi còn lại thuộc regression, thông báo lỗi và tài liệu lịch sử. `router_api_i7b.empty_report()` vẫn redirect **stdout bằng FD** để giữ log trực tiếp; đây không phải tên file truyền vào OpenROAD và không cần đổi.

| Lệnh/đường nạp | Đường dẫn thực tế sau sửa |
|---|---|
| `write_db` checkpoint, `load_design → Design.readDb` child | File thật trong session `/out`; probe dùng thư mục tạm có kiểm scope/SHA |
| `write_guides`, `global_route -guide_file`, `write_global_route_segments` | `embedded-before.guide`, `raw-export.guide`, `fresh.guide`, các `.segments` thật dưới output session |
| `read_guides` | Guide nguồn đã seal ở `/prior` hoặc `merged.guide` thật trong session |
| `export_views`: `write_db`, `write_def`, `write_verilog` | `/out/40-soc-insertchannelwaypoints/soc_top.*`, chỉ lượt thật; probe không gọi |
| Nạp ODB/Liberty/SDC, meter và STA report writers | View nguồn/cuối đã ràng buộc, file `/pdk`, report thật dưới `/out`; không fd pseudopath |

Danh mục chi tiết và SHA bằng chứng nằm trong [diagnosis](T052-fix4-I7B-FIX5-diagnosis.json). Không sửa các helper kế thừa hoặc pre-spec cũ.

Trong probe 5, binding đã hoàn tất; source ODB/Liberty/SDC/guide đã nạp và `source.segments` đã xuất. Theo thứ tự mã, session đã đi qua vòng chèn rồi tới `write_db`, nhưng chưa có journal/session-proof để công bố số diode được kiểm sau mutation. Những bước sau **chưa từng chạy thật trong probe 5**:

1. Ghi checkpoint thành công, ràng buộc SHA và khởi chạy selected child.
2. Tcl chọn đúng 39 net; native selected-route; xuất `embedded-before.guide`, raw guide và native segments trong child.
3. Extraction đúng 39, kiểm nền DB, ghép guide giữ byte nguồn và nhập guide ghép ở parent.
4. Phiên incremental báo cáo rỗng, đo usage/overflow toàn chip và các guard cell/terminal/partition/route sau mutation; `session-proof.json` chưa có.
5. Đối chiếu source-native với I6B sau `session()`, tạo audit/journal và `mutation-complete.json`.
6. Process replay SS độc lập, bao gồm handoff/selected-route/merge/report riêng của replay.
7. RC/parasitics, writer báo cáo STA/clock/data_long, kiểm source/report SHA, coverage, annotation và đủ 3.001 lá × hai cạnh; completion/seal probe end-to-end.

Một số cơ chế có log cũ ở attempt 4 hoặc fixture; chúng không thay cho việc kiểm probe mới. Cảnh báo annotation từ FIX4 vẫn còn nguyên: report C/SS attempt 4 bị guard từ chối; native probe 6 có thể dừng ở annotation. Không bỏ guard để chạy all. Probe không chạy C, TT/FF, meter antenna hay evaluator; các phần đó vẫn cần lượt thật sau khi probe hoàn tất và Claude đọc kết quả.

Archive kiểm tại `/tmp/t052-fix4-I7B-FIX5-checks/attempt-5/`: **25 file raw / 12.938.637 byte**, **126 nguồn đúng SHA attempt 5**, log host `T052-I7B-probe5.log`; manifest SHA **`0c1430d98144f7d2c30f23edca48f89411d82cf5b927ea167d012324ce5ac4ed`**. Archive giữ traceback, binding completion, request/log/source segments và pre-spec nguyên byte. Kiểm không có `outputs`, `results.*`, evaluation hoặc selected-route; không tạo kết quả lượt thật giả.

Sandbox chỉ ghi worktree và `/tmp`, nên scratch gốc chưa relocate. Helper bàn giao `archive_fix4_i7b_fix5.py --activate` sẽ kiểm cùng snapshot đã đăng ký, lưu `raw`, `registered-code`, `external-log` và giữ cả `original-active` tại `~/t052-fix4-I7B-attempt-5`. Không xóa hoặc sửa lịch sử. Các archive 1–4 giữ nguyên; runner kiểm lineage **5→4→3→2→1**.

Pre-spec attempt 6: [pre_spec.json](T052-fix4-I7B-FIX5-registration/pre_spec.json), SHA **`dbf5f87fb428e60e88466037f57165d0f126469c40d66103bdecfa9a7fd524b4`**, UTC **2026-11-30T13:07:20.750388+00:00**. So sánh freeze xác nhận toàn bộ policy/plan/meter/sources/control/measurement/verdict/rules/routing/binding/guide-export giữ nguyên. Trong cấu hình probe chỉ đổi mô tả ODB handoff; thêm checkpoint protocol và stop condition, giữ prefix stop conditions cũ. Lineage dẫn rõ attempt 5 NOT_EXECUTED và probe FAIL.

Giữ đủ **39 net, 49 anchor, 196 diode, 4/gate, 40 µm, 995 target và 128 thiếu vẫn null/FAIL**. Mọi deadline/log giữ nguyên: all container/worker/TERM→KILL/flock/host **1800/600/10/60/1890 s**; probe **800/700/45/880 s** (container/end-to-end/binding/host), cleanup ≤20 s, host tổng ≤900 s. Log FD trực tiếp, `stdbuf`, Python unbuffered; container read-only, network=none, một mount ghi `/out` không đổi. Không sửa luật v2/v3, gates, protected/evidence, I7A hoặc ngưỡng; H-B vẫn xung đột `plan.json:529`.

Đã kiểm **140/140 test** (42 I7B + 9 FIX2 + 12 FIX3 + 11 FIX4 + 8 FIX5 + 35 I6B + 23 v2), **py_compile 21/21**, `git diff --check`. Regression mới tái hiện bằng filesystem thật trên `/proc/self/fd/N` và chạy mã attempt 5 đúng SHA tới lỗi `.1` trước child; bản sửa kiểm đọc bằng subprocess thật, SHA đổi, lỗi child/writer, giữ file phụ, scope/symlink, archive activation/tamper và trạng thái NOT_EXECUTED. Fixture selected-route chuyển sang file thật, fixture lineage thêm thế hệ 5; assertion scope/nền/guard cũ giữ nguyên.

Dry-run probe và all đều **exit 0**, stderr rỗng; **1.746 input + 211 host SHA**, protected **4/4**, evidence **9/9**, lineage/seal nguồn và finally hashes đều qua. Log, compile/freeze comparisons và manifest tại `/tmp/t052-fix4-I7B-FIX5-checks/`. Native write_db/readDb trên checkpoint mới, selected-route/extraction/merge/report, replay SS/annotation/STA và closure attempt 6 đều **CHƯA KIỂM**; test filesystem/mock/report cũ không phải bằng chứng native mới. Không Docker/OpenROAD/EDA/DRT/RCX/Magic/full/tag/push trong phiên.

Commit bàn giao qua **`/tmp/t052-fix4-I7B-FIX5-checks/commit/I7B-FIX5.bundle`**, parent `6b62aab…f09`; SHA commit/bundle và whitelist trong `commit/commit-info.json`. Object/index/bare repo riêng trong `/tmp`, giữ HEAD/index chung và đề I4 untracked; không commit runs hoặc ghi dòng AI attribution.

Sau khi nhập bundle và xem code, Claude chạy **archive → probe**:

```bash
set -euo pipefail
cd ~/soc-teleport-agy-t052-fix4-I4B
python3 -B SoC/openlane/soc/t052fix4/archive_fix4_i7b_fix5.py --activate
python3 -u -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage probe 2>&1 | tee ~/soc-teleport-logs/T052-I7B-probe6.log
```

**Dừng để Claude xem** `probe-container/probe/complete.json`, binding/calls.json, hai `route-input-integrity.json` (mutation và SS replay), raw/extracted/merged guide, native segments, session proofs, SS worker/probe-integrity và raw logs/reports. Cần completion/seal đúng parent, SHA trước/sau bằng nhau, checkpoint thành công đã xóa, mọi guard/coverage/annotation qua. Nếu probe lỗi, giữ nguyên artifact và không chạy all hoặc tự thử lại.

Chỉ sau probe hoàn tất và Claude xem kết quả, chạy riêng **all**:

```bash
set -euo pipefail
cd ~/soc-teleport-agy-t052-fix4-I4B
python3 -u -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage all 2>&1 | tee ~/soc-teleport-logs/T052-I7B-run6.log
```

DONE-codexB-I7B-FIX5
