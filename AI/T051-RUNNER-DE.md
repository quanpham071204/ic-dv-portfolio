# T051 — Đề viết runner chuỗi `AI/run_t051_sangloc_all.sh` (codexB viết, codexA rà)

Ngày 2026-11-21. Quân chốt: đẩy việc sang các AI, Claude chỉ duyệt cuối. Đây CHỈ là việc viết script bash; không chạy sàng lọc, không docker/openlane/magic, không tạo tag, không commit/push.

## Việc của codexB
Viết `AI/run_t051_sangloc_all.sh` thực hiện đúng `AI/T051-DE.md` (đọc toàn bộ, đặc biệt mục 3, 5, 7, 8). Dùng làm mẫu: `AI/run_t050_sangloc_all.sh` (cấu trúc merge → preflight → phase worker → cổng → ... → rà → commit danh sách file tường minh → push) và `AI/run_t048_sangloc_all.sh`. Yêu cầu:
1. Chuỗi tuần tự đúng mục 5 của đề: B0 offline → dry-T051 → BASE → C600 → QS → QU → QC → G40+mô hình; bước trước PASS mới mở bước sau; mỗi cổng đọc file kết quả (verdict.json) theo schema nêu trong đề, không tự suy; cổng dừng cứng mục 7; thiếu file/số = CHƯA KIỂM = dừng, không bao giờ coi là 0.
2. Worker mặc định codexA, người rà kết quả codexB (đúng đề); `T051_WORKER=codexB` đảo vai trước khi chạy. Không gọi agy (mô hình agy chỉ qua biến `AGY_MODEL`, mặc định tắt).
3. Preflight: nhánh `claude/keen-ptolemy-87e1d3`, cây sạch, hash đầu vào đã đăng ký (lấy đúng danh sách từ đề/T050 preflight), các tag của T051 (liệt kê trong đề) chưa tồn tại, Docker rỗng, khóa `~/.openlane.lock` rảnh, RAM đủ, hạn mức Codex ghi vào log (thiếu số = null, dưới ngưỡng an toàn thì dừng ở ranh giới bước).
4. Kiểm đăng ký trước: `prediction.md`, `gates.json`, plan, parser, hash phải được commit TRƯỚC `started` của dry-T051; mọi cổng sau kiểm lại hash; lệch thì FAIL.
5. Ràng buộc kỹ thuật: L54 (OOM/exit/đo), L62 (flock giữ tới khi container dừng, supervisor độc lập), L64 (dry-run có thật trước khi tiêu tag), L65 (không `exec > >(tee)` cộng `wait` trần; chờ theo PID hoặc thăm dò nhãn docker/khóa); log `>>"$LOG"` với `LOG=$HOME/t051-sangloc.log`; khóa thư mục `~/.t051-sangloc.lockdir`; mỗi tag dùng một lần, timeout theo đề; không ghi khóa/token; không tự báo "đạt"; không dòng ghi công AI trong commit; push cuối chỉ nhánh trên.
6. Nếu một chi tiết trong đề không đủ để viết (ví dụ tên file/schema), chọn phương án chặt hơn và ghi giả định ở đầu script (chú thích tiếng Anh); đừng bịa số hay đường dẫn không có trong đề.
7. Chạy `bash -n AI/run_t051_sangloc_all.sh`; chạy shellcheck nếu có (nếu không có thì ghi "chưa chạy"); thử bằng Python/bash các đoạn cổng với file giả (PASS khi hợp lệ, FAIL khi hash lệch/thiếu file).
8. Ghi `AI/T051-RUNNER-BAOCAO.md` (≤ 60 dòng, tiếng Việt): file đã tạo, kết quả kiểm thật, giả định, điểm chưa kiểm. Dòng cuối `T051-RUNNER: DONE`. Không sửa file nào khác ngoài hai file trên.

## Việc của codexA (rà, sau codexB)
Đọc `AI/T051-DE.md` và `AI/run_t051_sangloc_all.sh`; kiểm từng cổng/hash/tag trong script đối chiếu đề (trích dòng), tìm chỗ script có thể tiêu tag khi chưa đủ điều kiện hoặc coi thiếu số là 0, chỗ chờ có thể treo (L65), chỗ không giữ khóa (L62). Chỉ đọc; không sửa script. Ghi `AI/T051-RUNNER-RASOAT.md`; dòng cuối `T051-RUNNER-REVIEW: PASS|FAIL|CANNOT-VERIFY`.
