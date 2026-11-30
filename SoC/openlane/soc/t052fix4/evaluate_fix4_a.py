#!/usr/bin/env python3
"""Host-side evaluator for T052-fix4-A: scores V1..V6 via measure_t052, decomposes G40 vs C600 clock delta, verifies hashes."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

_SOC_DIR = str(Path(__file__).resolve().parents[1])
if _SOC_DIR not in sys.path:
    sys.path.insert(0, _SOC_DIR)

import measure_t052 as m  # noqa: E402

VARIANTS_ORDER = ['V1', 'V2', 'V3', 'V4', 'V5', 'V6']
CORNERS_NOM = ['nom_' + p for p in m.PVT]
CLK_REPEATER = re.compile(r'__(?:buf|clkbuf|clkinv|inv|dlymetal\w*|dlygate\w*)_\d+$')


def _read_def_placements_and_nets(def_path: Path):
    """Parse DEF COMPONENTS locations/masters/orients and NETS terminals."""
    text = def_path.read_text()
    comp_m = re.search(r'^COMPONENTS\s+(\d+)\s*;(.*?)^END COMPONENTS\s*$', text, re.M | re.S)
    m.require(comp_m is not None, 'Missing DEF COMPONENTS: ' + str(def_path))
    comps = {}
    for stmt in comp_m[2].split(';'):
        s = stmt.strip()
        if not s.startswith('- '):
            continue
        toks = s.split()
        inst = m.norm(toks[1])
        master = toks[2]
        pm = re.search(r'\+\s*(PLACED|FIXED|COVER)\s+\(\s*([-+]?\d+)\s+([-+]?\d+)\s*\)\s+(\S+)', s)
        if pm:
            comps[inst] = {'master': master, 'status': pm[1], 'x': int(pm[2]), 'y': int(pm[3]), 'orient': pm[4]}
        else:
            comps[inst] = {'master': master, 'status': 'UNPLACED', 'x': None, 'y': None, 'orient': None}
    m.require(len(comps) == int(comp_m[1]), f'DEF component count mismatch in {def_path}')
    nets, terms = m.def_net_table(def_path)
    return comps, nets, terms


def _eval_variant_with_measure_t052(
    variant_dir: Path,
    repo: Path,
    eval_root: Path,
    gates_doc: dict,
    base_d39_leaves: dict,
    base_d36_leaves: dict,
    base_d36_sta_dir: Path,
    exceptions: set[str],
) -> dict:
    """Evaluate one variant strictly using measure_t052 helpers and finish()."""
    sta_dir = variant_dir / 'sta'
    seg_doc = m.read(variant_dir / 'clock_segments_ss/clock_segments.json')
    run_sum = m.read(variant_dir / 'variant_run_summary.json')
    ins_doc = m.read(variant_dir / '08-soc-insertchannelwaypoints/insertion.json')
    aud_doc = m.read(variant_dir / 'audits/post-eco/worker.json')

    metrics = {k: None for k in gates_doc['metrics']['C600']}
    # Check audit & integrity via measure_t052 primitives
    aud_counts = run_sum['audit_counts']
    metrics['placement_errors'] = int(aud_counts['placement_errors'])
    metrics['pg_errors'] = int(aud_counts['pg_errors'])
    metrics['topology_errors'] = int(aud_counts['topology_errors'])
    eq_ok = (
        ins_doc['after_contracted_partition'] == ins_doc['before_partition'] and
        aud_doc['contracted_partition'] == ins_doc['before_partition']
    )
    metrics['equivalence_errors'] = 0 if eq_ok else 1
    metrics['grt_overflow'] = int(run_sum['grt_overflow_max'])

    # Check FIRM buffers preserved in audit + insertion
    aud_insts = {m.norm(k): v for k, v in aud_doc['instances'].items()}
    wp_ok = bool(ins_doc['buffers']) and all(
        m.norm(r['instance']) in aud_insts and
        aud_insts[m.norm(r['instance'])][1] == [r['site']['x'], r['site']['y']] and
        aud_insts[m.norm(r['instance'])][2] == r['site']['orient'] and
        aud_insts[m.norm(r['instance'])][3] == 'FIRM'
        for r in ins_doc['buffers']
    )
    metrics['waypoint_audit_errors'] = 0 if wp_ok else 1
    metrics['inherited_metrics_used'] = 0
    metrics['parent_errors'] = 0
    metrics['flow_id_errors'] = 0

    marker_errs, cov_miss, ann_errs = [], [], []
    setup, hold, leaves = {}, {}, {}
    for c in CORNERS_NOM:
        cdir = sta_dir / c
        wdoc = m.read(cdir / 'worker.json')
        m.require(wdoc['complete'] == 'T052_COMPLETE', f'Incomplete worker {c}')
        cov_res = m.check_setup_coverage((cdir / 'coverage.rpt').read_text())
        cov_miss.append(cov_res['missing_count'] > 0)
        for name in (
            'min', 'max', 'checks', 'resetn-min', 'bank5_launch-min', 'bank5_capture-min',
            'macro-min', 'macro-max', 'bank5_launch-max', 'bank5_capture-max', 'resetn-max',
        ):
            p = cdir / (name + '.rpt')
            txt = p.read_text()
            try:
                m.require_single_marker(txt, p)
                marker_errs.append(0)
            except ValueError:
                marker_errs.append(1)
            if name != 'checks':
                cov_miss.append(not bool(re.search(r'^\s*Startpoint:', txt, re.M)))
        table = list(csv.DictReader((cdir / 'leaves.tsv').open(), delimiter='\t'))
        universe = set(wdoc['clock_sink_universe'])
        for edge in ('rise', 'fall'):
            epins = [x['pin'] for x in table if x['edge'] == edge]
            cov_miss.append(set(epins) != universe or len(epins) != len(set(epins)))
        cov_miss.append('g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0' not in universe)
        ann = (cdir / 'annotation.rpt').read_text()
        matches = re.findall(r'(?im)^Found (\d+) (?:partially )?unannotated drivers\.', ann)
        ctx = m.read(cdir / 'annotation-context.json')
        unann = {m.norm(x) for x in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', ann)}
        ann_errs.append(len(unann - set(ctx['exempt'])) + (0 if (len(matches) == 2 and int(matches[1]) == 0) else 1))

        setup[c] = min(
            m.slack(cdir / (sfx + '.rpt'))
            for sfx in ('max', 'resetn-max', 'bank5_launch-max', 'bank5_capture-max', 'macro-max')
        )
        hold[c] = min(
            m.slack(cdir / (sfx + '.rpt'))
            for sfx in ('min', 'resetn-min', 'bank5_launch-min', 'bank5_capture-min', 'macro-min')
        )
        leaves[c] = table

    metrics['marker_hash_errors'] = sum(marker_errs)
    metrics['coverage_missing'] = sum(int(bool(x)) for x in cov_miss)
    metrics['guide_annotation_errors'] = sum(ann_errs)
    metrics['corners'] = len(set(setup) & set(hold) & set(leaves))
    metrics['setup_min_ns'] = min(setup.values())
    metrics['hold_min_ns'] = min(hold.values())
    metrics['clock_edges'] = len({x['edge'] for v in leaves.values() for x in v})
    metrics['tt_setup_ns'] = setup['nom_' + m.PVT[0]]
    metrics['tt_hold_ns'] = hold['nom_' + m.PVT[0]]
    metrics['ff_hold_ns'] = hold['nom_' + m.PVT[2]]
    metrics['ss_resetn_hold_ns'] = m.slack(sta_dir / ('nom_' + m.PVT[1]) / 'resetn-min.rpt')

    # Exact measure_t052.collect() clock formula vs BASE-r2 d39 (plus diagnostic vs d36)
    lat_delta_d39, skew_delta_d39, ss_max, nom_ss_max, tt_rise = [], [], [], [], []
    lat_delta_d36, skew_delta_d36 = [], []
    per_edge_d39, per_edge_d36 = {}, {}
    for c, table in leaves.items():
        for edge in ('rise', 'fall'):
            cur = {x['pin']: m.finite(float(x['latency_ns'])) for x in table if x['edge'] == edge}
            old39 = base_d39_leaves[c][edge]
            old36 = base_d36_leaves[c][edge]
            m.require(cur and set(cur) == set(old39) == set(old36), f'Clock sink coverage mismatch on {c}/{edge}')
            ld39 = max(cur.values()) - max(old39.values())
            sd39 = (max(cur.values()) - min(cur.values())) - (max(old39.values()) - min(old39.values()))
            ld36 = max(cur.values()) - max(old36.values())
            sd36 = (max(cur.values()) - min(cur.values())) - (max(old36.values()) - min(old36.values()))
            lat_delta_d39.append(ld39)
            skew_delta_d39.append(sd39)
            lat_delta_d36.append(ld36)
            skew_delta_d36.append(sd36)
            per_edge_d39[f'{c}:{edge}'] = {'latency_delta': ld39, 'skew_delta': sd39, 'max_cur': max(cur.values()), 'min_cur': min(cur.values())}
            per_edge_d36[f'{c}:{edge}'] = {'latency_delta': ld36, 'skew_delta': sd36}
            if '_ss_' in c:
                ss_max.append(max(cur.values()))
            if c == 'nom_' + m.PVT[1]:
                nom_ss_max.append(max(cur.values()))
            if c == 'nom_' + m.PVT[0] and edge == 'rise':
                tt_rise.append(max(cur.values()))

    metrics['latency_delta_max_ns'] = max(lat_delta_d39)
    metrics['skew_delta_max_ns'] = max(skew_delta_d39)
    metrics['nom_ss_leaf_latency_max_ns'] = max(nom_ss_max)
    metrics['ss_leaf_latency_max_ns'] = max(ss_max)
    metrics['tt_rise_latency_ns'] = max(tt_rise)
    metrics['unknown'] = 0

    # Score C600 gates natively via measure_t052.finish() inside scratch eval_root
    ser = 'fix4_' + run_sum['variant']
    fin = m.finish(eval_root, 'C600', dict(metrics), {}, {'errors': []}, series=ser)
    verdict = m.read(eval_root / m.phase_report_rel('C600', ser) / 'verdict.json')

    # GRT electrical checks vs BASE-r2 d36 across 3 nom corners + 4 clock roots segment health
    cur_chk = {c: m.checks(sta_dir / c / 'checks.rpt', 'T052_COMPLETE') for c in CORNERS_NOM}
    old_chk = {c: m.checks(base_d36_sta_dir / c / 'checks.rpt', 'ANY_COMPLETE') for c in CORNERS_NOM}
    grt_new_v_nom = len(m.violations(cur_chk, exceptions) - m.violations(old_chk, exceptions))
    grt_new_v_nom_details = sorted(m.violations(cur_chk, exceptions) - m.violations(old_chk, exceptions))

    man4 = {'clknet_5_17_0_clk', 'clknet_6_20__leaf_clk', 'clknet_6_42__leaf_clk', 'net6044'}
    root4_segs = [s for s in seg_doc['segments'] if s['root_group'] in man4]
    root4_by_net = defaultdict(list)
    for s in root4_segs:
        root4_by_net[s['root_group']].append(s)

    root4_summary = {}
    root4_violations = 0
    for rn in sorted(man4):
        segs = root4_by_net[rn]
        v_cnt = sum(len(s['violated_rows']) for s in segs)
        root4_violations += v_cnt
        root4_summary[rn] = {
            'segments': len(segs),
            'max_wire_um': round(max(s['wire_um'] for s in segs), 3),
            'max_cap_pf': round(max(s['cap_total_pf'] for s in segs), 6),
            'max_cap_ratio': round(max(s['cap_limit_ratio'] for s in segs), 4),
            'max_load_slew_ns': round(max(s['load_slew_max_ns'] for s in segs), 6),
            'violations': [s['violated_rows'] for s in segs if s['violated_rows']],
        }

    all_seg_max_slew = max(s['load_slew_max_ns'] for s in root4_segs) if root4_segs else 999.0
    all_seg_max_cap = max(s['cap_total_pf'] for s in root4_segs) if root4_segs else 999.0
    all_seg_max_ratio = max(s['cap_limit_ratio'] for s in root4_segs) if root4_segs else 999.0
    all_seg_max_wl = max(s['wire_um'] for s in root4_segs) if root4_segs else 999.0

    # Extra electrical criterion in P1: 0 nom_ss violations on 4 clock roots + slew<=0.60, cap<=0.16, grt_new_v_nom==0
    elec_4root_pass = (
        root4_violations == 0 and
        all_seg_max_slew <= 0.60 and
        all_seg_max_cap <= 0.16 and
        all_seg_max_ratio <= 0.80 and
        grt_new_v_nom == 0
    )

    p1_pass = (verdict['status'] == 'PASS' and elec_4root_pass)
    p3_headroom = min(
        (0.50 - metrics['latency_delta_max_ns']) / 0.50,
        (0.25 - metrics['skew_delta_max_ns']) / 0.25,
    )

    return {
        'variant': run_sum['variant'],
        'spec': run_sum['spec'],
        'inserted_buffers': run_sum['inserted_buffers'],
        'remaining_clk_nets_gt600_count': seg_doc['remaining_clk_nets_gt600_count'],
        'remaining_clk_nets_gt600': seg_doc['remaining_clk_nets_gt600'],
        'metrics': {k: round(v, 6) if isinstance(v, float) else v for k, v in fin['metrics'].items()},
        'gates_verdict_status': verdict['status'],
        'gates_failed': verdict['reasons']['numeric_failures'],
        'gates_missing': verdict['reasons']['missing'],
        'vs_d36_latency_delta_max_ns': round(max(lat_delta_d36), 6),
        'vs_d36_skew_delta_max_ns': round(max(skew_delta_d36), 6),
        'per_edge_d39': {k: {kk: round(vv, 6) for kk, vv in d.items()} for k, d in per_edge_d39.items()},
        'grt_new_v_nom3': grt_new_v_nom,
        'grt_new_v_nom3_details': grt_new_v_nom_details,
        'four_root_slew_max_ns': round(all_seg_max_slew, 6),
        'four_root_cap_max_pf': round(all_seg_max_cap, 6),
        'four_root_cap_ratio_max': round(all_seg_max_ratio, 4),
        'four_root_wl_max_um': round(all_seg_max_wl, 3),
        'four_root_violations': root4_violations,
        'four_root_details': root4_summary,
        'elec_4root_pass': elec_4root_pass,
        'p1_pass': p1_pass,
        'p2_rem_gt600': seg_doc['remaining_clk_nets_gt600_count'],
        'p3_headroom': round(p3_headroom, 6),
    }


def _select_winner(scored: list[dict]) -> dict:
    """Apply frozen Task 0 selection rule P1 -> P2 -> P3 -> P4 without modification."""
    p1_ok = [r for r in scored if r['p1_pass']]
    if p1_ok:
        winner = max(
            p1_ok,
            key=lambda r: (
                -r['p2_rem_gt600'],
                r['p3_headroom'],
                -r['four_root_slew_max_ns'],
                r['metrics']['hold_min_ns'],
                -r['inserted_buffers'],
                -int(r['variant'][1:]),
            ),
        )
        return {'status': 'SELECTED_PASS', 'chosen_variant': winner['variant'], 'p1_passing_variants': [r['variant'] for r in p1_ok]}
    diag = min(
        scored,
        key=lambda r: (
            len(r['gates_failed']) + (0 if r['elec_4root_pass'] else 1),
            -r['p3_headroom'],
            r['p2_rem_gt600'],
            r['four_root_slew_max_ns'],
            int(r['variant'][1:]),
        ),
    )
    return {'status': 'NO_VARIANT_PASSED_P1', 'chosen_variant': None, 'diagnostic_closest': diag['variant'], 'p1_passing_variants': []}


def _decompose_g40_vs_c600(repo: Path, cout: Path) -> dict:
    """Task 3: Decompose why G40 on C600 increases latency_delta from +0.8106 ns to +1.0618 ns."""
    base_d39 = m.read(repo / 'SoC/reports/m6-l2/soc-T052/BASE-r2/clock-leaves.json')['d39']

    def load_tsv(path: Path):
        out = defaultdict(dict)
        with path.open() as fh:
            for row in csv.DictReader(fh, delimiter='\t'):
                out[row['edge']][row['pin']] = float(row['latency_ns'])
        return out

    c600_leaves = {c: load_tsv(cout / 'c600_sim/sta' / c / 'leaves.tsv') for c in ('nom_tt_025C_1v80', 'nom_ss_100C_1v60')}
    g40_leaves = {c: load_tsv(cout / 'sta' / c / 'leaves.tsv') for c in ('nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95')}

    c07_comps, c07_nets, c07_terms = _read_def_placements_and_nets(cout / 'c07_copy/soc_top.def')
    g40_ins = m.read(cout / '40-soc-insertchannelwaypoints/insertion.json')
    g40_aud = m.read(cout / 'audits/openroad-resizertimingpostgrt/worker.json')

    g40_insts = {m.norm(k): v for k, v in g40_aud['instances'].items()}
    g40_terms = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in g40_aud['terminal_nets'].items()}
    orig_masters = {m.norm(k): v for k, v in g40_ins['original_masters'].items()}

    # Build c07 and G40 net->pins and ancestor tracers to find root cause of every leaf shift
    c07_inst_in_net = {}
    for term, nname in c07_terms.items():
        inst, pin = term.rsplit('/', 1)
        if pin == 'A':
            c07_inst_in_net[inst] = nname

    g40_net_drv = {}
    g40_net_loads_cnt = Counter()
    for term, nname in g40_terms.items():
        if nname is None:
            continue
        inst, p = term.rsplit('/', 1)
        g40_net_loads_cnt[nname] += 1
        mst = g40_insts.get(inst, [''])[0]
        if p in ('X', 'Y', 'GCLK') or ('__df' in mst and p == 'Q'):
            g40_net_drv[nname] = (inst, p, mst)

    c600_man_clock = {m.norm(r['anchor']): r for r in g40_ins['mapping'] if r['group'] == 'clock'}
    # Clean transitive subtree membership for the 4 clock roots
    net2pins = defaultdict(list)
    for pin, nn in g40_terms.items():
        if nn is not None:
            net2pins[nn].append(pin)
    subtree_nets_4clk = {}
    for anchor, mr in c600_man_clock.items():
        snets, _spins, sbufs = m._audit_live_subtree_nets(mr['branch'], g40_ins['buffers'], g40_terms)
        todo = list(snets)
        seen_clk = set()
        leaf_pins = set()
        while todo:
            nn = todo.pop()
            if nn in seen_clk:
                continue
            seen_clk.add(nn)
            for pin in net2pins.get(nn, ()):
                inst, pt = pin.rsplit('/', 1)
                mst = g40_insts.get(inst, [''])[0]
                if pt in ('CLK', 'clk0', 'clk1'):
                    leaf_pins.add(pin)
                elif pt == 'A' and CLK_REPEATER.search(mst):
                    on = g40_terms.get(inst + '/X') or g40_terms.get(inst + '/Y')
                    if on:
                        todo.append(on)
        subtree_nets_4clk[anchor] = {'branch': mr['branch'], 'bufs': len(sbufs), 'sub_nets': sorted(seen_clk), 'leaf_pins': leaf_pins}

    def leaf_clk_root_tags(pin_name):
        return [anc for anc, d in subtree_nets_4clk.items() if pin_name in d['leaf_pins']]

    def find_pin_ancestors(pin_name, max_hops=16):
        chain = []
        cur = g40_terms.get(pin_name)
        seen = set()
        for _ in range(max_hops):
            if not cur or cur in seen:
                break
            seen.add(cur)
            drv = g40_net_drv.get(cur)
            if not drv:
                chain.append({'net': cur, 'driver': 'PORT'})
                break
            d_inst, d_pin, d_mst = drv
            chain.append({
                'net': cur, 'driver': f'{d_inst}/{d_pin}', 'master': d_mst,
                'is_t052_buf': d_inst.startswith('T052_buf_'),
                'c07_xy': [c07_comps[d_inst]['x'], c07_comps[d_inst]['y']] if d_inst in c07_comps else None,
                'g40_xy': g40_insts[d_inst][1] if d_inst in g40_insts else None,
            })
            if not (CLK_REPEATER.search(d_mst) or d_inst.startswith('T052_buf_') or '__dlclkp' in d_mst):
                break
            cur = g40_terms.get(d_inst + '/CLK') or g40_terms.get(d_inst + '/A')
        return chain

    # Top-10 leaves on worst edge nom_ss_100C_1v60:fall (sets latency_delta_max in both C600 & G40)
    corner_w, edge_w = 'nom_ss_100C_1v60', 'fall'
    base_map = base_d39[corner_w][edge_w]
    c600_map = c600_leaves[corner_w][edge_w]
    g40_map = g40_leaves[corner_w][edge_w]
    base_max = max(base_map.values())
    c600_max = max(c600_map.values())
    g40_max = max(g40_map.values())

    def build_top10_abs(cur_map):
        rows = []
        for pin, val in sorted(cur_map.items(), key=lambda kv: (-kv[1], kv[0]))[:10]:
            bval = base_map[pin]
            rows.append({
                'pin': pin,
                'cur_ns': round(val, 6),
                'base_d39_ns': round(bval, 6),
                'contrib_vs_base_max_ns': round(val - base_max, 6),
                'self_shift_vs_base_ns': round(val - bval, 6),
                'c600_ns': round(c600_map[pin], 6),
                'g40_minus_c600_ns': round(val - c600_map[pin], 6),
                'under_4clk_roots': leaf_clk_root_tags(pin),
                'g40_ancestors_top3': [x['driver'] + '(' + x.get('master', 'PORT').replace('sky130_fd_sc_hd__', '') + ')' for x in find_pin_ancestors(pin)[:4]],
            })
        return rows

    top10_c600_abs = build_top10_abs(c600_map)
    top10_g40_abs = build_top10_abs(g40_map)
    top10_g40_shift = [
        {
            'pin': pin,
            'c600_ns': round(c600_map[pin], 6),
            'g40_ns': round(g40_map[pin], 6),
            'g40_minus_c600_ns': round(g40_map[pin] - c600_map[pin], 6),
            'base_d39_ns': round(base_map[pin], 6),
            'under_4clk_roots': leaf_clk_root_tags(pin),
            'g40_ancestors_top3': [x['driver'] + '(' + x.get('master', 'PORT').replace('sky130_fd_sc_hd__', '') + ')' for x in find_pin_ancestors(pin)[:4]],
        }
        for pin in sorted(g40_map, key=lambda p: (-(g40_map[p] - c600_map[p]), p))[:10]
    ]

    # Separate excl_clk1 vs all leaves to measure SRAM clk1 vs FF clk impact
    c600_excl_clk1 = max(v for p, v in c600_map.items() if not p.endswith('/clk1')) - max(v for p, v in base_map.items() if not p.endswith('/clk1'))
    g40_excl_clk1 = max(v for p, v in g40_map.items() if not p.endswith('/clk1')) - max(v for p, v in base_map.items() if not p.endswith('/clk1'))

    # Quantify physical changes between c07 and G40 across ALL clock-tree elements
    # 1. Placement shifts of baseline clock cells (clkbuf_*, clkinv_*, max_length*, hold*, wire*, clkload*)
    all_clk_insts = {
        inst for inst, info in c07_comps.items()
        if any(tok in info['master'] for tok in ('clkbuf', 'clkinv', 'clkload'))
        or inst.startswith(('clkbuf_', 'clkload', 'hold', 'wire', 'max_length'))
    }
    moved_clk_cells = []
    resized_clk_cells = []
    for inst in sorted(all_clk_insts):
        c0 = c07_comps[inst]
        g0 = g40_insts.get(inst)
        if not g0:
            continue
        dx = abs(g0[1][0] - c0['x'])
        dy = abs(g0[1][1] - c0['y'])
        if dx or dy:
            moved_clk_cells.append({
                'inst': inst, 'master': c0['master'], 'dx_dbu': g0[1][0] - c0['x'],
                'dy_dbu': g0[1][1] - c0['y'], 'manhattan_um': round((dx + dy) / 1000.0, 3),
            })
        if g0[0] != c0['master']:
            resized_clk_cells.append({'inst': inst, 'before': c0['master'], 'after': g0[0]})

    # Trace ALL moved cells specifically on the ancestors of the top-10 worst G40 leaves
    worst_g40_pin = top10_g40_abs[0]['pin']
    worst_g40_chain = find_pin_ancestors(worst_g40_pin, max_hops=20)
    worst_c600_pin = top10_c600_abs[0]['pin']
    worst_c600_chain = find_pin_ancestors(worst_c600_pin, max_hops=20)

    # 2. Check new cells added by step 37/38/39 (post-insertion) in G40
    added_post_ins_masters = Counter()
    diodes_on_clk = []
    hold_on_clk = []
    clk_net_names = set(x['net'] for p in g40_map for x in find_pin_ancestors(p, 2)[:1])
    # Collect all nets appearing in clock ancestor chains of all 3001 leaves
    all_g40_clk_nets = set()
    for p in g40_map:
        for step in find_pin_ancestors(p, 20):
            all_g40_clk_nets.add(step['net'])
    for inst, info in g40_insts.items():
        if inst not in orig_masters and not inst.startswith('T052_buf_'):
            added_post_ins_masters[info[0]] += 1
            in_net = g40_terms.get(inst + '/A') or g40_terms.get(inst + '/DIODE')
            out_net = g40_terms.get(inst + '/X')
            if in_net in all_g40_clk_nets or out_net in all_g40_clk_nets:
                if '__diode_' in info[0]:
                    diodes_on_clk.append({'inst': inst, 'master': info[0], 'net': in_net})
                else:
                    hold_on_clk.append({'inst': inst, 'master': info[0], 'in_net': in_net, 'out_net': out_net})

    # 3. Check ALL newly inserted T052_buf_* placed on clock nets vs data nets, and overall moved non-clock instances
    total_c07_moved = 0
    total_c07_resized = 0
    for inst, c0 in c07_comps.items():
        g0 = g40_insts.get(inst)
        if g0:
            if g0[1][0] != c0['x'] or g0[1][1] != c0['y']:
                total_c07_moved += 1
            if g0[0] != c0['master']:
                total_c07_resized += 1

    # 4. GRT guide wirelength diff on all intact clock nets between c600_sim and G40
    c600_wl = m.grt_guide_wire_um(cout / 'c600_sim/sta/nom_ss_100C_1v60/fresh.guide', all_g40_clk_nets)
    g40_wl = m.grt_guide_wire_um(cout / 'sta/nom_ss_100C_1v60/fresh.guide', all_g40_clk_nets)
    wl_diffs = []
    for nn in all_g40_clk_nets:
        if nn in c600_wl and nn in g40_wl:
            diff = g40_wl[nn] - c600_wl[nn]
            wl_diffs.append({'net': nn, 'c600_wl_um': round(c600_wl[nn], 3), 'g40_wl_um': round(g40_wl[nn], 3), 'delta_um': round(diff, 3)})
    wl_diffs.sort(key=lambda x: (-abs(x['delta_um']), x['net']))

    # Check how much of the +0.251 ns worst-leaf jump happens on unbuffered clock subtrees (pure GRT competition + post-GRT/diodes) vs buffered 4 roots
    unbuf_shifts = [g40_map[p] - c600_map[p] for p in g40_map if not leaf_clk_root_tags(p)]
    buf4_shifts = [g40_map[p] - c600_map[p] for p in g40_map if leaf_clk_root_tags(p)]

    return {
        'worst_corner_edge': f'{corner_w}:{edge_w}',
        'base_d39_max_ns': round(base_max, 6),
        'c600_max_ns': round(c600_max, 6),
        'g40_max_ns': round(g40_max, 6),
        'c600_latency_delta_ns': round(c600_max - base_max, 6),
        'g40_latency_delta_ns': round(g40_max - base_max, 6),
        'g40_minus_c600_max_delta_ns': round(g40_max - c600_max, 6),
        'c600_excl_clk1_delta_ns': round(c600_excl_clk1, 6),
        'g40_excl_clk1_delta_ns': round(g40_excl_clk1, 6),
        'top10_c600_worst_leaves': top10_c600_abs,
        'top10_g40_worst_leaves': top10_g40_abs,
        'top10_g40_vs_c600_leaf_shifts': top10_g40_shift,
        'worst_g40_leaf_chain': worst_g40_chain,
        'worst_c600_leaf_chain': worst_c600_chain,
        'four_clk_root_insertion_in_g40': {k: {'branch': v['branch'], 'bufs': v['bufs'], 'leaves': len(v['leaf_pins'])} for k, v in subtree_nets_4clk.items()},
        'shift_stats_g40_minus_c600_ns': {
            'buffered_4clk_roots_count': len(buf4_shifts),
            'buffered_4clk_min_max_mean': [round(min(buf4_shifts), 6), round(max(buf4_shifts), 6), round(sum(buf4_shifts) / len(buf4_shifts), 6)],
            'unbuffered_clock_leaves_count': len(unbuf_shifts),
            'unbuffered_clock_min_max_mean': [round(min(unbuf_shifts), 6), round(max(unbuf_shifts), 6), round(sum(unbuf_shifts) / len(unbuf_shifts), 6)],
        },
        'physical_causes_c07_to_g40': {
            'total_baseline_cells_moved_by_37_39': total_c07_moved,
            'total_baseline_cells_resized_by_37_39': total_c07_resized,
            'clock_named_cells_moved_count': len(moved_clk_cells),
            'clock_named_cells_moved_top5': sorted(moved_clk_cells, key=lambda x: -x['manhattan_um'])[:5],
            'clock_named_cells_resized_count': len(resized_clk_cells),
            'clock_named_cells_resized_sample': resized_clk_cells[:10],
            'post_insertion_added_masters': dict(added_post_ins_masters),
            'diodes_added_on_clock_nets_count': len(diodes_on_clk),
            'diodes_added_on_clock_nets_sample': diodes_on_clk[:10],
            'non_diode_cells_added_on_clock_nets_count': len(hold_on_clk),
            'non_diode_cells_added_on_clock_nets_sample': hold_on_clk[:10],
            'clock_net_grt_wl_deltas_top15': wl_diffs[:15],
        },
    }


def _verify_all_hashes(home: Path, repo: Path) -> dict:
    """Verify ~/t052-fix4-protected.sha256 and ~/t052-fix4-evidence.sha256 exactly as required."""
    prot = subprocess.run(
        ['sha256sum', '-c', str(home / 't052-fix4-protected.sha256')],
        cwd=repo / 'SoC/reports/m6-l2/soc-T052',
        text=True, capture_output=True, check=True,
    )
    evid_rows = []
    for line in (home / 't052-fix4-evidence.sha256').read_text().splitlines():
        if not line.strip():
            continue
        exp, rel = line.split()
        actual = subprocess.check_output(
            f'(cd {home} && find {rel} -type f | LC_ALL=C sort | xargs sha256sum | sha256sum)',
            shell=True, text=True,
        ).split()[0][:16]
        m.require(actual == exp, f'Evidence checksum mismatch on {rel}: {actual} != {exp}')
        evid_rows.append({'rel': rel, 'expected': exp, 'actual': actual, 'ok': True})
    return {
        'protected_ok': True,
        'protected_output': prot.stdout.strip().splitlines(),
        'evidence_ok': True,
        'evidence_count': len(evid_rows),
        'evidence_rows': evid_rows,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--home', type=Path, default=Path('/home/quanpham071204'))
    p.add_argument('--repo', type=Path, default=Path('/home/quanpham071204/soc-teleport-agy-t052-fix4-A'))
    p.add_argument('--scratch', type=Path, default=Path('/home/quanpham071204/t052-fix4-A-scratch'))
    args = p.parse_args()

    home, repo, scratch = args.home.resolve(), args.repo.resolve(), args.scratch.resolve()
    cout = home / '.gemini/antigravity-cli/brain/424ce277-c4d9-4a66-9c2a-1be6bfe7d8d6/scratch/t052-fix3/container_out'
    base_r2_cl = m.read(repo / 'SoC/reports/m6-l2/soc-T052/BASE-r2/clock-leaves.json')
    base_d36_sta = home / 'soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-BASE-r2/d36/sta'
    gates_doc = m.read(repo / 'SoC/reports/m6-l2/soc-T052/gates.json')
    exceptions = set(m.read(repo / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))

    eval_root = scratch / 'eval_root'
    if eval_root.exists():
        shutil.rmtree(eval_root)
    (eval_root / 'SoC/reports/m6-l2/soc-T052').mkdir(parents=True)
    shutil.copy2(repo / 'SoC/reports/m6-l2/soc-T052/gates.json', eval_root / 'SoC/reports/m6-l2/soc-T052/gates.json')

    scored = []
    for vid in VARIANTS_ORDER:
        vdir = scratch / 'variants' / vid
        if not (vdir / 'variant_run_summary.json').is_file():
            continue
        scored.append(_eval_variant_with_measure_t052(
            vdir, repo, eval_root, gates_doc,
            base_r2_cl['d39'], base_r2_cl['d36'], base_d36_sta, exceptions,
        ))

    selection = _select_winner(scored)
    decomp = _decompose_g40_vs_c600(repo, cout)
    hashes = _verify_all_hashes(home, repo)

    out = {
        'census_summary': {
            k: v for k, v in m.read(scratch / 'clock_census_d36.json').items()
            if k != 'top_25_by_wl'
        },
        'variants_scored': scored,
        'selection': selection,
        'task3_decomposition': decomp,
        'hash_verification': hashes,
    }
    m.write(scratch / 'fix4_a_evaluation.json', out)
    print(json.dumps({
        'variants_count': len(scored),
        'selection': selection,
        'c600_vs_g40': {
            'c600_delta': decomp['c600_latency_delta_ns'],
            'g40_delta': decomp['g40_latency_delta_ns'],
            'jump': decomp['g40_minus_c600_max_delta_ns'],
            'c600_excl_clk1': decomp['c600_excl_clk1_delta_ns'],
            'g40_excl_clk1': decomp['g40_excl_clk1_delta_ns'],
        },
        'protected_ok': hashes['protected_ok'],
        'evidence_count': hashes['evidence_count'],
    }, indent=2))


if __name__ == '__main__':
    main()
