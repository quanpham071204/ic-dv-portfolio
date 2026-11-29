#!/usr/bin/env python3
"""Pure Python production-contract tests; no Docker, OpenROAD or OpenLane needed."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fix4_i4b_common as c
import run_fix4_i4b as host
from evaluate_fix4_i4b import additions, boundary


def mapping():
    return [{'anchor': f'r{n}', 'branch': f'n{n}', 'group': 'data_long',
             'branch_driver': f'd{n}/X', 'manifest_driver': f'd{n}/X',
             'sinks': {f's{n}/A': f'n{n}'}, 'mapped_nets': [f'n{n}'],
             'resolution': 'direct_driver', 'inferred': False} for n in range(320)]


class Contracts(unittest.TestCase):
    def test_mapping_live_topology(self):
        original = mapping()
        c.validate_mapping(original, list(reversed(original)))
        for field, replacement in [('branch', 'changed'), ('branch_driver', 'other/X'),
                                   ('sinks', {}), ('mapped_nets', []), ('inferred', True),
                                   ('group', 'macro_output'), ('manifest_driver', 'd/X')]:
            with self.subTest(field=field):
                bad = copy.deepcopy(original)
                bad[0][field] = replacement
                with self.assertRaises(ValueError):
                    c.validate_mapping(original, bad)
        for bad in (original[:-1], [original[0]] * 320):
            with self.assertRaises(ValueError):
                c.validate_mapping(original, bad)

    def test_snapshot_uses_odb_methods(self):
        inst = Mock()
        inst.getName.return_value = '_19600_'
        inst.getMaster.return_value.getName.return_value = 'sky130_fd_sc_hd__buf_2'
        inst.getLocation.return_value = (100, 200)
        inst.getOrient.return_value = 'R0'
        inst.getPlacementStatus.return_value = 'FIRM'
        inst.isDoNotTouch.return_value = True
        block = Mock()
        block.getInsts.return_value = [inst]
        before = c.snapshot(block)
        self.assertEqual(before['_19600_'][1:], [[100, 200], 'R0', 'FIRM', True])
        inst.getLocation.return_value = (560, 200)
        self.assertNotEqual(before, c.snapshot(block))

    def test_prespec_hash_and_allowlist(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            path = Path(temp) / 'pre_spec.json'
            c.write(path, {'l70_post_insert_allowlist': [], 'variants': {}})
            digest = c.sha(path)
            path.with_suffix('.sha256').write_text(digest)
            c.guarded_spec(path, digest)
            path.write_text(path.read_text() + ' ')
            with self.assertRaises(ValueError):
                c.guarded_spec(path, digest)
            c.write(path, {'l70_post_insert_allowlist': ['diode'], 'variants': {}})
            digest = c.sha(path)
            path.with_suffix('.sha256').write_text(digest)
            with self.assertRaises(ValueError):
                c.guarded_spec(path, digest)

    def test_missing_nonfinite_measurements(self):
        for value in (None, float('nan'), float('inf'), '0.0', True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                c.number(value, 'load')
        for state in ({'metrics': {}}, {'metrics': {'route__antenna_violation__count': None}},
                      {'metrics': {'route__antenna_violation__count': -1}},
                      {'metrics': {'route__antenna_violation__count': 0.5}}):
            with self.assertRaises(ValueError):
                c.antenna_count(state)

    def test_strict_history_and_raw_float_gate(self):
        original = {'part_a_pass_code_formula': True, 'part_a_pass_gates918_formula': True,
                    'part_b_l70_pass': True}
        args = [original, 0.03, 0, True, True, 0, True, True]
        self.assertTrue(all(c.compose_verdict(*args).values()))
        for index, bad in ((1, 0.0300004), (2, 1), (3, False), (4, False),
                           (5, 1), (6, False), (7, False)):
            case = list(args)
            case[index] = bad
            with self.subTest(index=index):
                self.assertFalse(any(c.compose_verdict(*case).values()))
        for index in (1, 2, 3, 4, 5, 6, 7):
            case = list(args)
            case[index] = None
            with self.subTest(missing=index), self.assertRaises(ValueError):
                c.compose_verdict(*case)
        # A failed history gate must not short-circuit validation of later inputs.
        for index in (1, 2, 5):
            case = list(args)
            case[3], case[index] = False, None
            with self.assertRaises(ValueError):
                c.compose_verdict(*case)
        alternate = {**original, 'part_a_pass_code_formula': False}
        verdict = c.compose_verdict(alternate, *args[1:])
        self.assertFalse(verdict['code_formula'])
        self.assertTrue(verdict['gates918_formula'])

    def test_seal_mutation_and_extra_file(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            (root / 'soc_top.odb').write_bytes(b'mock ODB')
            c.write(root / 'seal.json', {'parent_pre_spec_sha256': 'a' * 64,
                    'files': {'soc_top.odb': c.sha(root / 'soc_top.odb')}})
            (root / 'seal.sha256').write_text(c.sha(root / 'seal.json'))
            c.verify_seal(root, 'a' * 64)
            with self.assertRaises(ValueError):
                c.verify_seal(root, 'b' * 64)
            (root / 'unexpected').write_text('new')
            with self.assertRaises(ValueError):
                c.verify_seal(root, 'a' * 64)
            (root / 'unexpected').unlink()
            (root / 'soc_top.odb').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                c.verify_seal(root, 'a' * 64)

    def test_derived_worker_is_bound_to_parent_and_frozen_odb(self):
        import container_exec_i4b as worker
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            frozen = root / 'k1_39'
            (frozen / 'frozen').mkdir(parents=True)
            (frozen / 'frozen/soc_top.odb').write_bytes(b'mock ODB39')
            c.write(frozen / 'clock_clone_spec.json', {'cells': []})
            files = {name: c.sha(frozen / name) for name in ('frozen/soc_top.odb', 'clock_clone_spec.json')}
            parent_sha = 'a' * 64
            c.write(frozen / 'seal.json', {'parent_pre_spec_sha256': parent_sha, 'files': files})
            (frozen / 'seal.sha256').write_text(c.sha(frozen / 'seal.json'))
            parent = {'variants': {'B600': {'target': 600}}}
            derived = {**parent, 'l70_post_insert_allowlist': [], 'parent_pre_spec_sha256': parent_sha,
                'k1_39_seal_sha256': c.sha(frozen / 'seal.json'),
                'k1_base': {'soc_top_odb_sha256': files['frozen/soc_top.odb'],
                            'clock_clone_spec_sha256': files['clock_clone_spec.json']}}
            path = root / 'worker_pre_spec.json'
            c.write(path, derived)
            path.with_suffix('.sha256').write_text(c.sha(path))
            with patch.object(worker, 'INPUT', root), patch.object(worker, 'guard', return_value=(parent, parent_sha)), \
                    patch.dict(os.environ, {}):
                worker.derived_guard()
                self.assertEqual(os.environ['I4B_WORKER_SHA256'], c.sha(path))
                derived['variants'] = {'B600': {'target': 560}}
                c.write(path, derived)
                path.with_suffix('.sha256').write_text(c.sha(path))
                with self.assertRaises(ValueError):
                    worker.derived_guard()

    def test_container_failure_still_checks_hashes(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            output = root / 'output'
            with patch.object(host, 'SCRATCH', root), patch.object(host, 'guarded_spec'), \
                    patch.object(host, 'docker_command', return_value=(['mock-container'], output)), \
                    patch.object(host, '_verify_all_hashes', return_value={'protected_ok': True, 'evidence_ok': True}) as hashes, \
                    patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess(['mock-container'], 9)):
                with self.assertRaisesRegex(ValueError, 'rc=9'):
                    host.run_container('k1-39', {'files': []}, 'a' * 64, root / 'registration')
                hashes.assert_called_once()
            self.assertEqual(c.read(output / 'host_timing.json')['returncode'], 9)
            self.assertFalse((output / 'output-seal.json').exists())

    def test_completed_output_may_not_change(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            (root / 'worker.json').write_text('{}')
            host.output_seal(root, 'a' * 64, create=True)
            host.output_seal(root, 'a' * 64)
            (root / 'worker.json').write_text('{"edited":true}')
            with self.assertRaises(ValueError):
                host.output_seal(root, 'a' * 64)

    def test_history_additions_do_not_exempt_l70(self):
        before = {'instances': {'clkbuf': ['sky130_fd_sc_hd__clkbuf_8', [0, 0], 'R0', 'FIRM'],
                                '_19600_': ['sky130_fd_sc_hd__buf_2', [100, 0], 'R0', 'PLACED']},
                  'terminal_nets': {'clkbuf/A': 'clk', 'clkbuf/X': 'nclk'}}
        after = copy.deepcopy(before)
        after['instances']['ANTENNA_1'] = ['sky130_fd_sc_hd__diode_2', [0, 0], 'R0', 'PLACED']
        after['terminal_nets']['ANTENNA_1/DIODE'] = 'nclk'
        after['instances']['hold1'] = ['sky130_fd_sc_hd__dlygate4sd3_1', [200, 0], 'R0', 'PLACED']
        after['terminal_nets']['hold1/A'] = 'data'
        after['terminal_nets']['hold1/X'] = 'out'
        after['instances']['_19600_'][1][0] += 460
        clone = {'cells': []}
        delta = boundary(before, after, clone)
        self.assertEqual(delta['changes_count'], 3)
        self.assertEqual(delta['xy_moved_count'], 1)
        stats = additions(delta, after, clone)
        self.assertEqual((stats['diode_count'], stats['hold_count'], stats['on_clock_count']), (1, 1, 1))
        self.assertEqual(len(stats['rows']), 2)

    def test_docker_command_is_confined_and_flocked(self):
        for stage in ('k1-39', 'b600', 'b560', 'pin-b600', 'pin-b560'):
            cmd, output = host.docker_command(stage, 'a' * 64, host.REG)
            self.assertEqual(cmd[:4], ['flock', str(c.HOME / '.openlane.lock'), 'docker', 'run'])
            for flag in ('--read-only', '--network=none', '--pull=never'):
                self.assertIn(flag, cmd)
            writable = [value for value in cmd if value.endswith(':rw')]
            self.assertEqual(writable, [str(output) + ':/out:rw'])
            self.assertTrue(output.is_relative_to(host.SCRATCH))
            self.assertEqual(cmd.count(c.IMAGE), 1)
            self.assertNotIn('42-soc-repairantennaspostdrt', ' '.join(cmd))
        with self.assertRaises(ValueError):
            host.docker_command('detailed-route', 'a' * 64, host.REG)

    def test_dry_run_cannot_launch_subprocess(self):
        doc = {'files': []}
        with patch.object(host, 'prepare', return_value=(doc, 'a' * 64, host.REG)), \
                patch.object(host, 'INPUTS', Path('/nonexistent-i4b-inputs')), \
                patch.object(host, 'write') as writer, \
                patch.object(subprocess, 'run', side_effect=AssertionError('Subprocess launched')):
            host.dry_run('all')
            commands = writer.call_args.args[1]['commands']
            self.assertEqual(len(commands), 5)
            self.assertIs(writer.call_args.args[1]['docker_started'], False)

    def test_json_rejects_duplicate_and_nan(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            path = Path(temp) / 'bad.json'
            for content in ('{"sha": 1, "sha": 2}', '{"value": NaN}'):
                path.write_text(content)
                with self.assertRaises(ValueError):
                    c.read(path)

    def test_failed_pipeline_reports_missing_values_as_null(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            with patch.object(host, 'SCRATCH', root), patch.object(host, 'INPUTS', root / 'inputs'), \
                    patch.object(host, '_verify_all_hashes', return_value={'protected_ok': True, 'evidence_ok': True}):
                result = host.report('a' * 64, [{'stage': 'k1-39', 'error': 'mock failure'}])
            self.assertEqual(set(result['results']), {'K1_39', 'B600', 'B560'})
            self.assertFalse(result['pipeline_complete_valid'])
            self.assertIsNone(result['selected'])
            for row in result['results'].values():
                self.assertIsNone(row['offline_screen_pass'])
                self.assertIsNone(row['pin_access'])
            self.assertIn('null — CHƯA KIỂM', (root / 'results.md').read_text())

    def test_snapshot_openlane_load_file_contract(self):
        import container_exec_i4b as worker
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            (root / 'remap').mkdir()
            c.write(root / 'remap/placement.json', {'x': ['buf', [1, 2], 'R0', 'FIRM', False]})
            (root / 'mock.odb').write_bytes(b'ODB')
            c.write(root / 'state.json', {'odb': str(root / 'mock.odb')})
            calls = []

            class Base:
                @classmethod
                def get_all_config_variables(cls):
                    return [types.SimpleNamespace(name=n) for n in ('DESIGN_NAME', 'PDK_ROOT', 'DESIGN_DIR')]

                @classmethod
                def load(cls, config_path, state_path, *, pdk_root):
                    self.assertIsInstance(config_path, str)
                    filtered = c.read(config_path)
                    self.assertEqual(filtered['DESIGN_NAME'], 'soc_top')
                    self.assertNotIn('UNRELATED', filtered)
                    calls.append((config_path, state_path, pdk_root))
                    return cls()

                def start(instance, *, step_dir):
                    dest = Path(step_dir)
                    dest.mkdir()
                    (dest / 'placement.tsv').write_text('x\tbuf\t1\t2\tR0\tFIRM\t0\n')

            module = types.ModuleType('openlane.steps.openroad')
            module.GlobalRouting = Base
            cfg = {'DESIGN_NAME': 'soc_top', 'PDK_ROOT': '/pdk', 'DESIGN_DIR': '/out/runtime', 'UNRELATED': 42}
            with patch.dict(sys.modules, {'openlane.steps.openroad': module}), \
                    patch.object(worker, 'step_config', return_value=cfg), patch.object(worker, 'guard'):
                worker.snapshot_read_current(root / 'state.json', root / 'read-current')
            self.assertEqual(len(calls), 1)
            self.assertTrue(c.read(root / 'read-current/comparison.json')['pass'])

    def test_candidate_has_no_post_insert_repair(self):
        import container_exec_i4b as worker
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            inp = root / 'inputs'
            mapping_rows = mapping()
            c.write(inp / 'k1_39/final/remap/mapping.json', mapping_rows)
            c.write(inp / 'k1_base/clock_clone_spec.json', {'cells': []})
            c.write(inp / 'k1_39/initial/remap/original_masters.json', {})
            dest = root / 'output'
            dest.mkdir()
            observed = []

            def odb(request, mode, label):
                observed.append(mode)
                if mode == 'insert':
                    c.write(Path(request['output']) / 'insertion.json', {
                        'mapping': mapping_rows, 'views': c.views(Path(request['output'])),
                        'buffers': [], 'swaps': [], 'pass2_converged': False, 'pass2_rounds': 3})
                if mode == 'sta-incremental':
                    out = Path(request['output'])
                    out.mkdir(parents=True)
                    (out / 'sta.stdout.log').write_text(
                        '[INFO GRT-0096] Final congestion report:\nTotal 1 1 0.0% 0 / 0 / 0\n')

            def step(step_id, state_path, output):
                self.assertEqual(step_id, 'OpenROAD.CheckAntennas')
                c.write(output / 'state_out.json', {'metrics': {'route__antenna_violation__count': 0}})
                return output / 'state_out.json'

            with patch.object(worker, 'OUT', dest), patch.object(worker, 'INPUT', inp), \
                    patch.object(worker, 'derived_guard', return_value=({'variants': {'B600': {}}}, 'a' * 64)), \
                    patch.object(worker, 'config', return_value={}), \
                    patch.object(worker, 'phase_plan', return_value={}), \
                    patch.object(worker, 'call_odb', side_effect=odb), \
                    patch.object(worker, 'step_config'), patch.object(worker, 'audit'), \
                    patch.object(worker, 'standard_step', side_effect=step), \
                    patch.dict(os.environ, {'I4B_PRE_SPEC_SHA256': 'b' * 64}):
                worker.candidate('B600')
            self.assertEqual(observed, ['insert', 'sta-incremental', 'sta-incremental',
                                        'sta-incremental', 'd36-equivalence'])
            self.assertEqual(c.read(dest / 'job_done.json')['grt_overflow_max'], 0)


def run_tests():
    checks = host.SCRATCH / 'checks'
    checks.mkdir(parents=True, exist_ok=True)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Contracts)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    inherited = {}
    tmp = checks / 'tmp'
    tmp.mkdir(exist_ok=True)
    for name in ('evaluate_fix4_i4.py', 'insert_fix4_i4.py'):
        proc = subprocess.run([sys.executable, '-B', str(HERE / name), '--self-test'],
                 capture_output=True, text=True, check=True,
                 env={**os.environ, 'TMPDIR': str(tmp), 'PYTHONDONTWRITEBYTECODE': '1'})
        inherited[name] = json.loads(proc.stdout)
    doc = {'new_test_methods': result.testsRun, 'new_test_failures': len(result.failures),
           'new_test_errors': len(result.errors), 'inherited': inherited, 'EDA_started': False}
    c.write(checks / 'selftest.json', doc)
    print(json.dumps(doc, indent=2))
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == '__main__':
    run_tests()
