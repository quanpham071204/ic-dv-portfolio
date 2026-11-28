#!/usr/bin/env python3
"""Worker self-checks for B0; no EDA, registration or independent review."""
import ast
import copy
from decimal import Decimal
import hashlib
import importlib
import json
from pathlib import Path
import re
import subprocess
import sys
from unittest.mock import patch


def main():
    root = Path(__file__).resolve().parents[5]
    code = root / 'SoC/openlane/soc'
    report = root / 'SoC/reports/m6-l2/soc-T051'
    sys.path.insert(0, str(code))
    parser = importlib.import_module('measure_t051')
    passed = []

    def check(label, condition):
        if not condition:
            raise AssertionError(label)
        passed.append(label)

    def rejects(label, fn):
        try:
            fn()
        except (ValueError, KeyError, TypeError):
            passed.append(label)
        else:
            raise AssertionError(label)

    for name in ['flow_t051.py', 'insert_t051.py', 'measure_t051.py', 'dryrun_t051.py']:
        compile((code / name).read_text(), name, 'exec')
        passed.append('In-memory compilation: ' + name)
    gates = parser.read(report / 'gates.json')
    runner = root / 'AI/run_t051_sangloc_all.sh'
    contract = json.loads(subprocess.check_output(['bash', str(runner), '--contract'], text=True))
    check('Gates exactly equal runner contract', gates == contract)
    for phase in ['dry', 'BASE', 'C600', 'QS', 'QU', 'QC', 'G40']:
        argv = json.loads(subprocess.check_output(
            ['bash', str(code / 'run_t051_tag.sh'), '--print-command', phase], text=True))
        check('Print-only adapter: ' + phase, argv == ['python3', '/work/openlane/soc/' +
            ('dryrun_t051.py' if phase == 'dry' else 'flow_t051.py'), '--phase', phase,
            '--plan', '/work/reports/m6-l2/soc-T051/plan.json', '--output', '/out'])
    inputs = parser.read(report / 'input-hashes.json')
    for name, expected in inputs.items():
        check('SHA256: ' + name, parser.sha(parser.resolve(root, name)) == expected)
    # Load only read-only definitions from the exact runner. Never invoke main(),
    # register(), git, services, its supervisor or its fixture suite.
    source = runner.read_text()
    helper = {}
    block = re.findall(r"<<'PY'\n(.*?)\nPY", source, re.S)[0]
    exec(compile(block.split('\ntry:\n    main()')[0], 'runner-read-only-helper', 'exec'), helper)
    helper['check_inputs'](root, inputs)
    helper['source_pin_check'](root)
    helper['check_plan'](root)
    helper['gate'](root, 'B0', '')
    passed.extend(['Complete runner input pinning', 'Four T050 hashes and d36 pins',
                   'Closed seven-phase plan', 'Actual B0 file gate'])
    for filename in ['measure_t051.py', 'insert_t051.py', 'dryrun_t051.py', 'flow_t051.py', 'flow_t040.py']:
        tree = ast.parse((code / filename).read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                candidate = code / (node.module.split('.')[0] + '.py')
                if candidate.is_file():
                    check('Pinned local import: ' + filename + ' -> ' + candidate.name,
                          str(candidate.relative_to(root)) in inputs)
    replay = parser.read(report / 'B0/replay.json')
    baseline = {tuple(x) for x in replay['d_to_d']}
    candidate = {tuple(x) for x in replay['d_to_p2']}
    check('Real d/cache equality and counts', len(baseline) == 2664 and
          not replay['d_to_d_new'] and not replay['d_to_d_missing'])
    check('P2 exact new/removed tuples and pins', len(candidate) == 2563 and
          sorted(candidate - baseline) == [tuple(x) for x in replay['d_to_p2_new']] and
          len(candidate - baseline) == 357 and len({x[2] for x in candidate - baseline}) == 99 and
          len(baseline - candidate) == 458)
    pairs = replay['clock_pairs']
    unknown = [x for x in pairs if x['status'] == 'UNKNOWN']
    check('Historical missing coverage has both name sets', len(pairs) == 45 and len(unknown) == 15 and
          all(x['regression_count'] is None and 'reference_check_pins' in x and 'measured_check_pins' in x
              for x in unknown))
    check('Forty-six lock conflicts are actual intersections', len(replay['lock_conflicts']) == 46 and
          len(replay['driver_load_intersection']) == 46 and not replay['sample_conflicts'])
    check('All pin kinds and zero undefined', set(replay['endpoint_kinds']) ==
          {'cell', 'macro', 'macro_clk0', 'IO'} and not replay['undefined'])
    states = parser.read(report / 'B0/state-manifests.json')
    qu = next(x for x in states['36']['nets'] if x['net'] == '_16400_')
    check('d36 root has no d42 diode imports', qu['functional_terms'] == ['_36213_/X', 'wire1563/A'] and
          not qu['diodes'] and all(x['net_count'] == 324 for x in states.values()))
    bank5 = replay['bank5_baseline']
    check('Bank5 pending B2 with raw historical coverage', bank5['pending'] == 'B2' and
          all(bank5[k] is None for k in ['latency_ns', 'skew_ns', 'hold_ns']) and
          len(bank5['reports']) == 36 and not any(x['target_clk0_present'] or
          x['bank5_startpoint_or_endpoint'] for x in bank5['reports']))
    row = {'actual': Decimal('0.1'), 'limit': Decimal('0.2'), 'violated': False}
    a = {('cap', 'clock/X'): row}
    extra = {**a, ('slew', 'new/A'): row}
    check('Unequal clock coverage returns UNKNOWN', parser.clock_pair(a, extra)['status'] == 'UNKNOWN')
    check('Empty clock coverage returns UNKNOWN', parser.clock_pair({}, {})['regression_count'] is None)
    check('Equal clock coverage is measured', parser.clock_pair(a, copy.deepcopy(a))['regression_count'] == 0)
    check('Exceptions never suppress capacitance', parser.violations({'corner': {
        ('cap', 'exempt'): {'violated': True}, ('slew', 'exempt'): {'violated': True}}}, {'exempt'}) ==
        {('corner', 'cap', 'exempt')})
    with patch.object(Path, 'read_text', return_value='max slew\nmax capacitance\n'):
        rejects('Missing completion marker rejected', lambda: parser.checks(Path('fixture'), 'T051_COMPLETE'))
    with patch.object(Path, 'read_text', return_value='NETS 2 ;\n- a ( c A ) ;\nEND NETS\n'):
        rejects('Truncated DEF rejected', lambda: parser.def_net_table(Path('fixture')))
    rejects('Macro pin away from outline rejected', lambda: parser.pin_edge([1, 1, 2, 2], [0, 0, 10, 10]))
    # Exercise missing/bool/NaN and numerical failure handling entirely in RAM.
    captured = {}
    def capture(path, value):
        captured[Path(path).name] = copy.deepcopy(value)
    valid = parser.read(report / 'B0/measure.json')['metrics']
    for label, change, expected in [
        ('Null remains unknown', {'p2_new': None}, 'CANNOT-VERIFY'),
        ('Boolean is not zero', {'input_errors': False}, 'CANNOT-VERIFY'),
        ('NaN remains unknown', {'p2_new': float('nan')}, 'CANNOT-VERIFY'),
        ('Wrong replay count fails', {'p2_new': 358}, 'FAIL')]:
        with patch.object(parser, 'write', side_effect=capture):
            parser.finish(root, 'B0', {**valid, **change}, {'fixture': 'test-only'})
        check(label, captured['verdict.json']['status'] == expected)
    with patch.object(parser, 'b0', side_effect=ValueError('missing input fixture')), \
            patch.object(parser, 'write', side_effect=capture), \
            patch.object(sys, 'argv', ['measure_t051.py', '--root', str(root), '--phase', 'B0']):
        rejects('B0 CLI reports an input failure', parser.main)
    check('Failed rebuild replaces stale PASS with null facts',
          captured['verdict.json']['status'] == 'CANNOT-VERIFY' and
          captured['measure.json']['metrics']['roots'] is None and
          captured['measure.json']['measurement_status'] == 'CHƯA KIỂM')
    check('Candidate unknown excludes historical pairs', parser.read(report / 'B0/measure.json')['metrics']['unknown'] == 0)
    check('No T051 tag lifecycle created', not list(report.rglob('started.json')) and
          not list(report.rglob('finished.json')) and all(not (root / 'SoC/openlane/soc/runs' / tag).exists()
          for tag in ['dry-T051'] + ['soc-T051-' + p for p in ['BASE', 'C600', 'QS', 'QU', 'QC', 'G40']]))
    doc = {'kind': 'worker-self-check', 'status': 'PASS', 'checks': len(passed),
           'passed': passed, 'input_hash_count': len(inputs),
           'input_hash_file_sha256': parser.sha(report / 'input-hashes.json'),
           'note': 'Tự kiểm B0 offline; không thay rà độc lập hoặc duyệt 10(e).'}
    parser.write(report / 'B0/validation.json', doc)
    print(json.dumps({k: v for k, v in doc.items() if k != 'passed'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
