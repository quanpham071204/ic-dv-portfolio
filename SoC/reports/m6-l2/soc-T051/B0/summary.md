# T051 — Bàn giao B0 offline (codexA)

B0 có verdict **PASS theo hợp đồng runner**, chỉ H8 áp dụng. Đây là kết quả
harness offline, chưa là kết quả sàng lọc toàn chuỗi hoặc duyệt 10(e).

- Dựng mới manifest **324 root / 620 chân**, nền **351 slew / 284 cap**;
  bốn nhóm dài/ngắn/macro/clock **250/19/51/4**, whitelist **16 logic + 3 delay giữ nguyên**.
- Replay report d với cache: **2664 bộ, 0 mới, 0 mất**; đối chiếu thêm CSV chín góc.
- P2: **2563 bộ; 357 mới trên 99 chân; 458 bộ nền mất**.
- **15/45 UNKNOWN clock lịch sử**, từng cặp có hai tập tên và regression_count=null.
  UNKNOWN này tách khỏi metric unknown của B0 (=0); mọi số ứng viên vẫn chưa đo.
- Tái hiện **46 giao khóa** bằng snapshot runtime T045 và giao drivers/loads.
- Collector dùng bbox chân thật: **1725 lượt cell, 176 macro dữ liệu, 3 macro clk0, 5 IO**;
  **0 đầu mút không xác định**. Hai IO nguồn được ghi rõ ngoài tập đầu mút tín hiệu.
- Manifest d36/d39 lấy terminal từ DEF thực, đủ324 neo; `_16400_` d36 chỉ có
  `_36213_/X` và `wire1563/A`, không mang11 diode của d42 vào phép sửa trước DRT.
- **36 report nền clock/hold cũ** chưa có độ phủ bank5 cần thiết:
  latency/skew/hold **null — CHƯA KIỂM, pending B2**. Plan vẫn giữ QC.
- **314 đường dẫn:sha256** đã băm/kiểm lại, đủ4 input T050,
  state/view d29/36/39 (cùng d42/d52 và view hỗ trợ), Liberty/LEF gốc,
  nguồn replay/gate/flow và helper import nội bộ. Prediction/plan/parser/hash đã sẵn trước đăng ký.

Tự kiểm: **365 kiểm tra PASS**, bao gồm cổng B0, check_plan,
check_inputs/source_pin_check của runner, hash toàn bộ nguồn, bảy argv print-only,
compile trong RAM và các ca thiếu phủ/marker/DEF, null/bool/NaN/sai số đếm.
Đây là tự kiểm của người làm; chưa có rà độc lập codexB.

Lần dựng parser cuối (chỉ thời gian lệnh đó, không phải toàn bộ B0):

```text
elapsed_seconds=15.61
max_rss_kib=1880292
exit=0
```

Snapshot môi trường ở `B0/preflight.json`: quota chính chủ do runner cung cấp
**codexA88% / codexB71%**, lúc chụp nguồn mới10,016534s; RAM khả dụng
**25611358208 byte**, swap dùng0 byte; đọc `/proc/locks` không thấy shared lock bị giữ.
Bảy thư mục run chưa tồn tại. Container/image hiện tại **null — CHƯA KIỂM** trong worker;
runner chịu trách nhiệm Docker và phải kiểm lại quota/RAM/khóa trước bước tiếp theo.
Không reset hoặc thay đồng hồ150 phút của runner.

Lỗi/cách xử lý: bỏ phép len(vd-vd), so cache thật; sửa hiểu nhầm
`driver_load_overlap` là tập thay vì số đếm; giữ đủ session khi thu lỗi shell;
thêm nhánh lỗi B0 xuất null/CANNOT-VERIFY để tránh để lại PASS cũ chưa niêm phong.
Chi tiết: `B0/offline-errors.json`.

Đã kiểm chỉ nguồn lưu và harness offline. Chưa kiểm dry/binding/EDA, STA mới bank5,
CTS600, site/pin-access, QS/QU/QC/G40, biến đổi/timing/RCX/DRC/antenna/equivalence
ứng viên, mô hình/cận phần dư/H7/H9/full2. Các số này **null — CHƯA KIỂM**.
Cận60/60 vẫn cần giảm291/224; về25/25 cần326/259, chưa có phép đo để xét.

Chưa tạo hashes.json đăng ký, commit, push, tag hoặc marker lifecycle cho phase sau.
Không sửa runner, RASOAT, NOTES, thiết kế hoặc run cũ. Giữ **T042-d351/284**;
10(e) chưa đạt; quỹ chung **2full+1Magic chưa mở**.
