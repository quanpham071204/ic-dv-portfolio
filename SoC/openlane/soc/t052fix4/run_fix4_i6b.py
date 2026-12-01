#!/usr/bin/env python3
"""One-command I6B pipeline; dry-run and self-test never invoke Docker."""
from __future__ import annotations

import argparse
import fcntl
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path[:0] = [str(HERE), str(HERE.parent)]
from fix4_i6b_common import (HOME, SCRATCH, PRIOR, I5, RULES, RULES_SHA, BASE_HEAD,
    SOURCE_COMMIT, CONTROL_SHA, IMAGE, POLICY, FINAL, NAMES, SS, registration_guard,
    derive_eco_nets, digest_object, parse_geometry, output_seal, tree_files,
    read, write, sha, require, views, utc)
from evaluate_fix4_i4 import _verify_all_hashes
from evaluate_fix4_v3 import evaluate, validate_measurement
import run_fix4_i4b as old_runner
import run_fix4_i5b as i5_runner

STAGES = ('prepare', 'measure-c', 'measure-b600', 'measure-b560', 'evaluate', 'report')


def verify_prior():
    i5_runner.verify_prior()
    path = I5 / 'registration/pre_spec.json'
    parent = sha(path)
    require(parent == path.with_suffix('.sha256').read_text().split()[0], 'I5B pre-spec changed')
    output_seal(I5 / 'outputs/C-antenna', parent)
    require(read(I5 / 'outputs/C-antenna/job_done.json')['complete'] is True, 'Incomplete sealed C')
    require(sha(I5 / 'outputs/C-antenna/frozen/soc_top.odb') == CONTROL_SHA, 'Wrong C ODB')
    require({k: sha(v) for k, v in views(I5 / 'outputs/C-antenna/frozen').items()} ==
            {k: sha(v) for k, v in views(PRIOR / 'inputs/k1_39/frozen').items()}, 'C views differ')
    prior_results = read(I5 / 'results.json')['results']
    require(all(prior_results[n]['offline_v2_pass'] is False for n in ('B600', 'B560', 'B600-AR', 'B560-AR')),
            'Historical I5B v2 FAIL record changed')
    src = HOME / 't052-fix4-I4A-scratch/attempts/attempt-2/fix2-analysis/sources'
    provenance = read(src / 'provenance.json')
    require(provenance['version'] == SOURCE_COMMIT, 'Wrong upstream source version')
    for name in ('AntennaChecker.cc', 'GlobalRouter.cpp', 'RepairAntennas.cpp'):
        require(sha(src / name) == provenance['files'][name]['sha256'], 'Upstream source hash changed')
    return parent


def source_files():
    rows = old_runner.source_files()
    known = {r['container'] for r in rows}
    def add(host, container):
        require(Path(host).is_file(), 'Missing registered input: ' + str(host))
        if container not in known:
            rows.append({'host': str(host), 'container': container, 'sha256': sha(host)})
            known.add(container)
    for root, target in ((PRIOR / 'inputs/k1_39', '/scratch_in/k1_39'),
                         (PRIOR / 'outputs/B600', '/prior/outputs/B600'),
                         (PRIOR / 'outputs/B560', '/prior/outputs/B560'),
                         (I5 / 'outputs/C-antenna', '/prior5/outputs/C-antenna')):
        for rel in tree_files(root):
            add(root / rel, target + '/' + rel)
    for root, target in ((PRIOR, '/prior'), (I5, '/prior5')):
        for rel in ('registration/pre_spec.json', 'registration/pre_spec.sha256'):
            add(root / rel, target + '/' + rel)
    for rel in ('worker_pre_spec.json', 'worker_pre_spec.sha256'):
        add(PRIOR / 'inputs' / rel, '/scratch_in/' + rel)
    add(I5 / 'results.json', '/prior5/results.json')
    add(I5 / 'results.md', '/prior5/results.md')
    add(RULES, '/rules/rules-v3.md')
    host_only = old_runner.host_only_files()
    for path in (HOME / 't052-fix4-protected.sha256', HOME / 't052-fix4-evidence.sha256',
                 HOME / 't052-fix4-rules-v2.md'):
        host_only.append({'host': str(path), 'sha256': sha(path)})
    for root in (HOME / 't052-fix4-I4-ref',
            HOME / 't052-fix4-I4A-scratch/attempts/attempt-2/fix2-analysis/sources'):
        for p in sorted(root.rglob('*')):
            if p.is_file():
                host_only.append({'host': str(p), 'sha256': sha(p)})
    return rows, host_only


def measurement_plans():
    ca = read(PRIOR / 'inputs/k1_39/audits/39/worker.json')
    plans, union = {}, set()
    for name in ('B600', 'B560'):
        root = PRIOR / 'outputs' / name
        ins = read(root / FINAL / 'insertion.json')
        require(ins['pass2_converged'] is True and read(root / 'job_done.json')['pass2_converged'] is True,
                'Source data_long did not converge')
        aa = read(root / 'audits/openroad-resizertimingpostgrt/worker.json')
        targets = derive_eco_nets(ins, ca, aa)
        union.update(targets['nets'])
        plans[name] = {'target_nets': targets['nets'], 'derivation': targets,
            'source_root': str(root), 'container_views': views(Path('/prior/outputs') / name / FINAL),
            'host_views': views(root / FINAL), 'insertion_sha256': sha(root / FINAL / 'insertion.json'),
            'audit_sha256': sha(root / 'audits/openroad-resizertimingpostgrt/worker.json')}
    from measure_t052 import def_components_and_nets
    _, cn, _ = def_components_and_nets(PRIOR / 'inputs/k1_39/frozen/soc_top.def')
    plans['C'] = {'target_nets': sorted(union & set(cn)), 'reference_only': True,
        'selection': 'union of candidate ECO sets intersect existing C DEF net names',
        'source_root': str(I5 / 'outputs/C-antenna'),
        'container_views': views('/prior5/outputs/C-antenna/frozen'),
        'host_views': views(I5 / 'outputs/C-antenna/frozen')}
    for name, plan in plans.items():
        base = Path(plan['source_root'])
        guide = base / 'sta' / SS / 'fresh.guide'
        prefix = '/prior5/outputs/C-antenna' if name == 'C' else '/prior/outputs/' + name
        # Require the guide to have been included in the sealed replay's hashes.
        worker = read(base / 'sta' / SS / 'worker.json')
        key = '/out/sta/' + SS + '/fresh.guide'
        require(worker['source_hashes'][key] == sha(guide), 'Unbound source replay guide')
        plan.update({'host_guide': str(guide), 'container_guide': prefix + '/sta/' + SS + '/fresh.guide',
                     'guide_sha256': sha(guide),
                     'view_sha256': {k: sha(p) for k, p in plan['host_views'].items()},
                     'targets_sha256': digest_object(plan['target_nets'])})
        require(plan['target_nets'], 'Empty ECO/reference net set')
        geometry = parse_geometry(guide)
        plan['preflight_missing_guide_nets'] = sorted(set(plan['target_nets']) - set(geometry))
        # Missing guides remain in the preregistered set and must fail R4'.
    return plans


def prepare(dry_run=False):
    require(REPO == HOME / 'soc-teleport-agy-t052-fix4-I4B', 'Wrong worktree')
    require(SCRATCH.resolve() == SCRATCH, 'Scratch must not be a symlink')
    require(sha(RULES) == RULES_SHA, 'Frozen v3 rules changed')
    parent5 = verify_prior()
    hashes = _verify_all_hashes(HOME, REPO)
    write(SCRATCH / 'checks/preflight-hashes.json', hashes)
    reg = SCRATCH / ('dry-run/registration' if dry_run else 'registration')
    path = reg / 'pre_spec.json'
    if path.exists():
        digest = path.with_suffix('.sha256').read_text().split()[0]
        doc = registration_guard(path, digest)
        require(doc['measurements'] == measurement_plans(), 'Frozen ECO/source plan changed')
        return doc, digest, reg
    plans = measurement_plans()
    files, host_only = source_files()
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip()
    ancestor = subprocess.run(['git', 'merge-base', '--is-ancestor', BASE_HEAD, head], cwd=REPO, check=False)
    require(ancestor.returncode == 0, 'Worktree is not based on requested HEAD')
    doc = {'schema': 'T052-fix4-I6B-v3', 'frozen_utc': utc(),
        'registration_mode': 'dry-run-preview' if dry_run else 'execution',
        'base_head': BASE_HEAD, 'code_head_at_registration': head, 'image': IMAGE,
        'rules_sha256': RULES_SHA, 'rules_changed_after_observing_I5B': True,
        'historical_I5B_v2_pass': False, 'source_I5B_pre_spec_sha256': parent5,
        'source_I4B_pre_spec_sha256': sha(PRIOR / 'registration/pre_spec.json'),
        'policy': POLICY, 'additional_variants': [], 'measurements': plans,
        'source_commit': SOURCE_COMMIT, 'files': files, 'host_only_files': host_only,
        'stage_order': list(STAGES), 'plan_compatible': False, 'plan_conflict': 'plan.json:529',
        'non_antenna_evidence': 'reuse SHA-verified sealed audit/STA; recalculate unchanged production v2 rules',
        'limitations': ['Guide boxes reconstruct GRT segments, not exact original internal routing or DRT wires',
            'No new route search; compare all native segments before/after checking, including non-ECO nets',
            'A missing guide, native segment or finite ratio report is null and fails R4 prime',
            'Background antennas are reported only; post-DRT antenna/RCX/Magic remain unchecked',
            'No additional B600-ARE registered; no antenna repair performed in this pipeline']}
    write(path, doc)
    digest = sha(path)
    path.with_suffix('.sha256').write_text(digest + '  pre_spec.json\n')
    registration_guard(path, digest)
    print('PRE-SPEC ' + digest + ' ' + doc['frozen_utc'], flush=True)
    return doc, digest, reg


def docker_command(name, digest, reg):
    require(name in NAMES, 'Unregistered measurement')
    output = SCRATCH / 'outputs' / name
    cmd = ['flock', str(HOME / '.openlane.lock'), 'docker', 'run', '--rm', '--read-only',
        '--network=none', '--pull=never', '--memory=8g', '--cap-drop=ALL',
        '--security-opt=no-new-privileges', '--pids-limit=256', '--user', f'{os.getuid()}:{os.getgid()}',
        '--name', 't052-fix4-i6b-' + name.lower(), '-e', 'HOME=/out', '-e', 'TMPDIR=/out',
        '-e', 'PYTHONDONTWRITEBYTECODE=1', '-e', 'I6B_PRE_SPEC_SHA256=' + digest]
    mounts = [(REPO / 'SoC', '/work', 'ro'), (PRIOR / 'inputs', '/scratch_in', 'ro'),
        (PRIOR, '/prior', 'ro'), (I5, '/prior5', 'ro'), (reg, '/guard', 'ro'),
        (RULES, '/rules/rules-v3.md', 'ro'), (HOME / 'm6-pdk', '/pdk', 'ro'),
        (old_runner.RUN, '/t042d', 'ro'), (output, '/out', 'rw')]
    for host, target, mode in mounts:
        require(host.resolve() == host, 'Symlink mount is forbidden: ' + str(host))
        require(mode == 'ro' or host.is_relative_to(SCRATCH), 'Writable mount escapes I6B scratch')
        # --mount fails if a source is missing; it never creates an old input directory.
        cmd.extend(('--mount', 'type=bind,src=' + str(host) + ',dst=' + target +
                    (',readonly' if mode == 'ro' else '')))
    cmd.extend(('--workdir', '/out', '--entrypoint', 'python3', IMAGE, '-B',
                '/work/openlane/soc/t052fix4/container_exec_i6b.py', '--name', name))
    return cmd, output


def post_hashes(label, reg, digest):
    results, errors = {}, []
    for key, fn in [('inputs', lambda: registration_guard(reg / 'pre_spec.json', digest)),
                    ('protected_evidence', lambda: _verify_all_hashes(HOME, REPO)),
                    ('prior_seals', verify_prior),
                    ('published_score', lambda: verify_score(digest))]:
        try:
            value = fn()
            results[key] = value if key == 'protected_evidence' else True
        except Exception as exc:
            errors.append(str(exc))
            results[key] = {'error': str(exc)}
    write(SCRATCH / 'checks' / (label + '-post-hashes.json'), results)
    require(not errors, '; '.join(errors))


def verify_score(digest):
    current = SCRATCH / 'evaluation/current.json'
    if not current.exists():
        return
    seal = read(SCRATCH / 'evaluation/score-seal.json')
    require(seal['parent_pre_spec_sha256'] == digest, 'Stale/unbound evaluation')
    expected = {'current.json', 'B600.v3.json', 'B560.v3.json',
                'B600.legacy-i4.json', 'B560.legacy-i4.json'}
    require(set(seal['files']) == expected, 'Evaluation seal coverage missing')
    for rel, value in seal['files'].items():
        require(sha(current.parent / rel) == value, 'Evaluation changed: ' + rel)
    rows = read(current)
    require(set(rows) == {'B600', 'B560'} and all(rows[n] == read(current.parent / (n + '.v3.json'))
            and rows[n]['parent_pre_spec_sha256'] == digest for n in rows), 'Evaluation rows differ')
    for name in NAMES:
        output_seal(SCRATCH / 'outputs' / name, digest)


def run_container(name, doc, digest, reg):
    registration_guard(reg / 'pre_spec.json', digest, execution=True)
    cmd, output = docker_command(name, digest, reg)
    if (output / 'output-seal.json').exists():
        output_seal(output, digest)
        validate_measurement(output, name, doc, digest)
        print('REUSE verified I6B measurement ' + name, flush=True)
        return
    require(not output.exists() or not any(output.iterdir()), 'Partial output; refuse overwrite: ' + str(output))
    output.mkdir(parents=True, exist_ok=True)
    write(output / 'host_command.json', {'argv': cmd, 'utc_before': utc(), 'parent_pre_spec_sha256': digest})
    print(shlex.join(cmd), flush=True)
    started, rc = time.monotonic(), None
    try:
        with (output / 'host_stdout.log').open('w') as stdout, (output / 'host_stderr.log').open('w') as stderr:
            rc = subprocess.run(cmd, stdout=stdout, stderr=stderr, check=False).returncode
    finally:
        write(output / 'host_timing.json', {'returncode': rc, 'elapsed_s': time.monotonic() - started, 'utc_after': utc()})
        post_hashes(name, reg, digest)
    require(rc == 0, 'Container failed; see ' + str(output))
    validate_measurement(output, name, doc, digest)
    output_seal(output, digest, create=True)


def score(doc, digest):
    results = {}
    for name in NAMES:
        output_seal(SCRATCH / 'outputs' / name, digest)
        validate_measurement(SCRATCH / 'outputs' / name, name, doc, digest)
    for name in ('B600', 'B560'):
        try:
            results[name] = evaluate(REPO, SCRATCH, name, doc, digest)
        except Exception as exc:
            results[name] = {'variant': name, 'status': 'ERROR', 'offline_v3_pass': None, 'error': str(exc)}
            write(SCRATCH / 'errors' / (name + '.json'), {**results[name], 'traceback': traceback.format_exc()})
    write(SCRATCH / 'evaluation/current.json', results)
    require(all(r['status'] != 'ERROR' for r in results.values()), 'Evaluator failed; inspect errors/')
    write(SCRATCH / 'evaluation/score-seal.json', {'parent_pre_spec_sha256': digest,
        'files': {rel: sha(SCRATCH / 'evaluation' / rel) for rel in
            ('current.json', 'B600.v3.json', 'B560.v3.json', 'B600.legacy-i4.json', 'B560.legacy-i4.json')}})
    return results


def report(doc, digest, errors):
    if not errors:
        try:
            verify_score(digest)
        except Exception as exc:
            errors.append(str(exc))
    path = SCRATCH / 'evaluation/current.json'
    results = read(path) if path.exists() else {}
    for name in ('B600', 'B560'):
        results.setdefault(name, {'status': 'CHƯA KIỂM', 'offline_v3_pass': None})
    if errors:
        for row in results.values():
            row['verdict_before_pipeline_error'] = row.get('offline_v3_pass')
            row['offline_v3_pass'] = None
            row['verdict_valid'] = False
    complete = not errors and all(r['status'] == 'MEASURED' for r in results.values())
    write(SCRATCH / 'results.json', {'rules_sha256': RULES_SHA, 'parent_pre_spec_sha256': digest,
        'pipeline_complete_valid': complete, 'errors': errors, 'results': results,
        'C_reference_measurement': str(SCRATCH / 'outputs/C/measurement.json'),
        'historical_I5B_v2_pass': False, 'rules_changed_after_observing_I5B': True,
        'full_gates_pass': None, 'plan_compatible': False, 'post_DRT_antenna': None})
    def fmt(v):
        return 'PASS' if v is True else 'FAIL' if v is False else 'CHƯA KIỂM'
    lines = ['# T052 I6B — sàng lọc offline v3, phép đo mới', '',
        'Luật đổi sau khi thấy số I5B; I5B/v2 giữ nguyên FAIL. Không tuyên bố lại kết quả cũ.', '',
        '| Ứng viên | R1 | R2 | R3 | R4′ | R5 | R6 | v3 |',
        '|---|---|---|---|---|---|---|---|']
    for name, row in results.items():
        vals = [fmt(row.get('rules', {}).get(k, {}).get('pass'))
                for k in ('R1', 'R2', 'R3', 'R4_prime', 'R5', 'R6')]
        lines.append('| ' + ' | '.join([name, *vals, fmt(row.get('offline_v3_pass'))]) + ' |')
    lines.extend(['', '| Ứng viên | Tập ECO | Có số | Vi phạm | Thiếu | Nền vi phạm (tham khảo) |',
                  '|---|---:|---:|---:|---:|---:|'])
    for name, row in results.items():
        r4 = row.get('rules', {}).get('R4_prime', {})
        vals = [str(r4.get(k)) for k in ('target_count', 'measured_count')]
        vals += [str(len(r4[k])) if k in r4 else 'null' for k in
                 ('violating_nets', 'missing_nets', 'background_violating_nets_reference_only')]
        lines.append('| ' + ' | '.join([name, *vals]) + ' |')
    lines.extend(['', 'C=K1_39 đo cùng read_guides + check_antennas trên hợp tên ECO còn tồn tại, chỉ tham khảo.',
        'R1–R3/R5/R6 tính lại từ audit/STA đã niêm phong; chỉ antenna được đo vật lý mới trong I6B.',
        'Không reroute; không chèn lại; không đăng ký ARE. Guide được tái dựng thành segment GRT, không là dây DRT.',
        'PASS v3 không là PASS gates.json; H-B còn xung đột plan.json:529.',
        'DRT/RCX/Magic, antenna sau DRT, pin-access/SRAM API, mô hình hiệu chuẩn: CHƯA KIỂM.'])
    lines.extend('ERROR: ' + err for err in errors)
    (SCRATCH / 'results.md').write_text('\n'.join(lines) + '\n')
    return complete


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('all', 'self-test', *STAGES), default='all')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    SCRATCH.mkdir(exist_ok=True)
    if args.stage == 'self-test':
        env = {**os.environ, 'TMPDIR': str(SCRATCH / 'checks/tmp'), 'PYTHONDONTWRITEBYTECODE': '1'}
        Path(env['TMPDIR']).mkdir(parents=True, exist_ok=True)
        return subprocess.run([sys.executable, '-B', str(HERE / 'test_fix4_i6b.py')], env=env, check=False).returncode
    with (SCRATCH / '.runner.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        doc, digest, reg, errors = None, None, None, []
        try:
            doc, digest, reg = prepare(args.dry_run)
            if args.dry_run:
                commands = []
                for name in ('C', 'B600', 'B560'):
                    cmd, _ = docker_command(name, digest, reg)
                    commands.append({'name': name, 'argv': cmd})
                    print(shlex.join(cmd), flush=True)
                write(SCRATCH / 'dry-run/commands.json', commands)
                print(f'DRY-RUN OK: {len(doc["files"])} input + {len(doc["host_only_files"])} host hashes; no Docker')
            else:
                for stage in STAGES if args.stage == 'all' else (args.stage,):
                    if stage.startswith('measure-'):
                        run_container(stage.removeprefix('measure-').upper(), doc, digest, reg)
                    elif stage == 'evaluate':
                        score(doc, digest)
                    # prepare and report are handled once outside this loop.
        except Exception as exc:
            errors.append(str(exc))
            write(SCRATCH / 'errors/pipeline.json', {'error': str(exc), 'traceback': traceback.format_exc()})
            print('ERROR: ' + str(exc), file=sys.stderr)
        finally:
            if doc:
                try:
                    post_hashes('pipeline-final', reg, digest)
                except Exception as exc:
                    errors.append(str(exc))
            if not args.dry_run:
                report(doc, digest, errors)
        return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
