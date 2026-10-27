#!/bin/bash
# Study 5: run all ACT4 priv ELFs (Sm,S,Sv,Sstvecd) on CVA6 Variane_testharness.
# Result line per test: "name PASS|FAIL|TIMEOUT" -> ~/study5/all_results.txt
ELFDIR=~/work/riscv-arch-test/work/cv64a6_study4/elfs/priv
mkdir -p ~/study5/run ~/study5/all
: > ~/study5/all_results.txt
find "$ELFDIR" -name '*.elf' | sort > ~/study5/all_list.txt
while read -r e; do
  name=$(basename "$e" .elf)
  (cd ~/study5/run && timeout --foreground 600 ~/work/cva6/work-ver/Variane_testharness "$e" < /dev/null > ~/study5/all/$name.log 2>&1)
  rc=$?
  if [ $rc -eq 124 ]; then r=TIMEOUT
  elif grep -q '\*\*\* SUCCESS \*\*\*' ~/study5/all/$name.log && ! grep -q 'TEST FAILED' ~/study5/all/$name.log; then r=PASS
  else r=FAIL; fi
  echo "$name $r" >> ~/study5/all_results.txt
done < ~/study5/all_list.txt
echo "DONE $(date)" > ~/study5/all_done.txt
