#!/usr/bin/env bash
# T045 fix-and-run: A fixes E1/E2 -> B re-reviews narrowly -> (T045-FINAL: PASS) A runs ECO 1 once. Stops on any failure.
set -u
cd ~/soc-teleport || exit 1
LOG=~/t045-chain-fix.log
BR=claude/keen-ptolemy-87e1d3
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
[ "$(git rev-parse --abbrev-ref HEAD)" = "$BR" ] || { say "wrong branch"; exit 1; }
[ -z "$(docker ps -q)" ] || { say "containers running, abort"; exit 1; }
git fetch origin "$BR" >/dev/null 2>&1 && git merge --no-edit FETCH_HEAD >>"$LOG" 2>&1 || { say "merge failed"; exit 1; }
grep -q 'Cập nhật yêu cầu lần 2, Claude' AI/T045-YEUCAU.md || { say "requirement update 2 missing; abort"; exit 1; }
say "start at $(git rev-parse --short HEAD)"

P1='Đọc AI/AGENTS.md, AI/T045-YEUCAU.md (toàn bộ, kể cả hai mục Cập nhật yêu cầu của Claude), AI/T045-DE.md, mục 9 cuối AI/T045-RASOAT-DE.md (T045-FINAL: FAIL, lỗi chặn E1 và E2) và gói chuẩn bị trong SoC/reports/m6-l2/soc-T045/ và SoC/reports/m6-l2/soc-T044-H1/source-probe2/. Sửa ĐÚNG hai lỗi, không làm gì khác: (E1) áp dụng chính sách manifest của Cập nhật yêu cầu lần 2: bỏ các tài liệu rà và quyết định (AI/T045-RASOAT-DE.md, AI/T045-RASOAT.md, AI/T045-YEUCAU.md, AI/T045-DE.md, AI/T045-BAOCAO.md) khỏi tập đầu vào đóng băng của manifest, ghi hash của chúng vào invocation.json lúc bắt đầu chạy, thống nhất tên file rà trong manifest_t045.py và allocation.json, giữ đóng băng nguồn, config, prediction.md, hash ODB cha; thêm ca regression chạy đúng đường file thật; (E2) phục hồi kiểm tương đương assert not any dont_touch của load trên snapshot cha trước khi khóa, thêm ca mutation đặt dont_touch lên một load không thuộc tập driver phải FAIL có tên. Tạo lại manifest. Chạy regression đầy đủ. KHÔNG đổi thay đổi cô lập (46 net con thuộc 315), tham số, cha stage 07, dự báo hay ngân sách. KHÔNG Docker/OpenLane/OpenROAD/Probe/Magic. Nối mục mới vào AI/T045-BAOCAO.md nêu riêng đã kiểm và chưa kiểm. Commit cục bộ trên nhánh claude/keen-ptolemy-87e1d3, KHÔNG push, không dòng ghi công AI trong thông điệp commit. Tiếng Việt.'
say "step1 codexA fix E1 E2"
codexA exec -s danger-full-access -c model_reasoning_effort='"high"' "$P1" </dev/null >>"$LOG" 2>&1 || { say "step1 failed"; exit 1; }
[ -z "$(git status --short -- AI SoC/reports/m6-l2/soc-T045 | grep -v '^??')" ] || { say "step1 left uncommitted tracked changes"; exit 1; }
git push origin "$BR" >>"$LOG" 2>&1 || { say "push1 failed"; exit 1; }
say "step1 pushed at $(git rev-parse --short HEAD)"

P2='Đọc AI/AGENTS.md, AI/T045-YEUCAU.md (kể cả hai mục Cập nhật yêu cầu của Claude), AI/T045-DE.md và AI/T045-RASOAT-DE.md (bản rà cũ của bạn, giữ nguyên, mục 9 FAIL với E1 và E2). Rà lại HẸP chỉ đọc việc sửa E1 và E2: xem diff của commit mới nhất; kiểm chính sách manifest mới đúng như Cập nhật yêu cầu lần 2 (tài liệu rà và quyết định không đóng băng, hash của chúng được ghi vào invocation.json lúc chạy, nguồn config prediction và hash ODB cha vẫn đóng băng); chạy lại ca tái hiện E1 bằng đường file thật trong RAM (nối kết luận vào file rà không làm refresh sập; đổi source hay prediction hay hash ODB cha vẫn bị chặn); kiểm kiểm tra dont_touch của load đã phục hồi và ca mutation FAIL có tên; kiểm không có assert nào bị gỡ và không đổi gì ngoài hai lỗi. Chạy regression trong bộ nhớ nếu an toàn. NỐI THÊM mục Rà lại E1 và E2 vào cuối AI/T045-RASOAT-DE.md (không ghi đè) và dòng CUỐI CÙNG của file phải đúng một trong hai: T045-FINAL: PASS hoặc T045-FINAL: FAIL. Không sửa file khác, không Docker/OpenLane/OpenROAD, không commit. Tiếng Việt, nêu riêng đã kiểm và chưa kiểm.'
say "step2 codexB re-review"
codexB exec -s danger-full-access -c model_reasoning_effort='"high"' "$P2" </dev/null >>"$LOG" 2>&1 || { say "step2 failed"; exit 1; }
git add AI/T045-RASOAT-DE.md && git commit -m "AI: T045 ECO 1 re-review of E1 E2 fix (codexB)" >>"$LOG" 2>&1 || { say "commit2 failed"; exit 1; }
git push origin "$BR" >>"$LOG" 2>&1 || { say "push2 failed"; exit 1; }
if ! tail -n 3 AI/T045-RASOAT-DE.md | grep -q '^T045-FINAL: PASS'; then say "T045-FINAL is not PASS: stop for Claude review"; exit 2; fi
say "T045-FINAL PASS"

P3='Đọc AI/AGENTS.md, AI/T045-YEUCAU.md, AI/T045-DE.md, AI/T045-RASOAT-DE.md (T045-FINAL: PASS ở cuối) và AI/T045-BAOCAO.md. ECO 1 đã được rà PASS. Làm theo thứ tự: (1) refresh manifest bằng đường refresh đã sửa (chính sách mới: tài liệu rà không đóng băng), gỡ chặn rà độc lập trong allocation (đúng một thay đổi, căn cứ T045-FINAL: PASS), không đổi source hay prediction; (2) commit cục bộ trên nhánh claude/keen-ptolemy-87e1d3 (không push, không dòng ghi công AI), committer time trước started; (3) kiểm docker ps trống và free -g, rồi chạy ĐÚNG MỘT ECO 1 (tag soc-T045-1) bằng runner của gói tại gốc repo; supervisor phải được khởi động tách khỏi phiên công cụ bằng setsid hoặc nohup, ghi PID vào thư mục kết quả; sau đó chờ container dừng bằng vòng lặp rẻ (sleep 60), không đọc log liên tục; (4) khi kết thúc, ghi kết quả thật vào AI/T045-BAOCAO.md, nêu riêng đã kiểm và chưa kiểm, mọi số sau điểm gãy là CHƯA KIỂM, chấm từng hàng dự báo ĐÚNG/SAI/CHƯA KIỂM; không commit thư mục runtime, ODB hay log thô lớn hơn 1 MB. KHÔNG chạy ECO 2, flow đầy đủ, H2, H3 hay Magic. Nếu bước nào bị chặn hay mâu thuẫn thì dừng và báo. Tiếng Việt.'
say "step3 codexA run ECO 1"
codexA exec -s danger-full-access -c model_reasoning_effort='"high"' "$P3" </dev/null >>"$LOG" 2>&1
say "step3 finished exit=$?; results not pushed: leave for Claude review"
exit 0
