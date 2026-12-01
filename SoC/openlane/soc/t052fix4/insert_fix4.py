#!/usr/bin/env python3
"""Experimental fix4 copy of insert_t052.py (does NOT alter hash-pinned insert_t052.py).

Supports baseline parity mode plus configurable experiments for:
  1. macro_output GCell-aligned buf_2 placement (N/FN/FS/S + halo-pocket DPL eviction),
  2. _22312_ / _05257_ upstream slew mitigation (noswap / small / upstream upsize or buffer),
  3. data_long segment length target (640 / 600 um, max +1 buffer per baseline segment).

Importing this module performs no EDA or filesystem work.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import defaultdict
import heapq
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys

_THIS_DIR = str(Path(__file__).resolve().parent)
_SOC_DIR = str(Path(__file__).resolve().parents[1])
if _SOC_DIR not in sys.path:
    sys.path.insert(0, _SOC_DIR)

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
    MAX_DETOUR_WIRE_UM,
    MAX_GROUP_DETOUR_UM,
    MAX_SPAN_UM,
    MAX_SPLIT_DEPTH,
    PREFIX,
    _append_buffer_record,
    _term_anchor_point,
    bbox,
    choose_waypoint_target,
    contracted,
    detour_path_dbu,
    estimate_wire_um,
    export_views,
    insert_buffer,
    is_allowed_post_repair_buffer,
    liberty_function,
    load_design,
    macro_boxes,
    map_by_functional_sinks,
    mst_detour_dbu,
    overlap,
    partition_digest,
    path_midpoint,
    point,
    quote,
    refresh_buffer_records,
    report_path,
    same_net,
    signal_partition,
    site_center,
    tcl,
    terminal_index,
)
from dryrun_t052 import configure_grt, spawn_worker  # noqa: E402


class StaticSiteIndex:
    """Fast spatial bin index reproducing insert_t052.select_site, plus optional orientations/eviction."""

    def __init__(self, block):
        self.block = block
        self.units = block.getDbUnitsPerMicron()
        self.grid = 10 * self.units
        self.bins = defaultdict(set)
        self.inst_boxes = {}
        self.static_boxes = []
        self.inst_objs = {}
        self.rows = []
        self._build()

    def _keys(self, box):
        g = self.grid
        return [
            (x, y)
            for x in range(box[0] // g, (box[2] - 1) // g + 1)
            for y in range(box[1] // g, (box[3] - 1) // g + 1)
        ]

    def _build(self):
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
                a, b, c, d = bx
                hbox = [a - 20 * self.units, b - 20 * self.units, c + 20 * self.units, d + 20 * self.units]
                idx = len(self.static_boxes)
                self.static_boxes.append(hbox)
                for k in self._keys(hbox):
                    self.bins[k].add(('S', idx))
        for bkg in self.block.getBlockages():
            bx = bbox(bkg.getBBox())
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

    def update_inst(self, inst_name: str, new_box):
        old = self.inst_boxes.get(inst_name)
        if old is not None:
            for k in self._keys(old):
                self.bins[k].discard(('I', inst_name))
        nb = list(new_box)
        self.inst_boxes[inst_name] = nb
        for k in self._keys(nb):
            self.bins[k].add(('I', inst_name))

    def blockers(self, box, exclude_name=None):
        """Return (static_blocked_bool, set_of_overlapping_inst_names)."""
        hit_insts = set()
        for k in self._keys(box):
            for kind, tag in self.bins.get(k, ()):
                if kind == 'S':
                    if overlap(box, self.static_boxes[tag]):
                        return True, hit_insts
                elif tag != exclude_name:
                    if overlap(box, self.inst_boxes[tag]):
                        hit_insts.add(tag)
        return False, hit_insts

    def select_site_exact(self, master, anchor, exclude_name=None, radius_um=80):
        """Reproduce insert_t052.select_site bit-for-bit."""
        width, height = master.getWidth(), master.getHeight()
        ax, ay = anchor
        radius = radius_um * self.units
        candidates = []
        for r in self.rows:
            if r['height'] != height or abs(r['origin'][1] - ay) > radius:
                continue
            rb = r['rb']
            origin = r['origin']
            pitch = r['pitch']
            lo, hi = max(rb[0], ax - radius), min(rb[2] - width, ax + radius)
            first = math.ceil((lo - origin[0]) / pitch)
            last = math.floor((hi - origin[0]) / pitch)
            for k in range(first, last + 1):
                x, y = origin[0] + k * pitch, origin[1]
                if y < rb[1] or y + height > rb[3]:
                    continue
                candidates.append((abs(x + width / 2 - ax) + abs(y + height / 2 - ay), y, x, r['orient'], r['name']))
        for _, y, x, orient, rname in sorted(candidates):
            box = [x, y, x + width, y + height]
            static_hit, inst_hits = self.blockers(box, exclude_name=exclude_name)
            if not static_hit and not inst_hits:
                return {'x': x, 'y': y, 'orient': orient, 'row': rname, 'bbox': box}
        raise ValueError(f'No legal site for {master.getName()} near {anchor} (r={radius_um})')


def gcell_grid_info(block):
    """Extract real X/Y GCell boundary arrays and step sizes from OpenDB."""
    grid = block.getGCellGrid()
    xs = list(grid.getGridX())
    ys = list(grid.getGridY())
    x_steps = [xs[i + 1] - xs[i] for i in range(len(xs) - 1)]
    y_steps = [ys[i + 1] - ys[i] for i in range(len(ys) - 1)]
    return {
        'x_origin': xs[0],
        'y_origin': ys[0],
        'x_end': xs[-1],
        'y_end': ys[-1],
        'x_step_mode': max(set(x_steps), key=x_steps.count),
        'y_step_mode': max(set(y_steps), key=y_steps.count),
        'x_bounds': xs,
        'y_bounds': ys,
    }


def gcell_idx(x, y, ginfo):
    xs, ys = ginfo['x_bounds'], ginfo['y_bounds']
    gx = max(0, min(len(xs) - 2, bisect_right(xs, int(round(x))) - 1))
    gy = max(0, min(len(ys) - 2, bisect_right(ys, int(round(y))) - 1))
    return gx, gy


def _pin_local_center(master, pin_name='A'):
    mterm = master.findMTerm(pin_name)
    require(mterm is not None, f'Missing MTerm {pin_name} on {master.getName()}')
    xs, ys = [], []
    for mp in mterm.getMPins():
        for g in mp.getGeometry():
            xs.extend([g.xMin(), g.xMax()])
            ys.extend([g.yMin(), g.yMax()])
    require(xs and ys, f'No pin geometry on {master.getName()}/{pin_name}')
    return (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0


def _transform_pin(x, y, width, height, orient, lx, ly):
    if orient == 'R0':
        return x + lx, y + ly
    if orient == 'MY':
        return x + (width - lx), y + ly
    if orient == 'MX':
        return x + lx, y + (height - ly)
    if orient == 'R180':
        return x + (width - lx), y + (height - ly)
    raise ValueError('Unsupported orient: ' + orient)


def _flipped_rail_orient(row_orient):
    """Flip horizontally (N<->FN, FS<->S) while keeping horizontal power rails aligned."""
    if row_orient == 'R0':
        return 'MY'
    if row_orient == 'MY':
        return 'R0'
    if row_orient == 'MX':
        return 'R180'
    if row_orient == 'R180':
        return 'MX'
    raise ValueError('Unsupported row_orient: ' + row_orient)


def select_macro_gcell_site(site_idx: StaticSiteIndex, block, master, pin_pt, ginfo, allow_evict: bool, protected_insts: set[str]):
    """Find best halo-free site for buf_2 minimizing GCell distance to macro pin (trying N/FN/FS/S along halo)."""
    units = site_idx.units
    width, height = master.getWidth(), master.getHeight()
    lx, ly = _pin_local_center(master, 'A')
    px, py = float(pin_pt[0]), float(pin_pt[1])
    pgx, pgy = gcell_idx(px, py, ginfo)
    radius = 45 * units

    # Inspect candidates along all nearby rows, scoring both row_orient and horizontally flipped orient.
    best_free = None
    best_evict = None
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
            static_hit, inst_hits = site_idx.blockers(box)
            if static_hit:
                continue
            cx, cy = x + width / 2.0, y + height / 2.0
            center_dist = abs(cx - px) + abs(cy - py)
            if center_dist > 35.0 * units:
                continue
            movable_hits = []
            blocked_hard = False
            if inst_hits:
                if not allow_evict:
                    blocked_hard = True
                else:
                    for hn in inst_hits:
                        if hn in protected_insts or hn.startswith('T052_'):
                            blocked_hard = True
                            break
                        hi_inst = site_idx.inst_objs.get(hn)
                        if hi_inst is None:
                            blocked_hard = True
                            break
                        ps = str(hi_inst.getPlacementStatus())
                        hm = hi_inst.getMaster().getName()
                        if (
                            ps != 'PLACED'
                            or hi_inst.getMaster().isBlock()
                            or hi_inst.isDoNotTouch()
                            or '__clk' in hm
                            or '__tap' in hm
                            or '__decap' in hm
                            or '__fill' in hm
                            or '__diode_' in hm
                        ):
                            blocked_hard = True
                            break
                        movable_hits.append(hn)
            if blocked_hard:
                continue

            for o_idx, orient in enumerate(orients):
                ax, ay = _transform_pin(x, y, width, height, orient, lx, ly)
                agx, agy = gcell_idx(ax, ay, ginfo)
                dg = abs(agx - pgx) + abs(agy - pgy)
                a_dist = abs(ax - px) + abs(ay - py)
                cand_score = (0 if dg <= 3 else 1, dg, a_dist, center_dist, o_idx, y, x)
                site = {
                    'x': x, 'y': y, 'orient': orient, 'row': r['name'], 'bbox': box,
                    'dg_pin_a': dg, 'pin_a_xy': [ax, ay], 'pin_a_gcell': [agx, agy],
                    'center_um': center_dist / units, 'a_dist_um': a_dist / units,
                }
                if not inst_hits:
                    if best_free is None or cand_score < best_free[0]:
                        best_free = (cand_score, site, [])
                elif allow_evict:
                    ev_score = (cand_score[0], cand_score[1], len(movable_hits), cand_score[2], cand_score[3], o_idx, y, x)
                    if best_evict is None or ev_score < best_evict[0]:
                        best_evict = (ev_score, site, sorted(movable_hits))

    if best_free is not None and (best_free[1]['dg_pin_a'] <= 3 or not allow_evict or best_evict is None or best_evict[1]['dg_pin_a'] > 3):
        return best_free[1], []
    if allow_evict and best_evict is not None:
        return best_evict[1], best_evict[2]
    # Fallback to unconstrained free site if nothing within 25 um was open
    fallback = site_idx.select_site_exact(master, pin_pt)
    ax, ay = _transform_pin(fallback['x'], fallback['y'], width, height, fallback['orient'], lx, ly)
    agx, agy = gcell_idx(ax, ay, ginfo)
    fallback.update({
        'dg_pin_a': abs(agx - pgx) + abs(agy - pgy),
        'pin_a_xy': [ax, ay],
        'pin_a_gcell': [agx, agy],
        'center_um': (abs(fallback['x'] + width / 2.0 - px) + abs(fallback['y'] + height / 2.0 - py)) / units,
        'a_dist_um': (abs(ax - px) + abs(ay - py)) / units,
    })
    return fallback, []


def _relocate_evicted(site_idx: StaticSiteIndex, inst_names: list[str], reserved_box):
    """Move displaced non-protected PLACED stdcells to nearest legal sites outside macro halos & reserved_box."""
    temp_idx = '__TEMP_RESERVED__'
    site_idx.inst_boxes[temp_idx] = list(reserved_box)
    for k in site_idx._keys(reserved_box):
        site_idx.bins[k].add(('I', temp_idx))
    moved = []
    try:
        for hn in inst_names:
            hi = site_idx.inst_objs[hn]
            old_loc = list(hi.getLocation())
            site = site_idx.select_site_exact(hi.getMaster(), old_loc, exclude_name=hn, radius_um=80)
            hi.setOrient(site['orient'])
            hi.setLocation(site['x'], site['y'])
            hi.setPlacementStatus('PLACED')
            site_idx.update_inst(hn, site['bbox'])
            moved.append({'instance': hn, 'from': old_loc, 'to': [site['x'], site['y']]})
    finally:
        for k in site_idx._keys(reserved_box):
            site_idx.bins[k].discard(('I', temp_idx))
        site_idx.inst_boxes.pop(temp_idx, None)
    return moved


def _estimate_wire_configurable(source_pt, load_pts, macros, units, floor_wire_um=0.0, halo_margin=0):
    span_um = max((abs(p[0] - source_pt[0]) + abs(p[1] - source_pt[1])) / units for p in load_pts)
    all_pts = [source_pt] + list(load_pts)
    hpwl_um = ((max(p[0] for p in all_pts) - min(p[0] for p in all_pts)) +
               (max(p[1] for p in all_pts) - min(p[1] for p in all_pts))) / units
    pair_um = max(detour_path_dbu(source_pt, p, macros, margin=halo_margin)[0] / units for p in load_pts)
    # Use margin=0 MST inside cluster or margin=halo_margin conservatively
    mst_um = 0.0
    if len(all_pts) > 1:
        in_tree = {0}
        total = 0.0
        while len(in_tree) < len(all_pts):
            bd, bj = min(
                (detour_path_dbu(all_pts[i], all_pts[j], macros, margin=halo_margin)[0], j)
                for i in in_tree for j in range(len(all_pts)) if j not in in_tree
            )
            total += bd
            in_tree.add(bj)
        mst_um = total / units
    return max(span_um, hpwl_um, pair_um, mst_um, float(floor_wire_um)), span_um


def _split_tree_fast(db, block, net, master_name, records, macros, site_idx: StaticSiteIndex,
                     single=False, macro=False, floor_wire_um=0.0, depth=0,
                     macro_mode='baseline', ginfo=None, protected_insts=frozenset(),
                     evictions=None, data_long_target_um=None, data_long_halo_margin=0):
    """Fast split_tree matching insert_t052 exact rules by default, with optional fix4 controls."""
    require(depth <= MAX_SPLIT_DEPTH and len(records) < 5000, 'Fail-closed: split_tree bound on ' + norm(net.getName()))
    loads = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
    drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
    require(len(drivers) == 1 and loads and not list(net.getBTerms()), 'Invalid mutation root')
    source = _term_anchor_point(drivers[0])
    master = db.findMaster(master_name)
    require(master is not None, 'Master missing: ' + master_name)
    units = site_idx.units

    det_limit = float(data_long_target_um) if (data_long_target_um is not None and not single and not macro) else MAX_DETOUR_WIRE_UM
    rem_limit = float(data_long_target_um) if (data_long_target_um is not None and not single and not macro) else MAX_SPAN_UM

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
                points = [_term_anchor_point(t) for t in g]
                axis = max(range(2), key=lambda a: max(p[a] for p in points) - min(p[a] for p in points))
                ordered = sorted(g, key=lambda t: (_term_anchor_point(t)[axis], norm(t.getInst().getName() + '/' + t.getMTerm().getName())))
                refined.extend([ordered[:len(g) // 2], ordered[len(g) // 2:]])
            groups = refined

    for group in groups:
        points = [_term_anchor_point(t) for t in group]
        pre_wire, _ = _estimate_wire_configurable(
            source, points, macros, units,
            floor_wire_um=floor_wire_um if len(groups) == 1 else 0.0,
            halo_margin=data_long_halo_margin if (not single and not macro) else 0,
        )
        if macro and macro_mode in ('gcell_free', 'gcell_dpl'):
            site_full, hit_movables = select_macro_gcell_site(
                site_idx, block, master, source, ginfo,
                allow_evict=(macro_mode == 'gcell_dpl'),
                protected_insts=protected_insts,
            )
            site = {k: site_full[k] for k in ('x', 'y', 'orient', 'row', 'bbox')}
            if hit_movables:
                mv = _relocate_evicted(site_idx, hit_movables, site['bbox'])
                if evictions is not None:
                    evictions.extend(mv)
        else:
            target = list(source) if macro else choose_waypoint_target(source, points, macros, units)
            site = site_idx.select_site_exact(master, target)
            site_full = None
        c_pt = site_center(site)
        inst, new_net = insert_buffer(db, block, net, group, master_name, site, len(records) + 1)
        site_idx.update_inst(inst.getName(), site['bbox'])
        _append_buffer_record(records, inst, master_name, site, net, new_net, group)
        if site_full is not None:
            records[-1]['macro_gcell_meta'] = {
                k: site_full[k] for k in ('dg_pin_a', 'pin_a_xy', 'pin_a_gcell', 'center_um', 'a_dist_um')
            }

        if not single and not macro:
            up_wire, up_span = _estimate_wire_configurable(source, [c_pt], macros, units, halo_margin=data_long_halo_margin)
            if up_wire > det_limit or up_span > MAX_SPAN_UM:
                _split_upstream_fast(db, block, net, inst.findITerm('A'), master_name, records, macros, site_idx,
                                     depth + 1, det_limit, data_long_halo_margin)
            dn_wire, dn_span = _estimate_wire_configurable(c_pt, points, macros, units, halo_margin=data_long_halo_margin)
            if dn_wire > det_limit or dn_span > MAX_SPAN_UM:
                if len(group) == 1:
                    require(dn_wire < pre_wire * 0.95, 'Fail-closed: downstream split made no progress on ' + norm(new_net.getName()))
                _split_tree_fast(
                    db, block, new_net, master_name, records, macros, site_idx,
                    single=False, macro=False, floor_wire_um=0.0, depth=depth + 1,
                    data_long_target_um=data_long_target_um, data_long_halo_margin=data_long_halo_margin,
                )

    if not single and not macro:
        rem = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
        if len(rem) > 1:
            rem_wire, rem_span = _estimate_wire_configurable(source, [_term_anchor_point(t) for t in rem], macros, units, halo_margin=data_long_halo_margin)
            if len(rem) > 12 or rem_wire > rem_limit or rem_span > MAX_SPAN_UM:
                _split_tree_fast(
                    db, block, net, master_name, records, macros, site_idx,
                    single=False, macro=False, floor_wire_um=0.0, depth=depth + 1,
                    data_long_target_um=data_long_target_um, data_long_halo_margin=data_long_halo_margin,
                )


def _split_upstream_fast(db, block, net, load_term, master_name, records, macros, site_idx: StaticSiteIndex,
                         depth, det_limit, halo_margin):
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
    inst, new_net = insert_buffer(db, block, net, [load_term], master_name, site, len(records) + 1)
    site_idx.update_inst(inst.getName(), site['bbox'])
    _append_buffer_record(records, inst, master_name, site, net, new_net, [load_term])
    if up_wire > det_limit or up_span > MAX_SPAN_UM:
        _split_upstream_fast(db, block, net, inst.findITerm('A'), master_name, records, macros, site_idx, depth + 1, det_limit, halo_margin)
    if dn_wire > det_limit or dn_span > MAX_SPAN_UM:
        _split_upstream_fast(db, block, new_net, load_term, master_name, records, macros, site_idx, depth + 1, det_limit, halo_margin)


def _clear_halos_2d_b(pt, macros, core_box, units):
    """Push waypoint outside every macro 20um halo using shortest X or Y move inside core."""
    res = [float(pt[0]), float(pt[1])]
    margin = 20 * units + 3 * units
    cx0, cy0, cx1, cy1 = core_box
    for _ in range(max(1, len(macros))):
        moved = False
        for a, b, c, d in macros:
            if a - 20 * units <= res[0] <= c + 20 * units and b - 20 * units <= res[1] <= d + 20 * units:
                cands = []
                for nx in (a - margin, c + margin):
                    if cx0 <= nx <= cx1:
                        cands.append((abs(nx - res[0]), [nx, res[1]]))
                for ny in (b - margin, d + margin):
                    if cy0 <= ny <= cy1:
                        cands.append((abs(ny - res[1]), [res[0], ny]))
                res = min(cands, key=lambda z: (z[0], z[1][0], z[1][1]))[1]
                moved = True
                break
        if not moved:
            break
    return res


def _guide_midpoint_for_net(rects_list, src_pt, dst_pt, macros, core_box, units):
    """Find 50% arclength point along GRT guide graph from src_pt to dst_pt, pushed clear of 20um halos."""
    boxes = sorted({(x0, y0, x1, y1) for x0, y0, x1, y1, _l in (rects_list or ()) if x1 > x0 and y1 > y0})
    if len(boxes) >= 2:
        centers = [[(a + c) / 2.0, (b + d) / 2.0] for a, b, c, d in boxes]
        adj = defaultdict(list)
        for i in range(len(boxes)):
            ax0, ay0, ax1, ay1 = boxes[i]
            cx0, cy0 = centers[i]
            for j in range(i + 1, len(boxes)):
                bx0, by0, bx1, by1 = boxes[j]
                tx = min(ax1, bx1) > max(ax0, bx0) and max(ay0, by0) <= min(ay1, by1)
                ty = min(ay1, by1) > max(ay0, by0) and max(ax0, bx0) <= min(ax1, bx1)
                if tx or ty:
                    w = abs(centers[j][0] - cx0) + abs(centers[j][1] - cy0)
                    adj[i].append((j, w))
                    adj[j].append((i, w))
        s_idx = min(range(len(boxes)), key=lambda i: abs(centers[i][0] - src_pt[0]) + abs(centers[i][1] - src_pt[1]))
        t_idx = min(range(len(boxes)), key=lambda i: abs(centers[i][0] - dst_pt[0]) + abs(centers[i][1] - dst_pt[1]))
        dist = {s_idx: 0.0}
        prev = {}
        pq = [(0.0, s_idx)]
        while pq:
            d, u = heapq.heappop(pq)
            if u == t_idx:
                pts = []
                cur = u
                while cur in prev:
                    pts.append(centers[cur])
                    cur = prev[cur]
                pts.append(centers[s_idx])
                pts.reverse()
                full = [list(src_pt)] + pts + [list(dst_pt)]
                mid = path_midpoint(full)
                return _clear_halos_2d_b(mid, macros, core_box, units)
            if d > dist.get(u, 1e30):
                continue
            for v, w in adj.get(u, ()):
                nd = d + w
                if nd < dist.get(v, 1e30):
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(pq, (nd, v))
    return choose_waypoint_target(src_pt, [dst_pt], macros, units)


def _swap_resize_inst(db, block, site_idx: StaticSiteIndex, inst, config, swaps_out, direction='up'):
    old_m = inst.getMaster().getName()
    fam, st = old_m.rsplit('_', 1)
    if direction == 'down':
        choices = [db.findMaster(f'{fam}_{n}') for n in reversed([n for n in (1, 2, 3, 4, 6, 8, 12, 16) if n < int(st)])]
    else:
        choices = [db.findMaster(f'{fam}_{n}') for n in (2, 3, 4, 6, 8, 12, 16) if n > int(st)]
    choices = [m for m in choices if m is not None]
    require(choices, f'No {"smaller" if direction == "down" else "larger"} legal drive for {inst.getName()} ({old_m})')
    rep = choices[0]
    pins = {t.getMTerm().getName(): (t.getNet().getName() if t.getNet() is not None else None) for t in inst.getITerms()}
    require({t.getName() for t in rep.getMTerms()} == set(pins), 'Upsize pin map differs: ' + inst.getName())
    proofs = []
    for _pat, paths in config['LIB'].items():
        for lp in paths:
            ofn, nfn = liberty_function(lp, old_m), liberty_function(lp, rep.getName())
            require(ofn == nfn, 'Whitelist Boolean function changed on ' + inst.getName())
            proofs.append({'source': lp, 'sha256': sha(lp), 'before': ofn, 'after': nfn})
    require(proofs, 'No Liberty proof for ' + inst.getName())
    site = site_idx.select_site_exact(rep, list(inst.getLocation()), exclude_name=inst.getName())
    dnt = inst.isDoNotTouch()
    try:
        inst.setDoNotTouch(False)
        require(inst.swapMaster(rep), 'swapMaster rejected on ' + inst.getName())
        inst.setOrient(site['orient'])
        inst.setLocation(site['x'], site['y'])
        inst.setPlacementStatus('FIRM')
        site_idx.update_inst(inst.getName(), site['bbox'])
    finally:
        inst.setDoNotTouch(dnt)
    require(
        all((inst.findITerm(p).getNet().getName() if inst.findITerm(p).getNet() is not None else None) == n for p, n in pins.items()),
        'Upsize connectivity changed on ' + inst.getName(),
    )
    swaps_out.append({
        'instance': inst.getName(),
        'before': old_m,
        'after': rep.getName(),
        'family': fam,
        'function_proofs': proofs,
        'site': site,
    })
    return rep.getName()


def mutate_fix4(request):
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    opts = request.get('fix4_options', {})
    macro_mode = opts.get('macro_mode', 'baseline')  # baseline | gcell_free | gcell_dpl
    fix_22312 = opts.get('fix_22312', 'swap_default')  # swap_default | noswap_buf4 | noswap_noop | noswap_buf2 | swap_upsize_upstream | swap_buf_upstream
    dl_target = opts.get('data_long_target_um')  # None | 640.0 | 600.0
    dl_mode = opts.get('data_long_mode', 'baseline')  # baseline | analytical | grt_guided_1perseg
    exclude_clock_roots = bool(opts.get('exclude_clock_roots', False))
    clone_spec_path = opts.get('clock_clone_spec_path')

    tech, design = load_design(request['state'], request['config'], output)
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
    plan = request['phase_plan']
    excluded_clock_roots = sorted(r['net'] for r in manifest['nets'] if r['group'] == 'clock') if exclude_clock_roots else []
    clock_clone_insts = set()
    if clone_spec_path:
        clone_spec = read(clone_spec_path)
        for cell_rec in clone_spec['cells']:
            cname = cell_rec['instance']
            clock_clone_insts.add(cname)
            inst_obj = block.findInst(cname)
            require(inst_obj is not None, 'Missing K1 clock cell in ODB: ' + cname)
            require(inst_obj.getMaster().getName() == cell_rec['master'], 'K1 master mismatch: ' + cname)
            loc_exp = cell_rec['location']
            require(list(inst_obj.getLocation()) == [loc_exp['x'], loc_exp['y']], 'K1 location mismatch: ' + cname)
            require(str(inst_obj.getOrient()) == loc_exp['orient'], 'K1 orient mismatch: ' + cname)
            require(bbox(inst_obj.getBBox()) == loc_exp['bbox'], 'K1 bbox mismatch: ' + cname)
            require(str(inst_obj.getPlacementStatus()) == loc_exp['placement_status'], 'K1 status mismatch: ' + cname)
            in_n = inst_obj.findITerm('A').getNet()
            out_n = inst_obj.findITerm('X').getNet()
            require(in_n is not None and norm(in_n.getName()) == norm(cell_rec['parent_net']), 'K1 parent_net mismatch: ' + cname)
            require(out_n is not None and norm(out_n.getName()) == norm(cell_rec['child_net']), 'K1 child_net mismatch: ' + cname)
            live_loads = sorted(
                norm(t.getInst().getName() + '/' + t.getMTerm().getName())
                for t in out_n.getITerms()
                if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')
            )
            require(live_loads == sorted(norm(x) for x in cell_rec['loads']), 'K1 loads mismatch: ' + cname)
    if exclude_clock_roots:
        manifest_for_map = {**manifest, 'nets': [r for r in manifest['nets'] if r['group'] != 'clock']}
        require(len(manifest_for_map['nets']) == 320, f'Expected 320 non-clock roots, got {len(manifest_for_map["nets"])}')
        require(set(plan['roots']) == {r['net'] for r in manifest_for_map['nets']},
                'G40 phase_plan roots must match the 320 non-clock roots when exclude_clock_roots=True')
    else:
        manifest_for_map = manifest
    mapping = map_by_functional_sinks(block, manifest_for_map)
    macros = macro_boxes(block)
    ginfo = gcell_grid_info(block)
    site_idx = StaticSiteIndex(block)

    # Protect whitelist logic, delay_preserved, manifest functional leaves, and K1 clock cells from eviction/move
    protected_insts = {w['pin'].rsplit('/', 1)[0] for w in whitelist['logic'] + whitelist['delay_preserved']}
    for row in manifest['nets']:
        protected_insts.add(row['driver']['pin'].rsplit('/', 1)[0])
        for lp in row['functional_leaves']:
            protected_insts.add(lp.rsplit('/', 1)[0])
    protected_insts.update(clock_clone_insts)

    # Track discrete drive choices for xnor2 in DB (verification for Problem 2b)
    xnor2_avail = [m_name for m_name in ('sky130_fd_sc_hd__xnor2_1', 'sky130_fd_sc_hd__xnor2_2', 'sky130_fd_sc_hd__xnor2_3', 'sky130_fd_sc_hd__xnor2_4', 'sky130_fd_sc_hd__xnor2_8') if db.findMaster(m_name) is not None]

    # Pre-split _22312_ upstream net _05257_ BEFORE G40 loop if swap_buf_upstream is enabled
    terms = terminal_index(block)
    swaps = []
    records = []
    evictions = []

    if plan['insertion']:
        index = {norm(n.getName()): n for n in block.getNets()}
        anchors = {r['anchor']: r for r in mapping}
        for name in sorted(plan['roots']):
            row = anchors[name]
            net = index[row['branch']]
            master = plan.get('buffer_master', PREFIX + ('buf_2' if row['group'] == 'macro_output' else 'buf_4' if row['group'] == 'data_short' else 'clkbuf_8'))
            if row['group'] == 'data_short' and request['phase'] == 'G40':
                m_row = manifest_by_net[name]
                driver = m_row['driver']
                instname = driver['pin'].rsplit('/', 1)[0]
                if driver in whitelist['logic']:
                    if instname == '_22312_' and fix_22312 in ('noswap_buf4', 'noswap_noop', 'noswap_buf2'):
                        if fix_22312 == 'noswap_noop':
                            continue
                        master = PREFIX + ('buf_2' if fix_22312 == 'noswap_buf2' else 'buf_4')
                        _split_tree_fast(
                            db, block, net, master, records, macros, site_idx,
                            single=False, macro=False, floor_wire_um=m_row['wire_um'], depth=0,
                        )
                        continue
                    inst = terms[driver['pin']].getInst()
                    if instname == '_22312_' and fix_22312 == 'swap_smaller':
                        _swap_resize_inst(db, block, site_idx, inst, request['config'], swaps, direction='down')
                        continue
                    _swap_resize_inst(db, block, site_idx, inst, request['config'], swaps, direction='up')
                    if instname == '_22312_' and fix_22312 in ('swap_upsize_upstream', 'swap_buf_upstream'):
                        b_net = inst.findITerm('B').getNet()
                        require(b_net is not None, 'Disconnected _22312_/B')
                        if fix_22312 == 'swap_upsize_upstream':
                            b_drvs = [t for t in b_net.getITerms() if str(t.getIoType()) == 'OUTPUT']
                            require(len(b_drvs) == 1, 'Expected single driver on _05257_')
                            _swap_resize_inst(db, block, site_idx, b_drvs[0].getInst(), request['config'], swaps, direction='up')
                        else:
                            _split_tree_fast(
                                db, block, b_net, PREFIX + 'buf_4', records, macros, site_idx,
                                single=False, macro=False, floor_wire_um=0.0, depth=0,
                            )
                    continue

            use_dl_ana = (row['group'] == 'data_long' and dl_mode == 'analytical' and dl_target is not None)
            _split_tree_fast(
                db, block, net, master, records, macros, site_idx,
                single=request['phase'] in ('QS', 'QU', 'QC'),
                macro=(row['group'] == 'macro_output'),
                floor_wire_um=manifest_by_net[name]['wire_um'],
                depth=0,
                macro_mode=macro_mode if row['group'] == 'macro_output' else 'baseline',
                ginfo=ginfo,
                protected_insts=protected_insts,
                evictions=evictions,
                data_long_target_um=float(dl_target) if use_dl_ana else None,
                data_long_halo_margin=(20 * site_idx.units) if use_dl_ana else 0,
            )

    refresh_buffer_records(block, records)
    for row in records:
        row['root_group'] = None

    # Annotate root_group on inserted buffers via mapping branches
    by_in = defaultdict(list)
    for r in records:
        by_in[norm(r['input_net'])].append(r)
    for m_row in mapping:
        if m_row['anchor'] not in set(plan['roots']):
            continue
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

    # Optional Pass-2 for data_long GRT-guided <= 1 extra buffer per baseline data_long segment > target_um (or slew > 0.60)
    grt_guided_splits = []
    if dl_mode == 'grt_guided_1perseg' and dl_target is not None:
        target_um = float(dl_target)
        split_slew_viol = bool(opts.get('split_dl_slew_violators', False))
        # Collect baseline data_long segments (both branch and inserted buffer output nets)
        dl_seg_nets = set()
        for m_row in mapping:
            if m_row['group'] == 'data_long':
                dl_seg_nets.add(norm(m_row['branch']))
        for r in records:
            if r.get('root_group') == 'data_long':
                dl_seg_nets.add(norm(r['output_net']))

        pre_grt_dir = output / 'pre_grt_guide'
        pre_grt_dir.mkdir(parents=True, exist_ok=True)
        pre_views = export_views(design, request['state'], pre_grt_dir)
        pre_probe_req = {
            'mode': 'pre_grt_probe',
            'phase': request['phase'],
            'state': pre_views,
            'config': request['config'],
            'dl_seg_nets': sorted(dl_seg_nets),
            'output': str(pre_grt_dir),
        }
        pre_probe_req_path = pre_grt_dir / 'probe_request.json'
        write(pre_probe_req_path, pre_probe_req)
        probe_res = subprocess.run(
            ['openroad', '-exit', '-no_splash', '-python', str(Path(__file__).resolve())],
            env={**os.environ, 'T052_REQUEST': str(pre_probe_req_path), 'PYTHONDONTWRITEBYTECODE': '1'},
            cwd=pre_grt_dir,
            stdout=(pre_grt_dir / 'probe_stdout.log').open('w'),
            stderr=subprocess.STDOUT,
            check=False,
        )
        require(probe_res.returncode == 0, 'pre_grt_probe failed rc=' + str(probe_res.returncode))
        pre_guide = pre_grt_dir / 'fresh.guide'
        guide_wls = grt_guide_wire_um(pre_guide, dl_seg_nets, dbu_per_um=float(site_idx.units))
        net_by_norm = {norm(n.getName()): n for n in block.getNets()}

        # Detect any data_long segment exceeding 0.60 ns nom_ss model slew envelope (e.g. net8858 on C600)
        slew_viol_nets = set()
        if split_slew_viol and (pre_grt_dir / 'dl_slew_by_net.json').is_file():
            dl_slews = read(pre_grt_dir / 'dl_slew_by_net.json')
            slew_viol_nets = {nn for nn, sv in dl_slews.items() if float(sv) > 0.60}

        target_nets = sorted(nn for nn in dl_seg_nets if guide_wls.get(nn, 0.0) > target_um or nn in slew_viol_nets)
        rects_by_net = {}
        if target_nets:
            target_set = set(target_nets)
            cur, in_blk, rects = None, False, []
            with pre_guide.open('r', encoding='utf-8') as fh:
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
        core_box = bbox(block.getCoreArea())
        for nn in target_nets:
            net = net_by_norm.get(nn)
            if net is None:
                continue
            drvs = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
            loads = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
            func_loads = [t for t in loads if '__diode_' not in t.getInst().getMaster().getName()]
            if not drvs or not func_loads:
                continue
            src_pt = _term_anchor_point(drvs[0])
            dst_pts = [_term_anchor_point(t) for t in func_loads]
            cent = [sum(p[0] for p in dst_pts) / len(dst_pts), sum(p[1] for p in dst_pts) / len(dst_pts)]
            # For slew-violating weak-driver net (e.g. wire966 buf_1 -> net8858), use smaller buf_4 near driver or midpoint
            is_slew_only = (nn in slew_viol_nets and guide_wls.get(nn, 0.0) <= target_um)
            buf_master = PREFIX + ('buf_4' if is_slew_only else 'clkbuf_8')
            if is_slew_only:
                target_pt = _clear_halos_2d_b([src_pt[0] * 0.7 + cent[0] * 0.3, src_pt[1] * 0.7 + cent[1] * 0.3], macros, core_box, site_idx.units)
            else:
                target_pt = _guide_midpoint_for_net(rects_by_net.get(nn, ()), src_pt, cent, macros, core_box, site_idx.units)
            mst_obj = db.findMaster(buf_master)
            site = site_idx.select_site_exact(mst_obj, target_pt)
            inst, new_net = insert_buffer(db, block, net, loads, buf_master, site, len(records) + 1)
            site_idx.update_inst(inst.getName(), site['bbox'])
            _append_buffer_record(records, inst, buf_master, site, net, new_net, loads)
            records[-1]['root_group'] = 'data_long'
            records[-1]['grt_guided_from_wl_um'] = guide_wls.get(nn, 0.0)
            records[-1]['grt_guided_reason'] = 'slew_viol' if is_slew_only else 'wl_gt_target'
            grt_guided_splits.append({
                'net': nn,
                'reason': records[-1]['grt_guided_reason'],
                'pre_wl_um': round(guide_wls.get(nn, 0.0), 3),
                'inserted': inst.getName(),
                'master': buf_master,
            })
        refresh_buffer_records(block, records)

    inserted = [r['instance'] for r in records]
    terms = terminal_index(block)
    for row in records:
        row['load_nets'] = {p: terms[p].getNet().getName() for p in row['loads']}
    after_contracted = contracted(block, inserted)
    require(after_contracted == before, 'Contracted netlist is not equivalent after fix4 mutation')
    require(not plan.get('buffer_count') or len(records) == plan['buffer_count'], 'Sample buffer count differs')

    if evictions or macro_mode == 'gcell_dpl':
        tcl(design, 'detailed_placement', output)
    tcl(design, 'check_placement -verbose', output)
    # Confirm FIRM inserted buffers stayed at exact site after any legalization
    for r in records:
        inst = block.findInst(r['instance'])
        require(inst is not None and list(inst.getLocation()) == [r['site']['x'], r['site']['y']] and str(inst.getOrient()) == r['site']['orient'],
                'Inserted FIRM buffer moved: ' + r['instance'])

    # L70 invariant check: 0 changes across K1 clock cells and all non-swapped pre-existing cells
    swapped_names = {norm(s['instance']) for s in swaps}
    allowed_swaps = {norm(w['pin'].rsplit('/', 1)[0]) for w in whitelist['logic']}
    if fix_22312 in ('noswap_buf4', 'noswap_noop', 'noswap_buf2'):
        allowed_swaps.discard('_22312_')
    require(swapped_names <= allowed_swaps, 'Disallowed swap instances: ' + str(sorted(swapped_names - allowed_swaps)))
    l70_diffs = []
    k1_clock_diffs = []
    for inst_name, (m0, loc0, ori0, st0, dnt0) in pre_inst_snapshot.items():
        if norm(inst_name) in swapped_names:
            continue
        inst_obj = block.findInst(inst_name)
        if inst_obj is None:
            l70_diffs.append({'instance': inst_name, 'reason': 'missing'})
            continue
        cur_state = (
            inst_obj.getMaster().getName(),
            list(inst_obj.getLocation()),
            str(inst_obj.getOrient()),
            str(inst_obj.getPlacementStatus()),
            bool(inst_obj.isDoNotTouch()),
        )
        if cur_state != (m0, loc0, ori0, st0, dnt0):
            rec = {'instance': inst_name, 'before': [m0, loc0, ori0, st0, dnt0], 'after': list(cur_state)}
            l70_diffs.append(rec)
            if inst_name in clock_clone_insts:
                k1_clock_diffs.append(rec)
    require(
        not l70_diffs and not k1_clock_diffs and not evictions,
        f'L70 invariant violated: diffs={len(l70_diffs)}, k1_diffs={len(k1_clock_diffs)}, evictions={len(evictions)}',
    )
    l70_invariant = {
        'pre_instance_count': len(pre_inst_snapshot),
        'swapped_count': len(swapped_names),
        'unchanged_checked_count': len(pre_inst_snapshot) - len(swapped_names),
        'k1_clock_cells_checked': len(clock_clone_insts),
        'k1_clock_diffs': len(k1_clock_diffs),
        'baseline_non_swapped_diffs': len(l70_diffs),
        'evictions': len(evictions),
    }

    views = export_views(design, request['state'], output)
    reloaded = spawn_worker({
        'mode': 'reload_partition',
        'output': str(output / 'reload-check'),
        'state': {**request['state'], **views},
        'config': request['config'],
    })
    require(reloaded['partition_digest'] == partition_digest(signal_partition(block)), 'ODB reload topology mismatch')

    write(output / 'insertion.json', {
        'phase': request['phase'],
        'fix4_options': opts,
        'excluded_clock_roots': excluded_clock_roots,
        'l70_invariant': l70_invariant,
        'gcell_grid': {k: v for k, v in ginfo.items() if k not in ('x_bounds', 'y_bounds')},
        'xnor2_available_masters': xnor2_avail,
        'evictions': evictions,
        'grt_guided_splits': grt_guided_splits,
        'mapping': mapping,
        'buffers': records,
        'swaps': swaps,
        'original_masters': original_masters,
        'before_partition': partition_digest(before),
        'after_contracted_partition': partition_digest(after_contracted),
        'source_hashes': {p: sha(p) for p in (request['state']['odb'], request['state']['sdc'])},
        'views': views,
        'complete': COMPLETE_MARKER,
    })
    write(output / 'views.json', views)


def inspect_51_macros(request):
    """Dump exact 51-root macro geometry & GCell quantization table without changing DB."""
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    tech, design = load_design(request['state'], request['config'], output)
    block = design.getBlock()
    units = float(block.getDbUnitsPerMicron())
    macros = macro_boxes(block)
    ginfo = gcell_grid_info(block)
    manifest = read(report_path('manifest-324.json'))
    mapping = {r['anchor']: r for r in map_by_functional_sinks(block, manifest)}
    net_by_norm = {norm(n.getName()): n for n in block.getNets()}

    # If guide_path is given, load baseline GRT guide lengths too
    guide_wls = grt_guide_wire_um(Path(request['guide_path']), dbu_per_um=units) if request.get('guide_path') else {}

    ins_doc = read(request['baseline_insertion_path']) if request.get('baseline_insertion_path') else None
    buf_by_in = {norm(b['input_net']): b for b in ins_doc['buffers']} if ins_doc else {}

    master_b2 = tech.getDB().findMaster('sky130_fd_sc_hd__buf_2')
    lx, ly = _pin_local_center(master_b2, 'A')
    b2_w, b2_h = master_b2.getWidth(), master_b2.getHeight()

    # For each macro box compute surrounding macro halo nearest edges
    site_idx = StaticSiteIndex(block)
    rows = []
    for m_row in manifest['nets']:
        if m_row['group'] != 'macro_output':
            continue
        anc = m_row['net']
        br = norm(mapping[anc]['branch'])
        net = net_by_norm[br]
        drvs = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
        drv_inst = drvs[0].getInst()
        px, py = point(drvs[0])
        pgx, pgy = gcell_idx(px, py, ginfo)
        px0, px1 = ginfo['x_bounds'][pgx], ginfo['x_bounds'][pgx + 1]
        py0, py1 = ginfo['y_bounds'][pgy], ginfo['y_bounds'][pgy + 1]
        mb = bbox(drv_inst.getBBox())
        halo_edges = [
            ('left', mb[0] - 20 * units, (px - (mb[0] - 20 * units)) / units),
            ('right', mb[2] + 20 * units, ((mb[2] + 20 * units) - px) / units),
            ('bottom', mb[1] - 20 * units, (py - (mb[1] - 20 * units)) / units),
            ('top', mb[3] + 20 * units, ((mb[3] + 20 * units) - py) / units),
        ]
        nearest_side, halo_coord, halo_dist_um = min(halo_edges, key=lambda z: abs(z[2]))
        if nearest_side in ('left', 'right'):
            hgx, hgy = gcell_idx(halo_coord, py, ginfo)
        else:
            hgx, hgy = gcell_idx(px, halo_coord, ginfo)

        b_rec = buf_by_in.get(br)
        base_info = None
        if b_rec:
            sx, sy = b_rec['site']['x'], b_rec['site']['y']
            so = b_rec['site']['orient']
            ax, ay = _transform_pin(sx, sy, b2_w, b2_h, so, lx, ly)
            agx, agy = gcell_idx(ax, ay, ginfo)
            scx, scy = site_center(b_rec['site'])
            base_info = {
                'buf_xy_um': [round(scx / units, 3), round(scy / units, 3)],
                'orient': so,
                'a_xy_um': [round(ax / units, 3), round(ay / units, 3)],
                'a_gcell': [agx, agy],
                'dg_a': abs(agx - pgx) + abs(agy - pgy),
                'center_span_um': round((abs(scx - px) + abs(scy - py)) / units, 3),
                'guide_um': round(guide_wls.get(br, 0.0), 3) if guide_wls else None,
            }

        best_free_site, _ = select_macro_gcell_site(site_idx, block, master_b2, [px, py], ginfo, allow_evict=False, protected_insts=set())
        best_dpl_site, ev_list = select_macro_gcell_site(site_idx, block, master_b2, [px, py], ginfo, allow_evict=True, protected_insts=set())
        rows.append({
            'anchor': anc,
            'branch': br,
            'pin_xy_um': [round(px / units, 3), round(py / units, 3)],
            'pin_gcell': [pgx, pgy],
            'pin_offset_in_gcell_um': [round((px - px0) / units, 3), round((py - py0) / units, 3)],
            'nearest_halo_side': nearest_side,
            'halo_edge_dist_um': round(halo_dist_um, 3),
            'halo_edge_gcell': [hgx, hgy],
            'halo_min_dg': abs(hgx - pgx) + abs(hgy - pgy),
            'baseline': base_info,
            'best_free_dg': best_free_site['dg_pin_a'],
            'best_free_center_um': round(best_free_site['center_um'], 3),
            'best_free_orient': best_free_site['orient'],
            'best_dpl_dg': best_dpl_site['dg_pin_a'],
            'best_dpl_center_um': round(best_dpl_site['center_um'], 3),
            'best_dpl_orient': best_dpl_site['orient'],
            'best_dpl_evict_count': len(ev_list),
        })
    write(output / 'macro_51_diagnosis.json', {
        'gcell_grid': {k: v for k, v in ginfo.items() if k not in ('x_bounds', 'y_bounds')},
        'buf_2_size_um': [round(b2_w / units, 3), round(b2_h / units, 3)],
        'buf_2_pin_a_local_um': [round(lx / units, 3), round(ly / units, 3)],
        'rows': rows,
    })


def pre_grt_probe(request):
    """Run clean single-corner nom_ss GRT + exact dl_seg_nets load slew measurement without polluting caller ODB."""
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    corner = 'nom_ss_100C_1v60'
    tech, design = load_design(request['state'], request['config'], output, [corner])
    configure_grt(tech, design, request['config'], corner, output)
    block = design.getBlock()
    index = {norm(n.getName()): n for n in block.getNets()}
    dl_slews = {}
    for nn in request.get('dl_seg_nets', ()):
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
            output,
        )
        vals = [float(x) for x in reply.split()]
        if vals:
            dl_slews[nn] = max(vals)
    write(output / 'dl_slew_by_net.json', dl_slews)


def main():
    req_path = os.environ['T052_REQUEST']
    req = read(req_path)
    if req.get('mode') == 'inspect_51_macros':
        inspect_51_macros(req)
    elif req.get('mode') == 'pre_grt_probe':
        pre_grt_probe(req)
    else:
        mutate_fix4(req)


if __name__ == '__main__':
    main()
