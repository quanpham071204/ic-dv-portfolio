# T031 — Tiếp nhận Claude và tiếp M6 Level 1 (2026-11-13)

KẾT QUẢ: FAIL — kiểm tra vật lý lượt 13 theo bộ metric hiện tại.
Nhận tại HEAD `8f2c25d`, nhánh `claude/keen-ptolemy-87e1d3`; giữ các file 11a/11b Claude chưa commit.
Đã đối chiếu 11a/11b, chạy 12/13 và thu kết quả cuối lượt 13; clock 20 ns, đủ 9 góc, không sửa RTL.
M6 toàn bộ chưa đóng: còn báo cáo power theo hoạt động MNIST, FPGA và phần Level 2 theo phạm vi được duyệt.
Chưa chạy: quét Fmax, gate-level simulation, tương đương netlist, silicon, Level 2.
Không chạy lại UVM/formal/1.000 ảnh vì RTL không đổi; không gọi các kết quả cũ là kiểm mới.
Chờ Claude duyệt; Codex không tự đánh dấu Đã duyệt.

| Lượt | Setup (ns) | Hold (ns) | Slew / cap | Antenna dây / chân | Cell (µm²) | Exit |
|---|---:|---:|---:|---:|---:|---:|
| 10 | +1.7165 | +0.0812 | 4 / 0 | 8 / 8 | 82039.9 | 2 |
| 11a | +0.6543 | +0.0454 | 0 / 0 | 4 / 6 | 83068.4 | 0 |
| 11b | +0.9713 | +0.0745 | 20 / 2 | 0 / 0 | 101121 | 2 |
| 12 | +0.5706 | +0.0452 | 0 / 0 | 3 / 3 | 87264.9 | không biết |
| 13 | +0.5667 | +0.0464 | 0 / 0 | 2 / 2 | 87517.7 | không biết |

Số setup/hold là xấu nhất trong 9 góc; DRC Magic/KLayout/routing và LVS
của các lượt trong bảng đều bằng 0 (kiểm trong summary.json).
Lượt 11a/11b là hai biến thể độc lập từ 10; xem EXPERIMENTS.md để biết
đúng cấu hình gốc. Lượt 11a exit 0 nhưng vẫn antenna 4 dây/6 chân.
Ước lượng Fmax từ slack không phải quét tần số; không dùng nó thay kết quả
STA đã kiểm ở 50 MHz. Số fanout được ghi riêng trong analysis.txt, không
nằm trong bộ metric chấp nhận hiện tại.

Đã làm:
- Nhận các script `analyze_run.py`, `run_variant.sh`, `test_analyze_run.py`
  Claude để lại; bổ sung kiểm đủ metric/góc/báo cáo, mã thoát và lỗi collector.
- Thêm test cho wrapper và các tình huống thiếu/mâu thuẫn bằng chứng.
- Cập nhật bảng so sánh, sổ L39–L42, nhật ký và tài liệu bàn giao.
- Lượt 12 lấy 11a làm nền: chỉ bật nhóm heuristic diode, ngưỡng 200 µm;
  giữ PNR 0,50 ns và signoff 0,75 ns. Không nới checker hay bỏ góc.
- Lượt 13 chỉ tăng GRT_ANTENNA_MARGIN từ 30% lên 60% so với 12.

Lệnh đã kiểm (từ SoC/):
- `make check lint`: mã 0, C ALL PASS, 300/300 so chéo, RV32 không thiếu
  symbol, spec/bài tập qua, lint NNA và SoC sạch.
- `python3 openlane/test_analyze_run.py`: 7 test methods PASS.
- `python3 openlane/test_collect_reports.py`: PASS.
- `python3 openlane/test_run_variant.py`: PASS (flow/collector/analyzer lỗi
  đều không trả thành công; tag cũ bị từ chối).
- `bash -n openlane/run_variant.sh openlane/run_nna.sh`: PASS.
- `python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-13 --check`:
  mã 1 (đúng kỳ vọng FAIL: antenna và mã flow chưa biết); xem analysis.txt.

Lỗi gặp và xử lý:
- Git Linux không đọc được đường dẫn worktree Windows; dùng git.exe.
  Git Windows/Docker cần quyền ngoài sandbox; chạy sau khi được cấp quyền.
- Test thêm metric null phát hiện lỗi tính min() của analyzer; sửa để vẫn
  báo thiếu dữ liệu, không đổi giá trị thiếu thành 0.
- Collector hoặc bước lưu cấu hình lỗi phải dừng wrapper; bổ sung xử lý
  mã thoát, giữ riêng mã flow để không lẫn với mã phân tích.
- Lượt 12: Codex sửa shell script khi nó đang chờ Docker, khiến Bash lỗi
  khi đọc tiếp. Wrapper trả 2, mã Docker gốc không được lưu: summary để
  null. Thu lại từ final/; không suy mã 0 từ dòng Flow complete. Lượt 13
  giữ nguyên runner suốt thời gian chạy. Bài học L41.

Bằng chứng: `reports/m6/run-13/summary.json`, `analysis.txt`, các báo cáo
STA, `resolved.json`, bản sao input/PNR/signoff, hash GDS trong artifacts.json.
Log đầy đủ và GDS nén giữ cục bộ (Git bỏ qua); không tuyên bố repo chứa GDS. Mã thoát lượt 12
không biết do lỗi wrapper, được giữ là null thay vì điền 0.
Trạng thái git workspace 261 trước/sau (file cục bộ, Git bỏ qua): `AI/T031-status-before.txt` và
`AI/T031-status-after.txt`; các thay đổi ngoài SoC/AI đã có sẵn, không sửa.

Khi tiếp quản lượt 13, wrapper không còn lưu `.exit`, container `--rm` đã mất.
`flow.log` có Flow complete và đủ final/, nhưng không suy mã 0 từ đó;
`command_exit_code` của cả 12/13 giữ null. Console log 13 dừng sớm, nên
không dùng nó để xác nhận hoàn tất (L42).

Chọn cấu hình 13 làm nền tái lập trong config.json, phục hồi PNR 0,50 ns
và đường dẫn dir::pnr.sdc; signoff giữ 0,75 ns. So với 12: antenna 3→2,
cell +252,8 µm², setup −0,0039 ns, hold +0,0012 ns. Chưa sạch.
Hai dây còn lại: _02503_ (tỉ số 1,10), _04480_ (1,07).
Fanout 204 chân được ghi riêng, chưa được chứng nhận bởi bộ chấp nhận này.
Không mở 14 hay Level 2. Snapshot phiên tiếp quản: AI/T031-status-resume-before.txt
và AI/T031-status-resume-after.txt (cục bộ, bỏ qua Git).
