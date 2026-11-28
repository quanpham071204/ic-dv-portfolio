#!/usr/bin/env bash
# T051 meeting: 4 AIs, round 1 + round 2 in parallel, then round 3 (codexA writes AI/T051-DE.md, codexB reviews). Analysis only.
# Usage: nohup bash AI/run_t051_hop.sh >/dev/null 2>&1 &
# Gemini models: agy -> gemini-4-neon-xhigh, agy2 -> gemini-4-hydrogen-xhigh (override with AGY_MODEL1 / AGY_MODEL2). Max reasoning on all four.
set -u
cd "$HOME/soc-teleport" || exit 1
LOG="$HOME/t051-hop.log"
ts(){ date -u +%FT%TZ; }
say(){ echo "$(ts) $*" >>"$LOG"; }
M1=${AGY_MODEL1:-gemini-4-neon-xhigh}; M2=${AGY_MODEL2:-gemini-4-hydrogen-xhigh}
git fetch -q origin claude/keen-ptolemy-87e1d3 && git merge -q --no-edit FETCH_HEAD || { say "merge failed"; exit 1; }
[ -f AI/T051-HOP-DE.md ] || { say "missing AI/T051-HOP-DE.md"; exit 1; }
git diff --quiet && git diff --cached --quiet || { say "tracked files modified; commit first"; exit 1; }
ROOT="$PWD"
P1="Đọc $ROOT/AI/T051-HOP-DE.md và làm đúng phần 'Vòng 1'. Bạn là %s. Chỉ đọc file trong $ROOT (và mã nguồn đã chép trong repo), KHÔNG chạy docker/openlane/magic, KHÔNG commit/push. Chế độ DEEP-RESEARCH, mức suy luận cao nhất: đọc kỹ MỌI báo cáo liên quan, tự trích số liệu thô bằng Python chỉ đọc, đối chiếu chéo; cái nào chưa kiểm thì ghi 'chưa kiểm'. Ghi kết quả vào $ROOT/AI/T051-HOP-%s.md rồi dừng."
P2="Đọc $ROOT/AI/T051-HOP-DE.md mục 'Vòng 2'. Bạn là %s. Đọc các file $ROOT/AI/T051-HOP-*.md của người khác, ghi $ROOT/AI/T051-HOP2-%s.md. KHÔNG chạy công cụ nặng, KHÔNG commit/push."
call(){ # name prompt outfile
  case "$1" in
    codexA) codexA exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$2" </dev/null >"$3" 2>&1 ;;
    codexB) codexB exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$2" </dev/null >"$3" 2>&1 ;;
    agy)    agy  --model "$M1" -p "$2" >"$3" 2>&1 ;;
    agy2)   agy2 --model "$M2" -p "$2" >"$3" 2>&1 ;;
  esac
}
run(){ # name round
  local n="$1" p; [ "$2" = 1 ] && p=$(printf "$P1" "$n" "$n") || p=$(printf "$P2" "$n" "$n")
  call "$n" "$p" "$HOME/t051-$n-r$2.out"
  say "$n round$2 exit=$?"
}
for r in 1 2; do
  say "round $r start"
  pids=(); for n in codexA codexB agy agy2; do run "$n" "$r" & pids+=($!); done; wait "${pids[@]}"
  say "files: $(ls AI/T051-HOP*-*.md 2>/dev/null | tr '\n' ' ')"
done
say "round 3 start (codexA writes DE)"
call codexA "Đọc $ROOT/AI/T051-HOP-DE.md mục 'Vòng 3' và mọi file $ROOT/AI/T051-HOP-*.md, $ROOT/AI/T051-HOP2-*.md. Bạn là codexA. Viết $ROOT/AI/T051-DE.md theo đề. KHÔNG chạy docker/openlane/magic, KHÔNG commit/push, không sửa file nào khác." "$HOME/t051-codexA-r3.out"
say "codexA round3 exit=$?"
call codexB "Đọc $ROOT/AI/T051-HOP-DE.md mục 'Vòng 3'. Bạn là codexB. Rà $ROOT/AI/T051-DE.md theo các bài họp, ghi $ROOT/AI/T051-DE-RASOAT.md. KHÔNG sửa DE, KHÔNG chạy công cụ nặng, KHÔNG commit/push." "$HOME/t051-codexB-r3.out"
say "codexB round3 exit=$?"
git add AI/T051-HOP-*.md AI/T051-HOP2-*.md AI/T051-DE.md AI/T051-DE-RASOAT.md 2>/dev/null
git commit -q -m "AI: T051 meeting on pre-DRT buffering route and draft brief" && git push -q origin HEAD:claude/keen-ptolemy-87e1d3 && say pushed
say "done: Claude reads AI/T051-DE.md and AI/T051-DE-RASOAT.md"
