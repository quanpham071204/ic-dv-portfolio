#!/usr/bin/env bash
# T049 meeting: 4 AIs write opinions in parallel (round 1), then cross-critique (round 2). Analysis only.
set -u
cd "$HOME/soc-teleport" || exit 1
LOG="$HOME/t049-hop.log"; exec > >(tee -a "$LOG") 2>&1
ts(){ date -u +%FT%TZ; }
git fetch -q origin claude/keen-ptolemy-87e1d3 && git merge -q --no-edit FETCH_HEAD || { echo "merge failed"; exit 1; }
[ -f AI/T049-HOP-DE.md ] || { echo "missing AI/T049-HOP-DE.md"; exit 1; }
ROOT="$PWD"
P1="Đọc $ROOT/AI/T049-HOP-DE.md và làm đúng phần 'Mỗi người trả lời'. Bạn là %s. Chỉ đọc file trong $ROOT, KHÔNG chạy docker/openlane/magic, KHÔNG commit/push. Chế độ DEEP-RESEARCH: dùng mức suy luận cao nhất; đọc kỹ MỌI báo cáo liên quan (không chỉ tóm tắt), tự trích số liệu thô (đếm chân/net theo loại, độ dài dây, cell lái) bằng Python chỉ đọc, đối chiếu chéo giữa các lượt, và nếu có mạng thì tra tài liệu OpenROAD/OpenLane/sky130 chính thức cho từng khẳng định kỹ thuật (ghi nguồn). Cái nào chưa tra hoặc không tra được thì ghi 'chưa kiểm'. Ghi kết quả vào $ROOT/AI/T049-HOP-%s.md rồi dừng."
P2="Đọc $ROOT/AI/T049-HOP-DE.md mục 'Vòng 2'. Bạn là %s. Đọc các file $ROOT/AI/T049-HOP-*.md của người khác (không phải của bạn), ghi $ROOT/AI/T049-HOP2-%s.md. KHÔNG chạy công cụ nặng, KHÔNG commit/push."
run(){ # name round
  local n="$1" p; [ "$2" = 1 ] && p=$(printf "$P1" "$n" "$n") || p=$(printf "$P2" "$n" "$n")
  case "$n" in
    codexA) codexA exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$p" </dev/null >"$HOME/t049-$n-r$2.out" 2>&1 ;;
    codexB) codexB exec -c model_reasoning_effort='"xhigh"' -s danger-full-access "$p" </dev/null >"$HOME/t049-$n-r$2.out" 2>&1 ;;
    agy)    agy  --model gemini-4-argon-high --mode auto -p "$p" >"$HOME/t049-$n-r$2.out" 2>&1 ;;
    agy2)   agy2 --model gemini-4-argon-high --mode auto -p "$p" >"$HOME/t049-$n-r$2.out" 2>&1 ;;
  esac
  echo "$(ts) $n round$2 exit=$?"
}
for r in 1 2; do
  echo "$(ts) round $r start"
  pids=(); for n in codexA codexB agy agy2; do run "$n" "$r" & pids+=($!); done; wait "${pids[@]}"
  ls AI/T049-HOP*-*.md 2>/dev/null
done
git add AI/T049-HOP-*.md AI/T049-HOP2-*.md 2>/dev/null
git commit -q -m "AI: T049 meeting opinions and cross-critique on slew (criterion 10e)" && git push -q origin HEAD:claude/keen-ptolemy-87e1d3 && echo "$(ts) pushed"
echo "$(ts) done: Claude reads AI/T049-HOP-*.md and AI/T049-HOP2-*.md"
