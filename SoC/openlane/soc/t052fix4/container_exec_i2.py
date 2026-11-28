#!/usr/bin/env python3
"""In-container orchestrator for T052-fix4-I2 (J1, J2, J3): enforces pre-spec before running insert -> audit -> STA -> d36 equiv."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

_THIS_DIR = str(Path(__file__).resolve().parent)
_SOC_DIR = str(Path(__file__).resolve().parents[1])
for p in (_SOC_DIR, _THIS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import measure_t052 as m  # noqa: E402
from insert_fix4_i2 import enforce_i2_prespec  # noqa: E402


def _run_or(script_path: Path, req_path: Path, cwd: Path, log_name: str, extra_args=(), env_key='T052_REQUEST', extra_env=None):
    env = {
        **os.environ,
        'HOME': '/out',
        'TMPDIR': '/out',
        'PYTHONDONTWRITEBYTECODE': '1',
        env_key: str(req_path),
    }
    if extra_env:
        env.update(extra_env)
    proc = subprocess.run(
        ['openroad', '-exit', '-no_splash', '-python', str(script_path), *extra_args],
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    (cwd / (log_name + '.stdout.log')).write_text(proc.stdout or '', encoding='utf-8')
    (cwd / (log_name + '.stderr.log')).write_text(proc.stderr or '', encoding='utf-8')
    if proc.returncode != 0:
        raise RuntimeError(f'{script_path.name} failed rc={proc.returncode} in {cwd}: {(proc.stderr or proc.stdout)[-1000:]}')


def _parse_grt_overflow(log_text: str, corner: str) -> int:
    tables = log_text.split('[INFO GRT-0096] Final congestion report:')[1:]
    m.require(tables, f'Missing GRT-0096 table on {corner}')
    match = re.search(r'^Total\s+\d+\s+\d+\s+[\d.]+%\s+(\d+)\s*/\s*(\d+)\s*/\s*(\d+)', tables[-1], re.M)
    m.require(match is not None, f'Missing GRT Total overflow row on {corner}')
    return int(match[3])


def _d36_equiv_check(req_path: Path):
    from insert_t052 import COMPLETE_MARKER, contracted, load_design, partition_digest
    req = m.read(req_path)
    out = Path(req['output'])
    out.mkdir(parents=True, exist_ok=True)
    _tech, design = load_design(req['state'], req['config'], out)
    block = design.getBlock()
    part = contracted(block, req['contract_instances'])
    m.write(out / 'd36_equiv_check.json', {
        'complete': COMPLETE_MARKER,
        'contract_instances_count': len(req['contract_instances']),
        'g40_buffers_count': req['g40_buffers_count'],
        'k1_cells_count': req['k1_cells_count'],
        'contracted_partition': partition_digest(part),
        'odb_sha256': m.sha(req['state']['odb']),
    })


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=['run', 'd36_equiv_check'], default='run')
    args, _ = p.parse_known_args()
    if args.mode == 'd36_equiv_check':
        _d36_equiv_check(Path(os.environ['T052_REQUEST']))
        return

    spec = json.loads(Path(os.environ['I2_JOB_SPEC']).read_text(encoding='utf-8'))
    m.require(spec['mode'] == 'g40_i2_variant', f"Unsupported mode: {spec.get('mode')}")
    opts = dict(spec['fix4_options'])
    pre_spec = enforce_i2_prespec(opts, spec['expected_pre_spec_sha256'], odb_path=spec['state']['odb'])

    out = Path('/out')
    ins_dir = out / '40-soc-insertchannelwaypoints'
    aud_dir = out / 'audits/openroad-resizertimingpostgrt'
    sta_root = out / 'sta'
    clk_seg_dir = out / 'clock_segments_ss'
    equiv_dir = out / 'd36_equiv_check'
    for d in (ins_dir, aud_dir, sta_root, clk_seg_dir, equiv_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    plan = m.read('/work/reports/m6-l2/soc-T052/plan.json')
    manifest = m.read('/work/reports/m6-l2/soc-T052/manifest-324.json')
    clock_roots = {r['net'] for r in manifest['nets'] if r['group'] == 'clock'}
    m.require(sorted(clock_roots) == sorted(opts['excluded_clock_roots']), 'Clock roots diverge from pre-spec')
    g40_data_plan = dict(plan['phases']['G40'])
    g40_data_plan['roots'] = [r for r in plan['phases']['G40']['roots'] if r not in clock_roots]
    m.require(len(g40_data_plan['roots']) == int(opts['g40_data_root_count']), 'Non-clock root count mismatch')

    ins_req_path = ins_dir / 'request.json'
    m.write(ins_req_path, {
        'mode': 'insert',
        'phase': 'G40',
        'phase_plan': g40_data_plan,
        'config': spec['config'],
        'state': spec['state'],
        'output': str(ins_dir),
        'fix4_options': opts,
        'expected_pre_spec_sha256': spec['expected_pre_spec_sha256'],
    })
    _run_or(
        Path('/work/openlane/soc/t052fix4/insert_fix4_i2.py'),
        ins_req_path, ins_dir, 'insert',
        extra_env={'I2_PRE_SPEC_SHA256': spec['expected_pre_spec_sha256']},
    )

    ins_doc = m.read(ins_dir / 'insertion.json')
    views = ins_doc['views']

    aud_req_path = aud_dir / 'request.json'
    m.write(aud_req_path, {
        'mode': 'audit',
        'phase': 'G40',
        'phase_plan': g40_data_plan,
        'config': spec['config'],
        'state': views,
        'output': str(aud_dir),
    })
    _run_or(Path('/work/openlane/soc/insert_t052.py'), aud_req_path, aud_dir, 'audit')

    corners = spec.get('corners', ['nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95'])
    overflow_by_corner = {}
    clone_spec = m.read(opts['clock_clone_spec_path'])
    preserve_mode = opts['preserve_clock_routes_mode']

    if preserve_mode == 'openroad_incremental_grt':
        for corner in corners:
            cdir = sta_root / corner
            cdir.mkdir(parents=True, exist_ok=True)
            sta_req_path = cdir / 'request.json'
            m.write(sta_req_path, {
                'mode': 'sta_incremental',
                'phase': 'G40',
                'phase_plan': g40_data_plan,
                'config': spec['config'],
                'k1_state': spec['state'],
                'state': views,
                'views': views,
                'output': str(cdir),
                'corner': corner,
                'insertion_path': str(ins_dir / 'insertion.json'),
                'audit_path': str(aud_dir / 'worker.json'),
                'clk_seg_dir': str(clk_seg_dir) if corner == 'nom_ss_100C_1v60' else None,
                'fix4_options': opts,
                'expected_pre_spec_sha256': spec['expected_pre_spec_sha256'],
            })
            _run_or(
                Path('/work/openlane/soc/t052fix4/insert_fix4_i2.py'),
                sta_req_path, cdir, 'sta',
                extra_env={'I2_PRE_SPEC_SHA256': spec['expected_pre_spec_sha256']},
            )
            overflow_by_corner[corner] = _parse_grt_overflow((cdir / 'sta.stdout.log').read_text(encoding='utf-8'), corner)
        seg_guide_sha = m.sha(clk_seg_dir / 'fresh.guide')
        sta_ss_guide_sha = m.sha(sta_root / 'nom_ss_100C_1v60/fresh.guide')
    else:
        for corner in corners:
            cdir = sta_root / corner
            cdir.mkdir(parents=True, exist_ok=True)
            sta_req_path = cdir / 'request.json'
            m.write(sta_req_path, {
                'mode': 'sta',
                'phase': 'G40',
                'phase_plan': g40_data_plan,
                'config': spec['config'],
                'state': views,
                'output': str(cdir),
                'corner': corner,
                'parasitics': 'GRT',
                'spef': None,
            })
            _run_or(Path('/work/openlane/soc/insert_t052.py'), sta_req_path, cdir, 'sta')
            overflow_by_corner[corner] = _parse_grt_overflow((cdir / 'sta.stdout.log').read_text(encoding='utf-8'), corner)

        k1_ref_path = clk_seg_dir / 'k1_clock_insertion_ref.json'
        m.write(k1_ref_path, {
            'parent_nets': clone_spec['parent_nets'],
            'buffers': [
                {'instance': c['instance'], 'root_group': c['root_group'], 'role': c['role'], 'output_net': c['child_net']}
                for c in clone_spec['cells']
            ],
        })
        seg_req_path = clk_seg_dir / 'request.json'
        m.write(seg_req_path, {
            'mode': 'measure_segments',
            'state': views,
            'config': spec['config'],
            'output': str(clk_seg_dir),
            'insertion_path': str(k1_ref_path),
        })
        _run_or(
            Path('/work/openlane/soc/t052fix4/clock_clone_a3_worker.py'),
            seg_req_path, clk_seg_dir, 'clock_seg',
            extra_args=('--mode', 'measure_segments'),
            env_key='T052_SEG_REQUEST',
        )
        seg_guide_sha = m.sha(clk_seg_dir / 'fresh.guide')
        sta_ss_guide_sha = m.sha(sta_root / 'nom_ss_100C_1v60/fresh.guide')

    k1_names = [c['instance'] for c in clone_spec['cells']]
    g40_names = [b['instance'] for b in ins_doc['buffers']]
    equiv_req_path = equiv_dir / 'request.json'
    m.write(equiv_req_path, {
        'state': views,
        'config': spec['config'],
        'output': str(equiv_dir),
        'contract_instances': g40_names + k1_names,
        'g40_buffers_count': len(g40_names),
        'k1_cells_count': len(k1_names),
    })
    _run_or(
        Path('/work/openlane/soc/t052fix4/container_exec_i2.py'),
        equiv_req_path, equiv_dir, 'd36_equiv',
        extra_args=('--mode', 'd36_equiv_check'),
    )

    m.write(out / 'job_done.json', {
        'complete': True,
        'variant_id': opts['variant_id'],
        'pre_spec_sha256': spec['expected_pre_spec_sha256'],
        'input_odb_sha256': m.sha(spec['state']['odb']),
        'excluded_clock_roots': sorted(clock_roots),
        'g40_root_count': len(g40_data_plan['roots']),
        'variant_spec': opts,
        'buffers': len(ins_doc['buffers']),
        'swaps': len(ins_doc['swaps']),
        'evictions': len(ins_doc.get('evictions', ())),
        'pass2_converged': ins_doc['pass2_converged'],
        'pass2_rounds': ins_doc['pass2_rounds'],
        'grt_guided_splits': len(ins_doc.get('grt_guided_splits', ())),
        'halo_verification': ins_doc['halo_verification'],
        'l70_invariant': ins_doc['l70_invariant'],
        'grt_overflow_by_corner': overflow_by_corner,
        'grt_overflow_max': max(overflow_by_corner.values()),
        'clock_seg_guide_matches_nom_ss': (seg_guide_sha == sta_ss_guide_sha),
        'corners': corners,
    })


if __name__ == '__main__':
    main()
