# T052-fix4-I5B — codexB, tiếp H-B

- Gốc `fb1823b`, nhánh `t052-fix4-I4B/20261129`; chỉ thêm 6 module mới, báo cáo này và nối NOTES; không sửa mã/evaluator I3/I4/I4A/I4B.
- Scratch ghi duy nhất: `~/t052-fix4-I5B-scratch/`; I4B/I4-ref/I4A-ref/r1/r2/T042-d chỉ đọc. Không Docker/tag/full/DRT/Magic trong phiên.
- Luật v2 đã xác minh SHA-256 `efb08d2c8a96bb2eff708e975efc41c05d60a5ca988549e2d5be23499abcc06d`; host và worker cùng kiểm bytes/SHA, không sửa luật.
- Pre-spec execution đã ghi **trước mọi container I5B**: `b605495c8572dbd27280ba4d7d8d332dc92a3965e2c05ecccacfc2b4b3ba8dcc`, UTC `2026-11-29T15:34:48.183364+00:00`; `registration/pre_spec.json` và sidecar.
- Pipeline: `run_fix4_i5b.py`; guard: `fix4_i5b_common.py`; worker: `container_exec_i5b.py`; repair/replay: `repair_eco_i5b.py`; evaluator: `evaluate_fix4_v2.py`; test: `test_fix4_i5b.py`.
- Stage: `prepare`, `control-antenna`, `rescore`, `b600-ar`, `b560-ar`, `evaluate`, `pin-access`, `report`, `self-test`; có `--stage all --dry-run`.
- C tái dùng ODB niêm phong `13bb788457980ec6b315f0fc7890f35e09915cdec15218f51fed420ba0eed129`; kiểm seal đủ218 file và output-seal B600/B560; không chạy lại37–39.
- C đo mới antenna bằng **nguyên hàm/API/Tcl GRT phụ I4B**; so cả cấu hình đã lọc và SHA script với ứng viên; bỏ phiên GRT phụ sau đo, không xuất ODB từ antenna.
- C cũng replay STA bằng cùng hàm với journal ECO rỗng, giữ guide GRT đầu; copy5 view đúng byte vào scratch mới, kiểm lại mọi SHA và snapshot/net so C niêm phong.
- B600/B560 lượt4 chỉ đọc ODB/báo cáo đã niêm phong, không chạy lại chèn; `rescore` sau đo C sẽ xuất kết quả chính thức v2 đầu tiên.
- Chỉ đăng ký **B600-AR/B560-AR**, bắt đầu từ ODB hoàn chỉnh lượt4; giữ nguyên các buffer/swap, chỉ thêm diode trên đúng28/29 net ECO đã lưu trong pre-spec.
- Repair cố định1 lượt,4 `sky130_fd_sc_hd__diode_2`/tải chức năng; tối đa1024 diode; site trống trong40µm, pin Manhattan≤40µm, halo macro20µm, đúng hàng/orient/bbox/PG; không DPL/eviction/dời cell cũ.
- Kiểm snapshot5 trường của mọi cell cũ, mọi terminal cũ và partition bỏ diode mới; mỗi diode có journal để replay incremental và đối chiếu toàn bộ DB với audit.
- Nguồn đã đọc: `~/t052-fix4-I4-ref/scripts/openroad/antenna_repair.tcl`, `common/grt.tcl`, `steps/openroad.py`; Tcl/C++ OpenROAD trong repo và nguồn commit `edf00dff…` lưu ở I4A attempt2, chỉ đọc.
- `repair_antennas` không có cờ net; C++ vòng đầu quét `block_->getNets()`. Không dùng `set_nets_to_route` làm bằng chứng giới hạn repair; chọn chèn diode trực tiếp có kiểm hợp lệ.
- Hạn chế:4 diode/tải là phương án đã đăng ký, không bảo đảm đóng antenna; site có thể hết; thêm tải có thể làm timing/GRT/cap/slew FAIL; net ngoài ECO vẫn có thể mới vi phạm sau GRT toàn chip phụ.
- Sau repair: antenna cùng wrapper, audit, replay STA TT/SS/FF, clock segment, d36 equivalence, đo lại hội tụ data_long cả WL/slew; pin_access chỉ khi đủ cổng offline v2.
- R1 liệt kê đủ cell xóa/đổi master/XY/orient/status; chỉ miễn đúng15 swap whitelist với master/proof/site của journal; không miễn cell nền khác.
- R2 liệt kê đủ từng cell thêm/master/net/clock, báo riêng diode clock; chỉ nhận buffer ECO hoặc diode/hold có provenance đúng luật.
- R3 đủ3001 lá×3 góc×2 cạnh, max|Δ| ngoài4 root≤0,03ns so C; giữ cổng tuyệt đối d39 và cả hai latency; mọi so sánh dùng float thô.
- R4 dùng tập net thực sự `(VIOLATED)` từ báo cáo, đối chiếu metric/hash/protocol, xuất đủ net mới và hết; không dùng185 bước38 làm C mới.
- R5 kiểm từng buffer/terminal/load_nets, so11 cell K1 với chính chúng trong C; không cộng hai thay đổi kế thừa vào lỗi ECO.
- R6 giữ ngưỡng I4: GRT mới so C/d39=0, overflow=0, cận≤60/60 và giảm≥150/150, timing, macro51/51/stub≤25/cap≤0,018, coverage/hash/topology=0; kiểm thêm báo cáo C và overflow GRT phụ.
- Evaluator I4 nguyên vẹn vẫn chạy và xuất `*.legacy-i4.json`, L70 gốc và clock so K1 gốc chỉ để tham khảo; v2 không thay PASS `gates.json`.
- **Sơ bộ trên dữ liệu thật cũ, trước khi C đo mới:** B600/B560 R1/R2/R3/R5/R6 đạt; WP ECO0, clock ngoài4 root so C cũ0,0ns, cận54S/0C, macro51/51; antenna198/210 là số đã có.
- **Chưa có verdict v2 chính thức:** R4 và overall=`null`; C antenna/STA mới và AR chưa chạy. Không suy ra net mới từ chênh ròng với185; kết quả chính thức được tính lại sau container C.
- Host tự `flock ~/.openlane.lock` từng container, khóa runner riêng, image2.3.10 ghim digest, `--read-only --network=none --pull=never`, chỉ `/out` thuộc scratch I5B được mount rw.
- Worker kiểm SHA pre-spec/luật/input/request; host tự kiểm input/protected/evidence sau container kể cả exit khác0 và khi kết thúc; output seal chặn tái dùng file bị đổi hoặc output dở dang.
- Tự xuất `results.json/md`, `evaluation/*.v2.json`, luật cũ, mọi delta/net/hash/log; thiếu số hoặc lỗi giữ null/ERROR; stage độc lập và một lệnh all đều dùng cùng registration.
- Đã chạy self-test **23/23**, gọi hàm production R1–R6; gồm cell nền dịch0,46µm, cell thêm ngoàiR2, net antenna mới, clock0,0300004ns, NaN/thiếu lá, whitelist swap, diode clock/hold provenance và no-op C guide.
- Đã chạy `py_compile` **6/6**, cache trong scratch; kiểm global symbol của repair/replay và6 hàm worker không thiếu tên; `git diff --check` sạch.
- Dry-run bản cuối exit0: **1540 input hash +186 host hash**, protected4/4, evidence9/9, đủ5 lệnh Docker (2 pin có điều kiện), không mở socket/chạy Docker.
- Kiểm nguồn C thật:109 hash STA, coverage/annotation/audit lỗi0,5 overflow0; GRT phụ B600/B560 overflow0. Logs: `checks/control-source-validation.json`, `selftest.*.log`, `dry-run.*.log`, `prepare.*.log` trong scratch.
- Lỗi gặp/sửa: import nhầm `grt_guide_wire_um` từ inserter → lấy từ `measure_t052`; R1 ban đầu cấm cả site của15 swap → kiểm đúng ngoại lệ whitelist/journal, cell khác vẫn bất biến.
- Lỗi phòng ngừa/sửa: replay rỗng xóa guide đầu → C giữ guide và từ chối journal rỗng ở ứng viên; FAIL sớm che số thiếu → kiểm finite/coverage trước AND; không làm tròn ngưỡng clock.
- Lỗi staged diff bắt dòng trắng EOF ở replay: bỏ dòng trắng, AST không đổi; giữ nguyên registration trước container trong `checks/pre-container-registration-v1/`, ghi lý do và đăng ký lại; chưa container nào chạy.
- CHƯA KIỂM: binding OpenDB/OpenSTA/OpenLane thật của mã mới, C/AR runtime, pin-access/SRAM API, mô hình hiệu chuẩn, DRT/RCX/Magic/antenna sau DRT; không có kết quả EDA mới nào được giả lập.
- Giữ xung đột `plan.json:529`; không sửa plan/gates/prediction/whitelist/manifest/insert_t052/measure_t052 hay bằng chứng; không chọn ứng viên đưa vào flow.
- Commit dùng `GIT_INDEX_FILE=~/t052-fix4-I5B-scratch/I5B.index`, commit-tree và update-ref đúng nhánh qua git common `~/soc-teleport/.git`; không push, không dòng ghi công AI, không thêm đề I4 untracked.
- Index mặc định worktree ro có thể vẫn cũ; Claude có thể `git reset --mixed HEAD` ngoài sandbox nếu cần đồng bộ index, runner không phụ thuộc index đó.
- **Một lệnh chính xác Claude chạy** (không cần archive/reuse/cờ mới):
```bash
python3 -B /home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/openlane/soc/t052fix4/run_fix4_i5b.py --stage all
```

DONE-codexB-I5B
