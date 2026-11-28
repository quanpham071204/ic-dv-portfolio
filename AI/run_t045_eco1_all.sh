#!/usr/bin/env bash
# T045 ECO 1, one go: operator-entered quota -> launch -> wait for container -> collect with agy -> push commits.
# Quota numbers are typed by the operator from the quota page; the script never invents them.
set -u
cd ~/soc-teleport || exit 1
BR=claude/keen-ptolemy-87e1d3
T=SoC/reports/m6-l2/soc-T045
LOG=~/t045-eco1-all.log
MODEL=${AGY_MODEL:-gemini-4-argon-high}
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }

[ "$(git rev-parse --abbrev-ref HEAD)" = "$BR" ] || { say "wrong branch"; exit 1; }
git fetch origin "$BR" >/dev/null 2>&1 && git merge --no-edit FETCH_HEAD >>"$LOG" 2>&1 || { say "merge failed"; exit 1; }
git merge-base --is-ancestor 277aefc HEAD || { say "HEAD lacks 277aefc"; exit 1; }
[ -z "$(docker ps -q)" ] || { say "containers running, abort (stop the other projects first)"; exit 1; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || { say "tracked changes present, commit first"; exit 1; }
agy models 2>/dev/null | grep -q "$MODEL" || { say "agy model $MODEL not listed; set AGY_MODEL or check agy models"; exit 1; }
command -v agy2 >/dev/null || { say "agy2 wrapper missing"; exit 1; }

echo "Nhap so lieu DOC THAT tu trang han muc cua hai tai khoan agy (khong doan)."
read_acct() {
  local n="$1" pct h m
  read -r -p "[$n] 5h con lai (% so nguyen): " pct
  read -r -p "[$n] reset sau bao nhieu gio (so nguyen): " h
  read -r -p "[$n] reset sau bao nhieu phut (so nguyen): " m
  echo "$pct $h $m"
}
read -r P1 H1 M1 < <(read_acct "agy")
read -r P2 H2 M2 < <(read_acct "agy2")
read -r -p "Nguon da doc (vi du: Antigravity quota page / 9router quota viewer): " SRC
[ -n "$SRC" ] || { say "empty source"; exit 1; }
S1=$((H1*3600+M1*60)); S2=$((H2*3600+M2*60))
SEC=$(( S1<S2 ? S1 : S2 ))
if [ "$P1" -lt 20 ] || [ "$P2" -lt 20 ] || [ "$SEC" -lt 7200 ]; then
  say "quota gate (Q2') not met: agy ${P1}% ${S1}s, agy2 ${P2}% ${S2}s; wait and retry"; exit 1
fi
SRC="$SRC" SEC="$SEC" python3 - <<'PY' || { say "quota write failed"; exit 1; }
import json,datetime,os
now=datetime.datetime.now(datetime.timezone.utc); s=int(os.environ['SEC'])
q={'checked_at':now.isoformat(),'official_source':os.environ['SRC']+' (read by the operator)','worker_account':'agy','review_account':'agy2',
   'window_remaining_seconds':s,'sufficient_remaining':True,'reset_at':(now+datetime.timedelta(seconds=s)).isoformat()}
os.makedirs('SoC/reports/m6-l2/soc-T045/runtime',exist_ok=True)
json.dump(q,open('SoC/reports/m6-l2/soc-T045/runtime/quota.json','w'),indent=2)
PY
say "quota.json written (agy ${P1}%, agy2 ${P2}%, window ${SEC}s)"

bash "$T/source/run_t045.sh" --launch >>"$LOG" 2>&1 || { say "launch failed, see $T/runtime/launcher.log"; exit 1; }
sleep 25
NAME=$(docker ps --format '{{.Names}}' | head -1)
[ -n "$NAME" ] || { say "no container after launch; see $T/runtime/launcher.log"; exit 1; }
say "ECO 1 running in container $NAME; waiting (no output until it stops)"
n=0
while docker ps --format '{{.Names}}' | grep -qx "$NAME"; do
  sleep 60; n=$((n+1))
  [ "$n" -lt 300 ] || { say "wait cap 5h reached; container still running, leave for Claude"; exit 3; }
done
EXIT=$(docker inspect "$NAME" --format 'exit={{.State.ExitCode}} oom={{.State.OOMKilled}} start={{.State.StartedAt}} end={{.State.FinishedAt}}' 2>&1)
say "container stopped: $EXIT"

PF=$(mktemp)
cat >"$PF" <<'EOP'
Đọc /home/quanpham071204/soc-teleport/AI/AGENTS.md, AI/T045-YEUCAU.md, AI/T045-DE.md, AI/T045-RASOAT-DE.md (kể cả quyết định DUYỆT ECO 1 và mục Sửa Q2 và Q5 cuối file), AI/T045-BAOCAO.md, và giao thức đánh giá offline của T044 (AI/T044-H1-RASOAT-DE.md mục Giao thức đánh giá offline Probe 2 E1 đến E6). Lượt ECO 1 (tag soc-T045-1) vừa kết thúc; kết quả nằm trong /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T045/runtime/. Thu kết quả theo đúng giao thức: (1) KHÔNG chạy lại ECO, KHÔNG mở container, KHÔNG chạy Magic, KHÔNG sửa dữ liệu runtime; (2) xác nhận từ docker inspect, started.txt, invocation và log rằng lượt kết thúc thế nào (exit, OOM, điểm gãy nếu có), kiểm cổng mới trên dữ liệu đã lưu trước khi đọc số điện nếu cổng có thể sập; (3) chạy collector và validate có sẵn của gói T045 (chỉ đọc), chấm TỪNG HÀNG dự báo trong prediction.md ĐÚNG/SAI/CHƯA KIỂM, mọi số sau điểm gãy là CHƯA KIỂM, không gán 0; (4) so tập vi phạm từng chân (tên chân, từng góc) với cha stage 07 và với T042-d, nêu có co lại hay sinh vi phạm mới; (5) nối mục kết quả ECO 1 vào AI/T045-BAOCAO.md, nêu riêng đã kiểm và chưa kiểm, ghi rõ bên thu kết quả là Gemini qua agy theo quyết định Q5', và mọi điểm không chắc là CHƯA KIỂM; (6) commit cục bộ báo cáo trên nhánh claude/keen-ptolemy-87e1d3, KHÔNG push, không dòng ghi công AI trong thông điệp commit, không commit thư mục runtime, ODB hay log thô lớn hơn 1 MB. Dùng đường dẫn tuyệt đối. Tiếng Việt.
EOP
say "collection by agy ($MODEL)"
agy --model "$MODEL" --mode auto -p "$(cat "$PF")" </dev/null >>"$LOG" 2>&1
RC=$?
say "agy collection exit=$RC"
# If agy edited the report but did not commit, commit it here (operator identity), report only.
if [ -n "$(git status --porcelain -- AI/T045-BAOCAO.md)" ]; then
  git add AI/T045-BAOCAO.md && git commit -m "T045: ECO 1 result collected by agy" >>"$LOG" 2>&1 && say "committed report for agy"
fi

# Step 5: independent review by agy2 (separate Google account). Read-only; the script commits its file.
PF2=$(mktemp)
cat >"$PF2" <<'EOP'
Đọc /home/quanpham071204/soc-teleport/AI/AGENTS.md, AI/T045-YEUCAU.md, AI/T045-DE.md, AI/T045-RASOAT-DE.md (kể cả quyết định DUYỆT ECO 1 và mục Sửa Q2 và Q5 cuối file), SoC/reports/m6-l2/soc-T045/prediction.md và mục kết quả ECO 1 mới nhất của AI/T045-BAOCAO.md (do một phiên Gemini khác thu). Bạn là người rà độc lập. Chỉ đọc, KHÔNG sửa bất kỳ file nào ngoài AI/T045-RASOAT.md, KHÔNG chạy ECO hay Docker hay Magic, KHÔNG git commit. Việc: (1) kiểm báo cáo có đúng giao thức (cổng chạy thử trên dữ liệu đã lưu trước khi đọc số, chấm từng hàng dự báo ĐÚNG/SAI/CHƯA KIỂM, mọi số sau điểm gãy là CHƯA KIỂM, không gán 0, nêu bên thu kết quả); (2) tự đếm lại độc lập ít nhất các con số chính (số chân vi phạm slew/cap ở max_ss, số chân vi phạm mới, setupmin và holdmin) từ dữ liệu đã lưu trong SoC/reports/m6-l2/soc-T045/runtime/ bằng Python chỉ đọc, so với báo cáo; (3) nêu sai lệch, lỗi chặn và phần chưa kiểm. Ghi vào AI/T045-RASOAT.md bằng tiếng Việt, và dòng CUỐI CÙNG của file phải đúng một trong ba: T045-REVIEW: PASS, T045-REVIEW: FAIL, T045-REVIEW: CANNOT-VERIFY. Dùng đường dẫn tuyệt đối.
EOP
say "independent review by agy2 ($MODEL)"
agy2 --model "$MODEL" --mode auto -p "$(cat "$PF2")" </dev/null >>"$LOG" 2>&1
RC2=$?
say "agy2 review exit=$RC2"
if [ -n "$(git status --porcelain -- AI/T045-RASOAT.md)" ]; then
  git add AI/T045-RASOAT.md && git commit -m "AI: T045 ECO 1 independent review by agy2" >>"$LOG" 2>&1 && say "committed review"
fi
tail -n 1 AI/T045-RASOAT.md 2>/dev/null | tee -a "$LOG"
git log --oneline -4 | tee -a "$LOG"
if [ -n "$(git log origin/$BR..HEAD --oneline)" ]; then git push origin "$BR" >>"$LOG" 2>&1 && say "pushed commits" || say "push failed"; fi
say "done: Claude reads AI/T045-BAOCAO.md and AI/T045-RASOAT.md; ECO results are in $T/runtime"
exit 0
