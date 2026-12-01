#!/usr/bin/env python3
"""In-container runner for one T052-fix4-H halo experiment: insert_fix4_h -> audit -> 3-corner GRT STA -> congestion probe."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, '/work/openlane/soc')
import measure_t052 as m  # noqa: E402
from insert_t052 import load_design, tcl  # noqa: E402
from dryrun_t052 import configure_grt  # noqa: E402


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
        raise RuntimeError(f'{script_path.name} failed rc={proc.returncode} in {cwd}: {(proc.stderr or proc.stdout)[-1000:]}')


def _congestion_probe(views: dict, config: dict, out_dir: Path):
    """Run global_route with -congestion_report_file to capture any congestion marker file alongside GRT log."""
    out_dir.mkdir(parents=True, exist_ok=True)
    req_path = out_dir / 'congestion_request.json'
    m.write(req_path, {'mode': 'congestion_probe', 'state': views, 'config': config, 'output': str(out_dir)})
    _run_or(Path('/scratch_in/scripts/container_exec_h.py'), req_path, out_dir, 'congestion_probe')


def _congestion_worker(spec: dict):
    out = Path(spec['output'])
    corner = 'nom_ss_100C_1v60'
    tech, design = load_design(spec['state'], spec['config'], out, [corner])
    # Configure layer RC and routing layers identically to configure_grt, then invoke global_route with -congestion_report_file
    configure_grt(tech, design, spec['config'], corner, out)
    rpt = out / 'congestion_markers.rpt'
    cp_rpt = out / 'check_placement.rpt'
    cp_reply = design.evalTclString(
        'if {[catch {check_placement -verbose > {' + str(cp_rpt) + '}} msg]} {set res "ERR:$msg"} else {set res "OK"}'
    )
    reply = design.evalTclString(
        'if {[catch {global_route -guide_file ' + '{' + str(out / 'probe_with_rpt.guide') + '} '
        '-congestion_report_file {' + str(rpt) + '} -congestion_iterations 50 -verbose} msg]} '
        '{set res "ERR:$msg"} else {set res "OK"}'
    )
    m.write(out / 'congestion_probe_status.json', {
        'check_placement_reply': cp_reply,
        'check_placement_report': cp_rpt.read_text(encoding='utf-8').splitlines() if cp_rpt.is_file() else [],
        'tcl_reply': reply,
        'markers_file_exists': rpt.is_file(),
        'markers_file_size': rpt.stat().st_size if rpt.is_file() else 0,
    })


def main():
    if os.environ.get('T052_REQUEST'):
        req = json.loads(Path(os.environ['T052_REQUEST']).read_text(encoding='utf-8'))
        if req.get('mode') == 'congestion_probe':
            _congestion_worker(req)
            return

    spec_path = Path(os.environ['H_JOB_SPEC'])
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    out = Path('/out')

    ins_dir = out / '40-soc-insertchannelwaypoints'
    aud_dir = out / 'audits/openroad-resizertimingpostgrt'
    sta_root = out / 'sta'
    cong_dir = out / 'congestion_probe'
    for d in (ins_dir, aud_dir, sta_root, cong_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    plan = m.read('/work/reports/m6-l2/soc-T052/plan.json')
    ins_req_path = ins_dir / 'request.json'
    m.write(ins_req_path, {
        'mode': 'insert',
        'phase': 'G40',
        'phase_plan': plan['phases']['G40'],
        'config': spec['config'],
        'state': spec['state'],
        'output': str(ins_dir),
        'h_options': spec['h_options'],
    })
    _run_or(Path('/scratch_in/scripts/insert_fix4_h.py'), ins_req_path, ins_dir, 'insert')

    ins_doc = m.read(ins_dir / 'insertion.json')
    views = ins_doc['views']

    aud_req_path = aud_dir / 'request.json'
    m.write(aud_req_path, {
        'mode': 'audit',
        'phase': 'G40',
        'phase_plan': plan['phases']['G40'],
        'config': spec['config'],
        'state': views,
        'output': str(aud_dir),
    })
    _run_or(Path('/work/openlane/soc/insert_t052.py'), aud_req_path, aud_dir, 'audit')

    corners = ('nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95')
    for corner in corners:
        cdir = sta_root / corner
        cdir.mkdir(parents=True, exist_ok=True)
        sta_req_path = cdir / 'request.json'
        m.write(sta_req_path, {
            'mode': 'sta',
            'phase': 'G40',
            'phase_plan': plan['phases']['G40'],
            'config': spec['config'],
            'state': views,
            'output': str(cdir),
            'corner': corner,
            'parasitics': 'GRT',
            'spef': None,
        })
        _run_or(Path('/work/openlane/soc/insert_t052.py'), sta_req_path, cdir, 'sta')

    _congestion_probe(views, spec['config'], cong_dir)

    # Remove bulky scratch copies inside pre_grt_guide & congestion_probe guides, keeping fresh.guide & logs
    pg_dir = ins_dir / 'pre_grt_guide'
    if pg_dir.exists():
        for ext in ('*.odb', '*.def', '*.nl.v', '*.pnl.v', '*.sdc'):
            for f in pg_dir.glob(ext):
                f.unlink()
    for gname in ('fresh.guide', 'probe_with_rpt.guide'):
        gp = cong_dir / gname
        if gp.is_file():
            gp.unlink()

    m.write(out / 'job_done.json', {
        'complete': True,
        'halo_variant': spec['h_options']['halo_variant'],
        'buffers': len(ins_doc['buffers']),
        'swaps': len(ins_doc['swaps']),
        'grt_guided_splits': len(ins_doc.get('grt_guided_splits', ())),
        'corners': list(corners),
    })


if __name__ == '__main__':
    main()
