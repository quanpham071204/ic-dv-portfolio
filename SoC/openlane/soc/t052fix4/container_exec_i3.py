#!/usr/bin/env python3
"""In-container orchestrator for T052-fix4-I3: I2 reproduction, standard OpenLane 2.3.10 post-GRT step chain, and J4 fallbacks."""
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
from insert_fix4_i3 import enforce_prespec  # noqa: E402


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


def _run_openlane_step(step_id: str, cfg_path: Path, state_in_path: Path, step_out: Path) -> Path:
    if step_out.exists():
        shutil.rmtree(step_out)
    cmd = [
        'python3', '-m', 'openlane.steps', 'run',
        '--manual-pdk',
        '--pdk-root', '/pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af',
        '-p', 'sky130A',
        '-s', 'sky130_fd_sc_hd',
        '--id', step_id,
        '-c', str(cfg_path),
        '-i', str(state_in_path),
        '-o', str(step_out),
        '--hide-progress-bar',
    ]
    env = {
        **os.environ,
        'HOME': '/out',
        'TMPDIR': '/out',
        'PYTHONDONTWRITEBYTECODE': '1',
    }
    proc = subprocess.run(cmd, env=env, text=True, capture_output=True, check=False)
    step_out.mkdir(parents=True, exist_ok=True)
    (step_out / 'step_cli.stdout.log').write_text(proc.stdout or '', encoding='utf-8')
    (step_out / 'step_cli.stderr.log').write_text(proc.stderr or '', encoding='utf-8')
    if proc.returncode != 0:
        raise RuntimeError(f'OpenLane step {step_id} failed rc={proc.returncode}:\n{(proc.stderr or proc.stdout)[-1500:]}')
    state_out = step_out / 'state_out.json'
    m.require(state_out.is_file(), f'OpenLane step {step_id} missing state_out.json')
    return state_out


def _parse_grt_overflow_all(log_text: str, label: str) -> int:
    tables = log_text.split('[INFO GRT-0096] Final congestion report:')[1:]
    m.require(tables, f'Missing GRT-0096 table on {label}')
    vals = []
    for tbl in tables:
        match = re.search(r'^Total\s+\d+\s+\d+\s+[\d.]+%\s+(\d+)\s*/\s*(\d+)\s*/\s*(\d+)', tbl, re.M)
        m.require(match is not None, f'Missing GRT Total overflow row on {label}')
        vals.append(int(match[3]))
    return max(vals)


def _d36_equiv_check(req_path: Path):
    from insert_t052 import COMPLETE_MARKER, contracted, load_design, partition_digest
    req = m.read(req_path)
    out = Path(req['output'])
    out.mkdir(parents=True, exist_ok=True)
    _tech, design = load_design(req['state'], req['config'], out)
    block = design.getBlock()
    ignored = list(req.get('ignored_diodes', ()))
    contract_list = list(req['contract_instances'])
    if req.get('auto_collect_post_std'):
        base_set = set(req['original_masters'].keys()) | set(contract_list)
        for inst in block.getInsts():
            nm, mst = inst.getName(), inst.getMaster().getName()
            if nm not in base_set:
                if re.fullmatch(r'sky130_fd_sc_hd__diode_\d+', mst):
                    ignored.append(nm)
                else:
                    contract_list.append(nm)
    part = contracted(block, contract_list, ignored)
    m.write(out / 'd36_equiv_check.json', {
        'complete': COMPLETE_MARKER,
        'contract_instances_count': len(contract_list),
        'ignored_diodes_count': len(ignored),
        'g40_buffers_count': req['g40_buffers_count'],
        'k1_cells_count': req['k1_cells_count'],
        'contracted_partition': partition_digest(part),
        'odb_sha256': m.sha(req['state']['odb']),
    })


def _run_g40_i3_variant(spec: dict):
    opts = dict(spec['fix4_options'])
    pre_spec_path = Path(spec.get('pre_spec_path', '/scratch_in/i3_pre_spec.json'))
    pre_spec_sha_path = Path(spec.get('pre_spec_sha_path', '/scratch_in/i3_pre_spec.sha256'))
    env_key = spec.get('pre_spec_env_key', 'I3_PRE_SPEC_SHA256')
    enforce_prespec(
        opts, spec['expected_pre_spec_sha256'], odb_path=spec['state']['odb'],
        pre_spec_path=pre_spec_path, pre_spec_sha_path=pre_spec_sha_path, env_key=env_key,
    )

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
        'pre_spec_path': str(pre_spec_path),
        'pre_spec_sha_path': str(pre_spec_sha_path),
        'pre_spec_env_key': env_key,
    })
    _run_or(
        Path('/work/openlane/soc/t052fix4/insert_fix4_i3.py'),
        ins_req_path, ins_dir, 'insert',
        extra_env={env_key: spec['expected_pre_spec_sha256']},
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
                'pre_spec_path': str(pre_spec_path),
                'pre_spec_sha_path': str(pre_spec_sha_path),
                'pre_spec_env_key': env_key,
            })
            _run_or(
                Path('/work/openlane/soc/t052fix4/insert_fix4_i3.py'),
                sta_req_path, cdir, 'sta',
                extra_env={env_key: spec['expected_pre_spec_sha256']},
            )
            overflow_by_corner[corner] = _parse_grt_overflow_all((cdir / 'sta.stdout.log').read_text(encoding='utf-8'), corner)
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
            overflow_by_corner[corner] = _parse_grt_overflow_all((cdir / 'sta.stdout.log').read_text(encoding='utf-8'), corner)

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
        Path('/work/openlane/soc/t052fix4/container_exec_i3.py'),
        equiv_req_path, equiv_dir, 'd36_equiv',
        extra_args=('--mode', 'd36_equiv_check'),
    )

    m.write(out / 'job_done.json', {
        'complete': True,
        'variant_id': opts['variant_id'],
        'final_views_dir': '40-soc-insertchannelwaypoints',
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
        'd36_equiv': m.read(equiv_dir / 'd36_equiv_check.json'),
    })


def _run_std_post_insert_chain(spec: dict):
    from openlane.flows.classic import Classic
    opts = dict(spec['fix4_options'])
    expected_odb = opts.get('expected_input_odb_sha256')
    if expected_odb == 'FROM_J3_STD_STEP43':
        j3_eq = m.read('/scratch_in/runs/J3-STD/d36_equiv_check/d36_equiv_check.json')
        expected_odb = j3_eq['odb_sha256']
    elif expected_odb == 'FROM_J4A_INSERTION':
        expected_odb = m.sha('/scratch_in/runs/J4A/40-soc-insertchannelwaypoints/soc_top.odb')
    input_odb_for_check = f"{spec['input_step43_dir']}/soc_top.odb" if opts.get('post_std_pass2') else spec['input_insertion_odb']
    pre_spec = enforce_prespec(
        opts, spec['expected_pre_spec_sha256'], odb_path=input_odb_for_check,
        pre_spec_path=Path('/scratch_in/i3_pre_spec.json'),
        pre_spec_sha_path=Path('/scratch_in/i3_pre_spec.sha256'),
        env_key='I3_PRE_SPEC_SHA256',
        expected_odb_sha=expected_odb,
    )
    if not opts.get('post_std_pass2'):
        m.require(m.sha(spec['input_insertion_odb']) == expected_odb, 'Input insertion ODB SHA mismatch')

    out = Path('/out')
    runtime_dir = out / 'runtime'
    ins_dir = out / '40-soc-insertchannelwaypoints'
    s41_dir = out / '41-odb-diodesonports'
    s42_dir = out / '42-openroad-repairantennas'
    s43_dir = out / '43-openroad-resizertimingpostgrt'
    s43b_dir = out / '43b-post-std-pass2'
    aud_40 = out / 'audits/post-insert'
    aud_42 = out / 'audits/openroad-repairantennas'
    aud_43 = out / 'audits/openroad-resizertimingpostgrt'
    sta_root = out / 'sta'
    clk_seg_dir = out / 'clock_segments_ss'
    equiv_dir = out / 'd36_equiv_check'
    for d in (runtime_dir, ins_dir, s41_dir, s42_dir, s43_dir, s43b_dir, aud_40, aud_42, aud_43, sta_root, clk_seg_dir, equiv_dir):
        if d.exists():
            shutil.rmtree(d)

    runtime_dir.mkdir(parents=True)
    shutil.copytree(spec['base_insertion_dir'], ins_dir)
    aud_40.mkdir(parents=True)
    shutil.copy2(spec['base_audit_worker'], aud_40 / 'worker.json')
    for d in (aud_42, aud_43, sta_root, clk_seg_dir, equiv_dir):
        d.mkdir(parents=True)

    # Resolve step config strictly from T042-d resolved.json with writable DESIGN_DIR and CTS_CLK_MAX_WIRE_LENGTH=600
    t042_res = m.read('/t042d/resolved.json')
    m.require(m.sha('/t042d/resolved.json') == pre_spec['t042d_resolved_json_sha256'], 'T042-d resolved.json SHA mismatch')
    step_cfg = dict(t042_res)
    step_cfg['DESIGN_DIR'] = str(runtime_dir)
    step_cfg['CTS_CLK_MAX_WIRE_LENGTH'] = 600
    step_cfg_path = out / 'step_config.json'
    m.write(step_cfg_path, step_cfg)

    # Verify gating for Odb.HeuristicDiodeInsertion matches T042-d
    heur_gate = Classic.gating_config_vars.get('Odb.HeuristicDiodeInsertion', [])
    heur_skipped = bool(heur_gate and all(not bool(step_cfg.get(v)) for v in heur_gate))
    m.require(heur_skipped, f'Expected Odb.HeuristicDiodeInsertion gated OFF, got {heur_gate} -> {[step_cfg.get(v) for v in heur_gate]}')

    ins_doc = m.read(ins_dir / 'insertion.json')
    views_40 = {k: str(ins_dir / Path(v).name) for k, v in ins_doc['views'].items()}
    state_40_path = out / 'state_40.json'
    m.write(state_40_path, {
        **views_40,
        'json_h': '/t042d/01-yosys-jsonheader/soc_top.h.json',
        'vh': '/t042d/24-odb-writeverilogheader/soc_top.vh',
        'metrics': {},
    })

    plan = m.read('/work/reports/m6-l2/soc-T052/plan.json')
    manifest = m.read('/work/reports/m6-l2/soc-T052/manifest-324.json')
    clock_roots = {r['net'] for r in manifest['nets'] if r['group'] == 'clock'}
    g40_data_plan = dict(plan['phases']['G40'])
    g40_data_plan['roots'] = [r for r in plan['phases']['G40']['roots'] if r not in clock_roots]

    executed_steps = []

    if opts.get('post_std_pass2'):
        # J4B-STD starts from frozen J3-STD step 43 views and runs 1 GRT-guided Pass-2 round
        shutil.copy2('/scratch_in/runs/J3-STD/audits/openroad-repairantennas/worker.json', aud_42 / 'worker.json')
        src43 = Path(spec['input_step43_dir'])
        src43_views = {k: str(src43 / f'soc_top{sfx}') for k, sfx in (('odb', '.odb'), ('def', '.def'), ('nl', '.nl.v'), ('pnl', '.pnl.v'), ('sdc', '.sdc'))}
        m.require(m.sha(src43_views['odb']) == expected_odb, 'J4B-STD step43 ODB SHA mismatch')
        shutil.copy2(ins_dir / 'insertion.json', ins_dir / 'insertion_pre_j4b.json')
        p2_req = s43b_dir / 'request.json'
        m.write(p2_req, {
            'mode': 'post_std_pass2',
            'phase': 'G40',
            'state': src43_views,
            'config': spec['config'],
            'output': str(s43b_dir),
            'fix4_options': opts,
            'expected_pre_spec_sha256': spec['expected_pre_spec_sha256'],
            'expected_input_odb_sha256': expected_odb,
            'base_insertion_path': str(ins_dir / 'insertion_pre_j4b.json'),
        })
        _run_or(
            Path('/work/openlane/soc/t052fix4/insert_fix4_i3.py'),
            p2_req, s43b_dir, 'post_std_pass2',
            extra_env={'I3_PRE_SPEC_SHA256': spec['expected_pre_spec_sha256']},
        )
        shutil.copy2(s43b_dir / 'insertion.json', ins_dir / 'insertion.json')
        ins_doc = m.read(ins_dir / 'insertion.json')
        final_views = ins_doc['views']
        final_views_dir = '43b-post-std-pass2'
        resizer_grt_overflow = None
        executed_steps.append({'step_id': 'SoC.PostStdPass2', 'out_dir': final_views_dir, 'status': 'executed'})
    else:
        state_41_path = _run_openlane_step('Odb.DiodesOnPorts', step_cfg_path, state_40_path, s41_dir)
        executed_steps.append({'step_id': 'Odb.DiodesOnPorts', 'out_dir': '41-odb-diodesonports', 'status': 'executed'})
        executed_steps.append({'step_id': 'Odb.HeuristicDiodeInsertion', 'out_dir': None, 'status': 'gated_skipped', 'gate': 'RUN_HEURISTIC_DIODE_INSERTION=false'})

        state_42_path = _run_openlane_step('OpenROAD.RepairAntennas', step_cfg_path, state_41_path, s42_dir)
        executed_steps.append({'step_id': 'OpenROAD.RepairAntennas', 'out_dir': '42-openroad-repairantennas', 'status': 'executed'})
        st42 = m.read(state_42_path)
        aud42_req = aud_42 / 'request.json'
        m.write(aud42_req, {
            'mode': 'audit', 'phase': 'G40', 'phase_plan': g40_data_plan, 'config': spec['config'],
            'state': {k: st42[k] for k in ('odb', 'def', 'nl', 'pnl', 'sdc')}, 'output': str(aud_42),
        })
        _run_or(Path('/work/openlane/soc/insert_t052.py'), aud42_req, aud_42, 'audit')

        state_43_path = _run_openlane_step('OpenROAD.ResizerTimingPostGRT', step_cfg_path, state_42_path, s43_dir)
        executed_steps.append({'step_id': 'OpenROAD.ResizerTimingPostGRT', 'out_dir': '43-openroad-resizertimingpostgrt', 'status': 'executed'})
        st43 = m.read(state_43_path)
        final_views = {k: st43[k] for k in ('odb', 'def', 'nl', 'pnl', 'sdc')}
        final_views_dir = '43-openroad-resizertimingpostgrt'
        rsz_logs = list(s43_dir.rglob('openroad-resizertimingpostgrt.log'))
        m.require(len(rsz_logs) == 1, f'Expected 1 resizertimingpostgrt.log, got {len(rsz_logs)}')
        resizer_grt_overflow = _parse_grt_overflow_all(rsz_logs[0].read_text(encoding='utf-8'), '43-openroad-resizertimingpostgrt')

    aud43_req = aud_43 / 'request.json'
    m.write(aud43_req, {
        'mode': 'audit', 'phase': 'G40', 'phase_plan': g40_data_plan, 'config': spec['config'],
        'state': final_views, 'output': str(aud_43),
    })
    _run_or(Path('/work/openlane/soc/insert_t052.py'), aud43_req, aud_43, 'audit')

    corners = spec.get('corners', ['nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95'])
    overflow_by_corner = {}
    for corner in corners:
        cdir = sta_root / corner
        cdir.mkdir(parents=True, exist_ok=True)
        sta_req_path = cdir / 'request.json'
        m.write(sta_req_path, {
            'mode': 'sta',
            'phase': 'G40',
            'phase_plan': g40_data_plan,
            'config': spec['config'],
            'state': final_views,
            'output': str(cdir),
            'corner': corner,
            'parasitics': 'GRT',
            'spef': None,
        })
        _run_or(Path('/work/openlane/soc/insert_t052.py'), sta_req_path, cdir, 'sta')
        overflow_by_corner[corner] = _parse_grt_overflow_all((cdir / 'sta.stdout.log').read_text(encoding='utf-8'), corner)
    executed_steps.append({'step_id': 'SoC.STAMidPNR3Corner', 'out_dir': 'sta', 'status': 'executed'})

    clone_spec = m.read(opts['clock_clone_spec_path'])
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
        'state': final_views,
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

    k1_names = [c['instance'] for c in clone_spec['cells']]
    g40_names = [b['instance'] for b in ins_doc['buffers']]
    equiv_req_path = equiv_dir / 'request.json'
    m.write(equiv_req_path, {
        'state': final_views,
        'config': spec['config'],
        'output': str(equiv_dir),
        'contract_instances': g40_names + k1_names,
        'original_masters': ins_doc['original_masters'],
        'auto_collect_post_std': True,
        'g40_buffers_count': len(g40_names),
        'k1_cells_count': len(k1_names),
    })
    _run_or(
        Path('/work/openlane/soc/t052fix4/container_exec_i3.py'),
        equiv_req_path, equiv_dir, 'd36_equiv',
        extra_args=('--mode', 'd36_equiv_check'),
    )

    all_overflows = list(overflow_by_corner.values())
    if resizer_grt_overflow is not None:
        all_overflows.append(resizer_grt_overflow)

    m.write(out / 'std_steps_manifest.json', {
        'variant_id': opts['variant_id'],
        'executed_steps': executed_steps,
        'final_views_dir': final_views_dir,
        'resizer_grt_overflow': resizer_grt_overflow,
        'sta_grt_overflow_by_corner': overflow_by_corner,
    })
    m.write(out / 'job_done.json', {
        'complete': True,
        'variant_id': opts['variant_id'],
        'final_views_dir': final_views_dir,
        'pre_spec_sha256': spec['expected_pre_spec_sha256'],
        'input_odb_sha256': m.sha(spec['input_insertion_odb']),
        'excluded_clock_roots': sorted(clock_roots),
        'g40_root_count': len(g40_data_plan['roots']),
        'variant_spec': opts,
        'buffers': len(ins_doc['buffers']),
        'swaps': len(ins_doc['swaps']),
        'evictions': len(ins_doc.get('evictions', ())),
        'pass2_converged': ins_doc.get('post_std_pass2_converged', ins_doc['pass2_converged']),
        'pass2_rounds': ins_doc.get('post_std_pass2_rounds', ins_doc['pass2_rounds']),
        'grt_guided_splits': len(ins_doc.get('grt_guided_splits', ())) + len(ins_doc.get('post_std_pass2_splits', ())),
        'halo_verification': ins_doc['halo_verification'],
        'l70_invariant': ins_doc['l70_invariant'],
        'resizer_grt_overflow': resizer_grt_overflow,
        'grt_overflow_by_corner': overflow_by_corner,
        'grt_overflow_max': max(all_overflows),
        'clock_seg_guide_matches_nom_ss': (m.sha(clk_seg_dir / 'fresh.guide') == m.sha(sta_root / 'nom_ss_100C_1v60/fresh.guide')),
        'd36_equiv': m.read(equiv_dir / 'd36_equiv_check.json'),
    })


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=['run', 'd36_equiv_check'], default='run')
    args, _ = p.parse_known_args()
    if args.mode == 'd36_equiv_check':
        _d36_equiv_check(Path(os.environ['T052_REQUEST']))
        return
    spec = json.loads(Path(os.environ['I3_JOB_SPEC']).read_text(encoding='utf-8'))
    mode = spec['mode']
    if mode == 'g40_i3_variant':
        _run_g40_i3_variant(spec)
    elif mode == 'std_post_insert_chain':
        _run_std_post_insert_chain(spec)
    else:
        raise ValueError(f'Unsupported container_exec_i3 mode: {mode!r}')


if __name__ == '__main__':
    main()
