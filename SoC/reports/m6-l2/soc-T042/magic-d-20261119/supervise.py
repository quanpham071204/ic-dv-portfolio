#!/usr/bin/env python3
"""Preflight verifier and detached launcher for T042-d Magic DRC (2026-11-19).

Verifies:
  1. Git branch claude/keen-ptolemy-87e1d3, clean tracked tree, committer time < now.
  2. GDS SHA-256 matches SoC/reports/m6-l2/soc-T042/selected.json.
  3. docker ps is empty and free -g / /proc/meminfo are below stop threshold.
  4. Acquires flock on ~/.openlane.lock, spawns monitor.py in a new session (setsid),
     passes the open lock file descriptor to monitor.py so the lock is held without gap
     for the entire lifetime of the container, writes CONTAINER and PID, waits until
     the container is confirmed running, and exits immediately without waiting for Magic.
"""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
import pathlib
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


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def run(args, cwd=None):
    return subprocess.run(
        args, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )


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


def preflight(name=DEFAULT_NAME, require_docker=True):
    br = run(['git', 'branch', '--show-current'], cwd=BASE)
    assert br.returncode == 0 and br.stdout.strip() == 'claude/keen-ptolemy-87e1d3', br.stdout

    st = run(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=BASE)
    assert st.returncode == 0 and not st.stdout.strip(), (
        f'Uncommitted tracked changes:\n{st.stdout}'
    )

    ct = run(['git', 'show', '-s', '--format=%ct', 'HEAD'], cwd=BASE)
    assert ct.returncode == 0, ct.stdout
    committer_epoch = int(ct.stdout.strip())
    now_epoch = time.time()
    assert committer_epoch < now_epoch, (
        f'Committer time {committer_epoch} must precede launch time {now_epoch}'
    )

    sel_path = BASE / 'SoC/reports/m6-l2/soc-T042/selected.json'
    sel = json.loads(sel_path.read_text())
    assert sel['selected_attempt'] == 'd'
    gds_hashes = {}
    for key, expected in sel['final_gds_sha256'].items():
        rel = key.split(':/work/', 1)[1]
        p = BASE / 'SoC' / rel
        with p.open('rb') as f:
            h = hashlib.file_digest(f, 'sha256').hexdigest()
        assert h == expected, f'GDS hash mismatch for {p}: {h} != {expected}'
        gds_hashes[str(p)] = {'sha256': h, 'size': p.stat().st_size}

    m = memory()
    assert not (
        m['MemAvailable'] < MEM_AVAIL_MIN_KIB and m['SwapUsed'] > SWAP_USED_MAX_KIB
    ), f'Memory already violates threshold: {m}'

    free_out = run(['free', '-g'])
    assert free_out.returncode == 0, free_out.stdout

    docker_info = {'checked': False}
    if require_docker:
        ps = run(['docker', 'ps', '--no-trunc'])
        assert ps.returncode == 0, ps.stdout
        lines = ps.stdout.strip().splitlines()
        assert len(lines) == 1, f'docker ps is not empty:\n{ps.stdout}'

        existing = run(['docker', 'inspect', name])
        assert existing.returncode != 0, (
            f'Container {name} already exists; pick a unique name or do not reuse'
        )

        img = run(['docker', 'image', 'inspect', IMAGE])
        assert img.returncode == 0, img.stdout
        docker_info = {'checked': True, 'docker_ps_lines': len(lines)}

    return {
        'utc': now(),
        'git_head': run(['git', 'rev-parse', 'HEAD'], cwd=BASE).stdout.strip(),
        'committer_epoch': committer_epoch,
        'launch_epoch': now_epoch,
        'memory_kB': m,
        'free_g': free_out.stdout,
        'gds_hashes': gds_hashes,
        'docker': docker_info,
    }


def launch(name=DEFAULT_NAME):
    assert not (OUT / 'CONTAINER').exists(), f'{OUT / "CONTAINER"} already exists'
    info = preflight(name=name, require_docker=True)

    lock_path = pathlib.Path.home() / '.openlane.lock'
    lock_file = lock_path.open('a')
    fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    (OUT / 'preflight.json').write_text(json.dumps(info, indent=2) + '\n')
    (OUT / 'CONTAINER').write_text(f'{name}\n')

    daemon_log = (OUT / 'supervise-daemon.log').open('w')
    proc = subprocess.Popen(
        [
            sys.executable,
            str(OUT / 'monitor.py'),
            '--name', name,
            '--lock-fd', str(lock_file.fileno()),
        ],
        stdin=subprocess.DEVNULL,
        stdout=daemon_log,
        stderr=subprocess.STDOUT,
        cwd=OUT,
        start_new_session=True,
        pass_fds=(lock_file.fileno(),),
    )
    (OUT / 'PID').write_text(f'{proc.pid}\n')

    # Wait briefly until container is up in docker ps, then exit while monitor continues detached.
    deadline = time.monotonic() + 30.0
    running = False
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(
                f'Monitor exited early with code {proc.returncode}; see supervise-daemon.log'
            )
        ps = run(['docker', 'ps', '--format', '{{.Names}}'])
        if (
            ps.returncode == 0
            and name in ps.stdout.splitlines()
            and (OUT / 'container-inspect-running.json').is_file()
            and (OUT / 'magic-command.json').is_file()
        ):
            running = True
            break
        time.sleep(0.5)

    # Close parent descriptor; detached child retains the open file description and flock.
    lock_file.close()
    daemon_log.close()

    assert running, f'Container {name} did not appear in docker ps within 30s'
    print(
        json.dumps(
            {
                'status': 'LAUNCHED_DETACHED',
                'container': name,
                'supervisor_pid': proc.pid,
                'utc': now(),
            }
        ),
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default=DEFAULT_NAME)
    parser.add_argument('--check-only', action='store_true')
    parser.add_argument('--no-docker-check', action='store_true')
    args = parser.parse_args()

    if args.check_only:
        info = preflight(name=args.name, require_docker=not args.no_docker_check)
        print(json.dumps(info, indent=2))
        return

    launch(name=args.name)


if __name__ == '__main__':
    main()
