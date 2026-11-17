# T043 — rà đề bản 1 và bàn giao bản 2

KẾT QUẢ: FAIL phần sẵn sàng thực hiện của bản 1; bản 2 chờ Claude duyệt.
Ngày rà: 2026-11-17. Chỉ sửa file này và `AI/T043-DE.md`.
Đã tra lại help/Tcl của image ghim, đọc upstream đúng commit và đếm báo cáo d.
Không phát hiện tên API bịa được dùng để thực hiện, hoặc số nền lệch T042.
Có thiếu sót về API nội bộ, đối chứng probe, tiêu chí chuyển full và xử lý hold.
Không chạy flow OpenLane, không nạp/sửa thiết kế, không probe, không commit/push.
Không đề xuất sửa SPEC. Các điểm chưa chắc để Claude quyết ở cuối file.

## Phạm vi và cách đọc bằng chứng

Đã đọc `AI/AGENTS.md`, hai file T043, đề/báo cáo/rà soát T042, tiêu chí 10
của SPEC, L52–L57, mục T042 trong EXPERIMENTS, config/runner T042-d và
flow/Tcl antenna T040. Đã đọc bàn nhóm tại `/mnt/d/Hoc/261/AI/_nhom`:
LOCK vẫn ghi Codex A làm T042 từ 15/11. Yêu cầu trực tiếp lần này giao
hai file AI nêu trên; không sửa mã SoC, NOTES, TASKS hoặc LOCK.

Mọi dòng “bản 1” bên dưới tham chiếu bản tại HEAD
`3638c8048627688db3475fb14adbd057079d9e69`, không phải số dòng của bản 2.
Có thể xem bằng `git show 3638c8048627688db3475fb14adbd057079d9e69:AI/T043-DE.md`.
SHA-256 bản 1: `fb4c9fe367e897057c6aef06fdbd2680ac5dcbdc362f0d397ee5bc729ba9ee80`.
`git status --short` đầu phiên rỗng. Không tạo file bằng chứng phụ.

Phân biệt ba mức: có tên/cú pháp trong binary; có đường mã phù hợp ở
upstream; chạy đúng trên snapshot thật. Hai mức đầu đã tra dưới đây;
mức thứ ba **chưa kiểm**, vì phiên này không được chạy probe hay flow.

## Lỗi và thiếu sót cần sửa

### R1 — API sửa từng net thiếu cảnh báo về bộ lọc bị bỏ qua

- Bản 1 dòng 269–279 cho phép xét `rsz::repair_net_cmd` sau probe và nêu
  kiểu/đơn vị, nhưng chưa nêu khác biệt về bộ lọc so với `repair_design`.
  Dòng 148–150 chỉ nói bộ sửa toàn thiết kế bỏ qua clock; dễ đem kết luận
  ấy áp dụng nhầm cho đường nội bộ, hoặc tưởng dont-touch net khác bảo
  vệ được mọi cell/placement.
- Bằng chứng: help thực ở lệnh C1 bên dưới không có `repair_net`, có
  `rsz::repair_net_cmd`. Upstream đúng commit:
  [RepairDesign.cc:207–210](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/RepairDesign.cc#L207)
  lọc dont-touch/clock/constant trong vòng toàn thiết kế; nhánh debug
  [315–359](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/RepairDesign.cc#L315)
  đi thẳng từ driver tới sửa net, không lặp bộ lọc đó. Đây là thiếu sót
  kiểm phạm vi, **không phải tên lệnh không có thật**.
- Ảnh hưởng: có thể sửa nhầm clock/net được bảo vệ, làm đổi latency và
  hold ngoài giả thuyết. Bản 2 yêu cầu bộ lọc tường minh và kiểm tập thay
  đổi; lựa chọn API nội bộ/ECO vẫn chờ Claude ở D1.

### R2 — Mốc “STA ban đầu khớp nền” chưa phân biệt snapshot 42 và 51

- Bản 1 dòng 243–247 ưu tiên snapshot sau stage 42, còn dòng 253–255
  yêu cầu annotation/STA ban đầu “khớp nền”; bảng nền ở dòng 36–51 là
  STA cuối stage 53. Bản 1 đã cấm ghép sai SPEF, nhưng chưa nói rõ mốc
  đối chứng nào dùng để chấm sự khớp của probe stage 42.
- Bằng chứng từ Python `hashlib.sha256` đọc hai ODB thật của d:

  | Snapshot | Số byte | SHA-256 |
  |---|---:|---|
  | `42-soc-repairantennaspostdrt/soc_top.odb` | 72.894.977 | `0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4` |
  | `51-odb-cellfrequencytables/soc_top.odb` | 207.312.843 | `b153190a283e1837a6006ef52ed7318b37b0be125fda02faa0dbfc3635fd3200` |

  `SoC/openlane/soc/runs/soc-25mhz-T042-d/53-openroad-stapostpnr/state_in.json`
  chỉ tới ODB/DEF stage 51, netlist/SDC stage 50 và ba SPEF stage 52.
  SHA khác không tự chứng minh timing phải khác; nó chứng minh không
  được mặc định đây là cùng một mốc đo. Stage 50 có fill insertion.
- Bản 2 tách tái đọc STA cuối d với đối chứng trước sửa của probe stage
  42. RCX/STA đối chứng mới phải thuộc probe đã khai báo, không thành
  một lượt route/sửa thêm ngoài ngân sách.

### R3 — Điều kiện đạt probe/chuyển full flow còn định tính

- Bản 1 dòng 281–285 dùng “không sửa được tập đã chọn”, “bằng chứng đủ”;
  chưa rõ phải sạch toàn tập, giảm được một phần hay chỉ thực thi được
  API. Dòng 252–253 yêu cầu người thực hiện tự ghi tiêu chí nhưng chưa
  có điều kiện tối thiểu để hai tài khoản chấm giống nhau. “Khớp nền”
  cũng chưa nói so tên/số ở độ chính xác nào.
- Bằng chứng: chính các đoạn trên; `AI/T043-YEUCAU.md:50–56` đòi đo trước,
  dự đoán có số và chín góc. Tiêu chí cuối bản 1 dòng 389–400 vốn đã rõ;
  lỗi ở cổng quyết định probe, không phải mục tiêu 0 lỗi cuối.
- Bản 2 tách tính hợp lệ của chuỗi với hiệu quả đủ chuyển full: có net
  mục tiêu thực đổi, nguyên vẹn chức năng/placement/route/RC, đủ chín
  góc, không mất neo; rồi chấm các chặn điện/timing ghi **trước** probe.
  Không tự điền số dự đoán khi chưa có phép phân loại và lựa chọn can thiệp.

### R4 — Có xử lý hold âm, nhưng thiếu chỉ dẫn riêng cho dữ liệu nhanh lên

- Bản 1 dòng 342–359 đã yêu cầu chín góc, loại lượt âm, truy đường và
  quay về cha; **không kết luận rằng bản 1 bỏ quên hoàn toàn điều 4**.
  Tuy nhiên can thiệp dữ liệu ở dòng 162–173, ECO sát macro 209–215 và
  vòng điện thêm ở 300–307 có thể giảm min data delay sau bước sửa hold
  GRT. Bản 1 chưa gắn các hướng đó với cách phân biệt lỗi do data delay
  và lỗi do clock/skew; hướng cứu cụ thể chủ yếu là margin/trần buffer.
- Bằng chứng: nền d holdmin chỉ +0,030384362552664818 ns, xem
  `AI/T042-BAOCAO.md:454–459`. Script trong image
  `scripts/openroad/rsz_timing_postgrt.tcl:27–32,44–59` chạy GRT/ước lượng
  rồi sửa hold; `flow_t040.py:34` chèn antenna sau DRT, tức thay đổi
  hậu DRT không được bước hold trước đó tự kiểm lại bằng RCX.
  L52 tại `SoC/SO-TAY-HOC.md:2873–2908` giải thích tác động latency/skew
  lên đường input và vào macro. Khả năng dữ liệu nhanh lên làm xấu hold
  là suy luận timing, chưa phải lỗi đã quan sát trên T043.
- Bản 2 thêm đo min data delay/clock launch–capture cho mọi hướng điện,
  kể cả hướng không đổi CTS. Nếu âm, loại lượt, giữ cha dương; chỉ thử
  riêng một can thiệp ít mạnh hơn hoặc cứu hold có bằng chứng, trong
  ngân sách. Không dùng margin GRT như bảo đảm chữa được thay đổi sau DRT.

### R5 — Thêm điều kiện trước khi chạy Magic so với yêu cầu 7

- Bản 1 dòng 402–403: “Với ứng viên đạt (e) **và các kiểm còn lại**”.
  `AI/T043-YEUCAU.md:61–62` chỉ đặt điều kiện có ứng viên đạt (e), rồi
  chạy Magic ngoài macro trên chính GDS đó. Điều kiện thêm có thể khiến
  một full flow đạt (e) không được kiểm Magic và thiếu sản phẩm yêu cầu.
- Bản 2 bỏ điều kiện thêm, vẫn ghi riêng (a)–(d), vẫn loại probe khỏi
  ứng viên signoff; không coi Magic đạt là cứu được timing/LVS lỗi.

### R6 — Cần bỏ nội dung đề nghị ngoại lệ theo phạm vi Quân giao hiện tại

- Bản 1 dòng 25–27, 217–223, 430–433 và 467 nêu hồ sơ đề xuất ngoại lệ.
  Yêu cầu gốc `AI/T043-YEUCAU.md:10–12` có cho phép nộp bằng chứng để
  Quân quyết, nên đây **không phải lỗi bịa yêu cầu của người viết bản 1**.
  Tuy nhiên chỉ thị rà/viết lại lần này nói “Không đề xuất sửa SPEC”.
- Bản 2 giữ việc đo và nộp chứng minh giới hạn nếu có, bỏ đề xuất thêm
  ngoại lệ. Chứng minh giới hạn không đổi kết luận đạt theo SPEC hiện hành.

## Các nghi vấn đã tra và không kết luận thành lỗi

### Binary, lệnh và biến

`docker image inspect ghcr.io/efabless/openlane2:2.3.10 --format '{{.Id}} {{json .RepoDigests}}'`
trả đúng digest `sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`.
Banner và SHA ELF khớp bản 1:

- OpenROAD `edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6`.
- ELF `/nix/store/zzypcxbrgw1qink1l7fwgwpbk7fvdwpg-openroad/bin/.openroad-wrapped`:
  `2ee1647f9c6a35f290c44230314b670f3fa138a88a6b0c48e705d4e60483a45c`.

C1 — Lệnh đã chạy, exit 0; không gắn volume, không nạp thiết kế:

```bash
docker run --rm -i --pull=never --network=none --read-only --entrypoint openroad ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e -no_init -exit /dev/stdin <<'TCL'
foreach c {estimate_parasitics extract_parasitics read_spef repair_design global_route detailed_route repair_antennas detailed_placement check_placement set_dont_touch unset_dont_touch repair_net insert_buffer make_instance connect_pin disconnect_pin place_cell repair_timing} {
    puts "COMMAND $c: [info commands $c]"
    help $c
}
puts "INTERNAL: [info commands rsz::repair_net_cmd]"
puts "MAXWIRE_PARSER: [info body rsz::parse_max_wire_length]"
puts "MARGIN_PARSER: [info body rsz::parse_percent_margin_arg]"
puts "PARASITICS_CHECK: [info body rsz::check_parasitics]"
exit
TCL
```

| Nội dung bản 1 | Kết quả kiểm lại |
|---|---|
| `estimate_parasitics -placement/-global_routing` | Có; không có `-detailed_routing`/`-routing`. Bản 1 đã loại đúng các cờ giả định này. |
| `extract_parasitics -ext_model_file`, `read_spef -corner` | Có; xác nhận được chức năng trích/đọc trong flow gốc, chưa chứng minh resizer sửa đúng theo SPEF trên d. |
| Các cờ `repair_design` trong bảng bản 1 | Có đầy đủ. Wrapper chỉ gọi vào C++; không có chặn DRT tại Tcl chưa đủ kết luận chạy đúng. |
| `global_route -start_incremental/-end_incremental` | Có; chưa chứng minh đủ khởi tạo/không xung đột callback với resizer trên d. |
| `detailed_route -incremental` | Không có; bản 1 đã nói đúng, không dùng cờ này. |
| `repair_antennas diode_cell -iterations -ratio_margin` | Có; help không có cờ jumper. Không suy rộng rằng mọi thành phần binary đều không thể nhảy lớp. |
| `repair_net`, `insert_buffer` công khai | `info commands` rỗng và warning STA-0160; bản 1 đã nói đúng. |
| API nội bộ và bốn lệnh ECO | Có tên; cú pháp ECO đúng như help. Tính đúng kết nối/vật lý sau ECO chưa kiểm. |

C2 — Đã chạy Python chỉ đọc trong cùng image, không gọi flow, in số dòng
các file bên dưới. Gốc package là
`/nix/store/ss2cw3sxbrwwx9jl0rrppbw4kgcmgi2n-python3-3.11.9-env/lib/python3.11/site-packages/openlane/`:

- `steps/openroad.py:2033–2038,2203–2233,2323–2346`: các biến CTS, GRT
  repair và hold mà bản 1 dùng đều có thật. Nền d trong `resolved.json`
  là maxwire dữ liệu 300, CTS maxwire 1000, hold margin 0,05 và timing
  repair bật. Biến `POST_DRT_ANTENNA_*` là biến tự khai của T040 tại
  `SoC/openlane/soc/flow_t040.py:20–23`, không phải biến sẵn của OpenLane.
- `scripts/openroad/repair_design_postgrt.tcl:27–44`: trước repair vẫn
  gọi GRT khi `GRT_DESIGN_REPAIR_RUN_GRT=false`; bản 1 cảnh báo đúng.
- `scripts/openroad/rcx.tcl:14–31`: đọc DEF, chọn ruleset, gọi extractor.
  `common/io.tcl:210–235`: đọc SPEF theo corner. Đây là bằng chứng thật
  cho chức năng RCX/đọc SPEF, không chỉ là đoán từ help.
- `SoC/openlane/soc/repair_antennas_post_drt.tcl:42–57`: mỗi lần đo dây
  chi tiết chỉ repair một lần rồi DRT lại, tối đa số vòng cấu hình;
  không thay bằng nhiều lần repair trên ký sinh ước lượng.

Đã đọc thêm upstream đúng commit qua các URL nguồn chính:
[Resizer.cc:2511–2522](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/Resizer.cc#L2511),
[EstimateWireParasitics.cc:251–374](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/EstimateWireParasitics.cc#L251),
[GlobalRouter.cpp:244–384](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp#L244),
[Resizer.i:543–550](https://github.com/The-OpenROAD-Project/OpenROAD/blob/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/rsz/src/Resizer.i#L543).
Mã cho thấy nhánh cập nhật placement/GRT và nhánh `none` không cập nhật;
đó là cơ sở đòi kiểm annotation và trích lại sau sửa. Không có phép thử
để xác nhận cả chuỗi hậu DRT, mức phủ ký sinh hay việc bỏ dây cũ trên d.
Bản 1 thực tế đã ghi “chưa chứng minh” ở dòng 131, 170–173 và 261–267;
không quy cho nó lời khẳng định đã chạy thành công mà nó không viết.

### Số liệu T042 và phép tính macro

C3 — Python chuẩn chạy inline chỉ đọc: parse hai bảng trong từng
`attempt-d/sta/*/checks.rpt`, dựng 208 tên ngoại lệ, đối chiếu từng hàng
pin/limit/actual với `violations.csv`; so số và timing trong bảng bản 1
với `attempt-d/stages/53-openroad-stapostpnr/state_out.json`. Kết quả:
**18 bảng checks = CSV; 9 dòng bản 1 = metrics**, sai số làm tròn slack
nhỏ hơn 1e-9 ns. Khớp `AI/T042-BAOCAO.md:336–359,444–480`:

- max_ss: 559 slew thô, giao ngoại lệ 208, ngoài ngoại lệ 351; cap 284.
- setupmin +4,99206379252862 ns ở max_ss; holdmin +0,030384362552664818
  ns ở max_ff; diode 2.499, buffer 9.304; c thêm 5.889 buffer so b.
- Đếm lại CSV max_ss: slew 351 chân/108 net, gồm diode 188, cell thường
  99, macro khác 64; nhóm net khác 287, tới macro 63, clock 1. Có diode
  trên 312 chân/87 net, là dấu trùng. Cap: khác 122, tới macro 107, từ
  macro 51, clock 4; 248 net mang diode. Khớp bản 1 dòng 53–61.
- Magic của d chưa kiểm; không lấy dấu đạt từ T040/06L thay thế.

C4 — Python đọc Liberty/TLEF tại `~/m6-pdk/sky130A/libs.ref/`:

- Liberty macro `sky130_sram_macros/lib/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib:150`
  có `max_capacitance : 0.027559999999999998`.
- `sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib:44837,45224`
  cho Cin A buf_1/buf_2 = 0,002103/0,001727 pF. File SS dòng
  44839/45226: 0,002061/0,001689. File FF dòng 45316/45709:
  0,002164/0,001799. Rise cap FF dòng 45323/45716 là 0,002258/0,001878,
  khớp bảng bản 1.
- TLEF `sky130_fd_sc_hd/techlef/sky130_fd_sc_hd__nom.tlef:100–129`
  có width/area/edge cap/area cap đúng như bản 1. Tính lại biểu thức đã
  viết: `0.002258 + 0.595*(2*40.567e-6 + 0.14*25.7784e-6)` =
  **0,00230842207072 pF**, khớp số làm tròn bản 1.

Không tìm thấy lỗi số học ở phép tính đó. Nó chưa là tuyến SRAM–buffer
hợp lệ, chưa chứng minh buffer ấy được phép dùng, chưa có via/coupling
và RCX ba góc; bản 1 đã tự nêu giới hạn này ở dòng 201–203. Vì vậy hướng
3 của yêu cầu mới được sàng lọc, chưa được giải quyết về mặt vật lý;
giữ phần chưa biết ở D3, không biến thành bằng chứng xin ngoại lệ.

## Đối chiếu chín điều bắt buộc của yêu cầu

| Điều trong `AI/T043-YEUCAU.md:50–67` | Bản 1 | Xử lý ở bản 2 |
|---|---|---|
| 1. Phân loại d, commit trước chạy cùng giả thuyết/prediction | Dòng 70–114 có đủ | Giữ; commit chỉ khi thực hiện đề đã duyệt, phiên này không commit. |
| 2. Một thay đổi/cha, tag mới một lần, dự đoán có số | 289–324,330–332 | Giữ; làm rõ cổng probe ở R3. |
| 3. Tối đa 4 full + 2 probe snapshot d, probe không signoff | 236–287,417–425 | Có; làm rõ đối chứng R2, vòng nội bộ chờ D2. |
| 4. Hold chín góc sau mỗi lượt và xử lý âm | 342–359 | Có; bổ sung R4 cho data delay và sửa sau GRT. |
| 5. L54/L55 trước đọc số | 361–387 | Có; giữ marker/exit/OOM, đúng thời điểm và tổng diode. |
| 6. Các điều cấm | 436–444 | Có; bỏ nội dung đề nghị ngoại lệ theo chỉ thị hiện tại. |
| 7. Có ứng viên đạt (e) thì Magic trên chính GDS | 402–410 có nhưng thêm điều kiện | Sửa R5, giữ cách kiểm RAM/marker/phân loại ngoài macro. |
| 8. Bốn nơi nộp kết quả | 446–469 | Có đủ reports, EXPERIMENTS, BAOCAO, RASOAT. |
| 9. WSL/image/PDK/overlay/tuần tự/nhánh/không push | 326–340,443 | Có; giữ nguyên. |

Không thiếu trọn một điều nào trong chín điều; điều 7 bị thu hẹp điều
kiện, điều 3–4 cần làm rõ như trên. Không đánh tráo các hướng cần đánh
giá 1–4 với chín điều bắt buộc.

## Bất đồng cần Claude quyết

Các mục dưới đây chưa phải quyết định thực hiện. Bản 2 giữ ranh giới
chưa được chứng minh; không tự mở phạm vi hoặc chọn đáp án kỹ thuật.

1. **D1 — Chọn API và chuỗi hậu DRT nào để probe?** Có help của public
   `repair_design`, API debug từng net và các lệnh ECO, nhưng chưa thử
   khả năng sửa theo RCX/cập nhật net bẩn/khởi tạo router trên d. Chưa
   chốt giữ được dây ngoài tập mục tiêu, chưa xác minh callback thủ công
   với callback nội bộ resizer. Cần Claude chọn phương án cho người thực
   hiện kiểm trong tối đa hai probe. Mọi phương án vẫn phải chứng minh
   đúng RC, kết nối, phạm vi sửa và timing; không coi upstream là probe.
2. **D2 — Có cho tăng vòng điện từ 1 lên 2 và tổng trần antenna là bao
   nhiêu?** Bản 1 dòng 300–307 tự đặt tối đa hai vòng điện, mỗi block
   antenna tối đa bốn; yêu cầu chỉ cấp 4 full/2 probe, chưa đặt trần vòng
   nội bộ. Flow T040 gốc đã có một block tối đa bốn. Claude cần chốt số
   block/tổng trần để tránh hiểu “4 vòng” theo hai cách. Bản 2 chưa cho
   tự nâng từ một vòng điện lên hai; không mở thêm ngân sách flow/probe.
3. **D3 — Kiểm tuyến hợp lệ sát macro bằng cách nào?** Cin + đoạn LEF
   lý tưởng thấp hơn limit không chứng minh có site/pin access/tuyến
   hợp lệ trong floorplan cố định. Chưa có cận dưới tải không tránh
   được cho 51 chân, chưa có RCX của tuyến đệm mới. Claude quyết dùng
   phép đo hình học nào và có dành probe còn lại cho hướng này không.
   Không kết luận thư viện bất khả thi, không đề xuất sửa SPEC.

Các dự đoán số của thí nghiệm thực tế phải do người thực hiện ghi sau
phân loại, trước chạy; bản đề không bịa chúng để làm như đã đo. Không
có bất đồng về số nền, ngoại lệ 208 tên hay tiêu chí dấu slack ≥0.

## Kiểm bàn giao

- Đã so diff với bản 1 và kiểm lại bảng chín góc, các điều cấm, đủ chín
  điều yêu cầu, không còn nội dung đề nghị thêm ngoại lệ trong bản 2.
- Đã kiểm `git diff --check`; trạng thái cuối chỉ có `AI/T043-DE.md`
  sửa và `AI/T043-RASOAT-DE.md` mới. Không sửa file khác hoặc commit.
- Chưa kiểm trên thiết kế: repair/ECO sau DRT, annotation sau thay đổi,
  guide/net bẩn/reroute, tuyến ngắn hợp lệ cho macro, hiệu quả điện và
  hold của T043. Không báo đã đóng T043 hoặc đạt tiêu chí 10.
