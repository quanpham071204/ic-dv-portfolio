# T046 — rà độc lập bài thử từng net, Codex B

KẾT QUẢ: FAIL ở harness; chưa đủ phép đo để duyệt cơ chế Q1/Q2.

Ngày 2026-11-20. Đã đọc đề sửa vòng 2, prediction, báo cáo, nguồn chính xác từng lượt và bằng chứng thô. Báo cáo phản ánh đúng hai lỗi trước mutation và 14 mục CHƯA KIỂM. Không phát hiện số đo sau sửa bị bịa hoặc dùng số nền làm kết quả ECO. Kết luận rà cuối là **CANNOT-VERIFY** vì hai cơ chế chưa được thử tới bước chèn/route.

## Phạm vi và cách rà

Chỉ đọc file, băm bằng Python chuẩn, phân tích AST, tính lại hình học/điện từ JSON/TSV và phát lại sự kiện Docker đã lưu; không gọi Docker/OpenROAD/EDA, không chạy lại net, không sửa source/prediction và không commit. File duy nhất bên rà ghi là báo cáo rà này.

Nguồn đối chiếu chính:

- `AI/T046-THU1NET-DE.md`, `AI/T046-THU1NET-BAOCAO.md` và `SoC/reports/m6-l2/soc-T046/prediction.md`.
- `soc-T046-N1/` và `soc-T046-N2/`: `invocation.json`, `source-used/`, `commands.tcl`, `console.log`, `measurement.json`, `supervisor.json`, các `container-inspect-*.json`.
- `soc-T046-N2/parent-rcx-0-checks.rpt`, `parent-rcx-0-metrics.tsv`; `docker-events.jsonl`, `docker-event-audit.json`.

Các đường dẫn không ghi tiền tố ở trên nằm dưới `SoC/reports/m6-l2/soc-T046/`. Không lấy `offline-summary.json` thay cho đối chiếu nguồn thô.

## Kết quả đối chiếu

| Hạng mục | Rà độc lập |
|---|---|
| Cha d42 | Băm lại ODB hiện có khớp `0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4`; hai invocation cùng chọn d42 |
| Prediction trước chạy | SHA `adec977a0b900d768315ee7df65fa935f9c433c98b882df4e8338883288b2da4` khớp preflight và hai invocation; thời điểm đăng ký 03:19 UTC trước hai started 05:30/05:31 UTC |
| Tọa độ Q1 | Tự đọc hàng CSV bank7/dout0[7]: chân `(2690.110,2002.450)` µm; buf_1 `(2689.160,1985.600)` µm, MY; 14.965 µm, khớp đề |
| Nguồn từng lượt | Băm 8/8 input mỗi invocation; hai file Python trong `source-used/` khớp hash đã ghim của đúng lượt, dù source làm việc được sửa giữa Q1/Q2 |
| Container | Đúng digest `37c3bd4e…2624e`, `Memory=8589934592`, network none, nguồn/PDK read-only, lệnh có pull never; supervisor dùng flock |
| Một container/lần | Tự phát lại toàn bộ sự kiện container trong cửa sổ đã lưu, sắp theo timeNano: 2 start, 2 die, đỉnh active=1, cuối active=0; hai khoảng chạy không giao nhau |
| Kết thúc | Cả hai container exit1, OOMKilled=false, shutdown_confirmed=true, input_hashes_unchanged=true; không có lỗi cleanup ghi nhận |
| Chống ODB-0370 | Nguồn hai lượt không thêm dont_touch; Q2 lưu đủ 13 chân đều false và net không khóa. Q1 đã qua assert trước traceback nhưng thiếu bản kê chân đầy đủ |
| Số lượt | Một started/Q, hai container ID riêng; không có restart/retry trong sự kiện đã lưu |
| Mutation | Không có global_route/estimate_parasitics/detailed_route trong chuỗi lệnh thực. Hai traceback đều trước dbWire.destroy/dbInst.create; chưa có buffer/ODB ECO được xác nhận |

Q1 container kết thúc `05:30:36.806396619Z`; Q2 bắt đầu theo Docker inspect `05:31:56.450216548Z`. Q2 chỉ đọc lại d42, không lấy `failure.odb` của Q1 làm cha. Hai `failure.odb` là đầu ra chẩn đoán, không được đánh dấu đạt.

## Hai lỗi chặn và ý nghĩa

1. Q1 log có `[ERROR STA-0564] report_units positional arguments not supported` rồi Python tiếp tục; lỗi terminal là thiếu `dbWireDecoder.getPoint_ext`. Báo cáo nêu đủ cả hai. Việc `evalTclString` không tự ngắt đã được xử lý bằng Tcl catch rõ trong source Q2; snapshot source Q1 được giữ theo hash. Không chạy lại Q1.
2. Q2 gãy tại `block.getDb().findMaster(MASTER)` vì Python dbBlock không có getDb. Chưa chọn site/chèn repeater/GRT. Không sửa rồi chạy lại Q2.

Trong rà trước chạy, bên rà đã bắt lỗi Tcl nội suy tên bus và đề nghị bảo vệ các dây còn lại, giữ flock qua lỗi cleanup. Đối chiếu unit test nguồn đúng commit từng cho thấy tên getPoint_ext, nhưng điều đó không xác minh được Python binding thực trong image; lượt Q1 đã chứng minh giới hạn này. Rà tĩnh cũng không bắt được lỗi dbBlock.getDb trước Q2. Các phần source sau điểm gãy, gồm DRT với dây FIXED và khôi phục dbWire, **chưa được kiểm bằng binary thực**.

Hai lỗi thuộc harness, không phải bằng chứng macro không có pin access hoặc repeater không cắt được dây. Chưa có cơ sở chấm dự đoán vật lý SAI, gọi DRT sạch, hoặc mở ECO tiếp.

## Số nền Q2 kiểm lại được

Tính lại từ bbox chân: HPWL tâm chân **483.370 µm**. Dây decoder: **638.340 µm met1 + 600.680 µm met2 = 1239.020 µm**, 25 via. Tensor bank5 có bbox y=2001.920..2418.460 µm; toàn bộ **12 tải ở Bắc** (11 diode và wire1563/A), driver `_36213_/X` ở Nam; không có tải Nam. Bảng 13 chân/location/rise-fall trong BAOCAO khớp JSON/TSV.

TSV nền cho Cwire **0.19309079617342573 pF**, Cpin **0.013202001205572453 pF**, Ctotal **0.20629280076712997 pF**. Report check cap driver **0.20629280805587769 pF**; sai khác chữ số cuối nằm ở biểu diễn số/đổi đơn vị. Slew lớn nhất tại wire1563/A: rise **0.9902625386359887 ns**, fall **0.6215412073906634 ns**. Đây là d42 với SPEF max có sẵn, không phải kết quả RCX mới hay hai đoạn sau chèn.

Đếm lại bảng dự đoán BAOCAO: **14/14 hàng CHƯA KIỂM**, giữ đủ ngưỡng Q1 ≤0.027560 pF + DRT sạch, Q2 mỗi guide <680 µm, cùng cổng ≥150 slew và ≥150 cap toàn chip. Đề cho phép estimate_parasitics -global_routing, nhưng cả hai lượt chưa tới lệnh này. Không có đo cap/slew/guide/DRT sau sửa để duyệt cơ chế, không nâng (e).

Đã hết ngân sách một lượt/Q của đề hiện tại. Giữ T042-d và chuyển quyết định cuối cho Claude + Quân; không tự mở lượt mới. Bản báo cáo phù hợp bằng chứng đã lưu, còn kết quả vật lý được hỏi thì không xác minh được.

THU1NET-REVIEW: CANNOT-VERIFY
