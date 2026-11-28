# T044-H1 — rà độc lập hai bản đề, ngày 2026-11-18

KẾT QUẢ: CẢ HAI BẢN CẦN SỬA TRƯỚC KHI THỰC THI.
Bản A = `AI/T044-H1-DE.md`; bản B = `AI/T044-H1-DE-alt.md`.
Cả hai có các mục bắt buộc về mặt bố cục, nhưng chưa đủ để kết luận tuân thủ khi chạy.
A sai tập cell cần đổi trạng thái; B sai margin của cha và có nhánh đổi nhiều tham số.
Ưu tiên B làm khung cơ chế, lấy quy trình kiểm chứng/ngân sách của A, sửa các lỗi dưới đây.
Đã đọc nguồn OpenROAD đúng commit, kiểm log/config/CSV/DEF/Liberty và hash snapshot.
Chưa tái đọc ODB bằng OpenROAD: Docker socket bị từ chối quyền truy cập.
Không chạy OpenLane, probe sửa thiết kế, Magic DRC; không commit/push.
Đây là ý kiến rà đề, không phải phê duyệt thực thi của Claude.

## 1. Phạm vi và cách đọc kết quả

Yêu cầu chi phối là `AI/T044-YEUCAU.md`, đặc biệt dòng 43–86, cùng mục 6 của `AI/T043-YEUCAU.md` và tiêu chí 10 trong `SoC/SPEC.md:447`. Đã đọc `AI/AGENTS.md` trước khi làm; đọc thêm T042/T043 báo cáo, mục rà độc lập D4 của `AI/T043-RASOAT.md`, L52–L59, Tcl T043-probe2 và Tcl antenna T040. Đã đọc quy tắc nhóm và sổ khóa ở `/mnt/d/Hoc/261/AI/_nhom/`; không có khóa đang giữ project. Theo chỉ thị trực tiếp của Quân, phiên này chỉ ghi file rà soát này, không cập nhật NOTES/TASKS/LOCK hay sổ tay.

Phân biệt ba mức bằng chứng:

- **Đã kiểm trực tiếp trong phiên rà:** đọc file gốc, đếm lại bằng Python chỉ đọc, tra nguồn chính thức đúng commit. Các phép tính từ CSV/DEF không phải lượt chạy thiết kế.
- **Hồ sơ người viết ghi:** JSON chẩn đoán có số và hash, nhưng chưa được phiên rà tái đo bằng OpenROAD. Hai JSON đồng ý không tự tạo thành hai phép kiểm độc lập nếu không có lệnh/output gốc.
- **Chưa kiểm:** hành vi của chuỗi H1 mới, số điện/timing sau sửa và mọi signoff trên ứng viên H1. Không thay các mục này bằng 0.

Hai bản đề và hai thư mục bằng chứng đã là untracked trước phiên rà; không coi chúng là thay đổi do phiên này tạo. HEAD lúc rà: `d791c9a85c3d9f2bd494635cb919c9f74ee545e1`. Bản B đang trỏ sai thư mục bằng chứng, xem F5.

## 2. Nguồn đã tra trước khi kết luận

Tra trực tiếp mã chính thức tại commit `edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6`, thay vì dùng hành vi của bản `latest` để quyết định cho image ghim:

| Nguồn | Nội dung đã xác minh từ nguồn |
|---|---|
| [OpenDB db.h, dòng 2928–2930](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/include/odb/db.h#L2928-L2930) | `dbInst::setPlacementStatus` nằm trong giao diện công khai của OpenDB. Không có căn cứ gọi riêng thao tác đổi trạng thái này là ECO nội bộ bị cấm. |
| [Opendp.cpp, dòng 160–178](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/dpl/src/Opendp.cpp#L160-L178) | Chỉ cập nhật hướng/vị trí cho standard cell không fixed. Điều này hỗ trợ cơ chế khóa placement; không chứng minh số 17.467 trên ODB cụ thể. |
| [RepairAntennas.cpp, dòng 442–498 và 585–599](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/RepairAntennas.cpp#L585-L599) | Có tiền lệ chính thức: lưu các instance ban đầu PLACED, chuyển sang FIRM rồi khôi phục chính danh sách đó. Không đổi mọi standard cell thành PLACED. |
| [Resizer.cc, dòng 1007–1012](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/Resizer.cc#L1007-L1012) | `resizeToTargetSlew` kiểm `dontTouch(inst)`, phù hợp việc khóa driver để chặn resize. |
| [RepairDesign.cc, dòng 207–210 và 1699–1750](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/RepairDesign.cc#L1699-L1750) | Vòng sửa bỏ qua net dont-touch/clock. Trong chèn repeater, tải dont-touch làm chọn nhánh giữ phía tải; vì vậy không thể tùy tiện khóa cả driver lẫn mọi tải. |
| [GlobalRouter.tcl, dòng 232–239](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.tcl#L232-L239) | Cờ `-allow_congestion` được chuyển vào router, cùng lựa chọn start/end incremental. |

Các điểm GRT quyết định sự khác nhau giữa hai bản: `readGuides` nạp `routes_`, gọi `updateEdgesUsage` và `saveGuidesFromFile`; hàm cuối xóa/ghi lại guide toàn block. `repairAntennas` có nhánh khởi tạo FastRoute và gọi `saveGuides` cuối hàm. `updateDirtyRoutes` chỉ vào vòng mở rộng congestion khi overflow và không allow; DPL nằm tại nhánh `add_max == 0`, không phải 30 lần DPL. **Suy luận cho đề:** không suy từ việc đọc guide thành công ra bảo toàn guide, hoặc từ một cờ ra DRT chắc chắn thành công. Nguồn: [GlobalRouter.cpp, dòng 322–383, 1805–1889, 2086–2116, 4330–4406](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp#L1805-L1889).

Không đọc được nguồn DRT đúng đường dẫn qua web trong phiên này; không nhận địa chỉ mã máy trong JSON làm kết quả disassembly độc lập. Chẩn đoán lỗi DRT bên dưới dựa vào log gốc, hình học do người viết cung cấp và mức hỗ trợ của nguồn DPL, có nêu giới hạn.

## 3. Những số đã đối chiếu độc lập

### 3.1. Nền và tập vi phạm

Đếm lại `SoC/reports/m6-l2/soc-T043/baseline/violations.csv` và `target-nets.json`, đối chiếu `soc-T042/selected-corners.csv`:

| Đại lượng | Kết quả kiểm lại |
|---|---:|
| Hợp net vi phạm ngoài ngoại lệ qua chín góc | 324 |
| Nhóm clock / from_macro / other / to_macro | 4 / 51 / 144 / 125 |
| Net dữ liệu H1 | 269 = 144 + 125 |
| Net H1 chỉ cap / cả cap và slew / chỉ slew | 162 / 67 / 40 |
| Hợp chân slew ngoài ngoại lệ / số net slew | 351 / 108 |
| Hợp chân cap / số net cap | 284 / 284 |
| Phần H1 tại max_ss: chân slew / cap | 350 / 229 |
| Setupmin / holdmin của nền, ns | +4,99206379252862 / +0,030384362552664818 |

Bảng chín góc trong cả hai đề khớp CSV nền ở độ làm tròn công bố. Đây là kiểm lại hồ sơ nền, không phải chạy STA mới. `attempt-d/summary.json` vẫn ghi Magic GDS d chưa kiểm. Không có bằng chứng cho phép gọi nền đã đạt đủ (a).

### 3.2. DEF stage 42 và phân loại cell

Đọc trực tiếp file có sẵn ngoài worktree, không sửa:
`/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.def`.

| Trạng thái/hướng trong DEF | Số instance |
|---|---:|
| PLACED N / FS / FN / S | 9.801 / 9.634 / 8.721 / 8.700 |
| Tổng PLACED | **36.856** |
| FIXED N / FS / FN / S | 39.652 / 37.742 / 1.854 / 1.853 |
| Tổng FIXED | **81.101** |
| Tổng instance | **117.957** |
| Diode / buffer và clkbuf, không cộng inverter | **2.499 / 9.304** |

DEF gộp biểu diễn fixed, không đủ phân biệt FIRM với LOCKED của ODB. Do đó đã xác nhận 36.856 PLACED và 81.101 FIXED, **chưa** xác nhận độc lập chi tiết 16 FIRM/81.085 LOCKED trong JSON B. Tổng hướng của A đúng khi cộng cả các nhóm fixed, nhưng diễn giải tất cả 117.941 standard cell là PLACED là sai.

Đọc các kết nối NETS của cùng DEF: tập 269 net có 269 driver trực tiếp, không BTerm, giao giữa tập instance driver và tải là 0. Có **1.342 instance tải nếu tính diode**, gồm **314 tải chức năng + 1.028 diode**. Đây là kết nối trực tiếp; không lấy neo chức năng đã truy xuyên buffer trong `target-anchors.json` để đếm driver vật lý.

Ba cell B gọi là tuần tự thực tế là `wire1977`, `wire3585` dùng `dlymetal6s2s_1`, và `hold1936` dùng `dlygate4sd3_1`. Đọc Liberty TT của PDK ghim tại `~/m6-pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib`, dòng 66229 và 66358: các cell này có hàm `(A)`, không có nhóm `ff`/`latch`. Vì vậy cách phân loại **266 tổ hợp + 3 tuần tự của B sai**; ba cell đó là cell delay tổ hợp.

### 3.3. Lỗi T043 và cha thật của phép thử

- Đếm lại `changed-repair.tsv` và `changed-placement.tsv` ở thư mục T043-probe2 gốc: 408/426 net đổi chữ ký; trong đó **206/221 ngoài target**. Tcl audit gốc thiếu `getOrient`, đúng như cả hai đề chỉ ra.
- Log `soc-T043/probe2/repair-complete-and-drt-failure.log:396–407` có REPAIR_END, placement và OUTSIDE_TARGET 221. Dòng 1525–1532 có `_26432_/A1` không phủ guide, `_08989_` còn hai pin chưa thăm, rồi DRT-0218.
- **Config gốc của T043-probe2 dùng margin 40/40**, cả trong `probe2/input-config.json` và `runs/.../03-soc-t043repairelectrical/config.json`. `AI/T043-BAOCAO.md` cũng ghi 40/40. A giữ đúng margin cha; B ghi 20/20 là sai.
- DEF xác nhận `_26428_` và `_26432_` ban đầu đều FN (= MY), tại đúng tọa độ nêu trong hai JSON. Chưa tái đo bbox chân sau placement bằng OpenROAD.
- Hash năm ODB đã tính lại và khớp hồ sơ: d42 `0ff64527…`, d51 `b153190a…`, probe2-before `5617fe56…`, after-repair `3411461e…`, after-placement `deea7cf9…`. Khớp hash xác nhận đúng file đầu vào, không xác nhận nội dung phân tích ODB là đúng.

## 4. Đối chiếu từng yêu cầu bắt buộc

“Có” trong bảng nghĩa là có quy định trong đề, không có nghĩa đã thực hiện đạt.

| Yêu cầu của T044-YEUCAU | Bản A | Bản B |
|---|---|---|
| Đo/phân loại lại trước lượt đầu; commit giả thuyết, dự đoán số trước started | Có, dòng 65–74, 108–113; nội dung dự đoán được yêu cầu khá đầy đủ. Chưa có bảng số hiệu quả H1 đã điền hay mốc commit H1 để kiểm. | Có, dòng 219–247, 432–434; chưa có bảng số hiệu quả đã điền. Sai margin làm hỏng đối chứng dự kiến. |
| Mỗi lượt một thay đổi so với cha; tag mới dùng một lần | Có, dòng 104–111. Tag full đúng mẫu; probe đặt tên riêng. Cần khóa một lựa chọn cụ thể cho Probe 2. | Có, dòng 299–316, 343–353; **chưa nhất quán** vì Probe 1 đổi hai margin so với cha thật, Probe 2 có thể đổi thêm displacement. |
| Probe snapshot T042-d trước full, cổng ghi trước, 221 net bất biến, DRT hoàn tất | Có, dòng 90–103; có cổng lỗi cứng và phân biệt exit 2. Thiếu chặn cứng đối với dây bị rip-up ngoài target. | Có, dòng 271–325; năm bất biến chi tiết hơn, gồm guide/wire. Bảo đảm giữ dây chưa được thử; kiểm sau antenna chưa đủ rõ. |
| Hold chín góc, antenna/routing/KLayout 0, LVS khớp sau full; L54/L55 | Có, dòng 123–143: RCX mới, chín góc, checker hoàn tất, diode/buffer DB và Magic đúng GDS. | Có, dòng 355–400: tương tự. Không được dùng câu “thêm đệm có lợi hold” thay cho đo min delay. |
| Điều cấm T043 và không sửa API nội bộ/ECO không công khai | Có, dòng 153–159. Chưa thấy đề xuất sửa RTL/SDC/SPEC/thư viện hay tắt checker cuối. Rủi ro sai trạng thái ở F1. | Có, dòng 412–421. OpenDB placement status có cơ sở công khai; không tự coi P1 là vi phạm điều cấm. |
| Báo cáo tách đã kiểm/chưa kiểm; không báo đạt khi chưa chạy | Có, nhiều cổng và mục nộp. Tuy nhiên câu “đã cô lập trọn vẹn” đang mạnh hơn bằng chứng có thể tái kiểm. | Có, dòng 323–325, 435–447; cũng dùng câu “không còn giả đoán” quá mạnh cho chuỗi chưa chạy. |
| Worktree/nhánh riêng, cùng commit gốc, phạm vi ghi, nguồn :ro | Có nhánh/worktree riêng, :ro, không main/push. **Chưa ghi hash commit gốc chung**; xem F10 về phạm vi file. | Có worktree/nhánh riêng ở dòng 340–341 và cấm ghi hướng khác; **thiếu mô tả đầy đủ cùng commit gốc/:ro cho full**; xem F10. |
| Đọc/probe tối đa hai container, mỗi container 8g, none/never | Có đầy đủ, còn yêu cầu xem docker ps; việc kiểm rồi chạy chưa chống đua giữa hai phiên. | Có, dòng 275–279; chưa có cơ chế giữ chỗ container chung. |
| Full một lượt/laptop qua flock, Claude cấp lượt; Magic không chồng flow | Có đầy đủ; Magic còn tránh probe nặng. | Có đầy đủ; điều kiện máy rảnh nên được thực thi bằng cùng cơ chế khóa. |
| Tổng 6 probe, 2/H; 4 full chung; dừng khi đạt, hết ngân sách hoặc ba hướng bị loại | Có; còn nói rõ lượt gãy/cứu hold tính ngân sách. Phân biệt dừng H1 với dừng cả đợt. | Có 6/2/4; chưa rõ lượt gãy cũng trừ ngân sách. Câu dừng vì riêng H1 chạm trần không thay được điều kiện ba hướng bị loại. |
| Nộp đủ reports, EXPERIMENTS, BAOCAO, RASOAT; image ghim, overlay=0 | Có; chi tiết collector, invocation và trần vòng tốt hơn. | Có; thiếu collector/đếm vòng nội bộ tường minh bằng A. Đường dẫn bằng chứng hiện sai. |

**Trả lời “có đủ mọi mục không”:** cả hai bao phủ các đầu mục bắt buộc trên giấy. **Chưa bản nào đạt mức đề thực thi nhất quán**; các lỗi F1–F4/F6 phải xử lý trước khi mở probe. Việc chưa commit dự đoán ở giai đoạn viết/rà đề không phải tự nó là vi phạm: chính phiên hiện tại bị yêu cầu không commit. Nhưng không được đánh dấu “đã đăng ký dự đoán trước giờ chạy” khi mới có lời hứa làm sau.

## 5. Phát hiện và mức ảnh hưởng

### F1 — A khóa/khôi phục sai tập cell, mức cao

`A:41,84` nói 16 macro LOCKED và 117.941 standard cell PLACED, rồi chỉ dẫn chuyển cả 117.941 sang FIRM và trả về PLACED. Đếm DEF ở mục 3 bác bỏ tiền đề đó. Nếu triển khai theo số đếm này, 81.085 cell vật lý vốn fixed có thể bị đổi trạng thái; nếu chỉ chọn PLACED, số đếm của đề không khớp. Đây là lỗi cụ thể trong thiết kế cơ chế, chưa phải sự cố đã xảy ra.

**Sửa:** lưu trạng thái gốc theo từng instance; chỉ đổi đúng tập ban đầu PLACED sang FIRM, khôi phục đúng tập đó; giữ nguyên mọi macro và cell fixed. Audit thêm `placement_status_before == placement_status_after` cho từng cell cũ. B làm đúng hơn ở lựa chọn tập 36.856, nhưng vẫn phải kiểm lại trên ODB, không hardcode số lượng.

### F2 — B không giữ đối chứng một thay đổi, mức cao

`B:205–206,300–303` ghi cha dùng margin 20/20. Cha thật dùng **40/40**. Chạy B nguyên văn sẽ đồng thời đổi cơ chế bảo vệ/reroute và đổi hai margin; không còn phép thử cô lập cơ chế như mô tả.

`B:307–315` còn cho đổi max_wire_length hoặc một margin, **kèm** displacement lớn hơn. Đó là hai biến nếu displacement khác Probe 1. Không được gọi cả gói là một thay đổi chỉ vì nằm trong một dòng Tcl.

**Sửa:** Probe 1 giữ 40/40, max_wire_length=0; chốt một giới hạn displacement từ phép đo nền. Probe 2 chỉ thay một trường cấu hình đã chỉ tên, giữ nguyên các trường khác. Nếu cần sửa lỗi kỹ thuật thì đó là lượt sửa kỹ thuật được ghi riêng và vẫn tính vào trần hai probe.

### F3 — Hai cách khởi tạo GRT chưa có cùng bảo đảm, mức cao

A dùng write/read guides và chấp nhận ghi nhận `collateral_wire_ripup_count`; B dùng một lần repair_antennas trên snapshot sạch để khởi tạo, rồi yêu cầu không mất wire/đổi guide ngoài target. **Hai lựa chọn này là khác biệt cơ chế thật**, không phải khác cách viết.

Test read_guides exit 0 trong JSON A chưa kiểm toàn chuỗi bảo toàn. P2 của B cũng mới là lập luận từ nguồn/binary, chưa có kết quả thử chuỗi H1. Không chọn A vì đã có exit 0, hoặc chọn B vì cam kết mạnh hơn. Đặt cổng so sánh guide hình học và wire trước/sau riêng từng bước, không chỉ kiểm còn tồn tại con trỏ wire. Nếu không thể giữ dây ngoài target thì ghi đúng số/thời điểm, bác bỏ phiên bản “giữ nguyên dây” và trình lại phạm vi; không tự chuyển sang chấp nhận collateral ở giữa lượt.

`-allow_congestion` là cờ công khai, tự nó không phải bỏ checker DRC/LVS/STA cuối. Nhưng không được che overflow hay coi cờ đó là bằng chứng khả năng route. Ghi số congestion và vẫn bắt buộc DRT hoàn tất, routing DRC 0.

### F4 — B có cổng trước DRT mạnh nhưng cần audit sau antenna, mức cao

`B:285–297` kiểm trước detailed_route. Sau đó còn vòng T040, có thể chèn diode và legalize/reroute. B chưa yêu cầu rõ lặp lại toàn bộ audit cell cũ ở ODB sau antenna như `A:101`.

**Sửa:** kiểm `(kết nối, master, location, orient, pin bbox, placement status)` ngay trước DRT **và sau antenna cuối**. Với nguồn VPWR/VGND, tách quy tắc khỏi net tín hiệu: cell mới cần được nối nguồn, nên không đòi tập chân nguồn bất biến toàn bộ. Đếm 34.727 net tín hiệu/clock bảo vệ và hai net nguồn riêng. Neo chức năng/parity, UNMAPPED=0, nguồn cell mới và disconnected pins cần là cổng thực thi, không chỉ mục trong báo cáo.

### F5 — B dẫn sai hồ sơ bằng chứng, mức vừa

`B:4–5,52,113` và các đoạn nộp trỏ `soc-T044-H1/probe1-probe2-diagnosis.json`, nhưng file hiện có ở **`SoC/reports/m6-l2/soc-T044-H1-alt/probe1-probe2-diagnosis.json`**. README B cũng còn gọi tên đề không có hậu tố alt. File d3-notes của T043-G chưa tồn tại trong cây hiện tại; A đã nêu thay thế, B chưa nêu.

**Sửa:** dẫn đúng bản/bằng chứng hoặc có manifest ánh xạ. Không sửa hai file đề trong phiên rà này.

### F6 — Dự đoán có thể chấm được, nhưng chưa có bảng dự đoán hiệu quả cụ thể

A có các chặn số 0 cho phạm vi/DRC/antenna và ≥0 cho timing, đồng thời yêu cầu bảng số slew/cap, buffer/diode, net đổi. B có mục tiêu 206/221 và 17.467 về 0, cùng cổng giảm vi phạm. Đây là các giả thuyết **có thể bác bỏ bằng số**.

Tuy nhiên, **cả hai chưa ghi dự đoán cụ thể số slew/cap còn lại sau Probe 1**, số buffer/diode dự kiến hoặc khoảng slack dự kiến. Các số 351/284, 350/229, 2499/9304 là nền; số 0 của tiêu chí cuối là mục tiêu/chặn, không thay cho dự báo hiệu quả của can thiệp. B chưa có khuôn dự đoán đầy đủ bằng A.

**Sửa trước chạy:** bảng cố định gồm điểm dự đoán hoặc khoảng số, ngưỡng chấp nhận, đơn vị, nhóm đo, thời điểm đo và cách chấm. Tách “DRT có hoàn tất không”, “cell/net có bất biến không” và “điện cải thiện bao nhiêu”. Giữ cả chỉ số toàn chip để phát hiện lỗi mới ngoài tập 269. Đăng ký và commit bảng cùng script/config/manifest; lưu HEAD, committer time, started UTC và exit gốc. Chỉ khi có lượt thật mới kiểm được quan hệ thời gian. Không tạo con số tùy ý trong bản rà để lấp chỗ trống cho người thực hiện.

### F7 — Chẩn đoán nguyên nhân mạnh hơn phần đã tái kiểm

Log gốc xác nhận DRT chết trên `_08989_`; nguồn DPL và hướng FN trong DEF hỗ trợ cơ chế mất hướng. Hai JSON còn cung cấp bbox và số 17.467 rất hữu ích. Nhưng phiên rà chưa tái đọc ODB/disassemble ELF, nên **chưa xác nhận độc lập “đã cô lập trọn vẹn”** như A:38 hay B:114. Đồng thời, A nói có thể DRT giải quyết congestion sau 64 vòng chỉ là khả năng cần thử, không phải bảo đảm.

A đếm 26.659 net theo chữ ký có orient; B đếm 26.356 theo mô tả orient/pin bbox. Hai số không thể hoán đổi làm cùng một baseline. Có thể tiêu chí chữ ký khác nhau, chưa đủ cơ sở kết luận một số sai. Cần xuất cùng danh sách net với các cờ riêng `master_changed`, `location_changed`, `orient_changed`, `pin_geometry_changed`, rồi tính hợp và giao. Chưa có script/output tái lập đầy đủ để giải thích chênh 303 net.

### F8 — B nhầm delay cell là tuần tự; cần phân biệt tải chức năng và diode

`B:154` ghi 266 tổ hợp/3 tuần tự sai theo kiểm DEF+Liberty ở mục 3.2. Điều này quan trọng khi phân tích hold và nguồn gốc tăng buffer của T043: delay cell là đối tượng có thể bị resize, không phải thanh ghi.

Khi hợp nhất, ghi rõ 1.342 tải gồm 314 tải chức năng và 1.028 diode. Tập loại khỏi dont-touch để resizer được tách tải phải xác định theo chân điện thực, còn tập neo tương đương bỏ diode. Không dùng chung tên “tải chức năng” cho hai tập khác nhau. B cũng không được coi nhóm “166 chỉ resize + 67 bỏ sót” là cố định sau khi driver đã khóa; cần đo lại tác động thật.

### F9 — Ngân sách ghi đúng trần, nhưng cách thi hành còn thiếu

A tốt hơn ở quy định probe/flow gãy cũng tính lượt và trần vòng bên trong: một repair_design, antenna gốc ≤4 vòng và antenna bổ sung ≤4 vòng. B chỉ ghi tối đa bốn vòng T040 ở nhiều chỗ, chưa chốt tổng số vòng của cả hai block và chưa nói rõ lượt gãy trừ ngân sách.

Hai bản đều nêu đầy đủ khóa full, RAM probe, image ghim và Magic tránh chạy chồng. **Chưa thể xác nhận đã tuân thủ tài nguyên trong các lần tra cứu của người viết**: JSON A tự khai flags, README B đưa lệnh mẫu, không có lịch container/telemetry đủ để chứng minh. Phiên rà không mở được Docker nên không xác nhận số container đang chạy.

Kiểm docker ps rồi chạy có thể bị đua giữa các phiên. Nên dùng hai slot khóa chung cho container, cùng khóa loại trừ Magic/flow theo quy tắc máy. Đây là cách thi hành giới hạn đã có, không phải thêm ngân sách. Sổ dùng chung phải tính cả H1/H2/H3 trước khi cấp lượt; không tự mặc định H1 được hai full chỉ vì có nhánh Probe 2/full thứ hai trong đề.

### F10 — Phạm vi ghi và điều kiện dừng cần thống nhất với yêu cầu gốc

YEUCAU:62–65 chỉ cho mỗi phiên ghi thư mục reports/AI của hướng mình, trong khi mục nộp lại yêu cầu EXPERIMENTS; hai đề còn dự kiến thêm script/config trong `SoC/openlane/soc/`. Đây là **điểm chưa thống nhất ngay trong quy tắc phạm vi**, không nên tự nhận rằng có chữ phê duyệt chung là tự động mở mọi đường dẫn.

Bản hợp nhất cần liệt kê rõ file thực thi H1 được phép tạo và cách điều phối cập nhật EXPERIMENTS dùng chung, cùng commit gốc của các worktree. Phiên rà này không vi phạm phạm vi đó: chỉ ghi file được Quân chỉ định.

Dừng riêng H1 sau hai probe thất bại là đúng ngân sách; không có nghĩa dừng toàn bộ T044 nếu H2/H3 vẫn còn ứng viên/ngân sách. Hai phép thử không cải thiện cũng chưa đủ chứng minh “trần vật lý” của mọi cách chèn đệm giữ floorplan. Phải phân biệt **hết ngân sách/cơ chế đã thử không đạt** với **bất khả thi vật lý đã chứng minh**. Không nới SPEC hoặc thêm ngoại lệ để đổi kết luận.

## 6. So sánh cơ chế và đề nghị hợp nhất

| Khía cạnh | A | B | Chọn cho bản hợp nhất |
|---|---|---|---|
| Tập sửa ban đầu | 269 net; có thể mở lên 320 ngoài clock | 269 net; dành 51 output macro cho H3 | Giữ 269 để không đổi hai hướng cùng lúc. Ghép H3 là lượt riêng có cha và dự đoán riêng. |
| Dont-touch instance | Toàn bộ trừ 1.342 tải, gồm driver | Chỉ 269 driver, không khóa tải | Ưu tiên cách tối thiểu của B trên đồ thị đã kiểm; audit mọi cell cũ. Khi đổi tập target phải đo lại cascade/tải, không tái dùng mù 269/1.342. |
| Khóa placement | place_cell với getOrigin, nhưng sai tập/trả trạng thái | setPlacementStatus trên tập PLACED | Dùng OpenDB công khai của B, lưu/khôi phục trạng thái gốc; nếu dùng place_cell thì giữ cảnh báo getOrigin của A. |
| Khởi tạo guide | write_guides/read_guides | repair_antennas một lần trên d42 sạch | Ưu tiên nghiên cứu P2 của B vì phù hợp mục tiêu giữ wire/guide; giữ trạng thái giả thuyết cho tới probe. Không trộn cả hai vào một chuỗi chưa kiểm. |
| Ký sinh để chọn sửa | placement, 40/40 | placement, 20/20 nhưng gọi nhầm là cha | Giữ **40/40 của cha thật**, thừa nhận placement không đo RC chi tiết. |
| Displacement | {50 20} µm | {50 50} µm, có thể tăng thêm | Chọn một giá trị trước Probe 1 theo khoảng cách tới site hợp lệ; không có bằng chứng hiện tại để khẳng định cặp nào đủ. |
| Bảo toàn wire/guide | Cho phép ghi nhận collateral | Cổng 0 collateral trước DRT | Dùng cổng B nếu vẫn tuyên bố giữ nguyên dây; chấm hình học canonical, không ID đối tượng. Thêm audit cuối của A. |
| Dự đoán và kiểm chứng | Quy định chỉ số đầy đủ hơn | Cổng cơ chế chi tiết hơn | Ghép cả hai, điền số hiệu quả trước chạy; không lấy baseline làm prediction. |
| Ngân sách/collector | Trần vòng và lượt gãy rõ hơn | Ít chi tiết hơn | Lấy A; thêm slot khóa tài nguyên và sổ chung được điều phối. |

**Bản nào chặt hơn:** B chặt hơn ở thiết kế phép thử bảo toàn placement/wire và giới hạn nhóm H1; A chặt hơn về hồ sơ dự đoán, kiểm cuối, trần vòng và tính lượt thất bại. Vì lỗi trạng thái của A có thể làm hỏng đúng bất biến H1, ưu tiên **B làm khung kỹ thuật**, sửa margin/đường dẫn/phân loại và lấy quy trình A. Đây không phải kết luận P2 của B đã chạy được.

Trình tự hợp nhất đề nghị, vẫn giữ tối đa hai probe H1:

1. Sửa F1–F10 trong đề thực thi, khai rõ phạm vi file và hash cha. Đo nền, vị trí legal, tải diode/chức năng và đường hold qua target. Chốt **một** chuỗi GRT công khai và một bộ tham số.
2. Trước Probe 1, đăng ký giả thuyết kỹ thuật và điện bằng số, commit script/config/manifest/dự đoán; xác nhận chưa tiêu tag/ngân sách. Probe dùng d42 :ro, không dựng lại d. Giữ 269 net, placement estimates, 40/40 và max_wire_length=0.
3. Audit sau khởi tạo router, sau repair, sau placement, trước DRT; nếu sai thì dừng ngay. Nếu qua, DRT → antenna → audit cell/nguồn/neo → RCX mới ba góc → STA chín góc. Phần sau điểm gãy giữ “chưa kiểm”.
4. Probe 2 chỉ dùng cho một sửa đổi đã cô lập: sửa lỗi chuỗi **hoặc** đổi một tham số điện, không đồng thời mở 320 net/tăng margin/tăng displacement. Đăng ký dự đoán mới, giữ nguyên dự đoán cũ và tính lượt gãy.
5. Chỉ đề nghị full khi probe đạt cổng, có phân bổ trong bốn lượt chung và phê duyệt của Claude. Full giữ checker gốc; ứng viên đạt điện vẫn phải Magic ngoài macro trên đúng GDS cuối. Phương án ghép H2/H3 không được miễn probe/cổng hoặc tự tăng trần chung.

## 7. Kết luận về điều cấm và phần chưa kiểm

### Đã kiểm

- Đã đối chiếu từng đầu mục bắt buộc, chỉ ra thiếu nhất quán thay vì đánh đồng bố cục với đạt kỹ thuật.
- Đã tra nguồn chính thức đúng commit cho placement status, DPL, resizer, repeater và GRT. Không thấy đề nào đòi sửa RTL, firmware, SPEC, SDC, config mặc định, floorplan/macro hay giới hạn thư viện; không thấy yêu cầu vá binary/API nội bộ hoặc bỏ checker cuối.
- Đã kiểm log/Tcl/config T043: lỗi DRT-0218, 206/221 net ngoài target, audit thiếu orient, margin cha 40/40.
- Đã tính lại nhóm vi phạm từ CSV, trạng thái/hướng/kết nối và tổng diode/buffer từ DEF; đọc Liberty để bác phân loại ba delay cell là tuần tự.
- Đã kiểm hash các ODB nguồn có sẵn. Đã kiểm đường dẫn B và xác nhận d3-notes được yêu cầu chưa có trong cây này.
- Phiên rà chỉ đọc nguồn/tài liệu có sẵn và ghi file này; không mở container, flow, probe sửa, Magic; không commit/push, không sửa NOTES hay file đề.

### Chưa kiểm

- Không tái thực thi kiểm ODB bằng OpenROAD, help/body Tcl trong image ghim hoặc giải mã ELF: `docker ps` báo `permission denied while trying to connect to the docker API at unix:///var/run/docker.sock`; máy không có lệnh openroad trong PATH. Không lách quyền hoặc xin chạy flow.
- Vì vậy chưa tái xác nhận độc lập số 17.467 cell đổi hướng, 26.659/26.356 net, 145 net không chạm guide, các bbox sau placement, số guide/wire từng net hoặc hành vi place_cell trên bốn hướng.
- Chưa xác nhận P2 giữ sạch routes/wire/guide trên thiết kế đầy đủ, các điểm chèn buffer có chỗ legal, đủ nguồn, DRT hoàn tất, antenna 0, RCX/STA mới hoặc hold chín góc sau sửa.
- Chưa có bảng dự đoán H1 đã điền và commit trước started để xác thực; chưa kiểm lịch tiêu ngân sách H1/H2/H3 trên toàn máy, cùng commit gốc các worktree hoặc lịch RAM/container của hai người viết.
- Chưa chạy KLayout/LVS/Magic trên ứng viên H1; không có số signoff H1 nào được công nhận từ phiên rà này.

**Kết luận tuân thủ:** trên văn bản chưa thấy chủ ý làm các việc bị cấm, nhưng không thể xác nhận thực thi tuân thủ chỉ từ cam kết. B có mâu thuẫn cụ thể với quy tắc một thay đổi; A có lỗi thao tác trạng thái cần chặn. Chưa có cơ sở cho phép chạy nguyên văn một trong hai đề hoặc tuyên bố H1 đạt/không thể đạt về vật lý.

## 8. Dấu vết đầu vào để tái kiểm bản rà

| File | SHA-256 lúc rà |
|---|---|
| `AI/T044-YEUCAU.md` | `d502f78fcc342c0a8cdb45b907aab1edfe279b84d3cccc2165f2160def131b75` |
| `AI/T044-H1-DE.md` | `3739041c398b5aca72b4b63344e25aca503de6139651cc247777817944fe9e4a` |
| `AI/T044-H1-DE-alt.md` | `005dd1b60daad9210077b28aaaee02f6b1fae24c7beb295fcadbce926dc61b28` |
| `soc-T044-H1/drt0218-and-api-audit.json` trong reports | `fce0b3d2c14f23b49d80f0e1c303c928311eec2d72e566636ac4f121c71414e0` |
| `soc-T044-H1-alt/probe1-probe2-diagnosis.json` trong reports | `6783ac3c3a3428cadaa07925a8970968d289eaf32e34e0c237bf054a01909000` |

Lệnh kiểm chủ yếu: `cat`/`nl`/`sed`/`rg` để đọc nguồn; Python `csv`, `json`, `re`, `hashlib` để đếm và đối chiếu các file có sẵn; `git status --short`, `git log -1`; web tra các đường dẫn nguồn công khai ở mục 2. Không gọi runner/test/flow. Lệnh Docker duy nhất là kiểm danh sách container và thất bại trước khi có thể đọc trạng thái daemon. Một lần thử đọc nguồn bằng urllib trong shell thất bại DNS; đã dùng web để tra nguồn, không lưu file tải về.

Kiểm phạm vi sau khi ghi: `git diff --stat` và `git diff --check` không có thay đổi tracked; `git status --short` chỉ thêm `AI/T044-H1-RASOAT-DE.md` so với trạng thái đầu phiên. Năm hash đầu vào trong bảng trên giữ nguyên. Kiểm riêng file rà untracked không có khoảng trắng cuối dòng hoặc dấu xung đột merge. Không chạy test thiết kế vì đây chỉ là rà tài liệu.

## Quyết định của Claude, 2026-11-18

**DUYỆT CÓ ĐIỀU KIỆN: chỉ Probe 1 của `AI/T044-H1-DE-merged.md` (một probe, không full).**
Căn cứ: đọc mục 4.3 (chuỗi P2) và mục 5.2 (dự báo Probe 1) của đề hợp nhất, tóm tắt F1–F10
trong bản rà này và mục 6 của nó. Chưa đọc kỹ mục 3, 6, 7, 8, 9 của đề hợp nhất;
điều kiện C1 bù phần đó. Đây là duyệt đề, không phải kết quả.

Điều kiện, thiếu một điều thì không chạy:
- C1. Người thực hiện đọc toàn bộ đề hợp nhất và các mục F1–F10 trước, ghi vào báo cáo mục
  nào đề hợp nhất chưa trả lời; nếu gặp mâu thuẫn trong đề thì dừng và báo Quân, không tự chọn.
- C2. Commit cục bộ (không push) gồm runner, config, manifest, bảng dự báo số và hash cha,
  với committer time trước `started` của lượt chạy (như D4); không có commit này thì không chạy.
- C3. Probe 1 dùng đúng chuỗi mục 4.3, một cơ chế khởi tạo; không đổi sang `write_guides`,
  `read_guides`, GRT toàn chip hay chấp nhận collateral giữa lượt. Gãy ở bước nào thì dừng ở đó,
  mọi số phía sau ghi CHƯA KIỂM, không gán 0.
- C4. Tài nguyên: một flow/probe một lúc, container `--network=none --pull=never --memory=8g`,
  nguồn `:ro`; khóa `flock ~/.openlane.lock`; không chạy cùng Magic; không mở container thứ hai.
- C5. Dừng ngay và báo nếu: RAM khả dụng dưới 1 GiB **và** swap đã dùng trên 14 GiB (ngưỡng
  này thay cho ngưỡng cũ của lượt Magic, xem báo cáo T042 mục Magic), hoặc cổng audit trước DRT
  không qua.
- C6. Không dùng Probe 2 cho đến khi Claude đọc kết quả Probe 1.

**Không duyệt ở đây:** flow đầy đủ, bất kỳ probe thứ hai nào, H2 (kỳ vọng tối đa bớt 1 chân mỗi
loại theo chính dự đoán của đề, không đáng một lượt full), H3 (còn hai chặn trùng với chuỗi
khởi tạo guide của H1; chỉ xem xét sau khi Probe 1 cho biết chuỗi này chạy được hay không).

Kỳ vọng thực tế (ghi để không đọc kết quả sai): dự báo thành công của Probe 1 chỉ giảm khoảng
1–10% số chân ở `max_ss`; (e) cần về 0. Probe 1 là phép thử cơ chế, không phải đường tới (e).

### Chấp nhận entry cô lập và điều kiện C7, Claude, 2026-11-18 (sau commit `56d3071`)

**CHẤP NHẬN** `SoC/reports/m6-l2/soc-T044-H1/experiments-entry.md` làm đăng ký cô lập cho đúng
một lượt: tag `soc-T044-H1-1`, Probe 1, cha T042-d stage42. Đây là quyết định điều phối theo mục 7
của đề hợp nhất; entry chưa cần tích hợp vào `EXPERIMENTS.md` trước chạy, tích hợp sau khi có kết quả.
Ngân sách toàn T044 vẫn chưa kiểm từ sổ điều phối; Probe 1 tính một lượt của H1 khi bắt đầu
init/repair/place/route.

Claude đã kiểm: thông điệp hai commit không có dòng ghi công AI; committer time `8c3ee55` là
2026-11-18T19:26:32+07:00 và `started` còn null; `prediction.md` sao đúng bảng 5.2; entry và
supervisor khai đúng các giới hạn tài nguyên và dừng; các commit chỉ chạm thư mục
`soc-T044-H1/`, `AI/NOTES.md`, `AI/T044-H1-BAOCAO.md`; file mới lớn nhất 409 KB, không `runs/`.
Claude chưa kiểm: nội dung Tcl và script chạy.

**C7 (thêm):** trước khi chạy Probe 1, Codex B (không phải bên viết) rà chỉ đọc
`source/repair_electrical_t044_h1.tcl`, `supervise_t044_h1.py`, `run_t044_h1.sh`,
`flow_t044_h1.py` và `config-T044-H1-1.json` so với mục 4 của đề hợp nhất, ghi vào
`AI/T044-H1-RASOAT-CHAY.md`; chỉ khi kết luận không có lỗi chặn mới chạy. Nếu có lỗi chặn thì sửa,
commit mới (committer time trước `started`), rà lại, rồi chạy. Sửa trước khi chạy không tính là
probe.

### Quyết định về B3 (diode trong vòng antenna), Claude, 2026-11-18 (sau commit `84ecaa2`)

Căn cứ: `AI/T044-H1-BAOCAO.md` mục 9 (Codex A) và `AI/T044-H1-RASOAT-CHAY.md` B3. `repair_antennas`
của OpenROAD đúng commit ghim chèn diode rồi tự legalize trong cùng một lời gọi; runner không có
cơ chế công khai đã duyệt để chụp vị trí diode trước legalize, nên kiểm delta ≤225 µm cho diode
không triển khai được. Claude chưa tự đọc lại nguồn OpenROAD; dựa vào đọc của Codex A và B.

**MIỄN riêng kiểm delta 225 µm cho diode sinh trong vòng antenna của Probe 1, KHÔNG miễn các mục sau:**
1. Mọi cell cũ giữ nguyên master, vị trí, hướng, trạng thái (audit cell cũ như đã sửa ở B2).
2. Diode mới đặt hợp lệ theo `check_placement` sau mỗi vòng và ở cuối.
3. Tổng diode cuối ≤ 2.587 (trần của đề) và không xóa/resize diode cũ.
4. Ghi vị trí cuối từng diode mới mỗi vòng (không phải delta so với seed), để đo sau.
5. Delta ≤225 µm vẫn bắt buộc cho bộ đệm do `repair_design` sinh (seed lấy được).

Lý do: đường legalize của antenna là đường chạy sẵn của nền T040 (2.499 diode); H1 không đổi nó, và
bất biến cần bảo vệ của H1 là cell cũ, không phải vị trí diode. Đây là nới lỏng một cổng, ghi để
không bị đọc như tuân thủ nguyên văn mục 5.1: kết quả Probe 1 phải ghi "delta diode: không kiểm,
đã miễn theo quyết định này". Nếu Probe 1 thất bại vì diode dịch bất thường thì ghi là hiện tượng,
không dùng quyết định này để biện minh.

Cần làm: Codex A sửa `h1_require_antenna_seeds` và audit để thực thi đúng các điểm 1–5 (diode không
cần seed), cập nhật regression, tạo lại manifest, commit cục bộ; Codex B rà lại theo C7 (B1–B4, N1,
và điểm miễn này) trước khi chạy. Quyết định này không áp dụng cho Probe 2, flow đầy đủ, H2, H3.

### Quyết định sau Probe 1, Claude, 2026-11-18 (sau commit `8045a36`): cho phép Probe 2 với phạm vi trình lại

Căn cứ: `AI/T044-H1-BAOCAO.md` mục 12 (Codex A). Claude chưa kiểm lại ODB hay log gốc.
Kết quả Probe 1 theo báo cáo: đã đi qua init P2, repair (38/269 target tách, 46 buffer mới, delta tối đa
8,47 µm theo X và 22,29 µm theo Y, đều ≤225), placement, incremental GRT (overflow 0/0/0) và DRT chính
(routing DRC 0, DRT-0198 hoàn tất); gãy ở cổng post-drt vì 101 net ngoài target đổi wire (5 trong 578
clock, 7 trong tập 221 của T043). Cell cũ: 0 đổi master/vị trí/hướng; guide, terms, PDN của net bảo vệ
không đổi. Các dự báo trước DRT (net tách 18–72, buffer +22..88, delta ≤225) nằm trong khoảng.
Đây là lần đầu chuỗi đi tới hết DRT, khác hai probe T043.

Nguyên nhân phổ biến (giả thuyết, chưa chứng minh): DRT chính định tuyến lại wire của một số net kề
vùng sửa dù guide của chúng không đổi, nên cổng "0 net bảo vệ đổi wire" không thể giữ khi dùng DRT.
Theo mục F3 của bản rà đề: khi không giữ được wire ngoài target thì ghi đúng số và thời điểm, bác
phiên bản "giữ nguyên dây", trình lại phạm vi; không chấp nhận collateral giữa lượt. Nay trình lại.

**CHO PHÉP Probe 2 (lượt thứ hai và cuối của H1), tag `soc-T044-H1-2`, cha T042-d stage42, với phạm vi mới:**
- P2.1 Bác phiên bản "giữ nguyên dây ngoài target". Cổng post-drt không còn abort vì `wire` của net bảo vệ đổi;
  thay bằng đo: ghi tên, số lượng và clock/không-clock của mọi net bảo vệ đổi wire, đối chiếu với 101 của Probe 1.
- P2.2 Giữ nguyên mọi cổng cứng khác: cell cũ (master, vị trí, hướng, trạng thái), terms/ports/guide/PDN của net
  bảo vệ, 0 net/pin antenna cuối, routing DRC 0, đủ audit sau antenna, miễn B3 chỉ cho delta diode.
- P2.3 Cổng điện cuối (sau antenna, RCX ba RC, STA chín góc) thay cho cổng wire: không có chân vi phạm slew/cap
  mới ngoài tập của d42 trên net bảo vệ hoặc cell cũ (đếm theo tên chân, chín góc); setupmin ≥4,0 ns và holdmin
  ≥0,010 ns, 0 path âm mỗi góc; slew/cap trên 5 net clock bị đổi wire không xấu hơn d42 (từng chân). Vi phạm bất kỳ
  điều nào là FAIL, kể cả khi số tổng giảm.
- P2.4 Dự báo mới, ghi số trước giờ chạy, gồm: số net bảo vệ đổi wire (dự báo hợp lý nhất: đúng 101 vì DRT seed 42
  cố định; ghi cả dự báo "khác 101" nếu bên thực hiện có lý do), số chân vi phạm mới (dự báo), và các hàng 5.2 cũ.
  Commit trước `started` như D4. Giữ nguyên cấu hình/chuỗi của Probe 1 ngoài cổng wire; không đổi tham số điện.
- P2.5 Mọi quy tắc tài nguyên, C5, flock, một container, không Magic, không Probe 3, không flow đầy đủ giữ nguyên.
  Cần rà độc lập (Codex B) mã đổi cổng trước chạy; đổi cổng sau khi thấy kết quả Probe 1 là rủi ro dịch mục tiêu,
  nên bản rà phải ghi rõ cổng nào đã nới, vì sao, và cổng nào mới thay vào.
Không duyệt: Probe 3, flow đầy đủ, H2, H3, Magic. Nếu Probe 2 qua mọi cổng thì mới xin Claude duyệt một flow đầy đủ.

Kỳ vọng thực tế: dự báo cũ chỉ giảm 1–10% số chân ở max_ss; (e) cần về 0. Probe 2 kiểm xem cơ chế có cho kết quả
điện thật hay không, không phải đường tới (e).

### Giao thức đánh giá offline Probe 2, Claude, 2026-11-19 (ghi trước khi đọc số điện)

Sự cố: Probe 2 (tag `soc-T044-H1-2`, started 17:26:10 UTC, exit 1 lúc 18:43:31 UTC) đi qua Repair, DRT chính,
CheckAntennas, TrDRC, DisconnectedPins, WireLength, FillInsertion, CellFrequencyTables, FinalAudit, RCX cuối
và STAPostPNR, rồi sập trong cổng điện cuối: `ValueError: Clock constrained pin coverage changed`
(`audit_electrical_t044_h1.py:106`). Supervisor và phiên Codex A chết lúc khoảng 18:02 UTC (hết hạn mức);
giám sát C5 do watcher tạm từ 18:20 UTC; 18:02 đến 18:20 không có giám sát. Kết quả RCX/STA nằm ở
`SoC/reports/m6-l2/soc-T044-H1/runtime/`. Tag `soc-T044-H1-2` đã dùng; không dùng lại.

Trạng thái hình thức của lượt: **cổng điện cuối sập, kết quả chính thức của Probe 2 là FAIL do sập cổng.**
Việc dưới đây là đánh giá sau chạy trên dữ liệu đã lưu, không phải thí nghiệm mới, không thay đổi trạng thái FAIL,
và không tự động mở flow đầy đủ.

Giao thức (cố định trước khi đọc số điện):
- E1. Không chạy lại Probe 2, không chạy flow/Docker/Magic, không sửa runtime. Chỉ đọc file đã lưu.
- E2. Trước khi đọc bất kỳ số slew/cap/setup/hold nào: chẩn đoán lỗi sập, in đúng hai tập chân clock (d42 tham chiếu
  và đo mới) và hiệu đối xứng giữa chúng, ghi nguyên văn. Chưa kết luận gì về điện ở bước này.
- E3. Sửa cổng điện bằng một thay đổi nhỏ: thay `raise ValueError` thành ghi nhận không-sập (danh sách chân chênh,
  cờ `clock_coverage_changed=true`), giữ nguyên mọi ngưỡng P2.3. Commit script đánh giá và báo cáo chẩn đoán
  E2 **trước** khi chạy đánh giá điện. Không đổi ngưỡng nào (setupmin ≥4,0 ns, holdmin ≥0,010 ns, 0 path âm,
  không chân vi phạm mới theo tên, 5 net clock không xấu hơn d42 từng chân).
- E4. Chấm từng hàng `prediction.md` của Probe 2 ĐÚNG/SAI/CHƯA KIỂM. Hàng cần dữ liệu không có thì CHƯA KIỂM.
  Nếu hai tập chân clock khác nhau thì P2.3 phần clock ghi "độ phủ thay đổi: không so sánh được từng chân"
  kèm danh sách chênh, không tự quy là PASS hay FAIL; phần còn lại của P2.3 vẫn chấm bình thường.
- E5. Báo cáo ghi rõ: (i) cổng điện sập do lỗi trong mã cổng mới viết sau Probe 1, (ii) đánh giá này là sau chạy,
  (iii) khoảng hở giám sát 18:02 đến 18:20 UTC, (iv) các đầu ra của supervisor (finished, container_shutdown_confirmed,
  collector) được tái tạo thủ công và ghi như vậy.
- E6. Claude quyết định bước tiếp theo (flow đầy đủ hay không) sau khi đọc báo cáo; không ai tự mở.
