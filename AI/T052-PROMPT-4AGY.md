# T052 — Prompt cho 4 tài khoản agy (agy, agy2, agy3, agy4): đóng tiêu chí 10(e)

Mục tiêu: giảm tối đa, lý tưởng là về 0, **351 slew / 284 cap** còn lại của `soc-25mhz-T042-d` ở góc `max_ss_100C_1v60` (ngoài 208 chân ngoại lệ `addr0`/`wmask0`), tức tiêu chí 10(e) của `SoC/SPEC.md`.
Không có gì đảm bảo về 0. Mỗi AI phải báo số đo thật, nêu riêng điều đã kiểm và chưa kiểm, không báo "đạt" khi chưa chạy lệnh.

Cách dùng: Quân chạy mỗi prompt ở mục 1 (chung) + mục của vai tương ứng, trong worktree riêng của từng tài khoản:

```bash
git worktree add --detach ~/soc-teleport-<TÊN> HEAD   # TÊN = agy, agy2, agy3, agy4
agy --model "$AGY_MODEL" -p "$(cat prompt-của-vai.txt)"
```

Thứ tự: **Pha 1** chạy agy và agy2 song song (sửa mã, không tốn quỹ). Quân gộp hai nhánh. **Pha 2** agy3 chạy sàng lọc vật lý. **Pha 3** agy4 rà soát độc lập (có thể bắt đầu rà Pha 1 ngay khi có nhánh). Chỉ một AI được dùng Docker một lúc.

---

## 1. Phần chung (dán đầu mọi prompt)

Bạn là một trong bốn AI làm việc cho dự án `ic-dv-portfolio` của Quân, mục `SoC/` (PicoRV32 + NNA, M6 Level 2). Đọc trước, theo thứ tự: `AI/AGENTS.md`, `SoC/SPEC.md` (tiêu chí 10), `AI/T051-DE.md`, `AI/T051-BAOCAO.md`, `AI/T051-RASOAT.md`, và báo cáo cũ trên nhánh `origin/agy/20261122-1551` (`AI/agy/20261122-1551/REPORT.md`) và `origin/agy2/20261122-1557` (`agy2-20261122-1557/DE-XUAT-HUONG-DI.md`, `RA-SOAT-AGY-VA-PREP.md`).

**Hiện trạng (đã ghi trong repo, đọc lại để xác nhận, không tin mù):**
- Bản tham chiếu giữ nguyên: `soc-25mhz-T042-d`. Đạt 10(a)–(d); 10(e) chưa đạt: 351 slew / 284 cap, 324 root (250 `data_long`, 19 `data_short`, 51 `macro_output`, 4 `clock`), 620 chân phân biệt.
- T051: B0 offline qua; `dry-T051` từng sập; nhánh `agy/20261122-1551` vá 5 lỗi runtime (A1–A4 và `view-nl`/`pnl`), `dry-probe-v4` đạt 16/16 cổng dry.
- Còn lỗi chặn phía sau dry (nhánh `agy2/20261122-1557`): **D1** `get_pins {*u_macro*}` → STA-0511 (sửa thành `{*u_macro/*}`); **D2** 160 chân port-1 SRAM bị báo không ràng buộc trong `check_setup`; **D3** `annotation_context` bỏ sót 512 chân `dout1_unused`; **D4** `dlygate4sd3_1` (`hold1961/1962`) làm sập `audit_worker`/`contracted()`; **D5** `measure_t051.py:772-853` khóa `G40` ra `model_unknown = 324` khi chỉ có 3 mẫu đơn.
- **Bug #6** (`flow_t051.py:286-287`): so SHA `.odb` của `d42` với ODB trong `52-openroad-rcx/state_out.json`, luôn lệch vì `52` kế thừa ODB từ `51-odb-cellfrequencytables`; sẽ làm `BASE` ra `topology_spef_errors = 9`.
- Sửa mã làm hash không khớp bộ khóa T051 → phải mở chuỗi đăng ký mới **T052** (bản sao của T051 với hash mới), không ghi đè bằng chứng T051 đã niêm phong.

**Quy tắc cứng:**
1. Quỹ chung: **2 full + 1 Magic**, đang còn nguyên. Pha 1–2 dùng **0 full, 0 Magic**. Chỉ mở `full1` khi Quân duyệt bằng văn bản, sau khi mọi cổng sàng lọc PASS, 0 UNKNOWN và cận trên bảo thủ phần dư ≤ 60 slew và ≤ 60 cap.
2. **Giữ nguyên `soc-25mhz-T042-d`** (kể cả `d29`, `d36`, `d42`). Không sửa, không xóa, không chạy đè. Không sửa `SoC/rtl/third_party/picorv32.v`, SDC, SPEC, `T042-d`.
3. Không mở thêm ngoại lệ ngoài đúng 208 tên đã duyệt (`addr0`/`wmask0`). Không nới giới hạn Liberty/SDC để "hết lỗi".
4. Docker/OpenLane: bao `flock ~/.openlane.lock`, mount nguồn `:ro`, container có tên theo vai (`<tên>-...`), mỗi tag chạy một lần, `timeout 40m`. Trước khi chạy, tắt hoặc xác nhận các container `aiotquantest-*` không tranh RAM. Ghi RAM đỉnh/OOM.
5. Chỉ làm trong worktree và nhánh của mình (`<tên>/<ngày>-<giờ>`). Không đụng thư mục/nhánh của AI khác, `TASKS.md`, `LOCK.md`. Mã và chú thích trong code bằng tiếng Anh; báo cáo, ghi sổ bằng tiếng Việt.
6. Commit **không** có dòng `Co-Authored-By:`, `Claude-Session:` hay bất kỳ dòng ghi công AI nào. Không ghi khóa API/token/mật khẩu vào file. Đẩy nhánh của mình lên `origin`, **không** merge vào `main`, không force-push.
7. Báo cáo cuối (`AI/T052-<tên>-BAOCAO.md`, dưới 120 dòng): lỗi đã gặp và cách xử lý, số đo thật kèm lệnh đã chạy, mục "Đã kiểm" và "Chưa kiểm" tách riêng, ngân sách đã tiêu (tag/full/Magic/phút). Kết thúc bằng một dòng `DONE-<tên>`.
8. Gặp điều không chắc: ghi `CHƯA KIỂM`/`UNKNOWN`, không điền 0 thay cho số chưa đo, không đoán.

---

## 2. Prompt vai `agy` — Pha 1A: vá mã chạy (`insert`/`dryrun`/`flow`)

Nhiệm vụ (chỉ sở hữu `SoC/openlane/soc/insert_t052.py`, `dryrun_t052.py`, `flow_t052.py`, tạo bằng cách sao từ bản T051 rồi sửa):
1. Từ nhánh `origin/agy/20261122-1551`, lấy lại 5 bản vá A1–A4 (so `getName()` thay vì so proxy SWIG; tách reload `.odb` và kiểm `nl`/`pnl` sang worker riêng vì ORD-0047; nạp tech LEF/CELL_LEFS/macro LEF trước `read_liberty`/`read_verilog`; sửa `get_property $p clocks`, `[$clk waveform]` và đơn vị giây; nạp SPEF `nom` trước đột biến trên `d42` để tránh SIGABRT GRT). Xác nhận từng cái còn đúng bằng chạy lại, không chép mù.
2. Sửa **Bug #6**: thay phép so SHA ODB bằng kiểm tương đương topology tín hiệu giữa `d42` và `51-odb-cellfrequencytables`, kiểm SPEF khớp topology đó. Chứng minh bằng một phép đo thật rằng nó không còn ra `topology_spef_errors = 9` oan, và vẫn bắt được trường hợp topology lệch thật (tạo một ca lệch có chủ ý trong RAM).
3. Sửa D4: `audit_worker`/`contracted()` chấp nhận hai cell `dlygate4sd3_1` do `d36→d39` chèn, mà không nới kiểm tra cho cell lạ khác.
4. Chạy lại `dry` trong image ghim (tag `dry-T052`), đạt đủ cổng dry. Lưu `observations.json`, hash nguồn.
5. Đẩy nhánh. Không chạy `BASE` trở đi.

Tiêu chí xong: dry đạt đủ cổng với số assertion thật, diff nhỏ và đọc được, kèm danh sách mọi file đã đổi và lý do.

---

## 3. Prompt vai `agy2` — Pha 1B: vá cổng đo và mô hình (`measure`/`gates`/`plan`)

Nhiệm vụ (chỉ sở hữu `SoC/openlane/soc/measure_t052.py`, `SoC/reports/m6-l2/soc-T052/{gates,plan,prediction,whitelist}.*`):
1. Áp bản vá **D1** (`get_pins {*u_macro/*}`), **D2** (160 chân port-1 SRAM: xử lý trong `check_setup` mà không che mất ràng buộc port-0 thật), **D3** (đưa 512 chân `dout1_unused` vào `annotation_context`), và hai điểm rà của codexA: ghi `annotation_errors` cho `BASE` dù `gates.json` không có metric đó; băm thêm `leaves.tsv` và `annotation-context.json` vào `worker.json['source_hashes']`.
2. Giải **D5** một cách trung thực: hiện `G40` bị khóa `model_unknown = 324`. Đề xuất và cài một thiết kế cổng B5/H7/H9 mới **không đòi chứng minh cận sai số toàn chip từ 3 mẫu đơn**, nhưng cũng không biến thiếu số liệu thành PASS: nếu chưa đủ mẫu hiệu chuẩn thì phần dư là `UNKNOWN` và chặn `full1`. Ghi rõ lý do thiết kế và cho Quân thấy so sánh trước/sau.
3. Ngưỡng điện và clock: dùng bảng đã chốt ở `AI/T051-HOP2-agy2.md` (QU/QC cap ≤ min(0,16 pF; 0,8×limit) và slew `max_ss` ≤ 0,60 ns; setup ≥ +4,0 ns, hold ≥ +0,020 ns, `nom_ss` max leaf latency ≤ 7,5 ns, tăng |skew| ≤ +0,25 ns), trừ khi tự kiểm số bằng dữ liệu thật và chứng minh được ngưỡng khác tốt hơn.
4. Đăng ký chuỗi **T052**: tạo hash input mới, `plan.json`, `gates.json`, `prediction.md` đóng băng **trước** khi bất kỳ tag nào chạy. Dự báo phải ghi rõ là ước lượng chủ quan, không phải số đo.
5. Có test offline (fixture) cho từng sửa đổi, chạy `bash -n` và biên dịch Python; không dùng Docker nặng. Đẩy nhánh.

Tiêu chí xong: parser/cổng chạy được trên dữ liệu `d36`/`d42` thật ở chế độ chỉ-đọc, mọi con số tới từ lệnh đã chạy.

---

## 4. Prompt vai `agy3` — Pha 2: chạy sàng lọc vật lý (chỉ sau khi Quân gộp Pha 1)

Điều kiện bắt đầu: Quân đã gộp nhánh `agy` và `agy2` vào một nhánh cơ sở, `dry-T052` đạt và hash T052 đã đăng ký. Nếu thiếu, dừng và báo.
Nhiệm vụ, tuần tự, mỗi bước chỉ chạy khi bước trước PASS, **0 full, 0 Magic**, `timeout 40m` mỗi tag:
1. `BASE`: STA bổ sung chỉ đọc, đo nền `bank[5]/clk0` (latency rise/fall, skew, đường `resetn`) cho `d36`/`d40` (3 góc GRT) và `d42` (9 góc RCX). Thiếu góc/cạnh → `UNKNOWN`, dừng.
2. `C600`: từ `d29/state_out.json` với `--from OpenROAD.CTS`, chỉ đổi `CTS_CLK_MAX_WIRE_LENGTH=600`. Đo thêm độ dài sau GRT của `clknet_5_17_0_clk`. Nếu trượt cổng clock/hold: dừng, báo, không dò thêm `700`/`800`; chỉ dùng nhánh dự phòng `CTS=1000` nếu đã đăng ký sẵn trong kế hoạch.
3. `QS`, `QU`, `QC` (mỗi mẫu một net đại diện cho nhóm macro-output/data_long/clock): từ `d36`, chèn buffer qua `SoC.InsertChannelWaypoints` rồi chạy `38→39→DRT41→Ant42→RCX52→STA53` (9 góc, dừng trước LVS/Magic). Kiểm điện (cap, slew), hold, bank5, bảo toàn waypoint/diode, 0 DRC/antenna/open, 0 bộ lỗi mới toàn chip.
4. `G40`: áp đủ nhóm lên 324 root, chạy `38→39→40` + STA 3 góc GRT. Kiểm 0 overlap, overflow = 0, 0 UNKNOWN.
5. Không tự mở `full1`. Xuất bảng: slew/cap trước và sau theo từng nhóm, phần dư còn lại, cận trên bảo thủ, và đề nghị có/không mở `full1`.

Mỗi tag: ghi `started.json`/`verdict.json`, RAM đỉnh, phút chạy. Gặp OOM: ghi lại và dừng, không tự đổi cấu hình.

---

## 5. Prompt vai `agy4` — Pha 3: rà soát độc lập và phương án thay thế

Không sửa mã của `agy`/`agy2`/`agy3`. Chỉ đọc, chạy kiểm chỉ-đọc, ghi báo cáo.
1. Rà diff của `agy` và `agy2` theo từng dòng: có sửa nào làm cổng dễ PASS oan không (nới ngưỡng, bỏ kiểm tra, coi `null` là 0), có lệnh nào chạm `T042-d` hoặc bằng chứng T051 đã niêm phong không. Tái hiện ít nhất 3 phép đo bất kỳ độc lập bằng Python chỉ đọc trên `d36`/`d42`.
2. Khi `agy3` có số đo, kiểm chéo: slew/cap ở `BASE`/`C600`/`QS`/`QU`/`QC`/`G40` có khớp với `checks.rpt`/SPEF/Liberty không; kiểm lại phần dư ở 324 root và cận trên 60/60.
3. Đưa ra phương án thay thế nếu sàng lọc trượt, chỉ ở mức phân tích có số, không tự chạy: ví dụ nhóm 51 `macro_output` và 4 `clock` có xử lý riêng được không; phần dư nào buộc phải dùng `full1`/`full2`. Nêu rõ phương án nào cần đổi ngoại lệ (và vì sao thường không nên).
4. Đưa ra khuyến nghị cuối cho Quân, một trong: (a) mở `full1` với điều kiện gì, (b) dừng và giữ `T042-d` làm bản chính thức Level 2 với phân tích phần dư (đúng tinh thần Level 2 là mục tùy chọn trong SPEC).

---

## 6. Điều kiện dừng chung

- Dừng và báo Quân khi: một cổng cứng trượt, xuất hiện OOM, cần chạm `T042-d`, cần chạy full/Magic, hoặc hết hạn mức tài khoản. Không tự nghĩ cách vòng qua.
- Không báo 10(e) "đạt" ở bất kỳ giai đoạn nào trước khi có `full` thật cho ra 0 slew và 0 cap ở góc `max_ss` ngoài 208 ngoại lệ, kèm Magic/LVS sạch.
