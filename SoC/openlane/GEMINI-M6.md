# Gemini tiếp quản M6 — 2026-11-13, sau Codex

Quân yêu cầu chuyển việc sửa M6 cho Gemini. Hãy thực hiện và kiểm bằng lệnh thật,
không chỉ đề xuất kế hoạch. Đọc AI/AGENTS.md trước, rồi file này, openlane/README.md,
EXPERIMENTS.md, HANDOFF-M6.md và cuối CLOUD-HANDOFF.md. Các báo cáo sau lượt 03
trong handoff cũ là lịch sử; trạng thái mới nhất nằm dưới đây.

## Môi trường

- Windows worktree: D:\Hoc\261\Self-Project\.claude\worktrees\keen-ptolemy-87e1d3
- WSL: /mnt/d/Hoc/261/Self-Project/.claude/worktrees/keen-ptolemy-87e1d3
- Nhánh claude/keen-ptolemy-87e1d3, HEAD b752393 (đã push).
- Git dùng git.exe. Make/Docker dùng WSL bash -lc. Không reset/checkout mất thay đổi.
- Đọc D:\Hoc\261\AI\_nhom\README.md, TASKS.md, LOCK.md; nhận khóa T031
  trước khi sửa. Codex ngừng sửa khi bàn giao này được giao cho Gemini.

## Việc đầu tiên: theo dõi lượt 05, tuyệt đối không chạy chồng

Lúc bàn giao, docker ps xác nhận container 3113c4739d5e còn chạy, image
OpenLane 2.3.10, tag m6-50mhz-05, bước 45-openroad-detailedrouting.
Chưa có reports/m6/openlane-05.exit; chưa biết kết quả hậu routing lượt 05.
Kiểm lại, vì trạng thái có thể thay đổi trước khi bạn đọc:

```sh
cd /mnt/d/Hoc/261/Self-Project/.claude/worktrees/keen-ptolemy-87e1d3/SoC
docker ps
# Chỉ chạy wait nếu container trên còn tồn tại:
docker wait 3113c4739d5e
# wait in mã container; đừng nhầm với mã thoát thành công của chính docker wait.
cat reports/m6/openlane-05.exit
tail -n 60 openlane/nna/runs/m6-50mhz-05/flow.log
```

Nếu container đã bị --rm và file .exit không có, mã gốc là KHÔNG BIẾT,
không tự điền 0. Log bao ngoài có thể ngừng nếu phiên chết; flow.log,
state_out.json và báo cáo bên trong run là nguồn cần kiểm.

## Kết quả đã biết

| Run | Setup / hold worst ns | Slew / cap | Antenna net / pin | DRC/LVS |
|---|---|---|---|---|
| 03 | +3.2604 / +0.1061 | 26 / 1 | 9 / 11 | 0 |
| 04 | +3.3006 / +0.1074 | 31 / 1 | 13 / 15 | 0 |
| 05 | CHƯA BIẾT | CHƯA BIẾT | CHƯA BIẾT | CHƯA BIẾT |

Tất cả dùng clock 20 ns (50 MHz), đủ chín góc. 04 kết thúc mã 2;
đã thu bằng collector vào reports/m6/run-04. Dữ liệu kiểm:
`cat reports/m6/run-0{3,4}/summary.json`.

04 chỉ đổi GRT_DESIGN_REPAIR_MAX_SLEW_PCT / MAX_CAP_PCT 10→40.
Phát hiện quan trọng: DESIGN_REPAIR_* dùng sau placement; GRT_DESIGN_REPAIR_*
mới dùng sau global routing. Lượt 03 tăng nhóm đầu, nhóm sau vẫn 10.
Tăng nhóm sau ở 04 chưa cải thiện: slew/antenna xấu đi.

05 giữ cấu hình 04, chỉ thêm EXTRA_EXCLUDED_CELLS:
- sky130_fd_sc_hd__a2111oi_*
- sky130_fd_sc_hd__nor4_*
Lý do: phần lớn driver vi phạm slew ở 04 là a2111oi, tệ nhất là nor4_1.
Đây là thay đổi lựa chọn cell tổng hợp/PnR, không sửa RTL.
Cấu hình đang chạy đã lưu reports/m6/run-05/input-config.json.

## Thu báo cáo 05 rồi chọn hướng sửa

Nếu final/metrics.json tồn tại, dùng collector như bình thường. Nếu không,
chỉ khi bước manufacturability đã hoàn tất, dùng --state tường minh:

```sh
# Thay 2 dưới đây bằng mã THỰC TẾ vừa xác minh. Nếu không biết, bỏ cả tùy chọn.
python3 openlane/collect_reports.py openlane/nna/runs/m6-50mhz-05 reports/m6/run-05 --command-exit-code 2 --state openlane/nna/runs/m6-50mhz-05/76-misc-reportmanufacturability/state_out.json
python3 openlane/compare_reports.py > reports/m6/comparison.md
```

Nếu flow dừng sớm, đọc lỗi thật; không tự tạo final hoặc dùng metric trước
routing để kết luận. Collector đọc đúng design__max_*_violation__count;
thiếu metric là không biết, không phải 0. File max/min.rpt trong báo cáo Git
chỉ trích đường đầu tiên; bản đầy đủ nằm trong runs hoặc archive cục bộ.

Chỉ quyết định lượt 06 sau khi đọc kết quả 05:
- Cap từng nằm ở clkbuf_0_clk/X, tải run-03 0.217010 pF vượt 0.2 pF.
  0.2 là set_max_capacitance trong SDC, không phải max cap riêng của clkbuf_16
  (lib ss của cell cho 1.017161 pF). Không nới giới hạn SDC/checker để che lỗi.
  Có thể thử riêng nhóm CTS: giảm tải/đổi phân nhánh, nghiên cứu
  CTS_MAX_CAP, CTS_DISTANCE_BETWEEN_BUFFERS. CTS_MAX_CAP là miền đặc trưng
  của CTS, không đảm bảo trực tiếp mọi nhánh đáp ứng; phải đo lại.
- Antenna: xem */47-openroad-checkantennas-1/reports/antenna_summary.rpt.
  Cân nhắc riêng nhóm diode/antenna repair; diode tăng tải nên phải kiểm lại slew.
- Slew: đọc checks.rpt, đối chiếu loại cell trong netlist trước khi đổi tham số.
- Mỗi lượt mới dùng tag mới, chỉ đổi một nhóm, ghi lý do trước khi chạy.
  Giữ bằng chứng input/resolved config, hậu routing, exit status.

Source OpenLane Python đã có tại /tmp/soc-m6-venv/lib/python3.12/site-packages/openlane/;
PDK /tmp/soc-m6-pdk. Image và digest đã khóa trong openlane/run_nna.sh.
Không cài thêm khi công cụ đã có. Không khởi động lại Docker đang chạy flow.

## Giới hạn và việc phải làm cuối phiên

- KHÔNG sửa rtl/nna*.sv; nếu thực sự cần RTL thì dừng báo Quân.
- Không đụng main, không mở PR, không ghi khóa/mật khẩu; không thêm attribution.
- PASS/FAIL/không biết phải tách riêng. Setup 50 MHz qua không đồng nghĩa M6 sạch.
- Sổ tay đã thêm L36 chưa commit; bài mới tiếp theo L37. Theo khuôn hiện tượng,
  vì sao, xung đột, lý thuyết, ví dụ, cách sửa, bài học; số nào cũng có lệnh.
- Các thay đổi chưa commit: SO-TAY-HOC.md, openlane/EXPERIMENTS.md,
  HANDOFF-M6.md, nna/config.json; reports/m6 của 04/05 và file bàn giao này.
- Chạy make check lint và python3 openlane/test_collect_reports.py.
- Cập nhật README, comparison, cuối CLOUD-HANDOFF.md, AI/NOTES.md;
  báo cáo 10 dòng đầu có KẾT QUẢ: PASS/FAIL, nêu rõ chưa kiểm.
- Ghi báo cáo cho Claude ở AI/_nhom/cho-claude/T031-ketqua.md, chuyển task sang
  Chờ Claude duyệt, gỡ khóa của mình. Chỉ Claude đánh dấu Đã duyệt.
- Kiểm kích thước trước khi stage reports; *.gz đã bị bỏ qua, không add -f.
  Giữ GDS/archive cục bộ cùng hash, không tuyên bố clone repo chứa GDS.
- Giữ quota đủ cho báo cáo và bàn giao; không mở một loạt lượt thử khi không còn
  đủ quota theo dõi/thu kết quả. Nếu không sửa sạch, báo đúng số và hướng còn lại.
