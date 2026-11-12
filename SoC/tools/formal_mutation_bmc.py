"""Reachability check for the engine mutants of formal_mutations.py.

The main audit runs induction, where a broken design often gives UNKNOWN
instead of a counterexample. This script runs bounded model checking from
reset to look for a real, reachable counterexample.

Run in WSL from the SoC directory:
    python3 tools/formal_mutation_bmc.py [depth] [timeout_seconds] [mutant ...]
Soft-reset mutants are checked on the `system` task, because the
`progress` task assumes that no soft reset is written.
"""
import os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ['PATH'] = os.path.expanduser('~/tools/oss-cad-suite/bin') + ':' + os.environ['PATH']
txt = open(SRC + '/tools/formal_mutations.py').read()
E, R = 'rtl/nna_engine.sv', 'rtl/nna_regs.sv'
M = eval(txt[txt.index('M = [') + 4: txt.index(']\n', txt.index('M = [')) + 1])
DEPTH = int(sys.argv[1]) if len(sys.argv) > 1 else 60
TMO = sys.argv[2] if len(sys.argv) > 2 else '1500'
SOFT_RESET = ('no_soft_reset', 'finish_early')
only = sys.argv[3:]   # optional mutant names
todo = [m for m in M if m[1] == E and (not only or m[0] in only)]
def run(m):
    name, f, a, b = m
    W = os.path.expanduser('~/nna_bmcmut/' + name)
    shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
    for d in ('rtl', 'formal'): shutil.copytree(SRC + '/' + d, W + '/' + d)
    s = open(W + '/' + f).read(); assert s.count(a) == 1, name
    open(W + '/' + f, 'w').write(s.replace(a, b))
    p = W + '/formal/nna_safety.sby'; c = open(p).read()
    task = 'system' if name in SOFT_RESET else 'progress'
    c = c.replace('mode prove', 'mode bmc'); c = re.sub(task + r': depth \d+', task + ': depth %d' % DEPTH, c)
    open(W + '/formal/bmc.sby', 'w').write(c)
    t0 = time.time()
    rc = subprocess.call('cd %s/formal && timeout --kill-after=5 %s sby -f --prefix %s/out bmc.sby %s > %s/log.txt 2>&1' % (W, TMO, W, task, W), shell=True)
    log = open(W + '/log.txt').read()
    st = re.findall(r'DONE \((\w+)', log)
    steps = re.findall(r'Checking assertions in step (\d+)', log)
    fa = re.findall(r'Assert failed in \S+ (\S+)', log)
    ids = []
    for loc in fa[:3]:
        fn, ln = loc.split(':')[0], int(loc.split(':')[1].split('.')[0])
        src = open(W + '/formal/' + fn).read().split('\n'); tag = loc
        for i in range(ln - 1, max(ln - 30, 0), -1):
            mm = re.search(r'//\s*([A-Z]+\d+)\b', src[i])
            if mm: tag = mm.group(1); break
        ids.append(tag)
    v = 'COUNTEREXAMPLE' if 'FAIL' in st else ('NO-CEX-TO-DEPTH' if st == ['PASS'] else 'TIMEOUT' if rc == 124 else 'TOOL-ERROR')
    return (name, task, v, 'step ' + (steps[-1] if steps else '?'), ids, '%ds' % (time.time() - t0))
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(run, todo): print(r, flush=True)
