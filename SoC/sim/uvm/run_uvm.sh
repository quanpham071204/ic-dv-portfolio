#!/usr/bin/env bash
# Build and run the NNA UVM regression on Vivado xsim (run from Git Bash on
# Windows, in the SoC directory):
#   VIVADO_BIN=/d/path/to/Vivado/bin sim/uvm/run_uvm.sh [seed] [test ...]
# Results: build-xsim/<test>.log, build-xsim/summary.txt, coverage reports in
# build-xsim/cov (functional) and build-xsim/cov_code (code, HTML). Exit code 0 only if every test passes.
set -uo pipefail
SEED="${1:-1}"; shift || true
TESTS="${*:-nna_reg_test nna_directed_test nna_illegal_test nna_busy_test nna_soft_reset_test nna_irq_test nna_back_to_back_test nna_max_test nna_random_test}"
[ -n "${VIVADO_BIN:-}" ] && export PATH="$VIVADO_BIN:$PATH"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
RUN_DIR="${NNA_UVM_BUILD_DIR:-$ROOT/build-xsim-$(date +%Y%m%d-%H%M%S)-$$}"
mkdir -p "$RUN_DIR" && cd "$RUN_DIR" || exit 2
printf "Results: %s\n" "$PWD"

xsc.bat ../sim/uvm/nna_dpi.c ../model/nna_ref.c -gcc_compile_options "-I../model" > xsc_run.log 2>&1 || { echo "xsc failed"; exit 2; }
xvlog.bat -sv -L uvm ../rtl/nna.sv ../rtl/nna_regs.sv ../rtl/nna_engine.sv \
    ../sim/uvm/nna_if.sv ../sim/uvm/nna_uvm_pkg.sv ../sim/uvm/tb_top.sv > xvlog_run.log 2>&1 || { echo "xvlog failed"; exit 2; }
grep -q "^ERROR" xvlog_run.log && { grep "^ERROR" xvlog_run.log | head; exit 2; }
# The RTL carries no `timescale; give the whole design one default.
xelab.bat -L uvm -sv_lib dpi tb_top -s nna_uvm -cc_type sbct -timescale 1ns/1ps > xelab_run.log 2>&1 || { echo "xelab failed"; exit 2; }
grep -q "Built simulation snapshot" xelab_run.log || { grep "ERROR" xelab_run.log | head; exit 2; }

: > summary.txt
fail=0
for t in $TESTS; do
    # cmd is needed: a .bat started from bash splits arguments at '='.
    MSYS_NO_PATHCONV=1 cmd /c "xsim.bat nna_uvm -R -testplusarg \"UVM_TESTNAME=$t\" -sv_seed $SEED ${PLUSARGS:-}" > "$t.log" 2>&1
    sim_rc=$?
    # xsim names both coverage databases after the snapshot. Code coverage
    # (xsim.codeCov/nna_uvm, created by xelab) accumulates over the runs by
    # itself. Functional coverage is rewritten by each run, so keep a copy per
    # test and merge the copies at the end.
    mkdir -p fcovdb/xsim.covdb
    [ -d xsim.covdb/nna_uvm ] && mv xsim.covdb/nna_uvm "fcovdb/xsim.covdb/$t"
    line="$(grep -m1 "NNA_RESULT" "$t.log")"
    errs="$(grep -m1 "^UVM_ERROR :" "$t.log" | tr -s ' ')"
    fatals="$(grep -m1 "^UVM_FATAL :" "$t.log" | tr -s ' ')"
    if [ "$sim_rc" -eq 0 ] && [ -n "$line" ] && [ "$errs" = "UVM_ERROR : 0" ] && [ "$fatals" = "UVM_FATAL : 0" ] \
       && echo "$line" | grep -q "mismatches=0 uvm_errors=0"; then
        echo "PASS  $line" | tee -a summary.txt
    else
        echo "FAIL  $t  ${line:-no NNA_RESULT line}  $errs  $fatals" | tee -a summary.txt
        fail=1
    fi
done

xcrg.bat -cov_db_dir ./fcovdb/ -report_format text -report_dir cov > xcrg_run.log 2>&1 || fail=1
xcrg.bat -cov_db_name nna_uvm -report_format html -report_dir cov_code > xcrg_code.log 2>&1 || fail=1
if grep -qE "ERROR|Restoring.*failed" xcrg_run.log xcrg_code.log ||
   [ ! -s cov/functionalCoverageReport/xcrg_func_cov_report.txt ] ||
   [ ! -s cov_code/codeCoverageReport/modules.html ]; then
    echo "FAIL coverage reports missing or generation failed" | tee -a summary.txt
    fail=1
else
    grep -hE "Coverage Score" cov/functionalCoverageReport/xcrg_func_cov_report.txt | tr -s " " | tee -a summary.txt
fi
[ $fail -eq 0 ] && echo "RESULT: PASS" | tee -a summary.txt || echo "RESULT: FAIL" | tee -a summary.txt
exit $fail
