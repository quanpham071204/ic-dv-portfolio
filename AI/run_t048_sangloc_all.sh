#!/usr/bin/env bash
# T048 hook screening (AI/T048-DE.md), one detached chain:
#   merge -> preflight -> Codex B phase A (B0 offline + dry run + B1 registration commit; no screening tag)
#   -> runner gate A (b0-gate.json PASS, prediction committed, configs differ from s2 only in the two keys)
#   -> Codex B phase M (m1: one cluster, to DetailedPlacement) -> wait for container
#   -> runner gate M (m1/verdict.json PASS) -> Codex B phase C (c1: whole chip, to RepairDesignPostGRT) + report
#      (if gate A or gate M fails: report-only phase, no further tag; AI/T048-DE.md section 7)
#   -> Codex A review (agy2 if Codex A fails/out of quota) -> commit an explicit file list -> push.
# Run under nohup:  nohup bash AI/run_t048_sangloc_all.sh >/dev/null 2>&1 &
# No bare `wait` and no `exec > >(tee ...)` (L65): every tool call runs in the foreground under `timeout`,
# logging appends to $LOG directly. Screen containers are detached by the worker (setsid, L62); this
# runner waits for them by label and lock, polling, never by `wait`.
set -u
REPO="$HOME/soc-teleport"
BR=claude/keen-ptolemy-87e1d3
LOG="$HOME/t048-sangloc.log"
REP=SoC/reports/m6-l2/soc-T048
R47=SoC/reports/m6-l2/soc-T047
OLS=SoC/openlane/soc
RUNS=$OLS/runs
DRUN="$RUNS/soc-25mhz-T042-d"
S2RUN="$RUNS/soc-T047-s2"
DE=AI/T048-DE.md
BAOCAO=AI/T048-SANGLOC-BAOCAO.md
RASOAT=AI/T048-SANGLOC-RASOAT.md
MODEL=${AGY_MODEL:-gemini-4-argon-high}
LOCKDIR="$HOME/.t048-sangloc.lockdir"
TAGS="dry-T048-c1 soc-T048-m1 soc-T048-c1"
# Pinned measurement scripts (must not change; AI/T048-DE.md section 3).
PIN_MEASURE=0a0af973b0e053fe76ff0fd20bf82461ffc8c271b00f5d242d438ed23f8ebc1a
PIN_RECAL=bf4fdcddb31c7c4d463016f484fe10f97c321ab8b35f05c947b6516b62ee2c4c
PIN_COLLECT=4c33463a27f4568e40b6da162026500e2c06c2c8c24e01f5f9ad5f3435628519
say() { echo "[$(date -u +%FT%TZ)] $*" >>"$LOG"; }
die() { say "ABORT: $*"; exit 1; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
pins_ok() {
  [ "$(sha "$OLS/measure_t047.py")" = "$PIN_MEASURE" ] &&
  [ "$(sha "$R47/recalibrate_b06.py")" = "$PIN_RECAL" ] &&
  [ "$(sha "$R47/collect_screen.py")" = "$PIN_COLLECT" ]
}
clean_pycache() { find "$REP" "$R47" "$OLS" -maxdepth 2 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
# Poll until no T048 screen container runs and the shared lock is free (cap in minutes).
wait_screens() {
  local cap=$1 n=0
  while [ -n "$(docker ps -q --filter label=t048.screen)" ] || ! flock -n "$HOME/.openlane.lock" true; do
    [ "$n" -lt "$cap" ] || { say "wait cap ${cap} min reached; screen still running; leave for Claude"; exit 3; }
    [ $((n % 10)) -eq 0 ] && say "waiting for t048 screen container / lock (min $n)"
    sleep 60; n=$((n+1))
  done
  say "no t048 screen container running, lock free"
}

cd "$REPO" || exit 1
mkdir "$LOCKDIR" 2>/dev/null || { say "ABORT: another T048 runner holds $LOCKDIR"; exit 1; }
trap 'rmdir "$LOCKDIR" 2>/dev/null' EXIT
say "=== T048 screening runner start (pid $$)"

# --- 0. preflight (nothing is launched before all of these pass) ---
[ "$(git rev-parse --abbrev-ref HEAD)" = "$BR" ] || die "wrong branch"
git diff --quiet && git diff --cached --quiet || die "tracked files modified; commit or stash first"
git fetch -q origin "$BR" && git merge -q --no-edit FETCH_HEAD >>"$LOG" 2>&1 || die "merge failed"
grep -q '^## 6. Cổng đăng ký trước' "$DE" || die "$DE missing or without section 6"
pins_ok || die "a pinned measurement script differs from its registered sha256"
[ -z "$(docker ps -q)" ] || die "containers running; machine must be idle"
flock -n "$HOME/.openlane.lock" true || die "~/.openlane.lock is held by another flow"
for f in "$DRUN/resolved.json" "$S2RUN/resolved.json" "$S2RUN/02-yosys-synthesis/soc_top.nl.v" \
         "$S2RUN/13-openroad-cutrows/soc_top.def"; do
  [ -s "$f" ] || die "missing $f"
done
for st in 23-openroad-globalplacement 29-openroad-detailedplacement 36-openroad-repairdesignpostgrt; do
  [ -s "$DRUN/$st/soc_top.def" ] || die "missing T042-d $st DEF"
  [ -s "$S2RUN/$st/soc_top.def" ] || die "missing soc-T047-s2 $st DEF"
done
for t in $TAGS; do [ ! -e "$RUNS/$t" ] || die "tag $t already used ($RUNS/$t exists); needs Claude/Quân"; done
for f in "$BAOCAO" "$RASOAT" "$REP/prediction.md" "$REP/b0-gate.json"; do
  [ ! -e "$f" ] || die "$f already exists; this runner must start from a clean T048 state"
done
command -v codexB >/dev/null || die "codexB wrapper missing"
command -v codexA >/dev/null || say "warning: codexA wrapper missing; review will use agy2"
mkdir -p "$REP" "$HOME/t048-scratch"
free -g | sed -n 1,3p >>"$LOG"

COMMON="Thư mục làm việc: $REPO (dùng đường dẫn tuyệt đối). Đọc $REPO/AI/AGENTS.md và $REPO/$DE (toàn bộ). Bạn là NGƯỜI LÀM (Codex B). Tuân thủ mọi điều cấm mục 3 (không sửa RTL/SPEC/SDC, không sửa ba script đo ghim, không sửa config-T047-s2.json hay flow_t040.py, không ghi vào runs/ cũ hay runtime/, DEF sửa chỉ trong ~/t048-scratch/). Mỗi tag một lần, kiểm chưa tồn tại trước khi chạy. Gãy công cụ thì chẩn đoán và ghi lại, không chạy lại âm thầm. Commit cục bộ theo danh sách file tường minh, không dòng ghi công AI, không push. Tiếng Việt; nêu riêng đã kiểm và chưa kiểm; không báo đạt khi chưa chạy."

# --- 1. Codex B phase A: B0 + B1 only (dry tag dry-T048-c1 allowed; no screening tag) ---
PA="$COMMON Lượt này CHỈ làm B0 (mục 5, B0.1–B0.6) và B1. Ghi $REPO/$REP/b0-gate.json đúng schema B0.6. Nếu B0 PASS: viết $REPO/$REP/prediction.md (mẫu mục 8) và commit cục bộ các file B1 nêu TRƯỚC khi có bất kỳ started nào. KHÔNG chạy soc-T048-m1 hay soc-T048-c1 ở lượt này (runner sẽ kiểm rồi gọi lượt sau). Nếu B0 không PASS (FAIL offline hoặc CANNOT-VERIFY theo mục 7): ghi lý do vào b0-gate.json và dừng; không viết prediction."
say "phase A codexB (B0+B1) start (xhigh)"
timeout 5h codexB exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$PA" </dev/null >"$HOME/t048-codexB-A.out" 2>&1
say "phase A codexB exit=$?"
clean_pycache
wait_screens 30   # only the dry tag may have used a container

# --- runner gate A: decided from files, not from what the agent says ---
gateA=FAIL
for t in soc-T048-m1 soc-T048-c1; do [ ! -e "$RUNS/$t" ] || die "screening tag $t appeared during phase A"; done
if ! pins_ok; then
  say "gate A: a pinned measurement script changed during phase A"
elif [ ! -s "$REP/b0-gate.json" ]; then
  say "gate A: $REP/b0-gate.json missing"
else
  verdict=$(python3 - "$REP/b0-gate.json" "$OLS/config-T047-s2.json" "$OLS/config-T048-m1.json" "$OLS/config-T048-c1.json" <<'PY' 2>>"$LOG"
import json, sys
g = json.load(open(sys.argv[1]))
reasons = []
if g.get('status') != 'PASS':
    reasons.append('b0 status=%s reasons=%s' % (g.get('status'), g.get('reasons')))
if g.get('mechanism') not in ('builtin', 'fallback'):
    reasons.append('mechanism=%r' % g.get('mechanism'))
if g.get('K') not in (1, 2):
    reasons.append('K=%r' % g.get('K'))
try:
    base = json.load(open(sys.argv[2]))
    for path in sys.argv[3:]:
        cand = json.load(open(path))
        changed = sorted(k for k in base.keys() | cand.keys() if base.get(k) != cand.get(k))
        if not set(changed) <= {'MANUAL_GLOBAL_PLACEMENTS', 'meta'} or 'MANUAL_GLOBAL_PLACEMENTS' not in changed:
            reasons.append('%s changed keys %s' % (path, changed))
        if (cand.get('meta') or {}).get('flow') != 'SoCT048':
            reasons.append('%s meta.flow=%r' % (path, (cand.get('meta') or {}).get('flow')))
        if {k: v for k, v in (cand.get('meta') or {}).items() if k != 'flow'} != {k: v for k, v in (base.get('meta') or {}).items() if k != 'flow'}:
            reasons.append('%s meta differs beyond flow' % path)
        if not cand.get('MANUAL_GLOBAL_PLACEMENTS'):
            reasons.append('%s has empty MANUAL_GLOBAL_PLACEMENTS' % path)
    m1 = json.load(open(sys.argv[3]))['MANUAL_GLOBAL_PLACEMENTS']
    c1 = json.load(open(sys.argv[4]))['MANUAL_GLOBAL_PLACEMENTS']
    if not set(m1) < set(c1) or any(m1[k] != c1[k] for k in m1):
        reasons.append('m1 entries are not a strict subset of c1 with identical targets')
except Exception as exc:
    reasons.append('config check error: %r' % exc)
print(('PASS' if not reasons else 'FAIL') + ' ' + '; '.join(reasons))
PY
)
  say "gate A (files): $verdict"
  pred_commit=$(git log -1 --format=%H -- "$REP/prediction.md")
  if [ "${verdict%% *}" != PASS ]; then
    :
  elif [ -z "$pred_commit" ] || ! git diff --quiet HEAD -- "$REP/prediction.md" "$REP/b0-gate.json" "$OLS/config-T048-m1.json" "$OLS/config-T048-c1.json"; then
    say "gate A: prediction/b0-gate/configs not committed unchanged before the screens"
  elif [ ! -f "$OLS/run_t048_screen.sh" ] || ! bash -n "$OLS/run_t048_screen.sh" 2>>"$LOG"; then
    say "gate A: $OLS/run_t048_screen.sh missing or fails bash -n"
  else
    gateA=PASS
    say "gate A PASS; prediction commit $pred_commit at $(git show -s --format=%cI "$pred_commit")"
  fi
fi

# --- 2. Codex B phase M: m1 only (one cluster) ---
gateM=SKIPPED
if [ "$gateA" = PASS ]; then
  PM="$COMMON B0 và B1 đã PASS (runner đã kiểm $REPO/$REP/b0-gate.json và commit dự đoán). Lượt này CHỈ làm B2 (m1): chạy $REPO/$OLS/run_t048_screen.sh m1 đúng MỘT lần (tag soc-T048-m1, --to OpenROAD.DetailedPlacement), chờ container thoát (theo PID/nhãn, không wait trần), đo bằng collect_t048.py, ghi $REPO/$REP/m1/measure.json và $REPO/$REP/m1/verdict.json theo M-a…M-e. KHÔNG chạy soc-T048-c1 ở lượt này, KHÔNG sửa cơ chế hay định nghĩa cụm, KHÔNG thử cơ chế dự phòng sau m1. Commit cục bộ các file m1."
  say "phase M codexB (m1) start (xhigh)"
  timeout 3h codexB exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$PM" </dev/null >"$HOME/t048-codexB-M.out" 2>&1
  say "phase M codexB exit=$?"
  clean_pycache
  wait_screens 120
  [ ! -e "$RUNS/soc-T048-c1" ] || die "soc-T048-c1 appeared during phase M"
  gateM=FAIL
  if ! pins_ok; then
    say "gate M: a pinned measurement script changed during phase M"
  elif [ ! -s "$REP/m1/verdict.json" ] || [ ! -s "$REP/m1/started.txt" ]; then
    say "gate M: m1 verdict or started marker missing"
  else
    mv=$(python3 - "$REP/m1/verdict.json" "$REP/m1/started.txt" "$(git show -s --format=%cI "$pred_commit")" <<'PY' 2>>"$LOG"
import datetime, json, sys
v = json.load(open(sys.argv[1]))
started = open(sys.argv[2]).read().strip().replace('Z', '+00:00')
order = datetime.datetime.fromisoformat(sys.argv[3]) < datetime.datetime.fromisoformat(started)
print(('PASS' if v.get('status') == 'PASS' and order else 'FAIL'),
      'status=%s prediction_before_started=%s checks=%s' % (v.get('status'), order, json.dumps(v.get('checks'))[:600]))
PY
)
    say "gate M (files): $mv"
    case "$mv" in PASS*) gateM=PASS ;; esac
  fi
fi

# --- 3. Codex B phase C: c1 + report, or report only (stop rule, section 7) ---
if [ "$gateM" = PASS ]; then
  PC="$COMMON m1 đã PASS (runner đã kiểm $REPO/$REP/m1/verdict.json). Lượt này làm B3 và B4: chạy $REPO/$OLS/run_t048_screen.sh c1 đúng MỘT lần (tag soc-T048-c1, --to OpenROAD.RepairDesignPostGRT), chờ container thoát, đo stage 23/24/29/34/36 bằng collect_t048.py, chấm cổng mục 6, ghi $REPO/$REP/c1/verdict.json, rồi viết $REPO/$BAOCAO (mục 9, dòng cuối đúng 'SANGLOC-BAOCAO: DONE'), mục T048 trong EXPERIMENTS.md, AI/NOTES.md, $REPO/$REP/COMMIT-LIST.txt. KHÔNG tag nào khác, KHÔNG flow đầy đủ, KHÔNG Magic."
  say "phase C codexB (c1 + report) start (xhigh)"
  timeout 5h codexB exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$PC" </dev/null >"$HOME/t048-codexB-C.out" 2>&1
  say "phase C codexB exit=$?"
else
  say "gate A=$gateA gate M=$gateM: no further tag (section 7); report-only phase"
  PR0="$COMMON Runner dừng chuỗi theo mục 7: gate A=$gateA, gate M=$gateM (lý do trong $LOG). CHỈ làm B4 trên dữ liệu đã có: viết $REPO/$BAOCAO (mục 9; kết luận FAIL hoặc CANNOT-VERIFY theo mục 6–7, nêu cổng/kiểm nào trượt bằng số và file nguồn; phần chưa đo ghi CHƯA KIỂM), mục T048 trong EXPERIMENTS.md, AI/NOTES.md, $REPO/$REP/COMMIT-LIST.txt; dòng cuối báo cáo đúng 'SANGLOC-BAOCAO: DONE'. KHÔNG chạy docker, KHÔNG tag nào, KHÔNG viết thêm hook."
  [ -z "$(docker ps -q)" ] || die "a container is running before the report-only phase"
  timeout 2h codexB exec -c model_reasoning_effort='"high"' -s danger-full-access "$PR0" </dev/null >"$HOME/t048-codexB-R.out" 2>&1
  say "report-only codexB exit=$?"
  for t in soc-T048-m1 soc-T048-c1; do
    if [ "$gateA" != PASS ] || [ "$t" = soc-T048-c1 ]; then
      [ ! -e "$RUNS/$t" ] || say "VIOLATION: $RUNS/$t exists although its gate failed"
    fi
  done
fi
clean_pycache
wait_screens 180

# One resume if the report is missing its end marker: report only, never a new tag.
if ! tail -n 1 "$BAOCAO" 2>/dev/null | grep -qx 'SANGLOC-BAOCAO: DONE'; then
  PR1="$COMMON Lượt trước dừng khi báo cáo chưa xong. CHỈ làm B4 trên dữ liệu đã có trong $REPO/$REP/: viết $REPO/$BAOCAO (dòng cuối 'SANGLOC-BAOCAO: DONE'), $REPO/$REP/COMMIT-LIST.txt. KHÔNG chạy docker, KHÔNG mở hay chạy lại tag; phần chưa đo ghi CHƯA KIỂM."
  say "report marker missing; codexB resume (report only)"
  [ -z "$(docker ps -q)" ] || die "a container is running before resume"
  timeout 2h codexB exec -c model_reasoning_effort='"high"' -s danger-full-access "$PR1" </dev/null >"$HOME/t048-codexB-resume.out" 2>&1
  say "resume codexB exit=$?"
fi
[ -z "$(docker ps -q --filter label=t048.screen)" ] || die "a screen container appeared after the report phase"
pins_ok || say "WARNING: a pinned measurement script changed; reviewer must flag it"

# --- 4. independent review: Codex A, fallback agy2 ---
review_ok() { tail -n 1 "$RASOAT" 2>/dev/null | grep -qxE 'SANGLOC-REVIEW: (PASS|FAIL|CANNOT-VERIFY)'; }
if [ -f "$BAOCAO" ]; then
  PR="Thư mục làm việc: $REPO (dùng đường dẫn tuyệt đối). Đọc $REPO/AI/AGENTS.md, $REPO/$DE (đặc biệt mục 4, 6, 7, 10), báo cáo $REPO/$BAOCAO và thư mục $REPO/$REP/. Bạn là NGƯỜI RÀ ĐỘC LẬP. Chỉ đọc: KHÔNG chạy docker/openlane/magic, KHÔNG sửa file nào ngoài $REPO/$RASOAT, KHÔNG git commit/push. Tự viết Python chỉ đọc riêng (không import cluster_t048.py, collect_t048.py, measure_t047.py, recalibrate_b06.py, collect_screen.py hay script nào của người làm) để làm đủ 5 việc của mục 10: hợp lệ lượt; dựng lại định nghĩa cụm; kiểm cơ chế có tác dụng ở stage 23/24/29/36; tính lại N600/vòng/p95 theo luật Phụ lục A, HPWL, clock và T1/T2 trên net toàn chip; kiểm không có số 0 thay cho phần chưa đo và kết luận khớp mục 6–7. Kiểm sha256 ba script ghim ($PIN_MEASURE, $PIN_RECAL, $PIN_COLLECT) và commit dự đoán trước started. Tiếng Việt; nêu sai lệch (số, file:dòng), lỗi chặn, chưa kiểm. Dòng CUỐI CÙNG đúng một trong: SANGLOC-REVIEW: PASS, SANGLOC-REVIEW: FAIL, SANGLOC-REVIEW: CANNOT-VERIFY."
  reviewer=none
  if command -v codexA >/dev/null; then
    say "review codexA start"
    timeout 3h codexA exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$PR" </dev/null >"$HOME/t048-codexA.out" 2>&1
    say "review codexA exit=$?"
    review_ok && reviewer=codexA
  fi
  if [ "$reviewer" = none ]; then
    if grep -qiE 'usage limit|rate limit|quota|429|exceeded' "$HOME/t048-codexA.out" 2>/dev/null; then
      say "codexA looks out of quota (see ~/t048-codexA.out); falling back to agy2"
    else
      say "codexA gave no verdict line; falling back to agy2"
    fi
    [ -f "$RASOAT" ] && mv "$RASOAT" "$HOME/t048-rasoat-codexA-partial-$(date +%s).md"
    if command -v agy2 >/dev/null && agy models 2>/dev/null | grep -q "$MODEL"; then
      say "review agy2 start ($MODEL)"
      timeout 3h agy2 --model "$MODEL" --mode auto -p "$PR" </dev/null >"$HOME/t048-agy2.out" 2>&1
      say "review agy2 exit=$?"
      review_ok && reviewer=agy2
    else
      say "agy2 or model $MODEL unavailable"
    fi
  fi
  say "reviewer=$reviewer; verdict: $(tail -n 1 "$RASOAT" 2>/dev/null)"
else
  say "no $BAOCAO; review skipped"
fi
clean_pycache

# --- 5. commit an explicit list of small files (never runs/, never ODB/DEF/SPEF/GDS) ---
files=()
for f in "$BAOCAO" "$RASOAT" AI/NOTES.md "$OLS/EXPERIMENTS.md" "$OLS/flow_t048.py" "$OLS/cluster_t048.py" \
         "$OLS/collect_t048.py" "$OLS/dryrun_t048.py" "$OLS/run_t048_screen.sh" \
         "$OLS/config-T048-m1.json" "$OLS/config-T048-c1.json" \
         "$REP/COMMIT-LIST.txt" "$REP/prediction.md" "$REP/b0-gate.json"; do
  [ -f "$f" ] && files+=("$f")
done
if [ -f "$REP/COMMIT-LIST.txt" ]; then
  while IFS= read -r f; do
    f=${f%$'\r'}; [ -n "$f" ] || continue
    case "$f" in "$REP"/*) ;; *) say "skip (outside $REP): $f"; continue ;; esac
    case "$f" in *runs/*|*..*|*.odb|*.def|*.spef|*.gds|*__pycache__*) say "skip (forbidden): $f"; continue ;; esac
    [ -f "$f" ] || { say "skip (missing): $f"; continue; }
    [ "$(stat -c %s "$f")" -le 1048576 ] || { say "skip (>1 MiB): $f"; continue; }
    files+=("$f")
  done <"$REP/COMMIT-LIST.txt"
fi
for f in "${files[@]}"; do [ "$(stat -c %s "$f")" -le 1048576 ] || die "$f is larger than 1 MiB; refusing to commit"; done
if [ "${#files[@]}" -gt 0 ]; then
  git add -- "${files[@]}" >>"$LOG" 2>&1
  if git diff --cached --name-only | grep -qE '(^|/)runs/|\.(odb|def|spef|gds)$'; then die "runs/ or a heavy file staged; refusing to commit"; fi
  if git diff --cached --name-only | grep -qE '^SoC/(rtl/|SPEC\.md)|picorv32\.v|config-T042-d\.json|config-T047-s2\.json|flow_t040\.py|measure_t047\.py|soc-T047/'; then
    die "a forbidden file is staged (section 3); refusing to commit"
  fi
  if ! git diff --cached --quiet; then
    git commit -q -m "AI: T048 hook screening (cluster placement on s2, report and independent review)" >>"$LOG" 2>&1 \
      && say "committed: ${files[*]}"
  fi
fi
[ -z "$(git status --porcelain --untracked-files=no)" ] || say "warning: tracked files still modified: $(git status --porcelain --untracked-files=no | tr '\n' ' ')"

# --- 6. push (refuse if any unpushed commit carries an AI attribution line or touches a forbidden path) ---
if [ -n "$(git log "origin/$BR..HEAD" --oneline)" ]; then
  if git log "origin/$BR..HEAD" --format=%B | grep -qiE 'Co-Authored-By|Claude-Session|Generated with'; then
    die "unpushed commit has an AI attribution line; fix history before pushing"
  fi
  if git diff --name-only "origin/$BR" HEAD | grep -qE '^SoC/(rtl/|SPEC\.md)|picorv32\.v|(^|/)runs/|soc-T047/'; then
    die "unpushed commits touch a forbidden path; leave for Claude"
  fi
  if ! git push -q origin "HEAD:$BR" >>"$LOG" 2>&1; then
    git fetch -q origin "$BR" && git merge -q --no-edit FETCH_HEAD >>"$LOG" 2>&1 && git push -q origin "HEAD:$BR" >>"$LOG" 2>&1 \
      || die "push failed after merge"
  fi
  say "pushed $(git rev-parse --short HEAD)"
fi
say "done: gateA=$gateA gateM=$gateM; Claude reads $BAOCAO and $RASOAT (verdict: $(tail -n 1 "$RASOAT" 2>/dev/null))"
exit 0
