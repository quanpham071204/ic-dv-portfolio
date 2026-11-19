import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

out = pathlib.Path('/out')
for d in ('reports', 'views', 'tmp', 'home'):
    (out / d).mkdir(parents=True, exist_ok=True)

volare_build = out / 'home/.volare/volare/sky130/build'
volare_build.mkdir(parents=True, exist_ok=True)
pdk_ver = '0fe599b2afb6708d281543108caf8310912f54af'
link_path = volare_build / pdk_ver
target_path = pathlib.Path('/pdk/volare/sky130/versions') / pdk_ver
if not link_path.exists() and not link_path.is_symlink():
    link_path.symlink_to(target_path)

base = pathlib.Path('/nix/store/ss2cw3sxbrwwx9jl0rrppbw4kgcmgi2n-python3-3.11.9-env/lib/python3.11/site-packages/openlane/scripts/magic')
for name in ('drc.tcl', 'wrapper.tcl'):
    p = base / name
    dest = out / ('reference-' + name)
    if p.exists() and not dest.exists():
        shutil.copyfile(p, dest)

print('MAGIC_BINARY', shutil.which('magic'), flush=True)
(out / 'READY').write_text(datetime.datetime.now(datetime.timezone.utc).isoformat() + '\n')
while not (out / 'GO').exists():
    time.sleep(1)

cmd = [
    'magic',
    '-dnull',
    '-noconsole',
    '-rcfile',
    '/pdk/sky130A/libs.tech/magic/sky130A.magicrc',
    '/out/check.tcl',
]
(out / 'magic-command.json').write_text(json.dumps(cmd, indent=2) + '\n')
start = datetime.datetime.now(datetime.timezone.utc).isoformat()
with (out / 'magic.log').open('w') as f:
    code = subprocess.call(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=f,
        stderr=subprocess.STDOUT,
        cwd=out,
    )
(out / 'magic-exit.json').write_text(
    json.dumps(
        {
            'started_utc': start,
            'finished_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'exit_code': code,
        },
        indent=2,
    )
    + '\n'
)
sys.exit(code)
