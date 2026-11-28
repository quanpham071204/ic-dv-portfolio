"""Exercise real detached controller/guardian using harmless host processes."""
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
from lifecycle_t045 import alive, identity, write
from supervise_t045 import controller, status


def wait_for(predicate,timeout=8):
    end=time.time()+timeout
    while time.time()<end:
        if predicate():return
        time.sleep(0.03)
    raise AssertionError('Host lifecycle fixture timed out')


def locked(path):
    with Path(path).open('a') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return True
        return False


def run_case(name,controls,action):
    with tempfile.TemporaryDirectory(prefix='t045-lifecycle-') as td:
        tmp=Path(td);out=tmp/'out';lock=tmp/'lock';active=tmp/'active.json'
        p=subprocess.Popen([sys.executable,'-B',__file__,'worker',str(tmp),json.dumps(controls)],
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        try:
            wait_for(lambda:(out/'guardian.json').exists())
            # Start is allowed to race with a pending container create.
            wait_for(lambda:(out/'client.json').exists())
            c=json.loads((out/'controller.json').read_text());g=json.loads((out/'guardian.json').read_text())
            assert c['sid']==c['pid'] and g['sid']==g['pid'] and c['sid']!=g['sid']
            assert status(out)['guardian']['alive_same_process']
            assert locked(lock)
            if action=='kill_controller':
                wait_for(lambda:(out/'fake-container.json').exists())
                p.kill();p.wait()
                assert alive(g) and locked(lock), 'Guardian must inherit flock after controller SIGKILL'
            elif action=='kill_guard':
                wait_for(lambda:(out/'fake-container.json').exists())
                os.kill(g['pid'],signal.SIGKILL)
            elif action in ('TERM','INT'):
                p.send_signal(getattr(signal,'SIG'+action))
            elif action=='lost_heartbeat':
                os.kill(p.pid,signal.SIGSTOP)
            elif action in ('inspect_error','wrong_owner','stop_error'):
                wait_for(lambda:(out/'fake-container.json').exists())
                # Both active object and failed cleanup hold the lock.
                update=json.loads((out/'controls.json').read_text());update[action]=True
                write(out/'controls.json',update)
                p.send_signal(signal.SIGTERM)
                wait_for(lambda:(out/'cleanup-pending.json').exists())
                assert locked(lock) and (out/'fake-container.json').exists()
                update[action]=False;write(out/'controls.json',update)
            wait_for(lambda:(out/'guardian-result.json').exists())
            if action=='lost_heartbeat':os.kill(p.pid,signal.SIGCONT)
            if p.poll() is None:p.wait(timeout=5)
            r=json.loads((out/'guardian-result.json').read_text())
            wait_for(lambda:not locked(lock))
            assert r['container_shutdown_confirmed'] and r['lock_held_through_cleanup']
            assert not (out/'fake-container.json').exists()
            if action=='kill_controller':assert active.exists(), 'Durable recovery marker must survive controller loss'
            return {'passed':True,'host_only':True,'shutdown_confirmed':True,
                'cause':r['cause'],'controller_sid_equals_pid':True,'guardian_sid_equals_pid':True,
                'lock_retained_until_cleanup':True,'status_identity_checked':True}
        finally:
            if p.poll() is None:
                os.kill(p.pid,signal.SIGCONT);p.terminate()
                try:p.wait(timeout=2)
                except subprocess.TimeoutExpired:p.kill();p.wait()
            # Test-only safety cleanup by recorded exact identity, never patterns.
            for n in ('guardian','client'):
                q=out/(n+'.json')
                if q.exists():
                    d=json.loads(q.read_text())
                    if alive(d):os.kill(d['pid'],signal.SIGTERM)


def main():
    results={}
    for name,controls,action in [
        ('normal',{'duration':0.6},'normal'),('controller_TERM',{},'TERM'),('controller_INT',{},'INT'),
        ('controller_SIGKILL',{},'kill_controller'),('guardian_SIGKILL_takeover',{},'kill_guard'),
        ('heartbeat_loss',{},'lost_heartbeat'),('pending_create_TERM',{'create_delay':0.5},'TERM'),
        ('inspect_error_retains_lock',{},'inspect_error'),('wrong_owner_no_stop',{},'wrong_owner'),
        ('stop_error_retains_lock',{},'stop_error'),('C5',{'C5':True},'normal'),
        ('timeout',{'timeout':0.4},'normal'),('disk_error',{'disk_error':True},'normal')]:
        results[name]=run_case(name,controls,action)
    return results


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='worker':
        tmp=Path(sys.argv[2]);controller(tmp/'out',tmp/'lock',tmp/'active.json',{},True,json.loads(sys.argv[3]))
    else:
        r=main();target=Path(__file__).resolve().parent.parent/'offline-gates/lifecycle-regression.json'
        target.write_text(json.dumps({'method':'Real host processes; fake container state; no Docker/EDA',
            'passed':len(r),'cases':r},indent=2)+'\n');print('LIFECYCLE',len(r),'PASS')
