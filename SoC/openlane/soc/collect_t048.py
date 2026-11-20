#!/usr/bin/env python3
"""Read a caller-selected DEF/stage with the three pinned T047 scripts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
ROOT = Path('/home/quanpham071204/soc-teleport')
REP = ROOT / 'SoC/reports/m6-l2/soc-T048'
sys.path.insert(0, str(ROOT / 'SoC/reports/m6-l2/soc-T047'))
import collect_screen as C
import measure_t047 as M
import recalibrate_b06 as R

PINS = {Path(M.__file__): '0a0af973b0e053fe76ff0fd20bf82461ffc8c271b00f5d242d438ed23f8ebc1a',
        Path(R.__file__): 'bf4fdcddb31c7c4d463016f484fe10f97c321ab8b35f05c947b6516b62ee2c4c',
        Path(C.__file__): '4c33463a27f4568e40b6da162026500e2c06c2c8c24e01f5f9ad5f3435628519'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--def', dest='def_path', type=Path, required=True)
    ap.add_argument('--resolved', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--recal-json', type=Path)
    ap.add_argument('--calibrate-d29', action='store_true')
    args = ap.parse_args()
    assert REP in args.out.resolve().parents and not args.out.exists()
    assert all(sha(p) == h for p, h in PINS.items())
    started = time.monotonic()
    M.INPUTS.clear()
    models = M.lef_models(M.load(args.resolved))
    design = M.Design(args.def_path, models)
    selected, anchors = M.targets()
    if args.recal_json:
        rec = M.load(args.recal_json)
        assert rec['script_sha256'] == PINS[Path(R.__file__)]
        assert rec['measure_t047_sha256_pinned'] and rec['selftest']['pass']
        assert Path(rec['def']).resolve() == args.def_path.resolve()
        assert all(sha(p) == h for p, h in rec['source_sha256'].items())
        summary, links, other = rec['appendix_a'], rec['links'], rec['unchanged_from_measure_t047']
    else:
        base, base_links = M.measure(design, selected, anchors)
        summary, links = R.appendix_a(design, selected, anchors, base_links)
        other = {k: base[k] for k in ['chip_hpwl_um', 'clock', 'buffers', 'macros']}
    all_nets = C.all_net_measure(design)
    calibration = None
    if args.calibrate_d29:
        checks = {'mapped_250': summary['mapped']==250,
                  'defined_250': summary['defined_links']==250,
                  'detour_ge_225': summary['detour'] is not None and summary['detour']>=225,
                  'N600_ge_200': summary['N600'] is not None and summary['N600']>=200}
        calibration = {'status':'PASS' if all(checks.values()) else 'CANNOT-VERIFY', 'checks':checks}
    result = {'def': str(args.def_path), 'resolved': str(args.resolved),
              'appendix_a': summary, 'other': other, 'all_signal_nets':all_nets,
              'baseline_d29_calibration':calibration, 'links':links,
              'elapsed_seconds':time.monotonic()-started,
              'source_sha256':dict(M.INPUTS) | {str(p):sha(p) for p in PINS} |
                              {str(Path(__file__)):sha(__file__)}}
    with args.out.open('x') as f:
        json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    print(json.dumps({k:result[k] for k in ['def','appendix_a','all_signal_nets','baseline_d29_calibration','elapsed_seconds']},ensure_ascii=False))
    return 0 if summary['complete'] and all_nets['N600'] is not None and (calibration is None or calibration['status']=='PASS') else 2


if __name__ == '__main__':
    sys.exit(main())
