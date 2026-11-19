#!/usr/bin/env python3
"""Detached Magic DRC monitor holding ~/.openlane.lock for the container lifetime.

Stop threshold (updated 2026-11-19):
  ONLY stop container when MemAvailable < 1 GiB (1,048,576 KiB)
  AND SwapUsed > 14 GiB (14,680,064 KiB).
"""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
import pathlib
import shlex
import signal
import subprocess
import sys
import time

OUT = pathlib.Path(__file__).resolve().parent
BASE = OUT.parents[4]
assert (BASE / 'AI/AGENTS.md').is_file(), BASE

DEFAULT_NAME = 't042-magic-d-20261119'
IMAGE = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
MEM_AVAIL_MIN_KIB = 1 * 1024 * 1024      # 1 GiB = 1,048,576 KiB
SWAP_USED_MAX_KIB = 14 * 1024 * 1024     # 14 GiB = 14,680,064 KiB
SAMPLE_INTERVAL_S = 2.0


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def run(args):
    return subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def memory():
    d = {}
    for line in pathlib.Path('/proc/meminfo').read_text().splitlines():
        key, value = line.split(':', 1)
        d[key] = int(value.strip().split()[0])
    swap_total = d['SwapTotal']
    swap_free = d['SwapFree']
    swap_used = swap_total - swap_free
    return {
        'MemAvailable': d['MemAvailable'],
        'SwapTotal': swap_total,
        'SwapFree': swap_free,
        'SwapUsed': swap_used,
    }


def should_stop(m):
    return m['MemAvailable'] < MEM_AVAIL_MIN_KIB and m['SwapUsed'] > SWAP_USED_MAX_KIB


def capture_dmesg(target_path):
    r = run(['dmesg', '--time-format', 'iso'])
    if r.returncode != 0:
        r = run(['dmesg'])
    oom_lines = [
        line for line in r.stdout.splitlines()
        if any(k in line.lower() for k in ('out of memory', 'oom-killer', 'killed process'))
    ]
    payload = {
        'utc': now(),
        'exit_code': r.returncode,
        'oom_line_count': len(oom_lines),
        'oom_lines': oom_lines[-20:],
    }
    target_path.write_text(json.dumps(payload, indent=2) + '\n')
    return payload


def verify_gds_hashes():
    sel = json.loads((BASE / 'SoC/reports/m6-l2/soc-T042/selected.json').read_text())
    assert sel['selected_attempt'] == 'd'
    hashes = {}
    for key, expected in sel['final_gds_sha256'].items():
        rel = key.split(':/work/', 1)[1]
        p = BASE / 'SoC' / rel
        with p.open('rb') as f:
            h = hashlib.file_digest(f, 'sha256').hexdigest()
        assert h == expected, f'Hash mismatch for {p}: {h} != {expected}'
        hashes[str(p)] = {'sha256': h, 'size': p.stat().st_size}
    (OUT / 'input-hashes.json').write_text(json.dumps(hashes, indent=2) + '\n')
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default=DEFAULT_NAME)
    parser.add_argument('--lock-fd', type=int, default=None)
    parser.add_argument('--attach-only', action='store_true')
    args = parser.parse_args()

    try:
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
    except AttributeError:
        pass

    lock_path = pathlib.Path.home() / '.openlane.lock'
    if args.lock_fd is not None:
        lock_file = os.fdopen(args.lock_fd, 'a')
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    else:
        lock_file = lock_path.open('a')
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    try:
        name = args.name
        (OUT / 'PID').write_text(f'{os.getpid()}\n')
        (OUT / 'CONTAINER').write_text(f'{name}\n')

        for d in ('reports', 'views', 'tmp', 'home'):
            (OUT / d).mkdir(parents=True, exist_ok=True)
        volare_build = OUT / 'home/.volare/volare/sky130/build'
        volare_build.mkdir(parents=True, exist_ok=True)
        pdk_ver = '0fe599b2afb6708d281543108caf8310912f54af'
        link_path = volare_build / pdk_ver
        if not link_path.exists() and not link_path.is_symlink():
            link_path.symlink_to(pathlib.Path('/pdk/volare/sky130/versions') / pdk_ver)

        verify_gds_hashes()

        m = memory()
        assert not should_stop(m), f'Memory already beyond threshold before start: {m}'

        ins = run(['docker', 'image', 'inspect', IMAGE])
        assert ins.returncode == 0, ins.stdout
        (OUT / 'image-inspect.json').write_text(ins.stdout)

        capture_dmesg(OUT / 'kernel-oom-before.json')
        (OUT / 'GO').write_text(
            f'Authorized detached Magic DRC run for {name} at {now()}\n'
        )

        p = None
        if not args.attach_only:
            ps = run(['docker', 'ps', '--no-trunc'])
            (OUT / 'docker-ps-before.txt').write_text(now() + '\n' + ps.stdout)
            assert ps.returncode == 0 and len(ps.stdout.strip().splitlines()) == 1, ps.stdout

            # Do NOT pass --rm and do NOT pass --memory so container persists for inspect
            # and Magic can use ~24.5 GB RAM + swap.
            cmd = [
                'docker', 'run',
                '--name', name,
                '--network=none',
                '--pull=never',
                '--read-only',
                '--cap-drop=ALL',
                '--security-opt=no-new-privileges',
                '--user', f'{os.getuid()}:{os.getgid()}',
                '-v', str(BASE / 'SoC/openlane/soc/runs/soc-25mhz-T042-d') + ':/input:ro',
                '-v', '/home/quanpham071204/m6-pdk:/pdk:ro',
                '-v', str(OUT) + ':/out:rw',
                '-e', 'HOME=/out/home',
                '-e', 'TMPDIR=/out/tmp',
                '-e', 'PYTHONDONTWRITEBYTECODE=1',
                '-w', '/out',
                IMAGE,
                'python3', '/out/container.py',
            ]
            (OUT / 'docker-command.txt').write_text(shlex.join(cmd) + '\n')

        start = now()
        t0 = time.monotonic()
        stop = None
        inspected = False
        mins = {'MemAvailable': m['MemAvailable'], 'SwapFree': m['SwapFree']}
        max_swap_used = m['SwapUsed']
        last_free = last_print = -100.0
        print('START', start, 'PID', os.getpid(), 'CONTAINER', name, flush=True)

        log_mode = 'a' if args.attach_only else 'w'
        with (OUT / 'container.log').open(log_mode) as log, \
             (OUT / 'memory.jsonl').open(log_mode) as mf, \
             (OUT / 'free-g.log').open(log_mode) as ff:

            if not args.attach_only:
                p = subprocess.Popen(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )

            while True:
                elapsed = time.monotonic() - t0
                m = memory()
                mins['MemAvailable'] = min(mins['MemAvailable'], m['MemAvailable'])
                mins['SwapFree'] = min(mins['SwapFree'], m['SwapFree'])
                max_swap_used = max(max_swap_used, m['SwapUsed'])

                mf.write(
                    json.dumps({'utc': now(), 'elapsed_s': round(elapsed, 3), **m}) + '\n'
                )
                mf.flush()

                if elapsed - last_free >= 10.0:
                    f = run(['free', '-g'])
                    ff.write(now() + '\n' + f.stdout)
                    ff.flush()
                    last_free = elapsed

                if elapsed - last_print >= 30.0:
                    print('HEARTBEAT', round(elapsed, 1), m, flush=True)
                    last_print = elapsed

                if not inspected:
                    i = run(['docker', 'inspect', name])
                    if i.returncode == 0:
                        c = json.loads(i.stdout)[0]
                        if c.get('State', {}).get('Running'):
                            (OUT / 'container-inspect-start.json').write_text(i.stdout)
                            (OUT / 'container-inspect-running.json').write_text(i.stdout)
                            assert c['HostConfig']['NetworkMode'] == 'none'
                            assert c['HostConfig']['ReadonlyRootfs'] is True
                            assert int(c['HostConfig'].get('Memory') or 0) == 0
                            assert {v['Destination']: v['RW'] for v in c['Mounts']} == {
                                '/input': False,
                                '/pdk': False,
                                '/out': True,
                            }
                            inspected = True

                if should_stop(m):
                    stop = {
                        'utc': now(),
                        'memory_kB': m,
                        'threshold_kB': {
                            'MemAvailable_lt': MEM_AVAIL_MIN_KIB,
                            'SwapUsed_gt': SWAP_USED_MAX_KIB,
                        },
                        'reason': (
                            f'MemAvailable ({m["MemAvailable"]} kB) < {MEM_AVAIL_MIN_KIB} kB (1 GiB) '
                            f'AND SwapUsed ({m["SwapUsed"]} kB) > {SWAP_USED_MAX_KIB} kB (14 GiB)'
                        ),
                    }
                    print('RESOURCE_STOP', stop, flush=True)
                    s = run(['docker', 'stop', name])
                    stop.update({
                        'docker_stop_exit': s.returncode,
                        'docker_stop_output': s.stdout,
                    })
                    (OUT / 'resource-stop.json').write_text(json.dumps(stop, indent=2) + '\n')
                    break

                if p is not None:
                    if p.poll() is not None:
                        break
                else:
                    i = run(['docker', 'inspect', name])
                    if i.returncode != 0:
                        (OUT / 'inspect-error.txt').write_text(i.stdout)
                        raise RuntimeError(i.stdout)
                    c = json.loads(i.stdout)[0]
                    if not c.get('State', {}).get('Running'):
                        break

                time.sleep(SAMPLE_INTERVAL_S)

            rc = p.wait() if p is not None else None

        end = now()
        final = run(['docker', 'inspect', name])
        (OUT / 'container-inspect-end.json').write_text(final.stdout)
        c_end = json.loads(final.stdout)[0] if final.returncode == 0 else {}
        state = c_end.get('State', {})

        ps_after = run(['docker', 'ps', '--no-trunc'])
        (OUT / 'docker-ps-after.txt').write_text(end + '\n' + ps_after.stdout)
        oom_after = capture_dmesg(OUT / 'kernel-oom-after.json')

        res = {
            'container_name': name,
            'container_id': c_end.get('Id'),
            'supervisor_pid': os.getpid(),
            'started_utc': state.get('StartedAt') or start,
            'finished_utc': state.get('FinishedAt') or end,
            'elapsed_s': round(time.monotonic() - t0, 3),
            'docker_run_exit': rc if rc is not None else state.get('ExitCode'),
            'container_exit': state.get('ExitCode'),
            'OOMKilled': state.get('OOMKilled'),
            'kernel_oom_after_count': oom_after['oom_line_count'],
            'minimum_memory_kB': mins,
            'maximum_swap_used_kB': max_swap_used,
            'stop_threshold_kB': {
                'MemAvailable_lt': MEM_AVAIL_MIN_KIB,
                'SwapUsed_gt': SWAP_USED_MAX_KIB,
            },
            'resource_stop': stop,
            'inspect_verified': inspected,
        }
        (OUT / 'run-result.json').write_text(json.dumps(res, indent=2) + '\n')
        print('FINISHED', json.dumps(res), flush=True)

        magic_exit_file = OUT / 'magic-exit.json'
        magic_log_file = OUT / 'magic.log'
        if (
            stop is None
            and magic_exit_file.exists()
            and json.loads(magic_exit_file.read_text()).get('exit_code') == 0
            and magic_log_file.exists()
            and 'DRC Checking DONE' in magic_log_file.read_text()
        ):
            cls_run = run([sys.executable, str(OUT / 'classify.py')])
            (OUT / 'classify.log').write_text(cls_run.stdout)
    finally:
        try:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        lock_file.close()


if __name__ == '__main__':
    main()
