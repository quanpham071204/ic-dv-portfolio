#!/usr/bin/env bash
# Launch exactly one registered screening tag in a detached session.
set -euo pipefail
repo=/home/quanpham071204/soc-teleport
self="$repo/SoC/openlane/soc/run_t047_screen.sh"
if [[ ${1:-} != --worker ]]; then
    [[ $# == 1 && ($1 == s1 || $1 == s2) ]] || { echo 'Usage: run_t047_screen.sh <s1|s2>' >&2; exit 2; }
    report="$repo/SoC/reports/m6-l2/soc-T047/$1"
    [[ ! -e "$repo/SoC/openlane/soc/runs/soc-T047-$1" && ! -e "$report/started.txt" ]] || {
        echo 'CANNOT-VERIFY: tag or start marker already exists; no retry.' >&2; exit 2;
    }
    mkdir "$report/launch-once"
    nohup setsid bash "$self" --worker "$1" </dev/null >"$report/daemon.log" 2>&1 &
    echo "$!" >"$report/worker.pid"
    echo "Detached worker PID $!; evidence: $report"
    exit 0
fi
[[ $# == 2 && ($2 == s1 || $2 == s2) ]] || exit 2
exec python3 - "$2" <<'PY'
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path('/home/quanpham071204/soc-teleport')
REP = ROOT / 'SoC/reports/m6-l2/soc-T047'
layout = sys.argv[1]
report = REP / layout
tag = 'soc-T047-' + layout
run = ROOT / 'SoC/openlane/soc/runs' / tag
image = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
config = ROOT / ('SoC/openlane/soc/config-T047-' + layout + '.json')

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z')

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def command(argv, check=True):
    p = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True)
    if check and p.returncode:
        raise RuntimeError(repr(argv) + ': ' + p.stderr)
    return {'argv': argv, 'exit': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr}

def save(name, value):
    (report / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')

def kernel(name):
    result = command(['dmesg', '--time-format', 'iso'], check=False)
    (report / name).write_text(result['stdout'] + result['stderr'])
    save(name + '.status.json', {'exit': result['exit'], 'argv': result['argv']})

lock = open(Path.home() / '.openlane.lock', 'a')
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    assert not run.exists(), 'CANNOT-VERIFY: tag directory already exists'
    assert not (report / 'started.txt').exists(), 'start marker already exists'
    if layout == 's2':
        assert (REP / 's1/finished.txt').is_file(), 's1 must finish before s2'
    ps = command(['docker', 'ps', '-q'])
    assert not ps['stdout'].strip(), 'another container is running'
    assert command(['docker', 'container', 'ls', '-aq', '--filter', 'name=^/' + tag + '$'])['stdout'].strip() == '', 'container name already exists'
    img = command(['docker', 'image', 'inspect', image])
    image_data = json.loads(img['stdout'])
    repository_digest = image.split(':2.3.10@')[0] + '@' + image.split('@')[1]
    assert repository_digest in image_data[0]['RepoDigests'], 'pinned image digest mismatch'
    assert image_data[0]['Descriptor']['digest'] == image.split('@')[1]
    save('image-inspect.json', image_data)
    pdk = Path.home() / 'm6-pdk'
    assert '0fe599b2afb6708d281543108caf8310912f54af' in str((pdk / 'sky130A').resolve())
    audit = json.loads((REP / 'config-audit.json').read_text())[layout]
    assert sha(config) == audit['sources'][str(config)], 'config changed after dry validation'
    baseline = json.loads((ROOT / 'SoC/openlane/soc/config-T042-d.json').read_text())
    candidate = json.loads(config.read_text())
    changed = sorted(k for k in baseline.keys() | candidate.keys() if baseline.get(k) != candidate.get(k))
    assert changed == sorted(audit['changed_top_level_keys']), changed
    assert set(changed) <= {'MACROS', 'DIE_AREA', 'FP_OBSTRUCTIONS'}
    assert candidate['meta']['flow'] == 'SoCT040'
    before_hashes = json.loads((REP / 'postflight.json').read_text())['hashes']
    assert all(sha(p) == h for p, h in before_hashes.items()), 'baseline input changed'
    recal = REP / 'recalibrate_b06.py'
    assert sha(recal) == 'bf4fdcddb31c7c4d463016f484fe10f97c321ab8b35f05c947b6516b62ee2c4c'
    assert sha(ROOT / 'SoC/openlane/soc/measure_t047.py') == '0a0af973b0e053fe76ff0fd20bf82461ffc8c271b00f5d242d438ed23f8ebc1a'
    for name in ['recalibration-b06-d23.json', 'recalibration-b06-d36.json']:
        cal = json.loads((REP / name).read_text())
        assert cal['script_sha256'] == sha(recal)
        assert cal['selftest']['pass'] and cal['measure_t047_sha256_pinned']
        assert cal['appendix_a']['mapped'] == cal['appendix_a']['defined_links'] == 250
    assert json.loads((REP / 'recalibration-b06-d23.json').read_text())['calibration']['status'] == 'PASS'
    head = command(['git', 'rev-parse', 'HEAD'])['stdout'].strip()
    prediction_rel = 'SoC/reports/m6-l2/soc-T047/prediction.md'
    prediction_commit = command(['git', 'log', '-1', '--format=%H', '--', prediction_rel])['stdout'].strip()
    prediction_time = command(['git', 'show', '-s', '--format=%cI', prediction_commit])['stdout'].strip()
    for name in [prediction_rel, 'SoC/reports/m6-l2/soc-T047/recalibration-b06-d23.json', 'SoC/reports/m6-l2/soc-T047/recalibration-b06-d36.json']:
        data = subprocess.check_output(['git', '-C', str(ROOT), 'show', prediction_commit + ':' + name])
        assert data == (ROOT / name).read_bytes(), 'prediction/evidence differs from committed registration'
    save('preflight.json', {'utc': utc(), 'tag_absent': True, 'docker_ps': ps, 'pdk': str((pdk / 'sky130A').resolve()),
         'free': command(['free', '-g']), 'changed_config_keys': changed, 'baseline_sha256': before_hashes,
         'prediction_commit': prediction_commit, 'prediction_committer_time': prediction_time})
    argv = ['docker', 'run', '--name', tag, '--cidfile', str(report / 'container.cid'),
            '--network=none', '--pull=never', '--memory=8g', '--user', '%d:%d' % (os.getuid(), os.getgid()),
            '-e', 'PYTHONDONTWRITEBYTECODE=1', '--label', 't047.screen=' + tag,
            '-v', str(ROOT / 'SoC') + ':/work:ro', '-v', str(pdk) + ':/pdk:ro',
            '-v', str(ROOT / 'SoC/openlane/soc/runs') + ':/work/openlane/soc/runs:rw', '-w', '/work',
            image, 'python3', '/work/openlane/soc/flow_t040.py', '--pdk-root', '/pdk', '--pdk', 'sky130A',
            '--scl', 'sky130_fd_sc_hd', '--jobs', '4', '--run-tag', tag,
            '--to', 'OpenROAD.RepairDesignPostGRT', '/work/openlane/soc/' + config.name]
    kernel('dmesg-before.txt')
    started = utc()
    assert datetime.datetime.fromisoformat(prediction_time) < datetime.datetime.fromisoformat(started.replace('Z', '+00:00'))
    with (report / 'started.txt').open('x') as f:
        f.write(started + '\n')
    save('invocation.json', {'docker_argv': argv, 'timeout_argv': ['timeout', '--signal=TERM', '--kill-after=30s', '90m'] + argv,
         'started': started, 'HEAD': head, 'prediction_commit': prediction_commit,
         'prediction_committer_time': prediction_time, 'config_sha256': sha(config), 'image': image,
         'runner_sha256': sha(ROOT / 'SoC/openlane/soc/run_t047_screen.sh'),
         'flow_sha256': sha(ROOT / 'SoC/openlane/soc/flow_t040.py'), 'worker_pid': os.getpid(), 'worker_sid': os.getsid(0)})
    with (report / 'container.log').open('x') as log:
        result = subprocess.run(['timeout', '--signal=TERM', '--kill-after=30s', '90m'] + argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    (report / 'exit.txt').write_text(str(result.returncode) + '\n')
    inspection = command(['docker', 'inspect', tag], check=False)
    if inspection['exit'] == 0 and json.loads(inspection['stdout'])[0]['State']['Running']:
        save('timeout-stop.json', command(['docker', 'stop', '--time', '30', tag], check=False))
        inspection = command(['docker', 'inspect', tag], check=False)
    if inspection['exit'] == 0:
        save('container-inspect-end.json', json.loads(inspection['stdout']))
        assert not json.loads(inspection['stdout'])[0]['State']['Running'], 'container still running'
    else:
        save('container-inspect-error.json', inspection)
    kernel('dmesg-after.txt')
    finished = utc()
    events = command(['docker', 'events', '--since', started, '--until', finished,
                      '--filter', 'label=t047.screen=' + tag, '--format', '{{json .}}'], check=False)
    (report / 'docker-events.jsonl').write_text(events['stdout'])
    save('postflight.json', {'utc': finished, 'docker_ps': command(['docker', 'ps', '-q']),
         'baseline_hashes_unchanged': all(sha(p) == h for p, h in before_hashes.items()),
         'config_sha256': sha(config), 'stage36_state_exists': (run / '36-openroad-repairdesignpostgrt/state_out.json').is_file()})
    (report / 'finished.txt').write_text(finished + '\n')
    print(tag, 'finished', result.returncode, finished, flush=True)
    sys.exit(result.returncode)
except Exception:
    (report / 'worker-error.txt').write_text(utc() + '\n' + traceback.format_exc())
    traceback.print_exc()
    sys.exit(2)
PY
