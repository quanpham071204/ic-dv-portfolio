# T041 — xếp macro thành vòng quanh logic

KẾT QUẢ: FAIL về độ sạch vật lý; đã hoàn tất phép thử và thu signoff.
Codex (`cx/gpt-6.1-sol`) nhận lại từ Gemini theo yêu cầu Quân: 9router trả
403/404 cho mọi tài khoản Antigravity. Claude duyệt cuối.
Lượt đầu FAIL GRT-0118; sửa lần 1 nới khe, T041b chạy hết flow, exit 2.
T041b: antenna 137 net/148 pin; routing DRC 0; slew 1514, cap 619.
Timing đủ 9 góc: setup +6,1434 ns, hold +0,083875 ns, 0 vi phạm.
KLayout DRC 0 (249 luật), LVS khớp duy nhất, không OOM.
Nhánh `claude/keen-ptolemy-87e1d3`; bằng chứng ở `SoC/reports/m6-l2/soc-T041/`.

## So với lượt 08

Các số T041b dưới đây lấy từ state cuối, sau detailed routing, STA RCX,
KLayout DRC và LVS; collector kiểm bằng chứng hoàn tất trước khi thu. Lượt T041 đầu không tới signoff nên không có các số
trong bảng; không dùng số trước routing để thay thế.

| Mục | Lượt 08 | T041b | Nhận xét |
|---|---:|---:|---|
| Khuôn µm | 3300 × 3100 | 3300 × 3240 | diện tích tăng 4,52% |
| Antenna net / pin | 174 / 184 | 137 / 148 | net giảm 21,26%; vẫn lỗi |
| Diode | 2125 | 2431 | tăng 14,40% |
| Max slew, góc max_ss | 1336 | 1514 | tăng 13,32% |
| Max cap, mọi góc (max_ss) | 556 | 619 | tăng 11,33% |
| Tổng chiều dài dây µm | 2482809 | 2709981 | tăng 9,15% |
| Dây dài nhất µm | 3065,89 | 3114,58 | không rút ngắn |
| Hold xấu nhất ns | +0,024369 | +0,083875 | cả 9 góc không vi phạm |
| Setup xấu nhất ns | +7,116054 | +6,143434 | cả 9 góc không vi phạm |
| Routing DRC | 0 | 0 | đã xong detailed routing |
| KLayout DRC | 0 | 0 | 249 luật, XML 0 item, công cụ xong |
| LVS | khớp | khớp duy nhất, 0 khác biệt | Netgen hoàn tất |
| Magic DRC | tắt | tắt | giữ đúng cấu hình nền |

## Các lượt đã chạy và cách tái lập

Cùng image OpenLane 2.3.10 digest
`sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`,
PDK sky130A `0fe599b`, `NNA_PDK_ROOT=$HOME/m6-pdk`, `NNA_CTS_OVERLAY=0`,
runner `openlane/run_nna.sh`, bốn jobs như nền. Chỉ `DIE_AREA` và
`MACROS.*.instances` khác cấu hình lượt 08. Bản nền và
`soc-08/input-config.json` trùng byte/SHA-256.

| Tag đã dùng một lần | Config | Bắt đầu UTC 15/11 | Kết thúc UTC | Exit |
|---|---|---|---|---:|
| `probe-T041` | `config-T041.json` | 08:51:07 | 08:52:37 | 0 |
| `soc-25mhz-T041` | `config-T041.json` | 08:52:37 | 09:06:07 | 2, GRT-0118 |
| `probe-T041b` | `config-T041b.json` | 09:10:06 | 09:11:36 | 0 |
| `soc-25mhz-T041b` | `config-T041b.json` | 09:11:36 | 10:07:06 | 2, deferred antenna/slew/cap |

Đã chờ T040 kết thúc (08:50:58 UTC, exit 2) trước probe đầu; không chạy
chồng hoặc dừng container T040. Supervisor kiểm container, từ chối tag
đã có, lưu started/finished/exit và log kernel trước/sau. Không dùng lại
bốn tag trên. Để tái lập, dùng tag mới, chạy probe `--to
OpenROAD.GeneratePDN`, sau probe qua mới chạy full với tag mới khác.
Lệnh cụ thể ở `SoC/openlane/soc/README.md`; supervisor dùng thực tế được
lưu trong bộ báo cáo. Cấu hình lỗi đầu vẫn giữ nguyên để tái lập.

## Floorplan và kết quả dự đoán

- Bản đầu: 3100 × 2940 µm, khe nhỏ nhất 40,02 µm. Bốn macro mỗi phía;
  CPU bank 0–3 dưới, 4–7 trái; tensor bank 0–3 trên, 4–7 phải.
  Vùng giữa 1486,26 × 1868,26 µm.
- Bản b: 3300 × 3240 µm, khe x 97,06 µm, khe y 100,26 µm; vùng giữa
  1657,38 × 2167,46 µm. Giữ hướng và bố trí bank, chỉ nới khoảng cách.
- LEF thật: 683,10 × 416,54 µm, `SYMMETRY X Y R90`. Dữ liệu/địa chỉ/wmask
  port0 ở cạnh dưới, clk0/csb0 ở cạnh trái. Góc dưới trái S, dưới phải FS,
  trên trái FN, trên phải N đưa cả hai cạnh về phía tâm; không quay 90°.
- Dự đoán có timestamp trước từng lượt trong `EXPERIMENTS.md`. Bản đầu
  kỳ vọng dây <2,30 m, antenna <150, diode/slew/cap thấp hơn 08; bản b
  giữ kỳ vọng thấp hơn 08 nhưng không bỏ dự đoán ban đầu. Diode/slew/cap
  và chiều dài dây đã đi ngược dự đoán; antenna 137 <150 và <174 đúng.
- Sau detailed placement bản b, 22.558 cell logic có khoảng phân vị 5–95%
  theo x = 1096,64–1933,38 µm, y = 1131,52–1923,04 µm. Đây là phân vị từng
  trục, không khẳng định 90% cell nằm trong hình chữ nhật giao hai khoảng.
- GRT bản b overflow 0, hoàn tất 32,975 s. Sửa antenna lần đầu thấy 993 lỗi,
  thêm 2106 diode; các vòng tiếp theo 115/21/2/2/1/1/1, tổng 2431 diode.
  Số 1 là bộ đếm nội bộ của vòng sửa cuối. Sau global-route lại và kiểm
  cuối composite, state thực tế là 114 net/127 pin; sau detailed routing
  là 137 net/148 pin. Phải phân biệt ba thời điểm, không dùng 1 làm kết quả
  sau GRT. Khoảng cách giữa ước lượng GRT và dây thật vẫn tồn tại.
- Dây dài nhất không giảm; số timing repair buffer tăng 7982→8528.
  Chưa truy từng net để gán nguyên nhân chiều dài dây tăng; không kết luận
  rằng antenna giảm do dây ngắn hơn khi chính phép đo tổng/max không giảm.
- Phân loại max_ss: macro 506→474 chân, diode 505→521, cell khác 324→518,
  port 1→1. Macro addr0/wmask0 giữ 144+64=208 chân lỗi. Clock-root vẫn
  tệ nhất: 2,927→2,812 ns so giới hạn 0,75 ns. Không quy lỗi còn lại hoàn
  toàn cho macro hoặc diode; xem `slew-analysis.json`.

## Lỗi gặp và cách xử lý

- Bàn nhóm thật ở `/mnt/d/Hoc/261/AI/_nhom`, không nằm trong repo `AI/`;
  đã đọc README/TASKS/LOCK trước sửa và ghi chuyển người làm/khóa T041.
- Docker và ghi bàn nhóm bị sandbox chặn: dùng quyền thực thi đúng phạm vi
  đã giao, không đổi thiết lập quyền hay khởi chạy bản sao OpenLane.
- Probe đầu qua PDN nhưng full dừng ở GRT-0118 sau 50 vòng và extra
  iterations; GRT mất 7m48s, RAM cao nhất 699 MiB, không OOM. Khe 40 µm
  giữa các cạnh dữ liệu đối diện là nghi phạm, chưa chứng minh vị trí nghẽn
  bằng heatmap. Nới khe khoảng 97–100 µm thì GRT qua, giữ nguyên density,
  GRT adjustment/margin, PDN và mọi bộ kiểm; không bật allow-congestion.
- Log GRT antenna thật nằm dưới composite
  `38-openroad-repairantennas/1-diodeinsertion/diodeinsertion.log`; đã đối
  chiếu run thật và sửa collector trước thu báo cáo. Không sửa flow đang chạy.
- Đọc `route__wirelength__max` ở state trước STA gặp KeyError: metric đó
  chưa được sinh ở bước ấy. Đọc đúng state STA/RCX sau khi bước hoàn tất,
  không thay metric thiếu bằng 0.

## Đã kiểm và chưa kiểm

- Checker `check_t041.py`: qua cả hai JSON và DEF thật sau probe/placement.
  Kiểm 16 tên instance, đúng lưới x 0,46/y 2,72 µm, trong khuôn, không
  chồng, cách >=40 µm, hai cạnh port0 về tâm; so JSON giới hạn phạm vi đổi.
  Decimal tránh sai số float. Thử năm cấu hình lỗi tạm (lệch lưới, chồng,
  ngoài khuôn, đổi clock, quay port0 ra ngoài): đều bị từ chối.
- Hai probe exit 0, log xác nhận VPWR/VGND nối thông; hai grid-error report
  của mỗi probe đều rỗng. Bản trích 16 macro trong DEF và SHA nguồn được
  giữ để kiểm lại mà không cần commit run thô.
- Python compile checker/collector/supervisor: qua. Kiểm whitespace source/
  tài liệu staged (`git diff --cached --check -- AI SoC/openlane/soc`) qua.
  Kiểm toàn bộ staged trả 2 vì khoảng trắng cuối dòng/EOF trong bản sao
  báo cáo gốc của công cụ (3680 dòng padding, 1 blank EOF); giữ nguyên các
  bản sao để đối chiếu với dữ liệu run, không sửa log vật lý vì định dạng.
  Collector đã chạy trên bộ T040 hoàn tất ra `/tmp`, đủ chín góc, phân biệt
  thu báo cáo với vật lý sạch; không dùng kết quả đó làm số T041.
- T041b routing DRC 0; DEF sau routing vẫn khớp 16 macro và được trích
  làm bản kiểm gọn. STA chín góc hoàn tất, có checks.rpt từng góc.
- L54 đã kiểm: KLayout log có Writing report database và Total elapsed
  1377,770 s; state_out tồn tại; XML ghi 10:00:14 UTC sau lúc bước bắt đầu,
  249 rule/0 item, tổng JSON cũng 0. Netgen log có LVS Done, report
  Final result: Circuits match uniquely, metric 0 khác biệt. Có runtime,
  process stats và artifact-times; dmesg trước/sau không xoay log, không OOM.
- Supervisor lưu exit 2 và finished 10:07:06 UTC. manufacturability.rpt:
  antenna FAIL 137 net/148 pin, DRC/LVS PASS. Console cuối nêu deferred
  antenna/slew/cap; không nhầm exit 2 này với lỗi GRT của lượt đầu.
- Collector thực tế T041b exit 0 (thu đủ bằng chứng), summary ghi
  physical_clean=false; mã thu báo cáo không phải mã pass layout.
- Magic DRC tắt; KLayout dùng cùng deck/rule exclusions SRAM như baseline.
  Thư viện macro chỉ có TT dùng lại cho góc ss/ff, giới hạn như lượt 08.
- Codex tự kiểm do nhận cả thực hiện từ Gemini; chưa có rà soát độc lập
  bởi AI khác. Ý kiến tự kiểm ở `AI/T041-RASOAT.md`, Claude duyệt cuối.
- Không chạy lại mô phỏng/formal/UVM vì không đổi RTL/firmware.
- T040 đã được phiên phụ trách commit riêng `416913e` trong lúc T041 chờ.
  Phần T041 commit riêng trên nhánh đã giao; không có runs/ hay dòng ghi
  công AI, không push. Không thay cấu hình mặc định lượt 08.
- Chưa chứng minh vị trí nghẽn bản đầu bằng heatmap, chưa truy hết net để
  phân bổ chiều dài dây tăng theo nhóm CPU/tensor; không suy rộng thất bại
  của hai floorplan đã thử thành kết luận mọi bố trí vòng đều thất bại.

## Phạm vi Git

`git status --short` đầu phiên và sau thực hiện (trước commit) đã lưu tại
[git-status-before.txt](../SoC/reports/m6-l2/soc-T041/git-status-before.txt) và
[git-status-after-work-before-commit.txt](../SoC/reports/m6-l2/soc-T041/git-status-after-work-before-commit.txt).
Đầu phiên chỉ có phần T040 dở; T040 được commit riêng trong khi T041 chạy.
Sau thực hiện chỉ còn file T041 và các đoạn T041 nối thêm vào NOTES,
EXPERIMENTS, README. Các tag đã dùng được ghi trong provenance.json.
