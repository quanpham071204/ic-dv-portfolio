# T044-H1 — kết quả Probe 1, 2026-11-18

KẾT QUẢ: FAIL phạm vi tại audit post-drt: 101 net bảo vệ đổi wire, gồm 5 clock.
Đã chạy đúng một Probe 1; init P2, repair, placement, pre-drt PASS; DRT chính hoàn tất.
Ngân sách H1 phiên này: 1 probe đã tiêu, 0 full; ngân sách toàn T044 CHƯA KIỂM.
Giữ thiết kế d; không có ứng viên H1 hợp lệ. Không chạy Probe 2/full/H2/H3/Magic.
(a)–(e) trên ứng viên H1: CHƯA KIỂM đầy đủ; mọi số sau điểm gãy là CHƯA KIỂM.
Commit trước started: a0f0ffc; nguồn/dự báo giữ nguyên, không push/ghi công AI.
Kết quả chi tiết và đủ 15 hàng dự báo ở mục 12 cuối file; các mục cũ là lịch sử.

---

Lịch sử báo cáo trước Probe 1 được giữ nguyên dưới đây.

# T044-H1 — báo cáo kiểm tra C1 trước Probe 1

KẾT QUẢ: FAIL cổng tài liệu C1; DỪNG trước chuẩn bị/chạy Probe 1.
Thời điểm ghi nhận: 2026-11-18T10:02:47Z.
Lý do: file rà được giao thiếu toàn bộ mục “Quyết định của Claude” và C1–C6.
Ngân sách phiên này: chưa khởi động probe nào; ngân sách toàn T044 CHƯA KIỂM.
Bản thiết kế giữ nguyên; không tạo ứng viên H1.
Trạng thái (a)–(e): CHƯA KIỂM trong phiên này, không nâng trạng thái từ hồ sơ nền.
Không tạo runner/config/manifest thực thi, không commit, không push, không chạy container.

## 1. C1 — điểm thiếu và đối chiếu mâu thuẫn

Đã đọc toàn bộ `AI/AGENTS.md`, `AI/T044-YEUCAU.md`, toàn bộ 732 dòng
`AI/T044-H1-DE-merged.md` (kể cả phụ lục A) và toàn bộ 238 dòng
`AI/T044-H1-RASOAT-DE.md` hiện có trong workspace.

Chỉ thị trực tiếp yêu cầu đọc và tuân thủ mục “Quyết định của Claude” ở
cuối file rà, gồm C1 đến C6. Tuy nhiên file rà thực tế kết thúc tại mục 8
“Dấu vết đầu vào để tái kiểm bản rà”; dòng cuối là đoạn “Kiểm phạm vi sau
khi ghi…”. Tìm `Quyết định của Claude` và từng nhãn C1–C6 không có kết quả.
Đây là sai khác giữa tài liệu được mô tả trong lệnh giao việc và bản tài
liệu thực tế, làm thiếu các điều kiện bắt buộc trước thực thi. Không tự
suy ra C2–C6 từ F1–F10 hoặc coi chúng đã được đáp ứng.

| Mục đề hợp nhất / chỉ thị | Nội dung chưa trả lời hoặc chưa thể đối chiếu | Xử lý |
|---|---|---|
| Chỉ thị đọc quyết định C1–C6 | Không có phần quyết định trong file rà hiện tại; chỉ biết nội dung C1 được người dùng diễn đạt trong chat | Ghi nhận tại đây và dừng; cần đúng bản file có các điều kiện được dẫn chiếu |
| Mục 7, hồ sơ đăng ký EXPERIMENTS | Đề yêu cầu ánh xạ entry đã đăng ký hoặc quyết định điều phối chấp nhận entry cô lập; chưa xác minh quyết định đó khi phần quyết định được giao bị thiếu | CHƯA KIỂM; không tự ghi nhận đã đăng ký |
| Mục 7, sổ cấp lượt chung | Chưa đối chiếu được các điều kiện cấp lượt trong quyết định C1–C6 với sổ ngân sách | CHƯA KIỂM; không tự khai còn ngân sách hoặc đã tiêu một lượt |
| Mục 2–3, tiền kiểm binary/nguồn/nền | Binding công khai, hash input đầy đủ, đối chứng d42, đồ thị/neo và hold-path phải được kiểm trước mutation | CHƯA KIỂM do dừng tại cổng tài liệu; không coi số dẫn lại trong đề là số vừa đo |

Đề đã chọn rõ 269 target, margin 40/40, max_wire_length=0,
displacement scalar 225 µm và chuỗi P2; không tự chọn lại các giá trị đó.
Không kết luận các giả thuyết P2/no-op/DRT đã đúng chỉ từ nội dung đề.

Các yêu cầu trực tiếp của người dùng về nhánh
`claude/keen-ptolemy-87e1d3`, một container một lúc, `flock ~/.openlane.lock`,
giới hạn tài nguyên và chỉ một probe là chỉ thị hiện hành. Không dùng
quy tắc worktree/hai slot cũ trong đề để bác các yêu cầu mới này. Dòng
“chưa được phê duyệt” của phiên soạn đề cũng không phải lý do riêng để
xin lại quyền người dùng đã giao; lý do dừng ở đây là thiếu nội dung
điều kiện được yêu cầu tuân thủ.

## 2. Dấu vết đầu vào và thao tác

Workspace: `/home/quanpham071204/soc-teleport`.
Nhánh hiện tại đúng nhánh yêu cầu: `claude/keen-ptolemy-87e1d3`.
HEAD lúc kiểm: `eab6fec9bbf95759a598759aefc3c5ed5cb476b2`.

| File | SHA-256 đọc trực tiếp |
|---|---|
| `AI/AGENTS.md` | `f603de7c92368f5d61af43c25d7b0b5aebf3e15ce7558a2e247858e6fa6f6bd7` |
| `AI/T044-YEUCAU.md` | `d502f78fcc342c0a8cdb45b907aab1edfe279b84d3cccc2165f2160def131b75` |
| `AI/T044-H1-DE-merged.md` | `51545a34efdae38e1ae81f7be92e06b1cc5d83a15153545e8ed5d3495f80c405` |
| `AI/T044-H1-RASOAT-DE.md` | `0afb2e871d999424c8ce25f9e819ed584739e9565b65f088d39a20c34f7060c3` |

Hash file rà trùng hash bản rà cũ ở phụ lục A của đề hợp nhất. Không có
phần quyết định mới được nối thêm trong bản đang đọc. Tìm thêm ở các
file `AI/T044*` của cây hiện tại và đường dẫn file rà H1 được kiểm không
thấy nhãn quyết định/C1–C6; không sửa hay reset worktree khác.

Lệnh đã dùng: `cat`, `sed`, `tail`, `wc -l`, `rg`, `rg --files`, `ls`,
`sha256sum`, `date -u`, `git status`, `git branch --show-current`,
`git log -1`, `git worktree list`. Đây là kiểm file/Git chỉ đọc trước khi
ghi báo cáo; không gọi Docker/OpenROAD/OpenLane/Magic. Đã đọc quy tắc
nhóm và sổ khóa có sẵn ở `/mnt/d/Hoc/261/AI/_nhom/`; không có dòng khóa
project trong sổ được đọc.

Trước phiên: không có thay đổi tracked; có sẵn các file untracked thuộc
`soc-T042/magic-d-20261118/` và `soc-T043-G/`. Giữ nguyên các file đó.
File mới của phiên: chỉ `AI/T044-H1-BAOCAO.md`.

## 3. Đã kiểm

- Đã đọc đủ bốn tài liệu hiện có, kể cả toàn bộ đề hợp nhất và file rà.
- Đã xác nhận thiếu mục quyết định/C1–C6 bằng số dòng, nội dung cuối file,
  tìm kiếm nhãn và hash file rà.
- Đã xác nhận nhánh hiện tại đúng yêu cầu và ghi HEAD trước thay đổi.
- Đã ghi điểm thiếu theo bước (1); dừng trước bước (2).

## 4. Chưa kiểm — mọi bước sau cổng tài liệu

Runner/config/manifest/bảng dự báo thực thi chưa được tạo hoặc commit.
Không có `started`, exit probe hoặc quan hệ committer time < started để
chấm. Probe 1 CHƯA CHẠY; đây không phải một probe gãy ở OpenROAD.

Tất cả kết quả cơ chế và điện H1 đều CHƯA KIỂM: khởi tạo P2 no-op,
annotation, repair, placement, audit cell/net/clock/nguồn/neo/wire/guide,
incremental GRT, DRT, antenna, RCX ba RC, STA chín góc, slew/cap,
setup/hold và số buffer/diode sau sửa. Không điền 0 cho mục nào trong
các kết quả này. Các dự báo ở mục 5.2 của đề chưa được chấm ĐÚNG/SAI.

Lịch container, image/binary, RAM/swap, kernel/OOM và việc thực thi khóa
tài nguyên CHƯA KIỂM vì chưa mở container. Không tuyên bố đã tuân thủ
một lượt chạy chưa xảy ra.

KLayout/LVS/Magic trên ứng viên H1 CHƯA KIỂM. Không chạy Probe 2,
flow đầy đủ, H2/H3 hoặc Magic. Không thay số nền bằng số ứng viên.

## 5. Lỗi, xử lý và điểm tiếp tục

Lỗi gặp là thiếu phần quyết định được dẫn chiếu trong tài liệu đầu vào.
Đã giữ nguyên đề/file rà, ghi bằng chứng và dừng theo thứ tự người dùng
yêu cầu; không viết lại hoặc tự bổ sung quyết định của Claude. Cần có
đúng bản `AI/T044-H1-RASOAT-DE.md` chứa quyết định C1–C6 để đối chiếu lại
cổng tài liệu trước khi chuẩn bị thực thi. Không cần xin lại quyền chạy
Probe 1 đã được giao, nhưng chưa thể bỏ qua các điều kiện chưa đọc được.

Bài học cho sổ tay: kiểm nội dung và hash bản quyết định trước khi tạo
lượt chạy; mô tả rằng quyết định đã nằm cuối file không thay cho việc
đọc được chính phần đó. Không kết luận cơ chế H1 không khả thi từ việc
dừng vì thiếu tài liệu.


## 6. Tiếp tục sau quyết định Claude — C1, 2026-11-18T11:21:59.678638+00:00

Đã đọc toàn bộ AGENTS, YEUCAU, đề merged 732 dòng (gồm phụ lục),
file rà 267 dòng (F1–F10 và quyết định C1–C6) và báo cáo 112 dòng cũ.
Phần 1–5 phía trên giữ nguyên, SHA-256 trước khi nối:
`b861d256fccf07fd9562efc5c0899a0fb20afc9add18cf504d4c3c438e9e1d0a`.
Quyết định hiện có DUYỆT CÓ ĐIỀU KIỆN duy nhất Probe 1; lỗi thiếu quyết
định của lần trước đã hết. Không sửa trạng thái lịch sử lần trước.

### 6.1. C1 — các điểm chưa trả lời và đối chiếu mâu thuẫn

| Mục | Phần chưa được trả lời bằng bằng chứng thực thi / quyết định | Xử lý trước mutation |
|---|---|---|
| 2, 3.1; F5/F7/F8 | Binary/binding, đồ thị driver–load, phân biệt orient và pin geometry, nguồn đúng worktree, hash d42/51/SDC/Liberty/SPEF, đối chứng 54 metric/4.536 hàng | Tiền kiểm chỉ đọc; không coi JSON dẫn lại là phép đo mới |
| 3.1 | Hold paths thực qua target đủ chín góc, min data/clock latency; phân loại và nhánh dây | Đối chiếu bằng chứng T043 và truy vấn bổ sung trước mutation nếu thiếu |
| 4.1–5.1 | P2 no-op, annotation, phạm vi/nguồn/neo/wire/guide và khôi phục status chưa được chứng minh | Là các cổng phải kiểm, fail thì dừng; không là bảo đảm đã đạt |
| 7; F9/F10 | Chưa có mục EXPERIMENTS T044-H1 tích hợp hoặc quyết định chấp nhận entry cô lập, chưa có sổ cấp tag/lượt toàn T044 | Đã hỏi điều phối chấp nhận entry cô lập và cấp đúng một lượt; chưa có trả lời thì chưa chạy |
| 6–9 | Full, GDS/signoff, Magic, khả thi vật lý chưa kiểm | Ngoài phạm vi lượt này; không dùng số d làm số ứng viên |

Chưa phát hiện mâu thuẫn nội tại buộc chọn hai công thức khác nhau sau
khi áp dụng chỉ thị hiện hành: đúng 269 target, 40/40, length0,
displacement225, một chuỗi P2; workspace/nhánh theo Quân và một container
một lúc theo C4 thay quy tắc worktree/hai slot cũ. Tiêu đề “đề để rà” là
trạng thái phiên soạn; quyết định mới chỉ cấp Probe 1 có điều kiện.
C1 không xác nhận các cổng kỹ thuật đã qua. Nếu tiền kiểm phát hiện
mâu thuẫn nguồn/phạm vi thì dừng, không tự đổi đề.


## 7. Hồ sơ đã chuẩn bị — chưa mở Probe 1

KẾT QUẢ: đã hoàn tất tiền kiểm chỉ đọc và chuẩn bị bộ Probe 1; CHƯA CHẠY PROBE.
Thời điểm cập nhật: 2026-11-18T11:51:22.486876+00:00.
Phạm vi: đúng nhánh claude/keen-ptolemy-87e1d3; không push, không sửa main.
Ngân sách phiên này: 0 probe mutation, 0 full; ngân sách toàn T044 chưa xác nhận từ sổ chung.
Giữ nguyên thiết kế d; không có ứng viên H1 để chấm (a)–(e).
Chưa có started; committer<started CHƯA KIỂM, không nhận tiền kiểm là Probe 1.

### 7.1. Điểm còn chờ từ C1/mục 7

Quyền thực hiện duy nhất Probe 1 đã có trong lệnh Quân và quyết định Claude.
Tuy nhiên mục 7 đề merged còn yêu cầu, trước chạy, có ánh xạ EXPERIMENTS đã
đăng ký **hoặc quyết định tường minh của người điều phối chấp nhận entry cô lập**.
File EXPERIMENTS hiện chưa có mục T044-H1. Quyết định C1–C6 chưa chấp nhận entry
cô lập hoặc ghi sổ cấp lượt chung. Đã chuẩn bị `experiments-entry.md` trong
reports H1 và hỏi Quân từ đầu phiên; tới mốc ghi này chưa có trả lời.
Không tự nhận mình là người điều phối để chấp nhận hồ sơ của mình.
`allocation.json` ghi quyền Probe 1 đã có, nhưng entry còn chờ; supervisor chặn
khởi chạy khi trường `isolated_entry_accepted` chưa true. Chưa sửa file dùng chung.
Đây là điểm thiếu điều phối đã ghi ở C1, không là bằng chứng cơ chế P2 thất bại.

### 7.2. Đã kiểm trước mutation

- Đã tự băm ODB d42/d51 và ba ODB T043-probe2; khớp các hash nguồn. Hai JSON
  chẩn đoán được băm tại đúng worktree H1/thư mục H1-alt, không nhận là file ở cây này.
- Binary banner/ELF khớp bản ghim. Đọc binding công khai và body Tcl thật, gồm
  status setter, repair_design, repair_antennas, incremental GRT và displacement.
  Quy đổi225 theo lưới là489 site X và82 row Y; vẫn phải đo delta thực khi probe.
- ODB d42:117.957 instance =36.856 PLACED+16 FIRM+81.085 LOCKED;
  34.998 net =34.418 SIGNAL+578 CLOCK+2 nguồn. Bảo vệ34.727 net tín hiệu/clock,
  nguồn theo dõi riêng. Đồ thị269 driver/0 BTerm/driver∩load=0; tải1.342=
  314 chức năng+1.028 diode. Không hardcode toàn bộ standard cell là PLACED.
- Đã xuất danh sách từng net với bốn cờ độc lập. T043 sau placement có17.467
  cell cũ đổi hướng. Ngoài target: hợp chữ ký master/location/orient26.659;
  hợp master/location/pin bbox26.356; chênh303. Toàn chip là26.919/26.605,
  không hoán đổi các tập đếm. Đã lưu CSV nén và tổng hợp; không gọi số dẫn lại là phép đo mới.
- Đối chứng d42 T043 được tái dùng có kiểm input/state/SDC/Liberty/SPEF:
  54 metric khớp, chín checks.rpt khớp từng byte với d cuối, CSV4.536 hàng.
  Đây là đối chiếu bằng chứng RCX/STA đã có, không là RCX mới trong phiên này.
- Đã chạy truy vấn STA chỉ đọc qua đủ269 chân driver ở chín góc, mỗi góc lấy
  một worst path theo giới hạn group_count=1; lưu start/end, target đi qua,
  slack đầy đủ, min data delay và launch/capture clock. Query còn ghi input,
  reset và whole-chip, clock latency. Không gọi đây là mọi đường logic.
- Top10 H1 theo số chân và theo ratio của slew/cap cho hợp24 net; đã đo riêng
  từng nhánh/lớp tại39/41/42/51. Điểm bám là bbox pin, chưa chứng minh pin access;
  không có RCX riêng giữa39/41/42 trong phiên này để quy nguyên nhân điện.
- Config H1 load được trên đúng image. Giữ config cha d, chỉ rewrite đường dẫn
  tương đương, chọn flow H1 và thêm biến tiền tố T044_H1. Warning PL_MACRO_HALO
  unused là biến kế thừa; không đổi floorplan/halo/macro vì warning này.
- Python compile và bash syntax qua. Tự kiểm audit trên manifest thật: bản không
  đổi qua; lỗi cài trong dictionary về hướng, status LOCKED và guide clock đều bị
  chặn. Đây là kiểm phần mềm audit, không phải thử init/repair/place/route.

| Góc | Hold qua target, ns, query mới trên đối chứng d42 | Sau Probe 1 |
|---|---:|---|
| nom_tt_025C_1v80 | 0.38111499999999998 | CHƯA KIỂM |
| nom_ss_100C_1v60 | 1.0164580000000001 | CHƯA KIỂM |
| nom_ff_n40C_1v95 | 0.13191600000000001 | CHƯA KIỂM |
| min_tt_025C_1v80 | 0.37574099999999999 | CHƯA KIỂM |
| min_ss_100C_1v60 | 0.999722 | CHƯA KIỂM |
| min_ff_n40C_1v95 | 0.13256699999999999 | CHƯA KIỂM |
| max_tt_025C_1v80 | 0.378251 | CHƯA KIỂM |
| max_ss_100C_1v60 | 1.016804 | CHƯA KIỂM |
| max_ff_n40C_1v95 | 0.13125000000000001 | CHƯA KIỂM |

### 7.3. Runner, tài nguyên và phần chưa kiểm

Source trong `SoC/reports/m6-l2/soc-T044-H1/source/`: flow/wrapper, supervisor,
Tcl chuỗi P2, audit, collector, script đo/query/kiểm nguồn; config cố định
40/40,length0,225 và269 target. `prediction.md` giữ nguyên bảng số mục5.2.
Tcl lưu/khôi phục từng status/cờ, audit sau mỗi mốc, abort trước DRT nếu sai,
không có fallback read/write_guides, GRT toàn chip hoặc tăng displacement.
Antenna bổ sung nằm trong cùng chuỗi, tối đa4 vòng; một DRT chính, tối đa5 DRT.
Kế thừa T040 được giữ nguyên; supervisor giới hạn range từ baseline tới STA.
Collector có nhánh lỗi và nhánh hoàn tất; các nhánh xử lý probe chưa chạy thực.

Docker events trong khoảng đã ghi nhận tối đa1 container cùng lúc và0 ở cuối.
Các lượt chỉ đọc có khóa ~/.openlane.lock, image ghim, none/never/8g và nguồn :ro;
chỉ thư mục output H1 ghi được. Đo có supervisor: RAM khả dụng thấp nhất21,5054GiB,
swap dùng cao nhất0,001477GiB, C5 không kích hoạt. Lưu free-g và số byte để không
suy từ số đã làm tròn. Đây là telemetry tiền kiểm, chưa phải telemetry Probe 1.

CHƯA KIỂM toàn bộ chuỗi mutation: P2 no-op trên d42, annotation sau estimate,
repair_design, legalize thực225, audit trạng thái tạm/cuối trong chuỗi thật,
wire/guide/clock/nguồn/neo sau sửa, incremental GRT, DRT, antenna sau sửa,
RCX mới ba RC và STA chín góc trên ứng viên; slew/cap, setup/hold, buffer/diode
cuối. Chưa chấm các dự báo của Probe 1; không điền0 vào phần chưa chạy.
KLayout/LVS/Magic ứng viên chưa kiểm. Không chạy Probe2/full/H2/H3/Magic.
Không kết luận H1 khả thi hoàn toàn, không khả thi, sạch hoặc đạt(e).

Lỗi tiền kiểm và xử lý: binding Python getRect cần bốn int tham chiếu nhưng
SWIG không có typemap output; chuyển sang giải mã RECT bằng các getter công khai
chỉ đọc sau tra nguồn đúng commit. Python nhúng OpenROAD không import được
openlane; dùng python3 của image cho validate config/STA. CLI không có --run-dir;
dùng --design-dir /out và rewrite đường dẫn nguồn tuyệt đối tương đương. Các lỗi
này xảy ra trước mutation; không chạy thử P2 để sửa runner và không tiêu probe.

Điểm tiếp tục: người điều phối chấp nhận entry cô lập và ghi cấp đúng một lượt;
cập nhật hồ sơ quyết định/manifest, commit mọi input thay đổi trước started mới.
Chỉ sau đó mở một Probe1, chấm kết quả rồi dừng theo C6; không tự dùng Probe2.


### 7.4. Bổ sung trước commit chuẩn bị

Đã mở rộng phép đo hình học từ24 net top sang toàn bộ269 net H1 ở cả bốn
snapshot. Mỗi net có tên DB thật, master/driver/pin bbox, HPWL theo tâm chân,
nhánh driver–load và tổng từng lớp. Stage39 **chưa có dây chi tiết trên cả269
net**, nên độ dài nhánh chi tiết ở stage39 là CHƯA KIỂM, không là0. Stage41/42/51
đã giải mã269 net, không có nhánh không ánh xạ theo phương pháp điểm bám bbox;
phép này vẫn không chứng minh pin access/DRC. Số đo nén `all-h1-branches-*.json.gz`
là dữ liệu chọn lọc, không phải ODB/DEF thô. CSV nền được bổ sung ánh xạ tên DB
1–1 và HPWL của H1; các trường ngoài nhóm giữ nhãn ngoài phạm vi.

Đã truy vấn riêng tới16 macro đủ chín góc trên đối chứng d42; kết quả ở
`preflight/macro-hold-paths.json` và report tương ứng. Đây là tiền kiểm hold H1,
không chèn đệm hay thực hiện hướng H3. Không dùng kết quả này làm số sau sửa.
Đã bổ sung audit sau filler trước RCX cuối, phân loại cell vật lý mới và kiểm
nguồn đúng POWER/GROUND. Cấu hình cuối load được; Tcl parser của OpenROAD ghim
xác nhận bốn script cân bằng cú pháp mà không thực thi thân script. Host không
có tclsh, đã dùng interpreter của image thay vì cài thêm công cụ.

C2: bộ runner/config/manifest/prediction được chuẩn bị để commit ngay sau mục
này. C3/P2 và mọi phần mutation vẫn CHƯA KIỂM; chưa có started. Điều phối entry
ở7.1 vẫn còn chờ, không tự chuyển allocation sang đã chấp nhận.


Kiểm cuối trước commit: audit đếm thay đổi ngoài target gồm cả master/location/
orient/pin bbox, không chỉ kết nối và dây. Đã cố định danh sách221 net T043 từng
đổi, để chấm riêng221 và578 clock ở từng mốc. Docker events cập nhật đến cuối
phiên tiền kiểm vẫn cho tối đa1 container đồng thời,0 đang chạy. Bốn selfcheck
trên manifest thật tiếp tục qua. Chưa có Probe1/started, vẫn chờ entry mục7.


Liberty TT đã được kiểm trực tiếp cho toàn bộ master của269 driver: không có
nhóm ff/latch. Ba cell wire1977/wire3585/hold1936 có hàm(A), đúng là delay tổ
hợp. Đã thêm hai selfcheck cho hợp hình học guide: bản ghi trùng/chia hộp cùng
hình phải tương đương, có khe hở thật phải khác. Tổng6 selfcheck qua; không
thử bằng mutation ODB. Mọi kết quả sau sửa vẫn CHƯA KIỂM.


Đính chính mốc selfcheck vừa ghi: câu “Tổng6 selfcheck qua” ở đoạn trước được
viết quá sớm, trước khi kiểm mã thoát của lượt mới. Lượt đó thực tế exit1 ở
assert fixture xóa guide: fixture chỉ xóa trường guides mà giữ nguyên guide_via,
không phải dữ liệu mà snapshot thật tạo ra. Đã sửa fixture xóa cả hai trường
và bổ sung chặn metadata 2D/3D không nhất quán. Chưa nhận lượt lỗi là PASS;
đang chạy lại, kết quả thực được ghi sau. Không có mutation ODB hoặc probe.


Kết quả chạy lại selfcheck: exit0, đủ6/6 mục true tại
`preflight/audit-selfcheck.json`; stdout thật ở `preflight/selfcheck-final.log`.
Đã đọc lại năm marker hoàn tất của d từ log/report gốc (KLayout elapsed,
Netgen LVS Done/unique match, antenna cuối0 và STA summary), băm file thực;
không nâng trạng thái Magic của nền từ thư mục chưa tích hợp.


## 8. Mốc commit và trạng thái bàn giao của phiên tiếp tục

KẾT QUẢ: CHƯA CHẠY PROBE 1; dừng trước mutation vì entry mục7 chưa được chấp nhận.
Commit bộ chuẩn bị: `8c3ee55edf876a36f483e06e8c94444a36f84ddf`.
Committer time: `2026-11-18T19:26:32+07:00`.
Nhánh: `claude/keen-ptolemy-87e1d3`; không push; không dòng ghi công trong message.
Chưa có started, nên quan hệ committer<started CHƯA KIỂM, không điền PASS.
Đã commit runner/config/manifest/forecast/hash cha và dữ liệu tiền kiểm chọn lọc.
Ngân sách phiên:0 probe mutation,0 full; giữ d; không ứng viên H1 để chấm(a)–(e).
Không Probe2/full/H2/H3/Magic. Mọi kết quả sau sửa CHƯA KIỂM.

Quyết định C1–C6 hiện đã có và quyền Probe1 đã có. Điểm chờ còn lại khác lần
trước: mục7 merged yêu cầu quyết định tường minh chấp nhận entry cô lập hoặc
ánh xạ EXPERIMENTS đã tích hợp; chưa có cả hai. `experiments-entry.md` đã sẵn
để Quân/điều phối xem và chấp nhận. Không tự viết quyết định thay người điều phối.
Sau khi được chấp nhận, cập nhật allocation/manifest và commit mọi input thay
đổi trước started, rồi chỉ chạy một Probe1; không tự dùng_probe2 để sửa lỗi.

## 9. Sửa mã sau FAIL C7 — 2026-11-18

KẾT QUẢ: đã sửa B1/B2/B4/N1 trên mã và kiểm giả; B3 còn phần chưa triển khai,
được ghi rõ và chặn trước chạy. CHƯA ĐỦ ĐIỀU KIỆN CHẠY PROBE 1.
Không Docker (kể cả ps/inspect thật), OpenLane, OpenROAD, Probe hoặc Magic.
Phiên này tiêu 0 probe, 0 full; chưa có started; giữ nguyên d và mọi số ứng viên
là CHƯA KIỂM. C7 cũ vẫn FAIL; bên viết không tự ghi kết luận rà độc lập mới.

### 9.1. Căn cứ và phạm vi

Đã đọc AGENTS, đề merged mục 4/5/7, quyết định C1–C7 và toàn bộ bản rà chạy
của Codex B. Đã đọc quy tắc nhóm/LOCK tại `/mnt/d/Hoc/261/AI/_nhom/`: LOCK trống.
Không ghi sổ nhóm ngoài writable roots; ghi nhật ký trong `AI/NOTES.md`.
Chỉ sửa source/hồ sơ H1 và nối báo cáo/NOTES. Các untracked T042 Magic và
`soc-T043-G/` có sẵn được giữ nguyên, không đưa vào commit.

Giữ nguyên `prediction.md`, đề merged, hai bản rà, config và entry cô lập;
giữ 269 target, margin 40/40, length 0, displacement 225, một chuỗi P2.
Không bỏ kiểm hash/assert, không thêm vòng repair/route hay dùng API nội bộ.

### 9.2. Từng lỗi và cách xử lý

| Mục | Thay đổi và cách kiểm | Trạng thái |
|---|---|---|
| B1 | `allocation.json` ghi `isolated_entry_accepted=true` theo quyết định Claude đã có, không xin lại. Tách quyền Probe 1 khỏi chặn kỹ thuật B3 và yêu cầu rà lại C7. Supervisor kiểm các chặn trước cả Docker ps/tạo started. Tạo lại manifest với hash quyết định hiện tại, toàn bộ source và hồ sơ mới; không bỏ vòng so hash. | Hồ sơ entry đã đồng bộ; quyền thực thi vẫn bị chặn đúng lý do B3/C7. |
| B2 | Thêm snapshot `before-repair` và `antenna-before-$round`, truyền `--round-before` tới cổng pre-DRT. D42 tiếp tục là chuẩn cell/phạm vi/nguồn/clock/neo; chỉ mốc topology và wire đổi theo từng vòng. Audit lưu SHA mốc vòng và hash wire trước/hiện tại khi phát hiện stale. Không xóa wire để chiều audit. | Fixture qua trường hợp tách A/B, route xong, antenna chỉ sửa A: B giữ wire mới hợp lệ. Wire chưa bỏ ở A của vòng hiện tại hoặc ở DRT chính vẫn FAIL; thiếu mốc vòng cũng FAIL. |
| B3 | Mọi cell tín hiệu mới, gồm diode, phải có seed trước legalize ở mọi audit sau legalize. Lưu seed/location/delta từng trục và SHA seed; đọc DBU/µm công khai, kiểm units và trần 225 µm. Truyền seed buffer qua các audit antenna/cuối; kiểm cell mới đã FIRM không trôi ở vòng sau. Thiếu seed không còn bị bỏ qua. | Cổng thiếu seed đã sửa; phần lấy seed diode thật trước legalizer antenna CHƯA TRIỂN KHAI, chi tiết dưới. |
| B4 | Tách vòng đời container vào `supervise_container`, dùng try/finally và handler SIGTERM/SIGINT. Tên/label owner duy nhất; chỉ stop/rm ID xác nhận đúng owner. Giữ khóa trong caller đến khi xác nhận container đã dừng hoặc chưa từng tạo; đợi cả docker client kết thúc, không nhầm trạng thái created với đã kết thúc. Inspect/stop lỗi thì giữ khóa và thử xác nhận lại, không coi lỗi inspect là container đã mất. Lưu cause/exit gốc, exit supervisor, finished, inspect và lỗi cleanup. | Các nhánh được kiểm bằng subprocess/signal/file giả trong RAM; chưa thử container thật. |
| N1 | Đọc reference bằng `parse_float=Decimal`; chuẩn hóa hai phía bằng Decimal từ biểu diễn thập phân rồi so chính xác đủ 54 khóa. Không tolerance/làm tròn. Thiếu khóa, bool, chuỗi, None, NaN/Infinity đều FAIL. | Thân `prepare_env` thật qua fixture float và Decimal; thay đổi nhỏ 10^-24 ở từng khóa đều bị chặn (54 × 2 = 108 ca). |

B3 — điểm đề chưa triển khai được: body Tcl công khai đã lưu trong
`preflight/bindings.json` chỉ gọi một hàm repair antenna trọn vẹn, không có
callback/đối số xuất seed trước legalize. Đã đọc lại thành công source đúng
[OpenROAD edf00dff, RepairAntennas.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/RepairAntennas.cpp#L495):
chèn diode rồi gọi `legalizePlacedCells()` trong cùng lời gọi; hàm đó dùng
`detailedPlacement(0, 0, "")`. Đây là đọc source ghim, chưa kiểm lại ELF/image.
Không có cơ chế công khai đã duyệt trong runner hiện tại để chụp mốc ở giữa;
không khẳng định mọi API công khai khả dĩ đều bất khả thi.

Vì vậy không lấy vị trí trả về sau repair làm seed, không miễn diode và không
thêm repair để đo. `h1_require_antenna_seeds` trả lỗi trước repair antenna bổ
sung; allocation còn chặn toàn lượt từ trước container/mutation. Không được
xóa chặn để chạy nhánh sạch rồi coi B3 đã giải quyết. Cần điều phối xử lý phần
API/đề chưa triển khai và rà lại C7 trước bất kỳ chạy thật nào. Hồ sơ seed diode
của từng vòng thực, delta trước/sau legalize của diode: CHƯA CÓ, CHƯA KIỂM.

N1 — đã đọc parser đúng tag, thay cho suy đoán từ main:
[OpenLane 2.3.10, MultiCornerSTA.run_corner](https://github.com/chipfoundry/openlane2/blob/2.3.10/openlane/steps/openroad.py#L554)
lấy `generated_metrics`; [DefaultOutputProcessor](https://github.com/chipfoundry/openlane2/blob/2.3.10/openlane/steps/step.py#L172)
đọc `%OL_METRIC_F` thành Decimal, `_I` thành int. Đường OpenROADStep cũng đọc
JSON với Decimal. Chưa nạp State thực bằng OpenLane trong phiên này.

B4 — nếu Docker mất khả năng xác nhận trạng thái, supervisor giữ khóa và ghi
cleanup-pending; không nhận hoàn tất. SIGKILL/mất máy nằm ngoài khả năng handler
Python; chưa kiểm cơ chế sống sót qua các trường hợp đó. Lỗi ghi telemetry trong
cleanup không được làm bỏ dừng container. Cổng hash sau chạy cũng trả FAIL nếu
input thay đổi, giữ mã thoát công cụ gốc riêng để không lẫn nguyên nhân.

### 9.3. N2 — giới hạn đã biết, không là bằng chứng pin access

Giữ nguyên giới hạn audit guide hiện có: bbox hợp và tập lớp toàn pin không
biểu diễn từng rectangle đã transform theo lớp; có thể chạm phần rỗng hoặc
nhầm vùng/lớp. Nhánh component bỏ qua diode, nên diode chỉ còn kiểm chạm bbox
2D. Fixture diode chỉ met5/guide met1 vẫn được audit nhận PASS đã được tái hiện
trong RAM; ca kiểm mang tên rõ là giới hạn, không là PASS pin access.

Không nhận bbox/guide audit là bằng chứng đã loại hết DRT-0218 hoặc diode có
pin access hợp lệ. Shape/lớp thật và quy tắc pin access trên DRT ghim, gồm diode,
còn CHƯA KIỂM; không nâng trạng thái signoff hay tự miễn các cổng cuối.

### 9.4. Đã kiểm trong phiên sửa

- `PYTHONDONTWRITEBYTECODE=1 python3 SoC/reports/m6-l2/soc-T044-H1/source/regression_t044_h1.py`:
  exit 0, 26/26 nhóm true. Dữ liệu thiết kế là 269 root giả trong RAM; không đọc
  ODB, không khởi chạy subprocess thật. Thực thi hàm audit, thân prepare_env
  trích AST và supervisor thật; chỉ thay adapter OpenLane/odb/process/signal/file.
- B2: wire mới của net không đổi vòng này qua; stale của vòng hiện tại/DRT chính,
  thiếu mốc vòng, cell cũ đổi hướng và wire clock ngoài target bị chặn.
- B3: thiếu seed buffer/diode bị chặn ở các mốc sau legalize; kiểm ±225000 DBU
  và ±225001 DBU ở cả hai trục với units giả 1000; thiếu units và cell FIRM trôi
  bị chặn. Seed diode giả chỉ phục vụ ca audit, không tạo bằng chứng API thật.
- B4: 11 tình huống giả gồm bình thường, exception monitor, SIGTERM, SIGINT,
  C5, inspect lỗi, đang tạo, chờ start, nhầm owner, stop timeout và Popen lỗi.
  Không stop/rm ID ngoại lai; lỗi/tín hiệu trả exit supervisor khác 0, vẫn lưu
  exit gốc/finished/inspect. Không có phép đo flock/container thật từ các ca này.
- N1: float/Decimal cùng chữ số đều qua; 108 thay đổi nhỏ, giá trị không hợp lệ
  và thiếu khóa bị chặn. N2 tái hiện đúng giới hạn nêu trên.
- Python AST parse đủ 16 file source; `bash -n source/run_t044_h1.sh` exit 0;
  `git diff --check` sạch. Host không có tclsh: chưa kiểm cú pháp/thân Tcl bằng
  interpreter, không mở image để bù. Các kiểm Python không chứng minh P2 chạy.

### 9.5. Manifest, commit và phần chưa kiểm

Dùng chế độ mới `prepare_t044_h1.py --refresh-manifest-only`: băm lại toàn bộ
input cũ; chỉ cho đổi source/hồ sơ sửa được giao và hash quyết định đã biết.
Mọi input bất biến phải còn khớp hash cũ, gồm ODB cha, prediction, config, PDK,
RTL, SDC, SPEF và đề; thêm bản rà chạy, báo cáo/NOTES và mốc chuẩn bị vào manifest.
Không chạy chế độ chuẩn bị đầy đủ, không tái viết baseline hoặc gọi công cụ EDA.
Sau tạo manifest sẽ so lại mọi hash trước commit; commit chỉ cục bộ trên
`claude/keen-ptolemy-87e1d3`, không push, không dòng ghi công AI trong message.
Hash commit sửa và committer time tra bằng git log của commit chứa mục 9 này.
`preparation-commit.json` giữ hash commit chuẩn bị lịch sử, cập nhật lý do chặn;
không giả gán hash commit tương lai vào chính file sẽ được commit.

Chưa có `soc-T044-H1-1/started.txt` hoặc runtime/runs tag đó. Không tạo started;
quan hệ committer < started chỉ được kiểm khi một started tương lai thật tồn tại,
hiện CHƯA KIỂM, không lùi giờ commit hay điền PASS trước.

CHƯA KIỂM: rà độc lập C7 trên commit sửa; seed/delta diode antenna thật và phần
B3 chưa triển khai; Docker/khóa/tín hiệu/tài nguyên thực; load/annotation/repair/
placement/router context P2 trên binary ghim; DRT/pin access/antenna/disconnected;
RCX ba RC và STA chín góc sau sửa, điện/timing/diode/buffer; mọi checker signoff.
Không có số ứng viên mới và không đổi ngân sách/giá trị đã chốt.

### 9.6. Kiểm manifest và giới hạn commit của môi trường

Đã tạo manifest mới và đối chiếu trực tiếp đủ 1.268/1.268 hash khớp; ODB cha,
prediction/đề/bản rà/config/entry không đổi. Đã kiểm báo cáo và NOTES chỉ nối
thêm. Chưa có started hoặc runtime/runs của tag, không nhận quan hệ thời gian
committer<started là PASS khi chưa chạy.

Lệnh `git add` bộ sửa bị lỗi 128: không tạo được `.git/index.lock`, filesystem
của `.git` chỉ đọc. Không có staging/commit trong repo gốc từ lệnh lỗi này.
Không thể cập nhật ref của repo gốc trong phiên có quyền hiện tại.

Cách bàn giao: tạo bản sao Git độc lập tại `/tmp/t044-h1-c7-local-commit`, cùng
nhánh `claude/keen-ptolemy-87e1d3`, chép đúng các file sửa và commit ở bản sao.
Không sửa quyền/mount hay ghi metadata vào `.git` của repo gốc, không push.
Hash/committer time của commit bàn giao xem git log ở bản sao và phản hồi cuối;
repo gốc vẫn giữ bộ sửa chưa commit để người dùng đối chiếu. Bản sao chỉ phục vụ
commit, không chạy công cụ thiết kế. Băm lại manifest sau bổ sung ghi chú này.

## 10. Thực thi quyết định B3 về diode antenna — 2026-11-18

KẾT QUẢ: PASS kiểm phần mềm, regression 32/32 nhóm; đã triển khai điểm miễn
và giữ đủ năm điểm 1–5 của quyết định B3. CHƯA CHẠY PROBE 1; C7 vẫn chờ
bên độc lập rà lại commit mới, không tự đổi kết luận FAIL C7 cũ thành PASS.
Không Docker, OpenLane, OpenROAD, Probe hoặc Magic, kể cả lệnh chỉ đọc các
công cụ đó. Phiên này tiêu 0 probe, 0 full; không tạo started hoặc số ứng viên.

### 10.1. Phạm vi và cách thực thi

Đã đọc `AI/AGENTS.md`, đề merged (nhất là mục 4, 5, 7), toàn bộ hai bản rà,
kể cả Quyết định về B3 cuối bản rà đề, và mục 9 báo cáo này. Đã đọc quy tắc
nhóm/TASKS/LOCK ở `/mnt/d/Hoc/261/AI/_nhom/`; LOCK trống. Thư mục nhóm ngoài
writable roots nên chỉ đọc; ghi nhật ký trong `AI/NOTES.md`.

Chỉ miễn seed/delta cho diode được quan sát sinh giữa snapshot trước vòng
antenna và snapshot sau `repair_antennas` của chính vòng đó. Audit đăng ký
round/master trong `antenna-diodes.json`, chỉ cập nhật sổ khi cổng qua; diode
mới không có đăng ký hoặc có trong seed repair điện vẫn bị chặn. Không lấy
vị trí trả về sau legalize làm seed. Sổ phải còn tồn tại cho các audit tiếp
và audit cuối sau filler; thiếu sổ là lỗi, không mặc định tiếp tục với sổ rỗng.
Phạm vi vẫn chỉ Probe 1 `soc-T044-H1-1`; không mở Probe 2/full/H2/H3.

| Điểm quyết định | Mã giữ/thêm và bằng chứng regression |
|---|---|
| 1. Cell cũ giữ master/vị trí/hướng/trạng thái | Giữ nguyên vòng audit d42, kể cả diode cũ. Trạng thái tạm chỉ PLACED→FIRM; FIRM/LOCKED giữ nguyên, restored phải khớp từng instance. Fixture đổi riêng master/location/orient/status ở pre-DRT, antenna và restored đều bị chặn. Không gỡ kiểm origin/bbox/pin/cờ/kết nối/clock/wire/guide/neo/nguồn. |
| 2. Placement hợp lệ sau mỗi vòng và ở cuối | Giữ `check_placement` ngay sau antenna repair, thêm kiểm sau DRT của mỗi vòng và ở audit cuối sau filler; giữ kiểm sau restore. Thực thi thân Tcl thật bằng libtcl host với lệnh EDA giả: nhánh hai vòng đi qua đủ sáu mốc, lỗi ở bất kỳ mốc nào đều chặn marker hoàn tất; audit sau filler cũng chặn lỗi placement. Đây chưa là placement thật. |
| 3. Tổng diode ≤2.587; không xóa/resize diode cũ | Đếm master thực từ snapshot tại mọi audit, không dựa counter antenna hoặc counts có thể cũ. Fixture tổng 2.587 qua, 2.588 bị chặn; xóa/resize diode d42 bị chặn. Sổ còn chặn xóa/resize diode sinh từ vòng trước. |
| 4. Vị trí cuối từng diode mới mỗi vòng | `antenna-$round.json` ghi `new_antenna_diode_positions` cho toàn bộ diode antenna mới đến vòng đó: tên DB, round sinh, master, location DBU, orient/status; kết quả có DBU/µm và hash nội dung sổ. Fixture hai vòng kiểm đúng tên/vị trí/round; CLI thật (ODB reader giả) ghi và đọc lại sổ/JSON. Không ghi seed/delta giả cho diode. |
| 5. Buffer repair_design vẫn delta ≤225 µm | Tiếp tục truyền seed repair gốc qua mọi audit sau legalize và cuối sau filler. Thiếu seed buffer bị chặn ở mọi mốc; ±225000 DBU qua, ±225001 DBU bị chặn trên cả hai trục với units giả 1000. Giữ kiểm units và cell mới đã FIRM không trôi trong vòng kế. |

`h1_require_antenna_seeds` yêu cầu còn seed buffer và sổ diode, bỏ lỗi
B3_UNIMPLEMENTED đã được quyết định giải quyết. Allocation bỏ riêng chặn B3,
giữ quyền Probe 1/entry đã có, giữ chặn rà độc lập C7. Cờ capture seed diode
vẫn false, kèm hồ sơ điểm miễn; không giả báo đã triển khai capture.
`preparation-commit.json` giữ mốc commit chuẩn bị lịch sử và ghi chặn C7 hiện tại.

Kết quả Probe 1 sẽ phải ghi đúng: **delta diode: không kiểm, đã miễn theo quyết định**.
Audit JSON và collector đã có trường `diode_delta_status` với nguyên văn này,
kể cả khi probe gãy; không trình bày điểm miễn như đã kiểm delta đạt. Nếu thấy
diode dịch bất thường trong Probe 1 phải ghi hiện tượng, không dùng điểm miễn
để biện minh. Phiên này chưa có diode/vị trí thực của ứng viên để nhận xét.

### 10.2. Đã kiểm

- `PYTHONDONTWRITEBYTECODE=1 python3 SoC/reports/m6-l2/soc-T044-H1/source/regression_t044_h1.py`:
  exit 0, **32/32 nhóm true**. Stdout lưu tại `preflight/regression-b3-decision.json`.
  Dữ liệu thiết kế là fixture tổng hợp trong RAM; CLI dùng file JSON/gzip tạm
  trên host và ODB reader giả, không đọc/ghi ODB thật, không gọi công cụ EDA.
- Bao phủ riêng điểm miễn và từng điểm 1–5 như bảng; giữ regression B1/B2/B4/N1
  và ca N2 minh họa giới hạn bbox/lớp. N1 vẫn kiểm đủ 108 thay đổi số chính xác;
  B4 vẫn đủ 11 tình huống vòng đời giả, không tạo container/subprocess thật.
- Python AST parse đủ 16 file; `bash -n source/run_t044_h1.sh` exit 0.
  Host có `libtcl8.6.so` dù không có tclsh: `info complete` đủ 4 Tcl, thêm
  kiểm thân điều khiển repair/final-audit với các lệnh EDA/file/process giả.
  Không suy parser hoặc stub thành kết quả OpenROAD ghim.
- Đối chiếu byte với HEAD: `prediction.md`, đề merged, hai bản rà, config,
  entry cô lập giữ nguyên. Giữ 269 target, 40/40, length 0, displacement 225,
  một chuỗi P2 và trần vòng đã chốt. Không gỡ hash/assert khác.
- Tái tạo manifest bằng `prepare_t044_h1.py --refresh-manifest-only`, giữ kiểm
  toàn bộ input bất biến và cập nhật SHA quyết định B3 đúng bản hiện tại;
  thêm hash regression mới. Không sửa chính bản quyết định để chiều hash.
  Đối chiếu toàn bộ manifest sau tạo và `git diff --check` trước commit.

### 10.3. Chưa kiểm và bàn giao commit

CHƯA KIỂM: C7 độc lập trên commit mới; load/binding/side effect của binary ghim;
P2, repair, placement và `check_placement` thực từng vòng/cuối; số/vị trí diode,
trần diode và delta buffer thực; nguồn/pin access/DRT/antenna/disconnected;
RCX ba RC/STA chín góc, điện/timing, KLayout/LVS/Magic ứng viên; container,
khóa/tín hiệu/tài nguyên thật. N2 vẫn là giới hạn đã biết, không nâng thành
bằng chứng pin access. Không có signoff hoặc số ứng viên mới. Delta diode
là KHÔNG KIỂM ĐÃ MIỄN theo quyết định, không phải cổng còn chờ seed.

`git add` tại repo gốc lỗi 128 vì `.git/index.lock` không tạo được (read-only
filesystem). Không staging/commit tại repo gốc, không thay quyền hoặc mount.
Tạo bản sao Git độc lập `/tmp/t044-h1-b3-decision-commit`, trên đúng nhánh
`claude/keen-ptolemy-87e1d3`, chép bộ sửa để commit cục bộ, không push, không
có dòng ghi công AI trong message. Workspace gốc giữ bộ sửa chưa commit để
đối chiếu. Hash commit bàn giao xem git log bản sao và phản hồi cuối; không
chèn hash tương lai vào chính file sẽ được commit. Quan hệ committer<started
vẫn CHƯA KIỂM vì chưa có started thật.

Các untracked T042 Magic và `soc-T043-G/` có sẵn được giữ nguyên, không đưa
vào commit. Báo cáo này và NOTES chỉ nối thêm; không viết thay bản rà C7.


## 11. Sửa B1-R: refresh bản rà theo quy tắc chỉ nối thêm — 2026-11-18

KẾT QUẢ: PASS kiểm phần mềm, regression **37/37 nhóm**; đã sửa đường refresh
manifest và tạo lại manifest. **C7 vẫn bị chặn**, chờ bên độc lập rà commit mới.
Không sửa allocation hoặc bản rà độc lập, không tự đổi FAIL C7 thành PASS.
Không Docker/OpenLane/OpenROAD/Probe/Magic; 0 probe, 0 full, không có started.

### 11.1. Phạm vi và cơ chế sửa

Đã đọc `AI/AGENTS.md`, đề merged mục 4, 5, 7, toàn bộ bản rà đề gồm quyết
định C7/B3 của Claude, và phần Rà lại sau sửa của bản rà chạy (FAIL do B1-R).
Đã đọc README/TASKS/LOCK nhóm; LOCK trống trước khi nhận việc, ghi dòng việc
và khóa riêng cho phiên B1-R. Chỉ sửa hai source được giao, manifest, nối báo
cáo/NOTES; giữ nguyên đề, quyết định, prediction, config, entry và allocation.

`refresh_manifest_only()` chỉ chấp nhận thay đổi riêng
`AI/T044-H1-RASOAT-CHAY.md` khi SHA-256 của một tiền tố byte trong nội dung
mới khớp hash cũ trong manifest. Manifest cũ chỉ lưu hash, không lưu độ dài:
`has_hashed_prefix()` băm tăng dần từng byte để tìm đúng tiền tố, không dựa
vào dòng, ký tự Unicode hoặc lịch sử Git. Sửa giữa file, chèn đầu hay cắt
bớt phần cũ đều không thể chứng minh tiền tố và bị assert chặn. Nội dung
không đổi vẫn qua kiểm hash đầy đủ như trước.

Bản rà vẫn ở manifest với SHA-256 của toàn bộ nội dung mới. Vòng evidence
không đọc/băm lại file đã kiểm, nên hash được lưu lấy từ chính byte đã
xác minh. Giữ assert input bất biến, quyết định Claude ghim, ODB cha, nhánh
và chưa có started/runtime tag. Không thêm bản rà vào tập mutable; các input
bất biến khác vẫn phải khớp hash đầy đủ. Giữ nguyên điểm miễn B3 và năm điều
kiện đi kèm; không thay audit thiết kế, tham số 269/40/40/0/225 hoặc chuỗi P2.

### 11.2. Đã kiểm

- `PYTHONDONTWRITEBYTECODE=1 python3 SoC/reports/m6-l2/soc-T044-H1/source/regression_t044_h1.py`:
  exit 0, **37/37 nhóm true** (giữ đủ 32 nhóm cũ, thêm 5 nhóm B1-R).
  Ca mới trích chính helper/hàm refresh bằng AST, chạy với file/manifest tạm;
  SHA-256 bản rà và các input thường là thật, chỉ SHA ODB fixture và lệnh đọc
  Git là giả. Không import đường chuẩn bị đầy đủ hoặc gọi công cụ EDA.
- Không đổi bản rà và nối thêm hợp lệ đều qua; hash toàn file cập nhật đúng,
  bản rà còn trong manifest, allocation giữ nguyên. Một lần nối tiếp theo
  cũng qua dựa trên hash vừa cập nhật. Đổi FAIL thành PASS giữa file, đổi rồi
  nối đuôi, chèn đầu, xóa hết, xóa một byte hoặc nửa file đều bị chặn trước
  ghi manifest và trước mọi subprocess. Đổi đề merged, prediction, thư viện
  dùng đường dẫn tuyệt đối hoặc ODB cha đều bị chặn dù bản rà nối hợp lệ.
- Chạy riêng khối regression B1-R mới với hàm prepare nguyên bản từ HEAD
  `8677b72`: tái hiện đúng `Unapproved input change` khi nối bản rà. Ca mới
  bắt được lỗi của mã cũ, không chỉ kiểm mã đã sửa.
- Đối chiếu manifest cũ: chỉ bản rà chạy và hai source đang sửa lệch hash;
  bản rà cũ từ `936ef97` khớp hash manifest và giữ nguyên **27.038 byte** làm
  tiền tố của bản hiện tại. Đây là kiểm độc lập bằng Git cho dữ liệu thật;
  đường refresh mới tự chứng minh bằng hash tiền tố, không cần gọi Git để
  tìm bản rà lịch sử.
- `prepare_t044_h1.py --refresh-manifest-only`: exit 0, **1.269 file**.
  Băm lại trực tiếp đủ **1.269/1.269 hash** khớp manifest sau tạo; allocation
  khớp HEAD từng byte, giữ `BLOCKED_C7_REREVIEW` và blocker C7. Không có
  `soc-T044-H1-1/started.txt` hoặc `runtime/runs/soc-T044-H1-1`.
- Python AST parse đủ 16 source; `bash -n source/run_t044_h1.sh` và
  `git diff --check` qua. Báo cáo/NOTES chỉ nối thêm; bản rà chạy không sửa.
  Sau ghi báo cáo/NOTES, refresh và đối chiếu toàn bộ hash lần cuối trước commit.

Lỗi gặp trong phiên: lần chạy regression đầu dùng sai chỉ số thư mục cha
khi lấy file quyết định cho fixture (`SOURCE.parents[5]`), nên exit 1 do thiếu
file. Đã sửa thành `parents[4]` rồi chạy lại toàn bộ; kết quả 37/37 nêu trên
là lần chạy sau sửa, không tính lần lỗi thành PASS.

### 11.3. Chưa kiểm và bàn giao

CHƯA KIỂM: rà độc lập C7 trên commit sửa B1-R; binary/binding/P2, repair,
placement/check_placement, pin access/DRT/antenna/disconnected thực; delta
buffer và số/vị trí diode thực; RCX ba RC, STA chín góc, điện/timing và mọi
signoff ứng viên; container/flock/tín hiệu/tài nguyên thật, ngân sách chung.
Delta diode vẫn là **không kiểm, đã miễn theo quyết định** B3 cho Probe 1,
không đổi thành kết quả đã đo. Không có số ứng viên mới hoặc kết luận đạt H1.

Commit cục bộ trên `claude/keen-ptolemy-87e1d3`, không push, không dòng ghi
công AI. Hash/committer time xem commit chứa mục này; quan hệ committer trước
started còn CHƯA KIỂM vì chưa có started thật. Giữ nguyên các untracked T042
Magic và `soc-T043-G/` có sẵn, không đưa vào commit.


## 12. Probe 1 thực tế sau C7-FINAL: PASS — 2026-11-18

### 12.1. Refresh, một thay đổi allocation và commit trước started

Đã đọc toàn bộ AGENTS, merged (732 dòng), rà đề gồm F1–F10/C1–C7/B3,
rá chạy tới đúng `C7-FINAL: PASS` cuối file và báo cáo cũ (612 dòng).
Đã đọc README/TASKS/LOCK nhóm; LOCK trống trước khi ghi khóa phiên này.
Không phát hiện mâu thuẫn mới trước chạy. Chỉ thị trực tiếp về nhánh/gốc repo,
một container và điểm miễn B3 tiếp tục thay các quy tắc cũ tương ứng trong đề.

Allocation chỉ đổi **một quyết định logic: gỡ chặn C7**. Đồng bộ ba trường
`state`, `execution_blockers`, `c7_review` trong một lần ghi; căn cứ nguyên văn
**C7-FINAL: PASS**, mục “Rà lại B1-R”, rà commit
`2b070ed956666fc01ba2dfe9d3c5fe3e6bc632e7`. Không đổi quyền Probe 1,
entry, ngân sách hoặc điểm miễn B3; không tự nhận một cuộc rà độc lập mới.
Không sửa source, config, đề, bản rà, prediction hoặc entry.

Dùng đúng `prepare_t044_h1.py --refresh-manifest-only` đã sửa: exit 0,
1.269 file. Băm lại trực tiếp đủ **1.269/1.269 hash khớp**; không chạy đường
chuẩn bị đầy đủ, không tái viết baseline, không bỏ assert/input. Bản rà chỉ
nối thêm được xác minh bằng hash tiền tố và lưu hash toàn file mới.

Commit cục bộ trước chạy: `a0f0ffca321b1cbd27f5c48ec00ce88ef4b010df`,
nhánh `claude/keen-ptolemy-87e1d3`, committer
`2026-11-18T22:53:20+07:00` = `2026-11-18T15:53:20Z`.
Commit chỉ chứa allocation, manifest và nhật ký NOTES; bộ runner/config/
prediction/hash cha đã nằm trong lịch sử commit và còn nguyên tại HEAD này.
Thông điệp không có dòng ghi công AI; không push. Không đặt/lùi giờ commit.

Sau commit, `docker ps` exit 0 và chỉ có header (0 container); `free -g`
báo RAM total 25, available 24 GiB; swap total 16, used 0 theo số làm tròn.
Không lấy số làm tròn này thay điều kiện C5 tính bằng byte của supervisor.
Tracked tree sạch, tag chưa dùng. Gọi **đúng một lần**, từ gốc repo:

```bash
bash SoC/reports/m6-l2/soc-T044-H1/source/run_t044_h1.sh
```

| Mốc | Bằng chứng thực tế |
|---|---|
| HEAD trong invocation | `a0f0ffca321b1cbd27f5c48ec00ce88ef4b010df` |
| started UTC | `2026-11-18T15:53:32.647696+00:00` |
| finished UTC | `2026-11-18T16:28:12.614890+00:00` |
| Committer trước started | **12,647696 giây**, đã kiểm bằng epoch thật |
| Thời gian supervisor | 2.079,967194 giây (34 phút 39,967194 giây) |
| Exit flow gốc / supervisor / collector | **1 / 1 / 1** |
| Init / repair_design / DRT chính | **1 / 1 / 1**, theo marker log |
| Antenna bổ sung / RCX-STA cuối | CHƯA KIỂM, không đi tiếp sau lỗi |

### 12.2. Đã kiểm — từ đối chứng tới điểm gãy

RCX đối chứng mới đủ ba RC và STA đối chứng mới đủ chín góc hoàn tất trên d42.
Đọc `state_out.json` thật bằng Decimal: **54/54 metric khớp chính xác**
reference, không tolerance. Cổng N1 đã qua trên lượt thật. Đây là số của
**d42 trước mutation**, không phải kết quả H1 sau sửa.

| Mốc audit | Kết quả | Instance / net tại mốc | Ngoài target / clock / tập 221 đổi |
|---|---|---|---|
| locked | PASS | 117.957 / 34.998 | 0 / 0 / 0 |
| init P2 | PASS | 117.957 / 34.998 | 0 / 0 / 0 |
| before-repair | PASS | 117.957 / 34.998 | 0 / 0 / 0 |
| repair | PASS | 118.003 / 35.044 | 0 / 0 / 0 |
| placement | PASS | 118.003 / 35.044 | 0 / 0 / 0 |
| pre-drt | PASS | 118.003 / 35.044 | 0 / 0 / 0 |
| post-drt | **FAIL** | 118.003 / 35.044 | **101 / 5 / 7** |

Antenna d42 trước init được kiểm thật: **0 net / 0 pin**. P2 một call
không thêm instance/net/diode, không đổi vật lý ngoài status/cờ tạm;
wire/guide canonical bất biến tại init. Chuỗi giữ cùng router context tới
incremental GRT. Annotation sau placement estimate qua cổng trước repair.
Giữ đúng 269 target, margin 40/40, length 0; log RSZ-0058 ghi ngưỡng thực
**6.335 µm**, không hiểu length 0 là vô hiệu hóa mọi xử lý dây.

Sau một repair: **38/269 target gốc tách**, **46 buffer mới**;
9.350 buffer/clkbuf (không inverter), 2.499 diode. Đây là số tại các mốc
repair/pre-drt/post-drt, **chưa phải số DB cuối sau antenna/filler**.
Placement/check_placement và audit độc lập qua: 46 buffer có seed,
DBU/µm = 1.000; max |delta X| **8,470 µm**, max |delta Y| **22,290 µm**,
cả hai ≤225. Không tăng displacement hoặc rerun placement.
Incremental GRT ghi total overflow **0 / 0 / 0**; không suy số “routed nets”
tổng của router là danh sách dirty net thực của H1.

DRT chính có `DRT-0198 Complete detail routing` và `H1_DRT_END primary`;
log/metric báo routing DRC **0 tại DRT chính**, dây 2.572.765 µm,
252.697 via. `primary.drc` rỗng, khớp metric DRC0 tại mốc này.
Số này không thay routing/checker cuối sau antenna; không nhận toàn probe PASS.

**Điểm gãy:** `post-drt.json` ghi 101 lỗi, tất cả là
`protected_net_changed`, chỉ cờ `wire=true`; `terms/ports/guides/guide_via/
pdn/type/master/location/orient/pin_geometry` của các net lỗi đều false.
101 net ngoài 269 target đổi hash wire canonical so với d42; vẫn có wire
trước/sau, nên đây là **đổi wire**, không chỉ mất con trỏ wire.
Có **5/578 clock** và **7/221 net** của tập T043 cũ trong 101 net đó.
Tổng net gốc đổi wire (kể cả target) là 149; không gọi cả 149 là collateral.
Guide đổi ở 38 target, không có protected guide đổi tại mốc này.

Năm clock bị đổi wire:
`clknet_leaf_69_clk`, `clknet_leaf_459_clk`, `clknet_leaf_461_clk`,
`clknet_3_4_0_clk`, `clknet_6_33__leaf_clk`.
Ví dụ net bảo vệ khác: `_00033_`, `_16474_`, `_16511_`, `_16782_`;
danh sách đủ 101 tên và cờ thay đổi nằm trong bằng chứng chọn lọc.

Đối chiếu thêm hai snapshot JSON có sẵn bằng Python chỉ đọc, không mở EDA:
**0 cell cũ** đổi master/location/origin/orient/bbox/macro/pin geometry/type,
không xóa instance cũ; 16 macro bất biến. Trạng thái tại post-drt đúng khóa
tạm: 36.856 PLACED→FIRM, 16 FIRM→FIRM, 81.085 LOCKED→LOCKED.
Không gọi đó là khôi phục status cuối đã đạt. Các cổng nguồn/neo/parity/
seed-buffer không báo lỗi tại post-drt; phạm vi wire vẫn FAIL độc lập.

Runner dừng đúng sau audit lỗi, ghi `H1_TERMINAL_FAILURE H1_GATE_FAIL post-drt`.
Có `failure.odb` và `failure-status-restored.odb` phục vụ chẩn đoán;
**chưa có audit restored thành công hoặc state_out thành công của bước H1**.
Không đổi sang read/write_guides, GRT toàn chip hay chấp nhận collateral để
đi tiếp. Không chứng minh H1 bất khả thi vật lý từ một công thức đã thử FAIL.

### 12.3. Tài nguyên và tính toàn vẹn

Supervisor giữ `flock ~/.openlane.lock`, một container tên owner duy nhất;
invocation/inspect ghi image digest đã ghim, `--pull=never`, network none,
memory 8.589.934.592 byte (8 GiB), nguồn SoC/PDK :ro, overlay 0.
Mount preflight rw là output đã khai của runner; không mô tả mọi mount là ro.
Invocation chỉ có Probe 1, range baseline RCX tới STAPostPNR; không full.
Sau kết thúc Docker trống, khóa lấy lại được bằng LOCK_EX|LOCK_NB;
supervisor ghi `container_shutdown_confirmed=true`, không lỗi cleanup/telemetry.
Không chạy thử tín hiệu/giết tiến trình để kiểm B4 trong phiên này.

692 mẫu mỗi khoảng 3 giây: RAM khả dụng thấp nhất **17.988.616.192 byte
(16,753204 GiB)**; swap dùng cao nhất **1.585.152 byte (0,001476 GiB)**.
C5 **không kích hoạt**; `memory_stop=false`. Cơ chế dừng khi thực sự chạm
ngưỡng C5 chưa được kích hoạt/kiểm thực nghiệm trong lượt này.
Kernel trước/sau đều đọc được (exit 0), không có dòng OOM mới;
inspect `OOMKilled=false`. Không quy lỗi post-drt thành OOM hoặc lỗi DRT.
`source-hashes-unchanged.json` ghi true: toàn bộ **1.269 input hash** giữ
nguyên đến lúc supervisor kết thúc, trước khi nối báo cáo/NOTES sau chạy.

### 12.4. Chấm nguyên từng hàng prediction.md

Giữ nguyên prediction.md đã commit. Chấm dự báo tách khỏi cổng PASS/FAIL;
hàng cần số cuối thì không lấy số giữa chuỗi để chấm thay.

| Hàng dự báo đã đăng ký | Kết quả thật / giới hạn bằng chứng | Chấm |
|---|---|---|
| DRT/GRT/RCX/STA sau sửa: chuỗi hoàn tất, 0 lỗi | Chuỗi gãy audit post-drt, exit 1; DRT chính hoàn tất nhưng chưa RCX/STA cuối | **SAI** |
| Cell cũ/phạm vi/clock/wire/guide: 0 từng loại | Cell cũ bất biến tới điểm gãy; wire 101 net bảo vệ đổi, gồm 5 clock | **SAI** |
| H1 slew max/SS: 315–346 | CHƯA KIỂM — chưa RCX/STA cuối | **CHƯA KIỂM** |
| H1 cap max/SS: 207–226 | CHƯA KIỂM — chưa RCX/STA cuối | **CHƯA KIỂM** |
| Toàn chip max/SS: 316–347 slew, 262–281 cap | CHƯA KIỂM — chưa RCX/STA cuối | **CHƯA KIỂM** |
| Các góc khác không vượt nền | CHƯA KIỂM — chưa STA cuối và so tên chân | **CHƯA KIỂM** |
| Target tách: điểm 36, khoảng 18–72/269 | 38 net đã tách trước điểm gãy: trong khoảng, lệch điểm 36 là +2; chấm theo khoảng đã đăng ký | **ĐÚNG** (khoảng) |
| Buffer mới/tổng DB cuối: +22..88 / 9.326..9.392 | Cuối CHƯA KIỂM; giữa chuỗi +46 / 9.350, không dùng thay số cuối | **CHƯA KIỂM** |
| Diode cuối: 2.499–2.587 / tăng 0–88 | Cuối CHƯA KIỂM; tại post-drt 2.499, chưa checker/antenna sau route | **CHƯA KIỂM** |
| Setupmin chín góc: 4,0–5,5 ns | CHƯA KIỂM — số đối chứng d42 không là số H1 | **CHƯA KIỂM** |
| Holdmin chín góc: 0,010–0,060 ns | CHƯA KIỂM — chưa STA cuối | **CHƯA KIỂM** |
| Worst ratio H1 slew/cap ≤1,66282 / ≤1,43098 | CHƯA KIỂM — chưa RCX/STA cuối | **CHƯA KIỂM** |
| Worst ratio cap chip ≤1,5837808417997097 | CHƯA KIỂM — chưa RCX/STA cuối | **CHƯA KIỂM** |
| Antenna/routing/disconnected cuối: 0/0; 0; 0 | CHƯA KIỂM trên dây cuối; DRC0 của DRT chính chỉ là kết quả trung gian | **CHƯA KIỂM** |
| KLayout/LVS/Magic ứng viên: 0/khớp/0 ngoài macro | Không chạy, ngoài phạm vi Probe 1 | **CHƯA KIỂM** |

Kết quả cổng toàn probe **FAIL**, không mở full. Có 1 hàng ĐÚNG theo khoảng,
2 hàng SAI, 12 hàng CHƯA KIỂM. Không đổi dự báo lịch sử để khớp số thực.

### 12.5. Chưa kiểm — mọi kết quả sau điểm gãy

| Góc | Slew/cap H1 và chip sau RCX cuối | Setup/hold/negative paths sau RCX cuối | Hold path target/input/reset/macro sau sửa |
|---|---|---|---|
| nom/TT | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM |
| nom/SS | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM |
| nom/FF | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM |
| min/TT | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM |
| min/SS | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM |
| min/FF | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM |
| max/TT | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM |
| max/SS | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM |
| max/FF | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM |

CHƯA KIỂM: antenna sau DRT và mọi vòng bổ sung, vị trí diode mới từng vòng,
checker disconnected vật lý, audit sau antenna/restored/filler, số diode/buffer
DB cuối, RCX ba RC/STA chín góc cuối, slew/cap/actual/limit/ratio/setup/hold
cuối, clock latency/path data sau sửa, KLayout/LVS/Magic và (a)–(e) trên H1.
Metric antenna 0 kế thừa từ kiểm nền không là antenna sau DRT đã sạch.
**delta diode: không kiểm, đã miễn theo quyết định** B3 cho riêng Probe 1;
điểm miễn không thay bất kỳ cổng nguồn/phạm vi/placement cuối nào.
Pin-access chính xác theo từng shape/lớp (giới hạn N2) chưa được audit độc lập;
DRT hoàn tất không loại yêu cầu này hoặc biến cả probe thành PASS.
Ngân sách toàn T044 chưa kiểm từ sổ chung; phiên này đã tiêu đúng **1 probe**
vì call init có khả năng sửa đã chạy, **0 full**. Không tự cấp lượt tiếp.

### 12.6. Bằng chứng, lỗi và bàn giao

Bằng chứng chọn lọc trong
`SoC/reports/m6-l2/soc-T044-H1/soc-T044-H1-1/`: invocation, started/finished,
exit gốc/supervisor/collector riêng, collection/result-summary, đủ bảy audit
JSON/log, log repair, metric DRT chính, annotation, kernel/memory/free,
container inspect, hash input trước/sau và 54 metric đối chứng mới.
`input-manifest-before-run.json` lưu bản manifest thực dùng. Manifest gốc
không refresh sau probe (đường refresh cấm started); hash báo cáo/NOTES trong
đó là **phiên bản trước chạy**, khác bản đã ghi kết quả sau chạy có chủ ý.
Không trình manifest lịch sử như hash của báo cáo hiện tại.

Raw ODB/DEF/SPEF và snapshot lớn giữ trong runtime ignored, không commit;
không đưa log thô >1 MB vào Git. Có hash các ODB lỗi và nguồn đo trong
result-summary để truy lại tại máy. Không chạm untracked T042 Magic/T043-G.
Allocation là đăng ký **trước chạy**, không sửa lần hai để ghi lượt tiêu;
trạng thái thực/budget sau chạy nằm ở báo cáo và invocation/collection.
Entry EXPERIMENTS cô lập vẫn là hồ sơ được Claude chấp nhận; chưa tích hợp
file dùng chung trong phiên này.

Lỗi chính là vi phạm phạm vi wire xuất hiện ở DRT dù pre-drt sạch.
Đã giữ snapshot, mã thoát và dừng theo cổng; **không sửa/cứu hoặc chạy lại**.
Một truy vấn phụ ban đầu đọc nhầm khóa `changed_instances` không có trong
schema audit, gặp KeyError; đã đối chiếu trực tiếp snapshot có sẵn để xác
nhận cell cũ, không sửa source hoặc diễn giải lỗi truy vấn thành lỗi thiết kế.
Lần đọc file tổng hợp trước khi tiến trình ghi xong gặp FileNotFoundError;
đã chờ tiến trình hoàn tất, chỉ dùng file kết quả sau khi có marker lưu xong.

Bài học chuyển Claude ghi sổ: bất biến trước DRT và dont-touch không bảo đảm
DRT giữ nguyên wire ngoài target; cần audit canonical **sau** DRT để phát hiện
collateral. Trong lượt này cổng post-drt đã bắt lỗi thật dù cell cũ và
pre-drt đều sạch. Không cộng số DRC0 trung gian với số timing nền để gọi một
ứng viên chưa hoàn tất là đạt. Giữ d, bàn giao để Claude đọc Probe 1 theo C6;
không Probe 2, flow đầy đủ, H2, H3 hay Magic.

## 13. Chuẩn bị Probe 2 theo P2.1–P2.5, không chạy thiết kế

KẾT QUẢ: bộ chuẩn bị riêng cho `soc-T044-H1-2`; regression host đã chạy,
**chưa rà độc lập Probe 2, chặn C7/P2.5 còn bật, chưa chạy Probe 2**.
Cha vẫn T042-d stage42, SHA-256
`0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4`.
Phiên này tiêu **0 probe, 0 full**; H1 đã tiêu 1 Probe 1 ở mục 12.
Không Docker/OpenLane/OpenROAD/Probe/Magic; không push hoặc ghi công AI.

### 13.1. Căn cứ, phạm vi và cổng đã nới

Đã đọc AGENTS, đề merged, rà đề gồm F1–F10/C1–C7/B3 và quyết định sau
Probe 1, rà chạy tới C7-FINAL và mục 12 báo cáo. Đã đọc sổ nhóm, LOCK trống
trước ghi khóa. Chỉ thị trực tiếp về nhánh/gốc repo và P2.1–P2.5 là căn cứ
hiện hành, thay các đề xuất Probe 2 đổi điện/length trong bản merged cũ.
Không phát hiện mâu thuẫn chưa được quyết định trong phạm vi chuẩn bị này.

**Nới đúng cổng wire:** ở Probe 2, `post-drt` không abort chỉ vì wire
canonical của net tín hiệu/clock bảo vệ khác d42. Ghi đủ tên DB, loại net,
clock/không-clock, hash wire trước/sau, số lượng và delta so **101** của
Probe 1. Các audit sau DRT, trong antenna, sau phục hồi và sau filler tiếp
tục ghi collateral; pre-DRT của vòng antenna cho giữ collateral đã đo,
nhưng vẫn chặn wire cũ của net vừa đổi topology trong chính vòng đó (B2).
**Trước DRT chính, kể cả init/repair/placement/pre-drt, cổng wire vẫn cứng.**
Wire/PDN trên net nguồn luôn là cổng cứng.

Lý do nới: Probe 1 đã hoàn tất DRT chính, DRC0 tại mốc đó, nhưng có 101
wire bảo vệ đổi (5 clock), trong khi cell cũ/terms/guide/PDN không đổi.
Quyết định P2.1 đã bác phiên bản “giữ nguyên dây ngoài target” theo F3;
đây là đổi phạm vi sau khi đã biết Probe 1, có rủi ro dịch mục tiêu nên
phải ghi tường minh và rà độc lập trước chạy. Chưa chứng minh giả thuyết
DRT định tuyến lại net kề; không trình nó như nguyên nhân đã xác nhận.
**101 là dự báo/đối chứng, không là trần cổng.** Khác 101 phải chấm dự báo
SAI, vẫn phải xét toàn bộ cổng điện/vật lý, không tự đổi target để che số.

### 13.2. Cổng thay thế và các cổng cứng giữ nguyên

**Cổng điện cuối P2.3 thay cho cổng wire=0**, thực hiện sau antenna,
audit sau filler, RCX mới ba RC và STA đủ chín góc:

- So tập `(corner, check, pin)` với STA d42 mới của cùng lượt. Chân lỗi
  slew/cap mới trên cell cũ (kể cả chân đã nối sang hậu duệ target), net
  bảo vệ hoặc cell mới đều FAIL, kể cả tổng lỗi giảm/không tăng. Giữ cổng
  không lỗi cell mới của bảng 5.2; ngoại lệ chỉ slew ở đúng 208 tên, cap
  không có ngoại lệ. Xuất cả số bộ góc/check/chân và số tên chân duy nhất.
- Setupmin ≥4,0 ns, holdmin ≥0,010 ns, 0 path âm ở từng góc; so số Decimal
  chính xác, không nới do làm tròn hoặc thêm tolerance.
- Đúng năm net clock của Probe 1 ở mục 12.2: so **từng chân có kiểm điện**,
  slew/cap, đủ chín góc; cùng tên/limit và actual không tăng so d42.
  Bao gồm cả chân MET, không chỉ đếm chân VIOLATED. Lưu các cặp actual,
  limit, ratio trước/sau và danh sách xấu đi. Thiếu góc/net/chân/report,
  số không hữu hạn, tên không ánh xạ hoặc report không khớp metric là lỗi.

`source-probe2/audit_electrical_t044_h1.py` dùng chung cho audit trong
bước STA cuối và collector. Audit ghi `p2-electrical-audit.json` trước khi
ném lỗi cứng nếu P2.3 không qua. Collector tự tính lại P2.3 từ report cuối,
không tin một nhãn PASS sẵn có. SPEF bắt buộc đủ nom/min/max từ **RCX cuối**
của tag này; SPEF baseline cùng tag cũng bị từ chối. Thiếu audit bắt buộc
(kể cả cuối sau filler và các vòng antenna đã chạy) vẫn FAIL, không lấy
marker Tcl hoàn tất thay audit. Sau điểm gãy vẫn CHƯA KIỂM, không điền 0.

Để lấy actual cả chân MET, `report_electrical_t044_h1.tcl` chỉ nối báo cáo
chỉ đọc vào **hai bước STA đang có** (đối chứng d42 và STA cuối), cùng
Liberty/SDC/SPEF đã nạp; không thêm bước STA/RCX, repair, place hoặc route.
Báo cáo dùng 17 chữ số, `report_check_types -net ...` không có `-violators`
ở năm clock; report lỗi toàn chip vẫn có `-violators`. Đã đọc mã nguồn
OpenSTA ghim `b5f3a02b33b8ae1739ace8a329fde94434711dd6` (submodule của
OpenROAD `edf00dff…`), `search/Search.tcl` và `search/ReportPath.cc`:
`-net/-digits/-no_line_splits` là giao diện công khai; report không có
`-violators` liệt kê cả MET. Đã đọc OpenLane tag 2.3.10,
`MultiCornerSTA.get_script_path/run_corner` và `sta/corner.tcl` để nối
report vào context đang có. Đây là đối chiếu source qua HTTPS, **chưa
chạy binary ghim** với wrapper mới. Các lần tra đường dẫn tệp không đúng
trả HTTP 404; đã tìm cây nguồn và đúng đường dẫn trước dùng.

Giữ P2.2: cell cũ/master/vị trí/hướng/status/cờ/pin geometry, macro,
terms/ports/guide/PDN của net bảo vệ, nguồn cell mới, neo/parity/UNMAPPED,
seed/delta buffer ≤225 µm, check_placement từng vòng và cuối; antenna cuối
0 net/0 pin, routing DRC0, disconnected0, các ngưỡng 5.2 khác. Không đổi
cổng init no-op, annotation, 54 metric đối chứng chính xác hoặc khóa/vòng
đời B4. **P2.2 mang tiếp điểm miễn B3 chỉ cho delta diode antenna có đăng
ký**, cùng đủ năm điều kiện giữ lại: không xóa/resize diode cũ, placement
hợp lệ, tổng ≤2.587, ghi vị trí cuối từng diode từng vòng, buffer có seed
và delta ≤225 µm. Không nhận điểm miễn diode là đã đo delta đạt.

### 13.3. Hồ sơ mới, dự báo và đăng ký

Mọi source Probe 2 ở `SoC/reports/m6-l2/soc-T044-H1/source-probe2/`;
hồ sơ mới ở `SoC/reports/m6-l2/soc-T044-H1/probe2/`. Giữ nguyên toàn bộ
source/config/prediction/entry/allocation/manifest lịch sử Probe 1.

- `config-T044-H1-2.json` bằng **từng byte** config Probe 1; tag mới nằm
  trong invocation/manifest/allocation/entry. Giữ 269 target, margin40/40,
  length0, displacement225, seed42/64 iteration, một init P2, một repair,
  một DPL/incremental context, tối đa bốn vòng antenna và năm DRT.
- `probe2/prediction.md` giữ nguyên từng byte bảng 5.2 cũ và thêm dự báo
  **101 net =5 clock+96 không-clock** ở post-drt và cuối; **0 chân lỗi
  mới/0 bộ góc-check-chân**, **0 chân clock xấu đi**. Giữ khoảng điện cũ
  vì Probe 1 chưa có điện cuối. Không có căn cứ để dự báo khác 101 khi
  giữ seed42; không gọi 101 là bảo đảm tính xác định. Hàng lịch sử “wire=0”
  vẫn được chấm riêng (dự kiến SAI), cổng chấp nhận đã đổi được giải thích
  rõ trước bảng; không sửa prediction của Probe 1.
- `probe1-wire-reference.json` trích đủ 101 tên từ bằng chứng đã có của
  Probe 1, kèm hash nguồn và năm clock; collector so cả số và tập tên.
- `allocation.json`: `isolated_entry_accepted=true` theo quyết định P2
  và yêu cầu người dùng; entry cô lập chưa tích hợp EXPERIMENTS dùng chung.
  **`PENDING_PROBE2_REVIEW` và blocker C7/P2.5 còn bật**. C7-FINAL PASS
  của Probe 1 không được kế thừa. Không tự viết kết quả rà độc lập.
- Manifest mới giữ toàn bộ 1.269 input kế thừa, xác minh hash cha/nguồn/
  thư viện và bổ sung source/hồ sơ P2, bản manifest/P1 bằng chứng gốc.
  Không refresh manifest đã tiêu tag của Probe 1 hoặc tái viết baseline.
  Refresh riêng P2 kiểm hash tiền tố byte cho bản rà/báo cáo/NOTES chỉ
  nối thêm; không bỏ bản rà khỏi manifest, không cho sửa prediction/cha/
  đề/P1 để vượt cổng. Cấm refresh nếu có started/runtime Probe 2.
- Runner giữ commit-before-start, hash input trước/sau; kiểm cả source và
  hồ sơ P2 đã có ở HEAD, lưu manifest dùng trước chạy. Không đặt/lùi giờ
  commit. C4/C5/P2.5 giữ flock, một container/owner, image/PDK ghim,
  none/never/8g, nguồn ro, bốn luồng/overlay0, điều kiện available<1GiB
  **VÀ** swap_used>14GiB. Không Probe3/full/H2/H3/Magic.

### 13.4. Đã kiểm bằng regression host

Lệnh: `python3 -B SoC/reports/m6-l2/soc-T044-H1/source-probe2/regression_t044_h1.py`.
Kết quả: **59/59 nhóm PASS (37 cũ +22 mới), exit 0**.
Nguồn bằng chứng: `probe2/regression.json`.

Regression chạy lại **37 nhóm cũ** bằng source nguyên vẹn của Probe 1,
với allocation chờ C7 và quyết định trước Probe 1 là **fixture trong bộ
nhớ**; quyết định cũ được chứng minh bằng hash tiền tố đã đăng ký. Không
sửa allocation/quyết định thật để chiều test. Các process/EDA/ODB là giả;
file JSON/gzip/report là tạm trên host. Audit hook cấm tạo process thật.
Các ca P2 gọi audit thật, CLI thật với ODB reader giả, collector thật,
thân `run()` STA thật trích AST với superclass giả, và thân Tcl report
bằng libtcl host với lệnh EDA giả. Không nạp OpenLane/EDA thật.

Các ca mới kiểm: wire đổi có tên/count/clock/delta101, P1 và trước DRT chính
vẫn chặn; cell cũ/terms/ports/guide/PDN/cờ vẫn chặn; stale wire từng vòng
vẫn chặn; điện mới ở cell cũ nối lại hoặc cell mới vẫn FAIL khi tổng không
tăng; không miễn cap; đủ chín góc và năm clock (kể cả MET); biên setup/hold
và chênh 10^-24, path âm; thiếu/truncated/nonfinite/report sai; final-STA
và collector đều chặn P2.3; không thay SPEF baseline; thiếu audit sau filler
vẫn chặn; manifest không bỏ input, chỉ cho nối rà, không sửa prediction/
cha/đề/P1, không dùng lại tag. Allocation chặn **trước mọi process**, gồm
cả docker ps giả. B4/C5 cùng nguyên thân hàm đã chạy 11 ca vòng đời giả.

AST các source Python mới, `bash -n`, `info complete` ba Tcl bằng libtcl
host và kiểm diff/kích thước được chạy riêng. Đã so giữ nguyên 26 file
hồ sơ/source Probe 1 và nguyên bảng 5.2. Không lấy các ca giả làm bằng
chứng placement, pin access hay slew/cap thực trên thiết kế.

Lỗi fixture đã gặp: adapter lịch sử ban đầu chỉ chặn read_text trong khi
regression đọc quyết định bằng read_bytes; fixture nguồn VPWR còn lọt sang
ca antenna; collector dùng danh sách net thật cho DB tổng hợp. Đã sửa
adapter byte, cô lập dữ liệu fixture và ánh xạ danh sách target ở ca tổng
hợp, rồi chạy lại đầy đủ. Không sửa dữ liệu P1 hoặc bỏ ca kiểm để vượt lỗi.

### 13.5. Chưa kiểm và bàn giao

**Chưa kiểm:** rà độc lập P2 theo C7/P2.5; chạy wrapper mới trên image/
binary ghim; context/repair/placement/route/antenna/nguồn thực của Probe 2;
RCX/STA/điện/timing/diode/buffer và mọi dự báo P2; tài nguyên/container/
C5/khóa thực; ngân sách toàn T044 trong sổ chung; KLayout/LVS/Magic và
(a)–(e) trên ứng viên. N2 vẫn là giới hạn bbox/lớp/pin access đã ghi, không
được miễn thêm. **Delta diode: không kiểm, đã miễn theo quyết định P2.2.**

Chưa có started nên chưa thể kiểm quan hệ committer time < started thực.
Commit bộ chuẩn bị cục bộ trên `claude/keen-ptolemy-87e1d3`, không push,
không dòng ghi công AI. Chặn rà độc lập còn bật có chủ đích theo yêu cầu;
đây là bàn giao bộ chuẩn bị, không xin/chạy lượt thiết kế trong phiên này.
Không chạm untracked T042 Magic/T043-G có sẵn hoặc file dùng chung.

### 13.6. Đối chiếu hồ sơ cuối phiên chuẩn bị

Lần tạo manifest mới đầu tiên đã chặn đúng hash báo cáo trước Probe 1:
commit `8045a36` từng **thêm header kết quả ở đầu** BAOCAO cùng mục 12,
nên không thể dùng quy tắc nối đuôi từ hash báo cáo trước started. Đã
đối chiếu Git: báo cáo Probe 1 ở `8045a36` và HEAD đầu phiên `250394c`
cùng SHA-256 `3094849a0446560448c7cf56cfbfcec053749b8303c1a0453e98339ebb6545cd`.
Generator P2 chỉ ở lần khởi tạo chấp nhận đúng hash tiền tố **đã ghim này**
cho báo cáo kết quả P1; các lần refresh sau vẫn chỉ nối đuôi từ hash mới.
Không bỏ assert hay thay manifest P1. Regression thêm ca header kết quả
đúng hash qua, sửa header bị chặn; 37 nhóm cũ không bị thay hoặc bỏ.

Tự đối chiếu thêm schema SPEF trong `state_in.json` STA d thực: khóa là
`nom_*`, `min_*`, `max_*`; đã sửa kiểm mới từ dạng nom/min/max ngắn ban
đầu và ràng fixture với chính schema của state thật. Đây là lỗi kiểm
schema phát hiện trước chạy thiết kế, không phải kết quả RCX/STA mới.
Cổng vẫn yêu cầu đúng ba SPEF có dữ liệu ở stage RCX cuối, không nhận
SPEF baseline cùng tag. Các ca cổng điện/collector/STA được chạy lại.

Manifest mới gồm **1.290 file**, giữ đủ **1.269** input kế thừa và các
input P2 bổ sung. Bản rà độc lập chưa đổi; bộ P1 26 file nguồn/hồ sơ kiểm
đầu/cuối giữ nguyên hash, BAOCAO/NOTES chỉ nối thêm so HEAD đầu phiên.
Đã kiểm AST **8 Python**, `bash -n` một runner, `info complete` **3 Tcl**
trên libtcl host và `git diff --check`; không thực thi thân lệnh EDA.


## 14. Probe 2 — E2 chẩn đoán trước đọc số điện, 2026-11-19T08:37:45.261918+00:00

KẾT QUẢ: xác định điểm sập mã cổng mới sau Probe 1; **chưa kết luận điện**.
Probe 2 chính thức vẫn **FAIL do sập cổng**, không được đổi bởi đánh giá sau chạy.
Đã đọc AGENTS, toàn bộ rà đề/quyết định E1–E6, báo cáo lịch sử, prediction P2
và mã audit/collector/report. Hai thư mục runtime và soc-T044-H1-2 chỉ đọc.
Khóa Codex P2 cũ được tiếp quản theo sự cố supervisor đã ghi trong quyết định.

### 14.1. Cơ chế sập và giới hạn kết luận

`audit_electrical_t044_h1.py` so tập khóa `(check, pin)` của hai báo cáo
clock tại mỗi góc/net, rồi `raise ValueError("Clock constrained pin coverage changed")`
ngay khi hai tập khác nhau. Khác độ phủ ở **15/45 cặp góc/net**; vòng lặp
sắp xếp dừng đầu tiên tại `max_ff_n40C_1v95`, `clknet_leaf_459_clk`: thêm
khóa `(slew, _41356_/CLK)` ở báo cáo đo mới. Đây là lỗi xử lý dữ liệu của
cổng điện **mới viết sau Probe 1**: giả định độ phủ tên giống nhau làm sập
trước khi xuất kết quả, không phải chứng cứ thiết kế vi phạm điện.
Không suy từ tên chân vắng trong báo cáo thành chân bị xóa khỏi netlist.
Chưa kiểm nguyên nhân bên trong OpenSTA khiến tập dòng được xuất khác nhau.

Ở E2 chỉ đọc tên cột đầu và nhãn section của các dòng MET/VIOLATED; không
parse/hiển thị actual, limit, slack, slew/cap/setup/hold. Không gọi parser
`tables`, `audit_reports`, collector hay flow trước commit E3. Dưới đây in
**nguyên văn tên chân** của hai tập cùng hiệu đối xứng; gộp các góc có tập
giống hệt, vẫn bao phủ đủ 9 góc × 5 net. JSON E2 lưu riêng đủ 45 cặp.

### 14.2. Hai tập chân và hiệu đối xứng

Net `clknet_leaf_69_clk`; góc: `max_ff_n40C_1v95`, `max_ss_100C_1v60`, `max_tt_025C_1v80`, `min_ff_n40C_1v95`, `min_tt_025C_1v80`, `nom_ff_n40C_1v95`, `nom_ss_100C_1v60`, `nom_tt_025C_1v80`.

```json
{
  "d42_pins": [
    "_40323_/CLK",
    "_40324_/CLK",
    "_41014_/CLK",
    "clkbuf_leaf_69_clk/X",
    "clkload132/A"
  ],
  "measured_pins": [
    "_40323_/CLK",
    "_40324_/CLK",
    "_41014_/CLK",
    "clkbuf_leaf_69_clk/X",
    "clkload132/A"
  ],
  "pin_symmetric_difference": [],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_leaf_69_clk/X"
    ],
    [
      "slew",
      "_40323_/CLK"
    ],
    [
      "slew",
      "_40324_/CLK"
    ],
    [
      "slew",
      "_41014_/CLK"
    ],
    [
      "slew",
      "clkload132/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_leaf_69_clk/X"
    ],
    [
      "slew",
      "_40323_/CLK"
    ],
    [
      "slew",
      "_40324_/CLK"
    ],
    [
      "slew",
      "_41014_/CLK"
    ],
    [
      "slew",
      "clkload132/A"
    ]
  ],
  "check_pin_symmetric_difference": []
}
```

Net `clknet_leaf_459_clk`; góc: `max_ff_n40C_1v95`, `max_ss_100C_1v60`, `max_tt_025C_1v80`, `nom_ff_n40C_1v95`, `nom_ss_100C_1v60`, `nom_tt_025C_1v80`.

```json
{
  "d42_pins": [
    "clkbuf_leaf_459_clk/X",
    "clkload239/A"
  ],
  "measured_pins": [
    "_41356_/CLK",
    "clkbuf_leaf_459_clk/X",
    "clkload239/A"
  ],
  "pin_symmetric_difference": [
    "_41356_/CLK"
  ],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_leaf_459_clk/X"
    ],
    [
      "slew",
      "clkload239/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_leaf_459_clk/X"
    ],
    [
      "slew",
      "_41356_/CLK"
    ],
    [
      "slew",
      "clkload239/A"
    ]
  ],
  "check_pin_symmetric_difference": [
    [
      "slew",
      "_41356_/CLK"
    ]
  ]
}
```

Net `clknet_leaf_461_clk`; góc: `max_ff_n40C_1v95`, `max_ss_100C_1v60`, `max_tt_025C_1v80`.

```json
{
  "d42_pins": [
    "_41370_/CLK",
    "_41378_/CLK",
    "_41383_/CLK",
    "clkbuf_leaf_461_clk/X",
    "clkload241/A"
  ],
  "measured_pins": [
    "_41362_/CLK",
    "clkbuf_leaf_461_clk/X",
    "clkload241/A"
  ],
  "pin_symmetric_difference": [
    "_41362_/CLK",
    "_41370_/CLK",
    "_41378_/CLK",
    "_41383_/CLK"
  ],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_leaf_461_clk/X"
    ],
    [
      "slew",
      "_41370_/CLK"
    ],
    [
      "slew",
      "_41378_/CLK"
    ],
    [
      "slew",
      "_41383_/CLK"
    ],
    [
      "slew",
      "clkload241/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_leaf_461_clk/X"
    ],
    [
      "slew",
      "_41362_/CLK"
    ],
    [
      "slew",
      "clkload241/A"
    ]
  ],
  "check_pin_symmetric_difference": [
    [
      "slew",
      "_41362_/CLK"
    ],
    [
      "slew",
      "_41370_/CLK"
    ],
    [
      "slew",
      "_41378_/CLK"
    ],
    [
      "slew",
      "_41383_/CLK"
    ]
  ]
}
```

Net `clknet_3_4_0_clk`; góc: `max_ff_n40C_1v95`, `max_ss_100C_1v60`, `max_tt_025C_1v80`, `min_ff_n40C_1v95`, `min_ss_100C_1v60`, `min_tt_025C_1v80`, `nom_ff_n40C_1v95`, `nom_ss_100C_1v60`, `nom_tt_025C_1v80`.

```json
{
  "d42_pins": [
    "clkbuf_3_4_0_clk/X",
    "clkbuf_4_8_0_clk/A",
    "clkbuf_4_9_0_clk/A"
  ],
  "measured_pins": [
    "clkbuf_3_4_0_clk/X",
    "clkbuf_4_8_0_clk/A",
    "clkbuf_4_9_0_clk/A"
  ],
  "pin_symmetric_difference": [],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_3_4_0_clk/X"
    ],
    [
      "slew",
      "clkbuf_4_8_0_clk/A"
    ],
    [
      "slew",
      "clkbuf_4_9_0_clk/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_3_4_0_clk/X"
    ],
    [
      "slew",
      "clkbuf_4_8_0_clk/A"
    ],
    [
      "slew",
      "clkbuf_4_9_0_clk/A"
    ]
  ],
  "check_pin_symmetric_difference": []
}
```

Net `clknet_6_33__leaf_clk`; góc: `max_ff_n40C_1v95`, `max_ss_100C_1v60`, `max_tt_025C_1v80`, `min_ff_n40C_1v95`, `min_ss_100C_1v60`, `min_tt_025C_1v80`, `nom_ff_n40C_1v95`, `nom_ss_100C_1v60`, `nom_tt_025C_1v80`.

```json
{
  "d42_pins": [
    "clkbuf_6_33__f_clk/X",
    "clkbuf_leaf_462_clk/A",
    "clkload15/A"
  ],
  "measured_pins": [
    "clkbuf_6_33__f_clk/X",
    "clkbuf_leaf_462_clk/A",
    "clkload15/A"
  ],
  "pin_symmetric_difference": [],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_6_33__f_clk/X"
    ],
    [
      "slew",
      "clkbuf_leaf_462_clk/A"
    ],
    [
      "slew",
      "clkload15/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_6_33__f_clk/X"
    ],
    [
      "slew",
      "clkbuf_leaf_462_clk/A"
    ],
    [
      "slew",
      "clkload15/A"
    ]
  ],
  "check_pin_symmetric_difference": []
}
```

Net `clknet_leaf_459_clk`; góc: `min_ff_n40C_1v95`.

```json
{
  "d42_pins": [
    "_41356_/CLK",
    "clkbuf_leaf_459_clk/X",
    "clkload239/A"
  ],
  "measured_pins": [
    "_41356_/CLK",
    "_41384_/CLK",
    "clkbuf_leaf_459_clk/X",
    "clkload239/A"
  ],
  "pin_symmetric_difference": [
    "_41384_/CLK"
  ],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_leaf_459_clk/X"
    ],
    [
      "slew",
      "_41356_/CLK"
    ],
    [
      "slew",
      "clkload239/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_leaf_459_clk/X"
    ],
    [
      "slew",
      "_41356_/CLK"
    ],
    [
      "slew",
      "_41384_/CLK"
    ],
    [
      "slew",
      "clkload239/A"
    ]
  ],
  "check_pin_symmetric_difference": [
    [
      "slew",
      "_41384_/CLK"
    ]
  ]
}
```

Net `clknet_leaf_461_clk`; góc: `min_ff_n40C_1v95`.

```json
{
  "d42_pins": [
    "_41370_/CLK",
    "_41378_/CLK",
    "clkbuf_leaf_461_clk/X",
    "clkload241/A"
  ],
  "measured_pins": [
    "_41362_/CLK",
    "_41370_/CLK",
    "_41378_/CLK",
    "clkbuf_leaf_461_clk/X",
    "clkload241/A"
  ],
  "pin_symmetric_difference": [
    "_41362_/CLK"
  ],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_leaf_461_clk/X"
    ],
    [
      "slew",
      "_41370_/CLK"
    ],
    [
      "slew",
      "_41378_/CLK"
    ],
    [
      "slew",
      "clkload241/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_leaf_461_clk/X"
    ],
    [
      "slew",
      "_41362_/CLK"
    ],
    [
      "slew",
      "_41370_/CLK"
    ],
    [
      "slew",
      "_41378_/CLK"
    ],
    [
      "slew",
      "clkload241/A"
    ]
  ],
  "check_pin_symmetric_difference": [
    [
      "slew",
      "_41362_/CLK"
    ]
  ]
}
```

Net `clknet_leaf_69_clk`; góc: `min_ss_100C_1v60`.

```json
{
  "d42_pins": [
    "_40323_/CLK",
    "_40324_/CLK",
    "clkbuf_leaf_69_clk/X",
    "clkload132/A"
  ],
  "measured_pins": [
    "_40323_/CLK",
    "_40324_/CLK",
    "clkbuf_leaf_69_clk/X",
    "clkload132/A"
  ],
  "pin_symmetric_difference": [],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_leaf_69_clk/X"
    ],
    [
      "slew",
      "_40323_/CLK"
    ],
    [
      "slew",
      "_40324_/CLK"
    ],
    [
      "slew",
      "clkload132/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_leaf_69_clk/X"
    ],
    [
      "slew",
      "_40323_/CLK"
    ],
    [
      "slew",
      "_40324_/CLK"
    ],
    [
      "slew",
      "clkload132/A"
    ]
  ],
  "check_pin_symmetric_difference": []
}
```

Net `clknet_leaf_459_clk`; góc: `min_ss_100C_1v60`.

```json
{
  "d42_pins": [
    "clkbuf_leaf_459_clk/X",
    "clkload239/A"
  ],
  "measured_pins": [
    "clkbuf_leaf_459_clk/X",
    "clkload239/A"
  ],
  "pin_symmetric_difference": [],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_leaf_459_clk/X"
    ],
    [
      "slew",
      "clkload239/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_leaf_459_clk/X"
    ],
    [
      "slew",
      "clkload239/A"
    ]
  ],
  "check_pin_symmetric_difference": []
}
```

Net `clknet_leaf_461_clk`; góc: `min_ss_100C_1v60`.

```json
{
  "d42_pins": [
    "clkbuf_leaf_461_clk/X",
    "clkload241/A"
  ],
  "measured_pins": [
    "clkbuf_leaf_461_clk/X",
    "clkload241/A"
  ],
  "pin_symmetric_difference": [],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_leaf_461_clk/X"
    ],
    [
      "slew",
      "clkload241/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_leaf_461_clk/X"
    ],
    [
      "slew",
      "clkload241/A"
    ]
  ],
  "check_pin_symmetric_difference": []
}
```

Net `clknet_leaf_459_clk`; góc: `min_tt_025C_1v80`.

```json
{
  "d42_pins": [
    "_41356_/CLK",
    "_41482_/CLK",
    "clkbuf_leaf_459_clk/X",
    "clkload239/A"
  ],
  "measured_pins": [
    "_41356_/CLK",
    "clkbuf_leaf_459_clk/X",
    "clkload239/A"
  ],
  "pin_symmetric_difference": [
    "_41482_/CLK"
  ],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_leaf_459_clk/X"
    ],
    [
      "slew",
      "_41356_/CLK"
    ],
    [
      "slew",
      "_41482_/CLK"
    ],
    [
      "slew",
      "clkload239/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_leaf_459_clk/X"
    ],
    [
      "slew",
      "_41356_/CLK"
    ],
    [
      "slew",
      "clkload239/A"
    ]
  ],
  "check_pin_symmetric_difference": [
    [
      "slew",
      "_41482_/CLK"
    ]
  ]
}
```

Net `clknet_leaf_461_clk`; góc: `min_tt_025C_1v80`.

```json
{
  "d42_pins": [
    "_41370_/CLK",
    "clkbuf_leaf_461_clk/X",
    "clkload241/A"
  ],
  "measured_pins": [
    "_41370_/CLK",
    "clkbuf_leaf_461_clk/X",
    "clkload241/A"
  ],
  "pin_symmetric_difference": [],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_leaf_461_clk/X"
    ],
    [
      "slew",
      "_41370_/CLK"
    ],
    [
      "slew",
      "clkload241/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_leaf_461_clk/X"
    ],
    [
      "slew",
      "_41370_/CLK"
    ],
    [
      "slew",
      "clkload241/A"
    ]
  ],
  "check_pin_symmetric_difference": []
}
```

Net `clknet_leaf_461_clk`; góc: `nom_ff_n40C_1v95`, `nom_ss_100C_1v60`, `nom_tt_025C_1v80`.

```json
{
  "d42_pins": [
    "_41370_/CLK",
    "_41378_/CLK",
    "clkbuf_leaf_461_clk/X",
    "clkload241/A"
  ],
  "measured_pins": [
    "_41362_/CLK",
    "_41370_/CLK",
    "clkbuf_leaf_461_clk/X",
    "clkload241/A"
  ],
  "pin_symmetric_difference": [
    "_41362_/CLK",
    "_41378_/CLK"
  ],
  "d42_check_pin": [
    [
      "cap",
      "clkbuf_leaf_461_clk/X"
    ],
    [
      "slew",
      "_41370_/CLK"
    ],
    [
      "slew",
      "_41378_/CLK"
    ],
    [
      "slew",
      "clkload241/A"
    ]
  ],
  "measured_check_pin": [
    [
      "cap",
      "clkbuf_leaf_461_clk/X"
    ],
    [
      "slew",
      "_41362_/CLK"
    ],
    [
      "slew",
      "_41370_/CLK"
    ],
    [
      "slew",
      "clkload241/A"
    ]
  ],
  "check_pin_symmetric_difference": [
    [
      "slew",
      "_41362_/CLK"
    ],
    [
      "slew",
      "_41378_/CLK"
    ]
  ]
}
```

### 14.3. Đăng ký sửa E3 trước đánh giá

Chỉ thay nhánh sập độ phủ bằng lưu danh sách khóa/chân chênh từng góc/net,
`clock_coverage_changed`, rồi bỏ so số cho cặp góc/net thiếu cùng độ phủ.
Kết quả phần clock khi đổi độ phủ là **“độ phủ thay đổi: không so sánh được từng chân”**,
không tự quy PASS/FAIL. Phần khác của P2.3 vẫn chấm nguyên ngưỡng: setupmin
≥4,0 ns, holdmin ≥0,010 ns, 0 path âm mỗi góc, không chân lỗi mới theo tên
(208 ngoại lệ slew, cap không miễn), actual clock không tăng/limit không đổi
ở cặp đủ độ phủ. Không đổi config, prediction, manifest hoặc dữ liệu nguồn.
Script và mục chẩn đoán này phải commit cục bộ **trước** lần đánh giá đầu tiên;
không push/ghi công AI. Hash commit được ghi ở phần E4 sau commit, không
điền hash tương lai vào chính commit. Chưa chạy đánh giá điện tại mốc này.


## 15. Probe 2 — E4/E5 đánh giá offline sau commit E3, 2026-11-19T08:49:10.990895+00:00

KẾT QUẢ: **Probe 2 chính thức vẫn FAIL do sập cổng điện**; đánh giá sau chạy
xác nhận phần P2.3 ngoài clock **FAIL vì có chân vi phạm mới**. Clock:
**độ phủ thay đổi: không so sánh được từng chân**, không tự gán PASS/FAIL.
Chấm đủ 20 hàng dự báo: **8 ĐÚNG, 10 SAI, 2 CHƯA KIỂM**.
Không chạy lại Probe 2/flow, không Docker/Magic, không sửa hai thư mục đầu vào.
Các đầu ra supervisor và collector dưới đây **được tái tạo thủ công sau chạy**,
không phải đầu ra giám sát gốc hoàn tất. Không mở flow đầy đủ; E6 do Claude quyết định.

### 15.1. Thứ tự E2 → commit E3 → đánh giá E4 đã kiểm

- E2 chỉ trích section/check/tên chân của 90 báo cáo clock (2 phía ×9 góc ×5 net),
  in đủ hai tập và hiệu đối xứng ở mục14; chưa parse/đọc số điện ứng viên.
- Commit chẩn đoán và sửa tối thiểu: `6783aa335845bd80aa36c6b9446f16b0fe14421b`,
  committer `2026-11-19T15:38:16+07:00` = `2026-11-19T08:38:16Z`.
  Chỉ thêm danh sách độ phủ và cờ `clock_coverage_changed`, bỏ sập ở nhánh
  đó; không đổi ngưỡng, config, prediction hay manifest lịch sử.
- Lần gọi đánh giá điện đầu: `2026-11-19T08:41:41.039806+00:00`,
  sau commit E3 **205,039806 giây**. Lần đánh giá cuối sau sửa helper phân
  loại cell trong wrapper: `2026-11-19T08:44:18.199470+00:00`.
  Đây đều là phép tính Python host trên cùng dữ liệu đã lưu, không là lượt
  Probe/STA/RCX mới. Audit source khớp đúng byte của commit E3.
- Lệnh thật: `python3 -B SoC/reports/m6-l2/soc-T044-H1/offline-probe2/evaluate_offline.py`,
  exit **0** (đã xuất kết quả đánh giá, không có nghĩa thiết kế PASS).
  Wrapper cấm tạo process và chỉ cho ghi vào thư mục offline bằng audit hook.

**Cách lấy dữ liệu thiếu state cuối:** `15-openroad-stapostpnr/state_out.json`
và `p2-electrical-audit.json` gốc không được ghi vì exception trong `run()`
xảy ra sau `super().run()`. Đã lấy đúng **54 metric** từ các dòng
`%OL_METRIC_I/F` có tên góc trong chín `sta.log` đã lưu, dùng Decimal;
không dùng giá trị làm tròn của summary, không kế thừa metric STA nền.
SPEF đầu vào STA cuối đủ nom/min/max, trỏ đúng stage14 RCX cuối, có file
và được băm; không nhận SPEF stage01 baseline làm số cuối. Báo cáo
`h1-p2-checks.rpt` đầy đủ được parser kiểm marker/metric/tên pin.
18 tập tên lỗi trong checks.rpt thường và báo cáo đủ chính xác khớp;
18 slack setup/hold khớp chính xác ws.max/min.rpt. Nền STA mới d42
khớp chính xác **54/54 metric** reference T043. Đây là đối chiếu file,
không phải chạy lại công cụ EDA.

### 15.2. Chấm nguyên từng hàng prediction.md Probe 2

Dự báo và cổng chấp nhận được tách rõ: số cải thiện hơn khoảng vẫn có thể
qua cổng, nhưng dự báo khoảng là SAI; không sửa dự báo để khớp kết quả.

| Hàng | Đại lượng đã đăng ký | Kết quả offline và cách chấm | Dự báo |
|---:|---|---|---|
| 1 | DRT/GRT/RCX/STA sau sửa | Báo cáo EDA đủ, nhưng bước STA cuối sập ở cổng Python mới; không có state_out.json cuối. Chấm cả chuỗi là SAI; không quy lỗi này thành lỗi tính STA. | **SAI** |
| 2 | Cell cũ resize/move/flip; phạm vi/clock/wire/guide | Cell cũ/master/location/orient/status: 0 đổi; audit vật lý qua. Wire bảo vệ 101 sau DRT, 105 cuối nên dự báo lịch sử “0 từng loại” SAI; wire=0 đã được nới ở P2.1. | **SAI** |
| 3 | H1 slew max/SS sau RCX cuối | 293 chân, thấp hơn khoảng 315–346; dự báo SAI dù ngưỡng ≤346 qua. | **SAI** |
| 4 | H1 cap max/SS sau RCX cuối | 227 chân, vượt khoảng 207–226 và ngưỡng ≤226. | **SAI** |
| 5 | Toàn chip max/SS nếu nhóm H3 giữ lỗi cũ | 296 slew ngoài 208 ngoại lệ (raw 504); 285 cap. Ngoài khoảng 316–347 / 262–281; có lỗi tên chân mới. | **SAI** |
| 6 | Mỗi góc khác: toàn chip/target sau RCX | Có góc tăng: max/TT slew 10→23, min/SS 174→177, nom/TT 2→10; max/TT cap 283→284. Không đạt cả tổng và tên chân. | **SAI** |
| 7 | Net target gốc được tách chèn đệm | 38/269 net tách: trong khoảng 18–72 (lệch điểm 36 là +2). | **ĐÚNG** |
| 8 | Buffer mới/tổng DB cuối, không inverter | +46 buffer/clkbuf, tổng 9.350: trong khoảng +22..88 / 9.326..9.392; không inverter, không resize cell cũ. | **ĐÚNG** |
| 9 | Diode cuối/tăng do antenna | 2.505 diode cuối, +6 ở vòng antenna 1; trong khoảng 2.499–2.587 / 0–88; không xóa/resize diode cũ. | **ĐÚNG** |
| 10 | Setupmin chín góc sau RCX | 4.585189246956795 ns; trong khoảng 4,0–5,5 và ≥4,0; 0 path setup âm ở cả chín góc. | **ĐÚNG** |
| 11 | Holdmin chín góc sau RCX | 0.030370595786770115 ns; trong khoảng 0,010–0,060 và ≥0,010; 0 path hold âm ở cả chín góc. | **ĐÚNG** |
| 12 | Worst ratio H1 slew/cap, chín góc | Slew 1.85845390955607096 >1,66282; cap 1.350946704284150836853137775 ≤1,43098. Cặp dự báo SAI; có vi phạm ở cell mới. | **SAI** |
| 13 | Worst ratio cap toàn chip | 1.583784767968882625983920881 >1.5837808417997097 đã đăng ký. SAI theo số cố định, dù bằng d42 khi đọc đầy đủ độ chính xác (giải thích bên dưới). | **SAI** |
| 14 | Antenna, routing DRC, disconnected pins | Checker sau vòng antenna xác nhận 0 net/0 pin, routing DRC 0, disconnected 0; số vẫn 0 ở state sau RCX cuối. | **ĐÚNG** |
| 15 | KLayout/LVS/Magic trên ứng viên | Không chạy trên ứng viên Probe 2. | **CHƯA KIỂM** |
| 16 | Net bảo vệ đổi wire tại post-drt | 101 net =5 clock+96 không-clock, đúng cả tập tên so Probe 1; có đủ hash wire trước/sau. | **ĐÚNG** |
| 17 | Net bảo vệ đổi wire cuối sau antenna/filler | 105 net =5 clock+100 không-clock; thêm net10011, net2966, net3448, net3449, không bỏ tên cũ. Khác 101 làm dự báo SAI, riêng số này không gây FAIL P2.1. | **SAI** |
| 18 | Chân vi phạm slew/cap mới qua chín góc | 357 bộ (corner, check, pin), 99 tên chân: 238 slew+119 cap; 214 bộ/74 chân cell cũ và 143 bộ/25 chân cell mới. Cổng không lỗi mới FAIL. | **SAI** |
| 19 | Năm net clock đổi wire ở Probe 1 | **độ phủ thay đổi: không so sánh được từng chân**; 15/45 cặp góc/net khác tập. Danh sách chênh nguyên văn ở mục14/JSON E2. Không gán PASS/FAIL cho phần clock. | **CHƯA KIỂM** |
| 20 | Cell cũ; terms/ports/guide/PDN và cờ gốc | 13 audit vật lý đã lưu đều PASS, gồm restored và final sau filler; cell cũ/cờ gốc/terms/ports/guide/PDN giữ theo audit. Wire được ghi riêng theo P2.1. | **ĐÚNG** |

### 15.3. Điện đã kiểm trên dữ liệu cuối

Slew trong bảng dưới đã loại **đúng 208 tên ngoại lệ**; cap không có ngoại lệ.
H1 dùng toàn bộ hậu duệ target trong audit cuối, không bỏ cell mới hoặc chân
cell cũ đã được nối lại. Đếm lỗi mới theo từng góc/check/tên, không suy từ tổng.

| Góc | Chip slew/cap d42 → cuối | H1 slew/cap d42 → cuối | Setup ns | Hold ns | Lỗi mới slew/cap |
|---|---|---|---:|---:|---|
| max_ff_n40C_1v95 | 0/282 → 0/282 | 0/228 → 0/225 | 14.356429340575245 | 0.030370595786770115 | 0/13 |
| max_ss_100C_1v60 | 351/284 → 296/285 | 350/229 → 293/227 | 4.585189246956795 | 0.6854508266110253 | 75/13 |
| max_tt_025C_1v80 | 10/283 → 23/284 | 10/228 → 23/226 | 11.644491922516645 | 0.20729574199481993 | 16/13 |
| min_ff_n40C_1v95 | 0/114 → 0/101 | 0/85 → 0/72 | 14.766378759923034 | 0.05127609593170974 | 0/11 |
| min_ss_100C_1v60 | 174/118 → 177/103 | 174/89 → 177/74 | 5.551793848453887 | 0.7320073643315752 | 67/11 |
| min_tt_025C_1v80 | 0/116 → 0/103 | 0/87 → 0/74 | 12.096418431523496 | 0.23160740647564243 | 0/11 |
| nom_ff_n40C_1v95 | 0/226 → 0/220 | 0/178 → 0/171 | 14.51653949246597 | 0.04173905783584886 | 0/15 |
| nom_ss_100C_1v60 | 247/229 → 231/225 | 246/181 → 230/176 | 4.912113521639746 | 0.7076281982889464 | 70/16 |
| nom_tt_025C_1v80 | 2/228 → 10/223 | 2/180 → 10/174 | 11.820937452364491 | 0.2230471426244718 | 10/16 |

Cả 18 bộ góc/setup-hold đều **0 path âm**. Setup/hold qua ngưỡng không bù
cho **357 bộ vi phạm mới/99 tên chân**. Ví dụ cap mới trên cell cũ:
`wire3485/X` (`max_ff`, actual `0.20848944783210754`, limit `0.20000000298023224`);
trên cell mới: `fanout57/X` (`max_ff`, actual `0.25424605607986450`, cùng limit).
Danh sách đủ nằm trong `offline-probe2/electrical-audit.json`.

**Giới hạn phần clock:** 15 cặp góc/net lệch độ phủ được bỏ so số ở nhánh
đó và giữ nguyên danh sách chênh. 30 cặp còn đủ độ phủ cho 105 bộ so sánh;
56 bộ có actual tăng hoặc limit đổi được giữ như quan sát phụ trong JSON.
Không dùng tập con này để chấm toàn bộ năm net PASS/FAIL. Kết luận phần
clock theo E4 vẫn là **“độ phủ thay đổi: không so sánh được từng chân”**.
Không điền 0 cho các chân vắng, không giả rằng bỏ `-violators` đã bảo đảm
report xuất tất cả chân; nguyên nhân sâu bên OpenSTA chưa kiểm trong phiên này.

**Chú ý độ chính xác của hàng cap ratio:** con số đã đăng ký cố định là
`1.5837808417997097`; ratio đủ chính xác của **cả d42 và ứng viên** là
`1.583784767968882625983920881`, tại
`g_tensor_sram.u_tensor_ram.g_bank[7].u_macro/dout0[7]`.
Hàng13 SAI so với số cố định đã đăng ký; điều này **không chứng minh ratio cap
xấu hơn d42**. Giữ nguyên số/nguỡng, không nới tolerance hay làm tròn để cho qua.
Ngay cả bỏ qua nhận xét độ chính xác này, cổng không lỗi mới và H1 cap
max/SS 227>226 vẫn không đạt; slew ratio H1 cũng vượt ngưỡng.

### 15.4. Vật lý đã kiểm từ snapshot/audit đã lưu

- 13 audit `locked/init/before-repair/repair/placement/pre-drt/post-drt`,
  `antenna-before-1/antenna-pre-drt-1/antenna-1/antenna-final/restored/final`
  đều có `passed=true`, không lỗi. Đối chiếu trực tiếp d42 và snapshot cuối:
  **0 cell cũ** đổi master/location/orient/status, không xóa cell cũ.
  Các cổng terms/ports/guide/PDN/cờ/nguồn/neo giữ theo audit đã lưu;
  không tái nạp ODB hay chứng minh lại pin access từng shape/lớp.
- Một init, một repair điện; **38 target tách**, **46 buffer** có seed.
  Delta buffer tối đa |X|=**8,470 µm**, |Y|=**22,290 µm**, đều ≤225.
  DRT chính hoàn tất; sau DRT có **2 net antenna**, đã chạy **một vòng**
  antenna và DRT bổ sung trong lượt gốc; cuối **0 net/0 pin**.
- Diode 2.499→**2.505**; sáu tên `ANTENNA_2500`…`ANTENNA_2505` có vị trí
  cuối/master/round trong từng audit. **Delta diode: không kiểm, đã miễn
  theo quyết định P2.2/B3**; không trình bày như đã đo delta đạt.
- Wire bảo vệ sau DRT chính **101=5 clock+96 không-clock**, trùng cả tập
  tên Probe1. Sau vòng antenna và đến filler/RCX cuối: **105=5+100**;
  thêm `net10011`, `net2966`, `net3448`, `net3449`, không mất tên cũ.
  Các file chọn lọc giữ đủ tên/cờ/hash từng mốc. Tập 221 T043 có **7**
  net đổi wire tại các mốc sau DRT, không đổi thành 0.
- Checker sau antenna xác nhận antenna0/0, routing DRC0, disconnected0;
  đối chiếu state checker riêng và state vào STA sau RCX. WireLength
  đã được gọi nhưng log nói bỏ kiểm ngưỡng vì threshold không đặt;
  không gọi đây là đã vượt qua một ngưỡng độ dài dây.

### 15.5. Sự cố supervisor và đầu ra tái tạo thủ công

Cổng điện **sập do lỗi trong mã cổng mới viết sau Probe1** tại ValueError
độ phủ; đây là lỗi mã audit, độc lập với các vi phạm điện mới hiện đã đo được.
**Đánh giá này là sau chạy**, giữ nguyên trạng thái chính thức **FAIL do sập cổng**.
Không hồi tố kết quả offline thành lượt Probe2 hoàn tất thành công.

**Khoảng hở giám sát 18:02–18:20 UTC**: supervisor/Codex gốc mất vì hạn mức;
`memory.jsonl` kết thúc `2026-11-18T18:02:49.182979+00:00`, watcher tạm bắt đầu
`2026-11-18T18:20:36Z`. Không có bằng chứng C5 trong khoảng hở.
Giữ nguyên cách ghi 18:02–18:20 trong giao thức, đồng thời ghi mốc file
chính xác để người rà không hiểu là giám sát liên tục. Dữ liệu started/watcher
thuộc **2026-11-18 UTC**; tiêu đề giao thức được Claude viết ngày19.

| Đầu ra | Tái tạo thủ công và giới hạn chứng cứ |
|---|---|
| `finished` | `18:43:31 UTC` theo quyết định Claude; thiếu finished.txt gốc, chưa xác nhận độc lập chính xác giây thoát. |
| `container_shutdown_confirmed` | Tái tạo `true` từ event `container_not_running` của watcher đã lưu lúc `18:43:33 UTC`; không gọi Docker hiện tại, chưa kiểm đã remove/OOMKilled. |
| Exit flow gốc | `1` theo quyết định và traceback; thiếu exit.txt gốc, không giả là mã vừa thu được từ supervisor. |
| `collector` / collection | Tái tạo thủ công bằng bộ đánh giá Python host sau commit E3; không chạy collector gốc vì nó yêu cầu đầu ra supervisor đã mất và ghi vào thư mục đầu vào chỉ đọc. |

Có **1172 mẫu** ở hai đoạn được lưu: RAM khả dụng thấp nhất
**17844412416 byte**, swap dùng cao nhất **319098880 byte**;
C5 không kích hoạt **trong những mẫu này**. C5 trong khoảng hở, kernel/OOM
sau chạy, trạng thái remove/container hiện tại và thực thi khóa trong
khoảng supervisor mất: **CHƯA KIỂM**, không suy thành PASS.

Các bản tái tạo được ghi rõ nguồn trong `supervisor-reconstructed.json`,
`collection-reconstructed.json`, `metrics-reconstructed.json` ở thư mục
`offline-probe2/`. Không tạo finished/exit/collection giả vào thư mục lượt gốc.
Manifest/input snapshot trước chạy giữ nguyên; không refresh sau started.

### 15.6. Kiểm chứng, lỗi phiên đánh giá và phần chưa kiểm

**Đã kiểm:** Python AST; audit source đúng commit E3, vòng timing ngưỡng
khớp AST trước sửa; 54 metric nền, 54 metric cuối từ log; 18 tập tên report
đối chiếu và 18 slack chính xác; đủ 20 hàng dự báo; danh sách độ phủ E2
khớp 15 cặp audit sau sửa; 357 bộ lỗi mới và nguồn cũ/mới theo map pin đầy đủ.
Hai thư mục chỉ đọc có **1.024 file** giữ nguyên số lượng/size/mtime-ns;
**844 file <1 MB** giữ nguyên SHA-256; **160 input tiêu thụ** được băm lại
khớp sau đánh giá, gồm các log/SPEF/snapshot đã dùng. File lớn còn lại
không băm toàn bộ từ đầu, chỉ kiểm size/mtime; không nói đã băm mọi ODB.
Kết quả kiểm ở `verification.json`.

Lỗi helper trong lượt đánh giá đầu: so tên instance trích từ pin đã chuẩn
hóa với khóa snapshot còn escape `\` làm nhầm chân macro là cell mới
(618 bộ). Đã sửa wrapper offline dùng map tên chân đầy đủ đã chuẩn hóa
của snapshot d42, chạy lại tính
offline; đúng là **143 bộ trên cell mới**, khớp audit chuẩn. Kết quả audit
chuẩn 357 bộ/99 tên chân không đổi; không sửa script audit sau commit E3
hoặc dữ liệu nguồn để xử lý lỗi helper. Một lệnh đọc glob checker `*log`
không khớp file (checker không có log riêng), đã dùng state_out thật;
không nhận lệnh đọc lỗi là kiểm PASS.

**Chưa kiểm:** so sánh từng chân clock đầy đủ vì độ phủ khác; nguyên nhân
sâu của cách chọn dòng report OpenSTA; KLayout/LVS/Magic trên ứng viên;
hold-path chi tiết qua target/input/reset/macro sau sửa; pin access từng
shape/lớp (N2); C5/kernel/OOM/cleanup trong phần thiếu giám sát; trạng thái
container hiện tại, ngân sách chung T044 và (a)–(e) đầy đủ trên H1. Không
chạy thêm EDA để lấp các khoảng thiếu. H1 đã tiêu **2/2 probe** theo hai
started lịch sử, không cấp Probe3; phiên này **0 probe mới, 0 full**.
Bước tiếp theo do **Claude quyết định theo E6**, không tự mở flow đầy đủ.

Báo cáo/NOTES chỉ nối thêm. Chỉ commit bản sửa cổng đã giao và bằng chứng
chọn lọc offline; không commit runtime, thư mục lượt gốc chỉ đọc, ODB hay
log thô >1 MB; không push, thông điệp không dòng ghi công AI.
