import datetime, json, os, pathlib, subprocess
root = pathlib.Path('/home/quanpham071204/soc-teleport')
out = root / 'SoC/reports/m6-l2/soc-T040'
run = root / 'SoC/openlane/soc/runs/soc-25mhz-T040'
if run.exists():
    raise SystemExit('Refusing to reuse soc-25mhz-T040')
env = os.environ.copy()
env['NNA_PDK_ROOT'] = str(pathlib.Path.home() / 'm6-pdk')
env['NNA_CTS_OVERLAY'] = '0'
def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
(out/'started.txt').write_text(now()+'\n')
with (out/'dmesg-before.txt').open('w') as f:
    subprocess.run(['dmesg', '--ctime'],stdout=f,stderr=subprocess.STDOUT)
with (out/'console.log').open('w') as f:
    result = subprocess.run(['bash','SoC/openlane/soc/run_t040.sh',
                             '--run-tag','soc-25mhz-T040','--condensed'],
                            cwd=root, env=env, stdout=f,stderr=subprocess.STDOUT)
(out/'exit.txt').write_text(str(result.returncode)+'\n')
(out/'finished.txt').write_text(now()+'\n')
with (out/'dmesg-after.txt').open('w') as f:
    subprocess.run(['dmesg','--ctime'],stdout=f,stderr=subprocess.STDOUT)
