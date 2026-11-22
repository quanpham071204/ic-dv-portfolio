#!/usr/bin/env python3
"""Frozen T051 readers and reducers. Importing this module performs no work.

PREP may compile this file, but must not call b0(), collect(), or model().
Host collection never imports an EDA module or executes a tool. Raw observations
are reduced here; producer verdicts and inherited state metrics are not evidence.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from decimal import Decimal
import fnmatch
import gzip
import hashlib
import json
import math
from pathlib import Path
import re

O = 'SoC/openlane/soc'
R = 'SoC/reports/m6-l2/soc-T051'
D = O + '/runs/soc-25mhz-T042-d'
PVT = ['tt_025C_1v80', 'ss_100C_1v60', 'ff_n40C_1v95']
CORNERS = sorted(rc + '_' + p for rc in ['min', 'nom', 'max'] for p in PVT)
SAMPLES = {'QS': 'g_tensor_sram.u_tensor_ram.dout[7][7]', 'QU': '_16400_', 'QC': 'net6044'}
GROUPS = {'data_long': 250, 'data_short': 19, 'macro_output': 51, 'clock': 4}
ROW = re.compile(r'^(\S+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+\((MET|VIOLATED)\)$')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    def unique(pairs):
        out = {}
        for k, v in pairs:
            require(k not in out, 'Duplicate JSON key: ' + k)
            out[k] = v
        return out
    return json.loads(Path(path).read_text(), object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for part in iter(lambda: f.read(1048576), b''):
            h.update(part)
    return h.hexdigest()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    temp.replace(path)


def norm(s):
    return s.replace('\\', '')


def resolve(root, name, phase=None):
    """Translate container state paths without borrowing another tag's /out."""
    root = Path(root).resolve()
    if name.startswith('/work/'):
        p = root / 'SoC' / name[6:]
    elif name.startswith('/pdk/'):
        p = Path.home() / 'm6-pdk' / name[5:]
    elif name.startswith('/out/'):
        require(phase in ['dry', 'BASE', 'C600', 'QS', 'QU', 'QC', 'G40'], 'Unbound /out path')
        p = root / O / 'runs' / ('dry-T051' if phase == 'dry' else 'soc-T051-' + phase) / name[5:]
    else:
        p = Path(name) if Path(name).is_absolute() else root / name
    allowed = [root, Path.home() / 'm6-pdk']
    require(any(p.resolve().is_relative_to(a.resolve()) for a in allowed), 'Input escapes roots: ' + name)
    require(p.is_file(), 'Missing input: ' + str(p))
    return p


def finite(x):
    require(type(x) in [int, float, Decimal] and math.isfinite(x), 'Missing/nonfinite number')
    return float(x)


def checks(path, marker=None):
    text = Path(path).read_text()
    if marker:
        require(text.splitlines().count(marker) == 1, 'Missing/repeated completion marker: ' + str(path))
    sections, out, section = Counter(), {}, None
    for line in text.splitlines():
        if line.strip() in ['max slew', 'max capacitance']:
            section = 'slew' if line.strip() == 'max slew' else 'cap'
            sections[section] += 1
            continue
        if line.startswith(('max fanout', 'H1_P2_', 'T051_')):
            section = None
        match = ROW.fullmatch(line.strip()) if section else None
        if match:
            pin, limit, actual, slack, status = match.groups()
            limit, actual, slack = map(Decimal, [limit, actual, slack])
            require(all(x.is_finite() for x in [limit, actual, slack]), 'Nonfinite electrical row')
            require(limit > 0 and actual >= 0 and (actual > limit) == (status == 'VIOLATED'), 'Inconsistent check')
            key = (section, norm(pin))
            require(key not in out, 'Repeated electrical pin')
            out[key] = {'limit': limit, 'actual': actual, 'violated': status == 'VIOLATED'}
        elif section and '(VIOLATED)' in line:
            raise ValueError('Unparsed electrical violation: ' + line)
    require(sections == {'slew': 1, 'cap': 1}, 'Missing electrical sections: ' + str(path))
    return out


def violations(reports, exceptions):
    return {(c, kind, pin) for c, rows in reports.items() for (kind, pin), row in rows.items()
            if row['violated'] and not (kind == 'slew' and pin in exceptions)}


def clock_pair(a, b):
    left, right = set(a), set(b)
    encode = lambda s: [list(x) for x in sorted(s)]
    result = {'reference_check_pins': encode(left), 'measured_check_pins': encode(right)}
    if not left or left != right:
        return {**result, 'status': 'UNKNOWN', 'regression_count': None,
                'measurement_status': 'CHƯA KIỂM'}
    return {**result, 'regression_count': sum(b[k]['actual'] > a[k]['actual'] or
                                             b[k]['limit'] != a[k]['limit'] for k in left)}


def snapshot(path):
    with gzip.open(path, 'rt') as f:
        data = json.load(f)
    for key in ['instances', 'nets']:
        old = data[key]
        data[key] = {norm(k): v for k, v in old.items()}
        require(len(old) == len(data[key]), 'Ambiguous escaped names')
    return data


def descendants(data, root):
    todo, seen, leaves = [root], set(), set()
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        for inst, pin in data['nets'][name]['terms']:
            inst = norm(inst)
            cell = data['instances'][inst]
            if cell['pins'][pin]['direction'] != 'INPUT' or '__diode_' in cell['master']:
                continue
            outputs = [norm(v['net']) for v in cell['pins'].values() if v['direction'] == 'OUTPUT' and v['net']]
            if re.search(r'__(?:clkbuf|buf|dlymetal\w*)_\d+$', cell['master']) and outputs:
                require(len(outputs) == 1, 'Ambiguous noninverting buffer')
                todo.extend(outputs)
            else:
                leaves.add(inst + '/' + pin)
    return sorted(seen - {root}), sorted(leaves)


def pin_edge(box, outline=None):
    a, b, c, d = box
    require(a <= c and b <= d, 'Invalid pin bbox')
    if outline is None:
        return [(a + c) / 2, (b + d) / 2]
    x0, y0, x1, y1 = outline
    points = [[x, (max(b, y0) + min(d, y1)) / 2] for x in [x0, x1]
              if a <= x <= c and max(b, y0) <= min(d, y1)]
    points += [[(max(a, x0) + min(c, x1)) / 2, y] for y in [y0, y1]
               if b <= y <= d and max(a, x0) <= min(c, x1)]
    require(len(points) == 1, 'No unique pin/outline intersection')
    return points[0]


def locks(data, names):
    out = []
    for name in names:
        drivers, loads = [], []
        for inst, pin in data['nets'][name]['terms']:
            inst = norm(inst)
            cell = data['instances'][inst]
            if cell['dont_touch']:
                (drivers if cell['pins'][pin]['direction'] == 'OUTPUT' else loads).append(inst + '/' + pin)
        out.extend({'net': name, 'driver': a, 'load': b} for a in drivers for b in loads)
    return out


def walk_paths(value):
    if isinstance(value, dict):
        for x in value.values():
            yield from walk_paths(x)
    elif isinstance(value, list):
        for x in value:
            yield from walk_paths(x)
    elif isinstance(value, str) and value.startswith(('/work/', '/pdk/')):
        yield value


def b0(root):
    """Rebuild source identities, replay and pin inputs only after the B0 clock starts."""
    root = Path(root).resolve()
    out = root / R
    require(not any(out.rglob('started.json')), 'B0 cannot run after a tag started')
    sources = {}
    def source(name):
        p = resolve(root, name)
        key = str(p.relative_to(root)) if p.is_relative_to(root) else str(p)
        sources[key] = sha(p)
        return p
    def document(name):
        return read(source(name))
    historical = document('SoC/reports/m6-l2/soc-T050/preflight-b0.json')['hashes']
    for name, rec in historical.items():
        require(sha(source(name)) == rec['expected'], 'T050 input changed: ' + name)
    for suffix, expected in [('state_out.json', '5d3d6e8870d693be3a462cb46309ade7cb2cd5abd1d8359ec0063774f8b7c039'),
                             ('soc_top.odb', '6587e8eca8e180bcfd8f7980f43ecb9f8a2fd5a40f6be6b6eb0bb5921d81d915')]:
        require(sha(source(D + '/36-openroad-repairdesignpostgrt/' + suffix)) == expected, 'd36 pin mismatch')
    exceptions = set(document('SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    require(len(exceptions) == 208, 'Exception list differs')
    rows = list(csv.DictReader(source('SoC/reports/m6-l2/soc-T042/attempt-d/violations.csv').open()))
    require(all((r['exempt'] == 'True') == (r['check'] == 'slew' and r['pin'] in exceptions) for r in rows), 'Exemption drift')
    selected = [r for r in rows if r['corner'] == 'max_ss_100C_1v60' and r['exempt'] != 'True']
    names = sorted({r['net'] for r in selected})
    data = snapshot(source('SoC/reports/m6-l2/soc-T044-H1/runtime/d42-manifest.json.gz'))
    geometry = document('SoC/reports/m6-l2/soc-T043/baseline/42-soc-repairantennaspostdrt-geometry.json')
    require(data['source_sha256'] == geometry['source_odb_sha256'] ==
            sha(source(D + '/42-soc-repairantennaspostdrt/soc_top.odb')), 'Snapshot provenance differs')
    entries, pins, endpoints, undefined = [], set(), [], []
    for name in names:
        net = data['nets'][name]
        drivers, loads, diodes = [], [], []
        for inst, pin in net['terms']:
            inst = norm(inst)
            cell = data['instances'][inst]
            record = {'pin': inst + '/' + pin, 'master': cell['master']}
            (drivers if cell['pins'][pin]['direction'] == 'OUTPUT' else
             diodes if '__diode_' in cell['master'] else loads).append(record)
            try:
                kind = 'macro_clk0' if cell['macro'] and pin == 'clk0' else 'macro' if cell['macro'] else 'cell'
                endpoints.append({'pin': inst + '/' + pin, 'kind': kind,
                                  'point_dbu': pin_edge(cell['pins'][pin]['bbox'], cell['bbox'] if cell['macro'] else None)})
            except ValueError as e:
                undefined.append({'pin': inst + '/' + pin, 'error': str(e)})
        require(len(drivers) == 1 and not net['ports'], 'Invalid root driver/ports')
        route = geometry['nets'][name]['route']
        require(route['status'] == 'DECODED', 'Unmeasured wire geometry')
        length = sum(route['wire_um_by_layer'].values())
        group = ('clock' if net['type'] == 'CLOCK' else 'macro_output' if
                 data['instances'][drivers[0]['pin'].rsplit('/', 1)[0]]['macro'] else
                 'data_long' if length > 600 else 'data_short')
        desc, leaves = descendants(data, name)
        v = {k: sorted(r['pin'] for r in selected if r['net'] == name and r['check'] == k) for k in ['slew', 'cap']}
        pins.update(v['slew'] + v['cap'])
        entries.append({'net': name, 'group': group, 'driver': drivers[0], 'functional_loads': loads,
                        'diodes': diodes, 'descendant_nets': desc, 'functional_leaves': leaves,
                        'wire_um': length, 'violations_max_ss': v})
    # Read IO geometry directly from DEF, independently of the root manifest.
    text = source(D + '/42-soc-repairantennaspostdrt/soc_top.def').read_text()
    section = re.search(r'^PINS\s+\d+\s*;(.*?)^END PINS', text, re.M | re.S)
    require(section is not None, 'No DEF PINS section')
    io_count = 0
    for statement in section[1].split(';'):
        if not re.match(r'\s*-', statement):
            continue
        net = re.search(r'\+ NET (\S+)', statement)
        if net and '+ USE SIGNAL' in statement:
            box = re.search(r'\+ LAYER \S+\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)', statement)
            placed = re.search(r'\+ (?:FIXED|PLACED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)', statement)
            require(box and placed and placed[3] == 'N', 'Unsupported IO transform')
            a, b, c, d = map(int, box.groups()); x, y = map(int, placed.groups()[:2])
            endpoints.append({'kind': 'IO', 'net': norm(net[1]), 'point_dbu': pin_edge([a+x, b+y, c+x, d+y])})
            io_count += 1
    require(io_count > 0, 'IO collector has no control case')
    groups = dict(Counter(e['group'] for e in entries))
    require(groups == GROUPS and len(pins) == 620, 'Manifest coverage differs')
    manifest = {'status': 'PASS', 'source_odb_sha256': data['source_sha256'], 'net_count': len(entries),
                'violating_pin_count': len(pins), 'groups': groups, 'nets': entries}
    original = document('SoC/reports/m6-l2/soc-T050/manifest-324.json')
    require(manifest == original, 'Rebuilt manifest differs from historical source')
    short = [e for e in entries if e['group'] == 'data_short']
    delay = [e['driver'] for e in short if e['driver']['pin'].rsplit('/', 1)[0] in ['wire1977', 'wire3585', 'hold1936']]
    logic = [e['driver'] for e in short if e['driver'] not in delay]
    require(len(logic) == 16 and len(delay) == 3, 'Whitelist split differs')
    whitelist = {'logic': logic, 'delay_preserved': delay, 'policy': 'same function/pin map; next larger legal drive; audit input cone'}
    base = 'SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/'
    def reports(directory, filename, marker=None):
        return {c: checks(source(directory + '/' + c + '/' + filename), marker) for c in CORNERS}
    d = reports('SoC/reports/m6-l2/soc-T042/attempt-d/sta', 'checks.rpt')
    cached = reports(base + '02-soc-t044h1baselinesta', 'h1-p2-checks.rpt', 'H1_P2_CHECKS_COMPLETE')
    p2 = reports(base + '15-openroad-stapostpnr', 'h1-p2-checks.rpt', 'H1_P2_CHECKS_COMPLETE')
    vd, vc, vp = [violations(v, exceptions) for v in [d, cached, p2]]
    pairs = []
    for c in CORNERS:
        for i, net in enumerate(['clknet_leaf_69_clk', 'clknet_leaf_459_clk', 'clknet_leaf_461_clk', 'clknet_3_4_0_clk', 'clknet_6_33__leaf_clk']):
            a, b = [checks(source(base + stage + '/' + c + '/h1-p2-clock-' + str(i) + '.rpt'),
                           'H1_P2_CLOCK_COMPLETE ' + net) for stage in ['02-soc-t044h1baselinesta', '15-openroad-stapostpnr']]
            pairs.append({'corner': c, 'net': net, **clock_pair(a, b)})
    locked = snapshot(source('SoC/reports/m6-l2/soc-T045/runtime/runs/soc-T045-1/04-soc-t045repair/locked.json.gz'))
    conflicts = locks(locked, document('SoC/reports/m6-l2/soc-T045/selector.json')['targets'])
    sample_conflicts = locks(data, list(SAMPLES.values()))
    replay = {'d_to_d': sorted(vd), 'd_to_p2_new': sorted(vp - vd), 'clock_pairs': pairs,
              'lock_conflicts': conflicts, 'sample_conflicts': sample_conflicts,
              'undefined': undefined, 'endpoints': endpoints, 'bank5_baseline': None,
              'bank5_status': 'CHƯA KIỂM — chờ B2'}
    # Pin every same-step and supporting view, every saved step config, all
    # library inputs, and all source helpers. No EDA or subprocess is used here.
    for config_path in sorted((root / D).glob('*/config.json')):
        source(str(config_path.relative_to(root)))
    for stage in ['29-openroad-detailedplacement', '36-openroad-repairdesignpostgrt', '39-openroad-resizertimingpostgrt',
                  '42-soc-repairantennaspostdrt', '52-openroad-rcx']:
        state = document(D + '/' + stage + '/state_out.json')
        for view in ['odb', 'def', 'nl', 'pnl', 'sdc']:
            source(state[view])
        for p in walk_paths({k: v for k, v in state.items() if k != 'metrics'}):
            source(p)
        config = document(D + '/' + stage + '/config.json')
        for p in walk_paths(config):
            if re.search(r'\.(lib|lef|tlef)(\.gz)?$', p):
                source(p)
    libs = document('SoC/reports/m6-l2/soc-T043/baseline/liberty-lef.json')
    for p, v in libs['source_manifest'].items():
        require(sha(source(p)) == v['sha256'], 'Library source changed')
    for p in ['AI/T051-DE.md', 'AI/run_t051_sangloc_all.sh', D + '/resolved.json', O + '/flow_t040.py', O + '/config-T042-d.json',
              O + '/repair_antennas_post_drt.tcl', 'SoC/reports/m6-l2/soc-T040/image-source-excerpts.txt',
              'SoC/reports/m6-l2/soc-T042/image-source-excerpts.txt', 'SoC/reports/m6-l2/soc-T042/timing-repair-image-source.txt',
              'SoC/reports/m6-l2/soc-T047/dryrun-sources.json', 'SoC/reports/m6-l2/soc-T046/source/run_one_net.py']:
        source(p)
    for p in Path(__file__).parent.glob('*t051*'):
        source(str(p.relative_to(root)))
    source(O + '/config-T051.json')
    for name, value in [('manifest-324.json', manifest), ('whitelist.json', whitelist), ('B0/replay.json', replay)]:
        write(out / name, value)
        source(R + '/' + name)
    write(out / 'input-hashes.json', sources)
    m = {'roots': len(entries), 'pins': len(pins), 'slew': sum(r['check'] == 'slew' for r in selected),
         'cap': sum(r['check'] == 'cap' for r in selected), 'exceptions_slew': len(exceptions),
         **{k + '_roots': groups[g] for k, g in [('long', 'data_long'), ('short', 'data_short'), ('macro', 'macro_output'), ('clock', 'clock')]},
         'logic_whitelist': len(logic), 'delay_preserved': len(delay), 'd_to_d_tuples': len(vd), 'd_to_d_new': len(vd-vd),
         'p2_tuples': len(vp), 'p2_new': len(vp-vd), 'p2_new_pins': len({x[2] for x in vp-vd}),
         'historical_clock_pairs': len(pairs), 'historical_clock_unknown': sum(x.get('status') == 'UNKNOWN' for x in pairs),
         'historical_clock_name_sets_missing': sum('reference_check_pins' not in x or 'measured_check_pins' not in x for x in pairs),
         'lock_conflicts_audited': len(conflicts), 'undefined_endpoints': len(undefined),
         'input_errors': 0, 'replay_errors': int(vd != vc) + len(sample_conflicts), 'unknown': len(undefined)}
    measured_sources = {n: h for n, h in sources.items() if not Path(n).is_absolute()}
    measured_sources[R+'/input-hashes.json'] = sha(out/'input-hashes.json')
    finish(root, 'B0', m, measured_sources)


def slack(path):
    text = Path(path).read_text()
    require(text.splitlines().count('T051_COMPLETE') == 1, 'Incomplete timing report')
    values = [float(x) for x in re.findall(r'^\s*([+-]?[\d.eE]+)\s+slack\s+\((?:MET|VIOLATED)\)', text, re.M)]
    require(values and all(math.isfinite(x) for x in values), 'No signed timing slack')
    return min(values)


def finish(root, phase, metrics, sources, extra=None):
    contract = read(root / R / 'gates.json')
    rules = contract['metrics'][phase]
    missing, failed = [], []
    for key, (op, bound) in rules.items():
        x = metrics.get(key)
        integer = op == 'eq' and type(bound) is int
        if type(x) not in [int, float] or not math.isfinite(x) or (integer and (type(x) is not int or x < 0)):
            metrics[key] = None
            missing.append(key)
        elif (op == 'le' and '_delta_' not in key and x < 0) or not {'eq': x == bound, 'le': x <= bound, 'ge': x >= bound}[op]:
            failed.append({'metric': key, 'actual': x, 'op': op, 'bound': bound})
    # Missing measurements remain null. "unknown" counts missing facts, never
    # the fifteen historical clock pairs (which have their own metric).
    if missing:
        metrics['unknown'] = len(missing)
    status = 'CANNOT-VERIFY' if missing else 'FAIL' if failed else 'PASS'
    names = sorted(sources)
    value = {'phase': phase, 'metrics': metrics, 'sources': sources, 'missing': missing,
             'failed': failed, 'measurement_status': 'CHƯA KIỂM' if missing else 'MEASURED', **(extra or {})}
    applicable = contract['applies'][phase]
    def metric_gate(key):
        if phase == 'B0':
            return [8]
        if key in ['unknown', 'coverage_missing', 'marker_hash_errors'] or key.endswith('_corners'):
            return [1]
        if key in ['new_v', 'grt_new_v', 'model_new_v']:
            return [2]
        if key in ['antenna', 'drt_drc', 'disconnected', 'open']:
            return [4]
        if key in ['placement_errors', 'pg_errors', 'topology_errors', 'equivalence_errors', 'waypoint_audit_errors', 'grt_overflow']:
            return [5]
        if key.startswith(('residual_upper_',)):
            return [9]
        if key.startswith(('model_', 'reproduced_', 'reduction_', 'group_error_', 'full2_')):
            return [7, 8] if key.startswith('reproduced_') else [7]
        if key in ['parent_errors', 'inherited_metrics_used', 'baseline_mutations', 'topology_spef_errors']:
            return [8]
        if key in ['corners', 'clock_edges'] or key.endswith('_ns') and not key.startswith('load_diode_'):
            return [3, 6] if phase in ['C600', 'QC', 'G40'] else [3]
        if key.startswith(('segment_', 'inserted_buffer_', 'root_count', 'stub_', 'macro_', 'load_diode_')):
            return [6]
        return [1]
    def gate_status(i):
        if i not in applicable:
            return 'CHUA-KIEM'
        if any(i in metric_gate(k) for k in missing):
            return 'CANNOT-VERIFY'
        if any(i in metric_gate(x['metric']) for x in failed):
            return 'FAIL'
        return 'PASS'
    verdict = {'phase': phase, 'status': status, 'unknown': len(missing), 'gates': {
        'H' + str(i): {'status': gate_status(i),
                       'sources': names if i in applicable else []} for i in range(1, 10)},
        'reasons': {'missing': missing, 'numeric_failures': failed}}
    write(root / R / phase / 'measure.json', value)
    write(root / R / phase / 'verdict.json', verdict)
    return value


def collect(root, phase):
    """Reduce completed raw files; never interpret a producer's PASS as a count."""
    root = Path(root).resolve()
    folder = root / R / phase
    require((folder / 'started.json').is_file() and (folder / 'finished.json').is_file(), 'Tag was not completed')
    raw = root / O / 'runs' / ('dry-T051' if phase == 'dry' else 'soc-T051-' + phase)
    metrics = {k: None for k in read(root / R / 'gates.json')['metrics'][phase]}
    sources, errors = {}, []
    def pin(p):
        p = Path(p)
        if p.is_relative_to(root):
            sources[str(p.relative_to(root))] = sha(p)
        else:
            require(p.resolve().is_relative_to((Path.home()/'m6-pdk').resolve()), 'Evidence outside repo/PDK')
            expected = read(root/R/'input-hashes.json')
            matches = [h for n, h in expected.items() if resolve(root, n).resolve() == p.resolve()]
            require(matches and all(h == sha(p) for h in matches), 'External source not pinned')
        return p
    def attempt(fn):
        try:
            fn()
        except (ValueError, OSError, KeyError, TypeError) as e:
            errors.append(str(e))
    def audit():
        doc = read(pin(raw / 'observations.json'))
        require(doc['phase'] == phase and doc['complete'] == 'T051_COMPLETE', 'Wrong/incomplete observation context')
        for category, rows in doc['comparisons'].items():
            require(rows and all(set(x) >= {'subject', 'expected', 'observed'} for x in rows), 'Empty/invalid audit')
            if category in metrics:
                metrics[category] = sum(x['expected'] != x['observed'] for x in rows)
        for name, path in doc['source_hashes'].items():
            require(sha(pin(resolve(root, name, phase))) == path, 'Raw report source hash differs')
        if phase == 'dry':
            ids = doc['flow_ids']
            metrics['hook_occurrences'] = ids.count('SoC.InsertChannelWaypoints')
            metrics['post_drt_antenna_occurrences'] = ids.count('SoC.RepairAntennasPostDRT')
    attempt(audit)
    def report_integrity():
        worker_files = list(raw.rglob('sta/*/worker.json'))
        require(worker_files, 'No completed STA workers')
        marker_errors, coverage_missing, annotation_errors = [], [], []
        for worker in worker_files:
            doc = read(pin(worker)); directory = worker.parent
            require(doc['complete'] == 'T051_COMPLETE', 'STA completion marker missing')
            coverage = pin(directory/'coverage.rpt').read_text()
            require(coverage.splitlines().count('T051_COMPLETE') == 1, 'Setup coverage completion marker missing/repeated')
            # check_setup is silent only when all requested checks are clean.
            # Warnings (including unconstrained endpoints) must never imply 0.
            diagnostics = coverage.replace('T051_COMPLETE', '').strip()
            require(not diagnostics or re.search(r'(?m)^(?:Warning|Error):', diagnostics),
                    'Unrecognized setup coverage report')
            coverage_missing.append(bool(diagnostics))
            for name in ['min', 'max', 'checks', 'resetn-min', 'bank5_launch-min', 'bank5_launch-max',
                         'bank5_capture-min', 'bank5_capture-max', 'macro-min', 'macro-max', 'resetn-max']:
                path = pin(directory/(name+'.rpt'))
                text = path.read_text()
                marker_errors.append(text.splitlines().count('T051_COMPLETE') != 1)
                # No path is not slack zero. Until netlist/SDC absence is proved
                # explicitly, missing targeted paths are unknown coverage.
                if name not in ['checks']:
                    coverage_missing.append(not re.search(r'^\s*Startpoint:', text, re.M))
            table = list(csv.DictReader(pin(directory/'leaves.tsv').open(), delimiter='\t'))
            universe = set(doc['clock_sink_universe'])
            require(universe and len(universe) == len(doc['clock_sink_universe']), 'Clock sink universe malformed')
            for edge in ['rise', 'fall']:
                pins = [x['pin'] for x in table if x['edge'] == edge]
                coverage_missing.append(set(pins) != universe or len(pins) != len(set(pins)))
            bank5 = 'g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0'
            coverage_missing.append(bank5 not in universe)
            annotation = pin(directory/'annotation.rpt').read_text()
            # OpenSTA's annotation report must explicitly enumerate the zero
            # unannotated count; absence of that evidence cannot imply zero.
            matches = re.findall(r'(?im)^Found (\d+) (?:partially )?unannotated drivers\.', annotation)
            require(len(matches) == 2, 'No complete annotation coverage counts')
            table = read(pin(directory/'annotation-context.json'))
            unannotated = set(norm(x) for x in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', annotation))
            require(len(unannotated) == sum(int(x) for x in matches), 'Unparsed annotation driver names')
            require(set(table['exempt']) <= unannotated, 'Annotation context contains unreported drivers')
            for name, reason in table['exempt'].items():
                require(reason in ['constant-driver', 'unconnected-dummy-output'], 'Invalid annotation exemption')
            annotation_errors.append(len(unannotated - set(table['exempt'])))
        metrics['marker_hash_errors'] = sum(marker_errors)
        metrics['coverage_missing'] = sum(coverage_missing)
        if 'guide_annotation_errors' in metrics:
            metrics['guide_annotation_errors'] = sum(annotation_errors)
    if phase != 'dry':
        attempt(report_integrity)
    def native_metrics():
        def native(slug, key):
            paths = list(raw.glob('*-'+slug+'/or_metrics_out.json'))
            require(len(paths) == 1, 'No unique fresh native report: '+slug)
            # OpenROAD writes an ordered metric journal with repeated keys.
            # Read its final event, not an inherited state_out metric.
            pairs = json.loads(pin(paths[0]).read_text(), object_pairs_hook=list)
            values = [v for k, v in pairs if k == key]
            require(values, 'Missing fresh native metric: '+key)
            return finite(values[-1])
        if phase not in ['dry', 'BASE']:
            paths = list(raw.glob('*-openroad-resizertimingpostgrt/openroad-resizertimingpostgrt.log'))
            require(len(paths) == 1, 'No fresh post-GRT log')
            text = pin(paths[0]).read_text()
            tables = text.split('[INFO GRT-0096] Final congestion report:')[1:]
            require(tables, 'No final GRT congestion table')
            values = []
            for table in tables:
                match = re.search(r'^Total\s+\d+\s+\d+\s+[\d.]+%\s+(\d+)\s*/\s*(\d+)\s*/\s*(\d+)', table, re.M)
                require(match, 'Incomplete GRT congestion table')
                values.append(int(match[3]))
            metrics['grt_overflow'] = max(values)
        if phase in SAMPLES:
            for key, slug, source in [('antenna', 'openroad-checkantennas-1', 'antenna__violating__nets'),
                    ('drt_drc', 'soc-repairantennaspostdrt', 'route__drc_errors'),
                    ('disconnected', 'odb-reportdisconnectedpins', 'design__disconnected_pin__count'),
                    ('open', 'odb-reportdisconnectedpins', 'design__critical_disconnected_pin__count')]:
                try:
                    value = native(slug, source)
                    require(value.is_integer() and value >= 0, 'Invalid measured native count')
                    metrics[key] = int(value)
                except (ValueError, OSError, KeyError, TypeError) as e:
                    errors.append(key+': '+str(e))
    if phase not in ['dry', 'BASE']:
        attempt(native_metrics)
    expected = [rc + '_' + p for rc in (['nom'] if phase in ['C600', 'G40'] else ['min', 'nom', 'max']) for p in PVT]
    if phase not in ['dry', 'BASE']:
        def timing():
            setup, hold, leaves = {}, {}, {}
            for c in expected:
                for mode, result in [('max', setup), ('min', hold)]:
                    try:
                        result[c] = slack(pin(raw / 'sta' / c / (mode+'.rpt')))
                    except (ValueError, OSError, KeyError, TypeError) as e:
                        errors.append(c+'/'+mode+': '+str(e))
                try:
                    table = list(csv.DictReader(pin(raw / 'sta' / c / 'leaves.tsv').open(), delimiter='\t'))
                    require(table, 'No clock leaves')
                    leaves[c] = table
                except (ValueError, OSError, KeyError, TypeError) as e:
                    errors.append(c+'/leaves: '+str(e))
            metrics['corners'] = len(set(setup) & set(hold) & set(leaves))
            if setup:
                # A measured failing path remains a failure even if another
                # corner is absent. Complete-corner count still blocks PASS.
                metrics['setup_min_ns'] = min(setup.values())
            if hold:
                metrics['hold_min_ns'] = min(hold.values())
            metrics['clock_edges'] = len(set(x['edge'] for v in leaves.values() for x in v))
            if phase in ['C600', 'G40']:
                metrics.update(tt_setup_ns=setup.get('nom_'+PVT[0]), tt_hold_ns=hold.get('nom_'+PVT[0]), ff_hold_ns=hold.get('nom_'+PVT[2]))
                try:
                    metrics['ss_resetn_hold_ns'] = slack(pin(raw / 'sta' / ('nom_'+PVT[1]) / 'resetn-min.rpt'))
                except (ValueError, OSError) as e:
                    errors.append(str(e))
            base = read(pin(root / R / 'BASE' / 'clock-leaves.json'))
            latency, skew = [], []
            ss_max, tt_rise = [], []
            for c, table in leaves.items():
                for edge in ['rise', 'fall']:
                    current = {x['pin']: finite(float(x['latency_ns'])) for x in table if x['edge'] == edge}
                    old = base['d39' if phase in ['C600', 'G40'] else 'd42'][c][edge]
                    require(current and set(current) == set(old), 'Clock sink coverage changed')
                    latency.append(max(current.values()) - max(old.values()))
                    skew.append((max(current.values()) - min(current.values())) - (max(old.values()) - min(old.values())))
                    if '_ss_' in c:
                        ss_max.append(max(current.values()))
                    if c == 'nom_' + PVT[0] and edge == 'rise':
                        tt_rise.append(max(current.values()))
            require(latency and skew and ss_max, 'Incomplete clock corner coverage')
            metrics.update(latency_delta_max_ns=max(latency), skew_delta_max_ns=max(skew), ss_leaf_latency_max_ns=max(ss_max))
            if tt_rise:
                metrics['tt_rise_latency_ns'] = max(tt_rise)
        attempt(timing)
        def electrical():
            exceptions = set(read(pin(root / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json')))
            require(len(exceptions) == 208, 'Exception list differs')
            cur = {c: checks(pin(raw / 'sta' / c / 'checks.rpt'), 'T051_COMPLETE') for c in expected}
            base_raw = root / O / 'runs/soc-T051-BASE'
            old = {c: checks(pin(base_raw / ('d39' if phase == 'G40' else 'd42') / 'sta' / c / 'checks.rpt'), 'T051_COMPLETE') for c in expected}
            metrics['grt_new_v' if phase == 'G40' else 'new_v'] = len(violations(cur, exceptions) - violations(old, exceptions))
        if phase in ['QS', 'QU', 'QC', 'G40']:
            attempt(electrical)
        if phase in SAMPLES:
            def segments():
                doc = read(pin(raw / 'segments.json'))
                rows = doc['segments']
                require(rows and all(x['loads'] for x in rows), 'Empty segment coverage')
                require(set(doc['roots']) == {SAMPLES[phase]}, 'Wrong sample root')
                metrics.update(root_count=len(doc['roots']), inserted_buffer_count=len(doc['inserted_buffers']),
                               segment_coverage_missing=len(set(doc['required_nets']) - {x['net'] for x in rows}),
                               segment_cap_max_pf=max(finite(x['wire_pf']) + sum(finite(v) for v in x['pin_diode_pf']) for x in rows if not x['macro_stub']),
                               segment_cap_limit_ratio_max=max((finite(x['wire_pf']) + sum(finite(v) for v in x['pin_diode_pf'])) /
                                       min(0.2, finite(x['liberty_limit_pf'])) for x in rows if not x['macro_stub']),
                               load_diode_slew_ss_max_ns=max(finite(v) for x in rows for v in x['slew_ss_ns']),
                               segment_length_max_um=max(finite(x['wire_um']) for x in rows))
                if phase == 'QS':
                    stub = [x for x in rows if x['macro_stub']]
                    require(len(stub) == 1, 'Missing unique macro stub')
                    metrics.update(stub_um=finite(stub[0]['wire_um']), macro_cap_pf=finite(stub[0]['wire_pf']) +
                                   sum(finite(v) for v in stub[0]['pin_diode_pf']), macro_limit_pf=finite(stub[0]['liberty_limit_pf']))
            attempt(segments)
    if phase == 'BASE':
        def baseline():
            clock = {}
            for stage, corners in [('d36', ['nom_' + p for p in PVT]), ('d39', ['nom_' + p for p in PVT]), ('d42', CORNERS)]:
                clock[stage] = {}
                for c in corners:
                    for mode in ['min', 'max']:
                        slack(pin(raw / stage / 'sta' / c / (mode + '.rpt')))
                    table = list(csv.DictReader(pin(raw / stage / 'sta' / c / 'leaves.tsv').open(), delimiter='\t'))
                    clock[stage][c] = {edge: {x['pin']: finite(float(x['latency_ns'])) for x in table if x['edge'] == edge} for edge in ['rise', 'fall']}
                    require(all(clock[stage][c].values()), 'Missing clock edge')
                metrics[stage + ('_rcx_corners' if stage == 'd42' else '_grt_corners')] = len(clock[stage])
            write(folder / 'clock-leaves.json', clock)
            pin(folder / 'clock-leaves.json')
            metrics['clock_edges'] = 2
        attempt(baseline)
    extra = {'parent_hashes': read(pin(folder / 'started.json'))['parent_hashes'], 'errors': errors}
    lifecycle = read(pin(folder / 'finished.json'))
    if not (type(lifecycle.get('exit')) is int and lifecycle['exit'] == 0 and
            all(lifecycle.get(k) is False for k in ['timed_out', 'oom_killed', 'kernel_oom', 'c5_stopped']) and
            lifecycle.get('container_stopped') is True and lifecycle.get('reason') is None and
            type(lifecycle.get('peak_rss_mb')) in [int, float] and lifecycle['peak_rss_mb'] > 0):
        errors.append('CHƯA KIỂM — lifecycle/exit/OOM/RSS incomplete or failed')
    if phase == 'C600':
        def checkpoint():
            configs = [p for p in raw.glob('*-openroad-repairdesignpostgrt/config.json')
                       if read(p)['meta']['step'] == 'OpenROAD.RepairDesignPostGRT']
            require(len(configs) == 1, 'No unique producing RepairDesignPostGRT')
            p = configs[0].parent / 'state_out.json'
            state = read(pin(p)); pin(configs[0])
            for fmt in ['odb', 'def', 'nl', 'pnl', 'sdc']:
                view = resolve(root, state[fmt], phase)
                require(view.parent == p.parent, 'Checkpoint view from another step')
                pin(view)
            cts = list(raw.glob('*-openroad-cts/config.json'))
            require(len(cts) == 1 and read(pin(cts[0]))['CTS_CLK_MAX_WIRE_LENGTH'] == 600, 'CTS600 config missing')
            from insert_t051 import map_def_sinks
            mapping = map_def_sinks(resolve(root, state['def'], phase), read(root / R / 'manifest-324.json'))
            extra['checkpoint36'] = str(p.relative_to(root))
            mapping.update(checkpoint36=extra['checkpoint36'], mapping_algorithm=read(root / R / 'plan.json')['mapping_algorithm'])
            write(folder / 'sink-map.json', mapping)
            extra['sink_map'] = str(pin(folder / 'sink-map.json').relative_to(root))
        attempt(checkpoint)
    if phase == 'G40':
        attempt(lambda: model(root, raw, metrics, sources))
    if not errors and all(v is not None for k, v in metrics.items() if k != 'unknown'):
        metrics['unknown'] = 0
    return finish(root, phase, metrics, sources, extra)


def model(root, raw, metrics, sources):
    """Use only class-matched paired samples; an unbounded class stays unknown.

    Classes include root group, master, fanout, branch count and layer signature.
    A class with fewer than two distinct roots cannot bound prediction error.
    This intentionally prevents three single-root samples from certifying all324.
    """
    manifest = read(root / R / 'manifest-324.json')
    path = root/R/'model-input.json'
    if not path.exists():
        # Class coverage is built from the registered roots and actual sample
        # evidence. Do not invent paired errors for unrepresented classes.
        hooks = list(raw.glob('*-soc-insertchannelwaypoints/insertion.json'))
        require(len(hooks) == 1, 'Missing G40 topology evidence')
        insertion = read(hooks[0])
        observed = {r['anchor']: r for r in insertion['mapping']}
        calibration = []
        for phase in ['QS', 'QU', 'QC']:
            p = root/R/phase/'measure.json'
            measured = read(p)
            require(measured['phase'] == phase, 'Wrong calibration phase')
            sources[str(p.relative_to(root))] = sha(p)
            # A single root per sample has no independent class error bound.
            # Its existence is recorded; it cannot fill absent paired rows.
            calibration.append({'phase': phase, 'anchor': SAMPLES[phase], 'paired_error_bound': None})
        write(path, {'roots': [{'anchor': r['net'], 'class': [r['group'], r['driver']['master'],
                         len(r['functional_leaves']), len(observed[r['net']]['mapped_nets']), 'layer-coverage-unbounded'],
                         'coverage_complete': False, 'slew_ns': None, 'cap': None, 'full2_action': None,
                         'descendants': r['descendant_nets'], 'mapped_sinks': observed[r['net']]['sinks']}
                        for r in manifest['nets']], 'calibration': [], 'available_samples': calibration,
                     'collateral_complete': False, 'collateral_slew': None, 'collateral_cap': None,
                     'new_v': None, 'timing_clock_failures': None,
                     'reproduced_slew': sorted({p for r in manifest['nets'] for p in r['violations_max_ss']['slew']}),
                     'reproduced_cap': sorted({p for r in manifest['nets'] for p in r['violations_max_ss']['cap']}),
                     'measurement_status': 'CHƯA KIỂM — không có cận sai số độc lập theo lớp'})
        sources[str(hooks[0].relative_to(root))] = sha(hooks[0])
        sources[R+'/manifest-324.json'] = sha(root/R/'manifest-324.json')
    data = read(path)
    required = {x['net'] for x in manifest['nets']}
    rows = data['roots']
    require({x['anchor'] for x in rows} == required and len(rows) == len(required), 'Model root coverage differs')
    results = []
    for row in rows:
        pairs = [p for p in data['calibration'] if p['class'] == row['class']]
        if len({p['anchor'] for p in pairs}) < 2 or not row['coverage_complete']:
            results.append({'anchor': row['anchor'], 'upper_slew': None, 'upper_cap': None, 'status': 'CHƯA KIỂM'})
            continue
        bounds = {k: max(abs(finite(p['rcx_' + k]) - finite(p['grt_' + k])) for p in pairs) for k in ['slew', 'cap']}
        results.append({'anchor': row['anchor'], 'upper_slew': sum(finite(v) + bounds['slew'] > 0.75 for v in row['slew_ns']),
                        'upper_cap': sum(finite(v['actual_pf']) + bounds['cap'] > finite(v['limit_pf']) for v in row['cap']), 'bounds': bounds})
    unknown = sum(x['upper_slew'] is None or x['upper_cap'] is None for x in results)
    doc = {'roots': results, 'unknown': unknown, 'residual_upper_slew': None, 'residual_upper_cap': None,
           'measurement_status': 'CHƯA KIỂM' if unknown else 'MEASURED'}
    group_by_root = {r['net']: r['group'] for r in manifest['nets']}
    doc['groups'] = {}
    for group in GROUPS:
        selected = [x for x in results if group_by_root[x['anchor']] == group]
        missing = sum(x['upper_slew'] is None or x['upper_cap'] is None for x in selected)
        doc['groups'][group] = {'roots': len(selected), 'unknown': missing,
            'upper_slew': None if missing else sum(x['upper_slew'] for x in selected),
            'upper_cap': None if missing else sum(x['upper_cap'] for x in selected)}
    doc.update(collateral_slew=data['collateral_slew'], collateral_cap=data['collateral_cap'],
               new_v=data['new_v'], timing_clock_failures=data['timing_clock_failures'],
               full2_plan={r['anchor']: r.get('full2_action') for r in rows})
    metrics.update(model_roots=len(results), model_unknown=unknown,
                   model_coverage_missing=len(required - {x['anchor'] for x in rows})+sum(not x['coverage_complete'] for x in rows),
                   group_error_bounds_missing=unknown)
    if not unknown and data['collateral_complete']:
        for kind, baseline in [('slew', 351), ('cap', 284)]:
            upper = sum(x['upper_' + kind] for x in results) + len(data['collateral_' + kind])
            metrics['residual_upper_' + kind] = doc['residual_upper_' + kind] = upper
            metrics['reduction_' + kind] = baseline - upper
    metrics['model_new_v'] = None if data['new_v'] is None else len(data['new_v'])
    metrics['model_timing_clock_errors'] = None if data['timing_clock_failures'] is None else len(data['timing_clock_failures'])
    metrics['full2_plan_missing'] = sum(not r.get('full2_action') for r in rows)
    for kind in ['slew', 'cap']:
        metrics['reproduced_' + kind] = len(set(data['reproduced_' + kind]))
    path = root / R / 'model-324.json'
    write(path, doc)
    for p in [path, root/R/'model-input.json']:
        sources[str(p.relative_to(root))] = sha(p)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument('--phase', required=True, choices=['B0', 'dry', 'BASE', 'C600', 'QS', 'QU', 'QC', 'G40'])
    args = parser.parse_args()
    if args.phase == 'B0':
        b0(args.root)
    else:
        collect(args.root, args.phase)


if __name__ == '__main__':
    main()
