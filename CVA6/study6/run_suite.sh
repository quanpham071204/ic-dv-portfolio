#!/bin/bash
# Usage: run_suite.sh <SIM> <OUTDIR> <ELF list>
SIM=$1; O=$2; LIST=$3
mkdir -p $O/run $O/all; : > $O/results.txt
while read -r e; do
  n=$(basename "$e" .elf)
  (cd $O/run && timeout --foreground 600 $SIM "$e" < /dev/null > $O/all/$n.log 2>&1); rc=$?
  if [ $rc -eq 124 ]; then r=TIMEOUT
  elif grep -q '\*\*\* SUCCESS \*\*\*' $O/all/$n.log && ! grep -q 'TEST FAILED' $O/all/$n.log; then r=PASS
  else r=FAIL; fi
  echo "$n $r" >> $O/results.txt
done < $LIST
echo "PASS $(grep -c ' PASS$' $O/results.txt) / FAIL $(grep -c ' FAIL$' $O/results.txt) / TIMEOUT $(grep -c ' TIMEOUT$' $O/results.txt)"
