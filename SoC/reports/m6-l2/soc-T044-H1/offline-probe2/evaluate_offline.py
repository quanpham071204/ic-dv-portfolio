"""Evaluate saved Probe 2 evidence after the E2/E3 commit; never run EDA."""
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
ROOT = BASE.parents[3]
RAW = BASE / 'runtime/runs/soc-T044-H1-2'
ORIGINAL = BASE / 'soc-T044-H1-2'
sys.path.insert(0, str(BASE / 'source-probe2'))
from audit_electrical_t044_h1 import CORNERS, audit_reports, pin_nets, tables, validate_final_spefs


def host_only(event, args):
    if event in ('subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.fork', 'os.exec'):
        raise RuntimeError('Offline evaluation forbids processes')
    if event == 'open':
        path, mode, flags = args
        writing = (isinstance(mode, str) and any(c in mode for c in 'wax+')) or flags & (1 | 2 | 64 | 512 | 1024)
        if writing and (not isinstance(path, (str, bytes)) or not Path(path).resolve().is_relative_to(OUT)):
            raise RuntimeError('Offline writes restricted to output directory')


sys.addaudithook(host_only)
inputs = {}


def remember(path):
    path = Path(path)
    if str(path) not in inputs:
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
        inputs[str(path)] = {'sha256': digest.hexdigest(), 'bytes': path.stat().st_size}
    return path


def read_json(path):
    return json.loads(remember(path).read_text(), parse_float=Decimal)


def read_snapshot(path):
    with gzip.open(remember(path), 'rt') as stream:
        return json.load(stream)


def dump(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str) + '\n')


started = datetime.now(timezone.utc).isoformat()
prerequisite = read_json(OUT / 'e3-commit.json')
assert datetime.fromisoformat(prerequisite['committer_time']) < datetime.fromisoformat(started)
assert hashlib.sha256((BASE / 'source-probe2/audit_electrical_t044_h1.py').read_bytes()).hexdigest() == prerequisite['audit_sha256']
before = read_snapshot(BASE / 'runtime/d42-manifest.json.gz')
after = read_snapshot(RAW / '13-soc-t044h1finalaudit/final.json.gz')
baseline = RAW / '02-soc-t044h1baselinesta'
final = RAW / '15-openroad-stapostpnr'
remember(baseline / 'state_out.json')
remember(BASE / 'source-probe2/audit_electrical_t044_h1.py')
state = read_json(final / 'state_in.json')
spefs = {k: str(BASE / 'runtime' / v.removeprefix('/out/')) for k, v in state['spef'].items()}
validate_final_spefs(spefs, RAW)
for path in spefs.values():
    remember(path)
assert not (final / 'state_out.json').exists(), 'Revisit missing-state reconstruction if evidence changes'
prefixes = ('design__max_slew_violation__count', 'design__max_cap_violation__count',
            'timing__setup__ws', 'timing__hold__ws', 'timing__setup_vio__count', 'timing__hold_vio__count')
metrics = {}
for corner in sorted(CORNERS):
    log = remember(final / corner / 'sta.log')
    for line in log.open():
        match = re.fullmatch(r'%OL_METRIC_([IF]) (\S+) (\S+)\s*', line)
        if match:
            _, key, value = match.groups()
            if key.split('__corner:')[0] in prefixes and key.endswith('__corner:' + corner):
                assert key not in metrics, ('duplicate metric', key)
                metrics[key] = str(Decimal(value))
    for name in ['h1-p2-checks.rpt', *(f'h1-p2-clock-{i}.rpt' for i in range(5))]:
        remember(final / corner / name)
        remember(baseline / corner / name)
assert len(metrics) == 54
exceptions = set(read_json(ROOT / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
electrical = audit_reports(before, after, baseline, final, metrics, exceptions)
expected_coverage = read_json(OUT / 'clock-coverage-e2.json')['records']
assert electrical['clock_coverage_changed'] is True
assert len(electrical['clock_coverage_changes']) == sum(r['d42'] != r['measured'] for r in expected_coverage)
dump('electrical-audit.json', electrical)
dump('metrics-reconstructed.json', {'origin': 'MANUAL_OFFLINE_RECONSTRUCTION_FROM_SAVED_STA_LOGS',
                                  'final_state_out_missing': True, 'metrics': metrics})

gates = {}
for folder in ['03-soc-t044h1repair', '13-soc-t044h1finalaudit']:
    for path in sorted((RAW / folder).glob('*.json')):
        data = read_json(path)
        if not isinstance(data, dict) or 'passed' not in data or 'mode' not in data:
            continue
        gates[path.stem] = data
required = {'locked', 'init', 'before-repair', 'repair', 'placement', 'pre-drt', 'post-drt',
            'antenna-before-1', 'antenna-pre-drt-1', 'antenna-1', 'antenna-final', 'restored', 'final'}
assert required <= gates.keys()
targets = {n.replace('\\', '') for n in gates['final']['allowed_target_descendants']}
pinmap = pin_nets(after)
oldpinmap = pin_nets(before)
reference_rows = {c: tables(baseline / c / 'h1-p2-checks.rpt') for c in sorted(CORNERS)}
measured_rows = {c: tables(final / c / 'h1-p2-checks.rpt') for c in sorted(CORNERS)}
counts = {}
ratios = {'slew': [], 'cap': []}
cap_ratios = []
new_cell_violations = []
for corner, rows in measured_rows.items():
    record = {'slew_raw': sum(r['check'] == 'slew' for r in rows), 'slew': 0, 'cap': 0, 'H1_slew': 0, 'H1_cap': 0}
    for row in rows:
        if row['check'] == 'slew' and row['pin'] in exceptions:
            continue
        kind = row['check']
        record[kind] += 1
        if kind == 'cap':
            cap_ratios.append(Decimal(row['actual']) / Decimal(row['limit']))
        if pinmap.get(row['pin']) in targets:
            record['H1_' + kind] += 1
            ratios[kind].append(Decimal(row['actual']) / Decimal(row['limit']))
        if row['pin'] not in oldpinmap:
            new_cell_violations.append({'corner': corner, **row})
    old = [r for r in reference_rows[corner] if not (r['check'] == 'slew' and r['pin'] in exceptions)]
    for kind in ('slew', 'cap'):
        record['baseline_' + kind] = sum(r['check'] == kind for r in old)
    counts[corner] = record
# Calculate the baseline target counts once, without changing the target set.
for corner, rows in reference_rows.items():
    for kind in ('slew', 'cap'):
        counts[corner]['baseline_H1_' + kind] = sum(r['check'] == kind and oldpinmap.get(r['pin']) in targets
            and not (kind == 'slew' and r['pin'] in exceptions) for r in rows)
oldtargets = read_json(ROOT / 'SoC/reports/m6-l2/soc-T043/baseline/target-nets.json')['probe1_data_nets']
named = {n.replace('\\', ''): n for n in before['nets']}
split = sum(before['nets'][named[n]]['terms'] != after['nets'][named[n]]['terms'] for n in oldtargets)
buffer_delta = after['counts']['buffers'] - before['counts']['buffers']
diode_delta = after['counts']['diodes'] - before['counts']['diodes']
worst = counts['max_ss_100C_1v60']
worst_ratios = {k: max(v) if v else None for k, v in ratios.items()}
cap_ratio = max(cap_ratios)
baseline_cap_ratio = max(Decimal(r['actual']) / Decimal(r['limit']) for rows in reference_rows.values()
                         for r in rows if r['check'] == 'cap')
assert len(new_cell_violations) == sum(not r['old_cell'] for r in electrical['new_violations'])
other_ok = all(v[k] <= v['baseline_' + k] and v['H1_' + k] <= v['baseline_H1_' + k]
               for c, v in counts.items() if c != 'max_ss_100C_1v60' for k in ('slew', 'cap'))
thresholds = {}
predictions = []


def score(index, predicted, accepted, evidence):
    predictions.append({'row': index, 'verdict': 'CHƯA KIỂM' if predicted is None else ('ĐÚNG' if predicted else 'SAI'),
                        'acceptance': accepted, 'evidence': evidence})
    thresholds[str(index)] = accepted


all_gates = all(d['passed'] for d in gates.values())
score(1, False, False, 'EDA reports complete; final STA step crashed in new Python gate; no state_out.json')
score(2, all_gates and not any(d['protected_wire_summary']['count'] for d in gates.values()), all_gates,
      'All physical audits pass; protected wires change 101 after primary DRT, 105 at final')
score(3, 315 <= worst['H1_slew'] <= 346, worst['H1_slew'] <= 346, worst['H1_slew'])
score(4, 207 <= worst['H1_cap'] <= 226, worst['H1_cap'] <= 226, worst['H1_cap'])
score(5, 316 <= worst['slew'] <= 347 and 262 <= worst['cap'] <= 281,
      worst['slew'] <= 347 and worst['cap'] <= 281 and electrical['new_violation_count'] == 0, worst)
score(6, other_ok and electrical['new_violation_count'] == 0, other_ok and electrical['new_violation_count'] == 0,
      {'other_corner_counts_not_worse': other_ok, 'new_violation_count': electrical['new_violation_count']})
score(7, 18 <= split <= 72, 1 <= split <= 72, split)
score(8, 22 <= buffer_delta <= 88 and 9326 <= after['counts']['buffers'] <= 9392,
      1 <= buffer_delta <= 88 and all_gates, {'delta': buffer_delta, 'total': after['counts']['buffers']})
score(9, 2499 <= after['counts']['diodes'] <= 2587 and 0 <= diode_delta <= 88,
      after['counts']['diodes'] <= 2587 and all_gates, {'delta': diode_delta, 'total': after['counts']['diodes']})
for index, kind, low, high in [(10, 'setup', '4.0', '5.5'), (11, 'hold', '.010', '.060')]:
    minimum = Decimal(electrical[kind + 'min_ns'])
    negative = sum(Decimal(v[kind + '_negative_paths']) for v in electrical['corners'].values())
    score(index, Decimal(low) <= minimum <= Decimal(high), minimum >= Decimal(low) and negative == 0,
          {'minimum_ns': minimum, 'negative_paths': negative})
ratio_ok = worst_ratios['slew'] <= Decimal('1.66282') and worst_ratios['cap'] <= Decimal('1.43098')
score(12, ratio_ok, ratio_ok and not new_cell_violations, worst_ratios)
score(13, cap_ratio <= Decimal('1.5837808417997097'), cap_ratio <= Decimal('1.5837808417997097'), cap_ratio)
clean_metrics = {key: state['metrics'].get(key) for key in
    ('antenna__violating__nets', 'antenna__violating__pins', 'route__drc_errors', 'design__disconnected_pin__count')}
clean = all(value == 0 for value in clean_metrics.values())
checker_sources = {}
for folder, keys in [('05-openroad-checkantennas-1', ('antenna__violating__nets', 'antenna__violating__pins')),
                     ('06-checker-trdrc', ('route__drc_errors',)),
                     ('08-checker-disconnectedpins', ('design__disconnected_pin__count',))]:
    saved = read_json(RAW / folder / 'state_out.json')['metrics']
    checker_sources[folder] = {k: saved[k] for k in keys}
    assert all(saved[k] == clean_metrics[k] == 0 for k in keys)
score(14, clean, clean, clean_metrics)
score(15, None, None, 'KLayout/LVS/Magic not run on Probe 2 candidate')
post = gates['post-drt']['protected_wire_summary']
last = gates['final']['protected_wire_summary']
score(16, (post['count'], post['clock_count'], post['nonclock_count']) == (101, 5, 96), True, post)
score(17, (last['count'], last['clock_count'], last['nonclock_count']) == (101, 5, 96), True, last)
score(18, electrical['new_violation_count'] == 0, electrical['new_violation_count'] == 0,
      {'records': electrical['new_violation_count'], 'unique_pins': electrical['new_unique_pins'],
       'new_cell_records': len(new_cell_violations)})
score(19, None, None, 'độ phủ thay đổi: không so sánh được từng chân')
score(20, all_gates, all_gates, 'All saved physical audits pass, including restored/final')
labels = [line.split('|')[1].strip() for line in remember(BASE / 'probe2/prediction.md').read_text().splitlines()
          if line.startswith('|') and not line.startswith('|---') and not line.startswith('| Đại lượng')]
assert len(labels) == len(predictions) == 20
for pred, label in zip(predictions, labels):
    pred['label'] = label
wire_reference = read_json(BASE / 'probe2/probe1-wire-reference.json')
physical = {}
for name, data in gates.items():
    names = set(data['protected_wire_changes'])
    original_names = set(wire_reference['protected_wire_names'])
    physical[name] = {k: data[k] for k in ['passed', 'mode', 'counts', 'errors', 'protected_wire_summary',
                                         'protected_wire_changes', 'new_signal_displacements', 'new_antenna_diode_positions',
                                         'outside_target_changed', 'clock_changed', 'legacy221_changed', 'diode_delta_status']}
    physical[name]['wire_comparison_to_probe1'] = {'added_names': sorted(names - original_names),
                                                'removed_names': sorted(original_names - names)}
physical['old_cell_comparison'] = {key: [name for name, data in before['instances'].items()
    if name not in after['instances'] or data.get(key) != after['instances'][name].get(key)]
    for key in ('master', 'location', 'orient', 'status')}
assert all(key in next(iter(before['instances'].values())) for key in ('master', 'location', 'orient', 'status'))
dump('physical-audits.json', physical)
supervisor_samples = [json.loads(s) for s in remember(ORIGINAL / 'memory.jsonl').read_text().splitlines()]
watcher = [json.loads(s) for s in remember(ORIGINAL / 'watcher-after-supervisor-loss.jsonl').read_text().splitlines()]
samples = supervisor_samples + [r for r in watcher if 'available_bytes' in r]
reconstructed = {'origin': 'MANUALLY_RECONSTRUCTED_AFTER_SUPERVISOR_LOSS',
    'finished': {'reported_utc': '2026-11-18T18:43:31Z', 'source': 'Claude offline protocol', 'exact_exit_not_independently_recorded': True},
    'container_shutdown_confirmed': {'value': watcher[-1].get('event') == 'container_not_running',
        'source': 'saved watcher event', 'observation_utc': watcher[-1]['utc'], 'live_docker_check': False,
        'removed_or_oomkilled': 'CHƯA KIỂM'},
    'collector': {'origin': 'MANUAL_OFFLINE_HOST_EVALUATION', 'started': started,
                  'original_supervisor_collector_did_not_finish': True},
    'original_flow_exit': {'reported': 1, 'source': 'Claude protocol and saved ValueError traceback', 'original_exit_file_missing': True},
    'monitoring_gap_utc': ['18:02', '18:20'], 'last_supervisor_sample': supervisor_samples[-1]['utc'],
    'first_watcher_sample': watcher[0]['utc'], 'C5_outside_saved_samples': 'CHƯA KIỂM',
    'memory_observed': {'samples': len(samples), 'min_available_bytes': min(r['available_bytes'] for r in samples),
        'max_swap_used_bytes': max(r['swap_used_bytes'] for r in samples), 'C5_triggered_in_saved_samples': any(r['stop'] for r in samples)}}
dump('supervisor-reconstructed.json', reconstructed)
result = {'origin': 'POST_RUN_OFFLINE_EVALUATION_ONLY', 'e3_commit': prerequisite, 'evaluation_started': started,
    'official_probe_status': 'FAIL_GATE_CRASH_UNCHANGED', 'final_state_out_missing': True,
    'P2_3_nonclock': 'FAIL' if any(e[0] != 'clock_pin_worse_than_d42' for e in electrical['errors']) else 'PASS',
    'P2_3_clock': 'độ phủ thay đổi: không so sánh được từng chân',
    'clock_coverage_changed': electrical['clock_coverage_changed'], 'clock_coverage_changed_pairs': len(electrical['clock_coverage_changes']),
    'compared_covered_clock_checks': electrical['clock_comparison_count'],
    'regressions_in_covered_clock_checks': electrical['clock_regression_count'],
    'new_violation_count': electrical['new_violation_count'], 'new_unique_pins': electrical['new_unique_pins'],
    'counts': counts, 'worst_H1_ratios': worst_ratios, 'worst_chip_cap_ratio': cap_ratio,
    'baseline_full_precision_worst_chip_cap_ratio': baseline_cap_ratio, 'checker_sources': checker_sources,
    'setupmin_ns': electrical['setupmin_ns'], 'holdmin_ns': electrical['holdmin_ns'],
    'split_nets': split, 'buffer_delta': buffer_delta, 'diode_delta': diode_delta,
    'predictions': predictions, 'verdict_counts': dict(Counter(p['verdict'] for p in predictions)),
    'all_acceptance_gates_pass': False, 'missing_original_outputs': ['finished.txt', 'supervisor-result.json',
        'collection.json', 'container-inspect.json', '15-openroad-stapostpnr/state_out.json', '15-openroad-stapostpnr/p2-electrical-audit.json'],
    'full_flow_authorized': False, 'evaluation_finished': datetime.now(timezone.utc).isoformat()}
dump('collection-reconstructed.json', result)
dump('input-hashes.json', inputs)
print(json.dumps({k: result[k] for k in ['evaluation_started', 'P2_3_nonclock', 'new_violation_count', 'new_unique_pins',
    'counts', 'worst_H1_ratios', 'worst_chip_cap_ratio', 'setupmin_ns', 'holdmin_ns', 'verdict_counts']}, indent=2, default=str))
