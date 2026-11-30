#!/usr/bin/env python3
"""One-command I7B ARE runner. Dry-run never opens Docker or runs EDA."""
from __future__ import annotations
import argparse
import fcntl
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path[:0] = [str(HERE), str(HERE.parent)]
from fix4_i7b_common import (HOME, SCRATCH, PRIOR, I5, I6, RULES, RULES_SHA, V2_SHA,
    BASE_HEAD, IMAGE, POLICY, METER, RUNTIME, FINAL, SS, CORNERS, NAMES, derive_plan,
    registration_guard, output_seal, tree_files, read, write, sha, require, utc, views, digest_object)
from evaluate_fix4_i4 import _verify_all_hashes
from evaluate_fix4_i7b import evaluate, validate_output
import run_fix4_i6b as i6runner

FROZEN = REPO / 'AI/T052-fix4-I7B-FIX4-registration'
OLD_FROZEN = REPO / 'AI/T052-fix4-I7B-FIX3-registration'
STAGES = ('prepare', 'control', 'b600-are', 'evaluate', 'report')


def verify_prior():
    i6runner.verify_prior()
    parent = sha(I6 / 'registration/pre_spec.json')
    require(parent == (I6 / 'registration/pre_spec.sha256').read_text().split()[0], 'I6B spec changed')
    i6runner.verify_score(parent)
    require(read(I6 / 'results.json')['parent_pre_spec_sha256'] == parent, 'I6B result parent changed')
    derive_plan()
    return parent


def new_registration(attempt_archive):
    """Bind attempt 5 to the immutable selected-guide scope failure of attempt 4."""
    from archive_fix4_i7b_fix4 import verify_archive, ATTEMPT4_SHA, ATTEMPT4_HEAD
    import copy
    archive = verify_archive(attempt_archive)
    require(sha(OLD_FROZEN / 'pre_spec.json') == ATTEMPT4_SHA, 'Attempt 4 pre-spec changed')
    doc = copy.deepcopy(read(OLD_FROZEN / 'pre_spec.json'))
    verify_prior()
    doc.update({'attempt': 5, 'frozen_utc': utc(), 'code_head_at_registration':
        subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
        'runtime': RUNTIME})
    known = {r['host'] for r in doc['files']}
    for row in doc['files']:
        if Path(row['host']).is_relative_to(REPO / 'SoC'):
            row['sha256'] = sha(row['host'])
    for path in sorted(HERE.glob('*.py')):
        if str(path) not in known:
            doc['files'].append({'host': str(path), 'container': '/work/' + str(path.relative_to(REPO / 'SoC')),
                                 'sha256': sha(path)})
    for path in (OLD_FROZEN / 'pre_spec.json', OLD_FROZEN / 'pre_spec.sha256',
                 REPO / 'AI/T052-fix4-I7B-FIX4-diagnosis.json'):
        doc['host_only_files'].append({'host': str(path), 'sha256': sha(path)})
    doc['previous_attempt'] = {'attempt': 4, 'pre_spec_sha256': ATTEMPT4_SHA,
        'code_head': ATTEMPT4_HEAD, 'status': 'FAIL_SELECTED_GUIDE_SCOPE',
        'failure': 'B600-ARE/mutation/selected-route: raw guide exports all DB guides; exact-set guard failed',
        'raw_tree_sha256': digest_object(archive['files']['raw']),
        'registered_code_tree_sha256': digest_object(archive['files']['registered-code']),
        'external_log_tree_sha256': digest_object(archive['files']['external-log']),
        'runtime_archive': str(HOME / 't052-fix4-I7B-attempt-4'),
        'previous_attempt': read(OLD_FROZEN / 'pre_spec.json')['previous_attempt']}
    doc['routing_parameters']['native_selection'] = 'fresh process; exact Tcl selection x39; native segments exact39; extract exact39 from raw DB-wide guide export before strict splice'
    doc['binding_protocol'] = {'STL_getters': 'diagnostic probe only; never assumed iterable or empty',
        'empty_reporting_guard': 'fresh parent, no addDirtyNet, no DB operations between callbacks; reject native rerouting/GRT-0009 or missing full-chip GRT-0096 before ODB export',
        'clear': 'void Python call, probed on fresh and imported state; does not reset nets_to_route_',
        'selection': 'Tcl void bridge, exact raw database names, scalar completion count 39; no wildcard get_nets'}
    doc['probe'] = {'required_before_execution': True, 'output': '/out/probe/',
        'container_term_s': RUNTIME['probe_timeout_s'], 'hard_max_including_kill_s': 810,
        'host_max_with_cleanup_s': 900, 'worker_term_s': RUNTIME['probe_worker_timeout_s'],
        'modes': ['binding', 'end-to-end'],
        'inputs': 'sealed real B600 ODB/LEF/Liberty/SDC/guide and original insertion metadata',
        'ECO': '196 diode RAM mutation then independent journal replay',
        'ODB_export': 'RAM memfd handoff to fresh selected child; no persistent ODB or final views',
        'STA': SS, 'verdict': False,
        'guards': 'same production session, extraction, merge, no-op report, cell/terminal/partition, diode, route, deterministic SS replay, STA parsing',
        'manual_sequence': 'archive -> end-to-end probe -> Claude reviews -> all (never automatic)'}
    doc['guide_export_protocol'] = {
        'raw': 'retain DB-wide raw-export.guide and embedded-before.guide; same background DB blocks required',
        'selection': 'exact39 native segment keys AND exact39 extracted guide blocks',
        'merge': 'replace exact39; retain all other source blocks byte-for-byte including CRLF and source ordering',
        'background_usage': 'search isolated; full merged import usage mandatory at R6, never inherit child overflow'}
    doc['stop_conditions'] += ['Raw DB export must preserve its embedded background; extract exact39 before strict source splice',
        'Probe must complete real RAM mutation and independent SS replay/STA before physical execution']
    return doc


def verify_attempt_archive(doc, check_root=None):
    from archive_fix4_i7b_fix4 import verify_archive as fourth
    from archive_fix4_i7b_fix3 import verify_archive as third
    from archive_fix4_i7b_fix2 import verify_archive as second
    from archive_fix4_i7b_fix1 import verify_archive as first
    previous = doc['previous_attempt']
    for number, verify in ((4, fourth), (3, third), (2, second), (1, first)):
        path = check_root / 'attempt-4' if number == 4 and check_root else Path(previous['runtime_archive'])
        archive = verify(path)
        for key, part in (('raw_tree_sha256', 'raw'), ('registered_code_tree_sha256', 'registered-code'),
                          ('external_log_tree_sha256', 'external-log')):
            require(digest_object(archive['files'][part]) == previous[key],
                    f'Attempt {number} archive lineage changed: ' + key)
        if number > 1:
            previous = previous['previous_attempt']


def prepare(check_root=None):
    digest = (FROZEN / 'pre_spec.sha256').read_text().split()[0]
    doc = registration_guard(FROZEN / 'pre_spec.json', digest, execution=True)
    verify_attempt_archive(doc, check_root)
    verify_prior()
    hashes = _verify_all_hashes(HOME, REPO)
    root = check_root or SCRATCH
    write(root / 'checks/preflight-hashes.json', hashes)
    reg = root / 'registration'
    reg.mkdir(parents=True, exist_ok=True)
    for filename in ('pre_spec.json', 'pre_spec.sha256'):
        dest = reg / filename
        if dest.exists():
            require(dest.read_bytes() == (FROZEN / filename).read_bytes(), 'Existing registration differs; refuse overwrite')
        else:
            shutil.copyfile(FROZEN / filename, dest)
    registration_guard(reg / 'pre_spec.json', digest, execution=True)
    return doc, digest, reg


def docker_command(name, digest, reg):
    require(name in (*NAMES, 'probe'), 'Unregistered candidate')
    probe = name == 'probe'
    output = SCRATCH / 'probe-container' if probe else SCRATCH / 'outputs' / name
    cmd = ['flock', '-w', str(RUNTIME['lock_wait_s']), str(HOME / '.openlane.lock'), 'docker', 'run', '--rm', '--read-only',
        '--network=none', '--pull=never', '--memory=8g', '--cap-drop=ALL',
        '--security-opt=no-new-privileges', '--pids-limit=256', '--user', f'{os.getuid()}:{os.getgid()}',
        '--name', 't052-fix4-i7b-' + name.lower(), '-e', 'HOME=' + ('/out/probe' if probe else '/out'),
        '-e', 'TMPDIR=' + ('/out/probe' if probe else '/out'),
        '-e', 'PYTHONDONTWRITEBYTECODE=1', '-e', 'PYTHONUNBUFFERED=1', '-e', 'I7B_PRE_SPEC_SHA256=' + digest]
    mounts = [(REPO / 'SoC', '/work', 'ro'), (PRIOR / 'inputs', '/scratch_in', 'ro'),
        (PRIOR, '/prior', 'ro'), (I5, '/prior5', 'ro'), (I6, '/prior6', 'ro'), (reg, '/guard', 'ro'),
        (RULES, '/rules/rules-v3.md', 'ro'), (HOME / 't052-fix4-rules-v2.md', '/rules/rules-v2.md', 'ro'),
        (HOME / 'm6-pdk', '/pdk', 'ro'), (i6runner.old_runner.RUN, '/t042d', 'ro'), (output, '/out', 'rw')]
    for host, target, mode in mounts:
        require(host.resolve() == host, 'Symlink mount forbidden: ' + str(host))
        require(mode == 'ro' or host.is_relative_to(SCRATCH), 'Writable mount escapes I7B scratch')
        cmd.extend(('--mount', 'type=bind,src=' + str(host) + ',dst=' + target + (',readonly' if mode == 'ro' else '')))
    cmd.extend(('--workdir', '/out', '--entrypoint', 'timeout', IMAGE, '--signal=TERM',
                '--kill-after=' + str(RUNTIME['kill_grace_s']) + 's', str(RUNTIME['probe_timeout_s'] if probe else RUNTIME['container_timeout_s']) + 's', 'python3', '-u', '-B',
                '/work/openlane/soc/t052fix4/container_exec_i7b.py'))
    cmd.extend(('--probe',) if probe else ('--name', name))
    return cmd, output


def verify_score(digest):
    path = SCRATCH / 'evaluation/current.json'
    if path.exists():
        output_seal(path.parent, digest)
        require(read(path) == read(path.parent / 'B600-ARE.json') and
                read(path)['parent_pre_spec_sha256'] == digest, 'Score provenance mismatch')
        for name in NAMES:
            output_seal(SCRATCH / 'outputs' / name, digest)


def post_hashes(label, reg, digest, check_root=None):
    results, errors = {}, []
    for key, fn in [('inputs', lambda: registration_guard(reg / 'pre_spec.json', digest, execution=True)),
            ('previous_attempt_archive', lambda: verify_attempt_archive(read(reg / 'pre_spec.json'), check_root)),
            ('protected_evidence', lambda: _verify_all_hashes(HOME, REPO)), ('prior_seals', verify_prior),
            ('published_score', lambda: verify_score(digest))]:
        try:
            v = fn()
            results[key] = v if key == 'protected_evidence' else True
        except Exception as exc:
            results[key] = {'error': str(exc)}
            errors.append(key + ': ' + str(exc))
    write((check_root or SCRATCH) / 'checks' / (label + '-post-hashes.json'), results)
    require(not errors, '; '.join(errors))


def run_container(name, doc, digest, reg):
    registration_guard(reg / 'pre_spec.json', digest, execution=True)
    cmd, output = docker_command(name, digest, reg)
    if (output / 'output-seal.json').exists():
        output_seal(output, digest)
        validate_output(output, name, doc, digest)
        print('REUSE verified ' + name, flush=True)
        return
    require(not output.exists() or not any(output.iterdir()), 'Partial output; refusing overwrite: ' + str(output))
    output.mkdir(parents=True, exist_ok=True)
    write(output / 'host_command.json', {'argv': cmd, 'utc_before': utc(), 'parent_pre_spec_sha256': digest})
    started, rc = time.monotonic(), None
    try:
        with (output / 'host_stdout.log').open('w') as stdout, (output / 'host_stderr.log').open('w') as stderr:
            print(shlex.join(cmd), flush=True)
            try:
                rc = subprocess.run(cmd, stdout=stdout, stderr=stderr, check=False,
                                    timeout=RUNTIME['host_watchdog_s']).returncode
            except subprocess.TimeoutExpired:
                rc = 124
                # Only this registered container name; bounded cleanup even if Docker is unresponsive.
                subprocess.run(['docker', 'kill', 't052-fix4-i7b-' + name.lower()],
                               stdout=stdout, stderr=stderr, check=False, timeout=20)
                raise RuntimeError('Container host deadline exceeded: ' + name)
    finally:
        write(output / 'host_timing.json', {'returncode': rc, 'elapsed_s': time.monotonic() - started, 'utc_after': utc()})
        post_hashes(name, reg, digest)
    require(rc == 0, 'Container failed; inspect ' + str(output))
    validate_output(output, name, doc, digest)
    output_seal(output, digest, create=True)


def verify_probe(digest):
    root = SCRATCH / 'probe-container'
    output_seal(root, digest)
    complete = read(root / 'probe/complete.json')
    require(complete['parent_pre_spec_sha256'] == digest and complete['compatibility_complete'] is True and
            complete['modes'] == ['binding', 'end-to-end'] and complete['corner'] == SS and
            all(complete[k] is True for k in ('RAM_ECO', 'no_persisted_ODB', 'no_verdict', 'end_to_end_complete')),
            'Wrong/incomplete native probe')


def run_probe(doc, digest, reg):
    cmd, output = docker_command('probe', digest, reg)
    require(not output.exists() or not any(output.iterdir()), 'Probe output exists; refuse overwrite')
    output.mkdir(parents=True, exist_ok=True)
    write(output / 'host_command.json', {'argv': cmd, 'utc_before': utc(), 'parent_pre_spec_sha256': digest})
    rc, started = None, time.monotonic()
    try:
        with (output / 'host_stdout.log').open('w') as stdout, (output / 'host_stderr.log').open('w') as stderr:
            print(shlex.join(cmd), flush=True)
            try:
                rc = subprocess.run(cmd, stdout=stdout, stderr=stderr, check=False,
                    timeout=RUNTIME['probe_host_watchdog_s']).returncode
            except subprocess.TimeoutExpired:
                rc = 124
                subprocess.run(['docker', 'kill', 't052-fix4-i7b-probe'], stdout=stdout, stderr=stderr,
                               check=False, timeout=20)
                raise RuntimeError('Probe host deadline exceeded')
    finally:
        write(output / 'host_timing.json', {'returncode': rc, 'elapsed_s': time.monotonic() - started, 'utc_after': utc()})
        post_hashes('probe', reg, digest)
    require(rc == 0, 'Native probe failed; inspect ' + str(output))
    complete = read(output / 'probe/complete.json')
    require(complete['parent_pre_spec_sha256'] == digest and complete['compatibility_complete'] is True,
            'Incomplete native probe')
    require(not list(output.rglob('*.odb')), 'Probe persisted an ODB')
    require(not any(p.name in ('results.json', 'results.md', 'current.json', 'job_done.json')
                    for p in output.rglob('*')), 'Probe wrote a verdict/production completion')
    output_seal(output, digest, create=True)
    verify_probe(digest)
    print('PROBE COMPLETE: review probe-container/probe before running --stage all; no verdict written', flush=True)


def score(doc, digest):
    current = SCRATCH / 'evaluation/current.json'
    if current.exists():
        verify_score(digest)
        return read(current)
    for name in NAMES:
        output_seal(SCRATCH / 'outputs' / name, digest)
    require(not current.parent.exists() or not any(current.parent.iterdir()), 'Partial evaluation; refuse overwrite')
    row = evaluate(REPO, SCRATCH, doc, digest)
    write(current, row)
    output_seal(current.parent, digest, create=True)
    return row


def report(doc, digest, errors):
    path = SCRATCH / 'evaluation/current.json'
    row = read(path) if path.exists() else {'status': 'CHƯA KIỂM', 'offline_v3_pass': None, 'offline_v2_pass': None}
    if not errors and path.exists():
        try:
            verify_score(digest)
        except Exception as exc:
            errors.append(str(exc))
    if errors:
        row = {**row, 'verdict_before_pipeline_error': row.get('offline_v3_pass'),
               'offline_v3_pass': None, 'offline_v2_pass': None, 'verdict_valid': False}
    write(SCRATCH / 'results.json', {'parent_pre_spec_sha256': digest, 'rules_sha256': RULES_SHA,
        'pipeline_complete_valid': not errors and row['status'] == 'MEASURED', 'errors': errors,
        'results': {'B600-ARE': row}, 'full_gates_pass': None, 'plan_compatible': False,
        'plan_conflict': 'plan.json:529', 'post_DRT_antenna': None})
    def fmt(v):
        return 'PASS' if v is True else 'FAIL' if v is False else 'CHƯA KIỂM'
    rules = row.get('rules', {})
    lines = ['# T052 I7B — B600-ARE, sàng lọc offline', '',
        '| R1 | R2 | R3 | R4′ | R5 | R6 | v2 | v3 |', '|---|---|---|---|---|---|---|---|',
        '| ' + ' | '.join([fmt(rules.get(k, {}).get('pass')) for k in
            ('R1', 'R2', 'R3', 'R4_prime', 'R5', 'R6')] + [fmt(row.get('offline_v2_pass')), fmt(row.get('offline_v3_pass'))]) + ' |',
        '', 'Một lượt đã đăng ký: 39 net (22 ECO + 17 nền), 49 gate, 196 diode. Không tự thử lại.',
        'R4′ giữ đủ 995 net; số thiếu là null và FAIL. Bộ đo giữ cách parse/coverage của I6B.',
        'STA mới TT/SS/FF và hội tụ data_long được đo sau diode; xem số thô trong evaluation/B600-ARE.json.',
        'PASS v3/v2 không là PASS gates.json. H-B còn xung đột plan.json:529.',
        'DRT/RCX/Magic, antenna sau DRT, pin-access và mô hình hiệu chuẩn: CHƯA KIỂM.']
    lines.extend('ERROR: ' + e for e in errors)
    (SCRATCH / 'results.md').write_text('\n'.join(lines) + '\n')


def main():
    global SCRATCH
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', choices=('all', 'self-test', 'probe', *STAGES), default='all')
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--local-check-dir', type=Path, help='Dry-run/self-test artifacts only; /tmp or this worktree')
    args = p.parse_args()
    check_root = args.local_check_dir
    if check_root:
        check_root = check_root.resolve()
        require(args.dry_run or args.stage == 'self-test', 'Local override cannot authorize physical execution')
        require(check_root != REPO and (check_root.is_relative_to(Path('/tmp')) or check_root.is_relative_to(REPO)),
                'Local checks must stay under /tmp or worktree')
    local = check_root or SCRATCH
    require(SCRATCH.resolve() == SCRATCH, 'Scratch symlink forbidden')
    active_registration = local / 'registration/pre_spec.json'
    if active_registration.exists():
        require(active_registration.read_bytes() == (FROZEN / 'pre_spec.json').read_bytes(),
                'Active registration belongs to an earlier attempt; archive it before any output writes')
    local.mkdir(parents=True, exist_ok=True)
    if args.stage == 'self-test':
        return subprocess.run([sys.executable, '-B', str(HERE / 'test_fix4_i7b.py'), '--output', str(local)],
            env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}, check=False).returncode
    with (local / '.runner.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        doc, digest, reg, errors = None, None, None, []
        try:
            doc, digest, reg = prepare(check_root)
            if args.dry_run:
                commands = []
                for name in (('probe',) if args.stage == 'probe' else NAMES):
                    cmd, _out = docker_command(name, digest, reg)
                    commands.append({'name': name, 'argv': cmd})
                    print(shlex.join(cmd), flush=True)
                write(local / 'dry-run/commands.json', commands)
                print(f'DRY-RUN OK: {len(doc["files"])} input + {len(doc["host_only_files"])} host hashes; no Docker')
            elif args.stage == 'probe':
                run_probe(doc, digest, reg)
            else:
                if args.stage not in ('prepare', 'report'):
                    verify_probe(digest)
                for stage in STAGES if args.stage == 'all' else (args.stage,):
                    if stage in ('control', 'b600-are'):
                        run_container('C' if stage == 'control' else 'B600-ARE', doc, digest, reg)
                    elif stage == 'evaluate':
                        score(doc, digest)
        except Exception as exc:
            errors.append(str(exc))
            write(local / ('errors/probe.json' if args.stage == 'probe' else 'errors/pipeline.json'), {'error': str(exc), 'traceback': traceback.format_exc()})
            print('ERROR: ' + str(exc), file=sys.stderr)
        finally:
            if doc:
                try:
                    post_hashes('pipeline-final', reg, digest, check_root)
                except Exception as exc:
                    errors.append(str(exc))
            if not args.dry_run and args.stage != 'probe':
                report(doc, digest, errors)
        return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
