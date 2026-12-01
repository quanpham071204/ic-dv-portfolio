Tôi đổi ưu tiên từ **(i) sang (iii): đề nghị đóng T052 với kết quả chưa có ứng viên đạt, giữ T042-d; nếu nghiên cứu tiếp thì ưu tiên phép đo riêng trước khi thiết kế ứng viên mới.** Tôi vẫn giữ lập trường không amendment chỉ để hợp thức hóa H-B hiện tại.

Về codexA, tôi chưa tìm thấy lỗi verdict trọng yếu. Có hai điểm thiếu rõ ràng:

- **Số latency thiếu nhãn công thức.** `+0,028910 ns` là `max(cur) − max(base)`; latency theo công thức `gates:918` là `+0,019597 ns`. JSON lưu riêng hai số này. Kết luận “chưa chứng minh cải thiện clock” vẫn đúng. [B600.v2.json:6779](/home/quanpham071204/t052-fix4-I5B-scratch/evaluation/B600.v2.json:6779)
- **Đề xuất đo riêng chưa tách đủ tác động DRT và repair.** Flow thực hiện `repair_antennas` rồi gọi lại `detailed_route`; nếu chỉ đo topology cuối thì chưa biết chiều dài thay đổi do DRT đầu hay do repair. Cần đăng ký đo trước repair và sau từng vòng. [repair_antennas_post_drt.tcl:42](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/openlane/soc/repair_antennas_post_drt.tcl:42)

Điểm A đúng mà tôi chưa nhấn mạnh đủ là **giữ T042-d không đồng nghĩa xác nhận thêm signoff antenna SRAM**. Checker bỏ chân thiếu gate area khỏi dữ liệu kiểm theo gate; kết quả “0 vi phạm” không chứng minh coverage đầy đủ. Giới hạn ấy phải được công bố cả khi dùng nền làm kết quả cuối. [AntennaChecker.cc:463](/home/quanpham071204/t052-fix4-I4A-scratch/attempts/attempt-2/fix2-analysis/sources/AntennaChecker.cc:463)

Tôi cũng tính lại chi phí: số **0,338 giờ** của A đúng khi cộng runtime các tiến trình; **0,252 giờ** của tôi đúng khi cộng bốn `runtime.txt`. Hai số đo khác nhau; cả hai chưa phải tổng Docker giờ hay dự toán H-B. Vì vậy, không nên lấy **0,50 giờ/cặp** trong V1 của tôi làm ngân sách được duyệt.

Lý do đổi ưu tiên là phép đo riêng có thể phân biệt sai lệch GRT→DRT trước khi thay thêm placement. Tuy nhiên, **35/51 stub vượt ngưỡng hiện tại chưa chứng minh DRT chắc chắn FAIL**, còn DRT không tự bổ sung model antenna SRAM. [Báo cáo đóng:101](/home/quanpham071204/t052-fix4-R-scratch/T052-I5I7-DONG.md:101)

Tôi khuyến nghị Quân theo thứ tự:

1. **Chốt đóng T052 trong phạm vi đã thử**, giữ T042-d với 351 slew/284 cap và tiêu chí 10(e) chưa đạt; bảo toàn dự đoán, gates, r1/r2 và verdict lịch sử.
2. Nếu muốn học tiếp, chuẩn bị đăng ký phép đo riêng: input/SHA, C và B600 cùng quy trình, đủ 51 stub trước/sau repair, DRC/connectivity, RCX khớp topology cuối, guard annotation, coverage antenna và ngân sách còn lại. Thiếu model SRAM vẫn ghi CHƯA KIỂM.
3. **Quân cần đồng ý nhánh đo và phạm vi chạy cụ thể trước khi chạy.** Tag, full flow và Magic cần đồng ý riêng; chấp nhận hồ sơ đo không tự cho phép tất cả các bước đó. [Hồ sơ quyết định:199](/home/quanpham071204/t052-fix4-R-scratch/T052-I5I7-DONG.md:199)
4. Dùng kết quả đo để quyết định có mở hướng placement sát chân SRAM hay không. Nếu chọn lại H-B với hook sau bước 39, **amendment cần Quân quyết riêng**; kết quả thăm dò không tự trở thành PASS T052.

Phiên này chỉ đọc và tính bằng Python; không tạo/sửa file hoặc chạy EDA.

DONE-codexB-V2