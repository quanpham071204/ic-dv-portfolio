import datetime
import fcntl
import json
import os
from pathlib import Path
import subprocess
import time

root = Path('/home/quanpham071204/soc-teleport')
soc = root / 'SoC'
out = soc / 'reports/m6-l2/soc-T041'
out.mkdir(parents=True, exist_ok=True)
lock = Path('/tmp/soc-openlane-T041.lock').open('w')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def active():
    ids = subprocess.check_output(['docker', 'ps', '-q'], text=True).split()
    flows = []
    for cid in ids:
        info = json.loads(subprocess.check_output(['docker', 'inspect', cid], text=True))[0]
        cmd = info['Config'].get('Cmd') or []
        if any('openlane' in part or 'flow_t040.py' in part for part in cmd):
            flows.append((cid, cmd))
    return flows

# Wait for the existing, independently supervised T040 run. Never stop it.
while True:
    running = active()
    if not running:
        break
    if any('soc-25mhz-T040' not in cmd for _, cmd in running):
        raise SystemExit(f'Refusing concurrent OpenLane flows: {running}')
    print(now(), 'Waiting for existing T040:', running[0][0], flush=True)
    time.sleep(45)

env = os.environ.copy()
env.update(NNA_CONFIG='openlane/soc/config-T041b.json',
           NNA_PDK_ROOT=str(Path.home() / 'm6-pdk'), NNA_CTS_OVERLAY='0')

def execute(tag, destination, extra):
    run = soc / 'openlane/soc/runs' / tag
    if run.exists() or (destination / 'started.txt').exists():
        raise SystemExit(f'Refusing reused tag {tag}')
    if active():
        raise SystemExit('Another OpenLane flow started; refusing overlap')
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'started.txt').write_text(now() + '\n')
    (destination / 'input-config.json').write_bytes((soc / env['NNA_CONFIG']).read_bytes())
    with (destination / 'dmesg-before.txt').open('w') as f:
        subprocess.run(['dmesg', '--ctime'], stdout=f, stderr=subprocess.STDOUT, check=True)
    print(now(), 'Starting', tag, flush=True)
    with (destination / 'console.log').open('w') as f:
        process = subprocess.Popen(['bash', 'openlane/run_nna.sh', '--run-tag', tag,
                                    '--condensed', *extra], cwd=soc, env=env,
                                   stdout=f, stderr=subprocess.STDOUT)
        while process.poll() is None:
            time.sleep(45)
            log = run / 'flow.log'
            lines = log.read_text(errors='replace').splitlines() if log.exists() else []
            print(now(), tag, '\n'.join(lines[-3:]), flush=True)
        code = process.returncode
    (destination / 'exit.txt').write_text(str(code) + '\n')
    (destination / 'finished.txt').write_text(now() + '\n')
    with (destination / 'dmesg-after.txt').open('w') as f:
        subprocess.run(['dmesg', '--ctime'], stdout=f, stderr=subprocess.STDOUT, check=True)
    print(now(), 'Finished', tag, 'exit', code, flush=True)
    return code

code = execute('probe-T041b', out / 'probe', ['--to', 'OpenROAD.GeneratePDN'])
if code != 0:
    raise SystemExit('Probe failed; full run not started')
code = execute('soc-25mhz-T041b', out, [])
raise SystemExit(code)
