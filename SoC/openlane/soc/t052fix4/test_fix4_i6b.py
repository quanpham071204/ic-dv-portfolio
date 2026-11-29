#!/usr/bin/env python3
"""Offline production-path tests; no EDA executable or Docker is invoked."""
from __future__ import annotations

import copy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fix4_i6b_common as c
import evaluate_fix4_v3 as e
import run_fix4_i6b as runner


def report_text(net='eco', violated=False):
    return ('Net: ' + net + '\n  Pin: load/A (cell)\n    Layer: met1\n'
            '      Partial area ratio: 400.00\n      Required ratio: 400.00 (Side area)' +
            (' (VIOLATED)' if violated else '') + '\n')


def insertion_fixture():
    before = {'terminal_nets': {'driver/X': 'root0', 'load/A': 'root0', 'swap/A': 'upstream',
                               'swap/X': 'root0'}}
    before['terminal_nets'].update({f'other{i}/A': f'root{i}' for i in range(1, 320)})
    after = copy.deepcopy(before)
    after['terminal_nets'].update({'load/A': 'T052_buf_1_out', 'T052_buf_1/A': 'root0',
                                   'T052_buf_1/X': 'T052_buf_1_out'})
    ins = {'mapping': [{'anchor': f'a{i}', 'branch': f'root{i}'} for i in range(320)],
           'buffers': [{'instance': 'T052_buf_1', 'input_net': 'root0', 'output_net': 'T052_buf_1_out',
                        'load_nets': {'load/A': 'T052_buf_1_out'}}], 'swaps': [{'instance': 'swap'}],
           'eco_journal': [{'op': 'insert_buffer', 'instance': 'T052_buf_1',
                            'input_net': 'root0', 'output_net': 'T052_buf_1_out'}]}
    return ins, before, after


def measurement_fixture(root):
    guide = root / 'input.guide'
    guide.write_text('eco\n(\n0 0 100 100 met1\n)\nbackground\n(\n0 0 100 100 met1\n)\n')
    segment_text = 'eco\n(\n0 0 met1 100 0 met1\n)\nbackground\n(\n0 0 met1 100 0 met1\n)\n'
    for name in ('before.segments', 'after.segments'):
        (root / name).write_text(segment_text)
    (root / 'antenna-all.rpt').write_text(report_text() + report_text('background', True))
    parsed = c.parse_antenna_report(root / 'antenna-all.rpt')
    c.write(root / 'report-sections.json', parsed)
    c.write(root / 'config.json', {'routing': 'source_config'})
    (root / 'commands.tcl').write_text('read_guides {input.guide}\ncheck_antennas -verbose -report_file {antenna-all.rpt}\n')
    native = c.parse_geometry(root / 'before.segments', segments=True)
    c.write(root / 'route-invariance.json', {'all_routes_equal': True,
        'outside_target_route_count': 1,
        'outside_target_routes_sha256': c.digest_object({'background': native['background']}),
        'all_routes_sha256': c.digest_object(native), 'temporary_wires_removed': True,
        'source_files_unchanged': True})
    plan = {'target_nets': ['eco'], 'view_sha256': {'odb': 'source'},
            'guide_sha256': c.sha(guide), 'host_guide': str(guide)}
    doc = {'measurements': {'B600': plan}, 'frozen_utc': '2026-11-30T00:00:00+00:00'}
    result = {'complete': True, 'name': 'B600', 'parent_pre_spec_sha256': 'parent',
        'rules_sha256': c.RULES_SHA, 'measured_utc': '2026-11-30T00:01:00+00:00',
        'policy': c.POLICY, 'source_view_sha256': {'odb': 'source'}, 'guide_sha256': c.sha(guide),
        'target_nets': ['eco'], 'targets_sha256': c.digest_object(['eco']),
        'live_net_names': ['eco', 'background'], 'values': {'eco': False},
        'missing_nets': [], 'violating_nets': [], 'background_violating_nets': ['background'],
        'all_violating_count': 1, 'artifacts': {}}
    refresh_fixture(root, result)
    return doc, result


def refresh_fixture(root, result):
    result['artifacts'] = {n: c.sha(root / n) for n in ('config.json', 'antenna-all.rpt',
        'report-sections.json', 'before.segments', 'after.segments', 'route-invariance.json', 'commands.tcl')}
    c.write(root / 'measurement.json', result)
    c.write(root / 'job_done.json', {'complete': True, 'i6b_parent_sha256': 'parent',
        'name': 'B600', 'measurement_sha256': c.sha(root / 'measurement.json')})


class R4PrimeTests(unittest.TestCase):
    def test_clean_ECO_background_violation_ignored(self):
        r = e.rule_r4_prime(['eco'], {'eco': False}, background_violations=['background'])
        self.assertTrue(r['pass'])
        self.assertEqual(r['background_violating_nets_reference_only'], ['background'])

    def test_one_ECO_violation_fails_even_if_C_also_violates(self):
        self.assertFalse(e.rule_r4_prime(['eco'], {'eco': True})['pass'])

    def test_one_missing_net_is_null_and_FAIL(self):
        r = e.rule_r4_prime(['a', 'b'], {'a': False})
        self.assertFalse(r['pass'])
        self.assertIsNone(r['values']['b'])
        self.assertEqual(r['missing_nets'], ['b'])
        self.assertEqual(r['status'], 'CHƯA KIỂM')

    def test_explicit_null_is_FAIL(self):
        self.assertFalse(e.rule_r4_prime(['eco'], {'eco': None})['pass'])

    def test_invalid_measurement_and_extra_net_rejected(self):
        for values in ({'eco': 0}, {'eco': float('nan')}, {'eco': 'clean'}, {'other': False}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                e.rule_r4_prime(['eco'], values)

    def test_target_set_cannot_be_empty_duplicate_or_unsorted(self):
        for targets in ([], ['a', 'a'], ['b', 'a']):
            with self.subTest(targets=targets), self.assertRaises(ValueError):
                e.rule_r4_prime(targets, {})

    def test_combined_verdict_uses_production_R4_prime(self):
        rules = {k: {'pass': True} for k in ('R1', 'R2', 'R3', 'R5', 'R6')}
        rules['R4_prime'] = e.rule_r4_prime(['eco'], {'eco': False}, background_violations=['bg'])
        self.assertTrue(e.combine_rules(rules))
        rules['R4_prime'] = e.rule_r4_prime(['eco'], {'eco': True})
        self.assertFalse(e.combine_rules(rules))
        rules['R4_prime'] = e.rule_r4_prime(['eco'], {})
        self.assertFalse(e.combine_rules(rules))

    def test_unmeasured_other_rule_never_passes(self):
        rules = {k: {'pass': True} for k in ('R1', 'R2', 'R3', 'R4_prime', 'R5', 'R6')}
        rules['R3']['pass'] = None
        self.assertIsNone(e.combine_rules(rules))


class EvidenceTests(unittest.TestCase):
    def test_derivation_includes_swap_input_cap_and_excludes_unmodified_mapping(self):
        ins, before, after = insertion_fixture()
        r = c.derive_eco_nets(ins, before, after)
        self.assertEqual(r['nets'], ['T052_buf_1_out', 'root0', 'upstream'])
        self.assertEqual(r['background_nets'], ['root0', 'upstream'])

    def test_derivation_rejects_unregistered_new_net(self):
        ins, before, after = insertion_fixture()
        after['terminal_nets']['other1/A'] = 'unexpected'
        with self.assertRaises(ValueError):
            c.derive_eco_nets(ins, before, after)

    def test_derivation_requires_journal_and_lineage(self):
        for mutation in ('journal', 'lineage', 'mapping'):
            ins, before, after = insertion_fixture()
            if mutation == 'journal':
                ins['eco_journal'] = []
            elif mutation == 'lineage':
                ins['eco_journal'][0]['input_net'] = 'upstream'
            else:
                ins['mapping'].pop()
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                c.derive_eco_nets(ins, before, after)

    def test_report_engine_bit_is_not_recalculated_from_rounded_ratio(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'report'
            p.write_text(report_text(violated=True))
            self.assertIs(c.parse_antenna_report(p)['eco']['violated'], True)
            p.write_text(report_text())
            self.assertIs(c.parse_antenna_report(p)['eco']['violated'], False)

    def test_incomplete_empty_or_truncated_section_is_null(self):
        for body in ('Net: eco\n', 'Net: eco\n  Pin: a\n    Layer: met1\n',
                     report_text() + '      Partial area ratio: 2.0\n'):
            with tempfile.TemporaryDirectory() as td:
                p = Path(td) / 'report'
                p.write_text(body)
                self.assertIsNone(c.parse_antenna_report(p)['eco']['violated'])

    def test_nonfinite_duplicate_and_aliased_report_rejected(self):
        for text in (report_text().replace('400.00', 'nan'), report_text() * 2,
                     report_text('bus[0]') + report_text(r'bus\[0\]')):
            with tempfile.TemporaryDirectory() as td:
                p = Path(td) / 'report'
                p.write_text(text)
                with self.assertRaises(ValueError):
                    c.parse_antenna_report(p)

    def test_numeric_words_in_identifiers_are_not_nonfinite_fields(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'report'
            for name in ('sky130_fd_sc_hd__nand3_1', 'sky130_fd_sc_hd__nand2_1',
                         'sky130_fd_sc_hd__nand3b_2', 'info', 'inf', 'infinity', 'nan'):
                for violated in (False, True):
                    with self.subTest(name=name, violated=violated):
                        p.write_text(report_text(name, violated).replace('load/A (cell)',
                            name + '/A (' + name + ')').replace('Layer: met1', 'Layer: ' + name))
                        self.assertIs(c.parse_antenna_report(p)[name]['violated'], violated)

    def test_nonfinite_numeric_fields_rejected_even_when_unpaired(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'report'
            for token in ('nan', 'NaN', '+nan', '-NaN', 'inf', '+inf', '-inf',
                          'Infinity', '+Infinity', '-INFINITY', '1e999'):
                for label in ('Partial area ratio', 'Cumulative area ratio', 'Required ratio',
                              'Gate area', 'Side area'):
                    with self.subTest(token=token, label=label):
                        # Appended fields need not be part of a complete ratio pair.
                        p.write_text(report_text() + '      ' + label + ': ' + token + '\n')
                        with self.assertRaisesRegex(ValueError, 'nonfinite'):
                            c.parse_antenna_report(p)

    def test_paired_nonfinite_ratios_and_invalid_numeric_tokens_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'report'
            for token in ('nan', 'inf', '-inf', 'info', 'nand3', '-1.0'):
                for label in ('Partial area ratio', 'Cumulative area ratio', 'Required ratio'):
                    with self.subTest(token=token, label=label):
                        body = report_text().replace('Partial area ratio', label) if label == \
                            'Cumulative area ratio' else report_text()
                        p.write_text(body.replace(label + ': 400.00', label + ': ' + token))
                        with self.assertRaises(ValueError):
                            c.parse_antenna_report(p)

    def test_finite_numeric_formats_and_area_fields_accepted(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'report'
            for token in ('0', '-0.0', '+4.00e2', '.5', '4E+2'):
                with self.subTest(token=token):
                    p.write_text(report_text().replace('400.00', token) +
                                 '      Gate area: ' + token + '\n')
                    self.assertIs(c.parse_antenna_report(p)['eco']['violated'], False)

    def test_violation_word_in_identifier_is_not_engine_flag(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'report'
            p.write_text(report_text('VIOLATED').replace('(cell)', '(VIOLATED)'))
            self.assertIs(c.parse_antenna_report(p)['VIOLATED']['violated'], False)

    def test_missing_native_route_is_not_a_clean_measurement(self):
        self.assertIsNone(c.measurements_for_targets(['eco'], {'eco': {'violated': False}}, {}, {'eco'})['eco'])

    def test_valid_full_measurement_production_validator(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            doc, _ = measurement_fixture(root)
            result = e.validate_measurement(root, 'B600', doc, 'parent')
            self.assertTrue(e.rule_r4_prime(['eco'], result['values'],
                background_violations=result['background_violating_nets'])['pass'])

    def test_production_validator_rejects_old_measurement(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            doc, result = measurement_fixture(root)
            result['measured_utc'] = '2026-11-29T23:59:59+00:00'
            refresh_fixture(root, result)
            with self.assertRaisesRegex(ValueError, 'Historical'):
                e.validate_measurement(root, 'B600', doc, 'parent')

    def test_production_validator_rejects_route_change_even_with_updated_hash(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            doc, result = measurement_fixture(root)
            p = root / 'after.segments'
            p.write_text(p.read_text().replace('100 0 met1', '200 0 met1'))
            refresh_fixture(root, result)
            with self.assertRaisesRegex(ValueError, 'segments changed'):
                e.validate_measurement(root, 'B600', doc, 'parent')

    def test_production_validator_rejects_artifact_tampering(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            doc, _ = measurement_fixture(root)
            (root / 'antenna-all.rpt').write_text(report_text(violated=True))
            with self.assertRaisesRegex(ValueError, 'artifact changed'):
                e.validate_measurement(root, 'B600', doc, 'parent')

    def test_production_validator_rejects_target_shrink_or_rerouting(self):
        for mutation in ('target', 'reroute'):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                doc, result = measurement_fixture(root)
                if mutation == 'target':
                    result['target_nets'] = []
                else:
                    with (root / 'commands.tcl').open('a') as stream:
                        stream.write('global_route -guide_file {new.guide}\n')
                refresh_fixture(root, result)
                with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                    e.validate_measurement(root, 'B600', doc, 'parent')

    def test_geometry_parser_rejects_alias_or_partial_file(self):
        for text in ('eco\n(\n0 0 1 1 met1\n', 'eco\n(\n)\n',
                     'bus[0]\n(\n0 0 1 1 met1\n)\nbus\\[0\\]\n(\n0 0 1 1 met1\n)\n'):
            with tempfile.TemporaryDirectory() as td:
                p = Path(td) / 'guide'
                p.write_text(text)
                with self.assertRaises(ValueError):
                    c.parse_geometry(p)


class RunnerTests(unittest.TestCase):
    def test_new_registration_hash_rules_and_execution_mode(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'pre_spec.json'
            doc = {'rules_sha256': c.RULES_SHA, 'policy': c.POLICY, 'additional_variants': [],
                   'base_head': c.BASE_HEAD, 'measurements': dict.fromkeys(c.NAMES),
                   'registration_mode': 'dry-run-preview', 'files': [], 'host_only_files': []}
            c.write(path, doc)
            digest = c.sha(path)
            path.with_suffix('.sha256').write_text(digest)
            self.assertEqual(c.registration_guard(path, digest), doc)
            with self.assertRaisesRegex(ValueError, 'Preview'):
                c.registration_guard(path, digest, execution=True)
            doc['rules_sha256'] = '0' * 64
            c.write(path, doc)
            digest = c.sha(path)
            path.with_suffix('.sha256').write_text(digest)
            with self.assertRaisesRegex(ValueError, 'rules changed'):
                c.registration_guard(path, digest)

    def test_report_rejects_unsealed_passing_evaluation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            c.write(root / 'evaluation/current.json', {
                n: {'status': 'MEASURED', 'offline_v3_pass': True} for n in ('B600', 'B560')})
            with patch.object(runner, 'SCRATCH', root):
                runner.report({}, 'parent', [])
            doc = c.read(root / 'results.json')
            self.assertFalse(doc['pipeline_complete_valid'])
            self.assertTrue(all(r['offline_v3_pass'] is None for r in doc['results'].values()))

    def test_worker_and_evaluator_globals_resolve(self):
        import builtins
        import dis
        import container_exec_i6b as worker
        for fn in (worker.guard, worker.measure, worker.main, e.evaluate,
                   e.evaluate_non_antenna, e.validate_measurement):
            missing = {i.argval for i in dis.get_instructions(fn) if i.opname == 'LOAD_GLOBAL'
                       and i.argval not in fn.__globals__ and not hasattr(builtins, i.argval)}
            self.assertEqual(missing, set(), fn.__name__)

    def test_docker_is_locked_readonly_offline_and_only_scratch_rw(self):
        cmd, out = runner.docker_command('B600', 'a' * 64, c.SCRATCH / 'registration')
        self.assertEqual(cmd[:3], ['flock', str(c.HOME / '.openlane.lock'), 'docker'])
        self.assertIn('--read-only', cmd)
        self.assertIn('--network=none', cmd)
        mounts = [cmd[i + 1] for i, token in enumerate(cmd) if token == '--mount']
        rw = [m for m in mounts if not m.endswith(',readonly')]
        self.assertEqual(rw, ['type=bind,src=' + str(out) + ',dst=/out'])
        self.assertTrue(out.is_relative_to(c.SCRATCH))

    def test_unregistered_variant_is_rejected(self):
        with self.assertRaises(ValueError):
            runner.docker_command('B600-ARE', 'a' * 64, c.SCRATCH / 'registration')

    def test_output_seal_rejects_changed_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'data').write_text('original')
            c.output_seal(root, 'parent', create=True)
            (root / 'data').write_text('changed')
            with self.assertRaises(ValueError):
                c.output_seal(root, 'parent')

    def test_hash_checks_attempt_every_independent_guard(self):
        with tempfile.TemporaryDirectory() as td:
            seen = []
            def failure(*args):
                seen.append('inputs')
                raise ValueError('bad hash')
            with patch.object(runner, 'SCRATCH', Path(td)), \
                    patch.object(runner, 'registration_guard', failure), \
                    patch.object(runner, '_verify_all_hashes', lambda *a: seen.append('evidence')), \
                    patch.object(runner, 'verify_prior', lambda: seen.append('prior')):
                with self.assertRaises(ValueError):
                    runner.post_hashes('test', Path(td), 'parent')
            self.assertEqual(seen, ['inputs', 'evidence', 'prior'])

    def test_pipeline_error_invalidates_a_previously_passing_score(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            c.write(root / 'evaluation/current.json', {
                n: {'status': 'MEASURED', 'offline_v3_pass': True} for n in ('B600', 'B560')})
            with patch.object(runner, 'SCRATCH', root):
                runner.report({}, 'parent', ['protected hash changed'])
            doc = c.read(root / 'results.json')
            self.assertFalse(doc['pipeline_complete_valid'])
            self.assertTrue(all(r['offline_v3_pass'] is None for r in doc['results'].values()))

    def test_dry_run_final_hash_error_returns_nonzero_without_Docker(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            doc = {'files': [], 'host_only_files': []}
            with patch.object(runner, 'SCRATCH', root), \
                    patch.object(sys, 'argv', ['runner', '--dry-run']), \
                    patch.object(runner, 'prepare', lambda *a: (doc, 'parent', root)), \
                    patch.object(runner, 'docker_command', lambda *a: (['not-executed'], root)), \
                    patch.object(runner, 'post_hashes', side_effect=ValueError('final hash')), \
                    patch.object(runner.subprocess, 'run', side_effect=AssertionError('No subprocess')):
                self.assertEqual(runner.main(), 1)


if __name__ == '__main__':
    temp_root = c.SCRATCH / 'checks/tmp'
    temp_root.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(temp_root)
    result = unittest.main(exit=False, verbosity=2).result
    # Import the unchanged tests, redirect their explicit temp-directory root,
    # and bypass their __main__ reporter (which writes into the old scratch).
    import test_fix4_i5b as legacy_tests
    with patch.object(legacy_tests.c, 'SCRATCH', c.SCRATCH / 'checks/tmp'), \
            patch.object(legacy_tests.runner, 'SCRATCH', c.SCRATCH / 'checks/tmp'):
        legacy_result = unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromModule(legacy_tests))
    c.write(c.SCRATCH / 'checks/selftest.json', {
        'i6b_tests': result.testsRun, 'legacy_v2_tests': legacy_result.testsRun,
        'errors': len(result.errors) + len(legacy_result.errors),
        'failures': len(result.failures) + len(legacy_result.failures),
        'docker_or_EDA_called': False})
    raise SystemExit(0 if result.wasSuccessful() and legacy_result.wasSuccessful() else 1)
