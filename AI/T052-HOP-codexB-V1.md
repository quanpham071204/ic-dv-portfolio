Tôi chọn **(i): giữ plan, bỏ H-B hiện tại khỏi đường ứng viên; nếu tiếp tục thì mở một thí nghiệm mới có đăng ký riêng.** Giữ T042-d với kết quả đã biết **351 slew / 284 cap** và ghi rõ tiêu chí 10(e) còn chưa đạt. [prediction.md:6](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/reports/m6-l2/soc-T052/prediction.md:6)

Tôi có năm lý do:

1. **Đổi hook là thay đổi phương pháp thực nghiệm có ý nghĩa.** Plan đặt insertion trước diode, antenna repair và resizer; H-B chèn sau khi các bước đó đã chạy, rồi không chạy lại chúng. Amendment có thể cho phép phương pháp mới, nhưng không khiến bằng chứng H-B trở thành kết quả của plan cũ. [plan.json:529](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/reports/m6-l2/soc-T052/plan.json:529), [thiết kế H-B:53](/home/quanpham071204/t052-fix4-R-scratch/codexB-I4-THIETKE.md:53)

2. **H-B cần cải thiện cơ chế đặt buffer, ngoài việc được phép đổi thứ tự.** Đối chiếu độc lập bằng Python xác nhận B600 có 35/51 stub vượt 25 µm trên hình học dbWire dựng từ GRT. Cận 54S/35C vẫn dưới 60/60, nhưng yêu cầu macro_output đạt 51/51 là điều kiện riêng. Amendment về hook không sửa được hình học này. [I7A-FIX3-OUT.md:23](/home/quanpham071204/soc-teleport-agy-t052-fix4-I7A/AI/T052-fix4-I7A-FIX3-OUT.md:23), [luật v2:29](/home/quanpham071204/t052-fix4-rules-v2.md:29)

3. **Antenna còn cả vi phạm đo được lẫn khoảng trống coverage.** Kết quả mới nhất của B600 là đo được 870/995 net, thiếu 125, có 39 net vi phạm. Đối chứng cũng thiếu đúng 125 và có 13 net vi phạm. Điều này cho thấy thiếu model là vấn đề chung của bộ đo; đồng thời, không thể giải thích toàn bộ FAIL bằng nhiễu reroute của v2. [I7A-FIX3-OUT.md:25](/home/quanpham071204/soc-teleport-agy-t052-fix4-I7A/AI/T052-fix4-I7A-FIX3-OUT.md:25), [luật v3:15](/home/quanpham071204/t052-fix4-rules-v3.md:15)

4. **Lợi ích clock so với T042-d chưa được chứng minh.** R3 = 0 ns là kết quả so với đối chứng `K1_39`, trên lá ngoài bốn root. Trong cùng báo cáo B600, Δlatency cực đại theo công thức code so d39 là **+0,0289102 ns**, còn Δskew cực đại là **+0,0195968 ns**. Chúng nằm trong gates, nhưng chưa cho thấy cải thiện cực trị clock so nền. [luật v2:8](/home/quanpham071204/t052-fix4-rules-v2.md:8), [B600.v2.json:6755](/home/quanpham071204/t052-fix4-I5B-scratch/evaluation/B600.v2.json:6755), [B600.v2.json:6777](/home/quanpham071204/t052-fix4-I5B-scratch/evaluation/B600.v2.json:6777)

5. **Hiện chưa có bộ bằng chứng đủ để chuyển sang một lượt ứng viên thật.** ARE probe quan sát overflow sau ghép bằng 720 và dừng ở guard annotation; đó chưa phải verdict ARE hoàn chỉnh. Đồng thời, gates vẫn yêu cầu giữ UNKNOWN và chặn full1 khi thiếu mẫu hoặc biên hiệu chuẩn GRT→RCX. Đổi plan lúc này chưa giải quyết được các điều kiện đó. [empty-report.log:12](/home/quanpham071204/t052-fix4-I7B-scratch/probe-container/probe/mutation/empty-report.log:12), [probe.stderr.log:14](/home/quanpham071204/t052-fix4-I7B-scratch/probe-container/probe/end-to-end/probe.stderr.log:14), [gates.json:920](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/reports/m6-l2/soc-T052/gates.json:920)

**Điểm yếu mạnh nhất trong lập trường của tôi là bỏ lỡ phép đo có khả năng bác bỏ chính đánh giá này.** H-B có thể tốt hơn sau DRT: stub có thể ngắn lại, antenna repair có thể xử lý các net có model, và timing RCX có thể khác GRT. Đăng ký một amendment sau quan sát vẫn có giá trị khoa học nếu công khai phần đã biết và đóng băng dự đoán mới. Vì Quân ưu tiên học, một lượt đo được thiết kế rõ có thể đáng làm hơn việc tiếp tục sửa hạ tầng offline.

Do đó, tôi không coi kết quả hiện tại là bằng chứng H-B chắc chắn thất bại sau DRT. Tôi chọn dừng đường ứng viên hiện tại vì **chưa có cơ sở đủ mạnh cho lần chạy tiếp theo**, đồng thời muốn lần chạy đó trả lời được một câu hỏi cụ thể.

Về ba giả định trong đề:

**Stub 35/51 vượt 25 µm có chắc sẽ FAIL sau DRT không? — Chưa chắc.**

dbWire này biểu diễn dây dựng từ GRT, bao gồm cách nối tới chân; nó chưa phải hình học cuối của DRT toàn chip. Chưa có bằng chứng rằng chiều dài ấy là cận dưới bắt buộc của mọi đường DRT hợp lệ. DRT có thể chọn điểm tiếp cận chân và đường đi khác; cũng có thể phát sinh đường vòng dài hơn. Báo cáo đóng đã phân biệt rõ hai loại hình học này. [T052-I5I7-DONG.md:102](/home/quanpham071204/t052-fix4-R-scratch/T052-I5I7-DONG.md:102)

Kết luận đúng là: **B600 vượt điều kiện stub trong phép đo dbWire hiện có; kết quả stub sau DRT toàn chip còn CHƯA KIỂM.** Hiệu chuẩn checker và local DRT đã có không thay được phép đo đó. [T052-I5I7-DONG.md:151](/home/quanpham071204/t052-fix4-R-scratch/T052-I5I7-DONG.md:151)

Nếu mở hướng mới, tôi muốn chọn site dựa trên hình học chân SRAM và chân A của buffer, kiểm khoảng cách tối thiểu trước, rồi đo dây DRT với cùng ngưỡng 25 µm. Cách này kiểm trực tiếp giả thuyết “đặt sát chân sẽ sửa stub”, thay vì trông chờ DRT tự cứu vị trí hiện tại.

**125 net SRAM có được kiểm antenna trong flow thật không? — Net có thể được duyệt, nhưng chân SRAM thiếu model không được kiểm đầy đủ.**

Mã hậu DRT gọi `check_antennas`, rồi có thể gọi `repair_antennas` và chạy lại DRT. [repair_antennas_post_drt.tcl:42](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/openlane/soc/repair_antennas_post_drt.tcl:42)

Tuy nhiên, trong đúng nguồn checker đã ghim:

- `gateArea()` trả 0 khi không có model gate area. [AntennaChecker.cc:189](/home/quanpham071204/t052-fix4-I4A-scratch/attempts/attempt-2/fix2-analysis/sources/AntennaChecker.cc:189)
- `isValidGate()` chỉ nhận chân INPUT có gate area dương. [AntennaChecker.cc:333](/home/quanpham071204/t052-fix4-I4A-scratch/attempts/attempt-2/fix2-analysis/sources/AntennaChecker.cc:333)
- Chân không hợp lệ bị bỏ qua khi dựng dữ liệu kiểm theo gate. [AntennaChecker.cc:459](/home/quanpham071204/t052-fix4-I4A-scratch/attempts/attempt-2/fix2-analysis/sources/AntennaChecker.cc:459)

Vì vậy, một net có thể được kiểm ở chân standard cell khác, thậm chí có tỷ số hoặc verdict, trong khi chân SRAM trên chính net ấy vẫn thiếu coverage. Chẩn đoán đối chứng đã thấy trường hợp này. [I7A-OUT.md:24](/home/quanpham071204/soc-teleport-agy-t052-fix4-I7A/AI/T052-fix4-I7A-OUT.md:24)

**DRT không bổ sung gate area.** Nếu flow thật báo antenna = 0, con số đó vẫn chưa chứng minh 125 chân SRAM đã được kiểm đầy đủ. Ngược lại, thiếu model cũng không chứng minh chúng chắc chắn vi phạm vật lý. Đây là giới hạn dữ liệu cần giải quyết bằng model có thẩm quyền, không bằng việc đổi verdict.

**R3 = 0 ns có nghĩa H-B cải thiện clock so T042-d không? — Không suy ra được điều đó.**

Có ba mốc khác nhau:

| Phép so | Điều trả lời được |
|---|---|
| H-B so `K1_39` | Tác động thêm của data ECO sau bước 39 |
| `K1_39` so K1 ban đầu | Tác động của chuỗi flow trước insertion |
| H-B so d39 T042-d | Thay đổi so nền dùng cho gates |

R3 = 0 chỉ xác nhận phép so thứ nhất trên tập lá quy định. Hai phép so còn lại không bằng 0. Các cực trị Δlatency/Δskew so d39 hiện còn dương như đã nêu; một số corner/cạnh có delta âm, nên cũng không nên tuyên bố mọi nhánh clock đều xấu hơn. [K1_39.json:48](/home/quanpham071204/t052-fix4-I4B-scratch/evaluation/K1_39.json:48)

Tôi đánh giá H-B hiện chứng minh được khả năng **giữ clock của đối chứng khi thêm data ECO**, còn lợi ích clock cuối cùng so T042-d vẫn cần STA RCX hợp lệ.

Về giá trị học và chi phí, có một mốc thời gian thực để tham khảo: bốn bước DRT, repair hậu DRT, RCX và STA của T042-d cộng lại **907,318 giây ≈ 0,252 giờ**. Một cặp đối chứng/ứng viên có quy mô tương tự tương ứng khoảng **0,50 giờ cho riêng bốn bước ấy**. Đây không phải ETA cho H-B, chưa gồm chuẩn bị, các bước khác hoặc debug. [DRT runtime:1](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/41-openroad-detailedrouting/runtime.txt:1), [repair runtime:1](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/runtime.txt:1), [RCX runtime:1](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/52-openroad-rcx/runtime.txt:1), [STA runtime:1](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/53-openroad-stapostpnr/runtime.txt:1)

| Phương án | Giá trị học | Docker giờ và quota | Toàn vẹn dự đoán |
|---|---|---|---|
| **(i) Giữ plan, bỏ H-B hiện tại** | Giữ được kết luận âm; hướng mới có thể kiểm trực tiếp cơ chế placement/stub | **0 giờ ngay lúc này**; quota thấp để đóng hồ sơ, tăng khi thiết kế hướng mới | Rủi ro thấp nếu đăng ký mới và giữ nguyên lịch sử |
| **(ii) Amendment rồi chạy ứng viên** | Đo được tác động của thứ tự mới qua DRT/RCX; có khả năng tiến tới ứng viên | Chưa biết tổng; mốc phần lõi khoảng **0,50 giờ/cặp**. Quota cao cho amendment, wrapper, guard và xử lý lỗi | Rủi ro hậu nghiệm cao nhất; giảm bằng cách tách rõ số đã biết khỏi dự đoán mới |
| **(iii-a) Đóng T052 bằng kết quả âm** | Hoàn chỉnh bài học hiện có, nhưng không trả lời được GRT khác DRT bao nhiêu | **0 giờ**, quota thấp nhất | Rủi ro thấp nhất; giữ T042-d cùng các hạn chế đã công bố |
| **(iii-b) Chạy chỉ để đo** | Trả lời trực tiếp sai lệch chiều dài, cap và timing GRT→DRT/RCX | Chi phí vật lý có thể gần (ii); mốc phần lõi vẫn khoảng **0,50 giờ/cặp**, quota vừa đến cao | Có thể giữ rõ tính chất thăm dò; kết quả tốt không tự biến thành ứng viên đã dự đoán trước |

Trần ghi trong gates là **2.400 giây/tag và 9.000 giây tổng**, không phải thời gian dự đoán. Nếu đề xuất lượt đo mới, phải xác định cách tính vào quỹ trước khi chạy; tên gọi “chỉ đo” không tự tạo thêm ngân sách. [gates.json:916](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/reports/m6-l2/soc-T052/gates.json:916)

Tôi sẽ cân nhắc (iii-b) nếu đăng ký trước được câu hỏi, tập đo và điều kiện dừng. Nó có thể trả lời phần stub và RCX dù model SRAM chưa đủ, nhưng phải giữ phần antenna SRAM là UNKNOWN. Còn để mở lại đường ứng viên, cần giải quyết coverage và hiệu chuẩn theo gates; một amendment về hook chưa đủ.

Phiên này chỉ đọc file và tính bằng Python; không sửa/tạo file hoặc chạy EDA.

**Tôi chọn giữ plan và bỏ H-B hiện tại, giữ T042-d làm mốc, rồi chỉ mở thí nghiệm mới khi nó kiểm được một giả thuyết cụ thể với phép đo và dự đoán đăng ký trước.**

DONE-codexB-V1