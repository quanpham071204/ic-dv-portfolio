#!/usr/bin/env python3
"""Real filesystem regression for OpenROAD's sibling-file checkpoint protocol."""
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import archive_fix4_i7b_fix5 as archive
import fix4_i7b_common as c
import repair_eco_i7b as are
import run_fix4_i7b as runner


def atomic_writer(design, command, output):
    """Model the actual .1 + rename contract using real filesystem operations.

    This is not OpenROAD or an ODB encoder. The original native failure is
    preserved separately in probe 5's archive.
    """
    path = Path(command.split('{', 1)[1].split('}', 1)[0])
    sidecar = Path(str(path) + '.1')
    sidecar.write_bytes(b'checkpoint fixture')
    sidecar.replace(path)


class Fix5Tests(unittest.TestCase):
    def test_proc_self_fd_allows_direct_write_but_rejects_writer_sidecar(self):
        fd = os.memfd_create('fix5-regression', os.MFD_CLOEXEC)
        try:
            path = Path(f'/proc/self/fd/{fd}')
            path.write_bytes(b'direct writes hide the bug')
            self.assertEqual(path.read_bytes(), b'direct writes hide the bug')
            with self.assertRaises(FileNotFoundError) as caught:
                atomic_writer(None, 'write_db {' + str(path) + '}', None)
            self.assertEqual(caught.exception.filename, str(path) + '.1')
        finally:
            os.close(fd)

    def test_byte_bound_attempt5_code_reproduces_failure_before_child(self):
        rel = str(HERE.relative_to(runner.REPO) / 'repair_eco_i7b.py')
        source = subprocess.check_output(['git', 'show', archive.ATTEMPT5_HEAD + ':' + rel], cwd=runner.REPO)
        spec = c.read(runner.OLD_FROZEN / 'pre_spec.json')
        bound = next(r['sha256'] for r in spec['files'] if r['host'] == str(HERE / 'repair_eco_i7b.py'))
        self.assertEqual(hashlib.sha256(source).hexdigest(), bound)
        original = importlib.util.module_from_spec(importlib.util.spec_from_loader('attempt5_regression', loader=None))
        exec(compile(source, 'attempt5/repair_eco_i7b.py', 'exec'), original.__dict__)
        child_reached = False
        with patch.object(original, 'tcl', side_effect=atomic_writer):
            with self.assertRaises(FileNotFoundError) as caught:
                with original.route_input(None, {'output': '/out/probe/mutation', 'probe_ram': True}):
                    child_reached = True
        self.assertFalse(child_reached)
        self.assertRegex(caught.exception.filename, r'/proc/\d+/fd/\d+\.1$')

    def test_checkpoint_tampering_or_child_failure_retains_both_hashes_and_file(self):
        for failure in ('tamper', 'child'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                out = root / 'probe/mutation'
                out.mkdir(parents=True)
                with patch.object(are, 'OUT_ROOT', root), patch.object(are, 'tcl', side_effect=atomic_writer):
                    with self.assertRaisesRegex(ValueError, 'changed|child failed'):
                        with are.route_input(None, {'output': str(out), 'probe_ram': True}) as path:
                            before = c.sha(path)
                            if failure == 'tamper':
                                path.write_bytes(b'corrupt')
                            else:
                                raise ValueError('child failed')
                proof = c.read(out / 'route-input-integrity.json')
                self.assertTrue(path.exists())
                self.assertTrue(proof['retained'])
                self.assertFalse(proof['completed'])
                self.assertEqual(proof['before_sha256'], before)
                self.assertEqual(proof['after_sha256'], c.sha(path))
                self.assertEqual(proof['unchanged'], failure == 'child')

    def test_failed_writer_retains_partial_sidecar_and_does_not_yield(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out = root / 'probe/mutation'
            out.mkdir(parents=True)
            def fail(design, command, output):
                path = Path(command.split('{', 1)[1].split('}', 1)[0])
                Path(str(path) + '.1').write_bytes(b'partial')
                raise ValueError('writer failed')
            with patch.object(are, 'OUT_ROOT', root), patch.object(are, 'tcl', side_effect=fail):
                with self.assertRaisesRegex(ValueError, 'writer failed'):
                    with are.route_input(None, {'output': str(out), 'probe_ram': True}):
                        self.fail('Failed writer yielded a checkpoint')
            proof = c.read(out / 'route-input-integrity.json')
            self.assertIsNone(proof['before_sha256'])
            self.assertIsNone(proof['after_sha256'])
            self.assertEqual(Path(proof['path'] + '.1').read_bytes(), b'partial')

    def test_production_checkpoint_is_hashed_and_retained_after_success(self):
        with tempfile.TemporaryDirectory() as td, patch.object(are, 'tcl', side_effect=atomic_writer):
            out = Path(td)
            with are.route_input(None, {'output': str(out)}) as path:
                self.assertEqual(path, out / 'route-input.odb')
            proof = c.read(out / 'route-input-integrity.json')
            self.assertTrue(proof['completed'] and proof['retained'] and proof['unchanged'])
            self.assertEqual(proof['before_sha256'], proof['after_sha256'])

    def test_child_rejects_proc_paths_symlinks_wrong_scope_and_changed_sha(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            checkpoint = root / 'probe/mutation/route-checkpoint-test/route-input.odb'
            checkpoint.parent.mkdir(parents=True)
            checkpoint.write_bytes(b'checkpoint')
            request = {'probe_ram': True, 'output': str(root / 'probe/mutation/selected-route'),
                       'route_views': {'odb': str(checkpoint)}, 'route_odb_sha256': c.sha(checkpoint)}
            with patch.object(are, 'OUT_ROOT', root):
                self.assertEqual(are.checked_route_db(request), checkpoint)
                for name in ('/proc/self/fd/0', '/proc/13/fd/4', '/dev/fd/4', str(root / 'absent')):
                    with self.subTest(name=name), self.assertRaises(ValueError):
                        are.checked_route_db({**request, 'route_views': {'odb': name}})
                alias = checkpoint.with_name('alias.odb')
                alias.symlink_to(checkpoint)
                with self.assertRaises(ValueError):
                    are.checked_route_db({**request, 'route_views': {'odb': str(alias)}})
                with self.assertRaisesRegex(ValueError, 'session'):
                    are.checked_route_db({**request, 'output': str(root / 'probe/other/selected-route')})
                checkpoint.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'Unbound'):
                    are.checked_route_db(request)

    def test_archive5_preserves_native_failure_and_not_executed_status(self):
        doc = archive.verify_archive('/tmp/t052-fix4-I7B-FIX5-checks/attempt-5')
        self.assertEqual(doc['status'], 'NOT_EXECUTED')
        self.assertEqual(doc['probe_status'], 'FAIL')
        self.assertFalse(any(n.startswith('outputs/') for n in doc['files']['raw']))

    def test_archive_activation_identity_tamper_and_wrong_stage(self):
        from shutil import copytree
        for change in ('none', 'stage', 'executed'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as td:
                home = Path(td)
                scratch = home / 'scratch'
                copytree('/tmp/t052-fix4-I7B-FIX5-checks/attempt-5/raw', scratch)
                log = home / 'soc-teleport-logs/T052-I7B-probe5.log'
                log.parent.mkdir()
                log.write_text('probe failed\n')
                # Omit code rows here; original registered bytes are checked above.
                spec = c.read(scratch / 'registration/pre_spec.json')
                spec['files'] = []
                c.write(scratch / 'registration/pre_spec.json', spec)
                parent = c.sha(scratch / 'registration/pre_spec.json')
                (scratch / 'registration/pre_spec.sha256').write_text(parent + '  pre_spec.json\n')
                started = scratch / 'probe-container/probe/started.json'
                c.write(started, {**c.read(started), 'parent_pre_spec_sha256': parent})
                if change == 'stage':
                    (scratch / 'probe-container/probe/end-to-end/probe.stderr.log').write_text('other failure')
                if change == 'executed':
                    (scratch / 'outputs').mkdir()
                before = c.tree_files(scratch)
                dest = home / 'attempt-5'
                with patch.object(archive, 'HOME', home), patch.object(archive, 'SCRATCH', scratch), \
                     patch.object(archive, 'REPO', home / 'repo'), patch.object(archive, 'ATTEMPT5_SHA', parent):
                    if change != 'none':
                        with self.assertRaises(ValueError):
                            archive.archive(dest, activate=True)
                        self.assertEqual(c.tree_files(scratch), before)
                        self.assertFalse(dest.exists())
                    else:
                        archive.archive(dest, activate=True)
                        self.assertFalse(scratch.exists())
                        self.assertEqual(c.tree_files(dest / 'raw'), before)
                        self.assertEqual(c.tree_files(dest / 'original-active'), before)
                        (dest / 'raw/errors/probe.json').write_text('tampered')
                        with self.assertRaisesRegex(ValueError, 'bytes changed'):
                            archive.verify_archive(dest)


if __name__ == '__main__':
    unittest.main(verbosity=2)
