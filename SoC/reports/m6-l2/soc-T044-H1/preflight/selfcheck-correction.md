# Lỗi selfcheck trước commit

Lượt mở rộng sáu selfcheck trả exit1 tại assert dòng31 của selfcheck_t044_h1.py.
Fixture xóa guide chỉ thay guides=[], chưa thay guide_via. Câu PASS trong báo
cáo đã được viết trước khi đọc mã thoát, nên đã nối đính chính vào báo cáo.
Đã sửa fixture thành xóa cả hai biểu diễn, thêm gate metadata nhất quán.
Đây là kiểm dictionary Python, không gọi OpenROAD mutation, không tính probe.
Kết quả chạy lại nằm trong audit-selfcheck.json và selfcheck-final.log.
