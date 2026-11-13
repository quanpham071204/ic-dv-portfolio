> Mới nhất: lượt 14 đã thu, vật lý PASS, flow exit 0; không còn flow chạy.
> Xem T031-M6-KETQUA.md; nội dung dưới là lịch sử.

> Đã xử lý checkpoint: thu xong final lượt 13, antenna 2/2 nên FAIL;
> mã thoát gốc không biết. Không mở lượt mới. Xem T031-M6-KETQUA.md.
> Nội dung dưới là lịch sử bàn giao lúc flow còn chạy.

# Checkpoint T031 — Codex, 2026-11-13

Quân yêu cầu: chạy xong lượt 13 đang chạy rồi báo cáo final, không mở lượt mới.
Đang chạy: `bash openlane/run_variant.sh 13 openlane/nna/variant-13.json`.
HEAD nhận từ Claude: 8f2c25d. Nhánh claude/keen-ptolemy-87e1d3.
Codex bàn giao theo yêu cầu Quân; AI tiếp quản cần nhận khóa T031 trong
D:/Hoc/261/AI/_nhom/LOCK.md trước khi sửa. Flow nền vẫn đang ghi kết quả.

Lượt 12: final/ có, setup +0.5706 ns, hold +0.0452 ns, slew/cap/DRC/LVS 0,
antenna 3 net/3 pin. Mã flow KHÔNG BIẾT: Codex sửa runner khi đang chạy,
Bash lỗi khi đọc tiếp (wrapper exit 2); đã thu trực tiếp, summary ghi null.
Lỗi và xử lý ghi trong SO-TAY-HOC.md L41 và openlane-12-wrapper-error.txt.
Lượt 13 chỉ đổi GRT_ANTENNA_MARGIN từ 30 lên 60 so với 12.
Giữ PNR 0.50 ns, signoff 0.75 ns, clock 20 ns; không sửa RTL.

Việc phiên tiếp theo:
1. Kiểm `docker ps`, đừng chạy lại flow. Log SoC/reports/m6/openlane-13.log;
   kết quả ở SoC/openlane/nna/runs/m6-50mhz-13/.
2. Chờ wrapper hiện tại lưu openlane-13.exit và run-13/summary.json + analysis.txt.
   Nếu wrapper mất: thu trực tiếp bằng collect_reports.py, không đoán mã exit.
   KHÔNG sửa run_variant.sh hay cấu hình/SDC mà flow đang dùng khi chưa xong.
3. Chốt báo cáo, không mở 14. Bản NHÁP script tạo báo cáo được giữ tại
   AI/T031-close-docs-draft.py (chưa chạy); đọc trước, sửa theo kết quả thật,
   rồi có thể chạy từ gốc worktree: python3 AI/T031-close-docs-draft.py 13. Rà lại
   báo cáo AI/T031-M6-KETQUA.md, README, sổ. Script có thể cần chỉnh theo
   kết quả thật. Các file bàn giao cũ vẫn chứa lịch sử, checkpoint này mới hơn.
4. Ghi kết quả 13 vào EXPERIMENTS.md, tái tạo comparison.md, chọn cấu hình
   mặc định từ 12 hoặc 13 theo số liệu. Khi chọn phải phục hồi PNR 0.50 ns
   từ báo cáo sang pnr.sdc và đổi đường dẫn config sang dir::pnr.sdc.
5. Tests đã qua: make check lint; analyzer 7 test; collector; runner lỗi
   flow/collector/analyzer và tag lặp. RTL giữ nguyên. Không cần chạy lại
   UVM/formal/1.000 ảnh cho thay đổi cấu hình/giám sát này.
6. Kiểm diff/size, commit/push nhánh này được T031 cho phép. Không main/PR.
   Giữ các file Claude chưa commit (11a/11b và script mới). Không add GDS/gz.
7. Lưu git status trước/sau workspace D:/Hoc/261, cập nhật kết quả vào
   AI/_nhom/cho-claude/T031-ketqua.md và TASKS, gỡ khóa của chính Codex.
   Ghi Chờ Claude duyệt; không tự đánh dấu Đã duyệt.

Sổ đã thêm L39–L41, AI/NOTES đã cập nhật. Các snapshot status trước/sau
được AI/.gitignore bỏ qua (bằng chứng cục bộ). Báo cáo vật lý đạt nếu tất cả
metric sạch và mã flow thật 0; M6 toàn bộ vẫn còn power/FPGA/Level 2.

## Trạng thái tại lúc xuất checkpoint

- Container run-13: `39b44f0148d3`, chạy khoảng 10 phút tại lần kiểm cuối,
  đang detailed routing. Chưa có `openlane-13.exit` hay `run-13/summary.json`.
- Session unified exec của phiên này: 80914 (wrapper 13). AI khác ưu tiên
  đọc Docker/log/file; không phụ thuộc session ID có còn truy cập được không.
- Toàn bộ sửa của Codex CHƯA commit/push. Nhánh đang ahead 1 là commit
  `8f2c25d` Claude để lại, không phải commit của Codex. Không xóa file chưa track.
- `AI/T031-M6-KETQUA.md`, README và các HANDOFF cũ chưa được chốt mới;
  checkpoint này là nguồn tiếp quản hiện tại. Script nháp chỉ là trợ giúp,
  không phải kết luận đã kiểm.
- Trong các file bàn giao đã đọc, Claude có setup và ghi chú đến 11a/11b;
  cấu hình 12 và 13 là Codex chọn, không phải đề bài riêng của Claude.

## Lệnh tiếp quản tối thiểu (từ SoC/ trong WSL)

```sh
docker ps --format '{{.ID}} {{.Status}} {{.Command}}'
tail -n 30 reports/m6/openlane-13.log
# Sau khi flow kết thúc và wrapper thu xong:
cat reports/m6/openlane-13.exit
cat reports/m6/run-13/summary.json
python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-13 --check
```

Nếu wrapper không thu được, mà final/metrics.json có: chạy collector trực
 tiếp. Chỉ thêm `--command-exit-code N` nếu đọc được mã thật từ file .exit;
không có thì bỏ tùy chọn để lưu null. Nếu không có final/, tìm state_out.json
của bước `*-misc-reportmanufacturability` rồi truyền bằng `--state`.
Không lấy state của bước trung gian để kết luận signoff.

```sh
python3 openlane/collect_reports.py openlane/nna/runs/m6-50mhz-13 reports/m6/run-13
python3 openlane/compare_reports.py > reports/m6/comparison.md
```

Khi báo final cho Quân: nêu kết luận, bảng 11a/11b/12/13, setup/hold từng
lượt, slew/cap/antenna, DRC/LVS, diện tích, mã thoát thật; liệt kê lỗi và
phần chưa kiểm. Không mở lượt 14, không mở Level 2. Không tự đóng M6.
