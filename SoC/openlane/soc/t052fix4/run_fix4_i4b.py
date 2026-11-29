#!/usr/bin/env python3
"""One-command H-B pipeline. Dry-run never starts Docker or opens its socket."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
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
from fix4_i4b_common import (CORNERS, HOME, IMAGE, K1_SHA, SCRATCH, STEPS, guarded_spec,
                             read, require, sha, validate_mapping, verify_files,
                             verify_seal, verify_control_seal, control_parent_sha, views, write)
from evaluate_fix4_i4 import _verify_all_hashes
from evaluate_fix4_i4b import evaluate_candidate, evaluate_control, history

INPUTS = SCRATCH / 'inputs'
REG = SCRATCH / 'registration'
RUN = HOME / 'soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d'
PDK = HOME / 'm6-pdk'
EXPECTED_BRANCH = 't052-fix4-I4B/20261129'
STAGES = ('prepare', 'k1-39', 'freeze-k1-39', 'b600', 'b560', 'evaluate', 'pin-access', 'report')
ATTEMPT_PATHS = ('registration', 'inputs', 'outputs', 'evaluation', 'pins',
                 'checks', 'errors', 'dry-run', 'results.json', 'results.md')


def utc():
    return datetime.now(timezone.utc).isoformat()


def archive_failed_attempt(reason):
    """Preserve a failed initial-remap attempt; never reset a measured run."""
    require(bool(reason.strip()), 'An archive reason is required')
    path = REG / 'pre_spec.json'
    digest = path.with_suffix('.sha256').read_text().split()[0]
    doc = guarded_spec(path, digest)
    require(doc['registration_mode'] == 'execution', 'Only execution attempts may be archived')
    output = SCRATCH / 'outputs/K1_39'
    timing = read(output / 'host_timing.json')
    require(type(timing['returncode']) is int and timing['returncode'] != 0,
            'Attempt must have a recorded nonzero container exit')
    require(read(output / 'host_command.json')['parent_pre_spec_sha256'] == digest,
            'Failed container does not match registration')
    require(read(SCRATCH / 'errors/k1-39.json')['stage'] == 'k1-39', 'Missing initial-stage error')
    results = read(SCRATCH / 'results.json')
    require(results['parent_pre_spec_sha256'] == digest and results['pipeline_complete_valid'] is False,
            'Attempt result does not match failed registration')
    require(set(results['results']) == {'K1_39', 'B600', 'B560'}
            and all(row['status'] in ('CHƯA KIỂM', 'ERROR')
                and row.get('offline_screen_pass') is None for row in results['results'].values()),
            'Refuse to archive measured results')
    require(not (INPUTS / 'k1_39').exists() and not (INPUTS / 'worker_pre_spec.json').exists(),
            'Refuse to archive a derived control')
    require({p.name for p in (SCRATCH / 'outputs').iterdir()} == {'K1_39'},
            'Refuse to archive candidate outputs')
    # This flag is deliberately narrower than a general retry/reset facility.
    allowed = {'host_command.json', 'host_timing.json', 'host_stdout.log', 'host_stderr.log',
               'state_k1.json', 'initial', 'runtime', 'step_config.json'}
    require({p.name for p in output.iterdir()} <= allowed,
            'Refuse to archive after standard steps or completed measurements')
    initial = output / 'initial'
    require(initial.is_dir() and {p.name for p in initial.iterdir()} == {'remap'}
            and not (initial / 'remap/root_loads.json').exists(),
            'Only an incomplete initial remap may be archived')
    for name in ('pins', 'evaluation'):
        directory = SCRATCH / name
        require(not directory.exists() or not any(directory.iterdir()),
                'Refuse to archive existing ' + name)
    sources = [SCRATCH / name for name in ATTEMPT_PATHS if (SCRATCH / name).exists()]
    files = {}
    for source in sources:
        require(not source.is_symlink(), 'Symlink in failed attempt: ' + str(source))
        for item in ([source] if source.is_file() else sorted(source.rglob('*'))):
            require(not item.is_symlink(), 'Symlink in failed attempt: ' + str(item))
            if item.is_file():
                files[str(item.relative_to(SCRATCH))] = sha(item)
    # Code repairs intentionally invalidate the old input hashes. Record that
    # drift instead of silently replacing the old registration or its sidecar.
    drift = []
    for row in doc['files']:
        source = Path(row['host'])
        actual = sha(source) if source.is_file() else None
        if actual != row['sha256']:
            drift.append({'host': str(source), 'registered_sha256': row['sha256'], 'current_sha256': actual})
    attempts = SCRATCH / 'attempts'
    number = 1
    while (attempts / f'attempt-{number}').exists():
        number += 1
    destination = attempts / f'attempt-{number}'
    destination.mkdir(parents=True)
    write(destination / 'archive.json', {'archived_utc': utc(), 'reason': reason,
          'parent_pre_spec_sha256': digest, 'measurement_status': 'CHƯA KIỂM',
          'failed_stage': 'initial/remap', 'registered_input_drift': drift, 'files': files})
    for source in sources:
        source.rename(destination / source.name)
    require(all(sha(destination / rel) == expected for rel, expected in files.items()),
            'Archived attempt hash mismatch')
    (destination / 'archive.sha256').write_text(sha(destination / 'archive.json') + '  archive.json\n')
    print(f'ARCHIVED {destination}: {reason}', flush=True)
    return destination


def prior_attempts():
    rows = []
    for path in sorted((SCRATCH / 'attempts').glob('attempt-*/archive.json')):
        require(sha(path) == path.with_suffix('.sha256').read_text().split()[0], 'Archive manifest changed')
        doc = read(path)
        require(all(sha(path.parent / rel) == expected for rel, expected in doc['files'].items()),
                'Archived attempt changed: ' + str(path.parent))
        rows.append({'path': str(path.parent), 'archive_sha256': sha(path),
                     'parent_pre_spec_sha256': doc['parent_pre_spec_sha256'], 'reason': doc['reason']})
    return rows


def archive_candidate_failure(reason):
    """Preserve the two reviewed failure modes without discarding measurements."""
    require(bool(reason.strip()), 'An archive reason is required')
    path = REG / 'pre_spec.json'
    digest = path.with_suffix('.sha256').read_text().split()[0]
    doc = guarded_spec(path, digest)
    require(doc['registration_mode'] == 'execution', 'Only execution attempts may be archived')
    verify_control_seal(INPUTS / 'k1_39', doc, digest)
    output_seal(SCRATCH / 'outputs/K1_39', control_parent_sha(doc, digest))
    results = read(SCRATCH / 'results.json')
    require(results['parent_pre_spec_sha256'] == digest and results['pipeline_complete_valid'] is False,
            'Attempt result mismatch')
    failures = []
    for variant in ('B600', 'B560'):
        root = SCRATCH / 'outputs' / variant
        require(read(root / 'host_timing.json')['returncode'] != 0, 'Candidate did not fail')
        require(read(root / 'host_command.json')['parent_pre_spec_sha256'] == digest, 'Candidate parent drift')
        require(not (root / 'job_done.json').exists() and not (root / 'output-seal.json').exists(),
                'Refuse to archive completed candidate')
        require(results['results'][variant]['status'] == 'ERROR'
                and results['results'][variant]['offline_screen_pass'] is None,
                'Refuse to archive measured candidate')
        stderr = (root / 'host_stderr.log').read_text()
        if 'Incomplete target net T052_buf_145_out: drvs=1 flds=0' in stderr:
            failures.append('pass2_round_1')
        else:
            require('[ANT-0008]' in stderr and 'OpenROAD.CheckAntennas' in stderr,
                    'Unexpected candidate failure')
            ins = read(root / '40-soc-insertchannelwaypoints/insertion.json')
            worker_path = INPUTS / 'worker_pre_spec.json'
            worker_sha = worker_path.with_suffix('.sha256').read_text().split()[0]
            worker = guarded_spec(worker_path, worker_sha)
            require(worker['parent_pre_spec_sha256'] == digest
                    and ins['pre_spec_sha256'] == worker_sha
                    and ins['fix4_options'] == doc['variants'][variant]
                    and ins['complete'] == 'T052_COMPLETE', 'Incomplete insertion provenance')
            for key, value in views(root / '40-soc-insertchannelwaypoints').items():
                require(ins['views'][key] == '/out/40-soc-insertchannelwaypoints/' + Path(value).name
                        and Path(value).is_file(), 'Missing insertion view')
            failures.append('CheckAntennas_ANT-0008')
    require(len(set(failures)) == 1, 'Mixed failure modes require separate review')
    sources = [SCRATCH / name for name in ATTEMPT_PATHS if (SCRATCH / name).exists()]
    files = {}
    for source in sources:
        require(not source.is_symlink(), 'Symlink in attempt')
        for item in ([source] if source.is_file() else sorted(source.rglob('*'))):
            require(not item.is_symlink(), 'Symlink in attempt')
            if item.is_file():
                files[str(item.relative_to(SCRATCH))] = sha(item)
    number = 2 if failures[0] == 'pass2_round_1' else 3
    destination = SCRATCH / 'attempts' / f'attempt-{number}'
    require(not destination.exists(), f'Refuse to overwrite attempt-{number}')
    destination.mkdir(parents=True)
    drift = [{'host': row['host'], 'registered_sha256': row['sha256'],
              'current_sha256': sha(row['host']) if Path(row['host']).is_file() else None}
             for row in doc['files'] if not Path(row['host']).is_file() or sha(row['host']) != row['sha256']]
    write(destination / 'archive.json', {'archived_utc': utc(), 'reason': reason,
          'parent_pre_spec_sha256': digest, 'failed_stage': 'B600/B560 ' + failures[0],
          'measurement_status': ('K1_39 MEASURED; candidates INSERTED, downstream CHƯA KIỂM'
                                 if number == 3 else 'K1_39 MEASURED; candidates CHƯA KIỂM'),
          'registered_input_drift': drift, 'files': files})
    for source in sources:
        source.rename(destination / source.name)
    require(all(sha(destination / rel) == expected for rel, expected in files.items()), 'Archive hash mismatch')
    (destination / 'archive.sha256').write_text(sha(destination / 'archive.json') + '  archive.json\n')
    print(f'ARCHIVED {destination}: {reason}', flush=True)


def reuse_control_from_attempt(name):
    require(name in ('attempt-2', 'attempt-3'), 'Only reviewed controls may be reused')
    require(not (REG / 'pre_spec.json').exists(), 'Cannot replace existing registration')
    archives = {Path(row['path']).name: row for row in prior_attempts()}
    require(name in archives, 'Missing verified archive')
    archive = SCRATCH / 'attempts' / name
    origin = archives[name]
    old = guarded_spec(archive / 'registration/pre_spec.json', origin['parent_pre_spec_sha256'])
    seal = verify_control_seal(archive / 'inputs/k1_39', old, origin['parent_pre_spec_sha256'])
    control_sha = control_parent_sha(old, origin['parent_pre_spec_sha256'])
    output_seal(archive / 'outputs/K1_39', control_sha)
    require(old['k1_39_derivation']['source_odb_sha256'] == K1_SHA, 'Reused source K1 changed')
    job = read(archive / 'outputs/K1_39/job_done.json')
    require(job['complete'] is True and job['parent_pre_spec_sha256'] == control_sha
            and [row['id'] for row in job['executed_steps']] == list(STEPS), 'Incomplete control provenance')
    for rel in ('inputs/k1_39', 'outputs/K1_39'):
        require(not (SCRATCH / rel).exists(), 'Refuse to overwrite live control')
        shutil.copytree(archive / rel, SCRATCH / rel)
    write(INPUTS / 'reused_control.json', {**origin,
          'archive_pre_spec_sha256': origin['parent_pre_spec_sha256'],
          'parent_pre_spec_sha256': control_sha,
          'seal_sha256': sha(archive / 'inputs/k1_39/seal.json'),
          'odb_sha256': seal['files']['frozen/soc_top.odb'],
          'output_seal_sha256': sha(archive / 'outputs/K1_39/output-seal.json'),
          'variants': old['variants']})


def copy_once(source, destination):
    source, destination = Path(source), Path(destination)
    require(source.is_file(), f'Missing input: {source}')
    if destination.exists():
        require(destination.is_file() and sha(source) == sha(destination),
                f'Frozen input differs: {destination}')
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)


def source_files():
    rows = []
    seen = set()

    def add(host, container):
        host = Path(host)
        require(host.is_file(), f'Missing preflight input: {host}')
        if container not in seen:
            rows.append({'host': str(host), 'container': container, 'sha256': sha(host)})
            seen.add(container)

    for path in sorted(INPUTS.rglob('*')):
        if path.is_file() and not path.is_relative_to(INPUTS / 'k1_39') \
                and not path.name.startswith('worker_pre_spec'):
            add(path, '/scratch_in/' + str(path.relative_to(INPUTS)))
    for path in sorted((REPO / 'SoC/openlane/soc').rglob('*')):
        if path.is_file() and path.suffix in ('.py', '.tcl') and 'runs' not in path.parts:
            add(path, '/work/' + str(path.relative_to(REPO / 'SoC')))
    for rel in ('gates.json', 'prediction.md', 'whitelist.json', 'manifest-324.json',
                'plan.json', 'input-hashes.json', 'BASE-r2/clock-leaves.json'):
        add(REPO / 'SoC/reports/m6-l2/soc-T052' / rel,
            '/work/reports/m6-l2/soc-T052/' + rel)
    add(REPO / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json',
        '/work/reports/m6-l2/soc-T043/baseline/exceptions.json')
    for rel in ('resolved.json', '01-yosys-jsonheader/soc_top.h.json',
                '24-odb-writeverilogheader/soc_top.vh'):
        add(RUN / rel, '/t042d/' + rel)
    # Every PDK file consumed by the inherited worker or resolved steps is pinned.
    def walk(value):
        if isinstance(value, str):
            yield value
        elif isinstance(value, dict):
            for item in value.values():
                yield from walk(item)
        elif isinstance(value, list):
            for item in value:
                yield from walk(item)
    cfg = read(INPUTS / 'k1_base/b_c600_request.json')['config']
    for value in sorted(set(walk(cfg)) | set(walk(read(RUN / 'resolved.json')))):
        if value.startswith('/pdk/') and '*' not in value:
            path = PDK / value[len('/pdk/'):]
            require(path.exists(), f'Missing PDK input: {value}')
            if path.is_file():
                add(path, value)
        elif value.startswith('/work/') and '*' not in value:
            path = REPO / 'SoC' / value[len('/work/'):]
            if path.is_file():
                add(path, value)
    require(any(row['container'].endswith('__ss_100C_1v60.lib') for row in rows),
            'Missing SS library input')
    return rows


def host_only_files():
    # I4 reads the immutable original K1 audit/STA as a historical reference.
    root = HOME / 't052-fix4-A-scratch/a3/variants/K1'
    require(root.is_dir(), 'Missing original K1 evaluation reference')
    return [{'host': str(path), 'sha256': sha(path)} for path in sorted(root.rglob('*'))
            if path.is_file()]


def verify_host_inputs(doc):
    verify_files(doc['files'])
    verify_files(doc.get('host_only_files', []))
    require(doc.get('prior_failed_attempts', []) == prior_attempts(), 'Prior attempt provenance changed')


def prepare(dry_run=False):
    require(REPO == HOME / 'soc-teleport-agy-t052-fix4-I4B', 'Wrong worktree')
    branch = subprocess.run(['git', 'branch', '--show-current'], cwd=REPO,
                            check=True, capture_output=True, text=True).stdout.strip()
    require(branch == EXPECTED_BRANCH, f'Wrong branch: {branch}')
    base = HOME / 't052-fix4-I-scratch/k1_base'
    require(sha(base / 'soc_top.odb') == K1_SHA, 'Original K1 ODB SHA mismatch')
    for path in sorted(base.iterdir()):
        if path.is_file():
            copy_once(path, INPUTS / 'k1_base' / path.name)
    i3 = HOME / 't052-fix4-I3-scratch'
    require(sha(i3 / 'i3_pre_spec.json') == (i3 / 'i3_pre_spec.sha256').read_text().split()[0],
            'Read-only I3 pre-spec SHA mismatch')
    copy_once(i3 / 'i3_pre_spec.json', INPUTS / 'i3_reference_pre_spec.json')
    mapping = read(i3 / 'runs/J3_repro/40-soc-insertchannelwaypoints/insertion.json')['mapping']
    validate_mapping(mapping, mapping)
    mapping_path = INPUTS / 'k1_mapping_registered.json'
    if mapping_path.exists():
        require(read(mapping_path) == mapping, 'Registered mapping changed')
    else:
        write(mapping_path, mapping)
    for name, path in {
        'DE-I4.md': HOME / 'soc-teleport-agy-t052-fix4-I4/AI/T052-fix4-DE-I4.md',
        'THIETKE.md': HOME / 't052-fix4-R-scratch/codexB-I4-THIETKE.md',
        'protected.sha256': HOME / 't052-fix4-protected.sha256',
        'evidence.sha256': HOME / 't052-fix4-evidence.sha256',
    }.items():
        copy_once(path, INPUTS / 'documents' / name)
    hashes = _verify_all_hashes(HOME, REPO)
    write(SCRATCH / 'checks/preflight_hashes.json', hashes)
    registration = REG if not dry_run or (REG / 'pre_spec.json').exists() else SCRATCH / 'dry-run/registration'
    path = registration / 'pre_spec.json'
    if path.exists():
        digest = path.with_suffix('.sha256').read_text().split()[0]
        doc = guarded_spec(path, digest)
        verify_host_inputs(doc)
        return doc, digest, registration
    old = read(INPUTS / 'i3_reference_pre_spec.json')
    variants = {}
    for variant, target, rounds in (('B600', 600.0, 3), ('B560', 560.0, 4)):
        opts = dict(old['variants']['J3-STD'])
        for key in ('base_variant', 'expected_input_odb_sha256', 'post_std_pass2'):
            opts.pop(key, None)
        opts.update(variant_id=variant, data_long_target_um=target, max_pass2_rounds=rounds,
                    clock_clone_spec_path='/scratch_in/k1_39/clock_clone_spec.json',
                    exclude_clock_roots=True, g40_data_root_count=320,
                    macro_mode='gcell_free', macro_halo_um=18.5, other_groups_halo_um=20.0,
                    allow_dpl_evict=False, fix_22312='noswap_noop',
                    data_long_mode='grt_guided_iterative', max_buffers_per_segment_per_round=1,
                    split_dl_slew_violators=True, dl_slew_threshold_ns=0.6, load_span_split_um=250.0,
                    preserve_clock_routes_mode='openroad_incremental_grt')
        variants[variant] = opts
    doc = {'schema': 'T052-fix4-I4B-pre-spec-v1', 'frozen_utc': utc(),
           'prior_failed_attempts': prior_attempts(),
           'registration_mode': 'dry-run-preview' if dry_run else 'execution',
           'branch': branch, 'image': IMAGE, 'variants': variants, 'controls': ['K1_39'],
           'l70_post_insert_allowlist': [], 'files': source_files(), 'host_only_files': host_only_files(),
           'k1_base': old['k1_base'], 'corners': list(CORNERS), 'standard_steps': list(STEPS),
           'k1_39_derivation': {'source_odb_sha256': K1_SHA,
               'seal_before_candidates': True, 'mapping_policy': 'exact 320 root/driver/sink topology',
               'worker_pre_spec_policy': 'inherit variants; bind parent SHA, seal SHA, K1_39 ODB and clone-spec SHA'},
           'l70_policy': 'empty allowlist; keep every K1->37->38->39 change in original verdict',
           'clock_gate_base': 'immutable original d39; report d36 and K1_39 separately',
           'sta_clock_routing': 'K1_39_incremental_eco_replay',
           'antenna_measurement_policy': {'level': 'GRT', 'routing': 'full_chip_auxiliary',
               'same_process_global_route_and_check': True, 'exports_design_views': False,
               'used_for_sta_clock': False, 'replaces_post_DRT_check': False},
           'clock_outside_reference': 'K1_39, exactly 3001 leaves, 3 corners x 2 edges, raw <=0.03 ns',
           'pass_rule': old['pass_rule'], 'pin_access_policy': 'both formulas and strict original L70 pass first',
           'plan_compatible': False, 'plan_conflict': 'plan.json:529 requires insertion before 37/38/39',
           'forbidden': ['step42', 'DRT', 'Magic', 'full-flow', 'tag'],
           'unknown_policy': 'missing measurement is an error; calibrated model and post-DRT remain null'}
    if (INPUTS / 'reused_control.json').exists():
        origin = read(INPUTS / 'reused_control.json')
        require(origin['variants'] == variants, 'Cannot change variants while reusing control')
        doc['reused_control'] = origin
        verify_control_seal(INPUTS / 'k1_39', doc, '')
    write(path, doc)
    digest = sha(path)
    path.with_suffix('.sha256').write_text(digest + '  pre_spec.json\n')
    print(f'PRE-SPEC {digest} {doc["frozen_utc"]} ({doc["registration_mode"]})', flush=True)
    return doc, digest, registration


def docker_command(stage, digest, registration):
    require(stage in ('k1-39', 'b600', 'b560', 'pin-b600', 'pin-b560'), 'Unknown container stage')
    pin = stage.startswith('pin-')
    variant = stage.removeprefix('pin-').upper()
    output = SCRATCH / ('pins' if pin else 'outputs') / ('K1_39' if stage == 'k1-39' else variant)
    command = ['flock', str(HOME / '.openlane.lock'), 'docker', 'run', '--rm', '--read-only',
               '--network=none', '--pull=never', '--memory=8g', '--user', f'{os.getuid()}:{os.getgid()}',
               '--name', 't052-fix4-i4b-' + stage, '--label', 't052.screen=i4b-' + stage,
               '-e', 'HOME=/out', '-e', 'TMPDIR=/out', '-e', 'PYTHONDONTWRITEBYTECODE=1',
               '-e', 'I4B_PRE_SPEC_SHA256=' + digest]
    mounts = [(REPO / 'SoC', '/work', 'ro'), (INPUTS, '/scratch_in', 'ro'),
              (registration, '/guard', 'ro'), (PDK, '/pdk', 'ro'), (RUN, '/t042d', 'ro'),
              (output, '/out', 'rw')]
    if pin:
        mounts.append((SCRATCH / 'outputs' / variant, '/candidate', 'ro'))
    for host, target, mode in mounts:
        command.extend(('-v', f'{host}:{target}:{mode}'))
    command.extend(('--workdir', '/out', '--entrypoint', 'python3', IMAGE, '-B',
                    '/work/openlane/soc/t052fix4/container_exec_i4b.py', '--stage', stage))
    return command, output


def output_seal(directory, parent_sha, create=False):
    path = directory / 'output-seal.json'
    files = {str(p.relative_to(directory)): sha(p) for p in sorted(directory.rglob('*'))
             if p.is_file() and p != path}
    if create:
        require(not path.exists(), 'Refuse to overwrite output seal')
        write(path, {'parent_pre_spec_sha256': parent_sha, 'files': files})
    else:
        doc = read(path)
        require(doc['parent_pre_spec_sha256'] == parent_sha and doc['files'] == files,
                f'Completed output changed: {directory}')


def run_container(stage, doc, digest, registration):
    verify_host_inputs(doc)
    guarded_spec(registration / 'pre_spec.json', digest)
    if stage != 'k1-39':
        verify_control_seal(INPUTS / 'k1_39', doc, digest)
    cmd, output = docker_command(stage, digest, registration)
    if (output / 'output-seal.json').exists():
        output_seal(output, control_parent_sha(doc, digest) if stage == 'k1-39' else digest)
        print(f'REUSE verified {stage}', flush=True)
        return
    require(not output.exists() or not any(output.iterdir()),
            f'Incomplete existing stage; inspect its logs before retrying: {output}')
    output.mkdir(parents=True, exist_ok=True)
    write(output / 'host_command.json', {'argv': cmd, 'utc_before': utc(), 'parent_pre_spec_sha256': digest})
    print(shlex.join(cmd), flush=True)
    started = time.monotonic()
    with (output / 'host_stdout.log').open('w') as stdout, (output / 'host_stderr.log').open('w') as stderr:
        proc = subprocess.run(cmd, stdout=stdout, stderr=stderr, check=False)
    write(output / 'host_timing.json', {'elapsed_s': time.monotonic() - started,
                                      'returncode': proc.returncode, 'utc_after': utc()})
    # These checks run even when the container exits nonzero.
    verify_host_inputs(doc)
    hashes = _verify_all_hashes(HOME, REPO)
    write(SCRATCH / 'checks' / (stage + '_post_hashes.json'), hashes)
    require(proc.returncode == 0, f'Container {stage} failed: rc={proc.returncode}; see {output}')
    require((output / ('pin-access/pin_access_report.json' if stage.startswith('pin-') else 'job_done.json')).is_file(),
            f'Missing completion artifact: {stage}')
    output_seal(output, digest, create=True)


def freeze_k1_39(doc, digest):
    source = SCRATCH / 'outputs/K1_39'
    origin_sha = control_parent_sha(doc, digest)
    output_seal(source, origin_sha)
    job = read(source / 'job_done.json')
    require(job['complete'] is True and job['parent_pre_spec_sha256'] == origin_sha, 'Incomplete K1_39')
    require([r['id'] for r in job['executed_steps']] == list(STEPS), 'Wrong K1 step chain')
    destination = INPUTS / 'k1_39'
    if destination.exists():
        verify_control_seal(destination, doc, digest)
    else:
        shutil.copytree(source, destination)
        copy_once(source / 'final/remap/clock_clone_spec.json', destination / 'clock_clone_spec.json')
        seal = {'parent_pre_spec_sha256': digest, 'frozen_utc': utc(),
                'files': {str(p.relative_to(destination)): sha(p) for p in sorted(destination.rglob('*')) if p.is_file()}}
        write(destination / 'seal.json', seal)
        (destination / 'seal.sha256').write_text(sha(destination / 'seal.json') + '  seal.json\n')
    seal = verify_control_seal(destination, doc, digest)
    worker = {**doc, 'schema': 'T052-fix4-I4B-derived-worker-pre-spec-v1',
              'parent_pre_spec_sha256': digest, 'k1_39_seal_sha256': sha(destination / 'seal.json'),
              'derived_frozen_utc': seal['frozen_utc'],
              'k1_base': {'soc_top_odb_sha256': seal['files']['frozen/soc_top.odb'],
                          'clock_clone_spec_sha256': seal['files']['clock_clone_spec.json']}}
    path = INPUTS / 'worker_pre_spec.json'
    if path.exists():
        require(read(path) == worker, 'Derived worker pre-spec changed')
        guarded_spec(path, path.with_suffix('.sha256').read_text().split()[0])
    else:
        write(path, worker)
        path.with_suffix('.sha256').write_text(sha(path) + '  worker_pre_spec.json\n')
    print('K1_39 SEALED ' + seal['files']['frozen/soc_top.odb'], flush=True)


def save_evaluation(result):
    path = SCRATCH / 'evaluation/current.json'
    current = read(path) if path.exists() else {}
    current[result['variant']] = result
    write(path, current)


def evaluate(digest, reuse=False):
    doc = guarded_spec(REG / 'pre_spec.json', digest)
    results = {}
    saved = SCRATCH / 'evaluation/current.json'
    current = read(saved) if reuse and saved.exists() else {}
    for variant in ('K1_39', 'B600', 'B560'):
        try:
            if current.get(variant, {}).get('parent_pre_spec_sha256') == digest:
                verify_control_seal(INPUTS / 'k1_39', doc, digest)
                output_seal(SCRATCH / 'outputs' / variant,
                            control_parent_sha(doc, digest) if variant == 'K1_39' else digest)
                results[variant] = current[variant]
            elif variant == 'K1_39':
                results[variant] = evaluate_control(REPO, SCRATCH, HOME, digest)
            else:
                output_seal(SCRATCH / 'outputs' / variant, digest)
                results[variant] = evaluate_candidate(REPO, SCRATCH, HOME, variant, digest)
        except Exception as exc:
            results[variant] = {'variant': variant, 'status': 'ERROR', 'error': str(exc),
                                'offline_screen_pass': None, 'full_gates_pass': None, 'pin_access': None}
            write(SCRATCH / 'evaluation' / (variant + '.error.json'),
                  {**results[variant], 'traceback': traceback.format_exc()})
    write(SCRATCH / 'evaluation/current.json', results)
    return results


def pin_access(doc, digest, registration):
    results = read(SCRATCH / 'evaluation/current.json')
    errors = []
    for variant in ('B600', 'B560'):
        result = results[variant]
        if result.get('offline_screen_pass') is not True:
            result['pin_access'] = {'status': 'SKIPPED', 'reason': 'Offline gates not all eligible', 'pass': None}
            continue
        try:
            require(result['parent_pre_spec_sha256'] == digest, 'Stale pin-access eligibility')
            output_seal(SCRATCH / 'outputs' / variant, digest)
            run_container('pin-' + variant.lower(), doc, digest, registration)
            from insert_fix4_i4 import summarize_pin_access_report
            report = summarize_pin_access_report(read(SCRATCH / 'pins' / variant / 'pin-access/pin_access_report.json'))
            require(report['odb_sha256'] == sha(SCRATCH / 'outputs' / variant / '40-soc-insertchannelwaypoints/soc_top.odb'),
                    'Pin-access measured the wrong ODB')
            require(report['macro_output_buffers_count'] == 51 and len(report['rows']) == 51,
                    'Pin-access coverage missing')
            require(report['buffer_signal_pins_pass_count'] + report['buffer_signal_pins_fail_count'] == 102,
                    'Pin-access signal-pin coverage missing')
            result['pin_access'] = report
            result['offline_with_buffer_pin_access_pass'] = bool(report['buffer_signal_access_pass'])
        except Exception as exc:
            result['pin_access'] = {'status': 'ERROR', 'error': str(exc), 'pass': None}
            errors.append(variant + ': ' + str(exc))
    write(SCRATCH / 'evaluation/current.json', results)
    require(not errors, 'Pin-access errors: ' + '; '.join(errors))


def report(digest, errors=None):
    current = SCRATCH / 'evaluation/current.json'
    results = read(current) if current.exists() else {}
    for variant in ('K1_39', 'B600', 'B560'):
        results.setdefault(variant, {'variant': variant, 'status': 'CHƯA KIỂM',
                                     'offline_screen_pass': None, 'pin_access': None, 'full_gates_pass': None})
    try:
        hashes = _verify_all_hashes(HOME, REPO)
    except Exception as exc:
        hashes = {'protected_ok': None, 'evidence_ok': None, 'error': str(exc)}
    diagnostics = None
    if not (INPUTS / 'k1_39/seal.json').exists() and (SCRATCH / 'outputs/K1_39/audits/39/worker.json').is_file():
        try:
            diagnostics = history(SCRATCH, digest, partial=True)
        except Exception as exc:
            diagnostics = {'error': str(exc), 'complete_sealed_control': False}
    doc = {'parent_pre_spec_sha256': digest, 'generated_utc': utc(), 'results': results,
           'errors': errors or [], 'hash_verification': hashes, 'selected': None,
           'failed_control_diagnostics': diagnostics,
           'pipeline_complete_valid': (not errors and hashes.get('protected_ok') is True
               and hashes.get('evidence_ok') is True and
               all(row['status'] == 'MEASURED' for row in results.values())),
           'plan_conflict': 'plan.json:529; H-B inserts after step39; plan remains unchanged',
           'post_DRT_antenna': None, 'calibrated_model': None, 'full_gates_pass': None}
    write(SCRATCH / 'results.json', doc)
    lines = ['# Kết quả H-B I4B', '', f'Pre-spec SHA: `{digest}`', '',
             '| Bộ | Trạng thái | L70 gốc | L70 từ K1_39 | Offline | Pin buffer |',
             '|---|---|---|---|---|---|']
    def display(value):
        return 'null — CHƯA KIỂM' if value is None else str(value)
    for variant, result in results.items():
        pa = result.get('pin_access') or {}
        lines.append('| ' + ' | '.join([variant, result['status'], display(result.get('strict_l70_original_pass')),
                      display(result.get('l70_k1_39_insertion_pass')), display(result.get('offline_screen_pass')),
                      display(pa.get('buffer_signal_access_pass'))]) + ' |')
    lines += ['', '| Bộ | Buf | WP lỗi | Tràn GRT | Cận S/C | Macro | Antenna |',
              '|---|---|---|---|---|---|---|']
    for variant, result in results.items():
        metrics = result.get('gate_metrics') or {}
        lines.append('| ' + ' | '.join([variant, display(result.get('buffers')),
            display(metrics.get('waypoint_audit_errors')), display(metrics.get('grt_overflow')),
            display(result.get('residual_slew_cap')), display(result.get('macro_51_pass')),
            display(result.get('antenna_count'))]) + ' |')
    lines += ['', '| Bộ | Setup min | Hold min | TT setup/hold | FF hold | SS resetn hold | Δlat code/g918 | Δskew | Ngoài 4 root |',
              '|---|---|---|---|---|---|---|---|---|']
    for variant, result in results.items():
        clock = result.get('clock_vs_k1_39_and_d39_d36') or result.get('clock_vs_k1_d39_d36') or {}
        raw = clock.get('raw') or {}
        lines.append('| ' + ' | '.join([variant, display(raw.get('setup_min_ns')), display(raw.get('hold_min_ns')),
            display(raw.get('tt_setup_ns')) + '/' + display(raw.get('tt_hold_ns')),
            display(raw.get('ff_hold_ns')), display(raw.get('ss_resetn_hold_ns')),
            display(raw.get('latency_delta_code_max_vs_d39_ns')) + '/' + display(raw.get('latency_delta_gates918_max_vs_d39_ns')),
            display(raw.get('skew_delta_max_vs_d39_ns')), display(raw.get('outside_4roots_max_abs_delta_vs_k1_ns'))]) + ' |')
    lines += ['', '- Hai công thức latency, float thô, d39/d36/K1_39: xem evaluation/*.json.',
              '- Antenna ứng viên: GRT toàn chip trong phiên đo phụ, không xuất ODB; không thay kiểm sau DRT.',
              '- STA/clock: replay ECO incremental từ K1_39; không dùng route của phép đo antenna.',
              '- Delta đầy đủ và diode/hold từng bước (số lượng, net, clock): evaluation/k1_39_history.json.',
              '- Xung đột plan.json:529; chưa tương thích plan; không sửa plan.',
              '- Mô hình hiệu chuẩn, SRAM API rỗng, antenna sau DRT/RCX/Magic: null — CHƯA KIỂM.',
              '- Không chọn ứng viên để đưa vào luồng đóng băng.',
              '- Hash protected/evidence: ' + display(hashes.get('protected_ok')) + '/' + display(hashes.get('evidence_ok'))]
    lines += ['- Lỗi: ' + str(error) for error in errors or []]
    for result in results.values():
        if result.get('error'):
            lines.append('- Lỗi ' + result['variant'] + ': ' + result['error'])
    (SCRATCH / 'results.md').write_text('\n'.join(lines) + '\n')
    return doc


def dry_run(stage):
    doc, digest, registration = prepare(dry_run=True)
    stages = ('k1-39', 'b600', 'b560', 'pin-b600', 'pin-b560') if stage == 'all' else (
              ('pin-b600', 'pin-b560') if stage == 'pin-access' else
              (stage,) if stage in ('k1-39', 'b600', 'b560') else ())
    commands = []
    for item in stages:
        if item == 'k1-39' and doc.get('reused_control'):
            verify_control_seal(INPUTS / 'k1_39', doc, digest)
            output_seal(SCRATCH / 'outputs/K1_39', control_parent_sha(doc, digest))
            print('REUSE verified k1-39: ' + doc['reused_control']['odb_sha256'])
            continue
        cmd, _ = docker_command(item, digest, registration)
        commands.append(cmd)
        print(('CONDITIONAL eligible: ' if item.startswith('pin-') else '') + shlex.join(cmd))
    if (INPUTS / 'k1_39').exists():
        seal = verify_control_seal(INPUTS / 'k1_39', doc, digest)
        print('K1_39 SHA ' + seal['files']['frozen/soc_top.odb'])
    else:
        print('K1_39 SHA: null — CHƯA KIỂM; derive and seal after 37/38/39, before B600/B560')
    print('INNER STEPS: ' + ' -> '.join(STEPS))
    print('CANDIDATES: insert_fix4_i4b (incremental GRT) -> auxiliary T052.CheckGRTAntennas (no ODB export) -> STA TT/SS/FF incremental replay from K1_39')
    write(SCRATCH / 'dry-run/commands.json', {'commands': commands, 'parent_pre_spec_sha256': digest,
          'input_file_count': len(doc['files']), 'host_reference_file_count': len(doc.get('host_only_files', [])),
          'stage': stage, 'docker_started': False})
    print(f'DRY-RUN PASS: {len(doc["files"])} input hashes + {len(doc.get("host_only_files", []))} host reference hashes; protected 4/4; evidence 9/9; {len(commands)} commands; Docker not invoked')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('all', 'self-test', *STAGES), default='all')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--archive-failed-attempt', metavar='REASON',
                        help='Archive an unmeasured initial-remap failure before preparing a new pre-spec')
    parser.add_argument('--archive-candidate-failure', metavar='REASON')
    parser.add_argument('--reuse-control-from', choices=('attempt-2', 'attempt-3'))
    args = parser.parse_args()
    if args.archive_failed_attempt is not None and (args.dry_run or args.stage not in ('all', 'prepare')):
        parser.error('--archive-failed-attempt requires --stage all/prepare without --dry-run')
    if (args.archive_candidate_failure or args.reuse_control_from) and (args.dry_run or args.stage not in ('all', 'prepare')):
        parser.error('Archival/reuse requires --stage all/prepare without --dry-run')
    if args.archive_candidate_failure and args.archive_failed_attempt:
        parser.error('Choose one archive operation')
    SCRATCH.mkdir(exist_ok=True)
    if args.stage == 'self-test':
        from test_fix4_i4b import run_tests
        run_tests()
        return
    # Serialize preparation, registration, evaluation and output publication as well.
    with (SCRATCH / '.runner.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.archive_failed_attempt is not None:
            archive_failed_attempt(args.archive_failed_attempt)
        if args.archive_candidate_failure:
            archive_candidate_failure(args.archive_candidate_failure)
        if args.reuse_control_from:
            reuse_control_from_attempt(args.reuse_control_from)
        if args.dry_run:
            dry_run(args.stage)
            return
        doc, digest, registration = prepare()
        stages = STAGES if args.stage == 'all' else (args.stage,)
        errors = []
        for stage in stages:
            print(f'{utc()} STAGE {stage}', flush=True)
            try:
                if stage == 'prepare':
                    pass
                elif stage in ('k1-39', 'b600', 'b560'):
                    run_container(stage, doc, digest, registration)
                    if stage != 'k1-39':
                        save_evaluation(evaluate_candidate(REPO, SCRATCH, HOME, stage.upper(), digest))
                elif stage == 'freeze-k1-39':
                    freeze_k1_39(doc, digest)
                    save_evaluation(evaluate_control(REPO, SCRATCH, HOME, digest))
                elif stage == 'evaluate':
                    evaluate(digest, reuse=args.stage == 'all')
                elif stage == 'pin-access':
                    pin_access(doc, digest, registration)
                elif stage == 'report':
                    pass
            except Exception as exc:
                error = {'stage': stage, 'error': str(exc), 'utc': utc(), 'traceback': traceback.format_exc()}
                errors.append(error)
                write(SCRATCH / 'errors' / (stage + '.json'), error)
                print(f'ERROR {stage}: {exc}', file=sys.stderr, flush=True)
                if stage in ('k1-39', 'freeze-k1-39'):
                    break
        result = report(digest, errors)
        print('RESULTS ' + str(SCRATCH / 'results.json'), flush=True)
        if errors or any(row['status'] == 'ERROR' for row in result['results'].values()) \
                or result['hash_verification'].get('protected_ok') is not True \
                or result['hash_verification'].get('evidence_ok') is not True:
            raise SystemExit(1)


if __name__ == '__main__':
    main()
