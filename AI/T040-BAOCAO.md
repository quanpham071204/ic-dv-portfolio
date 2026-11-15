# T040 — sửa antenna sau detailed routing

KẾT QUẢ: PASS tiêu chí kỹ thuật T040; chưa có rà soát Gemini, chờ Claude duyệt.
Antenna bước mới: 174 → 2 → 0; diode 2.125 → 2.435 → 2.437; routing DRC 0.
Nhánh: `claude/keen-ptolemy-87e1d3`. Không sửa RTL hoặc runner NNA.
Lượt chính: `soc-25mhz-T040`, 2026-11-15 07:53:16–08:50:58 UTC (57 phút 43 giây).
PDK: `$HOME/m6-pdk`; `NNA_CTS_OVERLAY=0`; cùng image digest như đề.
Flow exit **2** vì slew/cap; collector tiêu chí T040 exit **0**.
KLayout DRC 0, LVS khớp duy nhất, timing đủ 9 góc dương, không OOM mới.

## Đã làm

- Tra mã OpenLane **trong image đã ghim**, Tcl thực tế của OpenROAD qua
  `info body`/`help`; C++ đọc từ upstream đúng commit mà binary báo
  `edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6` (không giả là C++ có trong image).
- Thêm flow `SoCT040`, bước `RepairAntennasPostDRT`, Tcl và runner riêng trong
  `SoC/openlane/soc/`. Thêm bước ngay sau DetailedRouting của Classic bằng
  `Substitutions`, không bỏ các bước signoff.
- Cấu hình nền bằng đúng `soc-08/input-config.json`; chỉ thêm `meta.flow`,
  `POST_DRT_ANTENNA_ROUNDS=4`, `POST_DRT_ANTENNA_MARGIN=0`.
- Mỗi vòng dùng dây thật kiểm antenna → repair một lần → detailed route →
  kiểm lại. Chặn tối đa bốn vòng; không tăng margin GRT hay sửa floorplan.

## Nguồn tra

Image cố định:
`ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`.

Gốc package trong image:
`/nix/store/ss2cw3sxbrwwx9jl0rrppbw4kgcmgi2n-python3-3.11.9-env/lib/python3.11/site-packages/openlane/`.
Đích thực của package:
`/nix/store/2wavfqsjdbva1zmfimvjr9vbqp1n8g2p-python3.11-openlane-2.3.10/lib/python3.11/site-packages/openlane/`.

- `flows/classic.py`: DetailedRouting → RemoveRoutingObstructions →
  CheckAntennas, các bước RCX/STA/DRC/LVS phía sau.
- `flows/sequential.py:155`: `Substitutions` có tiền tố `+` để chèn bước sau.
- `steps/openroad.py:1559`: RepairAntennas có sẵn là composite GRT; không
  dùng nguyên xi sau DRT vì Tcl của nó gọi `global_route` trước khi sửa.
- `scripts/openroad/antenna_repair.tcl`: GRT → repair → DPL → GRT.
- `scripts/openroad/drt.tcl`: tham số gọi detailed router mặc định.
- Binary `/nix/store/zzypcxbrgw1qink1l7fwgwpbk7fvdwpg-openroad/bin/openroad`:
  `info body repair_antennas` kiểm `have_routes || have_detailed_routes`;
  `detailed_route` không nhận `-incremental`.
- Upstream đúng commit, `src/grt/src/GlobalRouter.cpp:341–420` và
  `RepairAntennas.cpp:79–109,469–540`: nhận biết detailed wires, giữ vị trí
  các instance cũ khi legalize diode, cập nhật routing/guide cho net đổi.
  Không có C++ source cài trong image được tìm thấy; xem trích đoạn và URL
  chính xác ở `SoC/reports/m6-l2/soc-T040/image-source-excerpts.txt`.

## Lỗi đã gặp và cách xử lý

- Docker socket bị sandbox chặn: xin quyền thực thi Docker, truy cập được
  image sẵn có; không tải image mới.
- Image không có `sed`: chép package ra `/tmp/t040-source` để đọc bằng
  công cụ host. Không thay package trong image.
- `from openlane.flows import Classic` gây ImportError; import từ
  `openlane.flows.classic` rồi kiểm `--help` thành công trong đúng image.
- Lệnh `nohup ... &` thoát trước khi supervisor khởi chạy trong môi trường
  tool: xác minh chưa có `started.txt`, chưa tạo tag; chuyển supervisor
  sang phiên thực thi dài có session. Lượt chính thực tế bắt đầu 07:53:16,
  không dùng lại tag. Supervisor lưu exit ngay sau Docker, trước thu báo cáo.
- Probe phát hiện metric `antenna_diodes_count` của GRT chỉ tính diode
  mới trong process (385), còn total DB là 2.864; thêm xuất tổng diode
  bằng `utl::metric` sau sửa, trước khi lượt chính tới bước post-DRT.
  Đối chiếu thêm metric phân loại cell từ DB; không dùng nhầm 385 làm tổng.
- Quota 9router: API dashboard trả 401; chưa đọc được quota. Không đoán số.
- Gemini rà sơ bộ qua 9router treo hơn 10 phút, không có lệnh `exec`, chỉ
  reconnect; dừng đúng PID, mã 143. Lặp lại với đề ngắn hơn, lần hai
  cũng hơn 10 phút không có lệnh, chỉ reconnect; dừng đúng PID, mã 143.
  Chưa có rà soát Gemini; nhật ký ở `AI/T040-RASOAT.md`.

## Đã kiểm và chưa kiểm

- `bash -n` runner, Python compile, import/CLI trong image: qua.
- Kiểm thành phần flow bằng import trong image: đúng một bước chèn sau
  DRT, các step ID còn lại bằng toàn bộ Classic; outputs ODB/DEF/SDC/NL/PNL.
- Collector ban đầu viết sai hậu tố duplicate step `checkantennas1`;
  đối chiếu flow và thư mục thật là `checkantennas-1`, đã sửa trước khi thu.
- Probe `soc-T040-probe1` chỉ chạy bước mới trên ODB detailed-routing của
  08L, không phải lượt signoff chính: exit 0; antenna 186 → 4 → 1 → 1 → 1;
  diode 2.479 → 2.864 (+385); mỗi vòng routing DRC 0.
- Custom step lượt chính đã xong, state_out có antenna 0/0 và routing DRC 0.
  Tổng diode 2.437 được đối chiếu bằng metric và phân loại cell trong DB.
- `utl::metric` xuất số dạng chuỗi: collector dùng `int()` cho metric này,
  đối chiếu với class count dạng số; phép so trực tiếp ban đầu thất bại.
- STA sau RCX đã xong đủ 9 góc: setup xấu nhất +7,0180 ns, hold
  +0,0244467 ns; 0 setup/hold violation. Slew 1.351, cap 560 (08: 1.336/556).
- KLayout DRC: 249 nhóm rule, 0 item trong cả JSON/XML. Log có
  `Writing report database` và `Total elapsed: 1222.590s`; XML 39.027 byte,
  ghi 08:45:02 UTC, sau khi bước bắt đầu; `state_out` ghi 08:45:04.
- LVS: `Final result: Circuits match uniquely.`, log kết thúc `LVS Done.`;
  báo cáo 344.380 byte ghi 08:50:58 UTC; 0 khác biệt.
- Log flow kết thúc với deferred errors chỉ max slew/max cap, mã gốc 2
  được supervisor lưu. `manufacturability.rpt`: antenna/DRC/LVS passed.
- `dmesg` trước/sau có chuỗi lịch sử liên tục, không OOM/kill mới;
  collector kiểm lại điều này cùng mtime và các report cần có.
- Magic DRC tắt như cấu hình 08; KLayout deck vẫn loại năm rule bên trong
  SRAM như trước. Macro timing chỉ có thư viện TT được dùng lại ở ss/ff.
- Chưa chạy lại mô phỏng/formal/UVM: không đổi RTL/firmware.
- `git diff --cached --check` trên mã/tài liệu T040 qua. Bản log thô
  của OpenLane/STA có trailing whitespace, nên kiểm toàn bộ evidence báo
  lỗi định dạng; giữ nguyên log để bảo toàn bằng chứng, không sửa số liệu.
- Cây Git trước làm sạch. Trong lúc chạy có thay đổi T041 từ phiên khác;
  commit T040 chỉ chọn phần việc này. Không push. Chưa có rà soát Gemini.
- Collector chạy trên kết quả thật trả 0; hai ca thiếu bằng chứng đều bị
  từ chối: thiếu một góc STA và báo cáo KLayout rỗng (`negative-checks.txt`).

## So sánh trước/sau (kết quả cuối)

Slew/cap và slack so **post-RCX của lượt 08** với **post-RCX T040**.
Không lấy metric STA truyền từ bước cũ trong `pre-repair-metrics.json`
làm số STA sau detailed route. Antenna và diode có thêm đo trực tiếp
trước/sau trong cùng bước T040.

| Mục | Trước (08) | Sau (T040) |
|---|---:|---:|
| Antenna net | 174 | 0 |
| Antenna pin | 184 | 0 |
| Diode tổng | 2125 | 2437 |
| Max slew (góc xấu nhất) | 1336 | 1351 |
| Max cap (góc xấu nhất) | 556 | 560 |
| Routing DRC | 0 | 0 |
| KLayout DRC | 0 | 0 |
| LVS | khớp duy nhất | khớp duy nhất |
| Setup xấu nhất (ns) | 7.1160537 | 7.0180024 |
| Hold xấu nhất (ns) | 0.0243692 | 0.0244467 |

| Góc T040 | Hold (ns) | Setup (ns) |
|---|---:|---:|
| nom_tt_025C_1v80 | 0.1812697 | 12.8580528 |
| nom_ss_100C_1v60 | 0.5566201 | 7.3717781 |
| nom_ff_n40C_1v95 | 0.0381497 | 15.0551345 |
| min_tt_025C_1v80 | 0.2058553 | 13.1984916 |
| min_ss_100C_1v60 | 0.6028938 | 7.8466338 |
| min_ff_n40C_1v95 | 0.0520741 | 15.3699315 |
| max_tt_025C_1v80 | 0.1777640 | 12.5362124 |
| max_ss_100C_1v60 | 0.5383951 | 7.0180024 |
| max_ff_n40C_1v95 | 0.0244467 | 14.7500292 |

## Lệnh tái lập và bằng chứng bàn giao

Từ thư mục gốc repo, dùng **tag mới**:

```bash
NNA_PDK_ROOT=$HOME/m6-pdk NNA_CTS_OVERLAY=0 \
  bash SoC/openlane/soc/run_t040.sh --run-tag TAG_MOI
```

Lượt đã chạy dùng `soc-25mhz-T040`, không dùng lại. Supervisor chính xác
được lưu ở `SoC/reports/m6-l2/soc-T040/supervisor-used.py`; nó lưu exit gốc
và dmesg trước/sau ngay tại máy. Thu kết quả đã chạy bằng:

```bash
python3 SoC/openlane/soc/collect_t040.py \
  SoC/openlane/soc/runs/soc-25mhz-T040 SoC/reports/m6-l2/soc-T040
```

`summary.json`, `metrics.json`, chín `sta/*/checks.rpt`, log sửa antenna,
KLayout XML/JSON/log, LVS report/log, `artifact-times.json`, process stats,
console, exit và dmesg đều nằm trong thư mục chọn lọc đó. Raw `runs/`
không commit. SHA-256 nguồn chạy được ghi trước khi bước mới bắt đầu.

Bài học để Claude ghi sổ: repair cần đo lại từ detailed wires sau mỗi vòng;
metric "diode count" có thể chỉ đếm diode thêm trong process; số 0 chỉ có
nghĩa khi có log kết thúc và report đủ. Diode chữa antenna nhưng không
chữa slew/cap: T040 chưa đóng toàn bộ M6 Level 2. Probe 08L còn một net
sau bốn vòng, nên kết quả sạch của cấu hình 08 không chứng minh mọi
floorplan đều sẽ sạch bằng cùng giới hạn vòng.
