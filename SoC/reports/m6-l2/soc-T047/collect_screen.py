#!/usr/bin/env python3
"""Collect T047 read-only evidence; keep both registered measurement scripts intact."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time

sys.dont_write_bytecode = True
ROOT = Path('/home/quanpham071204/soc-teleport')
REP = ROOT / 'SoC/reports/m6-l2/soc-T047'
sys.path.insert(0, str(ROOT / 'SoC/openlane/soc'))
import measure_t047 as M
import recalibrate_b06 as R


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 1e-6 and min(a[3], b[3]) - max(a[1], b[1]) > 1e-6


def row_measure(run, design, boxes):
    text = M.read(run / '13-openroad-cutrows/soc_top.def')
    units = float(re.search(r'UNITS DISTANCE MICRONS (\d+)', text)[1])
    # Confirm the site dimensions from the pinned LEF rather than assuming a row height.
    site_sizes = {}
    for lef in LEFS:
        source = M.read(lef)
        for match in re.finditer(r'^SITE (\S+)\s*\n(.*?)^END\s+\1\s*$', source, re.M | re.S):
            size = re.search(r'SIZE ([\d.]+) BY ([\d.]+)', match[2])
            if size:
                site_sizes[match[1]] = tuple(map(float, size.groups()))
    rows, raw_overlaps = [], 0
    for row in re.finditer(r'^ROW (\S+) (\S+) (-?\d+) (-?\d+) (\w+) DO (\d+) BY (\d+) STEP (\d+) (\d+) ;', text, re.M):
        _, site, x, y, orient, nx, ny, dx, dy = row.groups()
        x, y, dx, dy = [float(v) / units for v in (x, y, dx, dy)]
        w, h = site_sizes[site]
        assert int(ny) == 1 and orient in ('N', 'FS') and abs(dx - w) < 1e-6
        n = int(nx)
        row_box = [x, y, x + (n - 1) * dx + w, y + h]
        raw_overlaps += sum(overlap(row_box, b) for b in boxes)
        # Remove complete site footprints intersecting a placement obstruction.
        intervals = [(0, n)]
        for b in boxes:
            if min(y + h, b[3]) - max(y, b[1]) <= 1e-6:
                continue
            lo = max(0, math.floor((b[0] - x - w + 1e-6) / dx) + 1)
            hi = min(n, math.ceil((b[2] - x - 1e-6) / dx))
            intervals = [(a, c) for i, j in intervals for a, c in [(i, min(j, lo)), (max(i, hi), j)] if c > a] if hi > lo else intervals
        rows.extend([x + a * dx, y, x + (b - 1) * dx + w, y + h] for a, b in intervals)
    distances, pins = [], []
    for name in design.boxes:
        for bit in range(32):
            pin = name + '/dout0[%d]' % bit
            net = design.pin_net.get(pin)
            assert net and any(p != pin and design.signature(p)['direction'] == 'INPUT' for p in design.nets[net]), pin
            a = design.pinbox(pin)
            distance = min(max(b[0] - a[2], a[0] - b[2], 0) + max(b[1] - a[3], a[1] - b[3], 0) for b in rows)
            distances.append(distance)
            pins.append({'pin': pin, 'distance_um': distance})
    assert len(pins) == 512
    return {'method': 'L1 bbox-to-union of remaining site footprints; intersecting obstruction sites excluded',
            'count': 512, 'max_um': max(distances), 'median_um': statistics.median(distances),
            'raw_row_obstruction_pairs': raw_overlaps, 'remaining_row_segments': len(rows), 'pins': pins}


def cells_in_boxes(design, boxes):
    hits = []
    for name, (master, x, y, orient) in design.components.items():
        if name in design.boxes or re.search(r'__(?:tap|endcap)', master):
            continue
        width, height = design.models[master]['size']
        rect = M.bbox([(x + a, y + b) for a, b in [M.transform(p, orient, width, height) for p in [(0, 0), (0, height), (width, 0), (width, height)]]])
        if any(overlap(rect, box) for box in boxes):
            hits.append(name)
    return {'count': len(hits), 'instances': hits}


def all_net_measure(design):
    counts = {'N600': 0, 'detour': 0, 'measured': 0, 'undefined': [], 'L1_certificate_nets': 0, 'registered_Hanan_nets': 0}
    rootclk = design.pin_net.get('clk')
    for net, pins in design.nets.items():
        if net in ('VPWR', 'VGND', rootclk) or not pins:
            continue
        pins = list(dict.fromkeys(pins))
        points = [R.terminal(design, p)[0] for p in pins]
        certified = all(p is not None for p in points)
        tree = []
        if certified:
            tree = M.mst([(M.l1(a, b), i, j) for i, a in enumerate(points) for j, b in enumerate(points) if i < j], len(points))
            for _, i, j in tree:
                a, b = points[i], points[j]
                bends = [(a[0], b[1]), (b[0], a[1])]
                if not any(M.clear_segment(a, c, list(design.boxes.values())) and M.clear_segment(c, b, list(design.boxes.values())) for c in bends):
                    certified = False
                    break
        if certified:
            # This tree attains the Manhattan MST lower bound, so its exact obstacle L is certified.
            length, detour = sum(w for w, _, _ in tree), False
            counts['L1_certificate_nets'] += 1
        else:
            result = R.link_length(design, pins)
            length, detour = result['L_um'], result['detour']
            counts['registered_Hanan_nets'] += 1
        if length is None:
            counts['undefined'].append(net)
        else:
            counts['measured'] += 1
            counts['N600'] += int(length > 600)
            counts['detour'] += int(detour)
    if counts['undefined']:
        counts['defined_subset_N600'] = counts['N600']
        counts['defined_subset_detour'] = counts['detour']
        counts['N600'] = counts['detour'] = None
    counts['method'] = 'Appendix A terminals; exact Manhattan MST certificate if each chosen edge has a clear L-bend; otherwise unchanged registered Hanan/Dijkstra/MST'
    return counts


def structural_netlist(path):
    text = Path(path).read_text()
    text = re.sub(r'/\*.*?\*/|//[^\n]*|\(\*.*?\*\)', '', text, flags=re.S)
    result = {}
    for match in re.finditer(r'^\s*(\S+)\s+(\S+)\s*\(\s*\n(.*?)\n\s*\);', text, re.M | re.S):
        master, name, body = match.groups()
        if master == 'module':
            continue
        connections = dict((p, re.sub(r'\s+', '', n).replace('\\', '')) for p, n in re.findall(r'\.(\S+)\s*\((.*?)\)', body, re.S))
        result[M.clean(name)] = (master, connections)
    assert result
    return result


def main():
    global LEFS
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--reuse-measurements', action='store_true')
    args = ap.parse_args()
    run, out = args.run.resolve(), args.out.resolve()
    assert REP in out.parents
    out.mkdir(exist_ok=True)
    assert sha(R.MEASURE) == R.MEASURE_SHA256 and sha(Path(R.__file__)) == 'bf4fdcddb31c7c4d463016f484fe10f97c321ab8b35f05c947b6516b62ee2c4c'
    resolved = M.load(run / 'resolved.json')
    models = M.lef_models(resolved)
    LEFS = [Path(k) for k in M.INPUTS if k.endswith('.lef')]
    LEFS += [M.host(p) for p in resolved['TECH_LEFS'].values()]
    designs, recal = {}, {}
    for stage, folder in [(23, '23-openroad-globalplacement'), (36, '36-openroad-repairdesignpostgrt')]:
        path = run / folder / 'soc_top.def'
        if not path.is_file():
            designs[stage] = None
            recal[stage] = None
            continue
        for script, destination in [(R.MEASURE, out / ('stage%d-measure.json' % stage)), (Path(R.__file__), out / ('recal-stage%d.json' % stage))]:
            if args.reuse_measurements and destination.is_file():
                previous = json.loads(destination.read_text())
                assert previous['script_sha256'] == sha(script)
                assert all(sha(Path(p) if Path(p).is_absolute() else ROOT / p) == h for p, h in previous['source_sha256'].items())
                continue
            argv = ['python3', str(script), '--def', str(path), '--resolved', str(run / 'resolved.json')]
            if script == Path(R.__file__):
                argv += ['--out', str(destination)]
            with (out / ('stage%d-%s.stderr.txt' % (stage, script.stem))).open('w') as error:
                result = subprocess.run(argv, capture_output=False, stdout=subprocess.PIPE, stderr=error, cwd=ROOT)
            if script == R.MEASURE:
                destination.write_bytes(result.stdout)
            assert result.returncode == 0, (argv, result.returncode)
        recal[stage] = json.loads((out / ('recal-stage%d.json' % stage)).read_text())
        designs[stage] = M.Design(path, models)
    d23 = designs[23]
    boxes = resolved.get('FP_OBSTRUCTIONS') or []
    result = {'run': str(run), 'stage23': None, 'stage36': None, 'auxiliary': {}}
    for stage in [23, 36]:
        result['stage%d' % stage] = None if recal[stage] is None else {'appendix_a': recal[stage]['appendix_a'], 'other': recal[stage]['unchanged_from_measure_t047']}
    aux = result['auxiliary']
    base_run = M.D_RUN
    base = M.Design(base_run / '23-openroad-globalplacement/soc_top.def', models)
    if d23:
        expected = {M.clean(n): {'master': master, **desc} for master, macro in resolved['MACROS'].items() for n, desc in macro['instances'].items()}
        actual = {k: {'master': d23.components[k][0], 'location': list(d23.components[k][1:3]), 'orientation': d23.components[k][3]} for k in d23.boxes}
        expected = {n: {'master': v['master'], 'location': v['location'], 'orientation': v['orientation']} for n, v in expected.items()}
        macro_pins = {p: n for p, n in d23.pin_net.items() if '/' in p and p.rsplit('/', 1)[0] in d23.boxes}
        base_pins = {p: n for p, n in base.pin_net.items() if '/' in p and p.rsplit('/', 1)[0] in base.boxes}
        differences = [{'pin': p, 'd23': base_pins.get(p), 'candidate': macro_pins.get(p)} for p in base_pins.keys() | macro_pins.keys() if base_pins.get(p) != macro_pins.get(p)]
        aux['macro_connectivity'] = {'count': len(actual), 'names_masters_same': {k: v['master'] for k, v in actual.items()} == {k: v[0] for k, v in base.components.items() if k in base.boxes}, 'placement_matches_resolved': actual == expected, 'signal_pin_count': len(macro_pins), 'signal_net_differences': differences}
        aux['dout0_to_site'] = row_measure(run, d23, boxes)
        aux['obstruction_stage23'] = cells_in_boxes(d23, boxes) if boxes else None
        log = run / '23-openroad-globalplacement/openroad-globalplacement.log'
        lines = [x for x in M.read(log).splitlines() if 'HPWL:' in x]
        aux['last_gpl_hpwl_line'] = lines[-1] if lines else None
    if designs[36]:
        aux['obstruction_stage36'] = cells_in_boxes(designs[36], boxes) if boxes else None
        before = time.monotonic()
        aux['stage36_all_signal_nets'] = all_net_measure(designs[36])
        aux['all_net_measure_seconds'] = time.monotonic() - before
    synth = run / '02-yosys-synthesis/soc_top.nl.v'
    base_synth = base_run / '02-yosys-synthesis/soc_top.nl.v'
    aux['netlist_equivalence'] = {'sha256': sha(synth) if synth.is_file() else None, 'baseline_sha256': sha(base_synth), 'raw_equal': synth.is_file() and sha(synth) == sha(base_synth)}
    aux['netlist_equivalence']['normalized_equal'] = (True if aux['netlist_equivalence']['raw_equal'] else structural_netlist(synth) == structural_netlist(base_synth)) if synth.is_file() else None
    pdnlog = run / '16-openroad-generatepdn/openroad-generatepdn.log'
    if pdnlog.is_file():
        log = M.read(pdnlog)
        baseline_log = M.read(base_run / '16-openroad-generatepdn/openroad-generatepdn.log')
        warnings = re.findall(r'^.*\[WARNING (PDN-\d+)\].*$', log, re.M)
        baseline_warnings = re.findall(r'^.*\[WARNING (PDN-\d+)\].*$', baseline_log, re.M)
        state = run / '25-checker-powergridviolations/state_out.json'
        metrics = M.load(state).get('metrics', {}) if state.is_file() else {}
        connections = {}
        for net in ['VPWR', 'VGND']:
            expanded = set()
            for pin in d23.specialnets.get(net, []) if d23 else []:
                if '/' not in pin:
                    continue
                inst, pn = pin.rsplit('/', 1)
                if inst == '*':
                    expanded.update(name + '/' + pn for name in d23.boxes if pn in models[d23.components[name][0]]['pins'])
                elif inst in d23.boxes:
                    expanded.add(pin)
            connections[net] = expanded
        aux['power'] = {'pdn_errors': re.findall(r'^.*\[ERROR[^\]]*\].*$', log, re.M), 'warning_count': len(warnings), 'baseline_warning_count': len(baseline_warnings), 'warnings_by_code': dict(Counter(warnings)), 'baseline_warnings_by_code': dict(Counter(baseline_warnings)), 'warning_lines': [s for s in log.splitlines() if '[WARNING PDN-' in s], 'checker25_complete': state.is_file(), 'metrics': {k: v for k, v in metrics.items() if 'power_grid_violation' in k}, 'macro_specialnets': {k: sorted(v) for k, v in connections.items()}, 'all_16_connected': d23 is not None and all(connections[net] == {name + '/' + pin for name in d23.boxes} for net, pin in [('VPWR', 'vccd1'), ('VGND', 'vssd1')])}
    grtlog = run / '34-openroad-globalrouting/openroad-globalrouting.log'
    if grtlog.is_file():
        log = M.read(grtlog)
        # The pinned baseline has no metric key named overflow; its final Total row is the explicit evidence.
        rows = re.findall(r'^Total\s+\d+\s+\d+\s+[\d.]+%\s+(\d+)\s*/\s*(\d+)\s*/\s*(\d+)\s*$', log, re.M)
        aux['grt'] = {'state_out_exists': (run / '34-openroad-globalrouting/state_out.json').is_file(), 'errors': re.findall(r'^.*\[ERROR GRT-.*$', log, re.M), 'final_overflow_H_V_total': list(map(int, rows[-1])) if rows else None, 'overflow_source': str(grtlog)}
    aux['process_stats'] = {}
    for path in sorted(run.glob('*/*process_stats.json')):
        if int(path.parent.name[:2]) <= 36:
            aux['process_stats'][path.parent.name] = M.load(path)
    # Hash every source read by the registered parser plus supplemental logs/states/stats.
    sources = dict(M.INPUTS)
    for path in [synth, base_synth] + list(run.glob('*/state_out.json')):
        if path.is_file() and (path.parent.name[:2].isdigit() and int(path.parent.name[:2]) <= 36):
            sources[str(path)] = sha(path)
    sources[str(Path(__file__))] = sha(__file__)
    sources[str(Path(R.__file__))] = sha(R.__file__)
    result['source_sha256'] = sources
    if (out / 'measure.json').exists() and not (out / 'pre-appendix-a-measure.json').exists():
        (out / 'pre-appendix-a-measure.json').write_bytes((out / 'measure.json').read_bytes())
    dump(out / 'measure.json', result)
    if recal[23]:
        with (out / 'links.csv').open('w', newline='') as f:
            fields = ['link', 'mapped', 'L_um', 'detour', 'straddle_exit', 'straddle_center', 'mst_edges', 'detour_edges', 'undefined_terminals']
            writer = csv.DictWriter(f, fields, lineterminator='\n')
            writer.writeheader()
            for row in recal[23]['links']:
                writer.writerow({k: json.dumps(row[k], ensure_ascii=False) if isinstance(row[k], (dict, list)) or row[k] is None else row[k] for k in fields})
    print(json.dumps({'out': str(out), 'stage23': None if recal[23] is None else recal[23]['appendix_a'], 'stage36': None if recal[36] is None else recal[36]['appendix_a'], 'grt': aux.get('grt')}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
