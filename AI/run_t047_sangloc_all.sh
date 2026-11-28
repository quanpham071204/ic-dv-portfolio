#!/usr/bin/env bash
# T047 cheap layout screening, one go:
#   merge -> preflight -> Codex B (dry run, predictions, screens s1/s2, measure, report)
#   -> wait for screen containers -> Codex A review (agy2 if Codex A fails/out of quota)
#   -> commit an explicit file list -> push.
# Run under nohup:  nohup bash AI/run_t047_sangloc_all.sh >/dev/null 2>&1 &
# No bare `wait` and no `exec > >(tee ...)` here (L65): every tool call runs in the
# foreground under `timeout`, and logging appends to $LOG directly.
set -u
REPO="$HOME/soc-teleport"
BR=claude/keen-ptolemy-87e1d3
LOG="$HOME/t047-sangloc.log"
REP=SoC/reports/m6-l2/soc-T047
RUNS=SoC/openlane/soc/runs
D23="$RUNS/soc-25mhz-T042-d/23-openroad-globalplacement/soc_top.def"
MODEL=${AGY_MODEL:-gemini-4-argon-high}
BAOCAO=AI/T047-SANGLOC-BAOCAO.md
RASOAT=AI/T047-SANGLOC-RASOAT.md
say() { echo "[$(date -u +%FT%TZ)] $*" >>"$LOG"; }
die() { say "ABORT: $*"; exit 1; }

cd "$REPO" || exit 1
say "=== T047 screening runner start (pid $$)"

# --- 0. preflight (nothing is launched before all of these pass) ---
[ "$(git rev-parse --abbrev-ref HEAD)" = "$BR" ] || die "wrong branch"
git diff --quiet && git diff --cached --quiet || die "tracked files modified; commit or stash first"
git fetch -q origin "$BR" && git merge -q --no-edit FETCH_HEAD >>"$LOG" 2>&1 || die "merge failed"
[ -f AI/T047-DE.md ] || die "missing AI/T047-DE.md"
[ -z "$(docker ps -q)" ] || die "containers running; machine must be idle"
flock -n "$HOME/.openlane.lock" true || die "~/.openlane.lock is held by another flow"
[ -s "$D23" ] || die "missing T042-d stage 23 DEF ($D23); baseline needed"
for t in soc-T047-s1 soc-T047-s2; do
  [ ! -e "$RUNS/$t" ] || die "tag $t already used ($RUNS/$t exists)"
done
command -v codexB >/dev/null || die "codexB wrapper missing"
command -v codexA >/dev/null || say "warning: codexA wrapper missing; review will use agy2"
free -g | sed -n 1,3p >>"$LOG"

# --- 1. worker: Codex B ---
P1="Thư mục làm việc: $REPO (dùng đường dẫn tuyệt đối). Đọc $REPO/AI/AGENTS.md, rồi $REPO/AI/T047-DE.md. Bạn là NGƯỜI LÀM (Codex B) của đề đó: làm đúng Phần B theo thứ tự B0 → B4 (chạy khô chỉ-đọc trong image, đăng ký dự đoán và commit cục bộ trước khi chạy, sàng lọc soc-T047-s1 rồi soc-T047-s2 mỗi tag MỘT lần, đo, báo cáo $REPO/$BAOCAO kết thúc bằng dòng 'SANGLOC-BAOCAO: DONE', viết $REPO/$REP/COMMIT-LIST.txt). Tuân thủ mọi điều cấm ở mục 2 (không hook, không sửa RTL/SPEC/SDC, không flow đầy đủ, không Magic, không ghi đè T042-d, không push, commit không có dòng ghi công AI). Gãy công cụ thì chẩn đoán và ghi lại, không chạy lại âm thầm. Tiếng Việt; nêu riêng đã kiểm và chưa kiểm; không báo đạt khi chưa chạy."
say "step1 codexB start (xhigh)"
timeout 6h codexB exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$P1" </dev/null >"$HOME/t047-sangloc-codexB.out" 2>&1
say "step1 codexB exit=$?"

# --- 2. wait: screen containers launched detached (setsid) by step 1 must be gone ---
n=0
while [ -n "$(docker ps -q --filter label=t047.screen)" ] || ! flock -n "$HOME/.openlane.lock" true; do
  [ "$n" -lt 180 ] || { say "wait cap 3h reached; screen still running; leave for Claude"; exit 3; }
  [ $((n % 10)) -eq 0 ] && say "waiting for screen container / lock (min $n)"
  sleep 60; n=$((n+1))
done
say "no screen container running, lock free"

# One resume if the report is missing its end marker: measure/report only, never a new tag.
if ! tail -n 1 "$BAOCAO" 2>/dev/null | grep -qx 'SANGLOC-BAOCAO: DONE'; then
  P1R="Thư mục làm việc: $REPO. Đọc $REPO/AI/T047-DE.md và mọi thứ đã có trong $REPO/$REP/. Lượt trước của bạn dừng khi báo cáo chưa xong. CHỈ làm B3–B4 trên dữ liệu đã có: đo, viết $REPO/$BAOCAO (dòng cuối 'SANGLOC-BAOCAO: DONE'), $REPO/$REP/COMMIT-LIST.txt. KHÔNG chạy docker, KHÔNG mở tag mới, KHÔNG chạy lại tag đã dùng; phần chưa đo ghi CHƯA KIỂM. Commit cục bộ, không push, không dòng ghi công AI. Tiếng Việt."
  say "report marker missing; step1b codexB resume (report only)"
  [ -z "$(docker ps -q)" ] || die "a container is running before resume"
  timeout 2h codexB exec -c model_reasoning_effort='"high"' -s danger-full-access "$P1R" </dev/null >"$HOME/t047-sangloc-codexB-resume.out" 2>&1
  say "step1b codexB exit=$?"
fi
[ -z "$(docker ps -q --filter label=t047.screen)" ] || die "a screen container appeared after resume"

# --- 3. independent review: Codex A, fallback agy2 ---
review_ok() { tail -n 1 "$RASOAT" 2>/dev/null | grep -qxE 'SANGLOC-REVIEW: (PASS|FAIL|CANNOT-VERIFY)'; }
if [ -f "$BAOCAO" ]; then
  PR="Thư mục làm việc: $REPO (dùng đường dẫn tuyệt đối). Đọc $REPO/AI/AGENTS.md, $REPO/AI/T047-DE.md (mục 10, Phần R), báo cáo $REPO/$BAOCAO và thư mục $REPO/$REP/. Bạn là NGƯỜI RÀ ĐỘC LẬP. Chỉ đọc: KHÔNG chạy docker/openlane/magic, KHÔNG sửa file nào ngoài $REPO/$RASOAT, KHÔNG git commit/push. Tự viết Python chỉ đọc riêng (không import script của người làm) để tính lại các số theo mục 10. Tiếng Việt; nêu sai lệch (số, file:dòng), lỗi chặn, chưa kiểm. Dòng CUỐI CÙNG đúng một trong: SANGLOC-REVIEW: PASS, SANGLOC-REVIEW: FAIL, SANGLOC-REVIEW: CANNOT-VERIFY."
  reviewer=none
  if command -v codexA >/dev/null; then
    say "step3 codexA review start"
    timeout 3h codexA exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$PR" </dev/null >"$HOME/t047-sangloc-codexA.out" 2>&1
    say "step3 codexA exit=$?"
    if review_ok; then reviewer=codexA; fi
  fi
  if [ "$reviewer" = none ]; then
    # Fallback rule: Codex A missing, out of quota, or no verdict line -> agy2. Log which.
    if grep -qiE 'usage limit|rate limit|quota|429|exceeded' "$HOME/t047-sangloc-codexA.out" 2>/dev/null; then
      say "codexA looks out of quota (see ~/t047-sangloc-codexA.out); falling back to agy2"
    else
      say "codexA gave no verdict line; falling back to agy2"
    fi
    [ -f "$RASOAT" ] && mv "$RASOAT" "$HOME/t047-rasoat-codexA-partial-$(date +%s).md"
    if command -v agy2 >/dev/null && agy models 2>/dev/null | grep -q "$MODEL"; then
      say "step3 agy2 review start ($MODEL)"
      timeout 3h agy2 --model "$MODEL" --mode auto -p "$PR" </dev/null >"$HOME/t047-sangloc-agy2.out" 2>&1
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

# --- 4. commit an explicit list of small files (never runs/, never ODB/DEF/SPEF/GDS) ---
files=()
for f in "$BAOCAO" "$RASOAT" AI/NOTES.md \
         SoC/openlane/soc/config-T047-s1.json SoC/openlane/soc/config-T047-s2.json \
         SoC/openlane/soc/run_t047_screen.sh SoC/openlane/soc/dryrun_t047.py \
         SoC/openlane/soc/measure_t047.py SoC/openlane/soc/EXPERIMENTS.md \
         "$REP/COMMIT-LIST.txt" "$REP/prediction.md"; do
  [ -f "$f" ] && files+=("$f")
done
if [ -f "$REP/COMMIT-LIST.txt" ]; then
  while IFS= read -r f; do
    f=${f%$'\r'}; [ -n "$f" ] || continue
    case "$f" in "$REP"/*) ;; *) say "skip (outside $REP): $f"; continue ;; esac
    case "$f" in *runs/*|*..*|*.odb|*.def|*.spef|*.gds|*.gz) say "skip (forbidden): $f"; continue ;; esac
    [ -f "$f" ] || { say "skip (missing): $f"; continue; }
    [ "$(stat -c %s "$f")" -le 1048576 ] || { say "skip (>1 MiB): $f"; continue; }
    files+=("$f")
  done <"$REP/COMMIT-LIST.txt"
fi
if [ "${#files[@]}" -gt 0 ]; then
  git add -- "${files[@]}" >>"$LOG" 2>&1
  if git diff --cached --name-only | grep -qE '(^|/)runs/'; then die "runs/ staged; refusing to commit"; fi
  if ! git diff --cached --quiet; then
    git commit -q -m "AI: T047 cheap layout screening (s1, s2), report and independent review" >>"$LOG" 2>&1 && say "committed: ${files[*]}"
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
say "done: Claude reads $BAOCAO and $RASOAT (verdict: $(tail -n 1 "$RASOAT" 2>/dev/null))"
exit 0
