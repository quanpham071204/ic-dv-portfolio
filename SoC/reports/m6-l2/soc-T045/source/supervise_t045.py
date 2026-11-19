"""One reviewed ECO allocation, detached controller and inherited-lock guardian."""
import argparse
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import uuid
from lifecycle_t045 import identity, alive, write, now, memory, Docker
from manifest_t045 import decision_document_hashes, verify_frozen

ROOT=Path(__file__).resolve().parents[5]
BASE=ROOT/'SoC/reports/m6-l2/soc-T045'
TAG='soc-T045-1'
IMAGE='ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'


def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()


def check_authorization(base=BASE):
    a=json.loads((base/'allocation.json').read_text())
    if a['tag']!=TAG or a['eco_budget']!=1 or a['full_budget']!=0 or a['eco2_authorized']:
        raise ValueError('Invalid ECO 1 allocation')
    if a['execution_blockers'] or a['independent_review']['result']!='PASS_NO_BLOCKERS' or not a['execution_authorized']:
        raise ValueError('T045 blocked: '+repr(a['execution_blockers']))
    if a.get('claude_approval',{}).get('result')!='DUYET_ECO1':
        raise ValueError('Claude execution approval required')
    return a


def preflight():
    allocation=check_authorization()
    assert git('branch','--show-current')=='claude/keen-ptolemy-87e1d3'
    assert not git('status','--porcelain','--untracked-files=no'), 'Commit tracked changes before started'
    assert not (BASE/'runtime'/TAG/'started.txt').exists(), 'Consumed tag'
    assert not (BASE/'runtime/runs'/TAG).exists(), 'Consumed raw tag'
    manifest=json.loads((BASE/'manifest.json').read_text())
    verify_frozen(manifest)
    head=git('rev-parse','HEAD')
    for p in [*BASE.joinpath('source').glob('*'),BASE/'allocation.json',BASE/'manifest.json',
              BASE/'prediction.md',BASE/'selector.json',BASE/'initial-state.json',BASE/'config-soc-T045-1.json']:
        if p.is_file():assert subprocess.check_output(['git','show',head+':'+str(p.relative_to(ROOT))],cwd=ROOT)==p.read_bytes()
    committed=int(git('show','-s','--format=%ct','HEAD'))
    assert committed<time.time(), 'Committer time must precede started; never backdate'
    quota=json.loads((BASE/'runtime/quota.json').read_text())
    age=time.time()-datetime.fromisoformat(quota['checked_at']).timestamp()
    assert 0<=age<=300 and quota['official_source'] and quota['worker_account'] and quota['review_account']
    assert quota['window_remaining_seconds']>=7200 and quota['sufficient_remaining'] is True
    assert datetime.fromisoformat(quota['reset_at']).timestamp()>=time.time()+7200
    assert not memory()['stop'], 'C5 before launch'
    pinned=Path.home()/'m6-pdk/sky130A'
    assert '0fe599b2afb6708d281543108caf8310912f54af' in str(pinned.resolve()), 'Wrong active PDK'
    return {'allocation':allocation,'manifest':manifest,'head':head,'committer_epoch':committed}


def command(owner,raw):
    name='t045-'+owner
    argv=['python3','/work/reports/m6-l2/soc-T045/source/flow_t045.py',
        '--pdk-root','/pdk','--pdk','sky130A','--scl','sky130_fd_sc_hd','--jobs','4',
        '--run-tag',TAG,'--design-dir','/out','--condensed',
        '--with-initial-state','/work/reports/m6-l2/soc-T045/initial-state.json',
        '--from','SoC.T045Parent','--to','OpenROAD.STAPostPNR',
        '/work/reports/m6-l2/soc-T045/config-soc-T045-1.json']
    return name,['docker','run','--name',name,'--label','t045.owner='+owner,
        '--network=none','--pull=never','--memory=8g','--user',f'{os.getuid()}:{os.getgid()}',
        '-e','NNA_CTS_OVERLAY=0','-e','PYTHONDONTWRITEBYTECODE=1',
        '-v',f'{ROOT}/SoC:/work:ro','-v',f'{Path.home()}/m6-pdk:/pdk:ro',
        '-v',f'{raw}:/out:rw','-w','/work',IMAGE,*argv]


def record_invocation(out,plan):
    write(Path(out)/'invocation.json',{'tag':TAG,'head':plan['head'],
        'started':plan['started'],'committer_epoch':plan['committer_epoch'],
        'decision_document_hashes':decision_document_hashes(ROOT)})


def controller(out,lock_path,active_path,plan_info,host=False,controls=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    lock=open(lock_path,'a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    # A stale durable marker requires owner/CID reconciliation under this lock.
    if Path(active_path).exists():raise ValueError('Unreconciled active owner: '+str(active_path))
    owner=uuid.uuid4().hex
    if not host:
        assert not subprocess.check_output(['docker','ps','-q'],text=True).strip(), 'Another container is active'
        assert subprocess.run(['pgrep','-x','magic'],stdout=subprocess.DEVNULL).returncode==1
        name,cmd=command(owner,BASE/'runtime')
    else:name='host-'+owner;cmd=[]
    plan={**plan_info,'owner':owner,'name':name,'command':cmd,'supervisor':identity(),
          'heartbeat_timeout':0.5 if host else 15,'deadline':time.time()+(controls or {}).get('timeout',7200),
          'tag':TAG,'started':now(),'lock':str(lock_path),'host_fixture':host}
    assert plan_info.get('committer_epoch',0)<datetime.fromisoformat(plan['started']).timestamp()
    write(active_path,{'owner':owner,'out':str(out),'supervisor':plan['supervisor']})
    write(out/'plan.json',plan)
    if host:write(out/'controls.json',controls or {})
    else:
        record_invocation(out,plan)
        (out/'started.txt').write_text(plan['started']+'\n')
        write(out/'input-manifest-before-run.json',plan_info['manifest'])
        with (out/'kernel-before.txt').open('w') as f:
            plan['kernel_before_exit']=subprocess.run(['dmesg'],stdout=f,stderr=subprocess.STDOUT).returncode
        write(out/'plan.json',plan)
    received=[]
    for signum in (signal.SIGTERM,signal.SIGINT):signal.signal(signum,lambda s,f:received.append(s))
    (out/'heartbeat').touch()
    def start_guard(recovery=False):
        args=[sys.executable,str(Path(__file__).with_name('lifecycle_t045.py')),'guard',str(out),str(lock.fileno())]
        if host:args.append('--host-fixture')
        if recovery:args.append('--cleanup-only')
        return subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
            stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(lock.fileno(),))
    guard=start_guard()
    with (out/'controller.json').open('w') as f:json.dump({**identity(),'owner':owner},f)
    while guard.poll() is None or not (out/'guardian-result.json').exists():
        if not received:(out/'heartbeat').touch()
        elif guard.poll() is None:
            guard.send_signal(signal.SIGTERM)
            received.clear();received.append(0)
        if guard.poll() is not None and not (out/'guardian-result.json').exists():
            # Recovery holds the same open-file-description; never unlock here.
            guard=start_guard(recovery=True)
        time.sleep(0.05 if host else 3)
    result=json.loads((out/'guardian-result.json').read_text())
    assert result['owner']==owner and result['container_shutdown_confirmed']
    # Guardian may finish after controller SIGKILL; a later launcher must
    # reconcile this durable marker against plan/guardian/client identities.
    Path(active_path).unlink()
    result['supervisor_exit']=0 if result['original_exit']==0 and not result['cause'] else 1
    if not host:
        with (out/'kernel-after.txt').open('w') as f:
            result['kernel_after_exit']=subprocess.run(['dmesg'],stdout=f,stderr=subprocess.STDOUT).returncode
        result['kernel_before_exit']=plan['kernel_before_exit']
        result['kernel_oom_status']='CHECK_SAVED_LOGS' if result['kernel_before_exit']==result['kernel_after_exit']==0 else 'CHUA_KIEM'
        changed=[]
        for n,wanted in plan_info['manifest']['files'].items():
            p=Path(n) if n.startswith('/') else ROOT/n
            try:
                with p.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
            except OSError:actual=None
            if actual!=wanted:changed.append(n)
        result['changed_inputs']=changed
        if changed:result['supervisor_exit']=1
        result['supervisor_finished']=now()
        (out/'finished.txt').write_text(result['supervisor_finished']+'\n')
        (out/'flow-exit.txt').write_text(str(result['original_exit'])+'\n')
        (out/'supervisor-exit.txt').write_text(str(result['supervisor_exit'])+'\n')
    write(out/'supervisor-result.json',result)
    lock.close()
    return result


def status(out):
    result={}
    for name in ('controller','guardian','client'):
        p=Path(out)/(name+'.json')
        if p.exists():
            record=json.loads(p.read_text());result[name]={**record,'alive_same_process':alive(record)}
    p=Path(out)/'guardian-result.json'
    if p.exists():result['guardian_result']=json.loads(p.read_text())
    return result


def reconcile():
    """Cleanup only, never start an ECO or infer absence from daemon failure."""
    active=Path.home()/'.openlane-t045-active.json'
    with (Path.home()/'.openlane.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        record=json.loads(active.read_text());out=Path(record['out'])
        plan=json.loads((out/'plan.json').read_text())
        assert plan['owner']==record['owner']
        for name in ('controller','guardian','client'):
            p=out/(name+'.json')
            assert not p.exists() or not alive(json.loads(p.read_text())), 'Owned process still alive'
        backend=Docker(plan,out,lock.fileno());d=backend.inspect()
        if d and d['active']:
            backend.stop(d);d=backend.inspect()
        assert d is None or not d['active'], 'Cleanup unconfirmed; retain active marker'
        if d:backend.remove(d)
        assert backend.inspect() is None
        write(out/'reconciled.json',{'owner':plan['owner'],'utc':now(),'shutdown_confirmed':True})
        active.unlink()


def main():
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--status',action='store_true')
    p.add_argument('--reconcile',action='store_true');a=p.parse_args()
    if a.reconcile:reconcile();return
    if a.status:print(json.dumps(status(BASE/'runtime'/TAG),indent=2));return
    info=preflight()
    if a.check:print('T045_PREFLIGHT_PASS');return
    assert os.getsid(0)==os.getpid(), 'Use run_t045.sh --launch (setsid)'
    result=controller(BASE/'runtime'/TAG,Path.home()/'.openlane.lock',Path.home()/'.openlane-t045-active.json',info)
    from collect_t045 import collect
    collection=collect(BASE/'runtime'/TAG,BASE/'runtime/runs'/TAG)
    raise SystemExit(max(result['supervisor_exit'],collection['collector_exit']))


if __name__=='__main__':main()
