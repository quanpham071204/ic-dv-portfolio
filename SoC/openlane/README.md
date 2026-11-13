# OpenLane cho NNA (M6, Level 1)

Chạy từ `SoC/` trong WSL với Docker Desktop đã bật WSL integration:

```sh
bash openlane/run_nna.sh --run-tag m6-50mhz-01
```

Script dùng image OpenLane 2.3.10 khóa bằng digest, gắn riêng thư mục SoC
vào `/work` và PDK vào `/pdk`. `NNA_PDK_ROOT` mặc định là `/tmp/soc-m6-pdk`;
đổi biến này sang nơi lưu lâu dài nếu cần giữ PDK sau khi dọn `/tmp`.
OpenLane tự tải bản PDK nó yêu cầu nếu chưa có. Không cần Python/Tk trên host.
Mỗi lần chạy mới dùng tag mới để giữ bằng chứng của lần trước.

`nna/config.json` dùng top `nna`, ba file RTL gốc, sky130A / sky130_fd_sc_hd,
clock `clk` 20 ns (50 MHz) và core utilization 35%. Các góc timing tiêu chuẩn
được lấy từ PDK; không rút gọn thành chỉ góc typical. File `resolved.json`
của mỗi run ghi đầy đủ cấu hình thực tế và chín góc PVT/RC.

Kết quả trung gian nằm ở `nna/runs/<tag>/` (Git bỏ qua). Báo cáo chọn lọc và
log kiểm nền nằm ở `../reports/m6/`. Phải đọc số liệu hậu routing, DRC, LVS,
setup và hold trước khi kết luận; clock mục tiêu không phải Fmax đo được.

Nguồn hướng dẫn:
- [OpenLane Docker trên Windows/WSL](https://openlane2.readthedocs.io/en/stable/getting_started/common/docker_installation/installation_win.html)
- [Cấu hình và kết quả flow](https://openlane2.readthedocs.io/en/stable/getting_started/newcomers/index.html)
- [Các góc timing](https://openlane2.readthedocs.io/en/stable/usage/timing_corners.html)

## Thu bằng chứng và kiểm tra

Từ SoC/, lượt 02 trả mã container 2 (`docker wait b6d7ee2b39ca`). Flow
không tạo final/; error.log rỗng. Có đủ báo cáo hậu routing và state của bước
cuối, nên thu bằng tùy chọn tường minh, ghi nguồn trong summary:

```sh
python3 openlane/collect_reports.py openlane/nna/runs/m6-50mhz-02 reports/m6/run-02 --command-exit-code 2 --state openlane/nna/runs/m6-50mhz-02/76-misc-reportmanufacturability/state_out.json
python3 openlane/collect_reports.py openlane/nna/runs/m6-50mhz-01 reports/m6/run-01 --command-exit-code 127
python3 openlane/test_collect_reports.py
```

127 của run-01 là mã wrapper phiên trước lưu lại, không xác nhận mã container.
Nếu không biết mã gốc, bỏ `--command-exit-code` để lưu null. `--check` trả lỗi
khi metric thiếu/có vi phạm hoặc mã lệnh không phải 0. Collector không sửa run.
`sta/` giữ đường setup/hold và checks từng góc; `artifacts.json` ghi hash/size
GDS và các artifact. File nén lớn chỉ giữ cục bộ, bị Git bỏ qua; clone repo
không tự có GDS, phải chạy lại flow. `resolved.json` giữ cấu hình thực tế,
`input-config.json` (nếu có) giữ cấu hình đầu vào ngắn. Nhật ký thử:
[EXPERIMENTS.md](EXPERIMENTS.md); bảng số liệu: [comparison.md](../reports/m6/comparison.md).

## Kết luận sau lượt 03

M6 tổng thể **FAIL**. Lượt 03: STA ở 50 MHz qua đủ chín góc, worst setup
+3,2604 ns, hold +0,1061 ns; DRC/LVS 0. Còn slew 26, cap 1, antenna
9 net/11 pin. Đọc `../reports/m6/run-03/summary.json` và `comparison.md`.
Mã thoát 2; không có final/, thu bằng `--state` như lượt 02, thay 02 bằng 03.
Bản max.rpt/min.rpt trong Git chỉ trích đường đầu tiên; bản đầy đủ ở archive cục bộ.
Chưa có bản sạch toàn bộ. Không chạy lượt 04 để chừa quota theo yêu cầu Quân.
