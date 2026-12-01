#!/usr/bin/env python3
"""Production-path positive/negative tests for the frozen v2 rules and runner."""
from __future__ import annotations
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import evaluate_fix4_v2 as e
import fix4_i5b_common as c
import run_fix4_i5b as runner


def audit(instances=None, terms=None):
    return {'instances': instances or {}, 'terminal_nets': terms or {}}


def clone_control():
    cells = [{'instance': 'k' + str(i), 'child_net': 'clk' + str(i),
              'parent_net': 'clk', 'root_group': 'root' + str(i % 4)} for i in range(11)]
    instances = {r['instance']: ['sky130_fd_sc_hd__clkbuf_8', [i * 1000, 0], 'MY', 'PLACED']
                 for i, r in enumerate(cells)}
    terms = {}
    for r in cells:
        terms[r['instance'] + '/A'] = 'clk'
        terms[r['instance'] + '/X'] = r['child_net']
    return audit(instances, terms), {'cells': cells}


def whitelist():
    return {'logic': [{'pin': f's{i}/Y', 'master': 'sky130_fd_sc_hd__nor2_1'} for i in range(15)]}


def raw():
    return {'tt_rise_latency_ns': 3, 'nom_ss_leaf_latency_max_ns': 7,
            'skew_delta_max_vs_d39_ns': .2, 'latency_delta_code_max_vs_d39_ns': .5,
            'latency_delta_gates918_max_vs_d39_ns': .5, 'setup_min_ns': 4,
            'hold_min_ns': .02, 'tt_setup_ns': 12, 'tt_hold_ns': .15,
            'ff_hold_ns': .035, 'ss_resetn_hold_ns': .30}


def r6_args():
    metrics = {k: 0 for k in ('coverage_missing', 'marker_hash_errors', 'placement_errors',
               'pg_errors', 'topology_errors', 'equivalence_errors', 'guide_annotation_errors')}
    grt = {k: {'new_non_exception_count': 0} for k in ('vs_k1', 'vs_base_d39')}
    zero = {'zero_margin_residual_upper_slew': 60, 'zero_margin_residual_upper_cap': 60,
            'zero_margin_reduction_slew': 150, 'zero_margin_reduction_cap': 150, 'model_new_v': 0,
            'macro_summary': {k: 51 for k in ('total', 'env_pass', 'stub_le_25', 'cap_le_018')}}
    job = {'grt_overflow_by_corner': {k: 0 for k in c.CORNERS}, 'pass2_converged': True}
    return metrics, raw(), grt, zero, job


class RulesTests(unittest.TestCase):
    def test_r1_background_identical(self):
        ca = audit({'base': ['cell', [1000, 2000], 'R0', 'PLACED']})
        self.assertTrue(e.rule_r1(ca, copy.deepcopy(ca), whitelist(), [])['pass'])

    def test_r1_background_shift_046_um(self):
        ca = audit({'base': ['cell', [1000, 2000], 'R0', 'PLACED']})
        aa = copy.deepcopy(ca)
        aa['instances']['base'][1][0] += 460  # sky130: 1000 DBU/um
        result = e.rule_r1(ca, aa, whitelist(), [])
        self.assertFalse(result['pass'])
        self.assertEqual(result['differences'][0]['after'][1][0], 1460)

    def test_r1_missing_or_rotated_cell(self):
        ca = audit({'base': ['cell', [0, 0], 'R0', 'FIRM']})
        self.assertFalse(e.rule_r1(ca, audit(), whitelist(), [])['pass'])
        aa = copy.deepcopy(ca)
        aa['instances']['base'][2] = 'MY'
        self.assertFalse(e.rule_r1(ca, aa, whitelist(), [])['pass'])

    def test_r1_exact_whitelist_swap(self):
        ca = audit({'s0': ['sky130_fd_sc_hd__nor2_1', [0, 0], 'R0', 'PLACED']})
        aa = audit({'s0': ['sky130_fd_sc_hd__nor2_2', [0, 0], 'R0', 'FIRM']})
        swap = {'instance': 's0', 'before': ca['instances']['s0'][0], 'after': aa['instances']['s0'][0],
                'site': {'x': 0, 'y': 0, 'orient': 'R0'},
                'function_proofs': [{'before': ['!A&!B'], 'after': ['!A&!B']}] * 3}
        self.assertTrue(e.rule_r1(ca, aa, whitelist(), [swap])['pass'])
        aa['instances']['s0'][1][0] += 460
        self.assertFalse(e.rule_r1(ca, aa, whitelist(), [swap])['pass'])

    def test_r2_registered_buffer(self):
        ca, clone = clone_control()
        aa = copy.deepcopy(ca)
        aa['instances']['T052_buf_1'] = ['sky130_fd_sc_hd__buf_2', [0, 0], 'R0', 'FIRM']
        aa['terminal_nets'].update({'T052_buf_1/A': 'data', 'T052_buf_1/X': 'T052_buf_1_out'})
        rows = [{'instance': 'T052_buf_1', 'master': 'sky130_fd_sc_hd__buf_2'}]
        self.assertTrue(e.rule_r2(ca, aa, clone, rows)['pass'])

    def test_r2_added_cell_outside_categories(self):
        ca, clone = clone_control()
        aa = copy.deepcopy(ca)
        aa['instances']['unexpected'] = ['sky130_fd_sc_hd__and2_1', [0, 0], 'R0', 'FIRM']
        aa['terminal_nets']['unexpected/A'] = 'data'
        result = e.rule_r2(ca, aa, clone, [])
        self.assertFalse(result['pass'])
        self.assertEqual(result['unapproved'][0]['instance'], 'unexpected')

    def test_r2_diode_requires_registered_provenance_and_clock_report(self):
        ca, clone = clone_control()
        aa = copy.deepcopy(ca)
        aa['instances']['d'] = [c.DIODE, [0, 0], 'R0', 'FIRM']
        aa['terminal_nets']['d/DIODE'] = 'clk'
        self.assertFalse(e.rule_r2(ca, aa, clone, [])['pass'])
        row = {'instance': 'd', 'master': c.DIODE, 'net': 'clk', 'producer': 'OpenROAD.RepairAntennas'}
        result = e.rule_r2(ca, aa, clone, [], [row])
        self.assertTrue(result['pass'])
        self.assertEqual(len(result['clock_diodes']), 1)

    def test_r2_hold_producer(self):
        ca, clone = clone_control()
        aa = copy.deepcopy(ca)
        aa['instances']['hold1'] = ['sky130_fd_sc_hd__dlygate4sd3_1', [0, 0], 'R0', 'FIRM']
        aa['terminal_nets'].update({'hold1/A': 'a', 'hold1/X': 'b'})
        row = {'instance': 'hold1', 'master': 'sky130_fd_sc_hd__dlygate4sd3_1',
               'producer': 'OpenROAD.ResizerTimingPostGRT', 'signal_nets': ['a', 'b']}
        self.assertTrue(e.rule_r2(ca, aa, clone, [], [], [row])['pass'])
        row['producer'] = 'unregistered'
        self.assertFalse(e.rule_r2(ca, aa, clone, [], [], [row])['pass'])

    def test_r3_raw_clock_00300004(self):
        tables = {(co, edge): {f'p{i}': 0.0 for i in range(3001)}
                  for co in c.CORNERS for edge in ('rise', 'fall')}
        aa = copy.deepcopy(tables)
        aa[(c.CORNERS[0], 'rise')]['p0'] = .03
        self.assertTrue(e.rule_r3(tables, aa, {'p0'}, raw())['pass'])
        aa[(c.CORNERS[0], 'rise')]['p0'] = .0300004
        self.assertFalse(e.rule_r3(tables, aa, {'p0'}, raw())['pass'])

    def test_r3_missing_leaf_and_nan_and_absolute_latency(self):
        tables = {(co, edge): {f'p{i}': 0.0 for i in range(3001)}
                  for co in c.CORNERS for edge in ('rise', 'fall')}
        aa = copy.deepcopy(tables)
        aa[(c.CORNERS[0], 'rise')].pop('p0')
        with self.assertRaises(ValueError):
            e.rule_r3(tables, aa, {'p1'}, raw())
        values = raw()
        values['latency_delta_gates918_max_vs_d39_ns'] = .5000004
        self.assertFalse(e.rule_r3(tables, tables, {'p0'}, values)['pass'])
        values['latency_delta_gates918_max_vs_d39_ns'] = float('nan')
        with self.assertRaises(ValueError):
            e.rule_r3(tables, tables, {'p0'}, values)

    def test_r4_subset_and_new_antenna_net(self):
        protocol = {'routing': 'same'}
        self.assertTrue(e.rule_r4({'old1', 'old2'}, {'old1'}, protocol, protocol)['pass'])
        result = e.rule_r4({'old1', 'old2'}, {'old1', 'new'}, protocol, protocol)
        self.assertFalse(result['pass'])
        self.assertEqual(result['new_nets'], ['new'])
        self.assertEqual(result['resolved_nets'], ['old2'])

    def test_r4_protocol_mismatch(self):
        with self.assertRaises(ValueError):
            e.rule_r4({'old'}, {'old'}, {'stage': 38}, {'stage': 'auxiliary'})

    def test_r4_report_only_actual_violations(self):
        with tempfile.TemporaryDirectory(dir=c.SCRATCH) as td:
            path = Path(td) / 'antenna.rpt'
            path.write_text('Net: good\n ratio 1\nNet: bad\n ratio 3 (VIOLATED)\n')
            self.assertEqual(e.antenna_nets(path), {'bad'})

    def test_r5_k1_cells_compared_to_control(self):
        ca, clone = clone_control()
        self.assertTrue(e.rule_r5(ca, ca, {'buffers': []}, clone)['pass'])
        aa = copy.deepcopy(ca)
        aa['instances']['k2'][3] = 'FIRM'
        self.assertFalse(e.rule_r5(ca, aa, {'buffers': []}, clone)['pass'])

    def test_r5_eco_wrong_terminal(self):
        ca, clone = clone_control()
        aa = copy.deepcopy(ca)
        aa['instances']['T052_buf_1'] = ['buf', [0, 0], 'R0', 'FIRM']
        aa['terminal_nets'].update({'T052_buf_1/A': 'a', 'T052_buf_1/X': 'wrong'})
        row = {'instance': 'T052_buf_1', 'master': 'buf', 'site': {'x': 0, 'y': 0, 'orient': 'R0'},
               'input_net': 'a', 'output_net': 'b', 'load_nets': {}}
        self.assertFalse(e.rule_r5(ca, aa, {'buffers': [row]}, clone)['pass'])

    def test_r6_all_gates_positive(self):
        self.assertTrue(e.rule_r6(*r6_args())['pass'])

    def test_r6_every_gate_negative(self):
        args = r6_args()
        for key in args[0]:
            changed = copy.deepcopy(args)
            changed[0][key] = 1
            self.assertFalse(e.rule_r6(*changed)['pass'], key)
        for key in ('setup_min_ns', 'hold_min_ns', 'tt_setup_ns', 'tt_hold_ns', 'ff_hold_ns', 'ss_resetn_hold_ns'):
            changed = copy.deepcopy(args)
            changed[1][key] -= .0000004
            self.assertFalse(e.rule_r6(*changed)['pass'], key)
        for ref in args[2]:
            changed = copy.deepcopy(args)
            changed[2][ref]['new_non_exception_count'] = 1
            self.assertFalse(e.rule_r6(*changed)['pass'], ref)
        for key in ('zero_margin_residual_upper_slew', 'zero_margin_residual_upper_cap', 'model_new_v'):
            changed = copy.deepcopy(args)
            changed[3][key] += 1
            self.assertFalse(e.rule_r6(*changed)['pass'], key)
        for key in ('zero_margin_reduction_slew', 'zero_margin_reduction_cap'):
            changed = copy.deepcopy(args)
            changed[3][key] -= 1
            self.assertFalse(e.rule_r6(*changed)['pass'], key)
        for key in args[3]['macro_summary']:
            changed = copy.deepcopy(args)
            changed[3]['macro_summary'][key] = 50
            self.assertFalse(e.rule_r6(*changed)['pass'], key)
        for co in c.CORNERS:
            changed = copy.deepcopy(args)
            changed[4]['grt_overflow_by_corner'][co] = 1
            self.assertFalse(e.rule_r6(*changed)['pass'], co)

    def test_r6_fail_does_not_hide_missing_measurement(self):
        args = r6_args()
        args[0]['topology_errors'] = 1
        args[3]['macro_summary']['total'] = 50
        args[3]['macro_summary']['cap_le_018'] = None
        with self.assertRaises(ValueError):
            e.rule_r6(*args)

    def test_registration_hash_rules_and_preview(self):
        with tempfile.TemporaryDirectory(dir=c.SCRATCH) as td:
            path = Path(td) / 'pre_spec.json'
            doc = {'rules_sha256': c.RULES_SHA, 'repair_policy': c.POLICY,
                   'variants': dict.fromkeys(c.VARIANTS), 'files': [], 'host_only_files': [],
                   'registration_mode': 'dry-run-preview'}
            c.write(path, doc)
            digest = c.sha(path)
            path.with_suffix('.sha256').write_text(digest)
            self.assertEqual(c.registration_guard(path, digest), doc)
            with self.assertRaises(ValueError):
                c.registration_guard(path, digest, execution=True)
            doc['rules_sha256'] = '0' * 64
            c.write(path, doc)
            digest = c.sha(path)
            path.with_suffix('.sha256').write_text(digest)
            with self.assertRaises(ValueError):
                c.registration_guard(path, digest)

    def test_docker_commands_only_scratch_writable(self):
        for stage in ('control-antenna', 'b600-ar', 'b560-ar', 'pin-b600-ar'):
            cmd, output = runner.docker_command(stage, 'f' * 64, c.SCRATCH / 'registration')
            self.assertEqual(cmd[:3], ['flock', str(c.HOME / '.openlane.lock'), 'docker'])
            self.assertIn('--read-only', cmd)
            self.assertIn('--network=none', cmd)
            writable = [v for v in cmd if v.endswith(':rw')]
            self.assertEqual(writable, [str(output) + ':/out:rw'])
            self.assertTrue(output.is_relative_to(c.SCRATCH))

    def test_replay_globals_resolve(self):
        import builtins
        import dis
        import repair_eco_i5b as repair
        for fn in (repair.repair, repair.insert_diode, repair.sta_incremental_worker):
            missing = {i.argval for i in dis.get_instructions(fn) if i.opname == 'LOAD_GLOBAL'
                       and i.argval not in fn.__globals__ and not hasattr(builtins, i.argval)}
            self.assertEqual(missing, set(), fn.__name__)

    def test_control_replay_keeps_initial_guide_and_rejects_empty_candidate(self):
        from repair_eco_i5b import prepare_replay_guide
        with tempfile.TemporaryDirectory(dir=c.SCRATCH) as td:
            root = Path(td)
            initial = root / 'initial.guide'
            initial.write_text('full GRT control guide')
            prepare_replay_guide([], True, initial, root)
            self.assertEqual((root / 'fresh.guide').read_bytes(), initial.read_bytes())
            with self.assertRaises(ValueError):
                prepare_replay_guide([], False, initial, root)
            prepare_replay_guide([{'op': 'insert_diode'}], False, initial, root)
            self.assertFalse(initial.exists())

    def test_seal_rejects_modified_or_added_output(self):
        with tempfile.TemporaryDirectory(dir=c.SCRATCH) as td:
            root = Path(td)
            (root / 'data').write_text('sealed')
            c.output_seal(root, 'parent', create=True)
            c.output_seal(root, 'parent')
            (root / 'extra').write_text('unregistered')
            with self.assertRaises(ValueError):
                c.output_seal(root, 'parent')


if __name__ == '__main__':
    c.SCRATCH.mkdir(exist_ok=True)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RulesTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    c.write(c.SCRATCH / 'checks/selftest.json', {'tests': result.testsRun,
            'failures': len(result.failures), 'errors': len(result.errors), 'success': result.wasSuccessful()})
    raise SystemExit(0 if result.wasSuccessful() else 1)
