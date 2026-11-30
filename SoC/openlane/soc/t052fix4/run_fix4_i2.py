#!/usr/bin/env python3
"""Host orchestrator for T052-fix4-I2: runs pre-spec guard self-test, J1/J2/J3 containers under flock, and scores all candidates."""
from __future__ import annotations

import argparse
import fcntl
import json
from pathlib import Path
import subprocess
import sys
import time

_THIS_DIR = str(Path(__file__).resolve().parent)
_SOC_DIR = str(Path(__file__).resolve().parents[1])
for p in (_SOC_DIR, _THIS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from evaluate_fix4_i import evaluate_i_run  # noqa: E402
import measure_t052 as m  # noqa: E402

IMAGE = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
CORNERS_ALL = ['nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95']


def run_variant_under_flock(vid: str, opts: dict, pre_spec_sha: str, pre_spec: dict, cfg: dict, home: Path, repo: Path, scratch: Path, force: bool = False) -> Path:
    run_dir = scratch / 'runs' / vid
    run_dir.mkdir(parents=True, exist_ok=True)
    if (run_dir / 'job_done.json').is_file() and not force:
        done = m.read(run_dir / 'job_done.json')
        if done.get('pre_spec_sha256') == pre_spec_sha and done.get('variant_spec') == opts:
            return run_dir

    k1_dir = scratch / 'k1_base'
    m.require(m.sha(k1_dir / 'soc_top.odb') == pre_spec['k1_base']['soc_top_odb_sha256'], 'k1_base/soc_top.odb SHA mismatch')
    m.require(m.sha(k1_dir / 'clock_clone_spec.json') == pre_spec['k1_base']['clock_clone_spec_sha256'], 'k1_base/clock_clone_spec.json SHA mismatch')
    m.require(m.sha(k1_dir / 'soc_top.sdc') == pre_spec['k1_base']['soc_top_sdc_sha256'], 'k1_base/soc_top.sdc SHA mismatch')
    for fn, exp_sha in pre_spec['h_scripts_sha256'].items():
        m.require(m.sha(repo / 'SoC/openlane/soc/t052fix4' / fn) == exp_sha, f'Copied H script SHA mismatch: {fn}')

    m.write(run_dir / 'i2_job_spec.json', {
        'mode': 'g40_i2_variant',
        'expected_pre_spec_sha256': pre_spec_sha,
        'state': {
            'odb': '/scratch_in/k1_base/soc_top.odb',
            'def': '/scratch_in/k1_base/soc_top.def',
            'nl': '/scratch_in/k1_base/soc_top.nl.v',
            'pnl': '/scratch_in/k1_base/soc_top.pnl.v',
            'sdc': '/scratch_in/k1_base/soc_top.sdc',
            'metrics': {},
        },
        'config': cfg,
        'fix4_options': opts,
        'corners': CORNERS_ALL,
    })

    cmd = [
        'docker', 'run', '--rm',
        '--network=none', '--pull=never', '--memory=8g', '--read-only',
        '--name', f't052-fix4-i2-{vid}',
        '--label', f't052.screen=t052-fix4-i2-{vid}',
        '--user', '1000:1000',
        '-e', 'HOME=/out',
        '-e', 'TMPDIR=/out',
        '-e', 'PYTHONDONTWRITEBYTECODE=1',
        '-e', 'I2_JOB_SPEC=/out/i2_job_spec.json',
        '-e', f'I2_PRE_SPEC_SHA256={pre_spec_sha}',
        '-v', f'{repo / "SoC"}:/work:ro',
        '-v', f'{scratch}:/scratch_in:ro',
        '-v', f'{home / "m6-pdk"}:/pdk:ro',
        '-v', f'{run_dir}:/out:rw',
        '--workdir', '/out',
        '--entrypoint', 'python3',
        IMAGE,
        '-B', '/work/openlane/soc/t052fix4/container_exec_i2.py',
    ]

    lock_path = home / '.openlane.lock'
    with lock_path.open('a+') as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        ps = subprocess.run(['docker', 'ps', '-q', '--filter', f'ancestor={IMAGE}'], capture_output=True, text=True, check=True)
        m.require(not ps.stdout.strip(), f'Another OpenLane container running while flock held: {ps.stdout}')
        t0 = time.monotonic()
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        dt = time.monotonic() - t0

    (run_dir / 'host_stdout.log').write_text(res.stdout or '', encoding='utf-8')
    (run_dir / 'host_stderr.log').write_text(res.stderr or '', encoding='utf-8')
    m.write(run_dir / 'host_timing.json', {'elapsed_s': round(dt, 2), 'returncode': res.returncode})
    if res.returncode != 0:
        raise RuntimeError(f'Container {vid} failed rc={res.returncode}:\n{(res.stderr or res.stdout)[-1500:]}')
    return run_dir


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--home', type=Path, default=Path('/home/quanpham071204'))
    p.add_argument('--repo', type=Path, default=Path('/home/quanpham071204/soc-teleport-agy-t052-fix4-I2'))
    p.add_argument('--scratch', type=Path, default=Path('/home/quanpham071204/t052-fix4-I2-scratch'))
    p.add_argument('--variants', nargs='+', default=['J1', 'J2', 'J3'])
    p.add_argument('--force', action='store_true')
    args = p.parse_args()

    home = args.home.resolve()
    repo = args.repo.resolve()
    scratch = args.scratch.resolve()

    pre_spec_path = scratch / 'i2_pre_spec.json'
    pre_spec_sha = (scratch / 'i2_pre_spec.sha256').read_text(encoding='utf-8').split()[0]
    m.require(m.sha(pre_spec_path) == pre_spec_sha, 'i2_pre_spec.json hash mismatch!')
    pre_spec = m.read(pre_spec_path)
    cfg = m.read(scratch / 'k1_base/b_c600_request.json')['config']

    # Run --self-test-prespec-guard first and record output
    guard_res = subprocess.run(
        ['python3', '-B', str(repo / 'SoC/openlane/soc/t052fix4/insert_fix4_i2.py'), '--self-test-prespec-guard'],
        capture_output=True, text=True, check=True,
    )
    guard_doc = json.loads(guard_res.stdout)
    m.write(scratch / 'prespec_guard_selftest.json', guard_doc)

    evals = {}
    for vid in args.variants:
        m.require(vid in pre_spec['variants'], f'Variant {vid} missing in i2_pre_spec.json')
        opts = pre_spec['variants'][vid]
        rdir = run_variant_under_flock(vid, opts, pre_spec_sha, pre_spec, cfg, home, repo, scratch, force=args.force)
        ev_out = scratch / f'fix4_i2_eval_{vid}.json'
        ev = evaluate_i_run(
            rdir, repo, scratch, home,
            pre_spec_path=pre_spec_path,
            pre_spec_sha_path=(scratch / 'i2_pre_spec.sha256'),
            variant_id=vid,
            out_json_path=ev_out,
        )
        evals[vid] = ev

    def rank_key(v):
        e = evals[v]
        gm = e['g40_metrics']
        return (
            1 if e['verdict']['overall_offline_pass'] else 0,
            -(gm['zero_margin_residual_upper_slew'] + gm['zero_margin_residual_upper_cap']),
            -e['job_done']['buffers'],
            gm['setup_min_ns'],
        )

    ranked = sorted(evals.keys(), key=rank_key, reverse=True)
    winner = ranked[0] if evals[ranked[0]]['verdict']['overall_offline_pass'] else None

    summary = {
        'pre_spec_sha256': pre_spec_sha,
        'guard_selftest': guard_doc,
        'ranked_variants': ranked,
        'winner': winner,
        'variants_table': {
            v: {
                'overall_offline_pass': evals[v]['verdict']['overall_offline_pass'],
                'verdict': evals[v]['verdict'],
                'buffers': evals[v]['job_done']['buffers'],
                'swaps': evals[v]['job_done']['swaps'],
                'pass2_converged': evals[v]['job_done']['pass2_converged'],
                'pass2_rounds': evals[v]['job_done']['pass2_rounds'],
                'residual_slew_cap': f"{evals[v]['g40_metrics']['zero_margin_residual_upper_slew']}S/{evals[v]['g40_metrics']['zero_margin_residual_upper_cap']}C",
                'macro_pass': evals[v]['zero_margin_residual']['macro_summary'],
                'data_long_summary': evals[v]['zero_margin_residual']['data_long_summary'],
                'outside_4roots_max_abs_delta_vs_k1_ns': evals[v]['clock_analysis']['outside_4roots_max_abs_delta_vs_k1_ns'],
                'latency_delta_vs_d39_ns': evals[v]['clock_analysis']['latency_delta_max_vs_d39_ns'],
                'skew_delta_vs_d39_ns': evals[v]['clock_analysis']['skew_delta_max_vs_d39_ns'],
                'latency_delta_vs_d36_ns': evals[v]['clock_analysis']['latency_delta_max_vs_d36_ns'],
                'skew_delta_vs_d36_ns': evals[v]['clock_analysis']['skew_delta_max_vs_d36_ns'],
                'setup_min_ns': evals[v]['g40_metrics']['setup_min_ns'],
                'hold_min_ns': evals[v]['g40_metrics']['hold_min_ns'],
                'l70_traced_clock_tree_cells': evals[v]['l70_invariant']['traced_clock_tree_cells_count'],
                'l70_traced_clock_tree_diffs': evals[v]['l70_invariant']['traced_clock_tree_diffs_count'],
                'l70_all_clock_cells': evals[v]['l70_invariant']['all_clock_cells_checked'],
                'l70_wire_maxlen_clock_diffs': evals[v]['l70_invariant']['wire_max_length_clock_diffs_count'],
                'worsened_preexisting_gt_0_count': evals[v]['grt_violations_analysis']['k1_preexisting_violations_delta']['worsened_gt_0_count'],
                'worsened_preexisting_gt_1e6_count': evals[v]['grt_violations_analysis']['k1_preexisting_violations_delta']['worsened_gt_1e6_count'],
                'elapsed_s': m.read(scratch / 'runs' / v / 'host_timing.json')['elapsed_s'],
            }
            for v in args.variants
        },
    }
    m.write(scratch / 'fix4_i2_summary.json', summary)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
