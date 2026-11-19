# Gói chuẩn bị ECO 1 — soc-T045-1

Chặn rà độc lập và DUYỆT thực thi còn bật trong `allocation.json`. Chưa chạy EDA.
Cha stage07 được đăng ký bằng hash B; dữ liệu cha sau filler cũ chỉ là lịch sử,
xem `historical-evidence.md`. Điện cha mới **chưa đo**.

Tái lập kiểm host từ gốc repo:

```bash
python3 -B SoC/reports/m6-l2/soc-T045/source/prepare_t045.py
python3 -B SoC/reports/m6-l2/soc-T045/source/regression_t045.py
python3 -B SoC/reports/m6-l2/soc-T045/source/regression_lifecycle_t045.py
```

`prepare` chỉ ghi hồ sơ stage07/selector/site/initial state riêng, cấm sau started;
không tạo baseline điện giả. `manifest_t045.py` tạo manifest một lần; không tự
lấy băm mới để chấp nhận input đổi. `--refresh-review` chỉ cập nhật allocation
có quyết định mới, giữ mọi input đóng băng khác; không tự gỡ chặn. Theo cập nhật
yêu cầu lần 2, năm tài liệu rà/quyết định không đóng băng; hash được ghi vào
invocation.json lúc bắt đầu chạy. Đường rà độc lập là AI/T045-RASOAT-DE.md.
Nếu sửa source sau đăng ký, cần một phiên đăng ký mới được rà rõ, không dùng
refresh-review để hợp thức hóa source đổi.

Khi được rà/DUYỆT mới, bên điều phối lưu quota chính chủ vào
`runtime/quota.json` (checked_at, official_source, worker_account, review_account,
window_remaining_seconds≥7200, sufficient_remaining=true, reset_at), không khóa/token.
Preflight đòi mẫu quota ≤5 phút; commit tất cả source/config/prediction/manifest
trước started với thời gian committer thật, không đặt/lùi giờ.

Lệnh thực thi tương lai (không gọi trong phiên chuẩn bị):

```bash
bash SoC/reports/m6-l2/soc-T045/source/run_t045.sh --launch
bash SoC/reports/m6-l2/soc-T045/source/run_t045.sh --status
```

Launcher dùng setsid, stdin đóng, PID file `runtime/supervisor-launch.pid`.
`--status` kiểm PID/start_ticks/boot_id/PGID/SID của controller/guardian/client.
Hai tiến trình giữ **cùng open-file-description flock** qua fd thừa kế; guard
canh C5/heartbeat, chỉ cleanup đúng owner. Lỗi inspect/stop/owner giữ khóa.
Controller mất thì guardian dọn; guardian mất thì controller tiếp quản cleanup.
Nếu cả hai mất, marker active bền ngăn lượt T045 mới; dùng
`python3 -B .../source/supervise_t045.py --reconcile` để đối chiếu process/owner/CID
và dọn dưới khóa trước khi mở việc khác. Lệnh này có Docker thật, không dùng trong
regression host. Không cam kết sống qua mất máy hoặc cả hai bị giết cùng lúc.

Chuỗi dừng ở STA cuối, không gồm signoff/full. STA cuối ghi FAIL/UNKNOWN/DATA_ERROR
và giữ state_out thật; collector chấm lại cùng gate, trả exit1 khi thiếu/chưa đạt.
Không mất báo cáo STA chỉ vì độ phủ clock khác nhau. Baseline mới stage07 chạy
RCX3RC/STA9góc trước mutation, ghi delta với lịch sử; FillInsertion chuẩn nằm
sau ECO, trước final audit/RCX/STA. Cổng cell cha giữ cả7.414 decap cũ.

Đầu ra regression dưới `offline-gates/` có expected, actual, hash input, mã nguồn
được manifest băm và stdout/exit. Host fixture lifecycle không chứng minh daemon
Docker, binary OpenLane/OpenROAD hay C5 trên container thật. Không tuyên bố(a)–(e).
