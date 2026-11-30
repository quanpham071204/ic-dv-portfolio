"""Binding regression, real Tcl exact lookup, native-log and probe isolation guards."""
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fix4_i7b_common as c
import router_api_i7b as api
import repair_eco_i7b as are
import run_fix4_i7b as runner
import probe_i7b as probe


class SwigPyObject:
    """No iterable, len, indexing or empty semantics, as observed in run3."""
    pass


REPORT = '[INFO GRT-0096] Final congestion report:\nTotal 100 90 90.00% 0 / 0 / 0\n'


class Fix3Tests(unittest.TestCase):
    def test_byte_bound_attempt3_fails_with_opaque_STL_and_new_control_completes(self):
        rel = str(HERE.relative_to(runner.REPO) / 'repair_eco_i7b.py')
        source = subprocess.check_output(['git', 'show', 'f456ec95f56a804a3d6acd16cfaf29f6679ec2f7:' + rel], cwd=runner.REPO)
        spec = c.read(runner.REPO / 'AI/T052-fix4-I7B-FIX2-registration/pre_spec.json')
        bound = next(r['sha256'] for r in spec['files'] if r['host'] == str(HERE / 'repair_eco_i7b.py'))
        self.assertEqual(hashlib.sha256(source).hexdigest(), bound)
        original = importlib.util.module_from_spec(importlib.util.spec_from_loader('attempt3_binding', loader=None))
        exec(compile(source, 'attempt3/repair_eco_i7b.py', 'exec'), original.__dict__)
        for worker, fails in ((original, True), (are, False)):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                native = 'net\n(\n0 0 met1 100 0 met1\n)\n'
                gr = SimpleNamespace(getDirtyNets=lambda: SwigPyObject(),
                                     getNetsToRoute=lambda: SwigPyObject())
                design = SimpleNamespace(getBlock=lambda: SimpleNamespace(getNets=lambda: []),
                                         getGlobalRouter=lambda: gr)
                def tcl(_design, command, output):
                    with (root / 'commands.tcl').open('a') as stream:
                        stream.write(command + '\n')
                    if command.startswith('write_global_route_segments '):
                        Path(command.split('{', 1)[1].split('}', 1)[0]).write_text(native)
                    if command.startswith('global_route -end_incremental'):
                        os.write(1, REPORT.encode())
                request = {'output': str(root), 'name': 'C', 'config': {'GRT_OVERFLOW_ITERS': 50},
                           'corner': c.CORNERS[0], 'plan': {}, 'source_views': {}, 'source_guide': 'sealed'}
                with patch.object(worker, 'load_design', return_value=(SimpleNamespace(getDB=lambda: None), design)), \
                     patch.object(worker, 'configure_routes'), patch.object(worker, 'snapshot', return_value={}), \
                     patch.object(worker, 'topology', return_value={}), patch.object(worker, 'terminal_index', return_value={}), \
                     patch.object(worker, 'partition_digest', return_value='same'), patch.object(worker, 'signal_partition'), \
                     patch.object(worker, 'contracted'), patch.object(worker, 'sha', return_value='hash'), \
                     patch.object(worker, 'tcl', side_effect=tcl), patch.object(api, 'tcl', side_effect=tcl):
                    if fails:
                        with self.assertRaisesRegex(TypeError, 'SwigPyObject.*not iterable'):
                            worker.session(request)
                        self.assertFalse((root / 'session-proof.json').exists())
                    else:
                        worker.session(request)
                        self.assertEqual(c.read(root / 'session-proof.json')['empty_reporting_evidence']['native_reroute_messages'], 0)

    def test_opaque_probe_is_reported_as_noniterable_never_empty(self):
        record = probe.describe(SwigPyObject())
        self.assertFalse(record['iterable'])
        self.assertIn('SwigPyObject', record['python_type'])
        self.assertIn('not iterable', record['iteration_error'])
        self.assertNotIn('count', record)
        self.assertEqual(probe.describe(None)['python_type'], 'builtins.NoneType')

    def test_exact_Tcl_selection_handles_bus_names_without_patterns(self):
        chosen = ['rdata[17]', 'escaped[1]'] + ['net' + str(i) for i in range(37)]
        nets = {n: SimpleNamespace(getName=lambda n=n: n, isSpecial=lambda: False,
                                  getSigType=lambda: 'SIGNAL') for n in chosen}
        nets['escaped[1]'].getName = lambda: r'\escaped[1]'
        raw_names = [nets[n].getName() for n in chosen]
        prelude = ['namespace eval ord {}', 'namespace eval grt {}', 'set ::selected {}',
                   'proc ord::get_db_block {} {return block}',
                   'proc block {method name} {return [dict get $::lookup $name]}',
                   'proc grt::add_net_to_route {net} {lappend ::selected [$net getName]}']
        for i, n in enumerate(raw_names):
            prelude += ['dict set ::lookup ' + api.quote(n) + ' n' + str(i),
                        'proc n' + str(i) + ' {method} {return ' + api.quote(n) + '}']
        # Exercise the actual Tcl 8.6 library even on hosts without tclsh.
        import ctypes
        from ctypes.util import find_library
        library = find_library('tcl8.6')
        if library is None:
            self.skipTest('Tcl 8.6 library unavailable')
        lib = ctypes.CDLL(library)
        lib.Tcl_CreateInterp.restype = ctypes.c_void_p
        lib.Tcl_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        lib.Tcl_Eval.restype = ctypes.c_int
        lib.Tcl_GetStringResult.argtypes = [ctypes.c_void_p]
        lib.Tcl_GetStringResult.restype = ctypes.c_char_p
        lib.Tcl_DeleteInterp.argtypes = [ctypes.c_void_p]
        interp = lib.Tcl_CreateInterp()
        def evaluate(command):
            rc = lib.Tcl_Eval(interp, command.encode())
            value = lib.Tcl_GetStringResult(interp).decode()
            self.assertEqual(rc, 0, value)
            return value
        try:
            evaluate('\n'.join(prelude))
            with tempfile.TemporaryDirectory() as td:
                api.select_nets(SimpleNamespace(evalTclString=evaluate), nets, chosen, Path(td))
            self.assertEqual(evaluate('llength $::selected'), '39')
            self.assertEqual([evaluate('lindex $::selected ' + str(i)) for i in range(39)], raw_names)
        finally:
            lib.Tcl_DeleteInterp(interp)

    def test_selection_rejects_incomplete_bridge_and_duplicate_or_special_net(self):
        chosen = ['n' + str(i) for i in range(39)]
        nets = {n: SimpleNamespace(getName=lambda n=n: n, isSpecial=lambda: False,
                                   getSigType=lambda: 'SIGNAL') for n in chosen}
        with patch.object(api, 'tcl', return_value='38'), self.assertRaisesRegex(ValueError, '39 calls'):
            api.select_nets(None, nets, chosen, Path('/tmp'))
        with self.assertRaisesRegex(ValueError, '39-net'):
            api.select_nets(None, nets, chosen[:-1] + [chosen[0]], Path('/tmp'))
        nets[chosen[0]].isSpecial = lambda: True
        with self.assertRaisesRegex(ValueError, 'Invalid isolated'):
            api.select_nets(None, nets, chosen, Path('/tmp'))

    def test_dirty_report_and_absent_congestion_fail_before_proof(self):
        for value in ('', REPORT + '[INFO GRT-0009] rerouting 39 nets.\n',
                      REPORT + '[INFO GRT-0009] rerouting 0 nets.\n', REPORT + 'rerouting hidden\n'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                api.empty_report_guard(value)
        api.empty_report_guard(REPORT)

    def test_native_stdout_capture_restores_descriptor_even_on_Tcl_failure(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            before = os.fstat(1)
            def fail(*args):
                os.write(1, b'partial native message\n')
                raise ValueError('Tcl failed')
            with patch.object(api, 'tcl', side_effect=fail), self.assertRaisesRegex(ValueError, 'Tcl failed'):
                api.empty_report(None, root, 50)
            self.assertEqual(os.fstat(1), before)
            self.assertIn('partial native message', (root / 'empty-report.log').read_text())

    def test_probe_deadline_includes_kill_and_keeps_RO_network_and_output_scope(self):
        cmd, output = runner.docker_command('probe', 'parent', runner.FROZEN)
        self.assertEqual(output, c.SCRATCH / 'probe-container')
        for token in ('800s', '--kill-after=10s', '--read-only', '--network=none', '--probe', 'PYTHONUNBUFFERED=1'):
            self.assertIn(token, cmd)
        self.assertNotIn('--name C', ' '.join(cmd))
        mounts = [cmd[i + 1] for i, token in enumerate(cmd) if token == '--mount']
        self.assertEqual(len([x for x in mounts if not x.endswith(',readonly')]), 1)
        self.assertLessEqual(c.RUNTIME['probe_timeout_s'] + c.RUNTIME['kill_grace_s'], 900)

    def test_probe_stage_does_not_run_candidate_score_or_write_verdict_even_on_failure(self):
        for fail in (False, True):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                with patch.object(runner, 'SCRATCH', root), patch.object(runner, 'prepare',
                     return_value=({'attempt': 4}, 'parent', root / 'reg')), \
                     patch.object(runner, 'post_hashes'), patch.object(runner, 'run_probe',
                     side_effect=ValueError('native probe failed') if fail else None) as run, \
                     patch.object(runner, 'run_container') as candidate, patch.object(runner, 'score') as score, \
                     patch.object(runner, 'report') as report, patch.object(sys, 'argv', ['runner', '--stage', 'probe']):
                    self.assertEqual(runner.main(), int(fail))
                    run.assert_called_once()
                    candidate.assert_not_called()
                    score.assert_not_called()
                    report.assert_not_called()
                    self.assertFalse((root / 'results.json').exists())

    def test_probe_seal_rejects_wrong_parent_false_noverdict_and_tampered_native_files(self):
        for change in ('none', 'parent', 'no_verdict', 'tamper'):
            with tempfile.TemporaryDirectory() as td:
                scratch = Path(td)
                root = scratch / 'probe-container'
                complete = {'parent_pre_spec_sha256': 'parent', 'compatibility_complete': True,
                            'modes': ['binding', 'end-to-end'], 'corner': c.SS,
                            'RAM_ECO': True, 'no_persisted_ODB': True, 'no_verdict': True, 'end_to_end_complete': True}
                if change == 'parent':
                    complete['parent_pre_spec_sha256'] = 'other'
                if change == 'no_verdict':
                    complete['no_verdict'] = False
                c.write(root / 'probe/complete.json', complete)
                c.output_seal(root, 'parent', create=True)
                if change == 'tamper':
                    (root / 'probe/complete.json').write_text('tampered')
                with patch.object(runner, 'SCRATCH', scratch):
                    if change == 'none':
                        runner.verify_probe('parent')
                    else:
                        with self.assertRaises(ValueError):
                            runner.verify_probe('parent')

    def test_output_validation_rejects_dirty_native_report_even_if_routes_equal(self):
        import test_fix4_i7b as fixtures
        import evaluate_fix4_i7b as evaluator
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / 'C'
            doc = fixtures.control_fixture(root)
            evaluator.validate_output(root, 'C', doc, 'parent')
            path = root / 'sta' / c.CORNERS[0] / 'empty-report.log'
            path.write_text(REPORT + '[INFO GRT-0009] rerouting 1 nets.\n')
            with self.assertRaisesRegex(ValueError, 'dirty-net reroute'):
                evaluator.validate_output(root, 'C', doc, 'parent')

    def test_all_refuses_before_candidate_when_probe_missing(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with patch.object(runner, 'SCRATCH', root), patch.object(runner, 'prepare',
                 return_value=({'attempt': 4}, 'parent', root / 'reg')), patch.object(runner, 'post_hashes'), \
                 patch.object(runner, 'report'), patch.object(runner, 'run_container') as candidate, \
                 patch.object(sys, 'argv', ['runner', '--stage', 'all']):
                self.assertEqual(runner.main(), 1)
                candidate.assert_not_called()

    def test_attempt3_archive_preserves_C_binding_failure_and_rejects_wrong_stage(self):
        import archive_fix4_i7b_fix3 as archive
        for valid in (False, True):
            with tempfile.TemporaryDirectory() as td:
                home = Path(td)
                scratch, dest = home / 'scratch', home / 'attempt-3'
                pre = scratch / 'registration/pre_spec.json'
                c.write(pre, {'plan': {}, 'files': []})
                parent = c.sha(pre)
                pre.with_suffix('.sha256').write_text(parent + '  pre_spec.json\n')
                control = scratch / 'outputs/C'
                sta = control / 'sta/nom_tt_025C_1v80'
                c.write(control / 'host_timing.json', {'returncode': 1})
                c.write(control / 'started.json', {'parent_pre_spec_sha256': parent})
                c.write(sta / 'sta.request.json', {'parent_pre_spec_sha256': parent, 'plan': {}, 'name': 'C'})
                (sta / 'sta.stderr.log').write_text("gr.getDirtyNets()\nTypeError: 'SwigPyObject' object is not iterable\n" if valid else 'GRT-0226')
                c.write(scratch / 'results.json', {'parent_pre_spec_sha256': parent, 'errors': ['C failed'],
                    'pipeline_complete_valid': False, 'results': {'B600-ARE': {'offline_v3_pass': None}}})
                (scratch / '.runner.lock').touch()
                log = home / 'soc-teleport-logs/T052-I7B-run3.log'
                log.parent.mkdir()
                log.write_bytes(b'original run3\n')
                original = c.tree_files(scratch)
                with patch.object(archive, 'SCRATCH', scratch), patch.object(archive, 'HOME', home), \
                     patch.object(archive, 'REPO', home / 'repo'), patch.object(archive, 'ATTEMPT3_SHA', parent):
                    if not valid:
                        with self.assertRaisesRegex(ValueError, 'Unexpected native binding'):
                            archive.archive(dest, activate=True)
                        self.assertFalse(dest.exists())
                    else:
                        doc = archive.archive(dest, activate=True)
                        self.assertEqual(doc['status'], 'FAIL_BINDING')
                        self.assertEqual(c.tree_files(dest / 'raw'), original)
                        self.assertEqual(c.tree_files(dest / 'original-active'), original)
                        (dest / 'raw/results.json').write_text('tampered')
                        with self.assertRaisesRegex(ValueError, 'bytes changed'):
                            archive.verify_archive(dest)


if __name__ == '__main__':
    unittest.main(verbosity=2)
