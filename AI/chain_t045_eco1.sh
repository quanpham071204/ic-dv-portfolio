#!/usr/bin/env bash
# T045 ECO 1 chain: A fixes DE and prepares -> B reviews -> (T045-FINAL: PASS) A runs ECO 1 once. Stops on any failure.
set -u
cd ~/soc-teleport || exit 1
LOG=~/t045-chain.log
BR=claude/keen-ptolemy-87e1d3
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
[ "$(git rev-parse --abbrev-ref HEAD)" = "$BR" ] || { say "wrong branch"; exit 1; }
[ -z "$(docker ps -q)" ] || { say "containers running, abort"; exit 1; }
if [ -n "$(git status --short -- AI/T045-RASOAT-DE.md)" ]; then
  git add AI/T045-RASOAT-DE.md && git commit -m "AI: T045 review of task draft (codexB)" >>"$LOG" 2>&1 || { say "commit review failed"; exit 1; }
fi
git fetch origin "$BR" >/dev/null 2>&1 && git merge --no-edit FETCH_HEAD >>"$LOG" 2>&1 || { say "merge failed"; exit 1; }
grep -q 'Cập nhật yêu cầu, Claude' AI/T045-YEUCAU.md || { say "requirement update missing; abort"; exit 1; }
git push origin "$BR" >>"$LOG" 2>&1 || { say "initial push failed"; exit 1; }
say "start at $(git rev-parse --short HEAD)"

P1='Đọc AI/AGENTS.md, AI/T045-YEUCAU.md (toàn bộ, kể cả mục Cập nhật yêu cầu của Claude cuối file), AI/T045-DE.md, AI/T045-RASOAT-DE.md (bản rà FAIL của Codex B), AI/T044-H1-BAOCAO.md mục 12 đến 15, L60 đến L62 trong SoC/reports SoC/SO-TAY-HOC.md, và mã trong SoC/reports/m6-l2/soc-T044-H1/source-probe2/. Việc: (1) sửa AI/T045-DE.md theo từng phát hiện của bản rà: cha mới là ODB stage 07 ngay trước OpenROAD.FillInsertion (dùng băm B đã ghi), số nền điện đo lại bằng một lượt RCX/STA đối chứng trên cha mới, ngân sách chỉ ECO 1, ghi bảng đối chiếu từng phát hiện đã sửa; (2) chuẩn bị gói chạy ECO 1 trong SoC/reports/m6-l2/soc-T045/ và SoC/openlane/soc nếu cần: runner, config, tag soc-T045-1, entry, allocation (chặn rà độc lập còn bật), prediction.md cho ECO 1 với khoảng rộng như đề, manifest băm; supervisor phải chạy tách khỏi phiên công cụ (setsid hoặc nohup) và có thể dò lại bằng PID, khóa flock gắn với container (L62); (3) CỔNG MỚI phải được chạy thử trên dữ liệu đã lưu của Probe 2 (báo cáo STA đã có) và không được sập khi tập tên chân khác nhau mà phải ghi không so sánh được kèm danh sách chênh (L61), lưu kết quả thử; (4) chạy regression. Không đổi các giá trị thí nghiệm của đề (46 net con thuộc 315, các tham số giữ nguyên). KHÔNG Docker/OpenLane/OpenROAD/Probe/Magic. Commit cục bộ trên nhánh claude/keen-ptolemy-87e1d3, KHÔNG push, không dòng ghi công AI trong thông điệp commit, committer time trước started. Tiếng Việt, nêu riêng đã kiểm và chưa kiểm.'
say "step1 codexA fix DE and prepare"
codexA exec -s danger-full-access -c model_reasoning_effort='"high"' "$P1" </dev/null >>"$LOG" 2>&1 || { say "step1 failed"; exit 1; }
[ -z "$(git status --short -- AI SoC/reports/m6-l2/soc-T045 | grep -v '^??')" ] || { say "step1 left uncommitted tracked changes"; exit 1; }
git push origin "$BR" >>"$LOG" 2>&1 || { say "push1 failed"; exit 1; }
say "step1 pushed at $(git rev-parse --short HEAD)"

P2='Đọc AI/AGENTS.md, AI/T045-YEUCAU.md (kể cả Cập nhật yêu cầu của Claude), AI/T045-DE.md (bản đã sửa), AI/T045-RASOAT-DE.md (bản rà cũ của bạn, giữ nguyên) và mục mới nhất của AI/T045-RASOAT-DE.md nếu có. Rà độc lập chỉ đọc việc chuẩn bị ECO 1: xem diff của commit mới nhất; kiểm đề đã sửa đủ từng phát hiện FAIL cũ (cha stage 07 băm đúng, số nền điện đo lại, ngân sách chỉ ECO 1); runner, config, tag soc-T045-1, entry, allocation, manifest nhất quán; một thay đổi so với cha (46 net con thuộc 315) và các tham số giữ nguyên; cổng mới đã thử trên dữ liệu đã lưu và không sập khi tập tên khác nhau; supervisor chạy tách phiên, khóa gắn container, ngưỡng C5 dựa vào swap đã dùng trên 14 GiB và RAM khả dụng dưới 1 GiB; dự báo có khoảng và nằm trong commit trước started; không assert nào bị gỡ. Chạy regression trong bộ nhớ nếu an toàn. Tìm lỗi chặn. NỐI THÊM mục Rà chuẩn bị ECO 1 vào cuối AI/T045-RASOAT-DE.md (không ghi đè) và dòng CUỐI CÙNG của file phải đúng một trong hai: T045-FINAL: PASS hoặc T045-FINAL: FAIL. Không sửa file khác, không Docker/OpenLane/OpenROAD, không commit. Tiếng Việt, nêu riêng đã kiểm và chưa kiểm.'
say "step2 codexB review"
codexB exec -s danger-full-access -c model_reasoning_effort='"high"' "$P2" </dev/null >>"$LOG" 2>&1 || { say "step2 failed"; exit 1; }
git add AI/T045-RASOAT-DE.md && git commit -m "AI: T045 ECO 1 pre-run review (codexB)" >>"$LOG" 2>&1 || { say "commit2 failed"; exit 1; }
git push origin "$BR" >>"$LOG" 2>&1 || { say "push2 failed"; exit 1; }
if ! tail -n 3 AI/T045-RASOAT-DE.md | grep -q '^T045-FINAL: PASS'; then say "T045-FINAL is not PASS: stop for Claude review"; exit 2; fi
say "T045-FINAL PASS"

P3='Đọc AI/AGENTS.md, AI/T045-YEUCAU.md, AI/T045-DE.md, AI/T045-RASOAT-DE.md (T045-FINAL: PASS ở cuối) và AI/T045-BAOCAO.md nếu có. ECO 1 đã được rà PASS. Làm theo thứ tự: (1) refresh manifest bằng đường refresh của gói, gỡ chặn rà độc lập trong allocation (đúng một thay đổi, căn cứ T045-FINAL: PASS), không đổi source hay prediction; (2) commit cục bộ trên nhánh claude/keen-ptolemy-87e1d3 (không push, không dòng ghi công AI), committer time trước started; (3) kiểm docker ps trống và free -g, rồi chạy ĐÚNG MỘT ECO 1 (tag soc-T045-1) bằng runner của gói tại gốc repo; supervisor phải được khởi động tách khỏi phiên công cụ bằng setsid hoặc nohup, ghi PID vào thư mục kết quả; sau đó chờ container dừng bằng một vòng lặp rẻ (sleep 60), không đọc log liên tục; (4) khi kết thúc, ghi kết quả thật vào AI/T045-BAOCAO.md, nêu riêng đã kiểm và chưa kiểm, mọi số sau điểm gãy là CHƯA KIỂM, chấm từng hàng dự báo ĐÚNG/SAI/CHƯA KIỂM; không commit thư mục runtime, ODB hay log thô lớn hơn 1 MB. KHÔNG chạy ECO 2, flow đầy đủ, H2, H3 hay Magic. Nếu bước nào bị chặn hay mâu thuẫn thì dừng và báo. Tiếng Việt.'
say "step3 codexA run ECO 1"
codexA exec -s danger-full-access -c model_reasoning_effort='"high"' "$P3" </dev/null >>"$LOG" 2>&1
say "step3 finished exit=$?; results not pushed: leave for Claude review"
exit 0
