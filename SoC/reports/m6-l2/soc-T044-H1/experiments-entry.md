# T044-H1 — đăng ký cô lập chờ tích hợp

TRẠNG THÁI: CHƯA TÍCH HỢP vào SoC/openlane/soc/EXPERIMENTS.md.
Entry này chỉ thành đăng ký có hiệu lực khi có quyết định điều phối chấp
nhận entry cô lập theo mục 7 đề merged; xem allocation.json khi được cấp.

Tag duy nhất: `soc-T044-H1-1`, vai trò Probe 1, cha T042-d stage42.
Thay đổi: đúng module mục 4 merged (P2, khóa PLACED→FIRM từng cell,
dont-touch 269 driver và 34.727 net tín hiệu/clock ngoài target).
Giữ 269 target, margin40/40, length0, displacement225; một repair điện.
Dự báo và ngưỡng: prediction.md, bản sao nguyên mục 5.2; manifest.json
băm cha/nguồn thực dùng. Không dùng số sau điểm gãy để chấm điện.

Invocation dự kiến: `bash SoC/reports/m6-l2/soc-T044-H1/source/run_t044_h1.sh` tại gốc repo.
Supervisor giữ flock ~/.openlane.lock suốt đời container, nguồn :ro,
--network=none --pull=never --memory=8g. Chỉ output runtime/ ghi được.
Nếu RAM khả dụng <1 GiB và swap dùng >14 GiB thì dừng container của lượt.
Không restart tag; không fallback guide/GRT, không Probe2/full/Magic.

Kết quả thực tế được nối vào AI/T044-H1-BAOCAO.md, không sửa prediction.
HEAD/committer/start/exit ở soc-T044-H1-1/invocation.json sau khi được chạy.
Ngân sách hướng chỉ trừ khi bắt đầu init/repair/place/route; phép đo chỉ
đọc không tính. Chưa xác nhận tổng ngân sách toàn T044 từ sổ điều phối.
