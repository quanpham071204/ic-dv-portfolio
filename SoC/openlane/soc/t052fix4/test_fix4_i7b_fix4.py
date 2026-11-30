"""Real failed exports, byte preservation, native-scope and RAM probe regressions."""
import copy
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fix4_i7b_common as c
import repair_eco_i7b as are
import run_fix4_i7b as runner
import probe_i7b as probe
import container_exec_i7b as container


class Fix4Tests(unittest.TestCase):
    def test_real_attempt4_raw_export_reproduces_old_guard_and_new_exact_extraction(self):
        archive = Path('/tmp/t052-fix4-I7B-FIX4-checks/attempt-4/raw')
        # After activation, the immutable archive is the same input to this test.
        if not archive.exists():
            archive = c.HOME / 't052-fix4-I7B-attempt-4/raw'
        if not archive.exists():
            archive = c.SCRATCH
        child = archive / 'outputs/B600-ARE/mutation/selected-route'
        doc = c.read(archive / 'registration/pre_spec.json')
        raw = child / 'selected.guide'
        selected = doc['plan']['repair_nets']
        source = Path(doc['sources']['B600-ARE']['host_guide'])
        # Execute byte-bound attempt4 code up to the real export scope check.
        data = subprocess.check_output(['git', 'show', '2c68139dea2b0141ebf15d902643a2ea5e28ab3e:' +
            str(HERE.relative_to(runner.REPO) / 'repair_eco_i7b.py')], cwd=runner.REPO)
        bound = next(r['sha256'] for r in doc['files'] if r['host'] == str(HERE / 'repair_eco_i7b.py'))
        self.assertEqual(hashlib.sha256(data).hexdigest(), bound)
        # Its actual guard is unchanged; reproduce on captured real bytes.
        original = importlib.util.module_from_spec(importlib.util.spec_from_loader('attempt4_guide', loader=None))
        exec(compile(data, 'attempt4/repair_eco_i7b.py', 'exec'), original.__dict__)
        with self.assertRaisesRegex(ValueError, 'Isolated guide scope differs'):
            original.require(set(original.guide_blocks(raw)) == set(selected), 'Isolated guide scope differs')
        old, full = c.guide_blocks(source), c.guide_blocks(raw)
        background = set(old) - set(selected)
        self.assertEqual((len(full), len(background)), (35133, 35094))
        self.assertEqual(sum(full[n] == old[n] for n in background), 0)
        self.assertTrue(all(old[n].splitlines()[2:-1] == full[n].splitlines()[2:-1][::-1] for n in background))
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            embedded = out / 'embedded.guide'
            # The recorded raw export's unchanged background is reconstructed
            # from the source's proven reverse DB insertion order. Fresh routed
            # selected blocks are irrelevant to the background comparison.
            embedded.write_bytes(''.join(v.splitlines(keepends=True)[0] + '(\n' +
                ''.join(v.splitlines(keepends=True)[2:-1][::-1]) + ')\n' for v in old.values()).encode())
            proof = c.extract_selected_guides(raw, child / 'selected.segments', source,
                                             selected, out / 'selected.guide', embedded)
            self.assertEqual(proof['selected_blocks'], 39)
            self.assertEqual(set(c.guide_blocks(out / 'selected.guide')), set(selected))
            c.splice_guides(source, out / 'selected.guide', selected, out / 'merged.guide')
            merged = c.guide_blocks(out / 'merged.guide')
            self.assertEqual(list(merged), list(old))
            self.assertTrue(all(merged[n] == old[n] for n in background))
            self.assertTrue(all(merged[n] == full[n] for n in selected))

    def test_CRLF_background_and_mixed_whitespace_survive_exact_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            source = b'background\r\n(\r\n  0  0  1  1 met1\r\n)\r\neco\n(\n0 0 1 1 met1\n)\n'
            (out / 'old').write_bytes(source)
            (out / 'new').write_bytes(b'eco\n(\n2 2 3 3 met2\n)\n')
            c.splice_guides(out / 'old', out / 'new', ['eco'], out / 'merged')
            self.assertEqual((out / 'merged').read_bytes().split(b'eco')[0], source.split(b'eco')[0])

    def test_extraction_rejects_missing_extra_native_net_or_background_DB_change(self):
        selected = ['n' + str(i) for i in range(39)]
        def guide(names):
            return ''.join(n + '\n(\n0 0 2 2 met1\n)\n' for n in names)
        for failure in ('native_extra', 'native_missing', 'guide_missing', 'guide_unknown', 'background_changed'):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                names = selected + ['bg']
                original = guide(names)
                (root / 'source').write_text(original)
                (root / 'embedded').write_text(original)
                raw = guide(names[:-1]) if failure == 'guide_missing' else guide(names + ['unknown']) if failure == 'guide_unknown' else original
                if failure == 'background_changed':
                    raw = raw.replace('bg\n(\n0 0 2 2', 'bg\n(\n1 1 3 3')
                (root / 'raw').write_text(raw)
                native = selected + ['bg'] if failure == 'native_extra' else selected[:-1] if failure == 'native_missing' else selected
                (root / 'segments').write_text(''.join(n + '\n(\n0 0 met1 10 0 met1\n)\n' for n in native))
                with self.subTest(failure=failure), self.assertRaises(ValueError):
                    c.extract_selected_guides(root / 'raw', root / 'segments', root / 'source',
                                              selected, root / 'selected', root / 'embedded')
                self.assertFalse((root / 'selected').exists())

    def test_real_checkpoint_is_readable_by_subprocess_and_only_success_is_deleted(self):
        for fail in (False, True):
            seen = []
            def write_db(design, command, output):
                name = command.split('{', 1)[1].split('}', 1)[0]
                seen.append(name)
                sidecar = Path(name + '.1')
                sidecar.write_bytes(b'RAM checkpoint')
                sidecar.replace(name)
            with tempfile.TemporaryDirectory() as td, patch.object(are, 'tcl', side_effect=write_db):
                root = Path(td)
                out = root / 'probe/mutation'
                out.mkdir(parents=True)
                try:
                    with patch.object(are, 'OUT_ROOT', root):
                        with are.route_input(None, {'output': str(out), 'probe_ram': True}) as path:
                            data = subprocess.check_output([sys.executable, '-c',
                                'import pathlib,sys;sys.stdout.buffer.write(pathlib.Path(sys.argv[1]).read_bytes())', str(path)])
                            self.assertEqual(data, b'RAM checkpoint')
                            if fail:
                                raise RuntimeError('probe stopped')
                except RuntimeError:
                    self.assertTrue(fail)
                self.assertEqual(Path(seen[0]).exists(), fail)
                proof = c.read(out / 'route-input-integrity.json')
                self.assertEqual(proof['before_sha256'], proof['after_sha256'])
                self.assertEqual(proof['retained'], fail)
        with self.assertRaisesRegex(ValueError, 'escapes'):
            with are.route_input(None, {'output': '/out/production', 'probe_ram': True}):
                pass

    def test_explicit_segment_adapter_preserves_inherited_measurement_logic(self):
        source = (HERE.parent / 'dryrun_t052.py').read_text()
        original = source[source.index('    buffers = insertion', source.index('def segment_observations(')):
                          source.index('\ndef audit_worker(')].strip()
        adapter = (HERE / 'segments_i7b.py').read_text()
        self.assertEqual(adapter[adapter.index('    buffers = insertion'):].strip(), original)
        self.assertIn("insertion = read(request['insertion_path'])", adapter)
        self.assertNotIn("Path('/out').glob", adapter)

    def test_probe_runs_binding_then_real_rehearsal_no_automatic_all(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            def mapped(value):
                return root if value == '/out/probe' else root.parent if value == '/out' else Path(value)
            seen = []
            def native(script, path, dest, label, mode, digest, **kw):
                seen.append((mode, kw['seconds']))
                c.write(dest / 'complete.json', {'compatibility_complete': True, 'end_to_end_complete': True})
            with patch.object(probe, 'Path', side_effect=mapped), patch.object(container, 'guard'), \
                 patch.object(container, 'common_request', return_value={}), \
                 patch('runtime_i7b.run_openroad', side_effect=native), \
                 patch('subprocess.check_output', return_value='OpenROAD ' + c.SOURCE_COMMIT):
                # run() creates the output; use a not-yet-created child.
                root = root / 'probe'
                probe.run({}, 'parent')
            self.assertEqual(seen, [('probe-binding', 45), ('probe-end-to-end', 700)])
            complete = c.read(root / 'complete.json')
            self.assertTrue(complete['end_to_end_complete'])
            self.assertTrue(complete['RAM_ECO'])
            self.assertFalse((root / 'results.json').exists())

    def test_probe_hard_host_bound_includes_lock_kill_and_cleanup(self):
        self.assertLessEqual(c.RUNTIME['lock_wait_s'] + c.RUNTIME['probe_timeout_s'] + c.RUNTIME['kill_grace_s'],
                             c.RUNTIME['probe_host_watchdog_s'])
        self.assertLessEqual(c.RUNTIME['probe_host_watchdog_s'] + 20, 900)
        self.assertEqual({k: c.RUNTIME[k] for k in ('container_timeout_s', 'worker_timeout_s', 'kill_grace_s', 'lock_wait_s', 'host_watchdog_s')},
                         {'container_timeout_s': 1800, 'worker_timeout_s': 600, 'kill_grace_s': 10, 'lock_wait_s': 60, 'host_watchdog_s': 1890})

    def test_probe_integrity_rejects_incomplete_STA(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            c.write(root / 'worker.json', {'complete': 'missing'})
            with self.assertRaisesRegex(ValueError, 'STA incomplete'):
                probe.validate_sta(root, 'unused')

    def test_captured_C_STA_annotation_is_rejected_without_rerunning_or_rescoring(self):
        import shutil
        source = Path('/tmp/t052-fix4-I7B-FIX4-checks/attempt-4/raw/outputs/C')
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / 'SS'
            shutil.copytree(source / 'sta' / c.SS, dest)
            def mapped_sha(name):
                for prefix, path in [('/out', source), ('/pdk', c.HOME / 'm6-pdk'),
                                     ('/prior5', c.I5), ('/prior', c.PRIOR)]:
                    try:
                        return c.sha(path / Path(name).relative_to(prefix))
                    except ValueError:
                        pass
                return c.sha(name)
            with patch.object(probe, 'sha', side_effect=mapped_sha), \
                 self.assertRaisesRegex(ValueError, 'annotation incomplete/invalid'):
                probe.validate_sta(dest, source / 'frozen/soc_top.def')
            self.assertFalse((dest / 'probe-integrity.json').exists())

    def test_end_to_end_calls_production_session_then_fresh_STA_and_retains_failures(self):
        import test_fix4_i7b as fixture
        import insert_t052
        import container_exec_i4b
        for fail in ('none', 'mutation', 'STA', 'integrity'):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                plan, records = fixture.diode_fixture()
                doc = {'plan': plan}
                native = 'background\n(\n0 0 met1 10 0 met1\n)\n'
                source = root / 'before.segments'
                source.write_text(native)
                insertion = root / 'source-insertion.json'
                c.write(insertion, {})
                def mapped_path(value):
                    if str(value).startswith('/out'):
                        return root / str(value).removeprefix('/out').lstrip('/')
                    if str(value) == '/prior6/outputs/B600/before.segments':
                        return source
                    return Path(value)
                def mapped_read(value):
                    return c.read(insertion if str(value).startswith('/prior/') else value)
                def common(doc, name, corner, output):
                    return {'output': str(output), 'name': name, 'corner': corner,
                            'plan': plan, 'source_views': {'def': 'source.def'}}
                calls = []
                report = '[INFO GRT-0096] Final congestion report:\nTotal 100 110 110.00% 2 / 3 / 7\n'
                def session(req):
                    calls.append('mutation')
                    if fail == 'mutation':
                        raise ValueError('mutation stop')
                    dest = Path(req['output'])
                    dest.mkdir(parents=True)
                    (dest / 'source.segments').write_text(native)
                    (dest / 'empty-report.log').write_text(report)
                    (dest / 'selected-route').mkdir()
                    (dest / 'selected-route/selected.guide').write_text('background\n(\n0 0 10 10 met1\n)\n')
                    return object(), SimpleNamespace(getBlock=lambda: object()), records
                def sta(req, mode, label):
                    calls.append('STA')
                    self.assertEqual(mode, 'sta')
                    self.assertTrue(req['probe_ram'])
                    self.assertEqual(req['records'], records)
                    self.assertEqual(c.read(req['audit_path'])['instances'], {})
                    self.assertEqual(c.read(req['insertion_path'])['final_raw_partition'], 'partition')
                    if fail == 'STA':
                        raise ValueError('STA stop')
                    dest = Path(req['output'])
                    c.write(dest / 'worker.json', {'complete': are.COMPLETE_MARKER})
                    (dest / 'empty-report.log').write_text(report)
                    (dest / 'selected-route').mkdir()
                    (dest / 'selected-route/selected.guide').write_text('background\n(\n0 0 10 10 met1\n)\n')
                    c.write(dest / 'post_repair_convergence.json', {'pass': False})
                def integrity(*a):
                    calls.append('integrity')
                    if fail == 'integrity':
                        raise ValueError('integrity stop')
                with patch.object(probe, 'Path', side_effect=mapped_path), \
                     patch.object(probe, 'read', side_effect=mapped_read), \
                     patch.object(container, 'guard', return_value=(doc, 'parent')), \
                     patch.object(container, 'common_request', side_effect=common), \
                     patch.object(container, 'call_odb', side_effect=sta), \
                     patch.object(are, 'session', side_effect=session), \
                     patch.object(c, 'snapshot', return_value={}), \
                     patch.object(insert_t052, 'partition_digest', return_value='partition'), \
                     patch.object(insert_t052, 'signal_partition'), \
                     patch.object(container_exec_i4b, 'phase_plan', return_value={}), \
                     patch.object(probe, 'validate_sta', side_effect=integrity):
                    request = {'output': '/out/probe/end-to-end'}
                    if fail == 'none':
                        probe.end_to_end(request)
                        complete = c.read(root / 'probe/end-to-end/complete.json')
                        self.assertEqual(complete['overflow_observed'], {'mutation': 7, 'STA_SS': 7})
                        self.assertFalse(complete['post_repair_convergence']['pass'])
                        self.assertTrue(complete['no_verdict'])
                        self.assertEqual(calls, ['mutation', 'STA', 'integrity'])
                    else:
                        with self.assertRaisesRegex(ValueError, 'stop'):
                            probe.end_to_end(request)
                        self.assertFalse((root / 'probe/end-to-end/complete.json').exists())
                    self.assertFalse(list(root.rglob('*.odb')))
                    self.assertFalse(list(root.rglob('results.json')))

    def test_archive4_uses_original_scope_failure_and_checks_C_seal(self):
        import archive_fix4_i7b_fix4 as archive
        doc = archive.verify_archive('/tmp/t052-fix4-I7B-FIX4-checks/attempt-4')
        self.assertEqual(doc['status'], 'FAIL_SELECTED_GUIDE_SCOPE')
        self.assertIn('raw', doc['files'])
        self.assertTrue(any(k.endswith('route-input.odb') for k in doc['files']['raw']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
