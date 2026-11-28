# T048 — Báo cáo sàng lọc hook phân cụm cell theo bank

Ngày 2026-11-20; người làm: Codex B. Phạm vi phiên này: **chỉ B4 trên bằng chứng đã có**.
Kết luận: **FAIL offline tại B0.3**, theo mục 5–7 của `AI/T048-DE.md`; giữ T042-d, không mở m1/c1.
K1 và K2 đều trượt G2, G3, G4, C1, T2. Chưa có phép thử hook thực tế, không kết luận đạt tiêu chí (e).

## Nguồn và trạng thái runner

Mọi đường dẫn rút gọn `R/...` dưới đây có gốc tuyệt đối:
`R=/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T048/`.
Đề: `/home/quanpham071204/soc-teleport/AI/T048-DE.md`; bằng chứng B0 đã commit cục bộ tại `ef3c5cfe19290e15c6a6cb378178058a85a0bf97`.
Log `/home/quanpham071204/t048-sangloc.log:8–9`, lúc 13:34:33 UTC: `gate A (files): FAIL`, `gate A=FAIL gate M=SKIPPED`.
Phase A exit 0 chỉ là mã thoát phiên làm việc; `R/b0-gate.json.status=FAIL` mới là kết quả cổng.
Lỗi kiểm config `FileNotFoundError` trong log do chưa tạo config sau khi dừng B0.3; không phải một lượt ứng viên thất bại.
Phiên B4 chỉ đọc file/Git, kiểm số học/hash và viết bốn tài liệu được giao; không Docker, tag, hook hoặc đo lại bằng collector.

## B0 — từng mục, lỗi và giới hạn

| Mục | Kết quả có bằng chứng | Nguồn |
|---|---|---|
| B0.1 | Hồ sơ trước chạy: Docker rỗng, khóa trống, RAM khả dụng 23 GiB; image/PDK đúng; đủ file, ba tag chưa tồn tại | `R/preflight-b0.json` |
| B0.1 bảo toàn | 17/17 hash đầu vào giữ nguyên sau B0; netlist d/s2 cùng SHA `b2923de8e741a56a976ebcc1adfae06c02fdb8d516bf9772e432484d3b5c0ba4` | `R/postflight-b0.json` |
| B0.2 | Xét 22718 cell; 518 cell chung; K1 gán 169, K2 gán 226; phân loại 250/250 liên kết; 0 cell hai cụm, 0 site trùng, 0 chồng cell cố định | `R/cluster-map-K1.json`, `R/cluster-map.json`: `checks` |
| B0.3 hiệu chuẩn | Bản sao s2-23 không sửa: ánh xạ/L 250/250; N600=217, vòng=110, p95=2777,465 µm, tổng L=358310,188 µm; 8/8 đối chiếu khớp | `R/calibration-s2-23.json`, `R/calibration-s2-23-check.json` |
| B0.3 trần | Hai K đều FAIL, xem bảng cổng; DEF sửa chỉ ở `/home/quanpham071204/t048-scratch/` | `R/ideal-K{1,2}-def-audit.json`, các JSON ideal |
| B0.4 | null — **CHƯA KIỂM** sáu baseline và hiệu chuẩn đầy đủ d29; chỉ có mẫu số HPWL d29 và ngữ cảnh s2-29 phục vụ B0.3 | `R/b0-gate.json.baseline_d29_calibration`, `R/ideal-context-{d29,s2-29}.json` |
| B0.5 | null — **CHƯA KIỂM** introspection/binding/flow/dryrun/config; chưa chọn builtin/fallback | `R/b0-gate.json.mechanism`, `R/b0-diagnostics.md` |
| B0.6 | FAIL; K=null, mechanism=null; dừng trước B1 | `R/b0-gate.json` |

Collector bổ sung trên s2-23 trả **exit 2**: net `_19448_` và `_19454_` không xác định do chân HI của tie-cell
`_42166_`/`_42172_` nằm trong thân macro ở DEF GPL gốc. Nguồn: `R/calibration-s2-23-allnet-invocation.json`,
`R/calibration-s2-23-allnet-diagnosis.json`, `R/calibration-s2-23-allnet.json`.
Đã chẩn đoán riêng hai net ở B0, giữ N600/vòng **toàn chip s2-23 = null / CHƯA KIỂM**, không chạy lại, không chiếu chân cell ra biên.
Các số 916/283 trên tập con không dùng chấm cổng. Hiệu chuẩn yêu cầu trên 250 liên kết vẫn khớp; C1/T2 lấy stage29 xác định đầy đủ.
Vì các cổng B0.3 đã đo đủ và trượt, kết luận là FAIL offline; lỗi phép đo bổ sung không đổi kết luận thành CANNOT-VERIFY.
Tra cứu phụ `AI/_nhom` ở B4 báo không có thư mục; không dùng nó làm bằng chứng, không sửa hoặc tạo tài liệu nhóm.

## Cơ chế và định nghĩa cụm thực tế

**Chưa chọn cơ chế**: `K=null`, `mechanism=null`. Cơ chế chính trong đề là `Odb.ManualGlobalPlacement` đặt sau GPL,
nhưng chưa dựng/chạy `SoCT048`; không suy trạng thái đặt, orientation hay đầu ra DEF từ mô tả biến.
Căn cứ lịch sử duy nhất được trích ở đây: `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/dryrun-final-audit.json`,
`matches[83]`, nguồn image `openlane/steps/odb.py:937`:
`description="A dictionary of instances to their global (non-legalized and unfixed) placement location."`
Đây là mô tả đã lưu của T047, không thay cho B0.5 T048; builtin/fallback và tác dụng giữ chỗ **CHƯA KIỂM**.

Đã thử offline K=1 rồi K=2, fanout tối đa 16, bỏ clock/reset/tie; không có K được chấp nhận.
CPU cụm j ghép bank j/j+4; tensor ghép bank j+4/j; cell chạm nhiều cụm giữ ở GPL.
x bắt đầu bốn cột: 119,60/965,08/1810,56/2656,04 µm; cửa sổ rộng 683,10 µm;
y CPU=[546,22;830,48], tensor=[2267,98;2552,24] µm; đích trải trên site 0,46×2,72 µm và row còn lại.

| Cụm | K1: mức 1 | K2: thêm mức 2 | K2: tổng |
|---|---:|---:|---:|
| cpu-0 | 34 | 26 | 60 |
| cpu-1 | 15 | 0 | 15 |
| cpu-2 | 17 | 0 | 17 |
| cpu-3 | 15 | 0 | 15 |
| tensor-0 | 34 | 27 | 61 |
| tensor-1 | 16 | 1 | 17 |
| tensor-2 | 18 | 0 | 18 |
| tensor-3 | 20 | 3 | 23 |
| Tổng | 169 | 57 | 226 |

Nguồn: `R/cluster-map-K1.json` và `R/cluster-map.json`: `cluster_counts`, `assignments`, `windows_um`.
Bản `cluster-map.json` là K2 cuối cùng đã thử, không phải K đã chọn. Cả hai có 518 cell chung không dời.
`m1_cluster=cpu-1` chỉ là chọn theo số liên kết đủ neo (7, lớn nhất), không phải kết quả m1.
122/122 liên kết hai bank có neo flop chung: 43 chạm 4 cụm CPU, 79 chạm 8 cụm CPU/tensor; cả 122 vẫn L>600 ở hai trần.
Nguồn phân loại: hai bản đồ cụm và `R/b0-diagnostics.md`; K2 không được gán lại cell chung.
Cận dưới bố cục d: 122/122 liên kết hai bank >600 µm (`d_two_bank_lower_bounds` trong bản đồ cụm).
Chưa kiểm legalization, sức chứa hoặc chồng bề rộng giữa các cell dời; kiểm site/row không chứng minh placement hợp lệ.

## Trần lý thuyết và cổng đăng ký trước

Trần là bản sao s2-29 thay tọa độ cell, bỏ qua legalization/sức chứa; chỉ dùng loại sớm, không phải kết quả c1.
Nguồn gốc: `R/ideal-K1.json`, `R/ideal-K2.json` (`appendix_a`); `R/ideal-K{1,2}-allnet.json` (`other`, `all_signal_nets`);
tổng hợp cổng trong `R/ideal-K{1,2}-gates.json`. Mỗi trần có ánh xạ/L 250/250; 30035 net tín hiệu được đo, 0 net không xác định.

| Cổng B0.3 | Ngưỡng | K1 đo offline | K2 đo offline | Nguồn trong R |
|---|---|---|---|---|
| G2 N600 liên kết | ≤50 | 207 — FAIL | 207 — FAIL | `ideal-K{1,2}.json:appendix_a.N600` |
| G3 liên kết vòng | ≤25 | 93 — FAIL | 84 — FAIL | `ideal-K{1,2}.json:appendix_a.detour` |
| G4 p95 L | ≤550 µm | 2779,7225 — FAIL | 2779,7225 — FAIL | `ideal-K{1,2}.json:appendix_a.L_um.p95` |
| C1 HPWL/d29 | ≤1,080 | 1,312171775 — FAIL | 1,358866361 — FAIL | `ideal-K{1,2}-allnet.json`, `ideal-context-d29.json` |
| T2 N600 toàn chip | ≤739 | 1167 — FAIL | 1223 — FAIL | `ideal-K{1,2}-allnet.json`, `ideal-context-s2-29.json` |

HPWL d29=1993760,55 µm; s2-29=2049816,4825 µm; trần K1=2616156,32 µm, K2=2709254,1425 µm.
T2: nền s2-29 có N600 liên kết=217, N600 toàn chip=744; hai trần đều còn 207 liên kết dài,
nên giới hạn = 744 − 0,5×(217−207) = **739**. Toàn chip tăng +423/+479 net dài so s2-29, dù tập 250 giảm 10.
T1 chỉ báo cáo ở B0: net vòng 334/333 > s2-29=288 (không đạt bất đẳng thức), chưa chấm T1 của c1.
Mẫu số HPWL d29 không thay thế hiệu chuẩn 250 liên kết ở d29 theo B0.4; không dùng số stage36 để cứu stage29.

| Cổng/kiểm ứng viên chưa vào | Kết quả | Phần bằng chứng hiện có |
|---|---|---|
| G1 ánh xạ/L/netlist c1 | null — CHƯA KIỂM | Trần 250/250; SHA netlist nền d/s2 trùng (`preflight-b0.json`), chưa có netlist c1 |
| G2/G3/G4/C1/T2 của c1 thật | null — CHƯA KIỂM | Chỉ có kết quả loại sớm ở bảng trên |
| G5 nguồn 16 macro; G6 macro/tên/kết nối | null — CHƯA KIỂM | Không có PDN/checker hoặc thiết kế ứng viên |
| C2 HPWL c1/s2; C3 clock MST và sink xa nhất | null — CHƯA KIỂM | Không có c1 hoặc baseline d29 clock đầy đủ |
| T1 toàn chip c1; M1 giữ cửa sổ 29/36 | null — CHƯA KIỂM | Không có placement ứng viên |
| G8 GRT34 hoàn tất/overflow | null — CHƯA KIỂM | Không có lượt GRT ứng viên |
| M-a/M-b/M-c/M-d/M-e; đối chứng GPL23 | null — CHƯA KIỂM | m1 chưa chạy, không có verdict/DEF/log m1 |

## m1/c1 cạnh dự đoán

B1 chưa vào, không có `prediction.md` hay commit dự đoán; không biến số trần thành dự đoán đăng ký sau khi đã thấy số.

| Đại lượng | Dự đoán m1 | Đo m1 | Dự đoán c1 | Đo c1 |
|---|---|---|---|---|
| Cell dời / % giữ cửa sổ 29,36 / độ dịch | null — CHƯA KIỂM | null — CHƯA KIỂM | null — CHƯA KIỂM | null — CHƯA KIỂM |
| L cụm m1, N600/vòng/p95 tập 250 | null — CHƯA KIỂM | null — CHƯA KIỂM | null — CHƯA KIỂM | null — CHƯA KIỂM |
| HPWL/clock; net dài/vòng toàn chip và nối cell dời | null — CHƯA KIỂM | null — CHƯA KIỂM | null — CHƯA KIỂM | null — CHƯA KIỂM |
| Nguồn/overflow; phút/RAM đỉnh; verdict | null — CHƯA KIỂM | null — CHƯA KIỂM | null — CHƯA KIỂM | null — CHƯA KIỂM |

## Đã kiểm

- B0 đã lưu: hiệu chuẩn 250 liên kết s2-23, bản đồ K1/K2, trần stage29 và các cổng loại sớm có nguồn như trên.
- B4 chỉ đối chiếu JSON/log và số học, không đo lại: 17/17 hash đầu vào, 40/40 hash trong manifest B0 khớp trước sửa tài liệu;
  hash NOTES là snapshot tại commit B0, phần B4 được ghi nối tiếp sau đó. Nguồn: `R/preflight-b0.json`, `R/b0-evidence-sha256.json`.
- Ba thư mục tag vẫn chưa tồn tại khi B4 đọc; hồ sơ trước/sau B0 cũng ghi không có tag/started/prediction.

## Chưa kiểm

- **CHƯA KIỂM** hiệu chuẩn đầy đủ d29, sáu baseline B0.4, introspection/binding B0.5 và hành vi bước đặt có sẵn.
- **CHƯA KIỂM** dự đoán đăng ký, m1/c1, giữ chỗ, DPL/CTS/resizer/GRT ứng viên; toàn chip s2-23 còn null do hai net nêu trên.
- **CHƯA KIỂM** rà độc lập T048; tự đối chiếu B4 không thay rà mục 10. Chưa chạy RTL test mới, điện slew/cap, RCX/STA chín góc,
  setup/hold signoff, DRT, antenna, LVS, KLayout DRC hoặc Magic ứng viên; không báo hook đạt hay (e) đạt.

## Ngân sách và đề xuất

`dry-T048-c1`: **0 lần**; `soc-T048-m1`: **0 lần**; `soc-T048-c1`: **0 lần**; 0 tag khác, **0 flow đầy đủ, 0 Magic**.
Mỗi trần K1/K2 đã đo offline một lần; collector phụ lỗi giữ nguyên, không chạy lại. Phiên B4 không tiêu thêm lượt nào.
Nguồn ngân sách: `R/preflight-b0.json`, `R/postflight-b0.json`, các `ideal-*.invocation.json` và log runner nói trên.
Theo mục 7: dừng, giữ T042-d; không thêm hook/dự phòng/K3, không mở c1 hoặc flow đầy đủ. Ngân sách 2 flow đầy đủ + 1 Magic còn nguyên.
Đề xuất bàn giao Claude + Quân xem luật cell chung và chi phí net đầu vào trước mọi đề mới; quyết định tiếp theo thuộc Claude + Quân.
Commit B4 chỉ gồm báo cáo này, mục T048 trong EXPERIMENTS, phần nối NOTES và `R/COMMIT-LIST.txt`; không push, không dòng ghi công AI.
`R/COMMIT-LIST.txt` liệt kê bằng chứng nhỏ dưới R (đã ở commit B0) cùng chính danh sách; không chứa DEF/ODB/SPEF/GDS hoặc `runs/`.

SANGLOC-BAOCAO: DONE
