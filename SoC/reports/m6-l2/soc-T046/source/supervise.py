"""Run exactly one preregistered question while owning the shared Docker lock."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[5]
BASE = ROOT / 'SoC/reports/m6-l2/soc-T046'
IMAGE = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
Q = sys.argv[1]
assert Q in ['Q1', 'Q2']
TAG = 'soc-T046-N1' if Q == 'Q1' else 'soc-T046-N2'
NAME = TAG.lower()
OUT = BASE / TAG


def now():
    return datetime.now(timezone.utc).isoformat()


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    lock = (Path.home() / '.openlane.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    before = run('docker', 'ps', '--no-trunc')
    assert not run('docker', 'ps', '-q'), 'Another container is running'
    assert not run('docker', 'ps', '-aq', '--filter', f'name=^/{NAME}$'), 'Container tag exists'
    assert not (OUT / 'started.txt').exists(), 'Consumed question; no restart'
    if Q == 'Q2':
        previous = json.loads((BASE / 'soc-T046-N1/supervisor.json').read_text())
        assert previous['shutdown_confirmed'], 'Q1 cleanup must be confirmed first'
    inputs = [ROOT / 'AI/T046-THU1NET-DE.md', BASE / 'prediction.md',
              *sorted((BASE / 'source').glob('*.py')),
              ROOT / 'SoC/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb',
              ROOT / 'SoC/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.sdc',
              ROOT / 'SoC/openlane/soc/runs/soc-25mhz-T042-d/52-openroad-rcx/max/soc_top.max.spef',
              ROOT / 'SoC/reports/m6-l2/soc-T043-G/d3-macro-output-pins.csv']
    hashes = {str(p): digest(p) for p in inputs}
    assert hashes[str(BASE / 'prediction.md')] == 'adec977a0b900d768315ee7df65fa935f9c433c98b882df4e8338883288b2da4'
    OUT.mkdir(exist_ok=True)
    (OUT / 'docker-ps-before.txt').write_text(before + '\n')
    (OUT / 'image-inspect.json').write_text(run('docker', 'image', 'inspect', IMAGE) + '\n')
    owner = uuid.uuid4().hex
    cmd = ['docker', 'run', '--name', NAME, '--label', f't046.question={Q}',
           '--label', 't046.owner=' + owner,
           '--network=none', '--pull=never', '--memory=8g', '--read-only',
           '--cap-drop=ALL', '--security-opt=no-new-privileges',
           '--user', f'{os.getuid()}:{os.getgid()}',
           '-v', f'{ROOT}/SoC:/work:ro', '-v', f'{Path.home()}/m6-pdk:/pdk:ro',
           '-v', f'{BASE}/source:/source:ro', '-v', f'{OUT}:/out:rw',
           '--tmpfs', '/tmp:rw,nosuid,nodev,size=512m',
           '-e', 'PYTHONDONTWRITEBYTECODE=1', '-e', f'T046_Q={Q}',
           '-w', '/out', '--entrypoint', 'openroad', IMAGE,
           '-no_init', '-exit', '-python', '/source/run_one_net.py']
    invocation = {'question': Q, 'tag': TAG, 'command': cmd, 'started': now(),
                  'input_hashes': hashes, 'prediction_sha256': hashes[str(BASE / 'prediction.md')],
                  'lock': str(Path.home() / '.openlane.lock')}
    (OUT / 'invocation.json').write_text(json.dumps(invocation, indent=2) + '\n')
    (OUT / 'command.txt').write_text(shlex.join(cmd) + '\n')
    (OUT / 'started.txt').write_text(invocation['started'] + '\n')
    interrupted = []
    for sig in [signal.SIGINT, signal.SIGTERM]:
        signal.signal(sig, lambda s, f: interrupted.append(s))
    samples = []
    inspection = None
    inspected = None
    cleanup_errors = []
    cause = None
    with (OUT / 'console.log').open('w') as log:
        child = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            while True:
                mem = {line.split(':')[0]: int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines()}
                sample = {'utc': now(), 'available_bytes': mem['MemAvailable'] * 1024,
                          'swap_used_bytes': (mem['SwapTotal'] - mem['SwapFree']) * 1024}
                samples.append(sample)
                with (OUT / 'memory.jsonl').open('a') as f:
                    f.write(json.dumps(sample) + '\n')
                if child.poll() is not None:
                    break
                if interrupted or (sample['available_bytes'] < 1024**3 and sample['swap_used_bytes'] > 14 * 1024**3):
                    cause = 'SIGNAL' if interrupted else 'C5_MEMORY_STOP'
                    break
                if inspection is None:
                    check = subprocess.run(['docker', 'inspect', NAME], capture_output=True, text=True, timeout=20)
                    if check.returncode == 0:
                        inspection = json.loads(check.stdout)[0]
                        (OUT / 'container-inspect-running.json').write_text(check.stdout)
                time.sleep(3)
        except BaseException as exc:
            cause = f'{type(exc).__name__}: {exc}'
        finally:
            # Never release flock on a Docker outage while state is unknown.
            # An alive client may still start a merely-created container.
            while True:
                try:
                    check = subprocess.run(['docker', 'inspect', NAME], capture_output=True, text=True, timeout=20)
                    if check.returncode:
                        listed = subprocess.run(['docker', 'ps', '-aq', '--filter', f'name=^/{NAME}$'],
                                                capture_output=True, text=True, timeout=20)
                        if listed.returncode or listed.stdout.strip():
                            raise RuntimeError('Cannot confirm container absence: ' + check.stderr)
                        inspected = None
                    else:
                        inspected = json.loads(check.stdout)[0]
                        assert inspected['Config']['Labels']['t046.owner'] == owner
                        if inspected['State']['Running'] or inspected['State'].get('Restarting'):
                            subprocess.run(['docker', 'stop', '-t', '10', NAME],
                                           stdout=log, stderr=subprocess.STDOUT, timeout=25, check=True)
                            continue
                    if child.poll() is None:
                        if inspected is None or inspected['State']['Status'] not in ['exited', 'dead']:
                            time.sleep(1)
                            continue
                        try:
                            child.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            child.terminate()
                            child.wait(timeout=5)
                        continue
                    # The client has exited; one final daemon query proves it
                    # cannot issue a late start after the last observation.
                    final_check = subprocess.run(['docker', 'ps', '-q', '--filter', f'name=^/{NAME}$'],
                                                 capture_output=True, text=True, timeout=20)
                    if final_check.returncode or final_check.stdout.strip():
                        raise RuntimeError('Container shutdown confirmation pending')
                    break
                except Exception as exc:
                    cleanup_errors.append(f'{type(exc).__name__}: {exc}')
                    (OUT / 'cleanup-pending.json').write_text(json.dumps({
                        'utc': now(), 'lock_retained': True, 'errors': cleanup_errors}, indent=2) + '\n')
                    time.sleep(3)
        child.wait()
    (OUT / 'container-inspect-end.json').write_text(json.dumps(inspected, indent=2) + '\n')
    after = {str(p): digest(p) for p in inputs}
    report = {'question': Q, 'tag': TAG, 'finished': now(), 'docker_client_exit': child.returncode,
              'container_exit': inspected['State']['ExitCode'] if inspected else None,
              'oom_killed': inspected['State']['OOMKilled'] if inspected else None,
              'shutdown_confirmed': True, 'input_hashes_unchanged': hashes == after,
              'interrupted': interrupted, 'cause': cause, 'cleanup_errors': cleanup_errors,
              'minimum_mem_available_bytes': min((x['available_bytes'] for x in samples), default=None),
              'maximum_swap_used_bytes': max((x['swap_used_bytes'] for x in samples), default=None)}
    (OUT / 'supervisor.json').write_text(json.dumps(report, indent=2) + '\n')
    (OUT / 'docker-ps-after.txt').write_text(run('docker', 'ps', '--no-trunc') + '\n')
    # Retain the stopped container for inspection; it cannot run concurrently.
    print(json.dumps(report, indent=2), flush=True)
    assert hashes == after
    return child.returncode if not cause else 1


if __name__ == '__main__':
    raise SystemExit(main())
