#!/usr/bin/env python3
"""In-container runner for one T052-fix4-B G40 experiment: insert_fix4 -> audit -> 1/3-corner GRT STA."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, '/work/openlane/soc')
sys.path.insert(0, '/work/openlane/soc/t052fix4')
import measure_t052 as m  # noqa: E402


def _run_or(script_path: Path, req_path: Path, cwd: Path, log_name: str):
    env = {
        **os.environ,
        'HOME': '/out',
        'TMPDIR': '/out',
        'PYTHONDONTWRITEBYTECODE': '1',
        'T052_REQUEST': str(req_path),
    }
    proc = subprocess.run(
        ['openroad', '-exit', '-no_splash', '-python', str(script_path)],
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    (cwd / (log_name + '.stdout.log')).write_text(proc.stdout or '', encoding='utf-8')
    (cwd / (log_name + '.stderr.log')).write_text(proc.stderr or '', encoding='utf-8')
    if proc.returncode != 0:
        raise RuntimeError(f'{script_path.name} failed rc={proc.returncode} in {cwd}: {(proc.stderr or proc.stdout)[-800:]}')


def main():
    spec_path = Path(os.environ['B_JOB_SPEC'])
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    out = Path('/out')
    mode = spec['mode']

    if mode == 'inspect_51_macros':
        req_path = out / 'inspect_request.json'
        m.write(req_path, {
            'mode': 'inspect_51_macros',
            'state': spec['state'],
            'config': spec['config'],
            'guide_path': spec.get('guide_path'),
            'baseline_insertion_path': spec.get('baseline_insertion_path'),
            'output': str(out),
        })
        _run_or(Path('/work/openlane/soc/t052fix4/insert_fix4.py'), req_path, out, 'inspect')
        return

    assert mode == 'g40_full', f'Unsupported mode: {mode}'
    ins_dir = out / '40-soc-insertchannelwaypoints'
    aud_dir = out / 'audits/openroad-resizertimingpostgrt'
    sta_root = out / 'sta'
    for d in (ins_dir, aud_dir, sta_root):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    plan = m.read('/work/reports/m6-l2/soc-T052/plan.json')
    ins_req = {
        'mode': 'insert',
        'phase': 'G40',
        'phase_plan': plan['phases']['G40'],
        'config': spec['config'],
        'state': spec['state'],
        'output': str(ins_dir),
        'fix4_options': spec.get('fix4_options', {}),
    }
    ins_req_path = ins_dir / 'request.json'
    m.write(ins_req_path, ins_req)
    _run_or(Path('/work/openlane/soc/t052fix4/insert_fix4.py'), ins_req_path, ins_dir, 'insert')

    ins_doc = m.read(ins_dir / 'insertion.json')
    views = ins_doc['views']

    aud_req = {
        'mode': 'audit',
        'phase': 'G40',
        'phase_plan': plan['phases']['G40'],
        'config': spec['config'],
        'state': views,
        'output': str(aud_dir),
    }
    aud_req_path = aud_dir / 'request.json'
    m.write(aud_req_path, aud_req)
    _run_or(Path('/work/openlane/soc/insert_t052.py'), aud_req_path, aud_dir, 'audit')

    corners = spec.get('corners', ['nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95'])
    for corner in corners:
        cdir = sta_root / corner
        cdir.mkdir(parents=True, exist_ok=True)
        sta_req = {
            'mode': 'sta',
            'phase': 'G40',
            'phase_plan': plan['phases']['G40'],
            'config': spec['config'],
            'state': views,
            'output': str(cdir),
            'corner': corner,
            'parasitics': 'GRT',
            'spef': None,
        }
        sta_req_path = cdir / 'request.json'
        m.write(sta_req_path, sta_req)
        _run_or(Path('/work/openlane/soc/insert_t052.py'), sta_req_path, cdir, 'sta')

    # Clean large exported ODB/DEF/NL/PNL inside pre_grt_guide temp dir if present, keep fresh.guide & checks.rpt
    pg_dir = ins_dir / 'pre_grt_guide'
    if pg_dir.exists():
        for ext in ('*.odb', '*.def', '*.nl.v', '*.pnl.v', '*.sdc'):
            for f in pg_dir.glob(ext):
                f.unlink()

    m.write(out / 'job_done.json', {
        'complete': True,
        'buffers': len(ins_doc['buffers']),
        'swaps': len(ins_doc['swaps']),
        'evictions': len(ins_doc.get('evictions', ())),
        'grt_guided_splits': len(ins_doc.get('grt_guided_splits', ())),
        'corners': corners,
    })


if __name__ == '__main__':
    main()
