#!/usr/bin/env python3
"""Offline d36 same-stage parallel clock-driver cloning worker with baseline preservation (T052-fix4-A3).

Runs strictly on scratch copies inside /out (never mutates /work, /pdk, T042-d, or r1/r2).
Importing this module performs no EDA or filesystem work.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

_THIS_DIR = str(Path(__file__).resolve().parent)
_SOC_DIR = str(Path(__file__).resolve().parents[1])
for p in (_THIS_DIR, _SOC_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from measure_t052 import norm, read, require, write  # noqa: E402
from insert_t052 import (  # noqa: E402
    COMPLETE_MARKER,
    PREFIX,
    _append_buffer_record,
    _term_anchor_point,
    bbox,
    contracted,
    export_views,
    load_design,
    macro_boxes,
    map_by_functional_sinks,
    overlap,
    partition_digest,
    point,
    signal_partition,
    tcl,
    terminal_index,
)
from dryrun_t052 import spawn_worker  # noqa: E402
from clock_clone_worker import (  # noqa: E402
    CORNERS_NOM,
    TARGET_ROOTS,
    DynamicSiteIndex,
    _clear_halos_2d,
    _cluster_loads_kmeans,
    _create_parallel_clone,
    measure_segments_worker,
)

A3_VARIANTS = {
    'K1': {
        'base_config': 'C6',
        'clone_count': 3,
        'master_mode': 'clkbuf_8',
        'cluster_mode': 'kmeans',
        'legalize_mode': 'lock_baseline_dpl_clones_only',
    },
    'K2': {
        'base_config': 'C6',
        'clone_count': 3,
        'master_mode': 'clkbuf_8',
        'cluster_mode': 'kmeans',
        'legalize_mode': 'lock_baseline_dpl_all_new',
    },
    'K3': {
        'base_config': 'C6',
        'clone_count': 3,
        'master_mode': 'clkbuf_8',
        'cluster_mode': 'kmeans',
        'legalize_mode': 'site_pin_no_dpl',
    },
    'K4': {
        'base_config': 'C4',
        'clone_count': 2,
        'master_mode': 'clkbuf_8',
        'cluster_mode': 'kmeans',
        'legalize_mode': 'site_pin_no_dpl',
    },
}


def _in_macro_halo(box, macros, halo_dbu):
    return any(
        overlap(box, [a - halo_dbu, b - halo_dbu, c + halo_dbu, d + halo_dbu])
        for a, b, c, d in macros
    )


def _legalize_and_verify_baseline(design, block, records, baseline_snapshot, macros, core_box, units, mode, step_dir):
    """Apply the pre-specified baseline-preserving legalization mode and verify 0 baseline drift."""
    import odb

    pre_dpl_sites = {r['instance']: dict(r['site']) for r in records}
    record_names = {r['instance'] for r in records}

    if mode in ('lock_baseline_dpl_clones_only', 'lock_baseline_dpl_all_new'):
        for inst, _xy, _ori, _st in baseline_snapshot.values():
            inst.setPlacementStatus('FIRM')

        # OpenDB 2.3.10 Python/SWIG lacks dbBlockage_destroy, so run DPL without
        # mutating blockages and enforce the 20um macro-halo invariant post-DPL.
        tcl(design, 'detailed_placement', step_dir)

        for inst, _xy, _ori, orig_st in baseline_snapshot.values():
            inst.setPlacementStatus(orig_st)

        for row in records:
            inst = block.findInst(row['instance'])
            require(inst is not None, 'Missing driver/clone after DPL: ' + row['instance'])
            inst.setPlacementStatus('FIRM')
            loc = list(inst.getLocation())
            ori = str(inst.getOrient())
            bx = bbox(inst.getBBox())
            row['site'] = {**row['site'], 'x': loc[0], 'y': loc[1], 'orient': ori, 'bbox': bx}
    elif mode == 'site_pin_no_dpl':
        for row in records:
            inst = block.findInst(row['instance'])
            require(inst is not None, 'Missing driver/clone: ' + row['instance'])
            require(str(inst.getPlacementStatus()) == 'FIRM', 'Driver/clone not FIRM: ' + row['instance'])
    else:
        raise ValueError('Unknown legalize_mode: ' + str(mode))

    tcl(design, 'check_placement -verbose', step_dir)

    moved_count = 0
    orient_changed_count = 0
    status_changed_count = 0
    for name, (inst, orig_xy, orig_ori, orig_st) in baseline_snapshot.items():
        require(name not in record_names, 'Baseline snapshot overlaps record set: ' + name)
        if list(inst.getLocation()) != orig_xy:
            moved_count += 1
        if str(inst.getOrient()) != orig_ori:
            orient_changed_count += 1
        if str(inst.getPlacementStatus()) != orig_st:
            status_changed_count += 1

    require(
        moved_count == 0 and orient_changed_count == 0 and status_changed_count == 0,
        f'Baseline cells mutated under {mode}: moved={moved_count}, orient={orient_changed_count}, status={status_changed_count}',
    )

    halo_violations = []
    out_of_core = []
    dpl_moved = []
    for row in records:
        inst = block.findInst(row['instance'])
        bx = bbox(inst.getBBox())
        loc = list(inst.getLocation())
        ori = str(inst.getOrient())
        if _in_macro_halo(bx, macros, 20 * units):
            halo_violations.append(row['instance'])
        if bx[0] < core_box[0] or bx[1] < core_box[1] or bx[2] > core_box[2] or bx[3] > core_box[3]:
            out_of_core.append(row['instance'])
        prev = pre_dpl_sites[row['instance']]
        if loc != [prev['x'], prev['y']] or ori != prev['orient']:
            dpl_moved.append({
                'instance': row['instance'],
                'role': row['role'],
                'before': [prev['x'], prev['y'], prev['orient']],
                'after': [loc[0], loc[1], ori],
            })

    require(not halo_violations, f'Drivers/clones inside 20um macro halo under {mode}: {halo_violations}')
    require(not out_of_core, f'Drivers/clones outside core under {mode}: {out_of_core}')
    return {
        'non_relocated_baseline_count': len(baseline_snapshot),
        'moved_count': moved_count,
        'orient_changed_count': orient_changed_count,
        'status_changed_count': status_changed_count,
        'halo_violations': len(halo_violations),
        'out_of_core_count': len(out_of_core),
        'dpl_moved_count': len(dpl_moved),
        'dpl_moved': dpl_moved,
    }


def run_variant(variant_id: str, d36_dir: Path, out_dir: Path, work_dir: Path):
    """Apply variant K1..K4 on a fresh d36 copy, preserve baseline cells, run audit + nom STA."""
    spec = A3_VARIANTS[variant_id]
    out_dir.mkdir(parents=True, exist_ok=True)
    for sub in ('08-soc-insertchannelwaypoints', 'audits', 'sta', 'clock_segments_ss'):
        p = out_dir / sub
        if p.exists():
            shutil.rmtree(p)

    d36_state = read(d36_dir / 'state_out.json')
    state_in = {k: str(d36_dir / Path(v).name) for k, v in d36_state.items() if k in ('odb', 'def', 'nl', 'pnl', 'sdc')}
    state_in['metrics'] = {}
    config = read(d36_dir / 'config.json')
    config['meta'] = {'flow': 'SoCT052'}
    plan_all = read(work_dir / 'reports/m6-l2/soc-T052/plan.json')
    manifest = read(work_dir / 'reports/m6-l2/soc-T052/manifest-324.json')

    step_dir = out_dir / '08-soc-insertchannelwaypoints'
    step_dir.mkdir(parents=True, exist_ok=True)

    tech, design = load_design(state_in, config, step_dir)
    block, db = design.getBlock(), tech.getDB()
    units = block.getDbUnitsPerMicron()
    macros = macro_boxes(block)
    core_box = bbox(block.getCoreArea())
    original_masters = {i.getName(): i.getMaster().getName() for i in block.getInsts()}
    mapping = map_by_functional_sinks(block, manifest)

    net_by_norm = {
        norm(n.getName()): n
        for n in block.getNets()
        if not n.isSpecial() and str(n.getSigType()) not in ('POWER', 'GROUND')
    }

    root_infos = []
    orig_driver_names = []
    for rname in TARGET_ROOTS:
        net = net_by_norm.get(rname)
        require(net is not None, 'Missing root net in d36: ' + rname)
        drvs = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
        require(len(drvs) == 1, 'Root lacks unique driver: ' + rname)
        d0 = drvs[0].getInst()
        orig_driver_names.append(d0.getName())
        p_net = d0.findITerm('A').getNet()
        require(p_net is not None, 'Disconnected driver input on ' + d0.getName())
        p_drvs = [t for t in p_net.getITerms() if str(t.getIoType()) == 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
        if p_drvs:
            p_pt = _term_anchor_point(p_drvs[0])
        else:
            p_b = [b for b in p_net.getBTerms() if b.getBPins()]
            require(p_b, 'Missing parent driver point for ' + rname)
            bx = bbox(p_b[0].getBPins()[0].getBBox())
            p_pt = [(bx[0] + bx[2]) / 2.0, (bx[1] + bx[3]) / 2.0]
        root_infos.append((rname, net, d0, p_net, p_pt))

    orig_driver_set = set(orig_driver_names)
    baseline_snapshot = {
        inst.getName(): (inst, list(inst.getLocation()), str(inst.getOrient()), str(inst.getPlacementStatus()))
        for inst in block.getInsts()
        if inst.getName() not in orig_driver_set
    }

    before = contracted(block, orig_driver_names)
    site_idx = DynamicSiteIndex(block)

    records = []
    parent_nets = []
    clone_serial = 0
    lmode = spec['legalize_mode']
    d0_pre_status = 'PLACED' if lmode == 'lock_baseline_dpl_all_new' else 'FIRM'
    clone_pre_status = 'FIRM' if lmode == 'site_pin_no_dpl' else 'PLACED'

    for rname, net, d0, p_net, p_pt in root_infos:
        parent_nets.append([norm(p_net.getName()), 'parent:' + rname])
        all_loads = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
        func_items = []
        dummy_items = []
        for t in all_loads:
            inst = t.getInst()
            inm = norm(inst.getName())
            mst = inst.getMaster().getName()
            pn = inm + '/' + norm(t.getMTerm().getName())
            if '__diode_' in mst or inm.startswith('clkload'):
                dummy_items.append((t, point(t), pn))
            else:
                func_items.append((t, _term_anchor_point(t), pn))
        require(func_items, 'No functional loads on ' + rname)

        k_eff = min(int(spec['clone_count']), len(func_items))
        clusters = _cluster_loads_kmeans(func_items, k_eff)
        require(len(clusters) == k_eff and all(clusters), 'Cluster count mismatch on ' + rname)

        def cent_of(grp):
            return [sum(it[1][0] for it in grp) / len(grp), sum(it[1][1] for it in grp) / len(grp)]

        centroids = [cent_of(grp) for grp in clusters]
        order = sorted(
            range(k_eff),
            key=lambda ci: (abs(centroids[ci][0] - p_pt[0]) + abs(centroids[ci][1] - p_pt[1]), centroids[ci][1], centroids[ci][0], ci),
        )
        ordered_clusters = [clusters[ci] for ci in order]
        ordered_cents = [centroids[ci] for ci in order]
        cluster_full = [list(c) for c in ordered_clusters]
        for dt, dp, dpn in dummy_items:
            best_i = min(
                range(k_eff),
                key=lambda i: (abs(dp[0] - ordered_cents[i][0]) + abs(dp[1] - ordered_cents[i][1]), i),
            )
            cluster_full[best_i].append((dt, dp, dpn))

        orig_master_name = d0.getMaster().getName()
        target_master_name = PREFIX + ('clkbuf_8' if '__clkbuf_' in orig_master_name else 'buf_8')
        target_master = db.findMaster(target_master_name)
        require(target_master is not None, 'Missing master: ' + target_master_name)

        c0_target = _clear_halos_2d(ordered_cents[0], macros, core_box, units)
        c0_site = site_idx.select_site(target_master, c0_target, exclude_inst=d0.getName())
        d0_locked = d0.isDoNotTouch()
        p_locked = p_net.isDoNotTouch()
        n_locked = net.isDoNotTouch()
        try:
            d0.setDoNotTouch(False)
            p_net.setDoNotTouch(False)
            net.setDoNotTouch(False)
            if orig_master_name != target_master_name:
                require(d0.swapMaster(target_master), 'swapMaster failed on ' + d0.getName())
            d0.setOrient(c0_site['orient'])
            d0.setLocation(c0_site['x'], c0_site['y'])
            d0.setPlacementStatus(d0_pre_status)
            require(bbox(d0.getBBox()) == c0_site['bbox'], 'Relocated D0 bbox mismatch: ' + d0.getName())
            site_idx.update_inst(d0.getName(), c0_site['bbox'])
        finally:
            net.setDoNotTouch(n_locked)
            p_net.setDoNotTouch(p_locked)
            d0.setDoNotTouch(d0_locked)

        c0_terms = [it[0] for it in cluster_full[0]]
        _append_buffer_record(records, d0, target_master_name, c0_site, p_net, net, c0_terms)
        records[-1]['role'] = 'original_relocated'
        records[-1]['root_group'] = rname
        records[-1]['cluster_index'] = 0

        for ci in range(1, k_eff):
            clone_serial += 1
            cname = f'T052_clone_{clone_serial}'
            ck_target = _clear_halos_2d(ordered_cents[ci], macros, core_box, units)
            ck_site = site_idx.select_site(target_master, ck_target)
            ck_terms = [it[0] for it in cluster_full[ci]]
            c_inst, c_net = _create_parallel_clone(db, block, p_net, target_master_name, ck_site, cname, ck_terms)
            c_inst.setPlacementStatus(clone_pre_status)
            site_idx.update_inst(cname, ck_site['bbox'])
            _append_buffer_record(records, c_inst, target_master_name, ck_site, p_net, c_net, ck_terms)
            records[-1]['role'] = 'parallel_clone'
            records[-1]['root_group'] = rname
            records[-1]['cluster_index'] = ci

    inserted_all = [r['instance'] for r in records]
    terms = terminal_index(block)
    for row in records:
        row['load_nets'] = {p: terms[p].getNet().getName() for p in row['loads']}
    after_contracted = contracted(block, inserted_all)
    require(after_contracted == before, 'Contracted netlist equivalence failed after parallel cloning')

    baseline_pres = _legalize_and_verify_baseline(
        design, block, records, baseline_snapshot, macros, core_box, units, lmode, step_dir,
    )

    views = export_views(design, state_in, step_dir)
    reloaded = spawn_worker({
        'mode': 'reload_partition',
        'output': str(step_dir / 'reload-check'),
        'state': {**state_in, **views},
        'config': config,
    })
    require(reloaded['partition_digest'] == partition_digest(signal_partition(block)), 'ODB reload topology mismatch')

    insertion_doc = {
        'variant': variant_id,
        'variant_spec': spec,
        'target_roots': list(TARGET_ROOTS),
        'parent_nets': parent_nets,
        'phase': 'C600_LOCAL_CLK_CLONE_A3',
        'mapping': mapping,
        'buffers': records,
        'swaps': [],
        'original_masters': original_masters,
        'baseline_preservation': baseline_pres,
        'before_partition': partition_digest(before),
        'after_contracted_partition': partition_digest(after_contracted),
        'views': views,
        'complete': COMPLETE_MARKER,
    }
    write(step_dir / 'insertion.json', insertion_doc)
    write(step_dir / 'views.json', views)

    aud_dir = out_dir / 'audits/post-eco'
    aud_doc = spawn_worker({
        'mode': 'audit',
        'phase': 'C600',
        'phase_plan': plan_all['phases']['C600'],
        'config': config,
        'state': {**state_in, **views},
        'output': str(aud_dir),
    })
    require(aud_doc['complete'] == COMPLETE_MARKER, 'Incomplete audit_worker')
    audit_counts = {
        k: sum(x['expected'] != x['observed'] for x in rows)
        for k, rows in aud_doc['comparisons'].items()
    }
    require(all(v == 0 for v in audit_counts.values()), f'{variant_id} audit failed: {audit_counts}')
    require(aud_doc['contracted_partition'] == insertion_doc['before_partition'], 'Audit contracted mismatch')

    overflow_by_corner = {}
    for corner in CORNERS_NOM:
        cdir = out_dir / 'sta' / corner
        wdoc = spawn_worker({
            'mode': 'sta',
            'phase': 'C600',
            'phase_plan': plan_all['phases']['C600'],
            'config': config,
            'state': {**state_in, **views},
            'output': str(cdir),
            'corner': corner,
            'parasitics': 'GRT',
            'spef': None,
        })
        require(wdoc['complete'] == COMPLETE_MARKER, f'Incomplete STA worker on {corner}')
        log_text = (cdir / 'openroad.log').read_text()
        tables = log_text.split('[INFO GRT-0096] Final congestion report:')[1:]
        require(tables, f'Missing GRT-0096 table on {corner}')
        m_tot = re.search(r'^Total\s+\d+\s+\d+\s+[\d.]+%\s+(\d+)\s*/\s*(\d+)\s*/\s*(\d+)', tables[-1], re.M)
        require(m_tot is not None, f'Missing GRT Total overflow row on {corner}')
        overflow_by_corner[corner] = int(m_tot[3])

    seg_dir = out_dir / 'clock_segments_ss'
    seg_dir.mkdir(parents=True, exist_ok=True)
    seg_req_path = seg_dir / 'request.json'
    write(seg_req_path, {
        'mode': 'measure_segments',
        'state': {**state_in, **views},
        'config': config,
        'output': str(seg_dir),
        'insertion_path': str(step_dir / 'insertion.json'),
    })
    env = {**os.environ, 'T052_SEG_REQUEST': str(seg_req_path), 'HOME': '/out', 'TMPDIR': '/out', 'PYTHONDONTWRITEBYTECODE': '1'}
    with (seg_dir / 'seg_openroad.log').open('w') as lf:
        proc = subprocess.run(
            ['openroad', '-exit', '-no_splash', '-python', str(Path(__file__).resolve()), '--mode', 'measure_segments'],
            cwd=seg_dir, env=env, stdout=lf, stderr=subprocess.STDOUT, check=False,
        )
    require(proc.returncode == 0, f'measure_segments failed on {variant_id} rc={proc.returncode}')
    seg_doc = read(seg_dir / 'clock_segments.json')

    summary = {
        'variant': variant_id,
        'spec': spec,
        'inserted_buffers': len(records),
        'added_clones': sum(1 for r in records if r['role'] == 'parallel_clone'),
        'relocated_drivers': sum(1 for r in records if r['role'] == 'original_relocated'),
        'baseline_preservation': baseline_pres,
        'audit_counts': audit_counts,
        'grt_overflow_by_corner': overflow_by_corner,
        'grt_overflow_max': max(overflow_by_corner.values()),
        'remaining_clk_nets_gt600_count': seg_doc['remaining_clk_nets_gt600_count'],
        'complete': COMPLETE_MARKER,
    }
    write(out_dir / 'variant_run_summary.json', summary)
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=['variant', 'measure_segments'], required=True)
    p.add_argument('--variant', choices=sorted(A3_VARIANTS))
    p.add_argument('--d36-dir', type=Path, default=Path('/d36_copy'))
    p.add_argument('--work-dir', type=Path, default=Path('/work'))
    p.add_argument('--output', type=Path, default=Path('/out'))
    args = p.parse_args()

    if args.mode == 'measure_segments':
        req = read(os.environ['T052_SEG_REQUEST'])
        measure_segments_worker(req)
        return
    require(args.variant is not None, '--variant required')
    res = run_variant(args.variant, args.d36_dir, args.output, args.work_dir)
    print(json.dumps(res, indent=2))


if __name__ == '__main__':
    main()
