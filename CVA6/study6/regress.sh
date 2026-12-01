#!/bin/bash
SIM=~/study6/Variane_testharness.fix1
~/study6/run_suite.sh $SIM ~/study6/fd_after ~/study6/list_fd.txt > ~/study6/fd_after.summary 2>&1
~/study6/run_suite.sh $SIM ~/study6/priv_after ~/study6/list_priv.txt > ~/study6/priv_after.summary 2>&1
diff <(sort ~/study5/all_results.txt) <(sort ~/study6/priv_after/results.txt) > ~/study6/priv_diff_vs_baseline.txt
echo "DONE $(date)" > ~/study6/regress_done.txt
