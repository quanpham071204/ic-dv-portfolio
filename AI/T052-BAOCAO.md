# T052 — Báo cáo kết thúc với kết quả âm

Ngày 2026-11-30. **Tiêu chí 10(e) chưa đạt. Quân chọn phương án (iii)/(a): đóng T052 với kết quả âm, giữ `soc-25mhz-T042-d` làm kết quả M6: 351 slew / 284 cap**, cùng các checkpoint d29, d36, d42. Chưa tìm được ứng viên đạt đầy đủ điều kiện đã đăng ký; kết luận này không chứng minh H-B chắc chắn thất bại sau DRT toàn chip.

Giữ nguyên plan, gates, prediction, luật v2/v3, pre-spec và bằng chứng r1/r2. Không mở lượt đo DRT, tag mới, full flow hoặc Magic. Quyết định đóng do Quân chọn trong đề `~/t052-fix4-R-scratch/codexB-KETTHUC-DE.md`; các ý kiến AI bên dưới là tư vấn, không thay quyết định của Quân.

**Giới hạn đi kèm kết quả M6:** T042-d cũng có khoảng mù antenna tại **125 chân SRAM** thiếu gate area. Báo cáo antenna bằng 0 của nền không chứng minh đã kiểm được các chân này. Giữ T042-d không bổ sung xác nhận signoff antenna SRAM.

Phiên kết thúc chỉ đọc nguồn/lịch sử và viết hồ sơ trong worktree `~/soc-teleport-t052-close`, nhánh `t052-close/20261130`, gốc `0be3f83`. Không chạy Docker/EDA và không commit. Số liệu dưới đây dẫn từ hồ sơ đã có; không phải phép đo EDA mới của phiên này.

**Hành trình T052: r1, r2, fix/agy và fix4**

Khuôn trình bày theo [T051-BAOCAO.md](T051-BAOCAO.md): kết luận trước, phân biệt verdict/dự đoán/số đo, ghi lỗi, ngân sách, đã kiểm và chưa kiểm. `git show main:AI/T051-BAOCAO.md` không dùng được vì không có ref local `main`; `origin/main` hiện cũng chưa có file đó. Đã dùng bản tracked trong worktree, trùng bản tại `b9aa4f0` theo `git diff b9aa4f0 HEAD -- AI/T051-BAOCAO.md`.

Các nhãn PASS trong lịch sử dưới đây chỉ mô tả bước hoặc điều kiện offline đã được báo cáo lúc đó. **Không kết quả nào được gọi là PASS T052 theo `gates.json`.** `null — CHƯA KIỂM` không được thay bằng 0.

| Chặng | Công việc, kết quả và điểm dừng | Nguồn |
|---|---|---|
| Pha chuẩn bị agy/agy2, agy4 rà độc lập | Sửa guard tải nhánh, coverage/annotation, ánh xạ root, mô hình envelope và kiểm upstream; khôi phục các cổng bị bỏ ngoài thỏa thuận. Gộp nhánh, niêm phong B0/hash trước dry. | [agy](T052-agy-BAOCAO.md), [agy2](T052-agy2-BAOCAO.md), [agy2-v2](T052-agy2-BAOCAO-v2.md); `d251202`, `6f32d4a`, `ea0bc7a`, `0f8271f`, `006653d` |
| r1: dry, BASE, C600 | Dry và BASE có kết quả hoàn tất; C600 dừng trước CTS vì thiếu `/out/runtime`, container exit 1, CANNOT-VERIFY, unknown 23. QS/QU/QC/G40 chưa mở. | [agy3-r1](T052-agy3-BAOCAO.md); nhánh `t052-agy3/20261127` tại `e095280` |
| fix rồi fix2 | Sửa runtime, `DESIGN_DIR`, mountpoint trên filesystem chỉ đọc và truyền exit code; bổ sung series r2/startup probe. Rà agy4 phát hiện fallback DRC có thể nhận thiếu số thành 0, seal có thể ghi đè, guard r1 chưa kín; fix2 sửa fail-closed và khóa bằng chứng. | [agy-v3](T052-agy-BAOCAO-v3.md), [agy-v4](T052-agy-BAOCAO-v4.md); `31a3b4c`, `7f186cd`; rà agy4 `b1a762a`, `a653a41` |
| r2: BASE-r2, C600-r2 | BASE-r2 hoàn tất, được niêm phong. C600-r2 qua CTS/GRT/repair rồi dừng tại bước 08, `insert_t052.py:128`, `Functional source disappeared`; exit 2, CANNOT-VERIFY, unknown 23, không seal. Không mở các pha mẫu/G40-r2. | [agy3-r2](T052-agy3-BAOCAO-r2.md); `7ff8794` |
| fix3/agy-v5, chuẩn bị r3 | Ánh xạ theo lá chức năng/LCA giải quyết driver mất tên hoặc bị cấp lại tên cho nón khác; dựng đủ 324 root. Replay offline còn vướng clock CTS600, stub macro, collateral `_22312_/B` và độ dài data_long. Chưa mở chuỗi r3. | [agy-v5](T052-agy-BAOCAO-v5.md); `b6da765` |
| fix4-A → A2 → A3 | Chèn nối tiếp clock gây lệch clock/hold. Clone cùng tầng tránh tăng tầng nhưng A2 phát sinh slew phụ; A3 xác định DPL đổi hướng cell nền, giữ placement/orient rồi chọn K1 theo luật offline. K1 là nền nghiên cứu tiếp, chưa phải ứng viên đã closure. | Nhánh `t052-fix4-A/20261128`: `8d952b0`, `01cf167`, `214f13c`; các file `AI/T052-fix4-A{,2,3}-BAOCAO.md` xem bằng `git show` |
| fix4-B; R/P | B khảo sát halo/GCell, bỏ swap `_22312_` gây lỗi upstream và chia data_long theo GRT. Cận zero-margin giảm nhưng còn giới hạn macro/clock. R rà độc lập A2; P soạn kế hoạch r4, chưa làm kế hoạch có hiệu lực. | [fix4-B](T052-fix4-B-BAOCAO.md); nhánh B `7c1d0da`, R `847e9b4`, P `f30852d` |
| fix4-H | So H0–H3 về halo macro_output; H1 18,5 µm thắng theo bộ đo guide khi đó, 51/51 macro đạt và cận 55S/5C. Chưa kiểm DRT/RCX/signoff; phát hiện dbWire I7 về sau giới hạn cách hiểu số guide này. | Nhánh `t052-fix4-H/20261129` tại `c302a1c`, `AI/T052-fix4-H-BAOCAO.md` qua `git show` |
| fix4-I, IR | Ghép K1 và data ECO trên 320 root không-clock. I trượt cận slew 70S/46C và Δ clock ngoài 4 root 0,057696 ns. IR rà độc lập phạm vi clock, cận riêng và các mục chưa đo. | [fix4-I](T052-fix4-I-BAOCAO.md); `d6499ba`, rà `54190bd` |
| I2 | Giảm halo macro và lặp Pass-2; J3 incremental giữ tuyến clock, cận guide zero-margin 54S/0C, Δ ngoài root 0. Kết quả offline chưa xác nhận đi qua chuỗi repair/resizer chuẩn. | [I2](T052-fix4-I2-BAOCAO.md); `9313bfc` |
| I3 → I4code | Khi chạy các bước chuẩn sau chèn, antenna repair/DPL/mirroring làm đổi cell/waypoint và clock; các biến thể STD trượt. I4code siết L70 theo từng biên, so float thô, tách hai công thức latency; đính chính pin access SRAM rỗng thành null/CHƯA KIỂM. | [I3](T052-fix4-I3-BAOCAO.md), [I4code](T052-fix4-I4code-BAOCAO.md); `fe41863`, `aa2e5f5` |
| I4A/H-A, I4B/H-B | H-A chèn trước repair; lỗi runtime và audit được sửa ở lượt riêng, H-A chưa tạo ứng viên đạt. H-B chạy K1 qua các bước 37–39, niêm phong K1_39, mới chèn data ECO; giữ clock trong replay nhưng xung đột thứ tự `plan.json:529`. | [I4B](T052-fix4-I4B-CODE.md); A `dd931d4`, `222dfa0`, `f92aa54`; B `d510602`, `481df5f`, `9246e0f`, `fb1823b` |
| I5A/H-A2, I5B/v2 | H-A2 sửa khóa resizer và chấm lại riêng, vẫn trượt R1/R3/antenna, R6 thiếu số. H-B B600/B560 trượt antenna v2; B600-AR trượt thêm hội tụ data_long. | [hồ sơ đóng](T052-I5I7-DONG.md), [I5B](T052-fix4-I5B-CODE.md); A `957cf9e`, `0950cc0`, `9847d8b`, `63defa9`; B `2632e6c` |
| I6B/v3 | Đăng ký phép đo antenna từ guide giữ nguyên, tránh nhiễu reroute toàn chip của v2. Sửa parser bắt nhầm `nan` trong tên `nand`; B600/B560 vẫn FAIL R4′ do thiếu số và có vi phạm. Không đổi lại verdict I5B/v2. | [I6B](T052-fix4-I6B-CODE.md), [hồ sơ đóng](T052-I5I7-DONG.md); `1878a30`, `2aa7d55` |
| I7A | Chẩn đoán thiếu gate area SRAM, guide/GCell và dbWire; sửa escape tên net trong hiệu chuẩn và rescore. Local DRT giới hạn attempt 3 hoàn tất, không thay DRT toàn chip. Rescore B600 cho cận 54S/35C và 35/51 stub dbWire >25 µm. | [hồ sơ đóng và đính chính](T052-I5I7-DONG.md), [rà soát](T052-I5I7-DONG-RASOAT.md); nhánh I7A `dc99b46`, `b81ad50`, `5b5025e`, `8d876f5` |
| I7B/ARE | Lần lượt vướng nhận diện SWIG net, vòng đời imported-guide GRT, binding opaque, export ngoài subset và writer memfd. Sau FIX5, probe 6 tới STA nhưng dừng annotation; overflow toàn chip sau splice 720. Chưa có verdict ARE hoàn chỉnh. | [FIX1](T052-fix4-I7B-FIX1-OUT.md), [FIX2](T052-fix4-I7B-FIX2-OUT.md), [FIX3](T052-fix4-I7B-FIX3-OUT.md), [FIX4](T052-fix4-I7B-FIX4-OUT.md), [FIX5](T052-fix4-I7B-FIX5-OUT.md), [hồ sơ đóng](T052-I5I7-DONG.md); `38f9092` → `0be3f83` |

**Verdict I5–I7, kể cả đính chính**

Nguồn chính là [T052-I5I7-DONG.md](T052-I5I7-DONG.md), trùng byte với `~/t052-fix4-R-scratch/T052-I5I7-DONG.md`; đã đọc cả phần “Đính chính sau rà soát” và [T052-I5I7-DONG-RASOAT.md](T052-I5I7-DONG-RASOAT.md). Giữ nguyên các file nguồn này.

| Ứng viên, phiên | Luật | R1 | R2 | R3 | R4 | R4′ | R5 | R6 | Tổng |
|---|---|---|---|---|---|---|---|---|---|
| A600, I5A rescore | v2/v3 | FAIL | PASS | FAIL | FAIL | FAIL | PASS | CHƯA KIỂM | FAIL |
| A560, I5A rescore | v2/v3 | FAIL | PASS | FAIL | FAIL | FAIL | PASS | CHƯA KIỂM | FAIL |
| B600, I5B | v2 | PASS | PASS | PASS | FAIL | — | PASS | PASS* | FAIL |
| B560, I5B | v2 | PASS | PASS | PASS | FAIL | — | PASS | PASS* | FAIL |
| B600, I6B | v3 | PASS | PASS | PASS | — | FAIL | PASS | PASS* | FAIL |
| B560, I6B | v3 | PASS | PASS | PASS | — | FAIL | PASS | PASS* | FAIL |
| B600-AR, I5B | v2 | PASS | PASS | PASS | FAIL | — | PASS | FAIL | FAIL |
| B600-ARE, I7B | v3; báo cáo v2 theo thiết kế | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM | Chưa có verdict hoàn chỉnh |

`—` là mục được thay bằng luật của phiên đó. `PASS*` là nhãn R6 lịch sử theo bộ đo lúc ấy; phát hiện dbWire mới không được sửa ngược lịch sử và nhãn này không xác nhận closure hiện tại. R1–R3/R5/R6 của I6B dùng lại audit/STA đã niêm phong, không là STA mới. Nguồn chi tiết: `A5/rescore-1/results.md`, `B5/results.md`, `B6/results.md` theo quy ước đường dẫn trong hồ sơ đóng.

| Phép đo đã có | Kết quả và cách hiểu |
|---|---|
| H-A2 R1/R2 | A600/A560: 2010/2033 khác biệt R1, đều diode; là artifact nhận diện cell sinh tự động bằng tên, chưa chứng minh logic nền dịch chuyển, nhưng vẫn FAIL theo luật. R2 thêm 631/717 buffer ECO. |
| H-A2 R3/R6 | Max \|Δ ngoài root\| = 0,03420330685344197 / 0,03728928277269006 ns >0,03 ns, trên 3001 lá × 3 góc × 2 cạnh. Đây là FAIL phép đo hiện hành, chưa RCX xác nhận. R6 thiếu 10 chiều dài mỗi ca, giữ CHƯA KIỂM. |
| H-A2 antenna | A600/A560 v2: 182/177 net vi phạm; v3: đo 848/984 và 934/1070, mỗi ca thiếu 136, vi phạm 38/39. |
| H-B antenna v2 | C có 185 net vi phạm; B600 198 (129 mới/116 hết), B560 210 (140 mới/115 hết), B600-AR 174 (107 mới/118 hết). Phép GRT phụ reroute toàn chip gây nhiễu so tập; không quy mọi vi phạm mới cho ECO, cũng không xóa FAIL cũ. |
| H-B antenna I6B/v3 | B600 đo 867/995, thiếu 128, vi phạm 39; B560 đo 948/1076, thiếu 128, vi phạm 45. Cả hai FAIL R4′. |
| Đính chính I7A mới nhất | B600 đo **870/995, thiếu 125, vi phạm 39**; C đo **228/353, thiếu 125, vi phạm 13**. Cả hai FAIL R4′. Đây là phép đo I7A mới, không thay số I6B và không áp sang B560. |
| B600-AR hội tụ | Max data_long 641,7 µm, FAIL điều kiện hội tụ đã đăng ký. |
| I7A local/rescore | Hiệu chuẩn local C 29/29, B600 32/32; hai `local.drc` rỗng. Rescore B600 có 51 nhánh dbWire 21,447–32,447 µm, 35 nhánh >25 µm; cận zero-margin **54S/35C**, dưới trần 60/60. Rescore chiều dài dùng cap/slew lịch sử, không là STA mới hoặc mô hình đã hiệu chuẩn GRT→RCX. |
| ARE probe 6 | Overflow sau splice **720 = 521 met1 + 199 met2**; SS có **1059 unannotated / 7504 partially unannotated drivers**. Dừng `Probe STA annotation incomplete/invalid` tại `B7/end-to-end/probe.stderr.log:14` (đã đính chính dẫn dòng). Chỉ là probe, không chấm R1–R6 cho lượt thật. |

Nguồn toàn bảng: mục 1–4 và đính chính của [hồ sơ đóng](T052-I5I7-DONG.md); bảng đối chiếu số của [rà soát độc lập](T052-I5I7-DONG-RASOAT.md). Không áp annotation ARE/C attempt 4 sang mọi phiên STA I5A/I5B.

**Các giới hạn đo phải công bố**

**1. Khoảng mù antenna SRAM, kể cả T042-d.** LEF `sky130_sram_2kbyte_1rw1r_32x512_8.lef` không có `ANTENNAGATEAREA` (hồ sơ đếm 0 từ khóa ANTENNA). Trong checker, `gateArea()` bằng 0 và `isValidGate()` chỉ nhận chân INPUT có gate area >0. Checker vẫn duyệt net nhưng bỏ các chân SRAM này khỏi tập gate; nếu net có chân stdcell khác thì chỉ các chân có model được chấm. Vì vậy **cả T042-d cũng không kiểm được 125 chân SRAM**. DRT không tự bổ sung model; không được lấy diện tích kim loại pin thay gate area. Nguồn: [agy1, phần thử thách giả định](T052-HOP-agy1-V1.md), [agy2](T052-HOP-agy2-V1.md), [codexB-V2](T052-HOP-codexB-V2.md); source ghim `~/t052-fix4-I4A-scratch/attempts/attempt-2/fix2-analysis/sources/AntennaChecker.cc:189–202,333–336,459–465` và LEF được dẫn trong hồ sơ đóng.

**2. Stub sau DRT: CHƯA KIỂM.** Số guide cũ của 51 nhánh đều 20,7 µm, chịu độ phân giải GCell 6,9 µm. dbWire dựng từ GRT cho 35/51 nhánh >25 µm, nhưng agy1 đối chiếu hình học chân SRAM và chân A buffer cho Manhattan chân-tới-chân **19,84–23,36 µm ở cả 51 nhánh**, đều ≤25 µm. Đây là cận hình học, chưa bao gồm vòng tránh chướng ngại/pin access; dbWire GRT cũng chưa là dây DRT cuối. Vì thế **việc stub FAIL sau DRT là CHƯA KIỂM**, không phải kết luận chắc chắn. Cận 54S/35C không xóa vi phạm bộ đo dbWire, cũng không chứng minh 10(e). Ngưỡng stub trực tiếp ở mẫu QS và điều kiện từng nhánh của luật offline khác với cổng cận tổng G40; không đánh đồng chúng. Nguồn: [agy1](T052-HOP-agy1-V1.md), [agy2](T052-HOP-agy2-V1.md), [codexA-V2](T052-HOP-codexA-V2.md).

**3. H-B không cải thiện clock so với d39.** B600 so `BASE-r2/d39`: Δlatency theo code `max(cur) − max(base)` là **+0,028910 ns ≈ +0,0289 ns**; theo công thức `gates.json:918`, `(max−min)_cur − (max−min)_base`, là **+0,019597 ns ≈ +0,0196 ns**. Phải giữ nhãn hai công thức. R3=0 của data ECO chỉ so với C=K1_39 ngoài bốn root, không chứng minh cải thiện so d39 hoặc giữ clock sau RCX; chính K1→K1_39 đã làm dịch clock. Nguồn: [codexB-V2](T052-HOP-codexB-V2.md), [agy1](T052-HOP-agy1-V1.md), `~/t052-fix4-I5B-scratch/evaluation/B600.v2.json:6779–6781`, [gates.json](../SoC/reports/m6-l2/soc-T052/gates.json).

**4. Annotation và demand nền.** C/SS attempt 4 cũng có 1059 unannotated / 7115 partially unannotated drivers; C chạy xong chưa chứng minh STA hợp lệ. Không diễn giải số ARE thiếu annotation thành suy giảm timing do ECO. Route child 39 net có overflow 0 chỉ phản ánh bài toán cô lập; overflow 720 sau splice cho thấy phải kiểm demand toàn chip. Các quan sát probe không thay verdict ARE đăng ký. Nguồn: mục 2–3 [hồ sơ đóng](T052-I5I7-DONG.md), [FIX4](T052-fix4-I7B-FIX4-OUT.md).

**Dự đoán, hợp đồng và quyết định đóng**

`plan.json:529` đặt insertion trước DiodesOnPorts, RepairAntennas và ResizerTimingPostGRT. H-B dùng K1_39 sau các bước đó rồi chèn ECO, không chạy lại chuỗi sau chèn; đây vẫn là xung đột hợp đồng. Quyết định (iii)/(a) đóng T052, không amendment để hợp thức hóa thứ tự này. Dự đoán đóng băng giữ nguyên, không sửa để khớp điều đã quan sát. Nguồn: mục 5 [hồ sơ đóng](T052-I5I7-DONG.md), [I4B](T052-fix4-I4B-CODE.md).

Cận offline 54S/0C theo guide được cập nhật thành 54S/35C khi rescore dbWire của B600; đó là thay đổi hiểu biết từ phép đo mới, không phải ứng viên đã đạt cổng mô hình. `gates.json:920` yêu cầu mẫu/biên GRT→RCX; thiếu chúng thì upper=null/UNKNOWN và chặn full1. Chưa có mô hình hiệu chuẩn đầy đủ để chấm dự đoán cuối; không lấy cận zero-margin thay cho mô hình đó. Nguồn: [hồ sơ đóng](T052-I5I7-DONG.md), [I6B](T052-fix4-I6B-CODE.md), [gates.json](../SoC/reports/m6-l2/soc-T052/gates.json).

**Cuộc họp bốn AI**

| AI | Lập trường cuối và điều chỉnh |
|---|---|
| codexA | Giữ (iii): đóng kết quả âm, giữ T042-d; nếu tiếp tục thì đo B600 cũ với đối chứng trước khi đổi placement. Nhấn mạnh FAIL offline chưa chứng minh FAIL sau DRT. [V1](T052-HOP-codexA-V1.md), [V2](T052-HOP-codexA-V2.md). |
| codexB | **Đổi từ (i) sang (iii)**: ưu tiên đóng và phép đo riêng trước thiết kế ứng viên mới; không amendment chỉ để hợp thức hóa H-B. Bổ sung hai công thức latency, đo trước/sau repair và công bố khoảng mù nền. [V1](T052-HOP-codexB-V1.md), [V2](T052-HOP-codexB-V2.md). |
| agy1 | Giữ (iii), bảo toàn hợp đồng và T042-d; chỉ cân nhắc đo chẩn đoán riêng nếu Quân duyệt ngân sách. Chỉ ra Manhattan 19,84–23,36 µm, khoảng mù SRAM và giới hạn R3=0. [V1 và phản biện](T052-HOP-agy1-V1.md). |
| agy2 | Giữ (iii), không mở hướng mới/amendment sau quan sát; phân biệt điều kiện QS với cận tổng G40. Có đề xuất phụ đo QS từ d36 để học, chưa được chọn hoặc cho phép chạy. [V1 và phản biện](T052-HOP-agy2-V1.md). |

Quân đã chọn đóng theo (iii)/(a). Mọi đề xuất chạy tiếp trong hồ sơ họp chỉ còn là khả năng cho lần mở lại sau này.

**Ngân sách và phạm vi đã chạy**

Hồ sơ r1 ghi hai tag BASE/C600 ngoài dry; r2 ghi hai tag BASE-r2/C600-r2, không mở QS/QU/QC/G40 của các chuỗi đó. Fix3/fix4 là các thí nghiệm/probe offline riêng; I7A có local DRT giới hạn, không đồng nghĩa đã chạy DRT toàn chip của B600. Các báo cáo giữ **0 full / 0 Magic**, quỹ **2 full + 1 Magic chưa mở**. Nguồn: [agy3-r1](T052-agy3-BAOCAO.md), [agy3-r2](T052-agy3-BAOCAO-r2.md), [hồ sơ đóng](T052-I5I7-DONG.md), [họp agy1](T052-HOP-agy1-V1.md).

Tổng giờ Docker/RAM đỉnh/quota xuyên toàn lịch sử T052: **null — CHƯA KIỂM trong hồ sơ kết thúc này**. Các mốc runtime nền được bàn trong cuộc họp không là dự toán B600/C đã duyệt. Phiên kết thúc không chạy thêm Docker/EDA và không cấp ngân sách mới.

**Lỗi đã gặp và cách xử lý**

- Runtime/`DESIGN_DIR` trên mount chỉ đọc làm C600 r1 chết trước CTS: sửa ở nhánh mới và dùng startup probe, giữ nguyên tag lỗi. R2 sau đó lộ lỗi tên driver: chuyển nhận diện theo lá chức năng/LCA, không giả tên buffer sinh tự động là định danh ổn định. Nguồn: agy-v3/v4/v5 và agy3-r2 ở bảng hành trình.
- DPL/mirroring thay orient dù XY giữ nguyên; repair sau chèn còn phá waypoint/L70: kiểm master/XY/orient/status theo từng biên. Blanket `dont_touch` của H-A2 lại chặn ngắt pin/chèn hold buffer; sửa phạm vi khóa rồi chấm lại riêng. R1 diode vẫn FAIL theo luật dù có artifact tên. Nguồn: A3 qua `git show`, [I3](T052-fix4-I3-BAOCAO.md), [I4code](T052-fix4-I4code-BAOCAO.md), [hồ sơ đóng](T052-I5I7-DONG.md).
- Parser bắt nhầm `nan` trong `nand`, escape net làm lệch hiệu chuẩn/rescore, thiếu segment từng làm mất kết quả ca: chỉ kiểm trường số, chuẩn hóa tên có guard alias, giữ null cho coverage thiếu và rescore vào hồ sơ riêng. Không sửa output cũ. Nguồn: [I6B](T052-fix4-I6B-CODE.md), mục 3 hồ sơ đóng.
- I7B: dùng so net đúng thay so SWIG proxy; tách process route tránh giả định vòng đời imported guide; bỏ giả định getter STL iterable; tách phạm vi route khỏi export, giữ byte guide nền; thay memfd bằng file thường đáp ứng writer tạo `.1` rồi rename. Probe 6 vượt handoff nhưng dừng annotation; không bỏ guard để chạy tiếp. Pending-ID trùng là suy luận từ source, chưa có backtrace native khẳng định nguyên nhân sâu GRT-0226. Nguồn: [FIX1](T052-fix4-I7B-FIX1-OUT.md) đến [FIX5](T052-fix4-I7B-FIX5-OUT.md), hồ sơ đóng.
- Phiên hồ sơ này gặp ref `main` thiếu và `origin/main` chưa có khuôn T051: dùng bản tracked trùng `b9aa4f0`, không fetch/đổi ref. Các file điều phối `AI/_nhom` và `/mnt/d/Hoc/261/AI/_nhom` không có trong môi trường; không tạo thay hoặc giao mô hình khác.

**Đã kiểm trong phiên kết thúc**

Đã đọc `AI/AGENTS.md`, đề kết thúc, khuôn T051, báo cáo T052 hiện có, hồ sơ họp và phần đính chính I5–I7; đọc lịch sử bằng `git log --all --oneline` và nội dung ở các nhánh bằng `git show`. Đối chiếu nhánh/SHA bằng `git worktree list --porcelain`, xác nhận bản sao hồ sơ đóng trùng scratch bằng `cmp`. Kiểm liên kết file trong repo, `git diff --check`, phạm vi file thay đổi và hash các file giữ nguyên. Đây là kiểm hồ sơ; chưa chạy lại phép đo, self-test EDA hoặc kiểm chứng độc lập toàn bộ JSON thô mà báo cáo nguồn đã đối chiếu.

Kiểm hồ sơ thực tế: 65 liên kết file hợp lệ; 8 dòng verdict khớp nguồn; 3 SHA nhánh chứa mã I5–I7 khớp ref. Hash tổng hợp của 4110 file giữ nguyên (gồm tám hồ sơ Claude chép sẵn và các file tracked ngoài phạm vi sửa) khớp trước/sau; hash luật v2/v3 cũng khớp. Chỉ tạo báo cáo này và nối EXPERIMENTS/NOTES; không có thay đổi staged.

**CHƯA KIỂM**

- DRT toàn chip B600/H-B và các ứng viên cuối; closure DRC/connectivity, open và topology sau từng vòng repair.
- Chiều dài đủ 51 stub của B600 trên dây DRT trước repair và sau từng vòng; kết luận stub FAIL hay đạt sau DRT.
- RCX trên đúng topology cuối, STA hợp lệ/annotation đầy đủ và clock 9 góc của ứng viên; tác động coupling từ data ECO lên clock.
- Antenna sau DRT có coverage đầy đủ; model gate area SRAM có thẩm quyền và coverage 125 chân SRAM, kể cả nền T042-d.
- Pin access SRAM và closure kết nối macro; buffer có AP hoặc local DRT sạch không thay phép kiểm toàn chip này.
- STA ARE đủ các góc đã đăng ký, kết quả lượt thật B600-ARE và verdict R1–R6 hoàn chỉnh.
- R6 A600/A560; phép đo dbWire mới cho B560 và B600-AR. Không áp số B600 thay chúng.
- Hiệu chuẩn GRT→RCX từ các mẫu QS/QU/QC, mô hình/cận có biên đầy đủ, kết quả các pha mẫu/G40 chưa mở và điều kiện mở full1.
- Magic, full flow/signoff ứng viên, **PASS T052 theo `gates.json`** và đạt tiêu chí 10(e).
- Tổng ngân sách thời gian/RAM/quota xuyên mọi lượt; không tự suy ra ngân sách đo tiếp từ các runtime nền.

**Chỉ khi Quân mở lại sau này**

Ưu tiên một thí nghiệm **chỉ để đo trên B600 cũ cùng đối chứng C**, cùng quy trình, trước khi đổi placement. Đăng ký riêng input/SHA/lineage, mã và phương pháp, tập net, guard, biên chạy, stop condition và cách chấm trước khi chạy; giữ nguyên mọi dự đoán, plan, luật và verdict cũ. Không dùng nhãn “chỉ đo” để bỏ qua ngân sách.

Phạm vi đề xuất là đo đủ 51 stub sau DRT đầu và sau từng vòng `repair_antennas`/`detailed_route`, kiểm DRC/connectivity, RCX khớp topology rồi STA/cap/clock với guard annotation, đồng thời công bố coverage antenna SRAM. Nếu chưa có model thì phần SRAM vẫn CHƯA KIỂM. Cần phân biệt hiệu ứng DRT ban đầu với repair, thay vì chỉ nhìn topology cuối. Nguồn: [codexA-V2](T052-HOP-codexA-V2.md), [codexB-V2](T052-HOP-codexB-V2.md).

**Cần Quân đồng ý riêng với lượt đo, phạm vi chạy và cách tính vào ngân sách trước khi chạy.** Tag mới, full flow, Magic hoặc amendment hook cũng cần quyết định riêng phù hợp phạm vi. Báo cáo này chưa mở lượt đo nào; kết quả thăm dò tương lai không tự thành PASS T052.

**Nhánh mã và vị trí chứng cứ**

Các ref/SHA dưới đây được đọc tại thời điểm đóng; không merge, sửa ref hoặc commit trong phiên này.

| Vai trò | Nhánh và SHA đầy đủ | Worktree chứa mã |
|---|---|---|
| I4B, I5B, I6B, I7B/FIX5 | `t052-fix4-I4B/20261129` — `0be3f83316f0f56f5e0f658a311166657a52b8d7` | `~/soc-teleport-agy-t052-fix4-I4B` |
| I7A/FIX3, rescore | `t052-fix4-I7A/20261130` — `8d876f57c903c8d1d023e61ac6546723a4c9adf0` | `~/soc-teleport-agy-t052-fix4-I7A` |
| I4A, I5A/H-A2 và rescore thiếu segment | `t052-fix4-I4/20261129` — `63defa9b3c7917cf88f939cde50a1365f8924536` | `~/soc-teleport-agy-t052-fix4-I4` |
| Hồ sơ kết thúc | `t052-close/20261130` — gốc `0be3f83316f0f56f5e0f658a311166657a52b8d7` | `~/soc-teleport-t052-close` |

Chứng cứ lớn/scratch/archive **nằm ngoài repo, không commit chúng**. `~` ở đây là `/home/quanpham071204`:

- `~/t052-fix4-R-scratch/`: đề, bản gốc hồ sơ đóng/rà soát và thảo luận. Bản nhỏ Claude đã chép vào `AI/` được dẫn link ở trên và giữ nguyên.
- `~/t052-fix4-{A,B,H,I,I2,I3,I4,I4A,I4B,I5A,I5B,I6B,I7A,I7B}-scratch/`: mã thử/đăng ký/output/log/audit theo từng chặng; tên có ngoặc nhọn chỉ là ký hiệu liệt kê các thư mục riêng.
- `~/t052-fix4-I5A-scratch/rescore-1/`; `~/t052-fix4-I7A-scratch/attempts/attempt-3/{outputs,rescore-1}/`: phép chấm lại và dữ liệu đo đã dẫn trong hồ sơ đóng.
- `~/t052-fix4-I7B-attempt-{1,2,3,4,5}/`: archive các lượt lỗi; `~/t052-fix4-I7B-scratch/probe-container/probe/`: probe 6. Không biến probe thành output lượt thật.
- Các bản archive/check/bundle tạm được báo cáo tại `/tmp/t052-fix4-I7B-FIX{1,2,3,4,5}-checks/`; `/tmp` có thể bị dọn, không dùng đường dẫn tạm thay chứng cứ bền đã archive.
- Nền T042-d: `~/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/`, mốc `29-openroad-detailedplacement`, `36-openroad-repairdesignpostgrt`, `42-soc-repairantennaspostdrt`. r1/r2 nằm trong worktree `~/soc-teleport-agy3` và `~/soc-teleport-agy3-r2`; giữ nguyên bằng chứng đã có.
- Luật ngoài repo: `~/t052-fix4-rules-v2.md`, SHA256 `efb08d2c8a96bb2eff708e975efc41c05d60a5ca988549e2d5be23499abcc06d`; `~/t052-fix4-rules-v3.md`, SHA256 `6ce8d95c6fc7a4449052dcb33e8d2764dba7d1abde625456208ee5c4c3b35c47`. Đã đối chiếu hash, không sửa hoặc chép vào repo.

T052-BAOCAO: DONE
