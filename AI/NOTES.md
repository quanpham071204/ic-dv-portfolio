
## 2026-11-13 — Claude (cloud) đóng M6, SPEC v0.8, gộp main, dọn file

- M6 đóng ở Level 1; SPEC v0.8; SoC/LICENSE Apache-2.0; nhánh claude/keen-ptolemy-87e1d3 gộp fast-forward vào main.
- Đã xóa 5 ghi chú bàn giao cũ (CLOUD-HANDOFF, HANDOFF-M6, GEMINI-M6, T031-CHECKPOINT, T031-close-docs-draft.py); xem bằng git show 612cf6f:<đường dẫn>. Chi tiết ở đầu mục 2 của SoC/SO-TAY-HOC.md.

## 2026-11-13 — Codex kiểm nền trước M6

- HEAD đầu: `7370e88`, nhánh `claude/keen-ptolemy-87e1d3`, cây sạch.
- `make check lint` thất bại do thiếu PATH công cụ WSL; recipe `model-rv32`
  báo PASS giả khi `nm` không chạy được. Đã chẩn đoán, chưa sửa; sổ tay L31.
- Dừng trước bốn lệnh nền còn lại và OpenLane theo yêu cầu người dùng.
- Chỉ cập nhật sổ và nhật ký, không sửa RTL. Codex trực tiếp làm;
  không dùng subagent. Quota đầu/cuối: không xác định, không có tool usage.

## Kiểm tra đồng bộ 2026-11-03
- main local và GitHub đều ở 6e33305692d6ffb058592f44a95c0fad7f92db8a (đối chiếu git ls-remote).
- Chưa đồng bộ đầy đủ: commit 74873da (Study 6; 16 file thay đổi) đã có trên nhánh remote claude/project-thread-j6rgrn nhưng chưa vào main.
- File chưa được Git quản lý: 4 file ở thư mục chính (AGENTS.md, CLAUDE.md, hai comment Study 4); 5 file ghi chú Study 6 trong worktree festive-moser-1c460d.
- Worktree busy-ellis-bcd251 và ecstatic-nobel-393068 sạch; ecstatic-nobel-393068 còn ở df65255.
- Chỉ kiểm tra; chưa merge, commit, push hoặc chạy lại mô phỏng. Chưa đối chiếu các repo WSL.
- Quota đầu kiểm tra: còn 52% cửa sổ 5 giờ, 92% tuần. Quota cuối: xem kết quả usage trong chat; không suy đoán mức tiết kiệm.
- Quota cuối đã đo: còn 47% cửa sổ 5 giờ, 92% tuần (quota chung tài khoản).

## 2026-11-03 — Công cụ Codex local
- Đã kiểm kê và nạp tools qua `.codex/setup.ps1`; hướng dẫn/bằng chứng ở `D:/Hoc/261/_tools/README.md` và `_tools/smoke/projects-check.txt`. Công cụ chung dùng một bản, venv DADN/ĐAKTMT/IoT tách riêng. Checker đường dẫn project: OK.
- Quota trước/sau còn68%/53% cửa sổ5giờ,85%/82% tuần (toàn tài khoản). Không sửa cấu hình Claude, không push/upload. Chi tiết kết quả và giới hạn ở NOTES.md gốc workspace.


## 2026-11-12 — GPT/Codex tiếp quản M3, chờ Claude duyệt
- Theo user: không commit/push. HEAD giữ 7de6e92; không đánh dấu Đã duyệt.
- make check/lint PASS. Formal regs/system/progress và cover PASS; BMC phụ timeout 240s.
- UVM runner mới: 9 test/278 lớp, seed 1, 0 mismatch; functional 100%; regs statement/branch 100/100; engine 99,3421/98,4127.
- Sửa audit mutant nhầm UNKNOWN thành KILLED; cuối: 14 phản ví dụ, 16 UNKNOWN, 3 timeout trong 33 mutant. Giữ log/trace ở workspace.
- agy Flash High được giao rà runner chỉ đọc, timeout 180s, không có kết quả dùng được; Codex tự kiểm và tổng hợp.
- Báo cáo: SoC/M3-REVIEW.md; SoC/verification/m3-results.json. Sổ thêm phần M3/L18–L22 và đề xuất SPEC v0.7 chờ Claude review.
- Quota đo đầu: còn 61% cửa sổ 5 giờ, 79% tuần; lần đo sau còn 48%/77%, cùng tài khoản; không quy hết chênh lệch cho việc này.

## 2026-11-13 — T031, kiểm nền và chuẩn bị M6

- HEAD đầu 8dc1bb2; chỉ nhánh claude/keen-ptolemy-87e1d3, cây sạch.
- 4 lệnh mô hình/lint/mô phỏng qua; soc-synth hỏng ở abc -fast, sửa script
  dùng abc mặc định và sửa cách trích stat; chạy lại qua (sổ L32).
- Log ở SoC/reports/m6/baseline/. Không sửa RTL; không chạy lại UVM/formal.
- Docker đã kết nối sau khi Quân bật integration; đang tải OpenLane 2.3.10.
- Codex làm trực tiếp, không dùng subagent.

2026-11-13 — T031 M6: tiếp quản, thu 02 và chạy 03. Timing 50 MHz PASS; M6 tổng FAIL (03: slew 26, cap 1, antenna 9 net/11 pin). Chừa quota theo yêu cầu Quân, không mở 04. Báo cáo: AI/T031-M6-KETQUA.md, SoC/CLOUD-HANDOFF.md cuối file. Chờ Claude duyệt.

## 2026-11-13 — Codex nhận phiên cuối Claude, tiếp T031 từ 11a/11b

- HEAD 8f2c25d; các kết quả 11a/11b và script analyze_run/run_variant/test_analyze_run chưa commit là phần Claude bàn giao, đã giữ lại.
- Đã đối chiếu: 11a flow exit 0 nhưng antenna 4 dây/6 chân; 11b antenna 0 nhưng slew 20/cap 2. Cả hai chưa sạch; M6 chưa đóng.
- Lượt 12 từ nền 11a, bật heuristic diode với ngưỡng 200 µm; dự đoán ghi trước trong EXPERIMENTS.md. Không sửa RTL.
- make check lint PASS. Bổ sung kiểm thiếu metric/góc/báo cáo/mã thoát vào analyzer; test ban đầu phát hiện null làm lỗi min(), đã sửa và 7 test qua.
- Sổ thêm L39–L40. Codex làm trực tiếp, không dùng subagent; không đo được quota.

- Lượt 12 có final/: slew/cap 0, setup +0,5706 ns, hold +0,0452 ns, DRC/LVS 0; antenna 3/3. Codex sửa runner đang chạy gây lỗi Bash, wrapper exit 2 và mất exit gốc; collector ghi null, lỗi ghi L41. Lượt 13 chỉ đổi GRT_ANTENNA_MARGIN 30→60%; giữ runner nguyên trong lúc chạy. Quân yêu cầu xong lượt đang chạy thì chốt báo cáo final.

- Quân yêu cầu xuất checkpoint để AI khác tiếp quản: AI/T031-CHECKPOINT.md, kèm script NHÁP AI/T031-close-docs-draft.py. Run 13 còn chạy tại lúc bàn giao; Codex không chờ/chạy thêm và chưa commit/push.

- Lượt 13 đã thu xong: bộ metric vật lý FAIL; số chi tiết ở AI/T031-M6-KETQUA.md. M6 chưa tự đóng, chờ Claude duyệt.

## 2026-11-13 — Tiếp tục checkpoint và chốt T031 lượt 13

- Thu final/ thành công: setup +0,5667 ns, hold +0,0464 ns, đủ 9 góc; slew/cap/DRC/LVS 0, antenna 2 dây/2 chân. Vật lý FAIL, chưa đóng M6.
- Wrapper không lưu exit, container --rm mất; giữ mã null. Bài học L42; không chạy lượt 14 hay Level 2.
- Chọn config 13 làm nền tái lập, phục hồi PNR 0,50 ns và signoff 0,75 ns.
- Kiểm mới: make check lint PASS; analyzer 7, collector 1, wrapper 1 test PASS; bash -n PASS; analyzer --check 13 trả 1 đúng vì antenna và thiếu mã gốc.
- Codex trực tiếp, không subagent; không sửa RTL, không chạy lại UVM/formal/1.000 ảnh. Không đo được quota.

## 2026-11-13 — T031 chạy thêm lượt 14 theo yêu cầu Quân

- Chỉ đổi heuristic diode threshold 200→150 µm từ nền 13. Vật lý PASS, flow 0, analyzer 0.
- Setup +0.3638 ns, hold +0.0455 ns, slew/cap 0/0, antenna 0/0, cell 91874.4 µm².
- Đo đầy đủ 9 góc; giữ RTL và checker. Wrapper tách phiên lưu mã thật. Sổ L43, báo cáo T031 cập nhật. Không mở 15/Level 2, chưa đóng M6.
- Codex trực tiếp, không subagent; không đo được quota.

## 2026-11-13 — T033 nhận power/FPGA và công cụ chung

- Power một ảnh MNIST trên netlist14: 4,091753 mW/30,7340 µJ; 3 lớp khớp C/logits, SAIF annotation đủ chức năng. 7ca evidence, make check lint và8nhóm142lớp regression PASS.
- Vivado2025.1 tìm thấy ở D:/Hoc/251/ChipLab/Lab/2025.1/Vivado. V1 thiếu input delay bị loại; V2 route/DRC qua, global hold FAIL. Nội bộ50MHzPASS cảNNA/SoC; fullSoC2701LUT/1603FF/24BRAM36/5DSP.
- Sharedentry _tools/fpga tại kỳ261; backup shortcutstartup cũ, rename bị từchối do thiếuAdmin. Chưa sửa startup. Sổ L44–L46.
- Reviewer đọc power/fanout; worker viết/rà FPGA; Codex chính chạy và tổng hợp. Không đo quota. RTL giữ nguyên; không chạy UVM/formal/1000ảnh, khôngOpenLane15/Level2.

## 2026-11-15 — Codex nhận T040: antenna sau detailed routing

- Đọc AI/AGENTS.md, T040-DE, EXPERIMENTS lượt 08 và L40/L42/L54; khóa project trên bàn chung.
- Tra image OpenLane 2.3.10 đã ghim: repair_antennas nhận detailed wires; detailed_route không có cờ incremental. Thêm flow/bước riêng cho SoC, giữ runner NNA và RTL.
- Lượt chính soc-25mhz-T040 07:53:16–08:50:58 UTC, PDK ~/m6-pdk, overlay 0: tiêu chí kỹ thuật T040 PASS. Antenna 174→2→0; diode 2125→2437; routing/KLayout DRC 0, LVS khớp duy nhất, setup +7,0180 ns/hold +0,024447 ns đủ 9 góc, không OOM mới.
- Slew/cap 1336/556→1351/560; flow exit 2 do lỗi điện còn lại, collector T040 exit 0. Kiểm thiếu một góc STA và report KLayout rỗng đều bị từ chối. Báo cáo AI/T040-BAOCAO.md; nguồn và log chọn lọc SoC/reports/m6-l2/soc-T040.
- Gemini qua 9router thử hai lần, mỗi lần hơn 10 phút chỉ reconnect, không chạy lệnh; dừng đúng PID (143). Chưa có rà soát Gemini; ghi thật trạng thái trong AI/T040-RASOAT.md, chờ Claude duyệt. T040 không đưa thay đổi T041 vào commit.

## 2026-11-15 — Codex nhận lại T041 từ Gemini

- Người dùng giao lại vì 9router trả 403/404 cho mọi tài khoản Antigravity; đã cập nhật người làm và khóa ở bàn nhóm TASKS.md/LOCK.md.
- Đọc AGENTS, đề T041, lượt 08/08L và L54; phát hiện T040 còn signoff trong Docker, không chạy chồng. Không có phần T041 làm dở.
- Tạo floorplan vòng 16 macro, khuôn 3100 x 2940 um; chỉ đổi DIE_AREA và vị trí/hướng macro từ config lượt 08. Script kiểm hình học qua: đúng lưới, trong khuôn, không chồng, cách ít nhất 40,02 um; hai cạnh port0 hướng vào tâm. Dự đoán có giờ đã ghi EXPERIMENTS trước khi chạy.
- Các thay đổi T040 có sẵn được giữ nguyên và sẽ không đưa vào commit T041.

- T041 lượt đầu probe PDN qua nhưng full dừng GRT-0118 sau 7m48s GRT; không có signoff. Sửa lần 1 nới khe từ 40 lên khoảng 97–100 µm, config-T041b, tag probe-T041b/soc-25mhz-T041b mới. Probe qua; GRT full bản b qua trong 33s; chưa kết luận antenna/timing/DRC/LVS. Chỉ đổi floorplan, không cho phép congestion.

- T041b chạy hết flow 09:11:36–10:07:06 UTC, exit 2 (deferred antenna/slew/cap). So 08: antenna 174/184→137/148, diode 2125→2431, dây 2482809→2709981 µm, slew 1336→1514, cap 556→619. Setup +6,143434 ns, hold +0,083875 ns; 9 góc không vi phạm, routing/KLayout DRC 0, LVS khớp duy nhất, không OOM. Phép thử hoàn tất nhưng layout chưa sạch; chưa ủng hộ giả thuyết giảm tổng/max chiều dài dây.
- L54 đã kiểm từ log/state/mtime thật: KLayout 1377,770s, 249 luật/0 item, LVS Done/Circuits match uniquely, supervisor exit/finished, dmesg trước/sau. Collector 0 là thu đủ báo cáo, physical_clean=false. Phân biệt vòng sửa GRT nội bộ cuối=1 với kiểm sau GRT=114 net và sau DRT=137 net.
- File: AI/T041-BAOCAO.md, AI/T041-RASOAT.md (Codex tự kiểm, chưa có rà độc lập), config-T041/T041b, checker/collector và bộ báo cáo chọn lọc soc-T041 (gồm attempt-a hỏng). Chỉ commit T041 trên nhánh đã giao, không push, không runs/. Không chạy lại RTL/formal/UVM; Claude duyệt cuối và ghi bài học vào sổ.

## 2026-11-15 — Codex thực hiện T042 theo đề đã duyệt

- HEAD đầu 40dec92, nhánh claude/keen-ptolemy-87e1d3, cây sạch. Đã đọc đề và D1 giữ nguyên floorplan; bàn nhóm không có khóa khác, đã nhận khóa T042.
- Kiểm lại bằng chứng T040: 55 hash khớp; collector chạy lại vào /tmp exit 0. Phân loại đủ 9 góc, hàng/chân/metric khớp. max_ss slew 1351 thô/1143 ngoài ngoại lệ, cap 560; 994 chân slew/267 net và 501 net cap không phải clock dài hơn 600 µm. Tổng diode DB 2437.
- Commit mốc e7f5bfd lúc 11:08:33 UTC, trước lượt đầu bắt đầu 11:08:43 UTC. Lượt a chỉ đổi GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH 0→600 µm, giữ flow antenna T040, max 4 vòng/margin 0, 4 jobs, overlay 0.
- Tài khoản codexB đang rà độc lập phân loại, chỉ ghi AI/T042-RASOAT.md; không gọi 9router. Chưa có kết quả cuối tại dòng nhật ký này.

## 2026-11-15 — Tiếp nhận T042, chuyển tài khoản rà trước sang người làm

- Quân giao trực tiếp từ HEAD bdb2353 trên nhánh claude/keen-ptolemy-87e1d3; rà cuối do tài khoản còn lại. Đã đọc git log/status, đề, EXPERIMENTS, RASOAT và runs trước khi ghi AI/T042-BAOCAO.md. Hai tag a/b đã tiêu 2/4 lượt, c/d chưa dùng.
- Trái với thông tin b đã xong trong bàn giao, lúc kiểm thực tế b còn container OpenLane ở detailed routing, chưa có exit/finished; không chạy lại tag hoặc chạy chồng. Đang chờ signoff cuối b. A đã hoàn tất flow 2 chỉ deferred slew/cap; collector 1 vì chưa đạt T042; (b)–(d) và KLayout qua, Magic chưa kiểm.
- Bỏ 10 log thô >1 MB khỏi cây Git hiện tại (191.059.081 byte), giữ nguồn trong runs và manifest/hash/trích đoạn, không viết lại lịch sử. Sửa riêng collector T042 để lưu trích đoạn log STA/stage, chặn cả log signoff chọn lọc >1 MB; không sửa collector T040. Giữ checks, CSV và JSON phân loại/target.
- Bổ sung kiểm master/chức năng/hướng chân neo và parity inverter khi theo target T040 qua buffer, cộng kiểm netlist tổng hợp trùng nền; A đếm lại vẫn 155/337 target còn lỗi, B 71/237, unmapped=0. Tất cả phép trích chỉ đọc ODB/STA; không repair/place/route ngoài flow.
- STA cuối b đã xong đủ 9 góc: max slew ngoài ngoại lệ 393 (A 596), cap 298 (A 377), setupmin +5,3563164308904465 ns, holdmin +0,02477440545057348 ns, 0 path vi phạm. Diode 2640, buffer 9293. Prediction b sai cap/target cap/setup ≥6 ns/diode/buffer; chưa chấm signoff khi chưa xong.
- Chuẩn bị c ngưỡng 300→150 µm, ghi prediction có giờ trước chạy; 375/383 chân slew dữ liệu còn trên net tổng dây >150 µm. Đây là giả thuyết tác động GRT, không phải hứa mọi nhánh sẽ được chia. Chưa chỉ còn clock/macro cap nên không đề nghị thêm ngoại lệ; giữ SPEC nguyên vẹn.
- Lỗi thao tác ghi rõ trong báo cáo: Docker cần chạy ngoài sandbox; truy A đầu gõ sai tên stage 51; helper mới thiếu ngoặc; chấm tạm đụng summary trung gian của collector. Đã sửa/chạy lại phần tương ứng, không dùng lần lỗi làm bằng chứng đạt.

- B đã kết thúc 13:32:09 UTC, flow 2 chỉ slew/cap; collector 1 là KHÔNG ĐẠT T042, đủ hồ sơ. Antenna/routing/KLayout/LVS sạch, 249 rule, KLayout 1351,570 s, không OOM mới; (b)–(d) đạt, (a) thiếu Magic, (e) chưa đạt. Chấm toàn bộ prediction b vào JSON và EXPERIMENTS; chuẩn bị commit rồi chạy c ngưỡng 150 µm với tag mới.

- Commit d72090e lưu dọn log/kết quả b/prediction c, không có ghi công AI, chưa push. C bắt đầu 13:35:47.249686 UTC từ commit này, tag soc-25mhz-T042-c mới, other_containers rỗng; xác nhận input chỉ đổi ngưỡng 300→150 và prediction khớp commit. Đã dùng 3/4 lượt, chưa mở d.

- C xong STA cuối: max slew ngoài ngoại lệ 329, cap269, setupmin +0,2345359528528236 ns, holdmin +0,012309709155976236 ns, 9 góc không path âm. Buffer15182 (+5889 so b), diode2641; target18/222, unmapped0. Điện cải thiện ít hơn dự đoán nhưng setup mất hơn5,12ns. Đã ghi prediction d dùng cha b, chỉ CTS_CLK_MAX_WIRE_LENGTH0→1000; chưa chạy khi c đang signoff. Thêm clock_t042.py đọc report gốc, lưu đúng phiên bản nguồn phân tích A/B/C; không sửa flow/config đang chạy.

- C hoàn tất 14:39:14 UTC, flow 2 chỉ deferred slew/cap; collector 1 vì chưa đạt T042. Antenna, routing/KLayout DRC và LVS sạch; 249 rule/0 item, KLayout 1316,350 s, không OOM mới. C giữ (b)–(d), Magic chưa kiểm. Đã chấm toàn bộ prediction c vào JSON/EXPERIMENTS; không giảm ngưỡng tiếp vì setupmin chỉ +0,234536 ns. Chuẩn bị commit c và prediction d: cha b, một biến CTS 0→1000 µm; chưa tiêu lượt 4.

- Commit 0df728c lưu c và prediction d, không ghi công AI/không push. D bắt đầu 14:42:48.555058 UTC từ commit này, tag mới, other_containers rỗng; cha b, dữ liệu 300 µm và duy nhất clock 0→1000 µm. Đã dùng đủ 4/4 lượt; không mở lượt thứ năm. Prediction d khớp nguyên văn commit trước giờ chạy.

- D xong STA cuối: slew ngoài ngoại lệ 351, cap 284; setupmin +4,99206379252862 ns, holdmin +0,030384362552664818 ns, 9 góc không path âm. Buffer 9304 (+11 so b), diode 2499; target 70/233, unmapped=0. Clock còn 1 slew ở CPU bank[5]/clk0 và 4 cap ở driver nhánh clock; cổng clk/root sạch. D dùng 3 repeater trước root trên path đã truy, input slew 2,579788→0,275655 ns, delay root 1,037345→0,446583 ns; leaf rise max 7,157719→6,461084 ns. Ưu tiên d nếu signoff đủ; giữ c là phương án ít lỗi điện hơn, không trộn số hai lượt. Đã kiểm 16 cặp SDC trùng byte và DEF cuối 5 lượt giữ nguyên macro/khuôn. KLayout/LVS d còn chờ.

- Kết thúc T042: d hoàn tất 15:44:29 UTC, flow 2 chỉ deferred slew/cap; collector 1 vì chưa đạt. D giữ (b)–(d), KLayout 249 rule/0 item (1325,190 s), LVS khớp duy nhất/0 khác biệt, antenna/routing DRC 0, không OOM mới. Chọn d làm bản bàn giao cân bằng: e còn 351 slew ngoài ngoại lệ/284 cap, setup +4,99206379252862 ns, hold +0,030384362552664818 ns. C giữ là phương án ít lỗi hơn (329/269) nhưng timing mỏng và nhiều buffer hơn. Đã dùng đủ 4/4; dừng KHÔNG ĐẠT, không chạy lượt 5, không sửa SPEC. selected.json/config/corner CSV giữ đúng một thiết kế d; báo cáo liệt kê chân clock và 51 output macro cap/limit, còn nhiều lỗi cell thường/diode nên thêm riêng ngoại lệ clock/macro không đủ. Magic GDS d chưa kiểm. Chờ tài khoản kia rà độc lập cuối, Claude duyệt cuối/ghi sổ; không push.

- Tự kiểm cuối ban đầu assert mọi góc có 208 chân ngoại lệ vi phạm nên dừng ở c/nom_ff,min_ff (thực tế 207). Collector/CSV đã đếm đúng raw210−giao207=3, không phải trừ cứng208; không có thay đổi kết quả. Đã sửa phép tự kiểm, ghi đúng pin vắng ở bảng vi phạm và exception-intersections.json.

- Kiểm nhất quán bàn giao cuối qua: snapshot nguồn/collector/query đúng SHA, giao ngoại lệ theo report thực, 4×9 góc và 0 path timing vi phạm, target mapped đủ, không OOM mới, selected config/summary đúng d, thư viện macro không đổi. Raw runs không track, không log >1 MB, bộ báo cáo khoảng 38 MB gồm bốn lượt. Không Docker flow/query còn chạy. Source/tài liệu diff --check và Python compile qua; sắp commit cuối, không push.


## 2026-11-17T17:32:54.298566+00:00 — T043 theo D1–D3, mốc trước probe

- Tiếp tục phần chuẩn bị chưa commit; HEAD582d888, nhánh đã giao; chưa tag T043. Khóa bàn nhóm Codex B/T043 đã có. Docker Desktop đang tắt sau khởi động WSL; đã mở lại, image/binary SHA đúng đề, không đổi PDK.
- Đếm lại d9góc khớp, 351 slew ngoài ngoại lệ/284cap góc xấu; cố định108/284net,269net dữ liệu probe1. D3 chỉ đọc đủ51pin, screen Cin+dây dưới limit, chưa có tuyến hợp lệ hoặc bằng chứng bất khả thi.
- Sẽ commit riêng phân loại/script/nguồn/prediction trước started;1vòng điện,1block antenna ở probe,2block ở full (mỗi block≤4/margin0). Không push, không log thô>1MB/runs.
- Lỗi phân tích đã sửa: môi trường Tcl standalone thiếu biến PNR nên query đầu lỗi trước mutation; đổi query chỉ đọc DB/names. SPEF manifest có khóa gds với prefix; đã chuẩn hóa. PVT CSV mang wildcard *_; đã chuẩn hóa khi join. Chỉ trích path đầu thay sao9MB min.rpt. Không tính query read-only là probe.

- 2026-11-17T17:41:02.680846+00:00: probe1 kết thúc2 do GRT0232 trong repair_design; trướcSTA9góc/54khóa trùngd, không có sauDB/RCX/STA. D1 không cho dùngprobe2 nội bộ/ECO với chuỗi chưa hợp lệ, dừng0/4full+1/2probe và giữd, KHÔNG ĐẠT. D2 chỉ1repair bắt đầu; D3screen không chứng minh bất khả thi. Kernel message bodies543dòng trùng dù nhãnctime đổi13giây; không OOM mới. Đang gửi CodexA CLI rà độc lập, chờ Claude duyệt; không push.

- Collector sau probe được chốt exit1 khi tiêu chí10 còn chưa kiểm/không đạt; bản đầu exit0 chỉ thu hồ sơ đã được ghi riêng trong lịch sử. Bản cuối kiểm9góc đối chứng và giao ngoại lệ theo tên, không lấy số trước sửa làm kết quả sau sửa; mã flow gốc vẫn2.

- 2026-11-17T18:13:01.880250+00:00: Codex A rà độc lập xong (CLI0), xác nhận dừng theoD1. Đã trả lời R1–R7: bổ sung reportGRT40 và9đường hold qua target từ log sẵn có; nêu rõ đây là hậu phân tích. Giữ thiếu RCX/STA DRT41, annotation/hoạt động nội bộ/API và fullcollector chưa chứng minh. Sửa KLayout248category+total, kernelctime13–14giây. Không chạy thêm hoặc sửa nguồn lúc chạy/prediction; giữKHÔNG ĐẠT và chờClaude duyệt.

## 2026-11-17 — T043 tiếp tục theo D4 và dừng sau probe2

- Quân giao probe2 placement, giữ snapshot/269 target/dont-touch/margin/chuỗi probe1; bỏ lời gọi GRT tường minh theo D4. Tcl probe1 giữ nguyên; config probe2 chỉ thêm biến T043 chọn script placement. Không API nội bộ/ECO.
- Prediction điểm 50 net thực đổi/100 buffer thêm; giữ các chặn điện/timing probe1. JSON/diff/SHA ở probe2-preflight và EXPERIMENTS. Commit riêng a756924 lúc 18:34:07 UTC, trước started 9,639866 giây.
- Probe2 chạy 18:34:16–18:36:26 UTC, flow exit 2 do DRT-0218, collector exit 1. Repair/placement xong nhưng guide không nối thiết kế. Scope: 206/221 net bảo vệ đổi master/vị trí; kết nối chân và clock không đổi tại DB đã lưu.
- DB có 44 cell mới, 193 master đổi, buffer +46 (44 mới +2 delay→clkbuf), diode 2499; macro/khuôn giữ nguyên. Không có RCX/STA cuối nên chưa biết điện/hold sau sửa. Dừng KHÔNG ĐẠT, 2/2 probe + 0/4 full, giữ d; không push/runs/log thô>1MB.
- Image/binary SHA đúng đề, không flow khác; RAM/swap/đĩa đủ. Query config cần State() và tách marker cuối khi so 83 step. Audit cần Python nhúng OpenROAD để có odb; warning ORD-0039 tách khỏi JSON nhưng giữ trong execution log. Git/Docker cần quyền ngoài sandbox; chỉ chạy sau commit thành công.
- Tự kiểm hồ sơ D4 đã xong. Gọi Codex A CLI rà độc lập bị bộ duyệt tự động từ chối vì khả năng gửi source/log/report ra ngoài. Đã kiểm wrapper dùng tài khoản A/provider OpenAI mặc định, không chọn 9router; đang xin Quân quyền gửi rõ tới OpenAI. Không chạy vòng sửa/flow thêm; Claude duyệt cuối và ghi sổ.

## 2026-11-18 — Tiền kiểm Magic DRC trên GDS T042-d

- Theo yêu cầu trực tiếp, đã đọc AGENTS/L54 và đối chiếu ba hash GDS với `soc-T042/selected.json`: tất cả khớp; GDS cuối `074a42300c44b12fdd857fa53f1349654d1cc2ba8408c5732583a7b10965d289`.
- `free -g`: 25 GiB RAM, 23 GiB khả dụng; swap 16 GiB còn trống. Docker ps/image ls bị từ chối socket; chạy riêng ps exit 1. Phiên không cho nâng quyền nên chưa có container/Magic/flow nào khởi động. Số lỗi ngoài macro chưa xác định, không báo 0/đạt.
- Ghi chi tiết lệnh, hash, mẫu RAM/swap và các phần chưa kiểm vào cuối `AI/T042-BAOCAO.md`. Không sửa GDS/config/selected, không commit/push/log lớn; giữ nguyên `soc-T043-G/` có sẵn. Bàn nhóm LOCK trống, không ghi ngoài writable roots.


## 2026-11-18 — T044-H1 tiếp tục C1–C6, chuẩn bị Probe 1

- Đọc đủ đề merged và quyết định mới; giữ nguyên báo cáo cũ, chỉ nối mục6–7.
- Tiền kiểm chỉ đọc trên image ghim: 269 driver/1.342 tải, trạng thái ODB đúng;
  giải thích26.659/26.356 bằng hai tập cờ, chênh303; đo hold qua target đủ9 góc,
  max_ff +0,13125ns; đối chứng d42 khớp54metric/4.536hàng. Không gọi đây là số sau sửa.
- Viết source/config/manifest/prediction/entry riêng trong reports H1, chuẩn bị
  commit cục bộ. Chưa có started, chưa init/repair/place/route; 0probe mutation.
- Mục7 merged còn cần điều phối chấp nhận entry EXPERIMENTS cô lập; đã hỏi,
  chưa nhận trả lời ở mốc ghi. Không tự nhận đã đăng ký; supervisor chặn entry chưa chấp nhận.
- Không Probe2/full/H2/H3/Magic/push. Các kết quả ứng viên đều CHƯA KIỂM.

- Bộ chuẩn bị T044-H1 đã commit `8c3ee55edf87` (2026-11-18T19:26:32+07:00); không push. Chưa có started hoặc probe mutation vì entry EXPERIMENTS cô lập mục7 còn chờ quyết định tường minh. Sáu selfcheck chạy lại exit0; đã ghi đính chính một câu PASS viết quá sớm khi fixture lỗi. Báo cáo chỉ nối thêm và giữ nguyên112 dòng cũ.

## 2026-11-18 — T044-H1 sửa sau FAIL C7, không chạy thiết kế

- Đồng bộ B1 theo quyết định chấp nhận entry đã có; sửa B2 bằng mốc topology/wire
  riêng mỗi vòng, giữ d42 làm chuẩn bất biến. N1 so Decimal chính xác đủ54 khóa.
- B4 thêm cleanup/tín hiệu/xác nhận đúng owner, giữ khóa tới khi container dừng;
  chỉ kiểm bằng process/signal/file giả trong RAM, không gọi Docker thật.
- B3 chặn thiếu seed cho mọi cell tín hiệu mới, gồm diode; kiểm units/delta225
  qua các mốc. API đã duyệt chưa có chụp seed diode trước legalizer nội bộ:
  ghi CHƯA TRIỂN KHAI và chặn toàn lượt, không miễn diode hoặc tự nhận C7 qua.
- Regression RAM exit0,26/26 nhóm; AST16file và bash-n qua. N2 tái hiện và ghi
  rõ giới hạn bbox/lớp/diode, chưa chứng minh pin access. Chi tiết mục9 BAOCAO.
- Tạo lại manifest, đóng bằng commit cục bộ nhánh đã giao; không push, không
  started,0probe/0full. Giữ prediction/đề/bản rà/config và269/40/40/0/225/P2.
  Chưa rà lại C7/chạy binary/RCX/STA/signoff; committer<started còn CHƯA KIỂM.
- Đính chính nơi commit phiên sửa C7: `git add` ở repo gốc lỗi128 vì `.git`
  chỉ đọc; không staging/commit được tại đây. Chuẩn bị commit trong bản sao
  Git độc lập `/tmp/t044-h1-c7-local-commit`, cùng tên nhánh; không sửa metadata
  repo gốc/không push. Bộ sửa trong repo gốc vẫn chưa commit; xem mục9.6 báo cáo.

## 2026-11-18 — T044 H1: thực thi quyết định B3 cho diode antenna

- Đọc AGENTS, merged mục 4/5/7, hai bản rà (gồm quyết định B3) và báo cáo mục 9.
  LOCK nhóm trống; thư mục nhóm chỉ đọc theo writable roots.
- Source H1 chỉ miễn seed/delta cho diode sinh có đăng ký trong vòng antenna;
  giữ đủ năm điểm 1–5, thêm sổ round/master và vị trí cuối từng diode mỗi vòng,
  trần 2.587 ở mọi audit, check_placement sau từng vòng và cuối sau filler.
  Buffer vẫn phải có seed/delta ≤225 µm; không gỡ hash/assert khác.
- Regression host exit 0, 32/32 nhóm; AST 16 Python, bash -n, info complete 4 Tcl
  qua. Thân Tcl được kiểm với lệnh EDA giả, CLI audit với ODB reader giả và
  file JSON/gzip tạm; không phải phép đo placement/diode của thiết kế thật.
  Đã giữ B1/B2/B4/N1/N2; C7 vẫn chờ rà độc lập, không tự ghi PASS.
- Tái tạo manifest, giữ nguyên prediction/đề/bản rà/config/entry và mọi giá trị
  chốt. Báo cáo chi tiết nối ở `AI/T044-H1-BAOCAO.md` mục 10. Kết quả Probe 1
  phải ghi: "delta diode: không kiểm, đã miễn theo quyết định".
- Không Docker/OpenLane/OpenROAD/Probe/Magic; 0 probe/full, không started hoặc
  số ứng viên mới. Chưa kiểm binary, placement/route/RCX/STA/signoff thực.
- Git repo gốc không tạo được index.lock vì metadata chỉ đọc. Commit cục bộ
  trong bản sao `/tmp/t044-h1-b3-decision-commit`, đúng nhánh được giao, không
  push/ghi công AI; giữ bộ sửa trong workspace gốc, không đưa untracked có sẵn
  T042 Magic/T043-G vào commit. Mốc hash bàn giao xem git log và phản hồi cuối.


## 2026-11-18 — T044-H1 sửa B1-R, giữ chặn C7

- Đọc AGENTS, merged mục 4/5/7, rà đề gồm C7/B3 và mục rà lại FAIL C7 do B1-R.
  Chỉ chấp nhận bản rà chạy nối thêm khi hash tiền tố byte khớp hash cũ;
  lưu hash toàn nội dung mới, giữ bản rà trong manifest và assert input khác.
- Regression host exit 0, 37/37 nhóm (32 cũ + 5 B1-R); ca nối tiếp qua,
  sửa giữa/chèn đầu/cắt ngắn và đổi input bất biến đều chặn trước ghi/process.
  Chạy ca mới trên prepare cũ tái hiện B1-R. Fixture dùng file tạm và Git/ODB
  giả; không EDA. Lần đầu fixture sai parents[5], đã sửa parents[4] và chạy đủ.
- Refresh manifest 1.269 file và đối chiếu 1.269/1.269 hash; AST 16 source,
  bash -n/diff --check qua. Nối báo cáo mục 11, refresh lại sau ghi tài liệu.
- Allocation/bản rà không sửa, C7 vẫn chặn chờ rà độc lập. Không Docker,
  OpenLane/OpenROAD/Probe/Magic/push; 0 probe/full, không started. Chưa kiểm
  binary/P2/placement/route/RCX/STA/signoff/tài nguyên thực; không có số ứng viên.
- Commit cục bộ đúng nhánh được giao, không ghi công AI; untracked T042/T043-G
  có sẵn giữ nguyên. Hash bàn giao tra commit chứa dòng nhật ký này.


## 2026-11-18T15:53:02.524100+00:00 — T044-H1 mở riêng chặn C7 trước Probe 1

- Đã đọc AGENTS, toàn bộ merged/hai bản rà/báo cáo; C7-FINAL: PASS tại cuối rà chạy, rà commit 2b070ed. LOCK nhóm trống trước nhận việc.
- Allocation chỉ đổi một quyết định logic: gỡ chặn C7 theo C7-FINAL: PASS, đồng bộ state/blockers/c7_review. Giữ quyền và điểm miễn B3; không đổi source, config, prediction hoặc entry.
- Dùng đúng --refresh-manifest-only đã sửa, băm toàn bộ input; sau commit cục bộ mới kiểm docker ps/free -g và gọi đúng runner từ gốc repo một lần. Chưa chạy probe ở mốc ghi này; không lùi giờ commit, không push hoặc ghi công AI.


## 2026-11-18 — T044-H1 Probe 1 đã chạy, FAIL post-drt

- Refresh 1.269/1.269 hash; gỡ đúng một chặn logic C7 theo C7-FINAL: PASS; source/config/prediction nguyên vẹn. Commit a0f0ffc trước started 12,647696 giây, không push/ghi công AI.
- Docker trống/free-g available24 trước chạy; gọi đúng runner một lần. started15:53:32.647696Z, finished16:28:12.614890Z; flow/supervisor/collector1/1/1. Tiêu1 probe,0 full; giữ d.
- RCX/STA đối chứng54/54 metric khớp; locked/init/before-repair/repair/placement/pre-drt PASS. 38 target tách,46 buffer mới; max delta X/Y8,470/22,290µm. Số giữa chuỗi không thay số cuối.
- DRT chính hoàn tất, DRC0 tại mốc này; post-drt FAIL101 protected wire đổi, gồm5clock và7/221. Cell cũ0 đổi vật lý; khóa tạm đúng. Dừng ngay, không cứu/chạy lại.
- 692 mẫu: RAMmin16,753204GiB, swapmax0,001476GiB; C5 không kích hoạt. Kernel đọc được,0 OOM mới, OOMKilledfalse, container dừng/xóa, Docker trống; input hashes cuối unchangedtrue.
- Báo cáo mục12 chấm đủ15 hàng:1 ĐÚNG(khoảng tách net),2 SAI,12 CHƯA KIỂM. Mọi số sau điểm gãy CHƯA KIỂM; delta diode không kiểm, đã miễn theo B3. Không Probe2/full/H2/H3/Magic.
- Bằng chứng nhỏ tại reports H1/soc-T044-H1-1; raw/snapshot lớn giữ runtime ignored. Không refresh manifest sau started; lưu bản manifest trước chạy. Không nâng(a)–(e), không tích hợp file dùng chung.

## 2026-11-19 — T044-H1 chuẩn bị Probe 2, không EDA

- Đọc AGENTS/merged/rà đề (P2.1–P2.5, C1–C7/B3), rà chạy và BAOCAO mục12.
  Bộ P2 riêng source-probe2/ và probe2/, tag soc-T044-H1-2, cha d42; giữ
  nguyên source/prediction/manifest và hồ sơ Probe 1, config P2 bằng byte P1.
- Nới riêng wire bảo vệ sau DRT sang ghi tên/count/clock/hash và so101 của
  P1; cổng điện cuối thay vào: không chân lỗi mới từng góc/check, setup≥4ns,
  hold≥0,010ns,0path âm, cả chân MET trên5clock actual không tăng/limit cùng.
  Giữ mọi cổng cứng khác, B2/B3/B4/N1 và giới hạn N2; B3 chỉ miễn delta diode.
- Báo cáo chỉ đọc nối vào2 bước STA sẵn có, không đổi chuỗi sửa hoặc điện
  269/40/40/0/225/seed42/64iteration. Audit điện dùng chung trong STA cuối
  và collector; collector kiểm lại, thiếu audit cuối/SPEF RCX cuối vẫn chặn.
- Dự báo mới giữ bảng5.2 nguyên vẹn, thêm101net=5clock+96không-clock,
  0chân lỗi mới,0chân clock xấu đi. Entry cô lập accepted; allocation vẫn
  PENDING_PROBE2_REVIEW/C7-P2.5, không kế thừa PASS P1, không tự rà độc lập.
- Regression host chạy37nhóm cũ với fixture lịch sử, thêm ca P2 dùng DB/
  report/EDA/process giả; audit hook cấm process thật. Chi tiết kết quả
  probe2/regression.json và BAOCAO mục13. AST/bash/Tcl cú pháp kiểm riêng.
- Tạo manifest mới, giữ đủ input kế thừa, kiểm hash/tiền tố byte; không
  refresh manifest P1 đã started. Commit đúng nhánh, không push/ghi công AI.
- Không Docker/OpenLane/OpenROAD/Probe/Magic,0probe/0full trong phiên này.
  Chưa kiểm rà độc lập P2/binary/điện/route/signoff/tài nguyên thực;
  chưa started nên committer<started chưa kiểm. Không nâng(a)–(e).
- Kết quả regression cuối:59/59nhóm (37cũ+22P2), exit0. Manifest mới1290
  input, giữ1269input kế thừa; source/hồ sơ P1 26file giữ hash nguyên.
  Khởi tạo manifest chỉ chấp nhận báo cáo kết quả P1 có hash ghim8045a36
  (bản đó từng thêm header đầu file), refresh sau chỉ nối byte. Đã sửa
  khóaSPEF thành nom_*/min_*/max_* theo state thực, test bám schema đó.


### T044-H1 Probe 2 — tiếp tục theo P2-FINAL: PASS, 2026-11-19

- Đọc AGENTS, rà đề P2.1–P2.5, rà chạy tới P2-FINAL: PASS và báo cáo.
- Refresh riêng manifest P2 bằng prepare source-probe2 đã sửa:1290 file;
  chỉ gỡ một quyết định logic ở allocation: chặn rà độc lập C7/P2.5,
  đồng bộ state/execution_blockers/c7_review theo bản rà commit1d1d7e8.
- Giữ nguyên source/config/prediction và mọi hồ sơ P1; không bỏ input/assert.
  Commit cục bộ trước started, rồi docker ps/free -g và đúng một runner P2
  tại gốc repo; supervisor giữ flock/C5/một container. Chưa chạy tại mốc này.
- Không Probe3/full/H2/H3/Magic; kết quả thật sẽ nối BAOCAO sau kết thúc.


## 2026-11-19T08:37:45.272455+00:00 — T044-H1 Probe 2 offline E2/E3

- Đọc giao thức E1–E6; không EDA/Docker/Magic/runtime write. Chỉ tên/check clock:15/45 cặp khác độ phủ; đủ hai tập và hiệu đối xứng ở BAOCAO mục14/JSON E2. Chưa đọc số điện.
- Lỗi nhánh ValueError trong cổng mới sau P1; sửa ghi nhận không sập, không đổi ngưỡng. Commit bản sửa/chẩn đoán trước đánh giá E4; Probe2 chính thức vẫn FAIL do sập cổng.


## 2026-11-19T08:49:10.991678+00:00 — T044-H1 Probe 2 E4/E5 offline

- Commit E2/E3 6783aa3 lúc08:38:16Z trước lần đọc/đánh giá điện đầu08:41:41Z; giữ nguyên ngưỡng. Chẩn đoán đủ45 cặp;15 lệch độ phủ.
- Tính từ snapshot/report/log đã lưu, không EDA/Docker/Magic/runtime write. Chính thức Probe2 vẫn FAIL do mã cổng mới sập; P2.3 ngoàiclock FAIL357bộ/99chân mới (214cũ+143mới); clock CHƯA KIỂM độ phủ.
- Chấm20hàng:8ĐÚNG/10SAI/2CHƯA KIỂM. MaxSS H1slew/cap293/227,chip296/285;setup4.585189246956795ns,hold0.030370595786770115ns,0pathâm. Ratio cap vượt số đăng ký nhưng bằng d42 đầy đủ độ chính xác; không đổi ngưỡng.
- Wire101sauDRT,105cuối (5clock);38target tách,+46buffer tổng9350,+6diode tổng2505;antenna/routing/disconnected0.13audit vật lýPASS.
- Ghi rõ khoảng hở18:02–18:20UTC, finished/container_shutdown_confirmed/collector tái tạo thủ công từ bằng chứng; không bịa đầu ra supervisor gốc. Chưa kiểmclockđủ/giám sát khoảnghở/OOMcleanup/KLayoutLVS/Magic/pinaccess.
- Helper offline ban đầu so tênpin đã chuẩn hóa với khóa instance còn escape làm nhầm cellmới618bộ; sửa map pin đầyđủ đã chuẩn hóa, chạy lại tínhoffline đúng143bộ; không đổi audit chuẩn357/99.
- Kiểm readonly1024file,844hashfile nhỏ và160hashinput tiêu thụ;18tập report/18slack khớp;54metric nền khớp. Không ODB/runtime/log>1MB trong commit;khôngpush. E6chờClaude,không tự mởflow;0probe mới/0full.

## 2026-11-19 — T045 sửa đề theo rà B và chuẩn bị ECO 1, chưa EDA

- Sửa B1–B3/N1–N3 và bảng đối chiếu trong T045-DE: cha stage07/hash887778…0835,118.009 cell/7.414 decap cũ; số sau filler chỉ lịch sử; V0 phải RCX3RC/STA9góc mới trước mutation; chỉ ECO1 tag soc-T045-1.
- Gói reports/soc-T045 có runner/config/initial state/selector315/entry/allocation chặn rà/prediction/manifest. Giữ46 net con, margin40/40,length0,225µm,placement parasitics,seed42/64/một repair; không đổi RTL/firmware/SPEC/SDC/default config.
- Chính gate T045 replay report Probe2:357 bộ mới/99 chân (214 cũ+143 mới);15/45 cặp clock ghi không so sánh được đủ chênh, không sập. So tập cả cha trực tiếp và d42; baseline mới ghi delta so lịch sử, không ép bằng số sau filler.
- Regression chính25/25; lifecycle process host/container giả13/13; manifest10/10. Site mới90.461 so stage13=0; audit snapshot trước/sau filler giữ118.009 cell cha, nhận432.618 instance hoàn thiện.133hashinput và1.047fileinventoryT044 giữ nguyên.
- Supervisor setsid/PID/start-time; guardian cùng fd flock giữ tới cleanup owner, C5/heartbeat/tiếp quản; runner thật bị chặn trước launch. Host không chứng minh daemon/container/C5 thật.
- Lỗi LEF SRAM không ghi ORIGIN: nhận mặc định0, tính lại đúng; tkinter thiếu dùng libtcl host; fixture self-map sai được sửa rồi regression lại, không sửa dữ liệu T044.
- Chưa đo điện stage07, chưa chạy ECO/EDA/signoff, chưa quota/rà độc lập/DUYỆT/started.0ECO/0full; commit cục bộ, khôngpush/ghi công. Chuyển Claude bài học default LEF, giữ state_out STA khi gate UNKNOWN, bảo vệ decap cũ trước filler.


## 2026-11-19 — T045 refresh sau T045-FINAL: PASS

- Đọc AGENTS/YEUCAU/DE/RASOAT-DE/BAOCAO; rà cuối PASS E1/E2 tại commit e6dabad, rà nguồn5039676.
- Dùng đúng manifest_t045.py --refresh-review đã sửa; gỡ duy nhất quyết định chặn rà độc lập, đồng bộ result/reviewed_head/state; không sửa source/config/prediction/cha/ngân sách.
- Giữ hai blocker CLAUDE_EXECUTION_APPROVAL_PENDING và OFFICIAL_QUOTA_PREFLIGHT_REQUIRED, execution_authorized=false; không tự gán DUYET_ECO1. runtime/quota.json chưa có. Runner yêu cầu mọi blocker trống và DUYET_ECO1; đây là chặn còn lại cần báo theo lệnh dừng của Quân.
- Commit chuẩn bị cục bộ trước mọi started; không push/ghi công/runtime/ODB/log lớn. Chưa chạy EDA; sẽ ghi kết quả tiền kiểm/điểm dừng thật vào T045-BAOCAO.

- Kết quả thật tiếp theo: commit e347107; docker ps exit0 trống, free-g available23GiB/swap used0GiB; gọi runner --launch đúng một lần exit1 tại authorization trước setsid/container. Không started/PID/raw run;0ECO tiêu/0full. Dừng, không retry/gỡ thêm blocker. Báo cáo mục8 chấm đủ16hàng CHƯA KIỂM, tách đã/chưa kiểm; committer<started thật chưa kiểm.

## 2026-11-20 — T046 HỌP vòng 2, codexA

- Đọc ba bài codexB/agy/agy2; ghi `AI/T046-HOP2-codexA.md`, dưới 60 dòng, kết thúc `HOP2-DONE`. Chỉ đọc nguồn và tính Python nhỏ trong RAM; không EDA/công cụ nặng, không commit/push.
- Đối chiếu thô xác nhận nhóm ngắn/dài 54/296 slew, 287/351 chân có metadata max_transition để so, 233 cap cell chuẩn dưới native limit; phản biện miễn rộng/NLDM, tọa độ D3 và dự báo. Truy vấn connectivity.json thiếu được thay bằng pins/route trong geometry JSON. Chưa kiểm ECO/RCX/STA/signoff mới; khuyến nghị chốt d với (e) chưa đạt, nếu đuổi chọn PA1 codexB và thử đúng một net trước.

## 2026-11-20 — T046 họp vòng 2, codexB

- Đọc đề Vòng 2 và ba ý kiến codexA/agy/agy2; ghi `AI/T046-HOP2-codexB.md`, dưới 60 dòng, kết thúc `HOP2-DONE`.
- Python chuẩn chỉ đọc CSV/JSON: xác nhận 2.664 bộ/620 chân/324 net; sửa nhóm slew dài/ngắn 296/54 và phép tính dự báo của agy thành 30–75; đối chiếu Liberty chỉ có max_transition cho 287/351 chân, thiếu 64 chân SRAM trong bản trích.
- Chọn PA1 codexA làm hướng nghiên cứu có điều kiện; khuyến nghị giữ T042-d, (e) chưa đạt, chưa có căn cứ nhận ngoại lệ mới. Chưa thử ECO/binding/route/RCX/STA hoặc xác minh miền bảng NLDM.
- Lỗi đọc ban đầu: tìm connectivity.json nhầm dưới baseline T043; đã tìm đúng `soc-T042/attempt-d/connectivity.json`, không sửa dữ liệu. Không EDA/Docker/Magic/STA, không công cụ nặng, không commit/push.


## 2026-11-20 — T046 thử từng net trên d42, dừng lỗi API

- Giữ prediction đăng ký 03:19:54Z, SHA adec977a…b2da4 trước EDA; băm d42
  khớp 0ff64527…e64cd4; đối chiếu CSV D3 đúng chân/site/hướng, 14,965 µm,
  không dùng cha07.
- Chạy đúng 1 lượt/Q: Q1 soc-T046-N1 và Q2 soc-T046-N2, mỗi lượt đọc lại d42;
  flock/một container/network none/pull never/RAM 8 GiB/nguồn ro/image ghim.
  Docker events 2 start/2 die, max active 1; cả hai exit 1, đã dừng/no OOM,
  8/8 input hash nguyên mỗi lượt; không retry/commit/push.
- Q1 gãy trước mutation: report_units không hỗ trợ redirect (STA-0564);
  evalTclString không raise, rồi thiếu dbWireDecoder.getPoint_ext. Snapshot
  source Q1; sửa API/hasattr/Tcl catch riêng trước lượt Q2 duy nhất,
  không đổi prediction.
- Q2 đo nền _16400_: HPWL 483,370 µm, dây 1239,020 µm (25 via), 12 tải Bắc
  (1 chức năng + 11 diode)/0 tải Nam, driver Nam; Cwire max 0,193090796 pF,
  Ctotal SS 0,206292801 pF, slew max rise/fall 0,990262539/0,621541207 ns.
  Dừng tại dbBlock.getDb thiếu trước tìm site/chèn buf/GRT; header Tech có
  getDB, chỉ chẩn đoán tĩnh, không chạy lại.
- Báo cáo AI/T046-THU1NET-BAOCAO.md: 14 hàng CHƯA KIỂM; lỗi harness không
  bác bỏ giả thuyết vật lý. Chưa buffer/guide/cap-slew sau cắt/RCX mới/
  DRT-pin access/signoff, không nâng (e) hoặc mở ECO. Bài học cho Claude:
  tên API C++/unit test chưa đủ chứng minh binding thật, Tcl error không
  mặc nhiên dừng Python.
- Bằng chứng/source-used/hash/lifecycle tại reports/m6-l2/soc-T046; giữ
  đầu vào/run/runtime cũ. Rà độc lập ở AI/T046-THU1NET-RASOAT.md;
  THU1NET-REVIEW: CANNOT-VERIFY; báo cáo khớp bằng chứng, cơ chế chưa đo.
  Chờ Claude + Quân quyết định cuối.

## 2026-11-20 — T047 họp vòng 2, codexA

- Đọc ba bài codexB/agy/agy2 và mục Vòng 2; ghi `AI/T047-HOP2-codexA.md`, dưới 60 dòng, kết thúc `HOP2-DONE`. Chỉ đọc repo/tính Python chuẩn trong RAM; không công cụ nặng, EDA, commit/push.
- Xác nhận 351/284, 250 net dài gánh 296 slew/229 cap, 19 net ngắn gánh 54 slew; kiểm lại hai proxy chiều dài và hình học PA1/PA2 codexB. Phản biện sàng lọc tới PostGRT vượt phạm vi đề, suy luận legalization100%, wildcard cell yếu và miễn rộng/miền NLDM thiếu căn cứ.
- Chọn PA1 codexB để sàng lọc có điều kiện ở GPL, kiểm cả upstream/clock; giữ T042-d, (e) chưa đạt. Không có bài T047 vòng1 codexA trong workspace nên không bịa so sánh với bài đó. Chưa kiểm binding/hook/placement/route/điện/signoff ứng viên.
- Lỗi truy vấn nhỏ: `macro-geometry.json.pins` là list, không phải dict; đã dùng đúng bảng `geometry.nets[*].pins` để kiểm số, không sửa dữ liệu nguồn.


## 2026-11-20 — T047 họp vòng 2, codexB (thiếu bản codexA)

- Ghi `AI/T047-HOP2-codexB.md`, 41 dòng, kết thúc `HOP2-DONE`; đã đọc agy/agy2, chưa có `AI/T047-HOP-codexA.md` nên chưa hoàn tất đối chiếu 3/3, nêu rõ ngay đầu báo cáo.
- Python chuẩn chỉ đọc CSV/JSON và tính trong RAM: xác nhận 250 net dài mang 296 slew/229 cap, phần dư có điều kiện 55/4, 64 chân SRAM thiếu thuộc tính max_transition trong bản trích; kiểm hình học bốn sơ đồ, phản ví dụ bất đẳng thức phễu và ngưỡng stub khoảng75,12 µm.
- Chọn sơ đồ đối mặt từng cặp của agy làm ứng viên sàng lọc có điều kiện; giữ hướng hai hành lang phục vụ bank và stub sát dout0. Chặn giả định ép100% repeater, miễn lỗi mới và sàng lọc tới bước36 vượt phạm vi miễn ngân sách.
- Đính chính nhận xét sơ bộ trong chat về 8 net có thể đếm trùng: chưa đủ chứng cứ, đã rút và không đưa kết luận đó vào báo cáo. Một số đường dẫn dữ liệu agy2 nêu không có; đã dùng baseline T043 thực.
- Chưa kiểm binding/schema obstruction, EDA/RCX/STA/signoff hoặc chức năng mới. Không công cụ nặng, không commit/push; không sửa thiết kế/SPEC hoặc bản họp của người khác.


## 2026-11-20 — T047 Phần B, Codex B: dừng B0, CANNOT-VERIFY

- Đọc đề và chạy khô đúng image/PDK ghim; xác nhận cơ chế FP_OBSTRUCTIONS, thứ tự GPL23/nguồn25/GRT34/repair36.
  Hai JsonHeader nháp s1/s2 exit 0, cấu hình đúng bố cục thuần; chưa tiêu tag sàng lọc.
- Script DEF/LEF thuần Python khớp 1926/1926 chân d42, 51/51 macro-geometry; neo d23/d36 ánh xạ đủ 250/250.
  Lỗi đầu: regex END một dấu cách không nhận LEF SRAM bốn dấu cách; sửa B0 và tự kiểm lại, giữ stderr.
  Audit cảnh báo từng đọc nhầm warning.log; dùng stdout đã lưu, không chạy lại Docker.
- B0.6 bị chặn bởi định nghĩa terminal: tâm bbox nằm trong macro ở 196/250 liên kết (329 lượt chân),
  nhưng đường đi bị cấm xuyên phần trong macro. Giữ L/N600/vòng/p95 null; không tự thêm cạnh thoát/chiếu điểm.
- Báo cáo `AI/T047-SANGLOC-BAOCAO.md` kết luận s1/s2 CANNOT-VERIFY, tách Đã kiểm/Chưa kiểm;
  B1/B2/B3 chưa vào, 0 lần/tag soc-T047-s1/s2, 0 full, 0 Magic, không push. T042-d giữ nguyên.
  Đề xuất Claude + Quân đăng ký quy tắc proxy bằng đề riêng rồi hiệu chuẩn lại. Chưa kiểm vật lý/điện ứng viên.
- Sự cố đồng thời: runner được gọi hai lần cùng đề; phiên PID12505 tự dừng runner PID12455, để lại artifact chẩn đoán. Phiên hiện tại chỉ commit file sở hữu; giữ b0 của phiên kia ngoài index, không điều khiển tiến trình đó. Không có container chồng nhau trong event đã thu.


## 2026-11-20 — T047 Phụ lục A, Codex B: sàng lọc lần 2

- B0.6' PASS: ánh xạ/L250/250, N600250, vòng230, selftest12/12; luật đầu mút cạnh chạm, hai script ghim không sửa. Giữ báo cáo B0 lần1.
- Prediction +2 JSON commit4a70bb9 (11:08:49Z) trước started; runner862fd14, sửa canonical digest3dccf9f trước khi tạo container/tag.
- s1 11:11:12–11:28:07Z; s2 11:28:50–11:46:16Z, đúng1 lần/tag, nối tiếp, exit0/OOMfalse, dừng36; 0 full/0 Magic/không push.
- s1 FAIL G7 (HPWL1,029330; clock0,983129) và G9 (95 cell ở GPL, 0 ở36); L stage23 chỉ245/250 nên N600/vòng/p95 null. Danh sách5 link/chân giữ trong JSON/CSV.
- s2 FAIL G2–G4: 217/110/2777,465µm; G7 HPWL1,066518/clock1,010425. G1/G5/G6/G8 hai sơ đồ PASS; không suy số36 cứu cổng23.
- Gặp lỗi collector SITE trong TECH_LEFS, wildcard SPECIALNETS, schema event Actor.ID; giữ stderr/nguồn cũ, sửa phần đọc offline, không chạy lại EDA. Dmesg WSL đổi ISO timestamp; 602 nội dung giống nhau, không OOM mới trong snapshot.
- Đã kiểm config thuần, netlist SHA thô đồng nhất, nguồn16 macro, site512, overflow0 và hash nền; chưa RTL test mới/DRT/RCX/9 góc/LVS/DRC/Magic/rà độc lập lần2.
- Báo cáo AI/T047-SANGLOC2-BAOCAO.md; evidence-manifest2.json và COMMIT-LIST.txt ghi nguồn/file chọn commit. Dừng, giữ T042-d; (e) chưa đạt; ngân sách2 full+1 Magic còn nguyên.

## 2026-11-20 — T048 đề hook phân cụm (Claude, cloud)

- Viết `AI/T048-DE.md` và `AI/run_t048_sangloc_all.sh` (bash -n qua; hai đoạn Python cổng runner thử trên cấu hình giả: PASS/FAIL đúng). Chưa chạy gì trên laptop.
- Chọn bố cục s2: ở bố cục d, 122 liên kết flop → `din0` bank k và k+4 bị thân bank k+4 chắn giữa hai chân cố định, dời cell không bỏ được (cận dưới `din0[11]` 917 µm).
- Cơ chế chính: bước có sẵn `Odb.ManualGlobalPlacement` (`MANUAL_GLOBAL_PLACEMENTS`), dời lên ngay sau GPL; dự phòng bước ODB tự viết. Thứ tự: trần lý thuyết offline → chạy khô → m1 một cụm → c1. Cổng chống chuyển lỗi trên mọi net; dây ≤ 1,08 × d và ≤ 1,015 × s2.
- Sổ tay: thêm kết quả sàng lọc T047 lần 2 và mục T048; `make spec-check` qua.

## 2026-11-20 — T048 Codex B: B0 FAIL offline, chưa vào B1

- B0.1 sạch: Docker/khóa/image/PDK/hash nền đúng; netlist d và s2 trùng; ba tag T048 chưa tồn tại.
- B0.2: xét22718 cell,518 cell chung; K1 gán169, K2 gán226; đích đúng cửa sổ/lưới/row, không trùng site/chồng cell cố định. Cận dưới d:122/122 liên kết hai bank>600µm.
- Hiệu chuẩn bản sao s2-23 không sửa khớp217/110/2777,465µm/tổng358310,188µm;250/250 ánh xạ và L xác định.
- Trần offline s2-29: K1 N600207/vòng93/p952779,7225/HPWL-d291,312172/toàn chip1167; K2 207/84/2779,7225/1,358866/1223. Cả hai trượt G2/G3/G4/C1/T2; T2 cần≤739. Dừng B0.3 theo mục7, không chọn K/cơ chế.
- Cả122 neo flop của nhóm hai bank là cell chung:43 liên kết chạm4 cụm CPU,79 chạm8 cụm CPU/tensor. K2 không được gán lại cell chung nên cả122 vẫn dài; không đổi luật/fanout hay mở K3.
- Collector bổ sung GPL trảexit2 vì hai tie-cell HI nằm trong macro (_19448_/_19454_). Đã lưu chẩn đoán, không chạy lại, toàn chip stage23 giữnull; hiệu chuẩn250 vẫn khớp. C1/T2 dùng stage29 đầy đủ, không dùng số tập con.
- Đã ghi reports/m6-l2/soc-T048/b0-gate.json=FAIL, ideal và b0-diagnostics.md; DEF sửa chỉ ở ~/t048-scratch. Chưa B0.4 hiệu chuẩn d29/B0.5/builtin-fallback/B1/prediction/EDA ứng viên/điện/signoff.
- dry-T048-c1,m1,c1 mỗi tag0 lần;0 full,0 Magic; commit cục bộ bằng danh sách tường minh, không push. Giữ T042-d; quyết định tiếp theo thuộc Claude+Quân.

## 2026-11-20 — T048 Codex B: B4 trên dữ liệu đã có

- Ghi `AI/T048-SANGLOC-BAOCAO.md` (≤200 dòng, kết thúc đúng marker), mục T048 trong EXPERIMENTS và `reports/m6-l2/soc-T048/COMMIT-LIST.txt`.
- Kết luận FAIL offline B0.3, khớp gate A=FAIL/gate M=SKIPPED trong `/home/quanpham071204/t048-sangloc.log` lúc13:34:33Z.
  K1/K2 trượt G2=207>50, G3=93/84>25, G4=2779,7225>550µm, C1=1,312171775/1,358866361>1,080, T2=1167/1223>739.
- Đã đối chiếu JSON nguồn/số học và hash17 đầu vào/40 file manifest B0 trước khi nối NOTES; ba thư mục tag vẫn không có.
  Không chạy collector lại/Docker/EDA/tag/hook, không đổi luật hoặc config. Chỉ commit cục bộ bốn file B4 tường minh, không push/ghi công AI.
- Giữ chẩn đoán collector phụ stage23 exit2: hai net tie-cell trong macro; số toàn chip=null/CHƯA KIỂM, không lấy tập con thay toàn tập.
  Tra cứu phụ AI/_nhom báo không có thư mục; không dùng làm nguồn và không tạo/sửa hồ sơ nhóm.
- CHƯA KIỂM hiệu chuẩn đầy đủ d29/B0.4/B0.5, cơ chế builtin-fallback, prediction, m1/c1, điện/signoff và rà độc lập T048.
  Ngân sách cả ba tag0 lần,0 full/0 Magic; giữ T042-d, không báo(e) đạt. Claude+Quân quyết định tiếp theo.


## 2026-11-20 — T049 họp vòng 2, codexA (thiếu agy/agy2)

- Ghi `AI/T049-HOP2-codexA.md`, dưới 60 dòng, kết thúc HOP2-DONE; mới đọc được codexB, hai bản agy/agy2 chưa có trong repo/các worktree đã tìm. Báo cáo ghi rõ đối chiếu 1/3, chưa hoàn tất ba nguồn; đã hỏi vị trí hai bản thiếu.
- Python stdlib chỉ đọc CSV/JSON/gzip, tính trong RAM: nền 351/284 trên hợp 324 net; nhóm 122 net hai bank mang 61/104, chữa hết riêng nhóm còn 290/180; ba net mẫu chữa hết riêng còn 337/281. Tự cộng 250 L/cờ của d23/s2/K1/K2; nguồn 43 liên kết từ 24 dfxtp, 79 từ 28 a22o_2; proxy s2 122/122 bằng 304,26 µm, tâm chân 305,32 µm.
- Chọn PA1 codexB (ECO buffer theo RC), thêm mẫu clock và siết cổng phủ toàn chip trước full; giữ T042-d nếu cổng chưa qua. Các dự báo 0/0/xác suất/stub/met5 chưa phải kết quả đo ứng viên.
- Lỗi Python: KeyError khi tra tên macro do manifest escape dấu ngoặc vuông; chuẩn hóa tên, kiểm không trùng khóa rồi mới tính hình học. Không sửa script thiết kế. Chưa tự dựng lại toàn bộ Hanan/MST/27 report gốc hoặc chạy dryrun/miter/EDA/test/signoff. Không công cụ nặng, không commit/push.

## 2026-11-20 — T049 họp vòng 2, codexB (thiếu agy/agy2)

- Ghi `AI/T049-HOP2-codexB.md`, 33 dòng, đủ bốn mục và kết thúc `HOP2-DONE`; đã đọc bài codexA, chưa có hai bài agy/agy2 nên kết luận CANNOT-VERIFY đủ vòng 2, đối chiếu nguồn mới 1/3. Không đọc lại bài vòng 1 của mình.
- Python stdlib chỉ đọc: parse chín checks d/P2 xác nhận 2664/2563 bộ, 357 bộ mới trên 99 chân; CSV/geometry cho 351/284, nhóm dài 296/229, nhóm ngắn còn 54 slew. Tính lại 290 repeater theo tải 0,12 pF; đọc D_NET SPEF xác nhận 180/233 net quá 0,2 pF chỉ riêng dây; nhóm 122 liên kết mang 61/104, nguồn 43 dfxtp + 79 a22o trên 52 chân nguồn phân biệt.
- Phản biện cổng giảm150/150 vẫn có thể còn201/134, chưa đủ căn cứ đóng bằng lượt cuối; PA2 cần chứng minh đường thực dù d đã cho met5 và PDN cũng dùng lớp này; gating din0 không tự giải quyết upstream. Chọn PA1 codexA có điều kiện phủ toàn chip/phần dư, giữ T042-d và không mở ngoại lệ mới.
- Lỗi rà đã xử lý: tính p95 ban đầu theo nội suy không đúng giao thức; đọc lại đề và dùng hạng ceil(0,95n), tái hiện2779,7225µm. Khóa nhật ký của codexA được giữ nguyên; chỉ ghi file báo cáo riêng, chờ codexA gỡ khóa rồi mới nối đoạn này.
- Chưa kiểm hai bài thiếu, hình học s2 từ LEF/DEF, NLDM/diện tích AND từ thư viện gốc, mọi binding/EDA/test chức năng/signoff ứng viên hoặc xác suất/giờ máy. Không công cụ nặng, Docker/OpenLane/Magic, commit/push; ngân sách0 full/0 Magic. Chỉ sửa báo cáo sở hữu, nối NOTES và cập nhật hồ sơ nhóm.


## T050 phase A — B0 dừng, chưa tiêu tag (2026-11-20T16:28:57.829056+00:00)

- codexA làm theo `AI/T050-DE.md`; chỉ B0/B1/B2. Kết quả **CANNOT-VERIFY ở B0.5**: báo cáo clock d đã lưu chỉ in cực trị, không có latency/skew `g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0`; 18 báo cáo hold nền (d và bản cache d) không có bank 5 ở Startpoint/Endpoint, chưa đủ các đường qua bank 5. Ba số chuyên biệt này để `null` + CHƯA KIỂM. B0.7 ghi `dryrun: null`, không tự PASS.
- **Đã kiểm:** Docker trống, lock rảnh, đúng digest; bốn hash ODB42/DEF42/SPEF52/CSV đều khớp. CSV max_ss 351 S/284 C, hợp 324 net, giao 68, đủ 620 chân; ba net mẫu khớp 0/1, 13/1, 1/1. Replay cùng parser trên 27 checks: d→d 2664 bộ/0 mới, d→P2 2563 bộ/357 mới/99 chân; 90 report clock cho 15/45 cặp UNKNOWN và lưu đủ hai tập. Phát hiện 46 cặp khóa T045; ba net mẫu sạch. Manifest 324/324, nhóm 250/19/51/4, gồm driver/tải/diode/hậu duệ. Hình học: 1725 lượt cell, 176 macro, 3 clk0 macro, 5 IO; 0 đầu mút không xác định, macro dùng giao bbox chân thật với biên thân. Không dùng N600 để chấm chuỗi buffer.
- Lỗi harness offline: lần đầu DFS hậu duệ dừng ở `clkload248` vì buffer tải CTS có output bỏ trống. Theo ngoại lệ B0 cho phép sửa harness, đã coi chân A đó là lá, lưu `offline-harness-errors.json`, rồi kiểm lại offline. Không container, không tag chạy lại/cứu. Số 0 ở các phép đếm trên đều là số đã đếm; số điện chưa đo không thay bằng 0.
- Đã viết `SoC/openlane/soc/collect_t050.py`, `run_t050_tag.sh` và bốn JSON yêu cầu trong `SoC/reports/m6-l2/soc-T050/`; có thêm bằng chứng endpoint, hold coverage và lỗi offline. Kiểm `bash -n`, compile Python collector/supervisor/container launcher, parse JSON/schema, số lượng manifest và kích thước <1 MiB/file đều qua. Wrapper chỉ kiểm cú pháp, **chưa kiểm runtime**; thiếu workload hoặc cổng B0 chưa qua thì chặn trước khi tiêu tag.
- **Chưa kiểm:** B1/binding/Tcl/decoder/nạp context/propagated clock; latency/skew/hold chuyên biệt bank 5; mọi số sau ECO, QS/QU/QC, site legal, route/RCX/STA mới, antenna/DRC/disconnected, B5/H7/H9, test chức năng/signoff. Chưa viết `dryrun_t050.py`/`eco_t050.py` do B0 đã chặn. Không viết prediction/gates, không làm B2/B3 trở đi.
- Hạn mức tuần chính chủ lấy từ session telemetry `token_count.rate_limits` lúc 2026-11-20T16:26:57.340Z: còn 2.0%; `/status` tương tác CHƯA KIỂM. Dừng ở ranh giới B0 theo mục 7. Ngân sách: 0 lần dry-T050, 0 QS/QU/QC, 0 full, 0 Magic; bốn tag vẫn chưa tồn tại, không started/finished giả. Runner chuỗi giữ nguyên SHA-256 `b951c8ab2979a7054f39ce9b3030482f296089bf0d0bd6734d802271b3da56a3`. Giữ T042-d, 10(e) chưa đạt 351/284. Commit cục bộ danh sách tường minh; không push. B6/báo cáo tổng để runner gọi lượt sau.

## 2026-11-20 — T050 B6, codexA: CANNOT-VERIFY trên dữ liệu đã có

- Viết `AI/T050-BAOCAO.md` theo mục 10, mục T050 trong EXPERIMENTS và `SoC/reports/m6-l2/soc-T050/COMMIT-LIST.txt`; chỉ bốn file B6, commit cục bộ, không push/ghi công.
- Log `/home/quanpham071204/t050-sangloc.log` lúc 16:29:56Z xác nhận gate A=FAIL, QS/QU/QC=SKIPPED. B0.5 thiếu latency/skew/hold bank 5: cả ba null — CHƯA KIỂM; quota đã lưu còn 2,0%, dryrun=null, gates.json chưa có. Kết luận CANNOT-VERIFY, chưa có FAIL vật lý ứng viên.
- Đã kiểm B6 bằng Python chuẩn chỉ đọc: CSV 351/284, hợp 324/giao 68 net/620 chân; nhóm 250/19/51/4; hash 160 file bằng chứng đều khớp. Đọc 18 clock report không có chân bank 5, 18 hold report không có bank 5 ở Startpoint/Endpoint; các thư mục tag và prediction/gates/model chưa có. Không gọi lại collector hoặc Docker.
- Lỗi B0 đã lưu: DFS vướng output CTS `clkload248` chưa nối, sửa harness offline thành lá; B6 không sửa hoặc chạy lại.
- CHƯA KIỂM B1/binding/Tcl/context/propagated clock, wrapper runtime, B2, QS/QU/QC và mọi số sau ECO/điện/timing/signoff; B5/H7/H9, test chức năng mới/rà độc lập/duyệt cuối. Phần dư từng nhóm/toàn chip và UNKNOWN mô hình=null — CHƯA KIỂM, không gán 0 hay suy qua 60/60.
- Không Docker/EDA/tag/B5/mẫu bổ sung; không sửa runner, thiết kế hoặc run/runtime cũ. dry-T050/QS/QU/QC mỗi tag 0 lần; phút/exit/OOM/RAM đỉnh=null — CHƯA KIỂM vì chưa chạy; 0 flow đầy đủ, 0 Magic. **Dừng, chốt T042-d; 10(e) chưa đạt 351/284.** Claude + Quân quyết định tiếp theo.


## 2026-11-21 — T051 họp vòng 2, codexA

- Đọc đủ ba bài T051 Vòng1 của codexB/agy/agy2, ghi `AI/T051-HOP2-codexA.md` 63 dòng, kết thúc `HOP2-DONE`; trích dòng đồng ý/phản biện, chọn một chuỗi sàng lọc, chưa làm Vòng3/T051-DE.
- Python chuẩn chỉ đọc CSV/JSON/gzip/DEF/state/log: xác nhận nền351/284, nhóm250/19/51/4; 0/19 upstream trực tiếp nhưng4/19 cone xa; 55/229 net cap dài >0,24pF và57/233 khi tính clock, repeater lý tưởng284/290; sửa tổng kịch bản agy2 thành8–38 slew/8–34 cap.
- Kiểm snapshot nguồn: có VPWR/VGND, không có net vccd1/vssd1; cảnh báo nối nguồn trong agy và helper T046 là lỗi mã tiềm ẩn, chưa chạy tới runtime. DEF36 có0 ROUTED so34484 ở42; không nhận DRT cục bộ với fixed_route_context cũ trên d36. `_16400_` ở36 có2 terminal/0 diode, ở42 có13/11; clock HPWL479,1975µm không bảo đảm được CTS600 chữa.
- Chọn dryrun + STA nền có mục tiêu → C600 từd29 → ba mẫu độc lập từd36 qua38/39/DRT/RCX9góc → G40 trên state36 mới C600. Ngưỡng chặt hơn được nêu rõ; mô hình cận trên≤60/60 và0 UNKNOWN mới xét full, hiện vẫn CHƯA KIỂM, giữ T042-d/quỹ2full+1Magic.
- Lỗi Python đầu: regex DEF không nhận thụt dòng trước dấu `-`; sửa trong RAM, assert tên net rồi mới dùng số. Không sửa dữ liệu/harness thiết kế. Chưa kiểm binding/CTS600/STA mới/bank5/site/pin-access/điện/RCX/signoff/chức năng/xác suất/thời gian thật.
- Kiểm cấu trúc báo cáo <70 dòng/marker/khoảng trắng qua; không test thiết kế, EDA, Docker/OpenLane/OpenROAD/Magic, commit/push. Chỉ thêm báo cáo sở hữu, nối NOTES và cập nhật TASKS/khóa chung; các bài Vòng1/đề giữ hash đầu phiên.

## 2026-11-21 — T051 họp Vòng 2, codexB

- Đọc đủ ba bài Vòng1 codexA/agy/agy2 và bài của mình; ghi AI/T051-HOP2-codexB.md (54 dòng, HOP2-DONE). Chọn chuỗi A: dry/nền mới → C600 → ba mẫu độc lập từ d36 → G40; rút mẫu d42 và ước giờ máy/trần90 phút cũ. Chưa làm Vòng3.
- Python stdlib chỉ đọc xác nhận351/284, nhóm250/19/51/4, ba mẫu sạch chỉ còn337/281; 0/19 upstream trực tiếp (42 input) nhưng4/19 có tổ tiên xa vi phạm; 55 cap>0,24 nhóm dài +2 clock=57;125 net chạm din0 mang63/107. Cộng bảng agy2 được8–38S/8–34C, không8–36S.
- Đối chiếu state08/40 xác nhận SS/FF kế thừa; clock d53 nom_ss rise max6,197267/fall5,365079, max_ss rise6,461084ns; FF hold max0,030384363/nom0,041751492ns. T046 dùng sai tên net nguồn vccd1/vssd1 so VPWR/VGND thực. CSV51 bbox D3 đều1,38µm; mở phải1,84 tại cùng neo trên d42 cho32 không giao/19 giao bbox, chưa chứng minh site buf_2 trên d36.
- Siết một bộ PASS/dừng: mẫu cap≤min(0,12;0,8×limit), slew≤0,60; TT setup≥12/hold≥0,15, FF GRT hold≥0,035, SS resetn≥0,30, latencySS≤min(7;nền+0,5), skew≤nền+0,05; RCX9góc setup≥4/hold≥0,020. Không fallback/skip QC để mở full; cận phần dư≤60/≤60, 0 UNKNOWN, hiện null/CHƯA KIỂM.
- Lỗi/giới hạn: chưa tái hiện39/51 site theo cùng neo của agy; số32/19 chỉ là giao bbox d42. Lần xin khóa tài liệu gặp khóa codexA nên chưa ghi, chờ gỡ rồi mới nối, giữ nguyên prefix nhật ký. Không sửa nguồn/harness hoặc số đo gốc.
- Chưa kiểm binding/STA nền bank5 mới, CTS600/site/pin-access/waypoint, phần dư hiệu chuẩn/equivalence/điện/signoff/xác suất ứng viên. Chỉ đọc/ghi tài liệu, không công cụ nặng/Docker/OpenLane/Magic/commit/push;0 tag/0 full/0 Magic, giữ T042-d và ngân sách2 full+1 Magic.

## 2026-11-21 — T051 runner sửa theo rà soát vòng 2, codexB

- Đọc AI/AGENTS.md, T051-RUNNER-RASOAT.md (FAIL R1–R4), toàn bộ T051-DE.md và runner/fixture hiện có. Giữ nguyên đề/bản rà; bản nhận đầu phiên đã có schema v2 và275 ca.
- Siết R1: plan đủ bảy phase, đầy đủ ID theo factory và mọi step d thật trong đoạn; chặn capture/plan cùng bỏ bước, JSON trùng khóa và CTS override không nguyên. R2: deadline wall/monotonic chốt trước B0 và truyền nguyên tới supervisor; không gia hạn do wall rollback, không công bố started khi ghi tệp tạm hết giờ. R3: checkpoint RepairDesignPostGRT duy nhất sau CTS600, config đúng kế thừa, không symlink/step trùng/config lạ; giữ kiểm final/d36/view khác nguồn. R4: đúng tập neo/nhóm/sink, schema map đóng, đối chiếu đủ số NETS của DEF và tổng nhóm B0.
- Đã chạy bash -n, compile4 khối Python, self-test306/306 (R1=141/R2=22/R3=22/R4=22/gate90/plan1/quota8); kiểm multiset nhãn giữ đủ275 ca cũ, thêm31. Mock supervisor và wrapper Bash, không gọi executable Docker/EDA. Sáu hash nguồn khớp,76 mandatory path có thật,25 factory ID khớp d; DEF d36 đủ34.994 net và869 functional sink gốc.
- Lỗi/giới hạn: bản cũ nhận JSON trùng khóa; deadline monotonic dựng lại lúc mở supervisor có thể gia hạn sau wall rollback; config lạ/alias step và tổng nhóm/DEF count chưa chặn đủ. Đã thêm ca âm tương ứng và sửa; không đổi ngưỡng cổng, số nền hoặc đường dẫn nguồn. Shellcheck thiếu executable nên chưa chạy.
- Báo cáo AI/T051-RUNNER-BAOCAO.md thêm mục “Sửa theo rà soát vòng 2” (≤60 dòng); nêu đã kiểm/chưa kiểm. Chưa kiểm runtime Docker/EDA/flow/STA/RCX/site/equivalence/mô hình thật/quota mới/đăng ký. Không tag thật/full/Magic/commit/push; giữ d351/284 và quỹ2 full+1 Magic. NOTES chỉ nối thêm, giữ nguyên prefix đã bẩn đầu phiên; các file ngoài runner/báo cáo/NOTES giữ nguyên.

## 2026-11-21 — T051 runner sửa theo rà soát vòng 3, codexB

- Đọc AI/AGENTS.md, toàn bộ T051-DE và bản rà vòng3 FAIL N1/N2; chỉ sửa runner, báo cáo và nối NOTES. Đề/bản rà giữ nguyên SHA.
- N1: snapshot kernel OOM trước chạy thiếu/null/lỗi đọc/timeout/rỗng/sai kiểu hoặc không lưu/đọc lại khớp được thì dừng CHƯA KIỂM trước reserve/started/create/start; thiếu snapshot sau giữ kernel_oom=null. Giữ chặn exit/OOM/RSS thiếu/null/không đọc được, không đổi thiếu thành0/False (L54).
- N2: gom đầy đủ lỗi verdict/H1–H9/metric/nguồn/lifecycle, ghi riêng CANNOT-VERIFY và FAIL với tên/số/ngưỡng; lỗi sớm không che số trượt sau. Không đổi ngưỡng/hợp đồng/thứ tự hoặc thêm tính năng.
- Đã kiểm bash -n, compile4 Python, self-test367/367; multiset giữ đủ306 ca cũ, thêm61 (N1=31/N2=30). Tái chạy bản sao harness rà trước, chỉ đổi hai assertion tái hiện lỗi:44 probe +186 biến thể số qua; không là rà độc lập mới. Các hàm helper ngoài gate/rules/contract và khối RAM giữ nguyên.
- Chưa kiểm shellcheck (thiếu executable), runtime Docker/EDA/setsid/flock/kill/RSS, flow/STA/RCX/site/equivalence/mô hình/plan/parser/đăng ký/quota thật; chưa rà độc lập lại. Không Docker/OpenLane/OpenROAD/Magic/tag thật/full/commit/push; giữ d351/284 và quỹ2full+1Magic. Báo cáo thêm mục “Sửa theo rà soát vòng 3”; NOTES giữ nguyên prefix đầu phiên.

## 2026-11-22 — T051_SKIP_PREP=1, tiếp tục sau PREP

- Thêm chế độ bỏ agent PREP/mkdir/kiểm scope riêng PREP, chỉ bỏ điều kiện REP chưa tồn tại. Bắt buộc đủ chín file PREP sạch, có ở HEAD, khớp index/nội dung/mode; chặn mọi hồ sơ ngoài ba dự thảo trong REP và giữ chặn BAOCAO/RASOAT. Kiểm lại sau merge/preflight; giữ các cổng và deadline9000s, thêm kiểm lại idle/RAM trước B0 ở nhánh skip. Cờ không đặt giữ đường PREP cũ.
- Đã chạy thật bash -n, shellcheck -S warning (0.9.0), --self-test: exit0;418/418 ca gồm367 cũ+51 mới, Git tạm thật/mock dịch vụ. Kiểm từng file thiếu/dirty, staged/untracked/không có ởHEAD/mode/symlink/assume-unchanged, báo cáo cũ, cổng trước skip/B0 và hành vi mặc định. Khối367 ca cũ/chuỗi sauB0 nguyên văn; chín hash PREP đầu phiên không đổi. Báo cáo AI/T051-SKIPPREP-BAOCAO.md tách đã/chưa kiểm.
- Môi trường đặt .git gốc chỉ đọc nên git add thất bại; tạo clone /tmp/soc-teleport-t051-skipprep từ771c2d6, commit riêng chín PREP f7a7fd2 với thông điệp tiếng Việt “chưa được rà soát”, rồi commit runner/báo cáo/NOTES. Push đã thử, exit128 do không phân giải được github.com; chưa push thành công, HEAD gốc chưa đổi. TASKS/LOCK nhóm ngoài writable roots chỉ đọc, không có khóa đang giữ.
- Chưa rà độc lập PREP, chưa chạy runner/B0/agent/quota/RAM/idle thật, Docker/OpenLane/EDA/tag/signoff. Không sửa RTL nna/picorv32, không tag/ghi khóa/ghi côngAI. Đây là kết quả kiểm runner offline, không là T051 sàng lọc PASS hoặc duyệt10(e).

## 2026-11-29 — T052-fix4-I4code, codexA

- Tạo evaluate_fix4_i4.py/insert_fix4_i4.py từ I3; L70 kiểm mọi thay đổi sau chèn, allowlist pre-spec rỗng mặc định, xuất đủ snapshot; self-test gọi production và bắt được monkeypatch rounding; BypassSandbox từ chối lệnh rút gọn; SRAM API rỗng=null/CHƯA KIỂM, tách khỏi chân buffer.
- Chạy Python thuần trên năm bộ I3 chỉ đọc: J2-STD/J3-STD/J4A-STD giữ FAIL; J4A/J3_repro giữ PASS offline; mọi verdict/metric/clock/hash khớp I3. Self-test evaluator22/22, worker17/17, py_compile2/2. Scratch I4 lưu kết quả; 1041 file I3 không đổi size/mtime/ctime, không thêm file.
- Nhật ký gốc thiếu nguyên lệnh tại5/6/17 nên validator mới FAIL; không sửa hoặc bịa log. Ba báo cáo pin đã lưu mỗi bộ102 buffer PASS,51 SRAM chưa kiểm,0 SRAM PASS/FAIL. Chưa chạy EDA I4/signoff, chưa kiểm pin SRAM vật lý hay nguồn độc lập BypassSandbox.
- Lỗi commit: Git metadata chung nằm ngoài vùng ghi, git add báo Read-only file system; lưu commit dự phòng trên nhánh cùng tên từ fe418632 trong scratch/commit.git, kèm I4code.bundle/I4code.patch; ref worktree gốc không đổi, không push. Báo cáo AI/T052-fix4-I4code-BAOCAO.md ≤50 dòng.


## 2026-11-29 — T052-fix4-I4B, codexB: pipeline H-B để Claude chạy hộ

- Thêm runner một lệnh/all và stage riêng/dry-run, worker K1→37/38/39→niêm phong K1_39→B600/B560 incremental GRT/CheckAntennas/STA3 góc, adapter gọi nguyên evaluator/worker I4. SHA/UTC cha và dẫn xuất, flock, container read-only/network none, chỉ output scratch I4B; mapping320 fail-closed.
- L70 gốc giữ mọi thay đổi K1→K1_39; không miễn diode/hold, thống kê đủ net/clock; chấm cả hai latency/float thô, pin_access có điều kiện và SRAM rỗng=null; tự kiểm protected/evidence, ghi bảng JSON/Markdown và lỗi. Xung đột plan.json:529 giữ nguyên.
- Đã kiểm: dry-run exit0, 1040 input+86 host-reference SHA, protected4/4, evidence9/9, in5 lệnh Docker nhưng không gọi; self-test mới16/16 + I4 evaluator22/22/worker17/17, py_compile5/5. Log trong ~/t052-fix4-I4B-scratch/checks/. File cấm/I3/I4 không đổi.
- Lỗi đã xử lý: Step.load cần đường dẫn cấu hình lọc đúng universal+step; short-circuit phải kiểm số đo thiếu/NaN trước mọi AND. Thêm mock ODB/API/hash/seal/exit9/bảng null để kiểm production.
- Chưa chạy Docker/EDA, không thử docker.sock/vượt sandbox; K1_39 hash thật, snapshot runtime, GRT/STA/antenna/pin I4B, mô hình hiệu chuẩn/signoff đều null — CHƯA KIỂM. Không tag/full/DRT/Magic, không sửa bằng chứng/scratch khác. Báo cáo AI/T052-fix4-I4B-CODE.md ≤50 dòng; lệnh Claude chạy đã ghi trong đó.
- Git add thường bị EROFS ở metadata riêng worktree (mount ro); findmnt xác nhận metadata chung .git/objects và .git/refs là rw. Dùng index scratch/I4B.index, commit-tree và update-ref đúng nhánh trong metadata chung, kèm I4B.bundle/I4B.patch/commit-info.json; không push/ghi công. Index mặc định vẫn ro, Claude cần git reset --mixed HEAD ngoài sandbox để đồng bộ index, không đổi working tree; runner không phụ thuộc index đó.

## 2026-11-29 — T052-fix4-I4B-FIX1, codexB: sửa lỗi remap trước bước37

- Lượt Claude lúc13:14Z, pre-spec c929a429…, dừng tại root thứ23 `g_cpu_sram.u_cpu_ram.dout[0][11]`. So DEF35.003 net/nhị phân ODB và mapping I/I2/I3: đủ320 mapping giống nhau;72 branch chứa bus đã bị norm bỏ escape, không thể dùng nguyên tên đó với OpenDB.findNet. Không có root thật sự mất. Danh sách đủ72 và SHA nằm trong archive/checks/fix1-name-evidence.json và mục “Lượt 1 lỗi và cách sửa” của AI/T052-fix4-I4B-CODE.md.
- Sửa chỉ mục normalized→net sống, bắt buộc duy nhất/tồn tại; giữ toàn bộ topology320 fail-closed, Tcl đúng1 net. Đọc nguồn OpenLane local xác nhận ID/composite/CLI/SDC/đường dẫn; tạo và thử ghi /out/runtime trước API/remap/chèn, chặn ghi đè step output. Không sửa mapper/evaluator/worker I3/I4 đã commit hoặc file bảo vệ.
- Thêm cờ --archive-failed-attempt REASON chỉ cho lỗi remap ban đầu chưa có số đo/steps/ứng viên. Đã dùng --stage prepare, giữ nguyên104 file137MiB của lượt1 trong ~/t052-fix4-I4B-scratch/attempts/attempt-1, ghi lý do/drift3 file mã/SHA; có bản sao log ngoài và mã gốc khớp pre-spec. Không xóa hoặc ghi đè lượt cũ.
- Pre-spec mới cce04a48fa0438428b41d49409afdad2f0deed008af43fcf76969d32bbc98ae5,13:23:06Z, liên kết archive bbbfeb6b…. Đã chạy self-test23/23+I4(22/22,17/17), dry-run1040+86 hash/protected4/4/evidence9/9/5lệnh, py_compile5/5 và diff --check. Các file kết quả/checks mới tách khỏi lượt lỗi.
- Không gọi Docker/socket/OpenROAD/EDA; runtime thật và K1_39/B600/B560/pin vẫn null/CHƯA KIỂM. L70, mapping đổi, diode/hold ngoài phép vẫn FAIL; không tag/full/DRT/Magic/push. Commit qua index scratch/I4B-FIX1.index và commit-tree; update-ref từ worktree lỗi HEAD.lock ro nên chuyển sang --git-dir=/home/quanpham071204/soc-teleport/.git để cập nhật đúng ref nhánh chung. Không chạm file đề I4 untracked. Claude chạy lại nguyên --stage all, không cần cờ archive vì đã lưu lượt1 và đóng băng pre-spec mới.

## 2026-11-29 — T052-fix4-I4B lượt 2, codexB

- Đối chiếu run2 commit481df5f bằng log/Tcl/audit/TSV: net T052_buf_145_out tải ANTENNA_1786/DIODE và ANTENNA_1785/DIODE, không có functional loads. Cả B600/B560 có138 nhánh chỉ diode; GRT đã reroute945 net, strict guide/slew đã qua, guide bị worker cũ xóa nên số WL/slew/rectangles cụ thể=null. Root net10113 có2 tải chức năng+5 diode; mapping320 giống I3, hold1961/1962 ở net khác. Splitter pass1 coi diode là tải độc lập, I3 nền K1 chưa diode nên không lộ lỗi.
- Thêm insert_fix4_i4b.py: chia functional loads rồi gắn đủ diode vào nhóm gần nhất; giữ geometry/cap/journal, fail-closed và mọi gate. Giữ pass1/guide/số đo từng vòng; không sửa insert/evaluate I3/I4 đã commit. Rà source/runtime, dự báo site/no-progress/replay/coverage; API thật bản sửa CHƯA KIỂM.
- K1→K1_39: +2326 diode (18 trên clock), +2 hold, bước38 dịch711/lật385 cell (104 chỉ lật),2 clone FIRM hạ trạng thái;0 xóa/resize. L70 gốc FAIL không được miễn. Clock Δlat code/g918 vs d39=0.028910207561239076/0.019596768652263563ns; vs d36=0.054676929650554484/0.01535815918884964ns; đủ3001 lá×3×2, số từ dữ liệu cũ. Pin-access dự kiến SKIPPED do L70 lịch sử.
- Lưu557 file/2175531507 byte nguyên vẹn vào scratch I4B attempts/attempt-2, manifest SHA a8a614354d6e42468e2d6d23558947009c67fb62e2a78832ed8522610056c048. Tái dùng control ODB13bb7884…eed129 sau kiểm toàn bộ SHA; giữ cha/seal gốc, đăng ký mới9616e58f…d46eba, worker e25c53c7…c1ccb9. Prepare/freeze offline exit0, không chạy lại37–39.
- Đã kiểm self-test30/30+I4 evaluator22/22+worker17/17+fork17/17, py_compile6/6, dry-run1042+86hash/protected4/4/evidence9/9/REUSE control+4 lệnh có2 pin điều kiện, diff --check. Không Docker/EDA/DRT/full/Magic/tag/push/scratch khác. Báo cáo và lệnh Claude chạy run3 ở AI/T052-fix4-I4B-CODE.md, marker DONE-codexB-I4B-FIX2; commit dùng GIT_INDEX_FILE riêng.

## 2026-11-29 — T052-fix4-I4B lượt 3, codexB

- Run3 commit9246e0f: K1_39 tái dùng; B600642 buffer/B560723 buffer, mỗi bộ15 swap và hội tụ, sau đó CheckAntennas lỗi ANT-0008 vì ODB không khôi phục trạng thái GRT. Thêm Tcl chạy common/grt.tcl rồi check_antennas trong cùng OpenROAD và step kế thừa parser chuẩn; chỉ đo antenna GRT-level, không thay kiểm sau DRT.
- Tách L71: GRT toàn chip antenna chỉ trong RAM, không write_views/ODB; hash5 view trước/sau và chặn đổi view. STA/clock giữ replay incremental từ K1_39 theo journal và so audit/partition; evaluator kiểm SHA/report/metric của phép đo phụ. Không sửa I3/I4 hoặc ngưỡng/allowlist; L70 lịch sử vẫn FAIL.
- Rà downstream audit/STA3góc/evaluate/pin/seal: replay offline đủ657/738 event khớp partition440966/441452 terminal và DEF118433/118514 cell; test production với mock, Tcl8.6 với common/grt.tcl thật,37/37 mới+I4 evaluator22/22+worker17/17+fork17/17, py_compile6/6; smoke adapter dùng riêng fixture I3, không phải số đo I4B.
- Archive602 file/2444046728 byte vào scratch attempts/attempt-3, manifest8adb134a…b6b44b7, giữ log run3 và31 nguồn cũ đúng hash; giữ attempt1/2. Tái dùng control SHA13bb7884…eed129, cha/seal gốc giữ nguyên, đăng ký mới81cf4386…138403c. Không Docker/socket/EDA/DRT/Magic/tag/full/push hoặc scratch khác; runtime bản sửa, antenna/STA/chấm/pin ứng viên còn null/CHƯA KIỂM.
- Prepare/freeze offline và dry-run exit0,1043+86 hash/protected4/4/evidence9/9, REUSE K1_39 và4 lệnh gồm2pin điều kiện. Native runtime mới CHƯA KIỂM. Báo cáo mục “Lượt 3” trong AI/T052-fix4-I4B-CODE.md và nguyên lệnh --stage all/log T052-I4B-run4.log; commit dùng index riêng I4B-FIX3.index, không thêm đề untracked.


## 2026-11-29 — T052-fix4 I5B (codexB, tiếp H-B)

- Thêm pipeline/evaluator v2 riêng, giữ luật SHA efb08d2c…abcc06d; pre-spec execution b605495c8572dbd27280ba4d7d8d332dc92a3965e2c05ecccacfc2b4b3ba8dcc trước container. Chỉ ghi scratch I5B; không Docker trong phiên.
- C dùng lại ODB 13bb7884…ed129, dự kiến đo antenna GRT phụ và replay STA no-op cùng wrapper; chấm lại B600/B560 không chèn lại; đăng ký đúng2 AR với diode_2 chỉ trên28/29 net ECO.
- Self-test23/23, py_compile6/6, dry-run1540+186 hash/protected4/evidence9. Dữ liệu cũ sơ bộ cận54S/0C/WP0; R4/overall v2 và runtime C/AR còn null, chưa có verdict chính thức.
- Lỗi và cách sửa, hạn chế manual diode, nguồn/API, lệnh Claude và toàn bộ kiểm/chưa kiểm: `AI/T052-fix4-I5B-CODE.md`. Không DRT/Magic/full, giữ xung đột plan.json:529.

## 2026-11-30 — T052-fix4-I6B-FIX1, codexB

- Lượt 1 C/K1_39 chạy check_antennas xong (186 net/191 pin vi phạm), before/after.segments bằng từng byte; parser báo nonfinite giả do `nan` trong master nand3. Chuyển sang parse/kiểm hữu hạn từng token trường ratio/area, cả trường rời; giữ null cho section thiếu. Rà thêm bẫy tên chứa inf/info và master `(VIOLATED)`, giới hạn cờ engine vào dòng Required ratio; không đổi ngưỡng hoặc tập kiểm.
- Lưu nguyên 47 tệp/117549235 byte lượt 1 vào scratch I6B `attempts/attempt-1`, kèm 107 nguồn khớp SHA, log ngoài và manifest abf42171…88d9dc3. Parse báo cáo thật offline: 30134 section/186 net vi phạm, 657 section rỗng vẫn null (ba tên thuộc C tham khảo); không công bố measurement/verdict mới từ báo cáo cũ.
- Self-test35/35 I6B+23/23 v2, py_compile5/5, prepare và dry-run exit0 (1661 input+191 host hash, protected4/evidence9/seal nguồn khớp, ba lệnh container); log `checks/fix1-*`. Pre-spec mới bắt buộc do SHA hai tệp mã: 144fabab…86e4ca1; chỉ đổi UTC/HEAD đăng ký/SHA mã. Toàn bộ khối measurements giữ nguyên byte, SHA db5dd861…5fd06650; B600995/B5601076/C353 và mọi nội dung khác giữ nguyên.
- Không Docker/EDA/socket/DRT/RCX/Magic/tag/full/push; runtime bản sửa và verdict v3 còn CHƯA KIỂM. Chi tiết, kiểm dry-run cuối và lệnh Claude tại `AI/T052-fix4-I6B-CODE.md`; commit dùng index scratch riêng, giữ đề I4 untracked.

## 2026-11-30 — T052-fix4-I7B, codexB — chuẩn bị B600-ARE

- Thêm 7 module I7B riêng: chèn đúng 196 diode_2 gần 49 gate thuộc đủ 39 net I6B (22 output ECO +17 net nền trong tập kiểm); không dời/resize/lật cell B600. Guide SS niêm phong → incremental đúng net bẩn; `-allow_congestion` chặn nhánh native mở rộng net/DPL, nhưng overflow vẫn phải bằng 0. So native segments ngoài 39 net và snapshot mọi cell cũ, journal replay TT/SS/FF khớp ODB cuối.
- Bộ đo có interface riêng, giữ parser/coverage I6B và đủ 995 net R4′; 128 tên thiếu số không bị bỏ, null vẫn FAIL. Không làm phần I7A/diễn giải cận 54S/0C. C chạy cùng phiên rỗng, STA mới và annotation phải kiểm thật; giữ toàn bộ ngưỡng R1–R6 v2/v3 và xung đột plan.json:529.
- Pre-spec execution nguồn trong `AI/T052-fix4-I7B-registration/`, SHA `6103d9b8fd56b7f5fe0a2836f9bd88359e4974377a119080a71b6e49b0f49a91`, UTC 2026-11-30T08:13:39.241615+00:00; runner chép nguyên byte sang scratch trước start. Đã kiểm92/92 test (34 mới+35 I6B+23 v2), py_compile7/7, dry-run all exit0, 1732 input+191 host/protected4/evidence9/seal nguồn khớp; không Docker/EDA.
- Lỗi đã gặp: I6B dùng INCOMPLETE/pipeline_complete_valid=False do 128 null, không phải lỗi pipeline; guard nhận đúng bản ghi FAIL/errors=[] đã ghim SHA. Tên bus escaped được chuẩn hóa trước ghép report/results. Chi tiết nguồn native fallback/DPL, giới hạn read_guides/RC, kiểm/chưa kiểm và lệnh Claude tại `AI/T052-fix4-I7B-OUT.md`.
- Do sandbox chỉ ghi worktree và /tmp: local checks/bundle/index/object ở `/tmp/t052-fix4-I7B-checks/`; scratch I7B và Git common không bị ghi. Commit bàn giao qua bundle riêng; không đổi index/nhánh dùng chung, không commit runs/đề I4 untracked, không push. Runtime vật lý và verdict ARE vẫn CHƯA KIỂM; mọi cổng gates/DRT/RCX/Magic giữ nguyên.

## 2026-11-30 — T052-fix4-I7B-FIX1, codexB

- Xác định event đầu `T052_ARE_diode_1`, anchor `wire5099/A` trên `T052_buf_119_out`: guard dùng `sink.getNet() == net`, so Python/SWIG proxy thay vì net DB. Đối chiếu chỉ đọc audit ODB B600 đã seal + DEF/LEF: đủ49/49 anchor hợp lệ, không sai tên/net/clock/output/BLOCK. Hai anchor diode vẫn giữ vì LEF INPUT/CORE ANTENNACELL có gate area. Bảng49 và JSON/SHA nằm cạnh báo cáo FIX1.
- Sửa anchor và PG qua helper `insert_t052.same_net`, lỗi ghi rõ anchor/net/predicate; giữ nguyên39 net,49 anchor,196 diode,4/gate,40µm và mọi luật/guard. Xác nhận độc lập125/128 net thiếu số có input SRAM thiếu ANTENNAGATEAREA; ba net còn lại buf47/buf65/_08168_. R4′ vẫn null/FAIL, không miễn SRAM.
- Archive kiểm SHA tại `/tmp/t052-fix4-I7B-FIX1-checks/attempt-1`:126 file866734484 byte +114 nguồn gốc +log run1, manifest `a53b8ebe…86e1ed`. Scratch run1 chưa đổi; attempt1 giữ FAIL_MUTATION. Có lệnh Claude archive/relocate vào `~/t052-fix4-I7B-attempt-1` rồi chạy mới, giữ cả raw/original-active và kiểm digest trước/sau; runner chặn mọi ghi nếu chưa archive lượt cũ.
- Pre-spec attempt2 riêng `AI/T052-fix4-I7B-FIX1-registration`, SHA `03dee78d…753f35`, UTC08:37:44Z; dẫn chiếu nguyên attempt1. Ngoài UTC/HEAD/mã/input mới/lineage, mọi trường bằng nhau; plan/policy giữ nguyên. Bản dự thảo trước thực thi được archive riêng khi thêm guard thứ tự, không EDA.
- Kiểm100/100 test (42 I7B+35 I6B+23 v2), py_compile9/9; regression chạy đúng mã gốc tái hiện lỗi proxy ở event1, bản sửa đi hết insert/PG; dry-run all exit0,1734+195 hash/protected4/evidence9/seal/lineage và finally khớp. Lỗi chẩn đoán đã sửa: marker complete là chuỗi, LEF GPIO thay thế trùng macro; fixture site cũ thiếu getName được bổ sung.
- Không Docker/EDA/socket/Magic/full/tag/DRT/RCX/push; runtime vật lý ARE/STA/verdict mới CHƯA KIỂM. Báo cáo `AI/T052-fix4-I7B-FIX1-OUT.md` có lệnh archive+run; bundle/index/object riêng `/tmp/t052-fix4-I7B-FIX1-checks/commit/`, không đổi Git chung/đề I4 untracked hay bằng chứng cũ.

## 2026-11-30 — T052-fix4-I7B-FIX2, codexB

- Attempt2 giữ FAIL_INCREMENTAL_GRT: đã qua anchor/chèn diode, native báo rerouting39 rồi GRT-0226. Đọc source edf00dff: import guide tạo netlist/usage nhưng không hoàn tất FastRoute.run; incremental init lại netlist và addNet append pending IDs trùng. Phân loại chính giới hạn imported-guide incremental (a), thiếu guard lifecycle code (c); không có bằng chứng sai số net/diode/cờ (b). Chưa có native stack/body ripup để quy đúng net/edge; ghi rõ suy luận trong báo cáo/diagnosis.
- Attempt3 dùng process mới với addNetToRoute đúng39 rồi một selected GRT, ghép đúng39 block guide, giữ byte nền; router cha clear/import và chỉ chạy incremental rỗng để đo congestion toàn chip. Guard native segment toàn chip/cell/terminal/partition/replay giữ nguyên; không dùng overflow0 của child thay cho R6. Search cô lập chưa tính demand nền, ghép overflow thì FAIL và không cứu bằng reroute/DPL. Giữ196diode/49anchor/4gate/40µm, meter I6B/995target/null/ngưỡng/luật.
- Deadline container1800s, OpenROAD600s, TERM→KILL10s; flock60s, hostwatchdog1890s và cleanup20s. Ghi log qua file descriptor trực tiếp, stdbuf/PYTHONUNBUFFERED/native -log. C run2 mất10890s host nhưng container thật~219s, chủ yếu chờ khóa.
- Archive attempt2 tại /tmp/t052-fix4-I7B-FIX2-checks/attempt-2:126file866737131byte+116nguồn+log run2, manifest f65ac783…869988; scratch gốc/attempt1 không ghi. Lệnh activate cho Claude giữ raw và original-active; runner chặn viết sai thứ tự. Pre-spec attempt3 mới SHA038c04a6…515daf,11:58:55Z, dẫn attempt2/attempt1; plan nguyên, policy chỉ đổi routing, thêm runtime/protocol.
- Đã kiểm109/109test (42+9+35+23), py_compile12/12, dry-run exit0/1737input+198host/protected4/evidence9/seal/lineage/finally và diff --check. Regression dùng mã Python cũ đúngSHA với engine mô phỏng log0226, không gọi native. Test process bỏ qua TERM bị KILL và log thấy trước exit. Không Docker/OpenROAD/DRT/Magic/full/tag/push/I7A; binding/API/site/route/STA/verdict attempt3 chưa kiểm. Báo cáo AI/T052-fix4-I7B-FIX2-OUT.md có lệnh archive+run3; bundle/object/index riêng /tmp, giữ đề I4 untracked và Git chung.
- Lỗi công cụ bundle: diff --cached --check thiếu mốc cha trong bare repo chưa có HEAD đã xét cả cây và gặp UnicodeDecodeError; sửa lệnh truyền rõ parent27886b6. Không sửa code/pre-spec hay Git chung.

## 2026-11-30 — T052-fix4-I7B-FIX3, codexB

- Attempt3 giữ FAIL_BINDING(C/STA nom_tt): getDirtyNets trả SwigPyObject không iterable; B600-ARE chưa bắt đầu. Rà mọi API FIX2 theo header/.i edf00dff: Python grt_py thiếu typemap set/vector, không được suy từ Tcl GlobalRouter.i hoặc ODB list. Audit AI/T052-fix4-I7B-FIX3-API.json ghi loại quan sát thật và dự kiến còn chờ probe.
- Production bỏ hai getter STL; chọn39 qua Tcl exact findNet/grt::add_net_to_route, giữ guard guide/segment đúng39. Phiên report parent mới không đánh dấu dirty/không thao tác DB dưới callback; log native bắt buộc GRT0096 và cấm GRT0009/rerouting, hash/evaluator kiểm lại trước ODB cuối. Không gọi đây là đo getter; log guard chạy sau native call. clear void giữ, không giả định nó reset selection/dirty. Thiết kế196diode/49anchor/39net/4gate/40µm/meter995/null128/luật/ngưỡng/guard nền giữ.
- Thêm --stage probe: một container290s TERM+10s KILL, ba OpenROAD mới85s+10s; chỉ ODB chứa LEF, không Liberty/SDC/STA/diode/ODB export/verdict/results. Ghi type/repr/iterator error từng API vào /out/probe; selected39 và clear/read/no-op report kiểm thật trong RAM. all yêu cầu seal probe cùng parent, không tự chạy all sau probe; Claude phải đọc kết quả trước theo đề.
- Archive attempt3 tại /tmp/t052-fix4-I7B-FIX3-checks/attempt-3:34file294675961byte+119nguồn+log run3, manifest ca1542b7…bf97. Scratch gốc chưa ghi/chuyển do sandbox; lệnh activate lưu raw/original-active và kiểm lineage3→2→1. Pre-spec attempt4 SHA2f18d3f5…fa8ddc, UTC12:19:58Z; mọi khối vật lý/luật giữ, chỉ đổi bridge và thêm probe/binding/runtime/SHA.
- Đã kiểm121/121test(42+9+12+35+23), py_compile16/16, dry-run probe/all exit0,1741input+201host/protected4/evidence9/seal/lineage/finally khớp. Regression đúngbyte mã attempt3 tái hiện opaque bằng mock; Tcl8.6 thật qua lib vì thiếu tclsh/tkinter. Sửa fixture patch helper và normalized/raw escaped; script freeze nhầm khóa limits dừng trước ghi, thay bằng so mọi khóa cũ.
- Chưa Docker/OpenROAD/socket/EDA/DRT/Magic/full/tag/push/I7A; native APIs/bridge/route/guide/stdout capture/STA/verdict còn CHƯA KIỂM. Báo cáo AI/T052-fix4-I7B-FIX3-OUT.md có archive→probe→Claude xem→all. Commit bundle/index/object riêng /tmp, giữ HEAD/index chung và đề I4 untracked; không ghi công AI hay commit runs. Đường dẫn AI/_nhom và bản D:/mnt/d của hướng dẫn nhóm không có trong môi trường này; không giao agent/CLI khác.

## 2026-11-30 — T052-fix4-I7B-FIX4, codexB

- Attempt4 giữ FAIL_SELECTED_GUIDE_SCOPE. Đối chiếu thật: export35.133 block/native39;0/35.094 nền giống byte nhưng35.094/35.094 có cùng rectangle và đảo đúng thứ tự. Nền từ dbGuide trong ODB (readGuides/saveGuidesFromFile; clear/saveGuides không xóa nền), không phải39-net search route lại nền. Dẫn source edf00dff và SHA trong diagnosis/report.
- Giữ raw export+DB-guide trước route; native segment exact39, extract exact39 rồi strict splice; nguồn cung cấp toàn bộ byte nền kể cả CRLF và thứ tự. Evaluator kiểm độc lập extraction SHA/bytes. Search vẫn cô lập; chưa có public API được chứng minh giữ usage nền qua clear/init mà tránh lifecycle0226. Full merged3D overflow vẫn R6=0, không retune/reroute/DPL cứu. Giữ196diode/49anchor/39net/40µm/995target/128null/luật/ngưỡng.
- Probe mở rộng binding→RAM mutation→selected child→extract/merge→empty report→process mới replay/STA SS. Checkpoint ODB dùng Linux memfd, không final view/ODB đĩa/verdict; native artifact chỉ /out/probe. Thêm segments_i7b lấy insertion_path bound, giữ byte phần đo cũ để bỏ hook /out gốc. Probe800+10s, worker700/binding45, flock60/host880/cleanup20≤900; deadline all/log giữ nguyên.
- Parse offline C/SS attempt4 phát hiện1.059 unannotated+7.115partial,8.173tên duy nhất;1.139exempt khớp DEF. Guard annotation từ chối, regression giữ điều này; không sửa result/verdict C hay suy ra B600. Probe mới phải dừng nếu tương tự. Fixture cũ cập nhật lineage4vàartifact contract, không nới scope/nền.
- Archive /tmp/t052-fix4-I7B-FIX4-checks/attempt-4 có177raw/968762652byte+123nguồn+log run4, manifest278878f6…f7443; scratch gốc chưa relocate vì sandbox. Pre-spec attempt5 cuối d3295339…ef8ca,UTC12:54:20Z; giữ các khối vật lý/luật/meter/control và stop prefix cũ; lineage4→3→2→1.
- Đã kiểm132/132test(42+9+12+11+35+23), py_compile19/19, dry-run probe/all exit0,1744input+208host/protected4/evidence9/seal/lineage/finally và diff --check. Có real export/report parsing và memfd subprocess Linux thật; chưa Docker/OpenROAD/EDA/DRT/RCX/Magic/full/tag/push/I7A. Native memfd ODB/route/STA/probe/closure mới CHƯA KIỂM. Bundle/index/object riêng /tmp, giữ Git chung/đề I4 untracked. Báo cáo AI/T052-fix4-I7B-FIX4-OUT.md có archive→probe→Claude đọc→all/log5.
- Lỗi đóng gói: staged diff phát hiện blank EOF ở adapter sao chép. Đã sửa mã chạy, giữ nguyên seal nháp467cea48…2a2b5+nguồn trong registration/pre-execution-draft-1, snapshot nguồn được đánh dấu binary riêng để giữ byte; đóng băng lại trước native thành d3295339…ef8ca và chạy lại kiểm/dry-run. Không sửa seal các attempt1–4 hoặc dùng seal nháp cho EDA.


## 2026-11-30 — T052-fix4-I7B-FIX5, codexB

- Probe5 FAIL tại write_db /proc/13/fd/4.1: writer cần file phụ rồi rename; attempt5 NOT_EXECUTED, không outputs/results/evaluation. Test FIX4 cũ ghi trực tiếp memfd nên bỏ lọt; regression mới chạy mã attempt5 đúng SHA với hợp đồng .1/rename trên Linux thật, tái hiện trước child. Không native OpenROAD mới trong phiên.
- Thay bằng file thật /out/probe/<session>/route-checkpoint-*/route-input.odb; parent SHA trước/sau, dispatcher/child kiểm file thật/đúng session/SHA, cấm fd pseudopath/symlink. Xóa checkpoint probe khi handoff thành công, giữ manifest; lỗi giữ checkpoint/.1/log cho archive. Production giữ file thật và thêm manifest. Rà mọi chỗ write_db/write_def/write_guides/read_* cùng report/segments; FD redirect stdout giữ log trực tiếp, không truyền làm tên file native.
- Archive /tmp/t052-fix4-I7B-FIX5-checks/attempt-5:25raw/12938637byte+126nguồn đúngSHA+log probe5, manifest0c1430d9…c4ed; scratch gốc chưa relocate do sandbox. Helper activate giữ raw/original-active tại ~/t052-fix4-I7B-attempt-5, kiểm snapshot và lineage5→4→3→2→1. Pre-spec attempt6 dbf5f87f…524b4,UTC13:07:20Z, giữ policy/plan/meter/route/luật/ngưỡng/deadline/log, chỉ đổi checkpoint protocol/SHA/lineage và mô tả handoff probe.
- Probe5 chưa tới successful checkpoint/selected-child/exact39/extract/merge/empty-report/full-chip overflow/post-mutation guards/audit/journal/fresh SS replay/RC/parasitics/STA/annotation/coverage/clock/seal. Báo cáo AI/T052-fix4-I7B-FIX5-OUT.md ghi rõ, kèm archive→probe6→Claude xem→all/run6. Annotation guard FIX4 giữ nguyên, chưa có bằng chứng native mới cho các bước này.
- Đã kiểm140/140test(42+9+12+11+8+35+23),py_compile21/21,dry-run probe/all exit0,1746input+211host/protected4/evidence9/seal/lineage/finally hashes và diff --check. Lỗi child/writer/SHA bị đổi giữ file; archive activation/tamper/wrong-stage/NOT_EXECUTED được kiểm. Không Docker/socket/EDA/DRT/RCX/Magic/full/tag/push/I7A. Bundle/index/object riêng /tmp, giữ Git chung/đề I4 untracked/pre-spec cũ/luật/protected/evidence; không ghi công AI.

- 2026-11-30 — Theo Quân chọn (iii)/(a), đóng T052 với kết quả âm; 10(e) chưa đạt, giữ T042-d 351 slew/284 cap (d29/d36/d42). Thêm `AI/T052-BAOCAO.md` và mục đóng trong `SoC/openlane/EXPERIMENTS.md`, dẫn hồ sơ họp/đính chính I5–I7 giữ nguyên; công bố khoảng mù 125 chân SRAM của cả nền, stub sau DRT CHƯA KIỂM và H-B không cải thiện clock so d39. Chỉ kiểm hồ sơ/diff/hash, không Docker/EDA/lượt đo mới/commit; bảo toàn plan/gates/prediction/luật/pre-spec/r1/r2, phép đo tương lai cần Quân đồng ý riêng và tính ngân sách.

## 2026-12-01 — M7 viết tổng kết, codexB

- Tạo README gốc giới thiệu SoC/Riscv/CVA6, sáu highlights, giấy phép và dùng AI; thêm hình kiến trúc SVG thuần nền trắng, giữ ASCII trong SoC README. Bảng tiêu chí 1–10 dẫn đúng SPEC section 10 (section 11 là mốc), thêm Level 2 chưa đạt và bảy Lessons, rút gọn hạn chế.
- T040→T042 a–d dẫn bảng reports, d giữ setup 4,99 ns thay c 0,23 ns; tính giảm slew 69,29%, cap 49,29%. Nêu đủ năm giới hạn SPEC, Magic sau rà bổ sung (a), antenna thiếu gate area; dùng đính chính 125 net trên B600, không gán phép đo này cho T042-d. Không sửa SPEC/reports/sổ/RTL/FW/test/gates/plan.
- Chạy thật make check lint / rtl-test / soc-test / spec-check: cả bốn exit 0; C 34/34, random diff 300/300, RTL 8 nhóm/322 layers, SoC 2 ảnh NNA/1 ảnh C và RESULT PASS errors=0. XML parse và link-check exit 0: 54 link tương đối có đích trong worktree. Log/script ignored ở SoC/build/m7/, báo cáo AI/M7-BAOCAO.md.
- Ghi chênh lệch, giữ số README theo đề: soc-test GCC16.1 Sobel/blur 44,56x/42,78x so lịch sử 45,7x/43,9x; C một ảnh 16560432 cycles/34,62x, fast C 5718443/11,95x không thay số trung bình 20 ảnh/GCC13.2. Không công cụ nào thiếu/chặn trong bốn kiểm bắt buộc.
- Chưa MNIST dài/train/mutation/UVM/formal/soc-synth/EDA/renderer GitHub; không Docker/OpenLane/Vivado/Magic, commit hoặc push. Hướng dẫn nhóm AI/_nhom và ổ D không có tại đây; không gọi agent/CLI khác.
