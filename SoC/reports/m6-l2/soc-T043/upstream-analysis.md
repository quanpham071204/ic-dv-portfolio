# Tra nguồn sau lỗi probe1 (đọc, không sửa thiết kế)

Cùng commit OpenROAD `edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6`.
Đã mở lại nguồn upstream 2026-11-17; không dùng bản mới hoặc coi upstream
thay thế phép thử binary. Hash ELF trong `baseline/api-source-verification.json`.

- [RepairDesign.cc dòng178–240](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/RepairDesign.cc#L178): vòng công khai khởi động cập nhật ký sinh tăng dần, lọc dont-touch/clock/constant, rồi gọi repair từng net.
- [GlobalRouter.cpp dòng213–220](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp#L213): haveRoutes nạp guide từ DB; việc có guide không tự chứng minh cập nhật tăng dần sẽ thành công.
- [GlobalRouter.cpp dòng4330–4400](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp#L4330): updateDirtyRoutes có thể mở rộng tập net vì congestion và phát GRT232 khi vẫn overflow2D. Điều này không chứng minh tập thay đổi thực của process đã gãy.
- [EstimateWireParasitics.cc dòng251–279](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/EstimateWireParasitics.cc#L251): nguồn global_routing dùng estimateRC, khác với RCX sau dây chi tiết.

Log thật xác nhận lỗi xảy ra trong lần repair_design, trước REPAIR_END;
không chạy tới global_route -start_incremental do script gọi sau repair.
Không lồng tracker thủ công quanh resizer. Có1000 dòng warning GRT0026
trước khi bị giới hạn in, nên không coi guide-count5152 là bằng chứng đầy
đủ về route/pin attachment. Chưa chứng minh congestion thật, trạng thái
khởi tạo guide hoặc tác động resize là nguyên nhân gốc. Không thử thêm
sửa/init/GRT ngoài ngân sách hoặc tự đổi phương pháp của D1.
