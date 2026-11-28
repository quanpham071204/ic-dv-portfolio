#!/usr/bin/env python3
"""Host orchestrator for T052-fix4-B offline experiments (two baselines: (i) C600 and (ii) d36)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

_SOC_DIR = str(Path(__file__).resolve().parents[1])
if _SOC_DIR not in sys.path:
    sys.path.insert(0, _SOC_DIR)

from evaluate_fix4_b import evaluate_g40_run  # noqa: E402
import measure_t052 as m  # noqa: E402

IMAGE = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
CORNERS_ALL = ['nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95']


def container_state(base_tag: str) -> dict[str, str]:
    root = f'/scratch_in/{base_tag}'
    return {
        'odb': f'{root}/soc_top.odb',
        'def': f'{root}/soc_top.def',
        'nl': f'{root}/soc_top.nl.v',
        'pnl': f'{root}/soc_top.pnl.v',
        'sdc': f'{root}/soc_top.sdc',
    }


def load_base_config(scratch: Path) -> dict:
    # config paths already point to /work/... and /pdk/...
    return m.read(scratch / 'c600_base/request.json')['config']


def run_job(scratch: Path, repo: Path, v5_out: Path, rel_dir: str, job_spec: dict, force: bool = False):
    out_dir = scratch / rel_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    done_marker = 'macro_51_diagnosis.json' if job_spec['mode'] == 'inspect_51_macros' else 'job_done.json'
    if (out_dir / done_marker).is_file() and not force:
        return out_dir
    spec_path = out_dir / 'b_job_spec.json'
    m.write(spec_path, job_spec)
    cmd = [
        'docker', 'run', '--rm',
        '--network=none', '--pull=never', '--memory=8g', '--read-only',
        '--name', 't052-fix4-b-' + rel_dir.replace('/', '_'),
        '--user', '1000:1000',
        '-e', 'HOME=/out',
        '-e', 'TMPDIR=/out',
        '-e', 'PYTHONDONTWRITEBYTECODE=1',
        '-e', 'B_JOB_SPEC=/out/b_job_spec.json',
        '-v', f'{repo / "SoC"}:/work:ro',
        '-v', f'{scratch}:/scratch_in:ro',
        '-v', '/home/quanpham071204/m6-pdk:/pdk:ro',
        '-v', f'{v5_out}:/v5_out:ro',
        '-v', f'{out_dir}:/out:rw',
        '--workdir', '/out',
        '--entrypoint', 'python3',
        IMAGE,
        '-B', '/work/openlane/soc/t052fix4/container_exec_b.py',
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    (out_dir / 'host_stdout.log').write_text(res.stdout or '', encoding='utf-8')
    (out_dir / 'host_stderr.log').write_text(res.stderr or '', encoding='utf-8')
    if res.returncode != 0:
        raise RuntimeError(f'Container job {rel_dir} failed rc={res.returncode}:\n{(res.stderr or res.stdout)[-1000:]}')
    return out_dir


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--home', type=Path, default=Path('/home/quanpham071204'))
    p.add_argument('--repo', type=Path, default=Path('/home/quanpham071204/soc-teleport-agy-t052-fix4-B'))
    p.add_argument('--scratch', type=Path, default=Path('/home/quanpham071204/t052-fix4-B-scratch'))
    p.add_argument('--v5-out', type=Path, default=Path('/home/quanpham071204/.gemini/antigravity-cli/brain/424ce277-c4d9-4a66-9c2a-1be6bfe7d8d6/scratch/t052-fix3/container_out'))
    p.add_argument('--phase', choices=['b0', 'b1', 'b2', 'b3', 'b4'], required=True)
    p.add_argument('--force', action='store_true')
    p.add_argument('--combined-json', type=Path, help='Optional override JSON for b4 fix4_options')
    args = p.parse_args()

    home = args.home.resolve()
    repo = args.repo.resolve()
    scratch = args.scratch.resolve()
    v5_out = args.v5_out.resolve()
    cfg = load_base_config(scratch)
    exceptions = set(m.read(repo / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    base_max_ss = home / 'soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/sta/max_ss_100C_1v60/checks.rpt'

    def _run_and_eval(rel_dir, base_tag, opts, corners=CORNERS_ALL):
        out_dir = run_job(scratch, repo, v5_out, rel_dir, {
            'mode': 'g40_full',
            'state': container_state(base_tag),
            'config': cfg,
            'fix4_options': opts,
            'corners': corners,
        }, force=args.force)
        if len(corners) == 3:
            return evaluate_g40_run(out_dir, repo, home, base_max_ss, exceptions, rel_dir)
        return m.read(out_dir / 'job_done.json')

    if args.phase == 'b0':
        # 1) Full baselines on (i) c600 and (ii) d36
        res = {}
        res['c600_base_repro'] = _run_and_eval('runs/b0_c600_base', 'c600_base', {
            'macro_mode': 'baseline', 'fix_22312': 'swap_default', 'data_long_mode': 'baseline',
        })
        res['d36_base'] = _run_and_eval('runs/b0_d36_base', 'd36_base', {
            'macro_mode': 'baseline', 'fix_22312': 'swap_default', 'data_long_mode': 'baseline',
        })
        # Check parity against v5 G40
        v5_ins = m.read(v5_out / '40-soc-insertchannelwaypoints/insertion.json')
        b0_ins = m.read(scratch / 'runs/b0_c600_base/40-soc-insertchannelwaypoints/insertion.json')
        res['parity_vs_v5'] = {
            'v5_buffers': len(v5_ins['buffers']),
            'b0_buffers': len(b0_ins['buffers']),
            'v5_swaps': len(v5_ins['swaps']),
            'b0_swaps': len(b0_ins['swaps']),
            'exact_sites_match': ([b['site'] for b in v5_ins['buffers']] == [b['site'] for b in b0_ins['buffers']]),
            'exact_swaps_match': ([(s['instance'], s['after']) for s in v5_ins['swaps']] == [(s['instance'], s['after']) for s in b0_ins['swaps']]),
        }
        # 2) Inspect 51 macro geometry on (i) c600 and (ii) d36
        for tag, base_dir, ins_ref in [
            ('c600', 'c600_base', '/v5_out/40-soc-insertchannelwaypoints/insertion.json'),
            ('d36', 'd36_base', '/scratch_in/runs/b0_d36_base/40-soc-insertchannelwaypoints/insertion.json'),
        ]:
            guide_ref = '/v5_out/sta/nom_ss_100C_1v60/fresh.guide' if tag == 'c600' else '/scratch_in/runs/b0_d36_base/sta/nom_ss_100C_1v60/fresh.guide'
            run_job(scratch, repo, v5_out, f'runs/b0_inspect_macro_{tag}', {
                'mode': 'inspect_51_macros',
                'state': container_state(base_dir),
                'config': cfg,
                'guide_path': guide_ref,
                'baseline_insertion_path': ins_ref,
            }, force=args.force)
        m.write(scratch / 'results_b0.json', res)
        print(json.dumps({k: v if k == 'parity_vs_v5' else {'buffers': v['buffers'], 'swaps': v['swaps'], 'macro': v['macro_summary'], 'dl': v['data_long_summary'], 'residual': f"{v['residual_upper_slew_lower_bound']}S/{v['residual_upper_cap_lower_bound']}C"} for k, v in res.items()}, indent=2))

    elif args.phase == 'b1':
        res = {}
        for tag, bdir in [('c600', 'c600_base'), ('d36', 'd36_base')]:
            for mode in ('gcell_free', 'gcell_dpl'):
                res[f'{tag}_{mode}'] = _run_and_eval(f'runs/b1_{tag}_{mode}', bdir, {
                    'macro_mode': mode, 'fix_22312': 'swap_default', 'data_long_mode': 'baseline',
                })
        m.write(scratch / 'results_b1.json', res)
        print(json.dumps({k: {'evictions': v['evictions'], 'audit': v['audit_counts'], 'macro': v['macro_summary'], 'residual': f"{v['residual_upper_slew_lower_bound']}S/{v['residual_upper_cap_lower_bound']}C"} for k, v in res.items()}, indent=2))

    elif args.phase == 'b2':
        res = {}
        modes = ('noswap_buf4', 'noswap_noop', 'noswap_buf2', 'swap_smaller', 'swap_upsize_upstream', 'swap_buf_upstream')
        for tag, bdir in [('c600', 'c600_base'), ('d36', 'd36_base')]:
            for f22 in modes:
                try:
                    res[f'{tag}_{f22}'] = _run_and_eval(f'runs/b2_{tag}_{f22}', bdir, {
                        'macro_mode': 'baseline', 'fix_22312': f22, 'data_long_mode': 'baseline',
                    })
                except Exception as exc:
                    res[f'{tag}_{f22}'] = {'error': str(exc)}
        m.write(scratch / 'results_b2.json', res)
        print(json.dumps({
            k: ({'error': v['error']} if 'error' in v else {
                'buffers': v['buffers'], 'swaps': v['swaps'], 'setup': v['setup_min_ns'], 'hold': v['hold_min_ns'],
                'model_new_v': v['model_new_v'], 'd22312': {dk: dv for dk, dv in v['data_short_22312'].items() if dk != 'upstream_audit'},
            })
            for k, v in res.items()
        }, indent=2))

    elif args.phase == 'b3':
        res = {}
        variants = [
            ('ana_640', 'analytical', 640.0, False),
            ('ana_600', 'analytical', 600.0, False),
            ('grt_640', 'grt_guided_1perseg', 640.0, False),
            ('grt_600', 'grt_guided_1perseg', 600.0, False),
            ('grt_600_slew', 'grt_guided_1perseg', 600.0, True),
        ]
        for tag, bdir in [('c600', 'c600_base'), ('d36', 'd36_base')]:
            for vname, dl_m, dl_t, split_sv in variants:
                res[f'{tag}_{vname}'] = _run_and_eval(f'runs/b3_{tag}_{vname}', bdir, {
                    'macro_mode': 'baseline', 'fix_22312': 'swap_default',
                    'data_long_mode': dl_m, 'data_long_target_um': dl_t,
                    'split_dl_slew_violators': split_sv,
                })
        m.write(scratch / 'results_b3.json', res)
        print(json.dumps({
            k: {
                'buffers': v['buffers'], 'grt_splits': v['grt_guided_splits'],
                'setup': v['setup_min_ns'], 'hold': v['hold_min_ns'],
                'dl': v['data_long_summary'],
                'residual': f"{v['residual_upper_slew_lower_bound']}S/{v['residual_upper_cap_lower_bound']}C",
            }
            for k, v in res.items()
        }, indent=2))

    elif args.phase == 'b4':
        opts_map = m.read(args.combined_json) if args.combined_json else {
            'c600': {'macro_mode': 'gcell_dpl', 'fix_22312': 'noswap_buf4', 'data_long_mode': 'grt_guided_1perseg', 'data_long_target_um': 600.0, 'split_dl_slew_violators': True},
            'd36': {'macro_mode': 'gcell_dpl', 'fix_22312': 'noswap_buf4', 'data_long_mode': 'grt_guided_1perseg', 'data_long_target_um': 600.0, 'split_dl_slew_violators': True},
        }
        res = {}
        for tag, bdir in [('c600', 'c600_base'), ('d36', 'd36_base')]:
            res[f'{tag}_combined'] = _run_and_eval(f'runs/b4_{tag}_combined', bdir, opts_map[tag])
        m.write(scratch / 'results_b4.json', res)
        print(json.dumps({k: {'buffers': v['buffers'], 'swaps': v['swaps'], 'evictions': v['evictions'], 'audit': v['audit_counts'], 'equiv': v['equiv_match'], 'setup': v['setup_min_ns'], 'hold': v['hold_min_ns'], 'lat_d': v['latency_delta_max_ns'], 'skew_d': v['skew_delta_max_ns'], 'model_new_v': v['model_new_v'], 'macro': v['macro_summary'], 'dl': v['data_long_summary'], 'residual': f"{v['residual_upper_slew_lower_bound']}S/{v['residual_upper_cap_lower_bound']}C"} for k, v in res.items()}, indent=2))


if __name__ == '__main__':
    main()
