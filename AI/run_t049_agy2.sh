#!/usr/bin/env bash
# T049 meeting, one Antigravity account only (codexA/codexB already answered). Analysis only.
# Usage: WHO=agy2 AGY_MODEL=gemini-4-neon-xhigh bash AI/run_t049_agy2.sh   (WHO is agy or agy2)
# No default model: argon is out of capacity, carbon is Ultra-only; the caller names a Pro model.
set -u
WHO=${WHO:-agy2}; AGY_MODEL=${AGY_MODEL:-}
case "$WHO" in agy|agy2) ;; *) echo "WHO must be agy or agy2" >&2; exit 1 ;; esac
[ -n "$AGY_MODEL" ] || { echo "set AGY_MODEL" >&2; exit 1; }
cd "$HOME/soc-teleport" || exit 1
LOG="$HOME/t049-$WHO.log"
ts(){ date -u +%FT%TZ; }
say(){ echo "$(ts) $*" >>"$LOG"; }
git fetch -q origin claude/keen-ptolemy-87e1d3 && git merge -q --no-edit FETCH_HEAD || { say "merge failed"; exit 1; }
[ -f AI/T049-HOP-codexA.md ] && [ -f AI/T049-HOP-codexB.md ] || { say "missing codex files"; exit 1; }
[ ! -e AI/T049-HOP-$WHO.md ] && [ ! -e AI/T049-HOP2-$WHO.md ] || { say "$WHO files already exist"; exit 1; }
ROOT="$PWD"
P1="Đọc $ROOT/AI/T049-HOP-DE.md và làm đúng phần 'Mỗi người trả lời'. Bạn là $WHO. Chỉ đọc file trong $ROOT, KHÔNG chạy docker/openlane/magic, KHÔNG commit/push. Chế độ DEEP-RESEARCH: mức suy luận cao nhất; đọc kỹ MỌI báo cáo liên quan, tự trích số liệu thô bằng Python chỉ đọc, đối chiếu chéo giữa các lượt; cái nào chưa kiểm thì ghi 'chưa kiểm'. Ghi kết quả vào $ROOT/AI/T049-HOP-$WHO.md rồi dừng."
P2="Đọc $ROOT/AI/T049-HOP-DE.md mục 'Vòng 2'. Bạn là $WHO. Đọc $ROOT/AI/T049-HOP-codexA.md và $ROOT/AI/T049-HOP-codexB.md và $ROOT/AI/T049-HOP2-codexA.md và $ROOT/AI/T049-HOP2-codexB.md, ghi $ROOT/AI/T049-HOP2-$WHO.md. KHÔNG chạy công cụ nặng, KHÔNG commit/push."
for r in 1 2; do
  p=$P1; [ "$r" = 2 ] && p=$P2
  "$WHO" --model "$AGY_MODEL" -p "$p" >"$HOME/t049-${WHO}b-r$r.out" 2>&1
  say "$WHO round$r exit=$?"
  f=AI/T049-HOP-$WHO.md; [ "$r" = 2 ] && f=AI/T049-HOP2-$WHO.md
  [ -s "$f" ] || { say "no $f written (see ~/t049-${WHO}b-r$r.out); stop"; exit 2; }
done
git add "AI/T049-HOP-$WHO.md" "AI/T049-HOP2-$WHO.md"
git commit -q -m "AI: T049 meeting, $WHO opinion and critique (late run)" && git push -q origin HEAD:claude/keen-ptolemy-87e1d3 && say pushed
say "done"
