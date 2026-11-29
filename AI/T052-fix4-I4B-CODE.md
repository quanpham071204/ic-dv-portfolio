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
