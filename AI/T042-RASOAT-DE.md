# T042 — rà soát đề bản 1, Codex B (2026-11-15)

KẾT QUẢ: cần sửa cách diễn đạt/phạm vi xử lý ở bốn điểm R1–R4 bên dưới.
Không tìm thấy tên biến giả trong bảng bản 1; số nền T040/T041b khớp nguồn.
Bản 1 có đủ nội dung của chín điều yêu cầu, nhưng điều 4 và 7 cần làm rõ.
Đã viết `AI/T042-DE.md` bản 2; chờ Claude duyệt, chưa thực hiện T042.
Không chạy flow OpenLane, không chạy OpenROAD, không commit.
Chỉ sửa đề và file rà soát này; không ghi NOTES/TASKS/LOCK theo phạm vi Quân giao.

## Bản được rà và phạm vi bằng chứng

Mọi số dòng “bản 1” dưới đây là của `AI/T042-DE.md` **trước khi sửa**:

- Commit chứa bản 1: `b55a3bdfac7ff539a073d3211eadb77f262dba9e`.
- SHA-256 bản 1: `5e7e0d7b726c516c38f06bc8b018c24f4d3cfa7e73b43de9d159eca8134c958b`.
- Đã chạy `git show HEAD:AI/T042-DE.md` và so byte với file làm việc: trùng.
  Có thể lấy lại dòng gốc bằng
  `git show b55a3bdfac7ff539a073d3211eadb77f262dba9e:AI/T042-DE.md | nl -ba`.
- `git status --short` trước sửa: rỗng. Nhánh hiện tại là
  `claude/keen-ptolemy-87e1d3`.
- Đã đọc `AI/AGENTS.md`, yêu cầu gốc, đề T040, báo cáo T040/T041,
  `SoC/openlane/soc/EXPERIMENTS.md`, SPEC tiêu chí 10, L52–L56 và nguồn T040.
  Đã đọc README/TASKS/LOCK ở `/mnt/d/Hoc/261/AI/_nhom`; LOCK không có khóa.
  Không sửa bàn nhóm hay nhật ký vì người dùng chỉ cho sửa hai file T042.

## Lỗi và chỗ thiếu rõ ràng đã sửa

### R1 — “giữ nguyên clock” mâu thuẫn với lựa chọn đổi cây clock

- Bằng chứng: bản 1 dòng 73 yêu cầu giữ nguyên “clock và SDC”, nhưng dòng
  89–93 liệt kê biến CTS và dòng 139–140 yêu cầu dự đoán khi đổi clock.
  `SoC/openlane/soc/config.json:20–21` xác định `CLOCK_PORT=clk`, chu kỳ
  40 ns. Yêu cầu gốc điều 3, dòng 36–39, có hướng tra cây clock.
- Ảnh hưởng: người thực hiện không biết “clock” cấm thay chu kỳ/ràng buộc
  hay cấm cả cấu trúc cây; hai cách hiểu dẫn đến phạm vi làm khác nhau.
- Bản 2: giữ cổng, chu kỳ và toàn bộ ràng buộc/SDC; cho chọn đúng một biến
  cấu trúc CTS khi có phép đo. Đây là làm rõ lựa chọn bản 1 đã có, không
  cho phép sửa tần số, SDC hay giới hạn kiểm.

### R2 — cách cứu hold chưa kiểm rõ bước sửa có nằm sau nguồn gây lỗi không

- Bằng chứng: bản 1 dòng 156–165 đã bắt kiểm chín góc, đánh fail nếu hold
  âm, và đề xuất lượt kế tiếp chỉ đổi `GRT_RESIZER_HOLD_SLACK_MARGIN`.
  Tuy nhiên dòng 74–75 còn cho làm flow riêng mà chưa bắt ghi thứ tự của
  can thiệp so với bước sửa hold. Vì vậy đây là thiếu điều kiện chọn cách
  cứu, **không phải** hoàn toàn thiếu kiểm hold hoặc thiếu cách quay về.
- Mã đúng image: `flows/classic.py:77–100` đặt CTS → sửa design GRT → sửa
  antenna GRT → sửa timing GRT → DRT → RCX/STA. Trong repo,
  `SoC/openlane/soc/flow_t040.py:30–34` chèn sửa antenna sau DRT;
  `repair_antennas_post_drt.tcl:43–55` thêm diode rồi chạy lại DRT.
  `scripts/openroad/rsz_timing_postgrt.tcl:27–32,44–59` dùng RC ước lượng
  GRT và sửa hold trước các thay đổi sau DRT, không dùng RCX cuối.
- Rủi ro có bằng chứng: L52 (`SoC/SO-TAY-HOC.md:2826–2829,2831–2875`)
  ghi clock-wire buffering 200 µm làm hold từ +0,029 thành −2,446 ns;
  resetn và đường vào macro bị ảnh hưởng khác nhau. Không được suy rằng
  cứ tăng biên GRT là chắc chữa được hold của mọi can thiệp muộn hơn.
- Bản 2: trước lượt cứu phải nêu net/path, bước gây thay đổi, thứ tự sửa,
  corner/RC và bằng chứng biến có thể tác động. Cho thử riêng biên hold
  hoặc riêng giới hạn bộ đệm nếu log chứng minh chạm giới hạn; không đưa
  ra giá trị “chắc đạt” khi chưa đo. Nếu không có cơ sở hoặc hết bốn lượt,
  quay về cha đạt timing/T040, nộp KHÔNG ĐẠT. Mọi lượt cứu đều tính ngân sách
  và kiểm lại toàn bộ signoff. Không tự thêm bước sửa sau DRT chưa chứng minh.

### R3 — “số đường timing vi phạm” chưa định nghĩa đúng phép đếm của image

- Bằng chứng: bản 1 dòng 157 và 176 gọi chung là số đường timing, trong
  khi điều 7 yêu cầu rõ số đang đếm cái gì. Mã đã đọc trực tiếp trong image,
  `scripts/openroad/sta/corner.tcl:258–278,298–313,332–337`, đếm các path
  slack <0 được truy bằng `find_timing_paths -unique_paths_to_endpoint`,
  có giới hạn `-group_count`, rồi ghi `timing__hold_vio__count` và
  `timing__setup_vio__count`. Nó không liệt kê mọi đường tổ hợp có thể có.
  `soc-T040/resolved.json:382`: `STA_MAX_VIOLATOR_COUNT=null`; Tcl dùng
  999999999 khi không có biến môi trường này.
- Ảnh hưởng: khi có lỗi có thể báo số path được trả về thành tổng mọi
  đường lỗi, hoặc so hai lượt khác giới hạn truy vấn. Không có bằng chứng
  lỗi này làm sai số timing bằng 0 đã báo của T040.
- Bản 2: ghi tên metric, kiểu truy vấn và giới hạn; đối chiếu với slack
  đầy đủ, không lấy số làm tròn để biến một slack âm nhỏ thành 0.

### R4 — diễn giải collector exit 0 quá hẹp và chưa tách bộ xét T042

- Bằng chứng: bản 1 dòng 180–181 nói collector 0 “chỉ nói thu đủ bằng
  chứng”. Nhưng `SoC/openlane/soc/collect_t040.py:89–110` còn xét
  `antenna <174/2`, timing chín góc, DRC/LVS và OOM, xuất
  `T040_acceptance_pass`. `AI/T040-BAOCAO.md:8,105–106` và
  `EXPERIMENTS.md:578–582` gọi rõ đây là collector **tiêu chí T040**.
  Những kiểm đó không xét (e) của T042 hoặc Magic ngoài macro.
- Ảnh hưởng: dễ hiểu sai collector cũ hoặc dùng nhãn đạt T040 cho T042.
  Bản 1 đã đúng khi không lấy collector thay mã flow; giữ nguyên ý đó.
- Bản 2: exit 0 chỉ chứng minh các kiểm collector đã cài; nếu tái dùng
  phần thu báo cáo phải có phép xét T042 riêng theo (a)–(e), trạng thái
  thiếu kiểm, và số thô/ngoài ngoại lệ từng góc. Không sửa collector T040.

## Kiểm tên biến trong image đã ghim

Không phát hiện tên biến không có thật trong bản 1. Không đổi tên biến
đúng chỉ để tạo ra lỗi rà soát. Giá trị nền dưới đây đều khớp
`SoC/reports/m6-l2/soc-T040/resolved.json`.

Image đã kiểm:
`ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`.
Gốc package `P` trong image:
`/nix/store/ss2cw3sxbrwwx9jl0rrppbw4kgcmgi2n-python3-3.11.9-env/lib/python3.11/site-packages/openlane/`.

| Biến kiểm lại | Nền T040 | Nguồn trong image, tính từ P |
|---|---|---|
| `RUN_POST_GRT_DESIGN_REPAIR` | true | `flows/classic.py:139–144,272` |
| `GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH` | 0 | `steps/openroad.py:2210–2217` |
| `GRT_DESIGN_REPAIR_MAX_SLEW_PCT` | 40 | `steps/openroad.py:2218–2225` |
| `GRT_DESIGN_REPAIR_MAX_CAP_PCT` | 40 | `steps/openroad.py:2226–2233` |
| `DESIGN_REPAIR_MAX_WIRE_LENGTH` | 0 | `steps/openroad.py:2148–2155` |
| `DESIGN_REPAIR_MAX_SLEW_PCT` / `DESIGN_REPAIR_MAX_CAP_PCT` | 40 / 40 | `steps/openroad.py:2156–2171` |
| `CTS_CLK_MAX_WIRE_LENGTH` | 0 | `steps/openroad.py:2033–2039`; `scripts/openroad/cts.tcl:63–65` |
| `CTS_DISTANCE_BETWEEN_BUFFERS` | 0 | `steps/openroad.py:2046–2052`; `cts.tcl:50–52` |
| `CTS_SINK_CLUSTERING_SIZE` / `CTS_SINK_CLUSTERING_MAX_DIAMETER` | 25 / 50 | `steps/openroad.py:2020–2032` |
| `CTS_ROOT_BUFFER` | `sky130_fd_sc_hd__clkbuf_16` | `steps/openroad.py:2058–2063` |
| `CTS_CLK_BUFFERS` | `clkbuf_8`, `clkbuf_4`, `clkbuf_2` của sky130_fd_sc_hd | `steps/openroad.py:2064–2070` |
| `RUN_POST_GRT_RESIZER_TIMING` | true | `flows/classic.py:159–165,274` |
| `GRT_RESIZER_HOLD_SLACK_MARGIN` | 0,05 ns | `steps/openroad.py:2324–2331`; `rsz_timing_postgrt.tcl:48` |
| `GRT_RESIZER_HOLD_MAX_BUFFER_PCT` | 50% | `steps/openroad.py:2340–2346`; `rsz_timing_postgrt.tcl:49` |
| `CTS_MAX_SLEW` / `CTS_MAX_CAP` | null / null | `steps/openroad.py:2071–2082`; `cts.tcl:28–36` |

Đã kiểm cả nơi khai báo lẫn Tcl sử dụng: các biên slew/cap truyền vào
`repair_design -slew_margin/-cap_margin`, không nới ràng buộc thư viện.
Nhận xét bản 1 về CTS characterization và mô tả chép nhầm của
`RUN_POST_GRT_DESIGN_REPAIR` là đúng.

Bổ sung phòng nhầm: `GRT_DESIGN_REPAIR_RUN_GRT` cũng có thật, nhưng đặt
false vẫn không bỏ lần GRT **trước** sửa: nhánh điều kiện bị comment ở
`repair_design_postgrt.tcl:27–31`; chỉ lần GRT sau ở dòng 43–45 còn có
điều kiện. Bản 1 không đề xuất biến này, nên đây không phải lỗi tên biến
của bản 1. Bản 2 nêu để tránh chọn khóa có thật nhưng hiểu sai tác dụng.

Lệnh đọc metadata đã chạy:

```bash
docker image inspect ghcr.io/efabless/openlane2:2.3.10 --format '{{.Id}} {{json .RepoDigests}}'
```

Kết quả ID/digest đều đúng `37c3bd4e…62624e`. Lần gọi trong sandbox bị
`permission denied` ở Docker socket; chạy lại lệnh đọc với quyền thực thi
được duyệt thì thành công, không tải image.

Đã dùng `docker run --rm --pull=never --network=none --read-only
--entrypoint python3 <image trên> -c ...` để Python đọc và in kèm số dòng
các đoạn nguồn trong bảng, `flows/classic.py`, các Tcl repair/CTS và
`scripts/openroad/sta/corner.tcl:249–341`. Không mount repo hay PDK vào
container; không gọi API flow, OpenLane CLI hoặc binary OpenROAD.

## Đối chiếu số liệu và tiêu chí đạt/dừng

Không tìm thấy số liệu bản 1 lệch T040/T041 hay EXPERIMENTS:

| Nội dung bản 1 | Đối chứng |
|---|---|
| T040 antenna 174 → 0, routing/KLayout 0, LVS unique | `AI/T040-BAOCAO.md:115–126`; `EXPERIMENTS.md:559–572` |
| T040 setup +7,0180024 ns, hold +0,0244467 ns ở max_ff | `AI/T040-BAOCAO.md:125–138`; `soc-T040/summary.json:106–121` |
| T040 slew/cap lớn nhất theo góc 1351/560 | `AI/T040-BAOCAO.md:120–121`; `EXPERIMENTS.md:568`; `summary.json:39–40` |
| T041b 474 macro, 521 diode, 518 cell thường, 1 port | `AI/T041-BAOCAO.md:84–87`; `EXPERIMENTS.md:708–712` |
| Clock gốc T041b khoảng 2,8 ns, giới hạn 0,75 ns | cùng nguồn: 2,812 ns; bản 1 làm tròn đúng |
| 208 chân addr0/wmask0 là ngoại lệ slew | `SoC/SPEC.md:465–467`; báo cáo T041 dòng 85 |

Bản 1 đã nói phân loại T041b không phải T040 (dòng 26–28): đúng. Kiểm thêm
T040 cho thấy `clkbuf_0_clk/A` có slew **2,926948 ns**, không dùng 2,812 ns
của T041b làm nền T040 (`soc-T040/sta/max_ss_100C_1v60/checks.rpt:183`).
Bản 2 bổ sung bảng nền chín góc để không dùng lẫn 08, 08L, T040 và T041b.

Đã chạy Python chỉ đọc chín `checks.rpt`: lấy các dòng `(VIOLATED)` trong
đúng bảng `max slew`/`max capacitance`, đếm tên khác nhau, so với
`summary.json`; nhận đủ chín góc, tất cả khớp. Kết quả:

| Góc | Slew thô = tên khác nhau = metric | Ngoại lệ slew theo tên | Cap thô = metric |
|---|---:|---:|---:|
| nom_tt | 359 | 208 | 528 |
| nom_ss | 1077 | 208 | 529 |
| nom_ff | 230 | 208 | 526 |
| min_tt | 259 | 208 | 438 |
| min_ss | 706 | 208 | 438 |
| min_ff | 215 | 208 | 438 |
| max_tt | 459 | 208 | 560 |
| max_ss | 1351 | 208 | 560 |
| max_ff | 267 | 208 | 559 |

Ngoại lệ nhận bằng tên `g_cpu_sram.u_cpu_ram.g_bank[0..7].u_macro` và
`g_tensor_sram.u_tensor_ram.g_bank[0..7].u_macro`, mỗi instance chỉ các
`addr0[0..8]`, `wmask0[0..3]`. Không lấy tổng trừ cứng 208 để kiểm ứng viên.
Tại max_ss, bằng chứng trực tiếp là bảng cap ở `checks.rpt:1747–2310`
và bộ đếm slew/cap ở dòng 3380/3382.

Tiêu chí đạt/dừng của bản 1 dòng 185–222 vốn đã có số: (e) 0 ngoài ngoại
lệ ở từng góc; setup/hold ≥0; antenna/DRC 0; tối đa bốn khởi chạy, gồm cả
lượt gãy và cứu hold; không đạt thì báo KHÔNG ĐẠT. Không có cơ sở gọi toàn
bộ tiêu chí là mơ hồ hoặc tự thêm ngưỡng đạt cao hơn SPEC. Chỗ thiếu rõ ở
R1–R4 đã được sửa; giữ giới hạn bốn lượt. Magic ngoài macro trên chính
GDS cuối vẫn bắt buộc theo SPEC: bản 1 dòng 200–211 đúng, không xóa vì tốn
RAM/thời gian. Chưa kiểm Magic thì chưa đạt toàn T042.

## Đối chiếu đủ chín điều yêu cầu gốc

| Điều | Vị trí bản 1 | Kết luận và thay đổi bản 2 |
|---|---|---|
| 1. Đo T040 trước sửa, phân loại chân/net/mức vượt | dòng 34–67 | Đã có; giữ, bổ sung bảng đối chiếu nền, không thay việc phân loại |
| 2. Giả thuyết và dự đoán số trước lượt | 128–142 | Đã có; giữ timestamp và không sửa dự đoán cũ |
| 3. Một thay đổi/tag, tra biến thật trong image | 69–144 | Đã có, tên đều thật; sửa R1, kiểm lại nguồn và tác dụng |
| 4. Hold +0,024 ns, kiểm chín góc và cách xử lý âm | 156–165 | Đã có nhưng thiếu điều kiện chọn cách cứu; sửa R2 |
| 5. Toàn bộ điều cấm | 224–231 và 69–75 | Đã có; giữ nguyên, nêu rõ giữ toàn bộ SDC |
| 6. Đạt/dừng bằng số, báo khi không đạt | 185–222 | Đã có; giữ tối đa bốn lượt, KHÔNG ĐẠT và chưa kiểm |
| 7. L54/L55, công cụ xong, đếm gì/lúc nào | 167–183 | Đã có khung; làm rõ metric và collector ở R3/R4 |
| 8. Báo cáo chọn lọc, EXPERIMENTS, BAOCAO, RASOAT | 233–259 | Đủ bốn nơi; giữ mục lỗi đã gặp/đã kiểm/chưa kiểm |
| 9. WSL/image/PDK/overlay/tuần tự/nhánh | 98–101,146–154,230 | Đủ; giữ, không đổi môi trường |

Không có điều nào trong chín điều bị thiếu hoàn toàn. Khuôn Vấn đề →
Việc → Đạt/Dừng → Điều cấm → Nộp → Rà soát được giữ theo đề T040.

## Bất đồng cần Claude quyết

**D1 — Có cho thử floorplan sau khi đã có phép đo hay cấm suốt T042?**

Bản 1 dòng 73 và 144 cấm mọi đổi floorplan. Tôi cho rằng có thể cần một
hướng dựa trên net đo được nếu các biến bộ đệm không tác động đúng nhóm
lỗi. Nhưng `AI/T042-YEUCAU.md:29–39` không nói rõ có cho mở hướng ấy trong
T042; L56 (`SoC/SO-TAY-HOC.md:3093–3095`) chỉ cấm thử thêm **trước khi** có
phép đo, không chứng minh một floorplan mới sẽ tốt. Chưa đủ cơ sở tự đổi
phạm vi. Claude cần quyết giữ cấm suốt T042 hay cho đề bổ sung riêng sau
phân loại. **Bản 2 vẫn giữ floorplan nền; chưa cho phép thử hướng này.**

## Đã kiểm, chưa kiểm và lỗi thao tác

- Đã kiểm bằng lệnh thật: nhánh/trạng thái ban đầu, hash bản 1, digest
  image, mã khai báo/Tcl, resolved config và chín bảng slew/cap T040.
  Đã đối chiếu T040/T041b với hai báo cáo và EXPERIMENTS, SPEC và L52–L56.
- Chưa phân loại đầy đủ T040 theo loại cell/net, chưa đọc ODB để truy
  fanout/chiều dài; đó vẫn là bước 1 của người thực hiện. Không tuyên bố
  hướng nào chắc chữa hết slew/cap hoặc giữ được hold.
- Không chạy lại STA/DRC/LVS/Magic hoặc flow; không có kết quả T042 mới.
  Kiểm nguồn Python trong container là thao tác đọc, không là một lượt flow.
- Lỗi đã gặp: Docker socket bị chặn trong sandbox; lệnh metadata/đọc nguồn
  thành công sau quyền thực thi được duyệt. Một lần apply_patch không khớp
  đoạn xuống dòng của bản 1 nên không áp dụng; đã sửa context và áp lại.
- Kiểm cuối: `git diff --check` qua. `git status --short` chỉ có
  `M AI/T042-DE.md` và `?? AI/T042-RASOAT-DE.md`. Không commit/push.
