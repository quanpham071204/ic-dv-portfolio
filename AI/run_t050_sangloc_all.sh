#!/usr/bin/env bash
# T050 PA1 screening (AI/T050-DE.md), one detached chain:
#   merge -> preflight -> worker phase A (B0 offline + B1 dry run dry-T050 + B2 prediction commit; no screening tag)
#   -> gate A (b0-gate.json PASS, dry run PASS, prediction.md/gates.json committed unchanged)
#   -> worker phase QS (soc-T050-QS) -> gate QS -> phase QU (soc-T050-QU) -> gate QU
#   -> phase QC (soc-T050-QC, clock net6044) -> gate QC, only if b0-gate.json says qc=RUN;
#      qc=SKIPPED-BY-DESIGN (no bank 5 clock baseline) skips QC only, never creates the tag (DE "Sửa đổi lần chạy lại" (a)-(c))
#   -> worker phase F: B5 model + B6 report (if any gate failed: report-only phase, no further tag; section 6)
# Rerun 2026-11-20: files left by the first run in $REP (and its AI/T050-BAOCAO.md, AI/T050-RASOAT.md) are moved,
# never deleted, to $REP/prev-run-1/ and committed locally before the worker starts (DE amendment (f)).
#   -> independent review by the other Codex account -> commit an explicit file list -> push.
# Roles (AI/T050-DE.md header and section 12): worker codexA, reviewer codexB. The agy fallback model comes
# only from AGY_MODEL (no hard-coded default: gemini-4-carbon-high is Ultra-only and unusable on Quân's Pro plan,
# argon is out of capacity/quota; Quân names a Pro model at run time). Empty AGY_MODEL = agy fallback disabled.
# Even when set, this runner never calls agy itself (agy works by hand in its own worktree), so the runner's
# only automatic fallback is swapping the two accounts BEFORE the run:  T050_WORKER=codexB bash ...
# Run under nohup:  setsid nohup bash AI/run_t050_sangloc_all.sh >/dev/null 2>&1 &
# No bare `wait` and no `exec > >(tee ...)` (L65): every agent call runs in the foreground under `timeout`,
# logging appends to $LOG directly. Screen containers are detached by the worker (setsid, flock, L62); this
# runner waits for them by label and lock, polling, never by `wait`.
# This runner never declares a pass of criterion 10(e); it only routes on files and logs what it saw.
set -u
REPO="$HOME/soc-teleport"
BR=claude/keen-ptolemy-87e1d3
LOG="$HOME/t050-sangloc.log"
REP=SoC/reports/m6-l2/soc-T050
OLS=SoC/openlane/soc
RUNS=$OLS/runs
DRUN="$RUNS/soc-25mhz-T042-d"
DE=AI/T050-DE.md
BAOCAO=AI/T050-BAOCAO.md
RASOAT=AI/T050-RASOAT.md
LOCKDIR="$HOME/.t050-sangloc.lockdir"
PREV="$REP/prev-run-1"
AGY_MODEL=${AGY_MODEL:-}
TAGS="dry-T050 soc-T050-QS soc-T050-QU soc-T050-QC"
WORKER=${T050_WORKER:-codexA}
case "$WORKER" in
  codexA) REVIEWER=codexB ;;
  codexB) REVIEWER=codexA ;;
  *) echo "T050_WORKER must be codexA or codexB" >&2; exit 1 ;;
esac
# Registered input hashes (AI/T050-DE.md B0.1); the worker re-hashes them in B0 as well.
SHA_ODB42=0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4
SHA_DEF42=c372c7e32d340c33a961c6b302c73cf09b0652ed7cce310cb68a2095ed4ff08f
SHA_SPEF52=475caa1e21545c56887b5d6b21ad0136fe6783831da027915531d174e5571b55
SHA_VIOL=4f1771ef6a7d55c0ef24a575ee8399d00ea0f9655c3702052ecc859046f4675e
ODB42="$DRUN/42-soc-repairantennaspostdrt/soc_top.odb"
DEF42="$DRUN/42-soc-repairantennaspostdrt/soc_top.def"
SPEF52="$DRUN/52-openroad-rcx/max/soc_top.max.spef"
VIOL=SoC/reports/m6-l2/soc-T042/attempt-d/violations.csv

say() { echo "[$(date -u +%FT%TZ)] $*" >>"$LOG"; }
die() { say "ABORT: $*"; exit 1; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
clean_pycache() { find "$REP" "$OLS" -maxdepth 2 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
looks_out_of_quota() { grep -qiE 'usage limit|rate limit|quota|429|exceeded' "$1" 2>/dev/null; }
# Poll until no T050 screen container runs and the shared lock is free (cap in minutes).
wait_screens() {
  local cap=$1 n=0
  while [ -n "$(docker ps -q --filter label=t050.screen)" ] || ! flock -n "$HOME/.openlane.lock" true; do
    [ "$n" -lt "$cap" ] || { say "wait cap ${cap} min reached; screen still running; leave for Claude"; exit 3; }
    [ $((n % 10)) -eq 0 ] && say "waiting for t050 screen container / lock (min $n)"
    sleep 60; n=$((n+1))
  done
  say "no t050 screen container running, lock free"
}
# Run one worker/reviewer phase in the foreground under a wall-clock cap; never in the background.
run_agent() {  # who cap effort out prompt
  local who=$1 cap=$2 effort=$3 out=$4 prompt=$5 rc
  timeout "$cap" "$who" exec -s danger-full-access -c "model_reasoning_effort=\"$effort\"" "$prompt" </dev/null >"$out" 2>&1
  rc=$?
  say "$who exit=$rc (cap $cap, effort $effort, output $out)"
  looks_out_of_quota "$out" && say "WARNING: $out mentions a usage/quota limit; check before trusting this phase"
  return 0
}
# Tags after $1 in the chain must not exist yet.
no_later_tags() {
  local seen=0 t
  for t in soc-T050-QS soc-T050-QU soc-T050-QC; do
    [ "$seen" -eq 1 ] && { [ ! -e "$RUNS/$t" ] || die "tag $t appeared before its gate"; }
    [ "$t" = "$1" ] && seen=1
  done
}
# The registered prediction and thresholds must be the ones frozen at gate A.
frozen_ok() {
  [ "$(sha "$REP/prediction.md")" = "$PRED_SHA" ] && [ "$(sha "$REP/gates.json")" = "$GATES_SHA" ] &&
    git diff --quiet HEAD -- "$REP/prediction.md" "$REP/gates.json"
}
# Gate for one screening tag, decided from files only (AI/T050-DE.md sections 4, 6, 8).
tag_gate() {  # X (QS|QU|QC) -> echoes "PASS ..." or "FAIL ..."
  local X=$1
  if ! frozen_ok; then echo "FAIL prediction.md or gates.json changed after gate A"; return; fi
  python3 - "$REP/$X/verdict.json" "$REP/$X/started.json" "$REP/$X/finished.json" "$PRED_TIME" <<'PY' 2>>"$LOG"
import datetime, json, sys
def ts(s):
    return datetime.datetime.fromisoformat(str(s).strip().replace('Z', '+00:00'))
reasons = []
try:
    v = json.load(open(sys.argv[1]))
    st = json.load(open(sys.argv[2]))
    fi = json.load(open(sys.argv[3]))
except Exception as exc:
    print('FAIL missing or unreadable verdict/started/finished: %r' % exc)
    sys.exit(0)
if v.get('status') != 'PASS':
    reasons.append('status=%s' % v.get('status'))
try:
    if not ts(sys.argv[4]) < ts(st.get('utc')):
        reasons.append('prediction commit not before started')
except Exception as exc:
    reasons.append('started time unreadable: %r' % exc)
if fi.get('oom_killed') is not False:
    reasons.append('oom_killed=%r' % fi.get('oom_killed'))
if fi.get('timed_out') is not False:
    reasons.append('timed_out=%r' % fi.get('timed_out'))
if fi.get('exit') != 0:
    reasons.append('exit=%r' % fi.get('exit'))
gates = v.get('gates') or {}
bad = sorted(k for k, g in gates.items() if (g.get('status') if isinstance(g, dict) else g) != 'PASS')
for h in ('H1', 'H2', 'H3', 'H4', 'H5', 'H6'):
    if h not in gates:
        bad.append(h + ':missing')
if bad:
    reasons.append('gates not PASS: %s' % ','.join(bad))
print(('PASS' if not reasons else 'FAIL') + ' ' + '; '.join(reasons))
PY
}

cd "$REPO" || exit 1
mkdir "$LOCKDIR" 2>/dev/null || { say "ABORT: another T050 runner holds $LOCKDIR"; exit 1; }
trap 'rmdir "$LOCKDIR" 2>/dev/null' EXIT
say "=== T050 screening runner start (pid $$); worker=$WORKER reviewer=$REVIEWER"
if [ -z "$AGY_MODEL" ]; then
  say "agy fallback disabled: no AGY_MODEL"
else
  say "agy fallback model AGY_MODEL=$AGY_MODEL (manual only, in its own worktree; this runner does not call agy)"
fi
[ "$WORKER" = codexA ] || say "roles swapped by T050_WORKER=$WORKER"

# --- 0. preflight (nothing is launched before all of these pass) ---
[ "$(git rev-parse --abbrev-ref HEAD)" = "$BR" ] || die "wrong branch"
git diff --quiet && git diff --cached --quiet || die "tracked files modified; commit or stash first"
git fetch -q origin "$BR" && git merge -q --no-edit FETCH_HEAD >>"$LOG" 2>&1 || die "merge failed"
grep -q '^## 6. Cổng dừng cứng' "$DE" || die "$DE missing or without section 6"
grep -q 'soc-T050-QC' "$DE" || die "$DE does not register soc-T050-QC"
grep -q 'timeout 40m' "$DE" || die "$DE does not register the 40 min tag limit"
grep -q '^## Sửa đổi lần chạy lại 2026-11-20' "$DE" || die "$DE lacks the rerun amendment section"
[ -z "$(docker ps -q)" ] || die "containers running; machine must be idle"
flock -n "$HOME/.openlane.lock" true || die "$HOME/.openlane.lock is held by another flow"
for f in "$ODB42" "$DEF42" "$SPEF52" "$VIOL"; do [ -s "$f" ] || die "missing $f"; done
[ "$(sha "$ODB42")" = "$SHA_ODB42" ] || die "ODB d42 hash differs (CANNOT-VERIFY, section 4 B0.1)"
[ "$(sha "$DEF42")" = "$SHA_DEF42" ] || die "DEF d42 hash differs (CANNOT-VERIFY, section 4 B0.1)"
[ "$(sha "$SPEF52")" = "$SHA_SPEF52" ] || die "SPEF max d52 hash differs (CANNOT-VERIFY, section 4 B0.1)"
[ "$(sha "$VIOL")" = "$SHA_VIOL" ] || die "violations d hash differs (CANNOT-VERIFY, section 4 B0.1)"
say "preflight: four registered input hashes match"

# --- 0b. archive the first run (move, never delete) so the rerun starts from a clean T050 state ---
# Anything already in $REP (except prev-run-*) and the first run's report/review go to $PREV, one local commit.
archive_first_run() {
  local src=() f dst moved=()
  if [ -d "$REP" ]; then
    while IFS= read -r -d '' f; do src+=("$f"); done < <(find "$REP" -mindepth 1 -maxdepth 1 ! -name 'prev-run-*' -print0 | sort -z)
  fi
  for f in "$BAOCAO" "$RASOAT"; do [ -e "$f" ] && src+=("$f"); done
  [ "${#src[@]}" -gt 0 ] || { say "archive: nothing from a previous run in $REP; nothing moved"; return 0; }
  if [ -e "$PREV" ] && [ -n "$(ls -A "$PREV" 2>/dev/null)" ]; then
    die "$PREV already holds files and $REP has new ones (${src[*]}); refusing to overwrite; needs Claude/Quân"
  fi
  mkdir -p "$PREV"
  for f in "${src[@]}"; do
    dst="$PREV/$(basename "$f")"
    [ ! -e "$dst" ] || die "archive target $dst exists"
    if git ls-files --error-unmatch -- "$f" >/dev/null 2>&1; then
      git mv -- "$f" "$dst" >>"$LOG" 2>&1 || die "git mv $f failed"
    else
      mv -- "$f" "$dst" || die "mv $f failed"
      git add -- "$dst" >>"$LOG" 2>&1 || die "git add $dst failed"
    fi
    moved+=("$f")
  done
  say "archive: moved to $PREV: ${moved[*]}"
  if ! git diff --cached --quiet; then
    git diff --cached --name-only | grep -qvE "^($REP/|AI/T050-(BAOCAO|RASOAT)\.md$)" && die "archive staged a path outside $REP or the T050 report/review"
    git commit -q -m "T050: move first run B0 files, report and review to soc-T050/prev-run-1 before rerun" >>"$LOG" 2>&1 \
      || die "archive commit failed"
    say "archive committed locally: $(git rev-parse --short HEAD)"
  fi
}
archive_first_run
for t in $TAGS; do [ ! -e "$RUNS/$t" ] || die "tag $t already used ($RUNS/$t exists); needs Claude/Quân"; done
for f in "$BAOCAO" "$RASOAT" "$REP/prediction.md" "$REP/gates.json" "$REP/b0-gate.json" "$REP/QS" "$REP/QU" "$REP/QC"; do
  [ ! -e "$f" ] || die "$f already exists; this runner must start from a clean T050 state"
done
command -v "$WORKER" >/dev/null || die "$WORKER wrapper missing"
command -v "$REVIEWER" >/dev/null || say "warning: $REVIEWER wrapper missing; review will be skipped (no third reviewer)"
mkdir -p "$REP" "$HOME/t050-scratch"
free -g | sed -n 1,3p >>"$LOG"

COMMON="Thư mục làm việc: $REPO (dùng đường dẫn tuyệt đối). Đọc $REPO/AI/AGENTS.md và $REPO/$DE (toàn bộ; mục "Sửa đổi lần chạy lại 2026-11-20" thắng chỗ khác). Bạn là NGƯỜI LÀM ($WORKER). Dữ liệu lượt đầu nằm ở $REPO/$PREV/ (chỉ đọc, không sửa, không dùng làm kết quả lượt này). Tuân thủ mọi điều cấm mục 3 (không sửa RTL/SPEC/SDC/Liberty/picorv32.v, không ghi vào runs/soc-25mhz-T042-d hay runtime/ cũ, ECO chỉ trên bản sao d42 trong thư mục tag mới, không cha07, không dont_touch cả driver lẫn tải). Không sửa $REPO/AI/run_t050_sangloc_all.sh. Mỗi tag một lần, kiểm chưa tồn tại trước khi chạy; mỗi container chạy qua $REPO/$OLS/run_t050_tag.sh với timeout 40m, setsid, flock ~/.openlane.lock, nhãn t050.screen; ghi started.json TRƯỚC khi container chạy và finished.json sau (mục 4). Gãy công cụ thì chẩn đoán và ghi lại, không chạy lại, không mở tag cứu. Commit cục bộ theo danh sách file tường minh, không dòng ghi công AI, không push. Tiếng Việt cho báo cáo, tiếng Anh cho code; nêu riêng đã kiểm và chưa kiểm; không báo đạt khi chưa chạy; số không đo được là null + CHƯA KIỂM, không bao giờ 0."

# --- 1. worker phase A: B0 + B1 (dry-T050) + B2 only; no screening tag ---
PA="$COMMON Lượt này CHỈ làm B0 (mục 4, B0.1–B0.7), B1 (chạy khô đọc-chỉ, tag dry-T050, một lần) và B2. Đầu phiên ghi hạn mức tuần (/status) vào preflight-b0.json khóa quota_week_start; dưới mức an toàn thì dừng ở ranh giới B. Ghi $REPO/$REP/preflight-b0.json, $REPO/$REP/manifest-324.json, $REPO/$REP/dryrun-t050.json và $REPO/$REP/b0-gate.json đúng schema B0.7 cộng hai trường qc (RUN hoặc SKIPPED-BY-DESIGN) và clock_bank5 (Sửa đổi (a)). Thiếu số clock bank 5 chỉ làm qc=SKIPPED-BY-DESIGN (CHƯA KIỂM), không chặn B0.7/B1; không mở tag hay chạy STA mới để lấy nền clock (Sửa đổi (c)). Ghi sha256 cũ/mới so với $REPO/$PREV/ (Sửa đổi (f)). Viết $REPO/$OLS/run_t050_tag.sh (chưa chạy tag sàng lọc nào). Nếu B0 và B1 PASS: viết $REPO/$REP/prediction.md (mẫu mục 9) và $REPO/$REP/gates.json (ngưỡng mục 5–6, gồm H9 ≤ 60/≤ 60), (gates.json luôn có khóa QC: ngưỡng QC nếu qc=RUN, hoặc {status: SKIPPED-BY-DESIGN}), rồi commit cục bộ các file này TRƯỚC bất kỳ started nào. KHÔNG chạy soc-T050-QS, soc-T050-QU hay soc-T050-QC ở lượt này (runner sẽ kiểm rồi gọi lượt sau). Nếu B0/B1 không PASS: ghi lý do vào b0-gate.json và dừng; không viết prediction."
say "phase A $WORKER (B0+B1+B2) start (xhigh)"
run_agent "$WORKER" 5h xhigh "$HOME/t050-$WORKER-A.out" "$PA"
clean_pycache
wait_screens 45   # only the dry tag may have used a container
no_later_tags dry-T050
[ ! -e "$RUNS/soc-T050-QS" ] || die "screening tag soc-T050-QS appeared during phase A"

# --- gate A: decided from files, not from what the agent says ---
gateA=FAIL
QC_MODE=UNKNOWN
PRED_SHA=""; GATES_SHA=""; PRED_TIME=""
if [ ! -s "$REP/b0-gate.json" ]; then
  say "gate A: $REP/b0-gate.json missing"
else
  verdict=$(python3 - "$REP/b0-gate.json" "$REP/gates.json" <<'PY' 2>>"$LOG"
import json, sys
reasons = []
g = json.load(open(sys.argv[1]))
if g.get('status') != 'PASS':
    reasons.append('b0 status=%s reasons=%s' % (g.get('status'), g.get('reasons')))
if g.get('dryrun') != 'PASS':
    reasons.append('dryrun=%r' % g.get('dryrun'))
if g.get('hashes_ok') is not True:
    reasons.append('hashes_ok=%r' % g.get('hashes_ok'))
# Rerun amendment (a): missing bank 5 clock data only skips QC; the field itself is mandatory.
if g.get('qc') not in ('RUN', 'SKIPPED-BY-DESIGN'):
    reasons.append('qc=%r (must be RUN or SKIPPED-BY-DESIGN)' % g.get('qc'))
if 'clock_bank5' not in g:
    reasons.append('clock_bank5 missing')
try:
    gates = json.dumps(json.load(open(sys.argv[2])))
    for key in ('H7', 'H9', 'QC'):
        if key not in gates:
            reasons.append('gates.json lacks %s' % key)
except Exception as exc:
    reasons.append('gates.json unreadable: %r' % exc)
print(('PASS' if not reasons else 'FAIL') + ' ' + '; '.join(reasons))
PY
)
  say "gate A (files): $verdict"
  QC_MODE=$(python3 -c 'import json,sys; q=json.load(open(sys.argv[1])).get("qc"); print(q if q in ("RUN","SKIPPED-BY-DESIGN") else "UNKNOWN")' "$REP/b0-gate.json" 2>>"$LOG" || echo UNKNOWN)
  say "gate A: qc=$QC_MODE (from b0-gate.json)"
  pred_commit=$(git log -1 --format=%H -- "$REP/prediction.md")
  gates_commit=$(git log -1 --format=%H -- "$REP/gates.json")
  if [ "${verdict%% *}" != PASS ]; then
    :
  elif [ -z "$pred_commit" ] || [ -z "$gates_commit" ] || ! git diff --quiet HEAD -- "$REP/prediction.md" "$REP/gates.json" "$REP/b0-gate.json"; then
    say "gate A: prediction.md/gates.json/b0-gate.json not committed unchanged before the screens"
  elif [ ! -f "$OLS/run_t050_tag.sh" ] || ! bash -n "$OLS/run_t050_tag.sh" 2>>"$LOG"; then
    say "gate A: $OLS/run_t050_tag.sh missing or fails bash -n"
  elif ! grep -q 'timeout 40m' "$OLS/run_t050_tag.sh" || ! grep -q 't050.screen' "$OLS/run_t050_tag.sh" || ! grep -q 'openlane.lock' "$OLS/run_t050_tag.sh"; then
    say "gate A: run_t050_tag.sh lacks timeout 40m, label t050.screen or the openlane lock"
  else
    PRED_SHA=$(sha "$REP/prediction.md"); GATES_SHA=$(sha "$REP/gates.json")
    PRED_TIME=$(git show -s --format=%cI "$pred_commit")
    gateA=PASS
    [ "$QC_MODE" = RUN ] || say "QC SKIPPED-BY-DESIGN (CHƯA KIỂM): no bank 5 clock baseline; QC will not run, soc-T050-QC must not be created; 4 clock nets = UNKNOWN in B5 (DE amendment (a))"
    say "gate A PASS; prediction commit $pred_commit at $PRED_TIME; prediction.md $PRED_SHA; gates.json $GATES_SHA"
  fi
fi

# --- 2. screening phases, strictly in order, each only if the previous gate passed ---
gateQS=SKIPPED; gateQU=SKIPPED; gateQC=SKIPPED
prev=$gateA
for X in QS QU QC; do
  tag="soc-T050-$X"
  [ "$prev" = PASS ] || break
  if [ "$X" = QC ] && [ "$QC_MODE" != RUN ]; then
    gateQC=SKIPPED-BY-DESIGN
    [ ! -e "$RUNS/$tag" ] || die "$tag exists although QC is SKIPPED-BY-DESIGN"
    say "phase QC SKIPPED-BY-DESIGN (CHƯA KIỂM, not PASS, not FAIL): qc=$QC_MODE in b0-gate.json; tag $tag not created"
    break
  fi
  case $X in
    QS) what="B3 (Q-stub, bank7/dout0[7])" ;;
    QU) what="B4 (Q-U, _16400_; Q-stub đã PASS)" ;;
    QC) what="B4b (Q-clock, net6044; Q-stub và Q-U đã PASS; clock thiếu độ phủ = UNKNOWN, không PASS)" ;;
  esac
  PX="$COMMON Các cổng trước đã PASS (runner đã kiểm file; dự đoán commit $pred_commit). Lượt này CHỈ làm $what: chạy $REPO/$OLS/run_t050_tag.sh $X đúng MỘT lần (tag $tag, timeout 40m), chờ container thoát (theo PID/nhãn, không wait trần), đo bằng collect_t050.py, chấm H1–H6 mục 6 với ngưỡng đã đăng ký trong $REPO/$REP/gates.json (không sửa prediction.md hay gates.json), ghi $REPO/$REP/$X/measure.json và $REPO/$REP/$X/verdict.json (schema mục 4, có đủ khóa H1..H6). KHÔNG chạy tag nào khác ở lượt này, KHÔNG làm B5, KHÔNG viết thêm mẫu. Commit cục bộ các file $X (không runs/, không DEF/ODB/SPEF)."
  say "phase $X $WORKER start (xhigh)"
  [ -z "$(docker ps -q)" ] || die "a container is running before phase $X"
  run_agent "$WORKER" 2h xhigh "$HOME/t050-$WORKER-$X.out" "$PX"
  clean_pycache
  wait_screens 60
  no_later_tags "$tag"
  gv=$(tag_gate "$X")
  say "gate $X (files): $gv"
  case "$gv" in PASS*) res=PASS ;; *) res=FAIL ;; esac
  case $X in QS) gateQS=$res ;; QU) gateQU=$res ;; QC) gateQC=$res ;; esac
  prev=$res
done

# --- 3. worker phase F: B5 + B6 if all three screens passed, otherwise report only (section 6) ---
[ -z "$(docker ps -q)" ] || die "a container is running before the final phase"
if [ "$gateQC" = PASS ]; then
  QCNOTE="QS, QU và QC đã PASS (runner đã kiểm $REPO/$REP/{QS,QU,QC}/verdict.json)."
elif [ "$gateQC" = SKIPPED-BY-DESIGN ] && [ "$gateQS" = PASS ] && [ "$gateQU" = PASS ]; then
  QCNOTE="QS và QU đã PASS (runner đã kiểm $REPO/$REP/{QS,QU}/verdict.json); QC = SKIPPED-BY-DESIGN (CHƯA KIỂM, không có nền clock bank 5). Theo Sửa đổi (a)/(b): ghi nhóm clock chưa có mẫu đo, 4 net clock = UNKNOWN; H7/H9 tính với vi phạm clock là phần dư chưa xử lý (cộng ít nhất 4 cap + 1 slew, đếm lại từ manifest); không bỏ vế UNKNOWN của H7; báo riêng phần dư dữ liệu/macro và phần dư clock."
else
  QCNOTE=""
fi
if [ -n "$QCNOTE" ]; then
  PF="$COMMON $QCNOTE Lượt này làm B5 (offline, không tag, không docker): mô hình hiệu chuẩn phủ 324 net, ghi $REPO/$REP/model-324.json đúng schema B5 (residual slew/cap, unknown, H7, H9); rồi B6: viết $REPO/$BAOCAO (mục 10, so phần dư với 60/60 và 326/259; dòng cuối đúng 'T050-BAOCAO: DONE'), mục T050 trong EXPERIMENTS.md, AI/NOTES.md, $REPO/$REP/COMMIT-LIST.txt. Quyết định mở full là của Claude + Quân: không viết 'đạt (e)' hay 'nên mở full' như kết luận. KHÔNG tag nào, KHÔNG flow đầy đủ, KHÔNG Magic."
  say "phase F $WORKER (B5 + report) start (xhigh)"
  run_agent "$WORKER" 4h xhigh "$HOME/t050-$WORKER-F.out" "$PF"
else
  say "gateA=$gateA gateQS=$gateQS gateQU=$gateQU gateQC=$gateQC qc=$QC_MODE: no further tag, no B5 (section 6); report-only phase"
  PR0="$COMMON Runner dừng chuỗi theo mục 6: gate A=$gateA, QS=$gateQS, QU=$gateQU, QC=$gateQC (lý do trong $LOG). CHỈ làm B6 trên dữ liệu đã có: viết $REPO/$BAOCAO (mục 10; kết luận FAIL hoặc CANNOT-VERIFY theo mục 6–8, nêu cổng nào trượt bằng số và file nguồn; phần chưa đo ghi CHƯA KIỂM; ghi rõ chốt T042-d, 10(e) chưa đạt 351/284), mục T050 trong EXPERIMENTS.md, AI/NOTES.md, $REPO/$REP/COMMIT-LIST.txt; dòng cuối báo cáo đúng 'T050-BAOCAO: DONE'. KHÔNG chạy docker, KHÔNG tag nào, KHÔNG làm B5, KHÔNG viết thêm mẫu."
  run_agent "$WORKER" 2h high "$HOME/t050-$WORKER-R.out" "$PR0"
  for t in soc-T050-QS soc-T050-QU soc-T050-QC; do
    case $t in
      soc-T050-QS) allowed=$gateA ;;
      soc-T050-QU) allowed=$gateQS ;;
      soc-T050-QC) allowed=$gateQU ;;
    esac
    [ "$allowed" = PASS ] || [ ! -e "$RUNS/$t" ] || say "VIOLATION: $RUNS/$t exists although its gate failed"
  done
  [ "$QC_MODE" = RUN ] || [ ! -e "$RUNS/soc-T050-QC" ] || say "VIOLATION: $RUNS/soc-T050-QC exists although QC is SKIPPED-BY-DESIGN"
fi
clean_pycache
wait_screens 60

# One resume if the report is missing its end marker: report only, never a new tag.
if ! tail -n 1 "$BAOCAO" 2>/dev/null | grep -qx 'T050-BAOCAO: DONE'; then
  PR1="$COMMON Lượt trước dừng khi báo cáo chưa xong. CHỈ làm B6 trên dữ liệu đã có trong $REPO/$REP/: viết $REPO/$BAOCAO (dòng cuối 'T050-BAOCAO: DONE'), $REPO/$REP/COMMIT-LIST.txt. KHÔNG chạy docker, KHÔNG mở hay chạy lại tag, KHÔNG sửa model-324.json; phần chưa đo ghi CHƯA KIỂM."
  say "report marker missing; $WORKER resume (report only)"
  [ -z "$(docker ps -q)" ] || die "a container is running before resume"
  run_agent "$WORKER" 2h high "$HOME/t050-$WORKER-resume.out" "$PR1"
fi
[ -z "$(docker ps -q --filter label=t050.screen)" ] || die "a screen container appeared after the report phase"
if [ -n "$PRED_SHA" ] && ! frozen_ok; then say "WARNING: prediction.md or gates.json changed after gate A; reviewer must flag it"; fi
# Log the model residual for Claude (informational only; H7/H9 are judged by Claude + Quân and the reviewer).
if [ -s "$REP/model-324.json" ]; then
  say "model-324.json (as written by the worker, not verified): $(python3 -c 'import json,sys; m=json.load(open(sys.argv[1])); print({k: m.get(k) for k in ("residual","unknown","H7","H9")})' "$REP/model-324.json" 2>&1)"
fi

# --- 4. independent review by the other account (no third reviewer wired in; agy only by hand with AGY_MODEL) ---
review_ok() { tail -n 1 "$RASOAT" 2>/dev/null | grep -qxE 'T050-REVIEW: (PASS|FAIL|CANNOT-VERIFY)'; }
reviewer=none
if [ -f "$BAOCAO" ] && command -v "$REVIEWER" >/dev/null; then
  PR="Thư mục làm việc: $REPO (dùng đường dẫn tuyệt đối). Đọc $REPO/AI/AGENTS.md, $REPO/$DE (đặc biệt mục 4–8 và 11), báo cáo $REPO/$BAOCAO, thư mục $REPO/$REP/ và log $LOG. Bạn là NGƯỜI RÀ ĐỘC LẬP ($REVIEWER; người làm là $WORKER). Chỉ đọc: KHÔNG chạy docker/openlane/magic, KHÔNG sửa file nào ngoài $REPO/$RASOAT, KHÔNG git commit/push. Tự viết Python chỉ đọc riêng (không import eco_t050.py, collect_t050.py, dryrun_t050.py hay script nào của người làm) để làm đủ 5 việc của mục 11: hợp lệ lượt (mỗi tag một lần, ≤ 40 phút, dự đoán commit trước started, QU chỉ sau QS PASS, QC chỉ sau QU PASS và chỉ khi qc=RUN, QC SKIPPED-BY-DESIGN thì không có tag soc-T050-QC, hash d42 khớp); kiểm mục "Sửa đổi lần chạy lại 2026-11-20" áp đúng như viết và không ngưỡng H1–H9/mục 5 nào bị đổi; tự parse report 9 góc QS/QU/QC và tính lại vi phạm mới, WNS, antenna/DRC/disconnected, cặp clock UNKNOWN; tính lại cap/slew/dây ba net mẫu; nếu có B5: tái hiện 351/284, phủ 324 net, UNKNOWN, phần dư và H7/H9 (≤ 60/≤ 60); không có 0 thay cho chưa đo. Tiếng Việt; nêu sai lệch (số, file:dòng), lỗi chặn, chưa kiểm. Dòng CUỐI CÙNG đúng một trong: T050-REVIEW: PASS, T050-REVIEW: FAIL, T050-REVIEW: CANNOT-VERIFY."
  say "review $REVIEWER start"
  run_agent "$REVIEWER" 3h xhigh "$HOME/t050-$REVIEWER-review.out" "$PR"
  if review_ok; then
    reviewer=$REVIEWER
  else
    say "$REVIEWER gave no verdict line; no third reviewer wired in (agy: ${AGY_MODEL:-disabled, no AGY_MODEL}, manual only); leave for Claude/Quân"
    [ -f "$RASOAT" ] && mv "$RASOAT" "$HOME/t050-rasoat-$REVIEWER-partial-$(date +%s).md"
  fi
else
  say "no $BAOCAO or no $REVIEWER wrapper; review skipped"
fi
say "reviewer=$reviewer; verdict line: $(tail -n 1 "$RASOAT" 2>/dev/null)"
clean_pycache

# --- 5. commit an explicit list of small files (never runs/, never ODB/DEF/SPEF/GDS) ---
files=()
for f in "$BAOCAO" "$RASOAT" AI/NOTES.md "$OLS/EXPERIMENTS.md" "$OLS/eco_t050.py" "$OLS/dryrun_t050.py" \
         "$OLS/collect_t050.py" "$OLS/run_t050_tag.sh" \
         "$REP/COMMIT-LIST.txt" "$REP/prediction.md" "$REP/gates.json" "$REP/b0-gate.json" \
         "$REP/preflight-b0.json" "$REP/dryrun-t050.json" "$REP/model-324.json"; do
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
  if git diff --cached --name-only | grep -qE '^SoC/(rtl/|SPEC\.md)|picorv32\.v|\.sdc$|\.lib$|config-T042-d\.json|AI/run_t050_sangloc_all\.sh'; then
    die "a forbidden file is staged (section 3); refusing to commit"
  fi
  if ! git diff --cached --quiet; then
    git commit -q -m "AI: T050 PA1 screening (QS/QU/QC on a d42 copy), report and independent review" >>"$LOG" 2>&1 \
      && say "committed: ${files[*]}"
  fi
fi
[ -z "$(git status --porcelain --untracked-files=no)" ] || say "warning: tracked files still modified: $(git status --porcelain --untracked-files=no | tr '\n' ' ')"

# --- 6. push (refuse if any unpushed commit carries an AI attribution line or touches a forbidden path) ---
if [ -n "$(git log "origin/$BR..HEAD" --oneline)" ]; then
  if git log "origin/$BR..HEAD" --format=%B | grep -qiE 'Co-Authored-By|Claude-Session|Generated with'; then
    die "unpushed commit has an AI attribution line; fix history before pushing"
  fi
  if git diff --name-only "origin/$BR" HEAD | grep -qE '^SoC/(rtl/|SPEC\.md)|picorv32\.v|(^|/)runs/|\.sdc$'; then
    die "unpushed commits touch a forbidden path; leave for Claude"
  fi
  if ! git push -q origin "HEAD:$BR" >>"$LOG" 2>&1; then
    git fetch -q origin "$BR" && git merge -q --no-edit FETCH_HEAD >>"$LOG" 2>&1 && git push -q origin "HEAD:$BR" >>"$LOG" 2>&1 \
      || die "push failed after merge"
  fi
  say "pushed $(git rev-parse --short HEAD)"
fi
say "done (routing only, no verdict on 10(e)): gateA=$gateA QS=$gateQS QU=$gateQU QC=$gateQC qc=$QC_MODE worker=$WORKER reviewer=$reviewer; Claude reads $BAOCAO and $RASOAT"
exit 0
