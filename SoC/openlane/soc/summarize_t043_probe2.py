"""Validate failed D4 evidence without running or promoting any design flow."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from analyze_t042 import tables

ROOT = Path(__file__).resolve().parents[3]
SOC = ROOT / 'SoC'
OUT = SOC / 'reports/m6-l2/soc-T043/probe2'
RUN = SOC / 'openlane/soc/runs/soc-T043-probe2'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    invocation = json.loads((OUT / 'invocation.json').read_text())
    commit = invocation['git_head']
    assert subprocess.check_output(['git', 'show', commit + ':SoC/reports/m6-l2/soc-T043/probe2-preflight/prediction.json'],
                                   cwd=ROOT) == (OUT.parent / 'probe2-preflight/prediction.json').read_bytes()
    committed = datetime.fromisoformat(subprocess.check_output(
        ['git', 'show', '-s', '--format=%cI', commit], cwd=ROOT, text=True).strip())
    started, finished = [datetime.fromisoformat((OUT / (s + '.txt')).read_text().strip())
                         for s in ('started', 'finished')]
    assert committed < started < finished
    sources = json.loads((OUT / 'source-sha256.json').read_text())
    assert all(sha(ROOT / p) == h for p, h in sources.items()), 'A run source changed'
    audit = json.loads((OUT / 'snapshot-audit.json').read_text())
    assert audit['analysis_source_sha256'] == sha(SOC / 'openlane/soc/audit_t043_probe2.py')
    state = json.loads((RUN / '02-soc-t043baselinesta/state_out.json').read_text())['metrics']
    parent_stage = SOC / 'openlane/soc/runs/soc-25mhz-T042-d/53-openroad-stapostpnr'
    parent = json.loads((parent_stage / 'state_out.json').read_text())['metrics']
    keys = [k for k in state if '__corner:' in k and any(x in k for x in (
        'max_slew_violation__count', 'max_cap_violation__count', 'setup__ws__',
        'hold__ws__', 'setup_vio__count', 'hold_vio__count'))]
    assert len(keys) == 54 and all(state[k] == parent[k] for k in keys)
    corners = json.loads((RUN / 'resolved.json').read_text())['STA_CORNERS']
    assert len(corners) == len(set(corners)) == 9
    for corner in corners:
        assert tables(RUN / '02-soc-t043baselinesta' / corner / 'checks.rpt') == tables(parent_stage / corner / 'checks.rpt')
    log = (OUT / 'repair-complete-and-drt-failure.log').read_text()
    assert log.count('T043 REPAIR_BEGIN SOURCE placement ROUNDS 1') == 1
    assert log.count('T043 REPAIR_END') == 1
    assert '[ERROR DRT-0218] Guide is not connected to design.' in log
    assert not (RUN / '03-soc-t043repairelectrical/state_out.json').exists()
    assert not any('openroad-stapostpnr' in p.name for p in RUN.iterdir())
    assert int((OUT / 'exit.txt').read_text()) == 2
    collection = json.loads((OUT / 'collection.json').read_text())
    assert collection['collector_exit'] == 1 and collection['new_kernel_oom'] is False
    for label, expected in (('repair', (408, 206)), ('placement', (426, 221))):
        actual = audit['after_' + label]
        assert (actual['original_signal_nets_changed'], actual['outside_target_nets_changed']) == expected
    result = {
        'result': 'KHONG_DAT', 'technical_chain_valid': False, 'full_gate_pass': False,
        'stop_reasons': ['DRT-0218: Guide is not connected to design',
                         'Protected net master/placement signatures changed outside target scope'],
        'prediction_commit': commit, 'commit_time': committed.isoformat(),
        'started': started.isoformat(), 'finished': finished.isoformat(),
        'commit_before_started_seconds': (started - committed).total_seconds(),
        'duration_seconds': (finished - started).total_seconds(),
        'original_flow_exit': 2, 'collector_exit': 1,
        'before_STA_54_metrics_exactly_equal_d': True,
        'before_STA_all_nine_pin_limit_actual_tables_equal_d': True,
        'run_sources_unchanged': True,
        'placement_check_reached_and_passed': True,
        'repair_design_calls_started': 1, 'repair_design_calls_completed': 1,
        'explicit_DRT_calls_started': 1, 'explicit_DRT_calls_completed': 0,
        'antenna_blocks_started': 0, 'explicit_global_route_calls': 0,
        'internal_global_route_log_evidence': any('[INFO GRT-' in s or '[ERROR GRT-' in s for s in log.splitlines()),
        'scope_after_repair': {k: audit['after_repair'][k] for k in (
            'original_target_nets_changed', 'outside_target_nets_changed', 'clock_nets_changed')},
        'scope_after_placement': {k: audit['after_placement'][k] for k in (
            'original_target_nets_changed', 'outside_target_nets_changed', 'clock_nets_changed')},
        'new_kernel_oom': False, 'kernel_method': collection['kernel_continuity_method'],
        'final_RC_STA_antenna_routing_signoff': 'CHUA_KIEM: DRT failed before completion',
        'selected_tag': 'soc-25mhz-T042-d', 'full_starts': 0, 'probe_starts': 2,
    }
    (OUT / 'decision.json').write_text(json.dumps(result, indent=2) + '\n')
    comparison = {
        'final_predictions': 'UNVERIFIED: no completed reroute/antenna/RCX/STA result',
        'technical_gate': 'FAIL', 'protected_scope_zero': 'FAIL',
        'intermediate_repair_snapshot_only': {
            'target_changed': {'point_prediction': 50, 'expected_range': [1, 150], 'observed': 202, 'point_equal': False, 'within_expected_range': False},
            'buffers_delta': {'point_prediction': 100, 'expected_range': [0, 400], 'gate_range': [0, 800], 'observed': 46, 'new_instances': 44, 'point_equal': False, 'within_expected_range': True},
            'diodes_total': 2499, 'buffers_total': 9350,
            'clock_changed': 0, 'outside_changed': 206,
        },
        'warning': 'Intermediate observations cannot establish final timing or electrical benefit. RSZ resized 208 counts operations; persisted distinct changed masters=193.',
    }
    (OUT / 'prediction-comparison.json').write_text(json.dumps(comparison, indent=2) + '\n')
    used = OUT / 'analysis-source-used'
    used.mkdir(exist_ok=True)
    for name in ('audit_t043_probe2.py', 'summarize_t043_probe2.py', 'collect_t043.py'):
        shutil.copyfile(SOC / 'openlane/soc' / name, used / name)
    files = list(used.iterdir()) + [OUT / 'snapshot-audit.json', OUT / 'snapshot-audit.execution.txt',
                                   OUT / 'repair-complete-and-drt-failure.log']
    (OUT / 'additional-manifest.json').write_text(json.dumps({str(p.relative_to(ROOT)):
        {'sha256': sha(p), 'bytes': p.stat().st_size} for p in files}, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
