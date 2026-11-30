"""Bounded subprocesses with logs visible while the child is running."""
import os
from pathlib import Path
import subprocess

from fix4_i7b_common import RUNTIME, require


def run_logged(argv, output, label, *, seconds, env=None):
    output = Path(output)
    command = ['timeout', '--signal=TERM', '--kill-after=' + str(RUNTIME['kill_grace_s']) + 's',
               str(seconds) + 's', *argv]
    # Direct descriptors avoid capture_output buffering until process completion.
    with (output / (label + '.stdout.log')).open('wb', buffering=0) as stdout, \
            (output / (label + '.stderr.log')).open('wb', buffering=0) as stderr:
        rc = subprocess.run(command, cwd=output, env=env, stdout=stdout, stderr=stderr,
                            check=False).returncode
    require(rc == 0, f'{label} failed rc={rc} (124/137 means deadline); inspect {output}')


def run_openroad(script, request, output, label, mode, digest, *, seconds=None):
    home = '/out/probe' if Path(output).is_relative_to(Path('/out/probe')) else '/out'
    env = {**os.environ, 'HOME': home, 'TMPDIR': home, 'PYTHONDONTWRITEBYTECODE': '1',
           'PYTHONUNBUFFERED': '1', 'T052_REQUEST': str(request), 'I7B_REQUEST_SHA256': digest}
    run_logged(['stdbuf', '-oL', '-eL', 'openroad', '-exit', '-no_splash',
                '-log', str(Path(output) / (label + '.openroad.log')),
                '-python', str(script), '--odb-mode', mode], output, label,
               seconds=RUNTIME['worker_timeout_s'] if seconds is None else seconds, env=env)
