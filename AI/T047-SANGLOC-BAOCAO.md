# T047 — báo cáo sàng lọc Phần B (Codex B)

KẾT QUẢ: **s1 = CANNOT-VERIFY; s2 = CANNOT-VERIFY**. Dừng trong B0, trước B1/B2.
Ngày 2026-11-20. Không có kết quả placement/routing mới; không kết luận sơ đồ FAIL vật lý hoặc đạt (e).
Nguồn dưới đây tính từ `/home/quanpham071204/soc-teleport/`; `R=SoC/reports/m6-l2/soc-T047/`.

## B0 — đã chạy và điểm dừng

| Mục | Kết quả thật | Bằng chứng |
|---|---|---|
| B0.1 | Docker rỗng, lấy được khóa; image đúng digest, PDK đúng `0fe599b2afb6708d281543108caf8310912f54af`; RAM available 23 GiB, swap dùng 0 GiB; hai tag chưa tồn tại | `R/preflight-host.json` |
| B0.1 nền | Có đủ d23 DEF/ODB và các file yêu cầu; đã băm 8 file. RSS đỉnh được ghi trong stats d02–d36 là 2 GiB, dưới ngưỡng hỏi 7 GiB | `R/preflight-host.json`, `R/baseline-auxiliary.json` |
| B0.2 | Image báo OpenLane 2.3.10; CLI có `--to`, `--run-tag`; lấy `Steps` bằng `dir()`, áp dụng gating theo resolved: GPL=23, power checker=25, GRT=34, PostGRT repair=36 | `R/dryrun-final-audit.json` |
| B0.3 | Cho phép s1 về loại obstruction: blockage đặt cell, không tạo obstruction kim loại tín hiệu. Hiệu lực trên row/cell của s1 chưa chạy | `R/dryrun-final-audit.json` |
| B0.4 | `dry-T047-s1` rồi `dry-T047-s2`, mỗi tag nháp một lần, tới JsonHeader, đều exit 0; loader nhận đúng 10/0 hộp, 16/16 vị trí/hướng, die 3300×3100/3460×3100 | `R/config-audit.json`, `R/dry-T047-s{1,2}.{log.gz,exit.txt}` |
| B0.4 khóa lạ | Chỉ cảnh báo `PL_MACRO_HALO` unused, khóa giữ nguyên từ d và đã ghi trong EXPERIMENTS; không có khóa lạ mới. Cảnh báo nạp config nằm trong stdout, không nằm trong `runs/*/warning.log` | `R/config-audit.json` |
| B0.5a | Tâm/bbox chân khớp 1926/1926, sai số lớn nhất < 0,000001 µm; N 637/637, FS 537/537, FN 330/330, S 422/422 | `R/selfcheck.json` |
| B0.5b | Bbox chân và thân macro khớp đủ 51/51 mục trong macro-geometry | `R/selfcheck.json` |
| B0.5c | Đã tạo hai baseline JSON, nhưng L trên toàn tập không xác định: 196/250 liên kết có terminal nằm trong macro; chưa hoàn thành toàn bộ các phép đo mục 5 | `R/baseline-d23.json`, `R/baseline-d36.json` |
| B0.6 | **CANNOT-VERIFY**: ánh xạ đủ 250/250 nhưng không có N600/vòng toàn tập để chứng minh ngưỡng ≥200/≥225; không tự nới định nghĩa | `R/proxy-calibration.json` |

Trích mã B0.3 trong image (đường dẫn đầy đủ, số dòng và source lưu ở JSON):
`openlane/scripts/openroad/floorplan.tcl:95` gọi `odb::dbBlockage_create ...`, rồi `:100` gọi `initialize_floorplan`.
`openlane/steps/openroad.py:917–920` khai báo FP_OBSTRUCTIONS là list tuple 4 Decimal, mô tả không tạo placement site tại đó.
`cut_rows.tcl:17–20` chỉ truyền endcap/halo cho `cut_rows`, không đọc FP_OBSTRUCTIONS; vùng cấm này có từ lúc khởi tạo floorplan.
MACROS dùng dictionary Macro, instances có location/orientation; schema thực và mọi kết quả tìm chuỗi Python/Tcl lưu cùng JSON.
Chưa dùng floorplan s1 để chứng minh số row/cell chồng hộp thực bằng 0.

## Vì sao proxy không xác định

Mục 5 yêu cầu tâm bbox chân làm terminal và cấm đường đi xuyên phần trong cả 16 hình chữ nhật macro.
Ví dụ trên **d23**: `g_cpu_sram.u_cpu_ram.g_bank[2].u_macro/din0[11]` có tâm **(1859,63; 535,69) µm**,
trong thân macro **[1679,92; 119,68; 2363,02; 536,22] µm**, cách biên gần nhất **0,53 µm**.
Tâm này không thuộc miền đi được; mọi đường liên tục ra ngoài phải đi qua phần trong macro trước khi tới biên.
Đây là 329 lượt terminal (327 chân khác nhau) trên 196 liên kết, không phải sai biến đổi hướng: tự kiểm bbox đã khớp toàn bộ.
Không tự chiếu tâm ra mép, thu nhỏ vật cản, thêm cạnh thoát macro hoặc bỏ macro của terminal: các cách ấy đều bổ sung quy tắc chưa đăng ký.
Kiểm bốn trường hợp nhỏ (không vật cản, phải vòng, đi trên biên, terminal trong vật cản) đều khớp kết quả hình học, lưu ở `R/proxy-calibration.json`.

## Bảng đo cạnh dự đoán

| Đại lượng | d23 đã đo | d36 đã đo | Dự đoán s1/s2 | s1/s2 thực tế |
|---|---:|---:|---|---|
| Ánh xạ neo /250, có kiểm function/direction/parity | 250 | 250 | CHƯA ĐĂNG KÝ (B1 chưa vào) | null / null |
| Liên kết có L xác định /250 | 54 | 54 | CHƯA ĐĂNG KÝ | null / null |
| N600 / số vòng / p95 toàn tập | null / null / null | null / null / null | CHƯA ĐĂNG KÝ | null / null |
| Min / median / max / tổng L toàn tập | null | null | CHƯA ĐĂNG KÝ | null / null |
| Straddle, theo tâm chân | 100 | 100 | CHƯA ĐĂNG KÝ | null / null |
| Tổng HPWL tín hiệu, bỏ nguồn và clock gốc (µm) | 1523135,4235 | 2144871,5825 | CHƯA ĐĂNG KÝ | null / null |
| MST clock trước CTS / clk→sink max (µm) | 49890,923 / 5967,56 | không áp dụng trước CTS | CHƯA ĐĂNG KÝ | null / null |
| Buffer buf/clkbuf | 32 | 9304 | CHƯA ĐĂNG KÝ | null / null |

Nguồn: `R/baseline-d{23,36}.json`, CSV cùng tiền tố; mỗi JSON kèm SHA-256 DEF, resolved, LEF, dữ liệu neo và script.
Clock d23: 3001 sink trực tiếp, đồ thị L1 k=10 liên thông rồi Kruskal; số clock d36 trong JSON chỉ là net gốc sau CTS, không dùng để so cây clock d23.
54 chiều dài của tập con được giữ riêng trong JSON, không dùng làm thống kê cho 250 liên kết.
Log GPL cuối có HPWL là dòng Iter 1610, **1497962219 DBU**; đây là số riêng của GPL, không thay HPWL tính bằng tâm chân.
Các phép đo còn thiếu của mục 5 được liệt kê ở Chưa kiểm; không điền 0 để thay chúng.

## Cổng G1–G9 và trình tự B1–B4

| Cổng | s1 | s2 | Lý do / nguồn |
|---|---|---|---|
| G1 ánh xạ và netlist tương đương | CHƯA KIỂM | CHƯA KIỂM | Không có netlist tổng hợp sàng lọc mới; 250/250 ở trên chỉ là nền d |
| G2 N600 ≤50 | null | null | `R/s1/measure.json`, `R/s2/measure.json`; B0 chặn |
| G3 vòng ≤25 | null | null | Cùng nguồn |
| G4 p95 ≤550 µm | null | null | Cùng nguồn |
| G5 nguồn 16 macro | CHƯA KIỂM | CHƯA KIỂM | Chưa chạy PDN/checker ứng viên |
| G6 tên/master/địa chỉ/kết nối | CHƯA KIỂM | CHƯA KIỂM | Loader nhận cấu hình, chưa có DEF ứng viên |
| G7 HPWL và clock không tăng | null | null | Chưa có GPL ứng viên |
| G8 GRT xong, overflow 0 | CHƯA KIỂM | CHƯA KIỂM | Chưa chạy GRT ứng viên |
| G9 obstruction hiệu lực | CHƯA KIỂM | không áp dụng | Chưa có placement/row s1 |

B1 **chưa vào**, không tạo dự đoán số hoặc prediction commit khi nền chưa hiệu chuẩn; không có `prediction.md` đã đăng ký.
B2 **chưa vào**, không viết/chạy runner sàng lọc, không có started/invocation giả. B3 **chưa vào**, không có CSV liên kết ứng viên.
B4 ghi báo cáo, EXPERIMENTS, NOTES và COMMIT-LIST; commit cục bộ bằng danh sách tường minh, không push.

## Lỗi đã gặp và xử lý

1. Parser LEF tự viết lần đầu exit 1: regex đòi một dấu cách sau END trong khi SRAM LEF dùng bốn. Đã sửa thành khoảng trắng linh hoạt,
   giữ `R/selfcheck-attempt1.stderr.txt`; tự kiểm lại exit 0, đủ 1926 chân. Chỉ sửa harness B0, không tiêu tag.
2. Audit cảnh báo lần đầu AssertionError vì đọc nhầm `warning.log` thay stdout nạp config; chẩn đoán rồi kiểm stdout đã lưu, không chạy lại Docker.
   Ghi tại `R/harness-diagnostics.txt`.
3. Dijkstra không định nghĩa được L cho terminal trong vật cản theo đề; giữ `null`, dừng B0. Không sửa ngầm quy tắc để vượt hiệu chuẩn.
4. Có hai runner cùng đề khởi động gần đồng thời. Artifact của PID12505 ghi nhận script dryrun bị thay đổi đồng thời,
   nên phiên đó tự SIGSTOP runner PID12455 để tránh tiếp tục tự động; `ps` hiện xác nhận runner này ở trạng thái T.
   Nguồn/hash và snapshot lưu tại `R/concurrency-summary.json`; bốn file `R/b0/` của phiên kia giữ nguyên, không đưa vào commit của tôi.
   Event có thêm `dry-T047-introspection` 08:15:02–04Z exit 0, phù hợp thời điểm phiên khô kia; argv container đó **CHƯA KIỂM**.
   Event toàn khoảng không có container chồng nhau. Không khởi chạy/dừng thêm tiến trình của phiên kia.
5. B4 từng stage nhầm bốn file phiên kia khi liệt kê đệ quy; đã gỡ riêng chúng khỏi index, không sửa/xóa file.
   Log console gốc giữ nguyên, bản commit là gzip không mất dữ liệu; CSV xuất từ JSON dùng LF để qua kiểm whitespace.

## Đã kiểm

- Các mục B0.1–B0.4 nêu trên; parser DEF/LEF thuần Python trên host, không binding OpenROAD/analyzer cũ; ánh xạ/parity đủ 250 trên cả d23/d36.
- Danh sách thay đổi config chỉ gồm MACROS (instances), DIE_AREA (s2), FP_OBSTRUCTIONS (s1); không có núm điện/PDN/synthesis mới.
- Hai tag nháp giữ nguyên trong runs; các hash nền yêu cầu không đổi; sau kiểm Docker rỗng, hai tag sàng lọc vẫn chưa tồn tại (`R/postflight.json`).

## Chưa kiểm

- Toàn bộ cổng ứng viên; tương đương netlist mới; dout0→site 512 chân; kết nối SPECIALNETS và cảnh báo PDN ứng viên;
  row/cell chồng hộp s1; overflow ứng viên; phân loại cạnh MST toàn tập; net>600/net vòng toàn chip d36/ứng viên; thời gian/RAM ứng viên.
- `d34/or_metrics_out.json` nền không có khóa chứa overflow; chưa xác nhận nguồn overflow khác. Không suy absent=0.
- Chức năng/RTL test, DRT, RCX, STA signoff chín góc, LVS, DRC, antenna, Magic ứng viên; chưa có bằng chứng đạt (a)–(e).

## Ngân sách và đề xuất

`soc-T047-s1`: **0 lần**; `soc-T047-s2`: **0 lần**. Hai lượt JsonHeader nháp không phải sàng lọc tới bước 36.
Harness của phiên ghi 5 container: 3 lượt đọc introspection và 2 JsonHeader, tất cả exit 0; event nhãn khác đã nêu riêng ở trên.
**0 flow đầy đủ, 0 Magic, không push**, không sửa RTL/SPEC/SDC/flow_t040, không đụng runtime hay ghi đè T042-d.
Theo mục 9: đề xuất sửa/đăng ký lại quy tắc terminal của proxy bằng đề riêng, hiệu chuẩn lại trên d trước mọi sàng lọc;
không mở flow từ kết quả này. Hai tag sàng lọc hiện chưa dùng; chính sách tag cho đề sửa do Claude + Quân quyết.
Ngân sách bước sau còn **2 flow đầy đủ + 1 Magic**. T042-d tiếp tục là bản giữ; (e) không được báo đạt.

SANGLOC-BAOCAO: DONE
