#!/usr/bin/env python3
"""Experimental fix4-I2 worker: K1 clock-preserved base + 18.5um macro_output halo + iterative Pass-2 + optional J3 incremental GRT.

Reads /scratch_in/i2_pre_spec.json, verifies exact SHA-256 against expected_pre_spec_sha256 & I2_PRE_SPEC_SHA256,
and refuses execution if any runtime parameter deviates from the frozen pre-spec.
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

import measure_t052 as m  # noqa: E402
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
    MAX_GROUP_DETOUR_UM,
    MAX_SPAN_UM,
    MAX_SPLIT_DEPTH,
    PREFIX,
    _append_buffer_record,
    _term_anchor_point,
    bbox,
    choose_waypoint_target,
    contracted,
    export_views,
    insert_buffer,
    load_design,
    macro_boxes,
    map_by_functional_sinks,
    mst_detour_dbu,
    overlap,
    partition_digest,
    point,
    quote,
    refresh_buffer_records,
    report_path,
    signal_partition,
    site_center,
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
    StaticSiteIndex,
    _clear_halos_2d_b,
    _estimate_wire_configurable,
    _flipped_rail_orient,
    _guide_midpoint_for_net,
    _pin_local_center,
    _split_upstream_fast,
    _swap_resize_inst,
    _transform_pin,
    gcell_grid_info,
    gcell_idx,
)
from insert_fix4_h import _eval_macro_halo_candidate  # noqa: E402


def enforce_i2_prespec(
    opts: dict,
    expected_sha: str,
    odb_path: str | Path | None = None,
    pre_spec_path: Path = Path('/scratch_in/i2_pre_spec.json'),
    pre_spec_sha_path: Path = Path('/scratch_in/i2_pre_spec.sha256'),
    env_sha: str | None = None,
) -> dict:
    """Read frozen pre-spec, verify exact SHA-256 chain, and reject any parameter deviation."""
    require(pre_spec_path.is_file(), f'Missing frozen pre-spec: {pre_spec_path}')
    require(pre_spec_sha_path.is_file(), f'Missing frozen pre-spec sha file: {pre_spec_sha_path}')
    sha_file_hex = pre_spec_sha_path.read_text(encoding='utf-8').split()[0]
    actual_sha = sha(pre_spec_path)
    if env_sha is None:
        env_sha = os.environ.get('I2_PRE_SPEC_SHA256', '')
    require(bool(expected_sha), 'expected_pre_spec_sha256 must be non-empty')
    require(bool(env_sha), 'I2_PRE_SPEC_SHA256 env var must be non-empty')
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
        exp_odb_sha = pre_spec['k1_base']['soc_top_odb_sha256']
        require(odb_sha == exp_odb_sha, f'Input ODB SHA-256 mismatch: {odb_sha} != {exp_odb_sha}')
    clone_spec_p = Path(opts['clock_clone_spec_path'])
    if clone_spec_p.is_file():
        exp_cs_sha = pre_spec['k1_base']['clock_clone_spec_sha256']
        require(sha(clone_spec_p) == exp_cs_sha, 'clock_clone_spec.json SHA-256 mismatch')
    return pre_spec


def run_prespec_guard_self_test() -> dict:
    """Verify enforce_i2_prespec accepts exact frozen spec and rejects hash or parameter tampering."""
    import hashlib
    results = []
    with tempfile.TemporaryDirectory(prefix='i2_guard_test_') as td:
        tdir = Path(td)
        fake_odb = tdir / 'soc_top.odb'
        fake_odb.write_bytes(b'K1_MOCK_ODB_BYTES')
        odb_sha = hashlib.sha256(fake_odb.read_bytes()).hexdigest()
        fake_cs = tdir / 'clock_clone_spec.json'
        fake_cs.write_text('{"cells": []}\n', encoding='utf-8')
        cs_sha = hashlib.sha256(fake_cs.read_bytes()).hexdigest()

        v_spec = {
            'variant_id': 'J1',
            'macro_halo_um': 18.5,
            'other_groups_halo_um': 20.0,
            'data_long_target_um': 600.0,
            'max_pass2_rounds': 3,
            'clock_clone_spec_path': str(fake_cs),
        }
        doc = {
            'k1_base': {'soc_top_odb_sha256': odb_sha, 'clock_clone_spec_sha256': cs_sha},
            'variants': {'J1': v_spec},
        }
        p_spec = tdir / 'i2_pre_spec.json'
        p_sha = tdir / 'i2_pre_spec.sha256'
        p_spec.write_text(json.dumps(doc), encoding='utf-8')
        h = hashlib.sha256(p_spec.read_bytes()).hexdigest()
        p_sha.write_text(f'{h}  i2_pre_spec.json\n', encoding='utf-8')

        # 1. Valid spec passes
        enforce_i2_prespec(dict(v_spec), h, odb_path=fake_odb, pre_spec_path=p_spec, pre_spec_sha_path=p_sha, env_sha=h)
        results.append('valid_spec_passes')

        # 2. Tampered halo parameter fails
        try:
            bad_opts = {**v_spec, 'macro_halo_um': 19.0}
            enforce_i2_prespec(bad_opts, h, odb_path=fake_odb, pre_spec_path=p_spec, pre_spec_sha_path=p_sha, env_sha=h)
            raise AssertionError('Expected parameter mismatch to raise')
        except ValueError:
            results.append('tampered_halo_rejected')

        # 3. Tampered data_long_target fails
        try:
            bad_opts2 = {**v_spec, 'data_long_target_um': 590.0}
            enforce_i2_prespec(bad_opts2, h, odb_path=fake_odb, pre_spec_path=p_spec, pre_spec_sha_path=p_sha, env_sha=h)
            raise AssertionError('Expected target mismatch to raise')
        except ValueError:
            results.append('tampered_target_rejected')

        # 4. Tampered pre-spec content vs expected hash fails
        p_spec.write_text(json.dumps({**doc, 'note': 'tampered'}), encoding='utf-8')
        try:
            enforce_i2_prespec(dict(v_spec), h, odb_path=fake_odb, pre_spec_path=p_spec, pre_spec_sha_path=p_sha, env_sha=h)
            raise AssertionError('Expected hash mismatch to raise')
        except ValueError:
            results.append('tampered_prespec_hash_rejected')

        # 5. Tampered ODB hash fails (with valid spec hash restored)
        p_spec.write_text(json.dumps(doc), encoding='utf-8')
        fake_odb.write_bytes(b'OTHER_ODB_BYTES')
        try:
            enforce_i2_prespec(dict(v_spec), h, odb_path=fake_odb, pre_spec_path=p_spec, pre_spec_sha_path=p_sha, env_sha=h)
            raise AssertionError('Expected ODB hash mismatch to raise')
        except ValueError:
            results.append('tampered_odb_hash_rejected')

    return {'passed': len(results), 'checks': results}


class ParamHaloSiteIndex(StaticSiteIndex):
    """StaticSiteIndex with configurable baseline halo (from pre-spec) and separate macro_output halo access."""

    def __init__(self, block, other_halo_um: float):
        self.other_halo_um = float(other_halo_um)
        self.macro_raw_boxes = []
        self.blockage_boxes = []
        # Skip StaticSiteIndex.__init__ hardcoded 20um static_boxes so static_boxes obey other_halo_um
        self.block = block
        self.units = block.getDbUnitsPerMicron()
        self.other_halo_dbu = int(round(self.other_halo_um * self.units))
        self.grid = 10 * self.units
        self.bins = defaultdict(set)
        self.inst_boxes = {}
        self.static_boxes = []
        self.inst_objs = {}
        self.rows = []
        self._build_with_halo()

    def _build_with_halo(self):
        h = self.other_halo_dbu
        for inst in self.block.getInsts():
            name = inst.getName()
            self.inst_objs[name] = inst
            if str(inst.getPlacementStatus()) in ('NONE', 'UNPLACED'):
                continue
            bx = bbox(inst.getBBox())
            self.inst_boxes[name] = bx
            for k in self._keys(bx):
                self.bins[k].add(('I', name))
            if inst.getMaster().isBlock():
                self.macro_raw_boxes.append((name, bx))
                a, b, c, d = bx
                hbox = [a - h, b - h, c + h, d + h]
                idx = len(self.static_boxes)
                self.static_boxes.append(hbox)
                for k in self._keys(hbox):
                    self.bins[k].add(('S', idx))
        for bkg in self.block.getBlockages():
            bx = bbox(bkg.getBBox())
            self.blockage_boxes.append(bx)
            idx = len(self.static_boxes)
            self.static_boxes.append(bx)
            for k in self._keys(bx):
                self.bins[k].add(('S', idx))
        for row in self.block.getRows():
            orient = str(row.getOrient())
            require(orient in ('R0', 'MX', 'MY', 'R180'), 'Unsupported row orientation: ' + orient)
            self.rows.append({
                'name': row.getName(),
                'rb': bbox(row.getBBox()),
                'origin': list(row.getOrigin()),
                'pitch': row.getSpacing(),
                'orient': orient,
                'height': row.getSite().getHeight(),
            })

    def inst_or_blockage_hit(self, box) -> bool:
        for bb in self.blockage_boxes:
            if overlap(box, bb):
                return True
        for k in self._keys(box):
            for kind, tag in self.bins.get(k, ()):
                if kind == 'I' and overlap(box, self.inst_boxes[tag]):
                    return True
        return False


def _raw_macro_clearance_um(box, raw_macros, units: int) -> float:
    bx0, by0, bx1, by1 = box
    best = None
    for _mname, (mx0, my0, mx1, my1) in raw_macros:
        if overlap(box, [mx0, my0, mx1, my1]):
            return -1.0
        dx = max(mx0 - bx1, 0, bx0 - mx1)
        dy = max(my0 - by1, 0, by0 - my1)
        clr = max(dx, dy)
        best = clr if best is None else min(best, clr)
    return (best / units) if best is not None else 0.0


def _select_macro_site_prespec(site_idx: ParamHaloSiteIndex, master, pin_pt, ginfo, macro_halo_um: float, allow_dpl_evict: bool):
    """Place macro_output buf_2 obeying pre-spec macro_halo_um (no DPL eviction when allow_dpl_evict is False)."""
    require(not allow_dpl_evict, 'DPL eviction is disallowed in I2')
    units = site_idx.units
    h_macro = int(round(float(macro_halo_um) * units))
    h_other = site_idx.other_halo_dbu
    width, height = master.getWidth(), master.getHeight()
    lx, ly = _pin_local_center(master, 'A')
    px, py = float(pin_pt[0]), float(pin_pt[1])
    pgx, pgy = gcell_idx(px, py, ginfo)
    radius = 45 * units

    best = None
    for r in site_idx.rows:
        if r['height'] != height or abs(r['origin'][1] - py) > radius:
            continue
        rb = r['rb']
        origin = r['origin']
        pitch = r['pitch']
        lo, hi = max(rb[0], px - radius), min(rb[2] - width, px + radius)
        first = math.ceil((lo - origin[0]) / pitch)
        last = math.floor((hi - origin[0]) / pitch)
        orients = (r['orient'], _flipped_rail_orient(r['orient']))
        for k in range(first, last + 1):
            x, y = origin[0] + k * pitch, origin[1]
            if y < rb[1] or y + height > rb[3]:
                continue
            box = [x, y, x + width, y + height]
            if site_idx.inst_or_blockage_hit(box):
                continue
            blocked = False
            min_clr_dbu = None
            max_enc_other_dbu = 0
            bx0, by0, bx1, by1 = box
            for _mname, (mx0, my0, mx1, my1) in site_idx.macro_raw_boxes:
                if overlap(box, [mx0 - h_macro, my0 - h_macro, mx1 + h_macro, my1 + h_macro]):
                    blocked = True
                    break
                dx = max(mx0 - bx1, 0, bx0 - mx1)
                dy = max(my0 - by1, 0, by0 - my1)
                clr = max(dx, dy)
                min_clr_dbu = clr if min_clr_dbu is None else min(min_clr_dbu, clr)
                if clr < h_other:
                    max_enc_other_dbu = max(max_enc_other_dbu, h_other - clr)
            if blocked:
                continue
            if abs(float(macro_halo_um) - 18.5) < 1e-9:
                h1_res = _eval_macro_halo_candidate(box, site_idx.macro_raw_boxes, units, 'H1')
                require(h1_res is not None, 'Parity mismatch with H1 halo evaluator')
            cx, cy = x + width / 2.0, y + height / 2.0
            center_dist = abs(cx - px) + abs(cy - py)
            if center_dist > 35.0 * units:
                continue
            for o_idx, orient in enumerate(orients):
                ax, ay = _transform_pin(x, y, width, height, orient, lx, ly)
                agx, agy = gcell_idx(ax, ay, ginfo)
                dg = abs(agx - pgx) + abs(agy - pgy)
                a_dist = abs(ax - px) + abs(ay - py)
                tier = 0 if (dg <= 3 and center_dist <= 25.0 * units) else (1 if dg <= 3 else 2)
                score = (tier, dg, center_dist, a_dist, o_idx, y, x)
                site = {
                    'x': x, 'y': y, 'orient': orient, 'row': r['name'], 'bbox': box,
                    'dg_pin_a': dg, 'pin_a_xy': [ax, ay], 'pin_a_gcell': [agx, agy],
                    'center_um': center_dist / units, 'a_dist_um': a_dist / units,
                    'x_shift_um': abs(cx - px) / units,
                    'macro_clearance_um': (min_clr_dbu / units) if min_clr_dbu is not None else 0.0,
                    'encroach_20um_um': max_enc_other_dbu / units,
                    'row_orient': r['orient'],
                }
                if best is None or score < best[0]:
                    best = (score, site)
    require(best is not None, f'No legal macro_output site near ({px/units:.2f}, {py/units:.2f}) at halo={macro_halo_um}')
    return best[1]


def _parse_guide_rects_for_targets(guide_path: Path, target_set: set[str]) -> dict[str, list]:
    rects_by_net = {}
    if not target_set or not guide_path.is_file():
        return rects_by_net
    cur, in_blk, rects = None, False, []
    with guide_path.open('r', encoding='utf-8') as fh:
        for line in fh:
            s = line.strip()
            if not s:
                continue
            if not in_blk:
                if s == '(':
                    in_blk = True
                    rects = []
                else:
                    cur = norm(s)
            elif s == ')':
                if cur in target_set:
                    rects_by_net[cur] = rects
                in_blk = False
                cur = None
            elif cur in target_set:
                ps = s.split()
                if len(ps) == 5:
                    rects.append((int(ps[0]), int(ps[1]), int(ps[2]), int(ps[3]), ps[4]))
    return rects_by_net


def _query_dl_slews_in_design(design, block, corner: str, dl_seg_nets: set[str], scratch_out: Path) -> dict[str, float]:
    index = {norm(n.getName()): n for n in block.getNets()}
    dl_slews = {}
    for nn in sorted(dl_seg_nets):
        net = index.get(nn)
        if net is None:
            continue
        loads = [
            norm(t.getInst().getName() + '/' + t.getMTerm().getName())
            for t in net.getITerms()
            if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')
        ]
        if not loads:
            continue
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
        if vals:
            dl_slews[nn] = max(vals)
    return dl_slews


def _record_and_insert_buffer(
    db, block, net, loads, master_name: str, site: dict, records: list,
    site_idx: ParamHaloSiteIndex, net_by_norm: dict, eco_journal: list, stage: str, gr=None,
):
    serial = len(records) + 1
    moved_pins = [norm(t.getInst().getName() + '/' + t.getMTerm().getName()) for t in loads]
    orig_net_norm = norm(net.getName())
    inst, new_net = insert_buffer(db, block, net, loads, master_name, site, serial)
    new_net_norm = norm(new_net.getName())
    net_by_norm[new_net_norm] = new_net
    site_idx.update_inst(inst.getName(), site['bbox'])
    _append_buffer_record(records, inst, master_name, site, net, new_net, loads)
    if gr is not None:
        gr.addDirtyNet(net)
        gr.addDirtyNet(new_net)
    eco_journal.append({
        'op': 'insert_buffer',
        'stage': stage,
        'serial': serial,
        'instance': inst.getName(),
        'master': master_name,
        'input_net': orig_net_norm,
        'output_net': new_net_norm,
        'site': site,
        'moved_loads': moved_pins,
    })
    return inst, new_net


def _split_upstream_i2(
    db, block, net, load_term, master_name: str, records: list, macros,
    site_idx: ParamHaloSiteIndex, net_by_norm: dict, eco_journal: list, stage: str,
    depth: int, det_limit: float, halo_margin: int, gr=None,
):
    require(depth <= MAX_SPLIT_DEPTH and len(records) < 5000, 'Fail-closed: upstream split bound on ' + norm(net.getName()))
    drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
    require(len(drivers) == 1 and not list(net.getBTerms()), 'Invalid upstream segment root')
    units = site_idx.units
    source_pt = _term_anchor_point(drivers[0])
    dst_pt = _term_anchor_point(load_term)
    old_wire, _ = _estimate_wire_configurable(source_pt, [dst_pt], macros, units, halo_margin=halo_margin)
    target = choose_waypoint_target(source_pt, [dst_pt], macros, units)
    master = db.findMaster(master_name)
    site = site_idx.select_site_exact(master, target)
    c_pt = site_center(site)
    up_wire, up_span = _estimate_wire_configurable(source_pt, [c_pt], macros, units, halo_margin=halo_margin)
    dn_wire, dn_span = _estimate_wire_configurable(c_pt, [dst_pt], macros, units, halo_margin=halo_margin)
    require(max(up_wire, dn_wire) < old_wire * 0.95, 'Fail-closed: upstream split made no progress on ' + norm(net.getName()))
    inst, new_net = _record_and_insert_buffer(
        db, block, net, [load_term], master_name, site, records, site_idx, net_by_norm, eco_journal, stage, gr=gr,
    )
    if up_wire > det_limit or up_span > MAX_SPAN_UM:
        _split_upstream_i2(
            db, block, net, inst.findITerm('A'), master_name, records, macros,
            site_idx, net_by_norm, eco_journal, stage, depth + 1, det_limit, halo_margin, gr=gr,
        )
    if dn_wire > det_limit or dn_span > MAX_SPAN_UM:
        _split_upstream_i2(
            db, block, new_net, load_term, master_name, records, macros,
            site_idx, net_by_norm, eco_journal, stage, depth + 1, det_limit, halo_margin, gr=gr,
        )


def _split_tree_i2(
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

    groups = [loads]
    if not single and not macro:
        while any(
            len(g) > 12 or (len(g) > 1 and mst_detour_dbu([_term_anchor_point(t) for t in g], macros) / units > MAX_GROUP_DETOUR_UM)
            for g in groups
        ):
            refined = []
            for g in groups:
                if len(g) <= 12 and not (len(g) > 1 and mst_detour_dbu([_term_anchor_point(t) for t in g], macros) / units > MAX_GROUP_DETOUR_UM):
                    refined.append(g)
                    continue
                pts = [_term_anchor_point(t) for t in g]
                axis = max(range(2), key=lambda a: max(p[a] for p in pts) - min(p[a] for p in pts))
                ordered = sorted(g, key=lambda t: (_term_anchor_point(t)[axis], norm(t.getInst().getName() + '/' + t.getMTerm().getName())))
                refined.extend([ordered[:len(g) // 2], ordered[len(g) // 2:]])
            groups = refined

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
                _split_tree_i2(
                    db, block, new_net, master_name, records, macros, site_idx,
                    net_by_norm, eco_journal, stage, opts, ginfo,
                    single=False, macro=False, floor_wire_um=0.0, depth=depth + 1, gr=gr,
                )

    if not single and not macro:
        rem = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
        if len(rem) > 1:
            rem_wire, rem_span = _estimate_wire_configurable(source, [_term_anchor_point(t) for t in rem], macros, units, halo_margin=0)
            if len(rem) > 12 or rem_wire > rem_limit or rem_span > MAX_SPAN_UM:
                _split_tree_i2(
                    db, block, net, master_name, records, macros, site_idx,
                    net_by_norm, eco_journal, stage, opts, ginfo,
                    single=False, macro=False, floor_wire_um=0.0, depth=depth + 1, gr=gr,
                )


def _apply_eco_swap(db, block, site_idx, inst, config, swaps_out, eco_journal, stage: str, gr=None):
    sw_len_before = len(swaps_out)
    rep_name = _swap_resize_inst(db, block, site_idx, inst, config, swaps_out, direction='up')
    sw = swaps_out[-1]
    require(len(swaps_out) == sw_len_before + 1, 'Expected swap record')
    if gr is not None:
        for it in inst.getITerms():
            if it.getNet() is not None and not it.getNet().isSpecial():
                gr.addDirtyNet(it.getNet())
    eco_journal.append({
        'op': 'swap',
        'stage': stage,
        'instance': sw['instance'],
        'before': sw['before'],
        'after': rep_name,
        'site': sw['site'],
    })


def mutate_i2(request: dict):
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    opts = dict(request['fix4_options'])
    pre_spec = enforce_i2_prespec(opts, request['expected_pre_spec_sha256'], odb_path=request['state']['odb'])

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

    # Verify all 11 K1 clock cells before insertion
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

    # For J3 incremental GRT, route K1 baseline ONCE on nom_ss_100C_1v60 and start incremental transaction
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

        _split_tree_i2(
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

    # Iterative Pass-2 on data_long segments
    require(opts['data_long_mode'] == 'grt_guided_iterative', 'Unsupported data_long_mode')
    target_um = float(opts['data_long_target_um'])
    slew_thresh = float(opts['dl_slew_threshold_ns'])
    max_rounds = int(opts['max_pass2_rounds'])
    max_per_seg = int(opts['max_buffers_per_segment_per_round'])
    require(max_per_seg == 1, 'Expected max_buffers_per_segment_per_round == 1')
    span_split_um = float(opts['load_span_split_um'])
    split_slew_viol = bool(opts['split_dl_slew_violators'])

    dl_seg_nets = set()
    for m_row in mapping:
        if m_row['group'] == 'data_long':
            dl_seg_nets.add(norm(m_row['branch']))
    for r in records:
        if r.get('root_group') == 'data_long':
            dl_seg_nets.add(norm(r['output_net']))

    core_box = bbox(block.getCoreArea())
    pass2_rounds = []
    grt_guided_splits = []
    converged = False
    iters = str(request['config']['GRT_OVERFLOW_ITERS'])

    for r_idx in range(1, max_rounds + 1):
        r_dir = output / f'pass2_round_{r_idx}'
        r_dir.mkdir(parents=True, exist_ok=True)
        stage = f'pass2_r{r_idx}'
        if preserve_mode == 'openroad_incremental_grt':
            r_guide = r_dir / 'round.guide'
            require(incr_open, 'Expected incremental GRT open')
            tcl(design, f'global_route -end_incremental -guide_file {quote(r_guide)} -congestion_iterations {iters} -verbose', r_dir)
            tcl(design, 'estimate_parasitics -global_routing', r_dir)
            incr_open = False
            guide_wls = grt_guide_wire_um(r_guide, dl_seg_nets, dbu_per_um=float(site_idx.units))
            dl_slews = _query_dl_slews_in_design(design, block, 'nom_ss_100C_1v60', dl_seg_nets, r_dir)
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
                ['openroad', '-exit', '-no_splash', '-python', '/work/openlane/soc/t052fix4/insert_fix4.py'],
                env={**os.environ, 'T052_REQUEST': str(r_req_path), 'PYTHONDONTWRITEBYTECODE': '1'},
                cwd=r_dir,
                stdout=(r_dir / 'probe_stdout.log').open('w'),
                stderr=subprocess.STDOUT,
                check=False,
            )
            require(probe_res.returncode == 0, f'Pass-2 round {r_idx} pre_grt_probe failed rc={probe_res.returncode}')
            r_guide = r_dir / 'fresh.guide'
            guide_wls = grt_guide_wire_um(r_guide, dl_seg_nets, dbu_per_um=float(site_idx.units))
            dl_slews = read(r_dir / 'dl_slew_by_net.json') if (r_dir / 'dl_slew_by_net.json').is_file() else {}
            for ext in ('*.odb', '*.def', '*.nl.v', '*.pnl.v', '*.sdc'):
                for pf in r_dir.glob(ext):
                    pf.unlink()

        wl_viols = [nn for nn in sorted(dl_seg_nets) if guide_wls.get(nn, 0.0) > target_um]
        slew_viols = [nn for nn in sorted(dl_seg_nets) if split_slew_viol and float(dl_slews.get(nn, 0.0)) > slew_thresh]
        target_nets = sorted(set(wl_viols) | set(slew_viols))
        rects_by_net = _parse_guide_rects_for_targets(r_guide, set(target_nets)) if target_nets else {}
        if r_guide.is_file():
            r_guide.unlink()

        max_dl_wl = max((guide_wls.get(nn, 0.0) for nn in dl_seg_nets), default=0.0)
        max_dl_slew = max((float(v) for v in dl_slews.values()), default=0.0)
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
            if net is None:
                continue
            drvs = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
            lds = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
            flds = [t for t in lds if '__diode_' not in t.getInst().getMaster().getName()]
            diodes = [t for t in lds if '__diode_' in t.getInst().getMaster().getName()]
            if not drvs or not flds:
                continue
            src_pt = _term_anchor_point(drvs[0])
            dst_pts = [_term_anchor_point(t) for t in flds]
            span_um = ((max(p[0] for p in dst_pts) - min(p[0] for p in dst_pts)) + (max(p[1] for p in dst_pts) - min(p[1] for p in dst_pts))) / site_idx.units if len(dst_pts) > 1 else 0.0
            is_slew_only = (nn in slew_set and guide_wls.get(nn, 0.0) <= target_um)
            buf_master = PREFIX + ('buf_4' if is_slew_only else 'clkbuf_8')

            if (not is_slew_only) and len(flds) >= 2 and span_um > span_split_um:
                # Split far half onto new branch while leaving closer pins on net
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
            records[-1]['grt_guided_from_wl_um'] = guide_wls.get(nn, 0.0)
            records[-1]['grt_guided_reason'] = split_kind
            dl_seg_nets.add(norm(new_net.getName()))
            srec = {
                'round': r_idx,
                'net': nn,
                'reason': split_kind,
                'pre_wl_um': round(guide_wls.get(nn, 0.0), 3),
                'pre_slew_ns': round(float(dl_slews[nn]), 6) if nn in dl_slews else None,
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
            if end_g.is_file():
                end_g.unlink()
            post_viols = sorted(nn for nn in dl_seg_nets if post_wls.get(nn, 0.0) > target_um)
            pass2_rounds.append({
                'round': 'post_final_check',
                'checked_segments': len(dl_seg_nets),
                'wl_gt_target_count': len(post_viols),
                'max_wl_um': round(max(post_wls.values(), default=0.0), 3),
                'remaining_nets': post_viols,
            })
            converged = (len(post_viols) == 0)
            incr_open = False
        # Clear DB route guides before exporting ODB so exported ODB matches clean pre-route format
        for n in block.getNets():
            n.clearGuides()

    refresh_buffer_records(block, records)
    inserted = [r['instance'] for r in records]
    terms = terminal_index(block)
    for row in records:
        row['load_nets'] = {p: terms[p].getNet().getName() for p in row['loads']}

    # Verify strict macro halo invariants across ALL inserted buffers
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
    require(after_contracted == before, 'Contracted netlist is not equivalent after I2 mutation')

    cp_reply = tcl(design, 'check_placement -verbose', output)
    (output / 'check_placement.log').write_text(cp_reply + '\n', encoding='utf-8')
    for r in records:
        inst = block.findInst(r['instance'])
        require(
            inst is not None and list(inst.getLocation()) == [r['site']['x'], r['site']['y']] and str(inst.getOrient()) == r['site']['orient'],
            'Inserted FIRM buffer moved: ' + r['instance'],
        )

    # Full L70 internal check across ALL K1 instances + 11 clone cells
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


def sta_incremental_worker(request: dict):
    """For J3: initialize GRT on K1 at corner, replay eco_journal per stage using incremental GRT, verify DB identity, run STA."""
    from clock_clone_worker import EXTRA_DATA_SLEW_PINS, _measure_nets_ss
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    opts = dict(request['fix4_options'])
    enforce_i2_prespec(opts, request['expected_pre_spec_sha256'], odb_path=request['k1_state']['odb'])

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

    # Replay eco_journal stage by stage (matching exact Pass-1 -> Pass-2 rounds used by J3 insertion)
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
                # Register new buffer terminals in terms_idx in case downstream ops touch anything, and net_by_norm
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

    # Verify OpenDB state after replay matches exported views/audit 100% identically!
    require(partition_digest(signal_partition(block)) == ins_doc['final_raw_partition'], 'Replay raw partition mismatch!')
    replay_insts = {
        norm(i.getName()): [i.getMaster().getName(), list(i.getLocation()), str(i.getOrient()), str(i.getPlacementStatus())]
        for i in block.getInsts()
    }
    aud_insts = {norm(k): v for k, v in aud_doc['instances'].items()}
    require(replay_insts == aud_insts, 'Replay instances state mismatch vs audit worker.json!')

    run = lambda c: tcl(design, c, output)
    run('estimate_parasitics -global_routing')

    # Point source_hashes to the exported /out/40-soc-insertchannelwaypoints/ views just like dryrun_t052.sta_worker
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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test-prespec-guard', action='store_true')
    args, _ = p.parse_known_args()
    if args.self_test_prespec_guard:
        print(json.dumps(run_prespec_guard_self_test(), indent=2))
        return
    req = read(os.environ['T052_REQUEST'])
    mode = req.get('mode')
    if mode == 'insert':
        mutate_i2(req)
    elif mode == 'sta_incremental':
        sta_incremental_worker(req)
    else:
        raise ValueError(f'Unsupported insert_fix4_i2 mode: {mode!r}')


if __name__ == '__main__':
    main()
