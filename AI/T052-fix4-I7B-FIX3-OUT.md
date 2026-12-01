# T052-fix4-I7B-FIX3 — codexB

Đã chuẩn bị **attempt 4**. Attempt 3 giữ **FAIL_BINDING (C/STA/nom_tt_025C_1v80)**; B600-ARE chưa chạy. HEAD nhận việc: `f456ec95f56a804a3d6acd16cfaf29f6679ec2f7`. Chưa gọi Docker/OpenROAD thật trong phiên này; probe và kết quả vật lý vẫn **CHƯA KIỂM**.

Rà API trong toàn bộ diff FIX2, gồm cả selected child, guide, vòng đời incremental và ODB tạm. Bảng chi tiết có nguồn/symbol, dữ liệu quan sát và giới hạn suy luận: [T052-fix4-I7B-FIX3-API.json](T052-fix4-I7B-FIX3-API.json).

| API | Kiểu / bằng chứng | Xử lý attempt 4 |
|---|---|---|
| `getDirtyNets()` | C++ `std::set<dbNet*>`; **SwigPyObject không iterable đã thấy thật** trong traceback run3 | Bỏ getter khỏi production. Không dùng bool/list/len/cast để giả thành tập rỗng. Probe ghi type/repr/iteration error. |
| `getNetsToRoute()` | C++ vector; Python GRT thiếu typemap STL, dự kiến opaque. **Kiểu trong image chờ probe**, chưa gọi thành công trên host | Bỏ getter khỏi production. Process mới; chọn đúng 39 net bằng Tcl, kiểm completion count và tập guide/segment đầu ra. |
| `addNetToRoute(dbNet*)` | C++ void → Python None theo SWIG; native còn chờ probe | Production dùng `grt::add_net_to_route` với exact `dbBlock.findNet` và tên DB nguyên bản; không qua wildcard `get_nets`. Probe thử cả Python và Tcl trong các process riêng. |
| `clear()` | C++ void → None; không cần iterator. Source cho thấy **không xóa selection/dirty set** | Giữ ở router cha chưa từng chọn/đánh dấu net. Probe thử trước và sau import guide; không tái dùng process diagnostic để chọn route. |
| `global_route`, seed/critical setters | Void native; đường Tcl trả scalar string qua helper catch-tag có sẵn | Giữ một selected search đúng 39, seed/perturbation/critical = 0. Probe chạy trên B600 gốc trong RAM, không diode. |
| Start/end incremental | Dùng cờ Tcl của `global_route`; header này không có methods `startIncremental/endIncremental` | Giữ phiên rỗng với hai lệnh liền nhau, không thao tác DB giữa chúng. Không gọi `IncrementalGRoute.updateRoutes` trả vector opaque. |
| Đọc/ghi guide, segment | Native void, Tcl scalar; file qua parser strict có sẵn | Giữ splice đúng 39 block và guard segment toàn chip. Probe kiểm read → clear → read → empty report và round trip segment. |
| ODB tạm, duyệt net/cell | `write_db` và các ODB scalar/dbSet đã dùng ở I4B/I6B/I5A; không thêm Python STL của GRT | Đường production giữ nguyên; probe chỉ `readDb` (ODB chứa LEF tech/masters), kiểm bất biến cell; tuyệt đối không `write_db`. |

Nguồn ghim **edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6**: [GlobalRouter.h](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/include/grt/GlobalRouter.h), [GlobalRouter-py.i](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter-py.i). Python `.i` chỉ include typemap string, không include/template set/vector. Đây khác [GlobalRouter.i của Tcl](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.i); template vector-int bên Tcl không chứng minh Python iterator. [ODB dbtypes.i](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/src/swig/python/dbtypes.i) đổi dbSet/vector sang Python list trong wrapper ODB; typemap đó không tự áp vào wrapper GRT.

Guard báo cáo rỗng giữ điều kiện không reroute bằng vòng đời mới và log native: parent mới, không gọi dirty API, không có thao tác DB khi callback đang mở; bắt buộc có `GRT-0096` và từ chối `GRT-0009`/`rerouting`, kể cả 0 net. Trong [GlobalRouter.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp), thông báo 0009 xuất hiện trước initFastRouteIncr/findRouting. `empty-report.log` được ghi trực tiếp qua FD stdout trong hai lệnh; hash log vào session-proof và evaluator kiểm lại. Restore FD ngay cả khi Tcl lỗi. Log được phát lại vào stdout cha để giữ parser overflow cũ; file riêng và native `.openroad.log` hiện trực tiếp trong lúc chạy.

**Giới hạn rõ ràng:** không còn đo dirty-set native trước/sau bằng getter. Trường tương thích `native_incremental_dirty_nets=[]` đi kèm `empty_reporting_evidence` ghi phương pháp vòng đời/log, không được hiểu là đã duyệt opaque set. Nếu xuất hiện reroute ngoài dự kiến, kiểm log dừng **sau lời gọi**, trước xuất **ODB cuối**; ODB tạm route-input vẫn được tạo trước đó theo protocol FIX2. Mất log native cũng dừng. Guard segment toàn chip, cell, terminal, partition, replay, exact39 và mọi ngưỡng giữ nguyên.

Thiết kế ARE không đổi: **39 net, 49 anchor, 196 diode, 4/gate, 40 µm**; một selected child mỗi session, không DPL/repair_antennas/full GRT nền. Giữ meter I6B, đủ 995 target, 128 tên thiếu số vẫn null/FAIL, luật v2/v3, R1–R6 và xung đột plan.json:529. Không dùng overflow của child để thay overflow toàn chip.

Probe là **một container**, bên trong ba OpenROAD process mới: `binding`, `selection`, `reporting`. Chỉ nạp B600 ODB chứa LEF, không Liberty/SDC/STA. Mỗi API in kiểu/kết quả vào `/out/probe/<mode>/calls.json` và log; opaque không iterable là quan sát hợp lệ của diagnostic, không là tập rỗng. Mỗi nhánh có `complete.json`; nhánh reporting phải chứng minh segment toàn chip bằng nhau. Không chèn diode, không xuất ODB, không đo antenna/chấm luật, không ghi `results.json` kể cả khi probe lỗi.

Deadline probe: **TERM 290 s + KILL tối đa 10 s = 300 s** toàn container; từng OpenROAD TERM 85 s, KILL +10 s. Giữ read-only/network=none/flock 60 s và chỉ một mount ghi `/out`, tại scratch I7B. Host watchdog probe 380 s bao cả chờ khóa; cleanup Docker chỉ đúng tên probe, timeout 20 s. Container vật lý vẫn 1800 s, worker 600 s, grace 10 s, watchdog 1890 s như FIX2. Không retry/ghi đè output dở. `all/control/b600-are/evaluate` yêu cầu probe seal cùng pre-spec SHA; probe dừng sau kiểm compatibility, không gọi tiếp all.

Archive kiểm trong `/tmp/t052-fix4-I7B-FIX3-checks/attempt-3/`: **34 file raw / 294.675.961 byte**, **119 nguồn repo khớp đăng ký**, log run3 ngoài scratch; manifest SHA `ca1542b7ee0362cf07693c401cee823924c870a79b775b3cb84a56fb4ae2bf97`. Giữ lineage attempt 2 và 1. Sandbox chỉ cho ghi worktree và `/tmp`, nên scratch gốc chưa chuyển; lệnh archive bàn giao kiểm nguyên snapshot rồi lưu cả raw/original-active ở `~/t052-fix4-I7B-attempt-3`. Runner vẫn chặn ghi nếu scratch active còn thuộc attempt 3.

Pre-spec attempt 4: [pre_spec.json](T052-fix4-I7B-FIX3-registration/pre_spec.json), SHA **`2f18d3f5ae597cfef6da727048b2a89560e907663751e38e0b3be08230fa8ddc`**, UTC **2026-11-30T12:19:58.289210+00:00**. Dẫn attempt 3 SHA `038c04a6…515daf`, FAIL_BINDING, C/STA. So mọi khóa cũ: plan/policy/meter/sources/measurement_parameters/verdict/control/limitations/rules và các khối vật lý bằng nhau; routing_parameters chỉ đổi bridge chọn net. Thêm protocol binding/probe, stop conditions, runtime probe và SHA mã; không sửa pre-spec cũ.

Đã kiểm **121/121 test**: I7B 42, FIX2 9, FIX3 12, I6B 35, v2 23. Regression chạy đúng byte mã attempt 3 lấy từ commit f456ec9, kiểm SHA khớp registration, tái hiện TypeError bằng đối tượng có đúng tính chất không iterable; mã mới hoàn tất control mô phỏng. Đây không phải native reproduction mới. Test có Tcl 8.6 thật cho tên bus/raw escaped, scope/selection lỗi, log dirty/mất report, phục hồi FD khi lỗi, probe không chấm/kéo theo candidate, seal sai parent/no-verdict/tamper, all thiếu probe, archive đúng C/STA và tamper; vẫn chạy mọi test guard cũ và timeout/log FIX2.

**py_compile 16/16**, **dry-run probe exit 0**, **dry-run all exit 0**, stderr cả hai rỗng. Kiểm **1.741 input + 201 host reference**, protected **4/4**, evidence **9/9**, prior seals, archive lineage 3→2→1 và finally hashes đều qua. Log kiểm nằm trong `/tmp/t052-fix4-I7B-FIX3-checks/`. Không Docker/socket/EDA/DRT/Magic/full/tag/push; không sửa I7A, nguồn protected, luật hoặc pre-spec cũ. Native binding mới, Tcl bridge, selected GRT, guide reload/capture, STA/antenna/closure/verdict attempt 4 đều **CHƯA KIỂM**, phải xem probe trước.

Lỗi đã gặp và xử lý: không phân giải GitHub từ shell, dùng tool web lấy nguồn đúng commit (capture `.i` trong thư mục checks); không có `tclsh`/tkinter ở Python mặc định, dùng libtcl8.6 có sẵn qua ctypes **chỉ trong test**. Fixture cũ chỉ patch Tcl ở module gọi nên không phủ helper mới, đã patch đúng helper; tên escaped phải dùng key normalized nhưng truyền tên DB raw cho Tcl. Script kiểm freeze ban đầu gọi nhầm khóa không tồn tại `limits`, dừng trước khi ghi pre-spec; đổi sang so toàn bộ khóa cũ trừ danh sách thay đổi cho phép. Không phải lỗi native mới hay thất bại vật lý.

Commit bàn giao qua bundle **`/tmp/t052-fix4-I7B-FIX3-checks/commit/I7B-FIX3.bundle`**; SHA commit/bundle và file whitelist trong `commit/commit-info.json`. Object/index riêng dưới `/tmp`, không đổi HEAD/index chung, không ghi công AI, không commit runs hoặc đề I4 untracked.

Sau khi nhập bundle và duyệt code, chạy **archive → probe**:

```bash
set -euo pipefail
cd ~/soc-teleport-agy-t052-fix4-I4B
python3 -B SoC/openlane/soc/t052fix4/archive_fix4_i7b_fix3.py --activate
python3 -u -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage probe 2>&1 | tee ~/soc-teleport-logs/T052-I7B-probe4.log
```

**Dừng tại đây để Claude xem** `~/t052-fix4-I7B-scratch/probe-container/probe/`: `complete.json`, ba `calls.json`, các `probe.{stdout,stderr,openroad}.log`, `reporting/empty-report.log`, segment trước/sau và guide selected. Diagnostic phải ghi kiểu thật của cả hai getter; hai nhánh dùng production phải hoàn tất đúng scope/bất biến, không lỗi native. Đề FIX3 yêu cầu Claude xem probe trước all; không gộp bước tiếp vào script probe.

Sau khi Claude duyệt probe, chạy riêng **all**:

```bash
set -euo pipefail
cd ~/soc-teleport-agy-t052-fix4-I4B
python3 -u -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage all 2>&1 | tee ~/soc-teleport-logs/T052-I7B-run4.log
```

Kiểm archive runtime: `python3 -B SoC/openlane/soc/t052fix4/archive_fix4_i7b_fix3.py --verify-only`.

Kiểm offline đã chạy:

```bash
python3 -B SoC/openlane/soc/t052fix4/test_fix4_i7b.py --output /tmp/t052-fix4-I7B-FIX3-checks
python3 -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage probe --dry-run --local-check-dir /tmp/t052-fix4-I7B-FIX3-checks
python3 -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage all --dry-run --local-check-dir /tmp/t052-fix4-I7B-FIX3-checks
```

DONE-codexB-I7B-FIX3
