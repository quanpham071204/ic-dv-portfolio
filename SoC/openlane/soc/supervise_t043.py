#!/usr/bin/env python3
"""Run a single committed T043 experiment and retain its original exit code."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
SOC = ROOT / 'SoC'
IMAGE = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'


def now():
    return datetime.now(timezone.utc).isoformat()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('variant', choices=['probe1', 'probe2', *'abcd'])
    a = p.parse_args()
    probe = a.variant.startswith('probe')
    tag = 'soc-T043-' + a.variant if probe else 'soc-25mhz-T043-' + a.variant
    run = SOC / 'openlane/soc/runs' / tag
    out = SOC / 'reports/m6-l2/soc-T043' / (a.variant if probe else 'attempt-' + a.variant)
    assert not run.exists() and not (out / 'started.txt').exists(), f'Consumed tag: {tag}'
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT, text=True).strip() == 'claude/keen-ptolemy-87e1d3'
    assert not subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=ROOT), 'Commit before running'
    containers = subprocess.check_output(['docker', 'ps', '--format', '{{.Image}} {{.Names}}'], text=True)
    assert not any('openlane' in s.lower() for s in containers.splitlines()), containers
    config = 'openlane/soc/config-T043-' + a.variant + '.json'
    assert (SOC / config).is_file()
    cmd = ['bash', 'SoC/openlane/soc/run_t043.sh', '--run-tag', tag, '--condensed']
    if probe:
        state = SOC / 'openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/state_out.json'
        odb = state.parent / 'soc_top.odb'
        assert hashlib.sha256(odb.read_bytes()).hexdigest() == '0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4'
        cmd += ['--with-initial-state', '/work/' + str(state.relative_to(SOC)),
                '--from', 'SoC.T043BaselineRCX', '--to', 'OpenROAD.STAPostPNR']
    env = os.environ.copy()
    env.update(NNA_PDK_ROOT=str(Path.home() / 'm6-pdk'), NNA_CTS_OVERLAY='0', NNA_T043_CONFIG=config)
    files = [p for folder in ('rtl', 'fw', 'openlane/soc') for p in (SOC / folder).rglob('*')
             if p.is_file() and 'runs' not in p.parts and '__pycache__' not in p.parts
             and p.suffix in ('.sv', '.v', '.c', '.h', '.S', '.ld', '.tcl', '.json', '.py', '.sh', '.sdc', '.cfg')]
    files += list((SOC / 'reports/m6-l2/soc-T043/baseline').glob('*.tcl'))
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
    out.mkdir(parents=True, exist_ok=True)
    (out / 'source-sha256.json').write_text(json.dumps(hashes, indent=2) + '\n')
    (out / 'input-config.json').write_bytes((SOC / config).read_bytes())
    (out / 'invocation.json').write_text(json.dumps({'command': cmd, 'cwd': str(ROOT),
        'image': IMAGE, 'environment': {k: env[k] for k in ('NNA_PDK_ROOT', 'NNA_CTS_OVERLAY', 'NNA_T043_CONFIG')},
        'git_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'other_containers': containers, 'probe_not_signoff': probe}, indent=2) + '\n')
    for when in ('before', 'after'):
        if when == 'after':
            (out / 'started.txt').write_text(now() + '\n')
            print(tag, 'STARTED', now(), flush=True)
            with (out / 'console.log').open('w') as f:
                r = subprocess.run(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
            (out / 'exit.txt').write_text(str(r.returncode) + '\n')
            (out / 'finished.txt').write_text(now() + '\n')
        with (out / f'dmesg-{when}.txt').open('w') as f:
            kernel = subprocess.run(['dmesg', '--ctime'], stdout=f, stderr=subprocess.STDOUT)
        (out / f'dmesg-{when}-exit.txt').write_text(str(kernel.returncode) + '\n')
    print(tag, 'ORIGINAL FLOW EXIT', r.returncode, now(), flush=True)


if __name__ == '__main__':
    main()
