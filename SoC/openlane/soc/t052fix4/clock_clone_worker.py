#!/usr/bin/env python3
"""Offline d36 same-stage parallel clock-driver cloning worker (T052-fix4-A2).

Runs strictly on scratch copies inside /out (never mutates /work, /pdk, T042-d, or r1/r2).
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
import shutil
import subprocess
import sys

_SOC_DIR = str(Path(__file__).resolve().parents[1])
if _SOC_DIR not in sys.path:
    sys.path.insert(0, _SOC_DIR)

from measure_t052 import (  # noqa: E402
    PVT,
    checks,
    grt_guide_wire_um,
    norm,
    read,
    require,
    tcl_quote,
    write,
)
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
    quote,
    same_net,
    signal_partition,
    site_center,
    tcl,
    terminal_index,
)
from dryrun_t052 import (  # noqa: E402
    configure_grt,
    output_path,
    spawn_worker,
)

TARGET_ROOTS = (
    'clknet_5_17_0_clk',
    'clknet_6_20__leaf_clk',
    'clknet_6_42__leaf_clk',
    'net6044',
)

VARIANTS = {
    'C1': {'clone_count': 2, 'master_mode': 'keep', 'cluster_mode': 'axis_cut'},
    'C2': {'clone_count': 2, 'master_mode': 'keep', 'cluster_mode': 'kmeans'},
    'C3': {'clone_count': 2, 'master_mode': 'clkbuf_8', 'cluster_mode': 'axis_cut'},
    'C4': {'clone_count': 2, 'master_mode': 'clkbuf_8', 'cluster_mode': 'kmeans'},
    'C5': {'clone_count': 3, 'master_mode': 'keep', 'cluster_mode': 'axis_cut'},
    'C6': {'clone_count': 3, 'master_mode': 'clkbuf_8', 'cluster_mode': 'kmeans'},
}

CORNERS_NOM = ['nom_' + p for p in PVT]
EXTRA_DATA_SLEW_PINS = ('_33892_/Y', '_33893_/B', 'max_cap192/A')


def _clear_halos_2d(target, macros, core_box, units):
    """Move a point outside any macro 20um halo along nearest X or Y core-bounded direction."""
    pt = [float(target[0]), float(target[1])]
    halo = 20 * units
    push = 26 * units
    cx0, cy0, cx1, cy1 = core_box
    for _ in range(max(4, len(macros) * 2)):
        moved = False
        for a, b, c, d in macros:
            if a - halo <= pt[0] <= c + halo and b - halo <= pt[1] <= d + halo:
                cands = []
                if a - push >= cx0:
                    cands.append([float(a - push), pt[1]])
                if c + push <= cx1:
                    cands.append([float(c + push), pt[1]])
                if b - push >= cy0:
                    cands.append([pt[0], float(b - push)])
                if d + push <= cy1:
                    cands.append([pt[0], float(d + push)])
                require(cands, f'No 2D halo exit inside core for {pt}')
                pt = min(cands, key=lambda q: (abs(q[0] - pt[0]) + abs(q[1] - pt[1]), q[0], q[1]))
                moved = True
                break
        if not moved:
            break
    return pt


class DynamicSiteIndex:
    """Fast spatial occupancy grid supporting relocated existing drivers + newly inserted clones."""

    def __init__(self, block):
        self.block = block
        self.units = block.getDbUnitsPerMicron()
        self.grid = 10 * self.units
        self.bins = defaultdict(set)
        self.inst_boxes = {}
        self.static_boxes = []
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
            if str(inst.getPlacementStatus()) in ('NONE', 'UNPLACED'):
                continue
            bx = bbox(inst.getBBox())
            name = norm(inst.getName())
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
        self.rows = []
        for row in self.block.getRows():
            self.rows.append({
                'name': row.getName(),
                'rb': bbox(row.getBBox()),
                'origin': list(row.getOrigin()),
                'pitch': row.getSpacing(),
                'orient': str(row.getOrient()),
                'height': row.getSite().getHeight(),
            })

    def update_inst(self, inst_name: str, new_box):
        key_n = norm(inst_name)
        old = self.inst_boxes.get(key_n)
        if old is not None:
            for k in self._keys(old):
                self.bins[k].discard(('I', key_n))
        nb = list(new_box)
        self.inst_boxes[key_n] = nb
        for k in self._keys(nb):
            self.bins[k].add(('I', key_n))

    def select_site(self, master, anchor, exclude_inst=None):
        excl = norm(exclude_inst) if exclude_inst else None
        width, height = master.getWidth(), master.getHeight()
        ax, ay = anchor
        for radius_um in (80, 200, 400):
            radius = radius_um * self.units
            candidates = []
            for r in self.rows:
                origin = r['origin']
                if r['height'] != height or abs(origin[1] - ay) > radius:
                    continue
                rb = r['rb']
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
                blocked = False
                for bk in self._keys(box):
                    for kind, tag in self.bins.get(bk, ()):
                        if kind == 'S':
                            if overlap(box, self.static_boxes[tag]):
                                blocked = True
                                break
                        elif tag != excl:
                            if overlap(box, self.inst_boxes[tag]):
                                blocked = True
                                break
                    if blocked:
                        break
                if not blocked:
                    return {'x': x, 'y': y, 'orient': orient, 'row': rname, 'bbox': box, 'search_radius_um': radius_um}
        raise ValueError(f'No legal site for {master.getName()} near {anchor}')


def _cluster_loads_axis_cut(items, k_eff):
    """Deterministically partition (term, pt, pin_name) list into k_eff balanced spatial halves along longest span."""
    def split_rec(group, k):
        if k <= 1 or len(group) <= 1:
            return [group]
        axis = 0 if (max(p[0] for _, p, _ in group) - min(p[0] for _, p, _ in group)) >= (
            max(p[1] for _, p, _ in group) - min(p[1] for _, p, _ in group)
        ) else 1
        ordered = sorted(group, key=lambda it: (it[1][axis], it[1][1 - axis], it[2]))
        first_n = max(1, min(len(ordered) - (k - 1), round(len(ordered) / float(k))))
        return [ordered[:first_n]] + split_rec(ordered[first_n:], k - 1)

    return split_rec(list(items), k_eff)


def _cluster_loads_kmeans(items, k_eff):
    """Deterministic 2D L1 k-means clustering initialized along the major axis with non-empty clusters."""
    if k_eff <= 1 or len(items) <= 1:
        return [list(items)]
    dx = max(p[0] for _, p, _ in items) - min(p[0] for _, p, _ in items)
    dy = max(p[1] for _, p, _ in items) - min(p[1] for _, p, _ in items)
    axis = 0 if dx >= dy else 1
    ordered = sorted(items, key=lambda it: (it[1][axis], it[1][1 - axis], it[2]))
    n = len(ordered)
    k_eff = min(k_eff, n)
    centroids = [list(ordered[round(i * (n - 1) / float(k_eff - 1))][1]) for i in range(k_eff)]
    assign = [0] * n

    for _ in range(20):
        new_assign = []
        for _t, pt, _pn in ordered:
            best_c = min(range(k_eff), key=lambda ci: (abs(pt[0] - centroids[ci][0]) + abs(pt[1] - centroids[ci][1]), ci))
            new_assign.append(best_c)
        counts = [new_assign.count(ci) for ci in range(k_eff)]
        while 0 in counts:
            empty_c = counts.index(0)
            big_c = max(range(k_eff), key=lambda ci: (counts[ci], -ci))
            donor = max(
                [idx for idx, c in enumerate(new_assign) if c == big_c],
                key=lambda idx: (
                    abs(ordered[idx][1][0] - centroids[big_c][0]) + abs(ordered[idx][1][1] - centroids[big_c][1]),
                    ordered[idx][2],
                ),
            )
            new_assign[donor] = empty_c
            counts = [new_assign.count(ci) for ci in range(k_eff)]
        changed = (new_assign != assign)
        assign = new_assign
        for ci in range(k_eff):
            pts = [ordered[idx][1] for idx, c in enumerate(assign) if c == ci]
            centroids[ci] = [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)]
        if not changed:
            break

    clusters = [[ordered[idx] for idx, c in enumerate(assign) if c == ci] for ci in range(k_eff)]
    return [c for c in clusters if c]


def _create_parallel_clone(db, block, parent_net, master_name, site, clone_name, load_terms):
    import odb
    require(block.findInst(clone_name) is None, 'Duplicate clone name: ' + clone_name)
    master = db.findMaster(master_name)
    require(master is not None, 'Missing master: ' + master_name)
    touched = {}
    for t in load_terms:
        cell = t.getInst()
        cn = cell.getName()
        if cn not in touched:
            touched[cn] = (cell, cell.isDoNotTouch())
    src_nets = set()
    for t in load_terms:
        if t.getNet() is not None:
            src_nets.add(t.getNet())
    p_lock = parent_net.isDoNotTouch()
    n_locks = [(n, n.isDoNotTouch()) for n in src_nets]
    try:
        parent_net.setDoNotTouch(False)
        for n, _f in n_locks:
            n.setDoNotTouch(False)
        for cell, _f in touched.values():
            cell.setDoNotTouch(False)
        inst = odb.dbInst.create(block, master, clone_name)
        inst.setOrient(site['orient'])
        inst.setLocation(site['x'], site['y'])
        inst.setPlacementStatus('FIRM')
        new_net = odb.dbNet.create(block, clone_name + '_out')
        new_net.setSigType('CLOCK')
        for t in load_terms:
            t.disconnect()
            t.connect(new_net)
        inst.findITerm('A').connect(parent_net)
        inst.findITerm('X').connect(new_net)
        for pin, supply in (('VPWR', 'VPWR'), ('VPB', 'VPWR'), ('VGND', 'VGND'), ('VNB', 'VGND')):
            term, pnet = inst.findITerm(pin), block.findNet(supply)
            require(term is not None and pnet is not None, f'Missing PG {pin} on {clone_name}')
            term.connect(pnet)
            require(same_net(term.getNet(), pnet), f'PG failed {pin} on {clone_name}')
        require(bbox(inst.getBBox()) == site['bbox'], 'Orientation changes clone bbox')
        return inst, new_net
    finally:
        parent_net.setDoNotTouch(p_lock)
        for n, f in n_locks:
            n.setDoNotTouch(f)
        for cell, f in touched.values():
            cell.setDoNotTouch(f)


def _measure_nets_ss(design, block, units, net_specs, guide_wl, extra_slew_pins, output):
    """Measure wire/pin cap, Liberty limit, load slew, violators, and fresh.guide wl at nom_ss_100C_1v60."""
    corner = 'nom_ss_100C_1v60'
    net_by_norm = {
        norm(n.getName()): n
        for n in block.getNets()
        if not n.isSpecial() and str(n.getSigType()) not in ('POWER', 'GROUND')
    }
    tmp_rpt = output / 'seg_tmp.rpt'
    out = []
    for seg_net, root_group, role in net_specs:
        nn = norm(seg_net)
        net = net_by_norm.get(nn)
        require(net is not None, 'Missing clock segment net: ' + nn)
        drvs = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
        loads = [
            norm(t.getInst().getName() + '/' + t.getMTerm().getName())
            for t in net.getITerms()
            if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')
        ]
        nq = quote(nn)
        cap_vals = tcl(
            design,
            'set n [get_nets -quiet ' + nq + ']; if {[llength $n]!=1} {error {Missing net}}; '
            'set c [sta::find_corner ' + corner + ']; '
            'list [expr {[$n wire_capacitance $c max]*1e12}] [expr {[$n pin_capacitance $c max]*1e12}]',
            output,
        ).split()
        tcl(
            design,
            'report_check_types -net ' + nq + ' -corner ' + corner + ' -max_slew -max_capacitance '
            '-digits 17 -no_line_splits > ' + quote(tmp_rpt),
            output,
        )
        parsed = checks(tmp_rpt) if drvs else {}
        limits = [float(r['limit']) for (kind, _p), r in parsed.items() if kind == 'cap']
        slews = []
        for pin in loads:
            rep = tcl(
                design,
                'set p [get_pins -quiet ' + quote(pin) + ']; set result {}; '
                'foreach v [$p vertices] {if {$v!="NULL"} {foreach e {rise fall} {'
                'lappend result [expr {[$v slew_corner $e [sta::find_corner ' + corner + '] max]*1e9}]}}}; set result',
                output,
            )
            slews.extend(float(x) for x in rep.split())
        drv_slews = []
        if drvs:
            dpin = norm(drvs[0].getInst().getName() + '/' + drvs[0].getMTerm().getName())
            drep = tcl(
                design,
                'set p [get_pins -quiet ' + quote(dpin) + ']; set result {}; '
                'foreach v [$p vertices] {if {$v!="NULL"} {foreach e {rise fall} {'
                'lappend result [expr {[$v slew_corner $e [sta::find_corner ' + corner + '] max]*1e9}]}}}; set result',
                output,
            )
            drv_slews = [float(x) for x in drep.split()]
            drv_master = drvs[0].getInst().getMaster().getName()
        else:
            dpin = 'PORT'
            drv_master = 'PORT'
        cap_tot = float(cap_vals[0]) + float(cap_vals[1])
        lib_lim = limits[0] if limits else 0.20
        cap_lim_eff = min(0.20, lib_lim)
        out.append({
            'net': nn,
            'root_group': root_group,
            'role': role,
            'driver_pin': dpin,
            'driver_master': drv_master,
            'wire_pf': float(cap_vals[0]),
            'pin_diode_pf': float(cap_vals[1]),
            'cap_total_pf': cap_tot,
            'liberty_limit_pf': lib_lim,
            'cap_limit_ratio': cap_tot / cap_lim_eff,
            'wire_um': float(guide_wl.get(nn, 0.0)),
            'load_slew_max_ns': max(slews) if slews else None,
            'driver_slew_max_ns': max(drv_slews) if drv_slews else None,
            'loads_count': len(loads),
            'loads': sorted(loads),
            'violated_rows': [
                {'kind': k, 'pin': p, 'limit': float(r['limit']), 'actual': float(r['actual'])}
                for (k, p), r in parsed.items() if r['violated']
            ],
        })
    extra_slews = {}
    for ep in extra_slew_pins:
        rep = tcl(
            design,
            'set p [get_pins -quiet ' + quote(ep) + ']; set result {}; '
            'foreach v [$p vertices] {if {$v!="NULL"} {foreach e {rise fall} {'
            'lappend result [expr {[$v slew_corner $e [sta::find_corner ' + corner + '] max]*1e9}]}}}; set result',
            output,
        )
        vals = [float(x) for x in rep.split()]
        extra_slews[ep] = max(vals) if vals else None
    if tmp_rpt.is_file():
        tmp_rpt.unlink()
    return out, extra_slews


def baseline_segments_worker(d36_dir: Path, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    d36_state = read(d36_dir / 'state_out.json')
    state_in = {k: str(d36_dir / Path(v).name) for k, v in d36_state.items() if k in ('odb', 'def', 'nl', 'pnl', 'sdc')}
    config = read(d36_dir / 'config.json')
    corner = 'nom_ss_100C_1v60'
    tech, design = load_design(state_in, config, out_dir, [corner])
    configure_grt(tech, design, config, corner, out_dir)
    block = design.getBlock()
    units = float(block.getDbUnitsPerMicron())
    net_by_norm = {
        norm(n.getName()): n
        for n in block.getNets()
        if not n.isSpecial() and str(n.getSigType()) not in ('POWER', 'GROUND')
    }
    specs = []
    for rname in TARGET_ROOTS:
        net = net_by_norm[rname]
        drvs = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
        dinst = drvs[0].getInst()
        pnet = norm(dinst.findITerm('A').getNet().getName())
        specs.append((pnet, 'parent:' + rname, 'parent'))
        specs.append((rname, rname, 'root'))
    guide_wl = grt_guide_wire_um(out_dir / 'fresh.guide', {s[0] for s in specs}, dbu_per_um=units)
    segs, extra_slews = _measure_nets_ss(design, block, units, specs, guide_wl, EXTRA_DATA_SLEW_PINS, out_dir)
    write(out_dir / 'baseline_d36_segments.json', {
        'complete': COMPLETE_MARKER,
        'segments': [s for s in segs if s['role'] == 'root'],
        'parent_segments': [s for s in segs if s['role'] == 'parent'],
        'extra_data_slews_ns': extra_slews,
    })


def measure_segments_worker(request):
    output = output_path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    corner = 'nom_ss_100C_1v60'
    tech, design = load_design(request['state'], request['config'], output, [corner])
    configure_grt(tech, design, request['config'], corner, output)
    block = design.getBlock()
    units = float(block.getDbUnitsPerMicron())
    insertion = read(request['insertion_path'])
    specs = []
    seen = set()
    for pnet, rgroup in insertion['parent_nets']:
        key = (norm(pnet), rgroup)
        if key not in seen:
            seen.add(key)
            specs.append((norm(pnet), rgroup, 'parent'))
    for row in insertion['buffers']:
        oname = norm(row['output_net'])
        rgroup = row['root_group']
        key = (oname, rgroup)
        if key not in seen:
            seen.add(key)
            specs.append((oname, rgroup, row['role']))
    guide_wl = grt_guide_wire_um(output / 'fresh.guide', {s[0] for s in specs}, dbu_per_um=units)
    segs, extra_slews = _measure_nets_ss(design, block, units, specs, guide_wl, EXTRA_DATA_SLEW_PINS, output)
    write(output / 'clock_segments.json', {
        'complete': COMPLETE_MARKER,
        'corner': corner,
        'remaining_clk_nets_gt600_count': sum(1 for s in segs if s['role'] != 'parent' and s['wire_um'] > 600.0),
        'remaining_clk_nets_gt600': [],
        'segments': [s for s in segs if s['role'] != 'parent'],
        'parent_segments': [s for s in segs if s['role'] == 'parent'],
        'extra_data_slews_ns': extra_slews,
    })


def run_variant(variant_id: str, d36_dir: Path, out_dir: Path, work_dir: Path):
    spec = VARIANTS[variant_id]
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

    # Resolve original drivers before mutation so before_partition contracts original drivers alongside clones later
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

    before = contracted(block, orig_driver_names)
    site_idx = DynamicSiteIndex(block)

    records = []
    parent_nets = []
    clone_serial = 0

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
        if spec['cluster_mode'] == 'axis_cut':
            clusters = _cluster_loads_axis_cut(func_items, k_eff)
        else:
            clusters = _cluster_loads_kmeans(func_items, k_eff)
        require(len(clusters) == k_eff and all(clusters), 'Cluster count mismatch on ' + rname)

        def cent_of(grp):
            return [sum(it[1][0] for it in grp) / len(grp), sum(it[1][1] for it in grp) / len(grp)]

        centroids = [cent_of(grp) for grp in clusters]
        # Order clusters by distance to parent driver so closest stays with original driver D0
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
        if spec['master_mode'] == 'keep':
            target_master_name = orig_master_name
        else:
            target_master_name = PREFIX + ('clkbuf_8' if '__clkbuf_' in orig_master_name else 'buf_8')
        target_master = db.findMaster(target_master_name)
        require(target_master is not None, 'Missing master: ' + target_master_name)

        # Relocate D0 at halo-cleared centroid of cluster 0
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
            d0.setPlacementStatus('FIRM')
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

        # Create k_eff - 1 parallel clones for remaining clusters
        for ci in range(1, k_eff):
            clone_serial += 1
            cname = f'T052_clone_{clone_serial}'
            ck_target = _clear_halos_2d(ordered_cents[ci], macros, core_box, units)
            ck_site = site_idx.select_site(target_master, ck_target)
            ck_terms = [it[0] for it in cluster_full[ci]]
            c_inst, c_net = _create_parallel_clone(db, block, p_net, target_master_name, ck_site, cname, ck_terms)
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

    tcl(design, 'detailed_placement', step_dir)
    tcl(design, 'check_placement -verbose', step_dir)
    for row in records:
        inst = block.findInst(row['instance'])
        require(inst is not None, 'Missing cloned/relocated driver after DPL: ' + row['instance'])
        require(
            list(inst.getLocation()) == [row['site']['x'], row['site']['y']] and str(inst.getOrient()) == row['site']['orient'],
            'FIRM cloned/relocated driver moved by detailed_placement: ' + row['instance'],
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
        'phase': 'C600_LOCAL_CLK_CLONE',
        'mapping': mapping,
        'buffers': records,
        'swaps': [],
        'original_masters': original_masters,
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
    p.add_argument('--mode', choices=['baseline_segments', 'variant', 'measure_segments'], required=True)
    p.add_argument('--variant', choices=sorted(VARIANTS))
    p.add_argument('--d36-dir', type=Path, default=Path('/d36_copy'))
    p.add_argument('--work-dir', type=Path, default=Path('/work'))
    p.add_argument('--output', type=Path, default=Path('/out'))
    args = p.parse_args()

    if args.mode == 'measure_segments':
        req = read(os.environ['T052_SEG_REQUEST'])
        measure_segments_worker(req)
        return
    if args.mode == 'baseline_segments':
        baseline_segments_worker(args.d36_dir, args.output)
        return
    require(args.variant is not None, '--variant required')
    res = run_variant(args.variant, args.d36_dir, args.output, args.work_dir)
    print(json.dumps(res, indent=2))


if __name__ == '__main__':
    main()
