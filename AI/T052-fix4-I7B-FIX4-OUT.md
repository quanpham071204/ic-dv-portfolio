# T052-fix4-I7B-FIX4 — codexB

Đã sửa bước trích/ghép guide và chuẩn bị **attempt 5**, từ HEAD `2c68139dea2b0141ebf15d902643a2ea5e28ab3e`. Attempt 4 giữ **FAIL_SELECTED_GUIDE_SCOPE** tại B600-ARE/mutation/selected-route; không sửa log, kết quả hoặc pre-spec cũ. Chưa chạy Docker/OpenROAD trong phiên này. Probe native, STA mới và closure của attempt 5 vẫn **CHƯA KIỂM**.

Đối chiếu chỉ đọc trên dữ liệu attempt 4, trước khi sửa code:

| Phép kiểm | Kết quả |
|---|---:|
| Block trong guide nguồn / export thô | 35.133 / 35.133 |
| Net trong native `selected.segments` | đúng 39, khớp toàn bộ tập đăng ký |
| Block nền ngoài tập chọn | 35.094 |
| Block nền giống nguyên byte với nguồn | 0 / 35.094 |
| Block nền có cùng multiset rectangle với nguồn | **35.094 / 35.094** |
| Block nền đảo đúng thứ tự rectangle của nguồn | **35.094 / 35.094** |
| Block được chọn thay đổi | 38 / 39 |

Vì vậy cần chỉnh nhận định “hình khác”: trên toàn bộ nền, các rectangle giữ nguyên, chỉ thứ tự đảo lại. Ví dụ `T052_buf_100_out` trong [diagnosis](T052-fix4-I7B-FIX4-diagnosis.json) có đủ tám rectangle giống nhau theo thứ tự ngược. Điều này vẫn vi phạm yêu cầu giữ byte nếu dùng export thô làm nền; không chứng minh router đã route lại nền. Log xác nhận demand 2.319 và `GRT-0014 Routed nets: 39`. SHA guide thô `fb5d3ece…d7b5e`, nguồn `6ff6d184…a3c9f`.

Chuỗi nguồn ghim **edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6** giải thích hai tập khác nhau. Trong [GlobalRouter.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp), `findNets()` dùng `nets_to_route_`; `globalRoute()` đặt kết quả tìm đường vào `routes_` và in kích thước đó. `clear()` xóa trạng thái router, không xóa dbGuide trong ODB. `saveGuides()` bỏ qua net không có trong `routes_`. Trong [GlobalRouter.tcl](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.tcl), `-guide_file` gọi `write_guides` sau native route. Do vậy tập net được route không phải phạm vi file DB-guide xuất ra.

Nền đến từ **dbGuide trong `route-input.odb`**: parent đã `read_guides` nguồn trước khi chèn diode và ghi checkpoint. `readGuides()` gọi `saveGuidesFromFile()`, tạo lại dbGuide cho từng rectangle. Sau đó child giữ dbGuide của net ngoài 39 trong khi thay guide của net được route. Việc thứ tự đảo hoàn toàn là bằng chứng dữ liệu cho lần nhập/xuất DB này; không cần giả định hình học bị tính lại. Probe mới xuất `embedded-before.guide` ngay trước selected-route để kiểm trực tiếp nền DB trước/sau cùng writer. Chưa gọi OpenDB native mới để duyệt dbGuide trong phiên này; nguồn `GlobalRouter.cpp` ghim có SHA `2d49edbf…8de27c`, bản đọc lưu trong thư mục checks/source.

Bản sửa thực hiện tuần tự:

1. Giữ `raw-export.guide` nguyên trạng, cùng `embedded-before.guide` và segments native. Bắt buộc native segments có **đúng 39 net, mỗi net có geometry**; universe guide thô, guide DB trước route và guide nguồn phải bằng nhau. Mọi block nền trong export DB trước/sau phải giống byte.
2. `extract_selected_guides()` chỉ chép 39 block ứng với tập segments đã kiểm sang `selected.guide`. Kiểm lại tập và từng block bằng export thô. Không đưa block nền thô vào artifact này.
3. `splice_guides()` vẫn từ chối đầu vào khác đúng tập chọn. Thay đúng 39 block mới, lấy mọi block khác từ **guide nguồn**. Parser/ghi file dùng bytes qua UTF-8, không chuẩn hóa CRLF; guard kiểm cả thứ tự net nguồn, byte nền và byte từng block thay. Evaluator kiểm độc lập lại các SHA, extraction, scope và phép ghép. Guard native segments toàn chip, cell, terminal, topology và replay giữ nguyên.

**Chấp nhận tìm đường cô lập như bước tạo ứng viên có điều kiện:** nó không biết demand nền, nên không có chứng cứ congestion closure từ child. Sau ghép, parent mới phải nhập đủ guide và đo usage/overflow toàn chip; overflow > 0 vẫn làm **R6 FAIL**, không reroute nền, DPL hoặc thử cứu. Giữ nguyên các ngưỡng và cách chấm.

Đã rà đường nạp usage ưu tiên. `readGuides()`/`updateEdgesUsage()` chỉ thêm usage 3D; `globalRoute()` thường lại `clear()`/khởi tạo FastRoute, nên đọc guide trước selected search không giữ demand đó. [FastRoute.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/fastroute/src/FastRoute.cpp) xác nhận clear/initEdges xóa usage. Đường incremental giữ trạng thái nhập từng lỗi lifecycle GRT-0226 ở attempt 2; `readSegments()` cũng không nạp usage. Chưa tìm được đường public API an toàn đã có bằng chứng cho cả trạng thái tìm đường 2D/3D và nền cố định trong image này. Không coi “read guide rồi route” là giải pháp đã được chứng minh. Cách cô lập hiện tại có thể tạo ứng viên kém hơn; mọi acceptance vẫn dựa vào phép đo sau ghép.

Probe mới là **rehearsal trên dữ liệu thật**, gồm diagnostic binding rồi một worker end-to-end:

- Dùng production `session()` để chèn đủ 196 diode trong RAM, route child đúng 39, extract, merge và báo cáo incremental rỗng. Chạy toàn bộ guard cell cũ, terminal cũ, partition, legal site, diode, commands và route ngoài tập. So source segments với I6B đã niêm phong.
- Checkpoint đưa cho child dùng Linux **memfd** và `/proc/<owner>/fd/<fd>`; SHA ràng buộc request, giữ FD đến khi child xong, đóng cả khi lỗi. Không ghi ODB hoặc final views ra đĩa.
- Ghi journal/audit/partition từ design vừa mutation; chạy **OpenROAD process mới**, gọi production `sta_worker()` replay journal ở **SS**. So snapshot, partition và route toàn chip với mutation; chạy RC, parasitics và toàn bộ report writer SS, gồm data_long và segment observations.
- Kiểm marker/hash, parser slew/cap/slack, coverage, annotation và đủ 3.001 lá × hai cạnh hữu hạn. Ghi overflow/hội tụ quan sát được; không chấm luật hay ghi verdict. Overflow/hội tụ số học chưa đạt vẫn được lưu để đọc, còn lỗi coverage/annotation/invariant dừng probe.

Mọi artifact native nằm dưới **`/out/probe/`**; HOME/TMPDIR cũng trỏ vào đó và có guard không phát sinh file native ngoài thư mục. Envelope host như command/stdout/stderr/timing và preflight checks giữ cơ chế runner cũ. Không ghi `results.*`, evaluation, job_done, ODB hoặc final view; thất bại cũng không ghi verdict. `all/control/b600-are/evaluate` vẫn yêu cầu probe seal cùng parent; probe không tự chạy all.

Đã phát hiện phụ thuộc ẩn ở SS writer: hàm segment cũ chỉ tìm insertion tại `/out/*-soc-insertchannelwaypoints`, không hợp probe. Thêm `segments_i7b.py` dùng `request['insertion_path']` đã ràng buộc. Phần còn lại của thuật toán đo giữ nguyên byte và có regression so với hàm nguồn; không sửa worker dùng chung cũ.

Probe: container **TERM 800 s + KILL 10 s**; binding 45 s, end-to-end worker 700 s; flock 60 s; host watchdog 880 s, cleanup tối đa 20 s. Giới hạn native/container ≤ 810 s, host watchdog kèm cleanup ≤ **900 s**. Các deadline thực thi all giữ nguyên **1800/600/10/60/1890 s**, cùng log FD trực tiếp, `stdbuf`, unbuffered Python/native log, read-only/network=none và một mount ghi `/out`.

Một phát hiện cần giữ khi Claude đọc probe: parse offline **C/SS của attempt 4** cho thấy 1.059 unannotated và **7.115 partially unannotated drivers**, 8.173 tên duy nhất; context 1.139 exemption khớp DEF. Guard annotation hiện có từ chối dữ liệu này. Regression dùng nguyên report/hash cũ xác nhận bị từ chối; không tính lại verdict C hay suy ra verdict B600-ARE. “C chạy xong” chỉ là completion. Probe mới sẽ dừng nếu annotation mới gặp tình trạng tương tự; không được bỏ guard để đi tiếp all.

Archive kiểm ở `/tmp/t052-fix4-I7B-FIX4-checks/attempt-4/`: **177 file raw, 968.762.652 byte**, **123 nguồn repo khớp đăng ký**, log run4 ngoài scratch; manifest SHA **`278878f623a80b5a3cc9b3240dfe0634a8c37d0181d305ac32cf682d9fcf7443`**. Có C seal hoàn tất, đúng traceback selected-guide, checkpoint mutation, và chứng minh chưa merge/xuất proof/job_done/evaluation ứng viên. Giữ lineage 4→3→2→1. Sandbox chỉ ghi worktree và `/tmp`, nên chưa relocate scratch gốc; helper bàn giao kiểm snapshot đã đăng ký trước khi giữ cả raw/original-active tại `~/t052-fix4-I7B-attempt-4`.

Pre-spec attempt 5: [pre_spec.json](T052-fix4-I7B-FIX4-registration/pre_spec.json), SHA **`d32953394e2c69d54318bc3f07392db1318c7148b045b7b42d4923e523cef8ca`**, UTC **2026-11-30T12:54:20.250066+00:00**. Plan/policy/meter/sources/control/measurement_parameters/verdict/limitations/rules/binding protocol giữ nguyên; đủ 39 net, 49 anchor, 196 diode, 4/gate, 40 µm, 995 target và 128 thiếu vẫn null/FAIL. Chỉ thay extraction protocol, probe, SHA/lineage và deadline riêng probe. Giữ prefix toàn bộ stop conditions cũ. Không sửa pre-spec cũ, luật, protected/evidence, I7A hay dữ liệu lịch sử; H-B vẫn xung đột plan.json:529.

Kiểm staged diff lần đầu phát hiện một dòng trống cuối `segments_i7b.py` được sao chép. Đã bỏ dòng đó trong mã chạy, giữ nguyên bản freeze trước thực thi SHA `467cea48…2a2b5` cùng nguồn cũ tại `registration/pre-execution-draft-1/`, rồi đóng băng bản cuối nêu trên. Chưa có native run dùng bản nháp. Chỉ snapshot nguồn cũ được đánh dấu binary trong `.gitattributes` tại thư mục archive để bảo toàn byte; mã chạy vẫn qua whitespace check bình thường. Dry-run cuối dùng SHA mới; bản dry-run nháp cũng được giữ trong checks.

Đã kiểm **132/132 test**: I7B 42, FIX2 9, FIX3 12, FIX4 11, I6B 35, v2 23; **py_compile 19/19**, `git diff --check`. Test gồm export thật attempt4, exact39/missing/extra native net, nền DB bị đổi, CRLF, Linux memfd với subprocess thật và đóng FD khi lỗi, end-to-end orchestration/failure retention, parser annotation thật của C, deadline, seal/lineage và mọi guard cũ. Native ODB/route/STA trong test vẫn là mock hoặc report cũ; memfd subprocess thật không phải OpenROAD. Các fixture cũ đã cập nhật đúng artifact contract và lineage bốn thế hệ, không nới assertion giữ nền/scope.

Dry-run probe và all đều **exit 0**, stderr rỗng; **1.744 input + 208 host SHA**, protected **4/4**, evidence **9/9**, prior seals/archive lineage và finally hashes qua. Log, danh sách compile và freeze comparisons tại `/tmp/t052-fix4-I7B-FIX4-checks/`. Không Docker/socket/OpenROAD/EDA mới, DRT/RCX/Magic/full/tag/push. Native memfd+ODB handoff, writer DB trước/sau, runtime annotation mới, probe end-to-end và closure attempt 5 đều phải kiểm thật bằng lệnh dưới.

Commit bàn giao qua **`/tmp/t052-fix4-I7B-FIX4-checks/commit/I7B-FIX4.bundle`**, parent `2c68139…ab3e`; SHA commit/bundle và whitelist trong `commit/commit-info.json`. Object/index/bare repo riêng dưới `/tmp`; không đổi HEAD/index chung, không commit runs hoặc đề I4 untracked, không ghi công AI.

Sau khi nhập bundle và duyệt code, Claude chạy archive rồi probe:

```bash
set -euo pipefail
cd ~/soc-teleport-agy-t052-fix4-I4B
python3 -B SoC/openlane/soc/t052fix4/archive_fix4_i7b_fix4.py --activate
python3 -u -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage probe 2>&1 | tee ~/soc-teleport-logs/T052-I7B-probe5.log
```

Dừng để Claude xem `~/t052-fix4-I7B-scratch/probe-container/probe/complete.json`, binding/calls.json, hai selected-route export/extraction, mutation/session-proof.json, end-to-end/sta/nom_ss_100C_1v60/{session-proof,worker,probe-integrity}.json và raw logs/reports. Phải có completion/seal đúng parent và không có lỗi native/invariant/coverage/annotation. Nếu probe dở hoặc lỗi, giữ nguyên artifact, không chạy all/ghi đè/thử lại tự động.

Chỉ sau khi probe đi hết và Claude đọc kết quả, chạy riêng:

```bash
set -euo pipefail
cd ~/soc-teleport-agy-t052-fix4-I4B
python3 -u -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage all 2>&1 | tee ~/soc-teleport-logs/T052-I7B-run5.log
```

Kiểm archive: `python3 -B SoC/openlane/soc/t052fix4/archive_fix4_i7b_fix4.py --verify-only`.

Lệnh kiểm offline đã chạy:

```bash
python3 -B SoC/openlane/soc/t052fix4/test_fix4_i7b.py --output /tmp/t052-fix4-I7B-FIX4-checks
python3 -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage probe --dry-run --local-check-dir /tmp/t052-fix4-I7B-FIX4-checks
python3 -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage all --dry-run --local-check-dir /tmp/t052-fix4-I7B-FIX4-checks
```

DONE-codexB-I7B-FIX4
