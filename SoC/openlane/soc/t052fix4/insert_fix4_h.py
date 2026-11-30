#!/usr/bin/env python3
"""Experimental fix4 halo study copy of insert_fix4.py for T052-fix4-H (does NOT modify /work scripts).

Reuses helper primitives from /work/openlane/soc/t052fix4/insert_fix4.py and applies
configurable macro halo policies ONLY to macro_output buf_2 insertion (H0/H1/H2/H3),
while keeping 20.0 um macro halo for every other buffer group and Pass-2 split.
"""
from __future__ import annotations

from collections import defaultdict
import math
import os
from pathlib import Path
import subprocess
import sys

for p in ('/work/openlane/soc', '/work/openlane/soc/t052fix4'):
    if p not in sys.path:
        sys.path.insert(0, p)

import measure_t052 as m  # noqa: E402
from measure_t052 import norm, read, require, sha, write  # noqa: E402
from insert_t052 import (  # noqa: E402
    COMPLETE_MARKER,
    PREFIX,
    _append_buffer_record,
    _term_anchor_point,
    bbox,
    choose_waypoint_target,
    contracted,
    export_views,
    insert_buffer,
    macro_boxes,
    map_by_functional_sinks,
    mst_detour_dbu,
    overlap,
    partition_digest,
    point,
    refresh_buffer_records,
    report_path,
    signal_partition,
    site_center,
    tcl,
    terminal_index,
)
from dryrun_t052 import spawn_worker  # noqa: E402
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
    pre_grt_probe,
)


class HaloSiteIndex(StaticSiteIndex):
    """Extends StaticSiteIndex with raw macro boxes and blockage boxes for custom macro_output halo tests."""

    def __init__(self, block):
        self.macro_raw_boxes = []
        self.blockage_boxes = []
        super().__init__(block)
        for inst in block.getInsts():
            if inst.getMaster().isBlock():
                self.macro_raw_boxes.append((inst.getName(), bbox(inst.getBBox())))
        for bkg in block.getBlockages():
            self.blockage_boxes.append(bbox(bkg.getBBox()))

    def inst_or_blockage_hit(self, box) -> bool:
        """Check overlap with placed instances and DEF blockages ONLY (macro halo checked separately)."""
        for bb in self.blockage_boxes:
            if overlap(box, bb):
                return True
        for k in self._keys(box):
            for kind, tag in self.bins.get(k, ()):
                if kind == 'I' and overlap(box, self.inst_boxes[tag]):
                    return True
        return False


def _eval_macro_halo_candidate(box, raw_macros, units: int, halo_variant: str):
    """Return (encroach_20um_dbu, min_macro_clearance_dbu) if box satisfies variant halo, else None."""
    h20 = 20 * units
    min_clr = None
    max_enc20 = 0
    bx0, by0, bx1, by1 = box

    if halo_variant == 'H0':
        h_eff = h20
    elif halo_variant == 'H1':
        h_eff = int(round(18.5 * units))
    elif halo_variant == 'H2':
        h_eff = int(round(17.0 * units))
    elif halo_variant == 'H3':
        h_eff = h20
    else:
        raise ValueError(f'Unsupported halo_variant: {halo_variant}')

    for _mname, (mx0, my0, mx1, my1) in raw_macros:
        # Must NEVER overlap raw macro box
        if overlap(box, [mx0, my0, mx1, my1]):
            return None

        # Euclidean L-inf gap outside [mx0, my0, mx1, my1]
        dx = max(mx0 - bx1, 0, bx0 - mx1)
        dy = max(my0 - by1, 0, by0 - my1)
        clr = max(dx, dy)
        min_clr = clr if min_clr is None else min(min_clr, clr)

        if halo_variant in ('H0', 'H1', 'H2'):
            if overlap(box, [mx0 - h_eff, my0 - h_eff, mx1 + h_eff, my1 + h_eff]):
                return None
            if overlap(box, [mx0 - h20, my0 - h20, mx1 + h20, my1 + h20]):
                # Box is outside raw macro and outside h_eff, track how far it enters 20um halo
                max_enc20 = max(max_enc20, h20 - clr)
        else:  # H3: 20um halo except single horizontal-edge row encroaching <= 1.5um inside [mx0, mx1]
            if overlap(box, [mx0 - h20, my0 - h20, mx1 + h20, my1 + h20]):
                # Side vertical halos stay 20um strict; no corner wrap around mx0/mx1
                if bx0 < mx0 or bx1 > mx1:
                    return None
                if by0 >= my1:
                    enc = (my1 + h20) - by0
                elif by1 <= my0:
                    enc = by1 - (my0 - h20)
                else:
                    return None
                if enc <= 0 or enc > int(round(1.5 * units)):
                    return None
                max_enc20 = max(max_enc20, enc)

    return max_enc20, (min_clr if min_clr is not None else 0)


def select_macro_gcell_site_h(site_idx: HaloSiteIndex, master, pin_pt, ginfo, halo_variant: str):
    """Select legal buf_2 site for macro_output under fixed halo rule (no DPL eviction)."""
    units = site_idx.units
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
            halo_res = _eval_macro_halo_candidate(box, site_idx.macro_raw_boxes, units, halo_variant)
            if halo_res is None:
                continue
            enc20_dbu, min_clr_dbu = halo_res
            cx, cy = x + width / 2.0, y + height / 2.0
            center_dist = abs(cx - px) + abs(cy - py)
            if center_dist > 35.0 * units:
                continue
            for o_idx, orient in enumerate(orients):
                ax, ay = _transform_pin(x, y, width, height, orient, lx, ly)
                agx, agy = gcell_idx(ax, ay, ginfo)
                dg = abs(agx - pgx) + abs(agy - pgy)
                a_dist = abs(ax - px) + abs(ay - py)
                if halo_variant == 'H3':
                    tier = 0 if (dg <= 3 and center_dist <= 25.0 * units and enc20_dbu == 0) else (
                        1 if (dg <= 3 and center_dist <= 25.0 * units) else (2 if dg <= 3 else 3)
                    )
                    score = (tier, dg, enc20_dbu, center_dist, a_dist, o_idx, y, x)
                else:
                    tier = 0 if (dg <= 3 and center_dist <= 25.0 * units) else (1 if dg <= 3 else 2)
                    score = (tier, dg, center_dist, a_dist, o_idx, y, x)
                site = {
                    'x': x, 'y': y, 'orient': orient, 'row': r['name'], 'bbox': box,
                    'dg_pin_a': dg, 'pin_a_xy': [ax, ay], 'pin_a_gcell': [agx, agy],
                    'center_um': center_dist / units, 'a_dist_um': a_dist / units,
                    'x_shift_um': abs(cx - px) / units,
                    'macro_clearance_um': min_clr_dbu / units,
                    'encroach_20um_um': enc20_dbu / units,
                    'row_orient': r['orient'],
                }
                if best is None or score < best[0]:
                    best = (score, site)

    require(best is not None, f'No legal macro_output site under {halo_variant} near ({px/units:.2f}, {py/units:.2f})')
    return best[1]


def _split_tree_h(db, block, net, master_name, records, macros, site_idx: HaloSiteIndex,
                  single=False, macro=False, floor_wire_um=0.0, depth=0,
                  halo_variant='H0', ginfo=None, data_long_target_um=None, data_long_halo_margin=0):
    require(depth <= 12 and len(records) < 5000, 'Fail-closed: split_tree bound on ' + norm(net.getName()))
    loads = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
    drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
    require(len(drivers) == 1 and loads and not list(net.getBTerms()), 'Invalid mutation root')
    source = _term_anchor_point(drivers[0])
    master = db.findMaster(master_name)
    require(master is not None, 'Master missing: ' + master_name)
    units = site_idx.units

    det_limit = float(data_long_target_um) if (data_long_target_um is not None and not single and not macro) else 600.0
    rem_limit = float(data_long_target_um) if (data_long_target_um is not None and not single and not macro) else 680.0

    groups = [loads]
    if not single and not macro:
        while any(
            len(g) > 12 or (len(g) > 1 and mst_detour_dbu([_term_anchor_point(t) for t in g], macros) / units > 450.0)
            for g in groups
        ):
            refined = []
            for g in groups:
                if len(g) <= 12 and not (len(g) > 1 and mst_detour_dbu([_term_anchor_point(t) for t in g], macros) / units > 450.0):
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
        if macro:
            site_full = select_macro_gcell_site_h(site_idx, master, source, ginfo, halo_variant)
            site = {k: site_full[k] for k in ('x', 'y', 'orient', 'row', 'bbox')}
        else:
            target = choose_waypoint_target(source, points, macros, units)
            site = site_idx.select_site_exact(master, target)
            site_full = None
        c_pt = site_center(site)
        inst, new_net = insert_buffer(db, block, net, group, master_name, site, len(records) + 1)
        site_idx.update_inst(inst.getName(), site['bbox'])
        _append_buffer_record(records, inst, master_name, site, net, new_net, group)
        if site_full is not None:
            records[-1]['macro_halo_meta'] = {
                k: site_full[k]
                for k in (
                    'dg_pin_a', 'pin_a_xy', 'pin_a_gcell', 'center_um', 'a_dist_um',
                    'x_shift_um', 'macro_clearance_um', 'encroach_20um_um', 'row_orient',
                )
            }

        if not single and not macro:
            up_wire, up_span = _estimate_wire_configurable(source, [c_pt], macros, units, halo_margin=data_long_halo_margin)
            if up_wire > det_limit or up_span > 680.0:
                _split_upstream_fast(db, block, net, inst.findITerm('A'), master_name, records, macros, site_idx,
                                     depth + 1, det_limit, data_long_halo_margin)
            dn_wire, dn_span = _estimate_wire_configurable(c_pt, points, macros, units, halo_margin=data_long_halo_margin)
            if dn_wire > det_limit or dn_span > 680.0:
                if len(group) == 1:
                    require(dn_wire < pre_wire * 0.95, 'Fail-closed: downstream split made no progress on ' + norm(new_net.getName()))
                _split_tree_h(
                    db, block, new_net, master_name, records, macros, site_idx,
                    single=False, macro=False, floor_wire_um=0.0, depth=depth + 1,
                    halo_variant=halo_variant, ginfo=ginfo,
                    data_long_target_um=data_long_target_um, data_long_halo_margin=data_long_halo_margin,
                )

    if not single and not macro:
        rem = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
        if len(rem) > 1:
            rem_wire, rem_span = _estimate_wire_configurable(source, [_term_anchor_point(t) for t in rem], macros, units, halo_margin=data_long_halo_margin)
            if len(rem) > 12 or rem_wire > rem_limit or rem_span > 680.0:
                _split_tree_h(
                    db, block, net, master_name, records, macros, site_idx,
                    single=False, macro=False, floor_wire_um=0.0, depth=depth + 1,
                    halo_variant=halo_variant, ginfo=ginfo,
                    data_long_target_um=data_long_target_um, data_long_halo_margin=data_long_halo_margin,
                )


def mutate_h(request):
    from insert_t052 import load_design  # local OpenROAD import
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    opts = request.get('h_options', {})
    halo_variant = opts['halo_variant']  # H0 | H1 | H2 | H3
    dl_target = float(opts.get('data_long_target_um', 600.0))

    tech, design = load_design(request['state'], request['config'], output)
    block, db = design.getBlock(), tech.getDB()
    before = signal_partition(block)
    original_masters = {i.getName(): i.getMaster().getName() for i in block.getInsts()}
    manifest = read(report_path('manifest-324.json'))
    manifest_by_net = {r['net']: r for r in manifest['nets']}
    whitelist = read(report_path('whitelist.json'))
    mapping = map_by_functional_sinks(block, manifest)
    plan = request['phase_plan']
    macros = macro_boxes(block)
    ginfo = gcell_grid_info(block)
    site_idx = HaloSiteIndex(block)
    terms = terminal_index(block)
    swaps, records = [], []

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
                if instname == '_22312_':
                    # B-approved noswap_noop mitigation
                    continue
                inst = terms[driver['pin']].getInst()
                _swap_resize_inst(db, block, site_idx, inst, request['config'], swaps, direction='up')
                continue

        _split_tree_h(
            db, block, net, master, records, macros, site_idx,
            single=False,
            macro=(row['group'] == 'macro_output'),
            floor_wire_um=manifest_by_net[name]['wire_um'],
            depth=0,
            halo_variant=halo_variant,
            ginfo=ginfo,
            data_long_target_um=None,
            data_long_halo_margin=0,
        )

    refresh_buffer_records(block, records)
    for row in records:
        row['root_group'] = None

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

    # Pass-2 GRT-guided split for data_long > 600 um + slew > 0.60 ns (uses 20 um halo via site_idx.select_site_exact)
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
    pre_probe_req_path = pre_grt_dir / 'probe_request.json'
    write(pre_probe_req_path, {
        'mode': 'pre_grt_probe',
        'phase': request['phase'],
        'state': pre_views,
        'config': request['config'],
        'dl_seg_nets': sorted(dl_seg_nets),
        'output': str(pre_grt_dir),
    })
    probe_res = subprocess.run(
        ['openroad', '-exit', '-no_splash', '-python', '/work/openlane/soc/t052fix4/insert_fix4.py'],
        env={**os.environ, 'T052_REQUEST': str(pre_probe_req_path), 'PYTHONDONTWRITEBYTECODE': '1'},
        cwd=pre_grt_dir,
        stdout=(pre_grt_dir / 'probe_stdout.log').open('w'),
        stderr=subprocess.STDOUT,
        check=False,
    )
    require(probe_res.returncode == 0, 'pre_grt_probe failed rc=' + str(probe_res.returncode))
    pre_guide = pre_grt_dir / 'fresh.guide'
    guide_wls = m.grt_guide_wire_um(pre_guide, dl_seg_nets, dbu_per_um=float(site_idx.units))
    dl_slews = read(pre_grt_dir / 'dl_slew_by_net.json')
    slew_viol_nets = {nn for nn, sv in dl_slews.items() if float(sv) > 0.60}
    target_nets = sorted(nn for nn in dl_seg_nets if guide_wls.get(nn, 0.0) > dl_target or nn in slew_viol_nets)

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

    net_by_norm = {norm(n.getName()): n for n in block.getNets()}
    core_box = bbox(block.getCoreArea())
    grt_guided_splits = []
    for nn in target_nets:
        net = net_by_norm.get(nn)
        if net is None:
            continue
        drvs = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
        lds = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ('POWER', 'GROUND')]
        flds = [t for t in lds if '__diode_' not in t.getInst().getMaster().getName()]
        if not drvs or not flds:
            continue
        src_pt = _term_anchor_point(drvs[0])
        dst_pts = [_term_anchor_point(t) for t in flds]
        cent = [sum(p[0] for p in dst_pts) / len(dst_pts), sum(p[1] for p in dst_pts) / len(dst_pts)]
        is_slew_only = (nn in slew_viol_nets and guide_wls.get(nn, 0.0) <= dl_target)
        buf_master = PREFIX + ('buf_4' if is_slew_only else 'clkbuf_8')
        if is_slew_only:
            target_pt = _clear_halos_2d_b([src_pt[0] * 0.7 + cent[0] * 0.3, src_pt[1] * 0.7 + cent[1] * 0.3], macros, core_box, site_idx.units)
        else:
            target_pt = _guide_midpoint_for_net(rects_by_net.get(nn, ()), src_pt, cent, macros, core_box, site_idx.units)
        mst_obj = db.findMaster(buf_master)
        site = site_idx.select_site_exact(mst_obj, target_pt)
        inst, new_net = insert_buffer(db, block, net, lds, buf_master, site, len(records) + 1)
        site_idx.update_inst(inst.getName(), site['bbox'])
        _append_buffer_record(records, inst, buf_master, site, net, new_net, lds)
        records[-1]['root_group'] = 'data_long'
        records[-1]['grt_guided_from_wl_um'] = guide_wls.get(nn, 0.0)
        records[-1]['grt_guided_reason'] = 'slew_viol' if is_slew_only else 'wl_gt_target'
        grt_guided_splits.append({
            'net': nn, 'reason': records[-1]['grt_guided_reason'],
            'pre_wl_um': round(guide_wls.get(nn, 0.0), 3),
            'inserted': inst.getName(), 'master': buf_master,
        })

    refresh_buffer_records(block, records)
    inserted = [r['instance'] for r in records]
    terms = terminal_index(block)
    for row in records:
        row['load_nets'] = {p: terms[p].getNet().getName() for p in row['loads']}
    after_contracted = contracted(block, inserted)
    require(after_contracted == before, 'Contracted netlist is not equivalent after fix4-H mutation')

    # Verify check_placement -verbose cleanly (no DPL calls so existing data cells never move/flip!)
    cp_reply = tcl(design, 'check_placement -verbose', output)
    (output / 'check_placement.log').write_text(cp_reply + '\n', encoding='utf-8')
    for r in records:
        inst = block.findInst(r['instance'])
        require(inst is not None and list(inst.getLocation()) == [r['site']['x'], r['site']['y']] and str(inst.getOrient()) == r['site']['orient'],
                'Inserted FIRM buffer moved: ' + r['instance'])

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
        'h_options': opts,
        'gcell_grid': {k: v for k, v in ginfo.items() if k not in ('x_bounds', 'y_bounds')},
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


def main():
    req_path = os.environ['T052_REQUEST']
    req = read(req_path)
    if req.get('mode') == 'pre_grt_probe':
        pre_grt_probe(req)
    else:
        mutate_h(req)


if __name__ == '__main__':
    main()
