#!/usr/bin/env bash
# T047 screening, resume after the B0.6 stop (T047-DE Appendix A, registered 2026-11-20):
#   merge -> preflight -> Codex B phase A (B0.6' offline recalibration only)
#   -> runner gate on recalibration-b06-d23.json (status PASS, script unchanged)
#   -> Codex B phase B (B1 predictions, B2 screens soc-T047-s1/s2, B3 measure, B4 report)
#   -> wait for screen containers -> Codex A review (agy2 if Codex A fails/out of quota)
#   -> commit an explicit file list -> push.
# If B0.6' is not PASS, phase B is skipped (Appendix A.6: CANNOT-VERIFY, no further rule change).
# Run under nohup:  nohup bash AI/run_t047_sangloc_resume.sh >/dev/null 2>&1 &
# No bare `wait` and no `exec > >(tee ...)` (L65): every tool call runs in the foreground
# under `timeout`, logging appends to $LOG directly.
set -u
REPO="$HOME/soc-teleport"
BR=claude/keen-ptolemy-87e1d3
LOG="$HOME/t047-sangloc-resume.log"
REP=SoC/reports/m6-l2/soc-T047
RUNS=SoC/openlane/soc/runs
DRUN="$RUNS/soc-25mhz-T042-d"
D23="$DRUN/23-openroad-globalplacement/soc_top.def"
D36="$DRUN/36-openroad-repairdesignpostgrt/soc_top.def"
RECAL="$REP/recalibrate_b06.py"
CAL23="$REP/recalibration-b06-d23.json"
CAL36="$REP/recalibration-b06-d36.json"
MODEL=${AGY_MODEL:-gemini-4-argon-high}
BAOCAO=AI/T047-SANGLOC2-BAOCAO.md
RASOAT=AI/T047-SANGLOC2-RASOAT.md
LOCKDIR="$HOME/.t047-resume.lockdir"
say() { echo "[$(date -u +%FT%TZ)] $*" >>"$LOG"; }
die() { say "ABORT: $*"; exit 1; }

cd "$REPO" || exit 1
# One runner at a time (run 1 had two runners start together; see concurrency-summary.json).
mkdir "$LOCKDIR" 2>/dev/null || { say "ABORT: another resume runner holds $LOCKDIR"; exit 1; }
trap 'rmdir "$LOCKDIR" 2>/dev/null' EXIT
say "=== T047 screening resume runner start (pid $$)"

# --- 0. preflight (nothing is launched before all of these pass) ---
[ "$(git rev-parse --abbrev-ref HEAD)" = "$BR" ] || die "wrong branch"
# Untracked files are ignored; tracked files (AI/NOTES.md included) must be clean.
git diff --quiet && git diff --cached --quiet || die "tracked files modified; commit or stash first"
git fetch -q origin "$BR" && git merge -q --no-edit FETCH_HEAD >>"$LOG" 2>&1 || die "merge failed"
grep -q '^## Phụ lục A' AI/T047-DE.md || die "AI/T047-DE.md has no Appendix A (Phụ lục A)"
[ -f "$RECAL" ] || die "missing $RECAL"
git ls-files --error-unmatch "$RECAL" >/dev/null 2>&1 || die "$RECAL is not committed"
RECAL_SHA=$(git show "HEAD:$RECAL" | sha256sum | cut -d' ' -f1)
say "recalibrate_b06.py sha256 (HEAD) = $RECAL_SHA"
[ -z "$(docker ps -q)" ] || die "containers running; machine must be idle"
flock -n "$HOME/.openlane.lock" true || die "~/.openlane.lock is held by another flow"
[ -s "$D23" ] || die "missing T042-d stage 23 DEF ($D23)"
[ -s "$D36" ] || die "missing T042-d stage 36 DEF ($D36)"
[ -s "$DRUN/resolved.json" ] || die "missing $DRUN/resolved.json"
for t in soc-T047-s1 soc-T047-s2; do
  [ ! -e "$RUNS/$t" ] || die "tag $t already used ($RUNS/$t exists); needs Claude/Quân"
done
for f in "$CAL23" "$CAL36" "$BAOCAO" "$RASOAT" "$REP/prediction.md"; do
  [ ! -e "$f" ] || die "$f already exists; this runner must start from the Appendix A state"
done
command -v codexB >/dev/null || die "codexB wrapper missing"
command -v codexA >/dev/null || say "warning: codexA wrapper missing; review will use agy2"
python3 "$RECAL" --selftest >/dev/null 2>>"$LOG" || die "recalibrate_b06.py --selftest failed on this machine"
find "$REP" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null
free -g | sed -n 1,3p >>"$LOG"

# --- 1a. Codex B phase A: B0.6' only (offline, no docker, no tag) ---
PA="Thư mục làm việc: $REPO (dùng đường dẫn tuyệt đối). Đọc $REPO/AI/AGENTS.md, $REPO/AI/T047-DE.md (toàn bộ, đặc biệt Phụ lục A ở cuối), $REPO/AI/T047-SANGLOC-BAOCAO.md (lần 1 dừng ở B0.6). Bạn là NGƯỜI LÀM (Codex B). Lượt này CHỈ làm B0.6' theo Phụ lục A mục A.5: chạy đúng ba lệnh python3 của A.5 từ $REPO (selftest, d23 có --calibrate, d36), ghi $REPO/$CAL23 và $REPO/$CAL36. KHÔNG chạy docker, KHÔNG tạo tag, KHÔNG sửa $REPO/$RECAL (runner kiểm sha256), KHÔNG sửa luật đo hay ngưỡng, KHÔNG commit, KHÔNG push. Nếu calibration.status khác PASS: viết $REPO/$BAOCAO (tiếng Việt, ≤120 dòng) nêu lý do từ trường reasons, số liệu, CANNOT-VERIFY cho s1 và s2 theo Phụ lục A.6, mục Đã kiểm / Chưa kiểm tách riêng, dòng cuối đúng 'SANGLOC-BAOCAO: DONE', rồi dừng. Nếu PASS: chỉ in tóm tắt số (N600, vòng, p95, L xác định /250) và dừng; KHÔNG viết báo cáo ở lượt này. Không báo đạt khi chưa chạy."
say "step1a codexB phase A (B0.6') start (xhigh)"
timeout 2h codexB exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$PA" </dev/null >"$HOME/t047-resume-codexB-A.out" 2>&1
say "step1a codexB exit=$?"
find "$REP" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null

# --- runner gate: decided from files, not from what the agent says ---
[ -z "$(docker ps -q)" ] || die "a container is running after phase A (phase A must not use docker)"
for t in soc-T047-s1 soc-T047-s2; do [ ! -e "$RUNS/$t" ] || die "tag $t appeared during phase A"; done
gate=FAIL
if [ "$(sha256sum "$RECAL" | cut -d' ' -f1)" != "$RECAL_SHA" ]; then
  say "gate: $RECAL was modified during phase A (Appendix A.6 forbids it)"
elif [ ! -s "$CAL23" ]; then
  say "gate: $CAL23 missing"
else
  verdict=$(python3 - "$CAL23" "$RECAL_SHA" <<'PY' 2>>"$LOG"
import json, sys
d = json.load(open(sys.argv[1]))
c = d.get('calibration') or {}
a = d.get('appendix_a') or {}
ok = (c.get('status') == 'PASS' and d.get('script_sha256') == sys.argv[2]
      and a.get('defined_links') == 250 and a.get('mapped') == 250
      and (a.get('detour') or 0) >= 225 and (a.get('N600') or 0) >= 200)
print('PASS' if ok else 'FAIL', 'status=%s defined=%s detour=%s N600=%s p95=%s reasons=%s' % (
    c.get('status'), a.get('defined_links'), a.get('detour'), a.get('N600'),
    (a.get('L_um') or {}).get('p95'), c.get('reasons')))
PY
)
  say "gate: $verdict"
  case "$verdict" in PASS*) gate=PASS ;; esac
fi

# --- 1b. Codex B phase B: B1 -> B4 (only when B0.6' passed) ---
if [ "$gate" = PASS ]; then
  PB="Thư mục làm việc: $REPO (dùng đường dẫn tuyệt đối). Đọc $REPO/AI/AGENTS.md, $REPO/AI/T047-DE.md (mục 2–9 và Phụ lục A), $REPO/$CAL23, $REPO/$CAL36. B0.6' đã PASS (runner đã kiểm file). Bạn là NGƯỜI LÀM (Codex B): làm B1 → B4 theo mục 4 có sửa đổi ở Phụ lục A.7: B1 điền $REPO/$REP/prediction.md bằng số (nền lấy từ hai file recalibration, luật Phụ lục A) và git commit cục bộ prediction.md + $REPO/$CAL23 + $REPO/$CAL36 (danh sách tường minh, không dòng ghi công AI) TRƯỚC khi chạy tag; B2 viết và chạy SoC/openlane/soc/run_t047_screen.sh cho soc-T047-s1 rồi soc-T047-s2, mỗi tag MỘT lần, kiểm thư mục tag chưa tồn tại trước khi chạy, tới OpenROAD.RepairDesignPostGRT, KHÔNG tag nào khác (dry-T047-s1/s2 đã tiêu, không dùng lại), KHÔNG flow đầy đủ, KHÔNG Magic; B3 đo bằng recalibrate_b06.py (không sửa nó) cho L/N600/vòng/p95 và measure_t047.py cho phần còn lại; B4 viết $REPO/$BAOCAO (dòng cuối đúng 'SANGLOC-BAOCAO: DONE'), mục T047 trong EXPERIMENTS.md, AI/NOTES.md, $REPO/$REP/COMMIT-LIST.txt. Tuân thủ mọi điều cấm mục 2. Gãy công cụ thì chẩn đoán và ghi lại, không chạy lại âm thầm. Commit cục bộ, không push. Tiếng Việt; nêu riêng đã kiểm và chưa kiểm; không báo đạt khi chưa chạy."
  say "step1b codexB phase B (B1-B4) start (xhigh)"
  timeout 6h codexB exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$PB" </dev/null >"$HOME/t047-resume-codexB-B.out" 2>&1
  say "step1b codexB exit=$?"
else
  say "B0.6' not PASS: phase B skipped; s1/s2 = CANNOT-VERIFY (Appendix A.6); no tag used by this runner"
  for t in soc-T047-s1 soc-T047-s2; do [ ! -e "$RUNS/$t" ] || say "VIOLATION: $RUNS/$t exists although the gate failed"; done
fi

# --- 2. wait: screen containers launched detached (setsid) by step 1b must be gone ---
n=0
while [ -n "$(docker ps -q --filter label=t047.screen)" ] || ! flock -n "$HOME/.openlane.lock" true; do
  [ "$n" -lt 180 ] || { say "wait cap 3h reached; screen still running; leave for Claude"; exit 3; }
  [ $((n % 10)) -eq 0 ] && say "waiting for screen container / lock (min $n)"
  sleep 60; n=$((n+1))
done
say "no screen container running, lock free"
find "$REP" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null

# One resume if the report is missing its end marker: measure/report only, never a new tag.
if ! tail -n 1 "$BAOCAO" 2>/dev/null | grep -qx 'SANGLOC-BAOCAO: DONE'; then
  PR1="Thư mục làm việc: $REPO. Đọc $REPO/AI/T047-DE.md (cả Phụ lục A) và mọi thứ đã có trong $REPO/$REP/. Lượt trước của bạn dừng khi báo cáo chưa xong. CHỈ làm B3–B4 trên dữ liệu đã có: đo (recalibrate_b06.py không sửa, measure_t047.py), viết $REPO/$BAOCAO (dòng cuối 'SANGLOC-BAOCAO: DONE'), $REPO/$REP/COMMIT-LIST.txt. Nếu B0.6' không PASS thì báo cáo CANNOT-VERIFY theo Phụ lục A.6. KHÔNG chạy docker, KHÔNG mở tag mới, KHÔNG chạy lại tag đã dùng; phần chưa đo ghi CHƯA KIỂM. Commit cục bộ, không push, không dòng ghi công AI. Tiếng Việt."
  say "report marker missing; step1c codexB resume (report only)"
  [ -z "$(docker ps -q)" ] || die "a container is running before resume"
  timeout 2h codexB exec -c model_reasoning_effort='"high"' -s danger-full-access "$PR1" </dev/null >"$HOME/t047-resume-codexB-C.out" 2>&1
  say "step1c codexB exit=$?"
fi
[ -z "$(docker ps -q --filter label=t047.screen)" ] || die "a screen container appeared after resume"
[ "$(sha256sum "$RECAL" | cut -d' ' -f1)" = "$RECAL_SHA" ] || say "WARNING: $RECAL changed after the gate; reviewer must flag it"

# --- 3. independent review: Codex A, fallback agy2 ---
review_ok() { tail -n 1 "$RASOAT" 2>/dev/null | grep -qxE 'SANGLOC-REVIEW: (PASS|FAIL|CANNOT-VERIFY)'; }
if [ -f "$BAOCAO" ]; then
  PR="Thư mục làm việc: $REPO (dùng đường dẫn tuyệt đối). Đọc $REPO/AI/AGENTS.md, $REPO/AI/T047-DE.md (mục 10 Phần R và Phụ lục A), báo cáo $REPO/$BAOCAO và thư mục $REPO/$REP/. Bạn là NGƯỜI RÀ ĐỘC LẬP. Chỉ đọc: KHÔNG chạy docker/openlane/magic, KHÔNG sửa file nào ngoài $REPO/$RASOAT, KHÔNG git commit/push. Tự viết Python chỉ đọc riêng (không import recalibrate_b06.py, measure_t047.py hay script nào của người làm) để tính lại các số theo mục 10, gồm cả luật đầu mút Phụ lục A (chiếu tâm chân macro lên đúng cạnh mà bbox chân chạm) trên d23 và stage 23 của tag đã chạy nếu có; kiểm sha256 của recalibrate_b06.py không đổi so với commit ($RECAL_SHA); kiểm commit dự đoán trước started; kiểm không có số 0 thay cho phần chưa đo. Tiếng Việt; nêu sai lệch (số, file:dòng), lỗi chặn, chưa kiểm. Dòng CUỐI CÙNG đúng một trong: SANGLOC-REVIEW: PASS, SANGLOC-REVIEW: FAIL, SANGLOC-REVIEW: CANNOT-VERIFY."
  reviewer=none
  if command -v codexA >/dev/null; then
    say "step3 codexA review start"
    timeout 3h codexA exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$PR" </dev/null >"$HOME/t047-resume-codexA.out" 2>&1
    say "step3 codexA exit=$?"
    if review_ok; then reviewer=codexA; fi
  fi
  if [ "$reviewer" = none ]; then
    # Fallback rule: Codex A missing, out of quota, or no verdict line -> agy2. Log which.
    if grep -qiE 'usage limit|rate limit|quota|429|exceeded' "$HOME/t047-resume-codexA.out" 2>/dev/null; then
      say "codexA looks out of quota (see ~/t047-resume-codexA.out); falling back to agy2"
    else
      say "codexA gave no verdict line; falling back to agy2"
    fi
    [ -f "$RASOAT" ] && mv "$RASOAT" "$HOME/t047-resume-rasoat-codexA-partial-$(date +%s).md"
    if command -v agy2 >/dev/null && agy models 2>/dev/null | grep -q "$MODEL"; then
      say "step3 agy2 review start ($MODEL)"
      timeout 3h agy2 --model "$MODEL" --mode auto -p "$PR" </dev/null >"$HOME/t047-resume-agy2.out" 2>&1
      say "step3 agy2 exit=$?"
      review_ok && reviewer=agy2
    else
      say "agy2 or model $MODEL unavailable"
    fi
  fi
  say "reviewer=$reviewer; verdict: $(tail -n 1 "$RASOAT" 2>/dev/null)"
else
  say "no $BAOCAO; review skipped"
fi
find "$REP" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null

# --- 4. commit an explicit list of small files (never runs/, never ODB/DEF/SPEF/GDS) ---
files=()
for f in "$BAOCAO" "$RASOAT" AI/NOTES.md "$CAL23" "$CAL36" \
         SoC/openlane/soc/run_t047_screen.sh SoC/openlane/soc/EXPERIMENTS.md \
         "$REP/COMMIT-LIST.txt" "$REP/prediction.md"; do
  [ -f "$f" ] && files+=("$f")
done
if [ -f "$REP/COMMIT-LIST.txt" ]; then
  while IFS= read -r f; do
    f=${f%$'\r'}; [ -n "$f" ] || continue
    case "$f" in "$REP"/*) ;; *) say "skip (outside $REP): $f"; continue ;; esac
    case "$f" in *runs/*|*..*|*.odb|*.def|*.spef|*.gds|*__pycache__*) say "skip (forbidden): $f"; continue ;; esac
    [ "$f" != "$RECAL" ] || { say "skip ($RECAL is committed by Claude only)"; continue; }
    [ -f "$f" ] || { say "skip (missing): $f"; continue; }
    [ "$(stat -c %s "$f")" -le 1048576 ] || { say "skip (>1 MiB): $f"; continue; }
    files+=("$f")
  done <"$REP/COMMIT-LIST.txt"
fi
if [ "${#files[@]}" -gt 0 ]; then
  git add -- "${files[@]}" >>"$LOG" 2>&1
  if git diff --cached --name-only | grep -qE '(^|/)runs/'; then die "runs/ staged; refusing to commit"; fi
  if ! git diff --cached --quiet; then
    git commit -q -m "AI: T047 screening resume (Appendix A recalibration, report and independent review)" >>"$LOG" 2>&1 \
      && say "committed: ${files[*]}"
  fi
fi
[ -z "$(git status --porcelain --untracked-files=no)" ] || say "warning: tracked files still modified: $(git status --porcelain --untracked-files=no | tr '\n' ' ')"

# --- 5. push (refuse if any unpushed commit carries an AI attribution line) ---
if [ -n "$(git log "origin/$BR..HEAD" --oneline)" ]; then
  if git log "origin/$BR..HEAD" --format=%B | grep -qiE 'Co-Authored-By|Claude-Session|Generated with'; then
    die "unpushed commit has an AI attribution line; fix history before pushing"
  fi
  if ! git push -q origin "HEAD:$BR" >>"$LOG" 2>&1; then
    git fetch -q origin "$BR" && git merge -q --no-edit FETCH_HEAD >>"$LOG" 2>&1 && git push -q origin "HEAD:$BR" >>"$LOG" 2>&1 \
      || die "push failed after merge"
  fi
  say "pushed $(git rev-parse --short HEAD)"
fi
say "done: gate=$gate; Claude reads $BAOCAO and $RASOAT (verdict: $(tail -n 1 "$RASOAT" 2>/dev/null))"
exit 0
