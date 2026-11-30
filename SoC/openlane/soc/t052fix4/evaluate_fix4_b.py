#!/usr/bin/env python3
"""Host evaluator for T052-fix4-B runs using exact measure_t052 zero-margin rules."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys

_SOC_DIR = str(Path(__file__).resolve().parents[1])
if _SOC_DIR not in sys.path:
    sys.path.insert(0, _SOC_DIR)

import measure_t052 as m  # noqa: E402


def evaluate_g40_run(run_dir: Path, repo: Path, home: Path, base_max_ss_path: Path, exceptions: set[str], label: str) -> dict:
    """Evaluate a complete G40 scratch run (insertion + audit + 3-corner GRT STA + segments) with 0-margin."""
    ins_matches = sorted(run_dir.glob('*-soc-insertchannelwaypoints/insertion.json'))
    ins = m.read(ins_matches[0] if ins_matches else (run_dir / 'insertion/insertion.json'))
    aud = m.read(run_dir / 'audits/openroad-resizertimingpostgrt/worker.json')
    manifest = m.read(repo / 'SoC/reports/m6-l2/soc-T052/manifest-324.json')
    whitelist = m.read(repo / 'SoC/reports/m6-l2/soc-T052/whitelist.json')
    base_d39_leaves = m.read(repo / 'SoC/reports/m6-l2/soc-T052/BASE-r2/clock-leaves.json')['d39']
    sta_dir = run_dir / 'sta'

    # Audit counts
    audit_counts = {k: sum(x['expected'] != x['observed'] for x in rows) for k, rows in aud['comparisons'].items()}
    eq_match = (ins['before_partition'] == ins['after_contracted_partition'] == aud['contracted_partition'])

    # Timing & clock metrics across 3 nominal GRT corners
    corners = ('nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95')
    setup, hold, leaves = {}, {}, {}
    for c in corners:
        setup[c] = min(
            m.slack(sta_dir / c / (sfx + '.rpt'))
            for sfx in ('max', 'resetn-max', 'bank5_launch-max', 'bank5_capture-max', 'macro-max')
        )
        hold[c] = min(
            m.slack(sta_dir / c / (sfx + '.rpt'))
            for sfx in ('min', 'resetn-min', 'bank5_launch-min', 'bank5_capture-min', 'macro-min')
        )
        with (sta_dir / c / 'leaves.tsv').open() as fh:
            leaves[c] = list(csv.DictReader(fh, delimiter='\t'))
    lat_deltas, skew_deltas, nom_ss_max, tt_rise = [], [], [], []
    for c, table in leaves.items():
        for edge in ('rise', 'fall'):
            cur = {x['pin']: m.finite(float(x['latency_ns'])) for x in table if x['edge'] == edge}
            old = base_d39_leaves[c][edge]
            m.require(set(cur) == set(old), f'{label}: clock sink mismatch on {c}/{edge}')
            lat_deltas.append(max(cur.values()) - max(old.values()))
            skew_deltas.append((max(cur.values()) - min(cur.values())) - (max(old.values()) - min(old.values())))
            if c == 'nom_ss_100C_1v60':
                nom_ss_max.append(max(cur.values()))
            if c == 'nom_tt_025C_1v80' and edge == 'rise':
                tt_rise.append(max(cur.values()))

    # Checks / grt_new_v vs BASE-r2 d39
    base_d39_sta = home / 'soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-BASE-r2/d39/sta'
    cur_chk = {c: m.checks(sta_dir / c / 'checks.rpt', 'ANY_COMPLETE') for c in corners}
    old_chk = {c: m.checks(base_d39_sta / c / 'checks.rpt', 'ANY_COMPLETE') for c in corners}
    grt_new_v = len(m.violations(cur_chk, exceptions) - m.violations(old_chk, exceptions))

    g40_nom_ss_v = m.violations({'nom_ss_100C_1v60': cur_chk['nom_ss_100C_1v60']}, exceptions)
    g40_v_by_pin = defaultdict(set)
    for _c, kind, pin in g40_nom_ss_v:
        g40_v_by_pin[pin].add(kind)

    base_max_ss = m.checks(base_max_ss_path, None)
    base_d42_v = m.violations({'max_ss_100C_1v60': base_max_ss}, exceptions)
    base_repro_slew = {p for _c, k, p in base_d42_v if k == 'slew'}
    base_repro_cap = {p for _c, k, p in base_d42_v if k == 'cap'}

    terminal_nets = {m.norm(k): m.norm(v) if v is not None else None for k, v in aud['terminal_nets'].items()}
    audit_insts = {m.norm(k): v for k, v in aud['instances'].items()}
    macro_pin_points = {m.norm(k): v for k, v in aud.get('macro_pin_points', {}).items()}
    net_to_pins = defaultdict(list)
    for pn, nn in terminal_nets.items():
        if nn is not None:
            net_to_pins[nn].append(pn)

    sources = {}
    pin_coords = m._pin_coords_from_context(repo, sources)
    macro_boxes = m._macro_boxes_from_context(repo, sources)
    g40_seg_doc = m.read(sta_dir / 'nom_ss_100C_1v60/segments.json')
    g40_seg_by_net = {m.norm(s['net']): s for s in g40_seg_doc['segments']}
    g40_guide_by_net = m.grt_guide_wire_um(sta_dir / 'nom_ss_100C_1v60/fresh.guide')

    observed_map = {m.norm(r['anchor']): r for r in ins['mapping']}
    buffers = ins['buffers']
    swaps_by_inst = {m.norm(s['instance']): s for s in ins.get('swaps', [])}
    upstream_audit = m._audit_data_short_upstream_g40(
        whitelist, terminal_nets, audit_insts, g40_v_by_pin, swaps_by_inst, g40_seg_by_net,
    )

    zero_margin = {
        'slew_margin_ns': 0.0, 'cap_margin_pf': 0.0, 'cap_ratio': 1.0,
        'stub_slew_margin_ns': 0.0, 'stub_cap_margin_pf': 0.0, 'stub_cap_ratio': 1.0,
    }

    all_subtree_pins = set()
    env_rows = []
    fail_reasons = defaultdict(Counter)
    macro_pass_25 = 0
    macro_pass_cap = 0
    macro_stubs_um = []
    macro_caps_pf = []
    dl_max_wire_um = 0.0
    dl_max_slew_ns = 0.0
    dl_max_cap_pf = 0.0
    dl_gt680 = 0
    dl_gt640 = 0
    dl_gt600 = 0

    for row in manifest['nets']:
        anchor = row['net']
        grp = row['group']
        m_row = observed_map[m.norm(anchor)]
        snets, subtree_pins, root_bufs = m._audit_live_subtree_nets(m_row['branch'], buffers, terminal_nets)
        all_subtree_pins.update(subtree_pins)
        base_s = len(row['violations_max_ss']['slew'])
        base_c = len(row['violations_max_ss']['cap'])
        grt_s = sum(1 for p in subtree_pins if 'slew' in g40_v_by_pin.get(p, ()))
        grt_c = sum(1 for p in subtree_pins if 'cap' in g40_v_by_pin.get(p, ()))
        drv_inst = row['driver']['pin'].rsplit('/', 1)[0]
        root_swaps = [swaps_by_inst[drv_inst]] if drv_inst in swaps_by_inst else []

        if grp in ('macro_output', 'data_long', 'clock'):
            env_ok, env_reason = m._check_envelope_for_root(
                row, m_row, root_bufs, root_swaps, terminal_nets, audit_insts,
                pin_coords, macro_boxes, grt_s, grt_c, 680.0,
                margin=zero_margin, g40_seg_by_net=g40_seg_by_net, g40_guide_by_net=g40_guide_by_net,
                net_to_pins=net_to_pins, macro_pin_points=macro_pin_points,
            )
            if grp == 'macro_output':
                br_n = m.norm(m_row['branch'])
                gseg = g40_seg_by_net[br_n]
                stub_w = max(float(gseg['wire_um']), float(g40_guide_by_net.get(br_n, 0.0)))
                stub_c = float(gseg['wire_pf']) + sum(float(v) for v in gseg['pin_diode_pf'])
                macro_stubs_um.append(stub_w)
                macro_caps_pf.append(stub_c)
                if env_ok:
                    macro_pass_25 += 1
                    macro_pass_cap += 1
                else:
                    if stub_w <= 25.0 and 'stub_um=' not in env_reason:
                        macro_pass_25 += 1
                    if stub_c <= 0.018:
                        macro_pass_cap += 1
            elif grp == 'data_long':
                for sn in snets:
                    if sn in g40_seg_by_net:
                        gs = g40_seg_by_net[sn]
                        w_eff = max(float(gs['wire_um']), float(g40_guide_by_net.get(sn, 0.0)))
                        s_eff = max(float(v) for v in gs['slew_ss_ns'])
                        c_eff = float(gs['wire_pf']) + sum(float(v) for v in gs['pin_diode_pf'])
                        dl_max_wire_um = max(dl_max_wire_um, w_eff)
                        dl_max_slew_ns = max(dl_max_slew_ns, s_eff)
                        dl_max_cap_pf = max(dl_max_cap_pf, c_eff)
                        if w_eff > 680.0:
                            dl_gt680 += 1
                        if w_eff > 640.0:
                            dl_gt640 += 1
                        if w_eff > 600.0:
                            dl_gt600 += 1
            if not env_ok:
                fail_reasons[grp][env_reason] += 1
            up_s = 0 if env_ok else max(base_s, grt_s)
            up_c = 0 if env_ok else max(base_c, grt_c)
        else:
            env_ok, env_reason = False, 'uncalibrated data_short'
            up_s, up_c = max(base_s, grt_s), max(base_c, grt_c)
            if drv_inst == '_22312_':
                # Track _22312_ root GRT measurements explicitly
                pass
        env_rows.append({
            'anchor': anchor, 'group': grp, 'env_ok': env_ok, 'reason': env_reason,
            'upper_slew': up_s, 'upper_cap': up_c, 'grt_slew': grt_s, 'grt_cap': grt_c,
        })

    collateral_slew = sorted(
        (p for _c, k, p in g40_nom_ss_v if k == 'slew' and p not in all_subtree_pins and p not in base_repro_slew),
    )
    collateral_cap = sorted(
        (p for _c, k, p in g40_nom_ss_v if k == 'cap' and p not in all_subtree_pins and p not in base_repro_cap),
    )
    collateral_slew = sorted(set(collateral_slew) | (set(upstream_audit['extra_slew_pins']) - all_subtree_pins))
    collateral_cap = sorted(set(collateral_cap) | (set(upstream_audit['extra_cap_pins']) - all_subtree_pins))

    groups_out = {}
    for grp in m.GROUPS:
        sel = [x for x in env_rows if x['group'] == grp]
        groups_out[grp] = {
            'roots': len(sel),
            'env_pass': sum(1 for x in sel if x['env_ok']),
            'env_fail': sum(1 for x in sel if not x['env_ok']),
            'upper_slew': sum(x['upper_slew'] for x in sel),
            'upper_cap': sum(x['upper_cap'] for x in sel),
            'grt_slew': sum(x['grt_slew'] for x in sel),
            'grt_cap': sum(x['grt_cap'] for x in sel),
            'fail_reasons': dict(fail_reasons[grp]),
        }

    # Check _05257_ and _22312_ root segment measurements
    up_05257 = g40_seg_by_net.get('_05257_')
    b_pin_net = terminal_nets.get('_22312_/B')
    b_pin_seg = g40_seg_by_net.get(b_pin_net) if b_pin_net else None
    root_22312 = next(r for r in manifest['nets'] if r['driver']['pin'] == '_22312_/Y')
    r22312_br = m.norm(observed_map[m.norm(root_22312['net'])]['branch'])
    r22312_segs = [g40_seg_by_net[s] for s in g40_seg_by_net if s == r22312_br or s in {m.norm(b['output_net']) for b in ins['buffers'] if m.norm(b['input_net']) == r22312_br}]

    return {
        'label': label,
        'buffers': len(buffers),
        'swaps': len(ins['swaps']),
        'evictions': len(ins.get('evictions', ())),
        'grt_guided_splits': len(ins.get('grt_guided_splits', ())),
        'equiv_match': eq_match,
        'audit_counts': audit_counts,
        'setup_min_ns': round(min(setup.values()), 6),
        'hold_min_ns': round(min(hold.values()), 6),
        'ss_resetn_hold_ns': round(m.slack(sta_dir / 'nom_ss_100C_1v60/resetn-min.rpt'), 6),
        'tt_rise_latency_ns': round(max(tt_rise), 6),
        'nom_ss_leaf_latency_max_ns': round(max(nom_ss_max), 6),
        'latency_delta_max_ns': round(max(lat_deltas), 6),
        'skew_delta_max_ns': round(max(skew_deltas), 6),
        'grt_new_v': grt_new_v,
        'macro_summary': {
            'total': 51,
            'env_pass': groups_out['macro_output']['env_pass'],
            'stub_le_25': macro_pass_25,
            'cap_le_018': macro_pass_cap,
            'stub_um_min_max': [round(min(macro_stubs_um), 3), round(max(macro_stubs_um), 3)],
            'cap_pf_min_max': [round(min(macro_caps_pf), 6), round(max(macro_caps_pf), 6)],
        },
        'data_long_summary': {
            'env_pass': groups_out['data_long']['env_pass'],
            'max_wire_um': round(dl_max_wire_um, 3),
            'max_slew_ns': round(dl_max_slew_ns, 6),
            'max_cap_pf': round(dl_max_cap_pf, 6),
            'seg_gt_680': dl_gt680,
            'seg_gt_640': dl_gt640,
            'seg_gt_600': dl_gt600,
        },
        'data_short_22312': {
            'root_net': root_22312['net'],
            'upstream_05257_slew_ss': round(max(up_05257['slew_ss_ns']), 6) if up_05257 else None,
            'upstream_05257_cap_pf': round(up_05257['wire_pf'] + sum(up_05257['pin_diode_pf']), 6) if up_05257 else None,
            'pin_22312_B_net': b_pin_net,
            'pin_22312_B_slew_ss': round(max(b_pin_seg['slew_ss_ns']), 6) if b_pin_seg else None,
            'root_22312_segments': [
                {
                    'net': s['net'],
                    'cap_pf': round(s['wire_pf'] + sum(s['pin_diode_pf']), 6),
                    'slew_max_ns': round(max(s['slew_ss_ns']), 6),
                    'wire_um': round(s['wire_um'], 3),
                }
                for s in r22312_segs
            ],
            'upstream_audit': upstream_audit,
        },
        'collateral_slew': collateral_slew,
        'collateral_cap': collateral_cap,
        'model_new_v': len(collateral_slew) + len(collateral_cap),
        'groups': groups_out,
        'residual_upper_slew_lower_bound': sum(x['upper_slew'] for x in env_rows) + len(collateral_slew),
        'residual_upper_cap_lower_bound': sum(x['upper_cap'] for x in env_rows) + len(collateral_cap),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--home', type=Path, default=Path('/home/quanpham071204'))
    p.add_argument('--repo', type=Path, default=Path('/home/quanpham071204/soc-teleport-agy-t052-fix4-B'))
    p.add_argument('--scratch', type=Path, default=Path('/home/quanpham071204/t052-fix4-B-scratch'))
    p.add_argument('--runs', nargs='+', required=True, help='Pairs of label:rel_dir under scratch')
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()

    home, repo, scratch = args.home.resolve(), args.repo.resolve(), args.scratch.resolve()
    exceptions = set(m.read(repo / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    base_max_ss = home / 'soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/sta/max_ss_100C_1v60/checks.rpt'
    out = {}
    for spec in args.runs:
        label, rel = spec.split(':', 1)
        out[label] = evaluate_g40_run(scratch / rel, repo, home, base_max_ss, exceptions, label)
    m.write(args.out, out)
    print(json.dumps({
        k: {
            'buffers': v['buffers'], 'swaps': v['swaps'], 'evictions': v['evictions'],
            'setup': v['setup_min_ns'], 'hold': v['hold_min_ns'],
            'lat_d': v['latency_delta_max_ns'], 'skew_d': v['skew_delta_max_ns'],
            'macro': v['macro_summary'], 'dl': v['data_long_summary'],
            'model_new_v': v['model_new_v'],
            'residual': f"{v['residual_upper_slew_lower_bound']}S/{v['residual_upper_cap_lower_bound']}C",
        }
        for k, v in out.items()
    }, indent=2))


if __name__ == '__main__':
    main()
