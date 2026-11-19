"""Read saved Probe 2 files only; write derived evidence in this directory."""
import csv
import gzip
import hashlib
import importlib.util
import json
import re
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
BASE = OUT.parent / 'soc-T044-H1'
ROOT = OUT.parents[3]
RAW = BASE / 'runtime/runs/soc-T044-H1-2'
INPUTS = {}


def guard(event, args):
    if event in ('subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.fork', 'os.exec'):
        raise RuntimeError('Processes forbidden')
    if event == 'open':
        path, mode, flags = args
        writing = (isinstance(mode, str) and any(c in mode for c in 'wax+')) or flags & (1 | 2 | 64 | 512 | 1024)
        if writing and not Path(path).resolve().is_relative_to(OUT):
            raise RuntimeError('Output outside T045 forbidden')


sys.addaudithook(guard)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def remember(path):
    path = Path(path)
    INPUTS[str(path.relative_to(ROOT))] = {'sha256': sha(path), 'bytes': path.stat().st_size}
    return path


def read(path):
    path = remember(path)
    if path.suffix == '.gz':
        with gzip.open(path, 'rt') as f:
            return json.load(f)
    return json.loads(path.read_text())


def dump(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str) + '\n')


def inventory():
    return {str(p.relative_to(ROOT)): [p.stat().st_size, p.stat().st_mtime_ns]
            for folder in (BASE / 'runtime', BASE / 'offline-probe2', BASE / 'source-probe2', BASE / 'soc-T044-H1-2')
            for p in folder.rglob('*') if p.is_file()}


initial_inventory = inventory()
module_path = remember(BASE / 'source-probe2/audit_electrical_t044_h1.py')
spec = importlib.util.spec_from_file_location('saved_audit', module_path)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)
before = read(BASE / 'runtime/d42-manifest.json.gz')
after = read(RAW / '13-soc-t044h1finalaudit/final.json.gz')
state = read(RAW / '15-openroad-stapostpnr/state_in.json')
final_odb = BASE / 'runtime' / state['odb'].removeprefix('/out/')
remember(final_odb)
audit_odb = remember(RAW / '13-soc-t044h1finalaudit/final.odb')
assert sha(audit_odb) == after['source_sha256']
parent = {'sta_input_odb': str(final_odb.relative_to(ROOT)),
          'sta_input_odb_bytes': final_odb.stat().st_size, 'sta_input_odb_sha256': sha(final_odb),
          'audit_odb': str(audit_odb.relative_to(ROOT)), 'audit_odb_sha256': sha(audit_odb),
          'audit_snapshot_source_sha256': after['source_sha256'],
          'audit_odb_matches_historical_snapshot_hash': True,
          'sta_input_odb_has_prior_independent_hash': False,
          'limitation': 'No OpenDB reload; final.odb historical hash matches. soc_top.odb exists and is newly hashed; binary equivalence is not established.'}
dump('parent-integrity.json', parent)
oldmap = api.pin_nets(before)
newmap = api.pin_nets(after)
oldinst = {n.replace('\\', ''): v for n, v in before['instances'].items()}
newinst = {n.replace('\\', ''): v for n, v in after['instances'].items()}
oldnets = {n.replace('\\', ''): v for n, v in before['nets'].items()}
newnets = {n.replace('\\', ''): v for n, v in after['nets'].items()}
exceptions = set(read(ROOT / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
assert len(exceptions) == 208
reference, measured = {}, {}
for c in sorted(api.CORNERS):
    for dest, folder in ((reference, '02-soc-t044h1baselinesta'), (measured, '15-openroad-stapostpnr')):
        dest[c] = api.tables(remember(RAW / folder / c / 'h1-p2-checks.rpt'))


def vset(rows):
    return {(c, r['check'], r['pin']) for c, records in rows.items() for r in records
            if r['violated'] and not (r['check'] == 'slew' and r['pin'] in exceptions)}


oldset, newset = vset(reference), vset(measured)
saved = read(BASE / 'offline-probe2/electrical-audit.json')
assert newset - oldset == {(r['corner'], r['check'], r['pin']) for r in saved['new_violations']}
metric_source = read(BASE / 'offline-probe2/metrics-reconstructed.json')['metrics']
remember(RAW / '02-soc-t044h1baselinesta/state_out.json')
for corner in sorted(api.CORNERS):
    for stage in ('02-soc-t044h1baselinesta', '15-openroad-stapostpnr'):
        for i in range(5):
            remember(RAW / stage / corner / f'h1-p2-clock-{i}.rpt')
electrical = api.audit_reports(before, after, RAW / '02-soc-t044h1baselinesta',
                               RAW / '15-openroad-stapostpnr', metric_source, exceptions)
assert json.loads(json.dumps(electrical)) == saved


def netinfo(nets, insts, net):
    if net is None or net not in nets:
        return None
    n = nets[net]
    loads, diodes, drivers = [], [], []
    for i, p in n['terms']:
        v = insts[i.replace('\\', '')]
        pair = (i + '/' + p).replace('\\', '')
        if v['pins'][p]['direction'] == 'OUTPUT':
            drivers.append(pair)
        elif '__diode_' in v['master']:
            diodes.append(pair)
        else:
            loads.append(pair)
    return {'functional_loads': len(loads), 'diodes': len(diodes), 'drivers': drivers,
            'load_pins': sorted(loads), 'diode_pins': sorted(diodes), 'wire_sha256': n['wire']}


details = []
for r in saved['new_violations']:
    pin = r['pin']
    inst, port = pin.rsplit('/', 1)
    net, oldnet = newmap[pin], oldmap.get(pin)
    before_info = netinfo(oldnets, oldinst, oldnet)
    after_info = netinfo(newnets, newinst, net)
    previous_net_info = netinfo(oldnets, oldinst, net)
    prior = next((x for x in reference[r['corner']] if x['pin'] == pin and x['check'] == r['check']), None)
    row = {**r, 'master': newinst[inst]['master'], 'port': port, 'before_net': oldnet,
           'ratio': str(Decimal(r['actual']) / Decimal(r['limit'])),
           'before_violator_row': prior,
           'pin_net_changed': pin in oldmap and oldnet != net,
           'same_net_terms_changed': net in oldnets and oldnets[net]['terms'] != newnets[net]['terms'],
           'same_net_wire_changed': net in oldnets and oldnets[net]['wire'] != newnets[net]['wire'],
           'before_pin_net': before_info, 'after_pin_net': after_info,
           'before_current_net': previous_net_info}
    details.append(row)
dump('new-violation-trace.json', details)


def unique_class(rows):
    return {'records': len(rows), 'pins': len({r['pin'] for r in rows}),
            'nets': len({r['net'] for r in rows}),
            'by_check': {k: {'records': sum(r['check'] == k for r in rows),
                              'pins': len({r['pin'] for r in rows if r['check'] == k})} for k in ('slew', 'cap')}}


classes = {}
for old in (True, False):
    rows = [r for r in details if r['old_cell'] == old]
    for subtype in ('all', 'diode', 'buffer_input', 'buffer_output', 'macro', 'other'):
        selected = [r for r in rows if subtype == 'all'
                    or subtype == 'diode' and '__diode_' in r['master']
                    or subtype == 'buffer_input' and re.search(r'__(?:clk)?buf_', r['master']) and r['port'] == 'A'
                    or subtype == 'buffer_output' and re.search(r'__(?:clk)?buf_', r['master']) and r['port'] == 'X'
                    or subtype == 'macro' and newinst[r['pin'].rsplit('/', 1)[0]]['macro']
                    or subtype == 'other' and '__diode_' not in r['master'] and not re.search(r'__(?:clk)?buf_', r['master'])
                    and not newinst[r['pin'].rsplit('/', 1)[0]]['macro']]
        classes[('old_' if old else 'new_') + subtype] = unique_class(selected)

oldrows = [r for r in details if r['old_cell']]
changes = {}
for key in ('pin_net_changed', 'same_net_terms_changed', 'same_net_wire_changed'):
    changes[key] = unique_class([r for r in oldrows if r[key]])
changes['same_net_terms_unchanged_wire_changed'] = unique_class([
    r for r in oldrows if not r['pin_net_changed'] and not r['same_net_terms_changed'] and r['same_net_wire_changed']])
new_cap_rows = [r for r in details if not r['old_cell'] and r['check'] == 'cap']
pins = {}
for row in details:
    pins.setdefault(row['pin'], []).append(row)
pin_summary = []
for pin, rows in sorted(pins.items()):
    worst = max(rows, key=lambda r: Decimal(r['ratio']))
    pin_summary.append({'pin': pin, 'old_cell': rows[0]['old_cell'], 'master': rows[0]['master'],
                        'net': rows[0]['net'], 'before_net': rows[0]['before_net'],
                        'checks': sorted({r['check'] for r in rows}), 'records': len(rows),
                        'worst_corner': worst['corner'], 'actual': worst['actual'],
                        'limit': worst['limit'], 'ratio': worst['ratio']})
with (OUT / 'new-pins.csv').open('w') as f:
    writer = csv.DictWriter(f, fieldnames=list(pin_summary[0]))
    writer.writeheader()
    writer.writerows(pin_summary)

set_summary = {'before': len(oldset), 'after': len(newset), 'retained': len(oldset & newset),
               'removed': len(oldset - newset), 'added': len(newset - oldset),
               'strict_subset': newset < oldset,
               'old_cells_new_pins': len({r['pin'] for r in oldrows}),
               'by_corner': {c: {k: {'before': sum(x[0] == c and x[1] == k for x in oldset),
                                     'after': sum(x[0] == c and x[1] == k for x in newset),
                                     'removed': sum(x[0] == c and x[1] == k for x in oldset - newset),
                                     'added': sum(x[0] == c and x[1] == k for x in newset - oldset)}
                                for k in ('slew', 'cap')} for c in sorted(api.CORNERS)}}
summary = {'created_utc': datetime.now(timezone.utc).isoformat(), 'classes': classes,
           'old_pin_change_classes_overlapping': changes, 'sets': set_summary,
           'new_buffer_cap_worst': max(new_cap_rows, key=lambda r: Decimal(r['ratio'])),
           'new_cap_pins': sorted({r['pin'] for r in new_cap_rows}),
           'old_cap_pins': sorted({r['pin'] for r in oldrows if r['check'] == 'cap'}),
           'old_slew_pins': sorted({r['pin'] for r in oldrows if r['check'] == 'slew'})}
targets = read(ROOT / 'SoC/reports/m6-l2/soc-T043/baseline/target-nets.json')['probe1_data_nets']
gate = read(RAW / '13-soc-t044h1finalaudit/final.json')
closure = {n.replace('\\', '') for n in gate['allowed_target_descendants']}
drivers, loads = set(), set()
for net in closure:
    ni = netinfo(newnets, newinst, net)
    drivers.update(p.rsplit('/', 1)[0] for p in ni['drivers'])
    loads.update(p.rsplit('/', 1)[0] for p in ni['load_pins'] + ni['diode_pins'])
summary['target_rebase'] = {'roots': len(targets), 'closure': len(closure),
                            'added_nets': sorted(closure - set(targets)),
                            'drivers': len(drivers), 'driver_load_intersection': len(drivers & loads),
                            'new_cap_records_on_added_nets': sum(r['net'] in closure - set(targets) for r in new_cap_rows),
                            'new_cap_pins_on_added_nets': len({r['pin'] for r in new_cap_rows if r['net'] in closure - set(targets)})}
summary['parent_counts'] = after['counts']
summary['new_cap_output_inputs'] = {p: newinst[p.rsplit('/', 1)[0]]['pins']['A']['net'].replace('\\', '')
                                    for p in summary['new_cap_pins']}
dump('analysis-summary.json', summary)
dump('set-differences.json', {name: sorted(values) for name, values in
                            [('removed', oldset-newset), ('retained', oldset & newset), ('added', newset-oldset)]})
dump('gate-replay.json', {'scope': 'Saved data, existing E3 audit and set calculations; not the future T045 runner',
                        'electrical_audit_exact_match': True, 'new_records': electrical['new_violation_count'],
                        'new_pins': electrical['new_unique_pins'], 'passed': electrical['passed'],
                        'clock_coverage_changed_pairs': len(electrical['clock_coverage_changes']),
                        'clock_status': 'độ phủ thay đổi: không so sánh được từng chân',
                        'clock_differences': electrical['clock_coverage_changes'], 'sets': set_summary})
assert inventory() == initial_inventory
for name, data in INPUTS.items():
    assert sha(ROOT / name) == data['sha256'], name
dump('input-hashes.json', INPUTS)
dump('verification.json', {'readonly_inventory_files': len(initial_inventory),
                           'size_mtime_ns_unchanged': True, 'consumed_hashes_rechecked': len(INPUTS),
                           'audit_odb_matches_historical_hash': True, 'no_eda_or_child_process': True})
print(json.dumps({'parent': parent, 'classes': classes, 'changes': changes, 'sets': set_summary,
                  'new_cap_pins': summary['new_cap_pins']}, indent=2, ensure_ascii=False))
