# T046 — Vòng 2, phản biện của codexA, 2026-11-20

Chỉ đọc ba bài của người khác và bằng chứng trong repo; Python nhỏ tự viết chỉ tính trong RAM. Không EDA/công cụ nặng, không commit/push.
Nguồn viết tắt: `B=AI/T046-HOP-codexB.md`, `G=AI/T046-HOP-agy.md`, `G2=AI/T046-HOP-agy2.md`, `R=SoC/reports/m6-l2/soc-T043/baseline`, `D3=SoC/reports/m6-l2/soc-T043-G`. S/C là số chân slew/cap ngoài 208 ngoại lệ tại max_ss.

**(i) Đồng ý**

- Đồng ý B:8–25, G:8–19, G2:5–8 về tải dây dài, tải macro nhỏ và sai khác mô hình sửa–RC cuối; không đủ căn cứ gọi đây là trần công nghệ. Tự lọc `R/violations.csv:1` và nối `R/42-soc-repairantennaspostdrt-geometry.json:1`: 351/284, hợp 324 net; G2 ngắn 19 net gánh 54 slew, G3 dài 250 net gánh 296 slew/229 cap. Phần nhân quả về lịch sử đặt repeater vẫn là suy đoán.
- Đồng ý B:29–43, G:22–27, G2:11–14: phải tách lỗi cơ chế khỏi kết quả điện, thử một net trước; 357 bộ lỗi mới không được che bằng tổng slew giảm. Hồ sơ gốc: `AI/T045-BAOCAO.md:389–442`, `AI/T044-H1-BAOCAO.md:1864–1878`.
- Đồng ý B:67–70: chốt bản d phải ghi (e) chưa đạt; Magic ngoài macro đã có hồ sơ 0 (`AI/T042-RASOAT-MAGIC.md:77–91`). Phiên này không quét lại báo cáo Magic lớn.

**(ii) Sai hoặc thiếu căn cứ — trích dòng và đối chiếu**

- **Không xác nhận được “0/351 chân slew vượt Liberty”** tại G2:21,45,57. Tự nối đúng cell/pin/PVT trong CSV với `R/liberty-lef.json`: chỉ 287/351 chân có max_transition để so; 64 chân macro thiếu trường này, không thể áp giới hạn cell chuẩn cho chúng. Bus din0 rỗng và clk0 chỉ có Cin (`R/liberty-lef.json:1903–1927`). Riêng 233 cap cell chuẩn/1.515 bộ qua chín góc đúng là dưới native max_cap, ratio lớn nhất ≈0,769917; kết quả hẹp này không chứng minh toàn bộ (e).
- G:70 và G2:45–46 suy từ max_transition khoảng 1,5 ns ra **“không ngoại suy NLDM”** là thiếu chứng cứ: bản JSON chỉ trích Cin/max_cap/max_transition, không có trục bảng timing để kiểm. Kết luận **“không ảnh hưởng chức năng”** cho 51 dout0 tại G2:49 cũng vượt bằng chứng: tải vẫn vượt giới hạn macro, macro chỉ có TT (`SoC/SPEC.md:458–467`); setup/hold dương trong mô hình hiện có không lấp phần chưa đặc trưng.
- G2:18–21 đề nghị bỏ trần SDC đã ghi cần mở điều cấm, nhưng số 0/0 sau đổi ngưỡng phải trình như **một tiêu chí mới**, không phải chữa sạch theo tiêu chí cũ. Tương tự, set_max_fanout tạm trong RAM tại G:48/G2:36 vẫn đổi ràng buộc trong bước sửa; phải ghi rõ “cần Quân mở điều cấm”, không dựa vào việc file SDC trên đĩa không đổi (`AI/T046-HOP-DE.md:12–16`).
- **Sai tọa độ bài thử:** G2:23 ghi `(2583,42;1988,32)` cho tensor bank7/dout0[7], nhưng pin ở `(2690,110;2002,450)` và site buf_1 D3 ở `(2689,160;1985,600)`, hướng MY, dây hình học 14,965 µm (`D3/d3-macro-output-pins.csv:2`). Tọa độ đề xuất lệch riêng X hơn 100 µm, không khớp mục tiêu guide <20 µm; đổi sang buf_2 phải kiểm lại chỗ trống bốn site (`D3/d3-notes.md:164`).
- **Sai số đếm và số học:** G:14,67–68 ghi nhóm ngắn/dài 52/298 slew; tự đếm từ hai nguồn thô ở (i) là **54/296**, khớp G2:6–7. Công thức G:40 cho khoảng **30–75**, không phải 15–45; còn trừ clock riêng dù G:5 đã tính clock trong 271 chân giao. G:43 gọi bài “1 net” nhưng sửa hai net; nên cô lập đúng một net.
- Các xác suất 65–75% (G:31), 85%/55–65% (G2:18,25), khoảng lỗi và slack sau sửa chưa có phép đo ứng viên. Công thức G2:31 `0,65*C_orig+Cin` chỉ là mô hình giả định: chia chiều dài không chứng minh chia đúng điện dung/tải của cây dây sau reroute. Chính G2:63 và `D3/d3-notes.md:171` ghi chưa RCX thật; không gọi đó là cận trên signoff hoặc bảo đảm hold.
- B:52 và G2:26 viện API công khai là hướng hợp lý nhưng chưa chứng minh chuỗi ECO routed hoạt động. Tiền lệ `SoC/openlane/nna/cts_split.tcl:10–11,54–74` là clone sau CTS, trước DRT; không tự chứng minh đồng bộ STA/guide/route sau cắt dây. B đã ghi rõ giới hạn này; nên giữ làm cổng dừng.
- **<150/<150 không phải đạt (e):** G2:31 nói đạt ngưỡng T045 chỉ có nghĩa có đường thử tới 0 (`AI/T045-YEUCAU.md:40–43`). SPEC vẫn yêu cầu **0/0 qua chín góc** (`SoC/SPEC.md:447`); một full không tự bảo đảm sửa hết phần dư.

**(iii) Chọn phương án của người khác**

- Nếu tiếp tục, chọn **PA1 của codexB** (B:49–56), bổ sung ý đặt buffer trong hành lang của agy (G:34). Lý do: xét R/C và hậu duệ, giữ ngưỡng hiện hành, không ấn định một buffer/net hoặc gán xác suất chưa có căn cứ. Phạm vi clock/upsize phải trình lại theo khóa cũ, như G:37 và B:53 đã lưu ý.
- Bài thử chỉ một net `_16400_`: xác nhận nối chân, binding, site hợp lệ và guide trước; rồi mới kiểm RCX/STA mọi đoạn mới, cả lỗi mới toàn chip. CSV xác nhận net này có 13 slew+1 cap: **338/283** chỉ là kết quả chip giả định nếu sửa sạch riêng net ấy và phần khác giữ nguyên, không phải dự báo toàn lô.
- Bài nhỏ thuộc đầu **ECO duy nhất**, gãy thì dừng và tính lượt đã tiêu (B:55); không hứa RCX/STA chín góc xong trong vài phút. Chỉ dành full/signoff khi điện cuối 0/0 và các cổng qua; không tiêu lượt cuối chỉ để chữa 51 macro rồi để nguyên phần data.

**(iv) Điều chỉnh khuyến nghị sau phản biện**

Ưu tiên kỹ thuật được chốt lại ở vòng này là PA1 codexB kết hợp vị trí hành lang, thay cho việc lấy số đếm dự đoán hoặc đổi SDC làm bằng chứng hội tụ. Khuyến nghị hiện tại: **chốt T042-d với (e) chưa đạt 351/284; nếu Quân quyết đuổi tiếp thì dùng đúng bài một net trên trước.** Không đồng ý miễn rộng theo G/G2. Hồ sơ miễn riêng 188 diode mà B:68–69 đề nghị vẫn cần căn cứ signoff/mở điều cấm; ngay giả định được miễn, còn 163 slew/284 cap.

**Đã kiểm:** đọc đủ B/G/G2, mục Vòng 2 và các đoạn nguồn được dẫn; Python chỉ đọc CSV/JSON xác nhận tập lỗi, phân nhóm, độ phủ metadata Liberty, tỷ số native cap và tọa độ D3; tính lại công thức G:40. Lỗi truy vấn: đường `baseline/connectivity.json` không tồn tại; đã dùng bảng pins/route trong geometry JSON, không suy số từ file thiếu. Chỉ tạo báo cáo này và nối nhật ký theo hướng dẫn dự án.
**Chưa kiểm:** thư viện PDK gốc/trục NLDM/SS–FF của macro; API/binding/ECO/route/RCX/STA/signoff mới; xác suất, thời gian máy, an toàn waiver và kết quả chức năng sau ECO. Không đọc lại bài vòng 1 codexA, nên phần (iv) nêu điều chỉnh và khuyến nghị hiện tại, không khẳng định khác biệt với câu chữ bài cũ.

HOP2-DONE
