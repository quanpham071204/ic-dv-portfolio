# T051 dry — thu kết quả codexA

Kết quả **CANNOT-VERIFY**; dừng tại dry, không đủ điều kiện mở BASE.
Đã chạy parser offline đúng commit `b36119fba73fa5c584a2c88ec7988f6344af4254`;
SHA256 `95c7f84327123e6334a7615bf6bac4e0a822fbe266c64f32898a090bb83ee5cd`.
Metric và trạng thái cổng giữ nguyên đầu ra parser; chỉ bổ sung nguồn/SHA256 và đối chiếu lifecycle.

- Đăng ký 05:27:43 UTC < started 05:27:58.758466 < finished 05:28:05.989606 ngày 2026-11-22.
- Container exit=1, đã dừng; timeout=false, OOMKilled=false, kernel OOM=false, C5=false.
- Thời gian 7,231747534 giây (0,120529126 phút), dưới 40 phút/tag.
- RSS đỉnh lấy mẫu 359,19921875 MiB; bộ nhớ container đỉnh lấy mẫu 279,8 MiB.
  Hai mẫu RAM: MemAvailable thấp nhất 25.579.843.584 byte, SwapUsed cao nhất 0 byte;
  không chạm điều kiện C5. Snapshot kernel trước/sau giống nhau; không có dòng OOM mới.
- Kiểm offline 15 file khóa trùng seal và blob commit; seal cũng trùng commit.
  started/finished/parents có cùng 76 hash cha, đều khớp registry; request d36 dùng view cùng step và metrics rỗng.
  Không đọc lại run d để băm nguồn hay chứng minh topology trong phiên thu dry.
- Inspect ghi đúng image ghim, network=none, memory=8GiB, UID:GID=1000:1000,
  nguồn /work và /pdk chỉ đọc, /out được ghi, rootfs chỉ đọc; argv đúng dry.

Lỗi thực: `Bad branch loads`, `insert_t051.py:225`, gọi từ `dryrun_t051.py:156`.
Guard kiểm loads không rỗng, cùng net và không phải OUTPUT; không có giá trị từng
điều kiện tại runtime nên nguyên nhân sâu hơn=null — CHƯA KIỂM. Không kết luận lỗi SWIG hay topology khi thiếu log.
Dừng trước `worker.json` source0 và `observations.json`; d42/source1 không có output.
`flow-capabilities.json` và `dir()` chỉ chứng minh có thông tin capability, không chứng minh probe hoàn tất.
Xử lý: giữ nguyên mã và tag, lưu lỗi/nguồn/SHA256; không retry, fallback hoặc mở tag cứu.
Việc sửa cần giao riêng: ghi tên/ID terminal/net/kiểu pin trước guard rồi xác minh nguyên nhân;
phiên này không thực hiện sửa hay thử EDA.

| Cổng | Trạng thái dry |
|---|---|
| H1 | CANNOT-VERIFY: không observations/marker hoàn tất, exit=1 |
| H5 | CANNOT-VERIFY: PG/reconnect/placement/reload/view/guide chưa đủ chứng cứ |
| H8 | PASS do parser trả về; đối chiếu thêm hash/đăng ký và hồ sơ B0 trong commit; không suy PASS topology |
| H2/H3/H4/H6/H7/H9 | CHUA-KIEM theo applicability dry |

15 metric probe=null — CHƯA KIỂM. Parser ghi unknown=16 do đếm cả placeholder
unknown trong danh sách thiếu; đây không phải 16 root lỗi hay 15 cặp clock lịch sử.
Không có số vật lý hợp lệ trượt ngưỡng để ghi FAIL; exit lỗi là CANNOT-VERIFY.
Bank5/resetn/macro/sink hai cạnh, marker/corner/độ phủ, hậu kiểm topology: null — CHƯA KIỂM.
C600 checkpoint36/sink-map324, các mẫu 9 góc và mô hình324: null — CHƯA KIỂM;
không tạo hồ sơ hay marker cho các phase chưa chạy. H7/H9 của dry giữ CHUA-KIEM.
Mọi dự đoán ứng viên vẫn CHƯA KIỂM; không đổi prediction/gates/plan/hash.
Tổng phút B0+tag+mô hình và quota hiện tại=null — CHƯA KIỂM trong phạm vi dry.
Giữ T042-d lịch sử 351 slew/284 cap; phần dư ứng viên/cận60/60=null — CHƯA KIỂM.
Không tự duyệt 10(e); không mở quỹ 2 full+1 Magic.

Nguồn chi tiết và SHA256: `collection-audit.json`, `measure.json`, `verdict.json`.
Không sửa AI/T051-RASOAT.md, runner hay file đã khóa; không commit/push.

Lỗi khi ghép hồ sơ offline: assert phát hiện finish() đếm lại unknown đã tổng hợp.
Đã truyền lại unknown=null cho finish() đã khóa, kiểm kết quả cuối trùng collect gốc
(16 mục thiếu, 15 probe null, không FAIL số). Không sửa parser hoặc chạy lại tag.
