#!/usr/bin/env bash
# One detached, locked, bounded attempt. Never retries a consumed tag.
# The container is launched below with timeout 40m and label t050.screen.
set -euo pipefail
SELF=/home/quanpham071204/soc-teleport/SoC/openlane/soc/run_t050_tag.sh
REP=/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050
if [[ ${1:-} != --supervise ]]; then
    [[ $# == 1 ]] || { echo 'Usage: run_t050_tag.sh dry-T050|QS|QU|QC' >&2; exit 64; }
    case "$1" in dry-T050|QS|QU|QC) ;; *) echo 'Unregistered tag' >&2; exit 64 ;; esac
    # noclobber makes even a concurrent/repeated launcher fail before detachment.
    set -o noclobber
    setsid nohup bash "$SELF" --supervise "$1" >"$REP/launcher-$1.log" 2>&1 </dev/null &
    supervisor_pid=$!
    printf '%s\n' "$supervisor_pid" >"$REP/launcher-$1.pid"
    printf 'Detached supervisor PID: %s\n' "$supervisor_pid"
    exit 0
fi
[[ $# == 2 ]] || exit 64
# FD 9 is inherited by Docker's wait guardian, which retains the lock even
# if the Python controller is killed. No other flow starts before removal.
exec 9>/home/quanpham071204/.openlane.lock
flock -n 9 || { echo 'OpenLane lock busy' >&2; exit 75; }
export PYTHONDONTWRITEBYTECODE=1
python3 - "$2" <<'PY'
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path('/home/quanpham071204/soc-teleport')
SOC = ROOT / 'SoC'
SOURCE = SOC / 'openlane/soc'
REP = SOC / 'reports/m6-l2/soc-T050'
sys.path.insert(0, str(SOURCE))
from collect_t050 import HASHES, IMAGE


def now():
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def write(path, value):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(path)


def cmd(args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, timeout=30, **kwargs)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


def committed(path):
    rel = str(path.relative_to(ROOT))
    result = cmd(['git', '-C', str(ROOT), 'show', 'HEAD:' + rel])
    require(result.returncode == 0 and result.stdout.encode() == path.read_bytes(), 'Uncommitted gate: ' + rel)
    stamp = cmd(['git', '-C', str(ROOT), 'log', '-1', '--format=%cI', '--', rel])
    require(stamp.returncode == 0 and stamp.stdout.strip(), 'Missing commit timestamp')
    return stamp.stdout.strip()


which = sys.argv[1]
require(which in ('dry-T050', 'QS', 'QU', 'QC'), 'Unregistered tag')
dry = which == 'dry-T050'
tag = which if dry else 'soc-T050-' + which
run = SOURCE / 'runs' / tag
report = REP / ('dry' if dry else which)
script = SOURCE / ('dryrun_t050.py' if dry else 'eco_t050.py')
require(not run.exists() and not report.exists(), 'Tag already exists; never retry')
require(script.is_file(), 'Workload has not been prepared; no tag consumed')
ps = cmd(['docker', 'ps', '-aq', '--filter', 'label=t050.screen=' + tag])
require(ps.returncode == 0 and not ps.stdout.strip(), 'Tag container already exists or Docker failed')
ps = cmd(['docker', 'ps', '-q'])
require(ps.returncode == 0 and not ps.stdout.strip(), 'Machine is not idle')
require(cmd(['docker', 'image', 'inspect', IMAGE]).returncode == 0, 'Pinned image missing')
for path, expected in HASHES.items():
    require(path.is_file() and digest(path) == expected, 'Input hash mismatch: ' + str(path))
pre = json.loads((REP / 'preflight-b0.json').read_text())
require(pre.get('offline_ready') is True, 'B0 offline checks incomplete; no tag consumed')
if not dry:
    gate = json.loads((REP / 'b0-gate.json').read_text())
    require(gate.get('status') == gate.get('dryrun') == 'PASS' and gate.get('hashes_ok') is True, 'B0/B1 gate failed')
    for name in ('prediction.md', 'gates.json', 'b0-gate.json'):
        committed(REP / name)
    for previous in {'QS': (), 'QU': ('QS',), 'QC': ('QS', 'QU')}[which]:
        verdict = json.loads((REP / previous / 'verdict.json').read_text())
        finished = json.loads((REP / previous / 'finished.json').read_text())
        require(verdict.get('status') == 'PASS', 'Previous screening did not PASS')
        require(all((verdict.get('gates', {}).get(h, {}).get('status')
                     if isinstance(verdict.get('gates', {}).get(h), dict)
                     else verdict.get('gates', {}).get(h)) == 'PASS'
                    for h in ('H1', 'H2', 'H3', 'H4', 'H5', 'H6')), 'Previous gates incomplete')
        require(finished.get('exit') == 0 and finished.get('timed_out') is False
                and finished.get('oom_killed') is False, 'Previous lifecycle invalid')

# Exclusive reservation under flock. No failure after this point may reuse tag.
run.mkdir()
report.mkdir()
(run / 'input').mkdir()
parent = SOURCE / 'runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb'
shutil.copyfile(parent, run / 'input/d42.odb')
os.chmod(run / 'input/d42.odb', 0o444)
cidfile = report / 'container.cid'
workload = ['openroad', '-exit', '-python', '/work/openlane/soc/' + script.name]
# The read-only dry workload must read /out/input/d42.odb and may not write ODB.
# After OpenROAD stops, PID 1 waits for the host's final live OOM inspection.
container_launcher = '''import json,os,pathlib,resource,subprocess,time
p=pathlib.Path('/out')
rc=None
try:
    rc=subprocess.call(json.loads(os.environ['T050_COMMAND']))
finally:
    rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024 if rc is not None else None
    tmp=p/'workload-finished.tmp'
    tmp.write_text(json.dumps({'exit':rc,'peak_rss_mb':rss}))
    tmp.rename(p/'workload-finished.json')
while not (p/'release-container').exists(): time.sleep(0.2)
raise SystemExit(rc if rc is not None and rc>=0 else 1)
'''
docker = ['docker', 'run'] + (['--rm'] if dry else []) + [
    '--name', tag, '--cidfile', str(cidfile), '--network=none', '--pull=never', '--memory=8g',
    '--user', f'{os.getuid()}:{os.getgid()}', '--label', 't050.screen=' + tag,
    '-e', 'PYTHONDONTWRITEBYTECODE=1', '-e', 'T050_TAG=' + tag,
    '-e', 'T050_COMMAND=' + json.dumps(workload),
    '--mount', f'type=bind,src={SOC},dst=/work,readonly',
    '--mount', 'type=bind,src=/home/quanpham071204/m6-pdk,dst=/pdk,readonly',
    '--mount', f'type=bind,src={run},dst=/out', '--read-only',
    '--entrypoint', 'python3', IMAGE, '-u', '-c', container_launcher]
launch = ['timeout', '40m', *docker]
write(report / 'command.json', {'argv': launch, 'supervisor_pid': os.getpid(),
                              'workload': workload, 'script_sha256': digest(script)})
kernel_before = cmd(['dmesg', '--ctime'])
write(report / 'dmesg-before.json', {'exit': kernel_before.returncode, 'stdout': kernel_before.stdout,
                                   'stderr': kernel_before.stderr})
# Durable start record precedes the only Docker run call.
write(report / 'started.json', {'utc': now(), 'tag': tag, 'image': IMAGE})
start = time.monotonic()
exit_code = None
oom = None
rss = None
guardian = None
errors = []
last_state = None
log = (report / 'container.log').open('w')
telemetry = (report / 'telemetry.jsonl').open('w')
process = None
try:
    process = subprocess.Popen(launch, stdout=log, stderr=subprocess.STDOUT, pass_fds=(9,))
    while process.poll() is None:
        if cidfile.exists():
            cid = cidfile.read_text().strip()
            if cid and guardian is None:
                # Keep fd 9 alive independently until Docker confirms shutdown.
                guardian = subprocess.Popen(['docker', 'wait', cid], stdout=log, stderr=log, pass_fds=(9,))
                (report / 'guardian.pid').write_text(str(guardian.pid) + '\n')
            inspect = cmd(['docker', 'inspect', cid]) if cid else None
            if inspect and inspect.returncode == 0:
                data = json.loads(inspect.stdout)[0]
                last_state = data['State']
                telemetry.write(json.dumps({'utc': now(), 'state': last_state}) + '\n')
                telemetry.flush()
                if (run / 'workload-finished.json').exists():
                    # This inspection occurs after workload termination, while
                    # PID 1 still exists, including for --rm dry containers.
                    write(report / 'container-inspect-workload-end.json', data)
                    oom = last_state.get('OOMKilled')
                    result = json.loads((run / 'workload-finished.json').read_text())
                    rss = result.get('peak_rss_mb')
                    (run / 'release-container').touch()
        time.sleep(1)
    exit_code = process.returncode
except BaseException as exc:
    errors.append(repr(exc))
finally:
    # Retain flock until this exact container is confirmed stopped/removed.
    cid = cidfile.read_text().strip() if cidfile.exists() else None
    if cid:
        inspection = cmd(['docker', 'inspect', cid])
        if inspection.returncode == 0:
            data = json.loads(inspection.stdout)[0]
            write(report / 'container-inspect-end.json', data)
            if data['State']['Running']:
                cmd(['docker', 'kill', cid])
            else:
                oom = data['State'].get('OOMKilled')
        while True:
            inspection = cmd(['docker', 'inspect', cid])
            if inspection.returncode == 0:
                data = json.loads(inspection.stdout)[0]
                if not data['State']['Running']:
                    oom = data['State'].get('OOMKilled')
                    break
            elif cmd(['docker', 'info', '--format', '{{.ID}}']).returncode == 0:
                break
            # A failed daemon query is not proof of shutdown. Keep the lock.
            time.sleep(2)
    if process is not None and process.poll() is None:
        process.wait(timeout=30)
        exit_code = process.returncode
    if guardian is not None:
        guardian.wait(timeout=30)
    kernel_after = cmd(['dmesg', '--ctime'])
    write(report / 'dmesg-after.json', {'exit': kernel_after.returncode,
                                      'stdout': kernel_after.stdout, 'stderr': kernel_after.stderr})
    write(report / 'finished.json', {'utc': now(), 'exit': exit_code, 'timed_out': exit_code == 124,
                                    'oom_killed': oom, 'peak_rss_mb': rss,
                                    'elapsed_seconds': time.monotonic() - start, 'errors': errors,
                                    'measurement_status': 'CHƯA KIỂM' if oom is None or rss is None else 'MEASURED'})
    log.close()
    telemetry.close()
raise SystemExit(exit_code if exit_code is not None and exit_code >= 0 else 1)
PY
