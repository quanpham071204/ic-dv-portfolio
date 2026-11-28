import pathlib,subprocess,json,time,datetime
out=pathlib.Path(__file__).resolve().parent
name='t042-magic-d-20261118'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def run(args):return subprocess.run(args,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
def mem():
 d={l.split(':',1)[0]:int(l.split(':',1)[1].strip().split()[0]) for l in pathlib.Path('/proc/meminfo').read_text().splitlines()}
 return {k:d[k] for k in ('MemAvailable','SwapTotal','SwapFree')}
i=run(['docker','inspect',name]);assert i.returncode==0,i.stdout
c=json.loads(i.stdout)[0];assert c['State']['Running']
assert c['HostConfig']['NetworkMode']=='none' and c['HostConfig']['ReadonlyRootfs']
assert {v['Destination']:v['RW'] for v in c['Mounts']}=={'/input':False,'/pdk':False,'/out':True}
(out/'container-inspect-running.json').write_text(i.stdout)
start=c['State']['StartedAt'];t0=time.monotonic();last_free=last_print=-100;mins=mem();stop=None
print('SUPERVISING',c['Id'],start,flush=True)
with (out/'memory.jsonl').open('a') as mf,(out/'free-g.log').open('a') as ff:
 while True:
  t=time.monotonic()-t0;m=mem()
  mins['MemAvailable']=min(mins['MemAvailable'],m['MemAvailable']);mins['SwapFree']=min(mins['SwapFree'],m['SwapFree'])
  mf.write(json.dumps({'utc':now(),**m})+'\n');mf.flush()
  if t-last_free>=10:
   f=run(['free','-g']);ff.write(now()+'\n'+f.stdout);ff.flush();last_free=t
  if t-last_print>=30:
   print('HEARTBEAT',round(t,1),m,flush=True);last_print=t
  if m['MemAvailable']<1048576 or (m['SwapTotal']>0 and m['SwapFree']==0):
   stop={'utc':now(),'memory_kB':m,'reason':'MemAvailable < 1048576 kB or SwapFree == 0'}
   print('RESOURCE_STOP',stop,flush=True)
   s=run(['docker','stop',name]);stop.update({'docker_stop_exit':s.returncode,'docker_stop_output':s.stdout})
   (out/'resource-stop.json').write_text(json.dumps(stop,indent=2)+'\n')
   break
  i=run(['docker','inspect',name])
  if i.returncode:
   (out/'inspect-error.txt').write_text(i.stdout);raise RuntimeError(i.stdout)
  c=json.loads(i.stdout)[0]
  if not c['State']['Running']:break
  time.sleep(1)
i=run(['docker','inspect',name]);(out/'container-inspect-end.json').write_text(i.stdout);c=json.loads(i.stdout)[0]
ps=run(['docker','ps','--no-trunc']);(out/'docker-ps-after.txt').write_text(now()+'\n'+ps.stdout)
fmt=lambda s:datetime.datetime.fromisoformat(s[:26]+'+00:00')
res={'container_id':c['Id'],'started_utc':start,'finished_utc':c['State']['FinishedAt'],'elapsed_s':(fmt(c['State']['FinishedAt'])-fmt(start)).total_seconds(),'container_exit':c['State']['ExitCode'],'OOMKilled':c['State']['OOMKilled'],'minimum_memory_kB':mins,'resource_stop':stop,'inspect_verified':True}
(out/'run-result.json').write_text(json.dumps(res,indent=2)+'\n')
print('FINISHED',json.dumps(res),flush=True)
