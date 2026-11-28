# T046 — báo cáo bài thử từng net, đề sửa vòng 2

KẾT QUẢ: FAIL ở harness công cụ; cơ chế Q1 và Q2 đều **CHƯA KIỂM**.

Ngày 2026-11-20. Đã dùng đúng một lượt Q1 (`soc-T046-N1`) và một lượt Q2 (`soc-T046-N2`), tuần tự, cùng đọc lại d42. Cả hai lỗi trước khi chèn buffer/GRT. Không chạy lại, không chạy flow đầy đủ/ECO toàn chip, không commit/push. Lỗi công cụ không bác bỏ giả thuyết vật lý; chưa có căn cứ mở ECO T046-1 hoặc nhận (e) đạt.

## 1. Đăng ký trước và nguồn vào

- Đề thực hiện: `AI/T046-THU1NET-DE.md`, bản sửa vòng 2.
- `SoC/reports/m6-l2/soc-T046/prediction.md` có sẵn lúc **2026-11-20T03:19:54.559079Z**, trước hai `started`; giữ nguyên byte trong phiên này và sau chạy. SHA-256: `adec977a0b900d768315ee7df65fa935f9c433c98b882df4e8338883288b2da4`.
- ODB cha duy nhất: `SoC/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb`, 72.894.977 byte; tự băm trước dùng và tại cuối mỗi lượt: `0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4`. Không dùng cha07 hoặc ODB lỗi của Q1 làm cha Q2.
- Đã mở CSV D3 đúng hàng bank7/dout0[7], lưu nguyên hàng tại `preflight-host.json`: chân `(2690,110;2002,450)` µm; site buf_1 `(2689,160;1985,600)` µm, MY, hình học 14,965 µm. Các giá trị khớp đề nên không kích hoạt điều kiện dừng do lệch tọa độ.
- Kế hoạch Q2 đã đăng ký là **đặt tay** một buf_8 gần `(1628;2220)` µm trong rãnh dọc phía Đông tensor bank5; không dùng `repair_design`/legalizer toàn chip. N2 là tag riêng kế tiếp đã ghi trước chạy trong prediction cho net thứ hai.
- Nguồn thư viện SS: `sky130_fd_sc_hd__ss_100C_1v60.lib`; SRAM chỉ có Liberty TT trong flow gốc. Baseline Q2 dùng SDC d42 nguyên bản và **SPEF max đã có của T042-d** (`52-openroad-rcx/max/soc_top.max.spef`), không phải RCX mới của một thiết kế đã sửa.
- Image thực: `ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`; log binary ghi commit `edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6`.

## 2. Hai lượt thực, không chạy lại

Lệnh tại gốc repo:

```bash
python3 SoC/reports/m6-l2/soc-T046/source/supervise.py Q1
python3 SoC/reports/m6-l2/soc-T046/source/supervise.py Q2
```

Q2 chỉ được gọi sau `shutdown_confirmed=true` của Q1. Mỗi dòng gọi một OpenROAD process trong đúng một container, chỉ chọn một net gốc. Tham số Docker đầy đủ ở `soc-T046-N*/command.txt` và `invocation.json`.

| Lượt | Net gốc | started host UTC | Container kết thúc UTC | Kết quả |
|---|---|---|---|---|
| Q1 / `soc-T046-N1` | `g_tensor_sram.u_tensor_ram.dout[7][7]` | 2026-11-20T05:30:16.595418+00:00 | 2026-11-20T05:30:36.806396619Z | exit 1, trước mutation |
| Q2 / `soc-T046-N2` | `_16400_` | 2026-11-20T05:31:56.145951+00:00 | 2026-11-20T05:32:11.920804315Z | exit 1, trước mutation |

- Supervisor giữ `flock ~/.openlane.lock` đến khi xác nhận container dừng. `--network=none --pull=never --memory=8g`; image/nguồn/PDK mount `:ro`, chỉ thư mục đầu ra mới ghi được; root filesystem read-only.
- Đối chiếu `container-inspect-running.json`, `container-inspect-end.json`: đúng digest, Memory=8.589.934.592 byte, NetworkMode=none, mọi mount nguồn read-only. Hai container đều `OOMKilled=false`, `shutdown_confirmed=true`, không lỗi cleanup.
- `docker-events.jsonl`/`docker-event-audit.json`: đúng hai start và hai die trong cửa sổ chứa cả hai lượt; đỉnh số container chạy đồng thời **1**. `docker ps` trước/sau trống; container đã dừng được giữ để đối chiếu, không restart.
- Q1: MemAvailable tối thiểu 23.386272 GiB, swap tối đa 0.000000 GiB trong các mẫu 3 giây.
- Q2: MemAvailable tối thiểu 23.310970 GiB, swap tối đa 0.000000 GiB trong các mẫu 3 giây.
- 8/8 hash input mỗi lượt khớp khi kết thúc. Nguồn dùng Q1 được chụp nguyên byte tại `soc-T046-N1/source-used/` trước sửa chuẩn bị Q2; nguồn dùng Q2 tại `soc-T046-N2/source-used/`. Hash từng bản khớp invocation tương ứng. Source Q1 và Q2 có thay đổi API công khai nêu ở mục 3; prediction không đổi.
- Chuỗi `commands.tcl` hai lượt chưa có `global_route`, `estimate_parasitics` hay `detailed_route`; traceback nằm trước `dbWire.destroy`/`dbInst.create`. Không có ECO vật lý được thực hiện; các audit cuối về ODB sau ECO chưa tới nên **CHƯA KIỂM**, không thay bằng số 0.

## 3. Lỗi đã gặp và xử lý

1. Tiền kiểm ban đầu: Docker Desktop chưa chạy, Linux socket chưa có; lệnh docker mặc định lỗi kết nối pipe. Đã khởi động Docker Desktop, đợi Linux socket sẵn sàng rồi kiểm `docker ps` trống. Việc này xảy ra trước `started`, không tiêu thêm lượt OpenROAD/container thử nghiệm.
2. Rà tĩnh trước chạy bắt lỗi escape tên bus `[7]` trong chuỗi Tcl double quote; đã sửa sang Tcl list literal trước Q1. Đây là lỗi chuẩn bị, chưa chạy thử net.
3. **Q1**: `report_units > /out/units.rpt` phát `[ERROR STA-0564] report_units positional arguments not supported`. `Design.evalTclString` không ném Python exception cho lỗi Tcl này nên script đi tiếp. Lỗi terminal thực ở `wire_geometry`: `AttributeError: 'dbWireDecoder' object has no attribute 'getPoint_ext'`. Hai lỗi đều thuộc harness, trước mutation. Lưu đầy đủ console, traceback, `measurement.json`, `failure.odb`; **không chạy lại Q1**.
4. Chuẩn bị **lượt Q2 duy nhất**: giữ source Q1 theo hash; bỏ redirect của `report_units`, dùng `hasattr(getPoint_ext)`/`getPoint()` như helper D3, bọc Tcl bằng `catch` và trạng thái trả về rõ để lỗi Tcl chặn Python. `report_check_types` là `proc_redirect` trong OpenSTA ghim nên vẫn dùng redirect. Những sửa này không đổi dự đoán, topology, SDC hay ngân sách.
5. **Q2**: đọc được nền/điện net gốc, rồi dừng tại `master = block.getDb().findMaster(MASTER)` với `AttributeError: 'dbBlock' object has no attribute 'getDb'`. Runner đã dùng nhầm API trên đối tượng dbBlock. Chưa chọn site, chưa tạo buf_8, chưa mở context incremental GRT. Lưu đầy đủ log, metrics, ODB lỗi; **không sửa rồi chạy lại Q2**. Chẩn đoán tĩnh: header ghim `include/ord/Tech.h` công bố `Tech.getDB()`; phải lấy database qua đúng đối tượng Tech, kể cả chỗ tương tự trong helper `max_rc`. Cách sửa đó chưa được thử với binary; giữ source đã chạy nguyên byte để không che lỗi. Phần source còn lại chưa được kiểm bằng binary thật.

Bài học cần chuyển Claude: source C++/unit test cùng commit không đủ chứng minh tên hàm đã có trong Python binding của image đóng gói; cần dùng API trên đúng đối tượng và kiểm capability ở đầu script. Dòng lỗi Tcl trong console cũng không bảo đảm `evalTclString` sẽ ngắt luồng Python. Không coi lỗi harness là bằng chứng pin access/định tuyến bất khả thi.

## 4. Q2: bằng chứng nền đã đo, phân tích cả hai phía macro

Macro cản đường là tensor bank5: bbox `(899,760;2001,920)–(1582,860;2418,460)` µm. Macro bank6 bắt đầu ở x=1679,920 µm, nên rãnh dọc giữa hai cột nằm x=1582,860..1679,920 µm; vùng dự đoán x=1593..1670 µm ở trong rãnh. Đây là **tọa độ dự định**, chưa phải vị trí repeater đo được.

| Đại lượng nền `_16400_` | Số đo |
|---|---:|
| HPWL theo tâm bbox chân | 483.370 µm |
| Tổng centerline dây chi tiết trước cắt | 1239.020 µm |
| Dây theo lớp | met1 638,340 µm + met2 600,680 µm |
| Via trên net trước cắt | 25 |
| Cwire max, từ SPEF gốc/OpenSTA | 0.193090796173 pF |
| Cpin SS, từ OpenSTA | 0.013202001206 pF |
| Ctotal SS, phương thức SI→pF | 0.206292800767 pF |

`parent-rcx-0-checks.rpt` ghi cap driver 0,20629280805587769 pF, giới hạn 0,20000000298023224 pF; khác vài chữ số cuối so metric SI do float32/đổi đơn vị. Đây là nền chưa sửa. Báo cáo check mặc định chỉ in vài hàng slew lớn nhất; bảng metrics TSV có đủ driver và toàn bộ 12 tải, không dùng số hàng report làm số lỗi toàn chip.

| Chân | Vai trò/phía so với bank5 | location_dbu | Tâm chân (µm) | Slew rise/fall SS nền (ns) |
|---|---|---|---|---|
| `_36213_/X` | driver, SOUTH | `(1288460,1974720)` | (1295.390;1976.080) | 0.942888656 / 0.541241441 |
| `ANTENNA_51/DIODE` | diode, NORTH | `(1300880,2428960)` | (1301.340;2430.320) | 0.990251436 / 0.621525886 |
| `ANTENNA_52/DIODE` | diode, NORTH | `(1305020,2428960)` | (1305.480;2430.320) | 0.990252658 / 0.621527607 |
| `ANTENNA_53/DIODE` | diode, NORTH | `(1301800,2431680)` | (1302.260;2433.040) | 0.990180049 / 0.621422636 |
| `ANTENNA_54/DIODE` | diode, NORTH | `(1304100,2428960)` | (1304.560;2430.320) | 0.990249993 / 0.621523721 |
| `ANTENNA_55/DIODE` | diode, NORTH | `(1301800,2434400)` | (1302.260;2435.760) | 0.990036386 / 0.621214469 |
| `ANTENNA_56/DIODE` | diode, NORTH | `(1303180,2428960)` | (1303.640;2430.320) | 0.990248661 / 0.621521667 |
| `ANTENNA_57/DIODE` | diode, NORTH | `(1301800,2437120)` | (1302.260;2438.480) | 0.990185822 / 0.621431073 |
| `ANTENNA_58/DIODE` | diode, NORTH | `(1301800,2439840)` | (1302.260;2441.200) | 0.990194926 / 0.621444340 |
| `ANTENNA_59/DIODE` | diode, NORTH | `(1301800,2442560)` | (1302.260;2443.920) | 0.990201698 / 0.621454221 |
| `ANTENNA_60/DIODE` | diode, NORTH | `(1301800,2445280)` | (1302.260;2446.640) | 0.990206139 / 0.621460716 |
| `ANTENNA_61/DIODE` | diode, NORTH | `(1301800,2448000)` | (1302.260;2449.360) | 0.990214910 / 0.621473817 |
| `wire1563/A` | tải chức năng, NORTH | `(1301800,2428960)` | (1302.905;2430.510) | 0.990262539 / 0.621541207 |

Có **12 tải Bắc** (1 tải chức năng + 11 diode), **không có tải Nam**, driver ở Nam. Cả 13 instance trên net đều `dont_touch=false`, net cũng không khóa; không có cặp driver/tải cùng bị dont_touch. Q1 cũng vượt qua assert khóa trước khi gãy decoder nhưng chưa lưu được bản kê chân đầy đủ. Không thêm khóa dont_touch nào và không gặp ODB-0370.

Sau cắt: `location_dbu` buffer, việc buffer nằm ở rãnh hay bị kéo về mép, guide từng nửa, Cwire max từng nửa, slew SS từng nửa và DRT/DRC đều **CHƯA KIỂM**. Chưa gọi legalizer nên không có căn cứ kết luận legalizer kéo repeater về mép macro. Một net với toàn bộ tải ở Bắc không chứng minh các net khác có tải cả Bắc lẫn Nam sửa được bằng một buffer.

## 5. Dự đoán so với thực tế — giữ nguyên ngưỡng

| Mục trong prediction | Dự đoán/tiêu chí đăng ký | Thực tế sau sửa | Chấm |
|---|---|---|---|
| Q1 cell/vị trí | 1 buf_1, (2689160,1985600) DBU, MY, placement hợp lệ | Chưa tới chèn cell | CHƯA KIỂM |
| Q1 dây stub sau DRT | 15–30 µm | Chưa DRT | CHƯA KIỂM |
| Q1 cap SS/max RCX | 0,0055 pF; khoảng 0,003–0,008 pF | Chưa chèn, chưa RCX sau sửa | CHƯA KIỂM |
| Q1 mô hình cap GRT | 0,003–0,005 pF | Chưa estimate | CHƯA KIỂM |
| Q1 cơ chế | cap ≤0,027560 pF và DRT cục bộ sạch | Thiếu cả hai phép đo sau sửa | CHƯA KIỂM |
| Q1 slew SS stub | 0,05–0,75 ns | Chưa có stub | CHƯA KIỂM |
| Q2 cell/vị trí | 1 buf_8, x=1593..1670, y=2190..2250 µm | Chưa tìm master xong/chưa chọn site | CHƯA KIỂM |
| Q2 guide từng nửa | Cả hai trong 550–670 µm | Chưa cắt/route | CHƯA KIỂM |
| Q2 cơ chế cắt dây | Mỗi nửa guide sau incremental GRT <680 µm | Chưa incremental GRT | CHƯA KIỂM |
| Q2 tổng guide | 1100–1340 µm | Chưa có guide mới | CHƯA KIỂM |
| Q2 Cwire max RCX | 0,09–0,16 pF mỗi nửa | Chưa có hai nửa/chưa RCX mới | CHƯA KIỂM |
| Q2 mô hình Cwire GRT | 0,04–0,07 pF mỗi nửa | Chưa estimate | CHƯA KIỂM |
| Q2 slew SS | 0,25–0,75 ns cho từng nửa | Chỉ có số nền chưa sửa | CHƯA KIỂM |
| Cổng có đường tới 0 | Giảm ≥150 slew và ≥150 cap ở max_ss toàn chip | Không có đo điện sau ECO toàn chip | CHƯA KIỂM |

Tổng 14 hàng: **14 CHƯA KIỂM**; không có hàng cơ chế được gọi ĐÚNG hoặc SAI từ lỗi API. Các kiểm tra giao thức/hash/tài nguyên ở mục 1–2 là bằng chứng vận hành, không thay các phép đo vật lý còn thiếu. Lựa chọn `estimate_parasitics -global_routing` đã được đề cho phép; thực tế hai lượt chưa tới lệnh đó, nên cũng chưa có kết quả ước lượng sau sửa.

## 6. Đã kiểm/chưa kiểm và bàn giao

**Đã kiểm bằng công cụ thật:** hash cha/prediction/CSV; hai OpenROAD process thật trong image ghim; chống khóa đồng thời trước mutation; nguồn mount read-only; một container tại một thời điểm; trạng thái dừng/no OOM; lỗi runtime thật; baseline hình học và điện SS/max của riêng `_16400_`; snapshot source chính xác từng lượt. `offline-summary.json` gom các đối chiếu từ JSON/log gốc, `docker-event-audit.json` đối chiếu lifecycle. Các phép tổng hợp sau chạy chỉ dùng Python chuẩn/đọc Docker metadata, không chạy lại EDA.

**Chưa kiểm:** buffer mới/vị trí thực/check_placement; incremental GRT; cap/slew sau cắt; RCX mới; DRT/DRC cục bộ; pin access/via của stub Q1; audit thiết kế sau ECO; antenna/LVS/Magic/signoff toàn chip; mức giảm lỗi toàn chip; tiêu chí (e). Các `failure.odb` là chụp chẩn đoán trước mutation, không phải ODB ECO đạt và không được chọn làm cha mới.

Không sửa RTL, firmware, floorplan, vị trí macro, SDC, SPEC, nna*.sv, picorv32.v, runtime T044/T045 hoặc run T042-d; đầu vào container chỉ đọc và hash cha/SDC/SPEF giữ nguyên. Không commit/push, không dòng ghi công. Giữ các thay đổi/untracked đã có từ trước phiên, kể cả phần có sẵn của AI/NOTES.md.

Đã hết ngân sách một lượt/Q trong đề này. Không tự mở lượt khác hoặc ECO T046-1. Bằng chứng hiện tại không giải đáp Q1/Q2 và không nâng (e); đề đã xếp nhánh không kiểm được về phương án giữ T042-d. Quyết định cuối thuộc Claude + Quân.

Rà độc lập đã hoàn tất tại `AI/T046-THU1NET-RASOAT.md`, dòng cuối **THU1NET-REVIEW: CANNOT-VERIFY**. Bên rà đối chiếu lại log, hash, source từng lượt, lifecycle và toàn bộ số nền; báo cáo khớp bằng chứng nhưng chưa đủ phép đo để duyệt cơ chế Q1/Q2.
