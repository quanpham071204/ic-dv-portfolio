#!/usr/bin/env python3
"""Host-side evaluator for T052-fix4-A2: scores C1..C6 via measure_t052 and compares parent/child nets & net6044."""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import shutil
import sys

_THIS_DIR = str(Path(__file__).resolve().parent)
_SOC_DIR = str(Path(__file__).resolve().parents[1])
for p in (_THIS_DIR, _SOC_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import measure_t052 as m  # noqa: E402
from evaluate_fix4_a import _eval_variant_with_measure_t052, _verify_all_hashes  # noqa: E402

VARIANTS_ORDER = ('C1', 'C2', 'C3', 'C4', 'C5', 'C6')


def _top10_leaves_by_delta(variant_dir: Path, base_d39_leaves: dict) -> dict:
    """Return top-10 leaves ordered by (latency - base_d39) on worst nom corner/edge."""
    out = {}
    for corner in ('nom_ss_100C_1v60', 'nom_tt_025C_1v80'):
        table = list(csv.DictReader((variant_dir / 'sta' / corner / 'leaves.tsv').open(), delimiter='\t'))
        for edge in ('fall', 'rise'):
            if corner == 'nom_tt_025C_1v80' and edge == 'fall':
                continue
            cur = {x['pin']: float(x['latency_ns']) for x in table if x['edge'] == edge}
            old = base_d39_leaves[corner][edge]
            rows = []
            for pin in sorted(cur, key=lambda p: (-(cur[p] - old[p]), -cur[p], p))[:10]:
                rows.append({
                    'pin': pin,
                    'cur_ns': round(cur[pin], 6),
                    'base_d39_ns': round(old[pin], 6),
                    'delta_self_ns': round(cur[pin] - old[pin], 6),
                })
            out[f'{corner}:{edge}'] = rows
    return out


def _select_a2_winner(scored: list[dict]) -> dict:
    if not scored:
        return {'status': 'NO_VARIANTS_SCORED', 'chosen_variant': None, 'p1_passing_variants': []}
    p1_ok = [r for r in scored if r['a2_p1_pass']]
    if p1_ok:
        winner = min(
            p1_ok,
            key=lambda r: (
                r['p2_max_clk_cap_pf'],
                -r['p3_headroom'],
                -r['metrics']['hold_min_ns'],
                r['added_clones'],
                int(r['variant'][1:]),
            ),
        )
        return {'status': 'SELECTED_PASS', 'chosen_variant': winner['variant'], 'p1_passing_variants': [r['variant'] for r in p1_ok]}
    closest = min(
        scored,
        key=lambda r: (
            len(r['gates_failed']) + (0 if r['a2_elec_pass'] else 1),
            -r['p3_headroom'],
            r['p2_max_clk_cap_pf'],
            int(r['variant'][1:]),
        ),
    )
    return {'status': 'NO_VARIANT_PASSED_P1', 'chosen_variant': None, 'diagnostic_closest': closest['variant'], 'p1_passing_variants': []}


def _export_clock_clone_spec(spec_out: Path, winner: dict, work_dir: Path, pre_spec_sha: str) -> None:
    """Export chosen clock-clone cell list and provenance for future G40 data integration."""
    ins_doc = m.read(work_dir / 'variants' / winner['variant'] / '08-soc-insertchannelwaypoints/insertion.json')
    cells = []
    for row in ins_doc['buffers']:
        cells.append({
            'instance': m.norm(row['instance']),
            'role': row['role'],
            'root_group': row['root_group'],
            'cluster_index': row['cluster_index'],
            'master': row['master'],
            'location': {
                'x': row['site']['x'],
                'y': row['site']['y'],
                'orient': row['site']['orient'],
                'bbox': row['site']['bbox'],
                'placement_status': 'FIRM',
            },
            'parent_net': m.norm(row['input_net']),
            'child_net': m.norm(row['output_net']),
            'loads_count': len(row['loads']),
            'loads': row['loads'],
        })
    doc = {
        'schema': 'T052-fix4-A3-clock-clone-spec-v1',
        'chosen_variant': winner['variant'],
        'variant_spec': ins_doc['variant_spec'],
        'pre_spec_sha256': pre_spec_sha,
        'views': ins_doc['views'],
        'target_roots': ins_doc['target_roots'],
        'parent_nets': [[m.norm(p), g] for p, g in ins_doc['parent_nets']],
        'baseline_preservation': winner.get('baseline_preservation'),
        'metrics_summary': {
            'latency_delta_max_ns': winner['metrics']['latency_delta_max_ns'],
            'skew_delta_max_ns': winner['metrics']['skew_delta_max_ns'],
            'setup_min_ns': winner['metrics']['setup_min_ns'],
            'hold_min_ns': winner['metrics']['hold_min_ns'],
            'tt_setup_ns': winner['metrics']['tt_setup_ns'],
            'tt_hold_ns': winner['metrics']['tt_hold_ns'],
            'ff_hold_ns': winner['metrics']['ff_hold_ns'],
            'tt_rise_latency_ns': winner['metrics']['tt_rise_latency_ns'],
            'nom_ss_leaf_latency_max_ns': winner['metrics']['nom_ss_leaf_latency_max_ns'],
            'p2_max_clk_cap_pf': winner['p2_max_clk_cap_pf'],
            'p3_headroom': winner['p3_headroom'],
            'grt_new_v_nom3': winner['grt_new_v_nom3'],
            'extra_data_slews_ns': winner['extra_data_slews_ns'],
        },
        'cells': cells,
        'relocated_drivers': [c for c in cells if c['role'] == 'original_relocated'],
        'clones': [c for c in cells if c['role'] == 'parallel_clone'],
    }
    m.write(spec_out, doc)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--home', type=Path, default=Path('/home/quanpham071204'))
    p.add_argument('--repo', type=Path, default=Path('/home/quanpham071204/soc-teleport-agy-t052-fix4-A'))
    p.add_argument('--a2-dir', type=Path, default=Path('/home/quanpham071204/t052-fix4-A-scratch/a2'))
    p.add_argument('--pre-spec', type=Path, default=None)
    p.add_argument('--baseline-seg', type=Path, default=None)
    p.add_argument('--variants', default=','.join(VARIANTS_ORDER))
    p.add_argument('--out-json', type=Path, default=None)
    p.add_argument('--export-clone-spec', type=Path, default=None)
    args = p.parse_args()

    home = args.home.resolve()
    repo = args.repo.resolve()
    a2_dir = args.a2_dir.resolve()
    variants_order = tuple(v.strip() for v in args.variants.split(',') if v.strip())
    base_r2_cl = m.read(repo / 'SoC/reports/m6-l2/soc-T052/BASE-r2/clock-leaves.json')
    base_d36_sta = home / 'soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-BASE-r2/d36/sta'
    gates_doc = m.read(repo / 'SoC/reports/m6-l2/soc-T052/gates.json')
    exceptions = set(m.read(repo / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))

    eval_root = a2_dir / 'eval_root'
    if eval_root.exists():
        shutil.rmtree(eval_root)
    (eval_root / 'SoC/reports/m6-l2/soc-T052').mkdir(parents=True)
    shutil.copy2(repo / 'SoC/reports/m6-l2/soc-T052/gates.json', eval_root / 'SoC/reports/m6-l2/soc-T052/gates.json')

    baseline_seg_path = args.baseline_seg.resolve() if args.baseline_seg else (a2_dir / 'baseline_d36/baseline_d36_segments.json')
    baseline_seg = m.read(baseline_seg_path)
    pre_spec_path = args.pre_spec.resolve() if args.pre_spec else (a2_dir / 'a2_pre_spec.json')
    pre_spec_sha = m.sha(pre_spec_path)
    pre_spec = m.read(pre_spec_path)

    scored = []
    for vid in variants_order:
        vdir = a2_dir / 'variants' / vid
        if not (vdir / 'variant_run_summary.json').is_file():
            continue
        base_eval = _eval_variant_with_measure_t052(
            vdir, repo, eval_root, gates_doc,
            base_r2_cl['d39'], base_r2_cl['d36'], base_d36_sta, exceptions,
        )
        # Rebind series clean naming and inspect parent + child segments & extra slews
        run_sum = m.read(vdir / 'variant_run_summary.json')
        seg_doc = m.read(vdir / 'clock_segments_ss/clock_segments.json')
        parent_segs = seg_doc['parent_segments']
        child_segs = seg_doc['segments']
        parent_violations = sum(len(s['violated_rows']) for s in parent_segs)
        child_violations = sum(len(s['violated_rows']) for s in child_segs)
        parent_by_name = {s['root_group']: s for s in parent_segs}
        child_by_root = defaultdict(list)
        for s in child_segs:
            child_by_root[s['root_group']].append(s)

        max_parent_cap = max(s['cap_total_pf'] for s in parent_segs)
        max_parent_slew = max(s['load_slew_max_ns'] for s in parent_segs)
        max_child_cap = max(s['cap_total_pf'] for s in child_segs)
        max_child_slew = max(s['load_slew_max_ns'] for s in child_segs)
        p2_max_clk_cap = max(max_parent_cap, max_child_cap)

        baseline_pres = run_sum.get('baseline_preservation')
        baseline_ok = True if baseline_pres is None else (
            baseline_pres.get('moved_count') == 0 and
            baseline_pres.get('orient_changed_count') == 0 and
            baseline_pres.get('halo_violations') == 0
        )
        a2_elec_pass = (
            parent_violations == 0 and
            child_violations == 0 and
            base_eval['grt_new_v_nom3'] == 0
        )
        a2_p1_pass = (base_eval['gates_verdict_status'] == 'PASS' and a2_elec_pass and baseline_ok)

        # Detailed per-root & net6044 before/after comparison
        net6044_segs = child_by_root['net6044']
        net6044_parent = parent_by_name['parent:net6044']
        top10 = _top10_leaves_by_delta(vdir, base_r2_cl['d39'])

        base_eval.update({
            'added_clones': run_sum['added_clones'],
            'relocated_drivers': run_sum['relocated_drivers'],
            'baseline_preservation': baseline_pres,
            'baseline_ok': baseline_ok,
            'parent_violations': parent_violations,
            'child_violations': child_violations,
            'max_parent_cap_pf': round(max_parent_cap, 6),
            'max_parent_slew_ns': round(max_parent_slew, 6),
            'max_child_cap_pf': round(max_child_cap, 6),
            'max_child_slew_ns': round(max_child_slew, 6),
            'p2_max_clk_cap_pf': round(p2_max_clk_cap, 6),
            'a2_elec_pass': a2_elec_pass,
            'a2_p1_pass': a2_p1_pass,
            'parent_segments': parent_segs,
            'child_segments': child_segs,
            'extra_data_slews_ns': {k: round(v, 6) if v is not None else None for k, v in seg_doc['extra_data_slews_ns'].items()},
            'net6044_detail': {
                'parent': net6044_parent,
                'children': net6044_segs,
            },
            'top10_leaves_by_delta': top10,
        })
        scored.append(base_eval)

    selection = _select_a2_winner(scored)
    hashes = _verify_all_hashes(home, repo)

    if args.export_clone_spec and selection['chosen_variant'] is not None:
        winner = next(r for r in scored if r['variant'] == selection['chosen_variant'])
        _export_clock_clone_spec(args.export_clone_spec.resolve(), winner, a2_dir, pre_spec_sha)

    out_path = args.out_json.resolve() if args.out_json else (a2_dir / 'fix4_a2_evaluation.json')
    out = {
        'pre_spec_sha256': pre_spec_sha,
        'pre_spec': pre_spec,
        'baseline_d36_segments': baseline_seg,
        'variants_scored': scored,
        'selection': selection,
        'conditional_step3_status': (
            'ELIGIBLE' if selection['chosen_variant'] is not None
            else 'null — CHƯA KIỂM (0 biến thể đạt P1, dừng theo đề)'
        ),
        'hash_verification': hashes,
    }
    m.write(out_path, out)
    compact = {
        'pre_spec_sha256': pre_spec_sha,
        'selection': selection,
        'variants': [
            {
                'variant': r['variant'],
                'clones': r['added_clones'],
                'lat_d': r['metrics']['latency_delta_max_ns'],
                'skew_d': r['metrics']['skew_delta_max_ns'],
                'hold_min': r['metrics']['hold_min_ns'],
                'ff_hold': r['metrics']['ff_hold_ns'],
                'tt_rise': r['metrics']['tt_rise_latency_ns'],
                'parent_max_cap': r['max_parent_cap_pf'],
                'child_max_cap': r['max_child_cap_pf'],
                'parent_viols': r['parent_violations'],
                'child_viols': r['child_violations'],
                'grt_new_v': r['grt_new_v_nom3'],
                'extra_slews': r['extra_data_slews_ns'],
                'baseline_ok': r['baseline_ok'],
                'gates_status': r['gates_verdict_status'],
                'a2_p1_pass': r['a2_p1_pass'],
            }
            for r in scored
        ],
        'protected_ok': hashes['protected_ok'],
        'evidence_count': hashes['evidence_count'],
    }
    print(json.dumps(compact, indent=2))


if __name__ == '__main__':
    main()
