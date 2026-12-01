#!/usr/bin/env python3
"""Read-only Step 0 root-cause analysis on T052-fix4-I (9 failing data_long roots + K1->I clock trunk reroutes)."""
from __future__ import annotations

from collections import defaultdict
import csv
import json
from pathlib import Path
import sys

HOME = Path('/home/quanpham071204')
REPO = HOME / 'soc-teleport-agy-t052-fix4-I2'
ISCR = HOME / 't052-fix4-I-scratch'
K1 = HOME / 't052-fix4-A-scratch/a3/variants/K1'
IRUN = ISCR / 'runs/i_k1_g40_combined'
OUT = HOME / 't052-fix4-I2-scratch/step0_analysis.json'

sys.path.insert(0, str(REPO / 'SoC/openlane/soc'))
import measure_t052 as m  # noqa: E402


def _parse_guide_rects(guide_path: Path) -> dict[str, tuple]:
    res = {}
    cur, blk, rects = None, False, []
    with guide_path.open('r', encoding='utf-8') as fh:
        for line in fh:
            s = line.strip()
            if not s:
                continue
            if not blk:
                if s == '(':
                    blk = True
                    rects = []
                else:
                    cur = m.norm(s)
            elif s == ')':
                res[cur] = tuple(sorted(rects))
                blk = False
                cur = None
            else:
                ps = s.split()
                if len(ps) == 5:
                    rects.append((int(ps[0]), int(ps[1]), int(ps[2]), int(ps[3]), ps[4]))
    return res


def main():
    manifest = m.read(REPO / 'SoC/reports/m6-l2/soc-T052/manifest-324.json')
    exceptions = set(m.read(REPO / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    ins = m.read(IRUN / '40-soc-insertchannelwaypoints/insertion.json')
    aud = m.read(IRUN / 'audits/openroad-resizertimingpostgrt/worker.json')

    pre_guide = IRUN / '40-soc-insertchannelwaypoints/pre_grt_guide/fresh.guide'
    pre_wls = m.grt_guide_wire_um(pre_guide)
    pre_slews = m.read(IRUN / '40-soc-insertchannelwaypoints/pre_grt_guide/dl_slew_by_net.json')

    post_seg_by_net = {m.norm(s['net']): s for s in m.read(IRUN / 'sta/nom_ss_100C_1v60/segments.json')['segments']}
    post_guide_wls = m.grt_guide_wire_um(IRUN / 'sta/nom_ss_100C_1v60/fresh.guide')
    splits_by_net = {m.norm(s['net']): s for s in ins['grt_guided_splits']}
    splits_by_ins = {m.norm(s['inserted']): s for s in ins['grt_guided_splits']}
    buf_by_out = {m.norm(b['output_net']): b for b in ins['buffers']}

    tn = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in aud['terminal_nets'].items()}
    audit_insts = {m.norm(k): v for k, v in aud['instances'].items()}
    net_to_pins = defaultdict(list)
    for pn, nn in tn.items():
        if nn is not None:
            net_to_pins[nn].append(pn)

    sources = {}
    pin_coords = m._pin_coords_from_context(REPO, sources)
    macro_boxes = m._macro_boxes_from_context(REPO, sources)
    obs_map = {m.norm(r['anchor']): r for r in ins['mapping']}
    swaps_by_inst = {m.norm(s['instance']): s for s in ins['swaps']}
    zm = {
        'slew_margin_ns': 0.0, 'cap_margin_pf': 0.0, 'cap_ratio': 1.0,
        'stub_slew_margin_ns': 0.0, 'stub_cap_margin_pf': 0.0, 'stub_cap_ratio': 1.0,
    }
    cur_ss = m.checks(IRUN / 'sta/nom_ss_100C_1v60/checks.rpt', 'T052_COMPLETE')
    v_ss = m.violations({'nom_ss_100C_1v60': cur_ss}, exceptions)
    v_by_pin = defaultdict(set)
    for _c, kind, pin in v_ss:
        v_by_pin[pin].add(kind)

    def _pxy(pin):
        if pin in pin_coords:
            return pin_coords[pin]
        inm = pin.rsplit('/', 1)[0]
        return audit_insts[inm][1] if inm in audit_insts else [0, 0]

    failing_data_long = []
    for row in manifest['nets']:
        if row['group'] != 'data_long':
            continue
        anc = row['net']
        m_row = obs_map[m.norm(anc)]
        snets, spins, rbufs = m._audit_live_subtree_nets(m_row['branch'], ins['buffers'], tn)
        gs = sum(1 for p in spins if 'slew' in v_by_pin.get(p, ()))
        gc = sum(1 for p in spins if 'cap' in v_by_pin.get(p, ()))
        drv_i = row['driver']['pin'].rsplit('/', 1)[0]
        rsw = [swaps_by_inst[drv_i]] if drv_i in swaps_by_inst else []
        ok, reason = m._check_envelope_for_root(
            row, m_row, rbufs, rsw, tn, audit_insts, pin_coords, macro_boxes, gs, gc, 680.0,
            margin=zm, g40_seg_by_net=post_seg_by_net, g40_guide_by_net=post_guide_wls, net_to_pins=net_to_pins,
        )
        if ok:
            continue
        seg_rows = []
        for sn in sorted(snets):
            pseg = post_seg_by_net.get(sn, {})
            lds = pseg.get('loads', [])
            pts = [_pxy(p) for p in lds]
            span = ((max(p[0] for p in pts) - min(p[0] for p in pts)) + (max(p[1] for p in pts) - min(p[1] for p in pts))) / 1000.0 if len(pts) > 1 else 0.0
            post_w = max(float(pseg.get('wire_um', 0.0)), float(post_guide_wls.get(sn, 0.0)))
            post_s = max((float(x) for x in pseg.get('slew_ss_ns', [0.0])), default=0.0)
            post_c = float(pseg.get('wire_pf', 0.0)) + sum(float(x) for x in pseg.get('pin_diode_pf', []))
            b_up = buf_by_out.get(sn)
            seg_rows.append({
                'segment_net': sn,
                'pre_wl_um': pre_wls.get(sn),
                'pre_slew_ns': round(float(pre_slews[sn]), 6) if sn in pre_slews else None,
                'post_wl_um': round(post_w, 3),
                'post_slew_ns': round(post_s, 6),
                'post_cap_pf': round(post_c, 6),
                'loads_count': len(lds),
                'load_span_um': round(span, 2),
                'pass2_split_on_this_seg': splits_by_net.get(sn),
                'created_by_pass2_split': splits_by_ins.get(m.norm(b_up['instance'])) if b_up else None,
            })
        failing_data_long.append({
            'root': anc,
            'base_slew_v': len(row['violations_max_ss']['slew']),
            'base_cap_v': len(row['violations_max_ss']['cap']),
            'envelope_fail_reason': reason,
            'root_had_pass2_split': any(x['pass2_split_on_this_seg'] or x['created_by_pass2_split'] for x in seg_rows),
            'failing_or_split_segments': [
                x for x in seg_rows
                if x['post_wl_um'] > 550.0 or x['pass2_split_on_this_seg'] or x['created_by_pass2_split']
            ],
            'all_segments_count': len(seg_rows),
        })

    # Clock trunk reroutes K1 -> I
    k1_aud = m.read(K1 / 'audits/post-eco/worker.json')
    k1_tn = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in k1_aud['terminal_nets'].items()}
    k1_insts = {m.norm(k): v for k, v in k1_aud['instances'].items()}
    net_drv = {}
    for pn, nn in k1_tn.items():
        if nn and pn.endswith(('/X', '/Y')):
            inst_n = pn.rsplit('/', 1)[0]
            if inst_n in k1_insts:
                net_drv[nn] = inst_n

    leaves_ss_i = {x['pin']: float(x['latency_ns']) for x in csv.DictReader((IRUN / 'sta/nom_ss_100C_1v60/leaves.tsv').open(), delimiter='\t') if x['edge'] == 'rise'}
    leaves_ss_k1 = {x['pin']: float(x['latency_ns']) for x in csv.DictReader((K1 / 'sta/nom_ss_100C_1v60/leaves.tsv').open(), delimiter='\t') if x['edge'] == 'rise'}

    all_clk_tree_nets = set()
    for lp in leaves_ss_k1:
        nn = k1_tn.get(lp)
        seen = set()
        while nn and nn not in seen:
            seen.add(nn)
            all_clk_tree_nets.add(nn)
            di = net_drv.get(nn)
            nn = k1_tn.get(di + '/A') if di else None

    k1_rects = _parse_guide_rects(K1 / 'sta/nom_ss_100C_1v60/fresh.guide')
    i_rects = _parse_guide_rects(IRUN / 'sta/nom_ss_100C_1v60/fresh.guide')
    k1_wls = m.grt_guide_wire_um(K1 / 'sta/nom_ss_100C_1v60/fresh.guide', all_clk_tree_nets)

    changed_trunks = []
    for nn in sorted(all_clk_tree_nets):
        if k1_rects.get(nn) == i_rects.get(nn):
            continue
        kr, ir = set(k1_rects.get(nn, ())), set(i_rects.get(nn, ()))
        diff_boxes = sorted(kr ^ ir)
        near_bufs = []
        if diff_boxes:
            x0 = min(b[0] for b in diff_boxes) - 30000
            y0 = min(b[1] for b in diff_boxes) - 30000
            x1 = max(b[2] for b in diff_boxes) + 30000
            y1 = max(b[3] for b in diff_boxes) + 30000
            for b in ins['buffers']:
                bx, by = b['site']['x'], b['site']['y']
                if x0 <= bx <= x1 and y0 <= by <= y1:
                    near_bufs.append({
                        'instance': b['instance'],
                        'root_group': b.get('root_group'),
                        'master': b['master'],
                        'xy_um': [round(bx / 1000.0, 2), round(by / 1000.0, 2)],
                        'pass2_reason': b.get('grt_guided_reason'),
                    })
        kw, iw = round(k1_wls.get(nn, 0.0), 3), round(post_guide_wls.get(nn, 0.0), 3)
        changed_trunks.append({
            'net': nn,
            'k1_wl_um': kw,
            'i_wl_um': iw,
            'wl_delta_um': round(iw - kw, 3),
            'k1_layers': sorted({r[4] for r in kr}),
            'i_layers': sorted({r[4] for r in ir}),
            'only_k1_boxes': len(kr - ir),
            'only_i_boxes': len(ir - kr),
            'nearby_inserted_buffers_30um_count': len(near_bufs),
            'nearby_inserted_buffers_sample': near_bufs[:10],
        })
    changed_trunks.sort(key=lambda r: (-abs(r['wl_delta_um']), -(r['only_k1_boxes'] + r['only_i_boxes']), r['net']))

    upstream_examples = {}
    for pin in ('g_tensor_sram.u_tensor_ram.g_bank[0].u_macro/clk0', 'g_tensor_sram.u_tensor_ram.g_bank[4].u_macro/clk1', '_39237_/CLK'):
        chain = []
        nn = k1_tn.get(pin)
        while nn:
            chain.append({
                'net': nn,
                'k1_wl_um': round(k1_wls.get(nn, 0.0), 3),
                'i_wl_um': round(post_guide_wls.get(nn, 0.0), 3),
                'guide_changed': k1_rects.get(nn) != i_rects.get(nn),
            })
            di = net_drv.get(nn)
            nn = k1_tn.get(di + '/A') if di else None
        upstream_examples[pin] = {
            'nom_ss_rise_delta_vs_k1_ns': round(leaves_ss_i[pin] - leaves_ss_k1[pin], 6),
            'upstream_chain': chain,
        }

    report = {
        'failing_data_long_roots_count': len(failing_data_long),
        'failing_data_long_total_base_slew': sum(x['base_slew_v'] for x in failing_data_long),
        'failing_data_long_total_base_cap': sum(x['base_cap_v'] for x in failing_data_long),
        'failing_data_long_roots': failing_data_long,
        'clock_tree_total_nets': len(all_clk_tree_nets),
        'clock_tree_guide_changed_count': len(changed_trunks),
        'clock_tree_wl_changed_count': sum(1 for x in changed_trunks if abs(x['wl_delta_um']) > 1e-6),
        'top_changed_clock_nets': changed_trunks[:25],
        'top_affected_outside_leaf_upstreams': upstream_examples,
    }
    m.write(OUT, report)
    print(json.dumps({
        'failing_roots': [x['root'] for x in failing_data_long],
        'total_base_sc': f"{report['failing_data_long_total_base_slew']}S/{report['failing_data_long_total_base_cap']}C",
        'clock_changed': f"{report['clock_tree_guide_changed_count']}/{report['clock_tree_total_nets']} (wl_changed={report['clock_tree_wl_changed_count']})",
        'top3_trunks': [(x['net'], x['k1_wl_um'], x['i_wl_um'], x['nearby_inserted_buffers_30um_count']) for x in changed_trunks[:5]],
    }, indent=2))


if __name__ == '__main__':
    main()
