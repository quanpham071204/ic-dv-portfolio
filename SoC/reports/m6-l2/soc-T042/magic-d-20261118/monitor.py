import pathlib,subprocess,json,time,datetime,os,sys,shlex
out=pathlib.Path(__file__).resolve().parent
base=out.parents[4]
assert (base/'AI/AGENTS.md').is_file(),base
name='t042-magic-d-20261118'
image='ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def run(args): return subprocess.run(args,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
def memory():
    d={}
    for line in pathlib.Path('/proc/meminfo').read_text().splitlines():
        key,value=line.split(':',1);d[key]=int(value.strip().split()[0])
    return {k:d[k] for k in ('MemAvailable','SwapTotal','SwapFree')}
def low(m): return m['MemAvailable']<1048576 or (m['SwapTotal']>0 and m['SwapFree']==0)
ps=run(['docker','ps','--no-trunc'])
(out/'docker-ps-before.txt').write_text(now()+'\n'+ps.stdout)
assert ps.returncode==0 and len(ps.stdout.strip().splitlines())==1,ps.stdout
m=memory();assert not low(m),m
ins=run(['docker','image','inspect',image]);assert ins.returncode==0,ins.stdout
(out/'image-inspect.json').write_text(ins.stdout)
cmd=['docker','run','--name',name,'--network=none','--pull=never','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--user',f'{os.getuid()}:{os.getgid()}',
     '-v',str(base/'SoC/openlane/soc/runs/soc-25mhz-T042-d')+':/input:ro',
     '-v','/home/quanpham071204/m6-pdk:/pdk:ro','-v',str(out)+':/out:rw',
     '-e','HOME=/out/home','-e','TMPDIR=/out/tmp','-e','PYTHONDONTWRITEBYTECODE=1','-w','/out',image,'python3','/out/container.py']
cmd=['docker','start','-a',name]
(out/'docker-command.txt').write_text(shlex.join(cmd)+'\n')
start=now();t0=time.monotonic();stop=None;inspected=False;mins=m.copy();last_free=last_print=-100
print('START',start,flush=True)
with (out/'container.log').open('w') as log,(out/'memory.jsonl').open('w') as mf,(out/'free-g.log').open('w') as ff:
    p=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
    while p.poll() is None:
        elapsed=time.monotonic()-t0;m=memory()
        mins['MemAvailable']=min(mins['MemAvailable'],m['MemAvailable']);mins['SwapFree']=min(mins['SwapFree'],m['SwapFree'])
        mf.write(json.dumps({'utc':now(),'elapsed_s':round(elapsed,3),**m})+'\n');mf.flush()
        if elapsed-last_free>=10:
            f=run(['free','-g']);ff.write(now()+'\n'+f.stdout);ff.flush();last_free=elapsed
        if elapsed-last_print>=30:
            print('HEARTBEAT',round(elapsed,1),m,flush=True);last_print=elapsed
        if not inspected:
            i=run(['docker','inspect',name])
            if i.returncode==0:
                (out/'container-inspect-start.json').write_text(i.stdout)
                c=json.loads(i.stdout)[0]
                assert c['HostConfig']['NetworkMode']=='none' and c['HostConfig']['ReadonlyRootfs']
                assert {v['Destination']:v['RW'] for v in c['Mounts']}=={'/input':False,'/pdk':False,'/out':True}
                active=run(['docker','ps','--format','{{.Names}}']);assert active.returncode==0 and active.stdout.strip()==name,active.stdout
                inspected=True
        if low(m):
            stop={'utc':now(),'memory_kB':m,'reason':'MemAvailable < 1048576 kB or SwapFree == 0'}
            print('RESOURCE_STOP',stop,flush=True)
            s=run(['docker','stop',name]);stop.update({'docker_stop_exit':s.returncode,'docker_stop_output':s.stdout})
            (out/'resource-stop.json').write_text(json.dumps(stop,indent=2)+'\n')
            break
        time.sleep(1)
    rc=p.wait()
end=now();final=run(['docker','inspect',name]);(out/'container-inspect-end.json').write_text(final.stdout)
ps=run(['docker','ps','--no-trunc']);(out/'docker-ps-after.txt').write_text(end+'\n'+ps.stdout)
res={'started_utc':start,'finished_utc':end,'elapsed_s':time.monotonic()-t0,'docker_run_exit':rc,'minimum_memory_kB':mins,'resource_stop':stop,'inspect_verified':inspected}
(out/'run-result.json').write_text(json.dumps(res,indent=2)+'\n')
print('FINISHED',json.dumps(res),flush=True)
