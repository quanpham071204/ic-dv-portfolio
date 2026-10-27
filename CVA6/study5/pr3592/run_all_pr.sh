#!/bin/bash
# Run all ACT4 priv ELFs on the PR #3592 build; results -> ~/study5/pr3592/all_results.txt
B=~/work/cva6-pr3592-head/work-ver/Variane_testharness
O=~/study5/pr3592
mkdir -p $O/run $O/all
: > $O/all_results.txt
rm -f $O/all_done.txt
while read -r e; do
  name=$(basename "$e" .elf)
  (cd $O/run && timeout --foreground 600 $B "$e" < /dev/null > $O/all/$name.log 2>&1)
  rc=$?
  if [ $rc -eq 124 ]; then r=TIMEOUT
  elif grep -q '\*\*\* SUCCESS \*\*\*' $O/all/$name.log && ! grep -q 'TEST FAILED' $O/all/$name.log; then r=PASS
  else r=FAIL; fi
  echo "$name $r" >> $O/all_results.txt
done < ~/study5/all_list.txt
diff <(sort ~/study5/all_results.txt) <(sort $O/all_results.txt) > $O/diff_vs_baseline.txt
echo "DONE $(date)" > $O/all_done.txt
