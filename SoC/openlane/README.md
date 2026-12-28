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

## Kết quả mới nhất — lượt 35 (mặc định từ 2026-12-28)

Lượt 35 = lượt 22 + sửa derate 5% trong `nna/pnr.sdc`, `nna/signoff.sdc` +
`SYNTH_STRATEGY` `AREA 3` + `GRT_ANTENNA_MARGIN` 65. Sạch, có derate 5%:
setup +1.2762 ns, hold +0.0769 ns, slew/cap/antenna/DRC/LVS 0, cell
76636.0 µm². Các lượt 03–26 chạy với derate 0% do lỗi chia số nguyên; tính
đúng derate thì lượt 22 trượt setup −0.7987 ns (`reports/m6/run-22-derate/`).

## Lượt 22 (mặc định 2026-11-14 đến 2026-12-28, chưa có derate)

Lượt 22 = cách gom cụm cây clock của lượt 19 (`CTS_SINK_CLUSTERING_SIZE` 9,
`CTS_SINK_CLUSTERING_MAX_DIAMETER` 100) + nhân bản bộ đệm clock sau CTS
(`nna/cts_split.tcl`, gắn vào qua `nna/cts.tcl`) + `GRT_ANTENNA_MARGIN` 80.
Sạch: setup +0.2807 ns, hold +0.0613 ns, slew/cap/antenna/DRC/LVS 0, cell
92327.3 µm². Không dây nào có hơn 10 tải thật (không đếm diode).

`run_nna.sh` gắn `nna/cts.tcl` đè lên script CTS của image theo mặc định;
`NNA_CTS_OVERLAY=0` để chạy lại các lượt 01–20 đúng như cũ. Các lượt 15–23
chạy trên máy cloud, cùng image và cùng bản PDK; lượt 15 lặp lại lượt 14 và
ra đúng mọi số kiểm cuối. Lượt 24–26 thử lấy lại biên setup bằng ba tham
số của flow; lượt 24 sạch nhưng setup bằng lượt 22, hai lượt kia hỏng slew
và setup, nên lượt 22 vẫn là mặc định. Chi tiết: `EXPERIMENTS.md`.
Chạy từ `SoC/`: `bash openlane/run_variant.sh TAG` (mặc định đọc `nna/config.json`).

### Lịch sử: lượt 11a–14

| Lượt | Setup ns | Hold ns | Slew/cap | Antenna dây/chân | Cell µm² | Flow exit |
|---|---:|---:|---:|---:|---:|---:|
| 11a | +0.6543 | +0.0454 | 0/0 | 4/6 | 83068.4 | 0 |
| 11b | +0.9713 | +0.0745 | 20/2 | 0/0 | 101121 | 2 |
| 12 | +0.5706 | +0.0452 | 0/0 | 3/3 | 87264.9 | không biết |
| 13 | +0.5667 | +0.0464 | 0/0 | 2/2 | 87517.7 | không biết |
| 14 | +0.3638 | +0.0455 | 0/0 | 0/0 | 91874.4 | 0 |

Bộ kiểm vật lý 14: **PASS**. Cấu hình 14 là mặc định đến 2026-11-14, sau đó được lượt 19 thay.
Chi tiết: [`../../AI/T031-M6-KETQUA.md`](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/AI/T031-M6-KETQUA.md).

## Chạy một biến thể và kiểm kết quả

```sh
bash openlane/run_variant.sh TAG openlane/nna/variant-TAG.json
python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-TAG --check
python3 openlane/test_analyze_run.py
python3 openlane/test_run_variant.py
```

Mỗi tag dùng một lần. Wrapper lưu cấu hình/SDC, log, mã thoát thật của flow,
thu báo cáo và phân tích từng dây. Thành công yêu cầu cả flow và bộ kiểm
đều qua; collector thất bại thì dừng. Lượt 11a chứng minh exit 0 của flow
không đủ: antenna vẫn có thể vi phạm. Analyzer kiểm đủ góc trong resolved.json
và từ chối PASS khi thiếu metric, báo cáo hoặc mã thoát.
`--slew-limit` chỉ để chẩn đoán số liệu cũ, luôn không chứng nhận signoff.

Variant và run trung gian bị Git bỏ qua. Khi tái lập một biến thể đã lưu,
chép `reports/m6/run-TAG/input-config.json` về cạnh `nna/config.json`, rồi
khôi phục các file SDC từ `pnr.sdc`/`signoff.sdc` của báo cáo vào đúng tên
`dir::...` mà cấu hình chỉ định. Chọn tag mới để giữ bằng chứng cũ.
Giới hạn slew PNR của 11a/12/13 là 0,50 ns; signoff vẫn 0,75 ns.
Lượt 09 lỡ dùng 0,60 ns ở signoff: số slew không so trực tiếp với các lượt khác.
