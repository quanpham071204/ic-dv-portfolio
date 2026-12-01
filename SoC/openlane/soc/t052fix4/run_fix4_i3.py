#!/usr/bin/env python3
"""Host orchestrator for T052-fix4-I3: self-tests, I2 repro, pre-spec freeze, standard step chain, pin_access, and J4."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import re
import subprocess
import sys
import time

_THIS_DIR = str(Path(__file__).resolve().parent)
_SOC_DIR = str(Path(__file__).resolve().parents[1])
for p in (_SOC_DIR, _THIS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from evaluate_fix4_i3 import evaluate_i3_run  # noqa: E402
from insert_fix4_i3 import validate_bypass_sandbox_log  # noqa: E402
import measure_t052 as m  # noqa: E402

IMAGE = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
CORNERS_ALL = ['nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95']


def _run_container_under_flock(name: str, env_vars: dict[str, str], mounts: list[str], entrypoint_args: list[str], home: Path, log_dir: Path) -> float:
    cmd = [
        'docker', 'run', '--rm',
        '--network=none', '--pull=never', '--memory=8g', '--read-only',
        '--name', name,
        '--label', f't052.screen={name}',
        '--user', '1000:1000',
        '-e', 'HOME=/out',
        '-e', 'TMPDIR=/out',
        '-e', 'PYTHONDONTWRITEBYTECODE=1',
    ]
    for k, v in env_vars.items():
        cmd.extend(['-e', f'{k}={v}'])
    for mspec in mounts:
        cmd.extend(['-v', mspec])
    cmd.extend(['--workdir', '/out', '--entrypoint', entrypoint_args[0], IMAGE, *entrypoint_args[1:]])

    lock_path = home / '.openlane.lock'
    with lock_path.open('a+') as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        ps = subprocess.run(['docker', 'ps', '-q', '--filter', f'ancestor={IMAGE}'], capture_output=True, text=True, check=True)
        m.require(not ps.stdout.strip(), f'Another OpenLane container running while flock held: {ps.stdout}')
        t0 = time.monotonic()
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        dt = time.monotonic() - t0

    (log_dir / 'host_stdout.log').write_text(res.stdout or '', encoding='utf-8')
    (log_dir / 'host_stderr.log').write_text(res.stderr or '', encoding='utf-8')
    m.write(log_dir / 'host_timing.json', {'elapsed_s': round(dt, 2), 'returncode': res.returncode})
    if res.returncode != 0:
        raise RuntimeError(f'Container {name} failed rc={res.returncode}:\n{(res.stderr or res.stdout)[-1500:]}')
    return dt


def stage_self_test(home: Path, repo: Path, scratch: Path):
    w_res = subprocess.run(
        ['python3', '-B', str(repo / 'SoC/openlane/soc/t052fix4/insert_fix4_i3.py'), '--self-test'],
        capture_output=True, text=True, check=True,
    )
    e_res = subprocess.run(
        ['python3', '-B', str(repo / 'SoC/openlane/soc/t052fix4/evaluate_fix4_i3.py'), '--self-test'],
        capture_output=True, text=True, check=True,
    )
    b_res = validate_bypass_sandbox_log(scratch / 'bypass_sandbox_log.json')
    doc = {
        'worker_selftest': json.loads(w_res.stdout),
        'evaluator_selftest': json.loads(e_res.stdout),
        'bypass_log_validation': b_res,
    }
    m.write(scratch / 'i3_selftest.json', doc)
    print(json.dumps(doc, indent=2))


def stage_repro_i2(home: Path, repo: Path, scratch: Path, force: bool = False):
    pre_spec_path = scratch / 'i2_pre_spec.json'
    pre_spec_sha = (scratch / 'i2_pre_spec.sha256').read_text(encoding='utf-8').split()[0]
    m.require(m.sha(pre_spec_path) == pre_spec_sha, 'i2_pre_spec.json SHA mismatch')
    pre_spec = m.read(pre_spec_path)
    cfg = m.read(scratch / 'k1_base/b_c600_request.json')['config']

    evals = {}
    for vid in ('J2', 'J3'):
        tag = f'{vid}_repro'
        run_dir = scratch / 'runs' / tag
        run_dir.mkdir(parents=True, exist_ok=True)
        opts = pre_spec['variants'][vid]
        if not ((run_dir / 'job_done.json').is_file() and not force and m.read(run_dir / 'job_done.json').get('pre_spec_sha256') == pre_spec_sha):
            m.write(run_dir / 'i3_job_spec.json', {
                'mode': 'g40_i3_variant',
                'expected_pre_spec_sha256': pre_spec_sha,
                'pre_spec_path': '/scratch_in/i2_pre_spec.json',
                'pre_spec_sha_path': '/scratch_in/i2_pre_spec.sha256',
                'pre_spec_env_key': 'I2_PRE_SPEC_SHA256',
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
            _run_container_under_flock(
                f't052-fix4-i3-{tag}',
                {'I3_JOB_SPEC': '/out/i3_job_spec.json', 'I2_PRE_SPEC_SHA256': pre_spec_sha},
                [
                    f'{repo / "SoC"}:/work:ro',
                    f'{scratch}:/scratch_in:ro',
                    f'{home / "m6-pdk"}:/pdk:ro',
                    f'{run_dir}:/out:rw',
                ],
                ['python3', '-B', '/work/openlane/soc/t052fix4/container_exec_i3.py'],
                home, run_dir,
            )
        ev = evaluate_i3_run(
            run_dir, repo, scratch, home,
            pre_spec_path=pre_spec_path,
            pre_spec_sha_path=(scratch / 'i2_pre_spec.sha256'),
            variant_id=tag,
            out_json_path=(scratch / f'fix4_i3_eval_{tag}.json'),
        )
        evals[vid] = ev

    i2_scratch = home / 't052-fix4-I2-scratch'
    cmp_doc = {}
    for vid in ('J2', 'J3'):
        i2_ev = m.read(i2_scratch / f'fix4_i2_eval_{vid}.json')
        i3_ev = evals[vid]
        m.require(i3_ev['job_done']['buffers'] == i2_ev['job_done']['buffers'], f'{vid} buffer count mismatch')
        m.require(i3_ev['job_done']['swaps'] == i2_ev['job_done']['swaps'], f'{vid} swap count mismatch')
        m.require(i3_ev['job_done']['pass2_converged'] == i2_ev['job_done']['pass2_converged'], f'{vid} conv mismatch')
        metric_diffs = {}
        max_abs = 0.0
        for k_i3, k_i2 in (
            ('setup_min_ns', 'setup_min_ns'),
            ('hold_min_ns', 'hold_min_ns'),
            ('tt_setup_ns', 'tt_setup_ns'),
            ('tt_hold_ns', 'tt_hold_ns'),
            ('ff_hold_ns', 'ff_hold_ns'),
            ('ss_resetn_hold_ns', 'ss_resetn_hold_ns'),
            ('tt_rise_latency_ns', 'tt_rise_latency_ns'),
            ('nom_ss_leaf_latency_max_ns', 'nom_ss_leaf_latency_max_ns'),
            ('latency_delta_code_max_ns', 'latency_delta_max_ns'),
            ('skew_delta_max_ns', 'skew_delta_max_ns'),
        ):
            d = abs(i3_ev['g40_metrics'][k_i3] - i2_ev['g40_metrics'][k_i2])
            metric_diffs[k_i3] = d
            max_abs = max(max_abs, d)
            m.require(d <= 1e-6, f'{vid} {k_i3} drifted by {d} > 1e-6')
        d_clk = abs(i3_ev['clock_analysis']['outside_4roots_max_abs_delta_vs_k1_ns'] - i2_ev['clock_analysis']['outside_4roots_max_abs_delta_vs_k1_ns'])
        metric_diffs['outside_4roots_max_abs_delta_vs_k1_ns'] = d_clk
        max_abs = max(max_abs, d_clk)
        m.require(d_clk <= 1e-6, f'{vid} clock_delta drifted by {d_clk} > 1e-6')
        cmp_doc[vid] = {
            'buffers_i2': i2_ev['job_done']['buffers'],
            'buffers_i3': i3_ev['job_done']['buffers'],
            'pass2_converged_i2': i2_ev['job_done']['pass2_converged'],
            'pass2_converged_i3': i3_ev['job_done']['pass2_converged'],
            'max_abs_timing_diff_ns': max_abs,
            'metric_diffs_ns': metric_diffs,
            'latency_delta_code_ns': i3_ev['g40_metrics']['latency_delta_code_max_ns'],
            'latency_delta_gates918_ns': i3_ev['g40_metrics']['latency_delta_gates918_max_ns'],
        }
    m.write(scratch / 'repro_vs_i2_comparison.json', cmp_doc)
    print(json.dumps(cmp_doc, indent=2))


def stage_freeze_prespec(home: Path, repo: Path, scratch: Path):
    ps_path = scratch / 'i3_pre_spec.json'
    ps_sha_path = scratch / 'i3_pre_spec.sha256'
    m.require(not ps_path.exists() and not ps_sha_path.exists(), 'i3_pre_spec already frozen; refuse overwrite!')

    j2_odb = scratch / 'runs/J2_repro/40-soc-insertchannelwaypoints/soc_top.odb'
    j3_odb = scratch / 'runs/J3_repro/40-soc-insertchannelwaypoints/soc_top.odb'
    t042_resolved = home / 'soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/resolved.json'
    i2_ps = m.read(scratch / 'i2_pre_spec.json')

    doc = {
        'schema': 'T052-fix4-I3-pre-spec-v1',
        'frozen_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'purpose': 'T052-fix4-I3 standard OpenLane 2.3.10 post-GRT step evaluation of J2-STD, J3-STD, and conditional J4 fallbacks',
        'worktree': str(repo),
        'branch': 't052-fix4-I3/20261129',
        'base_commit': '9313bfc',
        'k1_base': i2_ps['k1_base'],
        'h_scripts_sha256': i2_ps['h_scripts_sha256'],
        't042d_resolved_json_sha256': m.sha(t042_resolved),
        'std_step_chain': [
            'Odb.DiodesOnPorts',
            'OpenROAD.RepairAntennas',
            'OpenROAD.ResizerTimingPostGRT',
            'SoC.STAMidPNR3Corner',
        ],
        'gated_skipped_steps': {
            'Odb.HeuristicDiodeInsertion': {'config_var': 'RUN_HEURISTIC_DIODE_INSERTION', 'value': False},
        },
        'variants': {
            'J2-STD': {
                'variant_id': 'J2-STD',
                'base_variant': 'J2_repro',
                'expected_input_odb_sha256': m.sha(j2_odb),
                'exclude_clock_roots': True,
                'excluded_clock_roots': i2_ps['variants']['J2']['excluded_clock_roots'],
                'g40_data_root_count': 320,
                'macro_mode': 'gcell_free',
                'macro_halo_um': 18.5,
                'other_groups_halo_um': 20.0,
                'allow_dpl_evict': False,
                'fix_22312': 'noswap_noop',
                'data_long_mode': 'grt_guided_iterative',
                'data_long_target_um': 560.0,
                'max_pass2_rounds': 3,
                'max_buffers_per_segment_per_round': 1,
                'split_dl_slew_violators': True,
                'dl_slew_threshold_ns': 0.6,
                'load_span_split_um': 250.0,
                'preserve_clock_routes_mode': 'none',
                'clock_clone_spec_path': '/scratch_in/k1_base/clock_clone_spec.json',
                'post_std_pass2': False,
            },
            'J3-STD': {
                'variant_id': 'J3-STD',
                'base_variant': 'J3_repro',
                'expected_input_odb_sha256': m.sha(j3_odb),
                'exclude_clock_roots': True,
                'excluded_clock_roots': i2_ps['variants']['J3']['excluded_clock_roots'],
                'g40_data_root_count': 320,
                'macro_mode': 'gcell_free',
                'macro_halo_um': 18.5,
                'other_groups_halo_um': 20.0,
                'allow_dpl_evict': False,
                'fix_22312': 'noswap_noop',
                'data_long_mode': 'grt_guided_iterative',
                'data_long_target_um': 600.0,
                'max_pass2_rounds': 3,
                'max_buffers_per_segment_per_round': 1,
                'split_dl_slew_violators': True,
                'dl_slew_threshold_ns': 0.6,
                'load_span_split_um': 250.0,
                'preserve_clock_routes_mode': 'openroad_incremental_grt',
                'clock_clone_spec_path': '/scratch_in/k1_base/clock_clone_spec.json',
                'post_std_pass2': False,
            },
            'J4A': {
                'variant_id': 'J4A',
                'exclude_clock_roots': True,
                'excluded_clock_roots': i2_ps['variants']['J3']['excluded_clock_roots'],
                'g40_data_root_count': 320,
                'macro_mode': 'gcell_free',
                'macro_halo_um': 18.5,
                'other_groups_halo_um': 20.0,
                'allow_dpl_evict': False,
                'fix_22312': 'noswap_noop',
                'data_long_mode': 'grt_guided_iterative',
                'data_long_target_um': 560.0,
                'max_pass2_rounds': 4,
                'max_buffers_per_segment_per_round': 1,
                'split_dl_slew_violators': True,
                'dl_slew_threshold_ns': 0.6,
                'load_span_split_um': 250.0,
                'preserve_clock_routes_mode': 'openroad_incremental_grt',
                'clock_clone_spec_path': '/scratch_in/k1_base/clock_clone_spec.json',
            },
            'J4A-STD': {
                'variant_id': 'J4A-STD',
                'base_variant': 'J4A',
                'expected_input_odb_sha256': 'FROM_J4A_INSERTION',
                'exclude_clock_roots': True,
                'excluded_clock_roots': i2_ps['variants']['J3']['excluded_clock_roots'],
                'g40_data_root_count': 320,
                'macro_mode': 'gcell_free',
                'macro_halo_um': 18.5,
                'other_groups_halo_um': 20.0,
                'allow_dpl_evict': False,
                'fix_22312': 'noswap_noop',
                'data_long_mode': 'grt_guided_iterative',
                'data_long_target_um': 560.0,
                'max_pass2_rounds': 4,
                'max_buffers_per_segment_per_round': 1,
                'split_dl_slew_violators': True,
                'dl_slew_threshold_ns': 0.6,
                'load_span_split_um': 250.0,
                'preserve_clock_routes_mode': 'openroad_incremental_grt',
                'clock_clone_spec_path': '/scratch_in/k1_base/clock_clone_spec.json',
                'post_std_pass2': False,
            },
            'J4B-STD': {
                'variant_id': 'J4B-STD',
                'base_variant': 'J3-STD',
                'expected_input_odb_sha256': 'FROM_J3_STD_STEP43',
                'exclude_clock_roots': True,
                'excluded_clock_roots': i2_ps['variants']['J3']['excluded_clock_roots'],
                'g40_data_root_count': 320,
                'macro_mode': 'gcell_free',
                'macro_halo_um': 18.5,
                'other_groups_halo_um': 20.0,
                'allow_dpl_evict': False,
                'fix_22312': 'noswap_noop',
                'data_long_mode': 'grt_guided_iterative',
                'data_long_target_um': 560.0,
                'max_pass2_rounds': 1,
                'max_buffers_per_segment_per_round': 1,
                'split_dl_slew_violators': True,
                'dl_slew_threshold_ns': 0.6,
                'load_span_split_um': 250.0,
                'preserve_clock_routes_mode': 'none',
                'clock_clone_spec_path': '/scratch_in/k1_base/clock_clone_spec.json',
                'post_std_pass2': True,
            },
        },
        'pass_rule': i2_ps['pass_rule'],
    }
    m.write(ps_path, doc)
    h = m.sha(ps_path)
    ps_sha_path.write_text(f'{h}  i3_pre_spec.json\n', encoding='utf-8')
    print(json.dumps({'i3_pre_spec_sha256': h, 'frozen_utc': doc['frozen_utc']}, indent=2))


def stage_std(home: Path, repo: Path, scratch: Path, variants: list[str], force: bool = False):
    pre_spec_path = scratch / 'i3_pre_spec.json'
    pre_spec_sha = (scratch / 'i3_pre_spec.sha256').read_text(encoding='utf-8').split()[0]
    m.require(m.sha(pre_spec_path) == pre_spec_sha, 'i3_pre_spec.json SHA mismatch')
    pre_spec = m.read(pre_spec_path)
    cfg = m.read(scratch / 'k1_base/b_c600_request.json')['config']
    t042d_dir = home / 'soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d'

    results = {}
    for vid in variants:
        opts = dict(pre_spec['variants'][vid])
        base_v = opts['base_variant']
        base_ins_dir = f'/scratch_in/runs/{base_v}/40-soc-insertchannelwaypoints'
        base_aud = f'/scratch_in/runs/{base_v}/audits/openroad-resizertimingpostgrt/worker.json'
        if vid == 'J4B-STD':
            base_ins_dir = '/scratch_in/runs/J3_repro/40-soc-insertchannelwaypoints'
            base_aud = '/scratch_in/runs/J3-STD/audits/post-insert/worker.json'

        run_dir = scratch / 'runs' / vid
        run_dir.mkdir(parents=True, exist_ok=True)
        if not ((run_dir / 'job_done.json').is_file() and not force and m.read(run_dir / 'job_done.json').get('pre_spec_sha256') == pre_spec_sha):
            spec_doc = {
                'mode': 'std_post_insert_chain',
                'expected_pre_spec_sha256': pre_spec_sha,
                'base_insertion_dir': base_ins_dir,
                'base_audit_worker': base_aud,
                'input_insertion_odb': f'{base_ins_dir}/soc_top.odb',
                'input_step43_dir': '/scratch_in/runs/J3-STD/43-openroad-resizertimingpostgrt' if vid == 'J4B-STD' else None,
                'config': cfg,
                'fix4_options': opts,
                'corners': CORNERS_ALL,
            }
            m.write(run_dir / 'i3_job_spec.json', spec_doc)
            _run_container_under_flock(
                f't052-fix4-i3-{vid}',
                {'I3_JOB_SPEC': '/out/i3_job_spec.json', 'I3_PRE_SPEC_SHA256': pre_spec_sha},
                [
                    f'{repo / "SoC"}:/work:ro',
                    f'{scratch}:/scratch_in:ro',
                    f'{home / "m6-pdk"}:/pdk:ro',
                    f'{t042d_dir}:/t042d:ro',
                    f'{run_dir}:/out:rw',
                ],
                ['python3', '-B', '/work/openlane/soc/t052fix4/container_exec_i3.py'],
                home, run_dir,
            )

        ev = evaluate_i3_run(
            run_dir, repo, scratch, home,
            pre_spec_path=pre_spec_path,
            pre_spec_sha_path=(scratch / 'i3_pre_spec.sha256'),
            variant_id=vid,
            out_json_path=(scratch / f'fix4_i3_eval_{vid}.json'),
        )
        results[vid] = {
            'verdict': ev['verdict'],
            'residual': f"{ev['g40_metrics']['zero_margin_residual_upper_slew']}S/{ev['g40_metrics']['zero_margin_residual_upper_cap']}C",
            'outside_4roots_raw_ns': ev['clock_analysis']['outside_4roots_max_abs_delta_vs_k1_raw_ns'],
            'latency_code_ns': ev['g40_metrics']['latency_delta_code_max_ns'],
            'latency_gates918_ns': ev['g40_metrics']['latency_delta_gates918_max_ns'],
            'skew_ns': ev['g40_metrics']['skew_delta_max_ns'],
            'setup_min_ns': ev['g40_metrics']['setup_min_ns'],
            'hold_min_ns': ev['g40_metrics']['hold_min_ns'],
            'grt_new_v': ev['g40_metrics']['grt_new_v'],
            'l70_std_delta': ev['l70_invariant']['std_steps_delta_summary'],
        }
    print(json.dumps(results, indent=2))


def stage_pin_access(home: Path, repo: Path, scratch: Path, targets: list[str]):
    summary = {}
    for tgt in targets:
        rdir = scratch / 'runs' / tgt
        jd = m.read(rdir / 'job_done.json')
        fdir = jd.get('final_views_dir', '40-soc-insertchannelwaypoints')
        pa_dir = rdir / 'pin_access_check'
        pa_dir.mkdir(parents=True, exist_ok=True)
        if not ((pa_dir / 'pin_access_report.json').is_file() and (pa_dir / 'host_stdout.log').is_file()):
            req_path = pa_dir / 'request.json'
            m.write(req_path, {
                'mode': 'pin_access_check',
                'label': tgt,
                'odb_path': f'/run_ro/{fdir}/soc_top.odb',
                'insertion_path': '/run_ro/40-soc-insertchannelwaypoints/insertion.json',
                'output': '/out',
            })
            _run_container_under_flock(
                f't052-fix4-i3-pa-{tgt}',
                {'T052_REQUEST': '/out/request.json'},
                [
                    f'{repo / "SoC"}:/work:ro',
                    f'{rdir}:/run_ro:ro',
                    f'{pa_dir}:/out:rw',
                ],
                ['openroad', '-exit', '-no_splash', '-python', '/work/openlane/soc/t052fix4/insert_fix4_i3.py'],
                home, pa_dir,
            )
        rep = m.read(pa_dir / 'pin_access_report.json')
        stdout_txt = (pa_dir / 'host_stdout.log').read_text(encoding='utf-8')
        drt_stats = {}
        for k in ('scanned instances', 'stdCellGenAp', 'stdCellValidPlanarAp', 'stdCellValidViaAp', 'stdCellPinNoAp', 'stdCellPinCnt', 'macroGenAp', 'macroValidPlanarAp', 'macroNoAp'):
            mt = re.search(rf'^#{re.escape(k)}\s*=\s*(\d+)', stdout_txt, re.M)
            if mt:
                drt_stats[k] = int(mt[1])
        summary[tgt] = {
            'odb_sha256': rep['odb_sha256'],
            'macro_output_buffers_count': rep['macro_output_buffers_count'],
            'zero_access_signal_pins_count': rep['zero_access_signal_pins_count'],
            'zero_access_signal_pins': rep['zero_access_signal_pins'],
            'drt_stats': drt_stats,
            'group_summary': rep['group_summary'],
        }
    m.write(scratch / 'pin_access_summary.json', summary)
    print(json.dumps(summary, indent=2))


def stage_j4(home: Path, repo: Path, scratch: Path, force: bool = False):
    pre_spec_path = scratch / 'i3_pre_spec.json'
    pre_spec_sha = (scratch / 'i3_pre_spec.sha256').read_text(encoding='utf-8').split()[0]
    m.require(m.sha(pre_spec_path) == pre_spec_sha, 'i3_pre_spec.json SHA mismatch')
    pre_spec = m.read(pre_spec_path)
    cfg = m.read(scratch / 'k1_base/b_c600_request.json')['config']

    j4a_dir = scratch / 'runs/J4A'
    j4a_dir.mkdir(parents=True, exist_ok=True)
    if not ((j4a_dir / 'job_done.json').is_file() and not force and m.read(j4a_dir / 'job_done.json').get('pre_spec_sha256') == pre_spec_sha):
        m.write(j4a_dir / 'i3_job_spec.json', {
            'mode': 'g40_i3_variant',
            'expected_pre_spec_sha256': pre_spec_sha,
            'pre_spec_path': '/scratch_in/i3_pre_spec.json',
            'pre_spec_sha_path': '/scratch_in/i3_pre_spec.sha256',
            'pre_spec_env_key': 'I3_PRE_SPEC_SHA256',
            'state': {
                'odb': '/scratch_in/k1_base/soc_top.odb',
                'def': '/scratch_in/k1_base/soc_top.def',
                'nl': '/scratch_in/k1_base/soc_top.nl.v',
                'pnl': '/scratch_in/k1_base/soc_top.pnl.v',
                'sdc': '/scratch_in/k1_base/soc_top.sdc',
                'metrics': {},
            },
            'config': cfg,
            'fix4_options': pre_spec['variants']['J4A'],
            'corners': CORNERS_ALL,
        })
        _run_container_under_flock(
            't052-fix4-i3-J4A',
            {'I3_JOB_SPEC': '/out/i3_job_spec.json', 'I3_PRE_SPEC_SHA256': pre_spec_sha},
            [
                f'{repo / "SoC"}:/work:ro',
                f'{scratch}:/scratch_in:ro',
                f'{home / "m6-pdk"}:/pdk:ro',
                f'{j4a_dir}:/out:rw',
            ],
            ['python3', '-B', '/work/openlane/soc/t052fix4/container_exec_i3.py'],
            home, j4a_dir,
        )

    ev_j4a = evaluate_i3_run(
        j4a_dir, repo, scratch, home,
        pre_spec_path=pre_spec_path,
        pre_spec_sha_path=(scratch / 'i3_pre_spec.sha256'),
        variant_id='J4A',
        out_json_path=(scratch / 'fix4_i3_eval_J4A.json'),
    )
    print(json.dumps({
        'J4A': {
            'verdict': ev_j4a['verdict'],
            'buffers': ev_j4a['job_done']['buffers'],
            'conv': ev_j4a['job_done']['pass2_converged'],
            'residual': f"{ev_j4a['g40_metrics']['zero_margin_residual_upper_slew']}S/{ev_j4a['g40_metrics']['zero_margin_residual_upper_cap']}C",
            'outside_4roots_raw_ns': ev_j4a['clock_analysis']['outside_4roots_max_abs_delta_vs_k1_raw_ns'],
        }
    }, indent=2))
    stage_std(home, repo, scratch, ['J4A-STD', 'J4B-STD'], force=force)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--home', type=Path, default=Path('/home/quanpham071204'))
    p.add_argument('--repo', type=Path, default=Path('/home/quanpham071204/soc-teleport-agy-t052-fix4-I3'))
    p.add_argument('--scratch', type=Path, default=Path('/home/quanpham071204/t052-fix4-I3-scratch'))
    p.add_argument('--stage', choices=['self-test', 'repro-i2', 'freeze-prespec', 'std', 'pin-access', 'j4'], required=True)
    p.add_argument('--variants', nargs='+', default=['J2-STD', 'J3-STD'])
    p.add_argument('--targets', nargs='+', default=['J3_repro', 'J2-STD', 'J3-STD'])
    p.add_argument('--force', action='store_true')
    args = p.parse_args()

    home, repo, scratch = args.home.resolve(), args.repo.resolve(), args.scratch.resolve()
    if args.stage == 'self-test':
        stage_self_test(home, repo, scratch)
    elif args.stage == 'repro-i2':
        stage_repro_i2(home, repo, scratch, force=args.force)
    elif args.stage == 'freeze-prespec':
        stage_freeze_prespec(home, repo, scratch)
    elif args.stage == 'std':
        stage_std(home, repo, scratch, args.variants, force=args.force)
    elif args.stage == 'pin-access':
        stage_pin_access(home, repo, scratch, args.targets)
    elif args.stage == 'j4':
        stage_j4(home, repo, scratch, force=args.force)


if __name__ == '__main__':
    main()
