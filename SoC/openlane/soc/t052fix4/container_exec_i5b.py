#!/usr/bin/env python3
"""Hash-guarded I5B worker. Only /out is writable in the container."""
from __future__ import annotations
import argparse
import os
import shutil
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from fix4_i5b_common import (CONTROL_SHA, CORNERS, FINAL, RULES_SHA, registration_guard,
                            read, write, sha, require, views, verify_seal)
import container_exec_i4b as base
from container_exec_i3 import _run_or, _parse_grt_overflow_all
OUT = Path('/out')
SCRIPT = HERE / 'container_exec_i5b.py'


def guard():
    digest = os.environ['I5B_PRE_SPEC_SHA256']
    doc = registration_guard('/guard/pre_spec.json', digest, container=True, execution=True)
    require(sha('/scratch_in/k1_39/frozen/soc_top.odb') == CONTROL_SHA, 'Control SHA mismatch')
    require(sha('/scratch_in/worker_pre_spec.json') == doc['source_worker_sha256'], 'Legacy worker spec changed')
    require(Path('/scratch_in/worker_pre_spec.sha256').read_text().split()[0] == doc['source_worker_sha256'],
            'Legacy worker SHA sidecar changed')
    require(sha(HERE / 'check_grt_antennas_i4b.tcl') == doc['antenna_script_sha256'], 'Antenna script changed')
    return doc, digest


def call_odb(request, mode, label):
    guard()
    out = Path(request['output'])
    require(out.is_relative_to(OUT) and out != OUT, 'Output escapes /out')
    out.mkdir(parents=True, exist_ok=True)
    req = out / (label + '.request.json')
    write(req, request)
    _run_or(SCRIPT, req, out, label, extra_args=('--odb-mode', mode),
            extra_env={'I5B_REQUEST_SHA256': sha(req)})
    guard()


def install_hooks():
    # Reuse the identical I4B antenna API/script and audit implementation.
    # Its global guard and request dispatcher are rebound to the new registration.
    base.guard = guard
    base.call_odb = call_odb


def control_antenna():
    doc, digest = guard()
    base.step_config()
    control = Path('/scratch_in/k1_39')
    frozen = OUT / 'frozen'
    frozen.mkdir()
    for source in views(control / 'frozen').values():
        shutil.copyfile(source, frozen / Path(source).name)
    state = views(frozen)
    require(sha(state['odb']) == CONTROL_SHA, 'Copied C ODB hash differs')
    clone = read(control / 'clock_clone_spec.json')
    write(OUT / 'clock_clone_spec.json', clone)
    # Same replay and report code as the candidates, with no data ECO journal.
    spec = read('/scratch_in/worker_pre_spec.json')
    opts = spec['variants']['B600']
    insertion = {'complete': 'T052_COMPLETE', 'provenance_kind': 'I5B_C_no_data_ECO',
        'fix4_options': opts, 'pre_spec_sha256': doc['source_worker_sha256'],
        'original_masters': read(control / 'final/remap/original_masters.json'),
        'mapping': read(control / 'final/remap/mapping.json'), 'buffers': [], 'swaps': [],
        'eco_journal': [], 'final_raw_partition': read(control / 'final/remap/partition.json'),
        'views': state}
    write(OUT / FINAL / 'insertion.json', insertion)
    aud = OUT / 'audits/openroad-resizertimingpostgrt'
    base.audit(state, aud)
    write(OUT / 'audits/39/worker.json', read(aud / 'worker.json'))
    write(OUT / 'state_control.json', {**state, 'metrics': {}})
    measurement = base.measure_grt_antennas(OUT / 'state_control.json', OUT / 'check-antennas')
    overflow = run_replay(state, insertion, aud, doc, control_no_eco=True)
    guard()
    write(OUT / 'job_done.json', {**read(control / 'job_done.json'),
        'complete': True, 'i5b_parent_sha256': digest, 'rules_sha256': RULES_SHA,
        'control_odb_sha256': CONTROL_SHA, 'antenna_measurement': measurement,
        'antenna_count': measurement['antenna_count'], 'grt_overflow_by_corner': overflow,
        'sta_clock_routing': 'K1_39_incremental_eco_replay', 'replay_journal_events': 0})


def run_replay(state, ins, aud, doc, *, control_no_eco=False):
    opts = ins['fix4_options']
    worker_sha = doc['source_worker_sha256']
    os.environ['I4B_WORKER_SHA256'] = worker_sha
    overflow = {}
    for corner in CORNERS:
        dest = OUT / 'sta' / corner
        call_odb({'phase': 'G40', 'phase_plan': base.phase_plan(), 'config': base.config(),
                  'fix4_options': opts, 'expected_pre_spec_sha256': worker_sha,
                  'pre_spec_path': '/scratch_in/worker_pre_spec.json',
                  'pre_spec_sha_path': '/scratch_in/worker_pre_spec.sha256',
                  'pre_spec_env_key': 'I4B_WORKER_SHA256',
                  'k1_state': views('/scratch_in/k1_39/frozen'),
                  'state': state, 'views': state, 'corner': corner,
                  'output': str(dest), 'insertion_path': str(OUT / FINAL / 'insertion.json'),
                  'audit_path': str(aud / 'worker.json'), 'control_no_eco': control_no_eco,
                  'clk_seg_dir': '/out/clock_segments_ss' if corner == CORNERS[1] else None},
                 'sta-incremental', 'sta')
        overflow[corner] = _parse_grt_overflow_all((dest / 'sta.stdout.log').read_text(), corner)
    return overflow


def candidate(variant):
    doc, digest = guard()
    base.step_config()
    plan = doc['variants'][variant]
    source = Path('/prior/outputs') / plan['source']
    source_job = read(source / 'job_done.json')
    require(sha(source / FINAL / 'soc_top.odb') == plan['source_odb_sha256'], 'Wrong source candidate ODB')
    call_odb({'state': views(source / FINAL), 'config': base.config(), 'output': '/out/repair',
              'variant_plan': plan, 'insertion_path': str(source / FINAL / 'insertion.json'),
              'parent_sha256': digest}, 'repair', 'repair')
    final = OUT / FINAL
    ins = read(final / 'insertion.json')
    write(OUT / 'state_insert.json', {**ins['views'], 'metrics': {}})
    measurement = base.measure_grt_antennas(OUT / 'state_insert.json', OUT / 'check-antennas')
    aud = OUT / 'audits/openroad-resizertimingpostgrt'
    base.audit(ins['views'], aud)
    overflow = run_replay(ins['views'], ins, aud, doc)
    clone = read('/scratch_in/k1_base/clock_clone_spec.json')
    call_odb({'state': ins['views'], 'config': base.config(), 'output': '/out/d36_equiv_check',
        'contract_instances': [b['instance'] for b in ins['buffers']] + [c['instance'] for c in clone['cells']],
        'original_masters': read('/scratch_in/k1_39/initial/remap/original_masters.json'),
        'auto_collect_post_std': True, 'g40_buffers_count': len(ins['buffers']),
        'k1_cells_count': len(clone['cells'])}, 'd36-equivalence', 'd36_equiv')
    convergence = read('/out/sta/nom_ss_100C_1v60/post_repair_convergence.json')
    guard()
    # Keep the original data-insertion registration fields for the unchanged
    # legacy evaluator; attach a separate I5B chain for the diode operation.
    write(OUT / 'job_done.json', {**source_job, 'complete': True,
        'i5b_parent_sha256': digest, 'rules_sha256': RULES_SHA, 'i5b_variant': variant,
        'i5b_source_odb_sha256': plan['source_odb_sha256'],
        'pass2_converged': convergence['pass'], 'post_repair_convergence': convergence,
        'antenna_count': measurement['antenna_count'], 'antenna_measurement': measurement,
        'grt_overflow_by_corner': overflow, 'grt_overflow_max': max(overflow.values())})


def dispatch(mode, request):
    guard()
    if mode in ('repair', 'sta-incremental'):
        import repair_eco_i5b as repair
        {'repair': repair.repair, 'sta-incremental': repair.sta_incremental_worker}[mode](request)
    elif mode == 'pin-access':
        from insert_fix4_i4b import pin_access_check_worker
        pin_access_check_worker(request)
    elif mode == 'audit':
        from dryrun_t052 import runtime_worker
        runtime_worker(request)
    elif mode == 'd36-equivalence':
        from container_exec_i3 import _d36_equiv_check
        _d36_equiv_check(Path(os.environ['T052_REQUEST']))
    else:
        raise ValueError('Unregistered ODB mode: ' + mode)
    guard()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', choices=('control-antenna', 'b600-ar', 'b560-ar', 'pin-b600-ar', 'pin-b560-ar'))
    p.add_argument('--odb-mode')
    args = p.parse_args()
    install_hooks()
    doc, digest = guard()
    if args.odb_mode:
        path = Path(os.environ['T052_REQUEST'])
        require(sha(path) == os.environ['I5B_REQUEST_SHA256'], 'ODB request SHA mismatch')
        dispatch(args.odb_mode, read(path))
    elif args.stage == 'control-antenna':
        control_antenna()
    elif args.stage and args.stage.startswith('pin-'):
        name = args.stage.removeprefix('pin-').upper()
        call_odb({'odb_path': '/candidate/' + FINAL + '/soc_top.odb',
                  'insertion_path': '/candidate/' + FINAL + '/insertion.json',
                  'output': '/out/pin-access', 'label': name}, 'pin-access', 'pin_access')
        write(OUT / 'job_done.json', {'complete': True, 'i5b_parent_sha256': digest})
    elif args.stage:
        candidate(args.stage.upper())
    else:
        p.error('A stage or ODB mode is required')


if __name__ == '__main__':
    main()
