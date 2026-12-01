#!/usr/bin/env python3
"""Read-only I3 evidence evaluator with strict post-insertion L70 checks."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from unittest.mock import patch

_THIS_DIR = str(Path(__file__).resolve().parent)
_SOC_DIR = str(Path(__file__).resolve().parents[1])
for p in (_THIS_DIR, _SOC_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import measure_t052 as m  # noqa: E402
from evaluate_fix4_i import (  # noqa: E402
    CORNERS_NOM,
    STA_RPTS,
    _evaluate_grt_violations_and_worsened,
    _evaluate_zero_margin_residual,
    _map_container_path,
    _trace_all_clock_tree_cells,
    _trace_four_root_leaves,
)


def _verify_all_hashes(home: Path, repo: Path) -> dict:
    """Reproduce the registered sha256sum tree digests using only Python."""
    protected = []
    for line in (home / 't052-fix4-protected.sha256').read_text().splitlines():
        if not line.strip():
            continue
        expected, rel = line.split(maxsplit=1)
        rel = rel.lstrip(' *')
        actual = m.sha(repo / 'SoC/reports/m6-l2/soc-T052' / rel)
        m.require(actual == expected, f'Protected checksum mismatch: {rel}')
        protected.append(f'{rel}: OK')
    rows = []
    for line in (home / 't052-fix4-evidence.sha256').read_text().splitlines():
        if not line.strip():
            continue
        expected, rel = line.split()
        root = home / rel
        m.require(root.is_dir(), f'Missing evidence directory: {root}')
        # find -type f does not follow symlinks; LC_ALL=C sorts path bytes.
        files = []
        for folder, _, names in os.walk(root, followlinks=False):
            files.extend(Path(folder) / n for n in names
                         if not (Path(folder) / n).is_symlink() and (Path(folder) / n).is_file())
        digest = hashlib.sha256()
        for fp in sorted(files, key=lambda x: os.fsencode(x.relative_to(home))):
            digest.update(f'{m.sha(fp)}  {fp.relative_to(home)}\n'.encode())
        actual = digest.hexdigest()[:16]
        m.require(actual == expected, f'Evidence checksum mismatch: {rel}: {actual} != {expected}')
        rows.append({'rel': rel, 'expected': expected, 'actual': actual, 'ok': True})
    return {'protected_ok': True, 'protected_output': protected,
            'evidence_ok': True, 'evidence_count': len(rows), 'evidence_rows': rows}


def clock_outside_limit_pass(raw_delta_ns: float) -> bool:
    """Use the raw measurement; display rounding must never enter the gate."""
    return m.finite(raw_delta_ns) <= 0.03


def _verify_markers_and_worker_hashes_i4(run_dir: Path, home: Path, scratch: Path, repo: Path, input_hashes: dict, final_views_dir: str) -> dict:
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
            + [f'/out/{final_views_dir}/soc_top.{ext}' for ext in ('odb', 'def', 'nl.v', 'pnl.v', 'sdc')]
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


def compute_clock_stats_from_maps(cur: dict[str, float], old: dict[str, float]) -> dict[str, float]:
    """Compute both code (max(cur)-max(old)) and gates.json:918 ((max-min)_cur-(max-min)_old) latency & skew."""
    cur_max, cur_min = max(cur.values()), min(cur.values())
    old_max, old_min = max(old.values()), min(old.values())
    return {
        'latency_delta_code_ns': cur_max - old_max,
        'latency_delta_gates918_ns': (cur_max - cur_min) - (old_max - old_min),
        'skew_delta_ns': (cur_max - cur_min) - (old_max - old_min),
    }


def _evaluate_clock_deltas_i4(run_dir: Path, k1_dir: Path, base_r2_cl: dict, k1_spec: dict, aud: dict, k1_aud: dict) -> dict:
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
    m.require(roots_map_i == roots_map_k1, '4-root clock leaf membership drifted')
    inside_4 = set().union(*roots_map_i.values())
    outside_4 = universe - inside_4

    lat_code_d39, lat_g918_d39, skew_d39 = [], [], []
    lat_code_d36, lat_g918_d36, skew_d36 = [], [], []
    lat_code_k1, lat_g918_k1, skew_k1 = [], [], []
    nom_ss_max, ss_3c_max, tt_rise = [], [], []
    per_corner_edge = {}

    leaf_deltas_outside, leaf_deltas_inside = [], []
    leaf_deltas_all_k1, leaf_deltas_all_d39, leaf_deltas_all_d36 = [], [], []
    max_abs_out_raw = 0.0
    max_abs_in_raw = 0.0

    base_d39 = base_r2_cl['d39']
    base_d36 = base_r2_cl['d36']
    for c in CORNERS_NOM:
        for edge in ('rise', 'fall'):
            cur = {x['pin']: m.finite(float(x['latency_ns'])) for x in leaves_i[c] if x['edge'] == edge}
            k1m = {x['pin']: m.finite(float(x['latency_ns'])) for x in leaves_k1[c] if x['edge'] == edge}
            d39m = base_d39[c][edge]
            d36m = base_d36[c][edge]
            m.require(set(cur) == set(k1m) == set(d39m) == set(d36m) == universe, f'Clock sink set mismatch on {c}/{edge}')
            st39 = compute_clock_stats_from_maps(cur, d39m)
            st36 = compute_clock_stats_from_maps(cur, d36m)
            stk1 = compute_clock_stats_from_maps(cur, k1m)
            lat_code_d39.append(st39['latency_delta_code_ns'])
            lat_g918_d39.append(st39['latency_delta_gates918_ns'])
            skew_d39.append(st39['skew_delta_ns'])
            lat_code_d36.append(st36['latency_delta_code_ns'])
            lat_g918_d36.append(st36['latency_delta_gates918_ns'])
            skew_d36.append(st36['skew_delta_ns'])
            lat_code_k1.append(stk1['latency_delta_code_ns'])
            lat_g918_k1.append(stk1['latency_delta_gates918_ns'])
            skew_k1.append(stk1['skew_delta_ns'])
            if '_ss_' in c:
                ss_3c_max.append(max(cur.values()))
            if c == 'nom_ss_100C_1v60':
                nom_ss_max.append(max(cur.values()))
            if c == 'nom_tt_025C_1v80' and edge == 'rise':
                tt_rise.append(max(cur.values()))
            out_diffs = [cur[p] - k1m[p] for p in outside_4]
            in_diffs = [cur[p] - k1m[p] for p in inside_4]
            max_abs_out_raw = max(max_abs_out_raw, max(abs(d) for d in out_diffs))
            max_abs_in_raw = max(max_abs_in_raw, max(abs(d) for d in in_diffs))
            per_corner_edge[f'{c}:{edge}'] = {
                'cur_max_ns': round(max(cur.values()), 6),
                'cur_min_ns': round(min(cur.values()), 6),
                'vs_d39_latency_code_delta_ns': round(st39['latency_delta_code_ns'], 6),
                'vs_d39_latency_gates918_delta_ns': round(st39['latency_delta_gates918_ns'], 6),
                'vs_d39_skew_delta_ns': round(st39['skew_delta_ns'], 6),
                'vs_d36_latency_code_delta_ns': round(st36['latency_delta_code_ns'], 6),
                'vs_d36_latency_gates918_delta_ns': round(st36['latency_delta_gates918_ns'], 6),
                'vs_k1_latency_code_delta_ns': round(stk1['latency_delta_code_ns'], 6),
                'outside_4roots_min_max_abs_delta_ns': [round(min(out_diffs), 6), round(max(out_diffs), 6), round(max(abs(d) for d in out_diffs), 6)],
                'inside_4roots_min_max_abs_delta_ns': [round(min(in_diffs), 6), round(max(in_diffs), 6), round(max(abs(d) for d in in_diffs), 6)],
            }
            for p in universe:
                dk1 = cur[p] - k1m[p]
                dd39 = cur[p] - d39m[p]
                dd36 = cur[p] - d36m[p]
                # Store raw float for unrounded comparisons alongside 6-decimal display values
                row = {
                    'corner': c, 'edge': edge, 'pin': p, 'net': i_tn.get(p),
                    'in_4_roots': p in inside_4,
                    'i_ns': round(cur[p], 6), 'k1_ns': round(k1m[p], 6), 'd39_ns': round(d39m[p], 6), 'd36_ns': round(d36m[p], 6),
                    'delta_vs_k1_ns': round(dk1, 6), 'abs_delta_vs_k1_ns': round(abs(dk1), 6),
                    'abs_delta_vs_k1_raw_ns': abs(dk1),
                    'delta_vs_d39_ns': round(dd39, 6), 'abs_delta_vs_d39_ns': round(abs(dd39), 6),
                    'abs_delta_vs_d39_raw_ns': abs(dd39),
                    'delta_vs_d36_ns': round(dd36, 6), 'abs_delta_vs_d36_ns': round(abs(dd36), 6),
                    'abs_delta_vs_d36_raw_ns': abs(dd36),
                }
                leaf_deltas_all_k1.append(row)
                leaf_deltas_all_d39.append(row)
                leaf_deltas_all_d36.append(row)
                if p in inside_4:
                    leaf_deltas_inside.append(row)
                else:
                    leaf_deltas_outside.append(row)

    def top10_pins(rows, raw_key):
        best_by_pin = {}
        for r in rows:
            prev = best_by_pin.get(r['pin'])
            if prev is None or r[raw_key] > prev[raw_key]:
                best_by_pin[r['pin']] = r
        return sorted(best_by_pin.values(), key=lambda r: (-r[raw_key], r['pin']))[:10]

    setup_min_raw = min(setup.values())
    hold_min_raw = min(hold.values())
    tt_setup_raw = setup['nom_tt_025C_1v80']
    tt_hold_raw = hold['nom_tt_025C_1v80']
    ff_hold_raw = hold['nom_ff_n40C_1v95']
    ss_resetn_hold_raw = m.slack(run_dir / 'sta/nom_ss_100C_1v60/resetn-min.rpt')
    tt_rise_raw = max(tt_rise)
    nom_ss_max_raw = max(nom_ss_max)
    ss_3c_max_raw = max(ss_3c_max)
    lat_code_d39_raw = max(lat_code_d39)
    lat_g918_d39_raw = max(lat_g918_d39)
    skew_d39_raw = max(skew_d39)

    return {
        'raw': {
            'setup_min_ns': setup_min_raw,
            'hold_min_ns': hold_min_raw,
            'tt_setup_ns': tt_setup_raw,
            'tt_hold_ns': tt_hold_raw,
            'ff_hold_ns': ff_hold_raw,
            'ss_resetn_hold_ns': ss_resetn_hold_raw,
            'tt_rise_latency_ns': tt_rise_raw,
            'nom_ss_leaf_latency_max_ns': nom_ss_max_raw,
            'latency_delta_code_max_vs_d39_ns': lat_code_d39_raw,
            'latency_delta_gates918_max_vs_d39_ns': lat_g918_d39_raw,
            'skew_delta_max_vs_d39_ns': skew_d39_raw,
            'outside_4roots_max_abs_delta_vs_k1_ns': max_abs_out_raw,
            'inside_4roots_max_abs_delta_vs_k1_ns': max_abs_in_raw,
        },
        'setup_min_ns': round(setup_min_raw, 6),
        'hold_min_ns': round(hold_min_raw, 6),
        'tt_setup_ns': round(tt_setup_raw, 6),
        'tt_hold_ns': round(tt_hold_raw, 6),
        'ff_hold_ns': round(ff_hold_raw, 6),
        'ss_resetn_hold_ns': round(ss_resetn_hold_raw, 6),
        'tt_rise_latency_ns': round(tt_rise_raw, 6),
        'nom_ss_leaf_latency_max_ns': round(nom_ss_max_raw, 6),
        'ss_leaf_latency_max_3corner_grt_ns': round(ss_3c_max_raw, 6),
        'ss_leaf_latency_max_rcx9_ns': None,
        'latency_delta_code_max_vs_d39_ns': round(lat_code_d39_raw, 6),
        'latency_delta_gates918_max_vs_d39_ns': round(lat_g918_d39_raw, 6),
        'skew_delta_max_vs_d39_ns': round(skew_d39_raw, 6),
        'latency_delta_code_max_vs_d36_ns': round(max(lat_code_d36), 6),
        'latency_delta_gates918_max_vs_d36_ns': round(max(lat_g918_d36), 6),
        'skew_delta_max_vs_d36_ns': round(max(skew_d36), 6),
        'latency_delta_code_max_vs_k1_ns': round(max(lat_code_k1), 6),
        'latency_delta_gates918_max_vs_k1_ns': round(max(lat_g918_k1), 6),
        'skew_delta_max_vs_k1_ns': round(max(skew_k1), 6),
        'total_leaves': len(universe),
        'leaves_inside_4roots_count': len(inside_4),
        'leaves_outside_4roots_count': len(outside_4),
        'outside_4roots_max_abs_delta_vs_k1_ns': round(max_abs_out_raw, 6),
        'outside_4roots_max_abs_delta_vs_k1_raw_ns': max_abs_out_raw,
        'outside_4roots_pass_le_003': clock_outside_limit_pass(max_abs_out_raw),
        'inside_4roots_max_abs_delta_vs_k1_ns': round(max_abs_in_raw, 6),
        'per_corner_edge': per_corner_edge,
        'top10_leaves_changed_vs_k1_all': top10_pins(leaf_deltas_all_k1, 'abs_delta_vs_k1_raw_ns'),
        'top10_leaves_changed_vs_k1_outside_4roots': top10_pins(leaf_deltas_outside, 'abs_delta_vs_k1_raw_ns'),
        'top10_leaves_changed_vs_d39_all': top10_pins(leaf_deltas_all_d39, 'abs_delta_vs_d39_raw_ns'),
        'top10_leaves_changed_vs_d36_all': top10_pins(leaf_deltas_all_d36, 'abs_delta_vs_d36_raw_ns'),
    }


def _diff_audits(prev_aud: dict, cur_aud: dict, traced_clock_cells: set[str], k1_clock_map: dict, firm_set: set[str], orig_masters: dict) -> dict:
    p_insts = {m.norm(k): v for k, v in prev_aud['instances'].items()}
    c_insts = {m.norm(k): v for k, v in cur_aud['instances'].items()}
    added = sorted(set(c_insts) - set(p_insts))
    removed = sorted(set(p_insts) - set(c_insts))
    added_by_master = Counter(c_insts[x][0] for x in added)

    resized, xy_moved, ori_changed, status_changed = [], [], [], []
    for k in sorted(set(p_insts) & set(c_insts)):
        pv, cv = p_insts[k], c_insts[k]
        if pv == cv:
            continue
        if pv[0] != cv[0]:
            resized.append({'instance': k, 'before': pv[0], 'after': cv[0]})
        if pv[1] != cv[1]:
            xy_moved.append({'instance': k, 'master': cv[0], 'before': pv[1], 'after': cv[1]})
        if pv[2] != cv[2]:
            ori_changed.append({'instance': k, 'master': cv[0], 'before': pv[2], 'after': cv[2]})
        if pv[3] != cv[3]:
            status_changed.append({'instance': k, 'master': cv[0], 'before': pv[3], 'after': cv[3]})

    touched_all = {x['instance'] for x in resized + xy_moved + ori_changed + status_changed}
    firm_touched = sorted(touched_all & firm_set)
    clk_touched = sorted(touched_all & traced_clock_cells)
    k1_clk_touched = sorted(touched_all & set(k1_clock_map))

    # Check if any added diode/buffer sits on a clock-tree net
    c_tn = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in cur_aud['terminal_nets'].items()}
    clk_nets = set()
    for clk_inst in traced_clock_cells:
        for pn in (clk_inst + '/A', clk_inst + '/X', clk_inst + '/Y'):
            if c_tn.get(pn):
                clk_nets.add(c_tn[pn])
    added_nets = defaultdict(set)
    added_set = set(added)
    for pin, net in c_tn.items():
        if net in clk_nets:
            inst_name = pin.rsplit('/', 1)[0]
            if inst_name in added_set:
                added_nets[inst_name].add(net)
    added_on_clock_nets = [
        {'instance': name, 'master': c_insts[name][0], 'nets': sorted(added_nets[name])}
        for name in added if name in added_nets
    ]

    def state(value):
        if value is None:
            return None
        return dict(zip(('master', 'position_dbu', 'orient', 'status'), value))

    # Keep complete snapshots for every changed cell, including additions/removals.
    changes = [
        {'instance': name, 'before': state(p_insts.get(name)), 'after': state(c_insts.get(name))}
        for name in sorted(set(p_insts) | set(c_insts))
        if p_insts.get(name) != c_insts.get(name)
    ]
    return {
        'changes_count': len(changes),
        'changes': changes,
        'added_count': len(added),
        'added': added,
        'removed_count': len(removed),
        'removed': removed,
        'added_by_master': dict(sorted(added_by_master.items())),
        'resized_count': len(resized),
        'resized': resized,
        'xy_moved_count': len(xy_moved),
        'xy_moved': xy_moved,
        'pure_orient_changed_count': len([x for x in ori_changed if x['instance'] not in {y['instance'] for y in xy_moved}]),
        'orient_changed_count': len(ori_changed),
        'orient_changed': ori_changed,
        'status_changed_count': len(status_changed),
        'status_changed': status_changed,
        'firm_cells_touched_count': len(firm_touched),
        'firm_cells_touched': firm_touched,
        'k1_clock_cells_touched_count': len(k1_clk_touched),
        'k1_clock_cells_touched': k1_clk_touched,
        'placed_clock_tree_cells_touched_count': len(clk_touched),
        'placed_clock_tree_cells_touched': clk_touched,
        'added_on_clock_nets_count': len(added_on_clock_nets),
        'added_on_clock_nets': added_on_clock_nets,
    }


def _post_insert_l70(deltas: dict, pre_spec: dict) -> dict:
    """Allow only exact step/instance/before/after records frozen in pre-spec.

    l70_post_insert_allowlist defaults to []. Each entry has exactly the keys
    step, instance, before, after. Snapshots contain master, position_dbu,
    orient, status; null denotes a cell absent at that boundary. No wildcards,
    master-class exemptions, or inferred RepairAntennas/Resizer exemptions.
    """
    allowlist = pre_spec.get('l70_post_insert_allowlist', [])
    m.require(isinstance(allowlist, list), 'L70 allowlist must be an explicit list')
    for rule in allowlist:
        m.require(isinstance(rule, dict) and set(rule) == {'step', 'instance', 'before', 'after'},
                  'L70 allowlist requires exact step/instance/before/after')
        m.require(rule['step'] in {'post_insert_to_repairantennas', 'repairantennas_to_final', 'post_insert_to_final'},
                  'Unknown L70 allowlist step')
        m.require(isinstance(rule['instance'], str) and bool(rule['instance'])
                  and not re.search(r'[*?]', rule['instance']), 'L70 instance must be an exact name')
        for side in ('before', 'after'):
            snap = rule[side]
            m.require(snap is None or (isinstance(snap, dict) and set(snap) ==
                      {'master', 'position_dbu', 'orient', 'status'}), 'Invalid L70 snapshot')
    observed = [dict(step=step, **change) for step, delta in deltas.items() for change in delta['changes']]
    allowed = [change for change in observed if change in allowlist]
    unexpected = [change for change in observed if change not in allowlist]
    return {'pass': not unexpected, 'allowlist': allowlist, 'observed_changes_count': len(observed),
            'allowed_changes_count': len(allowed), 'allowed_changes': allowed,
            'unexpected_changes_count': len(unexpected), 'unexpected_changes': unexpected}


def _evaluate_l70_i4(run_dir: Path, scratch: Path, k1_aud: dict, k1_ins: dict, k1_spec: dict, ins: dict, aud_final: dict, whitelist: dict, d36_equiv: dict, is_std: bool, variant_tag: str, pre_spec: dict | None = None) -> dict:
    k1_insts = {m.norm(k): v for k, v in k1_aud['instances'].items()}
    k1_tn = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in k1_aud['terminal_nets'].items()}
    k1_clock_map = {m.norm(c['instance']): c for c in k1_spec['cells']}
    traced_clock_cells, wire_maxlen_clock_cells = _trace_all_clock_tree_cells(k1_tn, k1_insts, k1_clock_map)

    if is_std:
        aud_40 = m.read(run_dir / 'audits/post-insert/worker.json')
        aud_42 = m.read(run_dir / 'audits/openroad-repairantennas/worker.json') if (run_dir / 'audits/openroad-repairantennas/worker.json').is_file() else None
    else:
        aud_40 = aud_final
        aud_42 = None

    # 1. Insertion boundary L70 (K1 -> 40-soc-insertchannelwaypoints)
    i40_insts = {m.norm(k): v for k, v in aud_40['instances'].items()}
    i40_tn = {m.norm(k): (m.norm(v) if v is not None else None) for k, v in aud_40['terminal_nets'].items()}
    swapped_map = {m.norm(s['instance']): s for s in ins.get('swaps', [])}
    allowed_swaps = {m.norm(w['pin'].rsplit('/', 1)[0]) for w in whitelist['logic']} - {'_22312_'}
    g40_bufs = {m.norm(b['instance']) for b in ins['buffers']}
    pre_post_std_bufs = {m.norm(b['instance']) for b in ins['buffers'] if 'post_std' not in str(b.get('instance', ''))} if is_std else g40_bufs
    # Note: on J4B-STD, extra buffers added in 43b also have T052_buf_* names, so compare aud_40 against pre-43b buffer set
    extra_40 = sorted(set(i40_insts) - set(k1_insts) - g40_bufs)
    missing_40 = sorted(set(k1_insts) - set(i40_insts))
    disallowed_swaps = sorted(set(swapped_map) - allowed_swaps)

    non_swapped_diffs, traced_clk_diffs, k1_clk_diffs = [], [], []
    for inst_n, k1_val in k1_insts.items():
        if inst_n in swapped_map:
            continue
        v40 = i40_insts.get(inst_n)
        if v40 != k1_val:
            non_swapped_diffs.append({'instance': inst_n, 'k1': k1_val, 'i40': v40})
            if inst_n in traced_clock_cells:
                traced_clk_diffs.append(inst_n)
            if inst_n in k1_clock_map:
                k1_clk_diffs.append(inst_n)

    # Halo check across all G40 buffers
    opts = ins.get('fix4_options', {})
    exp_macro_halo = float(opts.get('macro_halo_um', 20.0))
    exp_other_halo = float(opts.get('other_groups_halo_um', 20.0))
    macro_boxes_aud = [[v[1][0], v[1][1], v[1][0] + 683100, v[1][1] + 416540] for v in i40_insts.values() if v[0] == 'sky130_sram_2kbyte_1rw1r_32x512_8']
    halo_violations = []
    for b in ins['buffers']:
        bx0, by0, bx1, by1 = b['site']['bbox']
        clr = min(max(max(mx0 - bx1, 0, bx0 - mx1), max(my0 - by1, 0, by0 - my1)) for mx0, my0, mx1, my1 in macro_boxes_aud) / 1000.0
        lim = exp_macro_halo if b.get('root_group') == 'macro_output' else exp_other_halo
        if clr < lim - 1e-6:
            halo_violations.append({'instance': b['instance'], 'clr': clr, 'limit': lim})

    eq_vs_k1 = (ins['before_partition'] == ins['after_contracted_partition'] == aud_final['contracted_partition'])
    eq_vs_d36 = (d36_equiv['contracted_partition'] == k1_ins['before_partition'] == k1_aud['contracted_partition'])
    l70_ins_ok = (
        not extra_40 and not missing_40 and not disallowed_swaps
        and not non_swapped_diffs and not traced_clk_diffs and not k1_clk_diffs
        and not halo_violations and len(ins.get('evictions', ())) == 0
    )

    firm_set = {k for k, v in i40_insts.items() if v[3] == 'FIRM'}
    std_delta = None
    post_insert = None
    if is_std:
        d40_43 = _diff_audits(aud_40, aud_final, traced_clock_cells, k1_clock_map, firm_set, ins['original_masters'])
        d40_42 = _diff_audits(aud_40, aud_42, traced_clock_cells, k1_clock_map, firm_set, ins['original_masters']) if aud_42 else None
        d42_43 = _diff_audits(aud_42, aud_final, traced_clock_cells, k1_clock_map, firm_set, ins['original_masters']) if aud_42 else None
        std_delta = {'total_40_to_final': d40_43, 'step42_40_to_42': d40_42, 'step43_42_to_43': d42_43}
        boundaries = ({'post_insert_to_repairantennas': d40_42, 'repairantennas_to_final': d42_43}
                      if aud_42 else {'post_insert_to_final': d40_43})
        post_insert = _post_insert_l70(boundaries, pre_spec or {})
        std_delta['post_insert_policy'] = post_insert
        m.write(scratch / f'std_cell_changes_{variant_tag}.json', std_delta)
        strict_zero_move = l70_ins_ok and all(d['changes_count'] == 0 for d in boundaries.values())
        flow_legal_l70 = l70_ins_ok and post_insert['pass'] and eq_vs_k1 and eq_vs_d36
    else:
        strict_zero_move = l70_ins_ok
        flow_legal_l70 = l70_ins_ok and eq_vs_k1 and eq_vs_d36

    return {
        'l70_insertion_boundary_pass': l70_ins_ok,
        'l70_pass': flow_legal_l70,
        'l70_strict_zero_post_insert_move': strict_zero_move,
        'post_insert_policy': post_insert,
        'traced_clock_tree_cells_count': len(traced_clock_cells),
        'wire_max_length_clock_cells_checked': len(wire_maxlen_clock_cells),
        'k1_clock_diffs_count': len(k1_clk_diffs) + (std_delta['total_40_to_final']['k1_clock_cells_touched_count'] if std_delta else 0),
        'traced_clock_tree_diffs_count': len(traced_clk_diffs) + (std_delta['total_40_to_final']['placed_clock_tree_cells_touched_count'] if std_delta else 0),
        'non_swapped_diffs_count': len(non_swapped_diffs),
        'non_swapped_diffs': non_swapped_diffs,
        'halo_violations': halo_violations,
        'equiv_i_to_k1': eq_vs_k1,
        'equiv_i_to_d36': eq_vs_d36,
        'equivalence_errors': 0 if (eq_vs_k1 and eq_vs_d36) else 1,
        'std_steps_delta_summary': (
            {
                k: v for k, v in std_delta['total_40_to_final'].items()
                if not k.endswith(('sample', 'resized')) or k == 'resized_count'
            }
            if std_delta else None
        ),
    }


def evaluate_i4_run(
    run_dir: Path,
    repo: Path,
    scratch: Path,
    home: Path,
    pre_spec_path: Path,
    pre_spec_sha_path: Path,
    variant_id: str,
    out_json_path: Path,
    input_scratch: Path,
) -> dict:
    """Read source evidence in input_scratch; write artifacts only to scratch."""
    run_dir = run_dir.resolve()
    input_scratch, scratch = input_scratch.resolve(), scratch.resolve()
    m.require(not scratch.is_relative_to(input_scratch), 'Output scratch must be outside input evidence')
    m.require(not out_json_path.resolve().is_relative_to(input_scratch), 'JSON output would modify input evidence')
    pre_spec_sha_line = pre_spec_sha_path.read_text(encoding='utf-8').split()[0]
    pre_spec_actual = m.sha(pre_spec_path)
    m.require(pre_spec_actual == pre_spec_sha_line, f'{pre_spec_path.name} mutated after registration!')
    pre_spec = m.read(pre_spec_path)
    job_done = m.read(run_dir / 'job_done.json')
    final_views_dir = job_done.get('final_views_dir', '40-soc-insertchannelwaypoints')
    is_std = (final_views_dir != '40-soc-insertchannelwaypoints')
    ins = m.read(run_dir / '40-soc-insertchannelwaypoints/insertion.json')
    aud = m.read(run_dir / 'audits/openroad-resizertimingpostgrt/worker.json')
    d36_equiv = m.read(run_dir / 'd36_equiv_check/d36_equiv_check.json')
    k1_dir = home / 't052-fix4-A-scratch/a3/variants/K1'
    k1_ins = m.read(k1_dir / '08-soc-insertchannelwaypoints/insertion.json')
    k1_aud = m.read(k1_dir / 'audits/post-eco/worker.json')
    k1_spec = m.read(input_scratch / 'k1_base/clock_clone_spec.json')

    whitelist = m.read(repo / 'SoC/reports/m6-l2/soc-T052/whitelist.json')
    exceptions = set(m.read(repo / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    input_hashes = m.read(repo / 'SoC/reports/m6-l2/soc-T052/input-hashes.json')
    base_r2_cl = m.read(repo / 'SoC/reports/m6-l2/soc-T052/BASE-r2/clock-leaves.json')
    base_d39_sta = home / 'soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-BASE-r2/d39/sta'
    base_d36_sta = home / 'soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-BASE-r2/d36/sta'

    mh_info = _verify_markers_and_worker_hashes_i4(run_dir, home, input_scratch, repo, input_hashes, final_views_dir)
    def_path = run_dir / final_views_dir / 'soc_top.def'
    def_comps, _def_nets, def_terms = m.def_components_and_nets(def_path)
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
        derived_ctx = m.annotation_context_from_def(def_path, ann)
        unann = {m.norm(x) for x in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', ann)}
        ann_ok = len(matches) == 2 and int(matches[1]) == 0 and len(unann) == int(matches[0]) and ctx['exempt'] == derived_ctx['exempt']
        ann_errs.append(len(unann - set(ctx['exempt'])) + (0 if ann_ok else 1))

    aud_counts = {k: sum(x['expected'] != x['observed'] for x in rows) for k, rows in aud['comparisons'].items()}
    l70_res = _evaluate_l70_i4(run_dir, scratch, k1_aud, k1_ins, k1_spec, ins, aud, whitelist, d36_equiv, is_std, variant_id, pre_spec)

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

    clk_res = _evaluate_clock_deltas_i4(run_dir, k1_dir, base_r2_cl, k1_spec, aud, k1_aud)
    grt_res = _evaluate_grt_violations_and_worsened(run_dir, k1_dir, base_d39_sta, base_d36_sta, exceptions, aud, k1_aud)
    zm_res = _evaluate_zero_margin_residual(run_dir, repo, exceptions, ins, aud, k1_spec, l70_res)
    hashes = _verify_all_hashes(home, repo)

    ps_variant = variant_id.replace('_repro', '')
    m.require(job_done['variant_spec'] == pre_spec['variants'][ps_variant], f'job_done variant_spec deviates from {ps_variant} pre_spec!')
    m.require(job_done.get('pre_spec_sha256') == pre_spec_actual, 'job_done pre_spec_sha256 mismatch!')
    if not is_std:
        m.require(ins['fix4_options'] == pre_spec['variants'][ps_variant], f'fix4_options deviates from {ps_variant} pre_spec!')
        m.require(ins.get('pre_spec_sha256') == pre_spec_actual, 'insertion pre_spec_sha256 mismatch!')

    m.write(scratch / f'worsened_preexisting_{variant_id}.json', {
        'variant': variant_id,
        'total_k1_violating_rows': grt_res['k1_preexisting_violations_delta']['total_k1_violating_rows'],
        'worsened_gt_0_count': grt_res['k1_preexisting_violations_delta']['worsened_gt_0_count'],
        'worsened_gt_1e6_count': grt_res['k1_preexisting_violations_delta']['worsened_gt_1e6_count'],
        'all_worsened_gt_0': grt_res['k1_preexisting_violations_delta']['all_worsened_gt_0'],
    })

    raw = clk_res['raw']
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
        'ss_leaf_latency_max_ns': None,
        'latency_delta_code_max_ns': clk_res['latency_delta_code_max_vs_d39_ns'],
        'latency_delta_gates918_max_ns': clk_res['latency_delta_gates918_max_vs_d39_ns'],
        'skew_delta_max_ns': clk_res['skew_delta_max_vs_d39_ns'],
        'model_roots': zm_res['model_roots'],
        'calibrated_sample_phases': None,
        'model_unknown': None,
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
        'zero_margin_residual_upper_slew': zm_res['zero_margin_residual_upper_slew'],
        'zero_margin_residual_upper_cap': zm_res['zero_margin_residual_upper_cap'],
        'zero_margin_reduction_slew': zm_res['zero_margin_reduction_slew'],
        'zero_margin_reduction_cap': zm_res['zero_margin_reduction_cap'],
        'measure_t052_model_residual_upper_slew': None,
        'measure_t052_model_residual_upper_cap': None,
    }

    # Evaluate Part A thresholds strictly on UNROUNDED raw floats
    part_a_common = (
        g40_metrics['coverage_missing'] == 0
        and g40_metrics['marker_hash_errors'] == 0
        and g40_metrics['placement_errors'] == 0
        and g40_metrics['pg_errors'] == 0
        and g40_metrics['topology_errors'] == 0
        and g40_metrics['equivalence_errors'] == 0
        and g40_metrics['waypoint_audit_errors'] == 0
        and g40_metrics['grt_overflow'] == 0
        and g40_metrics['guide_annotation_errors'] == 0
        and raw['setup_min_ns'] >= 4.0
        and raw['hold_min_ns'] >= 0.02
        and raw['tt_setup_ns'] >= 12.0
        and raw['tt_hold_ns'] >= 0.15
        and raw['ff_hold_ns'] >= 0.035
        and raw['ss_resetn_hold_ns'] >= 0.30
        and raw['tt_rise_latency_ns'] <= 3.197331
        and raw['nom_ss_leaf_latency_max_ns'] <= 7.5
        and raw['skew_delta_max_vs_d39_ns'] <= 0.25
        and g40_metrics['model_new_v'] == 0
        and g40_metrics['grt_new_v'] == 0
        and g40_metrics['grt_new_v_vs_k1'] == 0
        and g40_metrics['zero_margin_residual_upper_slew'] <= 60
        and g40_metrics['zero_margin_residual_upper_cap'] <= 60
        and g40_metrics['zero_margin_reduction_slew'] >= 150
        and g40_metrics['zero_margin_reduction_cap'] >= 150
    )
    part_a_code = part_a_common and (raw['latency_delta_code_max_vs_d39_ns'] <= 0.50)
    part_a_g918 = part_a_common and (raw['latency_delta_gates918_max_vs_d39_ns'] <= 0.50)
    part_b_pass = l70_res['l70_pass']
    part_c_pass = clk_res['outside_4roots_pass_le_003']

    out = {
        'variant_id': variant_id,
        'pre_spec_sha256': pre_spec_actual,
        'pre_spec': pre_spec,
        'job_done': job_done,
        'g40_metrics': g40_metrics,
        'marker_and_worker_hashes_detail': mh_info,
        'l70_invariant': l70_res,
        'clock_analysis': clk_res,
        'grt_violations_analysis': grt_res,
        'zero_margin_residual': zm_res,
        'verdict': {
            'part_a_pass_code_formula': part_a_code,
            'part_a_pass_gates918_formula': part_a_g918,
            'part_b_l70_pass': part_b_pass,
            'part_b_strict_zero_post_insert_move': l70_res['l70_strict_zero_post_insert_move'],
            'part_c_clock_outside_4roots_le_003_pass': part_c_pass,
            'overall_offline_pass_code_formula': (part_a_code and part_b_pass and part_c_pass),
            'overall_offline_pass_gates918_formula': (part_a_g918 and part_b_pass and part_c_pass),
            'overall_offline_pass': (part_a_code and part_a_g918 and part_b_pass and part_c_pass),
        },
        'hash_verification': hashes,
    }
    m.write(out_json_path, out)
    return out


def _selftest_clock_production() -> None:
    """Feed real TSV/report parsers and the production clock analysis, without EDA."""
    with tempfile.TemporaryDirectory(prefix='i4_clock_test_') as td:
        root = Path(td)
        run, base = root / 'run', root / 'base'
        spec = {'cells': [{'instance': 'clkbuf', 'root_group': 'root', 'child_net': 'inside'}]}
        aud = {'instances': {}, 'terminal_nets': {'in/CK': 'inside', 'out/CK': 'outside'}}
        old = {'in/CK': 0.0, 'out/CK': 0.0}
        baseline = {stage: {c: {edge: old for edge in ('rise', 'fall')} for c in CORNERS_NOM}
                    for stage in ('d39', 'd36')}
        for delta, expected in ((0.0300004, False), (0.03, True), (-0.0300004, False)):
            for c in CORNERS_NOM:
                for folder in (run, base):
                    cdir = folder / 'sta' / c
                    cdir.mkdir(parents=True, exist_ok=True)
                    text = 'pin\tedge\tlatency_ns\n'
                    for edge in ('rise', 'fall'):
                        text += f'in/CK\t{edge}\t0.0\n'
                        text += f'out/CK\t{edge}\t{delta if folder == run else 0.0}\n'
                    (cdir / 'leaves.tsv').write_text(text)
                    for name in STA_RPTS:
                        (cdir / (name + '.rpt')).write_text('20.0 slack (MET)\nT052_COMPLETE\n')
            result = _evaluate_clock_deltas_i4(run, base, baseline, spec, aud, aud)
            m.require(result['outside_4roots_pass_le_003'] is expected,
                      f'Production clock threshold regression: delta={delta}, result={result["outside_4roots_pass_le_003"]}')


def run_evaluator_selftests(*, mutation_probe: bool = True) -> dict:
    """Call production checks and prove the same suite kills a rounding mutation."""
    checks = []
    _selftest_clock_production()
    checks.append('production_clock_0.0300004_fails_0.03_passes_negative_fails')
    if mutation_probe:
        with patch.dict(globals(), clock_outside_limit_pass=lambda x: round(x, 6) <= 0.03):
            try:
                run_evaluator_selftests(mutation_probe=False)
            except ValueError as exc:
                m.require('Production clock threshold regression' in str(exc), str(exc))
            else:
                raise AssertionError('Self-test survived production rounding mutation')
        checks.append('monkeypatched_production_rounding_makes_selftest_fail')

    cur = {'p1': 3.50, 'p2': 2.00}
    old = {'p1': 3.20, 'p2': 2.40}
    stats = compute_clock_stats_from_maps(cur, old)
    m.require(abs(stats['latency_delta_code_ns'] - 0.30) < 1e-12, f'Unexpected code lat: {stats}')
    m.require(abs(stats['latency_delta_gates918_ns'] - 0.70) < 1e-12, f'Unexpected g918 lat: {stats}')
    m.require(stats['latency_delta_code_ns'] <= 0.50 < stats['latency_delta_gates918_ns'], 'Dual formula gate regression')
    checks.append('dual_latency_formulas_divergent_verdict')

    with tempfile.TemporaryDirectory(prefix='i4_l70_test_') as td:
        root = Path(td)
        before = {'instances': {
            '_19600_': ['logic_1', [0, 0], 'N', 'PLACED'],
            'clock': ['sky130_fd_sc_hd__clkbuf_1', [1000, 0], 'N', 'PLACED'],
            'macro': ['sky130_sram_2kbyte_1rw1r_32x512_8', [100000, 100000], 'N', 'FIXED'],
            'eco': ['buf_2', [2000, 0], 'N', 'FIRM'],
        }, 'terminal_nets': {'clock/A': 'clk', 'clock/X': 'clock_out'}, 'contracted_partition': 'same'}
        ins = {'buffers': [], 'original_masters': {}, 'before_partition': 'same',
               'after_contracted_partition': 'same'}
        spec = {'cells': [{'instance': 'clock'}]}
        m.write(root / 'audits/post-insert/worker.json', before)

        def check(after, pre_spec=None, intermediate=None):
            m.write(root / 'audits/openroad-repairantennas/worker.json', intermediate or after)
            return _evaluate_l70_i4(root, root / 'out', before, ins, spec, ins, after,
                                    {'logic': []}, before, True, 'test', pre_spec)

        m.require(check(before)['l70_pass'], 'Unchanged cells must pass')
        checks.append('production_l70_unchanged_passes')
        for name in ('_19600_', 'eco', 'clock'):
            for field, value, label in ((0, 'resized_2', 'master'), (1, [460, 0], 'move_0.46um'),
                                        (2, 'FS', 'orient'), (3, 'PLACED' if name == 'eco' else 'FIRM', 'status')):
                after = copy.deepcopy(before)
                after['instances'][name][field] = value
                m.require(not check(after)['l70_pass'], f'L70 missed {name}/{label}')
                checks.append(f'production_l70_{name}_{label}_fails')
        after = copy.deepcopy(before)
        after['instances']['new_diode'] = ['sky130_fd_sc_hd__diode_2', [0, 0], 'N', 'PLACED']
        result = check(after)
        m.require(not result['l70_pass'], 'Unlisted diode must fail')
        checks.append('production_l70_diode_outside_allowlist_fails')
        rule = result['post_insert_policy']['unexpected_changes'][0]
        m.require(check(after, {'l70_post_insert_allowlist': [rule]})['l70_pass'], 'Exact pre-spec exception must pass')
        checks.append('production_l70_exact_prespec_exception_passes')
        wrong = copy.deepcopy(rule)
        wrong['after']['master'] = 'wrong_diode'
        m.require(not check(after, {'l70_post_insert_allowlist': [wrong]})['l70_pass'], 'Wrong exception must fail')
        checks.append('production_l70_exception_master_mismatch_fails')
        after = copy.deepcopy(before)
        del after['instances']['_19600_']
        m.require(not check(after)['l70_pass'], 'Removed background cell must fail')
        checks.append('production_l70_removed_background_fails')
        intermediate = copy.deepcopy(before)
        intermediate['instances']['_19600_'][1][0] += 460
        m.require(not check(before, intermediate=intermediate)['l70_pass'], 'Move then restore must fail')
        checks.append('production_l70_intermediate_move_restored_still_fails')
        after = copy.deepcopy(before)
        for n in range(25):
            after['instances'][f'extra{n}'] = ['diode_2', [n, 0], 'FS', 'PLACED']
        check(after)
        delta = m.read(root / 'out/std_cell_changes_test.json')['total_40_to_final']
        m.require(len(delta['added']) == len(delta['changes']) == 25, 'Cell delta list was truncated')
        checks.append('production_l70_full_25_cell_list')
    return {'passed': len(checks), 'checks': checks}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test', action='store_true')
    p.add_argument('--input-scratch', type=Path)
    p.add_argument('--output-scratch', type=Path)
    p.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[4])
    p.add_argument('--home', type=Path, default=Path('/home/quanpham071204'))
    p.add_argument('--variant', choices=('J2-STD', 'J3-STD', 'J4A', 'J4A-STD', 'J3_repro'))
    args = p.parse_args()
    if args.self_test:
        print(json.dumps(run_evaluator_selftests(), indent=2))
        return
    if not (args.input_scratch and args.output_scratch and args.variant):
        p.error('--input-scratch, --output-scratch, --variant are required')
    spec_name = 'i2_pre_spec' if args.variant.endswith('_repro') else 'i3_pre_spec'
    out = evaluate_i4_run(
        args.input_scratch / 'runs' / args.variant, args.repo, args.output_scratch, args.home,
        args.input_scratch / (spec_name + '.json'), args.input_scratch / (spec_name + '.sha256'),
        args.variant, args.output_scratch / f'fix4_i4_eval_{args.variant}.json', args.input_scratch,
    )
    print(json.dumps({'variant': args.variant, 'verdict': out['verdict']}, indent=2))


if __name__ == '__main__':
    main()
