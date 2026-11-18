# T044-H1 — rà độc lập mã chạy theo C7, 2026-11-18

KẾT QUẢ: FAIL C7 — CÓ LỖI CHẶN, CHƯA ĐỦ ĐIỀU KIỆN CHẠY PROBE 1.
Đối tượng: HEAD `9e7eeba5cfa1f44f24ea78276cb471834935a5a9`, bản source đã commit.
Chuỗi gọi P2 và bộ tham số chính đúng trên mã; audit vòng antenna và quản lý vòng đời container còn lỗi.
Allocation/manifest cũng chưa theo quyết định chấp nhận entry và C7 mới nhất.
Đã kiểm tĩnh và dùng fixture Python trong RAM; không chạy Docker/OpenLane/OpenROAD/STA/Magic.
Chỉ tạo báo cáo này; không sửa source, allocation, manifest, NOTES, sổ nhóm; không commit/push.
Không có kết quả điện, placement, route hoặc signoff mới từ phiên rà này.

## 1. Phạm vi và căn cứ

Đã đọc `AI/AGENTS.md`, toàn bộ `AI/T044-H1-DE-merged.md`, đặc biệt mục 4, 5, 7;
`AI/T044-H1-RASOAT-DE.md`, gồm phần Quyết định của Claude và C7 cuối file.
Chỉ thị trực tiếp của Quân giới hạn file ghi vào báo cáo này, nên không ghi NOTES/TASKS/LOCK.
Đã đọc quy tắc nhóm và LOCK hiện trống tại `/mnt/d/Hoc/261/AI/_nhom/`.

Đọc đầy đủ năm file C7, `prepare_t044_h1.py`, cả ba `validate_*.py`.
Đọc thêm các phụ thuộc audit/annotation/final-audit/collector và hồ sơ có sẵn để
không kết luận chỉ từ tên hàm: manifest, allocation, bindings, resolved, steps,
CLI help, preflight validation, target anchors, cha T040 và đối chứng T043/d42.
Không gọi các script tiền kiểm vì chúng cũng ghi file và/hoặc mở công cụ thiết kế.

Trong phần dưới, tên file nguồn không có tiền tố đều nằm tại
`SoC/reports/m6-l2/soc-T044-H1/source/`. Số dòng theo bản đã rà.
“Đúng trên mã” không đồng nghĩa binary đã chạy qua cổng.

## 2. Nguồn đã tra và giới hạn nguồn

| Nguồn | Đã dùng để đối chiếu | Giới hạn |
|---|---|---|
| Đề merged mục 4.1–4.3, 5.1, 7; quyết định C1–C7 | Chuỗi, phạm vi, khôi phục, tài nguyên và quyền Probe 1 | Đây là chuẩn yêu cầu, không phải bằng chứng thực thi |
| `preflight/bindings.json`, `preflight/source-notes.md` | Body Tcl đã lưu của `repair_antennas`, `global_route`, `repair_design`, `detailed_placement`, annotation và check antenna; binding status công khai | Hồ sơ do bên viết tạo; phiên này không tái lấy từ image |
| `AI/T044-H1-RASOAT-DE.md` mục 2 | Nguồn ghim OpenROAD `edf00dff…`: db.h, DPL, resizer, GRT; phân biệt khóa driver và tải | Đã đọc bản rà trước; không nhận là đã tự tải lại thành công source ghim |
| [GRT chính thức](https://openroad.readthedocs.io/en/latest/main/src/grt/README.html), [DPL chính thức](https://openroad.readthedocs.io/en/latest/main/src/dpl/README.html) | Giao diện incremental và placement công khai | Bản hiện hành; không dùng engine/cờ mới để suy hành vi binary ghim |
| [OpenLane openroad.py](https://raw.githubusercontent.com/chipfoundry/openlane2/main/openlane/steps/openroad.py) | Tra đường xử lý metric; có dùng Decimal; phân biệt STA nhiều góc với OpenROADStep | Nhánh main, không chứng minh riêng kiểu metric của 2.3.10; xem nghi vấn N1 |
| [flock(2)](https://man7.org/linux/man-pages/man2/flock.2.html), [Python fcntl](https://docs.python.org/3/library/fcntl.html), [subprocess](https://docs.python.org/3/library/subprocess.html) | Khóa theo file descriptor, đóng descriptor thì nhả khóa; quản lý tiến trình con phải tường minh | Đối chiếu mã supervisor; không thử giết container thật |

Đã thử tải source OpenROAD đúng commit qua GitHub/raw và OpenLane 2.3.10:
web trả Cache miss/không truy cập được. Một lần urllib chỉ đọc trong shell lỗi
DNS `Temporary failure in name resolution`. Không suy “đã đọc source ghim” từ
link tồn tại hoặc từ ghi chú người viết. Các lỗi Python/điều phối dưới đây được
xác định trực tiếp từ source cục bộ, yêu cầu và fixture, không phụ thuộc việc
đoán nhánh C++ chưa đọc lại được.

## 3. Lỗi chặn cần xử lý trước chạy

### B1 — Hồ sơ thực thi chưa theo quyết định mới: runner chắc chắn dừng trước start

Vị trí: `supervise_t044_h1.py:56–62`; `prepare_t044_h1.py:30–31,42–43,138–143`.

`allocation.json` hiện vẫn có `isolated_entry_accepted: false` và trạng thái
`WAITING_FOR_COORDINATOR_ENTRY_ACCEPTANCE`. Supervisor đòi trường này true ở
dòng 58, nên không tới `docker run`. Trong khi đó quyết định cuối bản rà đề
đã CHẤP NHẬN entry cô lập cho đúng `soc-T044-H1-1`. Đây là hồ sơ chưa đồng bộ,
không phải thiếu một quyết định cần xin lại.

Ngay cả khi chỉ đổi allocation, kiểm hash dòng 60–62 vẫn dừng: manifest được
tạo `2026-11-18T12:25:09.637500+00:00`, trước bản quyết định/C7 mới.

| File | SHA-256 trong manifest | SHA-256 hiện tại |
|---|---|---|
| `AI/T044-H1-RASOAT-DE.md` | `fd782f2452adb7ed3371803d73f5520c0a6b99c52be6e9dbc85698cd87d59355` | `91b08b9911c428ea4007fe866b4c00540644bfe565e6d943a5aa45740ef2bc3d` |

Sửa cần có: bên thực thi cập nhật allocation theo quyết định đã có, tái lập
manifest sau sửa source/hồ sơ, commit mới trước started và rà lại theo C7.
Không gỡ kiểm hash/assert để chạy vượt qua. Bản rà này không sửa các file đó.

### B2 — Cổng `stale_split_wire` dùng sai mốc khi vào vòng antenna tiếp theo

Vị trí: `repair_electrical_t044_h1.tcl:39–44,129–145`;
`audit_t044_h1.py:282–285`.

Mọi `h1_audit`, kể cả `antenna-pre-drt-$round`, đều so với d42 nguyên gốc.
Điều kiện báo stale là: net gốc thuộc allowed, tập terminal khác d42 và hiện
còn wire. Điều kiện này hợp lý ở DRT chính, nhưng sau DRT chính, wire trên
net đã tách là **wire mới vừa route**, không còn là wire của trước khi tách.

Ví dụ Probe 1 tách hai net A/B, DRT chính route xong cả hai; antenna chỉ sửa
A. B vẫn giữ wire mới hợp lệ, nhưng khác kết nối d42, nên audit trước DRT
antenna báo `stale_split_wire B` và abort. Tức một vòng antenna cần thiết có
thể bị chặn bởi net hoàn toàn không bị sửa trong vòng ấy.

Đã chạy đúng thân hàm `audit()` bằng fixture dictionary trong RAM, stub riêng
hàm lấy đồ thị baseline để thu fixture còn một root (không import odb):

```text
buffered root after completed primary DRT; post-drt passed=True errors=[]
same root, fresh wire retained before next antenna DRT;
pre-drt passed=False errors=[['stale_split_wire', 't']]
```

Sửa cần có: giữ d42 làm chuẩn bất biến cell/phạm vi; tách chuẩn topology/wire
ngay trước mutation từng vòng để xác định đúng net vừa đổi kết nối và wire
cũ của vòng đó. Không xóa toàn bộ wire của các net khác d42 để chiều audit,
không bỏ cổng stale, không thêm fallback hoặc lượt sửa ngoài đề.

### B3 — Chưa có cổng displacement 225 cho cell sinh trong antenna

Vị trí: `repair_electrical_t044_h1.tcl:123–129,139–153`;
`audit_t044_h1.py:278–281`; `audit_final_t044_h1.tcl:8–14`.

Seed chỉ được lấy từ `repair.json.gz` sau repair điện. Hai audit placement và
pre-DRT chính nhận seed này. Các audit trong/sau antenna không truyền seeds;
audit cuối sau filler lại chỉ dùng `repair.json.gz`. Trong Python, khoảng
dịch chỉ được kiểm nếu `seeds` tồn tại **và tên cell có trong snapshot đó**.
Vì thế diode được sinh ở các vòng antenna không bao giờ có seed/kiểm delta
225; legalizer nội bộ của `repair_antennas` không được đối chiếu bằng audit
độc lập này. `check_placement` kiểm legal không chứng minh trần displacement.

Mục 5.1 yêu cầu cell mới legal, mỗi trục ≤225; mục 4.1 yêu cầu giữ khóa qua
mọi legalize và khai trạng thái cell mới. Chưa đủ cổng để nhận tuân thủ ở
nhánh có diode mới. Đây là thiếu kiểm, **không phải đã đo diode dịch quá225**.

Sửa cần có: hồ sơ seed/delta theo từng cell mới của mỗi vòng, kiểm trước/sau
legalize tương ứng bằng giao diện công khai. Nếu API đã duyệt không cho lấy
mốc đó thì báo rõ điểm đề chưa triển khai được để điều phối xử lý trước chạy;
không tự miễn diode, tăng displacement hay gọi thêm repair để đo.

### B4 — Khóa container không được giữ đúng vòng đời khi supervisor lỗi/bị dừng

Vị trí: `supervise_t044_h1.py:41–42,94–112`.

Nhánh bình thường giữ `fcntl.flock` đúng file chung, tương đương khóa flock
trên Linux. Tuy nhiên từ `Popen` đến `wait/inspect/rm` không có `try/finally`
hoặc handler SIGTERM/SIGINT bảo đảm dừng và xác nhận container của chính lượt.
Nếu chỉ tiến trình supervisor nhận SIGTERM, hoặc có exception trong vòng theo
dõi, nó thoát và đóng descriptor khóa. Tiến trình docker/daemon không tự bị
chấm dứt chỉ vì Python cha thoát. Container có thể tiếp tục trong lúc khóa
đã nhả và theo dõi RAM đã mất; vi phạm C4 “giữ khóa suốt đời container”.

`docker ps` trước start không sửa được trường hợp này. Nó giúp lần supervisor
khác từ chối, nhưng không bảo vệ một lượt Magic chỉ dựa vào cùng khóa.
Chưa chạy thử tình huống này bằng container; kết luận dựa mã và cơ chế
descriptor/process của nguồn đã tra.

Sửa cần có: đường thoát lỗi/tín hiệu giữ khóa đến khi container của mình đã
dừng và được xác nhận; lưu exit nguyên nhân/finished/inspect dù thất bại.
Không dừng container của hướng khác, không mở container phụ để kiểm.

## 4. Nghi vấn có thể làm gãy sớm, chưa xác minh đủ trên bản ghim

### N1 — Cổng 54 metric so trực tiếp số có thể khác kiểu Decimal/float

Vị trí: `flow_t044_h1.py:40–45`.

Reference được đọc bằng `json.loads()` mặc định thành float; metric trong
`state.metrics` được so bằng `!=`, không chuẩn hóa kiểu. Tra nguồn OpenLane
hiện hành thấy có đường dùng Decimal cho metric; STA nhiều góc có đường
thu metric riêng, nên **chưa kết luận kiểu thực tế của baseline STA 2.3.10**
từ riêng OpenROADStep/main.

Đã tái hiện rủi ro bằng đúng dữ liệu reference hiện tại: đọc cùng một JSON
bằng `parse_float=Decimal` và mặc định thì 18/54 khóa khác nhau, dù chuỗi in
ra giống nhau. Ví dụ `Decimal('0.22306357392570098')` khác float cùng chữ số.
Chạy đúng thân `prepare_env()` trích từ AST với state giả Decimal cho kết quả:

```text
ValueError: Fresh d42 baseline does not match all 54 reference metrics
```

Đây là fixture Python, không phải đã chạy OpenLane/baseline mới. Cần kiểm
nguồn parser đúng 2.3.10 hoặc kiểm kiểu từ State đã nạp trong phép đọc đã
được phép trước mutation; dùng cùng biểu diễn số chính xác ở hai phía,
không chữa bằng tolerance tùy tiện hay nới ngưỡng. Các `validate_*` hiện
không gọi `T044H1Repair.prepare_env()` nên không loại được nghi vấn này.

### N2 — Guide-to-pin chỉ là kiểm bbox/lớp gộp, không chứng minh pin access thật

Vị trí: `audit_t044_h1.py:107–118,289–317`.

Snapshot lưu bbox hợp của pin và tập lớp toàn pin, không lưu từng rectangle
đã transform theo lớp. Guide có thể chạm phần rỗng của bbox, hoặc chạm bbox
ở một lớp chỉ xuất hiện tại phần geometry khác. Ngoài ra vòng kiểm component
theo lớp bỏ qua diode ở dòng309–310; diode chỉ còn phép chạm bbox 2D trước đó.

Fixture Python với diode khai chỉ có lớp met5 nhưng guide chỉ met1 vẫn được
hàm audit nhận PASS nếu bbox chồng nhau. Điều này chứng minh diode không
được kiểm theo lớp/component ở hàm này; **không chứng minh DRT ghim chắc chắn
không tạo được đường pin-access/via cho một thiết kế thật như vậy**.

Để đáp ứng câu “guide nối được tới đúng pin” ở mục 5.1, cần đối chiếu từng
shape/lớp thật cùng quy tắc pin-access của DRT ghim, gồm diode. Chưa tái đọc
được nguồn DRT ghim nên không gọi đây là một DRT-0218 đã xảy ra, và không
nhận phép bbox là bằng chứng đã loại hết nguyên nhân DRT-0218 của T043.

## 5. Đối chiếu tuần tự mục 4.3

| Bước yêu cầu | Mã/hồ sơ đã kiểm | Kết luận trong phạm vi chỉ đọc |
|---|---|---|
| 1. Nạp mới d42, cấu hình nền, manifest đầy đủ trước sửa | Supervisor70; Tcl2–21,71–104; prepare44–91; audit99–158 | Chọn đúng state stage42, nguồn mount ro. ODB42 băm lại khớp `0ff64527…e64cd4`. Chưa chạy load thực của lượt mới |
| Khóa PLACED→FIRM, giữ FIRM/LOCKED, lưu từng instance | Tcl73–79,95–98; restore24–37; audit168–189 | Đúng trên mã. Không lấy số hardcode làm tập khóa, không đổi getOrigin/getLocation, không trả hàng loạt về PLACED. Status bất ngờ sẽ dừng |
| Dont-touch đúng 269 driver và các net ngoài target | Tcl80–103; audit143–158,175–202 | Đúng tập theo manifest hiện có:269 driver, driver∩load=0,0 BTerm;34.727 net ngoài target gồm578 clock. Không khóa cả tải; cờ gốc được lưu/khôi phục riêng |
| 2. Antenna nền sạch, một call init P2, audit ngay | Tcl104–110; bindings body check/repair | Có check số net=0 và đúng `repair_antennas <diode> -iterations 1 -ratio_margin 0` một lần ngoài loop. Audit init cấm thêm/xóa cell/net và đổi target/protected ngoài status/cờ tạm. 0 pin suy từ checker net sạch, chưa có lần chạy mới |
| 3. Start incremental, placement RC/estimate, annotation | Tcl8,112–118; check_annotation8–18 | Đúng thứ tự, report redirect đồng bộ rồi kiểm. Không estimate global-routing. Chưa chứng minh annotation thật phủ269 driver |
| 4. Đúng một repair 40/40 length0, audit trước DPL | Tcl119–123; flow30–39; config197–200 | Có đúng một call, không vòng điện phụ. Snapshot repair lưu seed; verbose giữ log RSZ. Xem N1 trước khi coi flow vào được Tcl |
| 5. DPL displacement225, check/audit | Tcl124–126; audit278–281; bindings Tcl | Đúng scalar225. Body Tcl đã lưu chia theo site/row bằng số nguyên; seed trước DPL. Audit delta buffer chính có; nhánh antenna thiếu ở B3 |
| 6. End incremental khi cell cũ còn khóa, cổng trước DRT | Tcl127–130; audit161–323 | Cùng Tcl process/router context; child audit chỉ đọc snapshot không thay context cha. Có cổng lỗi cứng. Stale wire/guide kiểm trước DRT chính; giới hạn N2 và lỗi tái dùng ở B2 |
| 7a. DRT chính, nguồn/audit, checker | Tcl59–69,130–133 | Một call DRT, seed42; DRT_OPT_ITERS trong resolved=64; lớp min/max kế thừa. Nguồn được nối trước audit. Physical disconnected/TrDRC checker nằm trong flow sau toàn bộ H1, chưa có checker riêng giữa DRT chính và antenna |
| 7b. Block antenna ≤4 vòng, mỗi vòng một repair/DRT | Tcl134–148 | Đúng trần4 và margin0; chỉ chạy khi remaining>0. Khóa PLACED cell mới trước vòng; check placement và audit trước/sau DRT mỗi vòng. B2/B3 chặn nhánh này; status side effect nội bộ chưa tái xác minh trên binary |
| 7c. Audit cuối, phục hồi từng instance/cờ, placement/nguồn/neo | Tcl149–155; audit mode restored; final audit | Có audit trước và sau restore; cell cũ phải về đúng status/cờ gốc. Có thêm audit sau filler trước RCX. Không nuốt lỗi để xuất state thành công |
| 7d. RCX mới ba RC rồi STA mới chín góc | flow60–70; supervisor67–72; preflight steps | Range chỉ từ baseline RCX tới STAPostPNR, có final RCX/STA. Collector còn kiểm đường dẫn SPEF cuối. Chưa chạy RCX/STA ứng viên |

Tái đếm từ **JSON manifest có sẵn**, không tái đo ODB:117.957 instance,
36.856 PLACED/16 FIRM/81.085 LOCKED;34.998 net gồm34.418 SIGNAL/578 CLOCK/
1 POWER/1 GROUND;2.499 diode/9.304 buffer. Có đúng269 driver riêng,0 giao
driver–load,0 BTerm,0 tải có dont-touch gốc; manifest ghi0 dont-touch gốc
trên mọi instance/net. Đây là kiểm tính nhất quán của hồ sơ, không xác thực
lại mọi binding/geometry từ DB.

Input config H1 so với input config d chỉ khác flow, bốn biến H1 và rewrite
đường dẫn RTL/blackbox tương đương. So resolved sau chuẩn hóa tiền tố Volare
chỉ còn DESIGN_DIR, PDK_ROOT, flow/meta và bốn biến H1. Symlink PDK hiện trỏ
đúng phiên bản `0fe599b2…54af`. Không thấy đổi macro/clock/margin nền, GRT
length300/CTS1000. Không kết luận SPEF d42 và stage52 giống nhau: băm ba cặp
SPEF thực tế khác; prepare ghi riêng cả hai tập và so report/metric, không
trộn SPEF52 vào ODB42 trong chuỗi P2.

## 6. Tài nguyên, điều cấm và lỗi nhẹ

### Những điều đúng trên đường chạy thông thường

- RAM: `memory()` dòng25–30 dùng MemAvailable và SwapTotal−SwapFree theo
  byte; điều kiện đúng là **available<1 GiB VÀ swap_used>14 GiB**, không OR.
  Kiểm trước container, lặp mỗi3 giây; khi chạm ngưỡng gọi stop container
  chính với grace10 giây và ghi memory_stop. Chưa kiểm thực tế ngưỡng dừng.
- Supervisor lấy `LOCK_EX|LOCK_NB` trên `~/.openlane.lock` trước kiểm Docker/
  Magic, giữ object lock tới cuối nhánh thường. Không chỉ tạo file khóa.
  Từ chối khi docker ps có container hoặc `pgrep -x magic` thấy Magic.
  Chưa xác minh các runner khác trên máy đều dùng khóa này. Lỗi vòng đời B4
  vẫn còn; khóa advisory không ngăn tiến trình khác bỏ qua quy ước.
- Có đúng một câu `docker run` theo invocation chính; các audit chạy process
  OpenROAD con **trong cùng container**, không phải container thứ hai.
  Không có `--dockerized` để OpenLane tự tạo container lồng.
- Có nguyên cờ `--network=none --pull=never --memory=8g`, image ghim digest,
  `NNA_CTS_OVERLAY=0`, jobs4 và Tcl thread4. SoC mount `/work:ro`, PDK
  `/pdk:ro`; runtime `/out` ghi. Preflight H1 có mount con rw riêng: đó là
  output tiền kiểm, nhưng phải ghi nhận ngoại lệ này, không nói mọi mount ro.
- Tag/range/initial-state cố định Probe1; không có đường Probe2/full trong
  invocation chính. Không thấy fallback read_guides/write_guides/GRT toàn
  chip/set_nets_to_route, helper C++ nội bộ, dbWire_destroy, sweep, tăng margin/
  displacement, vòng sửa hold, sửa RTL/SDC/SPEC hoặc bỏ checker cuối.
- Lỗi trong Tcl: ghi failure snapshot trước restore chẩn đoán, trả lại lỗi;
  write_views thành công chỉ nằm sau tất cả audit. Lỗi trong audit con làm
  exec/catch trả lỗi trước DRT. Khôi phục chỉ các cờ gốc từng object.

### Lỗi nhẹ và thiếu bằng chứng phụ

1. `validate_final_t044_h1.py:7–19` chỉ dùng `info complete`, nghĩa là kiểm
   Tcl cân bằng/đủ câu về cú pháp ngoài; không kiểm lệnh tồn tại, arity,
   biến env, namespace hoặc thân lệnh chạy được. Tên thông báo “PARSE_VALID”
   dễ bị đọc quá mức. Chính JSON có `bodies_executed:false`, nên không lấy
   kết quả này làm chứng minh P2 hoặc cổng metric đã chạy.
2. `validate_config_t044_h1.py` chỉ dựng class graph/config và kiểm vị trí
   step; `validate_t044_h1.py` có query STA chỉ đọc nhưng không thử
   `T044H1Repair.prepare_env`. Cần ghi đúng giới hạn này trong bàn giao.
3. `prepare_t044_h1.py:74–85` so từng checks tìm được nhưng không assert tập
   corner chính xác đủ9; số4536 lấy từ CSV tham chiếu, không tự parse lại
   mọi checks mới. Dữ liệu hiện có đủ9 theo hồ sơ, nên chưa là lỗi làm lượt
   hiện tại sai, nhưng tiền kiểm thiếu chặn khi thiếu report về sau.
4. Khóa displacement trong audit dùng `225000` DBU, chưa lưu/kiểm units trong
   snapshot. Với Sky130 đang dùng1000 DBU/µm thì đúng; nên khai/kiểm units
   thay vì coi constant là kiểm độc lập trên mọi DB.
5. Supervisor kiểm hash sau chạy nhưng chỉ ghi `unchanged:false`, không
   nâng exit lên FAIL (`supervise:117–125`); collector chưa gắn trường này
   vào cổng. Đường thường dùng nguồn ro trong container, nhưng thay đổi từ
   host vẫn cần được phản ánh ở kết luận, không chỉ ở file telemetry.
6. `collect_t044_h1.py:115–116` có thể ghi technical_sequence_complete khi
   chỉ thấy marker và chưa có failed gate, không kiểm đủ tập gate bắt buộc;
   cũng không tự chạy từ wrapper. Collector kiểm rc/STA riêng khi chấm cuối,
   nên không gọi marker này là PASS cổng toàn probe. Bên chạy phải gọi
   collector sau khi đã lưu mã thoát gốc, kể cả khi flow fail.
7. Sau primary DRT, audit Python kiểm đồ thị logic/kết nối nguồn, không thay
   checker disconnected vật lý hoặc DRC. Flow có TrDRC/disconnected sau
   toàn H1, còn mục4.3 bước7 mô tả checker trước block antenna. Cần làm rõ
   mốc kiểm giữa vòng, không suy DRT không throw là DRC0/disconnected0.

## 7. Đã kiểm và chưa kiểm

### Đã kiểm trực tiếp trong phiên

- Đọc mã và đối chiếu từng bước, status từng instance, dont-touch,
  restoration, nguồn, anchors, guide/wire, cổng trước DRT/sau antenna,
  số call, tham số và giới hạn runtime như trên.
- Python AST parse đủ15 file `.py` trong source; `bash -n run_t044_h1.sh`
  qua. Không import/chạy module flow/supervisor/prepare/validate/selfcheck.
- Fixture Python thuần trong RAM tái hiện B2, rủi ro N1 và giới hạn N2;
  không sửa ODB, không gọi init/repair/place/route, không ghi fixture ra file.
  Đây là kiểm phần mềm audit, không tính probe thiết kế.
- Băm ODB42 hiện có khớp hash cha; băm source đối chiếu manifest: đủ21 file
  nguồn thường khớp. Manifest có1263 mục; phiên này không tái băm hết1263.
  Xác nhận hash bản quyết định lệch, allocation còn false; lúc rà chưa có
  `soc-T044-H1-1/started.txt` hoặc runtime/runs tag đó.
- Đối chiếu config input/resolved và symlink PDK; tái đếm JSON manifest như
  mục5. Không nhận số từ manifest là phép đo OpenROAD mới.
- Tra nguồn công khai, nêu rõ nguồn main/latest và source ghim không tải
  lại được. Không gọi Docker, kể cả docker ps/info/inspect, trong phiên này.

### Chưa kiểm

- Kiểu metric/parser thực tế của OpenLane2.3.10 (N1); body/check return của
  mọi helper trong image; side effect status của antenna nội bộ trên đúng
  binary. ELF/bindings mới chưa tái xác minh; chỉ đọc hồ sơ trước.
- Toàn chuỗi P2 no-op trên d42, router giữ context/dirty nets thực, đủ
  annotation, repair thực, seed/legalize đồng thời trong225, nguồn/pin
  access/wire/via/guide/parity/clock trên DB sau sửa, DRT hoàn tất.
- Đường antenna có diode mới; RCX ba RC/STA chín góc mới, slew/cap/ratio,
  setup/hold, số buffer/diode ứng viên và mọi dự đoán mục5.2.
- Tài nguyên/container/lock thực của lượt mới, dừng C5, cleanup tín hiệu,
  lịch toàn máy/không chồng Magic, OOM hoặc ngân sách toàn T044.
- KLayout/LVS/Magic trên ứng viên. Không có trạng thái signoff H1 nào
  được nâng từ báo cáo này; các phần sau điểm gãy tương lai phải CHƯA KIỂM.

## 8. Dấu vết và bàn giao

| Đầu vào | SHA-256 lúc rà |
|---|---|
| `AI/AGENTS.md` | `f603de7c92368f5d61af43c25d7b0b5aebf3e15ce7558a2e247858e6fa6f6bd7` |
| `AI/T044-H1-DE-merged.md` | `51545a34efdae38e1ae81f7be92e06b1cc5d83a15153545e8ed5d3495f80c405` |
| `AI/T044-H1-RASOAT-DE.md` | `91b08b9911c428ea4007fe866b4c00540644bfe565e6d943a5aa45740ef2bc3d` |
| `repair_electrical_t044_h1.tcl` | `d538a3069699792c195e8b69592772513ec0c5d4b0b4e76e5fe79c4b5987d563` |
| `supervise_t044_h1.py` | `c3e2391646150e1bb540758196cc58611dfeeaa40cfbbb848a881664df47b5e2` |
| `run_t044_h1.sh` | `4def7c7e98e978826b75d67b0d4366a10f5fc06be9fe6bc6aa44af6172f67762` |
| `flow_t044_h1.py` | `a8bb7680ba9f349c61fd94f6f0b1455ff12b83e0a6018c1470c32de86098a093` |
| `config-T044-H1-1.json` | `7c9d0fd59835502b21c8bd83bc2804b0161d48cc392bd28af9bb25cd50ea5de2` |
| `prepare_t044_h1.py` | `23ef63e4ab9427ce490de409c6baa6b2babaec069ab05552b2acc9cb9aaf82ed` |
| `validate_t044_h1.py` | `fb1c6760092ab22f0ae06d234e548591ef0f1e2a3bca4be9d77f8510073c1187` |
| `validate_config_t044_h1.py` | `3a5362b9f28cf85a654ef6f72c94b9cad0e37275566e0ab2d43268ffe52fcbdc` |
| `validate_final_t044_h1.py` | `db4e62863ee449d1d272795d19869e7ef7e90c6795b843f030f41477d7ccc0a5` |
| `audit_t044_h1.py` | `41cf0785a8708472402a35215003e2cd92cc61b69e85861cd714354df7c78ebc` |
| runtime/d42-manifest.json.gz | `3237b51676e076aac6541cdc1179d8abf29aa72792b5fc0fdde7df577a6c2920` |
| ODB42 cha | `0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4` |

Đầu phiên git không có thay đổi tracked; đã có các untracked của T042 Magic
và `soc-T043-G/`. Không đụng các file đó. File mới của phiên này chỉ là
`AI/T044-H1-RASOAT-CHAY.md`; kiểm lại phạm vi/hash sau khi ghi.

Kiểm cuối sau ghi: `git diff --check` sạch; không có diff tracked/staged,
HEAD giữ nguyên. Đủ21 file source thường vẫn khớp hash manifest; status chỉ
thêm báo cáo này so với danh sách untracked đầu phiên. Báo cáo không có
trailing whitespace hoặc dấu xung đột merge.

Theo C7, bên thực thi phải sửa các chặn, xử lý/xác minh các nghi vấn nêu
riêng, commit mới trước started và được rà lại. Không chạy thử để “xem có
gãy không” khi C7 chưa qua; không dùng Probe2/full để bù lỗi chuẩn bị.

## Rà lại sau sửa

Ngày 2026-11-18; HEAD được rà: `936ef97` (sau `84ecaa2` và quyết định B3).
KẾT QUẢ: **FAIL C7 — còn một lỗi chặn mới ở quy trình refresh manifest (B1-R).**
B2/B3/B4 và N1 đã xử lý được các ca phần mềm đã nêu trong bản rà trước.
Regression chạy lại trong RAM: **32/32 nhóm qua**, exit 0; không ghi file tạm thật.
Chưa chạy Probe 1; không Docker/OpenLane/OpenROAD/Magic, không commit/push.
Phần cũ phía trên giữ nguyên từng byte; phiên này chỉ nối thêm mục này.

### Phạm vi và chuẩn quyết định

Đã đọc `AI/AGENTS.md`, đề merged mục 4, 5, 7, toàn bộ bản rà đề gồm C7 và
Quyết định về B3 cuối file, bản rà chạy cũ và báo cáo mục 9–10. Đã đọc quy tắc
nhóm/TASKS/LOCK tại `/mnt/d/Hoc/261/AI/_nhom/`; LOCK trống. Chỉ thị trực tiếp
của Quân chỉ cho ghi báo cáo này, nên không ghi NOTES, TASKS, LOCK hoặc file khác.

Đối chiếu diff `git diff 690a8a6 936ef97 -- SoC/reports/m6-l2/soc-T044-H1 AI`,
tập trung source sửa ở hai commit `84ecaa2`, `936ef97` và allocation/manifest.
Đọc ngữ cảnh gọi để kiểm các nhánh đã sửa; không mở một lượt rà thiết kế mới.
`run_t044_h1.sh`, config và prediction không đổi trong diff này. Không tra lại
source online hoặc nhận hồ sơ source/binding cũ là phép xác minh binary mới.

### B1 — allocation đã đồng bộ; B1-R là lỗi chặn mới khi cập nhật bản rà

Trước khi nối mục này, đã băm lại **1.269/1.269** mục trong manifest hiện tại:
không thiếu file, không lệch hash (tổng byte đầu vào 1.009.483.157).
Hash quyết định đã đúng bản B3 hiện tại; hash ODB cha vẫn là
`0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4`.
`isolated_entry_accepted=true`, quyền chỉ Probe 1 đúng quyết định đã có.
Allocation còn chặn rà độc lập C7; đây là chặn có chủ đích của bên viết, không
phải một lần thiếu quyền entry nữa. Không được tự gỡ chặn đó khi kết luận này FAIL.

**B1-R (mới): `prepare_t044_h1.py:22–36` không cho refresh sau bản rà bắt buộc.**
`AI/T044-H1-RASOAT-CHAY.md` đã nằm trong `old['files']`, nhưng không nằm trong
`mutable` ở dòng 22–27. Nó chỉ được đưa vào `evidence` ở dòng 34, sau vòng
kiểm bất biến. Vì vậy, ngay khi Codex B nối kết luận C7 theo đúng yêu cầu,
`--refresh-manifest-only` dừng ở dòng 32, chưa tới phần băm lại evidence.

Đã trích **nguyên hàm thật** bằng AST, dùng manifest/file hiện tại, chỉ thay
byte đọc của bản rà bằng bản cũ cộng một đoạn nối thêm trong RAM. Cấm mọi
ghi manifest và gọi subprocess. Kết quả tái hiện:

```text
REFRESH_AFTER_REQUIRED_REVIEW_APPEND:
AssertionError(('Unapproved input change', 'AI/T044-H1-RASOAT-CHAY.md'))
NO_MANIFEST_WRITE_OR_SUBPROCESS
```

Đây là lỗi của đường refresh mới thêm trong `84ecaa2`, không nằm trong 32
nhóm regression hiện có. Sau khi báo cáo này được nối thật, hash báo cáo
trong manifest sẽ cũ; ngay cả khi một bản rà sau kết luận PASS và allocation
được cập nhật đúng, đường refresh hiện tại vẫn từ chối. Supervisor giữ kiểm
hash ở `supervise_t044_h1.py:186–189`, nên không được chạy với manifest cũ.
Không kết luận rằng không thể tạo manifest đúng bằng bất kỳ cách nào; lỗi
chặn nằm ở đường cập nhật chỉ băm lại, không tái viết baseline đã bàn giao.

**Cần sửa trước chạy:** hỗ trợ cập nhật phần nối thêm của bản rà độc lập đúng
phạm vi trong đường refresh; giữ kiểm các input bất biến khác, không bỏ hash
bản rà khỏi manifest và không bỏ assert để vượt cổng. Sau đó tạo lại manifest,
commit bộ sửa/hồ sơ, rà lại C7. Phiên này không sửa source hoặc manifest hộ.
Việc manifest lệch sau chính lần nối báo cáo này được ghi rõ, không gọi nó là
một hash đã lệch từ trước phiên rà.

### B2 — mốc topology/wire theo vòng: qua kiểm phần mềm

`repair_electrical_t044_h1.tcl:129,140,150,155` chụp `before-repair` cho lần
repair điện và `antenna-before-$round` cho từng vòng antenna, rồi truyền đúng
`--round-before` vào pre-DRT. `audit_t044_h1.py:334–376` dùng mốc vòng cho
terminal/port và wire; d42 vẫn là chuẩn bất biến cell/phạm vi/clock/nguồn/neo.
Không có lệnh xóa wire để làm đẹp kết quả audit.

Đã chạy lại hàm `audit()` thật, không thay `graph()`, bằng fixture 269 root
trong RAM của regression: A=`t0`, B=`t1` đều đã tách qua buffer, DRT chính
đã cho wire mới trên cả root và leaf. Vòng antenna chỉ thêm diode trên A,
bỏ wire của A; B giữ `fresh-primary-wire-t1`. Pre-DRT **PASS**. Giữ wire ở
A vừa đổi topology thì bị `stale_split_wire`; stale ở repair chính vẫn bị
chặn; thiếu mốc vòng bị `missing_round_before`. Đổi hướng cell cũ hoặc wire
clock ngoài target vẫn bị chặn theo d42. Lỗi B2 cũ không còn tái hiện ở ca này.

### B3 — miễn riêng diode antenna và giữ năm điểm: qua kiểm phần mềm

Điểm miễn chỉ cấp cho diode được quan sát sinh giữa hai snapshot của chính
vòng antenna; sổ lưu tên/round/master, chỉ ghi đăng ký khi audit PASS.
Diode mới không đăng ký hoặc xuất hiện trong seed repair điện vẫn FAIL.
Không lấy vị trí sau legalize làm seed giả. Tcl yêu cầu seed buffer và sổ diode
còn tồn tại; audit cuối sau filler cũng yêu cầu duy nhất hai hồ sơ này.

| Điểm phải giữ | Mã và kết quả đã kiểm |
|---|---|
| 1. Cell cũ bất biến | Audit d42 vẫn kiểm master/location/origin/orient/bbox/pin/status/cờ. Fixture đổi riêng master, location, orient, status ở pre-DRT, antenna và restored đều bị chặn, kể cả diode cũ và cell vốn FIRM/LOCKED. Khôi phục status theo từng instance vẫn giữ. |
| 2. Placement hợp lệ mỗi vòng và cuối | `check_placement` sau repair antenna, sau DRT từng vòng, sau restore và sau filler. Chạy thân Tcl thật bằng libtcl host với lệnh EDA giả: hai vòng đi qua đủ sáu mốc trong repair; lỗi từng mốc đều ngăn marker hoàn tất. Audit cuối sau filler cũng dừng khi stub placement báo lỗi. Chưa chứng minh placement thật. |
| 3. Tổng diode ≤2.587; không xóa/resize diode cũ | Đếm lại từ master từng instance, không tin `counts` cũ. Fixture 2.587 qua, 2.588 FAIL; xóa/resize diode d42 hoặc diode đã đăng ký từ vòng trước đều FAIL. |
| 4. Vị trí cuối từng diode mới mỗi vòng | `antenna-$round.json` chứa tên, round sinh, master, `location_dbu`, orient/status, kèm DBU/µm và hash sổ. Fixture hai vòng giữ đủ cả diode vòng trước lẫn diode mới vòng sau, đúng vị trí/round. CLI thật với ODB reader giả lưu/đọc sổ đúng; thiếu sổ hoặc gate FAIL không được đăng ký thành công. |
| 5. Buffer repair_design vẫn delta ≤225 µm | Seed `repair.json.gz` được truyền qua placement, các audit antenna, restored và final sau filler. Thiếu seed/units FAIL. ±225000 DBU qua, ±225001 DBU FAIL trên cả hai trục với fixture 1000 DBU/µm. Mã dùng `225 * dbu_per_micron`, không còn hằng DBU ngầm. Cell mới đã FIRM bị đổi hình học ở vòng kế cũng bị chặn. |

Audit và collector đều ghi **“delta diode: không kiểm, đã miễn theo quyết định”**.
B3 không còn bị coi là thiếu triển khai seed diode sau quyết định miễn của
Claude. Phạm vi chỉ `soc-T044-H1-1`; không suy điểm miễn sang Probe 2/full/H2/H3.
Chưa có diode thực để nhận xét dịch bất thường; nếu probe gặp hiện tượng đó
phải ghi nguyên trạng, không dùng quyết định miễn để biện minh.

### B4 — vòng đời container: qua kiểm mã và tình huống giả

`supervise_t044_h1.py:35–152` có try/finally, handler SIGTERM/SIGINT và owner
UUID trên cả tên/label. Cleanup chỉ stop/rm ID sau kiểm owner; không suy lỗi
inspect là container đã mất. Nhánh đang create/chờ start đợi docker client,
không coi `Running=false, Status=created` là đã kết thúc. Inspect/stop lỗi thì
giữ vòng xác nhận, chưa trả về caller. `main():168–169,221` còn giữ descriptor
flock trong suốt lời gọi; không có đường unlock trước khi hàm xác nhận dừng.

Đã chạy lại 11 ca giả: bình thường, monitor lỗi, SIGTERM, SIGINT, C5 memory,
inspect lỗi, đua create, chờ start, nhầm owner tạm thời, stop timeout và Popen
lỗi. Tất cả xác nhận dừng/không tồn tại trước khi trả về; chỉ stop/rm OWNED_ID;
lỗi/tín hiệu cho exit supervisor khác 0 và còn exit gốc/finished/inspect.
Đây là kiểm code với process/signal/file giả, chưa là phép thử flock/container
thật. SIGKILL hoặc mất máy vẫn ngoài khả năng handler Python như đã khai.

### N1 và giới hạn cũ N2

`flow_t044_h1.py:41–56` đọc reference bằng Decimal và chuẩn hóa số hai phía
qua `Decimal(str(value))`, so chính xác đủ 54 khóa, không tolerance.
Thân `prepare_env()` thật (trích AST, superclass/Path giả) qua cả input float
và Decimal; 108 ca thay đổi 10^-24 ở từng khóa đều bị chặn. Thiếu khóa,
None/bool/chuỗi/NaN/Infinity đều bị chặn. Rủi ro Decimal/float N1 cũ đã xử lý
ở phạm vi này; chưa nạp State thực bằng OpenLane ghim.

N2 vẫn giữ nguyên: pin là bbox hợp/tập lớp; diode bị bỏ qua khi xét component
theo lớp. Ca diode chỉ met5, guide met1 vẫn PASS trong regression. Đây là giới
hạn kiểm guide đã nêu trước, chưa là bằng chứng pin access đúng hoặc sai trên
DRT thực. Quyết định B3 chỉ miễn delta diode, không miễn pin access. Không nâng
N2 thành lỗi DRT đã xảy ra, cũng không dùng regression để nhận đã giải quyết nó.

### Đã kiểm và chưa kiểm

**Đã kiểm:**

- Đọc tài liệu/quyết định/diff nêu trên; kiểm đủ B1–B4/N1 và từng điểm giữ lại
  của B3. Không còn tái hiện các lỗi chặn cũ B2/B3/B4 trong các ca đã kiểm;
  B1 cũ đã đồng bộ entry/hash đầu phiên nhưng phát sinh B1-R ở bước refresh.
- `python3 -B` thực thi nguyên source `regression_t044_h1.py` bằng `exec(compile(...))`,
  với adapter `TemporaryDirectory/open/Path` chuyển khối CLI sang 13 file ảo
  trong RAM (kể cả gzip). Không sửa source test, không bỏ khối test. Audit hook
  từ chối ghi file thật, mkdir/remove/rename và khởi chạy subprocess thật.
  **Exit 0, 32/32 nhóm true**; không chạy trực tiếp chế độ mặc định vì khối
  TemporaryDirectory của nó vốn ghi file tạm, trái giới hạn phiên này.
- Fixture riêng của nguyên hàm refresh bằng AST tái hiện B1-R trước mọi ghi
  manifest/subprocess. Regression 32 nhóm chưa bao phủ chuyển tiếp này.
- Băm đủ manifest trước khi nối báo cáo; AST parse 6 file Python được sửa;
  `bash -n run_t044_h1.sh` exit 0. Cấu hình vẫn 269 target, margin 40/40,
  length 0, displacement 225, một chuỗi P2 và trần bốn vòng antenna bổ sung.
- HEAD vẫn `936ef97`; không có started hoặc runtime/runs tag Probe 1.
  Committer time `84ecaa2` là `2026-11-18T21:36:02+07:00`, `936ef97` là
  `2026-11-18T22:26:31+07:00`. Chưa có started để chấm quan hệ thời gian thật.

**Chưa kiểm:**

- Binary/ELF/binding ghim, router context/P2 no-op, annotation và repair thật;
  placement/check_placement thực, delta buffer thực, số/vị trí diode thực,
  nguồn/pin access/DRT/antenna/disconnected/DRC trên ứng viên.
- RCX ba RC, STA chín góc, slew/cap/ratio/setup/hold, mọi dự báo điện và
  KLayout/LVS/Magic ứng viên. Không có số signoff hoặc số ứng viên mới.
- Container/flock/tín hiệu/tài nguyên/không chồng Magic thật; lịch ngân sách
  toàn T044. Phiên rà tiêu 0 probe, 0 full. Delta diode là KHÔNG KIỂM ĐÃ MIỄN,
  không phải một cổng seed còn chờ triển khai.

**Bàn giao:** giữ FAIL C7 do B1-R, sửa và commit trước khi rà lại; không chạy
probe để vượt lỗi chuẩn bị. Chỉ nối `AI/T044-H1-RASOAT-CHAY.md`, không sửa file
khác, không commit. Các untracked T042 Magic, `soc-T043-G/` và
`preflight/regression-b3-decision.json` có sẵn được giữ nguyên. Sau lần nối này,
manifest cần cập nhật hash bản rà theo cách hợp lệ; phiên rà không tự tạo lại nó.

Kiểm cuối: `git diff --check` sạch; diff tracked chỉ báo cáo này. So trực tiếp
với `git show 936ef97:AI/T044-H1-RASOAT-CHAY.md`, đủ **27.038 byte** phần cũ
giữ nguyên làm tiền tố. Source và các hồ sơ khác vừa kiểm vẫn khớp hash cũ;
HEAD không đổi, danh sách untracked giữ nguyên so với đầu phiên.

## Rà lại B1-R

Ngày 2026-11-18; commit được rà: `2b070ed956666fc01ba2dfe9d3c5fe3e6bc632e7`,
cha `8677b72`. KẾT QUẢ: **PASS C7 trong phạm vi rà mã trước Probe 1.**
B1-R đã sửa; không tìm thấy lỗi chặn mới do chính sửa này gây ra. Kế thừa
kết quả B1–B4/N1 của mục “Rà lại sau sửa” và chạy lại đủ regression:
**37/37 nhóm true, exit 0**. Chưa chạy Probe 1; không có kết quả H1/signoff mới.
Phiên này chỉ nối báo cáo này; không Docker/OpenLane/OpenROAD/Magic, không commit.

### Phạm vi và căn cứ

Đã đọc `AI/AGENTS.md`, quyết định C7 và B3 trong `AI/T044-H1-RASOAT-DE.md`,
toàn bộ mục “Rà lại sau sửa” phía trên và mục 11 mới nhất của
`AI/T044-H1-BAOCAO.md`. Đã đọc README/TASKS/LOCK nhóm tại
`/mnt/d/Hoc/261/AI/_nhom/`; LOCK trống. Theo chỉ thị trực tiếp chỉ được sửa
bản rà này, không ghi NOTES/TASKS/LOCK hay file khác.

Rà đúng diff commit mới nhất trên `source/prepare_t044_h1.py`,
`source/regression_t044_h1.py` và `manifest.json`; đọc ngữ cảnh hàm refresh
và các ca regression liên quan. Không mở lại một lượt rà toàn bộ thiết kế.
Các mã audit/flow/supervisor/Tcl, allocation, config, prediction và entry
không đổi trong commit này, nên kết quả B2/B3/B4/N1 trước đó vẫn áp dụng;
regression cũ cũng được chạy lại nguyên vẹn trong phiên này.

### B1-R — kiểm tiền tố đúng và giữ các cổng còn lại

- `has_hashed_prefix()` băm tăng dần đúng từng **byte**, bắt đầu từ tiền tố
  rỗng rồi từng độ dài đến hết file; chỉ chấp nhận nếu SHA-256 một tiền tố
  khớp hash đã có trong manifest. Không dựa vào dòng, số ký tự Unicode hoặc
  chỉ tìm lại một đoạn cũ ở giữa file. Không đổi vẫn qua so hash toàn file.
  Kiểm riêng đủ 12 ranh giới byte của fixture có NUL, byte không phải UTF-8,
  chữ Việt và CRLF đều qua đúng; bỏ byte đầu bị chặn.
- Nhánh nới chỉ áp dụng khi tên input đúng `AI/T044-H1-RASOAT-CHAY.md`;
  bản rà không bị thêm vào `mutable`. Sửa FAIL thành PASS giữa file, sửa rồi
  nối đuôi, chèn đầu, xóa hết hoặc cắt bớt đều bị chặn. Bản rà vẫn có trong
  manifest với hash **toàn bộ nội dung mới**; evidence không đọc/băm lần hai
  đối với input vừa kiểm, nên hash lưu lấy từ chính byte đã xác minh.
- Không gỡ assert: AST của prepare có **18 → 18** assert; đúng một biểu thức
  kiểm input được mở thêm nhánh tiền tố nêu trên, giữ nguyên hai điều kiện
  mutable/hash cũ. Các assert còn lại giữ nguyên, gồm hash quyết định ghim,
  ODB cha, nhánh và không có started/runtime. Regression **66 → 78** assert,
  giữ đủ mọi assert và thứ tự thân cũ, thêm 12 assert cho B1-R.
- Input bất biến khác vẫn phải khớp hash toàn file. Regression chặn đổi đề,
  prediction, thư viện có đường dẫn tuyệt đối và ODB cha ngay cả khi bản rà
  nối hợp lệ. Kiểm độc lập với manifest thật cũng chặn sửa bản rà, entry,
  prediction và quyết định Claude, trước mọi ghi manifest hoặc gọi Git.
- Đối chiếu dữ liệu thật: bản rà tại `936ef97` dài **27.038 byte**, khớp hash
  bản rà trong manifest cha và là tiền tố nguyên vẹn của bản đầu phiên
  **40.570 byte**. Hàm mới tự chứng minh tiền tố bằng hash, không cần Git để
  tìm nội dung cũ. Trích hàm từ `8677b72` và cho cùng bản rà nối thêm trong
  RAM vẫn tái hiện `Unapproved input change` trước mọi ghi/Git; ca kiểm bắt
  đúng lỗi B1-R cũ.

### Manifest và trạng thái các lỗi chặn

Trước khi nối mục này, băm lại trực tiếp **1.269/1.269** input, tổng
**1.009.510.040 byte**: không thiếu file, không lệch hash. So với manifest
cha, không thêm/bớt khóa input; chỉ đổi hash của hai source, bản rà chạy,
báo cáo và NOTES. Metadata refresh/HEAD được cập nhật; hash quyết định và
ODB cha vẫn giữ đúng. Không bỏ input để vượt kiểm.

Chạy nguyên hàm refresh mới bằng AST với toàn bộ input/manifest thật, SHA-256
thật; chỉ thay nội dung bản rà nối thêm, manifest đầu ra và hai lệnh đọc Git
bằng adapter trong RAM. **Hai lần nối liên tiếp đều qua**, đủ 1.269 input;
hash bản rà là hash toàn file mới, mọi hash khác giữ nguyên, lần sau dùng
hash vừa cập nhật làm mốc. Allocation giữ nguyên. Không chạy chế độ chuẩn
bị đầy đủ, không ghi manifest trên đĩa hoặc tái viết baseline.

| Mục | Trạng thái sau rà giới hạn này |
|---|---|
| B1 | Entry/quyền đã đồng bộ ở lần rà trước; manifest đầu phiên khớp đủ. Allocation vẫn giữ chặn C7 có chủ đích, regression xác nhận không tự chạy. |
| B2 | Mã không đổi; các ca wire/topology theo vòng và bất biến d42 tiếp tục qua. |
| B3 | Mã/điểm miễn không đổi; đủ ca cho năm điểm bắt buộc tiếp tục qua. Delta diode: không kiểm, đã miễn theo quyết định cho riêng Probe 1. |
| B4 | Mã không đổi; đủ 11 tình huống vòng đời giả tiếp tục qua. |
| N1 | Mã không đổi; so chính xác 54 metric với hai kiểu số và 108 ca biến đổi tiếp tục qua. |
| B1-R | Nối hợp lệ và refresh liên tiếp qua; sửa phần cũ/input bất biến bị chặn; không còn lỗi chặn tái hiện. |

N2 vẫn là giới hạn bbox/lớp đã ghi ở lần rà trước; ca minh họa còn trong
regression, không coi là bằng chứng pin access thực hoặc lỗi chặn mới do B1-R.
Kết luận PASS C7 ở đây dựa trên B1–B4, N1, B1-R không còn lỗi chặn trong phạm
vi đã rà; không chuyển các phần chưa kiểm bên dưới thành kết quả đạt.

### Đã kiểm và chưa kiểm

**Đã kiểm:**

- `python3 -B` thực thi nguyên source regression bằng `exec(compile(...))`,
  giữ nguyên tất cả ca: **37/37 nhóm true**, gồm 32 nhóm cũ và 5 nhóm B1-R.
  Adapter open/Path/TemporaryDirectory giữ **169 file ảo, 13 phạm vi tạm**
  trong RAM, kể cả JSON/gzip/manifest. Audit hook cấm ghi file thật,
  mkdir/remove/rename và tạo subprocess thật. Tcl dùng libtcl host với lệnh
  EDA/file/process giả; ODB reader và vòng đời process vẫn là giả.
- Diff/AST, tiền tố byte, hash manifest và refresh với input thật trong RAM
  như trên. Một kiểm phụ của phiên rà ban đầu trỏ nhầm config ở gốc BASE,
  nên gặp FileNotFoundError sau hai ca refresh đã qua; đã sửa fixture sang
  entry/prediction bất biến và chạy lại phần kiểm phụ, exit 0. Đây là lỗi
  đường dẫn của kiểm phụ, không phải lỗi production hoặc regression.
- Không có `soc-T044-H1-1/started.txt` hoặc `runtime/runs/soc-T044-H1-1`.
  Không có số ứng viên mới; 0 probe, 0 full. Phần cũ 40.570 byte được giữ
  nguyên làm tiền tố; kiểm cuối diff/phạm vi và dòng kết luận bên dưới.

**Chưa kiểm:** binary/binding ghim và P2/router context thật; repair,
placement/check_placement, delta buffer, số/vị trí diode, nguồn/pin access,
DRT/antenna/disconnected/DRC thực; RCX ba RC/STA chín góc, điện/timing,
KLayout/LVS/Magic ứng viên; container/flock/tín hiệu/tài nguyên thật và sổ
ngân sách toàn T044. Quan hệ committer trước started chưa kiểm vì chưa có
started thật. Không dùng regression/adapters để nhận các mục này đã đạt.

**Bàn giao:** sau chính lần nối này, hash bản rà trong manifest trên đĩa sẽ
cũ; đây là hệ quả đã biết của báo cáo append-only, không phải lỗi mới của
hàm refresh. Trước chạy, bên thực thi cần dùng đường refresh vừa kiểm để
băm bản rà mới, đồng bộ trạng thái C7/allocation theo kết luận này và giữ
điều kiện commit trước started. Phiên rà không sửa manifest/allocation hoặc
chạy probe thay. Các untracked có sẵn giữ nguyên; chỉ báo cáo này có diff.

C7-FINAL: PASS


## Rà Probe 2

Ngày 2026-11-19 (UTC+7); commit được rà:
`1d1d7e8a78d5f2bfd376f400dbfafacd1814e889`, cha `250394cf1a59936ae2c133e835d45ebdf785beef`.
KẾT QUẢ: **PASS trong phạm vi rà mã và hồ sơ chuẩn bị Probe 2; không tìm thấy lỗi chặn.**
Đã chạy nguyên regression trong RAM: **59/59 nhóm true, exit 0 (37 cũ + 22 mới)**.
Không có kết quả thiết kế/điện/signoff Probe 2 từ phiên này. Không Docker,
OpenLane, OpenROAD, STA hoặc Magic; tiêu 0 probe, 0 full; không commit/push.
Chỉ nối báo cáo này; giữ nguyên 49.107 byte cũ làm tiền tố.

### Phạm vi, căn cứ và thay đổi duy nhất

Đã đọc `AI/AGENTS.md`, toàn bộ lịch sử bản rà chạy, bản rà đề gồm quyết định
sau Probe 1 P2.1–P2.5, báo cáo mục 13/13.6 mới nhất và mục 12 làm đối chứng.
Đọc thêm đề merged, README/TASKS/LOCK nhóm tại `/mnt/d/Hoc/261/AI/_nhom/`;
LOCK không có khóa project đang giữ. Theo chỉ thị trực tiếp của Quân,
không ghi NOTES/TASKS/LOCK hoặc file khác.

Rà diff commit mới nhất và so từng file `source-probe2/` với `source/`,
đọc các phần kế thừa cần thiết, prediction mới, allocation, entry, manifest,
wire reference và regression. Tên source bên dưới mặc định thuộc
`SoC/reports/m6-l2/soc-T044-H1/source-probe2/`.

**Cổng đã nới:** cổng cũ yêu cầu 0 net bảo vệ đổi wire được thay bằng ghi
nhận sau DRT chính, tiếp tục ở antenna, restored và audit cuối sau filler.
`audit_t044_h1.py:255–266` chỉ loại trường `wire` khỏi tập lỗi cứng khi có
`probe2=True` và đúng mốc. Pre-DRT chính, init, repair và placement vẫn
chặn wire bảo vệ đổi. Pre-DRT của vòng antenna cho giữ phần wire đã đổi
sau DRT, đồng thời vẫn kiểm stale wire theo snapshot ngay trước vòng đó.
Nguồn/PDN vẫn ở nhánh riêng, wire nguồn đổi vẫn FAIL.

Lý do nới được công khai theo P2.1/F3: Probe 1 đã hoàn tất DRT nhưng gãy vì
101 net bảo vệ đổi wire. Bác tuyên bố “giữ nguyên dây ngoài target”; nguyên
nhân DRT định tuyến lại net kề vẫn chỉ là giả thuyết. Đây là thay tiêu chí
sau khi đã thấy kết quả Probe 1, có rủi ro dịch mục tiêu đã được quyết định
P2.5 yêu cầu ghi rõ; PASS này không phục hồi tuyên bố giữ dây của Probe 1.

**Cổng mới thay vào:** P2.3 sau antenna, audit sau filler, RCX cuối ba RC và
STA chín góc: không chân slew/cap lỗi mới; setupmin >=4,0 ns, holdmin
>=0,010 ns, 0 path âm từng góc; từng chân có kiểm điện của đúng năm clock
Probe 1 phải giữ limit và actual không tăng so với d42 mới cùng lượt.

Cấu hình P2 bằng từng byte P1. Tcl repair chỉ đổi đường dẫn source, cờ
`--probe2` và chú thích quyết định; giữ 269 target, 40/40, length 0,
displacement 225, seed 42/64 iteration, một init P2, một repair_design,
một detailed_placement/incremental context, tối đa bốn vòng antenna/năm DRT.
Wrapper thêm quan sát chỉ đọc vào hai bước STA sẵn có, thay lớp STA cuối ở
cùng ID/vị trí để gọi cổng; không thêm lượt sửa/route/RCX/STA. Ngoài thay
chính sách cổng và phần đo/đăng ký cần cho nó, không thấy biến thí nghiệm
thứ hai so với Probe 1.

### P2.2, các cổng giữ nguyên và assert

| Cổng | Kết quả rà mã/fixture |
|---|---|
| Cell cũ/macro | Giữ kiểm master, location, origin, orient, bbox, macro, pin geometry/type, status và dont-touch. Status PLACED chỉ khóa tạm FIRM, restored khớp từng cell gốc. Ca P2 và ca phụ đổi từng trường đều FAIL. |
| Net bảo vệ | Terms, ports, type, guide/via theo hình học, PDN và cờ vẫn là lỗi cứng; không loại trường nào ngoài wire ở mốc đã nêu. Đổi wire nguồn vẫn FAIL. |
| Topology/nguồn | Neo chức năng qua buffer, không vòng/đa driver/logic mới không ánh xạ, nguồn và disconnected cell mới vẫn chặn. Init phải no-op; annotation và đối chứng 54 metric chính xác giữ nguyên. |
| Seed/placement | Stale wire theo vòng và seed repair_design/delta buffer <=225 um vẫn chặn. check_placement ở các vòng, restored và sau filler vẫn giữ. |
| B3 | Chỉ miễn delta diode sinh trong antenna và được đăng ký; giữ cấm xóa/resize diode cũ, placement hợp lệ, tổng <=2.587, vị trí cuối từng diode từng vòng và seed/delta buffer. Delta diode: không kiểm, đã miễn theo P2.2. |
| Kết thúc vật lý | Antenna cuối 0 net/0 pin, routing DRC 0, disconnected 0; collector đòi đủ audit cố định, sau filler và các vòng antenna thực sự đã chạy. Thiếu audit cuối vẫn FAIL dù có marker hoàn tất Tcl. Các ngưỡng bảng 5.2 còn lại giữ nguyên. |
| C4/C5/B4/P2.5 | Hàm memory và supervise_container cùng AST với P1 đã thử 11 ca vòng đời giả; flock, owner, xác nhận container dừng trước trả về, none/never/8g, 4 luồng, overlay0, mount nguồn/PDK ro và điều kiện available<1 GiB VÀ swap_used>14 GiB giữ nguyên. |

Không có assert bị xóa khỏi các file P1 trong commit: source và hồ sơ P1
được giữ nguyên; kiểm byte 27 file nguồn/đăng ký với commit cha đều khớp.
Ở các bản P2 tương ứng, AST giữ đủ assert audit **13 -> 13**, annotation
**3 -> 3**, collector **5 -> 6**, supervisor **15 -> 15**; chỉ chuẩn hóa tag,
khóa quyền probe2 và đường allocation P2 khi so biểu thức. Nhánh nới wire
là bộ lọc lỗi được chỉ rõ ở trên, không phải xóa assert để vượt cổng.

Lưu ý để không diễn đạt sai số đếm: prepare P2 là bộ đăng ký/refresh mới,
**8 assert**, trong khi prepare P1 có **18** gồm **7** ở refresh và **11**
trong chế độ tạo baseline ban đầu. P2 không sao chép/chạy lại chế độ tạo
baseline đó; 7 bảo vệ refresh có đối ứng (cha, quyết định, input bất biến,
ODB cha, nhánh, started/runtime) và thêm kiểm tag/entry. Các source/kết quả
baseline cũ được giữ nguyên và băm trong tập 1.269 input, đối chứng 54 metric
vẫn chạy trước repair. Không thấy mất cổng thực thi do việc tách bộ đăng ký.
Không khẳng định sai rằng file prepare P2 chứa đủ 18 assert cũ.
Regression P1 nguyên vẹn 78 assert vẫn được thực thi qua runpy; P2 thêm 58
assert ở file mới, không thay thế/bỏ 37 nhóm cũ bằng nhãn PASS.

### P2.3 — đếm theo tên chân và chặn ở STA lẫn collector

`audit_electrical_t044_h1.py:61–144` so tập **(corner, check, pin)** giữa
report d42 mới và report cuối, đủ đúng chín góc. Không dựa vào giảm tổng
lỗi; cell cũ đã nối sang hậu duệ target vẫn được nhận theo tên chân cũ.
Lỗi trên cell mới cũng bị chặn. Chỉ miễn slew ở đúng 208 tên đọc từ input
đã băm; cap không có ngoại lệ. Output ghi cả số bộ và số tên chân duy nhất.

Đúng năm tên clock trong `CLOCKS` khớp hồ sơ 101 net của Probe 1. Wrapper
Tcl dùng report_check_types theo từng net, không -violators cho clock,
nên yêu cầu cả MET; so cùng tập (check,pin), limit không đổi và actual
không tăng, lưu cả actual/limit/ratio trước-sau và danh sách xấu đi.
Report toàn chip có -violators, đối chiếu số hàng với metric tương ứng.
Parser bắt marker hoàn tất, số hữu hạn, ánh xạ tên một-một, thiếu góc/net/
chân hoặc report không khớp metric thì dừng, không suy thiếu dữ liệu là 0.

Setup/hold và actual/limit dùng Decimal, không tolerance; fixture kiểm
chính biên và lệch 10^-24. Ca chân lỗi mới ở cell cũ/cell mới với tổng lỗi
không tăng vẫn FAIL; ca cap cùng tên được miễn slew vẫn FAIL; mỗi clock/
góc/check tăng actual dù còn MET vẫn FAIL. Ca phụ thêm tên chân clock
không ánh xạ giống nhau ở cả hai report vẫn bị từ chối.

`flow_t044_h1.py:35–52` gọi audit thật sau superclass STA, ghi JSON rồi ném
lỗi nếu không qua; collector gọi audit_reports lại từ report và metric,
không tin nhãn PASS của bước STA. SPEF phải đủ nom_*/min_*/max_*, có dữ liệu
trong stage OpenROAD.RCX cuối của tag P2; SPEF baseline cùng tag bị chặn.
Các ngưỡng điện/vật lý bảng 5.2 vẫn được collector xét thêm.

### Dự báo, mốc commit và tính nhất quán hồ sơ

- Tag thống nhất `soc-T044-H1-2` trong allocation, entry, manifest,
  runner, flow, audit cuối và collector; cha d42 stage42, hash
  `0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4`.
- Prediction **mới** `probe2/prediction.md` đã nằm trong HEAD, giữ nguyên
  từng byte bảng 5.2 P1; thêm **101 = 5 clock + 96 không-clock** ở post-drt
  và cuối, **0 chân/0 bộ lỗi mới**, **0 bộ clock xấu đi**. Giữ khoảng điện
  H1 315–346 slew/207–226 cap. Hàng wire=0 lịch sử vẫn chấm riêng, dự kiến
  SAI; dự báo 101 không là trần chấp nhận. Collector tách điểm dự báo khỏi
  ngưỡng và đối chiếu cả tập tên thêm/bớt so P1.
- Wire reference trích đúng đủ 101 tên từ post-drt-audit P1, khớp SHA-256
  nguồn `ab66a23ffb8c71066b99d6f56d1e87410e326306303ed54f7a919a5ff5dea8d1`
  và đúng năm clock; không tự lấy danh sách tổng hợp làm bằng chứng thật.
- Băm trực tiếp trước nối báo cáo: **1.290/1.290 file khớp**, tổng
  **1.009.972.123 byte**; giữ đủ **1.269/1.269 input** P1. Ba hash kế thừa
  đổi là NOTES/BAOCAO/quyết định P2, phù hợp hồ sơ được thêm; source P1,
  prediction P1 và manifest P1 vẫn bất biến. Hash manifest P1 cũng khớp
  metadata P2. Refresh không bỏ bản rà khỏi manifest.
- Chạy prepare thật trong RAM với toàn bộ 1.290 input thật, hai lần nối
  giả liên tiếp đều qua, chỉ hash bản rà đổi; sửa tiền tố bản rà bị từ chối
  trước ghi manifest/Git. Ca regression chặn sửa prediction P1/P2, đề,
  cha, started/runtime; chỉ cho source sửa có đăng ký và allocation trước
  started. Khởi tạo riêng chấp nhận báo cáo kết quả P1 theo hash ghim của
  8045a36 vì commit đó từng thêm header; refresh sau chỉ chấp nhận nối đuôi.
- Entry cô lập accepted; allocation còn PENDING_PROBE2_REVIEW và blocker
  C7/P2.5 đúng chủ đích. PASS P1 không được kế thừa. Supervisor đã được thử
  chặn trước mkdir/flock và mọi process, kể cả docker ps giả.
- Toàn bộ source/hồ sơ P2 khớp byte trong HEAD. Committer time HEAD là
  **2026-11-19T00:15:00+07:00**. Chưa có started hoặc runtime tag P2, nên
  chỉ xác nhận dự báo đã commit trước lượt tương lai; **chưa thể chấm
  committer time < started thực**. Runner giữ kiểm commit sạch, input hash,
  byte source/hồ sơ ở HEAD, lưu manifest trước chạy và băm lại sau chạy.

### Đã kiểm và chưa kiểm

**Đã kiểm:** tài liệu/diff/source/hồ sơ như trên; nguyên regression bằng
`python3 -B`/runpy với adapter open/Path/TemporaryDirectory trong RAM:
**59/59 true, exit 0**, 27 phạm vi tạm, 544 file ảo, 593 lần mở ghi ảo,
gồm JSON/gzip/report/SPEF tổng hợp. Audit hook từ chối ghi file thật,
mkdir/remove/rename và process thật; Tcl chạy libtcl host với lệnh EDA/file/
process giả, ODB/process là giả. Kiểm phụ bằng nguyên audit thật chặn thêm
12 ca origin/bbox/macro/pin geometry cell cũ và ca clock không ánh xạ;
refresh input thật như trên. AST parse đủ 8 Python, bash -n runner exit 0,
info complete cả 3 Tcl qua; không thực thi lệnh EDA trong kiểm cú pháp.

Lỗi của bộ kiểm phụ trong phiên: adapter RAM đầu tiên ném FileNotFoundError
không có errno ENOENT khiến pathlib.exists không nhận trường hợp vắng file;
đã sửa adapter rồi nguyên regression qua. Kiểm phụ refresh đầu tiên trả
Git branch với chuỗi ký tự backslash-n thay newline nên bị assert nhánh
chặn; sửa stub trả đúng branch rồi hai lần refresh và ca sửa tiền tố đều
qua. Không sửa production/test/fixture P1 để xử lý hai lỗi adapter này.

**Chưa kiểm:** wrapper mới và API report trên binary/image ghim; context
router, init no-op, annotation, repair/place/check_placement, delta buffer,
số/vị trí diode/nguồn/pin access, DRT/antenna/DRC/disconnected thật của P2;
RCX/STA chín góc, slew/cap/setup/hold và mọi dự báo P2 thực; KLayout/LVS/
Magic, (a)–(e) trên ứng viên; container/flock/owner/tín hiệu/tài nguyên/C5
thật và sổ ngân sách toàn T044. N2 vẫn là giới hạn bbox/lớp của kiểm guide,
không nhận làm bằng chứng pin access. Delta diode: không kiểm, đã miễn.
Đã thử đọc lại corner.tcl OpenLane 2.3.10 và Search.tcl OpenSTA ghim qua
HTTPS; cả hai trả Cache miss, nên không nhận là đã tự xác minh lại nguồn
upstream/binary trong phiên này. Tìm file nguồn ghim cục bộ không thấy;
một số thư mục hệ thống /tmp không đọc được, không ảnh hưởng input manifest.

**Bàn giao:** PASS chỉ cho rà mã chuẩn bị theo P2.5, không phải Probe 2 đã
PASS hay cấp quyền full/Probe 3/H2/H3/Magic. Sau chính lần nối này, hash bản
rà trong manifest trên đĩa sẽ cũ theo thiết kế append-only. Bên thực thi cần
refresh P2 hợp lệ, cập nhật allocation theo kết luận mới và commit trước
started; giữ nguyên source/prediction, không refresh manifest P1 đã tiêu tag.
Phiên này giữ nguyên allocation/manifest và không chạy lượt thiết kế.

P2-FINAL: PASS
