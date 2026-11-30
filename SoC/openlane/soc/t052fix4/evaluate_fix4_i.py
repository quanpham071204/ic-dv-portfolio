#!/usr/bin/env python3
"""Host-side evaluator for T052-fix4-I: scores K1 + G40_320 against G40 gates, L70, K1 clock delta, and hash invariants."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

_THIS_DIR = str(Path(__file__).resolve().parent)
_SOC_DIR = str(Path(__file__).resolve().parents[1])
for p in (_THIS_DIR, _SOC_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import measure_t052 as m  # noqa: E402
from evaluate_fix4_a import _verify_all_hashes  # noqa: E402

CORNERS_NOM = ('nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95')
STA_RPTS = (
    'min', 'max', 'checks', 'resetn-min', 'resetn-max',
    'bank5_launch-min', 'bank5_launch-max', 'bank5_capture-min', 'bank5_capture-max',
    'macro-min', 'macro-max',
)
REPEATER_RE = re.compile(r'__(?:buf|clkbuf|clkinv|inv|dlymetal\w*|dlygate\w*)_\d+$')


def _map_container_path(raw_path: str, run_dir: Path, scratch: Path, pdk_root: Path, repo: Path) -> Path:
    if raw_path.startswith('/out/'):
        return run_dir / raw_path[len('/out/'):]
    if raw_path.startswith('/scratch_in/'):
        return scratch / raw_path[len('/scratch_in/'):]
    if raw_path.startswith('/pdk/'):
        return pdk_root / raw_path[len('/pdk/'):]
    if raw_path.startswith('/work/'):
        return repo / 'SoC' / raw_path[len('/work/'):]
    return Path(raw_path)


def _verify_markers_and_worker_hashes(run_dir: Path, home: Path, scratch: Path, repo: Path, input_hashes: dict) -> dict:
    """Measure marker_hash_errors FOR REAL across all 33 STA reports and all worker source_hashes."""
    pdk_root = home / 'm6-pdk'
    single_marker_errs = 0
    source_hash_errs = 0
    pdk_hash_mismatches = 0
    checked_reports = 0
    checked_worker_hashes = 0
    missing_required_keys = []
    mismatches = []

    for c in CORNERS_NOM:
        cdir = run_dir / 'sta' / c
        wdoc = m.read(cdir / 'worker.json')
        m.require(wdoc.get('complete') == 'T052_COMPLETE', f'Incomplete STA worker on {c}')
        sh = wdoc.get('source_hashes') or {}
        req_out = (
            [f'/out/sta/{c}/{r}.rpt' for r in STA_RPTS]
            + [f'/out/sta/{c}/leaves.tsv', f'/out/sta/{c}/annotation-context.json', f'/out/sta/{c}/fresh.guide']
            + [f'/out/40-soc-insertchannelwaypoints/soc_top.{ext}' for ext in ('odb', 'def', 'nl.v', 'pnl.v', 'sdc')]
        )
        if c == 'nom_ss_100C_1v60':
            req_out.append(f'/out/sta/{c}/segments.json')
        for rk in req_out:
            if rk not in sh:
                missing_required_keys.append(rk)
                source_hash_errs += 1
        for r in STA_RPTS:
            rp = cdir / f'{r}.rpt'
            checked_reports += 1
            try:
                m.require_single_marker(rp.read_text(encoding='utf-8'), rp)
            except ValueError as exc:
                single_marker_errs += 1
                mismatches.append({'type': 'single_marker', 'path': str(rp), 'error': str(exc)})
        for k, exp_sha in sh.items():
            hp = _map_container_path(k, run_dir, scratch, pdk_root, repo)
            checked_worker_hashes += 1
            if not hp.is_file() or m.sha(hp) != exp_sha:
                source_hash_errs += 1
                mismatches.append({'type': 'sta_source_hash', 'corner': c, 'key': k, 'path': str(hp)})
            if k.startswith('/pdk/') and k in input_hashes and input_hashes[k] != exp_sha:
                pdk_hash_mismatches += 1
                mismatches.append({'type': 'pdk_input_hash', 'key': k})

    aud_doc = m.read(run_dir / 'audits/openroad-resizertimingpostgrt/worker.json')
    for k, exp_sha in (aud_doc.get('source_hashes') or {}).items():
        hp = _map_container_path(k, run_dir, scratch, pdk_root, repo)
        checked_worker_hashes += 1
        if not hp.is_file() or m.sha(hp) != exp_sha:
            source_hash_errs += 1
            mismatches.append({'type': 'audit_source_hash', 'key': k, 'path': str(hp)})
        if k.startswith('/pdk/') and k in input_hashes and input_hashes[k] != exp_sha:
            pdk_hash_mismatches += 1
            mismatches.append({'type': 'audit_pdk_input_hash', 'key': k})

    return {
        'checked_reports': checked_reports,
        'checked_worker_hashes': checked_worker_hashes,
        'single_marker_errors': single_marker_errs,
        'source_hash_errors': source_hash_errs,
        'pdk_input_hash_mismatches': pdk_hash_mismatches,
        'marker_hash_errors': single_marker_errs + source_hash_errs + pdk_hash_mismatches,
        'missing_required_keys': missing_required_keys,
        'mismatches': mismatches[:20],
    }


def _trace_four_root_leaves(k1_spec: dict, terminal_nets: dict, instances: dict, sink_universe: set[str]) -> dict[str, set[str]]:
    """Trace functional clock sink leaves downstream of the 4 K1 clock-clone root groups."""
    net_to_pins = defaultdict(list)
    for pn, nn in terminal_nets.items():
        if nn is not None:
            net_to_pins[nn].append(pn)

    by_root = defaultdict(set)
    for cell_rec in k1_spec['cells']:
        rg = cell_rec['root_group']
        todo = [m.norm(cell_rec['child_net'])]
        seen = set()
        while todo:
            nn = todo.pop()
            if nn in seen:
                continue
            seen.add(nn)
            for pin in net_to_pins.get(nn, ()):
                if pin in sink_universe:
                    by_root[rg].add(pin)
                inst_n, port = pin.rsplit('/', 1)
                obs = instances.get(inst_n)
                mst = obs[0] if obs else ''
                if port == 'A' and REPEATER_RE.search(mst):
                    out_net = terminal_nets.get(inst_n + '/X') or terminal_nets.get(inst_n + '/Y')
                    if out_net:
                        todo.append(out_net)
    return dict(by_root)


def _trace_all_clock_tree_cells(k1_tn: dict, k1_insts: dict, k1_clock_map: dict) -> tuple[set[str], set[str]]:
    """Trace every clock driver/repeater/load cell reachable from top port clk (including wire*/max_length*)."""
    net_pins = defaultdict(list)
    for pn, nn in k1_tn.items():
        if nn is not None:
            net_pins[nn].append(pn)

    todo = ['clk']
    visited_nets = set()
    traced_cells = set()
    wire_maxlen_cells = set()
    while todo:
        nn = todo.pop()
        if nn in visited_nets:
            continue
        visited_nets.add(nn)
        for pn in net_pins.get(nn, ()):
            inst_n, port = pn.rsplit('/', 1)
            mst = k1_insts.get(inst_n, [''])[0]
            is_clk_driver = (
                port == 'A'
                and bool(re.search(r'(?:clkbuf|clkinv|buf|inv|dly\w*)_\d+$', mst))
            )
            if is_clk_driver or inst_n.startswith('clkload') or inst_n in k1_clock_map:
                traced_cells.add(inst_n)
                if inst_n.startswith(('wire', 'max_length')):
                    wire_maxlen_cells.add(inst_n)
                out_n = k1_tn.get(inst_n + '/X') or k1_tn.get(inst_n + '/Y')
                if out_n:
                    todo.append(out_n)
    return traced_cells, wire_maxlen_cells


def _evaluate_l70_and_equiv(run_dir: Path, scratch: Path, k1_aud: dict, k1_ins: dict, k1_spec: dict, ins: dict, aud: dict, whitelist: dict, d36_equiv: dict) -> dict:
    """Verify L70 placement/orient/status/master invariance across all K1 cells + 971 clock cells + halo + equiv."""
    k1_insts = {m.norm(k): v for k, v in k1_aud['instances'].items()}
    i_insts = {m.norm(k): v for k, v in aud['instances'].items()}
    swapped_map = {m.norm(s['instance']): s for s in ins.get('swaps', [])}
    allowed_swaps = {m.norm(w['pin'].rsplit('/', 1)[0]) for w in whitelist['logic']} - {'_22312_'}
    k1_clock_map = {m.norm(c['instance']): c for c in k1_spec['cells']}
    k1_tn = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in k1_aud['terminal_nets'].items()}
    traced_clock_cells, wire_maxlen_clock_cells = _trace_all_clock_tree_cells(k1_tn, k1_insts, k1_clock_map)

    new_g40_bufs = {m.norm(b['instance']) for b in ins['buffers']}
    extra_unexpected = sorted(set(i_insts) - set(k1_insts) - new_g40_bufs)
    missing_from_k1 = sorted(set(k1_insts) - set(i_insts))
    disallowed_swaps = sorted(set(swapped_map) - allowed_swaps)

    i_term_nets = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in aud['terminal_nets'].items()}
    i_net_pins = defaultdict(list)
    for pn, nn in i_term_nets.items():
        if nn is not None:
            i_net_pins[nn].append(pn)

    k1_clock_diffs = []
    traced_clock_tree_diffs = []
    all_clock_diffs = []
    wire_maxlen_clock_diffs = []
    all_clock_checked = 0
    non_swapped_diffs = []

    for inst_n, k1_val in k1_insts.items():
        if inst_n in swapped_map:
            continue
        i_val = i_insts.get(inst_n)
        changed = (i_val != k1_val)
        if changed:
            non_swapped_diffs.append({'instance': inst_n, 'k1': k1_val, 'i': i_val})
        if inst_n in traced_clock_cells and changed:
            traced_clock_tree_diffs.append({'instance': inst_n, 'k1': k1_val, 'i': i_val})
        is_clk = (
            inst_n in traced_clock_cells
            or inst_n in k1_clock_map
            or '__clk' in k1_val[0]
            or inst_n.startswith(('clkbuf_', 'clkinv_', 'clkload', 'T052_clone_'))
        )
        if is_clk:
            all_clock_checked += 1
        if is_clk and changed:
            diff_rec = {'instance': inst_n, 'k1': k1_val, 'i': i_val}
            all_clock_diffs.append(diff_rec)
            if inst_n in wire_maxlen_clock_cells:
                wire_maxlen_clock_diffs.append(diff_rec)
        if inst_n in k1_clock_map:
            c_rec = k1_clock_map[inst_n]
            exp_val = [c_rec['master'], [c_rec['location']['x'], c_rec['location']['y']], c_rec['location']['orient'], c_rec['location']['placement_status']]
            if i_val != exp_val:
                k1_clock_diffs.append({'instance': inst_n, 'reason': 'attr_mismatch', 'expected': exp_val, 'observed': i_val})
            pnet_obs = i_term_nets.get(inst_n + '/A')
            cnet_obs = i_term_nets.get(inst_n + '/X')
            if pnet_obs != m.norm(c_rec['parent_net']) or cnet_obs != m.norm(c_rec['child_net']):
                k1_clock_diffs.append({'instance': inst_n, 'reason': 'net_mismatch', 'pnet': pnet_obs, 'cnet': cnet_obs})
            cnet_loads = sorted(p for p in i_net_pins.get(m.norm(c_rec['child_net']), ()) if p != inst_n + '/X')
            if cnet_loads != sorted(m.norm(x) for x in c_rec['loads']):
                k1_clock_diffs.append({'instance': inst_n, 'reason': 'loads_mismatch', 'expected_n': len(c_rec['loads']), 'observed_n': len(cnet_loads)})

    swap_verified = []
    for inst_n, sw in swapped_map.items():
        i_val = i_insts.get(inst_n)
        swap_verified.append({
            'instance': inst_n,
            'before': sw['before'],
            'after': sw['after'],
            'audit_master': i_val[0] if i_val else None,
            'site_xy': [sw['site']['x'], sw['site']['y']],
            'audit_xy': i_val[1] if i_val else None,
            'audit_status': i_val[3] if i_val else None,
            'match': bool(i_val and i_val[0] == sw['after'] and i_val[1] == [sw['site']['x'], sw['site']['y']] and i_val[2] == sw['site']['orient'] and i_val[3] == 'FIRM'),
        })

    # Verify macro halo policy directly from inserted buffer bboxes in live DB/audit vs 16 SRAM macros
    opts = ins.get('fix4_options', {})
    exp_macro_halo = float(opts.get('macro_halo_um', 20.0))
    exp_other_halo = float(opts.get('other_groups_halo_um', 20.0))
    macro_boxes_aud = []
    for _mn, mval in i_insts.items():
        if mval[0] == 'sky130_sram_2kbyte_1rw1r_32x512_8':
            mx, my = mval[1]
            macro_boxes_aud.append([mx, my, mx + 683100, my + 416540])
    macro_clr_list, other_clr_list, halo_violations = [], [], []
    for b in ins['buffers']:
        bx0, by0, bx1, by1 = b['site']['bbox']
        b_inst = m.norm(b['instance'])
        min_clr_um = min(max(max(mx0 - bx1, 0, bx0 - mx1), max(my0 - by1, 0, by0 - my1)) for mx0, my0, mx1, my1 in macro_boxes_aud) / 1000.0
        if b.get('root_group') == 'macro_output':
            macro_clr_list.append(min_clr_um)
            if min_clr_um < exp_macro_halo - 1e-6:
                halo_violations.append({'instance': b_inst, 'group': 'macro_output', 'clr_um': min_clr_um, 'limit_um': exp_macro_halo})
        else:
            other_clr_list.append(min_clr_um)
            if min_clr_um < exp_other_halo - 1e-6:
                halo_violations.append({'instance': b_inst, 'group': b.get('root_group'), 'clr_um': min_clr_um, 'limit_um': exp_other_halo})

    eq_vs_k1 = (ins['before_partition'] == ins['after_contracted_partition'] == aud['contracted_partition'])
    eq_vs_d36 = (d36_equiv['contracted_partition'] == k1_ins['before_partition'] == k1_aud['contracted_partition'])
    l70_internal = ins.get('l70_invariant', {})

    l70_pass = (
        not k1_clock_diffs
        and not traced_clock_tree_diffs
        and not all_clock_diffs
        and not wire_maxlen_clock_diffs
        and not non_swapped_diffs
        and not extra_unexpected
        and not missing_from_k1
        and not disallowed_swaps
        and not halo_violations
        and len(ins.get('evictions', ())) == 0
        and all(x['match'] for x in swap_verified)
        and l70_internal.get('k1_clock_diffs') == 0
        and l70_internal.get('baseline_non_swapped_diffs') == 0
    )

    return {
        'l70_pass': l70_pass,
        'k1_total_instances': len(k1_insts),
        'i_total_instances': len(i_insts),
        'g40_buffers_count': len(new_g40_bufs),
        'swaps_count': len(swapped_map),
        'disallowed_swaps': disallowed_swaps,
        'swaps_verified_all': all(x['match'] for x in swap_verified),
        'swaps_detail': swap_verified,
        'non_swapped_checked': len(k1_insts) - len(swapped_map),
        'non_swapped_diffs_count': len(non_swapped_diffs),
        'k1_clock_cells_checked': len(k1_clock_map),
        'k1_clock_diffs_count': len(k1_clock_diffs),
        'all_clock_cells_checked': all_clock_checked,
        'traced_clock_tree_cells_count': len(traced_clock_cells),
        'traced_clock_tree_diffs_count': len(traced_clock_tree_diffs),
        'wire_max_length_clock_cells_checked': len(wire_maxlen_clock_cells),
        'wire_max_length_clock_cells': sorted(wire_maxlen_clock_cells),
        'wire_max_length_clock_diffs_count': len(wire_maxlen_clock_diffs),
        'all_clock_diffs_count': len(all_clock_diffs),
        'halo_macro_output_min_um': round(min(macro_clr_list), 3) if macro_clr_list else None,
        'halo_other_buffers_min_um': round(min(other_clr_list), 3) if other_clr_list else None,
        'halo_violations': halo_violations,
        'extra_unexpected_insts': extra_unexpected,
        'missing_from_k1_insts': missing_from_k1,
        'dont_touch_diffs_internal': l70_internal.get('baseline_non_swapped_diffs'),
        'equiv_i_to_k1': eq_vs_k1,
        'equiv_i_to_d36': eq_vs_d36,
        'equivalence_errors': 0 if (eq_vs_k1 and eq_vs_d36) else 1,
        'k1_raw_partition': ins['before_partition'],
        'i_contracted_to_k1_partition': aud['contracted_partition'],
        'k1_d36_contracted_partition': k1_ins['before_partition'],
        'i_contracted_to_d36_partition': d36_equiv['contracted_partition'],
        'sample_diffs': (k1_clock_diffs + non_swapped_diffs + wire_maxlen_clock_diffs)[:10],
    }


def _evaluate_grt_violations_and_worsened(run_dir: Path, k1_dir: Path, base_d39_sta: Path, base_d36_sta: Path, exceptions: set[str], aud: dict, k1_aud: dict) -> dict:
    """Compare GRT checks across I vs K1, d39, d36, including pre-existing K1 violating pins."""
    i_chk = {c: m.checks(run_dir / 'sta' / c / 'checks.rpt', 'T052_COMPLETE') for c in CORNERS_NOM}
    k1_chk = {c: m.checks(k1_dir / 'sta' / c / 'checks.rpt', 'T052_COMPLETE') for c in CORNERS_NOM}
    d39_chk = {c: m.checks(base_d39_sta / c / 'checks.rpt', 'ANY_COMPLETE') for c in CORNERS_NOM}
    d36_chk = {c: m.checks(base_d36_sta / c / 'checks.rpt', 'ANY_COMPLETE') for c in CORNERS_NOM}

    def row_net_map(a_doc):
        tn = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in a_doc['terminal_nets'].items()}
        return tn

    i_tn = row_net_map(aud)
    k1_tn = row_net_map(k1_aud)

    def summarize_new(cur_map, old_map):
        new_non_ex = sorted(m.violations(cur_map, exceptions) - m.violations(old_map, exceptions))
        cur_raw = {(c, kind, pin) for c, rows in cur_map.items() for (kind, pin), r in rows.items() if r['violated']}
        old_raw = {(c, kind, pin) for c, rows in old_map.items() for (kind, pin), r in rows.items() if r['violated']}
        new_raw = sorted(cur_raw - old_raw)
        details = []
        for c, kind, pin in new_non_ex:
            cr = cur_map[c][(kind, pin)]
            orow = old_map[c].get((kind, pin))
            details.append({
                'corner': c, 'kind': kind, 'pin': pin, 'net': i_tn.get(pin),
                'limit': float(cr['limit']), 'cur_actual': float(cr['actual']),
                'old_actual': float(orow['actual']) if orow else None,
            })
        return {
            'new_non_exception_count': len(new_non_ex),
            'new_raw_including_exceptions_count': len(new_raw),
            'new_non_exception_details': details,
            'new_raw_pins': [list(x) for x in new_raw[:30]],
        }

    # Compare every K1-violated pin (including 208 exceptions.json SRAM pins) against I
    pre_rows = []
    worsened_gt_0 = 0
    worsened_gt_1e6 = 0
    improved_gt_1e6 = 0
    unchanged = 0
    resolved_in_i = 0
    uncomparable = 0
    for c in CORNERS_NOM:
        for (kind, pin), k1_r in k1_chk[c].items():
            if not k1_r['violated']:
                continue
            i_r = i_chk[c].get((kind, pin))
            in_exc = (kind == 'slew' and pin in exceptions)
            if i_r is None:
                resolved_in_i += 1
                pre_rows.append({
                    'corner': c, 'kind': kind, 'pin': pin, 'in_exceptions': in_exc,
                    'k1_net': k1_tn.get(pin), 'i_net': i_tn.get(pin),
                    'limit': float(k1_r['limit']), 'k1_actual': float(k1_r['actual']),
                    'i_actual': None, 'delta': None, 'status': 'resolved_in_I',
                })
                continue
            delta = float(i_r['actual']) - float(k1_r['actual'])
            if delta > 0:
                worsened_gt_0 += 1
            if delta > 1e-6:
                worsened_gt_1e6 += 1
                st = 'worsened'
            elif delta < -1e-6:
                improved_gt_1e6 += 1
                st = 'improved'
            else:
                unchanged += 1
                st = 'unchanged'
            pre_rows.append({
                'corner': c, 'kind': kind, 'pin': pin, 'in_exceptions': in_exc,
                'k1_net': k1_tn.get(pin), 'i_net': i_tn.get(pin),
                'limit': float(k1_r['limit']), 'k1_actual': round(float(k1_r['actual']), 9),
                'i_actual': round(float(i_r['actual']), 9), 'delta': round(delta, 9), 'delta_raw': delta, 'status': st,
            })

    comparable_deltas = [r['delta_raw'] for r in pre_rows if r.get('delta_raw') is not None]
    worsened_sorted = sorted([r for r in pre_rows if r.get('delta_raw') is not None], key=lambda r: (-r['delta_raw'], r['pin']))
    worsened_gt_0_list = [r for r in worsened_sorted if r['delta_raw'] > 0]
    worsened_gt_1e6_list = [r for r in worsened_sorted if r['delta_raw'] > 1e-6]

    # Track net9130 and _15276_ wirelength & slews across d36 -> K1 -> I
    i_guide_ss = m.grt_guide_wire_um(run_dir / 'sta/nom_ss_100C_1v60/fresh.guide', {'net9130', '_15276_'})
    k1_guide_ss = m.grt_guide_wire_um(k1_dir / 'sta/nom_ss_100C_1v60/fresh.guide', {'net9130', '_15276_'})
    d36_guide_ss = m.grt_guide_wire_um(base_d36_sta / 'nom_ss_100C_1v60/fresh.guide', {'net9130', '_15276_'})
    k1_seg_doc = m.read(k1_dir / 'clock_segments_ss/clock_segments.json')
    i_seg_doc = m.read(run_dir / 'clock_segments_ss/clock_segments.json')

    return {
        'vs_k1': summarize_new(i_chk, k1_chk),
        'vs_base_d39': summarize_new(i_chk, d39_chk),
        'vs_base_d36': summarize_new(i_chk, d36_chk),
        'k1_preexisting_violations_delta': {
            'total_k1_violating_rows': len(pre_rows),
            'worsened_gt_0_count': worsened_gt_0,
            'worsened_gt_1e6_count': worsened_gt_1e6,
            'improved_gt_1e6_count': improved_gt_1e6,
            'unchanged_count': unchanged,
            'resolved_in_i_count': resolved_in_i,
            'uncomparable_count': uncomparable,
            'min_delta_ns': round(min(comparable_deltas), 6) if comparable_deltas else None,
            'max_delta_ns': round(max(comparable_deltas), 6) if comparable_deltas else None,
            'all_worsened_gt_0': worsened_gt_0_list,
            'all_worsened_gt_1e6': worsened_gt_1e6_list,
            'top15_worsened': worsened_sorted[:15],
        },
        'tracked_nets': {
            'net9130_wl_um': {
                'd36': d36_guide_ss.get('net9130'),
                'K1': k1_guide_ss.get('net9130'),
                'I': i_guide_ss.get('net9130'),
            },
            '_15276_': {
                'd36_wl_um': d36_guide_ss.get('_15276_'),
                'K1_wl_um': k1_guide_ss.get('_15276_'),
                'I_wl_um': i_guide_ss.get('_15276_'),
                'K1_extra_slews_ns': k1_seg_doc.get('extra_data_slews_ns'),
                'I_extra_slews_ns': {k: round(v, 6) if v is not None else None for k, v in i_seg_doc.get('extra_data_slews_ns', {}).items()},
            },
        },
    }


def _evaluate_clock_deltas(run_dir: Path, k1_dir: Path, base_r2_leaves: dict, k1_spec: dict, aud: dict, k1_aud: dict) -> dict:
    """Measure timing, clock delta vs BASE-r2 d39, and clock delta vs K1 partitioned by 4 roots vs outside."""
    leaves_i, leaves_k1 = {}, {}
    setup, hold = {}, {}
    for c in CORNERS_NOM:
        cdir = run_dir / 'sta' / c
        setup[c] = min(m.slack(cdir / (s + '.rpt')) for s in ('max', 'resetn-max', 'bank5_launch-max', 'bank5_capture-max', 'macro-max'))
        hold[c] = min(m.slack(cdir / (s + '.rpt')) for s in ('min', 'resetn-min', 'bank5_launch-min', 'bank5_capture-min', 'macro-min'))
        with (cdir / 'leaves.tsv').open() as fh:
            leaves_i[c] = list(csv.DictReader(fh, delimiter='\t'))
        with (k1_dir / 'sta' / c / 'leaves.tsv').open() as fh:
            leaves_k1[c] = list(csv.DictReader(fh, delimiter='\t'))

    i_tn = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in aud['terminal_nets'].items()}
    i_insts = {m.norm(k): v for k, v in aud['instances'].items()}
    k1_tn = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in k1_aud['terminal_nets'].items()}
    k1_insts = {m.norm(k): v for k, v in k1_aud['instances'].items()}
    universe = {x['pin'] for x in leaves_i['nom_ss_100C_1v60']}

    roots_map_i = _trace_four_root_leaves(k1_spec, i_tn, i_insts, universe)
    roots_map_k1 = _trace_four_root_leaves(k1_spec, k1_tn, k1_insts, universe)
    m.require(roots_map_i == roots_map_k1, '4-root clock leaf membership drifted between K1 and I')
    inside_4 = set().union(*roots_map_i.values())
    outside_4 = universe - inside_4

    lat_d39, skew_d39, lat_d36, skew_d36, lat_k1, skew_k1 = [], [], [], [], [], []
    nom_ss_max, ss_3c_max, tt_rise = [], [], []
    per_corner_edge = {}

    leaf_deltas_outside = []
    leaf_deltas_inside = []
    leaf_deltas_all_k1 = []
    leaf_deltas_all_d39 = []
    leaf_deltas_all_d36 = []

    base_d39 = base_r2_leaves['d39']
    base_d36 = base_r2_leaves['d36']
    for c in CORNERS_NOM:
        for edge in ('rise', 'fall'):
            cur = {x['pin']: m.finite(float(x['latency_ns'])) for x in leaves_i[c] if x['edge'] == edge}
            k1m = {x['pin']: m.finite(float(x['latency_ns'])) for x in leaves_k1[c] if x['edge'] == edge}
            d39m = base_d39[c][edge]
            d36m = base_d36[c][edge]
            m.require(set(cur) == set(k1m) == set(d39m) == set(d36m) == universe, f'Clock sink set mismatch on {c}/{edge}')
            ld39 = max(cur.values()) - max(d39m.values())
            sd39 = (max(cur.values()) - min(cur.values())) - (max(d39m.values()) - min(d39m.values()))
            ld36 = max(cur.values()) - max(d36m.values())
            sd36 = (max(cur.values()) - min(cur.values())) - (max(d36m.values()) - min(d36m.values()))
            ldk1 = max(cur.values()) - max(k1m.values())
            sdk1 = (max(cur.values()) - min(cur.values())) - (max(k1m.values()) - min(k1m.values()))
            lat_d39.append(ld39)
            skew_d39.append(sd39)
            lat_d36.append(ld36)
            skew_d36.append(sd36)
            lat_k1.append(ldk1)
            skew_k1.append(sdk1)
            if '_ss_' in c:
                ss_3c_max.append(max(cur.values()))
            if c == 'nom_ss_100C_1v60':
                nom_ss_max.append(max(cur.values()))
            if c == 'nom_tt_025C_1v80' and edge == 'rise':
                tt_rise.append(max(cur.values()))
            out_diffs = [cur[p] - k1m[p] for p in outside_4]
            in_diffs = [cur[p] - k1m[p] for p in inside_4]
            per_corner_edge[f'{c}:{edge}'] = {
                'cur_max_ns': round(max(cur.values()), 6),
                'cur_min_ns': round(min(cur.values()), 6),
                'vs_d39_latency_delta_ns': round(ld39, 6),
                'vs_d39_skew_delta_ns': round(sd39, 6),
                'vs_d36_latency_delta_ns': round(ld36, 6),
                'vs_d36_skew_delta_ns': round(sd36, 6),
                'vs_k1_latency_delta_ns': round(ldk1, 6),
                'vs_k1_skew_delta_ns': round(sdk1, 6),
                'outside_4roots_min_max_abs_delta_ns': [round(min(out_diffs), 6), round(max(out_diffs), 6), round(max(abs(d) for d in out_diffs), 6)],
                'inside_4roots_min_max_abs_delta_ns': [round(min(in_diffs), 6), round(max(in_diffs), 6), round(max(abs(d) for d in in_diffs), 6)],
            }
            for p in universe:
                dk1 = cur[p] - k1m[p]
                dd39 = cur[p] - d39m[p]
                dd36 = cur[p] - d36m[p]
                row = {
                    'corner': c, 'edge': edge, 'pin': p, 'net': i_tn.get(p),
                    'in_4_roots': p in inside_4,
                    'root_groups': [rg for rg, ps in roots_map_i.items() if p in ps],
                    'i_ns': round(cur[p], 6), 'k1_ns': round(k1m[p], 6), 'd39_ns': round(d39m[p], 6), 'd36_ns': round(d36m[p], 6),
                    'delta_vs_k1_ns': round(dk1, 6), 'abs_delta_vs_k1_ns': round(abs(dk1), 6),
                    'delta_vs_d39_ns': round(dd39, 6), 'abs_delta_vs_d39_ns': round(abs(dd39), 6),
                    'delta_vs_d36_ns': round(dd36, 6), 'abs_delta_vs_d36_ns': round(abs(dd36), 6),
                }
                leaf_deltas_all_k1.append(row)
                leaf_deltas_all_d39.append(row)
                leaf_deltas_all_d36.append(row)
                if p in inside_4:
                    leaf_deltas_inside.append(row)
                else:
                    leaf_deltas_outside.append(row)

    # Top-10 distinct pins ordered by max |delta| across corners/edges (for K1, d39, and d36)
    def top10_pins(rows, key_field):
        best_by_pin = {}
        for r in rows:
            prev = best_by_pin.get(r['pin'])
            if prev is None or r[key_field] > prev[key_field]:
                best_by_pin[r['pin']] = r
        return sorted(best_by_pin.values(), key=lambda r: (-r[key_field], r['pin']))[:10]

    max_abs_out = max(r['abs_delta_vs_k1_ns'] for r in leaf_deltas_outside)
    max_abs_in = max(r['abs_delta_vs_k1_ns'] for r in leaf_deltas_inside)

    return {
        'setup_min_ns': round(min(setup.values()), 6),
        'hold_min_ns': round(min(hold.values()), 6),
        'tt_setup_ns': round(setup['nom_tt_025C_1v80'], 6),
        'tt_hold_ns': round(hold['nom_tt_025C_1v80'], 6),
        'ff_hold_ns': round(hold['nom_ff_n40C_1v95'], 6),
        'ss_resetn_hold_ns': round(m.slack(run_dir / 'sta/nom_ss_100C_1v60/resetn-min.rpt'), 6),
        'tt_rise_latency_ns': round(max(tt_rise), 6),
        'nom_ss_leaf_latency_max_ns': round(max(nom_ss_max), 6),
        'ss_leaf_latency_max_3corner_grt_ns': round(max(ss_3c_max), 6),
        'ss_leaf_latency_max_rcx9_ns': None,
        'latency_delta_max_vs_d39_ns': round(max(lat_d39), 6),
        'skew_delta_max_vs_d39_ns': round(max(skew_d39), 6),
        'latency_delta_max_vs_d36_ns': round(max(lat_d36), 6),
        'skew_delta_max_vs_d36_ns': round(max(skew_d36), 6),
        'latency_delta_max_vs_k1_ns': round(max(lat_k1), 6),
        'skew_delta_max_vs_k1_ns': round(max(skew_k1), 6),
        'total_leaves': len(universe),
        'leaves_inside_4roots_count': len(inside_4),
        'leaves_outside_4roots_count': len(outside_4),
        'four_root_leaf_counts': {rg: len(ps) for rg, ps in sorted(roots_map_i.items())},
        'outside_4roots_max_abs_delta_vs_k1_ns': round(max_abs_out, 6),
        'outside_4roots_pass_le_003': (max_abs_out <= 0.03),
        'inside_4roots_max_abs_delta_vs_k1_ns': round(max_abs_in, 6),
        'per_corner_edge': per_corner_edge,
        'top10_leaves_changed_vs_k1_all': top10_pins(leaf_deltas_all_k1, 'abs_delta_vs_k1_ns'),
        'top10_leaves_changed_vs_k1_outside_4roots': top10_pins(leaf_deltas_outside, 'abs_delta_vs_k1_ns'),
        'top10_leaves_changed_vs_d39_all': top10_pins(leaf_deltas_all_d39, 'abs_delta_vs_d39_ns'),
        'top10_leaves_changed_vs_d36_all': top10_pins(leaf_deltas_all_d36, 'abs_delta_vs_d36_ns'),
    }


def _evaluate_zero_margin_residual(run_dir: Path, repo: Path, exceptions: set[str], ins: dict, aud: dict, k1_spec: dict, l70_res: dict) -> dict:
    """Compute separate zero-margin residual lower bound (evaluate_fix4_b style, NOT measure_t052.model())."""
    manifest = m.read(repo / 'SoC/reports/m6-l2/soc-T052/manifest-324.json')
    whitelist = m.read(repo / 'SoC/reports/m6-l2/soc-T052/whitelist.json')
    sta_dir = run_dir / 'sta'
    cur_chk = {c: m.checks(sta_dir / c / 'checks.rpt', 'T052_COMPLETE') for c in CORNERS_NOM}
    g40_nom_ss_v = m.violations({'nom_ss_100C_1v60': cur_chk['nom_ss_100C_1v60']}, exceptions)
    g40_v_by_pin = defaultdict(set)
    for _c, kind, pin in g40_nom_ss_v:
        g40_v_by_pin[pin].add(kind)

    terminal_nets = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in aud['terminal_nets'].items()}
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
    clk_seg_doc = m.read(run_dir / 'clock_segments_ss/clock_segments.json')
    clk_parent_by_root = {s['root_group']: s for s in clk_seg_doc['parent_segments']}
    clk_child_by_root = defaultdict(list)
    for s in clk_seg_doc['segments']:
        clk_child_by_root[s['root_group']].append(s)

    base_max_ss = m.checks(repo / 'SoC/reports/m6-l2/soc-T042/attempt-d/sta/max_ss_100C_1v60/checks.rpt', None)
    base_d42_v = m.violations({'max_ss_100C_1v60': base_max_ss}, exceptions)
    base_repro_slew = {p for _c, k, p in base_d42_v if k == 'slew'}
    base_repro_cap = {p for _c, k, p in base_d42_v if k == 'cap'}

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
    macro_stubs_um, macro_caps_pf = [], []
    macro_group_items = defaultdict(list)
    buf_by_in = {m.norm(b['input_net']): b for b in buffers}
    dl_max_wl, dl_max_slew, dl_max_cap = 0.0, 0.0, 0.0
    dl_gt680 = dl_gt640 = dl_gt600 = 0
    macro_pass_25 = macro_pass_cap = 0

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

    for row in manifest['nets']:
        anchor = row['net']
        grp = row['group']
        base_s = len(row['violations_max_ss']['slew'])
        base_c = len(row['violations_max_ss']['cap'])
        drv_inst = row['driver']['pin'].rsplit('/', 1)[0]
        root_swaps = [swaps_by_inst[drv_inst]] if drv_inst in swaps_by_inst else []

        if grp == 'clock':
            c_child_segs = clk_child_by_root[anchor]
            p_seg = clk_parent_by_root['parent:' + anchor]
            c_nets = {m.norm(s['net']) for s in c_child_segs}
            clk_pins = {pn for pn, nn in terminal_nets.items() if nn in c_nets}
            all_subtree_pins.update(clk_pins)
            grt_s = sum(1 for p in clk_pins if 'slew' in g40_v_by_pin.get(p, ()))
            grt_c = sum(1 for p in clk_pins if 'cap' in g40_v_by_pin.get(p, ()))
            errs = []
            if l70_res['k1_clock_diffs_count'] != 0:
                errs.append('L70 clock diff')
            if p_seg['violated_rows']:
                errs.append('parent GRT viol')
            p_lim = min(0.16, 0.8 * min(0.20, float(p_seg['liberty_limit_pf'])))
            if p_seg['cap_total_pf'] > p_lim or p_seg['load_slew_max_ns'] > 0.60:
                errs.append('parent cap/slew')
            for cs in c_child_segs:
                if cs['violated_rows']:
                    errs.append(f"{cs['net']} GRT viol")
                c_lim = min(0.16, 0.8 * min(0.20, float(cs['liberty_limit_pf'])))
                if cs['wire_um'] > 680.0 or cs['cap_total_pf'] > c_lim or cs['load_slew_max_ns'] > 0.60:
                    errs.append(f"{cs['net']} bounds")
            env_ok = (len(c_child_segs) >= 2 and not errs and grt_s == 0 and grt_c == 0)
            env_reason = 'matched K1 parallel-clone zero-margin envelope' if env_ok else '; '.join(errs)
            up_s = 0 if env_ok else max(base_s, grt_s)
            up_c = 0 if env_ok else max(base_c, grt_c)
            if not env_ok:
                fail_reasons[grp][env_reason] += 1
            env_rows.append({
                'anchor': anchor, 'group': grp, 'env_ok': env_ok, 'reason': env_reason,
                'upper_slew': up_s, 'upper_cap': up_c, 'grt_slew': grt_s, 'grt_cap': grt_c,
                'serial_fallback_upper_slew': base_s, 'serial_fallback_upper_cap': base_c,
            })
            continue

        m_row = observed_map[m.norm(anchor)]
        snets, subtree_pins, root_bufs = m._audit_live_subtree_nets(m_row['branch'], buffers, terminal_nets)
        all_subtree_pins.update(subtree_pins)
        grt_s = sum(1 for p in subtree_pins if 'slew' in g40_v_by_pin.get(p, ()))
        grt_c = sum(1 for p in subtree_pins if 'cap' in g40_v_by_pin.get(p, ()))

        if grp in ('macro_output', 'data_long'):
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
                b_rec = buf_by_in.get(br_n, {})
                src_pt = macro_pin_points.get(m.norm(row['driver']['pin']))
                bb = b_rec.get('site', {}).get('bbox')
                c_pt = [(bb[0] + bb[2]) / 2.0, (bb[1] + bb[3]) / 2.0] if bb else None
                env_w = m._segment_wire_estimate_um(src_pt, [c_pt], macro_boxes, stub_w) if (src_pt and c_pt) else stub_w
                macro_group_items[_macro_group_label(anchor)].append({
                    'anchor': anchor,
                    'env_ok': env_ok,
                    'guide_stub_um': round(stub_w, 3),
                    'env_stub_um': round(env_w, 3),
                    'cap_pf': round(stub_c, 6),
                    'clearance_um': b_rec.get('raw_macro_clearance_um') or b_rec.get('macro_halo_meta', {}).get('macro_clearance_um'),
                })
            else:
                for sn in snets:
                    if sn in g40_seg_by_net:
                        gs = g40_seg_by_net[sn]
                        w_eff = max(float(gs['wire_um']), float(g40_guide_by_net.get(sn, 0.0)))
                        s_eff = max(float(v) for v in gs['slew_ss_ns'])
                        c_eff = float(gs['wire_pf']) + sum(float(v) for v in gs['pin_diode_pf'])
                        dl_max_wl = max(dl_max_wl, w_eff)
                        dl_max_slew = max(dl_max_slew, s_eff)
                        dl_max_cap = max(dl_max_cap, c_eff)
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
            env_ok, env_reason = False, 'uncalibrated data_short (conservative RCX ceiling)'
            up_s, up_c = max(base_s, grt_s), max(base_c, grt_c)

        env_rows.append({
            'anchor': anchor, 'group': grp, 'env_ok': env_ok, 'reason': env_reason,
            'upper_slew': up_s, 'upper_cap': up_c, 'grt_slew': grt_s, 'grt_cap': grt_c,
        })

    collateral_slew = sorted(set(
        p for _c, k, p in g40_nom_ss_v if k == 'slew' and p not in all_subtree_pins and p not in base_repro_slew
    ) | (set(upstream_audit['extra_slew_pins']) - all_subtree_pins))
    collateral_cap = sorted(set(
        p for _c, k, p in g40_nom_ss_v if k == 'cap' and p not in all_subtree_pins and p not in base_repro_cap
    ) | (set(upstream_audit['extra_cap_pins']) - all_subtree_pins))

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

    up_05257 = g40_seg_by_net.get('_05257_')
    root_22312 = next(r for r in manifest['nets'] if r['driver']['pin'] == '_22312_/Y')
    r22312_seg = g40_seg_by_net.get(m.norm(observed_map[m.norm(root_22312['net'])]['branch']))

    res_s = sum(x['upper_slew'] for x in env_rows) + len(collateral_slew)
    res_c = sum(x['upper_cap'] for x in env_rows) + len(collateral_cap)
    serial_fb_s = sum(x.get('serial_fallback_upper_slew', 0) for x in env_rows if x['group'] == 'clock')
    serial_fb_c = sum(x.get('serial_fallback_upper_cap', 0) for x in env_rows if x['group'] == 'clock')

    macro_per_group = {}
    for gk, items in sorted(macro_group_items.items()):
        clrs = [x['clearance_um'] for x in items if x['clearance_um'] is not None]
        macro_per_group[gk] = {
            'total': len(items),
            'env_pass': sum(1 for x in items if x['env_ok']),
            'guide_le_25': sum(1 for x in items if x['guide_stub_um'] <= 25.0),
            'guide_stub_min_max_um': [min(x['guide_stub_um'] for x in items), max(x['guide_stub_um'] for x in items)],
            'env_stub_min_max_um': [min(x['env_stub_um'] for x in items), max(x['env_stub_um'] for x in items)],
            'cap_min_max_pf': [min(x['cap_pf'] for x in items), max(x['cap_pf'] for x in items)],
            'clearance_min_max_um': [min(clrs), max(clrs)] if clrs else None,
        }

    return {
        'reproduced_slew': len(base_repro_slew),
        'reproduced_cap': len(base_repro_cap),
        'model_roots': len(env_rows),
        'collateral_slew': collateral_slew,
        'collateral_cap': collateral_cap,
        'model_new_v': len(collateral_slew) + len(collateral_cap),
        'groups': groups_out,
        'zero_margin_residual_upper_slew': res_s,
        'zero_margin_residual_upper_cap': res_c,
        'zero_margin_reduction_slew': 351 - res_s,
        'zero_margin_reduction_cap': 284 - res_c,
        'serial_uncredited_clock_fallback_add_slew': serial_fb_s,
        'serial_uncredited_clock_fallback_add_cap': serial_fb_c,
        'macro_summary': {
            'total': 51,
            'env_pass': groups_out['macro_output']['env_pass'],
            'stub_le_25': macro_pass_25,
            'cap_le_018': macro_pass_cap,
            'stub_um_min_max': [round(min(macro_stubs_um), 3), round(max(macro_stubs_um), 3)],
            'cap_pf_min_max': [round(min(macro_caps_pf), 6), round(max(macro_caps_pf), 6)],
        },
        'macro_per_group': macro_per_group,
        'data_long_summary': {
            'env_pass': groups_out['data_long']['env_pass'],
            'max_wire_um': round(dl_max_wl, 3),
            'max_slew_ns': round(dl_max_slew, 6),
            'max_cap_pf': round(dl_max_cap, 6),
            'seg_gt_680': dl_gt680,
            'seg_gt_640': dl_gt640,
            'seg_gt_600': dl_gt600,
        },
        'data_short_22312': {
            'upstream_05257_slew_ss': round(max(up_05257['slew_ss_ns']), 6) if up_05257 else None,
            'root_00107_slew_ss': round(max(r22312_seg['slew_ss_ns']), 6) if r22312_seg else None,
            'root_00107_cap_pf': round(r22312_seg['wire_pf'] + sum(r22312_seg['pin_diode_pf']), 6) if r22312_seg else None,
            'upstream_audit': upstream_audit,
        },
        'clock_segments_summary': {
            'remaining_clk_nets_gt600_count': clk_seg_doc['remaining_clk_nets_gt600_count'],
            'parent_segments': [
                {
                    'net': s['net'], 'wire_um': round(s['wire_um'], 3),
                    'cap_pf': round(s['cap_total_pf'], 6), 'slew_ns': round(s['load_slew_max_ns'], 6),
                    'violated': len(s['violated_rows']),
                }
                for s in clk_seg_doc['parent_segments']
            ],
            'child_max_wire_um': round(max(s['wire_um'] for s in clk_seg_doc['segments']), 3),
            'child_max_cap_pf': round(max(s['cap_total_pf'] for s in clk_seg_doc['segments']), 6),
            'child_max_slew_ns': round(max(s['load_slew_max_ns'] for s in clk_seg_doc['segments']), 6),
            'child_violations': sum(len(s['violated_rows']) for s in clk_seg_doc['segments']),
        },
    }


def evaluate_i_run(
    run_dir: Path,
    repo: Path,
    scratch: Path,
    home: Path,
    pre_spec_path: Path | None = None,
    pre_spec_sha_path: Path | None = None,
    variant_id: str | None = None,
    out_json_path: Path | None = None,
) -> dict:
    """Run complete offline evaluation of K1 + G40_320 integration run (supports I and I2 pre-specs)."""
    run_dir = run_dir.resolve()
    ins = m.read(run_dir / '40-soc-insertchannelwaypoints/insertion.json')
    aud = m.read(run_dir / 'audits/openroad-resizertimingpostgrt/worker.json')
    job_done = m.read(run_dir / 'job_done.json')
    d36_equiv = m.read(run_dir / 'd36_equiv_check/d36_equiv_check.json')
    k1_dir = home / 't052-fix4-A-scratch/a3/variants/K1'
    k1_ins = m.read(k1_dir / '08-soc-insertchannelwaypoints/insertion.json')
    k1_aud = m.read(k1_dir / 'audits/post-eco/worker.json')
    k1_spec = m.read(scratch / 'k1_base/clock_clone_spec.json')

    whitelist = m.read(repo / 'SoC/reports/m6-l2/soc-T052/whitelist.json')
    exceptions = set(m.read(repo / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    input_hashes = m.read(repo / 'SoC/reports/m6-l2/soc-T052/input-hashes.json')
    base_r2_cl = m.read(repo / 'SoC/reports/m6-l2/soc-T052/BASE-r2/clock-leaves.json')
    base_d39_sta = home / 'soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-BASE-r2/d39/sta'
    base_d36_sta = home / 'soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-BASE-r2/d36/sta'

    # 1. Real integrity counters
    mh_info = _verify_markers_and_worker_hashes(run_dir, home, scratch, repo, input_hashes)
    def_comps, _def_nets, def_terms = m.def_components_and_nets(run_dir / '40-soc-insertchannelwaypoints/soc_top.def')
    conb_nets = m.def_conb_nets(def_comps, def_terms)

    cov_miss, ann_errs = [], []
    for c in CORNERS_NOM:
        cdir = run_dir / 'sta' / c
        wdoc = m.read(cdir / 'worker.json')
        cov_res = m.check_setup_coverage((cdir / 'coverage.rpt').read_text(encoding='utf-8'), def_terms, conb_nets)
        cov_miss.append(cov_res['missing_count'] > 0)
        for name in STA_RPTS:
            if name != 'checks':
                cov_miss.append(not bool(re.search(r'^\s*Startpoint:', (cdir / f'{name}.rpt').read_text(encoding='utf-8'), re.M)))
        table = list(csv.DictReader((cdir / 'leaves.tsv').open(), delimiter='\t'))
        universe = set(wdoc['clock_sink_universe'])
        for edge in ('rise', 'fall'):
            epins = [x['pin'] for x in table if x['edge'] == edge]
            cov_miss.append(set(epins) != universe or len(epins) != len(set(epins)))
        cov_miss.append('g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0' not in universe)
        ann = (cdir / 'annotation.rpt').read_text(encoding='utf-8')
        matches = re.findall(r'(?im)^Found (\d+) (?:partially )?unannotated drivers\.', ann)
        ctx = m.read(cdir / 'annotation-context.json')
        derived_ctx = m.annotation_context_from_def(run_dir / '40-soc-insertchannelwaypoints/soc_top.def', ann)
        unann = {m.norm(x) for x in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', ann)}
        ann_ok = (
            len(matches) == 2 and int(matches[1]) == 0
            and len(unann) == int(matches[0])
            and ctx['exempt'] == derived_ctx['exempt']
        )
        ann_errs.append(len(unann - set(ctx['exempt'])) + (0 if ann_ok else 1))

    aud_counts = {k: sum(x['expected'] != x['observed'] for x in rows) for k, rows in aud['comparisons'].items()}
    l70_res = _evaluate_l70_and_equiv(run_dir, scratch, k1_aud, k1_ins, k1_spec, ins, aud, whitelist, d36_equiv)

    # Waypoint audit across G40 buffers + 11 K1 clock cells
    aud_insts = {m.norm(k): v for k, v in aud['instances'].items()}
    aud_tn = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in aud['terminal_nets'].items()}
    wp_errs = 0
    for r in ins['buffers']:
        inm = m.norm(r['instance'])
        obs = aud_insts.get(inm)
        if not (obs and obs[0] == r['master'] and obs[1] == [r['site']['x'], r['site']['y']] and obs[2] == r['site']['orient'] and obs[3] == 'FIRM'):
            wp_errs += 1
        if aud_tn.get(inm + '/A') != m.norm(r['input_net']) or aud_tn.get(inm + '/X') != m.norm(r['output_net']):
            wp_errs += 1
        for lp, lnet in r['load_nets'].items():
            if aud_tn.get(m.norm(lp)) != m.norm(lnet):
                wp_errs += 1
    wp_errs += l70_res['k1_clock_diffs_count']

    # 2. Timing, clock deltas, GRT checks, zero-margin residual
    clk_res = _evaluate_clock_deltas(run_dir, k1_dir, base_r2_cl, k1_spec, aud, k1_aud)
    grt_res = _evaluate_grt_violations_and_worsened(run_dir, k1_dir, base_d39_sta, base_d36_sta, exceptions, aud, k1_aud)
    zm_res = _evaluate_zero_margin_residual(run_dir, repo, exceptions, ins, aud, k1_spec, l70_res)

    # 3. Hash verification & pre-spec matching
    hashes = _verify_all_hashes(home, repo)
    ps_path = pre_spec_path or (scratch / 'i_pre_spec.json')
    ps_sha_path = pre_spec_sha_path or (scratch / 'i_pre_spec.sha256')
    pre_spec_sha_line = ps_sha_path.read_text(encoding='utf-8').split()[0]
    pre_spec_actual = m.sha(ps_path)
    m.require(pre_spec_actual == pre_spec_sha_line, f'{ps_path.name} mutated after registration!')
    pre_spec = m.read(ps_path)
    if variant_id is not None:
        m.require(ins['fix4_options'] == pre_spec['variants'][variant_id], f'insertion fix4_options deviates from {variant_id} pre_spec!')
        m.require(ins.get('pre_spec_sha256') == pre_spec_actual, 'insertion pre_spec_sha256 mismatch!')
        m.require(l70_res['traced_clock_tree_cells_count'] == 971, f"Expected 971 clock-tree cells checked, got {l70_res['traced_clock_tree_cells_count']}")
        m.require(l70_res['wire_max_length_clock_cells_checked'] == 13, f"Expected 13 wire*/max_length* clock cells, got {l70_res['wire_max_length_clock_cells_checked']}")
    else:
        m.require(ins['fix4_options'] == pre_spec['variant_spec'], 'insertion fix4_options deviates from frozen variant_spec!')

    # Write full worsened pre-existing list cleanly without truncation
    worsened_tag = variant_id or 'I'
    worsened_path = scratch / f'worsened_preexisting_{worsened_tag}.json'
    m.write(worsened_path, {
        'variant': worsened_tag,
        'total_k1_violating_rows': grt_res['k1_preexisting_violations_delta']['total_k1_violating_rows'],
        'worsened_gt_0_count': grt_res['k1_preexisting_violations_delta']['worsened_gt_0_count'],
        'worsened_gt_1e6_count': grt_res['k1_preexisting_violations_delta']['worsened_gt_1e6_count'],
        'all_worsened_gt_0': grt_res['k1_preexisting_violations_delta']['all_worsened_gt_0'],
    })

    # Build explicit G40 gates table separating REAL-MEASURED vs CHUA_KIEM
    g40_metrics = {
        'coverage_missing': sum(int(bool(x)) for x in cov_miss),
        'marker_hash_errors': mh_info['marker_hash_errors'],
        'placement_errors': int(aud_counts['placement_errors']),
        'pg_errors': int(aud_counts['pg_errors']),
        'topology_errors': int(aud_counts['topology_errors']),
        'equivalence_errors': l70_res['equivalence_errors'],
        'waypoint_audit_errors': wp_errs,
        'grt_overflow': int(job_done['grt_overflow_max']),
        'guide_annotation_errors': sum(ann_errs),
        # OpenLane provenance counters cannot run authentically offline -> NEVER default to 0 or PASS!
        'inherited_metrics_used': None,
        'parent_errors': None,
        'flow_id_errors': None,
        'clock_edges': 2,
        'corners': 3,
        'setup_min_ns': clk_res['setup_min_ns'],
        'hold_min_ns': clk_res['hold_min_ns'],
        'tt_setup_ns': clk_res['tt_setup_ns'],
        'tt_hold_ns': clk_res['tt_hold_ns'],
        'ff_hold_ns': clk_res['ff_hold_ns'],
        'ss_resetn_hold_ns': clk_res['ss_resetn_hold_ns'],
        'tt_rise_latency_ns': clk_res['tt_rise_latency_ns'],
        'nom_ss_leaf_latency_max_ns': clk_res['nom_ss_leaf_latency_max_ns'],
        'ss_leaf_latency_max_ns': None,  # Requires 9-corner RCX; nom_ss_leaf_latency_max_ns reported above
        'latency_delta_max_ns': clk_res['latency_delta_max_vs_d39_ns'],
        'skew_delta_max_ns': clk_res['skew_delta_max_vs_d39_ns'],
        'latency_delta_max_vs_d36_ns': clk_res['latency_delta_max_vs_d36_ns'],
        'skew_delta_max_vs_d36_ns': clk_res['skew_delta_max_vs_d36_ns'],
        'model_roots': zm_res['model_roots'],
        'calibrated_sample_phases': None,  # Requires QS/QU/QC 9-corner RCX runs
        'model_unknown': None,             # measure_t052.model() leaves 305 roots UNKNOWN offline
        'model_new_v': zm_res['model_new_v'],
        'grt_new_v': grt_res['vs_base_d39']['new_non_exception_count'],
        'grt_new_v_vs_k1': grt_res['vs_k1']['new_non_exception_count'],
        'samples_new_v': None,
        'reproduced_slew': zm_res['reproduced_slew'],
        'reproduced_cap': zm_res['reproduced_cap'],
        'model_coverage_missing': None,
        'group_error_bounds_missing': None,
        'full2_plan_missing': None,
        'model_timing_clock_errors': None,
        # evaluate_fix4_b-style zero-margin lower bound (NOT measure_t052.model())
        'zero_margin_residual_upper_slew': zm_res['zero_margin_residual_upper_slew'],
        'zero_margin_residual_upper_cap': zm_res['zero_margin_residual_upper_cap'],
        'zero_margin_reduction_slew': zm_res['zero_margin_reduction_slew'],
        'zero_margin_reduction_cap': zm_res['zero_margin_reduction_cap'],
        'measure_t052_model_residual_upper_slew': None,
        'measure_t052_model_residual_upper_cap': None,
    }

    part_a_pass = (
        g40_metrics['coverage_missing'] == 0
        and g40_metrics['marker_hash_errors'] == 0
        and g40_metrics['placement_errors'] == 0
        and g40_metrics['pg_errors'] == 0
        and g40_metrics['topology_errors'] == 0
        and g40_metrics['equivalence_errors'] == 0
        and g40_metrics['waypoint_audit_errors'] == 0
        and g40_metrics['grt_overflow'] == 0
        and g40_metrics['guide_annotation_errors'] == 0
        and g40_metrics['setup_min_ns'] >= 4.0
        and g40_metrics['hold_min_ns'] >= 0.02
        and g40_metrics['tt_setup_ns'] >= 12.0
        and g40_metrics['tt_hold_ns'] >= 0.15
        and g40_metrics['ff_hold_ns'] >= 0.035
        and g40_metrics['ss_resetn_hold_ns'] >= 0.30
        and g40_metrics['tt_rise_latency_ns'] <= 3.197331
        and g40_metrics['nom_ss_leaf_latency_max_ns'] <= 7.5
        and g40_metrics['latency_delta_max_ns'] <= 0.50
        and g40_metrics['skew_delta_max_ns'] <= 0.25
        and g40_metrics['model_new_v'] == 0
        and g40_metrics['grt_new_v'] == 0
        and g40_metrics['grt_new_v_vs_k1'] == 0
        and g40_metrics['zero_margin_residual_upper_slew'] <= 60
        and g40_metrics['zero_margin_residual_upper_cap'] <= 60
        and g40_metrics['zero_margin_reduction_slew'] >= 150
        and g40_metrics['zero_margin_reduction_cap'] >= 150
    )
    part_b_pass = l70_res['l70_pass']
    part_c_pass = clk_res['outside_4roots_pass_le_003']

    out = {
        'pre_spec_sha256': pre_spec_actual,
        'pre_spec': pre_spec,
        'job_done': job_done,
        'variant_spec_actual': ins['fix4_options'],
        'excluded_clock_roots_actual': ins.get('excluded_clock_roots'),
        'mapping_root_count': len(ins['mapping']),
        'g40_metrics': g40_metrics,
        'marker_and_worker_hashes_detail': mh_info,
        'l70_invariant': l70_res,
        'clock_analysis': clk_res,
        'grt_violations_analysis': grt_res,
        'zero_margin_residual': zm_res,
        'verdict': {
            'part_a_offline_gates_pass': part_a_pass,
            'part_b_l70_pass': part_b_pass,
            'part_c_clock_outside_4roots_le_003_pass': part_c_pass,
            'overall_offline_pass': (part_a_pass and part_b_pass and part_c_pass),
        },
        'hash_verification': hashes,
    }
    out_dest = out_json_path or (scratch / 'fix4_i_evaluation.json')
    m.write(out_dest, out)
    compact = {
        'overall_offline_pass': out['verdict']['overall_offline_pass'],
        'verdict': out['verdict'],
        'buffers': job_done['buffers'],
        'swaps': job_done['swaps'],
        'grt_guided_splits': job_done['grt_guided_splits'],
        'evictions': job_done['evictions'],
        'setup_min_ns': g40_metrics['setup_min_ns'],
        'hold_min_ns': g40_metrics['hold_min_ns'],
        'tt_setup_ns': g40_metrics['tt_setup_ns'],
        'tt_hold_ns': g40_metrics['tt_hold_ns'],
        'ff_hold_ns': g40_metrics['ff_hold_ns'],
        'ss_resetn_hold_ns': g40_metrics['ss_resetn_hold_ns'],
        'tt_rise_latency_ns': g40_metrics['tt_rise_latency_ns'],
        'nom_ss_leaf_latency_max_ns': g40_metrics['nom_ss_leaf_latency_max_ns'],
        'latency_delta_vs_d39_ns': g40_metrics['latency_delta_max_ns'],
        'skew_delta_vs_d39_ns': g40_metrics['skew_delta_max_ns'],
        'outside_4roots_max_abs_delta_vs_k1_ns': clk_res['outside_4roots_max_abs_delta_vs_k1_ns'],
        'grt_new_v_vs_k1': g40_metrics['grt_new_v_vs_k1'],
        'grt_new_v_vs_d39': g40_metrics['grt_new_v'],
        'model_new_v': g40_metrics['model_new_v'],
        'zero_margin_residual': f"{g40_metrics['zero_margin_residual_upper_slew']}S/{g40_metrics['zero_margin_residual_upper_cap']}C",
        'marker_hash_errors': g40_metrics['marker_hash_errors'],
        'l70_pass': part_b_pass,
        'protected_ok': hashes['protected_ok'],
        'evidence_count': hashes['evidence_count'],
    }
    print(json.dumps(compact, indent=2))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--home', type=Path, default=Path('/home/quanpham071204'))
    p.add_argument('--repo', type=Path, default=Path('/home/quanpham071204/soc-teleport-agy-t052-fix4-I'))
    p.add_argument('--scratch', type=Path, default=Path('/home/quanpham071204/t052-fix4-I-scratch'))
    p.add_argument('--run-dir', type=Path, default=Path('/home/quanpham071204/t052-fix4-I-scratch/runs/i_k1_g40_combined'))
    args = p.parse_args()
    evaluate_i_run(args.run_dir, args.repo.resolve(), args.scratch.resolve(), args.home.resolve())


if __name__ == '__main__':
    main()
