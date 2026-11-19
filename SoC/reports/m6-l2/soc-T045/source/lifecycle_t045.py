"""Detached owner guardian. All processes inherit the same flock description."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def now():return datetime.now(timezone.utc).isoformat()


def identity(pid=None):
    pid=os.getpid() if pid is None else int(pid)
    stat=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
    return {'pid':pid,'start_ticks':stat[19],'state':stat[0],
            'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            'pgid':os.getpgid(pid),'sid':os.getsid(pid)}


def alive(record):
    try:
        cur=identity(record['pid'])
        return cur['start_ticks']==record['start_ticks'] and cur['boot_id']==record['boot_id'] and cur['state']!='Z'
    except (OSError,KeyError,ProcessLookupError):return False


def write(path,value):
    path=Path(path);temporary=path.with_suffix(path.suffix+'.tmp')
    with temporary.open('w') as f:
        json.dump(value,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    temporary.replace(path)


def memory():
    values={s.split(':')[0]:int(s.split()[1])*1024 for s in Path('/proc/meminfo').read_text().splitlines()}
    available=values['MemAvailable'];swap=values['SwapTotal']-values['SwapFree']
    return {'utc':now(),'available_bytes':available,'swap_used_bytes':swap,
            'stop':available<1024**3 and swap>14*1024**3}


class Docker:
    def __init__(self,plan,out,fd):self.plan=plan;self.out=out;self.fd=fd

    def command(self,args):
        r=subprocess.run(['docker',*args],capture_output=True,text=True,timeout=30,pass_fds=(self.fd,))
        if r.returncode:raise RuntimeError('Docker command failed: '+repr(args)+' '+r.stderr)
        return r.stdout

    def launch(self):return self.plan['command']

    def inspect(self):
        # Listing must succeed; an inspect/daemon error never means absence.
        ids=self.command(['ps','-aq','--no-trunc','--filter',f"name=^/{self.plan['name']}$"]).split()
        if not ids:return None
        if len(ids)!=1:raise RuntimeError('Ambiguous container')
        d=json.loads(self.command(['inspect',ids[0]]))[0]
        if d['Config'].get('Labels',{}).get('t045.owner')!=self.plan['owner']:
            raise RuntimeError('Wrong container owner; lock retained')
        write(self.out/'container-inspect.json',d)
        write(self.out/'container-id.json',{'id':d['Id'],'owner':self.plan['owner']})
        return {'id':d['Id'],'active':d['State']['Running'] or d['State'].get('Restarting',False),
                'status':d['State']['Status']}

    def stop(self,d):self.command(['stop','-t','10',d['id']])
    def remove(self,d):self.command(['rm',d['id']])


class HostFixture:
    """Harmless local state machine, available only through regression fixtures."""
    def __init__(self,plan,out,fd):self.plan=plan;self.out=out
    def launch(self):
        # The dummy child writes its owned state before sleeping; never EDA.
        return [sys.executable,str(Path(__file__).resolve()),'fake-child',str(self.out)]
    def inspect(self):
        controls=json.loads((self.out/'controls.json').read_text())
        if controls.get('inspect_error'):raise RuntimeError('fixture inspect failure')
        p=self.out/'fake-container.json'
        if not p.exists():return None
        d=json.loads(p.read_text())
        if controls.get('wrong_owner') or d['owner']!=self.plan['owner']:raise RuntimeError('fixture wrong owner')
        return d
    def stop(self,d):
        controls=json.loads((self.out/'controls.json').read_text())
        if controls.get('stop_error'):raise RuntimeError('fixture stop failure')
        if alive(d['process']):os.kill(d['process']['pid'],signal.SIGTERM)
    def remove(self,d):
        if d['active']:raise RuntimeError('fixture still active')
        (self.out/'fake-container.json').unlink()


def guard(out,fd,host=False,cleanup_only=False):
    out=Path(out);plan=json.loads((out/'plan.json').read_text())
    backend=(HostFixture if host else Docker)(plan,out,fd)
    # Inherited fd: no second open or independent flock acquisition here.
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    write(out/'guardian.json',{**identity(),'owner':plan['owner'],'started':now(),'lock_fd':fd})
    received=[]
    for signum in (signal.SIGTERM,signal.SIGINT):signal.signal(signum,lambda s,f:received.append(s))
    child=None;child_record=None;rc=None;cause='RECOVERY' if cleanup_only else None
    interval=0.05 if host else 3
    telemetry_failed=False
    with (out/'console.log').open('a') as log:
        if not cleanup_only:
            # The active marker is durable before any client can create.
            write(out/'client-pending.json',{'owner':plan['owner'],'utc':now()})
            child=subprocess.Popen(backend.launch(),stdin=subprocess.DEVNULL,stdout=log,
                stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(fd,))
            child_record=identity(child.pid)
            write(out/'client.json',child_record)
        elif (out/'client.json').exists():child_record=json.loads((out/'client.json').read_text())
        while True:
            try:
                m=memory()
                if host and (out/'controls.json').exists():
                    controls=json.loads((out/'controls.json').read_text())
                    if controls.get('C5'):m['stop']=True
                    if controls.get('disk_error'):raise OSError('fixture full disk')
                with (out/'memory.jsonl').open('a') as f:f.write(json.dumps(m)+'\n');f.flush()
                if m['stop']:cause='C5_MEMORY_STOP'
                if received:cause='SIGNAL_'+str(received[0])
                heartbeat=(out/'heartbeat').stat().st_mtime
                if not alive(plan['supervisor']) or time.time()-heartbeat>plan['heartbeat_timeout']:
                    cause='SUPERVISOR_LOST'
                if time.time()>plan['deadline']:cause='TIMEOUT'
            except Exception as exc:
                telemetry_failed=True;cause='TELEMETRY_ERROR: '+repr(exc)
            if child is not None:
                rc=child.poll();client_alive=rc is None
            else:client_alive=alive(child_record) if child_record else False
            try:
                d=backend.inspect()
                if cause or not client_alive:
                    if d and d['active']:
                        backend.stop(d)
                    elif client_alive:
                        # A pending create/start may still complete. Keep fd;
                        # do not infer shutdown from a temporary absent object.
                        if d and d['status'] in ('exited','dead') and child is not None:
                            child.terminate()
                    else:
                        # No client can issue a later create/start. Reinspect.
                        d=backend.inspect()
                        if d and d['active']:continue
                        if d:backend.remove(d)
                        if backend.inspect() is not None:raise RuntimeError('Container removal not confirmed')
                        write(out/'guardian-result.json',{'owner':plan['owner'],'finished':now(),
                            'original_exit':rc,'cause':cause,'telemetry_failed':telemetry_failed,
                            'container_shutdown_confirmed':True,'lock_held_through_cleanup':True})
                        return
            except Exception as exc:
                # On disk or daemon failure continue monitoring/cleanup with fd.
                try:write(out/'cleanup-pending.json',{'utc':now(),'error':repr(exc),'lock_retained':True})
                except OSError:pass
            time.sleep(interval)


def fake_child(out):
    out=Path(out);plan=json.loads((out/'plan.json').read_text())
    controls=json.loads((out/'controls.json').read_text())
    time.sleep(controls.get('create_delay',0))
    d={'id':plan['owner'],'owner':plan['owner'],'active':True,'status':'running','process':identity()}
    write(out/'fake-container.json',d)
    stop=[]
    signal.signal(signal.SIGTERM,lambda s,f:stop.append(s))
    end=time.time()+controls.get('duration',20)
    while time.time()<end and not stop:time.sleep(0.02)
    d.update(active=False,status='exited');write(out/'fake-container.json',d)


if __name__=='__main__':
    if sys.argv[1]=='fake-child':fake_child(sys.argv[2])
    else:
        p=argparse.ArgumentParser();p.add_argument('mode',choices=['guard']);p.add_argument('out');p.add_argument('fd',type=int)
        p.add_argument('--host-fixture',action='store_true');p.add_argument('--cleanup-only',action='store_true')
        a=p.parse_args();guard(a.out,a.fd,a.host_fixture,a.cleanup_only)
