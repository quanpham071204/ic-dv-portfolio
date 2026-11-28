#!/usr/bin/env python3
"""One-shot B0.3 measurements. Modified DEFs stay outside the repository."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path('/home/quanpham071204/soc-teleport')
REP = ROOT / 'SoC/reports/m6-l2/soc-T048'
RUNS = ROOT / 'SoC/openlane/soc/runs'
SCRATCH = Path('/home/quanpham071204/t048-scratch')
sys.path.insert(0, str(ROOT / 'SoC/reports/m6-l2/soc-T047'))
import collect_screen as C
M = C.M


def dump(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write('\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def job(name, argv, stdout=None):
    with (REP/(name+'.stderr.txt')).open('x') as err:
        if stdout:
            with stdout.open('xb') as out:
                cp = subprocess.run(argv, stdout=out, stderr=err, cwd=ROOT,
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        else:
            with (REP/(name+'.stdout.txt')).open('x') as out:
                cp = subprocess.run(argv, stdout=out, stderr=err, cwd=ROOT,
                                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    dump(REP/(name+'.invocation.json'), {'argv':argv, 'exit':cp.returncode,
         'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
    assert cp.returncode == 0, (name, cp.returncode, 'stop; no retry')


def context():
    assert json.loads((REP/'calibration-s2-23-check.json').read_text())['status']=='PASS'
    M.INPUTS.clear()
    run = RUNS/'soc-25mhz-T042-d'
    design = M.Design(run/'29-openroad-detailedplacement/soc_top.def',
                      M.lef_models(M.load(run/'resolved.json')))
    rootclk = design.pin_net['clk']
    hpwl = 0.0
    for net,pins in design.nets.items():
        if net in ('VPWR','VGND',rootclk) or not pins:
            continue
        box = M.bbox([M.center(design.pinbox(p)) for p in pins])
        hpwl += box[2]-box[0]+box[3]-box[1]
    dump(REP/'ideal-context-d29.json', {'chip_hpwl_um':hpwl,
         'purpose':'B0.3 C1 denominator only; B0.4 d29 calibration CHƯA KIỂM',
         'source_sha256':dict(M.INPUTS)})
    s2 = RUNS/'soc-T047-s2'
    job('ideal-context-s2-29', ['python3','-B',str(ROOT/'SoC/openlane/soc/collect_t048.py'),
        '--def',str(s2/'29-openroad-detailedplacement/soc_top.def'),
        '--resolved',str(s2/'resolved.json'), '--out',str(REP/'ideal-context-s2-29.json')])


def ideal(k):
    cmap = json.loads((REP/'cluster-map.json').read_text())
    assert cmap['K'] == k
    s2 = RUNS/'soc-T047-s2'
    source = s2/'29-openroad-detailedplacement/soc_top.def'
    target = SCRATCH/f'ideal-K{k}-s2-29.def'
    assert SCRATCH in target.resolve().parents and not target.exists()
    text = source.read_text()
    units = int(re.search(r'UNITS DISTANCE MICRONS (\d+)',text)[1])
    changed = []
    def replace(match):
        raw = match[0]
        name = M.clean(re.match(r'\s*-\s+(\S+)',raw)[1])
        if name not in cmap['assignments']:
            return raw
        a = cmap['assignments'][name]['target']
        x,y = [round(v*units) for v in a['location']]
        new,n = re.subn(r'\+ PLACED \( -?\d+ -?\d+ \) \w+',
                         '+ PLACED ( %d %d ) %s' % (x,y,a['orientation']),raw)
        assert n == 1, name
        changed.append(name)
        return new
    section = re.search(r'^COMPONENTS \d+ ;\n(.*?)^END COMPONENTS',text,re.M|re.S)
    body = re.sub(r'(?:^|\n)\s*-\s+.*?;',replace,section[1],flags=re.S)
    assert set(changed)==set(cmap['assignments']) and len(changed)==len(set(changed))
    modified = text[:section.start(1)]+body+text[section.end(1):]
    with target.open('x') as f:
        f.write(modified)
    dump(REP/f'ideal-K{k}-def-audit.json', {'source':str(source),'source_sha256':sha(source),
         'scratch_def':str(target),'scratch_sha256':sha(target),'changed_cell_count':len(changed),
         'changed_cells':sorted(changed),'cluster_map_sha256':sha(REP/'cluster-map.json'),
         'only_COMPONENTS_placement_changed': True})
    job(f'ideal-K{k}-recal', ['python3','-B',str(ROOT/'SoC/reports/m6-l2/soc-T047/recalibrate_b06.py'),
        '--def',str(target),'--resolved',str(s2/'resolved.json')],REP/f'ideal-K{k}.json')
    job(f'ideal-K{k}-allnet', ['python3','-B',str(ROOT/'SoC/openlane/soc/collect_t048.py'),
        '--def',str(target),'--resolved',str(s2/'resolved.json'),
        '--recal-json',str(REP/f'ideal-K{k}.json'),'--out',str(REP/f'ideal-K{k}-allnet.json')])
    rec = json.loads((REP/f'ideal-K{k}.json').read_text())
    a = rec['appendix_a']
    whole = json.loads((REP/f'ideal-K{k}-allnet.json').read_text())['all_signal_nets']
    d29 = json.loads((REP/'ideal-context-d29.json').read_text())
    s29 = json.loads((REP/'ideal-context-s2-29.json').read_text())
    ratio = rec['unchanged_from_measure_t047']['chip_hpwl_um']/d29['chip_hpwl_um']
    t2_limit = s29['all_signal_nets']['N600']-.5*(s29['appendix_a']['N600']-a['N600'])
    gates = {'G2':a['N600']<=50,'G3':a['detour']<=25,'G4':a['L_um']['p95']<=550,
             'C1':ratio<=1.080,'T2':whole['N600']<=t2_limit}
    result = {'K':k,'moved_cells':len(changed),'N600':a['N600'],'detour':a['detour'],
              'p95_um':a['L_um']['p95'],'hpwl_over_d29':ratio,
              'all_net_N600':whole['N600'],'all_net_detour':whole['detour'],
              'T1_report_only':whole['detour']<=s29['all_signal_nets']['detour'],
              'T2_limit':t2_limit,'gates':gates,'status':'PASS' if all(gates.values()) else 'FAIL'}
    dump(REP/f'ideal-K{k}-gates.json',result)
    print(json.dumps(result,ensure_ascii=False),flush=True)


if __name__ == '__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('mode', choices=['context','K1','K2'])
    args=ap.parse_args()
    if args.mode=='context':
        context()
    else:
        ideal(int(args.mode[-1]))
