# T048 B0 — dừng offline, 2026-11-20

Kết luận: **FAIL offline ở B0.3**, theo mục 5 và 7 của `AI/T048-DE.md`.
Không có K nào qua; không chọn cơ chế chạy. `b0-gate.json.K` và `mechanism` là null.
`m1_cluster=cpu-1` chỉ là kết quả áp quy tắc đếm neo lên bản đồ, chưa chạy m1.

## Đã kiểm

- B0.1: Docker rỗng, flock trống, image đúng digest, PDK đúng commit `0fe599b2…`, RAM khả dụng 23 GiB.
  Đủ các file bắt buộc; netlist d và s2 cùng SHA-256 `b2923de8…0ba4`; ba script đo ghim không sửa.
  Nguồn và hash đầy đủ: `preflight-b0.json`; kiểm lại sau: `postflight-b0.json`.
- B0.2: 22718 cell tổng hợp được xét; 518 cell chung; K1 gán 169, K2 gán 226.
  Tất cả tên đã gán có trong synthesis và DEF s2-23; phân loại đủ 250 liên kết; không cell hai cụm.
  Đích nằm trong cửa sổ, trên lưới site và row sau cutrows, không trùng site hoặc chồng cell cố định.
  Chưa kiểm legalization hay chồng bề rộng giữa các cell được dời; trần đăng ký bỏ qua sức chứa/legalization.
  `cluster-map-K1.json` giữ bản K1; `cluster-map.json` là bản K2 cuối cùng đã thử, không phải K được chấp nhận.
- Cận dưới bố cục d: 122/122 liên kết hai bank có L tối thiểu >600 µm.
- Hiệu chuẩn B0.3 trên bản sao s2-23 không sửa khớp số đã commit: ánh xạ/L=250/250,
  N600=217, vòng=110, p95=2777,465 µm, tổng L=358310,188 µm; HPWL và clock cũng khớp.
  Nguồn: `calibration-s2-23.json`, `calibration-s2-23-check.json`.
- Mỗi K chạy đúng một lần trên bản sao s2-29; DEF sửa chỉ ở `/home/quanpham071204/t048-scratch/`.
  Đo bằng CLI `recalibrate_b06.py` và `collect_screen.all_net_measure` qua `collect_t048.py`.
  Các invocation/stderr và hash bản sao được giữ; không chạy Docker/OpenLane/Magic.

| Cổng B0.3 | Ngưỡng | K1 | K2 |
|---|---:|---:|---:|
| Số cell dời lý tưởng | báo cáo | 169 | 226 |
| G2: N600 (/250) | ≤50 | 207 — FAIL | 207 — FAIL |
| G3: vòng (/250) | ≤25 | 93 — FAIL | 84 — FAIL |
| G4: p95 (µm) | ≤550 | 2779,7225 — FAIL | 2779,7225 — FAIL |
| C1: HPWL/d29 | ≤1,080 | 1,312171775 — FAIL | 1,358866361 — FAIL |
| T2: net toàn chip >600 | ≤739 | 1167 — FAIL | 1223 — FAIL |
| Net vòng toàn chip (T1, chỉ báo cáo tại B0) | s2-29:288 | 334 | 333 |

Mỗi trần vẫn ánh xạ/L xác định 250/250; toàn chip không có net không xác định ở stage29.
Nguồn: `ideal-K{1,2}.json`, `ideal-K{1,2}-allnet.json`, `ideal-K{1,2}-gates.json`.
Ngữ cảnh tính C1/T2 của B0.3: d29 HPWL=1993760,55 µm; s2-29 N600 liên kết=217,
net toàn chip >600=744. Mức giảm liên kết là 10, nên T2=744−0,5×10=739.
`ideal-context-d29.json` chỉ đo mẫu số HPWL cho C1; không thay thế hiệu chuẩn đầy đủ d29 ở B0.4.

## Vì sao luật cụm không đưa được nhóm lớn vào hành lang

Cả 122 liên kết hai bank có neo flop được xếp **chung**, ở cả K1 và K2, và cả 122 vẫn L>600.
Trong đó 43 liên kết có flop chạm cả bốn cụm CPU; 79 liên kết có flop chạm cả tám cụm CPU/tensor.
Theo luật đăng ký, cell chung không được dời. K2 chỉ thêm 57 cell và không được phép gán lại 518 cell chung.
Không mở K3, không nới fanout16 hay thay luật gán sau khi thấy số.

## Sự cố/giới hạn phép đo đã ghi, không chạy lại

Lệnh collector bổ sung trên bản sao s2-23 trả **exit2**, đã lưu tại
`calibration-s2-23-allnet-invocation.json`; 250 liên kết vẫn khớp hoàn toàn.
Đo mọi net ở GPL không xác định hai net `_19448_`, `_19454_`: chân HI của tie-cell
`_42166_`, `_42172_` nằm trong thân macro ở DEF gốc. Chẩn đoán bằng `terminal`/`link_length`
trên đúng hai net, không tính lại toàn bộ phép đo, không đổi luật đầu mút, không chiếu chân cell ra ngoài.
Giữ N600/vòng toàn chip s2-23 là null; 916/283 là số trên tập con, không dùng làm cổng.
Nguồn: `calibration-s2-23-allnet.json`, `calibration-s2-23-allnet-diagnosis.json`.
Phép hiệu chuẩn được yêu cầu ở B0.3 là tập 250, đã khớp; không đặt thêm cổng toàn chip ở stage23.
C1/T2 dùng stage29 đã legalize và xác định đầy đủ; không dùng số tập con stage23.

## Chưa kiểm

- B0.4: chưa hoàn tất sáu baseline; hiệu chuẩn d29 (250/250, vòng≥225, N600≥200) là null / CHƯA KIỂM.
- B0.5: chưa introspection trong image, chưa đọc trạng thái/orientation/đầu ra DEF của bước đặt;
  chưa viết/chạy flow, hai cấu hình, dryrun hay runner T048; chưa chọn builtin/fallback.
- B1: không viết prediction, không có commit đăng ký dự đoán.
- Chưa chạy m1/c1, chưa kiểm cơ chế giữ chỗ, DPL/CTS/GRT ứng viên; chưa RTL test mới, điện, RCX,
  STA signoff, LVS, KLayout DRC hay Magic. Không báo hook đạt hay đạt 10(e).

Ngân sách: `dry-T048-c1` 0 lần; `soc-T048-m1` 0 lần; `soc-T048-c1` 0 lần;
0 flow đầy đủ, 0 Magic, không push. Dừng theo đề, giữ T042-d; quyết định tiếp theo thuộc Claude + Quân.
