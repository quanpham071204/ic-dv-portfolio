#!/usr/bin/env python3
"""Collect finished T043 evidence without promoting a probe to signoff."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

from analyze_t042 import exceptions, tables

ROOT = Path(__file__).resolve().parents[3]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant')
    a = parser.parse_args()
    probe = a.variant.startswith('probe')
    tag = ('soc-T043-' if probe else 'soc-25mhz-T043-') + a.variant
    run = ROOT / 'SoC/openlane/soc/runs' / tag
    out = ROOT / 'SoC/reports/m6-l2/soc-T043' / (a.variant if probe else 'attempt-' + a.variant)
    assert (out / 'finished.txt').is_file() and (out / 'exit.txt').is_file(), 'Tool has not finished'
    started = datetime.fromisoformat((out / 'started.txt').read_text().strip()).timestamp()
    finished = datetime.fromisoformat((out / 'finished.txt').read_text().strip()).timestamp()
    exit_code = int((out / 'exit.txt').read_text())
    manifest = {}
    def excerpt(p, target):
        data = p.read_text(errors='replace')
        lines = data.splitlines()
        manifest[str(p.relative_to(ROOT))] = {'sha256': sha(p), 'bytes': p.stat().st_size,
            'mtime': p.stat().st_mtime, 'lines': len(lines)}
        target.parent.mkdir(parents=True, exist_ok=True)
        selected = lines if p.stat().st_size <= 20000 else lines[:40] + ['... SELECTED EXCERPT ...'] + lines[-90:]
        target.write_text('\n'.join(selected) + '\n')
        return data
    console = excerpt(out / 'console.log', out / 'console.excerpt.txt')
    stages = []
    for stage in sorted(run.glob('[0-9]*-*')):
        record = {'stage': stage.name, 'complete': (stage / 'state_out.json').is_file()}
        for name in ('state_in.json', 'state_out.json', 'config.json', '_env.tcl'):
            p = stage / name
            if p.is_file():
                dest = out / 'stages' / stage.name / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, dest)
                manifest[str(p.relative_to(ROOT))] = {'sha256': sha(p), 'bytes': p.stat().st_size, 'mtime': p.stat().st_mtime}
        for p in stage.rglob('*.log'):
            text = excerpt(p, out / 'stages' / stage.name / p.relative_to(stage).with_suffix('.excerpt.txt'))
            if 't043repairelectrical' in stage.name:
                record.update(repair_begins=text.count('T043 REPAIR_BEGIN'), repair_ends=text.count('T043 REPAIR_END'),
                    electrical_complete='T043 ELECTRICAL COMPLETE' in text,
                    changed_scope=re.findall(r'T043 CHANGED (\w+) (\d+) OUTSIDE_TARGET (\d+)', text),
                    errors=[s for s in text.splitlines() if re.match(r'^(Error:|\[ERROR)', s)])
        for p in stage.glob('changed-*.tsv'):
            shutil.copyfile(p, out / 'stages' / stage.name / p.name)
        for p in stage.rglob('checks.rpt'):
            dest = out / 'stages' / stage.name / p.parent.name / p.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dest)
            manifest[str(p.relative_to(ROOT))] = {'sha256': sha(p), 'bytes': p.stat().st_size, 'mtime': p.stat().st_mtime}
        stages.append(record)
    for name in ('resolved.json',):
        if (run / name).is_file():
            shutil.copyfile(run / name, out / name)
    reference = None
    before = list(run.glob('*-soc-t043baselinesta'))
    if len(before) == 1 and (before[0] / 'state_out.json').is_file():
        config = json.loads((run / 'resolved.json').read_text())
        metrics = json.loads((before[0] / 'state_out.json').read_text())['metrics']
        exempt = set(exceptions(config))
        corners = config['STA_CORNERS']
        expected = {f'{rc}_{pvt}' for rc in ('nom', 'min', 'max') for pvt in
                    ('tt_025C_1v80', 'ss_100C_1v60', 'ff_n40C_1v95')}
        assert set(corners) == expected and len(corners) == 9
        reference = {}
        for corner in corners:
            rows = tables(before[0] / corner / 'checks.rpt')
            counts = {kind: sum(r['check'] == kind for r in rows) for kind in ('slew', 'cap')}
            for kind in counts:
                assert counts[kind] == metrics[f'design__max_{kind}_violation__count__corner:{corner}']
            intersection = sorted(r['pin'] for r in rows if r['check'] == 'slew' and r['pin'] in exempt)
            reference[corner] = {'slew_raw_pins': counts['slew'], 'slew_exception_names': intersection,
                'slew_outside_exception': counts['slew'] - len(intersection), 'cap_pins': counts['cap'],
                'setup_ns': metrics[f'timing__setup__ws__corner:{corner}'],
                'hold_ns': metrics[f'timing__hold__ws__corner:{corner}'],
                'scope': 'BEFORE repair; never substitute for final post-repair checks'}
    kernel = None
    kernel_method = 'UNVERIFIED'
    if all((out / f'dmesg-{w}-exit.txt').read_text().strip() == '0' for w in ('before', 'after')):
        before = (out / 'dmesg-before.txt').read_text().splitlines()
        after = (out / 'dmesg-after.txt').read_text().splitlines()
        if after[:len(before)] == before:
            kernel = any('out of memory' in s.lower() or 'killed process' in s.lower() for s in after[len(before):])
            kernel_method = 'Exact message prefix, including ctime'
        elif [re.sub(r'^\[[^]]*\] ', '', s) for s in after[:len(before)]] == [re.sub(r'^\[[^]]*\] ', '', s) for s in before]:
            kernel = any('out of memory' in s.lower() or 'killed process' in s.lower() for s in after[len(before):])
            kernel_method = 'Exact ordered message-body prefix; dmesg ctime labels changed with WSL wall-clock adjustment'
    summary = {'collected_utc': datetime.now(timezone.utc).isoformat(), 'tag': tag, 'probe_not_signoff': probe,
        'original_flow_exit': exit_code, 'started_epoch': started, 'finished_epoch': finished,
        'new_kernel_oom': kernel, 'kernel_continuity_method': kernel_method, 'stages': stages,
        'pre_repair_reference_corners': reference,
        'final_sta_complete': any('openroad-stapostpnr' in s['stage'] and s['complete'] for s in stages),
        'criteria': {k: {'status': 'CHUA_KIEM', 'reason': 'Probe is not a full-flow signoff candidate' if probe else 'Separate validation required'} for k in 'abcde'},
        'console_errors': [s for s in console.splitlines() if '[E]' in s or '[ERROR' in s or s.startswith('Error:')]}
    # An incomplete probe can never satisfy criterion 10. Collecting its files
    # successfully must not be represented as a successful physical assessment.
    summary['criterion_10_met'] = all(v['status'] == 'DAT' for v in summary['criteria'].values())
    summary['collector_exit'] = 0 if summary['criterion_10_met'] else 1
    (out / 'evidence-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (out / 'collection.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))
    return summary['collector_exit']


if __name__ == '__main__':
    sys.exit(main())
