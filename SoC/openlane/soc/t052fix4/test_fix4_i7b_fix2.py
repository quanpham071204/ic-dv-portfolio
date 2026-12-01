#!/usr/bin/env python3
"""Attempt 2 lifecycle regression and attempt 3 routing/deadline contracts."""
import copy
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fix4_i7b_common as c
import repair_eco_i7b as are
import container_exec_i7b as container
import run_fix4_i7b as runner
import runtime_i7b as runtime
import router_api_i7b as api
import test_fix4_i7b as oldtests


class Fix2Tests(unittest.TestCase):
    def test_splice_retains_every_background_byte_and_exact_selected_set(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            original = 'bg\n(\n  0 0 1 2 met1\n)\neco\n(\n0 0 3 4 met1\n)\n'
            selected = 'eco\n(\n1 2 7 8 met2\n)\n'
            (root / 'old').write_text(original)
            (root / 'new').write_text(selected)
            c.splice_guides(root / 'old', root / 'new', ['eco'], root / 'merged')
            self.assertEqual(c.guide_blocks(root / 'old')['bg'], c.guide_blocks(root / 'merged')['bg'])
            for value, scope in ((selected, []), (selected, ['eco', 'eco']),
                                 (selected.replace('eco', 'other'), ['eco']),
                                 (selected + 'bg\n(\n0 0 1 2 met1\n)\n', ['eco'])):
                (root / 'new').write_text(value)
                with self.subTest(value=value, scope=scope), self.assertRaises(ValueError):
                    c.splice_guides(root / 'old', root / 'new', scope, root / 'merged')

    def test_malformed_or_aliased_guides_fail(self):
        for text in ('', 'x\n(\n', 'x\n(\nno rectangle\n)\n', 'x\n)\n',
                     'x\n(\n0 0 1 1 met1\n)\nx\n(\n0 0 1 1 met1\n)\n'):
            with tempfile.TemporaryDirectory() as td:
                p = Path(td) / 'guide'
                p.write_text(text)
                with self.subTest(text=text), self.assertRaises(ValueError):
                    c.guide_blocks(p)

    def test_actual_old_session_reaches_0226_mock_new_session_never_reroutes_import(self):
        # Execute byte-bound OLD production Python, not a rewritten version of it.
        # The native response is a model of the captured run2 failure, not an EDA run.
        spec = c.read(runner.REPO / 'AI/T052-fix4-I7B-FIX1-registration/pre_spec.json')
        rel = str(HERE.relative_to(runner.REPO) / 'repair_eco_i7b.py')
        source = subprocess.check_output(['git', 'show', '27886b60c7d144fd9fd6875fb8f49aa3f8e0fbf6:' + rel], cwd=runner.REPO)
        bound = next(r['sha256'] for r in spec['files'] if r['host'] == str(HERE / 'repair_eco_i7b.py'))
        self.assertEqual(hashlib.sha256(source).hexdigest(), bound)
        module_spec = importlib.util.spec_from_loader('attempt2_regression', loader=None)
        original = importlib.util.module_from_spec(module_spec)
        exec(compile(source, 'attempt2/repair_eco_i7b.py', 'exec'), original.__dict__)
        for worker, expected_error in ((original, True), (are, False)):
            with tempfile.TemporaryDirectory() as td:
                out = Path(td)
                plan = copy.deepcopy(spec['plan'])
                events, commands, dirty = [], [], set()
                nets = {n: SimpleNamespace(getName=lambda n=n: n) for n in plan['repair_nets']}
                gr = SimpleNamespace(addDirtyNet=lambda n: dirty.add(n.getName()),
                    getDirtyNets=lambda: list(dirty), clear=lambda: dirty.clear())
                design = SimpleNamespace(getBlock=lambda: SimpleNamespace(getNets=lambda: list(nets.values())),
                                         getGlobalRouter=lambda: gr)
                db = SimpleNamespace(findMaster=lambda n: object())
                tech = SimpleNamespace(getDB=lambda: db)
                native = ''.join(n + '\n(\n0 0 met1 100 0 met1\n)\n' for n in plan['repair_nets'] + ['background'])
                guide = ''.join(n + '\n(\n0 0 100 100 met1\n)\n' for n in plan['repair_nets'] + ['background'])
                (out / 'input.guide').write_text(guide)
                def fake_tcl(design, cmd, output):
                    commands.append(cmd)
                    with (out / 'commands.tcl').open('a') as f:
                        f.write(cmd + '\n')
                    if cmd.startswith('write_global_route_segments '):
                        name = cmd.split('{', 1)[1].split('}', 1)[0]
                        Path(name).write_text(native)
                    elif cmd.startswith('write_db '):
                        (out / 'route-input.odb').write_bytes(b'diode ODB fixture')
                    elif cmd.startswith('global_route -end_incremental'):
                        if dirty:
                            self.assertEqual(len(dirty), 39)
                            self.assertEqual(len(events), 196)
                            raise ValueError('Tcl failed: global_route -end_incremental: T052_ERROR:GRT-0226')
                        (out / 'fresh.guide').write_text(guide)
                        os.write(1, b'[INFO GRT-0096] Final congestion report:\nTotal 100 90 90.00% 0 / 0 / 0\n')
                def child(request, mode, label):
                    self.assertEqual(mode, 'selected-route')
                    self.assertEqual(len(events), 196)
                    self.assertEqual(dirty, set())
                    dest = Path(request['output'])
                    dest.mkdir()
                    (dest / 'selected.guide').write_text(''.join(c.guide_blocks(out / 'input.guide')[n]
                                                               for n in plan['repair_nets']))
                def snap(block):
                    return {'old': ['cell', [0, 0], 'R0', 'PLACED', False],
                            **{r['instance']: ['diode'] for r in events}}
                request = {'name': 'B600-ARE', 'output': str(out), 'config': {'GRT_OVERFLOW_ITERS': 50},
                    'corner': c.SS, 'plan': plan, 'source_views': {}, 'source_guide': str(out / 'input.guide')}
                with patch.object(worker, 'load_design', return_value=(tech, design)), \
                        patch.object(worker, 'configure_routes'), patch.object(worker, 'snapshot', side_effect=snap), \
                        patch.object(worker, 'topology', return_value={}), patch.object(worker, 'terminal_index', return_value={}), \
                        patch.object(worker, 'partition_digest', return_value='partition'), patch.object(worker, 'signal_partition'), \
                        patch.object(worker, 'contracted'), patch.object(worker, 'checked_anchor', return_value=object()), \
                        patch.object(worker, 'point', return_value=[0, 0]), patch.object(worker, 'tcl', side_effect=fake_tcl), patch.object(api, 'tcl', side_effect=fake_tcl), \
                        patch.object(worker, 'insert_diode', side_effect=lambda db, block, event, *a: events.append(event.copy())), \
                        patch.object(worker, 'diode_guard'), patch.object(worker, 'ParamHaloSiteIndex',
                            return_value=SimpleNamespace(select_site_exact=lambda *a, **kw: {})), \
                        patch.object(container, 'call_odb', side_effect=child):
                    if expected_error:
                        with self.assertRaisesRegex(ValueError, 'GRT-0226'):
                            worker.session(request)
                    else:
                        worker.session(request)
                        proof = c.read(out / 'session-proof.json')
                        self.assertEqual(proof['native_incremental_dirty_nets'], [])
                        self.assertEqual(proof['changed_routes'], [])
                        self.assertEqual(len(proof['diodes']), 196)

    def test_selected_route_worker_binds_exact_39_and_rejects_leaked_native_segments(self):
        for leak in (False, True):
            with tempfile.TemporaryDirectory() as td:
                out = Path(td) / 'selected-route'
                out.mkdir()
                chosen = ['net' + str(i) for i in range(39)]
                selected = []
                nets = [SimpleNamespace(getName=lambda n=n: n, isSpecial=lambda: False,
                        getSigType=lambda: 'SIGNAL') for n in chosen + ['background']]
                design = SimpleNamespace(getBlock=lambda: SimpleNamespace(getNets=lambda: nets))
                source = ''.join(n.getName() + '\n(\n0 0 100 100 met1\n)\n' for n in nets)
                (out / 'source.guide').write_text(source)
                (out.parent / 'route-input.odb').write_bytes(b'fixture')
                def run(design, cmd, output):
                    if cmd.startswith('set i7b_selected '):
                        selected.extend(nets[:39])
                        return '39'
                    if cmd.startswith('write_guides '):
                        (out / 'embedded-before.guide').write_text(source)
                    if cmd.startswith('global_route '):
                        self.assertEqual([n.getName() for n in selected], chosen)
                        (out / 'raw-export.guide').write_text(source)
                    if cmd.startswith('write_global_route_segments '):
                        (out / 'selected.segments').write_text(''.join(n + '\n(\n0 0 met1 100 0 met1\n)\n'
                            for n in chosen + (['background'] if leak else [])))
                request = {'name': 'B600-ARE', 'plan': {'repair_nets': chosen}, 'output': str(out),
                    'route_views': {'odb': str(out.parent / 'route-input.odb')}, 'route_odb_sha256': 'hash',
                    'source_guide': str(out / 'source.guide'),
                    'config': {'GRT_OVERFLOW_ITERS': 50}, 'corner': c.SS}
                with patch.object(are, 'OUT_ROOT', out.parent), patch.object(are, 'sha', return_value='hash'), patch.object(are, 'load_design', return_value=(None, design)), \
                        patch.object(are, 'configure_routes') as configure, patch.object(are, 'tcl', side_effect=run), \
                        patch.object(api, 'tcl', side_effect=run), patch.object(are, 'snapshot', return_value={'old': ['cell']}):
                    if leak:
                        with self.assertRaisesRegex(ValueError, 'native segment scope'):
                            are.selected_route(request)
                    else:
                        are.selected_route(request)
                        self.assertEqual(c.read(out / 'selection.json')['selected_nets'], chosen)
                        self.assertEqual(set(c.guide_blocks(out / 'selected.guide')), set(chosen))
                    self.assertIsNone(configure.call_args.args[-1])

    def test_combined_overflow_does_not_inherit_isolated_zero(self):
        from container_exec_i3 import _parse_grt_overflow_all
        clean = '[INFO GRT-0096] Final congestion report:\nTotal 100 90 90.00% 0 / 0 / 0\n'
        merged = '[INFO GRT-0096] Final congestion report:\nTotal 100 110 110.00% 2 / 3 / 7\n'
        self.assertEqual(_parse_grt_overflow_all(clean, 'isolated'), 0)
        self.assertEqual(_parse_grt_overflow_all(merged, 'full chip'), 7)
        # The container reads the parent STA report, never selected/selected.stdout.log.
        source = (HERE / 'container_exec_i7b.py').read_text()
        self.assertIn("(dest / 'sta.stdout.log').read_text()", source)

    def test_openroad_logs_exist_and_are_visible_before_process_exits(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            code = ('import time; from pathlib import Path; print("live marker", flush=True); '
                    'time.sleep(0.3); assert "live marker" in Path("probe.stdout.log").read_text()')
            runtime.run_logged([sys.executable, '-u', '-c', code], root, 'probe', seconds=3)
            self.assertIn('live marker', (root / 'probe.stdout.log').read_text())

    def test_worker_hard_deadline_kills_term_ignoring_process_and_retains_logs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            code = 'import signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); print("before hang",flush=True); time.sleep(30)'
            start = time.monotonic()
            with patch.dict(c.RUNTIME, {'kill_grace_s': 1}), self.assertRaisesRegex(ValueError, '124/137'):
                runtime.run_logged([sys.executable, '-u', '-c', code], root, 'hang', seconds=1)
            self.assertLess(time.monotonic() - start, 5)
            self.assertIn('before hang', (root / 'hang.stdout.log').read_text())

    def test_every_container_and_worker_has_frozen_deadline_and_streamed_logs(self):
        for name in c.NAMES:
            argv, _ = runner.docker_command(name, 'parent', runner.FROZEN)
            self.assertIn('--entrypoint', argv)
            self.assertEqual(argv[argv.index('--entrypoint') + 1], 'timeout')
            for value in ('1800s', '--kill-after=10s', 'PYTHONUNBUFFERED=1'):
                self.assertIn(value, argv)
            self.assertEqual(argv[argv.index('-w') + 1], '60')
        with tempfile.TemporaryDirectory() as td, patch.object(runtime, 'run_logged') as call:
            runtime.run_openroad('script', 'request', td, 'sta', 'sta', 'digest')
            args, kwargs = call.call_args
            self.assertIn('stdbuf', args[0])
            self.assertIn('-log', args[0])
            self.assertEqual(kwargs['seconds'], 600)
            self.assertEqual(kwargs['env']['PYTHONUNBUFFERED'], '1')

    def test_attempt2_archive_activation_and_wrong_failure_or_tamper_rejected(self):
        import archive_fix4_i7b_fix2 as archive
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            scratch, dest = home / 'scratch', home / 'attempt-2'
            pre = scratch / 'registration/pre_spec.json'
            c.write(pre, {'plan': {}, 'files': []})
            parent = c.sha(pre)
            pre.with_suffix('.sha256').write_text(parent + '  pre_spec.json\n')
            candidate = scratch / 'outputs/B600-ARE'
            c.write(candidate / 'host_timing.json', {'returncode': 1})
            c.write(candidate / 'started.json', {'parent_pre_spec_sha256': parent})
            c.write(candidate / 'mutation/mutation.request.json', {'parent_pre_spec_sha256': parent, 'plan': {}})
            (candidate / 'mutation/mutation.stdout.log').write_text('rerouting 39 nets\nGRT-0226\n')
            c.write(scratch / 'results.json', {'parent_pre_spec_sha256': parent, 'errors': ['GRT-0226'],
                'pipeline_complete_valid': False, 'results': {'B600-ARE': {'offline_v3_pass': None}}})
            c.write(scratch / 'outputs/C/job_done.json', {'complete': True})
            c.output_seal(scratch / 'outputs/C', parent, create=True)
            (scratch / '.runner.lock').touch()
            log = home / 'soc-teleport-logs/T052-I7B-run2.log'
            log.parent.mkdir()
            log.write_bytes(b'original run2\n')
            before = c.tree_files(scratch)
            with patch.object(archive, 'SCRATCH', scratch), patch.object(archive, 'HOME', home), \
                    patch.object(archive, 'REPO', home / 'repo'), patch.object(archive, 'ATTEMPT2_SHA', parent):
                archive.archive(dest, activate=True)
                self.assertFalse(scratch.exists())
                self.assertEqual(c.tree_files(dest / 'raw'), before)
                self.assertEqual(c.tree_files(dest / 'original-active'), before)
                self.assertEqual(archive.verify_archive(dest)['status'], 'FAIL_INCREMENTAL_GRT')
                with self.assertRaises(ValueError):
                    archive.archive(dest, activate=True)
                (dest / 'raw/results.json').write_text('tampered')
                with self.assertRaises(ValueError):
                    archive.verify_archive(dest)


if __name__ == '__main__':
    unittest.main(verbosity=2)
