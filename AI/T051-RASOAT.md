# T051 — Rà độc lập kết quả dừng sàng lọc

Ngày 2026-11-22. Người rà: **codexB**; người làm: **codexA**. Đọc `AI/AGENTS.md`, toàn bộ `AI/T051-DE.md`, `AI/T051-BAOCAO.md`, hồ sơ T051, nguồn gốc liên quan và log runner.
**PASS cho tính đúng của báo cáo dừng trong phạm vi dưới đây. Sàng lọc vẫn CANNOT-VERIFY**, dừng tại dry; không phải ứng viên PASS hay duyệt 10(e).
Giữ **T042-d: 351 slew / 284 cap**; 10(e) chưa đạt. Không có căn cứ mở full1; quỹ chung **2 full + 1 Magic chưa mở**.

Quy ước: `R=SoC/reports/m6-l2/soc-T051`, `D=SoC/openlane/soc/runs/soc-25mhz-T042-d`; đường dẫn rút gọn bên dưới tính từ gốc repo. Dòng theo file hiện có.

**Cách rà độc lập**

Tự viết và chạy Python stdlib qua `python3 -B`/stdin; chỉ đọc file, tính trong RAM, in stdout. Không import/exec parser, collector hoặc bộ tự kiểm của người làm; không lấy 365 tự kiểm đã lưu làm kết quả rà.
Dựng lại từ CSV/report STA gốc, DEF, snapshot T044/T045, SPEF, Liberty gốc và SDC; sau đó mới so hồ sơ T051. Git chỉ đọc blob/thời điểm đăng ký và trạng thái cây.
Không chạy Docker/OpenLane/OpenROAD/STA/Magic, tạo tag, commit/push, gọi mô hình/dịch vụ hay kiểm quota trực tuyến. Chỉ ghi file rà này; không nối NOTES.
Log được đối chiếu theo các mốc gốc trước REVIEW (`/home/quanpham071204/t051-sangloc.log:1–80933`). Những đoạn log được in lại trong đầu ra worker được nhận diện là bản lặp, không cộng thành lượt chạy/chi phí mới.

**1. Whitelist, ánh xạ, geometry và bộ V**

Tự sinh đúng **208 tên ngoại lệ** bằng tích cpu/tensor × 8 bank × (9 addr0 + 4 wmask0); khớp `soc-T043/baseline/exceptions.json`. Chỉ miễn slew, không miễn cap.
Parse riêng **27 report điện**: d, cache nền T044-H1-2 và P2, mỗi bộ đủ 9 góc. Kiểm section, trùng chân, số hữu hạn, limit/actual/slack và trạng thái; marker lịch sử ở cache/P2 đủ.
Đối chiếu **4536 hàng CSV**, kể cả ngoại lệ, với limit/actual trong report gốc: khớp. Tập V ngoài ngoại lệ khớp cả CSV lẫn cache, không dùng hiệu một tập với chính nó.

| Góc RCX/PVT nền d | Slew ngoài ngoại lệ | Cap | WS setup có dấu (ns) | WS hold có dấu (ns) |
|---|---:|---:|---:|---:|
| max_ff_n40C_1v95 | 0 | 282 | 14,402598 | 0,030384 |
| max_ss_100C_1v60 | 351 | 284 | 4,992064 | 0,685482 |
| max_tt_025C_1v80 | 10 | 283 | 11,640467 | 0,207314 |
| min_ff_n40C_1v95 | 0 | 114 | 14,881304 | 0,051287 |
| min_ss_100C_1v60 | 174 | 118 | 5,784802 | 0,732032 |
| min_tt_025C_1v80 | 0 | 116 | 12,119860 | 0,231463 |
| nom_ff_n40C_1v95 | 0 | 226 | 14,631578 | 0,041751 |
| nom_ss_100C_1v60 | 247 | 229 | 5,288243 | 0,707657 |
| nom_tt_025C_1v80 | 2 | 228 | 11,834249 | 0,223064 |

Nguồn: `SoC/reports/m6-l2/soc-T042/attempt-d/sta/<corner>/{checks,min,max}.rpt`. Đây là **RCX lịch sử**, không phải BASE mới, ứng viên hay nền GRT; không áp nhầm cổng TT GRT 12 ns vào bảng này. WS lấy min slack có dấu, không thay bằng WNS=0.

Tự đọc COMPONENTS/NETS của DEF42, kiểm master và terminal với snapshot nguồn; tự cộng đoạn ROUTED/NEW theo layer, giải tọa độ `*`, không cộng RECT/via thành chiều dài dây. Chiều dài từng layer của **324 root** khớp geometry nguồn.
Từ driver, loại CLOCK/macro và chiều dài dây >600 µm, dựng lại đầy đủ manifest, tải/diode, hậu duệ và lá chức năng; các trường khớp `R/manifest-324.json`.

| Nhóm phân rời | Root | Slew/cap max_ss |
|---|---:|---:|
| Dữ liệu dài | 250 | 296/229 |
| Dữ liệu ngắn | 19 | 54/0 |
| Output macro | 51 | 0/51 |
| Clock | 4 | 1/4 |
| Tổng | 324 | 351/284; **620 chân phân biệt** |

Whitelist tự dựng từ 19 driver nhóm ngắn, khớp `R/whitelist.json:2`; không tin số đếm đơn thuần:

| Master (tiền tố sky130_fd_sc_hd__) | Chân driver logic |
|---|---|
| nor2_1 | _19994_/Y, _20838_/Y, _30800_/Y |
| nor2_2 | _25260_/Y, _25287_/Y, _36444_/Y, _36465_/Y |
| nor4_1 | _36449_/Y |
| xor2_2 | _21318_/X |
| xnor2_2 | _22312_/Y, _23460_/Y |
| a21oi_2 | _29381_/Y, _36856_/Y |
| o21ai_2 | _29620_/Y, _29637_/Y, _29653_/Y |

Giữ riêng `wire1977/X`, `wire3585/X` (dlymetal6s2s_1), `hold1936/X` (dlygate4sd3_1). Đọc trực tiếp Liberty cả 3 PVT: 16 driver có cùng function và pin signature với drive kế tiếp trong họ cell; buf_2/clkbuf_8/buf_4 không đảo. **Chưa chứng minh swap, nón đầu vào hoặc hold ứng viên bằng runtime.**
DEF36/39 đều đủ 324 neo và **876 ánh xạ lá→net tính theo từng root**, khớp `R/B0/state-manifests.json`. Không có signal ROUTED ở hai DEF này.
`_16400_` ở d36 chỉ `_36213_/X` + `wire1563/A`, 0 diode; ở d39 đã có 11 diode ANTENNA_51..61. Lá chức năng `_36215_/B1→net9246` giữ đúng; không chuyển diode d42 sang cha d36 (`R/B0/state-manifests.json:319,6246`).
Tự tính cạnh pin/bbox macro và IO từ nguồn: **1909 lượt đầu mút = 1725 cell + 176 macro dữ liệu + 3 macro clk0 + 5 IO**, khớp từng tọa độ trong endpoints; 0 đầu mút chưa định nghĩa. Đây là phạm vi root nền, không thay độ phủ clock toàn chip của B2.

**2. Replay, RCX/điện và clock**

- d→cache d: **2664 bộ, 0 mới, 0 mất**; d→P2: **2563 bộ, 357 mới trên 99 chân, 458 bộ nền mất**. So cả tập tên, không chỉ tổng.
- Tự parse 90 report clock lịch sử, dựng lại hai tập (check,pin) của từng cặp: **15/45 UNKNOWN**, regression_count=null khi thiếu/khác tên; khớp `R/B0/replay.json`. Không đổi thành sạch, không cộng vào UNKNOWN ứng viên.
- Từ snapshot locked T045 và selector, dựng lại **46 giao driver/load bị khóa**; khớp từng bộ và giao tên trong forest. Không suy từ một số đếm sang tập tên.

Đọc độc lập SPEF d52 **min/nom/max**: đơn vị PF, PIN_CAP NONE, mỗi RC đủ **324 root / 1904 kết nối instance-pin**; hướng, master và tập terminal khớp topology DEF42/snapshot. Cộng cả ground cap và coupling, đối chiếu D_NET trong sai số làm tròn; không lấy Cwire thay tổng tải.
Ở max_ss, cộng thêm Cin rise/fall từ Liberty SS, gồm diode; **284 driver có report cap khớp**, sai khác tuyệt đối lớn nhất **5,2004×10⁻⁷ pF**.

| Root nền d42 | Dây + coupling (pF) | Pin/diode rise (pF) | Tổng max rise/fall (pF) | Dây DEF (µm) |
|---|---:|---:|---:|---:|
| g_tensor_sram.u_tensor_ram.dout[7][7] | 0,040369105 | 0,003280 | 0,043649105 | 186,52 |
| _16400_ | 0,193090788 | 0,013202 | 0,206292788 | 1239,02 |
| net6044 | 0,185614273 | 0,022209 | 0,207823273 | 892,14 |

Các số trên là **nền trước sửa**, không phải stub QS hoặc hai đoạn QU/QC đã đạt cổng. SDC nguồn giữ 0,2 pF/0,75 ns; macro limit ≈0,02756 pF. Cin rise SS buf_2/clkbuf_8/buf_8/buf_1 lần lượt **0,001753/0,004151/0,007156/0,002125 pF**, khớp căn cứ chọn cell của đề.
Liberty macro TT được dùng chung PVT trong nguồn hiện có; phép rà không biến nó thành characterization macro SS/FF mới.
Kiểm lại 36 report clock/min lịch sử và các cờ bank5 đã lưu: khớp. Chúng không chứng minh đủ sink/bank5/resetn/macro, launch/capture và hai cạnh. BASE GRT3 d36/d39 + RCX9 d42/d52 **chưa chạy**; không skip QC, không lấy latency RCX lịch sử làm baseline GRT.

**3. Hash, đăng ký, cha và tag một lần**

Tự băm lại **314/314 đầu vào**, gồm 4 input T050, state/ODB/DEF/NL/PNL/SDC d29/d36/d39, view hỗ trợ và Liberty/LEF. Khớp registry; 4 input T050 khớp hash expected gốc.
State36 SHA256=`5d3d6e8870d693be3a462cb46309ade7cb2cd5abd1d8359ec0063774f8b7c039`; ODB36=`6587e8eca8e180bcfd8f7980f43ecb9f8a2fd5a40f6be6b6eb0bb5921d81d915`.
**15/15 file đăng ký và hashes.json** khớp cả worktree lẫn blob commit `b36119fba73fa5c584a2c88ec7988f6344af4254`; seal=`7870b225d19ad644e1f55c169a2ba61d197930c546f77849d575f3c0c17ab899`.
Parser giữ SHA256=`95c7f84327123e6334a7615bf6bac4e0a822fbe266c64f32898a090bb83ee5cd`; plan khóa hash thuật toán mapping và cổng 2400/9000 s. Không phát hiện đổi prediction/gates/plan/parser sau đăng ký.
Đăng ký **05:27:43 UTC < started 05:27:58.758466 < container Created 05:27:58.831607 < container Started 05:27:59.006367 < container Finished 05:28:05.595741 < finished.json 05:28:05.989606**, ngày 2026-11-22.
Tự băm nguồn measure **B0 299/299, dry 37/37** và seal B0: khớp. Cả started/finished/parents giữ cùng **76 hash cha**, mỗi hash khớp registry và nguồn thật. Request dry đọc đúng view d36, metrics rỗng; không dựng d36 từ d42 (`R/dry/collection-audit.json:570`).
Plan C600 từ d29/insertion=false/CTS600; QS/QU/QC riêng d36/CTS1000; G40 từ `C600:checkpoint36`/CTS600 (`R/plan.json:78,102,134,166,198`). Đây là kiểm plan; **cha/checkpoint/sink-map CTS600 thực chưa tồn tại**.
Hồ sơ/log chỉ có **1 dry**, inspect RestartCount=0, một ID container; sáu run BASE/C600/QS/QU/QC/G40 và started/finished/measure/verdict của chúng đều vắng. Không thấy retry/fallback/tag cứu/full/Magic. Không truy vấn daemon để khẳng định lịch sử ngoài chứng cứ đã lưu.

**4. Lỗi và chẩn đoán cần giữ nguyên**

1. **Lỗi runtime thật:** `SoC/openlane/soc/insert_t051.py:225`, gọi tại `SoC/openlane/soc/dryrun_t051.py:156`: `Bad branch loads`. Traceback khớp `runs/dry-T051/scratch/source0/error.json:2–3`. Guard đòi loads không rỗng, cùng net và không OUTPUT; chưa có log toán hạng để kết luận SWIG hay topology. Source0 không worker hoàn tất; source1/d42 và observations/marker hoàn tất vắng. **CANNOT-VERIFY**, không suy API/PG/site/flow/guide/equivalence PASS từ capability/dir().
2. **Cổng số metadata trượt:** `R/dry/measure.json:4` có **unknown=16, yêu cầu =0**; 15 metric probe ở dòng 5–19 đều null. Bộ chấm độc lập phát hiện đủ 15 thiếu + lỗi số unknown. Log gốc **75332** ghi FAIL unknown; **75348** chặn exit=1; **75349** dừng toàn chuỗi. Unknown=16 gồm placeholder unknown, không phải 16 root hỏng hoặc 15 cặp clock lịch sử.
3. `measure.failed`/`verdict.reasons.numeric_failures` rỗng không có nghĩa mọi cổng số PASS: `SoC/openlane/soc/measure_t051.py:467–479` xét unknown=null rồi thay bằng số mục thiếu mà không chấm lại. **AI/T051-BAOCAO.md:71–79 đã nêu đúng chẩn đoán này**, không giấu bằng lỗi công cụ. Giữ kết luận tổng CANNOT-VERIFY do phép đo/lượt không hợp lệ; không nhận FAIL vật lý từ số unknown.
4. **Giới hạn chứng cứ ngân sách:** đồng hồ được tạo mới trong mỗi lần gọi main tại `AI/run_t051_sangloc_all.sh:2082`; wall/monotonic được truyền nguyên trong một phiên (`903–905,980–991,2021`), nhưng không có sổ tích lũy xuyên các phiên đã khởi động lại. Đây là phần **CHƯA KIỂM** của kiểm soát tổng150, không được tự chứng nhận bằng remaining của phiên cuối. Báo cáo đã ghi rõ (`AI/T051-BAOCAO.md:129–131`).

Không tìm thấy sai số hay kết luận PASS sàng lọc giả cần sửa trong báo cáo chính. Các lỗi/giới hạn trên đã được báo cáo chính phản ánh; review PASS không chứng nhận runner hoặc thuật toán chưa chạy sẽ đạt mọi cổng trong tương lai. Không sửa mã, thử lại dry hay mở việc tiếp theo trong phiên rà.

**5. Lifecycle, C5, 40 phút/tag, 150 phút tổng và quota**

Inspect lưu đúng digest image ghim, user1000:1000, memory8GiB, network=none, rootfs RO; /work và /pdk RO, chỉ /out RW. UTC và argv khớp phase dry; không suy exit parser=0 thành container PASS.
`R/dry/finished.json:101–111`: **exit=1**, stopped=true, timeout/OOMKilled/kernel_oom/C5=false, elapsed **7,231747534 s =0,120529126 phút <2400 s**. reason=null không xóa exit lỗi.
Hai mẫu RAM nằm trong khoảng started/finished: min MemAvailable **25.579.843.584 byte**, max SwapUsed **0 byte**; không mẫu nào thỏa **MemAvailable<1GiB VÀ SwapUsed>14GiB**. Kernel before/after giống nhau, không có dòng OOM mới.
RSS đỉnh **lấy mẫu** 359,19921875MiB; container memory lấy mẫu 279,8MiB; không gọi là high-water mark liên tục. Rà tĩnh supervisor giữ flock từ `runner:1000–1001` đến sau stopped/finished (`1086–1158`), chờ PID tường minh (`2033`); không thử mất daemon/C5/OOM thật.
B0 worker05:17:05→05:27:41 =**10,60 phút**; COLLECT-dry05:28:06→05:33:35 =**5,4833 phút**. Phiên cuối dùng **994/9000 s =16,5667 phút**, đã gồm dry/thu hồ sơ/ranh giới; không cộng lặp parser B0 15,61s hay các dòng log được in lại.
Ba đoạn ngân sách có số tại log **40890/51928/75349**: **(1+631+994)/60 =27,10 phút**. Không có bằng chứng số này vượt150; **tổng đo đầy đủ và thực thi trần150 xuyên phiên vẫn CHƯA KIỂM**. Thời gian hoàn tất BASE/C600/mẫu/G40 là null; chi phí DRT cả chip chưa phát sinh ở đây, không được tính miễn phí khi chạy trong việc khác.
Quota chỉ kiểm **snapshot runner cung cấp**, source=codex-official, A88%/B71%, floor20%, age≤300s. Boundary dry log64555 tuổi **18,110845s**, REPORT log75351 **47,896792s**, REVIEW log80933 **56,679099s**: đủ theo chính sách đã khóa. Snapshot cũ tuổi1366,23s và637,30s bị dừng đúng, không dùng như quota hiện tại.
Nguồn chính chủ bên ngoài, quota thật sau các phiên và tính liên tục xuyên lịch sử **CHƯA KIỂM trực tiếp**; không gọi dịch vụ để bổ sung, không suy nhãn source thành xác thực độc lập với dịch vụ.

**6. Cổng, dự đoán, mô hình và điều kiện full**

| Phạm vi | Kết luận rà |
|---|---|
| B0/H8 | Dữ liệu nguồn, whitelist/mapping/replay/hash đã đối chiếu độc lập, khớp PASS offline; không thay dry |
| dry/H1,H5 | CANNOT-VERIFY: exit lỗi, marker/probe/đồng bộ view/guide/topology chưa hoàn tất |
| dry/H8 | Hash/đăng ký/replay đối chiếu được; PASS giới hạn ở nguồn, không nâng thành PASS topology/chuỗi |
| BASE/H1,H3,H8 | CHƯA KIỂM; thiếu nền mới/coverage, không skip QC |
| C600/H1,H3,H5,H6,H8 | CHƯA KIỂM; chưa chứng minh CTS600 hay checkpoint36/sink-map |
| QS/QU/QC/H1–H6,H8 | CHƯA KIỂM; không có DRT/RCX/STA9/antenna/DRC/open hay V ứng viên |
| G40/H1,H2,H3,H5–H9 | CHƯA KIỂM; không có G40/model324/cận/full2 |

H4 không áp dry/BASE/C600/G40; H7/H9 chỉ chấm sau B5. Không có PASS DRT/antenna cho bước chưa route, không coi tag chưa chạy là 0 lỗi.
Dự đoán và cổng được tách đúng: replay đối chứng ĐÚNG; dry đến lỗi **0,120529 phút** ngoài dự toán10–20 → SAI cho thời gian đến dừng, **chưa biết thời gian hoàn tất probe**. Các dự đoán QS/QU/QC/clock/G40, RAM ứng viên và90–150 phút hoàn tất vẫn CHƯA KIỂM.
Không tồn tại `R/model-324.json`/kết quả ứng viên. Phần dư và cận trên của cả **250/19/51/4 root** đều **null — CHƯA KIỂM**, không phải0 hoặc chính số nền. UNKNOWN mô hình/xác suất/sai số không được suy từ ba mẫu chưa chạy.
H7 phải đủ324 root/hậu duệ/net kề/cell/diode mới, lớp hiệu chuẩn và biên sai số, 0 UNKNOWN/0 mới, giảm≥150 S **và**150 C. H9 đòi **cận trên≤60 S và≤60 C**, không dùng điểm giữa. Plan/cổng giữ các yêu cầu này, nhưng chưa có dữ liệu chấm.
Số học độc lập: từ351/284 xuống60/60 cần giảm **291/224**; xuống25/25 cần **326/259**. Ba mẫu giả định chỉ xóa14/3 thì **337/281**, không mở cổng. Tái hiện nền theo nhóm, tương tác/collateral GRT→RCX và kế hoạch hành động **từng phần dư bằng full2 chưa kiểm**; không nhận một lời hứa full2 thay chứng cứ.

**Đã kiểm và chưa kiểm**

Đã kiểm bằng Python độc lập: các tập V/giá trị report/WS trên, nguồn whitelist và hàm/pin Liberty, 324 root và mapping d36/d39, geometry pin/dây nguồn, SPEF3RC/điện nền, replay/UNKNOWN/46 giao khóa, hash/blob/UTC/parent/argv/inspect/lifecycle/RAM lưu, cổng số và các boundary quota có log.
Báo cáo chính dài165 dòng, dòng cuối đúng. COMMIT-LIST có34 file nhỏ hiện hữu dưới R, không artifact runs/ODB/DEF/SPEF/GDS; file lớn nhất567548 byte <1MiB. Không thực hiện commit theo danh sách.
Hướng sửa harness rà chỉ thực hiện trong RAM: chuẩn hóa function `(A)`, dùng sai số cho literal0,027559999999999998 và giữ thuộc tính Liberty nằm sau nhóm internal_power; sau sửa phép tổng cap mới khớp report. Không coi lỗi của harness rà ban đầu là lỗi vật lý hay sửa nguồn worker.
Chưa kiểm: nguyên nhân sâu Bad branch loads; dry hoàn tất và binding/API/Tcl/reload/PG/site/mirroring/flow-ID/guide/annotation/view; giữ waypoint/equivalence/cone/hold runtime; BASE và toàn bộ ứng viên CTS600/QS/QU/QC/G40; điện/timing/clock/coverage/collateral ứng viên, DRT/antenna/DRC/open, mô hình/cận/H7/H9/full2, tổng thời gian xuyên phiên và quota thật hiện tại, chức năng/LVS/Magic/GDS ứng viên.
Rà này xác nhận báo cáo **dừng đúng và không tự nhận đạt** trên hồ sơ đã lưu. Không tự duyệt10(e), không cấp phép full/Magic, không mở lại tag đã dùng; Claude/Quân duyệt cuối riêng bằng bằng chứng thật.

T051-REVIEW: PASS
