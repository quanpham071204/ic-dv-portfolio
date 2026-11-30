#!/usr/bin/env python3
"""Archive probe 5 FAIL; physical attempt 5 remains NOT_EXECUTED."""
from __future__ import annotations

import argparse
import fcntl
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from fix4_i7b_common import HOME, SCRATCH, read, write, sha, require, utc, digest_object
from fix4_i5b_common import tree_files

REPO = HERE.parents[3]
ATTEMPT5_SHA = 'd32953394e2c69d54318bc3f07392db1318c7148b045b7b42d4923e523cef8ca'
ATTEMPT5_HEAD = '6b62aab1e4a0ca6cf06105956592adf1e4c10f09'
DEFAULT_ARCHIVE = HOME / 't052-fix4-I7B-attempt-5'


def verify_archive(root):
    root = Path(root)
    doc = read(root / 'archive.json')
    require(sha(root / 'archive.json') == (root / 'archive.sha256').read_text().split()[0],
            'Archive manifest SHA changed')
    require(doc['parent_pre_spec_sha256'] == ATTEMPT5_SHA and
            doc['status'] == 'NOT_EXECUTED' and doc['probe_status'] == 'FAIL' and
            doc['failure_code'] == 'WRITE_DB_TEMP_PATH', 'Wrong probe 5 archive')
    for name in ('raw', 'registered-code', 'external-log'):
        require(tree_files(root / name) == doc['files'][name], 'Archive bytes changed: ' + name)
    if (root / 'original-active').exists():
        require(tree_files(root / 'original-active') == doc['files']['raw'], 'Relocated probe bytes changed')
    return doc


def archive(destination, *, activate=False):
    destination = Path(destination).absolute()
    require(destination.resolve() == destination and not destination.is_relative_to(SCRATCH)
            and not SCRATCH.is_relative_to(destination), 'Archive path aliases/overlaps source')
    require(SCRATCH.resolve() == SCRATCH, 'Scratch symlink forbidden')
    require(not destination.exists(), 'Archive already exists; refusing overwrite')
    pre = SCRATCH / 'registration/pre_spec.json'
    require(sha(pre) == ATTEMPT5_SHA == pre.with_suffix('.sha256').read_text().split()[0],
            'Not the original probe 5 registration')
    spec = read(pre)
    probe = SCRATCH / 'probe-container'
    require(read(probe / 'host_timing.json')['returncode'] != 0 and
            read(probe / 'probe/started.json')['parent_pre_spec_sha256'] == ATTEMPT5_SHA,
            'Probe failure identity changed')
    require(read(probe / 'probe/binding/complete.json')['compatibility_complete'] is True,
            'Probe binding did not finish')
    error = (probe / 'probe/end-to-end/probe.stderr.log').read_text()
    require('route_input' in error and 'Tcl failed: write_db {/proc/' in error and
            'failed to open' in error and '.1' in error, 'Unexpected checkpoint failure')
    require('Native probe failed' in read(SCRATCH / 'errors/probe.json')['error'],
            'Missing host probe failure')
    for rel in ('outputs', 'evaluation', 'results.json', 'results.md', 'probe-container/output-seal.json',
                'probe-container/probe/complete.json', 'probe-container/probe/end-to-end/complete.json',
                'probe-container/probe/mutation/selected-route', 'probe-container/probe/mutation/merged.guide',
                'probe-container/probe/mutation/session-proof.json'):
        require(not (SCRATCH / rel).exists(), 'Probe advanced past expected failure: ' + rel)
    log = HOME / 'soc-teleport-logs/T052-I7B-probe5.log'
    require(log.is_file(), 'Original probe host log missing')
    with (SCRATCH / '.runner.lock').open('r') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        original = tree_files(SCRATCH)
        release = REPO / 'AI/T052-fix4-I7B-FIX5-registration/pre_spec.json'
        if release.exists():
            previous = read(release)['previous_attempt']
            require(digest_object(original) == previous['raw_tree_sha256'],
                    'Live probe differs from attempt 6 registered archive snapshot')
        staging = destination.with_name(destination.name + '.partial')
        require(not staging.exists(), 'Partial archive exists; inspect it before proceeding')
        staging.mkdir(parents=True)
        drift = []
        for row in spec['files']:
            path = Path(row['host'])
            if not path.is_relative_to(REPO / 'SoC'):
                continue
            rel = path.relative_to(REPO)
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != row['sha256']:
                drift.append(str(rel))
                data = subprocess.check_output(['git', 'show', ATTEMPT5_HEAD + ':' + str(rel)], cwd=REPO)
            require(hashlib.sha256(data).hexdigest() == row['sha256'], 'Original source unavailable: ' + str(rel))
            target = staging / 'registered-code' / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        (staging / 'external-log').mkdir()
        shutil.copy2(log, staging / 'external-log' / log.name)
        shutil.copytree(SCRATCH, staging / 'raw', copy_function=shutil.copy2)
        require(tree_files(SCRATCH) == original == tree_files(staging / 'raw'),
                'Probe changed during archive copy')
        require(sha(log) == sha(staging / 'external-log' / log.name), 'Host log changed during archive')
        write(staging / 'archive.json', {'schema': 'I7B-attempt-archive-v1', 'utc': utc(),
            'source': str(SCRATCH), 'parent_pre_spec_sha256': ATTEMPT5_SHA,
            'attempt_5_code_head': ATTEMPT5_HEAD, 'status': 'NOT_EXECUTED', 'probe_status': 'FAIL',
            'reason': 'write_db creates a sibling .1 then renames; memfd paths cannot support that',
            'failure_code': 'WRITE_DB_TEMP_PATH', 'failure_stage': 'probe/end-to-end/mutation/route_input',
            'registered_code_drift_restored_from_git': drift, 'activation_requested': activate,
            'files': {n: tree_files(staging / n) for n in ('raw', 'registered-code', 'external-log')}})
        (staging / 'archive.sha256').write_text(sha(staging / 'archive.json') + '  archive.json\n')
        verify_archive(staging)
        staging.rename(destination)
        if activate:
            require(tree_files(SCRATCH) == original, 'Live probe changed; refusing activation')
            SCRATCH.rename(destination / 'original-active')
            require(tree_files(destination / 'original-active') == original, 'Relocated probe changed')
    return verify_archive(destination)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive', type=Path, default=DEFAULT_ARCHIVE)
    p.add_argument('--activate', action='store_true', help='Relocate old scratch after verifying archive')
    p.add_argument('--verify-only', action='store_true')
    args = p.parse_args()
    doc = verify_archive(args.archive) if args.verify_only else archive(args.archive, activate=args.activate)
    print(f'ARCHIVE VERIFIED: {args.archive}; {len(doc["files"]["raw"])} files; probe FAIL, attempt 5 NOT_EXECUTED retained')
