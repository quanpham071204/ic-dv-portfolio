#!/usr/bin/env bash
# T044 H1 Probe 2 chain: A prepares re-scoped gate -> B reviews -> (P2-FINAL: PASS) A runs probe 2. Stops on any failure.
set -u
cd ~/soc-teleport || exit 1
LOG=~/t044-chain-p2.log
BR=claude/keen-ptolemy-87e1d3
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
[ "$(git rev-parse --abbrev-ref HEAD)" = "$BR" ] || { say "wrong branch"; exit 1; }
[ -z "$(docker ps -q)" ] || { say "containers running, abort"; exit 1; }
git fetch origin "$BR" >/dev/null 2>&1 && git merge --no-edit FETCH_HEAD >>"$LOG" 2>&1 || { say "merge failed"; exit 1; }
grep -q 'Probe 2 với phạm vi trình lại' AI/T044-H1-RASOAT-DE.md || { say "decision block missing; abort"; exit 1; }
say "start at $(git rev-parse --short HEAD)"

P1='Đọc AI/AGENTS.md, AI/T044-H1-DE-merged.md, AI/T044-H1-RASOAT-DE.md (đặc biệt mục Quyết định sau Probe 1 cuối file với P2.1 đến P2.5, và C1 đến C7, B3), AI/T044-H1-RASOAT-CHAY.md và AI/T044-H1-BAOCAO.md mục 12. Chuẩn bị Probe 2 (tag soc-T044-H1-2) đúng như quyết định: (1) đổi cổng post-drt từ abort khi wire net bảo vệ đổi sang ghi nhận (tên, số lượng, clock hay không, so với 101 của Probe 1); (2) giữ mọi cổng cứng khác như P2.2; (3) thêm cổng điện cuối theo P2.3 vào audit và collector; (4) viết prediction.md mới cho Probe 2 với dự báo có số theo P2.4 (giữ nguyên bảng 5.2 cũ và thêm số net đổi wire, số chân vi phạm mới), không sửa prediction.md của Probe 1; (5) tạo config, tag, entry, allocation (isolated_entry_accepted theo quyết định, chặn rà độc lập Probe 2 còn bật) và manifest mới; không đổi tham số điện hay chuỗi. Chạy regression (thêm ca kiểm cho cổng mới: wire đổi được ghi nhận, vi phạm điện mới bị chặn, cổng cứng vẫn chặn). Ghi rõ trong BAOCAO cổng nào đã nới, vì sao, cổng nào thay vào. KHÔNG Docker/OpenLane/OpenROAD/Probe/Magic. Commit trên nhánh claude/keen-ptolemy-87e1d3, KHÔNG push, không dòng ghi công AI. Tiếng Việt, nêu riêng đã kiểm và chưa kiểm.'
say "step1 codexA prepare"
codexA exec -s danger-full-access -c model_reasoning_effort='"high"' "$P1" </dev/null >>"$LOG" 2>&1 || { say "step1 failed"; exit 1; }
[ -z "$(git status --short -- AI SoC/reports/m6-l2/soc-T044-H1 | grep -v '^??')" ] || { say "step1 left uncommitted tracked changes"; exit 1; }
git push origin "$BR" >>"$LOG" 2>&1 || { say "push1 failed"; exit 1; }
say "step1 pushed at $(git rev-parse --short HEAD)"

P2='Đọc AI/AGENTS.md, AI/T044-H1-RASOAT-DE.md (Quyết định sau Probe 1, P2.1 đến P2.5), AI/T044-H1-RASOAT-CHAY.md và mục mới nhất của AI/T044-H1-BAOCAO.md. Rà độc lập chỉ đọc việc chuẩn bị Probe 2: xem diff của commit mới nhất trên source, prediction (mới, của Probe 2), allocation, manifest, regression. Kiểm: cổng wire đã đổi từ abort sang ghi nhận đúng và không nới gì khác; mọi cổng cứng P2.2 còn nguyên; cổng điện cuối P2.3 triển khai đúng, đếm theo tên chân; dự báo có số và nằm trong commit trước started; tag, entry, allocation, manifest nhất quán; một thay đổi so với Probe 1 ngoài cổng; không assert nào bị gỡ; nêu rõ cổng nào nới và cổng nào thay vào. Chạy regression trong bộ nhớ nếu an toàn. Tìm lỗi chặn. NỐI THÊM mục Rà Probe 2 vào cuối AI/T044-H1-RASOAT-CHAY.md (không ghi đè) và dòng CUỐI CÙNG của file phải đúng một trong hai: P2-FINAL: PASS hoặc P2-FINAL: FAIL. Không sửa file khác, không Docker/OpenLane, không commit. Tiếng Việt, nêu riêng đã kiểm và chưa kiểm.'
say "step2 codexB review"
codexB exec -c model_reasoning_effort='"high"' "$P2" </dev/null >>"$LOG" 2>&1 || { say "step2 failed"; exit 1; }
git add AI/T044-H1-RASOAT-CHAY.md && git commit -m "AI: T044 H1 probe 2 pre-run review (codexB)" >>"$LOG" 2>&1 || { say "commit2 failed"; exit 1; }
git push origin "$BR" >>"$LOG" 2>&1 || { say "push2 failed"; exit 1; }
if ! tail -n 3 AI/T044-H1-RASOAT-CHAY.md | grep -q '^P2-FINAL: PASS'; then say "P2-FINAL is not PASS: stop for Claude review"; exit 2; fi
say "P2-FINAL PASS"

P3='Đọc AI/AGENTS.md, AI/T044-H1-RASOAT-DE.md (quyết định của Claude gồm P2.1 đến P2.5), AI/T044-H1-RASOAT-CHAY.md (P2-FINAL: PASS ở cuối) và AI/T044-H1-BAOCAO.md. Probe 2 đã được rà PASS. Làm theo thứ tự: (1) refresh manifest bằng đường refresh đã sửa, gỡ chặn rà độc lập Probe 2 trong allocation (đúng một thay đổi, căn cứ P2-FINAL: PASS), không đổi source hay prediction; (2) commit cục bộ trên nhánh claude/keen-ptolemy-87e1d3 (không push, không dòng ghi công AI), committer time trước started; (3) kiểm docker ps trống, free -g, rồi chạy ĐÚNG MỘT Probe 2 (tag soc-T044-H1-2) bằng runner của Probe 2 tại gốc repo; supervisor tự giữ flock, giới hạn tài nguyên và dừng theo C5; (4) khi kết thúc ghi kết quả thật vào AI/T044-H1-BAOCAO.md, nêu riêng đã kiểm và chưa kiểm, mọi số sau điểm gãy là CHƯA KIỂM, chấm từng hàng dự báo ĐÚNG/SAI/CHƯA KIỂM; không commit thư mục runtime hay log thô lớn hơn 1 MB. KHÔNG chạy Probe 3, flow đầy đủ, H2, H3 hay Magic. Nếu bước nào bị chặn hay mâu thuẫn thì dừng và báo. Tiếng Việt.'
say "step3 codexA probe 2"
codexA exec -s danger-full-access -c model_reasoning_effort='"high"' "$P3" </dev/null >>"$LOG" 2>&1
say "step3 finished exit=$?; results not pushed: leave for Claude review"
exit 0
