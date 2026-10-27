#!/bin/bash
R=~/study5/all_results.txt
total=$(wc -l < ~/study5/all_list.txt 2>/dev/null || echo '?')
done_n=$(wc -l < "$R" 2>/dev/null || echo 0)
echo "done: $done_n/$total"
echo "PASS:    $(grep -c ' PASS$' "$R" 2>/dev/null)"
echo "FAIL:    $(grep -c ' FAIL$' "$R" 2>/dev/null)"
echo "TIMEOUT: $(grep -c ' TIMEOUT$' "$R" 2>/dev/null)"
[ -f ~/study5/all_done.txt ] && cat ~/study5/all_done.txt
