# T050 — Rà độc lập hồ sơ dừng B0.5 (codexB)

Người làm: codexA. Người rà: codexB. Đối tượng: báo cáo B6 tại commit `e8e53d14285c69051871fde5e7237df3435d44b8`, hồ sơ B0 tại `2417acdc37d0fd64f744dbac0c9709761b55fcab` và dữ liệu hiện có khi rà.

**Rà hồ sơ: PASS theo mục 11 của đề. Kết quả sàng lọc T050 vẫn là CANNOT-VERIFY.** Báo cáo phản ánh đúng việc dừng B0.5, chưa chạy QS/QU/QC và chưa mở B5. 10(e) chưa đạt: nền T042-d còn **351 slew / 284 cap** ở max_ss, ngoài đúng 208 tên ngoại lệ slew. Giữ T042-d; hồ sơ này không đủ căn cứ mở full 1.

Đã đọc `/home/quanpham071204/soc-teleport/AI/AGENTS.md`, toàn bộ `/home/quanpham071204/soc-teleport/AI/T050-DE.md` (đối chiếu riêng mục 4–8, 11), `/home/quanpham071204/soc-teleport/AI/T050-BAOCAO.md`, cả chín tệp trong thư mục T050 và `/home/quanpham071204/t050-sangloc.log`.

Các gốc nguồn dùng bên dưới:

- `R` = `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050`.
- `D` = `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d`.
- `P` = `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2`.
- `RUN` = `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d`.

**Cách kiểm độc lập.** Tự viết và chạy các đoạn `python3 -B - <<'PY'` qua stdin, chỉ dùng thư viện chuẩn (`pathlib`, `csv`, `json`, `re`, `hashlib`, `collections`). Không import/thực thi script người làm, không gọi Docker/OpenLane/Magic/STA. Python chỉ đọc nguồn và in kết quả; không lưu script hay dữ liệu phụ. Chỉ tạo tệp rà này; không sửa NOTES, không commit/push.

**Sai lệch và điểm chặn.** Chưa phát hiện sai lệch định lượng hoặc kết luận cần sửa trong phạm vi đã đối chiếu dưới đây. Các điểm chặn đã được báo cáo đúng:

- Ba đại lượng nền bank 5 — latency, skew, hold slack chuyên biệt — đều **null / CHƯA KIỂM**. Tự đọc lại 18 `clock.rpt` của d và cache d: không tệp nào có chân đích `g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0`. Tự đọc 18 `min.rpt`: không có dòng Startpoint/Endpoint bank 5. Báo cáo cực trị chung không chứng minh đủ mọi đường qua bank 5. Nguồn: [endpoint-b0.json:49](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050/endpoint-b0.json:49), [clock-hold-coverage-b0.json:4](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050/clock-hold-coverage-b0.json:4), [báo cáo:29](/home/quanpham071204/soc-teleport/AI/T050-BAOCAO.md:29). Không thay bằng hold toàn chip +0,030384 ns.
- Snapshot quota ghi còn **2,0%**, `/status` chưa kiểm: [preflight-b0.json:413](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050/preflight-b0.json:413). Chỉ xác nhận nội dung snapshot; không truy vấn lại tài khoản hay xác thực độc lập nguồn telemetry.
- B1 chưa chạy, B2 chưa có prediction/gates; gate A dừng đúng. [Log:10](/home/quanpham071204/t050-sangloc.log:10) ghi lỗi thiếu `gates.json` cùng B0=CANNOT-VERIFY; [log:11](/home/quanpham071204/t050-sangloc.log:11) ghi cả ba mẫu SKIPPED và không B5. Đây là thiếu điều kiện mở mẫu; chưa có phép đo vật lý ứng viên trượt cổng.

**1. Tính hợp lệ lượt, hash, thứ tự và đăng ký trước.**

| Tag | Lượt khởi chạy có bằng chứng | Thời gian / trần 40 phút | Kết quả đối chiếu |
|---|---:|---|---|
| dry-T050 | 0 | null — CHƯA KIỂM | `attempted=false`; chưa tiêu tag |
| soc-T050-QS | 0 | null — CHƯA KIỂM | SKIPPED |
| soc-T050-QU | 0 | null — CHƯA KIỂM | SKIPPED; không chạy trước QS PASS |
| soc-T050-QC | 0 | null — CHƯA KIỂM | SKIPPED; không chạy trước QU PASS |

Đã liệt kê trực tiếp `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs`: không có thư mục mang T050. Trong `R` không có thư mục dry/QS/QU/QC, không có `started.json`, `finished.json`, `measure.json`, `verdict.json`, report ứng viên, DEF/SPEF ứng viên. Log không có dòng bắt đầu phase QS/QU/QC. Khớp [dryrun-t050.json:4](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050/dryrun-t050.json:4), [verification-b0.json:13](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050/verification-b0.json:13), [báo cáo:114](/home/quanpham071204/soc-teleport/AI/T050-BAOCAO.md:114).

`R/prediction.md` và `R/gates.json` đều vắng; `git log --all` theo hai đường dẫn cũng không có commit. Không tồn tại cặp thời điểm commit/started để kiểm bất đẳng thức. B2 **CHƯA KIỂM**, không được chấm là đăng ký trước thành công. Không có lượt để kiểm thực tế timeout, exit, OOM, RAM đỉnh hoặc chống tái sử dụng tag.

Tự băm lại bốn đầu vào bằng đọc nhị phân, khớp đủ hash ghim của đề/runner và [preflight-b0.json:4](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050/preflight-b0.json:4):

| Đầu vào | SHA-256 tính lại |
|---|---|
| `RUN/42-soc-repairantennaspostdrt/soc_top.odb` | `0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4` |
| `RUN/42-soc-repairantennaspostdrt/soc_top.def` | `c372c7e32d340c33a961c6b302c73cf09b0652ed7cce310cb68a2095ed4ff08f` |
| `RUN/52-openroad-rcx/max/soc_top.max.spef` | `475caa1e21545c56887b5d6b21ad0136fe6783831da027915531d174e5571b55` |
| `D/violations.csv` | `4f1771ef6a7d55c0ef24a575ee8399d00ea0f9655c3702052ecc859046f4675e` |

Tổng hợp các bảng hash nguồn JSON B0, bỏ trùng đường dẫn, cộng runner: **160 tệp / 160 khớp**, không thiếu. Runner giữ hash `b951c8ab2979a7054f39ce9b3030482f296089bf0d0bd6734d802271b3da56a3`, khớp [báo cáo:124](/home/quanpham071204/soc-teleport/AI/T050-BAOCAO.md:124). Bốn đầu vào ghim giữ nguyên nội dung; không có manifest trước/sau cho toàn bộ run d để chứng minh mọi tệp khác hoặc mọi lần ghi tạm đều bất biến.

Snapshot image ghi đúng digest `sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`; snapshot `docker_ps.stdout` rỗng, `lock_free=true`, bốn tag chưa tồn tại ([preflight-b0.json:421](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050/preflight-b0.json:421), [preflight-b0.json:466](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050/preflight-b0.json:466)). Chưa có container T050 để kiểm runtime image/tham số `network/pull/memory/user/env/label/mount`, setsid, giữ flock đến khi dừng và timeout. Không suy runtime PASS từ kiểm cú pháp hoặc snapshot preflight.

**2. Tự parse report: vi phạm mới, timing, vật lý và clock UNKNOWN.**

QS/QU/QC đều có **0/9 report góc được tạo**. Đây là số tệp, không phải số vi phạm. Kết quả ứng viên phải giữ như sau:

| Mẫu | Bộ S/C mới so d | Setup / hold WNS (ns) | Antenna / DRC / disconnected | Cặp clock UNKNOWN |
|---|---|---|---|---|
| QS | null | null / null | null / null / null | null |
| QU | null | null / null | null / null / null | null |
| QC | null | null / null | null / null / null | null |

Toàn bộ bảng này là **CHƯA KIỂM**. Không thể parse hoặc tái tính report ứng viên chưa tồn tại; không dùng report d hay T044 thay cho QS/QU/QC. Khớp [báo cáo:57](/home/quanpham071204/soc-teleport/AI/T050-BAOCAO.md:57), [báo cáo:82](/home/quanpham071204/soc-teleport/AI/T050-BAOCAO.md:82).

Để kiểm các số B0 được báo PASS, đã tự parse **27 report S/C**: `D/sta/<corner>/checks.rpt`, `P/02-soc-t044h1baselinesta/<corner>/h1-p2-checks.rpt`, `P/15-openroad-stapostpnr/<corner>/h1-p2-checks.rpt`. Nhận diện riêng hai section `max slew`/`max capacitance`, chỉ lấy dòng VIOLATED; không cộng section fanout. Tự dựng chính xác 208 tên (CPU/tensor × 8 bank × 9 addr0 + 4 wmask0), đối chiếu `D/exceptions.json`, chỉ loại giao tên ở check slew. Không trừ cứng 208 khỏi mọi số đếm.

Kết quả: d→d **2664/2664, 0 mới**; d→cache d **2664/2664, hiệu đối xứng rỗng**; d→P2 **2664→2563, 357 mới / 99 chân, 458 mất, 2206 giữ**. Tập 357 bộ tự tính trùng hoàn toàn `R/b0-gate.json.replay.d_to_p2.new_tuples`. Toàn bộ tập d cũng trùng CSV sau ngoại lệ. Sai lệch so [báo cáo:23](/home/quanpham071204/soc-teleport/AI/T050-BAOCAO.md:23): **0 bộ / 0 chân**.

Tự parse slack trong `D/sta/<corner>/max.rpt` và `min.rpt`, lấy nhỏ nhất từng loại, đối chiếu metrics (sai khác do in report <0,0000011 ns). Bảng dưới là **nền d**, không phải kết quả mẫu:

| Góc | Slew ngoài ngoại lệ | Cap | Setup WS (ns) | Hold WS (ns) |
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

WS là worst slack dương như cách gọi WNS trong đề. Min toàn chip **+4,992064 / +0,030384 ns**: [max_ss/max.rpt:204](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/sta/max_ss_100C_1v60/max.rpt:204), [max_ff/min.rpt:116](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/sta/max_ff_n40C_1v95/min.rpt:116). Metrics nền ghi antenna nets/pins=0, DRT DRC=0, disconnected/critical disconnected=0: [metrics.json:115](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/metrics.json:115), [metrics.json:134](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/metrics.json:134), [metrics.json:139](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/metrics.json:139). Các số này không xác nhận H4 của ứng viên.

Tự parse **90 report clock** (`h1-p2-clock-0..4.rpt` ở hai stage P nói trên), đọc marker hoàn tất, so tập `(check,pin)` cả hai phía. Tái hiện **15/45 cặp UNKNOWN**; hai tập tên của từng cặp trùng JSON đã lưu, cả 15 `regression_count` đều null. Phân bố:

| Góc | Net có tập tên khác nhau |
|---|---|
| max_ff_n40C_1v95 | clknet_leaf_459_clk, clknet_leaf_461_clk |
| max_ss_100C_1v60 | clknet_leaf_459_clk, clknet_leaf_461_clk |
| max_tt_025C_1v80 | clknet_leaf_459_clk, clknet_leaf_461_clk |
| min_ff_n40C_1v95 | clknet_leaf_459_clk, clknet_leaf_461_clk |
| min_ss_100C_1v60 | Không có cặp khác tập tên |
| min_tt_025C_1v80 | clknet_leaf_459_clk |
| nom_ff_n40C_1v95 | clknet_leaf_459_clk, clknet_leaf_461_clk |
| nom_ss_100C_1v60 | clknet_leaf_459_clk, clknet_leaf_461_clk |
| nom_tt_025C_1v80 | clknet_leaf_459_clk, clknet_leaf_461_clk |

Ví dụ max_ss/net459: phía nền có `{cap clkbuf_leaf_459_clk/X, slew clkload239/A}`; phía P2 thêm `slew _41356_/CLK`. Nguồn: [clock-1 nền:1](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/02-soc-t044h1baselinesta/max_ss_100C_1v60/h1-p2-clock-1.rpt:1), [clock-1 P2:1](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/15-openroad-stapostpnr/max_ss_100C_1v60/h1-p2-clock-1.rpt:1). Đây là UNKNOWN dù các dòng đều MET; không gán regression=0. Tổng khớp [b0-gate.json:3690](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050/b0-gate.json:3690). Không chuyển 15 UNKNOWN lịch sử thành số UNKNOWN của QC chưa chạy.

**3. Dây, cap và slew ba net mẫu.**

Không có DEF/SPEF mới hoặc report slew ứng viên: cả ba phép đo sau ECO **null / CHƯA KIỂM**, gồm QS stub/sau buf_1, từng đoạn QU và từng đoạn/clock bank 5 của QC. Không có số để chấm ngưỡng ≤25 µm, ≤0,010 pF, ≤0,12 pF, ≤0,8×limit, ≤0,60 ns.

Đã tự tính lại **nền**, dùng DEF d42 (1000 DBU/µm), cộng đoạn Manhattan riêng từng `ROUTED/NEW`, giải tọa độ `*`; đọc NAME_MAP/D_NET/C_UNIT và CAP của SPEF max d52. Cộng tải Liberty theo cạnh có cap lớn nhất (standard cell SS; macro TT mà cấu hình nền dùng ở mọi góc):

| Mẫu / net nền | Dây (µm) | Cwire max (pF) | Cin tải (pF) | Ctotal tính lại (pF) | Slew SS lớn nhất đọc được (ns) | S/C nền |
|---|---:|---:|---:|---:|---|---|
| QS / g_tensor_sram.u_tensor_ram.dout[7][7] | 186,52 | 0,0403691 | 0,003280 | 0,0436491 | null — không in số slew sạch của net này | 0/1 |
| QU / _16400_ | 1239,02 | 0,193091 | 0,013202 | 0,206293 | 0,990263 tại wire1563/A | 13/1 |
| QC / net6044 | 892,14 | 0,185614 | 0,022209 | 0,207823 | 0,860001 tại bank5/clk0 | 1/1 |

Công thức Cin: QS=`0,002273+0,001007`; QU=`0,002125+11×0,001007`; QC=`2×0,007156+0,001007+0,006890`. Đọc riêng nhóm pin bằng cân bằng ngoặc trong Liberty, không lấy cap từ manifest. Nguồn standard cell: `/home/quanpham071204/m6-pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__ss_100C_1v60.lib` (buf_1:44804, buf_8:45578, clkbuf_2:46481, diode_2:57158); macro clk0: `/home/quanpham071204/m6-pdk/sky130A/libs.ref/sky130_sram_macros/lib/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib:324`.

Nguồn DEF: `RUN/42-soc-repairantennaspostdrt/soc_top.def:430972` (QS), `:364184` (QU), `:612364` (QC). SPEF: `RUN/52-openroad-rcx/max/soc_top.max.spef:1184036`, `:1012543`, `:1670290`. QU tách lớp đúng **met1 638,34 + met2 600,68 µm**; QC **met1 161,90 + met2 271,50 + met3 458,74 µm**.

Đối chiếu Ctotal report: `D/violations.csv:3917` (QS 0,043649), `:3982` (QU 0,206293), `:3969` (QC 0,207823); chênh QS **0,0000001 pF**, trong độ làm tròn 6 chữ số. Slew QU: `D/violations.csv:3319`; QC: `:3585`, cũng có [checks.rpt:605](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/sta/max_ss_100C_1v60/checks.rpt:605). Đây không phải sai lệch của báo cáo. QS có 0 vi phạm slew không có nghĩa slew bằng 0 ns.

Kết nối nền cũng khớp: QS có wire1743/A và ANTENNA_379; QU có wire1563/A và đủ 11 diode ANTENNA_51..61; QC có bank5/clk0, wire4/A, wire5/A, ANTENNA_2350, driver max_length6/X. Không nhầm dây QS nền 186,52 µm với stub sau ECO chưa đo.

**4. Manifest 324 net và B5/H7/H9.**

Tự đếm CSV max_ss: **351 S/108 net, 284 C/284 net; hợp 324, giao 68; 620 chân phân biệt**. Manifest có 324 dòng net phân biệt; tập net và toàn bộ `(net,check,pin)` trùng CSV. Tự parse DEF d42 cho cả 324 net: không lệch driver/tải/diode hoặc chiều dài so manifest. Phân loại lại từ USE CLOCK, driver macro và dây >600 µm cho đúng bốn nhóm sau:

| Nhóm | Net tính lại | S/C nền tính lại | Phần dư B5 |
|---|---:|---:|---|
| Dữ liệu dài | 250 | 296/229 | null / null — CHƯA KIỂM |
| Dữ liệu ngắn | 19 | 54/0 | null / null — CHƯA KIỂM |
| Output macro | 51 | 0/51 | null / null — CHƯA KIỂM |
| Clock | 4 | 1/4 | null / null — CHƯA KIỂM |
| Tổng | 324 | 351/284 | null / null — CHƯA KIỂM |

Khớp [manifest-324.json:1](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050/manifest-324.json:1) và [báo cáo:99](/home/quanpham071204/soc-teleport/AI/T050-BAOCAO.md:99). Đếm đầu mút từ kết nối cho đúng **1725 lượt cell, 176 macro dữ liệu, 3 macro clk0**. Chưa tái hiện toàn bộ phép giao hình học chân/outline hoặc DFS hậu duệ bằng ODB; không coi đếm kết nối là xác nhận toàn bộ collector hình học.

Kiểm thêm B0.4: tự giao hai tập `drivers`/`loads` trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/forest-stage07.json` cho **46 instance**, trùng 46 load của danh sách xung đột B0; từng cặp driver–load cùng có trên đúng net trong `P/07-odb-reportdisconnectedpins/soc_top.def`. Đây là đối chứng offline; chưa có trạng thái khóa runtime của ECO T050.

`R/model-324.json` không tồn tại, đúng thứ tự cấm B5 trước ba mẫu PASS. Chỉ xác nhận **manifest nền** phủ 324 net; chưa có mô hình hiệu chuẩn để kiểm tái hiện 351/284, phủ net kề, số repeater, UNKNOWN, vi phạm mới hay phần dư. Mọi đại lượng mô hình đó đều **null / CHƯA KIỂM**; không gán UNKNOWN=0 hoặc tự coi UNKNOWN=324.

H7 **CHƯA KIỂM**: cần giảm ≥150 S và ≥150 C, 0 mới và 0 UNKNOWN. H9 **CHƯA KIỂM**: cần phần dư ≤60 S và ≤60 C, tức giảm ≥291/≥224 từ nền. Mốc ≤25/≤25 cần giảm **326/259**, đúng phép trừ trong báo cáo. Không dùng kịch bản T049 70–140/46–98 như dự báo B5 đã hiệu chuẩn.

**5. Không dùng 0 thay cho chưa đo; chấm theo mục 6–8.**

Đã duyệt đệ quy null và số 0 trong toàn bộ JSON T050, rồi đối chiếu các bảng báo cáo. B0-gate có **19 null**: dryrun, 15 regression_count UNKNOWN và ba số clock/hold nền. Dryrun giữ exit=null; verification giữ wrapper_runtime=null. Không có measure/verdict giả cho ba mẫu; không có mô hình giả. Các số 0 hiện có là số đếm baseline/replay, exit của lệnh preflight đã ghi, hoặc số lượt chưa khởi chạy; không phát hiện số vật lý ứng viên chưa đo bị đổi thành 0.

H1–H6 của QS/QU/QC đều **CHƯA KIỂM**, không có cổng ứng viên PASS. H8 được xác nhận riêng ở B0.1–B0.3 (hash/nền/replay); B0 tổng vẫn CANNOT-VERIFY vì B0.5 và B1 chưa đủ. Phần H8 mô hình, H7 và H9 đều CHƯA KIỂM. Gate A=FAIL mở chuỗi và kết luận sàng lọc CANNOT-VERIFY trong [báo cáo:81](/home/quanpham071204/soc-teleport/AI/T050-BAOCAO.md:81), [báo cáo:92](/home/quanpham071204/soc-teleport/AI/T050-BAOCAO.md:92) nhất quán với đề; không có căn cứ gán FAIL vật lý cho một mẫu chưa chạy.

**Phần chưa kiểm còn lại:** binding/API/Tcl/decoder/context/propagated clock B1; điều kiện runtime container, khóa, thời gian/RAM/OOM; commit prediction trước started B2; tính legal của site/cell; mọi thay đổi sau ECO, net kề, RCX/STA 9 góc, annotation, antenna/DRC/disconnected ứng viên; ba số bank 5; B5/H7/H9; test chức năng/signoff ứng viên. Không đọc ODB bằng EDA, không tái chạy luồng, không xác nhận trạng thái Docker hiện tại. Kiểm hình học đầy đủ, DFS toàn manifest và tính bất biến toàn bộ run d chưa được chứng minh độc lập trong lượt rà này.

Rà PASS chỉ xác nhận báo cáo dừng đúng bằng chứng đã lưu, theo định nghĩa mục 11. Claude vẫn duyệt cuối; không mở thêm tag/full từ kết quả rà này.

T050-REVIEW: PASS
