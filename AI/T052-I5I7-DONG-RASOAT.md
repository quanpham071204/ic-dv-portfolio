**Các số liệu và verdict đã kiểm đều ĐÚNG.** Báo cáo thiếu kết quả antenna mới nhất của I7A và có một dẫn dòng sai. Phiên rà soát chỉ đọc, không sửa file hay chạy EDA.

Quy ước đường dẫn `A5/B5/B6/A7/B7/W` giữ như [báo cáo gốc](/home/quanpham071204/t052-fix4-R-scratch/T052-I5I7-DONG.md:5).

| Nhãn | Nội dung đã đối chiếu | Nguồn |
|---|---|---|
| ĐÚNG | A600/A560: R1 FAIL, R2 PASS, R3 FAIL, R4 FAIL, R4′ FAIL, R5 PASS, R6 CHƯA KIỂM | `A5/rescore-1/results.md:13–14` |
| ĐÚNG | B600/B560 I5B: chỉ R4 FAIL; R1–R3/R5/R6 PASS lịch sử | `B5/results.md:7–8` |
| ĐÚNG | B600/B560 I6B: R4′ FAIL; các mục còn lại PASS lịch sử | `B6/results.md:7–8` |
| ĐÚNG | B600-AR: R4 và R6 FAIL; các mục còn lại PASS | `B5/results.md:9` |
| ĐÚNG | R1 A600/A560: **2010/2033** vi phạm; đếm lại đều là diode | `A5/rescore-1/results/{A600,A560}.json`, mục `rules.R1.violations` |
| ĐÚNG | R2 A600/A560: **631/717** cell thêm, đều buffer ECO | Cùng JSON, mục `rules.R2.additions` |
| ĐÚNG | R3 A600: **0.03420330685344197 ns**; đã tính lại từ từng delta | `A600.json:87047` |
| ĐÚNG | R3 A560: **0.03728928277269006 ns**; đã tính lại từ từng delta | `A560.json:89971` |
| ĐÚNG | R3 kiểm **3001 lá × 3 góc × 2 cạnh**, ngưỡng **0.03 ns** | Hai JSON, `rules.R3.coverage`; `~/t052-fix4-rules-v2.md:19` |
| ĐÚNG | B600 antenna: **198**, mới/hết **129/116**, C **185** | `B5/evaluation/B600.v2.json:6786` |
| ĐÚNG | B560 antenna: **210**, mới/hết **140/115** | `B5/results.md:15` |
| ĐÚNG | B600-AR: antenna **174**, mới/hết **107/118**; chiều dài lớn nhất **641.7 µm** | `B5/results.md:16`; `B5/evaluation/B600-AR.v2.json:8584` |
| ĐÚNG | I6B B600: **867/995**, thiếu **128**, vi phạm **39** | `B6/results.md:12` |
| ĐÚNG | I6B B560: **948/1076**, thiếu **128**, vi phạm **45** | `B6/results.md:13` |
| ĐÚNG | **125** net SRAM thiếu gate area; LEF có **0** từ khóa ANTENNA | Đếm lại `W7A/AI/T052-fix4-I7A-diagnosis.json`; LEF tại báo cáo dòng 109 |
| ĐÚNG | Guide cũ: **51** stub đều **20.7 µm**, GCell **6.9 µm** | `W7A/AI/T052-fix4-I7A-FIX3-OUT.md:23`; `I7A-OUT.md:23` |
| ĐÚNG | dbWire **21.447–32.447 µm**, **35/51** stub vượt **25 µm**; đã tra lại từng `input_net` | `A7/rescore-1/measured-lengths.json`; `results.json:1276` |
| ĐÚNG | Cận mới **54S/35C**, ngưỡng **60/60** | `A7/rescore-1/results.json:1270`, `:4070` |
| ĐÚNG | Overflow sau splice **720 = 521 + 199** | `B7/mutation/empty-report.log:6`, `:7`, `:12` |
| ĐÚNG | ARE annotation **1059/7504**; C attempt 4 **1059/7115** | Hai `annotation.rpt:1`, `:1061` được báo cáo dẫn |
| ĐÚNG | Hiệu chuẩn C **29/29**, B600 **32/32**; hai `local.drc` rỗng; seal rescore **5/5** khớp | `A7/outputs/{C,B600}/calibration.json`; `rescore-1/output-seal.json` |

- **ĐÚNG — Phân loại FAIL.** R1 H-A2 là artifact khớp tên diode nhưng vẫn FAIL theo luật; R3 vượt ngưỡng của phép đo hiện hành, chưa được RCX xác nhận. R4/v2 có nhiễu reroute; thiếu model SRAM là thiếu dữ liệu nhưng vẫn FAIL R4′. Báo cáo không biến lỗi annotation thành suy giảm timing do ECO, cũng không dùng cận 54/35 để xóa lỗi stub. Nguồn: báo cáo dòng `63–88`, `101–115`.

- **ĐÚNG — Probe 6.** Báo cáo ghi rõ chỉ là probe, chưa chấm R1–R6 hay có verdict đăng ký (`:90–95`). **SAI nhỏ về dẫn dòng:** `:94` dẫn `probe.stderr.log:8`; thông báo lỗi thực nằm ở [dòng 14](/home/quanpham071204/t052-fix4-I7B-scratch/probe-container/probe/end-to-end/probe.stderr.log:14).

- **ĐÚNG — Hồ sơ plan.** Đoạn trích khớp nguyên văn [plan.json:529](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/reports/m6-l2/soc-T052/plan.json:529). Hai lựa chọn đúng đề, trung lập; nêu đủ rủi ro hậu nghiệm, đăng ký lại và phê duyệt riêng. Không thấy khuyến nghị nới gates hay luật.

- **THIẾU — Kết quả antenna I7A mới nhất.** Nên bổ sung B600 **870/995**, thiếu **125**, vi phạm **39**; C **228/353**, thiếu **125**, vi phạm **13**; R4′ đều FAIL. Hiện báo cáo mới ghi đầy đủ số I6B. Nguồn: [I7A-FIX3-OUT.md:25](/home/quanpham071204/soc-teleport-agy-t052-fix4-I7A/AI/T052-fix4-I7A-FIX3-OUT.md:25).

- **ĐÚNG — Danh sách CHƯA KIỂM** đủ các mục bắt buộc: DRT toàn chip, RCX, Magic, antenna sau DRT, pin access SRAM và PASS gates. Để danh sách tự đầy đủ, nên gom thêm R6 A600/A560 và phép đo dbWire mới cho B560/B600-AR; các giới hạn này đã được thừa nhận ở báo cáo `:67`, `:119`.

DONE-codexA-DONGRS