"""Serialize H1 containers and stop on the exact C5 host-memory condition."""
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[5]
BASE=ROOT/'SoC/reports/m6-l2/soc-T044-H1'
IMAGE='ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'


def now():
    return datetime.now(timezone.utc).isoformat()


def run(command):
    return subprocess.check_output(command,cwd=ROOT,text=True).strip()


def memory():
    values={line.split(':')[0]:int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines()}
    available=values['MemAvailable']*1024
    swap_used=(values['SwapTotal']-values['SwapFree'])*1024
    return {'utc':now(),'available_bytes':available,'swap_used_bytes':swap_used,
            'stop':available<1024**3 and swap_used>14*1024**3}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--readonly',action='store_true')
    p.add_argument('script',nargs='?')
    args=p.parse_args()
    mode='preflight' if args.readonly else 'soc-T044-H1-1'
    out=BASE/mode if not args.readonly else BASE/'preflight'/Path(args.script).stem
    out.mkdir(parents=True,exist_ok=True)
    lock=(Path.home()/'.openlane.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    containers=run(['docker','ps','-q'])
    assert not containers, f'Existing container(s): {containers}'
    assert subprocess.run(['pgrep','-x','magic'],stdout=subprocess.DEVNULL).returncode==1, 'Magic is already running'
    assert not memory()['stop'], 'C5 memory stop before container'
    raw=BASE/'runtime';raw.mkdir(exist_ok=True)
    if not args.readonly:
        assert run(['git','branch','--show-current'])=='claude/keen-ptolemy-87e1d3'
        assert not run(['git','status','--porcelain','--untracked-files=no']), 'Commit all tracked changes first'
        assert not (out/'started.txt').exists(), 'Consumed tag; no restart permitted'
        assert not (raw/'runs/soc-T044-H1-1').exists(), 'Raw tag already used'
        head=run(['git','rev-parse','HEAD'])
        committed=float(run(['git','show','-s','--format=%ct','HEAD']))
        assert committed < time.time(), 'Committer timestamp is not before start'
        assert (BASE/'allocation.json').exists(), 'Coordinator allocation required'
        allocation=json.loads((BASE/'allocation.json').read_text())
        assert allocation['probe1_authorized'] and allocation['isolated_entry_accepted']
        manifest=json.loads((BASE/'manifest.json').read_text())
        for name,wanted in manifest['files'].items():
            path=Path(name) if name.startswith('/') else ROOT/name
            assert hashlib.sha256(path.read_bytes()).hexdigest()==wanted, name
        for path in (BASE/'source').glob('*'):
            if path.is_file():
                rel=str(path.relative_to(ROOT))
                assert subprocess.check_output(['git','show',f'{head}:{rel}'],cwd=ROOT)==path.read_bytes(), rel
        argv=['python3','/work/reports/m6-l2/soc-T044-H1/source/flow_t044_h1.py',
              '--pdk-root','/pdk','--pdk','sky130A','--scl','sky130_fd_sc_hd','--jobs','4',
              '--run-tag','soc-T044-H1-1','--design-dir','/out', '--condensed',
              '--with-initial-state','/work/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/state_out.json',
              '--from','SoC.T044H1BaselineRCX','--to','OpenROAD.STAPostPNR',
              '/work/reports/m6-l2/soc-T044-H1/source/config-T044-H1-1.json']
    else:
        head=run(['git','rev-parse','HEAD']);committed=None
        argv=([
            'python3','/work/reports/m6-l2/soc-T044-H1/source/'+args.script
        ] if args.script.startswith('validate_') else [
            'openroad','-exit','-python','/work/reports/m6-l2/soc-T044-H1/source/'+args.script])
    name='t044-h1-'+('readonly' if args.readonly else 'probe1')
    cmd=['docker','run','--name',name,'--network=none','--pull=never','--memory=8g',
         '--user',f'{os.getuid()}:{os.getgid()}',
         '-e','NNA_CTS_OVERLAY=0','-e','PYTHONDONTWRITEBYTECODE=1',
         '-v',f'{ROOT}/SoC:/work:ro','-v',f'{Path.home()}/m6-pdk:/pdk:ro',
         '-v',f'{raw}:/out','-v',f'{BASE}/preflight:/work/reports/m6-l2/soc-T044-H1/preflight',
         '-w','/work',IMAGE,*argv]
    info={'head':head,'committer_epoch':committed,'command':cmd,'lock':str(Path.home()/'.openlane.lock'),
          'containers_before':containers,'readonly':args.readonly,'started':now()}
    (out/('invocation.json' if not args.readonly else 'readonly-invocation.json')).write_text(json.dumps(info,indent=2)+'\n')
    if not args.readonly:
        (out/'started.txt').write_text(info['started']+'\n')
    with (out/'kernel-before.txt').open('w') as f:
        kernel_before=subprocess.run(['dmesg'],stdout=f,stderr=subprocess.STDOUT).returncode
    log=out/('console.log' if not args.readonly else 'readonly.log')
    with log.open('w') as f, (out/'memory.jsonl').open('a') as samples, (out/'free-g.log').open('a') as free_log:
        child=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT)
        stopped=False
        while child.poll() is None:
            m=memory();samples.write(json.dumps(m)+'\n');samples.flush()
            free_log.write(m['utc']+'\n');free_log.flush()
            subprocess.run(['free','-g'],stdout=free_log);free_log.flush()
            if m['stop']:
                subprocess.run(['docker','stop','-t','10',name],stdout=f,stderr=subprocess.STDOUT)
                stopped=True
                break
            time.sleep(3)
        rc=child.wait()
    (out/'exit.txt').write_text(str(rc)+'\n')
    (out/'finished.txt').write_text(now()+'\n')
    inspection=subprocess.run(['docker','inspect',name],capture_output=True,text=True)
    (out/'container-inspect.json').write_text(inspection.stdout or inspection.stderr)
    if inspection.returncode==0:
        subprocess.run(['docker','rm',name],check=True,stdout=subprocess.DEVNULL)
    with (out/'kernel-after.txt').open('w') as f:
        kernel_after=subprocess.run(['dmesg'],stdout=f,stderr=subprocess.STDOUT).returncode
    (out/'supervisor-result.json').write_text(json.dumps({'original_exit':rc,'memory_stop':stopped,
        'kernel_before_exit':kernel_before,'kernel_after_exit':kernel_after,'finished':now()},indent=2)+'\n')
    if not args.readonly:
        after_hashes={}
        for filename in manifest['files']:
            path=Path(filename) if filename.startswith('/') else ROOT/filename
            after_hashes[filename]=hashlib.sha256(path.read_bytes()).hexdigest()
        (out/'source-sha256-after.json').write_text(json.dumps(after_hashes,indent=2)+'\n')
        (out/'source-hashes-unchanged.json').write_text(json.dumps({
            'unchanged':after_hashes==manifest['files']},indent=2)+'\n')
    print(mode,'EXIT',rc,'memory_stop',stopped,flush=True)
    raise SystemExit(rc)


if __name__=='__main__':
    main()
