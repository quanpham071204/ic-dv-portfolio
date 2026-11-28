#!/usr/bin/env python3
"""Read completed T047 evidence and evaluate the registered gates."""
import datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path('/home/quanpham071204/soc-teleport')
REP = ROOT / 'SoC/reports/m6-l2/soc-T047'
PRED = '4a70bb9721fb1f2780c1f84eb00e200537ba6e1b'


def load(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_log(path):
    return path.read_text() if path.is_file() else gzip.decompress(path.with_name(path.name + '.gz').read_bytes()).decode()


def date(text):
    return datetime.datetime.fromisoformat(text.strip().replace('Z', '+00:00'))


def verdict(condition):
    return 'CHƯA KIỂM' if condition is None else 'PASS' if condition else 'FAIL'


def main():
    baseline = load(REP / 'recalibration-b06-d23.json')['unchanged_from_measure_t047']
    result = {'prediction_commit': PRED, 'layouts': {}}
    predicted = subprocess.check_output(['git', '-C', str(ROOT), 'show', PRED + ':SoC/reports/m6-l2/soc-T047/prediction.md'])
    assert (REP / 'prediction.md').read_bytes().startswith(predicted), 'registered predictions modified'
    prediction_time = subprocess.check_output(['git', '-C', str(ROOT), 'show', '-s', '--format=%cI', PRED], text=True).strip()
    result['prediction_committer_time'] = prediction_time
    for name in ['s1', 's2']:
        folder = REP / name
        run = ROOT / 'SoC/openlane/soc/runs' / ('soc-T047-' + name)
        invocation = load(folder / 'invocation.json')
        inspection = load(folder / 'container-inspect-end.json')[0]
        state = inspection['State']
        started = date((folder / 'started.txt').read_text())
        finished = date((folder / 'finished.txt').read_text())
        argv = invocation['docker_argv']
        assert invocation['prediction_commit'] == PRED and date(prediction_time) < started
        assert '--network=none' in argv and '--pull=never' in argv and '--memory=8g' in argv
        assert argv[argv.index('--to') + 1] == 'OpenROAD.RepairDesignPostGRT'
        assert argv[argv.index('--run-tag') + 1] == 'soc-T047-' + name
        assert argv[argv.index('--label') + 1] == 't047.screen=soc-T047-' + name
        assert str(ROOT / 'SoC') + ':/work:ro' in argv
        assert '/home/quanpham071204/m6-pdk:/pdk:ro' in argv
        assert str(ROOT / 'SoC/openlane/soc/runs') + ':/work/openlane/soc/runs:rw' in argv
        assert inspection['HostConfig']['Memory'] == 8 * 1024**3
        assert inspection['HostConfig']['NetworkMode'] == 'none'
        assert inspection['Config']['User'] == argv[argv.index('--user') + 1]
        mounts = {entry['Destination']: entry for entry in inspection['Mounts']}
        assert mounts['/work']['RW'] is False and mounts['/pdk']['RW'] is False
        assert mounts['/work/openlane/soc/runs']['RW'] is True
        assert invocation['worker_pid'] == invocation['worker_sid'], 'worker is not its detached session leader'
        assert 'PYTHONDONTWRITEBYTECODE=1' in inspection['Config']['Env']
        assert inspection['Image'] == load(folder / 'image-inspect.json')[0]['Id']
        assert invocation['config_sha256'] == sha(ROOT / ('SoC/openlane/soc/config-T047-' + name + '.json'))
        assert invocation['runner_sha256'] == sha(ROOT / 'SoC/openlane/soc/run_t047_screen.sh')
        assert invocation['flow_sha256'] == sha(ROOT / 'SoC/openlane/soc/flow_t040.py')
        assert load(folder / 'preflight.json')['tag_absent']
        assert load(folder / 'postflight.json')['baseline_hashes_unchanged']
        events = [json.loads(line) for line in (folder / 'docker-events.jsonl').read_text().splitlines() if line]
        actions = [event.get('Action', event.get('status')) for event in events]
        assert actions.count('create') == actions.count('start') == actions.count('die') == 1, actions
        assert not state['Running'] and not state['OOMKilled']
        assert int((folder / 'exit.txt').read_text()) == state['ExitCode'] == 0
        stages = sorted(int(path.parent.name[:2]) for path in run.glob('*/state_out.json') if path.parent.name[:2].isdigit())
        assert max(stages) == 36
        kernel_before = read_log(folder / 'dmesg-before.txt')
        kernel_after = read_log(folder / 'dmesg-after.txt')
        kernel_ok = all(load(folder / (n + '.status.json'))['exit'] == 0 for n in ['dmesg-before.txt', 'dmesg-after.txt'])
        prefix = kernel_after.startswith(kernel_before)
        # WSL's ISO wall-clock conversion shifts old timestamps between reads.
        # Preserve the raw result and compare the exact message sequence separately.
        strip_time = lambda text: re.sub(r'^\d{4}-\d{2}-\d{2}T\S+\s+', '', text, flags=re.M)
        before_messages, after_messages = strip_time(kernel_before), strip_time(kernel_after)
        message_prefix = after_messages.startswith(before_messages)
        new_kernel = after_messages[len(before_messages):] if message_prefix else None
        oom_lines = None if new_kernel is None else [line for line in new_kernel.splitlines() if re.search(r'out of memory|oom-kill|killed process', line, re.I)]
        measured = load(folder / 'measure.json')
        a, m = measured['auxiliary'], measured['stage23']['appendix_a']
        other = measured['stage23']['other']
        power = a['power']
        equivalent = a['netlist_equivalence']['normalized_equal']
        hpwl_ratio = other['chip_hpwl_um'] / baseline['chip_hpwl_um']
        clock_ratio = other['clock']['mst_um'] / baseline['clock']['mst_um']
        macro = a['macro_connectivity']
        grt = a['grt']
        gates = {
            'G1': verdict(m['mapped'] == 250 and equivalent),
            'G2': verdict(None if m['N600'] is None else m['N600'] <= 50),
            'G3': verdict(None if m['detour'] is None else m['detour'] <= 25),
            'G4': verdict(None if m['L_um']['p95'] is None else m['L_um']['p95'] <= 550),
            'G5': verdict(not power['pdn_errors'] and power['checker25_complete'] and power['warning_count'] <= power['baseline_warning_count'] and power['all_16_connected'] and power['metrics'].get('design__power_grid_violation__count') == 0),
            'G6': verdict(macro['count'] == 16 and macro['names_masters_same'] and macro['placement_matches_resolved'] and not macro['signal_net_differences']),
            'G7': verdict(hpwl_ratio <= 1 and clock_ratio <= 1),
            'G8': verdict(grt['state_out_exists'] and not grt['errors'] and grt['final_overflow_H_V_total'] == [0, 0, 0]),
            'G9': verdict(a['obstruction_stage23']['count'] == 0) if name == 's1' else 'KHÔNG ÁP DỤNG',
        }
        # Section 6: any measured failing gate rejects the layout. Missing values stay missing.
        conclusion = 'CANNOT-VERIFY' if m['mapped'] < 250 else 'FAIL' if 'FAIL' in gates.values() else 'CANNOT-VERIFY' if 'CHƯA KIỂM' in gates.values() else 'PASS'
        result['layouts'][name] = {'started': started.isoformat(), 'finished': finished.isoformat(), 'minutes': (finished - started).total_seconds() / 60,
            'valid_completed_run': True, 'events_by_action': {s: actions.count(s) for s in sorted(set(actions))},
            'dmesg_readable': kernel_ok, 'kernel_prefix_stable': prefix, 'new_kernel_oom_lines': oom_lines,
            'kernel_message_prefix_stable': message_prefix, 'kernel_messages_identical': before_messages == after_messages,
            'gates': gates, 'conclusion': conclusion, 'hpwl_ratio': hpwl_ratio, 'clock_ratio': clock_ratio,
            'source_sha256': {str(p.relative_to(ROOT)): sha(p) for p in [folder / 'measure.json', folder / 'recal-stage23.json', folder / 'recal-stage36.json', folder / 'invocation.json', folder / 'container-inspect-end.json', folder / 'docker-events.jsonl']}}
    assert date(result['layouts']['s1']['finished']) < date(result['layouts']['s2']['started'])
    result['no_container_overlap'] = True
    (REP / 'execution-audit2.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
