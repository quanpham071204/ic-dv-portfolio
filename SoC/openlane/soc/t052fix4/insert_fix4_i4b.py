#!/usr/bin/env python3
"""I4B worker: keep each diode with a functional load during pass-1 splitting.

Forked from immutable insert_fix4_i4.py for the H-B post-step39 topology.

Importing this module performs no EDA or filesystem work.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

_THIS_DIR = str(Path(__file__).resolve().parent)
_SOC_DIR = str(Path(__file__).resolve().parents[1])
for p in (_SOC_DIR, _THIS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from measure_t052 import (  # noqa: E402
    grt_guide_wire_um,
    norm,
    read,
    require,
    sha,
    write,
)
from insert_t052 import (  # noqa: E402
    COMPLETE_MARKER,
    MAX_SPAN_UM,
    MAX_GROUP_DETOUR_UM,
    MAX_SPLIT_DEPTH,
    choose_waypoint_target,
    mst_detour_dbu,
    site_center,
    PREFIX,
    _term_anchor_point,
    bbox,
    contracted,
    export_views,
    insert_buffer,
    load_design,
    macro_boxes,
    map_by_functional_sinks,
    partition_digest,
    quote,
    refresh_buffer_records,
    report_path,
    signal_partition,
    tcl,
    terminal_index,
)
from dryrun_t052 import (  # noqa: E402
    annotation_context,
    configure_grt,
    segment_observations,
    spawn_worker,
    sta_target_groups,
    sta_worker_source_hashes,
    walk_paths,
)
from insert_fix4 import (  # noqa: E402
    _clear_halos_2d_b,
    _estimate_wire_configurable,
    _guide_midpoint_for_net,
    gcell_grid_info,
)
from insert_fix4_i2 import (  # noqa: E402
    ParamHaloSiteIndex,
    _apply_eco_swap,
    _parse_guide_rects_for_targets,
    _raw_macro_clearance_um,
    _record_and_insert_buffer,
    _split_upstream_i2,
    _select_macro_site_prespec,
)


def enforce_prespec(
    opts: dict,
    expected_sha: str,
    odb_path: str | Path | None = None,
    pre_spec_path: Path = Path('/scratch_in/i3_pre_spec.json'),
    pre_spec_sha_path: Path = Path('/scratch_in/i3_pre_spec.sha256'),
    env_sha: str | None = None,
    env_key: str = 'I3_PRE_SPEC_SHA256',
    expected_odb_sha: str | None = None,
) -> dict:
    """Read frozen pre-spec, verify exact SHA-256 chain, and reject any parameter deviation."""
    require(pre_spec_path.is_file(), f'Missing frozen pre-spec: {pre_spec_path}')
    require(pre_spec_sha_path.is_file(), f'Missing frozen pre-spec sha file: {pre_spec_sha_path}')
    sha_file_hex = pre_spec_sha_path.read_text(encoding='utf-8').split()[0]
    actual_sha = sha(pre_spec_path)
    if env_sha is None:
        env_sha = os.environ.get(env_key, '')
    require(bool(expected_sha), 'expected_pre_spec_sha256 must be non-empty')
    require(bool(env_sha), f'{env_key} env var must be non-empty')
    require(
        actual_sha == expected_sha == sha_file_hex == env_sha,
        f'Pre-spec SHA-256 mismatch: actual={actual_sha} req={expected_sha} file={sha_file_hex} env={env_sha}',
    )
    pre_spec = read(pre_spec_path)
    vid = opts.get('variant_id')
    variants = pre_spec.get('variants', {})
    require(vid in variants, f'Unknown variant_id={vid!r} not in frozen pre-spec {sorted(variants)}')
    frozen_opts = variants[vid]
    require(
        opts == frozen_opts,
        f'Runtime options deviate from frozen pre-spec for {vid}: got={opts} expected={frozen_opts}',
    )
    if odb_path is not None:
        odb_sha = sha(odb_path)
        exp_odb_sha = expected_odb_sha or pre_spec['k1_base']['soc_top_odb_sha256']
        require(odb_sha == exp_odb_sha, f'Input ODB SHA-256 mismatch: {odb_sha} != {exp_odb_sha}')
    clone_spec_rel = opts.get('clock_clone_spec_path')
    if clone_spec_rel:
        clone_spec_p = Path(clone_spec_rel)
        if clone_spec_p.is_file():
            exp_cs_sha = pre_spec['k1_base']['clock_clone_spec_sha256']
            require(sha(clone_spec_p) == exp_cs_sha, 'clock_clone_spec.json SHA-256 mismatch')
    return pre_spec


def require_complete_dl_measurements(
    dl_seg_nets: set[str],
    guide_path: Path,
    guide_wls: dict,
    dl_slews: dict,
    stage: str,
) -> None:
    """Fail closed if any data_long segment is missing finite guide WL or positive finite slew."""
    require(guide_path.is_file() and guide_path.stat().st_size > 0, f'{stage}: missing guide {guide_path}')
    require(isinstance(guide_wls, dict) and isinstance(dl_slews, dict), f'{stage}: invalid measurement dicts')
    for nn in sorted(dl_seg_nets):
        require(nn in guide_wls and guide_wls[nn] is not None, f'{stage}: missing guide_wl for {nn}')
        wl_v = float(guide_wls[nn])
        require(math.isfinite(wl_v) and wl_v >= 0.0, f'{stage}: non-finite/negative guide_wl for {nn}: {wl_v}')
        require(nn in dl_slews and dl_slews[nn] is not None, f'{stage}: missing dl_slew for {nn}')
        sl_v = float(dl_slews[nn])
        require(math.isfinite(sl_v) and sl_v > 0.0, f'{stage}: non-finite/non-positive dl_slew for {nn}: {sl_v}')


def evaluate_post_final_check(
    dl_seg_nets: set[str],
    guide_path: Path,
    post_wls: dict,
    post_slews: dict,
    target_um: float,
    split_slew_viol: bool,
    slew_thresh: float,
) -> tuple[dict, bool]:
    """Verify both wirelength and slew on post_final_check with fail-closed measurement checks."""
    require_complete_dl_measurements(dl_seg_nets, guide_path, post_wls, post_slews, 'post_final_check')
    wl_viols = [nn for nn in sorted(dl_seg_nets) if float(post_wls[nn]) > target_um]
    slew_viols = [nn for nn in sorted(dl_seg_nets) if split_slew_viol and float(post_slews[nn]) > slew_thresh]
    post_viols = sorted(set(wl_viols) | set(slew_viols))
    rec = {
        'round': 'post_final_check',
        'checked_segments': len(dl_seg_nets),
        'wl_gt_target_count': len(wl_viols),
        'slew_gt_thresh_count': len(slew_viols),
        'violating_segments_count': len(post_viols),
        'max_wl_um': round(max((float(post_wls[nn]) for nn in dl_seg_nets), default=0.0), 3),
        'max_slew_ns': round(max((float(post_slews[nn]) for nn in dl_seg_nets), default=0.0), 6),
        'remaining_nets': post_viols,
    }
    return rec, (len(post_viols) == 0)


def _query_dl_slews_in_design_strict(design, block, corner: str, dl_seg_nets: set[str], scratch_out: Path) -> dict[str, float]:
    """Query max load slew (ns) per net; fail closed if any net or load slew is missing."""
    index = {norm(n.getName()): n for n in block.getNets()}
    dl_slews = {}
    for nn in sorted(dl_seg_nets):
        net = index.get(nn)
        require(net is not None, f'Missing data_long net in block during slew query: {nn}')
        loads = [
            norm(t.getInst().getName() + '/' + t.getMTerm().getName())
            for t in net.getITerms()
            if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')
        ]
        require(loads, f'data_long net has no loads during slew query: {nn}')
        pins_tcl = ' '.join(quote(p) for p in loads)
        reply = tcl(
            design,
            'set result {}; set c [sta::find_corner ' + corner + ']; '
            'foreach pin [list ' + pins_tcl + '] { set p [get_pins -quiet $pin]; '
            'foreach v [$p vertices] { if {$v != "NULL"} { foreach e {rise fall} { '
            'lappend result [expr {[$v slew_corner $e $c max]*1e9}] } } } }; set result',
            scratch_out,
        )
        vals = [float(x) for x in reply.split()]
        require(vals and all(math.isfinite(v) and v > 0.0 for v in vals), f'Invalid/empty slew values for {nn}: {vals}')
        dl_slews[nn] = max(vals)
    return dl_slews


def pre_grt_probe_strict(request: dict):
    """Run clean single-corner nom_ss GRT + strict dl_seg_nets slew measurement."""
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    corner = 'nom_ss_100C_1v60'
    tech, design = load_design(request['state'], request['config'], output, [corner])
    configure_grt(tech, design, request['config'], corner, output)
    block = design.getBlock()
    dl_seg_nets = set(request.get('dl_seg_nets', ()))
    require(dl_seg_nets, 'pre_grt_probe requires non-empty dl_seg_nets')
    dl_slews = _query_dl_slews_in_design_strict(design, block, corner, dl_seg_nets, output)
    write(output / 'dl_slew_by_net.json', dl_slews)


def _run_pass2_loop(
    design,
    block,
    db,
    request: dict,
    opts: dict,
    site_idx: ParamHaloSiteIndex,
    macros,
    ginfo,
    net_by_norm: dict,
    records: list,
    eco_journal: list,
    dl_seg_nets: set[str],
    output: Path,
    gr=None,
    incr_open: bool = False,
    start_round: int = 1,
    stage_prefix: str = 'pass2',
) -> tuple[list, list, bool, bool]:
    target_um = float(opts['data_long_target_um'])
    slew_thresh = float(opts['dl_slew_threshold_ns'])
    max_rounds = int(opts['max_pass2_rounds'])
    max_per_seg = int(opts['max_buffers_per_segment_per_round'])
    require(max_per_seg == 1, 'Expected max_buffers_per_segment_per_round == 1')
    span_split_um = float(opts['load_span_split_um'])
    split_slew_viol = bool(opts['split_dl_slew_violators'])
    preserve_mode = opts['preserve_clock_routes_mode']
    iters = str(request['config']['GRT_OVERFLOW_ITERS'])
    core_box = bbox(block.getCoreArea())

    pass2_rounds = []
    grt_guided_splits = []
    converged = False

    for r_idx in range(start_round, start_round + max_rounds):
        r_dir = output / f'{stage_prefix}_round_{r_idx}'
        r_dir.mkdir(parents=True, exist_ok=True)
        stage = f'{stage_prefix}_r{r_idx}'
        if preserve_mode == 'openroad_incremental_grt':
            r_guide = r_dir / 'round.guide'
            require(incr_open, 'Expected incremental GRT open')
            tcl(design, f'global_route -end_incremental -guide_file {quote(r_guide)} -congestion_iterations {iters} -verbose', r_dir)
            tcl(design, 'estimate_parasitics -global_routing', r_dir)
            incr_open = False
            guide_wls = grt_guide_wire_um(r_guide, dl_seg_nets, dbu_per_um=float(site_idx.units))
            dl_slews = _query_dl_slews_in_design_strict(design, block, 'nom_ss_100C_1v60', dl_seg_nets, r_dir)
        else:
            r_views = export_views(design, request['state'], r_dir)
            r_req_path = r_dir / 'probe_request.json'
            write(r_req_path, {
                'mode': 'pre_grt_probe',
                'phase': request['phase'],
                'state': r_views,
                'config': request['config'],
                'dl_seg_nets': sorted(dl_seg_nets),
                'output': str(r_dir),
            })
            probe_res = subprocess.run(
                ['openroad', '-exit', '-no_splash', '-python', '/work/openlane/soc/t052fix4/insert_fix4_i4b.py'],
                env={**os.environ, 'T052_REQUEST': str(r_req_path), 'PYTHONDONTWRITEBYTECODE': '1'},
                cwd=r_dir,
                stdout=(r_dir / 'probe_stdout.log').open('w'),
                stderr=subprocess.STDOUT,
                check=False,
            )
            require(probe_res.returncode == 0, f'Pass-2 round {r_idx} pre_grt_probe failed rc={probe_res.returncode}')
            r_guide = r_dir / 'fresh.guide'
            slew_json = r_dir / 'dl_slew_by_net.json'
            require(slew_json.is_file(), f'Pass-2 round {r_idx} missing dl_slew_by_net.json')
            guide_wls = grt_guide_wire_um(r_guide, dl_seg_nets, dbu_per_um=float(site_idx.units))
            dl_slews = read(slew_json)
            for ext in ('*.odb', '*.def', '*.nl.v', '*.pnl.v', '*.sdc'):
                for pf in r_dir.glob(ext):
                    pf.unlink()

        require_complete_dl_measurements(dl_seg_nets, r_guide, guide_wls, dl_slews, stage)
        wl_viols = [nn for nn in sorted(dl_seg_nets) if float(guide_wls[nn]) > target_um]
        slew_viols = [nn for nn in sorted(dl_seg_nets) if split_slew_viol and float(dl_slews[nn]) > slew_thresh]
        target_nets = sorted(set(wl_viols) | set(slew_viols))
        rects_by_net = _parse_guide_rects_for_targets(r_guide, set(target_nets)) if target_nets else {}
        write(r_dir / 'measurements.json', {
            'guide_wl_um': guide_wls, 'load_slew_ns': dl_slews,
            'target_nets': target_nets, 'segments': sorted(dl_seg_nets)})

        max_dl_wl = max((float(guide_wls[nn]) for nn in dl_seg_nets), default=0.0)
        max_dl_slew = max((float(dl_slews[nn]) for nn in dl_seg_nets), default=0.0)
        round_rec = {
            'round': r_idx,
            'checked_segments': len(dl_seg_nets),
            'wl_gt_target_count': len(wl_viols),
            'slew_gt_thresh_count': len(slew_viols),
            'violating_segments_count': len(target_nets),
            'max_wl_um': round(max_dl_wl, 3),
            'max_slew_ns': round(max_dl_slew, 6),
            'splits_inserted': 0,
            'split_nets': [],
        }

        if not target_nets:
            converged = True
            pass2_rounds.append(round_rec)
            break

        if preserve_mode == 'openroad_incremental_grt':
            tcl(design, 'global_route -start_incremental', output)
            gr = design.getGlobalRouter()
            incr_open = True

        slew_set = set(slew_viols)
        for nn in target_nets:
            net = net_by_norm.get(nn)
            require(net is not None, f'Missing target net {nn} in block')
            drvs = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
            lds = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
            flds = [t for t in lds if '__diode_' not in t.getInst().getMaster().getName()]
            diodes = [t for t in lds if '__diode_' in t.getInst().getMaster().getName()]
            require(len(drvs) == 1 and flds, f'Incomplete target net {nn}: drvs={len(drvs)} flds={len(flds)}')
            src_pt = _term_anchor_point(drvs[0])
            dst_pts = [_term_anchor_point(t) for t in flds]
            span_um = ((max(p[0] for p in dst_pts) - min(p[0] for p in dst_pts)) + (max(p[1] for p in dst_pts) - min(p[1] for p in dst_pts))) / site_idx.units if len(dst_pts) > 1 else 0.0
            is_slew_only = (nn in slew_set and float(guide_wls[nn]) <= target_um)
            buf_master = PREFIX + ('buf_4' if is_slew_only else 'clkbuf_8')

            if (not is_slew_only) and len(flds) >= 2 and span_um > span_split_um:
                ordered_flds = sorted(
                    flds,
                    key=lambda t: (
                        abs(_term_anchor_point(t)[0] - src_pt[0]) + abs(_term_anchor_point(t)[1] - src_pt[1]),
                        norm(t.getInst().getName() + '/' + t.getMTerm().getName()),
                    ),
                )
                split_k = len(ordered_flds) // 2
                kept_flds = ordered_flds[:split_k]
                moved_flds = ordered_flds[split_k:]
                kept_pts = [_term_anchor_point(t) for t in kept_flds]
                moved_pts = [_term_anchor_point(t) for t in moved_flds]
                moved_diodes = [
                    d for d in diodes
                    if min(abs(_term_anchor_point(d)[0] - p[0]) + abs(_term_anchor_point(d)[1] - p[1]) for p in moved_pts)
                    < min(abs(_term_anchor_point(d)[0] - p[0]) + abs(_term_anchor_point(d)[1] - p[1]) for p in kept_pts)
                ]
                loads_to_move = moved_flds + moved_diodes
                cent = [sum(p[0] for p in moved_pts) / len(moved_pts), sum(p[1] for p in moved_pts) / len(moved_pts)]
                target_pt = _guide_midpoint_for_net(rects_by_net.get(nn, ()), src_pt, cent, macros, core_box, site_idx.units)
                split_kind = 'branch_far_half'
            else:
                loads_to_move = lds
                cent = [sum(p[0] for p in dst_pts) / len(dst_pts), sum(p[1] for p in dst_pts) / len(dst_pts)]
                if is_slew_only:
                    target_pt = _clear_halos_2d_b([src_pt[0] * 0.7 + cent[0] * 0.3, src_pt[1] * 0.7 + cent[1] * 0.3], macros, core_box, site_idx.units)
                else:
                    target_pt = _guide_midpoint_for_net(rects_by_net.get(nn, ()), src_pt, cent, macros, core_box, site_idx.units)
                split_kind = 'slew_viol' if is_slew_only else 'wl_gt_target'

            mst_obj = db.findMaster(buf_master)
            site = site_idx.select_site_exact(mst_obj, target_pt)
            inst, new_net = _record_and_insert_buffer(
                db, block, net, loads_to_move, buf_master, site, records, site_idx, net_by_norm, eco_journal, stage, gr=gr,
            )
            records[-1]['root_group'] = 'data_long'
            records[-1]['pass2_round'] = r_idx
            records[-1]['grt_guided_from_wl_um'] = float(guide_wls[nn])
            records[-1]['grt_guided_reason'] = split_kind
            dl_seg_nets.add(norm(new_net.getName()))
            srec = {
                'round': r_idx,
                'net': nn,
                'reason': split_kind,
                'pre_wl_um': round(float(guide_wls[nn]), 3),
                'pre_slew_ns': round(float(dl_slews[nn]), 6),
                'load_span_um': round(span_um, 2),
                'loads_total': len(flds),
                'loads_moved': len([t for t in loads_to_move if '__diode_' not in t.getInst().getMaster().getName()]),
                'inserted': inst.getName(),
                'output_net': norm(new_net.getName()),
                'master': buf_master,
            }
            grt_guided_splits.append(srec)
            round_rec['splits_inserted'] += 1
            round_rec['split_nets'].append(srec)

        pass2_rounds.append(round_rec)

    if preserve_mode == 'openroad_incremental_grt':
        if incr_open:
            end_dir = output / 'pass2_post_final_check'
            end_dir.mkdir(parents=True, exist_ok=True)
            end_g = end_dir / 'post.guide'
            tcl(design, f'global_route -end_incremental -guide_file {quote(end_g)} -congestion_iterations {iters} -verbose', end_dir)
            tcl(design, 'estimate_parasitics -global_routing', end_dir)
            post_wls = grt_guide_wire_um(end_g, dl_seg_nets, dbu_per_um=float(site_idx.units))
            post_slews = _query_dl_slews_in_design_strict(design, block, 'nom_ss_100C_1v60', dl_seg_nets, end_dir)
            post_rec, converged = evaluate_post_final_check(
                dl_seg_nets, end_g, post_wls, post_slews, target_um, split_slew_viol, slew_thresh,
            )
            write(end_dir / 'measurements.json', {
                'guide_wl_um': post_wls, 'load_slew_ns': post_slews})
            pass2_rounds.append(post_rec)
            incr_open = False
        for n in block.getNets():
            n.clearGuides()

    return pass2_rounds, grt_guided_splits, converged, incr_open


def functional_load_groups(loads, macros, units, *, single=False):
    """Partition functional pins, then attach every diode to its nearest group.

    Diodes contribute to routing, geometry, capacitance and the ECO journal.
    They must never seed a buffered branch containing no functional load.
    """
    functional = [t for t in loads if '__diode_' not in t.getInst().getMaster().getName()]
    diodes = [t for t in loads if '__diode_' in t.getInst().getMaster().getName()]
    require(functional, 'Pass-1 branch has no functional loads')
    key = lambda t: norm(t.getInst().getName() + '/' + t.getMTerm().getName())
    require(len({key(t) for t in loads}) == len(loads), 'Duplicate pass-1 load')
    groups = [functional]
    if not single:
        def needs_split(group):
            return len(group) > 12 or (len(group) > 1 and
                mst_detour_dbu([_term_anchor_point(t) for t in group], macros) / units > MAX_GROUP_DETOUR_UM)
        while any(needs_split(group) for group in groups):
            refined = []
            for group in groups:
                if not needs_split(group):
                    refined.append(group)
                    continue
                points = [_term_anchor_point(t) for t in group]
                axis = max(range(2), key=lambda a: max(p[a] for p in points) - min(p[a] for p in points))
                ordered = sorted(group, key=lambda t: (_term_anchor_point(t)[axis], key(t)))
                middle = len(ordered) // 2
                require(0 < middle < len(ordered), 'Cannot split functional group')
                refined.extend([ordered[:middle], ordered[middle:]])
            groups = refined
    # Snapshot functional anchors before appending; diode clusters cannot attract
    # other diodes and pull them away from the actual gate they protect.
    anchors = [[_term_anchor_point(t) for t in group] for group in groups]
    for diode in diodes:
        point = _term_anchor_point(diode)
        index = min(range(len(groups)), key=lambda i:
                    (min(abs(point[0] - p[0]) + abs(point[1] - p[1]) for p in anchors[i]), i))
        groups[index].append(diode)
    require(sorted(key(t) for group in groups for t in group) == sorted(key(t) for t in loads),
            'Pass-1 lost or duplicated a diode/load')
    return groups


def _split_tree_i4b(
    db, block, net, master_name: str, records: list, macros, site_idx: ParamHaloSiteIndex,
    net_by_norm: dict, eco_journal: list, stage: str, opts: dict, ginfo,
    single=False, macro=False, floor_wire_um=0.0, depth=0, gr=None,
):
    require(depth <= MAX_SPLIT_DEPTH and len(records) < 5000, 'Fail-closed: split_tree bound on ' + norm(net.getName()))
    loads = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
    drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
    require(len(drivers) == 1 and loads and not list(net.getBTerms()), 'Invalid mutation root')
    source = _term_anchor_point(drivers[0])
    master = db.findMaster(master_name)
    require(master is not None, 'Master missing: ' + master_name)
    units = site_idx.units
    det_limit = 600.0
    rem_limit = MAX_SPAN_UM

    groups = functional_load_groups(loads, macros, units, single=single or macro)

    for group in groups:
        points = [_term_anchor_point(t) for t in group]
        pre_wire, _ = _estimate_wire_configurable(
            source, points, macros, units,
            floor_wire_um=floor_wire_um if len(groups) == 1 else 0.0,
            halo_margin=0,
        )
        if macro:
            require(opts['macro_mode'] == 'gcell_free', f"Expected macro_mode=gcell_free, got {opts['macro_mode']}")
            site_full = _select_macro_site_prespec(
                site_idx, master, source, ginfo, opts['macro_halo_um'], opts['allow_dpl_evict'],
            )
            site = {k: site_full[k] for k in ('x', 'y', 'orient', 'row', 'bbox')}
        else:
            target = choose_waypoint_target(source, points, macros, units)
            site = site_idx.select_site_exact(master, target)
            site_full = None
        c_pt = site_center(site)
        inst, new_net = _record_and_insert_buffer(
            db, block, net, group, master_name, site, records, site_idx, net_by_norm, eco_journal, stage, gr=gr,
        )
        if site_full is not None:
            records[-1]['macro_halo_meta'] = {
                k: site_full[k]
                for k in (
                    'dg_pin_a', 'pin_a_xy', 'pin_a_gcell', 'center_um', 'a_dist_um',
                    'x_shift_um', 'macro_clearance_um', 'encroach_20um_um', 'row_orient',
                )
            }

        if not single and not macro:
            up_wire, up_span = _estimate_wire_configurable(source, [c_pt], macros, units, halo_margin=0)
            if up_wire > det_limit or up_span > MAX_SPAN_UM:
                _split_upstream_i2(
                    db, block, net, inst.findITerm('A'), master_name, records, macros,
                    site_idx, net_by_norm, eco_journal, stage, depth + 1, det_limit, 0, gr=gr,
                )
            dn_wire, dn_span = _estimate_wire_configurable(c_pt, points, macros, units, halo_margin=0)
            if dn_wire > det_limit or dn_span > MAX_SPAN_UM:
                if len(group) == 1:
                    require(dn_wire < pre_wire * 0.95, 'Fail-closed: downstream split made no progress on ' + norm(new_net.getName()))
                _split_tree_i4b(
                    db, block, new_net, master_name, records, macros, site_idx,
                    net_by_norm, eco_journal, stage, opts, ginfo,
                    single=False, macro=False, floor_wire_um=0.0, depth=depth + 1, gr=gr,
                )

    if not single and not macro:
        rem = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
        if len(rem) > 1:
            rem_wire, rem_span = _estimate_wire_configurable(source, [_term_anchor_point(t) for t in rem], macros, units, halo_margin=0)
            if len(rem) > 12 or rem_wire > rem_limit or rem_span > MAX_SPAN_UM:
                _split_tree_i4b(
                    db, block, net, master_name, records, macros, site_idx,
                    net_by_norm, eco_journal, stage, opts, ginfo,
                    single=False, macro=False, floor_wire_um=0.0, depth=depth + 1, gr=gr,
                )



def mutate_i4(request: dict):
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    opts = dict(request['fix4_options'])
    pre_spec_path = Path(request.get('pre_spec_path', '/scratch_in/i3_pre_spec.json'))
    pre_spec_sha_path = Path(request.get('pre_spec_sha_path', '/scratch_in/i3_pre_spec.sha256'))
    env_key = request.get('pre_spec_env_key', 'I3_PRE_SPEC_SHA256')
    enforce_prespec(
        opts, request['expected_pre_spec_sha256'], odb_path=request['state']['odb'],
        pre_spec_path=pre_spec_path, pre_spec_sha_path=pre_spec_sha_path, env_key=env_key,
    )

    preserve_mode = opts['preserve_clock_routes_mode']
    require(preserve_mode in ('none', 'openroad_incremental_grt'), f'Unsupported preserve_clock_routes_mode={preserve_mode!r}')
    corners_init = ('nom_ss_100C_1v60',) if preserve_mode == 'openroad_incremental_grt' else ('nom_tt_025C_1v80',)

    tech, design = load_design(request['state'], request['config'], output, corners_init)
    block, db = design.getBlock(), tech.getDB()
    before = signal_partition(block)
    original_masters = {i.getName(): i.getMaster().getName() for i in block.getInsts()}
    pre_inst_snapshot = {
        i.getName(): (
            i.getMaster().getName(),
            list(i.getLocation()),
            str(i.getOrient()),
            str(i.getPlacementStatus()),
            bool(i.isDoNotTouch()),
        )
        for i in block.getInsts()
    }

    manifest = read(report_path('manifest-324.json'))
    manifest_by_net = {r['net']: r for r in manifest['nets']}
    whitelist = read(report_path('whitelist.json'))
    plan = dict(request['phase_plan'])

    require(opts['exclude_clock_roots'] is True, 'exclude_clock_roots must be True')
    exp_excl = sorted(opts['excluded_clock_roots'])
    actual_clk_roots = sorted(r['net'] for r in manifest['nets'] if r['group'] == 'clock')
    require(actual_clk_roots == exp_excl, f'Clock roots mismatch: {actual_clk_roots} != {exp_excl}')
    manifest_for_map = {**manifest, 'nets': [r for r in manifest['nets'] if r['group'] != 'clock']}
    require(len(manifest_for_map['nets']) == int(opts['g40_data_root_count']), 'Non-clock root count mismatch')
    require(set(plan['roots']) == {r['net'] for r in manifest_for_map['nets']}, 'Plan roots must match 320 non-clock roots')

    clone_spec = read(opts['clock_clone_spec_path'])
    clock_clone_insts = set()
    for cell_rec in clone_spec['cells']:
        cname = cell_rec['instance']
        clock_clone_insts.add(cname)
        inst_obj = block.findInst(cname)
        require(inst_obj is not None and inst_obj.getMaster().getName() == cell_rec['master'], 'K1 mismatch: ' + cname)
        loc_exp = cell_rec['location']
        require(
            list(inst_obj.getLocation()) == [loc_exp['x'], loc_exp['y']]
            and str(inst_obj.getOrient()) == loc_exp['orient']
            and bbox(inst_obj.getBBox()) == loc_exp['bbox']
            and str(inst_obj.getPlacementStatus()) == loc_exp['placement_status'],
            'K1 placement mismatch: ' + cname,
        )

    mapping = map_by_functional_sinks(block, manifest_for_map)
    macros = macro_boxes(block)
    ginfo = gcell_grid_info(block)
    site_idx = ParamHaloSiteIndex(block, opts['other_groups_halo_um'])
    terms = terminal_index(block)
    net_by_norm = {norm(n.getName()): n for n in block.getNets()}

    gr = None
    incr_open = False
    if preserve_mode == 'openroad_incremental_grt':
        init_grt_dir = output / 'pass2_init_k1_grt'
        init_grt_dir.mkdir(parents=True, exist_ok=True)
        configure_grt(tech, design, request['config'], 'nom_ss_100C_1v60', init_grt_dir)
        fg = init_grt_dir / 'fresh.guide'
        if fg.is_file():
            fg.unlink()
        tcl(design, 'global_route -start_incremental', output)
        gr = design.getGlobalRouter()
        incr_open = True

    swaps = []
    records = []
    eco_journal = []
    require(opts['fix_22312'] == 'noswap_noop', f"Expected noswap_noop, got {opts['fix_22312']}")

    anchors = {r['anchor']: r for r in mapping}
    for name in sorted(plan['roots']):
        row = anchors[name]
        net = net_by_norm[row['branch']]
        master = plan.get('buffer_master', PREFIX + ('buf_2' if row['group'] == 'macro_output' else 'buf_4' if row['group'] == 'data_short' else 'clkbuf_8'))
        if row['group'] == 'data_short' and request['phase'] == 'G40':
            m_row = manifest_by_net[name]
            driver = m_row['driver']
            instname = driver['pin'].rsplit('/', 1)[0]
            if driver in whitelist['logic']:
                if instname == '_22312_':
                    continue
                inst = terms[driver['pin']].getInst()
                _apply_eco_swap(db, block, site_idx, inst, request['config'], swaps, eco_journal, 'pass1', gr=gr)
                continue

        _split_tree_i4b(
            db, block, net, master, records, macros, site_idx,
            net_by_norm, eco_journal, 'pass1', opts, ginfo,
            single=False, macro=(row['group'] == 'macro_output'),
            floor_wire_um=manifest_by_net[name]['wire_um'], depth=0, gr=gr,
        )

    refresh_buffer_records(block, records)
    for row in records:
        row['root_group'] = None
    by_in = defaultdict(list)
    for r in records:
        by_in[norm(r['input_net'])].append(r)
    for m_row in mapping:
        todo = [norm(m_row['branch'])]
        seen = set()
        while todo:
            nn = todo.pop()
            if nn in seen:
                continue
            seen.add(nn)
            for r in by_in.get(nn, ()):
                r['root_group'] = m_row['group']
                todo.append(norm(r['output_net']))

    require(opts['data_long_mode'] == 'grt_guided_iterative', 'Unsupported data_long_mode')
    dl_seg_nets = set()
    for m_row in mapping:
        if m_row['group'] == 'data_long':
            dl_seg_nets.add(norm(m_row['branch']))
    for r in records:
        if r.get('root_group') == 'data_long':
            dl_seg_nets.add(norm(r['output_net']))

    pass1_segments = {}
    for name in sorted(dl_seg_nets):
        net = net_by_norm[name]
        loads = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT'
                 and str(t.getSigType()) not in ('POWER', 'GROUND')]
        functional = [t for t in loads if '__diode_' not in t.getInst().getMaster().getName()]
        require(functional, 'Pass-1 produced a diode-only segment: ' + name)
        pass1_segments[name] = [norm(t.getInst().getName() + '/' + t.getMTerm().getName()) for t in loads]
    write(output / 'pass1.json', {'mapping': mapping, 'buffers': records,
                                 'eco_journal': eco_journal, 'segments': pass1_segments})

    pass2_rounds, grt_guided_splits, converged, incr_open = _run_pass2_loop(
        design, block, db, request, opts, site_idx, macros, ginfo,
        net_by_norm, records, eco_journal, dl_seg_nets, output, gr=gr, incr_open=incr_open,
    )

    refresh_buffer_records(block, records)
    inserted = [r['instance'] for r in records]
    terms = terminal_index(block)
    for row in records:
        row['load_nets'] = {p: terms[p].getNet().getName() for p in row['loads']}

    raw_macros = site_idx.macro_raw_boxes
    macro_clrs, non_macro_clrs = [], []
    for row in records:
        clr = _raw_macro_clearance_um(row['site']['bbox'], raw_macros, site_idx.units)
        row['raw_macro_clearance_um'] = round(clr, 3)
        if row.get('root_group') == 'macro_output':
            macro_clrs.append(clr)
            require(clr >= float(opts['macro_halo_um']) - 1e-6, f"macro_output buffer {row['instance']} clearance {clr} < {opts['macro_halo_um']}")
        else:
            non_macro_clrs.append(clr)
            require(clr >= float(opts['other_groups_halo_um']) - 1e-6, f"non-macro buffer {row['instance']} clearance {clr} < {opts['other_groups_halo_um']}")
    require(len(macro_clrs) == 51, f'Expected 51 macro_output buffers, got {len(macro_clrs)}')

    after_contracted = contracted(block, inserted)
    require(after_contracted == before, 'Contracted netlist is not equivalent after I4 mutation')

    cp_reply = tcl(design, 'check_placement -verbose', output)
    (output / 'check_placement.log').write_text(cp_reply + '\n', encoding='utf-8')
    for r in records:
        inst = block.findInst(r['instance'])
        require(
            inst is not None and list(inst.getLocation()) == [r['site']['x'], r['site']['y']] and str(inst.getOrient()) == r['site']['orient'],
            'Inserted FIRM buffer moved: ' + r['instance'],
        )

    swapped_names = {norm(s['instance']) for s in swaps}
    allowed_swaps = {norm(w['pin'].rsplit('/', 1)[0]) for w in whitelist['logic']} - {'_22312_'}
    require(swapped_names <= allowed_swaps, 'Disallowed swaps: ' + str(sorted(swapped_names - allowed_swaps)))
    l70_diffs, k1_clock_diffs = [], []
    for inst_name, (m0, loc0, ori0, st0, dnt0) in pre_inst_snapshot.items():
        if norm(inst_name) in swapped_names:
            continue
        inst_obj = block.findInst(inst_name)
        if inst_obj is None:
            l70_diffs.append({'instance': inst_name, 'reason': 'missing'})
            continue
        cur_st = (inst_obj.getMaster().getName(), list(inst_obj.getLocation()), str(inst_obj.getOrient()), str(inst_obj.getPlacementStatus()), bool(inst_obj.isDoNotTouch()))
        if cur_st != (m0, loc0, ori0, st0, dnt0):
            rec = {'instance': inst_name, 'before': [m0, loc0, ori0, st0, dnt0], 'after': list(cur_st)}
            l70_diffs.append(rec)
            if inst_name in clock_clone_insts:
                k1_clock_diffs.append(rec)
    require(not l70_diffs and not k1_clock_diffs, f'L70 violated internally: {len(l70_diffs)} diffs')

    views = export_views(design, request['state'], output)
    reloaded = spawn_worker({
        'mode': 'reload_partition',
        'output': str(output / 'reload-check'),
        'state': {**request['state'], **views},
        'config': request['config'],
    })
    raw_part = partition_digest(signal_partition(block))
    require(reloaded['partition_digest'] == raw_part, 'ODB reload topology mismatch')

    write(output / 'insertion.json', {
        'phase': request['phase'],
        'variant_id': opts['variant_id'],
        'pre_spec_sha256': request['expected_pre_spec_sha256'],
        'fix4_options': opts,
        'excluded_clock_roots': actual_clk_roots,
        'halo_verification': {
            'macro_output_count': len(macro_clrs),
            'macro_output_min_clearance_um': round(min(macro_clrs), 3),
            'other_buffers_count': len(non_macro_clrs),
            'other_buffers_min_clearance_um': round(min(non_macro_clrs), 3),
        },
        'l70_invariant': {
            'pre_instance_count': len(pre_inst_snapshot),
            'swapped_count': len(swapped_names),
            'unchanged_checked_count': len(pre_inst_snapshot) - len(swapped_names),
            'k1_clock_cells_checked': len(clock_clone_insts),
            'k1_clock_diffs': len(k1_clock_diffs),
            'baseline_non_swapped_diffs': len(l70_diffs),
            'evictions': 0,
        },
        'gcell_grid': {k: v for k, v in ginfo.items() if k not in ('x_bounds', 'y_bounds')},
        'evictions': [],
        'pass2_converged': converged,
        'pass2_rounds': pass2_rounds,
        'grt_guided_splits': grt_guided_splits,
        'eco_journal': eco_journal,
        'mapping': mapping,
        'buffers': records,
        'swaps': swaps,
        'original_masters': original_masters,
        'before_partition': partition_digest(before),
        'after_contracted_partition': partition_digest(after_contracted),
        'final_raw_partition': raw_part,
        'source_hashes': {p: sha(p) for p in (request['state']['odb'], request['state']['sdc'])},
        'views': views,
        'complete': COMPLETE_MARKER,
    })
    write(output / 'views.json', views)


def post_std_pass2_worker(request: dict):
    """Run 1 GRT-guided Pass-2 round on data_long segments after ResizerTimingPostGRT (J4B-STD)."""
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    opts = dict(request['fix4_options'])
    enforce_prespec(
        opts, request['expected_pre_spec_sha256'], odb_path=request['state']['odb'],
        pre_spec_path=Path('/scratch_in/i3_pre_spec.json'),
        pre_spec_sha_path=Path('/scratch_in/i3_pre_spec.sha256'),
        env_key='I3_PRE_SPEC_SHA256',
        expected_odb_sha=request['expected_input_odb_sha256'],
    )
    ins_doc = read(request['base_insertion_path'])
    records = list(ins_doc['buffers'])
    eco_journal = list(ins_doc.get('eco_journal', []))

    tech, design = load_design(request['state'], request['config'], output, ('nom_tt_025C_1v80',))
    block, db = design.getBlock(), tech.getDB()
    macros = macro_boxes(block)
    ginfo = gcell_grid_info(block)
    site_idx = ParamHaloSiteIndex(block, opts['other_groups_halo_um'])
    net_by_norm = {norm(n.getName()): n for n in block.getNets()}

    pre_snapshot = {
        i.getName(): (
            i.getMaster().getName(),
            list(i.getLocation()),
            str(i.getOrient()),
            str(i.getPlacementStatus()),
        )
        for i in block.getInsts()
    }
    diodes_and_hold = [
        i.getName()
        for i in block.getInsts()
        if i.getName() not in ins_doc['original_masters']
        and i.getName() not in {r['instance'] for r in records}
        and (
            re.fullmatch(r'sky130_fd_sc_hd__diode_\d+', i.getMaster().getName())
            or i.getMaster().getName() == 'sky130_fd_sc_hd__dlygate4sd3_1'
            or re.fullmatch(r'sky130_fd_sc_hd__(?:buf|clkbuf)_\d+', i.getMaster().getName())
        )
    ]
    ignored_diodes = [
        n for n in diodes_and_hold
        if re.fullmatch(r'sky130_fd_sc_hd__diode_\d+', block.findInst(n).getMaster().getName())
    ]
    post_std_bufs = [n for n in diodes_and_hold if n not in set(ignored_diodes)]
    before_contracted = contracted(block, [r['instance'] for r in records] + post_std_bufs, ignored_diodes)

    dl_seg_nets = set()
    for m_row in ins_doc['mapping']:
        if m_row['group'] == 'data_long':
            dl_seg_nets.add(norm(m_row['branch']))
    for r in records:
        if r.get('root_group') == 'data_long':
            dl_seg_nets.add(norm(r['output_net']))

    pass2_rounds, extra_splits, converged, _ = _run_pass2_loop(
        design, block, db, request, opts, site_idx, macros, ginfo,
        net_by_norm, records, eco_journal, dl_seg_nets, output,
        gr=None, incr_open=False, start_round=1, stage_prefix='post_std_pass2',
    )
    if extra_splits and not converged:
        end_dir = output / 'post_std_pass2_final_check'
        end_dir.mkdir(parents=True, exist_ok=True)
        p_views = export_views(design, request['state'], end_dir)
        p_req = end_dir / 'probe_request.json'
        write(p_req, {
            'mode': 'pre_grt_probe',
            'phase': request['phase'],
            'state': p_views,
            'config': request['config'],
            'dl_seg_nets': sorted(dl_seg_nets),
            'output': str(end_dir),
        })
        p_res = subprocess.run(
            ['openroad', '-exit', '-no_splash', '-python', '/work/openlane/soc/t052fix4/insert_fix4_i4b.py'],
            env={**os.environ, 'T052_REQUEST': str(p_req), 'PYTHONDONTWRITEBYTECODE': '1'},
            cwd=end_dir,
            stdout=(end_dir / 'probe_stdout.log').open('w'),
            stderr=subprocess.STDOUT,
            check=False,
        )
        require(p_res.returncode == 0, f'post_std_pass2 final probe failed rc={p_res.returncode}')
        end_g = end_dir / 'fresh.guide'
        post_wls = grt_guide_wire_um(end_g, dl_seg_nets, dbu_per_um=float(site_idx.units))
        post_slews = read(end_dir / 'dl_slew_by_net.json')
        post_rec, converged = evaluate_post_final_check(
            dl_seg_nets, end_g, post_wls, post_slews,
            float(opts['data_long_target_um']), bool(opts['split_dl_slew_violators']), float(opts['dl_slew_threshold_ns']),
        )
        pass2_rounds.append(post_rec)
        for ext in ('*.odb', '*.def', '*.nl.v', '*.pnl.v', '*.sdc', '*.guide'):
            for pf in end_dir.glob(ext):
                pf.unlink()

    refresh_buffer_records(block, records)
    terms = terminal_index(block)
    for row in records:
        row['load_nets'] = {p: terms[p].getNet().getName() for p in row['loads']}
        clr = _raw_macro_clearance_um(row['site']['bbox'], site_idx.macro_raw_boxes, site_idx.units)
        row['raw_macro_clearance_um'] = round(clr, 3)

    for inst_name, st0 in pre_snapshot.items():
        inst_obj = block.findInst(inst_name)
        require(inst_obj is not None, f'post_std_pass2 missing existing inst {inst_name}')
        cur_st = (inst_obj.getMaster().getName(), list(inst_obj.getLocation()), str(inst_obj.getOrient()), str(inst_obj.getPlacementStatus()))
        require(cur_st == st0, f'post_std_pass2 mutated existing inst {inst_name}: {st0} -> {cur_st}')

    after_contracted = contracted(block, [r['instance'] for r in records] + post_std_bufs, ignored_diodes)
    require(after_contracted == before_contracted, 'post_std_pass2 contracted equivalence failed')

    cp_reply = tcl(design, 'check_placement -verbose', output)
    (output / 'check_placement.log').write_text(cp_reply + '\n', encoding='utf-8')
    views = export_views(design, request['state'], output)

    updated_ins = dict(ins_doc)
    updated_ins['variant_id'] = opts['variant_id']
    updated_ins['pre_spec_sha256'] = request['expected_pre_spec_sha256']
    updated_ins['fix4_options'] = opts
    updated_ins['buffers'] = records
    updated_ins['eco_journal'] = eco_journal
    updated_ins['post_std_pass2_rounds'] = pass2_rounds
    updated_ins['post_std_pass2_splits'] = extra_splits
    updated_ins['post_std_pass2_converged'] = converged
    updated_ins['views'] = views
    write(output / 'insertion.json', updated_ins)
    write(output / 'views.json', views)


def sta_incremental_worker(request: dict):
    """Replay eco_journal per stage using incremental GRT, verify DB identity, run STA."""
    from clock_clone_worker import EXTRA_DATA_SLEW_PINS, _measure_nets_ss
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    opts = dict(request['fix4_options'])
    pre_spec_path = Path(request.get('pre_spec_path', '/scratch_in/i3_pre_spec.json'))
    pre_spec_sha_path = Path(request.get('pre_spec_sha_path', '/scratch_in/i3_pre_spec.sha256'))
    env_key = request.get('pre_spec_env_key', 'I3_PRE_SPEC_SHA256')
    enforce_prespec(
        opts, request['expected_pre_spec_sha256'], odb_path=request['k1_state']['odb'],
        pre_spec_path=pre_spec_path, pre_spec_sha_path=pre_spec_sha_path, env_key=env_key,
    )

    corner = request['corner']
    ins_doc = read(request['insertion_path'])
    aud_doc = read(request['audit_path'])
    cfg = request['config']

    tech, design = load_design(request['k1_state'], cfg, output, [corner])
    init_dir = output / 'init_k1_grt'
    init_dir.mkdir(parents=True, exist_ok=True)
    configure_grt(tech, design, cfg, corner, init_dir)
    init_g = init_dir / 'fresh.guide'
    if init_g.is_file():
        init_g.unlink()

    block, db = design.getBlock(), tech.getDB()
    terms_idx = terminal_index(block)
    net_by_norm = {norm(n.getName()): n for n in block.getNets()}
    gr = design.getGlobalRouter()
    iters = str(cfg['GRT_OVERFLOW_ITERS'])

    by_stage = defaultdict(list)
    stage_order = []
    for ev in ins_doc['eco_journal']:
        st = ev['stage']
        if st not in by_stage:
            stage_order.append(st)
        by_stage[st].append(ev)

    for s_idx, st in enumerate(stage_order):
        tcl(design, 'global_route -start_incremental', output)
        for ev in by_stage[st]:
            if ev['op'] == 'swap':
                inst = block.findInst(ev['instance'])
                require(inst is not None, 'Replay missing swap inst: ' + ev['instance'])
                rep = db.findMaster(ev['after'])
                require(rep is not None, 'Replay missing swap master: ' + ev['after'])
                dnt = inst.isDoNotTouch()
                try:
                    inst.setDoNotTouch(False)
                    require(inst.swapMaster(rep), 'Replay swapMaster failed: ' + ev['instance'])
                    inst.setOrient(ev['site']['orient'])
                    inst.setLocation(ev['site']['x'], ev['site']['y'])
                    inst.setPlacementStatus('FIRM')
                finally:
                    inst.setDoNotTouch(dnt)
                for it in inst.getITerms():
                    if it.getNet() is not None and not it.getNet().isSpecial():
                        gr.addDirtyNet(it.getNet())
            elif ev['op'] == 'insert_buffer':
                net = net_by_norm[ev['input_net']]
                moved = [terms_idx[lp] for lp in ev['moved_loads']]
                inst, new_net = insert_buffer(db, block, net, moved, ev['master'], ev['site'], ev['serial'])
                require(inst.getName() == ev['instance'] and norm(new_net.getName()) == ev['output_net'], 'Replay buffer mismatch')
                for t in inst.getITerms():
                    terms_idx[norm(inst.getName() + '/' + t.getMTerm().getName())] = t
                net_by_norm[ev['output_net']] = new_net
                gr.addDirtyNet(net)
                gr.addDirtyNet(new_net)
            else:
                raise ValueError('Unknown eco_journal op: ' + str(ev.get('op')))

        is_last = (s_idx == len(stage_order) - 1)
        gpath = (output / 'fresh.guide') if is_last else (output / f'stage_{st}.guide')
        tcl(design, f'global_route -end_incremental -guide_file {quote(gpath)} -congestion_iterations {iters} -verbose', output)
        require(gpath.is_file() and gpath.stat().st_size > 0, 'Missing incremental guide for ' + st)
        if not is_last:
            gpath.unlink()

    require(partition_digest(signal_partition(block)) == ins_doc['final_raw_partition'], 'Replay raw partition mismatch!')
    replay_insts = {
        norm(i.getName()): [i.getMaster().getName(), list(i.getLocation()), str(i.getOrient()), str(i.getPlacementStatus())]
        for i in block.getInsts()
    }
    aud_insts = {norm(k): v for k, v in aud_doc['instances'].items()}
    require(replay_insts == aud_insts, 'Replay instances state mismatch vs audit worker.json!')

    run = lambda c: tcl(design, c, output)
    run('estimate_parasitics -global_routing')

    views = request['views']
    sources = {views[k]: sha(views[k]) for k in ('odb', 'def', 'nl', 'pnl', 'sdc')}
    for name in walk_paths(cfg):
        if re.search(r'\.(lib|lef|tlef)(\.gz)?$', name):
            sources[name] = sha(name)
    nom_tlefs = [v for k, v in cfg['TECH_LEFS'].items() if k.startswith('nom')]
    tlef_p = nom_tlefs[0][0] if isinstance(nom_tlefs[0], list) else nom_tlefs[0]
    sources[tlef_p] = sha(tlef_p)
    sources[str(output / 'fresh.guide')] = sha(output / 'fresh.guide')

    for delay, name in (('max', 'max'), ('min', 'min')):
        path = output / (name + '.rpt')
        run('report_checks -corner ' + corner + ' -path_delay ' + delay + ' -group_count 1000000000 -endpoint_count 1 '
            '-unique_paths_to_endpoint -fields {slew cap fanout} -format full_clock_expanded -digits 17 > ' + quote(path))
        with path.open('a', encoding='utf-8') as f:
            f.write(COMPLETE_MARKER + '\n')
    run('report_check_types -corner ' + corner + ' -max_slew -max_capacitance -violators -digits 17 -no_line_splits > ' + quote(output / 'checks.rpt'))
    with (output / 'checks.rpt').open('a', encoding='utf-8') as f:
        f.write(COMPLETE_MARKER + '\n')
    run('report_parasitic_annotation -report_unannotated > ' + quote(output / 'annotation.rpt'))
    annotation_context(design, output)
    run('check_setup -verbose > ' + quote(output / 'coverage.rpt'))
    with (output / 'coverage.rpt').open('a', encoding='utf-8') as f:
        f.write(COMPLETE_MARKER + '\n')

    sinks = sorted(
        norm(i.getName() + '/' + t.getMTerm().getName())
        for i in block.getInsts() for t in i.getITerms()
        if str(t.getIoType()) == 'INPUT' and t.getMTerm().getName() in ('CLK', 'clk0', 'clk1')
    )
    require(sinks, 'No clock sink universe')
    leaves = output / 'leaves.tsv'
    pins_tcl = ' '.join(quote(pin) for pin in sinks)
    command = '\n'.join([
        'set f [open ' + quote(leaves) + ' w]',
        r'puts $f [join {pin edge clock latency_ns} "\t"]',
        'foreach pin [list ' + pins_tcl + '] {',
        '  set p [get_pins -quiet $pin]',
        '  if {[llength $p] != 1} {error "Missing clock pin: $pin"}',
        '  set clocks [get_property $p clocks]',
        '  if {[llength $clocks] != 1} {error "Clock domain missing/ambiguous: $pin"}',
        '  set clk [lindex $clocks 0]',
        '  set waveform [$clk waveform]',
        '  if {[llength $waveform] != 2} {error "Clock waveform missing/ambiguous: $pin"}',
        '  foreach edge {rise fall} origin $waveform {',
        '    set values {}',
        '    foreach v [$p vertices] { if {$v != "NULL"} {',
        '      foreach a [$v arrivals_clk $edge $clk $edge] { lappend values [expr {($a-$origin)*1e9}] }',
        '    }}',
        '    if {[llength $values] != 2} {error "Analysis point count differs: $pin $edge"}',
        '    set latency [lindex [lsort -real $values] end]',
        '    if {abs($latency)>1000} {error "Unconstrained clock arrival: $pin $edge"}',
        r'    puts $f [join [list $pin $edge [get_full_name $clk] $latency] "\t"]',
        '  }',
        '}',
        'close $f',
    ])
    run(command)
    run('report_clock_latency -corner ' + corner + ' > ' + quote(output / 'clock-extrema.rpt'))

    if corner == 'nom_ss_100C_1v60':
        segment_observations(design, request, output)
        if request.get('clk_seg_dir'):
            clk_dir = Path(request['clk_seg_dir'])
            clk_dir.mkdir(parents=True, exist_ok=True)
            (clk_dir / 'fresh.guide').write_bytes((output / 'fresh.guide').read_bytes())
            clone_spec = read(opts['clock_clone_spec_path'])
            specs, seen = [], set()
            for pnet, rgroup in clone_spec['parent_nets']:
                key = (norm(pnet), rgroup)
                if key not in seen:
                    seen.add(key)
                    specs.append((norm(pnet), rgroup, 'parent'))
            for row in clone_spec['cells']:
                key = (norm(row['child_net']), row['root_group'])
                if key not in seen:
                    seen.add(key)
                    specs.append((norm(row['child_net']), row['root_group'], row['role']))
            guide_wl = grt_guide_wire_um(clk_dir / 'fresh.guide', {s[0] for s in specs}, dbu_per_um=float(block.getDbUnitsPerMicron()))
            segs, extra_slews = _measure_nets_ss(design, block, float(block.getDbUnitsPerMicron()), specs, guide_wl, EXTRA_DATA_SLEW_PINS, clk_dir)
            write(clk_dir / 'clock_segments.json', {
                'complete': COMPLETE_MARKER,
                'corner': corner,
                'remaining_clk_nets_gt600_count': sum(1 for s in segs if s['role'] != 'parent' and s['wire_um'] > 600.0),
                'remaining_clk_nets_gt600': [],
                'segments': [s for s in segs if s['role'] != 'parent'],
                'parent_segments': [s for s in segs if s['role'] == 'parent'],
                'extra_data_slews_ns': extra_slews,
            })

    for name, selector in sta_target_groups().items():
        for delay in ('min', 'max'):
            path = output / (name + '-' + delay + '.rpt')
            run('report_checks -corner ' + corner + ' ' + selector + ' -path_delay ' + delay + ' -group_count 1000000000 '
                '-unique_paths_to_endpoint -digits 17 > ' + quote(path))
            with path.open('a', encoding='utf-8') as f:
                f.write(COMPLETE_MARKER + '\n')

    sources = sta_worker_source_hashes(output, sources)
    write(output / 'worker.json', {
        'phase': request['phase'],
        'corner': corner,
        'parasitics': 'GRT_INCREMENTAL',
        'clock_sink_universe': sinks,
        'source_hashes': sources,
        'complete': COMPLETE_MARKER,
    })


def _macro_group_label(anchor: str) -> str:
    if re.match(r'^g_cpu_sram\.u_cpu_ram\.dout\[[0123]\]\[', anchor):
        return 'A_cpu_b0_3'
    if re.match(r'^g_cpu_sram\.u_cpu_ram\.dout\[[4567]\]\[', anchor):
        return 'B_cpu_b4_7'
    if re.match(r'^g_tensor_sram\.u_tensor_ram\.dout\[3\]\[', anchor):
        return 'C_tensor_b3'
    if re.match(r'^g_tensor_sram\.u_tensor_ram\.dout\[[4567]\]\[', anchor):
        return 'D_tensor_b4_7'
    return 'OTHER'


def classify_pin_access(info: dict, *, macro: bool) -> dict:
    """An empty macro API observation is unknown, not a physical access failure."""
    raw = dict(info)
    available = bool(info['mpin_ap_count'] or info['pref_ap_count'])
    result = dict(info)
    result['raw_api_observation'] = raw
    if macro and not available:
        for key in ('mpin_ap_count', 'mpin_valid_ap_count', 'pref_ap_count'):
            result[key] = None
        result.update(access_pass=None, status='CHƯA KIỂM',
                      reason='Macro pin-access API returned no access points')
    else:
        passed = info['mpin_valid_ap_count'] > 0 and info['pref_ap_count'] > 0
        result.update(access_pass=passed, status='PASS' if passed else 'FAIL')
    return result


def summarize_pin_access_report(report: dict) -> dict:
    """Normalize saved I3 API observations or a fresh report without running EDA."""
    # JSON round-trip avoids modifying the caller's saved observations.
    result = json.loads(json.dumps(report))
    failures = {'buffer': [], 'sram': []}
    unknown = []
    passes = {'buffer': 0, 'sram': 0}
    for row in result['rows']:
        for pin in ('A', 'X'):
            info = row['pins'][pin]
            info = classify_pin_access(info.get('raw_api_observation', info), macro=False)
            row['pins'][pin] = info
            if info['access_pass']:
                passes['buffer'] += 1
            else:
                failures['buffer'].append(row['buffer'] + '/' + pin)
        info = row['sram_driver_ap']
        info = classify_pin_access(info.get('raw_api_observation', info), macro=True)
        row['sram_driver_ap'] = info
        if info['access_pass'] is None:
            unknown.append(row['sram_driver_pin'])
        elif info['access_pass']:
            passes['sram'] += 1
        else:
            failures['sram'].append(row['sram_driver_pin'])
    for grp, summary in result.get('group_summary', {}).items():
        counts = [row['sram_driver_ap']['pref_ap_count'] for row in result['rows']
                  if row['group'] == grp and row['sram_driver_ap']['access_pass'] is not None]
        summary['sram_dout_pref_ap_min_max'] = [min(counts), max(counts)] if counts else None
    # Remove the old combined counter, which incorrectly counted unknown SRAM pins as failures.
    result.pop('zero_access_signal_pins_count', None)
    result.pop('zero_access_signal_pins', None)
    result.update(
        buffer_signal_pins_pass_count=passes['buffer'],
        buffer_signal_pins_fail_count=len(failures['buffer']),
        buffer_signal_pins_fail=failures['buffer'],
        buffer_signal_access_pass=not failures['buffer'],
        sram_driver_pins_pass_count=passes['sram'],
        sram_driver_pins_fail_count=len(failures['sram']),
        sram_driver_pins_fail=failures['sram'],
        sram_driver_pins_unchecked_count=len(unknown),
        sram_driver_pins_unchecked=unknown,
        sram_driver_access_pass=(False if failures['sram'] else None if unknown else True),
        sram_driver_access_status=('FAIL' if failures['sram'] else 'CHƯA KIỂM' if unknown else 'PASS'),
    )
    return result


def pin_access_check_worker(request: dict):
    """Run TritonRoute pin_access (no detailed_route) and inspect all 51 macro_output buf_2 & SRAM dout0 pins."""
    from openroad import Design, Tech
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    odb_path = Path(request['odb_path'])
    ins_doc = read(request['insertion_path'])
    manifest = read(report_path('manifest-324.json'))
    drv_by_anchor = {norm(r['net']): norm(r['driver']['pin']) for r in manifest['nets'] if r['group'] == 'macro_output'}
    anchor_by_branch = {norm(r['branch']): norm(r['anchor']) for r in ins_doc['mapping'] if r['group'] == 'macro_output'}

    tech = Tech()
    design = Design(tech)
    design.readDb(str(odb_path))
    tcl_cmd = 'pin_access -bottom_routing_layer met1 -top_routing_layer met5 -verbose 1'
    pa_reply = tcl(design, tcl_cmd, output)
    (output / 'pin_access_tcl.log').write_text(pa_reply + '\n', encoding='utf-8')

    block = design.getBlock()
    units = float(block.getDbUnitsPerMicron())
    inst_by_norm = {norm(i.getName()): i for i in block.getInsts()}
    macro_bufs = [b for b in ins_doc['buffers'] if b.get('root_group') == 'macro_output']
    require(len(macro_bufs) == 51, f'Expected 51 macro_output buffers, got {len(macro_bufs)}')

    def inspect_iterm(inst, iterm):
        pa_idx = inst.getPinAccessIdx()
        mpins = list(iterm.getMTerm().getMPins())
        mpin_aps = []
        if pa_idx >= 0:
            for mp in mpins:
                try:
                    pa_all = list(mp.getPinAccess())
                except TypeError:
                    pa_all = []
                if pa_idx < len(pa_all):
                    elem = pa_all[pa_idx]
                    if hasattr(elem, 'getAccessPoints'):
                        try:
                            mpin_aps.extend(list(elem.getAccessPoints()))
                        except TypeError:
                            pass
                    else:
                        try:
                            mpin_aps.extend(list(elem))
                        except TypeError:
                            if hasattr(elem, 'hasAccess'):
                                mpin_aps.append(elem)
        mpin_aps = [ap for ap in mpin_aps if hasattr(ap, 'hasAccess')]
        pref_aps = [ap for ap in iterm.getPrefAccessPoints() if hasattr(ap, 'hasAccess')]
        source_aps = mpin_aps if mpin_aps else pref_aps
        valid_aps = [ap for ap in source_aps if ap.hasAccess()]
        layers = sorted({ap.getLayer().getName() for ap in (valid_aps or source_aps)})
        sample_pts = [
            [round(ap.getPoint()[0] / units, 3), round(ap.getPoint()[1] / units, 3), ap.getLayer().getName(), bool(ap.hasAccess())]
            for ap in (pref_aps[:2] if pref_aps else source_aps[:2])
        ]
        return {
            'pin_access_idx': int(pa_idx),
            'ap_source': 'mpin' if mpin_aps else 'pref',
            'mpin_ap_count': len(mpin_aps),
            'mpin_valid_ap_count': len(valid_aps),
            'pref_ap_count': len(pref_aps),
            'layers': layers,
            'sample_aps': sample_pts,
        }

    rows = []
    by_group = defaultdict(list)
    for b in macro_bufs:
        b_name = norm(b['instance'])
        inst = block.findInst(b_name) or inst_by_norm.get(b_name)
        require(inst is not None, f'Missing macro_output buffer {b_name}')
        anchor = anchor_by_branch[norm(b['input_net'])]
        sram_drv_pin = drv_by_anchor[anchor]
        sram_inst_n, sram_port = sram_drv_pin.rsplit('/', 1)
        sram_inst = block.findInst(sram_inst_n) or inst_by_norm.get(sram_inst_n)
        require(sram_inst is not None, f'Missing SRAM macro {sram_inst_n}')
        sram_it = sram_inst.findITerm(sram_port) or next((t for t in sram_inst.getITerms() if norm(t.getMTerm().getName()) == sram_port), None)
        require(sram_it is not None, f'Missing SRAM pin {sram_drv_pin}')

        pin_info = {}
        for pname in ('A', 'X', 'VPWR', 'VGND'):
            it = inst.findITerm(pname)
            require(it is not None, f'Missing pin {pname} on {b_name}')
            pin_info[pname] = inspect_iterm(inst, it)

        sram_info = inspect_iterm(sram_inst, sram_it)

        grp = _macro_group_label(anchor)
        rec = {
            'anchor': anchor,
            'group': grp,
            'buffer': b_name,
            'master': inst.getMaster().getName(),
            'clearance_um': b.get('raw_macro_clearance_um'),
            'sram_driver_pin': sram_drv_pin,
            'sram_driver_ap': sram_info,
            'pins': pin_info,
        }
        rows.append(rec)
        by_group[grp].append(rec)

    group_summary = {}
    for grp, items in sorted(by_group.items()):
        group_summary[grp] = {
            'count': len(items),
            'min_clearance_um': min(x['clearance_um'] for x in items if x['clearance_um'] is not None),
            'a_pref_ap_min_max': [min(x['pins']['A']['pref_ap_count'] for x in items), max(x['pins']['A']['pref_ap_count'] for x in items)],
            'x_pref_ap_min_max': [min(x['pins']['X']['pref_ap_count'] for x in items), max(x['pins']['X']['pref_ap_count'] for x in items)],
            'a_valid_ap_min_max': [min(x['pins']['A']['mpin_valid_ap_count'] for x in items), max(x['pins']['A']['mpin_valid_ap_count'] for x in items)],
            'x_valid_ap_min_max': [min(x['pins']['X']['mpin_valid_ap_count'] for x in items), max(x['pins']['X']['mpin_valid_ap_count'] for x in items)],
            'sram_dout_pref_ap_min_max': [min(x['sram_driver_ap']['pref_ap_count'] for x in items), max(x['sram_driver_ap']['pref_ap_count'] for x in items)],
        }

    write(output / 'pin_access_report.json', summarize_pin_access_report({
        'complete': COMPLETE_MARKER,
        'label': request.get('label'),
        'odb_path': str(odb_path),
        'odb_sha256': sha(odb_path),
        'tcl_command': tcl_cmd,
        'macro_output_buffers_count': len(rows),
        'group_summary': group_summary,
        'rows': rows,
    }))


def validate_bypass_sandbox_log(log_path: Path) -> dict:
    """Require full commands and full error text; provenance still needs source evidence."""
    data = read(log_path)
    require(isinstance(data, list) and data, f'BypassSandbox log empty or not a list: {log_path}')
    errors = []
    for idx, entry in enumerate(data, 1):
        if not isinstance(entry, dict):
            errors.append(f'Entry {idx} not a dict')
            continue
        if entry.get('seq') != idx:
            errors.append(f'Entry {idx} seq mismatch')
        for key in ('phase', 'toolSummary', 'sandbox_false_attempted_utc', 'bypass_true_utc', 'command', 'sandbox_false_error'):
            val = entry.get(key)
            if not isinstance(val, str) or not val.strip():
                errors.append(f'Entry {idx} missing non-empty {key}')
        for key in ('command', 'sandbox_false_error'):
            val = entry.get(key, '')
            if isinstance(val, str) and re.search(r'\.{3}|…|<omitted>|<truncated>|\[truncated\]', val, re.I):
                errors.append(f'Entry {idx} abbreviated {key}; complete verbatim text required')
        error = entry.get('sandbox_false_error', '')
        # Accept the original tool message, not a paraphrase or just agy.*.old.
        if not isinstance(error, str) or not re.fullmatch(
            r'Command failed to run: fork/exec /[^\n]+/agy\.[^/\s*]+\.old: no such file or directory\.\s*', error
        ):
            errors.append(f'Entry {idx} requires complete verbatim sandbox error')
    require(not errors, '; '.join(errors))
    return {'entries': len(data), 'ok': True,
            'provenance_independently_verified': None}


def run_worker_selftests() -> dict:
    """Verify Fail-closed measurement checks, post_final_check slew check, pre-spec guard, and bypass log."""
    checks = []
    with tempfile.TemporaryDirectory(prefix='i3_worker_test_') as td:
        tdir = Path(td)
        g_ok = tdir / 'test.guide'
        g_ok.write_text('net1\n(\n0 0 10 10 met2\n)\n', encoding='utf-8')

        # 1. Missing guide_wl -> ValueError
        try:
            require_complete_dl_measurements({'net1', 'net2'}, g_ok, {'net1': 100.0}, {'net1': 0.2, 'net2': 0.2}, 'test')
            raise AssertionError('Expected missing net2 guide_wl to raise')
        except ValueError:
            checks.append('missing_guide_wl_raises')

        # 2. Missing dl_slew -> ValueError
        try:
            require_complete_dl_measurements({'net1', 'net2'}, g_ok, {'net1': 100.0, 'net2': 100.0}, {'net1': 0.2}, 'test')
            raise AssertionError('Expected missing net2 dl_slew to raise')
        except ValueError:
            checks.append('missing_dl_slew_raises')

        # 3. Zero/NaN dl_slew -> ValueError
        try:
            require_complete_dl_measurements({'net1'}, g_ok, {'net1': 100.0}, {'net1': 0.0}, 'test')
            raise AssertionError('Expected 0.0 dl_slew to raise')
        except ValueError:
            checks.append('zero_dl_slew_raises')

        # 4. post_final_check with wl <= 600 but slew = 0.61 > 0.60 -> converged=False
        rec, conv = evaluate_post_final_check({'net1'}, g_ok, {'net1': 450.0}, {'net1': 0.61}, 600.0, True, 0.60)
        require((not conv) and rec['slew_gt_thresh_count'] == 1 and rec['remaining_nets'] == ['net1'],
                f'Unexpected post_final_check result: {rec}, conv={conv}')
        checks.append('post_final_check_catches_slew_violation')

        # 5. Pre-spec guard rejects tampered pre-spec
        fake_odb = tdir / 'soc_top.odb'
        fake_odb.write_bytes(b'K1_MOCK')
        odb_sha = sha(fake_odb)
        v_spec = {'variant_id': 'J3-STD', 'data_long_target_um': 600.0}
        doc = {'k1_base': {'soc_top_odb_sha256': odb_sha, 'clock_clone_spec_sha256': '0' * 64}, 'variants': {'J3-STD': v_spec}}
        ps = tdir / 'i3_pre_spec.json'
        ps_sha = tdir / 'i3_pre_spec.sha256'
        ps.write_text(json.dumps(doc), encoding='utf-8')
        h = sha(ps)
        ps_sha.write_text(f'{h}  i3_pre_spec.json\n', encoding='utf-8')
        enforce_prespec(dict(v_spec), h, odb_path=fake_odb, pre_spec_path=ps, pre_spec_sha_path=ps_sha, env_sha=h)
        ps.write_text(json.dumps({**doc, 'tampered': True}), encoding='utf-8')
        try:
            enforce_prespec(dict(v_spec), h, odb_path=fake_odb, pre_spec_path=ps, pre_spec_sha_path=ps_sha, env_sha=h)
            raise AssertionError('Expected tampered pre-spec to raise')
        except ValueError:
            checks.append('tampered_prespec_rejected')

        # 6. BypassSandbox log validator rejects missing command
        bad_log = tdir / 'bad_bypass.json'
        bad_log.write_text(json.dumps([{
            'seq': 1, 'phase': 'p', 'toolSummary': 't', 'sandbox_false_attempted_utc': 'u1',
            'bypass_true_utc': 'u2', 'command': '', 'sandbox_false_error': 'fork/exec agy.1.old',
        }]), encoding='utf-8')
        try:
            validate_bypass_sandbox_log(bad_log)
            raise AssertionError('Expected empty command in bypass log to raise')
        except ValueError:
            checks.append('bypass_log_missing_command_rejected')

    with tempfile.TemporaryDirectory(prefix='i4_evidence_test_') as td:
        log = Path(td) / 'bypass.json'
        entry = {'seq': 1, 'phase': 'p', 'toolSummary': 't', 'sandbox_false_attempted_utc': 'u1',
                 'bypass_true_utc': 'u2', 'command': "python3 -c 'print(1)'",
                 'sandbox_false_error': 'Command failed to run: fork/exec /tmp/agy.123.old: no such file or directory.'}
        write(log, [entry])
        require(validate_bypass_sandbox_log(log)['ok'], 'Full evidence must pass structural check')
        checks.append('bypass_full_command_and_error_accepted')
        for key, bad in (('command', '...'), ('command', "python3 -c '...'"),
                         ('command', 'python3 -c "..."'), ('command', 'python3 …'),
                         ('sandbox_false_error', 'fork/exec agy.123.old'),
                         ('sandbox_false_error', 'Command failed to run: fork/exec /tmp/agy....old: no such file or directory.')):
            write(log, [{**entry, key: bad}])
            try:
                validate_bypass_sandbox_log(log)
            except ValueError:
                checks.append(f'bypass_abbreviated_{key}_{bad!r}_rejected')
            else:
                raise AssertionError(f'Accepted abbreviated {key}: {bad}')
    empty = {'mpin_ap_count': 0, 'mpin_valid_ap_count': 0, 'pref_ap_count': 0}
    good = {'mpin_ap_count': 0, 'mpin_valid_ap_count': 1, 'pref_ap_count': 1}
    for source, expected, label in ((empty, None, 'empty_macro_unknown'), (good, True, 'macro_valid_pass'),
                                     ({**good, 'mpin_valid_ap_count': 0}, False, 'macro_observed_invalid_fail')):
        require(classify_pin_access(source, macro=True)['access_pass'] is expected, label)
        checks.append(label)
    report = summarize_pin_access_report({'rows': [{'buffer': 'b', 'group': 'g',
        'pins': {'A': good, 'X': good}, 'sram_driver_pin': 's/dout0', 'sram_driver_ap': empty}]})
    require(report['buffer_signal_pins_pass_count'] == 2 and report['sram_driver_access_pass'] is None
            and report['sram_driver_pins_fail_count'] == 0 and report['sram_driver_pins_pass_count'] == 0
            and report['sram_driver_pins_unchecked_count'] == 1, 'Separate buffer/SRAM status regression')
    checks.append('report_separates_buffer_pass_from_sram_unknown')

    return {'passed': len(checks), 'checks': checks}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test', action='store_true')
    args, _ = p.parse_known_args()
    if args.self_test:
        print(json.dumps(run_worker_selftests(), indent=2))
        return
    req = read(os.environ['T052_REQUEST'])
    mode = req.get('mode')
    if mode == 'insert':
        mutate_i4(req)
    elif mode == 'pre_grt_probe':
        pre_grt_probe_strict(req)
    elif mode == 'sta_incremental':
        sta_incremental_worker(req)
    elif mode == 'post_std_pass2':
        post_std_pass2_worker(req)
    elif mode == 'pin_access_check':
        pin_access_check_worker(req)
    else:
        raise ValueError(f'Unsupported insert_fix4_i4 mode: {mode!r}')


if __name__ == '__main__':
    main()
