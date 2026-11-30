# T052-fix4-I7B-FIX2 — codexB

Đã chuẩn bị **attempt 3**, giữ attempt 2 là **FAIL_INCREMENTAL_GRT**. Chưa chạy Docker/OpenROAD thật trong phiên này. HEAD nhận việc: `27886b60c7d144fd9fd6875fb8f49aa3f8e0fbf6`.

## Nguyên nhân và mức chắc chắn

- Log thật attempt 2: đã qua guard anchor và vòng chèn diode, báo `rerouting 39 nets`, rồi `GRT-0226: Type2 ripup not type L.` tại lệnh kết thúc incremental. Chưa có ODB cuối, `repair.json`, session-proof hay verdict ARE. Không đổi `results.json` cũ thành PASS hoặc thành một lần chưa chạy.
- **Phân loại chính: (a), giới hạn của incremental khởi đầu từ guide nạp; pipeline I7B dùng sai vòng đời trạng thái router.** `readGuides → initGridAndNets → initNetlist` tạo danh sách FastRoute, rồi dựng `routes_` và usage từ hình guide; không chạy FastRoute. Incremental tiếp tục `initFastRouteIncr → initNetlist`. Đây không tương đương tiếp nối một phiên routing native đã hoàn tất. Bản nguồn local có SHA `2d49edbf…85de27c`, đúng nguồn đã ghim từ FIX trước. [GlobalRouter.cpp, commit edf00dff](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp).
- **Bằng chứng code cụ thể:** `FastRouteCore::addNet` luôn append `netID`, kể cả net đã có; `run()` chỉ xóa danh sách pending `net_ids_` ở cuối. Import guide không đi qua điểm cleanup đó; incremental thêm lại ID của net bẩn, nên pending list chứa ID lặp. Đây là thiếu bảo vệ vòng đời ở code native **(c)**, không phải bằng chứng sai số diode, số net hoặc cờ congestion **(b)**. [FastRoute.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/fastroute/src/FastRoute.cpp).
- **Giới hạn chẩn đoán:** pending-ID trùng là suy luận từ luồng source đã đọc; chưa có native backtrace/memory probe để chỉ đích danh net/edge gây 0226. Đã đọc khai báo private `newRipupType2(TreeEdge, TreeNode, …)`; chưa tải được body `ripupL/newRipupType2`, nên không khẳng định một nhánh bên trong chúng đã được debug trực tiếp. Không gọi đây là lỗi vật lý của 39 net. [FastRoute.h](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/fastroute/include/FastRoute.h).
- `read_global_route_segments` cũng gọi initGridAndNets rồi nạp segment; đổi tên lệnh import không giải quyết tiền điều kiện pending/tree. Full GRT lại toàn chip có thể dựng state nhưng không đáp ứng guard giữ nền, nên không dùng.
- Dữ liệu và SHA nguồn/log, thời gian C, archive, giới hạn kết luận: [T052-fix4-I7B-FIX2-diagnosis.json](T052-fix4-I7B-FIX2-diagnosis.json).

## Phương án attempt 3

1. Nạp ODB B600 và guide SS gốc; lưu native segment toàn chip, snapshot cell/terminal/partition. Chèn đúng **196 diode trên 49 anchor / đủ 39 net**, giữ **4 diode/gate, 40 µm**, site/halo/PG và toàn bộ guard FIX1. Trong bước chèn không mở callback incremental.
2. Ghi ODB tạm vào `/out/<session>/route-input.odb`. Process OpenROAD **mới** nạp ODB đó, cấu hình layer/RC cũ, không import guide, gọi `addNetToRoute` bằng đúng 39 dbNet sống. Kiểm danh sách native trước `global_route`; chọn seed 0, perturbation 0, critical nets 0 để độc lập góc STA. Một search duy nhất; guide và native segments đầu ra phải có đúng 39 net.
3. Cơ sở API: `findNets` chọn `nets_to_route_` khi không rỗng; nhánh native `globalRoute` clear state rồi khởi tạo từ danh sách ấy. Đây là GRT giới hạn ở 39 net, không tìm route cho nền. Các cell/obstruction vẫn có trong ODB. API C++ và lệnh Tcl chọn net có ở commit ghim. [GlobalRouter.h](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/include/grt/GlobalRouter.h), [GlobalRouter.tcl](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.tcl).
4. Ghép `merged.guide`: thay đúng 39 block bằng guide mới; **mọi block ngoài tập sửa giữ nguyên byte**. Router cha `clear()` rồi nhập guide ghép. Chạy phiên incremental **rỗng**, kiểm tập bẩn rỗng trước/sau: chỉ xuất guide và báo cáo congestion, không gọi đường reroute.
5. Guard native segment toàn chip trước/sau vẫn giữ: khác ngoài 39 net thì ERROR. Snapshot mọi cell/terminal cũ và functional partition phải giữ. Replay độc lập cho TT/SS/FF phải bằng toàn bộ native segment phiên mutation. C tiếp tục phiên rỗng và mọi route bất biến.
6. **Overflow lấy từ toàn chip đã ghép**, qua GRT-0096 của process cha; không dùng số 0 của child 39 net để chứng minh R6. Source `updateEdgesUsage` nạp usage toàn guide; `reportCongestion` tính lại capacity/usage/overflow 3D. Child không thấy demand của route nền, nên có thể chọn đường gây overflow khi ghép; khi đó **R6 FAIL**, không retry, mở rộng net hay dịch cell để cứu. Không có bảo đảm closure.

Không đổi meter I6B, 995 target, null policy, 128 tên thiếu số, ngưỡng hay luật R1–R6. Không DPL, repair_antennas, full GRT nền, DRT, Magic, full flow, tag hoặc phần I7A. H-B vẫn xung đột `plan.json:529`.

## Deadline và log

- **Mỗi container: 1.800 s**, TERM rồi KILL sau **10 s**; deadline bao cả Python điều phối lẫn mọi OpenROAD con. **Mỗi worker OpenROAD: 600 s**, cùng grace 10 s. `flock -w 60`; host watchdog 1.890 s và cleanup Docker có timeout 20 s, chỉ đúng tên container I7B hiện tại. Không retry tự động; output dở giữ để duyệt và bị từ chối ghi đè.
- `_run_or` capture toàn bộ log tới lúc process xong được thay riêng ở I7B bằng descriptor ghi file trực tiếp, `stdbuf -oL -eL`, `PYTHONUNBUFFERED=1`, cùng native `-log`. Log sống: `outputs/<name>/<session>/<label>.{stdout,stderr,openroad}.log`; route con nằm trong `<session>/selected-route/selected.*.log`. Có thể `tail -F` các file này khi container đang chạy.
- C run2 host elapsed **10.890,151 s**, nhưng `started.json` **11:40:00Z** → `job_done` **11:43:39Z**, khoảng **219,39 s** chạy container. Phần lớn thời gian host là chờ khóa; không diễn giải nhầm C đã chạy GRT ba giờ. Deadline mới chặn cả hai loại chờ.

## Archive, đăng ký và kiểm

- Đã copy/kiểm SHA attempt 2 tại **`/tmp/t052-fix4-I7B-FIX2-checks/attempt-2/`**: **126 file / 866.737.131 byte** raw, **116 nguồn repo nguyên bản** khớp registration, log run2 ngoài scratch. Manifest SHA **`f65ac783b706aa85a45e3c28ee8da2c23000dcdea293817dc4d3f3fd18869988`**. Giữ nguyên attempt 1 và lineage của nó. Scratch attempt 2 gốc chưa bị ghi/chuyển vì sandbox chỉ cho ghi worktree và `/tmp`.
- Lệnh archive bàn giao tạo `~/t052-fix4-I7B-attempt-2`, kiểm snapshot đúng pre-spec attempt 3 rồi mới chuyển scratch gốc vào `original-active/`; giữ cả `raw/` lẫn bản gốc. Runner chặn mọi ghi nếu active registration còn thuộc attempt 2. Manifest archive runtime có timestamp riêng; lineage ràng buộc SHA của toàn bộ raw/source/log, không phụ thuộc timestamp của bản copy.
- Pre-spec: [T052-fix4-I7B-FIX2-registration/pre_spec.json](T052-fix4-I7B-FIX2-registration/pre_spec.json), SHA **`038c04a64dfb1361774d2e233d9e8508974c7bec4c7456a5563d6735b9515daf`**, UTC **2026-11-30T11:58:55.518591+00:00**, attempt **3**. Dẫn chiếu attempt 2 SHA `03dee78d…753f35`, FAIL_INCREMENTAL_GRT, archive và lineage attempt 1. So cấu trúc: nguyên plan; policy chỉ đổi routing; meter/sources/measurement_parameters/verdict/limits và ngưỡng cũ bằng nhau. Thêm protocol route và runtime deadlines; không sửa pre-spec cũ.
- **109/109 test**: I7B 42 + FIX2 9 + I6B 35 + v2 23. Regression chạy đúng byte mã Python attempt 2 từ git, kiểm SHA registration, dùng phản hồi FastRoute mô phỏng từ log thật: đã chèn 196/đánh dấu 39 rồi tái hiện 0226; mã mới đi qua đường selected child và không reroute state import. Đây **không phải** native reproduction trên OpenROAD thật. Test mới còn kiểm selection đúng 39, rò route nền, ghép guide, malformed/duplicate guide, full-chip overflow khác child zero, archive/activation/tamper, log hiện trước exit và process bỏ qua TERM bị KILL đúng hạn.
- **py_compile 12/12**, **dry-run all exit 0**, stderr rỗng; **1.737 input + 198 host reference**, protected **4/4**, evidence **9/9**, kiểm archive/lineage/seal trước và finally qua. In hai lệnh container có deadline, không gọi Docker. `git diff --check` sạch. Log kiểm tại `/tmp/t052-fix4-I7B-FIX2-checks/`.
- Lỗi gặp và cách xử lý: không có binding OpenDB/nguồn ripup đầy đủ trên host, curl không phân giải được GitHub; dùng nguồn GlobalRouter local đã ghim SHA và các file upstream commit chính xác đọc được qua web, ghi rõ phần suy luận. Giữ regression native là CHƯA KIỂM. Tránh nhầm overflow child với toàn chip bằng phiên báo cáo rỗng trên guide ghép; tránh mất guide ghép do `-guide_file` ghi lại bằng cách lưu riêng `merged.guide` và `fresh.guide`.
- Lỗi đóng bundle ban đầu: kho Git bare tạm chưa có HEAD nên kiểm diff thiếu commit cha đã xét cả cây repo và gặp UnicodeDecodeError trên output; sửa công cụ đóng gói để truyền rõ `27886b6` vào `git diff --cached --check`. Không đổi code hay pre-spec để xử lý lỗi Git.
- **Chưa kiểm:** binding native mới `clear/getDirtyNets/getNetsToRoute/addNetToRoute`, GNU timeout/stdbuf trong image, 196 site/diode thật, selected GRT, guide round trip, overflow/antenna/STA/convergence/verdict attempt 3. API lỗi/thiếu artifact/route nền đổi đều dừng; không đổi thành clean hoặc PASS. Kết quả vật lý ARE vẫn CHƯA KIỂM.

## Bàn giao cho Claude

Commit qua bundle **`/tmp/t052-fix4-I7B-FIX2-checks/commit/I7B-FIX2.bundle`**; SHA commit/bundle và danh sách file nằm trong `commit/commit-info.json`. Object/index riêng dưới `/tmp`; không đổi HEAD/index dùng chung, không push, không ghi công AI, không commit runs hay đề I4 untracked.

Sau khi nhập bundle và duyệt, chạy (Bash):

```bash
set -euo pipefail
cd ~/soc-teleport-agy-t052-fix4-I4B
python3 -B SoC/openlane/soc/t052fix4/archive_fix4_i7b_fix2.py --activate
python3 -u -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage all 2>&1 | tee ~/soc-teleport-logs/T052-I7B-run3.log
```

Kiểm archive riêng: `python3 -B SoC/openlane/soc/t052fix4/archive_fix4_i7b_fix2.py --verify-only`.

Kiểm offline đã chạy:

```bash
python3 -B SoC/openlane/soc/t052fix4/test_fix4_i7b.py --output /tmp/t052-fix4-I7B-FIX2-review
python3 -B SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage all --dry-run --local-check-dir /tmp/t052-fix4-I7B-FIX2-checks
```

Dry-run ở thư mục local khác phải có bản archive attempt 2 khớp trong `attempt-2/`; kiểm không có local override sau activation sẽ dùng archive runtime ở home. Khóa bận quá 60 s thì dừng và giữ output; không tự chạy lại attempt 3.

DONE-codexB-I7B-FIX2
