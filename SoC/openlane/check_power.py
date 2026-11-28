"""Validate the measured activity and archive reproducibility metadata."""
from pathlib import Path
import hashlib
import json
import math
import re
import sys

run, out = map(Path, sys.argv[1:])
started = (out/'status.json').stat().st_mtime
names = ['simulation.log', 'sta.log', 'mnist.saif', 'mnist-power.rpt',
         'default-power.rpt', 'activity-coverage.tsv', 'parasitic-annotation.rpt']
for name in names:
    p = out/name
    if not p.is_file() or not p.stat().st_size or p.stat().st_mtime < started:
        raise SystemExit(f'Missing, empty or stale evidence: {p}')
sim = (out/'simulation.log').read_text()
if 'PASS mapped-netlist MNIST' not in sim or 'checked=3' not in sim:
    raise SystemExit('Mapped-netlist golden comparison did not pass')
saif = (out/'mnist.saif').read_text()
duration = int(re.search(r'\(DURATION (\d+)\)', saif)[1])
cycles = int(re.search(r'window_cycles=(\d+)', sim)[1])
if duration <= 0 or cycles <= 0 or '(TIMESCALE 1ps)' not in saif or '(INSTANCE nna' not in saif or duration != cycles*20000:
    raise SystemExit('Unexpected SAIF scope, time units or inference window')
if re.search(r'(?mi)^\s*(Error:|POWER FAILED:)', (out/'sta.log').read_text()):
    raise SystemExit('OpenSTA reported an error')
coverage = {k:int(v) for k,v in (line.split('\t') for line in
            (out/'activity-coverage.tsv').read_text().splitlines()[1:])}
if coverage.get('saif', 0) <= 0 or coverage.get('noninternal_pins', 0) <= 0 or coverage.get('unknown_noninternal_pins') != 0:
    raise SystemExit('Activity annotation is incomplete')
def power(path):
    match = re.search(r'^Total\s+([\deE.+-]+)\s+([\deE.+-]+)\s+([\deE.+-]+)\s+([\deE.+-]+)',
                      path.read_text(), re.M)
    if not match:
        raise SystemExit(f'No power totals: {path}')
    values = [float(x) for x in match.groups()]
    if any(not math.isfinite(x) or x < 0 for x in values) or values[3] <= 0:
        raise SystemExit('Invalid power values')
    return dict(zip(['internal_W','switching_W','leakage_W','total_W'], values))
measured = power(out/'mnist-power.rpt')
paths = [run/'final/nl/nna.nl.v', run/'final/sdc/nna.sdc',
         run/'final/spef/nom/nna.nom.spef', Path('data/mnist/mnist_params.bin'),
         Path('data/mnist/test_images_1000.bin'), Path('data/mnist/ref_logits_1000.bin'),
         out/'mnist.saif']
summary = {
    'status':'PASS', 'method':'zero-delay mapped-netlist functional activity + nominal SPEF/OpenSTA',
    'corner':'nom_tt_025C_1v80', 'frequency_MHz':50, 'image_index':0,
    'window_cycles':cycles, 'window_seconds':duration*1e-12,
    'power':measured, 'default_activity_power':power(out/'default-power.rpt'),
    'energy_J':measured['total_W']*duration*1e-12, 'activity_coverage':coverage,
    'limitations':['one selected image including APB configuration/polling',
                   'zero delay: no glitch power or SDF timing simulation',
                   'NNA only: excludes CPU and external RAM',
                   'physical tap/fill/decap cells without Liberty models excluded',
                   'estimate, not silicon measurement or dataset average'],
    'hashes':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
}
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
(out/'status.json').write_text('{"status":"PASS"}\n')
print(json.dumps(summary,indent=2))
