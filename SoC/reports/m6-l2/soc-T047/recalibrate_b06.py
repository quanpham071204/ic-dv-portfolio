#!/usr/bin/env python3
"""T047 Appendix A (registered 2026-11-20, before any candidate number): B0.6 recalibration.

Why: T047-DE section 5 used the pin bbox centre as the terminal and forbade any
path through a macro interior. Every signal pin of sky130_sram_2kbyte_1rw1r_32x512_8
is one met3/met4 rectangle that touches exactly one macro edge and reaches
1.06 um inside the macro, so its centre lies 0.53 um inside the obstacle and
the obstacle-avoiding length was undefined for 196/250 links on d23.

Appendix A terminal rule (the only change):
  * Macro pin: terminal = the pin bbox centre projected perpendicularly onto
    the single macro edge that the placed pin bbox touches (the "exit point",
    where signal wiring must leave the blocked macro). The edge is found from
    the placed geometry (LEF + DEF orientation), never from the netlist side.
    A pin bbox touching zero or two or more macro edges -> terminal undefined.
  * Cell pin and IO port: terminal = bbox centre, unchanged.
  * Obstacles, Hanan grid, Dijkstra, MST, detour (> 1.0 um), N600, p95,
    straddle, HPWL, clock, mapping: unchanged (taken from measure_t047.py).

Read-only. Python standard library only. Parsers come from
SoC/openlane/soc/measure_t047.py, pinned by sha256 (the self-checked version).
Output: JSON on stdout, or --out PATH (must be inside SoC/reports/m6-l2/soc-T047/).

Usage:
  python3 recalibrate_b06.py --selftest
  python3 recalibrate_b06.py --def RUN/23-openroad-globalplacement/soc_top.def \\
      --resolved RUN/resolved.json --calibrate \\
      --baseline-csv SoC/reports/m6-l2/soc-T047/baseline-d23-links.csv \\
      --baseline-json SoC/reports/m6-l2/soc-T047/baseline-d23.json
  python3 recalibrate_b06.py --def NEWRUN/23-.../soc_top.def --resolved NEWRUN/resolved.json
"""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True  # never leave __pycache__ next to measure_t047.py

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REPORT_DIR = ROOT / 'SoC/reports/m6-l2/soc-T047'
MEASURE = ROOT / 'SoC/openlane/soc/measure_t047.py'
MEASURE_SHA256 = '0a0af973b0e053fe76ff0fd20bf82461ffc8c271b00f5d242d438ed23f8ebc1a'
sys.path.insert(0, str(MEASURE.parent))
import measure_t047 as M  # noqa: E402

EPS = 1e-6           # um; DEF resolution is 0.001 um
DETOUR_UM = 1.0      # T047-DE section 5, unchanged
N_LINKS = 250
# Registered calibration (T047-DE B0.6, unchanged by Appendix A).
CAL_DETOUR_MIN = 225
CAL_N600_MIN = 200
# Registered gates (T047-DE section 6, unchanged by Appendix A).
G2_N600_MAX = 50
G3_DETOUR_MAX = 25
G4_P95_MAX = 550.0
# d23 witness from proxy-calibration.json (sub-DBU tolerance).
WITNESS = {'pin': 'g_cpu_sram.u_cpu_ram.g_bank[2].u_macro/din0[11]',
           'center_um': (1859.63, 535.69), 'exit_um': (1859.63, 536.22), 'side': 'N'}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def touched_sides(pin_box, macro_box):
    a, b, c, d = macro_box
    sides = []
    if abs(pin_box[0] - a) <= EPS:
        sides.append('W')
    if abs(pin_box[1] - b) <= EPS:
        sides.append('S')
    if abs(pin_box[2] - c) <= EPS:
        sides.append('E')
    if abs(pin_box[3] - d) <= EPS:
        sides.append('N')
    return sides


def nearest_side(point, macro_box):
    """Option A of Appendix A (diagnostic only): edge nearest to the centre."""
    a, b, c, d = macro_box
    x, y = point
    dist = {'W': x - a, 'S': y - b, 'E': c - x, 'N': d - y}
    return min(dist, key=lambda k: (dist[k], k))


def project(point, side, macro_box):
    a, b, c, d = macro_box
    x, y = point
    return {'W': (a, y), 'E': (c, y), 'S': (x, b), 'N': (x, d)}[side]


def terminal(design, pin):
    """Return (point or None, info) under the Appendix A rule."""
    box = design.pinbox(pin)
    centre = M.center(box)
    inst = pin.rsplit('/', 1)[0] if '/' in pin else None
    if inst is None or inst not in design.boxes:
        info = {'kind': 'center'}
        hits = [m for m, mb in design.boxes.items() if M.inside(centre, mb)]
        if hits:
            info.update(undefined='non-macro terminal inside macro ' + hits[0])
            return None, info
        return centre, info
    mb = design.boxes[inst]
    inside_box = (mb[0] - EPS <= box[0] and box[2] <= mb[2] + EPS and
                  mb[1] - EPS <= box[1] and box[3] <= mb[3] + EPS)
    sides = touched_sides(box, mb)
    info = {'kind': 'macro_exit', 'sides': sides, 'center_um': list(centre)}
    if not inside_box or len(sides) != 1:
        info['undefined'] = ('pin bbox outside macro body' if not inside_box
                             else 'pin bbox touches %d macro edges' % len(sides))
        return None, info
    point = project(centre, sides[0], mb)
    info.update(side=sides[0], exit_um=list(point), shift_um=M.l1(centre, point),
                nearest_side=nearest_side(centre, mb))
    return point, info


def link_length(design, pins):
    """Appendix A length of one mapped link. Returns a dict (L_um None if undefined)."""
    points, infos, undefined = [], [], []
    for pin in pins:
        point, info = terminal(design, pin)
        points.append(point)
        infos.append(info)
        if point is None:
            undefined.append({'pin': pin, **info})
    out = {'macro_terminals': sum(i['kind'] == 'macro_exit' for i in infos),
           'max_shift_um': max([i.get('shift_um', 0.0) for i in infos] or [0.0]),
           'option_a_side_differs': sum(i['kind'] == 'macro_exit' and 'side' in i and
                                        i['side'] != i['nearest_side'] for i in infos),
           'undefined_terminals': undefined}
    tree = None if undefined else M.obstacle_tree(points, list(design.boxes.values()))
    if tree is None:
        out.update(L_um=None, detour=None, straddle_exit=None, mst_edges=None, detour_edges=None)
        if not undefined:
            out['undefined_terminals'] = [{'error': 'obstacle_tree returned None'}]
        return out
    counts, edges = {}, {}
    for w, i, j in tree:
        typ = '–'.join(sorted(['macro' if p.rsplit('/', 1)[0] in design.boxes else 'cell'
                               for p in (pins[i], pins[j])]))
        counts[typ] = counts.get(typ, 0) + 1
        if w - M.l1(points[i], points[j]) > DETOUR_UM:
            edges[typ] = edges.get(typ, 0) + 1
    span = M.bbox(points)
    straddle = any(b[0] <= span[0] <= span[2] <= b[2] and span[1] <= b[1] and span[3] >= b[3]
                   for b in design.boxes.values())
    out.update(L_um=sum(w for w, i, j in tree), detour=bool(sum(edges.values())),
               straddle_exit=straddle, mst_edges=counts, detour_edges=edges)
    return out


def summarize(values):
    return M.summarize(values)


def appendix_a(design, selected, anchors, base_links):
    links = []
    for name, base in zip(selected, base_links):
        assert base['link'] == name
        row = {'link': name, 'mapped': base['mapped'], 'L_center_um': base['L_um'],
               'straddle_center': base['straddle']}
        if not base['mapped']:
            row.update(L_um=None, detour=None, straddle_exit=None, mst_edges=None,
                       detour_edges=None, macro_terminals=None, max_shift_um=None,
                       option_a_side_differs=None, undefined_terminals=[{'error': 'unmapped'}])
        else:
            a = anchors[name]
            row.update(link_length(design, list(dict.fromkeys([a['source']] + a['sinks']))))
        links.append(row)
    values = [r['L_um'] for r in links if r['L_um'] is not None]
    complete = len(values) == N_LINKS
    type_edges, type_detours = {}, {}
    for r in links:
        for k, v in (r['mst_edges'] or {}).items():
            type_edges[k] = type_edges.get(k, 0) + v
        for k, v in (r['detour_edges'] or {}).items():
            type_detours[k] = type_detours.get(k, 0) + v
    summary = {
        'mapped': sum(r['mapped'] for r in links),
        'defined_links': len(values), 'undefined_links': N_LINKS - len(values),
        'complete': complete,
        'N600': sum(v > 600 for v in values) if complete else None,
        'detour': sum(r['detour'] for r in links) if complete else None,
        'straddle_exit': sum(bool(r['straddle_exit']) for r in links) if complete else None,
        'L_um': summarize(values) if complete else summarize([]),
        'defined_subset_L_um': summarize(values),
        'mst_edges_by_type': type_edges, 'detour_edges_by_type': type_detours,
        'macro_terminal_occurrences': sum(r.get('macro_terminals') or 0 for r in links),
        'max_terminal_shift_um': max([r.get('max_shift_um') or 0.0 for r in links] or [0.0]),
        'option_a_side_differs': sum(r.get('option_a_side_differs') or 0 for r in links),
    }
    return summary, links


def regression(links, csv_path, base_json_path, base_result):
    """The 54 links defined under the old rule have no macro terminal: L must not move."""
    checks = {}
    if csv_path:
        with open(csv_path, newline='') as fh:
            # measure_t047 --links names the column 'link'; the committed CSV uses 'd42_link'.
            old = {r.get('d42_link', r.get('link')): r for r in csv.DictReader(fh)}
        bad, n = [], 0
        for r in links:
            o = old.get(r['link'])
            if o is None:
                bad.append({'link': r['link'], 'error': 'missing in baseline csv'})
                continue
            if o['L_um'] in ('null', ''):
                continue
            n += 1
            same_l = r['L_um'] is not None and abs(r['L_um'] - float(o['L_um'])) <= 1e-6
            same_d = str(r['detour']) == o['detour']
            if not (same_l and same_d and r.get('macro_terminals') == 0):
                bad.append({'link': r['link'], 'old_L_um': o['L_um'], 'new_L_um': r['L_um'],
                            'old_detour': o['detour'], 'new_detour': r['detour'],
                            'macro_terminals': r.get('macro_terminals')})
        checks['old_defined_links_unchanged'] = {'checked': n, 'mismatches': bad,
                                                 'pass': n > 0 and not bad,
                                                 'csv_sha256': sha256(csv_path)}
    if base_json_path:
        old = json.loads(Path(base_json_path).read_text())
        diffs = {}
        for key in ('mapped', 'straddle', 'chip_hpwl_um', 'buffers'):
            ov, nv = old.get(key), base_result.get(key)
            ok = (abs(ov - nv) <= 1e-3) if isinstance(ov, float) else ov == nv
            diffs[key] = {'baseline': ov, 'now': nv, 'pass': ok}
        oc, nc = old.get('clock') or {}, base_result.get('clock') or {}
        diffs['clock_mst_um'] = {'baseline': oc.get('mst_um'), 'now': nc.get('mst_um'),
                                 'pass': oc.get('mst_um') is not None and nc.get('mst_um') is not None
                                 and abs(oc['mst_um'] - nc['mst_um']) <= 1e-3}
        checks['baseline_json_reproduced'] = {'fields': diffs,
                                              'pass': all(v['pass'] for v in diffs.values()),
                                              'json_sha256': sha256(base_json_path)}
    return checks


# ---------------------------------------------------------------- self tests
class _Fake:
    def __init__(self, boxes, pins):
        self.boxes = boxes
        self._pins = pins

    def pinbox(self, pin):
        return self._pins[pin]


def _approx(a, b):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= 1e-9


def selftest():
    cases = []

    def tree_len(points, boxes):
        t = M.obstacle_tree(points, boxes)
        return None if t is None else sum(w for w, i, j in t)

    # 1-4: the four cases of proxy-calibration.json, unchanged machinery.
    for name, pts, boxes, want in [
            ('empty', [(0, 0), (2, 2)], [], 4.0),
            ('detour', [(0, 1), (4, 1)], [[1, 0, 3, 2]], 6.0),
            ('boundary', [(1, 0), (3, 2)], [[1, 0, 3, 2]], 4.0),
            ('interior', [(2, 1), (5, 1)], [[1, 0, 3, 2]], None)]:
        got = tree_len(pts, boxes)
        cases.append({'case': name, 'actual_um': got, 'expected_um': want, 'pass': _approx(got, want)})

    # 5-10: Appendix A terminal rule on a 10x10 macro 'm'.
    box = [0.0, 0.0, 10.0, 10.0]
    for name, pbox, other, want in [
            ('exit_N_straight', [4.0, 8.94, 4.38, 10.0], (4.19, 12.0), 2.0),
            ('exit_S_must_go_around', [4.0, 0.0, 4.38, 1.06], (4.19, 12.0), 4.19 + 12.0 + 4.19),
            ('exit_W_met3', [0.0, 5.0, 1.06, 5.38], (-2.0, 5.19), 2.0),
            ('pin_touches_no_edge', [4.0, 4.0, 4.38, 5.06], (4.19, 12.0), None),
            ('pin_on_corner_two_edges', [0.0, 0.0, 1.06, 1.06], (-2.0, -2.0), None),
            ('option_b_not_nearest_edge', [0.0, 0.2, 1.06, 0.58], (-3.0, 0.39), 3.0)]:
        fake = _Fake({'m': box}, {'m/p': pbox, 'c/Y': [other[0], other[1], other[0], other[1]]})
        r = link_length(fake, ['m/p', 'c/Y'])
        cases.append({'case': name, 'actual_um': r['L_um'], 'expected_um': want,
                      'pass': _approx(r['L_um'], want)})
    # The last case also documents that Option A (nearest edge = S) differs from Option B (W).
    fake = _Fake({'m': box}, {'m/p': [0.0, 0.2, 1.06, 0.58]})
    _, info = terminal(fake, 'm/p')
    cases.append({'case': 'option_a_vs_b_side', 'actual': [info.get('side'), info.get('nearest_side')],
                  'expected': ['W', 'S'], 'pass': [info.get('side'), info.get('nearest_side')] == ['W', 'S']})

    # 11: real Design.pinbox + transform on the d23 witness (FS placement), no files read.
    d = M.Design.__new__(M.Design)
    w, h = 683.1, 416.54
    d.models = {'sky130_sram_2kbyte_1rw1r_32x512_8': {
        'size': (w, h), 'origin': (0, 0),
        'pins': {'din0[11]': {'bbox': [179.52, 0.0, 179.9, 1.06], 'direction': 'INPUT'}}}}
    inst = WITNESS['pin'].rsplit('/', 1)[0]
    d.components = {inst: ('sky130_sram_2kbyte_1rw1r_32x512_8', 1679.92, 119.68, 'FS')}
    d.boxes = {inst: [1679.92, 119.68, 1679.92 + w, 119.68 + h]}
    d.ports, d._bbox = {}, {}
    point, info = terminal(d, WITNESS['pin'])
    ok = (point is not None and info['side'] == 'N' and
          max(abs(a - b) for a, b in zip(info['center_um'], WITNESS['center_um'])) <= 1e-6 and
          max(abs(a - b) for a, b in zip(point, WITNESS['exit_um'])) <= 1e-6)
    cases.append({'case': 'witness_FS_transform', 'actual': [info.get('center_um'), point, info.get('side')],
                  'expected': [WITNESS['center_um'], WITNESS['exit_um'], 'N'], 'pass': ok})
    return {'pass': all(c['pass'] for c in cases), 'cases': cases}


# ---------------------------------------------------------------------- main
def safe_out(path):
    p = Path(path).resolve()
    if REPORT_DIR.resolve() not in p.parents:
        raise SystemExit('refusing to write outside %s: %s' % (REPORT_DIR, p))
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--def', dest='def_path', type=Path)
    ap.add_argument('--resolved', type=Path, default=M.D_RUN / 'resolved.json')
    ap.add_argument('--calibrate', action='store_true', help='apply the B0.6 criteria (d23 only)')
    ap.add_argument('--baseline-csv', type=Path)
    ap.add_argument('--baseline-json', type=Path)
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    out_path = safe_out(args.out) if args.out else None

    pinned = sha256(MEASURE) == MEASURE_SHA256
    result = {'rule': 'T047-DE Appendix A: macro pin terminal = bbox centre projected onto the '
                      'single touched macro edge; other terminals = bbox centre',
              'measure_t047_sha256_pinned': pinned, 'selftest': selftest()}
    if args.def_path:
        resolved = M.load(args.resolved)
        models = M.lef_models(resolved)
        selected, anchors = M.targets()
        design = M.Design(args.def_path, models)
        base, base_links = M.measure(design, selected, anchors)
        summary, links = appendix_a(design, selected, anchors, base_links)
        result['def'] = str(args.def_path)
        result['appendix_a'] = summary
        result['unchanged_from_measure_t047'] = {k: base[k] for k in
                                                 ('mapped', 'unmapped', 'straddle', 'chip_hpwl_um',
                                                  'clock', 'buffers', 'macros')}
        result['unchanged_from_measure_t047']['straddle_center'] = result['unchanged_from_measure_t047'].pop('straddle')
        result['gates_G2_G4'] = None if not summary['complete'] else {
            'G2_N600_le_50': summary['N600'] <= G2_N600_MAX,
            'G3_detour_le_25': summary['detour'] <= G3_DETOUR_MAX,
            'G4_p95_le_550': summary['L_um']['p95'] <= G4_P95_MAX}
        result['checks'] = regression(links, args.baseline_csv, args.baseline_json, base)
        wit = None
        if args.calibrate:
            try:
                point, info = terminal(design, WITNESS['pin'])
            except KeyError as exc:
                point, info = None, {'error': 'missing ' + str(exc)}
            wit = {'actual': [info.get('center_um'), point, info.get('side')],
                   'pass': point is not None and info.get('side') == WITNESS['side'] and
                   max(abs(a - b) for a, b in zip(point, WITNESS['exit_um'])) <= 1e-6}
            result['checks']['witness_d23'] = wit
            reasons = []
            if not pinned:
                reasons.append('measure_t047.py sha256 differs from the self-checked version')
            if not result['selftest']['pass']:
                reasons.append('selftest failed')
            if summary['mapped'] != N_LINKS:
                reasons.append('mapped %d/250' % summary['mapped'])
            if not summary['complete']:
                reasons.append('L defined for %d/250' % summary['defined_links'])
            for name in ('old_defined_links_unchanged', 'baseline_json_reproduced'):
                if not result['checks'].get(name, {}).get('pass'):
                    reasons.append(name + ' missing or failed')
            if not wit['pass']:
                reasons.append('d23 witness exit point mismatch')
            if summary['complete'] and summary['detour'] < CAL_DETOUR_MIN:
                reasons.append('detour %d < %d: proxy does not reproduce the known disease'
                               % (summary['detour'], CAL_DETOUR_MIN))
            if summary['complete'] and summary['N600'] < CAL_N600_MIN:
                reasons.append('N600 %d < %d: proxy does not reproduce the known disease'
                               % (summary['N600'], CAL_N600_MIN))
            result['calibration'] = {'required': {'mapped': N_LINKS, 'defined': N_LINKS,
                                                  'detour_at_least': CAL_DETOUR_MIN,
                                                  'N600_at_least': CAL_N600_MIN},
                                     'status': 'PASS' if not reasons else 'CANNOT-VERIFY',
                                     'reasons': reasons}
        result['links'] = links
        result['source_sha256'] = M.INPUTS
    result['script_sha256'] = sha256(__file__)
    text = json.dumps(result, indent=2, allow_nan=False) + '\n'
    if out_path:
        tmp = out_path.with_suffix(out_path.suffix + '.tmp')
        tmp.write_text(text)
        os.replace(tmp, out_path)
    else:
        sys.stdout.write(text)
    ok = result['selftest']['pass'] and (not args.calibrate or result.get('calibration', {}).get('status') == 'PASS')
    return 0 if ok else 2


if __name__ == '__main__':
    sys.exit(main())
