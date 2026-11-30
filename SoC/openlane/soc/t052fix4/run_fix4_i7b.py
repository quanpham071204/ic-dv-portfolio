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
    BASE_HEAD, IMAGE, POLICY, METER, FINAL, SS, CORNERS, NAMES, derive_plan,
    registration_guard, output_seal, tree_files, read, write, sha, require, utc, views, digest_object)
from evaluate_fix4_i4 import _verify_all_hashes
from evaluate_fix4_i7b import evaluate, validate_output
import run_fix4_i6b as i6runner

FROZEN = REPO / 'AI/T052-fix4-I7B-FIX1-registration'
OLD_FROZEN = REPO / 'AI/T052-fix4-I7B-registration'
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
    """Register attempt 2 separately; the failed attempt 1 remains immutable."""
    from archive_fix4_i7b_fix1 import verify_archive
    from diagnose_fix4_i7b_fix1 import ATTEMPT1_SHA, ATTEMPT1_HEAD
    archive = verify_archive(attempt_archive)
    require(sha(OLD_FROZEN / 'pre_spec.json') == ATTEMPT1_SHA, 'Attempt 1 pre-spec changed')
    old = read(OLD_FROZEN / 'pre_spec.json')
    require(REPO == HOME / 'soc-teleport-agy-t052-fix4-I4B', 'Wrong worktree')
    parent = verify_prior()
    hashes = _verify_all_hashes(HOME, REPO)
    plan = derive_plan()
    files, host_only = i6runner.source_files()
    known = {r['container'] for r in files}
    def add(path, target):
        if target not in known:
            files.append({'host': str(path), 'container': target, 'sha256': sha(path)})
            known.add(target)
    for root, target in ((I6 / 'outputs', '/prior6/outputs'), (I6 / 'evaluation', '/prior6/evaluation'),
                         (I6 / 'registration', '/prior6/registration')):
        for rel in tree_files(root):
            add(root / rel, target + '/' + rel)
    add(I6 / 'results.json', '/prior6/results.json')
    add(I6 / 'results.md', '/prior6/results.md')
    add(HOME / 't052-fix4-rules-v2.md', '/rules/rules-v2.md')
    sources = {}
    for name in NAMES:
        candidate = name == 'B600-ARE'
        root = PRIOR / 'outputs/B600' if candidate else I5 / 'outputs/C-antenna'
        prefix = '/prior/outputs/B600' if candidate else '/prior5/outputs/C-antenna'
        final = FINAL if candidate else 'frozen'
        sources[name] = {'host_views': views(root / final), 'container_views': views(Path(prefix) / final),
            'views_sha256': {k: sha(p) for k, p in views(root / final).items()},
            'host_guide': str(root / 'sta' / SS / 'fresh.guide'),
            'container_guide': prefix + '/sta/' + SS + '/fresh.guide',
            'guide_sha256': sha(root / 'sta' / SS / 'fresh.guide'),
            'host_audit': str(root / 'audits/openroad-resizertimingpostgrt/worker.json'),
            'container_job': prefix + '/job_done.json',
            'host_native_segments': str(I6 / 'outputs' / ('B600' if candidate else 'C') / 'before.segments')}
    from measure_t052 import def_components_and_nets
    _, cnet, _ = def_components_and_nets(PRIOR / 'inputs/k1_39/frozen/soc_top.def')
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip()
    require(subprocess.run(['git', 'merge-base', '--is-ancestor', BASE_HEAD, head], cwd=REPO).returncode == 0,
            'Wrong base HEAD')
    opts = read(PRIOR / 'outputs/B600' / FINAL / 'insertion.json')['fix4_options']
    doc = {'schema': 'T052-fix4-I7B-ARE-v1', 'frozen_utc': utc(), 'registration_mode': 'execution',
        'base_head': BASE_HEAD, 'code_head_at_registration': head, 'image': IMAGE,
        'names': list(NAMES), 'rules_sha256': RULES_SHA, 'v2_rules_sha256': V2_SHA,
        'policy': POLICY, 'meter': METER, 'plan': plan, 'sources': sources,
        'control_targets': sorted(set(plan['target_nets']) & set(cnet)),
        'source_I6B_pre_spec_sha256': parent, 'files': files, 'host_only_files': host_only,
        'preflight_protected_evidence': hashes, 'stage_order': list(STAGES),
        'non_antenna': 'Fresh direct B600/C guide import, one incremental session and STA on all 3 corners',
        'control_protocol': 'Same empty incremental session; zero dirty nets and ALL routes invariant',
        'measurement_parameters': {'corner': SS, 'antenna': 'verbose engine VIOLATED bit, finite numeric ratio/area tokens',
            'coverage': 'every target needs live net, guide-derived native geometry, Pin/Layer and complete ratio pairs',
            'RC': 'same inherited nominal TLEF RC and layer adjustments as I4B/I5B, no auxiliary GRT',
            'STA_report_digits': 17, 'data_long_target_um': opts['data_long_target_um'],
            'data_long_slew_threshold_ns': opts['dl_slew_threshold_ns'],
            'R3': {'leaves_per_corner_edge': 3001, 'corners': 3, 'edges': 2, 'outside_delta_ns_max': .03,
                'tt_rise_latency_ns_max': 3.197331, 'ss_leaf_latency_ns_max': 7.5,
                'skew_delta_vs_d39_ns_max': .25, 'both_latency_delta_vs_d39_ns_max': .50},
            'R6': {'setup_min_ns': 4, 'hold_min_ns': .02, 'tt_setup_min_ns': 12,
                'tt_hold_min_ns': .15, 'ff_hold_min_ns': .035, 'ss_resetn_hold_min_ns': .30,
                'zero_margin_upper_slew_cap_max': [60, 60], 'zero_margin_reduction_slew_cap_min': [150, 150],
                'macro_total_env_stub_cap_required': 51, 'macro_stub_um_max': 25, 'macro_cap_pf_max': .018,
                'new_GRT_vs_C_and_d39': 0, 'overflow': 0, 'coverage_hash_topology_errors': 0}},
        'verdict': {'v2': 'R1-R6 AND; same meter, whole-chip new-violation subset, coverage required',
            'v3': 'R1-R3,R5,R6 unchanged; R4_prime all 995 original nets, null or violation FAIL',
            'float_comparison': 'raw finite floats, never rounded display', 'gates_json_pass': None},
        'stop_conditions': ['Any changed/missing source hash, rule, protected/evidence file: ERROR, invalidate score',
            'No legal site within bounds, incorrect gate, extra cell/net, existing cell/terminal change: stop',
            'Native route changes outside 39 nets, or C route changes: stop, retain all output',
            'Never retry/tune automatically; partial output is refused, not deleted or overwritten',
            'Overflow, convergence, slew/cap, clock/timing failures: score FAIL without rescue optimization',
            'Missing antenna target measurement: FAIL, never infer clean; preserve 128 missing baseline names'],
        'limitations': ['Guide reconstruction is GRT evidence, not DRT/signoff',
            'read_guides warns about RC; annotation and coverage must validate actual new STA, otherwise FAIL',
            '196 diodes are a fixed hypothesis, no guarantee of antenna/timing closure',
            'No zero-margin re-interpretation or new short-net meter from I7A in this registration'],
        'plan_compatible': False, 'plan_conflict': 'plan.json:529', 'post_DRT_antenna': None}
    for path in (OLD_FROZEN / 'pre_spec.json', OLD_FROZEN / 'pre_spec.sha256',
                 REPO / 'AI/T052-fix4-I7B-FIX1-diagnosis.json', REPO / 'AI/T052-fix4-I7B-FIX1-ANCHORS.tsv'):
        doc['host_only_files'].append({'host': str(path), 'sha256': sha(path)})
    doc['attempt'] = 2
    doc['previous_attempt'] = {'attempt': 1, 'pre_spec_sha256': ATTEMPT1_SHA,
        'code_head': ATTEMPT1_HEAD, 'status': 'FAIL_MUTATION', 'failure': 'sink.getNet() == net',
        'first_event': 'T052_ARE_diode_1', 'anchor': 'wire5099/A', 'net': 'T052_buf_119_out',
        'raw_tree_sha256': digest_object(archive['files']['raw']),
        'registered_code_tree_sha256': digest_object(archive['files']['registered-code']),
        'external_log_tree_sha256': digest_object(archive['files']['external-log']),
        'runtime_archive': str(HOME / 't052-fix4-I7B-attempt-1')}
    mutable = {'frozen_utc', 'code_head_at_registration', 'files', 'host_only_files'}
    require(all(doc[k] == v for k, v in old.items() if k not in mutable),
            'Attempt 2 changed an experiment field outside code/timestamp/lineage')
    return doc


def verify_attempt_archive(doc, check_root=None):
    from archive_fix4_i7b_fix1 import verify_archive
    previous = doc['previous_attempt']
    path = (check_root / 'attempt-1') if check_root else Path(previous['runtime_archive'])
    archive = verify_archive(path)
    for key, part in (('raw_tree_sha256', 'raw'), ('registered_code_tree_sha256', 'registered-code'),
                      ('external_log_tree_sha256', 'external-log')):
        require(digest_object(archive['files'][part]) == previous[key], 'Attempt 1 archive lineage changed: ' + key)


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
    require(name in NAMES, 'Unregistered candidate')
    output = SCRATCH / 'outputs' / name
    cmd = ['flock', str(HOME / '.openlane.lock'), 'docker', 'run', '--rm', '--read-only',
        '--network=none', '--pull=never', '--memory=8g', '--cap-drop=ALL',
        '--security-opt=no-new-privileges', '--pids-limit=256', '--user', f'{os.getuid()}:{os.getgid()}',
        '--name', 't052-fix4-i7b-' + name.lower(), '-e', 'HOME=/out', '-e', 'TMPDIR=/out',
        '-e', 'PYTHONDONTWRITEBYTECODE=1', '-e', 'I7B_PRE_SPEC_SHA256=' + digest]
    mounts = [(REPO / 'SoC', '/work', 'ro'), (PRIOR / 'inputs', '/scratch_in', 'ro'),
        (PRIOR, '/prior', 'ro'), (I5, '/prior5', 'ro'), (I6, '/prior6', 'ro'), (reg, '/guard', 'ro'),
        (RULES, '/rules/rules-v3.md', 'ro'), (HOME / 't052-fix4-rules-v2.md', '/rules/rules-v2.md', 'ro'),
        (HOME / 'm6-pdk', '/pdk', 'ro'), (i6runner.old_runner.RUN, '/t042d', 'ro'), (output, '/out', 'rw')]
    for host, target, mode in mounts:
        require(host.resolve() == host, 'Symlink mount forbidden: ' + str(host))
        require(mode == 'ro' or host.is_relative_to(SCRATCH), 'Writable mount escapes I7B scratch')
        cmd.extend(('--mount', 'type=bind,src=' + str(host) + ',dst=' + target + (',readonly' if mode == 'ro' else '')))
    cmd.extend(('--workdir', '/out', '--entrypoint', 'python3', IMAGE, '-B',
                '/work/openlane/soc/t052fix4/container_exec_i7b.py', '--name', name))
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
            rc = subprocess.run(cmd, stdout=stdout, stderr=stderr, check=False).returncode
    finally:
        write(output / 'host_timing.json', {'returncode': rc, 'elapsed_s': time.monotonic() - started, 'utc_after': utc()})
        post_hashes(name, reg, digest)
    require(rc == 0, 'Container failed; inspect ' + str(output))
    validate_output(output, name, doc, digest)
    output_seal(output, digest, create=True)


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
    p.add_argument('--stage', choices=('all', 'self-test', *STAGES), default='all')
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
                for name in NAMES:
                    cmd, _out = docker_command(name, digest, reg)
                    commands.append({'name': name, 'argv': cmd})
                    print(shlex.join(cmd), flush=True)
                write(local / 'dry-run/commands.json', commands)
                print(f'DRY-RUN OK: {len(doc["files"])} input + {len(doc["host_only_files"])} host hashes; no Docker')
            else:
                for stage in STAGES if args.stage == 'all' else (args.stage,):
                    if stage in ('control', 'b600-are'):
                        run_container('C' if stage == 'control' else 'B600-ARE', doc, digest, reg)
                    elif stage == 'evaluate':
                        score(doc, digest)
        except Exception as exc:
            errors.append(str(exc))
            write(local / 'errors/pipeline.json', {'error': str(exc), 'traceback': traceback.format_exc()})
            print('ERROR: ' + str(exc), file=sys.stderr)
        finally:
            if doc:
                try:
                    post_hashes('pipeline-final', reg, digest, check_root)
                except Exception as exc:
                    errors.append(str(exc))
            if not args.dry_run:
                report(doc, digest, errors)
        return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
