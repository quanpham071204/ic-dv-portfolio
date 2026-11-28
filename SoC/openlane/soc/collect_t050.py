"""Read-only T050 baseline checks and reusable electrical/endpoint collectors."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
import fcntl
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path('/home/quanpham071204/soc-teleport')
SOC = ROOT / 'SoC'
REPORTS = SOC / 'reports/m6-l2'
OUT = REPORTS / 'soc-T050'
PARENT = SOC / 'openlane/soc/runs/soc-25mhz-T042-d'
STAGE = PARENT / '42-soc-repairantennaspostdrt'
IMAGE = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
HASHES = {
    STAGE / 'soc_top.odb': '0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4',
    STAGE / 'soc_top.def': 'c372c7e32d340c33a961c6b302c73cf09b0652ed7cce310cb68a2095ed4ff08f',
    PARENT / '52-openroad-rcx/max/soc_top.max.spef': '475caa1e21545c56887b5d6b21ad0136fe6783831da027915531d174e5571b55',
    REPORTS / 'soc-T042/attempt-d/violations.csv': '4f1771ef6a7d55c0ef24a575ee8399d00ea0f9655c3702052ecc859046f4675e',
}
CORNERS = sorted(f'{rc}_{pvt}' for rc in ('min', 'nom', 'max')
                 for pvt in ('ss_100C_1v60', 'tt_025C_1v80', 'ff_n40C_1v95'))
SAMPLES = ('g_tensor_sram.u_tensor_ram.dout[7][7]', '_16400_', 'net6044')
CLOCKS = ('clknet_leaf_69_clk', 'clknet_leaf_459_clk', 'clknet_leaf_461_clk',
          'clknet_3_4_0_clk', 'clknet_6_33__leaf_clk')
ROW = re.compile(r'^(\S+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+\((MET|VIOLATED)\)$')


def utc():
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def dump(name, data):
    path = OUT / name
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    temp.replace(path)


def norm(name):
    return name.replace('\\', '')


def snapshot(path):
    with gzip.open(path, 'rt') as stream:
        data = json.load(stream)
    for key in ('instances', 'nets'):
        old = data[key]
        data[key] = {norm(k): v for k, v in old.items()}
        assert len(old) == len(data[key]), 'Normalized names must be unique'
    return data


def run_readonly(args):
    result = subprocess.run(args, text=True, capture_output=True, timeout=30)
    return {'argv': args, 'exit': result.returncode,
            'stdout': result.stdout, 'stderr': result.stderr}


def parse_checks(path, marker=None):
    """Use this same strict parser for all future QS/QU/QC electrical gates."""
    text = Path(path).read_text()
    if marker is not None and text.splitlines().count(marker) != 1:
        raise ValueError(f'Missing or repeated completion marker: {path}')
    section = None
    sections = Counter()
    rows = {}
    for line in text.splitlines():
        if line in ('max slew', 'max capacitance'):
            section = 'slew' if line == 'max slew' else 'cap'
            sections[section] += 1
        elif line.startswith(('max fanout', 'H1_P2_', 'T050_')):
            section = None
        match = ROW.fullmatch(line.strip()) if section else None
        if match:
            pin, limit, actual, slack, status = match.groups()
            limit, actual, slack = map(Decimal, (limit, actual, slack))
            if not all(n.is_finite() for n in (limit, actual, slack)):
                raise ValueError(f'Nonfinite row: {path}: {line}')
            if limit <= 0 or actual < 0 or ((actual > limit) != (status == 'VIOLATED')):
                raise ValueError(f'Invalid row: {path}: {line}')
            key = (section, norm(pin))
            if key in rows:
                raise ValueError(f'Duplicate check: {path}: {key}')
            rows[key] = {'limit': str(limit), 'actual': str(actual),
                         'violated': status == 'VIOLATED'}
        elif section and '(VIOLATED)' in line:
            raise ValueError(f'Unparsed electrical row: {path}: {line}')
    if sections != {'slew': 1, 'cap': 1} or not rows:
        raise ValueError(f'Incomplete electrical sections: {path}')
    return rows


def compare_electrical(reference, measured, exceptions):
    if set(reference) != set(CORNERS) or set(measured) != set(CORNERS) or len(exceptions) != 208:
        raise ValueError('Exactly nine corners and 208 slew exceptions required')
    def violations(reports):
        return {(corner, check, pin) for corner, rows in reports.items()
                for (check, pin), row in rows.items() if row['violated']
                and not (check == 'slew' and pin in exceptions)}
    old, new = violations(reference), violations(measured)
    return {'reference_count': len(old), 'measured_count': len(new),
            'new_count': len(new - old), 'new_pin_count': len({x[2] for x in new - old}),
            'removed_count': len(old - new), 'retained_count': len(old & new),
            'new_tuples': sorted(new - old)}


def compare_clock(reference, measured):
    """Different or empty coverage is UNKNOWN, never a fabricated zero."""
    a, b = set(reference), set(measured)
    if not a or a != b:
        return {'status': 'UNKNOWN', 'reference_check_pins': sorted(a),
                'measured_check_pins': sorted(b), 'reference_only': sorted(a - b),
                'measured_only': sorted(b - a), 'regression_count': None,
                'measurement_status': 'CHƯA KIỂM'}
    return {'status': 'PASS' if all(Decimal(measured[k]['actual']) <= Decimal(reference[k]['actual'])
                                   and measured[k]['limit'] == reference[k]['limit'] for k in a) else 'FAIL',
            'reference_check_pins': sorted(a), 'measured_check_pins': sorted(b),
            'regression_count': sum(Decimal(measured[k]['actual']) > Decimal(reference[k]['actual'])
                                    or measured[k]['limit'] != reference[k]['limit'] for k in a)}


def lock_conflicts(data, names):
    result = []
    for name in sorted(names):
        net = data['nets'][name]
        drivers, loads = [], []
        for inst, pin in net['terms']:
            inst = norm(inst)
            cell = data['instances'][inst]
            direction = cell['pins'][pin]['direction']
            if cell['dont_touch']:
                (drivers if direction == 'OUTPUT' else loads).append(inst + '/' + pin)
        result.extend({'net': name, 'driver': driver, 'load': load}
                      for driver in drivers for load in loads)
    return result


def endpoint(box, macro_box=None):
    """Use the actual pin/outline intersection for macro endpoints (L66)."""
    x0, y0, x1, y1 = box
    if x0 > x1 or y0 > y1:
        raise ValueError('Invalid pin rectangle')
    if macro_box is None:
        return [(x0 + x1) / 2, (y0 + y1) / 2]
    a, b, c, d = macro_box
    candidates = []
    for x in (a, c):
        if x0 <= x <= x1 and max(y0, b) <= min(y1, d):
            candidates.append([x, (max(y0, b) + min(y1, d)) / 2])
    for y in (b, d):
        if y0 <= y <= y1 and max(x0, a) <= min(x1, c):
            candidates.append([(max(x0, a) + min(x1, c)) / 2, y])
    if len(candidates) != 1:
        raise ValueError('Macro pin does not have a unique outline intersection')
    return candidates[0]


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
            if re.search(r'__(?:clkbuf|buf|dlymetal\w*)_\d+$', cell['master']):
                outputs = [norm(p['net']) for p in cell['pins'].values()
                           if p['direction'] == 'OUTPUT' and p['net']]
                if not outputs:
                    # CTS dummy loads intentionally leave their output open.
                    leaves.add(inst + '/' + pin)
                    continue
                if len(outputs) != 1:
                    raise ValueError(f'Buffer output coverage: {inst}')
                todo.extend(outputs)
            else:
                leaves.add(inst + '/' + pin)
    return sorted(seen - {root}), sorted(leaves)


def quota():
    paths = sorted(Path('/home/quanpham071204/.codex-a/sessions').rglob('*.jsonl'),
                   key=lambda p: p.stat().st_mtime, reverse=True)[:5]
    for path in paths:
        last = None
        for line in path.open():
            item = json.loads(line)
            payload = item.get('payload', {})
            if item.get('type') == 'event_msg' and payload.get('type') == 'token_count' and payload.get('rate_limits'):
                limits = payload['rate_limits']
                secondary = limits.get('secondary')
                if secondary and secondary.get('window_minutes') == 10080:
                    last = {'utc': item['timestamp'], 'weekly_remaining_percent': 100 - secondary['used_percent'],
                            'source': 'codexA official session token_count.rate_limits; no new agent call',
                            'status_command': None, 'status_command_status': 'CHƯA KIỂM'}
        if last:
            return last
    return {'weekly_remaining_percent': None, 'measurement_status': 'CHƯA KIỂM'}


def b0(resume_offline=False):
    import csv
    OUT.mkdir(exist_ok=True)
    if (OUT / 'preflight-b0.json').exists():
        if not resume_offline or any(OUT.rglob('started.json')):
            raise SystemExit('Existing evidence requires explicit offline-only resumption; no started tags allowed')
        previous = json.loads((OUT / 'preflight-b0.json').read_text())
        history_path = OUT / 'offline-harness-errors.json'
        history = json.loads(history_path.read_text()) if history_path.exists() else []
        history.append({'utc': utc(), 'previous_preflight_sha256': sha(OUT / 'preflight-b0.json'),
                        'previous_reasons': previous['reasons'],
                        'fix': 'Treat unconnected CTS dummy-buffer outputs as functional leaves; do not traverse them.',
                        'container_runs': 0, 'scope': 'B0 offline harness only; section 4 permits repair'})
        dump('offline-harness-errors.json', history)
    pre = {'utc': utc(), 'status': 'CANNOT-VERIFY', 'hashes': {}, 'checks': {},
           'quota': quota(), 'runner_sha256': sha(ROOT / 'AI/run_t050_sangloc_all.sh')}
    gate = {'status': 'CANNOT-VERIFY', 'dryrun': None, 'hashes_ok': False,
            'replay': {}, 'reasons': [], 'checks': pre['checks']}
    dump('dryrun-t050.json', {'status': 'CANNOT-VERIFY', 'tag': 'dry-T050', 'attempted': False,
                            'exit': None, 'measurement_status': 'CHƯA KIỂM',
                            'reasons': ['B0 chưa hoàn tất; chưa chạy container.']})
    try:
        for path, expected in HASHES.items():
            actual = sha(path) if path.is_file() else None
            pre['hashes'][str(path)] = {'expected': expected, 'actual': actual, 'matches': actual == expected}
        gate['hashes_ok'] = all(x['matches'] for x in pre['hashes'].values())
        if not gate['hashes_ok']:
            raise ValueError('B0.1: thiếu hoặc lệch hash đầu vào')
        for key, command in (
                ('docker_ps', ['docker', 'ps', '--no-trunc', '--format', '{{json .}}']),
                ('docker_all', ['docker', 'ps', '-a', '--no-trunc', '--format', '{{json .}}']),
                ('image', ['docker', 'image', 'inspect', IMAGE]),
                ('free_g', ['free', '-g'])):
            pre[key] = run_readonly(command)
            if pre[key]['exit']:
                raise ValueError(f'B0.1: {key} command failed')
        lockpath = Path('/home/quanpham071204/.openlane.lock')
        with lockpath.open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            pre['lock_free'] = True
        pre['tags'] = {}
        for tag, subdir in [('dry-T050', 'dry'), ('soc-T050-QS', 'QS'), ('soc-T050-QU', 'QU'), ('soc-T050-QC', 'QC')]:
            pre['tags'][tag] = {'run_exists': (SOC / 'openlane/soc/runs' / tag).exists(),
                                'report_exists': (OUT / subdir).exists(),
                                'container_exists': tag in pre['docker_all']['stdout']}
        if pre['docker_ps']['stdout'].strip() or any(any(v.values()) for v in pre['tags'].values()):
            raise ValueError('B0.1: container đang chạy hoặc tag đã tồn tại')
        digest = IMAGE.split('@')[1]
        image = json.loads(pre['image']['stdout'])[0]
        if not any(x.endswith('@' + digest) for x in image.get('RepoDigests', [])):
            raise ValueError('B0.1: image digest mismatch')
        pre['image_id'] = image['Id']
        pre['checks']['B0.1'] = {'status': 'PASS'}

        exceptions = set(json.loads((REPORTS / 'soc-T043/baseline/exceptions.json').read_text()))
        rows = list(csv.DictReader((REPORTS / 'soc-T042/attempt-d/violations.csv').open()))
        assert len(exceptions) == 208
        for row in rows:
            assert (row['exempt'] == 'True') == (row['check'] == 'slew' and row['pin'] in exceptions)
        selected = [r for r in rows if r['corner'] == 'max_ss_100C_1v60' and r['exempt'] != 'True']
        slew = {r['net'] for r in selected if r['check'] == 'slew'}
        cap = {r['net'] for r in selected if r['check'] == 'cap'}
        counts = Counter(r['check'] for r in selected)
        sample_counts = {n: {k: sum(r['net'] == n and r['check'] == k for r in selected)
                             for k in ('slew', 'cap')} for n in SAMPLES}
        assert (counts['slew'], counts['cap'], len(slew | cap), len(slew & cap)) == (351, 284, 324, 68)
        assert list(sample_counts.values()) == [{'slew': 0, 'cap': 1}, {'slew': 13, 'cap': 1}, {'slew': 1, 'cap': 1}]
        pre['checks']['B0.2'] = {'status': 'PASS', 'counts': dict(counts), 'union_nets': len(slew | cap),
                                'intersection_nets': len(slew & cap), 'samples': sample_counts}

        raw = REPORTS / 'soc-T044-H1/runtime/runs/soc-T044-H1-2'
        base, final = raw / '02-soc-t044h1baselinesta', raw / '15-openroad-stapostpnr'
        original = REPORTS / 'soc-T042/attempt-d/sta'
        report_hashes = {}
        def reports(directory, filename, marker=None):
            result = {}
            for corner in CORNERS:
                path = directory / corner / filename
                report_hashes[str(path)] = sha(path)
                result[corner] = parse_checks(path, marker)
            return result
        d = reports(original, 'checks.rpt')
        cached = reports(base, 'h1-p2-checks.rpt', 'H1_P2_CHECKS_COMPLETE')
        p2 = reports(final, 'h1-p2-checks.rpt', 'H1_P2_CHECKS_COMPLETE')
        self_result = compare_electrical(d, d, exceptions)
        equivalence = compare_electrical(d, cached, exceptions)
        result = compare_electrical(d, p2, exceptions)
        clock_pairs = []
        for corner in CORNERS:
            for index, net in enumerate(CLOCKS):
                pair = []
                for stage in (base, final):
                    path = stage / corner / f'h1-p2-clock-{index}.rpt'
                    report_hashes[str(path)] = sha(path)
                    pair.append(parse_checks(path, 'H1_P2_CLOCK_COMPLETE ' + net))
                clock_pairs.append({'corner': corner, 'net': net, **compare_clock(*pair)})
        unknown = sum(x['status'] == 'UNKNOWN' for x in clock_pairs)
        assert (self_result['measured_count'], self_result['new_count']) == (2664, 0)
        assert equivalence['new_count'] == equivalence['removed_count'] == 0
        assert (result['measured_count'], result['new_count'], result['new_pin_count'], unknown) == (2563, 357, 99, 15)
        gate['replay'] = {'status': 'PASS', 'd_to_d': self_result, 'd_to_cached_d': equivalence,
                          'd_to_p2': result, 'clock_pairs': clock_pairs, 'clock_unknown_pairs': unknown,
                          'clock_pair_count': len(clock_pairs), 'input_hashes': report_hashes}
        pre['checks']['B0.3'] = {'status': 'PASS', 'report_count': 27, 'clock_reports': 90}

        data = snapshot(REPORTS / 'soc-T044-H1/runtime/d42-manifest.json.gz')
        assert data['source_sha256'] == HASHES[STAGE / 'soc_top.odb']
        locked = snapshot(REPORTS / 'soc-T045/runtime/runs/soc-T045-1/04-soc-t045repair/locked.json.gz')
        selector = json.loads((REPORTS / 'soc-T045/selector.json').read_text())
        conflicts = lock_conflicts(locked, selector['targets'])
        clean = lock_conflicts(data, SAMPLES)
        assert len(conflicts) == 46 and not clean
        pre['checks']['B0.4'] = {'status': 'PASS', 'historical_conflicts': conflicts,
                                'sample_conflicts': clean, 'policy': 'No simultaneous locked driver/load'}

        # Build the offline manifest before evaluating missing timing coverage.
        geometry = json.loads((REPORTS / 'soc-T043/baseline/42-soc-repairantennaspostdrt-geometry.json').read_text())
        assert geometry['source_odb_sha256'] == data['source_sha256']
        entries, pin_names = [], set()
        for name in sorted(slew | cap):
            net = data['nets'][name]
            drivers, loads, diodes = [], [], []
            for inst, pin in net['terms']:
                inst = norm(inst)
                cell = data['instances'][inst]
                record = {'pin': inst + '/' + pin, 'master': cell['master']}
                if cell['pins'][pin]['direction'] == 'OUTPUT':
                    drivers.append(record)
                elif '__diode_' in cell['master']:
                    diodes.append(record)
                else:
                    loads.append(record)
            assert len(drivers) == 1 and not net['ports']
            route = geometry['nets'][name]['route']
            assert route['status'] == 'DECODED'
            length = sum(route['wire_um_by_layer'].values())
            group = 'clock' if net['type'] == 'CLOCK' else ('macro_output' if data['instances'][drivers[0]['pin'].rsplit('/', 1)[0]]['macro']
                     else ('data_long' if length > 600 else 'data_short'))
            desc, leaves = descendants(data, name)
            violations = {k: sorted(r['pin'] for r in selected if r['net'] == name and r['check'] == k)
                          for k in ('slew', 'cap')}
            pin_names.update(violations['slew'] + violations['cap'])
            entries.append({'net': name, 'group': group, 'driver': drivers[0], 'functional_loads': loads,
                            'diodes': diodes, 'descendant_nets': desc, 'functional_leaves': leaves,
                            'wire_um': length, 'violations_max_ss': violations})
        groups = Counter(e['group'] for e in entries)
        assert groups == {'data_long': 250, 'data_short': 19, 'macro_output': 51, 'clock': 4}
        assert len(entries) == 324 and len(pin_names) == 620
        # Compact JSON: each net occupies one physical line.
        manifest = {'status': 'PASS', 'source_odb_sha256': data['source_sha256'], 'net_count': 324,
                    'violating_pin_count': 620, 'groups': dict(groups), 'nets': entries}
        prefix = {k: v for k, v in manifest.items() if k != 'nets'}
        text = json.dumps(prefix, ensure_ascii=False)[:-1] + ',"nets":[\n'
        text += ',\n'.join(json.dumps(e, ensure_ascii=False, separators=(',', ':')) for e in entries) + '\n]}\n'
        (OUT / 'manifest-324.json').write_text(text)
        pre['checks']['B0.6'] = {'status': 'PASS', 'nets': 324, 'violating_pins': 620, 'groups': dict(groups)}

        endpoints, undefined = [], []
        for name in sorted(slew | cap):
            for inst, pin in data['nets'][name]['terms']:
                inst = norm(inst)
                cell = data['instances'][inst]
                kind = ('macro_clk0' if pin == 'clk0' else 'macro') if cell['macro'] else 'cell'
                try:
                    point = endpoint(cell['pins'][pin]['bbox'], cell['bbox'] if cell['macro'] else None)
                    endpoints.append({'net': name, 'pin': inst + '/' + pin, 'kind': kind, 'point_dbu': point})
                except ValueError as exc:
                    undefined.append({'pin': inst + '/' + pin, 'kind': kind, 'reason': str(exc)})
        # Signal IO pin rectangles are relative to each placed port origin.
        deftext = (STAGE / 'soc_top.def').read_text()
        pinsection = deftext.split('PINS 7 ;', 1)[1].split('END PINS', 1)[0]
        for chunk in pinsection.split(';'):
            match = re.search(r'- (\S+) \+ NET (\S+).*?\+ USE SIGNAL', chunk, re.S)
            if not match:
                continue
            port, net = match.groups()
            placement = re.search(r'\+ (?:PLACED|FIXED) \( (\d+) (\d+) \) (\S+)', chunk)
            shape = re.search(r'\+ LAYER (\S+) \( (-?\d+) (-?\d+) \) \( (-?\d+) (-?\d+) \)', chunk)
            if not placement or not shape or placement.group(3) != 'N':
                undefined.append({'pin': port, 'kind': 'IO', 'reason': 'Unsupported IO geometry'})
                continue
            x, y = map(int, placement.groups()[:2])
            a, b, c, d = map(int, shape.groups()[1:])
            endpoints.append({'pin': port, 'net': net, 'kind': 'IO',
                              'point_dbu': endpoint([x + a, y + b, x + c, y + d])})
        types = Counter(e['kind'] for e in endpoints)
        assert all(types[k] > 0 for k in ('cell', 'macro', 'macro_clk0', 'IO'))
        clock_pin = 'g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0'
        # The saved generic clock reports expose only extrema, not all sinks.
        clock_sources = []
        for corner in CORNERS:
            for directory in (original, base):
                path = directory / corner / 'clock.rpt'
                clock_sources.append({'path': str(path), 'sha256': sha(path),
                                      'target_pin_present': clock_pin in norm(path.read_text())})
        clock = {'pin': clock_pin, 'latency_ns': None, 'skew_ns': None, 'bank5_hold_slack_ns': None,
                 'measurement_status': 'CHƯA KIỂM', 'status': 'CANNOT-VERIFY',
                 'sources': clock_sources,
                 'reason': 'Báo cáo clock lưu sẵn chỉ in cực trị; không có latency/skew chân bank 5 hoặc báo cáo hold chuyên biệt đủ độ phủ bank 5.'}
        endpoint_result = {'status': 'PASS' if not undefined else 'CANNOT-VERIFY',
                           'counts': dict(types), 'undefined_count': len(undefined),
                           'undefined': undefined, 'samples': {k: next(e for e in endpoints if e['kind'] == k) for k in types},
                           'clock_baseline': clock, 'geometry_source': 'd42 snapshot, actual pin/outline intersections; IO from d42 DEF',
                           'n600_buffer_chain_gate': None, 'n600_status': 'NOT_APPLICABLE'}
        dump('endpoint-b0.json', endpoint_result)
        pre['checks']['B0.5'] = {'status': 'CANNOT-VERIFY', 'endpoint_geometry': endpoint_result['status'],
                                'undefined_count': len(undefined), 'clock_baseline': clock}
        if undefined:
            gate['reasons'].append('B0.5: đầu mút hình học không xác định; xem endpoint-b0.json.')
        gate['reasons'].append('B0.5: chưa đo được latency/skew bank[5]/clk0 và hold slack các đường qua bank 5 trên d; dừng theo đề.')
        remaining = pre['quota'].get('weekly_remaining_percent')
        if remaining is None or remaining <= 3:
            gate['reasons'].append(f'Mục 7: hạn mức tuần còn {remaining}% theo telemetry; dừng tại ranh giới B0, chưa mở container.')
        pre['offline_ready'] = False
    except Exception as exc:
        gate['reasons'].append(f'{type(exc).__name__}: {exc}')
        pre['offline_ready'] = False
    finally:
        pre['reasons'] = gate['reasons']
        dump('preflight-b0.json', pre)
        dump('b0-gate.json', gate)
        if not (OUT / 'manifest-324.json').exists():
            dump('manifest-324.json', {'status': 'CANNOT-VERIFY', 'net_count': None, 'violating_pin_count': None,
                                       'nets': None, 'measurement_status': 'CHƯA KIỂM', 'reasons': gate['reasons']})
        dump('dryrun-t050.json', {'status': 'CANNOT-VERIFY', 'tag': 'dry-T050', 'attempted': False,
                                'exit': None, 'measurement_status': 'CHƯA KIỂM',
                                'reasons': ['B0 không PASS; không tiêu tag dry-T050.', *gate['reasons']]})
    print(json.dumps({'status': gate['status'], 'checks': {k: v['status'] for k, v in pre['checks'].items()},
                      'reasons': gate['reasons']}, ensure_ascii=False))
    return 0 if gate['status'] == 'PASS' else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--b0', action='store_true', required=True)
    parser.add_argument('--resume-offline', action='store_true')
    args = parser.parse_args()
    raise SystemExit(b0(args.resume_offline))
