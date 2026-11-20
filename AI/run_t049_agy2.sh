#!/usr/bin/env bash
# T049 meeting, agy2 only (the other three AIs already answered; agy is out of quota). Analysis only.
set -u
cd "$HOME/soc-teleport" || exit 1
LOG="$HOME/t049-agy2.log"
ts(){ date -u +%FT%TZ; }
say(){ echo "$(ts) $*" >>"$LOG"; }
git fetch -q origin claude/keen-ptolemy-87e1d3 && git merge -q --no-edit FETCH_HEAD || { say "merge failed"; exit 1; }
[ -f AI/T049-HOP-codexA.md ] && [ -f AI/T049-HOP-codexB.md ] || { say "missing codex files"; exit 1; }
[ ! -e AI/T049-HOP-agy2.md ] && [ ! -e AI/T049-HOP2-agy2.md ] || { say "agy2 files already exist"; exit 1; }
ROOT="$PWD"
P1="Đọc $ROOT/AI/T049-HOP-DE.md và làm đúng phần 'Mỗi người trả lời'. Bạn là agy2. Chỉ đọc file trong $ROOT, KHÔNG chạy docker/openlane/magic, KHÔNG commit/push. Chế độ DEEP-RESEARCH: mức suy luận cao nhất; đọc kỹ MỌI báo cáo liên quan, tự trích số liệu thô bằng Python chỉ đọc, đối chiếu chéo giữa các lượt; cái nào chưa kiểm thì ghi 'chưa kiểm'. Ghi kết quả vào $ROOT/AI/T049-HOP-agy2.md rồi dừng."
P2="Đọc $ROOT/AI/T049-HOP-DE.md mục 'Vòng 2'. Bạn là agy2. Đọc $ROOT/AI/T049-HOP-codexA.md và $ROOT/AI/T049-HOP-codexB.md và $ROOT/AI/T049-HOP2-codexA.md và $ROOT/AI/T049-HOP2-codexB.md, ghi $ROOT/AI/T049-HOP2-agy2.md. KHÔNG chạy công cụ nặng, KHÔNG commit/push."
for r in 1 2; do
  p=$P1; [ "$r" = 2 ] && p=$P2
  agy2 --model gemini-4-argon-high -p "$p" >"$HOME/t049-agy2b-r$r.out" 2>&1
  say "agy2 round$r exit=$?"
  f=AI/T049-HOP-agy2.md; [ "$r" = 2 ] && f=AI/T049-HOP2-agy2.md
  [ -s "$f" ] || { say "no $f written (see ~/t049-agy2b-r$r.out); stop"; exit 2; }
done
git add AI/T049-HOP-agy2.md AI/T049-HOP2-agy2.md
git commit -q -m "AI: T049 meeting, agy2 opinion and critique (late run)" && git push -q origin HEAD:claude/keen-ptolemy-87e1d3 && say pushed
say "done"
