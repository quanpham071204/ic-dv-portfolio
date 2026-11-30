#!/usr/bin/env python3
"""One-command I5B pipeline. No Docker access during dry-run or offline scoring."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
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
from fix4_i5b_common import (HOME, SCRATCH, PRIOR, RULES, RULES_SHA, CONTROL_SHA, BASE_HEAD,
    IMAGE, FINAL, POLICY, VARIANTS, registration_guard, tree_files, verify_tree,
    output_seal, read, write, sha, require, verify_seal)
from evaluate_fix4_i4 import _verify_all_hashes
from evaluate_fix4_v2 import antenna_nets, evaluate
import run_fix4_i4b as previous

STAGES = ('prepare', 'control-antenna', 'rescore', 'b600-ar', 'b560-ar', 'evaluate', 'pin-access', 'report')


def utc():
    return datetime.now(timezone.utc).isoformat()


def verify_prior():
    doc = read(PRIOR / 'registration/pre_spec.json')
    require(sha(PRIOR / 'registration/pre_spec.json') ==
            (PRIOR / 'registration/pre_spec.sha256').read_text().split()[0], 'I4B registration changed')
    seal = verify_seal(PRIOR / 'inputs/k1_39', doc['reused_control']['parent_pre_spec_sha256'])
    require(seal['files']['frozen/soc_top.odb'] == CONTROL_SHA, 'Wrong control ODB')
    parent = sha(PRIOR / 'registration/pre_spec.json')
    for name in ('B600', 'B560'):
        previous.output_seal(PRIOR / 'outputs' / name, parent)
        require(read(PRIOR / 'outputs' / name / 'job_done.json')['complete'] is True,
                'Incomplete previous candidate')
    return seal


def files_to_register():
    # The old discovery routine is read-only; its constants refer to I4B inputs.
    rows = previous.source_files()
    known = {r['container'] for r in rows}
    def add(host, container):
        if container not in known:
            rows.append({'host': str(host), 'container': container, 'sha256': sha(host)})
            known.add(container)
    for directory, target in ((PRIOR / 'inputs/k1_39', '/scratch_in/k1_39'),
            (PRIOR / 'outputs/B600', '/prior/outputs/B600'),
            (PRIOR / 'outputs/B560', '/prior/outputs/B560')):
        for rel in tree_files(directory):
            add(directory / rel, target + '/' + rel)
    for rel in ('registration/pre_spec.json', 'registration/pre_spec.sha256',
                'inputs/worker_pre_spec.json', 'inputs/worker_pre_spec.sha256'):
        target = '/scratch_in/' + Path(rel).name if rel.startswith('inputs/') else '/prior/' + rel
        add(PRIOR / rel, target)
    add(RULES, '/rules/rules-v2.md')
    # Exact local upstream references used to select the repair method.
    refs = HOME / 't052-fix4-I4A-scratch/attempts/attempt-2/fix2-analysis/sources'
    host_only = previous.host_only_files()
    for p in [refs / n for n in ('GlobalRouter.cpp', 'RepairAntennas.cpp', 'provenance.json')]:
        host_only.append({'host': str(p), 'sha256': sha(p)})
    for p in sorted((HOME / 't052-fix4-I4-ref').rglob('*')):
        if p.is_file():
            host_only.append({'host': str(p), 'sha256': sha(p)})
    host_only.append({'host': str(HOME / 't052-fix4-R-scratch/codexA-I4B-RASOAT.md'),
                      'sha256': sha(HOME / 't052-fix4-R-scratch/codexA-I4B-RASOAT.md')})
    return rows, host_only


def prepare(dry_run=False):
    require(REPO == HOME / 'soc-teleport-agy-t052-fix4-I4B', 'Wrong worktree')
    branch = subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip()
    require(branch == 't052-fix4-I4B/20261129', 'Wrong branch')
    require(sha(RULES) == RULES_SHA, 'Frozen rules changed')
    verify_prior()
    hashes = _verify_all_hashes(HOME, REPO)
    write(SCRATCH / 'checks/preflight_hashes.json', hashes)
    reg = SCRATCH / ('dry-run/registration' if dry_run else 'registration')
    path = reg / 'pre_spec.json'
    if path.exists():
        digest = path.with_suffix('.sha256').read_text().split()[0]
        return registration_guard(path, digest), digest, reg
    variants = {}
    for name in VARIANTS:
        base = name.removesuffix('-AR')
        targets = sorted(n for n in antenna_nets(PRIOR / 'outputs' / base / 'check-antennas/reports/antenna.rpt')
                         if n.startswith('T052_buf_') and n.endswith('_out'))
        require(len(targets) == (28 if base == 'B600' else 29), 'Reviewed ECO antenna target set drift')
        variants[name] = {'source': base, 'source_odb_sha256': sha(PRIOR / 'outputs' / base / FINAL / 'soc_top.odb'),
                          'target_nets': targets, 'repair': POLICY}
    rows, host_only = files_to_register()
    doc = {'schema': 'T052-fix4-I5B-v2', 'frozen_utc': utc(),
           'registration_mode': 'dry-run-preview' if dry_run else 'execution',
           'rules_sha256': RULES_SHA, 'rules_path': str(RULES), 'image': IMAGE,
           'base_head': BASE_HEAD, 'branch': branch, 'repair_policy': POLICY, 'variants': variants,
           'control': {'name': 'K1_39', 'odb_sha256': CONTROL_SHA,
                       'seal_sha256': sha(PRIOR / 'inputs/k1_39/seal.json'),
                       'sta': 'same incremental STA function with empty ECO journal; copy exact sealed ODB/views',
                       'antenna': 'remeasure with identical I4B auxiliary full-chip GRT script/config'},
           'antenna_script_sha256': sha(HERE / 'check_grt_antennas_i4b.tcl'),
           'legacy_evaluator_sha256': sha(HERE / 'evaluate_fix4_i4.py'),
           'files': rows, 'host_only_files': host_only,
           'source_parent_sha256': sha(PRIOR / 'registration/pre_spec.json'),
           'source_worker_sha256': sha(PRIOR / 'inputs/worker_pre_spec.json'),
           'stage_order': list(STAGES), 'plan_compatible': False, 'plan_conflict': 'plan.json:529',
           'forbidden': ['tag', 'full flow', 'DRT', 'Magic', 'write prior evidence', 'move existing cells'],
           'limitations': ['Fixed four diodes per functional sink, one pass; no guaranteed antenna closure',
               'Repair touches only the 28/29 preregistered ECO output nets',
               'Non-ECO nets may newly violate after auxiliary full-chip GRT',
               'GRT antenna is not post-DRT antenna; SRAM API and RCX remain unchecked']}
    write(path, doc)
    digest = sha(path)
    path.with_suffix('.sha256').write_text(digest + '  pre_spec.json\n')
    registration_guard(path, digest)
    print('PRE-SPEC ' + digest + ' ' + doc['frozen_utc'] + ' ' + doc['registration_mode'], flush=True)
    return doc, digest, reg


def docker_command(stage, digest, reg):
    require(stage in ('control-antenna', 'b600-ar', 'b560-ar', 'pin-b600-ar', 'pin-b560-ar'), 'Bad stage')
    name = 'C-antenna' if stage == 'control-antenna' else stage.removeprefix('pin-').upper()
    output = SCRATCH / ('pins' if stage.startswith('pin-') else 'outputs') / name
    cmd = ['flock', str(HOME / '.openlane.lock'), 'docker', 'run', '--rm', '--read-only',
           '--network=none', '--pull=never', '--memory=8g', '--user', f'{os.getuid()}:{os.getgid()}',
           '--name', 't052-fix4-i5b-' + stage,
           '-e', 'HOME=/out', '-e', 'TMPDIR=/out', '-e', 'PYTHONDONTWRITEBYTECODE=1',
           '-e', 'I5B_PRE_SPEC_SHA256=' + digest]
    mounts = [(REPO / 'SoC', '/work', 'ro'), (PRIOR / 'inputs', '/scratch_in', 'ro'),
              (PRIOR, '/prior', 'ro'), (reg, '/guard', 'ro'), (RULES, '/rules/rules-v2.md', 'ro'),
              (HOME / 'm6-pdk', '/pdk', 'ro'), (previous.RUN, '/t042d', 'ro'), (output, '/out', 'rw')]
    if stage.startswith('pin-'):
        mounts.append((SCRATCH / 'outputs' / name, '/candidate', 'ro'))
    for host, target, mode in mounts:
        require(mode == 'ro' or host.is_relative_to(SCRATCH), 'Writable mount escapes scratch')
        cmd.extend(('-v', f'{host}:{target}:{mode}'))
    cmd.extend(('--workdir', '/out', '--entrypoint', 'python3', IMAGE, '-B',
                '/work/openlane/soc/t052fix4/container_exec_i5b.py', '--stage', stage))
    return cmd, output


def post_hashes(stage, reg, digest):
    results = {}
    # Attempt every independent check even if the previous one fails.
    errors = []
    for key, fn in [('registration_inputs', lambda: registration_guard(reg / 'pre_spec.json', digest)),
                    ('protected_evidence', lambda: _verify_all_hashes(HOME, REPO))]:
        try:
            value = fn()
            results[key] = value if key == 'protected_evidence' else True
        except Exception as exc:
            results[key] = {'error': str(exc)}
            errors.append(str(exc))
    write(SCRATCH / 'checks' / (stage + '-post-hashes.json'), results)
    require(not errors, '; '.join(errors))


def run_container(stage, doc, digest, reg):
    registration_guard(reg / 'pre_spec.json', digest, execution=True)
    cmd, output = docker_command(stage, digest, reg)
    if (output / 'output-seal.json').exists():
        output_seal(output, digest)
        print('REUSE verified ' + stage, flush=True)
        return
    require(not output.exists() or not any(output.iterdir()), 'Partial output; inspect before retry: ' + str(output))
    output.mkdir(parents=True, exist_ok=True)
    write(output / 'host_command.json', {'argv': cmd, 'parent_pre_spec_sha256': digest, 'utc_before': utc()})
    print(shlex.join(cmd), flush=True)
    started = time.monotonic()
    rc = None
    try:
        with (output / 'host_stdout.log').open('w') as stdout, (output / 'host_stderr.log').open('w') as stderr:
            rc = subprocess.run(cmd, stdout=stdout, stderr=stderr, check=False).returncode
    finally:
        write(output / 'host_timing.json', {'returncode': rc, 'elapsed_s': time.monotonic() - started,
                                          'utc_after': utc()})
        post_hashes(stage, reg, digest)
    require(rc == 0, 'Container failed; see ' + str(output))
    require((output / 'job_done.json').is_file(), 'Completion artifact missing')
    job = read(output / 'job_done.json')
    require(job['i5b_parent_sha256'] == digest and job['complete'] is True, 'Wrong/incomplete worker output')
    output_seal(output, digest, create=True)


def score(doc, digest, *, originals_only=False):
    results = {}
    control_ready = (SCRATCH / 'outputs/C-antenna/output-seal.json').exists()
    if control_ready:
        output_seal(SCRATCH / 'outputs/C-antenna', digest)
    names = ('B600', 'B560') if originals_only else ('B600', 'B560', *VARIANTS)
    for name in names:
        try:
            if name in VARIANTS:
                output_seal(SCRATCH / 'outputs' / name, digest)
            results[name] = evaluate(REPO, SCRATCH, HOME, name, doc, control_ready=control_ready)
        except Exception as exc:
            results[name] = {'variant': name, 'status': 'ERROR', 'error': str(exc), 'offline_v2_pass': None}
            write(SCRATCH / 'errors' / (name + '.json'), {**results[name], 'traceback': traceback.format_exc()})
    path = SCRATCH / 'evaluation/current.json'
    prior = read(path) if path.exists() else {}
    write(path, {**prior, **results})
    return results


def pin_access(doc, digest, reg):
    path = SCRATCH / 'evaluation/current.json'
    results = read(path)
    for name in VARIANTS:
        row = results.get(name, {})
        if row.get('offline_v2_pass') is not True:
            row['pin_access'] = {'status': 'SKIPPED', 'reason': 'Offline v2 incomplete or failed', 'pass': None}
        else:
            output_seal(SCRATCH / 'outputs' / name, digest)
            run_container('pin-' + name.lower(), doc, digest, reg)
            from insert_fix4_i4b import summarize_pin_access_report
            report = summarize_pin_access_report(read(SCRATCH / 'pins' / name / 'pin-access/pin_access_report.json'))
            require(report['odb_sha256'] == sha(SCRATCH / 'outputs' / name / FINAL / 'soc_top.odb'), 'Pin ODB differs')
            require(report['macro_output_buffers_count'] == 51 and len(report['rows']) == 51 and
                    report['buffer_signal_pins_pass_count'] + report['buffer_signal_pins_fail_count'] == 102,
                    'Pin access coverage missing')
            row['pin_access'] = report
        results[name] = row
    write(path, results)


def report(doc, digest, errors):
    path = SCRATCH / 'evaluation/current.json'
    results = read(path) if path.exists() else {}
    for name in ('B600', 'B560', *VARIANTS):
        results.setdefault(name, {'status': 'CHƯA KIỂM', 'offline_v2_pass': None})
    complete = not errors and all(r.get('status') == 'MEASURED' for r in results.values())
    control_path = SCRATCH / 'outputs/C-antenna/job_done.json'
    control = read(control_path) if control_path.exists() else None
    write(SCRATCH / 'results.json', {'rules_sha256': RULES_SHA, 'parent_pre_spec_sha256': digest,
        'control_measurement': control,
        'pipeline_complete_valid': complete, 'errors': errors, 'results': results,
        'full_gates_pass': None, 'plan_compatible': False})
    lines = ['# T052 I5B — sàng lọc offline v2', '', 'Luật SHA-256: `' + RULES_SHA + '`.', '',
             '| Ứng viên | R1 | R2 | R3 | R4 | R5 | R6 | v2 | Cũ |',
             '|---|---|---|---|---|---|---|---|---|']
    def fmt(v):
        return 'PASS' if v is True else 'FAIL' if v is False else 'CHƯA KIỂM'
    for name, row in results.items():
        vals = [fmt(row.get('rules', {}).get(k, {}).get('pass')) for k in ('R1', 'R2', 'R3', 'R4', 'R5', 'R6')]
        lines.append('| ' + ' | '.join([name, *vals, fmt(row.get('offline_v2_pass')),
            fmt(row.get('legacy_i4_verdict', {}).get('overall_offline_pass'))]) + ' |')
        if row.get('error'):
            lines.extend(['', name + ': ERROR — ' + row['error']])
    lines.extend(['', '| Ứng viên | Antenna GRT | Net mới/hết | Cận S/C | Clock ngoài 4 root (ns) |',
                  '|---|---:|---|---|---:|'])
    for name, row in results.items():
        rules = row.get('rules', {})
        antenna = rules.get('R4', {})
        zero = rules.get('R6', {}).get('zero_margin_residual', {})
        new = antenna.get('new_nets')
        resolved = antenna.get('resolved_nets')
        numbers = [name, str(antenna.get('candidate_count')),
                   str(len(new)) + '/' + str(len(resolved)) if new is not None else 'CHƯA KIỂM',
                   str(zero.get('zero_margin_residual_upper_slew')) + '/' + str(zero.get('zero_margin_residual_upper_cap')),
                   str(rules.get('R3', {}).get('max_outside_delta_ns'))]
        lines.append('| ' + ' | '.join(numbers) + ' |')
    if control:
        lines.extend(['', 'C antenna GRT cùng quy trình: ' + str(control['antenna_count']) + ' net.'])
    lines.extend(['', 'C dùng ODB niêm phong ' + CONTROL_SHA + '; antenna đo lại bằng GRT phụ.',
                  'Chi tiết mọi cell/net, số thô, net mới/hết, hai latency: results.json và evaluation/*.json.',
                  'PASS v2 chỉ là sàng lọc offline; chưa phải PASS gates.json. H-B còn xung đột plan.json:529.',
                  'DRT/RCX/Magic, antenna sau DRT, SRAM API và mô hình hiệu chuẩn: CHƯA KIỂM.'])
    for err in errors:
        lines.append('ERROR: ' + err)
    (SCRATCH / 'results.md').write_text('\n'.join(lines) + '\n')
    return complete


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('all', 'self-test', *STAGES), default='all')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    SCRATCH.mkdir(exist_ok=True)
    if args.stage == 'self-test':
        return subprocess.run([sys.executable, '-B', str(HERE / 'test_fix4_i5b.py')], check=False).returncode
    with (SCRATCH / '.runner.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        doc = None
        digest = None
        errors = []
        try:
            doc, digest, reg = prepare(args.dry_run)
            if args.dry_run:
                commands = []
                for stage in ('control-antenna', 'b600-ar', 'b560-ar', 'pin-b600-ar', 'pin-b560-ar'):
                    cmd, output = docker_command(stage, digest, reg)
                    commands.append({'stage': stage, 'conditional': stage.startswith('pin-'), 'argv': cmd})
                    print(shlex.join(cmd))
                write(SCRATCH / 'dry-run/commands.json', commands)
                print(f'DRY-RUN OK: {len(doc["files"])} input hashes; {len(doc["host_only_files"])} host hashes; no Docker')
                return 0
            stages = STAGES if args.stage == 'all' else (args.stage,)
            for stage in stages:
                try:
                    if stage == 'prepare':
                        continue
                    if stage in ('control-antenna', 'b600-ar', 'b560-ar'):
                        run_container(stage, doc, digest, reg)
                    elif stage in ('rescore', 'evaluate'):
                        rows = score(doc, digest, originals_only=stage == 'rescore')
                        require(all(r['status'] == 'MEASURED' for r in rows.values()), 'Scoring incomplete/error')
                    elif stage == 'pin-access':
                        pin_access(doc, digest, reg)
                    elif stage == 'report':
                        report(doc, digest, errors)
                except Exception as exc:
                    errors.append(stage + ': ' + str(exc))
                    write(SCRATCH / 'errors' / (stage + '.json'), {'error': str(exc), 'traceback': traceback.format_exc()})
                    # A failed control is required by all later physical comparisons.
                    if stage == 'control-antenna':
                        break
            post_hashes('final', reg, digest)
        except Exception as exc:
            errors.append(str(exc))
            write(SCRATCH / 'errors/host.json', {'error': str(exc), 'traceback': traceback.format_exc()})
        finally:
            if not args.dry_run:
                report(doc or {}, digest, errors)
        for err in errors:
            print('ERROR: ' + err, file=sys.stderr)
        return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
