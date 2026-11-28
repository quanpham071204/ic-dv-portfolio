# Nguồn API và giới hạn bằng chứng

Binary đã tự băm: OpenROAD edf00dff, ELF
2ee1647f9c6a35f290c44230314b670f3fa138a88a6b0c48e705d4e60483a45c.
`bindings.json` ghi body Tcl thật, danh sách binding công khai và trạng thái ODB.
`image-inputs.json` băm ELF, base.sdc, thư viện, SPEF đối chứng và script trong image.

Đã đọc nguồn chính thức đúng commit:

- [GRT GlobalRouter.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp): haveRoutes nạp guide; repairAntennas có nhánh initFastRoute khi chưa khởi tạo hoặc đã có dây chi tiết. Đây là cơ sở chọn P2, chưa chứng minh no-op trên d42.
- [DPL Opendp.tcl](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/dpl/src/Opendp.tcl): scalar displacement225 quy đổi theo width/height site bằng phép chia nguyên; body Tcl trong image được lưu độc lập.
- [dbWireCodec.h](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/include/odb/dbWireCodec.h) và [dbWireCodec.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/odb/src/db/dbWireCodec.cpp): decoder công khai; RECT gồm bốn delta liên tiếp, junction index do getter công khai trả. Dùng dbWire.getData chỉ đọc để giải mã khi SWIG không có output typemap cho bốn int tham chiếu. Không truy cập `_db*` hoặc ghi wire trực tiếp.

Audit hash hình học sắp xếp segment/patch/via/terminal; guide lưu cả lớp đầu/cuối.
Manifest raw ở runtime/ ghi mọi instance/pin/status/cờ/kết nối và geometry hash.
Dữ liệu raw này không commit. Audit không thay DRT hoặc checker disconnected.
Đo nhánh dùng điểm bám bbox chân và đường centerline ngắn nhất, không là chứng
minh pin access hợp lệ; các stage39/41 không có RCX/STA mới trong phiên này.

`repair-net-flags.csv.gz` và `placement-net-flags.csv.gz` là danh sách chung
34.996 net, các cờ master/location/orient/pin geometry độc lập. Bảng tổng hợp
được bổ sung bằng tổng/hợp hai bộ cờ trên chính CSV. Ngoài target, sau placement:
hợp(master,location,orient)=26.659; hợp(master,location,pin bbox)=26.356; chênh303.
Đếm toàn chip lần lượt26.919/26.605; không trộn số toàn chip với số bảo vệ.

Các selfcheck chỉ đổi dictionary Python trong RAM để kiểm nhánh abort, không
đổi ODB hoặc gọi init/repair/place/route. Không dùng chúng làm kết quả P2.

Guide audit so hợp hình học chữ nhật theo từng routing layer (kể cả span tới
via-layer), bỏ khác biệt do bản ghi trùng hoặc chia cùng một hình thành nhiều
hộp. Hai selfcheck thêm xác nhận biểu diễn trùng/chia hộp không tạo collateral
giả, nhưng một khe hở hình học thật phải bị phát hiện. Wire hash giải mã
segment/extension/patch/via/terminal và bỏ thứ tự serialization, không so DB ID.
