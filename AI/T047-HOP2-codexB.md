# T047 — phản biện Vòng 2 của codexB
Ngày 2026-11-20. KẾT QUẢ: CHƯA ĐỦ NGUỒN 3/3; đã đọc agy, agy2; chưa có `AI/T047-HOP-codexA.md` lúc ghi, nên chưa phản biện được codexA.
Chỉ đọc tài liệu và chạy Python chuẩn chỉ đọc/tính trong RAM; không EDA/Docker/Magic, không commit/push. Không sửa cấu hình, RTL hoặc SPEC.
Nguồn: `G=AI/T047-HOP-agy.md`, `G2=AI/T047-HOP-agy2.md`, `E=AI/T047-HOP-DE.md`;
`B=SoC/reports/m6-l2/soc-T043/baseline`, `J=B/42-soc-repairantennaspostdrt-geometry.json`, `L=B/liberty-lef.json`.

## (i) Đồng ý

- Đồng ý G:22–36/G2:20–27: cần xử lý riêng dữ liệu vòng macro, đoạn dout0 đầu tiên, driver yếu và clock; không thể chỉ sửa một nhóm rồi hứa sạch điện.
- Python nối `B/violations.csv:1` với `J:1`: max_ss còn **351 slew/284 cap, 324 net**; đúng **250 net dữ liệu >600 µm**, dài **814,76–1378,62**, median **1118,87 µm**, mang **296 slew/229 cap**. Chữa sạch chúng và 51 cap SRAM chỉ còn kịch bản **55 slew/4 cap**, chưa tính lỗi mới.
- Python kiểm bốn sơ đồ G:49–53,73–74/G2:41–44,66–71: đủ 16 hộp, tọa độ đúng bước 0,46×2,72 µm, trong die, không chồng. Khe hàng đối mặt của G-S1 là **141,06 µm**, G2-S2 là **228,10 µm**; đúng hình học chưa chứng minh pin access/nguồn/DRC.
- Đồng ý giữ T042-d và trần 2 full +1 Magic; G2:59–60 tính đúng khoảng phần dư cap **0–19**, slew **0–27** nếu các tập được chữa đúng như giả định. Đây là dự đoán, không phải kết quả đo.

## (ii) Sai hoặc thiếu căn cứ

- **G:80–90/G2:82–90:** sàng lọc tới RepairDesignPostGRT bước36 vượt phạm vi miễn ngân sách **chỉ tới floorplan/global placement** của E:29–30. G:80 kiểm JSON ngoài image chưa đáp ứng dry-run binding trong cùng image; cần sửa kế hoạch trước khi tiêu tag.
- **G:54–56/G2:46–48:** chưa chứng minh `FP_OBSTRUCTIONS` thực sự cắt dbRow/khóa placement với schema của image ghim; tên biến trong resolved không đủ xác nhận cơ chế. Phải kiểm loại obstruction, row/site và hành vi GPL/DPL bằng dry-run hợp lệ; chưa được coi các phễu là đã thi hành.
- **G2:55–56:** so **nửa chiều cao cực đại** với khoảng cách ngang không chứng minh mọi repeater ra rãnh. Ngay trong mô hình của bản này, tại tâm cột và y640/y1000, khoảng cách dọc tới mép vùng hợp lệ là **174,88/180,48 µm <351,55 µm** ra ngang. Chỉ y**816,67–828,93** mới thỏa điều kiện ngang gần hơn tại tâm cột. Đây là phản ví dụ số học, chưa mô phỏng OpenDP.
- **G:65/G2:56,75:** cũng không suy được “100% repeater”, “100% mux” hoặc đúng 81 dây module từ một bất đẳng thức/tổng số cổng. Vị trí chèn không buộc ở tâm vùng cấm; netlist phẳng có nhánh/buffer/clock. Cần ánh xạ neo chức năng và kiểm cả net upstream, không chỉ hình chữ U đã chọn.
- **G2:24:** câu mọi dây chữ U >800 µm đều vượt cap/slew sai với dữ liệu đã trích: trong 250 net dài chỉ **229** có lỗi cap max_ss, còn **21** không có. Độ dài không tự xác định cap hoặc slew.
- **G:66–68/G2:51–61:** margin cap có thể bù sai lệch ước lượng nhưng không bảo đảm stub, số buffer hay slew mới. Python dùng chính TLEF trong L:1 và Cin clkbuf_2+diode đã nêu: `(0,02756×0,35−0,002273−0,001007)/0,000084742976 ≈75,12 µm`, không tự suy **≤50 µm** ở G2:56. Phải đo RCX/tải/coupling mới.
- **G:68/G2:53,61:** giữ tọa độ macro hoặc chạy lại SoCT040 không bảo đảm DRC/antenna0; giảm CTS1000→600/650 không chứng minh chỉ sửa bốn lá. Tcl đã lưu gọi `repair_clock_nets` toàn clock (`SoC/reports/m6-l2/soc-T042/image-source-excerpts.txt:100–103`). Setup/hold dự báo chưa có mô hình hiệu chuẩn; hold nền chỉ **0,030384 ns**, tại đường nội bộ max_ff (`AI/T042-BAOCAO.md:348–349`).
- **G:43:** nguồn `AI/T041-BAOCAO.md:65–67` ghi LEF **SYMMETRY X Y R90** và lượt đó **không quay 90°**; chưa chứng minh “không xoay được”. Muốn loại R90 vì PDN/phân lớp cần bằng chứng riêng. G:100 cũng tính sai: **4,99/40≈12,48%**, không phải20%.
- **G2:19,99–101:** các đường `soc-T043-G/{violations.csv,liberty-lef.json,target-anchors.json}` không tồn tại trong repo lúc kiểm; CSV/Liberty thực ở B. Không thể nhận tuyên bố “đã kiểm chứng100%” từ các đường thiếu này.
- **G2:100:** tự nối đúng cell/pin/corner trong L:1: chỉ **287/351** chân slew có `max_transition`, **64 chân SRAM thiếu thuộc tính**. Đúng là 233 chân cap cell chuẩn dưới native limit, tỷ số lớn nhất **0,769917**; điều đó chưa chứng minh từng arc không ngoại suy NLDM, cũng không miễn SDC hiện hành.
- **G:100/G2:99–101:** không nhận miễn lỗi mới từ timing dương hay giao thức80 ns. SRAM vẫn TT-only, 51 dout0 còn vượt Liberty0,02756 pF; G2 chưa chứng minh trễ tăng<0,12 ns. `SoC/SPEC.md:447,461–467` chỉ có ngoại lệ **208 addr0/wmask0, slew**. Chưa tới(e) phải ghi **CHƯA ĐẠT**, không ghi “đạt ở mức thiết kế”.

## (iii) Sơ đồ của người khác tôi chọn

- Trong hai bản đã có, chọn **G-S1, đảo hàng2/3 để port0 đối mặt** (G:49–53) làm ứng viên sàng lọc trước; không nhận xác suất80% hoặc dự báo0–8/0–5. Khe hai cạnh dữ liệu là **141,06 µm**; với pin met4 cao1,06 µm, khoảng cách dọc tâm pin cùng bit giảm **557,60→142,12 µm** (`B/macro-geometry.json:1`). Chưa chứng minh toàn mạng sẽ ngắn hơn.
- Bổ sung cơ chế đặt/kiểm logic phục vụ từng bank và stub dout0; chưa dựa vào phễu để bảo đảm vị trí. Rãnh141 µm phải kiểm nghẽn, upstream/mux liên bank và clock; nếu không giữ được vị trí sau repair thì chưa tiêu full. G2-S2 rộng hơn là dự phòng có điều kiện, dải giữa bị phễu thu còn307,44 µm nên không tự ưu tiên.
- Sàng lọc sửa thành floorplan/GPL, đối chứng **cùng stage/cùng định nghĩa chiều dài**, ánh xạ neo qua buffer; trên tập250 đặt ngưỡng lựa chọn N600 hình học≤50, straddle≤25, tổng proxy toàn chip không tăng. Đây là ngưỡng đề xuất, chưa chạy; không so HPWL/GCell guide mới với tổng dây DRT cũ rồi báo giảm.

## (iv) Có đổi khuyến nghị không

**Giữ hướng PA1 vòng1 của codexB: hai hành lang phục vụ bank và stub sát dout0, chỉ mở full sau sàng lọc hợp lệ; chưa có cơ sở hứa0/0.** Nay không nhận phương án phễu của G2 làm cơ chế bảo đảm100%, không nhận ngoại lệ điện mới. Khuyến nghị này còn chờ đối chiếu bản codexA.
Nếu hai lượt không đóng(e), giữ nguyên artifact T042-d và ghi rõ351/284 max_ss ngoài ngoại lệ hiện hành; phiên này không sửa SPEC. Các kết quả(a)–(d) của d không chuyển sang bố cục mới.

Đã kiểm: hai bản G/G2; CSV/JSON, tập lỗi, Liberty, số học tọa độ/khoảng cách/margin, Tcl CTS lưu trong repo. Python chuẩn chỉ đọc, không import script phân tích của người khác.
Chưa kiểm: bản codexA còn thiếu; binding/schema obstruction thật, placement/route/RCX/STA/chức năng/signoff mới, miền bảng NLDM và mọi xác suất/dự báo giờ máy. Không chạy công cụ nặng, không commit/push.
HOP2-DONE
