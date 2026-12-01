#!/usr/bin/env python3
"""Preserve the failed I7B attempt, original code and host log without rewriting it."""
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
from fix4_i5b_common import tree_files, output_seal
from diagnose_fix4_i7b_fix1 import ATTEMPT1_SHA, ATTEMPT1_HEAD, REPO

DEFAULT_ARCHIVE = HOME / 't052-fix4-I7B-attempt-1'


def verify_archive(root):
    root = Path(root)
    doc = read(root / 'archive.json')
    require(sha(root / 'archive.json') == (root / 'archive.sha256').read_text().split()[0],
            'Archive manifest SHA changed')
    require(doc['parent_pre_spec_sha256'] == ATTEMPT1_SHA and doc['status'] == 'FAIL_MUTATION',
            'Wrong attempt archive')
    for name in ('raw', 'registered-code', 'external-log'):
        require(tree_files(root / name) == doc['files'][name], 'Archive bytes changed: ' + name)
    if (root / 'original-active').exists():
        require(tree_files(root / 'original-active') == doc['files']['raw'], 'Relocated attempt bytes changed')
    return doc


def archive(destination, *, activate=False):
    destination = Path(destination).absolute()
    require(destination.resolve() == destination and not destination.is_relative_to(SCRATCH)
            and not SCRATCH.is_relative_to(destination), 'Archive path aliases/overlaps source')
    require(SCRATCH.resolve() == SCRATCH, 'Scratch symlink forbidden')
    require(not destination.exists(), 'Archive already exists; refusing overwrite')
    # Fail before writing if any attempt identity or failure stage is unexpected.
    pre = SCRATCH / 'registration/pre_spec.json'
    require(sha(pre) == ATTEMPT1_SHA == pre.with_suffix('.sha256').read_text().split()[0],
            'Not the original failed registration')
    spec = read(pre)
    candidate = SCRATCH / 'outputs/B600-ARE'
    require(read(candidate / 'host_timing.json')['returncode'] != 0 and
            read(candidate / 'started.json')['parent_pre_spec_sha256'] == ATTEMPT1_SHA,
            'Candidate failure identity changed')
    require('Invalid/clock/non-gate diode anchor' in (candidate / 'host_stderr.log').read_text(),
            'Unexpected mutation failure')
    for rel in ('job_done.json', 'output-seal.json', 'mutation/repair.json',
                'mutation/session-proof.json', '40-soc-insertchannelwaypoints'):
        require(not (candidate / rel).exists(), 'Candidate advanced past expected failure: ' + rel)
    request = read(candidate / 'mutation/mutation.request.json')
    require(request['parent_pre_spec_sha256'] == ATTEMPT1_SHA and request['plan'] == spec['plan'],
            'Mutation request/plan drift')
    result = read(SCRATCH / 'results.json')
    require(result['parent_pre_spec_sha256'] == ATTEMPT1_SHA and result['errors'] and
            result['pipeline_complete_valid'] is False and
            result['results']['B600-ARE']['offline_v3_pass'] is None,
            'Original failure result changed')
    output_seal(SCRATCH / 'outputs/C', ATTEMPT1_SHA)
    require(not (SCRATCH / 'evaluation').exists(), 'Unexpected evaluation in failed attempt')
    log = HOME / 'soc-teleport-logs/T052-I7B-run1.log'
    require(log.is_file(), 'Original host log missing')
    with (SCRATCH / '.runner.lock').open('r') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        original = tree_files(SCRATCH)
        release = REPO / 'AI/T052-fix4-I7B-FIX1-registration/pre_spec.json'
        if release.exists():
            previous = read(release)['previous_attempt']
            require(digest_object(original) == previous['raw_tree_sha256'],
                    'Live attempt differs from attempt 2 registered archive snapshot')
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
                data = subprocess.check_output(['git', 'show', ATTEMPT1_HEAD + ':' + str(rel)], cwd=REPO)
            require(hashlib.sha256(data).hexdigest() == row['sha256'], 'Original source unavailable: ' + str(rel))
            target = staging / 'registered-code' / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        (staging / 'external-log').mkdir()
        shutil.copy2(log, staging / 'external-log' / log.name)
        # Copy and verify first; activation only relocates already preserved bytes.
        shutil.copytree(SCRATCH, staging / 'raw', copy_function=shutil.copy2)
        require(tree_files(SCRATCH) == original == tree_files(staging / 'raw'),
                'Attempt changed during archive copy')
        require(sha(log) == sha(staging / 'external-log' / log.name), 'Host log changed during archive')
        write(staging / 'archive.json', {'schema': 'I7B-attempt-archive-v1', 'utc': utc(),
            'source': str(SCRATCH), 'parent_pre_spec_sha256': ATTEMPT1_SHA,
            'attempt_1_code_head': ATTEMPT1_HEAD, 'status': 'FAIL_MUTATION',
            'reason': 'SWIG proxy identity comparison rejects first valid anchor wire5099/A',
            'first_event': 'T052_ARE_diode_1', 'registered_code_drift_restored_from_git': drift,
            'activation_requested': activate,
            'files': {n: tree_files(staging / n) for n in ('raw', 'registered-code', 'external-log')}})
        (staging / 'archive.sha256').write_text(sha(staging / 'archive.json') + '  archive.json\n')
        verify_archive(staging)
        staging.rename(destination)
        if activate:
            require(tree_files(SCRATCH) == original, 'Live attempt changed; refusing activation')
            # Retain the original directory too. No unlink, overwrite or deletion.
            SCRATCH.rename(destination / 'original-active')
            require(tree_files(destination / 'original-active') == original, 'Relocated attempt changed')
    return verify_archive(destination)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive', type=Path, default=DEFAULT_ARCHIVE)
    p.add_argument('--activate', action='store_true', help='Relocate old active scratch after verifying archive')
    p.add_argument('--verify-only', action='store_true')
    args = p.parse_args()
    doc = verify_archive(args.archive) if args.verify_only else archive(args.archive, activate=args.activate)
    print(f'ARCHIVE VERIFIED: {args.archive}; {len(doc["files"]["raw"])} attempt files; FAIL_MUTATION retained')
