> T033 mới nhất: power MNIST 4,092 mW; FPGA đã đo, hold biên FAIL.
> Xem AI/T033-M6-REPORT.md từ gốc repo; M6 chưa đóng.

> Mới nhất: lượt 14 **PASS**; flow exit 0. M6 toàn bộ chưa đóng.
> [Báo cáo T031](../../AI/T031-M6-KETQUA.md); nội dung dưới chứa lịch sử.

> Cập nhật mới nhất: Codex đã tiếp nhận Claude và chạy lượt 13.
> Kết quả vật lý lượt này: **FAIL**; M6 toàn bộ chưa đóng.
> Đọc [báo cáo T031](../../AI/T031-M6-KETQUA.md). Các phần cũ bên dưới là lịch sử.

> Tiếp tục theo yêu cầu Quân: lượt 04 FAIL; lượt 05 đang thử loại cell
> a2111oi/nor4. Xem EXPERIMENTS.md,
> kiểm docker ps trước khi chạy gì khác. Báo cáo sau 03 bên dưới là lịch sử.

> Bản gốc bên dưới là bàn giao trước lượt 02. Xem cập nhật cuối file và
> cuối `../CLOUD-HANDOFF.md` trước khi chạy tiếp.

# Bàn giao M6 (OpenLane) cho phiên GPT/Codex kế tiếp

Viết lúc 15:07 ngày 2026-11-13 bởi Claude, sau khi phiên Codex trước hết hạn
mức giữa chừng. Mọi số liệu dưới đây đọc từ file trên đĩa; đường dẫn tính từ
thư mục `SoC/`.

## Bối cảnh

- Worktree: `D:\Hoc\261\Self-Project\.claude\worktrees\keen-ptolemy-87e1d3`
  (trong WSL: `/mnt/d/Hoc/261/Self-Project/.claude/worktrees/keen-ptolemy-87e1d3`).
  Nhánh `claude/keen-ptolemy-87e1d3`, HEAD `8dc1bb2`. Git chạy phía Windows
  (`git.exe`), lệnh make và docker chạy trong WSL Ubuntu.
- Dự án: SoC PicoRV32 + bộ tăng tốc CNN "NNA". M0–M5 và M7 đã xong và đã
  duyệt. Việc đang làm là **M6, Level 1**: đưa riêng khối `nna` qua OpenLane
  trên sky130 tới GDS, mục tiêu 50 MHz (đặc tả `SPEC.md` mục 9 và 11).
- Đọc trước: `openlane/README.md`, phần T031 ở cuối `CLOUD-HANDOFF.md`,
  và L31–L33 trong `SO-TAY-HOC.md`.

## Trạng thái trên đĩa (chưa commit)

Sửa: `Makefile`, `tools/soc_synth.ys`, `.gitignore`, `CLOUD-HANDOFF.md`,
`SO-TAY-HOC.md`, `../AI/NOTES.md`. Mới: `openlane/`, `reports/`.
Chưa có commit nào cho M6.

## Lượt chạy 01 (`m6-50mhz-01`): xong, có GDS, chưa đạt

Cấu hình tối thiểu (`reports/m6/run-01/input-config.json`): 20 ns,
`FP_CORE_UTIL` 35. Số liệu ở `reports/m6/run-01/summary.json` và
`timing-summary.rpt`:

| Mục | Kết quả |
|---|---|
| DRC (Magic, KLayout), LVS, DRC routing | 0 |
| Hold | sạch ở cả 9 góc, xấu nhất +0,111 ns |
| Setup | **âm ở 3 góc chậm**; xấu nhất −1,216 ns ở `max_ss_100C_1v60`; 24 đường vi phạm (8 mỗi góc ss); TNS −7,72 ns |
| Setup ở góc tt và ff | dư 8,55 đến 9,88 ns |
| Ước lượng Fmax từ STA | 47,13 MHz = `1000 / (20 + 1,216)`; không phải quét tần số |
| Antenna | 3 net, 3 pin vi phạm |
| Max slew / max cap | 41 / 1 (cột Overall của `timing-summary.rpt`) |
| Diện tích | cell 63.674,8 µm²; core 170.974 µm²; die 184.957 µm²; 9.376 instance |

Mã thoát ghi trong summary là 127: đó là mã của lệnh bao ngoài, chưa xác minh
nguyên nhân; `runs/m6-50mhz-01/error.log` rỗng và đủ 74 bước.

## Lượt chạy 02 (`m6-50mhz-02`): đang chạy lúc viết file này

`openlane/nna/config.json` hiện tại thêm: `DEFAULT_CORNER` =
`nom_ss_100C_1v60`, `SYNTH_STRATEGY` = `DELAY 0`,
`RUN_POST_GRT_DESIGN_REPAIR`, `RUN_POST_GRT_RESIZER_TIMING`,
`GRT_RESIZER_SETUP_SLACK_MARGIN` 1.0, `GRT_ANTENNA_ITERS` 8,
`GRT_ANTENNA_MARGIN` 30, và ba danh sách `*_VIOLATION_CORNERS` = `*`.

Container `b6d7ee2b39ca` (image `ghcr.io/efabless/openlane2:2.3.10`) lúc 15:07
đang ở bước `45-openroad-detailedrouting`. `reports/m6/openlane-02.log` có thể
đã ngừng cập nhật vì tiến trình ghi log của phiên trước đã chết; nguồn đúng
là `openlane/nna/runs/m6-50mhz-02/flow.log` và việc có thư mục `final/` hay
không.

## Cập nhật 15:14: lượt chạy 02 đã kết thúc, mã thoát 2, không có `final/`

`docker wait b6d7ee2b39ca` trả về **2** lúc 15:13:47. Flow chạy hết 76 bước
nhưng kết thúc lỗi, nên **không tạo thư mục `final/`** (`collect_reports.py`
sẽ dừng vì thiếu `final/metrics.json`). Số liệu dưới đây đọc từ
`openlane/nna/runs/m6-50mhz-02/76-misc-reportmanufacturability/state_out.json`
(khóa `metrics`) và `flow.log`:

| Mục | Run 01 | Run 02 |
|---|---|---|
| Setup xấu nhất (góc `max_ss_100C_1v60`) | −1,216 ns | **+3,178 ns**, 0 đường vi phạm ở mọi góc |
| Hold xấu nhất | +0,111 ns | +0,108 ns, 0 vi phạm |
| DRC Magic, KLayout, routing; LVS | 0 | 0 |
| Antenna (net / pin) | 3 / 3 | **6 / 6** (xấu đi) |
| Max slew | 41 | **52** (đều ở các góc ss: max 52, nom 33, min 16; góc ff 0) |
| Max cap | 1 | 1 |
| Diện tích cell | 63.674,8 µm² | 79.177,2 µm² (tăng 24%) |
| Die | 184.957 µm² | 220.533 µm² |
| Số instance | 9.376 | 11.040 (1.286 buffer sửa timing, 98 diode antenna) |

Kết luận tạm: **50 MHz đã đạt về setup và hold ở cả 9 góc**, đổi lại bằng
diện tích. Flow vẫn báo lỗi; nhiều khả năng do `MAX_SLEW_VIOLATION_CORNERS`
và `MAX_CAP_VIOLATION_CORNERS` = `*` biến vi phạm slew và cap thành lỗi, cộng
với antenna. Đây là suy đoán, **chưa xác minh**: hai thư mục bước 74 và 75
không có log, cần đọc phần cuối đầu ra của lệnh openlane (không còn vì log
ngoài đã ngừng ghi) hoặc chạy lại để thấy thông báo lỗi.

Tên khóa đúng cho `collect_reports.py`: `design__max_slew_violation__count`
và `design__max_cap_violation__count` (có bản theo góc `...__corner:<tên>`).

Việc tiếp theo vì thế đổi trọng tâm: không còn là kéo timing, mà là (a) làm
`collect_reports.py` đọc được run không có `final/` (lấy metrics từ
`state_out.json` của bước cuối) hoặc chạy lại để có `final/`; (b) xử lý 52 vi
phạm slew, 1 vi phạm cap, 6 antenna trong lượt 03 (ví dụ
`DESIGN_REPAIR_MAX_SLEW_PCT`, `DESIGN_REPAIR_MAX_CAP_PCT`, tăng
`GRT_ANTENNA_ITERS`, `DIODE_ON_PORTS`, heuristic diode), mỗi lượt đổi một
nhóm; (c) nếu không dọn hết được, báo đúng số còn lại và giải thích mức độ
(slew ở góc ss là cảnh báo chất lượng tín hiệu, antenna là rủi ro chế tạo).

## Việc cần làm, theo thứ tự

1. `docker ps`. Nếu container còn chạy thì chờ (`docker wait <id>`), không
   khởi động lượt mới chồng lên. Nếu đã thoát, kiểm
   `openlane/nna/runs/m6-50mhz-02/final/metrics.json` có tồn tại không. Nếu
   không có thì đọc `error.log`, `flow.log` của run đó và báo lỗi thật.
2. Thu báo cáo:
   `python3 openlane/collect_reports.py openlane/nna/runs/m6-50mhz-02 reports/m6/run-02 --command-exit-code <mã thật>`.
   Mã thoát của container đã mất nếu nó chạy `--rm`; khi đó ghi rõ là không
   biết, đừng điền 0.
3. Sửa lỗ hổng của `collect_reports.py`: hai khóa `timing__max_cap_vio__count`
   và `timing__max_slew_vio__count` trả về `null` vì OpenLane đặt tên khác
   (ví dụ `design__max_slew_violation__count`, có cả bản theo góc
   `...__corner:<tên>`). Tìm tên đúng trong `final/metrics.json` rồi sửa, và
   thu lại run-01 để hai lượt so được với nhau.
4. So run-02 với run-01 theo đúng bảng ở trên: setup từng góc, hold, antenna,
   slew, cap, DRC, LVS, diện tích. Báo riêng từng mục, mục nào xấu đi cũng
   phải nêu.
5. Nếu run-02 vẫn chưa sạch, mỗi lần chỉ đổi một nhóm tham số, tag mới
   (`m6-50mhz-03`...), và ghi lý do. Hướng hợp lý: xem đường tới hạn trong
   `*-openroad-stapostpnr` (nhiều khả năng là bộ nhân-cộng trong
   `nna_engine`), thử `SYNTH_STRATEGY` khác, `PL_TARGET_DENSITY_PCT`,
   `DESIGN_REPAIR_MAX_SLEW_PCT` / `..._CAP_PCT`. **Không sửa
   `rtl/nna*.sv`**: sửa RTL thì phải chạy lại UVM và formal; nếu thấy chỉ còn
   cách sửa RTL thì dừng và báo.
6. Nếu sau vài lượt vẫn không đạt 50 MHz ở góc ss: đó là kết quả hợp lệ. Báo
   đúng tần số đạt được (chạy thêm một lượt với chu kỳ nới ra, ví dụ 22 ns,
   để có một bản sạch hoàn toàn) và ghi rõ 50 MHz không đạt ở góc nào.
7. Ghi sổ `SO-TAY-HOC.md` theo khuôn đang dùng (hiện tượng, vì sao, xung đột,
   lý thuyết, ví dụ, cách sửa, bài học; viết cho sinh viên đại học): bài mới
   từ **L34**; thêm mục lý thuyết 7.21 trở đi cho luồng vật lý (các góc
   PVT, setup và hold, slack, antenna, slew và cap, DRC và LVS, vì sao góc ss
   quyết định setup còn góc ff quyết định hold); dòng nhật ký và bảng kết quả
   ở mục 2, mỗi dòng kèm lệnh. Cập nhật `CLOUD-HANDOFF.md` và `README.md`.
8. Chạy `make check lint` (trong WSL, `bash -lc` để có PATH) trước khi commit.
9. Commit trên nhánh này, không thêm dòng ghi công. Kiểm kích thước trước khi
   `git add reports/`: `reports/m6/run-01/reports.tar.gz` nặng 14 MB và
   `nna.gds.gz` 3,5 MB; cân nhắc chỉ commit `summary.json`, `metrics.json`,
   `resolved.json`, các file `.rpt`, `artifacts.json`, và bỏ qua file nén lớn
   bằng `.gitignore`. Quân đã cho phép commit và push nhánh này trong T031.

## Giới hạn

- Không báo "đạt" khi chưa đọc số liệu hậu routing; tách điều đã kiểm và
  chưa kiểm; PASS, FAIL, không biết báo riêng.
- Không đụng `main`, không mở PR, không tạo repo.
- Không ghi khóa API, token, mật khẩu vào file.
- Chỉ Claude đánh dấu "Đã duyệt". Khi xong, 10 dòng đầu báo cáo có
  `KẾT QUẢ: PASS/FAIL` và ghi vào cuối `CLOUD-HANDOFF.md`.
- Level 2 (cả SoC qua OpenLane) chưa làm; chỉ bắt đầu sau khi Level 1 có kết
  luận và Quân đồng ý.


### T031 — M6 bàn giao sau lượt 03, Codex (2026-11-13)

KẾT QUẢ: FAIL — M6 Level 1 chưa sạch toàn bộ kiểm tra vật lý.
PASS: timing 50 MHz (20 ns) cả chín góc ở lượt 02/03; DRC và LVS đều 0.
FAIL lượt 03: slew 26; cap 1; antenna 9 net / 11 pin.
Không biết: mã container gốc lượt 01 và nguyên nhân wrapper 127.
Chưa kiểm: quét Fmax, gate-level simulation, tương đương netlist, silicon, Level 2.
Dừng thử thêm theo yêu cầu Quân chừa quota cho bàn giao; không khẳng định cần sửa RTL.
Chờ Claude duyệt; không đánh dấu Đã duyệt.

**Bằng chứng và lệnh (chạy từ SoC/).**

| Mục | Lượt 01 | Lượt 02 | Lượt 03 | Lệnh đọc |
|---|---:|---:|---:|---|
| Setup xấu nhất (ns) | −1,2162 | +3,1775 | +3,2604 | `cat reports/m6/run-0{1,2,3}/timing-summary.rpt` |
| Hold xấu nhất (ns) | +0,1114 | +0,1076 | +0,1061 | cùng lệnh trên |
| Setup / hold vi phạm | 24 / 0 | 0 / 0 | 0 / 0 | cùng lệnh trên |
| Antenna net / pin | 3 / 3 | 6 / 6 | 9 / 11 | `cat reports/m6/run-0{1,2,3}/manufacturability.rpt` |
| Slew / cap | 41 / 1 | 52 / 1 | 26 / 1 | `cat reports/m6/run-0{1,2,3}/summary.json` |
| DRC Magic / KLayout / routing; LVS | 0 / 0 / 0; 0 | 0 / 0 / 0; 0 | 0 / 0 / 0; 0 | cùng lệnh trên |
| Cell area (µm²) | 63.674,8 | 79.177,2 | 79.253,5 | cùng lệnh trên |
| Core / die area (µm²) | 170.974 / 184.957 | 204.584 / 220.533 | 204.584 / 220.533 | cùng lệnh trên |
| Instance count metric | 9.376 | 11.040 | 11.154 | cùng lệnh trên |
| Mã thoát | wrapper 127 | container 2 | command 2 | `docker wait b6d7ee2b39ca` (đã chạy); `cat reports/m6/openlane-03.exit` |

Bảng từng góc, gồm cả chỗ xấu đi: `reports/m6/comparison.md`;
tái tạo bằng `python3 openlane/compare_reports.py > reports/m6/comparison.md`.
Lượt 02 so với 01: setup ss hết âm, nhưng setup tt/ff giảm; hold ff giảm;
antenna, slew và diện tích tăng. Lượt 03 so với 02: slew giảm một nửa,
setup worst cải thiện nhẹ nhưng reg-to-reg worst giảm (4,0525→3,8429 ns ở
nom_ss); hold worst giảm, antenna và cell area tăng. Không lấy một chỉ số
đẹp thay cho kết luận toàn lượt.

**Đã sửa/chạy.** Collector dùng đúng khóa slew/cap, phân biệt thiếu với vi
phạm, cho phép mã thoát null, lưu nguồn state khi final thiếu. Lượt 02/03 đều
không có final/metrics.json dù đã có GDS và qua bước manufacturability.
Lệnh thu lượt 03 (lượt 02 thay 03 bằng 02):

```sh
python3 openlane/collect_reports.py openlane/nna/runs/m6-50mhz-03 reports/m6/run-03 --command-exit-code 2 --state openlane/nna/runs/m6-50mhz-03/76-misc-reportmanufacturability/state_out.json
python3 openlane/test_collect_reports.py
bash -lc 'make check lint'
```

Lượt 03 chỉ đổi nhóm `DESIGN_REPAIR_MAX_SLEW_PCT` / `...CAP_PCT` từ 20 lên 40;
log lý do: `openlane/EXPERIMENTS.md`. Không sửa RTL NNA, xác nhận bằng
`git.exe diff --quiet 8dc1bb2 -- SoC/rtl/nna.sv SoC/rtl/nna_regs.sv SoC/rtl/nna_engine.sv`
(từ gốc worktree), mã 0. Các kiểm nền trước đó giữ bằng chứng ở baseline/;
không chạy lại UVM/formal hoặc 1.000 ảnh trong phiên tiếp quản này.

**Lỗi gặp và xử lý.** Docker/Git bị sandbox chặn socket: chạy ngoài sandbox
sau cấp quyền. Thu lượt 02 lần đầu FileNotFoundError vì thiếu final: thêm
`--state` tường minh, không tạo final giả. Kiểm kích thước phát hiện báo cáo
max/min đầy đủ gần 80 MB/lượt: bản Git chỉ giữ trích đường đầu tiên, bảng
checks và hash; file nén lớn bị .gitignore bỏ qua, vẫn giữ cục bộ. Một lệnh
viết script so sánh dùng nhầm tiền tố SoC/ khi cwd đã là SoC; sửa đường dẫn
và chạy lại thành công. Sổ tay đã thêm L34–L35 và 7.21–7.23.

**Việc phiên sau, theo thứ tự.**
1. Đọc báo cáo này, `openlane/README.md`, `EXPERIMENTS.md`, bảng comparison;
   kiểm `docker ps` (lần kiểm cuối phiên này không còn container).
2. Đọc `reports/m6/run-03/sta/*/checks.rpt` và log antenna tại
   `openlane/nna/runs/m6-50mhz-03/47-openroad-checkantennas-1/`.
   Cap nằm ở cây clock; cân nhắc một lượt riêng cho CTS cap/cluster sau khi
   xác minh đơn vị và tác dụng trong OpenLane 2.3.10. Antenna cần thử riêng
   nhóm diode/repair; slew vẫn cần phân tích pin cụ thể. Không nới giới hạn
   checker hay bỏ góc để che lỗi.
3. Tag kế tiếp `m6-50mhz-04`; mỗi lượt chỉ đổi một nhóm, lưu input và lý do.
   Giữ 20 ns vì setup hiện đã qua; nới chu kỳ không tự chữa antenna/slew/cap.
4. Không sửa rtl/nna*.sv; nếu thực sự cần RTL thì dừng báo Quân. Level 2 chờ
   Quân đồng ý. Không mở PR, không đụng main. Chỉ Claude đánh dấu Đã duyệt.

GDS/hash chỉ là bằng chứng output, chưa phải bản signoff sạch. Fmax ước lượng
lượt 03 là 59,74 MHz (`1000/(20−3,2604)`), **không phải tần số đã chạy kiểm**;
tần số STA được kiểm là 50 MHz với ràng buộc I/O của resolved config/SDC.


### T031 — Chốt lượt 13 (2026-11-13, chờ Claude duyệt)

KẾT QUẢ: FAIL — antenna còn 2 dây/2 chân. Timing 50 MHz đủ 9 góc
(setup +0,5667 ns, hold +0,0464 ns); slew/cap/DRC/LVS 0. Mã flow
12/13 chưa biết, giữ null; flow.log 13 có Flow complete nhưng wrapper
không lưu mã gốc. Cấu hình mặc định tái lập 13, PNR 0,50 ns/signoff
0,75 ns. Không mở 14, không sửa RTL, không mở Level 2, chưa đóng M6.
Kiểm mới: make check lint, analyzer/collector/wrapper tests, bash -n PASS.
Chi tiết: AI/T031-M6-KETQUA.md (từ gốc repo), sổ L39–L42.


### T031 lượt 14 — PASS, chờ Claude duyệt

| Lượt | Setup ns | Hold ns | Slew/cap | Antenna dây/chân | Cell µm² | Flow exit |
|---|---:|---:|---:|---:|---:|---:|
| 11a | +0.6543 | +0.0454 | 0/0 | 4/6 | 83068.4 | 0 |
| 11b | +0.9713 | +0.0745 | 20/2 | 0/0 | 101121 | 2 |
| 12 | +0.5706 | +0.0452 | 0/0 | 3/3 | 87264.9 | không biết |
| 13 | +0.5667 | +0.0464 | 0/0 | 2/2 | 87517.7 | không biết |
| 14 | +0.3638 | +0.0455 | 0/0 | 0/0 | 91874.4 | 0 |

Chọn cấu hình 14 làm mặc định sau khi flow và analyzer cùng qua. Không mở 15/Level 2.


### T033 — Power/FPGA đã đo, chờ Claude duyệt

| Top | LUT | FF | BRAM36 eq. | DSP | Toàn bộ setup/hold ns | Nội bộ setup/hold ns | Fmax nội bộ ước lượng MHz |
|---|---:|---:|---:|---:|---:|---:|---:|
| nna | 965 | 699 | 0 | 1 | +5.395 / -1.528 | +6.173 / +0.061 | 72.32 |
| soc | 2701 | 1603 | 24 | 5 | +6.201 / -1.249 | +6.201 / +0.051 | 72.47 |

Power 4,091753 mW, năng lượng 30,7340 µJ/ảnh trong cửa sổ ghi.
Global FPGA hold FAIL, nội bộ PASS; startup shortcut còn cần Administrator.
Báo cáo mới: AI/T033-M6-REPORT.md từ gốc repo.
