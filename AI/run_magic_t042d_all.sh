#!/usr/bin/env bash
# Magic DRC on the exact T042-d GDS, one go: Codex B prepares and launches a detached run -> wait -> agy collects -> agy2 reviews -> push.
# Machine must be otherwise idle (one container, ~2 h, ~25 GB RAM + swap).
set -u
cd ~/soc-teleport || exit 1
BR=claude/keen-ptolemy-87e1d3
D=SoC/reports/m6-l2/soc-T042/magic-d-20261119
LOG=~/t042d-magic-all.log
MODEL=${AGY_MODEL:-gemini-4-argon-high}
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }

[ "$(git rev-parse --abbrev-ref HEAD)" = "$BR" ] || { say "wrong branch"; exit 1; }
git fetch origin "$BR" >/dev/null 2>&1 && git merge --no-edit FETCH_HEAD >>"$LOG" 2>&1 || { say "merge failed"; exit 1; }
[ -z "$(docker ps -q)" ] || { say "containers running, abort (machine must be idle)"; exit 1; }
[ ! -e "$D/CONTAINER" ] || { say "$D/CONTAINER exists: tag already used, pick a new dir"; exit 1; }
command -v agy2 >/dev/null || { say "agy2 wrapper missing"; exit 1; }
agy models 2>/dev/null | grep -q "$MODEL" || { say "agy model $MODEL not listed"; exit 1; }
free -g | sed -n 1,2p | tee -a "$LOG"

PB=$(mktemp)
cat >"$PB" <<'EOP'
Đọc AI/AGENTS.md, L54 và mục 06L trong SoC/SO-TAY-HOC.md, mục Magic cuối AI/T042-BAOCAO.md (hai lần chạy trước), và bộ script cũ trong SoC/reports/m6-l2/soc-T042/magic-d-20261118/ (check.tcl, classify.py, container.py, monitor.py, supervise.py, reference-drc.tcl, reference-wrapper.tcl và các file kèm). Việc: chạy Magic DRC ngoài macro trên ĐÚNG GDS lượt d của T042 (băm khớp SoC/reports/m6-l2/soc-T042/selected.json). Dùng thư mục MỚI SoC/reports/m6-l2/soc-T042/magic-d-20261119/ (không ghi đè thư mục cũ), tái dùng bộ script cũ nhưng SỬA ngưỡng dừng: chỉ dừng container khi RAM khả dụng dưới 1 GiB VÀ swap đã dùng trên 14 GiB (lần trước dừng chỉ vì RAM khả dụng dưới 1 GiB trong khi swap gần như chưa dùng, nên Magic chết khi chưa chạy DRC). Giám sát phải là một tiến trình tách khỏi phiên công cụ (setsid hoặc nohup) và vẫn chạy khi phiên Codex này kết thúc, ghi mẫu bộ nhớ vào file mỗi vài giây, giữ khóa flock ~/.openlane.lock suốt đời container, tên container duy nhất, KHÔNG xóa container khi dừng (để docker inspect được). Container: image ghim ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e, --network=none, --pull=never, nguồn gắn :ro, chỉ thư mục đầu ra ghi được, không giới hạn bộ nhớ container (Magic cần khoảng 24,5 GB RAM cộng swap), đúng MỘT container. Ghi tên container vào SoC/reports/m6-l2/soc-T042/magic-d-20261119/CONTAINER và PID của giám sát vào file PID cùng thư mục, rồi khởi chạy và THOÁT (không chờ Magic). KHÔNG chạy flow OpenLane, KHÔNG sửa GDS hay cấu hình, KHÔNG commit log lớn hơn 1 MB hay ODB. Trước khi chạy: docker ps trống, free -g, băm GDS khớp. Commit cục bộ bộ script mới (không dòng ghi công AI, không push) với committer time trước khi chạy. Tiếng Việt, nêu riêng đã kiểm và chưa kiểm; không báo đạt khi chưa chạy.
EOP
# Step 1 by Gemini (agy). Print mode cannot ask for approval, so a docker launch may be refused; fall back to Codex B only then.
{ echo "Thư mục làm việc: /home/quanpham071204/soc-teleport. Dùng đường dẫn tuyệt đối khi cần."; cat "$PB"; } > "$PB.agy"
say "step1 agy prepare and launch Magic (detached) ($MODEL)"
agy --model "$MODEL" --mode auto -p "$(cat "$PB.agy")" </dev/null >>"$LOG" 2>&1
say "step1 agy exit=$?"
if [ ! -s "$D/CONTAINER" ] || ! docker ps --format '{{.Names}}' | grep -qx "$(cat "$D/CONTAINER" 2>/dev/null)"; then
  say "agy did not start a running container; falling back to codexB for step 1"
  [ -z "$(docker ps -q)" ] || { say "a container is running; abort"; exit 1; }
  codexB exec -s danger-full-access -c model_reasoning_effort='"high"' "$(cat "$PB")" </dev/null >>"$LOG" 2>&1 || { say "step1 fallback failed"; exit 1; }
fi
[ -s "$D/CONTAINER" ] || { say "no container recorded by step1; see $LOG"; exit 1; }
NAME=$(cat "$D/CONTAINER")
docker ps --format '{{.Names}}' | grep -qx "$NAME" || { say "container $NAME not running after step1"; exit 1; }
say "Magic running in $NAME; waiting (no output until it stops)"
n=0
while docker ps --format '{{.Names}}' | grep -qx "$NAME"; do
  sleep 60; n=$((n+1))
  [ "$n" -lt 300 ] || { say "wait cap 5h reached; container still running, leave for Claude"; exit 3; }
done
say "container stopped: $(docker inspect "$NAME" --format 'exit={{.State.ExitCode}} oom={{.State.OOMKilled}} start={{.State.StartedAt}} end={{.State.FinishedAt}}' 2>&1)"

PF=$(mktemp)
cat >"$PF" <<'EOP'
Đọc /home/quanpham071204/soc-teleport/AI/AGENTS.md, L54 và mục 06L trong SoC/SO-TAY-HOC.md, mục Magic cuối AI/T042-BAOCAO.md, và thư mục /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/ (kết quả lượt Magic DRC vừa kết thúc trên GDS lượt d của T042). Thu kết quả: (1) KHÔNG chạy lại Magic, KHÔNG mở container, KHÔNG sửa dữ liệu trong thư mục đó; (2) kiểm theo L54 trước khi tin bất kỳ số lỗi nào: có dòng DRC Checking DONE, báo cáo DRC ghi sau khi bước bắt đầu, Magic tự thoát (exit), dmesg và docker inspect không có OOM, giám sát có hay không dừng container và vì ngưỡng nào; (3) nếu hợp lệ: số lỗi ngoài 16 macro (xét theo tâm ô) và trong macro, theo luật, dùng script phân loại có sẵn chỉ đọc; nếu không hợp lệ hoặc bị dừng: ghi số lỗi ngoài macro là chưa xác định (null), KHÔNG phải 0; (4) nối mục mới vào cuối AI/T042-BAOCAO.md (không ghi đè), nêu riêng đã kiểm và chưa kiểm, ghi rõ bên thu kết quả là Gemini qua agy; (5) KHÔNG commit, KHÔNG push. Dùng đường dẫn tuyệt đối. Tiếng Việt.
EOP
say "step3 agy collect ($MODEL)"
agy --model "$MODEL" --mode auto -p "$(cat "$PF")" </dev/null >>"$LOG" 2>&1
say "agy collect exit=$?"
if [ -n "$(git status --porcelain -- AI/T042-BAOCAO.md)" ]; then
  git add AI/T042-BAOCAO.md && git commit -m "AI: Magic DRC result on T042-d GDS collected by agy" >>"$LOG" 2>&1 && say "committed report"
fi

PR=$(mktemp)
cat >"$PR" <<'EOP'
Đọc /home/quanpham071204/soc-teleport/AI/AGENTS.md, L54 trong SoC/SO-TAY-HOC.md, mục Magic mới nhất của AI/T042-BAOCAO.md (do Gemini khác thu) và thư mục /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/. Bạn là người rà độc lập. Chỉ đọc, KHÔNG sửa file nào ngoài AI/T042-RASOAT-MAGIC.md, KHÔNG chạy Magic hay Docker, KHÔNG git commit. Việc: (1) kiểm báo cáo đã kiểm đủ điều kiện L54 trước khi tin số lỗi (DONE, thời điểm báo cáo, exit, OOM, ngưỡng dừng của giám sát); (2) tự đếm lại độc lập số lỗi ngoài macro từ báo cáo DRC đã lưu bằng Python chỉ đọc, nếu báo cáo hợp lệ; (3) nêu sai lệch, lỗi chặn và phần chưa kiểm. Ghi vào AI/T042-RASOAT-MAGIC.md bằng tiếng Việt, dòng CUỐI CÙNG đúng một trong ba: MAGIC-REVIEW: PASS, MAGIC-REVIEW: FAIL, MAGIC-REVIEW: CANNOT-VERIFY. Dùng đường dẫn tuyệt đối.
EOP
say "step4 agy2 review ($MODEL)"
agy2 --model "$MODEL" --mode auto -p "$(cat "$PR")" </dev/null >>"$LOG" 2>&1
say "agy2 review exit=$?"
if [ -n "$(git status --porcelain -- AI/T042-RASOAT-MAGIC.md)" ]; then
  git add AI/T042-RASOAT-MAGIC.md && git commit -m "AI: Magic DRC independent review by agy2" >>"$LOG" 2>&1 && say "committed review"
fi
tail -n 1 AI/T042-RASOAT-MAGIC.md 2>/dev/null | tee -a "$LOG"
if [ -n "$(git log origin/$BR..HEAD --oneline)" ]; then git push origin "$BR" >>"$LOG" 2>&1 && say "pushed commits" || say "push failed"; fi
say "done: Claude reads AI/T042-BAOCAO.md and AI/T042-RASOAT-MAGIC.md"
exit 0
