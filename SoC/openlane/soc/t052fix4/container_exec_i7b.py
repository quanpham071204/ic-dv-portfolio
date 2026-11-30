#!/usr/bin/env python3
"""I7B runner-owned container; all generated artifacts live under /out."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from fix4_i7b_common import (FINAL, CORNERS, SS, NAMES, SOURCE_COMMIT, read, write, sha,
    require, views, registration_guard, utc, norm)
from container_exec_i3 import _parse_grt_overflow_all
from runtime_i7b import run_openroad
import container_exec_i4b as base

OUT = Path('/out')
SCRIPT = HERE / 'container_exec_i7b.py'


def guard():
    digest = os.environ['I7B_PRE_SPEC_SHA256']
    return registration_guard('/guard/pre_spec.json', digest, container=True, execution=True), digest


def call_odb(request, mode, label):
    guard()
    dest = Path(request['output'])
    require(dest.is_relative_to(OUT) and dest != OUT, 'Worker output escapes /out')
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / (label + '.request.json')
    write(path, request)
    run_openroad(SCRIPT, path, dest, label, mode, sha(path))
    guard()


def common_request(doc, name, corner, output):
    source = doc['sources'][name]
    return {'name': name, 'plan': doc['plan'], 'config': base.config(), 'corner': corner,
        'source_views': source['container_views'], 'source_guide': source['container_guide'],
        'output': str(output), 'parent_pre_spec_sha256': sha('/guard/pre_spec.json')}


def dispatch(mode, request):
    doc, digest = guard()
    require(request.get('parent_pre_spec_sha256', digest) == digest, 'Wrong worker parent')
    if mode.startswith('probe-'):
        from probe_i7b import worker
        expected = common_request(doc, 'B600-ARE', SS, request['output'])
        require(request == expected, 'Unregistered probe input')
        if mode == 'probe-end-to-end':
            from probe_i7b import end_to_end
            end_to_end(request)
        else:
            worker(request, mode.removeprefix('probe-'))
    elif mode in ('mutate', 'sta', 'selected-route'):
        import repair_eco_i7b as are
        expected = common_request(doc, request['name'], request['corner'], request['output'])
        require(all(request.get(k) == v for k, v in expected.items()), 'Unregistered session input')
        if mode == 'selected-route':
            expected_db = Path(request['route_views']['odb']) if request.get('probe_ram') else Path(request['output']).parent / 'route-input.odb'
            if request.get('probe_ram'):
                require(Path(request['output']).is_relative_to(OUT / 'probe'), 'Probe child escapes /out/probe')
            require(request['route_views'] == {**request['source_views'], 'odb': str(expected_db)},
                    'Unregistered isolated route views')
        {'mutate': are.mutate, 'sta': are.sta_worker, 'selected-route': are.selected_route}[mode](request)
    elif mode == 'meter':
        from insert_t052 import load_design, tcl, quote
        from antenna_meter_i7b import measure
        source, cfg = request['views'], base.config()
        _tech, design = load_design(source, cfg, Path(request['output']), (SS,))
        lo, hi = cfg['RT_CLOCK_MIN_LAYER'] or cfg['RT_MIN_LAYER'], cfg['RT_CLOCK_MAX_LAYER'] or cfg['RT_MAX_LAYER']
        tcl(design, 'set_routing_layers -signal ' + cfg['RT_MIN_LAYER'] + '-' + cfg['RT_MAX_LAYER'] +
            ' -clock ' + lo + '-' + hi, Path(request['output']))
        tcl(design, 'set_macro_extension ' + str(cfg['GRT_MACRO_EXTENSION']), Path(request['output']))
        tcl(design, 'read_guides ' + quote(request['guide']), Path(request['output']))
        block = design.getBlock()
        require(not any(n.getWire() for n in block.getNets() if not n.isSpecial()),
                'Unexpected detailed wires in GRT meter')
        names = [norm(n.getName()) for n in block.getNets()]
        require(len(names) == len(set(names)), 'Aliased live net names')
        measure(design, Path(request['output']), request['targets'], set(names))
    elif mode == 'audit':
        from dryrun_t052 import runtime_worker
        runtime_worker(request)
    elif mode == 'd36-equivalence':
        from container_exec_i3 import _d36_equiv_check
        _d36_equiv_check(Path(os.environ['T052_REQUEST']))
    else:
        raise ValueError('Unregistered worker mode: ' + mode)
    guard()


def run(name):
    doc, digest = guard()
    source = doc['sources'][name]
    before = {k: sha(v) for k, v in source['container_views'].items()}
    require(before == source['views_sha256'] and sha(source['container_guide']) == source['guide_sha256'],
            'Wrong sealed source views/guide')
    candidate = name == 'B600-ARE'
    if candidate:
        req = common_request(doc, name, SS, OUT / 'mutation')
        req['source_insertion'] = '/prior/outputs/B600/' + FINAL + '/insertion.json'
        call_odb(req, 'mutate', 'mutation')
        state = views(OUT / FINAL)
        ins = read(OUT / FINAL / 'insertion.json')
        records = ins['are_journal']
    else:
        frozen = OUT / 'frozen'
        frozen.mkdir()
        for k, path in source['container_views'].items():
            shutil.copyfile(path, views(frozen)[k])
        state = views(frozen)
        ins = read('/prior5/outputs/C-antenna/' + FINAL + '/insertion.json')
        ins['views'] = state
        ins['i7b_parent_sha256'] = digest
        write(OUT / FINAL / 'insertion.json', ins)
        records = []
    aud = OUT / 'audits/openroad-resizertimingpostgrt'
    base.audit(state, aud)
    if not candidate:
        write(OUT / 'audits/39/worker.json', read(aud / 'worker.json'))
    overflow = {}
    for corner in CORNERS:
        dest = OUT / 'sta' / corner
        req = common_request(doc, name, corner, dest)
        req.update({'records': records, 'phase': 'G40', 'phase_plan': base.phase_plan(),
            'views': state, 'state': state, 'insertion_path': str(OUT / FINAL / 'insertion.json'),
            'audit_path': str(aud / 'worker.json'),
            'clk_seg_dir': '/out/clock_segments_ss' if candidate and corner == SS else None})
        call_odb(req, 'sta', 'sta')
        overflow[corner] = _parse_grt_overflow_all((dest / 'sta.stdout.log').read_text(), corner)
    if candidate:
        clone = read('/scratch_in/k1_base/clock_clone_spec.json')
        call_odb({'state': state, 'config': base.config(), 'output': '/out/d36_equiv_check',
            'contract_instances': [b['instance'] for b in ins['buffers']] + [c['instance'] for c in clone['cells']],
            'original_masters': read('/scratch_in/k1_39/initial/remap/original_masters.json'),
            'ignored_diodes': [r['instance'] for r in records],
            'auto_collect_post_std': True, 'g40_buffers_count': len(ins['buffers']),
            'k1_cells_count': len(clone['cells'])}, 'd36-equivalence', 'd36_equiv')
    targets = doc['plan']['target_nets'] if candidate else doc['control_targets']
    # This adapter uses only the fresh SS guide, with no auxiliary GRT search.
    call_odb({'name': name, 'views': state, 'guide': '/out/sta/' + SS + '/fresh.guide',
        'targets': targets, 'output': '/out/antenna', 'parent_pre_spec_sha256': digest}, 'meter', 'antenna')
    old_job = read(source['container_job'])
    convergence = read(OUT / 'sta' / SS / 'post_repair_convergence.json') if candidate else None
    job = {**old_job, 'complete': True, 'name': name, 'i7b_parent_sha256': digest,
        'finished_utc': utc(), 'source_views_sha256': before, 'grt_overflow_by_corner': overflow,
        'grt_overflow_max': max(overflow.values()), 'post_repair_convergence': convergence,
        'pass2_converged': convergence['pass'] if candidate else True,
        'antenna_count': len(read(OUT / 'antenna/measurement.json')['all_violating_nets']),
        'final_views_dir': FINAL if candidate else 'frozen'}
    require(before == {k: sha(v) for k, v in source['container_views'].items()} and
            sha(source['container_guide']) == source['guide_sha256'], 'Source changed during runtime')
    guard()
    write(OUT / 'job_done.json', job)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--name', choices=NAMES)
    p.add_argument('--probe', action='store_true')
    p.add_argument('--odb-mode', choices=('mutate', 'sta', 'selected-route', 'meter', 'audit', 'd36-equivalence', 'probe-binding', 'probe-end-to-end'))
    args = p.parse_args()
    base.guard, base.call_odb = guard, call_odb
    guard()
    if args.odb_mode:
        path = Path(os.environ['T052_REQUEST'])
        require(path.is_relative_to(OUT) and sha(path) == os.environ['I7B_REQUEST_SHA256'], 'Request SHA mismatch')
        dispatch(args.odb_mode, read(path))
    elif args.probe:
        from probe_i7b import run as probe_run
        doc, digest = guard()
        probe_run(doc, digest)
    else:
        version = subprocess.check_output(['openroad', '-version'], text=True).strip()
        require(SOURCE_COMMIT[:8] in version, 'Wrong OpenROAD version: ' + version)
        require(args.name in NAMES, 'Missing registered name')
        write(OUT / 'started.json', {'utc': utc(), 'parent_pre_spec_sha256': sha('/guard/pre_spec.json'),
                                   'openroad_version': version})
        run(args.name)


if __name__ == '__main__':
    main()
