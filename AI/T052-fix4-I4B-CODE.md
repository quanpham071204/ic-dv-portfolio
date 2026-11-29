# T052-fix4-I4B — pipeline H-B, codexB

- Nhánh `t052-fix4-I4B/20261129`, gốc `aa2e5f5`; chỉ thêm file mới trong `t052fix4/`, báo cáo này và nối NOTES.
- Một lệnh, từ worktree I4B: `python3 -B SoC/openlane/soc/t052fix4/run_fix4_i4b.py --stage all`.
- Kiểm trước: cùng lệnh thêm `--dry-run`; không mở Docker/socket, không xin vượt sandbox.
- Stage riêng: `prepare`, `k1-39`, `freeze-k1-39`, `b600`, `b560`, `evaluate`, `pin-access`, `report`, `self-test`.
- Host: `run_fix4_i4b.py`; worker: `container_exec_i4b.py`; hợp đồng/hash: `fix4_i4b_common.py`.
- Adapter chấm: `evaluate_fix4_i4b.py`, gọi nguyên `evaluate_fix4_i4.py`; chèn/STA/pin dùng nguyên `insert_fix4_i4.py`.
- Snapshot Tcl: `read_snapshot_i4b.tcl`; kiểm Python: `test_fix4_i4b.py`; không sửa bản I3/I4 đã commit.
- `all` tự ghi pre-spec execution SHA/UTC trước container đầu; pre-spec dẫn xuất chỉ thay nền bằng K1_39 đã niêm phong, gắn SHA cha/seal.
- Dry-run chỉ tạo pre-spec preview riêng; worker từ chối dùng preview để chạy EDA. Chưa tạo đăng ký execution trong phiên này.
- Mỗi container được bọc `flock /home/quanpham071204/.openlane.lock`, digest 2.3.10 cố định, `--read-only --network=none --pull=never`.
- Chỉ `/out` trong scratch I4B được mount ghi; input/PDK/T042-d/mã đều chỉ đọc; host cũng có khóa riêng trong scratch.
- K1 nguồn `~/t052-fix4-I-scratch/k1_base/soc_top.odb`, SHA đầy đủ `0cff41485d37324cca70381ed45ef0fd465877869bbb13ab3abf716c7dd6de33` đã kiểm.
- Đối chứng chạy đúng `37 Odb.DiodesOnPorts → 38 OpenROAD.RepairAntennas → 39 OpenROAD.ResizerTimingPostGRT` qua CLI `openlane.steps`.
- Cấu hình resolved T042-d; chỉ đổi DESIGN_DIR và CTS600 như I3; xác nhận heuristic diode vẫn tắt.
- Chụp raw placement và ngay sau đúng `read_current_odb` ở K1/K1_39; so master/XY/orient/status/dont_touch, lệch thì dừng.
- Niêm phong mọi file K1_39; tái dựng 320 mapping, occupancy, original masters, pin cap có diode; mất/đổi root/driver/sink topology thì dừng.
- B600: target600/3 vòng; B560: target560/4 vòng; incremental GRT, halo macro_output18,5/nhóm khác20 µm, `_22312_` noswap, không eviction.
- Sau chèn chỉ CheckAntennas và STA TT/SS/FF bằng replay incremental; không chạy lại repair/resizer, bước42 hoặc DRT.
- Chấm ngay sau mỗi ứng viên; giữ L70 K1→37→38→39 và K1_39→chèn, allowlist rỗng; không miễn diode/hold.
- Xuất đầy đủ delta từng bước, mọi diode/hold với master/net/clock; clock đủ3.001 lá×3 góc×2 cạnh, so d39 gốc/d36/K1_39.
- Giữ cả hai công thức latency, ngưỡng I4 và float thô; thiếu/NaN số đo là ERROR kể cả khi một cổng trước đã FAIL.
- Pin_access chỉ chạy khi đủ cổng offline; kiểm đúng ODB/51 buffer/102 chân; SRAM API rỗng để null — CHƯA KIỂM.
- Sau container, kể cả exit khác0, tự kiểm protected/evidence; chặn tái dùng output bị sửa; output dở dang phải được xem log trước khi chạy lại.
- Đầu ra: `~/t052-fix4-I4B-scratch/{registration,inputs/k1_39,outputs,evaluation,pins,checks,errors}/`, `results.json` và `results.md`.
- Bảng JSON/Markdown gồm L70, WP, GRT, cận S/C, macro, antenna, timing, hai latency, skew, clock ngoài4 root và pin; lỗi/thiếu giữ null.
- Dry-run exit0: **1.040 hash input +86 hash tham chiếu host**, protected **4/4**, evidence **9/9**, in đủ **5** lệnh Docker (2 pin có điều kiện).
- Preview SHA: `4a2f5ebcbe63b681c8343b1709c05a6fd6fcfb3efc945380ccc6435269ad48de`; UTC trong `dry-run/registration/pre_spec.json`.
- Log đầy đủ: `~/t052-fix4-I4B-scratch/checks/dry-run.stdout.log`; argv: `dry-run/commands.json`; stderr rỗng.
- Self-test exit0: **16/16** hàm mới (mock ODB/JSON/subprocess/API), cùng evaluator I4 **22/22**, worker I4 **17/17**; `checks/selftest.json`.
- Đã chạy `py_compile` **5/5** module mới; cache chỉ ở scratch. File cấm/I3/I4 không đổi so HEAD.
- Lỗi đã sửa: `Step.load` nhận đường dẫn/Config, không nhận dict; lọc bằng get_all_config_variables, thêm test gọi API qua file.
- Đối chiếu API gốc: [Step.load 2.3.10](https://raw.githubusercontent.com/efabless/openlane2/2.3.10/openlane/steps/step.py#L717).
- Lỗi đã sửa: short-circuit có thể giấu số đo thiếu sau cổng FAIL; kiểm kiểu/finite toàn bộ trước AND, có ca âm hồi quy.
- Rủi ro: bước chuẩn có thể thêm diode/hold hoặc dời cell làm L70 gốc FAIL; mapping thay đổi sẽ chặn cả hai ứng viên; site/diode/slew có thể thiếu dữ liệu.
- Xung đột **plan.json:529**: plan chèn trước37–39, H-B chèn sau39; không sửa plan, không tuyên bố tương thích luồng đóng băng.
- Chưa kiểm runtime binding OpenDB/Tcl/OpenLane, K1_39 SHA thật, GRT/STA/antenna/pin_access I4B: **null — CHƯA KIỂM**; không số đo EDA nào được giả lập thành kết quả thật.
- Mô hình hiệu chuẩn, SRAM chưa quan sát được, antenna sau DRT/RCX/Magic/full gates đều null; không chọn ứng viên đưa vào flow.
- Không Docker/EDA/tag/full/DRT/Magic trong phiên; không chạm r1/r2/T042-d/scratch khác. `AI/_nhom` không có trong worktree.
- Git metadata tuy được khai báo ghi nhưng `git add` trả `Read-only file system` tại `.git/worktrees/soc-teleport-agy-t052-fix4-I4B/index.lock`.
- Metadata chung `.git/{objects,refs}` là rw: dùng `GIT_INDEX_FILE=~/t052-fix4-I4B-scratch/I4B.index`, commit-tree và update-ref đúng nhánh; xuất `I4B.bundle`, `I4B.patch`, `commit-info.json`, không push.
- Index mặc định worktree còn bị mount ro; Claude đồng bộ bằng `git reset --mixed HEAD` ngoài sandbox (không đổi working tree). Runner không phụ thuộc index mặc định.

## Lượt 1 lỗi và cách sửa

- Phần trên là hồ sơ bản đầu `d510602`. Claude chạy lúc `2026-11-29T13:14:33Z`, pre-spec `c929a429525973dc329199c17629592b13961b7dc835ad1ae241a2b5633341ef`; container dừng `initial/remap`, chưa chạy37–39/B600/B560, chưa có số đo ứng viên.
- Mapping đủ320, giống nguyên mapping I (`i_k1_g40_combined`), I2 (`J1/J2/J3`) và I3 (`J3_repro`). DEF K1 có35.003 net;248 branch khớp tên thô,72 chỉ khớp sau `norm`;320/320 duy nhất,0 collision. Cả72 tên có escape còn hiện diện trong nhị phân ODB K1.
- Mapper trả `branch` chuẩn hóa, còn OpenDB giữ `\[`/`\]`; không sai trường branch/root/anchor. Log `commands.tcl` đã đo22 root đầu đến `_17299_`, rồi `findNet` thất bại ở `g_cpu_sram.u_cpu_ram.dout[0][11]` (root thứ23).
- Liệt kê đủ72 root bị tra sai; đặt `C=g_cpu_sram.u_cpu_ram`, `T=g_tensor_sram.u_tensor_ram`; mỗi danh sách dưới là chỉ số bit của đúng prefix/bank nêu kèm:
- `C.dout[0]`:2,6,7,11,13,28; `[2]`:9,10; `[3]`:1,4,8,9,11; `[4]`:3,4,5,6,10,21,22,23,24,25; `[7]`:4,7,9,10.
- `C.rdata`:3,7,8,9,10,11,13,14,15,16,17,19,20,22,23,24,26,28,29,30,31.
- `T.dout[3]`:5,21,23; `[4]`:1,3,6,8,18,19,24,28; `[5]`:1,16,18; `[6]`:4,24,27,30; `[7]`:4,5,7,28,29,30.
- Bằng chứng từng tên normalized/thô, SHA DEF/mapping, so5 mapping: `attempts/attempt-1/checks/fix1-name-evidence.json`; giữ bản mã cũ đúng hash pre-spec trong `checks/fix1-original-sources/` cùng archive.
- Sửa: tạo chỉ mục net tín hiệu bằng đúng `norm` của mapper, bắt buộc duy nhất/tồn tại, giữ nguyên320 mapping/topology; ghi `root_net_names.json`. Tcl vẫn dùng tên STA chuẩn hóa và bắt buộc đúng1 net; không thử anchor hay bỏ root mất.
- Đọc nguồn `~/t052-fix4-I4-ref/`: `odb.py:734/750`, `openroad.py:1381/1559/2309`, `common/io.tcl:300`, Tcl repair/resizer/check. ID37/38/39/CheckAntennas đúng;37 bỏ qua khi DIODE_ON_PORTS=none;38 là composite diode+check;39 chạy GRT/DPL theo cấu hình gốc.
- I4B đã có mkdir runtime từ bản đầu; bổ sung tạo `/out/runtime` và ghi `ready.json` **trước remap/chèn/Step.load** để bắt lỗi quyền ghi sớm. UID host/container1000, chỉ `/out` rw;941 đường dẫn mount tường minh/cấu hình tồn tại; SDC fallback nằm trong image. Giữ API `Step.load` nhận file cấu hình đã lọc; chặn ghi đè step output.
- B600/B560 tiếp tục dùng nguyên API worker I4/incremental replay, CheckAntennas outputs rỗng không thay ODB; đường dẫn clone-spec/worker SHA/STA/audit đã đối chiếu. Nguồn và giới hạn rà soát lưu ở `attempts/attempt-1/checks/fix1-runtime-audit.json`; binding thật vẫn phải chạy Docker.
- Cờ mới `--archive-failed-attempt 'REASON'` chỉ dùng với `--stage prepare/all`, không cùng dry-run; đòi exit khác0, đúng SHA cha, chỉ lỗi remap ban đầu, chưa có steps/derived control/candidate/kết quả đo. Giữ file/hash cũ, ghi lý do và drift mã; pre-spec mới liên kết SHA archive; không ghi đè attempt có sẵn.
- Đã thực thi cờ với `--stage prepare`: giữ nguyên104 file (137MiB) trong `~/t052-fix4-I4B-scratch/attempts/attempt-1/`; gồm registration/inputs/output/log/checks/error/results cũ và bản sao `T052-I4B-run.log`; SHA archive `bbbfeb6bc31d57e63b74f60324b34f8337f70f70256283763cd9a5e21db17152`.
- Pre-spec execution mới `cce04a48fa0438428b41d49409afdad2f0deed008af43fcf76969d32bbc98ae5`, UTC `2026-11-29T13:23:06.825428Z`. Outputs mới chưa tạo; các số EDA vẫn null. Không cần truyền cờ archive lần nữa cho lượt kế.
- Đã kiểm thật: self-test I4B23/23, evaluator I4 22/22, worker I4 17/17; dry-run exit0 với1040+86 hash, protected4/4/evidence9/9, đủ5 lệnh; py_compile5/5, git diff --check sạch. Log mới tại `checks/fix1-{selftest,dry-run}.{stdout,stderr}.log`, tổng hợp `checks/fix1-validation.json`.
- Chưa kiểm: Docker/OpenDB/OpenSTA/OpenLane runtime của bản sửa, số đo K1_39/B600/B560/pin. Bước chuẩn có thể đổi topology hoặc vi phạm L70: vẫn dừng/FAIL, không miễn diode/hold, không nới ngưỡng; không chạy thêm biến thể/DRT/Magic/full.
- Commit dùng `GIT_INDEX_FILE=~/t052-fix4-I4B-scratch/I4B-FIX1.index` và commit-tree; update-ref từ worktree lỗi `HEAD.lock` ro, nên cập nhật đúng ref qua `git --git-dir=/home/quanpham071204/soc-teleport/.git update-ref`. Không thêm đề I4 untracked. Claude có thể đồng bộ index mặc định bằng `git reset --mixed HEAD` ngoài sandbox; không đổi working tree.
- Lệnh Claude chạy: `cd /home/quanpham071204/soc-teleport-agy-t052-fix4-I4B && python3 -B SoC/openlane/soc/t052fix4/run_fix4_i4b.py --stage all`. Runner tự flock, kiểm lại pre-spec mới và hash trước EDA; không dùng pre-spec cũ hay cờ archive lần nữa.

DONE-codexB-I4B-FIX1

## Lượt 2

- Claude chạy commit `481df5f`, log `~/soc-teleport-logs/T052-I4B-run2.log`: K1→37→38→39 thành công 14:06:03–14:10:50Z; freeze xong14:11:13Z. B600/B560 đều dừng pass2 vòng1 ở `T052_buf_145_out: drvs=1 flds=0`; chưa có ứng viên hoàn chỉnh.
- `flds` là **functional loads**: các ITerm tải không phải diode; không phải field. Net lỗi có1 driver và2 diode, không có tải chức năng: `ANTENNA_1786/DIODE`, `ANTENNA_1785/DIODE`.
- Khôi phục từ810 truy vấn Tcl đã lưu: toàn bộ560 chân A buffer data_long cho phép xác định duy nhất560 tên output theo thứ tự sort, cộng250 root; cả hai bộ có138 nhánh chỉ diode. Danh sách đầy đủ, cách tính, hash nguồn: `attempts/attempt-2/checks/fix2-data-evidence.json` và `fix2-diagnose.py`.
- Hai diode vốn ở `net10113`, cùng `wire5080/X` (driver), `wire5079/A`, SRAM bank6 `din0[13]` và3 diode khác; guide **trước chèn** của root này dài966µm. Hai hold mới ở `net10847/net10848`, không ở net lỗi. Mapping320/320 giống K1 và I3, không có đổi tên/topology root gây lỗi này.
- GRT **có route net mới**: `addDirtyNet(old/new)` được gọi cho từng buffer; log reroute945 net, routed34491→35105; kết thúc incremental và estimate_parasitics xong trước truy vấn810 slew. `require_complete_dl_measurements` đã qua, chứng minh có block guide và WL/slew hữu hạn cho net145; không phải thiếu guide key.
- **Giới hạn chứng cứ:** worker cũ unlink `round.guide` trước vòng split và không lưu số đo. Không còn rectangles/segment, WL hay slew cụ thể của net145, nên các số này=null; không suy ra nó vi phạm do WL hay slew. Không có ODB sau chèn của lượt lỗi.
- **Nguyên nhân:** `_split_tree_i2` pass1 chia toàn bộ tải, kể cả diode, theo số lượng/khoảng cách; có thể tạo group chỉ diode. Pass2 I4 yêu cầu tải chức năng nên chặn đúng. I3 chèn trên K1 chưa có diode: pass1 có419 output data_long/473 buffer, rồi J3_repro631 buffer hội tụ; K1_39 có2326 diode nên lộ giả định này.
- **Sửa riêng I4B:** thêm `insert_fix4_i4b.py`, fork worker I4 và splitter pass1 của I2; chia theo tải chức năng, sau đó gắn mỗi diode vào nhóm chức năng gần nhất (tie theo chỉ số ổn định). Không mất/lặp diode; mọi diode vẫn đi qua geometry/cap, journal và replay. Dispatcher I4B dùng bản mới; giữ nguyên các file I3/I4 đã commit.
- Fail-closed: vẫn đúng1 driver + tải chức năng; còn kiểm thiếu/NaN WL-slew, topology/partition, site/halo, L70, bounds sâu/số buffer; không skip nhánh diode, không zero fallback, không nới vòng/ngưỡng/allowlist. Lưu `pass1.json`, `round.guide`, `measurements.json` và guide post-final để lỗi sau có dữ liệu trực tiếp.

| Biên L70 | Diode thêm (trên clock) | Hold thêm | Cell cũ dịch XY | Đổi orient (chỉ orient) | Đổi status | Tổng cell thay đổi/thêm |
|---|---:|---:|---:|---:|---:|---:|
| K1→37 |0 (0)|0|0|0 (0)|0|0|
|37→38|2326 (18)|0|711|385 (104)|2|3142|
|38→39|0 (0)|2|0|0 (0)|0|2|

- Tổng2328 cell thêm;0 xóa/resize. Dịch và lật có giao nhau, không cộng hai cột. Bước38 chạm14 cell clock PLACED và2 clone FIRM: `T052_clone_2` R0→MY, FIRM→PLACED, XY giữ; `T052_clone_5` chỉ FIRM→PLACED. Không quy tác nhân cho từng native iteration/DPL/mirroring vì thiếu snapshot giữa chúng. L70 gốc **FAIL**, allowlist vẫn rỗng.
- Hai hold: `hold1961/hold1962`, master `sky130_fd_sc_hd__dlygate4sd3_1`, đều ngoài clock. Danh sách mọi diode/hold/net/master/clock và delta cell đầy đủ ở `evaluation/k1_39_history.json` (bản lượt2 trong archive, bản live chấm lại cùng dữ liệu).
- Snapshot `read_current_odb`: PASS ở K1 115463 cell và K1_39 117791 cell, không đổi placement khi nạp. Coverage/annotation/audit lỗi=0; GRT overflow các bước38/39 và3 góc=0; antenna K1_39 còn185.

| Clock K1_39 so nền | max Δlat code (ns) | max Δlat gates918 (ns) | max Δskew (ns) |
|---|---:|---:|---:|
|d39 gốc|0.028910207561239076|0.019596768652263563|0.019596768652263563|
|d36|0.054676929650554484|0.01535815918884964|0.01535815918884964|

- Tính bằng TSV thô đủ3001 lá×3 góc×2 cạnh, không EDA;130 lá trong4 root/2871 ngoài. So K1, max|Δ| ngoài4 root=0.09053779947976182ns; TT rise max2.726495473837076ns, SS max4.753049065442383ns. Đây là đối chứng K1_39, không phải số đo B600/B560.
- **Dự báo runtime:** B600/B560 còn có thể hết site vì diode, chạm no-progress/depth bound khi diode xa gate, thiếu guide/slew, hoặc lệch journal replay; tất cả dừng. Rà lại trạng thái/mapping, clone-spec sau39, original_masters chứa diode/hold, replay dirty nets, CheckAntennas, contraction về d36 và source-hash STA; API thật của bản sửa=null — CHƯA KIỂM. Chi tiết `checks/fix2-runtime-audit.json`.
- Evaluate phải giữ FAIL lịch sử dù biên K1_39→chèn có thể PASS; có thể còn antenna/GRT/điện/timing FAIL. Pin-access dự kiến **SKIPPED** do L70 gốc đã FAIL; nếu đủ điều kiện ở lần khác, vẫn đòi đúng SHA ODB,51 buffer/102 chân A-X, SRAM API không quan sát được=null. Không gọi pin_access để vượt gate.
- **Lưu lượt2, không xóa:**557 file/2175531507 byte tại `~/t052-fix4-I4B-scratch/attempts/attempt-2/`, gồm log run2, pre-spec/derived spec, cả hai bộ lỗi, control, kết quả, nguồn I4B cũ khớp hash và bằng chứng chẩn đoán; archive SHA `a8a614354d6e42468e2d6d23558947009c67fb62e2a78832ed8522610056c048`.
- K1_39 **được tái dùng khi mọi SHA khớp**: ODB `13bb788457980ec6b315f0fc7890f35e09915cdec15218f51fed420ba0eed129`; kiểm toàn bộ seal/file-set và output-seal, giữ nguyên bytes/UTC/cha cũ `cce04a48…98ae5`, không reparent control hay sửa archive. Pre-spec mới gắn archive SHA/cha/seal/ODB, worker dẫn xuất gắn thêm clone SHA; tham số B600/B560 phải giữ nguyên.
- Đã chạy archive+reuse với `--stage prepare`, rồi `--stage freeze-k1-39`: cả hai exit0, chỉ sao/kiểm hash/chấm lại offline, **không chạy lại37–39**. Live pre-spec `9616e58f8a30c50dabe0c2127eabb5eb72212512a983a7612527cbaab3d46eba`, UTC `2026-11-29T14:22:22.755844+00:00`; worker SHA `e25c53c794bdf77a35745997a6ad7fe0a56277f95d16f69b8097c13abcc1ccb9`.
- **Đã kiểm thật:** self-test I4B30/30, evaluator I4 22/22, worker I4 17/17 và fork I4B17/17; có ca regression diode-only, giữ đủ diode, không diode giữ partition cũ, seal sai bị chặn, archive không nhận ứng viên hoàn chỉnh, tái dùng không gọi Docker, cờ archive không đổi dry-run. py_compile6/6, các global symbol của4 hàm production giải được, git diff --check sạch.
- Dry-run exit0:1042 hash input+86 host, protected4/4/evidence9/9; in **REUSE verified k1-39** và4 lệnh Docker (2 candidate+2 pin có điều kiện). Logs/bằng chứng bản sửa tại `checks/fix2-*`; không Docker/EDA/DRT/tag/full/Magic, không push, không sửa scratch khác. Số ứng viên sau sửa/RCX/SRAM/pin/calibrated model vẫn=null — CHƯA KIỂM.
- Commit dùng index riêng `GIT_INDEX_FILE=~/t052-fix4-I4B-scratch/I4B-FIX2.index`, commit-tree và update-ref đúng nhánh qua git-dir chung; không thêm đề I4 untracked. Index mặc định ro có thể cần Claude đồng bộ bằng `git reset --mixed HEAD` ngoài sandbox.
- **Lệnh chính xác Claude chạy tiếp** (không dùng lại cờ archive/reuse):
```bash
cd /home/quanpham071204/soc-teleport-agy-t052-fix4-I4B
set -o pipefail
python3 -B SoC/openlane/soc/t052fix4/run_fix4_i4b.py --stage all 2>&1 | tee /home/quanpham071204/soc-teleport-logs/T052-I4B-run3.log
```
- Runner tự flock và kiểm hash; `k1-39` chỉ xác minh/tái dùng control đã seal, sau đó B600/B560 dùng fork mới. Giữ xung đột plan.json:529 và verdict L70 gốc FAIL; không có ứng viên được chọn vào luồng đóng băng.

DONE-codexB-I4B-FIX2

## Lượt 3

- Claude chạy commit `9246e0f`, log `~/soc-teleport-logs/T052-I4B-run3.log`: K1_39 được tái dùng đúng SHA; B600 chèn642 buffer/15 swap trong72,90s, B560 chèn723 buffer/15 swap trong75,22s; cả hai hội tụ sau3 bản ghi vòng pass2. Sau chèn đều dừng ở `OpenROAD.CheckAntennas`, `[ANT-0008] No detailed or global routing found`; chưa có `job_done.json`/`output-seal.json`, STA ứng viên/chấm/pin vẫn CHƯA KIỂM.
- Đã đọc nguồn local OpenLane2.3.10: `antenna_check.tcl:15` chỉ `read_current_odb` rồi check; `common/grt.tcl` gọi `global_route` và `write_guide`; `grt.tcl` kiểm antenna ngay trong cùng phiên GRT; `steps/openroad.py:1381/1511/1530` cung cấp checker/parser và cấu hình GRT. ODB xuất từ worker không phục hồi trạng thái router incremental cho phiên mới.
- Sửa riêng I4B: `check_grt_antennas_i4b.tcl` đọc ODB chèn → common/grt.tcl → `check_antennas -verbose` trong **cùng tiến trình OpenROAD**. Step `T052.CheckGRTAntennas` kế thừa parser/count/report chuẩn `CheckAntennas`, dùng đầy đủ config GRT qua `Step.load` bằng file lọc; `outputs=[]`, không `write_views`, không repair/resizer/DPL/DRT.
- **Tách L71:** GRT toàn chip của phép đo antenna có thể đổi tuyến clock trong RAM. Phiên này chỉ lưu guide/reports/count, bỏ trạng thái router khi thoát; hash cả5 view đầu vào trước/sau, chặn đổi view hoặc xuất ODB. Audit/STA tiếp tục dùng nguyên `ins['views']`; từng góc TT/SS/FF đọc K1_39 đã seal, dựng GRT nền rồi replay đúng các stage của `eco_journal` bằng start/end incremental, so partition + master/XY/orient/status với audit trước khi đo. Không dùng ODB/guide/parasitics của phép đo antenna cho STA/clock.
- `measurement.json`, `job_done.json`, pre-spec, evaluator và bảng kết quả ghi **antenna GRT-level, full-chip auxiliary; không thay kiểm sau DRT**. Evaluator đối chiếu SHA đủ5 view + guide/2 report và metric; giữ antenna sau DRT=null. Overflow cổng chính vẫn lấy từ replay incremental; route phụ không thay số STA/clock.
- Rà chuỗi sau antenna: audit giữ provenance320 root/diode/hold; replay đủ source/clone/pre-spec/env SHA, file5 view,3 corner, report/marker/hash/leaves/annotation/segments/clock_segments; d36-equivalence co hold và bỏ đúng diode mới; evaluator I4 nguyên bản, adapter, eligibility pin và seal đều được kiểm hợp đồng. `State.load` tự thêm view null: so toàn bộ view có giá trị để không báo sai đổi ODB. Không sửa các file I3/I4 đã commit hoặc ngưỡng/allowlist.
- Replay offline trên dữ liệu **thật lượt3**: B600657 event (491 pass1+165 r1+1 r2), B560738 event (491+245+2); partition đủ440966/441452 terminal khớp SHA của insertion, toàn bộ118433/118514 cell khớp master/XY/orient/status DEF,117197/117683 chân tín hiệu khớp net. Đây là kiểm nhất quán dữ liệu, không đo lại routing/STA. Bằng chứng `checks/fix3-replay-evidence.json`.
- Test mới thực thi Tcl8.6 với common/grt.tcl thật, chỉ giả lệnh EDA: xác nhận read→GRT→guide→check và không write_views. Mock API kiểm config/path/null view, chặn ghi đè đầu vào/xuất ODB, giả/thay nguồn antenna; chạy production replay/report writer cả3 góc với OpenDB/Tcl mock; kiểm pin102 chân/51 buffer, SRAM rỗng=null, ODB sai bị chặn; seal thành công, tái dùng không gọi Docker, sửa output bị chặn; archive lỗi antenna và tái dùng parent lồng nhau.
- Đã kiểm self-test I4B **37/37**, evaluator I4 **22/22**, worker I4 **17/17**, fork I4B **17/17**; py_compile **6/6**, diff --check sạch. Tất cả mock/fixture được ghi riêng, không gán thành số đo EDA I4B.
- Smoke chấm bằng adapter và evaluator I4 nguyên bản đã chạy trên báo cáo I3 lưu sẵn, đăng ký fixture riêng; mock history/antenna và chỉ ghi dưới `scratch/fix3-evaluator-fixture-final/`. Qua toàn bộ API/schema, không dùng kết quả fixture làm số đo I4B. Một fixture đầu dùng nhầm tên variant I3 và thiếu field antenna của schema mới; đã sửa fixture, không sửa evaluator I4 hoặc dữ liệu nguồn.
- Đã lưu **602 file/2444046728 byte** nguyên vẹn vào `~/t052-fix4-I4B-scratch/attempts/attempt-3/`, gồm log run3,31 nguồn cũ đúng hash và toàn bộ ODB/guide/số đo chèn. Manifest SHA `8adb134a3c9072e7da963aa80a2b6d1d391ab80fe53202f2d41acd886b6b44b7`. Giữ attempt1/2, không xóa/ghi đè. Archive ghi mã sửa drift và giữ đủ chứng cứ trước/ sau chèn.
- Tái dùng K1_39 từ attempt3 sau kiểm toàn bộ SHA; ODB `13bb788457980ec6b315f0fc7890f35e09915cdec15218f51fed420ba0eed129`, seal `06f05832e8248c0c43e163935515e3fc6665194408e20cc75a77f573ff542eee`, giữ cha gốc `cce04a48…bc98ae5` và liên kết đăng ký lượt3 `9616e58f…d46eba`. Không chạy lại37–39. Pre-spec mới `81cf4386752e6e268955c8c01806bd23a6fbb462b41d993c9154f983c138403c`, UTC `2026-11-29T14:43:57.792708+00:00`; tham số B600/B560 giữ nguyên.
- Prepare và freeze offline exit0; chấm lại K1_39 từ dữ liệu seal thành công, L70 gốc vẫn **FAIL**. Dry-run exit0: **1043 hash input+86 host**, protected4/4/evidence9/9, **REUSE verified k1-39**,4 lệnh (2 pin có điều kiện); không gọi Docker. Logs/tổng hợp bản sửa tại `checks/fix3-*`, gồm `fix3-validation.json`.
- Chưa kiểm native runtime bản sửa và mọi số antenna/STA/pin mới của B600/B560; vẫn null — CHƯA KIỂM. Giữ xung đột plan.json:529; không chọn ứng viên, không thay ngưỡng, không chạy Docker/socket/OpenROAD/EDA/DRT/Magic/tag/full/push hoặc ghi scratch khác. Hai ứng viên chưa tạo output live mới.
- Commit dùng `GIT_INDEX_FILE=~/t052-fix4-I4B-scratch/I4B-FIX3.index`, commit-tree/update-ref đúng nhánh qua git-dir chung; xuất patch/bundle/commit-info trong scratch. Không thêm đề I4 untracked. Index mặc định ro vẫn có thể cần Claude `git reset --mixed HEAD` ngoài sandbox; runner không phụ thuộc index đó.
- **Lệnh chính xác Claude chạy lượt tiếp theo** (đã archive/tái dùng/đăng ký, không truyền lại cờ archive/reuse):
```bash
cd /home/quanpham071204/soc-teleport-agy-t052-fix4-I4B
set -o pipefail
python3 -B SoC/openlane/soc/t052fix4/run_fix4_i4b.py --stage all 2>&1 | tee /home/quanpham071204/soc-teleport-logs/T052-I4B-run4.log
```

DONE-codexB-I4B-FIX3
