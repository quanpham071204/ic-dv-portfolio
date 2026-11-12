import os, shutil, subprocess, sys, re, time
from pathlib import Path
SRC = str(Path(__file__).resolve().parents[1])
os.environ['PATH'] = os.path.expanduser('~/tools/oss-cad-suite/bin') + ':' + os.environ['PATH']
E, R = 'rtl/nna_engine.sv', 'rtl/nna_regs.sv'
M = [
 ('none', R, "assign pready  = 1'b1;", "assign pready  = 1'b1;"),
 ('no_soft_reset', E, "end else if (soft_reset) begin", "end else if (1'b0 && soft_reset) begin"),
 ('wstrb_all', E, "4'b0001 << out_ptr[1:0]", "4'b1111"),
 ('addr_unaligned', E, "mem_addr  = {in_ptr[31:2], 2'b00};", "mem_addr  = in_ptr;"),
 ('valid_idle', E, "mem_valid = 1'b0;\n        mem_addr  = 32'd0;", "mem_valid = (state == S_POST);\n        mem_addr  = 32'd0;"),
 ('unstable_wait', E, "mem_addr  = bias_addr + {24'd0, co, 2'b00};", "mem_addr  = bias_addr + {24'd0, co, 2'b00} + {29'd0, mem_ready, 2'b00};"),
 ('finish_early', E, "last_output && !soft_reset", "last_output"),
 ('cycles_m1', R, "cycles <= cyc_cnt + 32'd1;", "cycles <= cyc_cnt;"),
 ('write_busy', R, "if (apb_write && !busy) begin", "if (apb_write) begin"),
 ('start_busy', R, "assign start = ctrl_write && !pwdata[1] && pwdata[0] &&\n                   !busy && !cfg_illegal;", "assign start = ctrl_write && !pwdata[1] && pwdata[0] &&\n                   !cfg_illegal;"),
 ('height_33', R, "(height > 6'd32)", "(height > 6'd33)"),
 ('cin_513', R, "(cin > 10'd512)", "(cin > 10'd513)"),
 ('addr_end', R, "({1'b0, dst_addr} >= TENSOR_END)", "({1'b0, dst_addr} > TENSOR_END)"),
 ('pool_small', R, "(pool && ((hc < 6'd2) || (wc < 6'd2)))", "(pool && (hc < 6'd2))"),
 ('irq_en', R, "assign irq     = done & irq_en;", "assign irq     = done;"),
 ('irq_en_sr', R, "if (ctrl_write && !pwdata[1]) begin", "if (ctrl_write) begin"),
 ('illegal_cycles', R, "error  <= 1'b1;\n                    cycles <= 32'd0;", "error  <= 1'b1;"),
 ('sr_keeps_done', R, "if (soft_reset) begin\n                done  <= 1'b0;", "if (soft_reset) begin\n                done  <= done;"),
 ('w1c_done', R, "if (pwdata[1]) begin\n                        done <= 1'b0;", "if (pwdata[2]) begin\n                        done <= 1'b0;"),
 ('reserved_bit', R, "12'h01c: prdata = {10'd0, cout, 6'd0, cin};", "12'h01c: prdata = {10'd1, cout, 6'd0, cin};"),
 ('src_never_valid', E, "src_valid <= 1'b1;", "src_valid <= 1'b0;"),
 ('src_tag_off', E, "src_tag   <= in_ptr[31:2];", "src_tag   <= in_ptr[31:2] + 30'd1;"),
 ('wgt_tag_off', E, "wgt_tag   <= w_ptr[31:2];", "wgt_tag   <= w_ptr[31:2] + 30'd1;"),
 ('ci_overrun', E, "if (ci != (cin - 10'd1)) begin", "if (ci != cin) begin"),
 ('co_stuck', E, "co        <= co + 6'd1;", "co        <= co;"),
 ('pw_stuck', E, "pw      <= pw + 6'd1;", "pw      <= pw;"),
 ('ph_stuck', E, "ph      <= ph + 6'd1;", "ph      <= ph;"),
 ('kh_stuck', E, "kh       <= kh + 2'd1;", "kh       <= kh;"),
 ('kw_stuck', E, "kw     <= kw + 2'd1;", "kw     <= kw;"),
 ('ci_stuck', E, "ci     <= ci + 10'd1;", "ci     <= ci;"),
 ('sub_stuck', E, "sub      <= next_sub;", "sub      <= sub;"),
 ('post_loop', E, "state <= S_WRITE;\n                    end\n                end", "state <= S_POST;\n                    end\n                end"),
 ('write_ignores_ready', E, "S_WRITE: begin\n                    if (mem_ready) begin", "S_WRITE: begin\n                    if (mem_ready && co[0]) begin"),
 ('finish_wins', R, "if (finish) begin\n                    done   <= 1'b1;", "if (finish && !(apb_write && (paddr == 12'h004))) begin\n                    done   <= 1'b1;"),
]
from pathlib import Path
import json, tempfile
only = sys.argv[1:]
run = Path(SRC) / 'build-formal-mutations' / time.strftime('%Y%m%d-%H%M%S')
run.mkdir(parents=True)
results = []
for name, f, a, b in M:
    if only and name not in only: continue
    case = Path(tempfile.mkdtemp(prefix='nna-m3-'+name+'-'))
    for d in ('rtl', 'formal'): shutil.copytree(Path(SRC) / d, case / d)
    p = case / f
    s = p.read_text()
    if s.count(a) != 1:
        result = dict(name=name, verdict='BAD_PATTERN', count=s.count(a))
    else:
        p.write_text(s.replace(a,b))
        # Register mutations need reachable counterexamples, rather than only
        # an induction hypothesis that became too weak. Depth 8 is a bounded
        # diagnostic, never an unbounded proof of a surviving mutant.
        if name != 'none' and f == R:
            cfg = case/'formal/nna_safety.sby'
            cfg.write_text(cfg.read_text().replace('mode prove','mode bmc').replace('regs: depth 3','regs: depth 8'))
        with (case/'run.log').open('w') as log:
            try:
                rc = subprocess.run(['timeout','--kill-after=5',('20' if name in ('src_never_valid','src_tag_off','wgt_tag_off') else '90'),'sby','-f','--prefix',str(case/'proof'),'nna_safety.sby'] + ([] if name=='none' else ['regs' if f==R else ('progress' if name in ('src_never_valid','src_tag_off','wgt_tag_off') else 'system')]),cwd=case/'formal',stdout=log,stderr=subprocess.STDOUT,timeout=100).returncode
            except subprocess.TimeoutExpired:
                rc = 124
        log = (case/'run.log').read_text()
        statuses = re.findall(r'DONE \((\w+)',log)
        if name == 'none': verdict = 'BASELINE_PASS' if rc==0 and statuses and all(x=='PASS' for x in statuses) else 'BASELINE_FAIL'
        elif 'ERROR' in statuses: verdict='TOOL_ERROR'
        elif 'FAIL' in statuses: verdict='COUNTEREXAMPLE'
        elif 'UNKNOWN' in statuses: verdict='INCONCLUSIVE_INDUCTION'
        elif rc==0 and statuses and all(x=='PASS' for x in statuses): verdict='SURVIVED_BOUNDED' if f==R else 'SURVIVED'
        else: verdict='TIMEOUT' if rc==124 else 'TOOL_ERROR'
        evidence = run/name
        evidence.mkdir()
        (evidence/'run.log').write_text(log)
        for d in ('rtl','formal'): shutil.copytree(case/d,evidence/d)
        # Preserve traces and task summaries before the temporary environment
        # disappears. Exclude large generated solver databases.
        for d in case.glob('proof*'):
            if not d.is_dir(): continue
            for q in d.rglob('*'):
                if q.is_file() and (q.suffix in ('.vcd','.yw','.log') or q.name=='status'):
                    target=evidence/d.name/q.relative_to(d)
                    target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(q,target)
        result=dict(name=name,verdict=verdict,returncode=rc,statuses=statuses,evidence=str(evidence),scope=('bmc-depth-8' if f==R and name!='none' else ('inductive-progress' if name in ('src_never_valid','src_tag_off','wgt_tag_off') else 'inductive-safety')))
    results.append(result)
    (run/'results.json').write_text(json.dumps(results,indent=2))
    print(json.dumps(result),flush=True)
print('RESULTS',run,flush=True)
