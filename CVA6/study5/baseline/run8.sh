#!/bin/bash
# Study 5 pilot: the 8 ACT4 tests behind #3585 findings 3-7, on the current CVA6 model.
cd ~/work/riscv-arch-test
mkdir -p ~/study5/run
for t in Sm_mcsr_access-00 Sm_mcsr_walk-00 Sm_xret-00 Sstvecd-00 S_scsr_addr-00 Sm_inst-00 Sv_sv39_nleaf_pte_DAU_Smode-00 Sv_sv39_nleaf_pte_DAU_Umode-00; do
  e=$(find $PWD/work/cv64a6_study4/elfs -name "$t.elf" | head -1)
  if [ -z "$e" ]; then echo "$t: KHONG CO ELF"; continue; fi
  (cd ~/study5/run && timeout --foreground 600 ~/work/cva6/work-ver/Variane_testharness "$e" < /dev/null > ~/study5/$t.log 2>&1)
  r=$(grep -oE 'SUCCESS|FAILED' ~/study5/$t.log | head -1)
  echo "$t: ${r:-TIMEOUT/ERROR} $(grep -oE 'after [0-9]+ cycles' ~/study5/$t.log)"
done | tee ~/study5/results8.txt
