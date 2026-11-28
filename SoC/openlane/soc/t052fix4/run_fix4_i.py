#!/usr/bin/env python3
"""Host orchestrator for T052-fix4-I: offline G40 (320 data/macro roots) on top of K1 (clock clone)."""
from __future__ import annotations

import argparse
import fcntl
import json
from pathlib import Path
import subprocess
import sys

_THIS_DIR = str(Path(__file__).resolve().parent)
_SOC_DIR = str(Path(__file__).resolve().parents[1])
for p in (_SOC_DIR, _THIS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from evaluate_fix4_i import evaluate_i_run  # noqa: E402
import measure_t052 as m  # noqa: E402

IMAGE = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
CORNERS_ALL = ['nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--home', type=Path, default=Path('/home/quanpham071204'))
    p.add_argument('--repo', type=Path, default=Path('/home/quanpham071204/soc-teleport-agy-t052-fix4-I'))
    p.add_argument('--scratch', type=Path, default=Path('/home/quanpham071204/t052-fix4-I-scratch'))
    p.add_argument('--combined-json', type=Path, required=True, help='Required JSON specifying combined fix4_options')
    p.add_argument('--force', action='store_true')
    args = p.parse_args()

    home = args.home.resolve()
    repo = args.repo.resolve()
    scratch = args.scratch.resolve()

    pre_spec_sha_exp = (scratch / 'i_pre_spec.sha256').read_text(encoding='utf-8').split()[0]
    m.require(m.sha(scratch / 'i_pre_spec.json') == pre_spec_sha_exp, 'i_pre_spec.json hash mismatch before launch')
    pre_spec = m.read(scratch / 'i_pre_spec.json')
    opts = m.read(args.combined_json.resolve())
    m.require(opts == pre_spec['variant_spec'], f'combined-json {opts} != frozen variant_spec {pre_spec["variant_spec"]}')

    k1_dir = scratch / 'k1_base'
    m.require(
        m.sha(k1_dir / 'soc_top.odb') == pre_spec['k1_base']['soc_top_odb_sha256'],
        'k1_base/soc_top.odb SHA-256 mismatch',
    )
    m.require(
        m.sha(k1_dir / 'clock_clone_spec.json') == pre_spec['k1_base']['clock_clone_spec_sha256'],
        'k1_base/clock_clone_spec.json SHA-256 mismatch',
    )

    cfg = m.read(k1_dir / 'b_c600_request.json')['config']
    run_dir = scratch / 'runs/i_k1_g40_combined'
    run_dir.mkdir(parents=True, exist_ok=True)
    if args.force or not (run_dir / 'job_done.json').is_file():
        m.write(run_dir / 'i_job_spec.json', {
            'mode': 'g40_k1_integration',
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
            '--name', 't052-fix4-i-k1-g40',
            '--user', '1000:1000',
            '-e', 'HOME=/out',
            '-e', 'TMPDIR=/out',
            '-e', 'PYTHONDONTWRITEBYTECODE=1',
            '-e', 'I_JOB_SPEC=/out/i_job_spec.json',
            '-v', f'{repo / "SoC"}:/work:ro',
            '-v', f'{scratch}:/scratch_in:ro',
            '-v', f'{home / "m6-pdk"}:/pdk:ro',
            '-v', f'{run_dir}:/out:rw',
            '--workdir', '/out',
            '--entrypoint', 'python3',
            IMAGE,
            '-B', '/work/openlane/soc/t052fix4/container_exec_i.py',
        ]
        with (home / '.openlane.lock').open('a+') as lock_fh:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
            res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        (run_dir / 'host_stdout.log').write_text(res.stdout or '', encoding='utf-8')
        (run_dir / 'host_stderr.log').write_text(res.stderr or '', encoding='utf-8')
        if res.returncode != 0:
            raise RuntimeError(f'Container job failed rc={res.returncode}:\n{(res.stderr or res.stdout)[-1200:]}')

    evaluate_i_run(run_dir, repo, scratch, home)


if __name__ == '__main__':
    main()
