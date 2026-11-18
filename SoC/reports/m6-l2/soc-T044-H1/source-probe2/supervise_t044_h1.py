"""Serialize H1 containers and stop on the exact C5 host-memory condition."""
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time
import uuid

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


def supervise_container(cmd,name,owner,out,log_name='console.log'):
    """Return only after our container is confirmed stopped (or never created).

    The caller owns the flock throughout this function. If Docker cannot
    confirm shutdown, keep retrying with the lock held, including on signals.
    SIGKILL/host loss cannot be handled by a Python supervisor.
    """
    child=None
    rc=None
    stopped=False
    cause=None
    confirmed=False
    received=[]
    cleanup_errors=[]
    telemetry_errors=[]
    def interrupted(signum,frame):
        if not received:
            received.append(signum)
    handlers={s:signal.signal(s,interrupted) for s in (signal.SIGTERM,signal.SIGINT)}
    def cleanup_evidence(filename,value):
        try:
            (out/filename).write_text(value)
        except OSError as exc:
            # A full disk must not abort shutdown and release a live lock.
            telemetry_errors.append(f'{filename}: {exc}')
    def inspect_owned():
        inspection=subprocess.run(['docker','inspect',name],capture_output=True,text=True,timeout=20)
        cleanup_evidence('container-inspect.json',inspection.stdout or inspection.stderr)
        if inspection.returncode:
            # An inspect error alone does not prove absence (daemon may be down).
            listed=subprocess.run(['docker','ps','-aq','--no-trunc','--filter',f'name=^/{name}$'],
                                  capture_output=True,text=True,timeout=20)
            if listed.returncode or listed.stdout.strip():
                raise RuntimeError('Cannot confirm container state: '+inspection.stderr)
            return None
        data=json.loads(inspection.stdout)[0]
        if data['Config'].get('Labels',{}).get('t044.h1.owner')!=owner:
            raise RuntimeError('Container ownership mismatch; refusing stop/remove')
        return data
    try:
        with (out/log_name).open('w') as log, (out/'memory.jsonl').open('a') as samples, (out/'free-g.log').open('a') as free_log:
            try:
                # A separate session keeps terminal SIGINT from killing the
                # docker client during create/start before cleanup can inspect.
                if received:
                    raise InterruptedError('Signal before launch')
                child=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                while child.poll() is None:
                    if received:
                        break
                    m=memory();samples.write(json.dumps(m)+'\n');samples.flush()
                    free_log.write(m['utc']+'\n');free_log.flush()
                    subprocess.run(['free','-g'],stdout=free_log);free_log.flush()
                    if m['stop']:
                        stopped=True
                        cause='C5_MEMORY_STOP'
                        break
                    time.sleep(3)
            except BaseException as exc:
                cause=f'{type(exc).__name__}: {exc}'
            finally:
                # Do not terminate an in-flight docker run and infer that the
                # daemon stopped. Poll until creation finishes, stopping only
                # the uniquely named/labelled container belonging to this run.
                while True:
                    try:
                        data=inspect_owned()
                        active=data is not None and (data['State']['Running'] or data['State'].get('Restarting',False))
                        if active:
                            subprocess.run(['docker','stop','-t','10',data['Id']],
                                           stdout=log,stderr=subprocess.STDOUT,timeout=25,check=True)
                            continue
                        if child is not None and child.poll() is None:
                            if data is None or data['State'].get('Status') not in ('exited','dead'):
                                # A created container may still be awaiting the
                                # client's start request. Never kill that client
                                # and mistake Running=false for completed launch.
                                time.sleep(1)
                                continue
                            # Container is stopped; only its client may hang.
                            try:
                                child.wait(timeout=5)
                            except subprocess.TimeoutExpired:
                                child.terminate()
                                child.wait(timeout=5)
                            continue
                        rc=child.wait() if child is not None else None
                        # A finished client cannot issue a later create/start.
                        # Confirm state again before removing/releasing flock.
                        data=inspect_owned()
                        if data is not None:
                            if data['State']['Running'] or data['State'].get('Restarting',False):
                                continue
                            subprocess.run(['docker','rm',data['Id']],check=True,
                                           stdout=log,stderr=subprocess.STDOUT,timeout=20)
                        confirmed=True
                        break
                    except Exception as exc:
                        cleanup_errors.append(f'{type(exc).__name__}: {exc}')
                        cleanup_evidence('cleanup-pending.json',json.dumps({
                            'utc':now(),'lock_retained':True,'cause':cause,'signals':received,
                            'errors':cleanup_errors},indent=2)+'\n')
                        time.sleep(3)
    finally:
        finished=now()
        if received:
            cause=f'SIGNAL_{signal.Signals(received[0]).name}'
        exit_code=128+received[0] if received else (1 if cause or stopped or telemetry_errors else (rc if rc is not None else 1))
        result={'original_exit':rc,'supervisor_exit':exit_code,'memory_stop':stopped,
                'cause':cause,'signal':received[0] if received else None,
                'cleanup_errors':cleanup_errors,'telemetry_errors':telemetry_errors,
                'container_shutdown_confirmed':confirmed,'finished':finished}
        (out/'exit.txt').write_text((str(rc) if rc is not None else 'NOT_LAUNCHED')+'\n')
        (out/'finished.txt').write_text(finished+'\n')
        (out/'supervisor-result.json').write_text(json.dumps(result,indent=2)+'\n')
        for signum,handler in handlers.items():
            signal.signal(signum,handler)
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--readonly',action='store_true')
    p.add_argument('script',nargs='?')
    args=p.parse_args()
    mode='preflight' if args.readonly else 'soc-T044-H1-2'
    if not args.readonly:
        allocation=json.loads((BASE/'probe2/allocation.json').read_text())
        assert allocation['probe2_authorized'] and allocation['isolated_entry_accepted']
        assert not allocation.get('execution_blockers'), allocation['execution_blockers']
        assert allocation.get('c7_review',{}).get('result')=='PASS_NO_BLOCKERS', 'Independent C7 re-review required'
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
        assert not (raw/'runs/soc-T044-H1-2').exists(), 'Raw tag already used'
        head=run(['git','rev-parse','HEAD'])
        committed=float(run(['git','show','-s','--format=%ct','HEAD']))
        assert committed < time.time(), 'Committer timestamp is not before start'
        assert (BASE/'probe2/allocation.json').exists(), 'Coordinator allocation required'
        allocation=json.loads((BASE/'probe2/allocation.json').read_text())
        assert allocation['probe2_authorized'] and allocation['isolated_entry_accepted']
        manifest=json.loads((BASE/'probe2/manifest.json').read_text())
        for name,wanted in manifest['files'].items():
            path=Path(name) if name.startswith('/') else ROOT/name
            assert hashlib.sha256(path.read_bytes()).hexdigest()==wanted, name
        for path in [*(BASE/'source-probe2').glob('*'),*(BASE/'probe2').glob('*')]:
            if path.is_file():
                rel=str(path.relative_to(ROOT))
                assert subprocess.check_output(['git','show',f'{head}:{rel}'],cwd=ROOT)==path.read_bytes(), rel
        argv=['python3','/work/reports/m6-l2/soc-T044-H1/source-probe2/flow_t044_h1.py',
              '--pdk-root','/pdk','--pdk','sky130A','--scl','sky130_fd_sc_hd','--jobs','4',
              '--run-tag','soc-T044-H1-2','--design-dir','/out', '--condensed',
              '--with-initial-state','/work/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/state_out.json',
              '--from','SoC.T044H1BaselineRCX','--to','OpenROAD.STAPostPNR',
              '/work/reports/m6-l2/soc-T044-H1/source-probe2/config-T044-H1-2.json']
    else:
        head=run(['git','rev-parse','HEAD']);committed=None
        argv=([
            'python3','/work/reports/m6-l2/soc-T044-H1/source-probe2/'+args.script
        ] if args.script.startswith('validate_') else [
            'openroad','-exit','-python','/work/reports/m6-l2/soc-T044-H1/source-probe2/'+args.script])
    owner=uuid.uuid4().hex
    name='t044-h1-'+('readonly' if args.readonly else 'probe2')+'-'+owner
    cmd=['docker','run','--name',name,'--label',f't044.h1.owner={owner}','--network=none','--pull=never','--memory=8g',
         '--user',f'{os.getuid()}:{os.getgid()}',
         '-e','NNA_CTS_OVERLAY=0','-e','PYTHONDONTWRITEBYTECODE=1',
         '-v',f'{ROOT}/SoC:/work:ro','-v',f'{Path.home()}/m6-pdk:/pdk:ro',
         '-v',f'{raw}:/out','-v',f'{BASE}/preflight:/work/reports/m6-l2/soc-T044-H1/preflight',
         '-w','/work',IMAGE,*argv]
    info={'head':head,'committer_epoch':committed,'command':cmd,'container_owner':owner,'lock':str(Path.home()/'.openlane.lock'),
          'tag':'soc-T044-H1-2' if not args.readonly else None,'role':'Probe 2 only' if not args.readonly else 'readonly',
          'containers_before':containers,'readonly':args.readonly,'started':now()}
    (out/('invocation.json' if not args.readonly else 'readonly-invocation.json')).write_text(json.dumps(info,indent=2)+'\n')
    if not args.readonly:
        (out/'input-manifest-before-run.json').write_text(json.dumps(manifest,indent=2)+'\n')
        (out/'started.txt').write_text(info['started']+'\n')
    with (out/'kernel-before.txt').open('w') as f:
        kernel_before=subprocess.run(['dmesg'],stdout=f,stderr=subprocess.STDOUT).returncode
    result=supervise_container(cmd,name,owner,out,'readonly.log' if args.readonly else 'console.log')
    with (out/'kernel-after.txt').open('w') as f:
        kernel_after=subprocess.run(['dmesg'],stdout=f,stderr=subprocess.STDOUT).returncode
    result.update(kernel_before_exit=kernel_before,kernel_after_exit=kernel_after)
    if not args.readonly:
        after_hashes={}
        for filename in manifest['files']:
            path=Path(filename) if filename.startswith('/') else ROOT/filename
            after_hashes[filename]=hashlib.sha256(path.read_bytes()).hexdigest()
        (out/'source-sha256-after.json').write_text(json.dumps(after_hashes,indent=2)+'\n')
        (out/'source-hashes-unchanged.json').write_text(json.dumps({
            'unchanged':after_hashes==manifest['files']},indent=2)+'\n')
        if after_hashes!=manifest['files']:
            result['supervisor_exit']=1
            result['source_hashes_unchanged']=False
    (out/'supervisor-result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(mode,'EXIT',result['supervisor_exit'],'memory_stop',result['memory_stop'],flush=True)
    raise SystemExit(result['supervisor_exit'])


if __name__=='__main__':
    main()
