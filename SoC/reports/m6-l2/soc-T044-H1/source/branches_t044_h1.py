"""Read-only H1 top-net branch lengths by routing layer at four snapshots."""
from collections import Counter,defaultdict
import csv
import hashlib
import heapq
import json
import math
from pathlib import Path
import odb

BASE=Path('/work/reports/m6-l2/soc-T044-H1')
REF=Path('/work/reports/m6-l2/soc-T043/baseline')
OUT=BASE/'preflight'
target=set(json.loads((REF/'target-nets.json').read_text())['probe1_data_nets'])
rows=list(csv.DictReader((REF/'violations.csv').open()))
ranking={};selected=set()
for check in ('slew','cap'):
 groups=defaultdict(list)
 for r in rows:
  if r['net'] in target and r['exempt']=='False' and r['check']==check:groups[r['net']].append(r)
 stats={n:{'violating_pins':len({r['pin'] for r in rr}),'worst_ratio':max(float(r['ratio']) for r in rr)} for n,rr in groups.items()}
 for key in ('violating_pins','worst_ratio'):
  names=sorted(stats,key=lambda n:(-stats[n][key],n))[:10]
  ranking[check+'_'+key]=[{'net':n,**stats[n]} for n in names];selected.update(names)

def bbox(r):return [r.xMin(),r.yMin(),r.xMax(),r.yMax()]
def branch(net,unit):
 if not net.getWire():return {'status':'NO_DETAILED_WIRE','electrical_RCXS_STA':'CHUA_KIEM'}
 d=odb.dbWireDecoder();d.begin(net.getWire());prev=None;edges=[];points=set();junctions={};via_count=0
 while True:
  op=d.next()
  if op==d.END_DECODE:break
  if op in (d.PATH,d.SHORT,d.VWIRE):prev=None
  elif op==d.JUNCTION:prev=junctions[d.getJunctionValue()]
  elif op in (d.POINT,d.POINT_EXT):
   p=(*d.getPoint()[:2],d.getLayer().getName());points.add(p);junctions[d.getJunctionId()]=p
   if prev is not None and prev!=p:edges.append((prev,p))
   prev=p
  elif op in (d.VIA,d.TECH_VIA):
   p=(prev[0],prev[1],d.getLayer().getName());points.add(p);edges.append((prev,p));prev=p
   junctions[d.getJunctionId()]=p;via_count+=1
 graph=defaultdict(list);layer_totals=Counter()
 for a,b in edges:
  if a[2]==b[2]:
   parts=sorted((p for p in points if p[2]==a[2] and min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1])),key=lambda p:abs(p[0]-a[0])+abs(p[1]-a[1]))
   layer_totals[a[2]]+=abs(a[0]-b[0])+abs(a[1]-b[1])
  else:parts=[a,b]
  for p,q in zip(parts,parts[1:]):
   w=abs(p[0]-q[0])+abs(p[1]-q[1]);graph[p].append((w,q));graph[q].append((w,p))
 terms=list(net.getITerms());drivers=[t for t in terms if str(t.getIoType())=='OUTPUT']
 if len(drivers)!=1:return {'status':'NO_UNIQUE_DRIVER'}
 def attach(t):
  b=bbox(t.getBBox())
  return [p for p in points if b[0]<=p[0]<=b[2] and b[1]<=p[1]<=b[3]]
 starts=attach(drivers[0]);dist={p:0 for p in starts};parent={p:None for p in starts};queue=[(0,p) for p in starts];heapq.heapify(queue)
 while queue:
  value,p=heapq.heappop(queue)
  if value!=dist[p]:continue
  for w,q in sorted(graph[p]):
   if value+w<dist.get(q,math.inf):dist[q]=value+w;parent[q]=p;heapq.heappush(queue,(value+w,q))
 records=[]
 for t in terms:
  if str(t.getIoType())=='OUTPUT':continue
  candidates=[p for p in attach(t) if p in dist]
  by_layer=Counter();vias=0
  if candidates:
   q=min(candidates,key=lambda p:(dist[p],p));total=dist[q]/unit
   while parent[q] is not None:
    p=parent[q]
    if p[2]==q[2]:by_layer[p[2]]+=(abs(p[0]-q[0])+abs(p[1]-q[1]))/unit
    else:vias+=1
    q=p
  else:total=None
  records.append({'load_db':t.getInst().getName()+'/'+t.getMTerm().getName(),
    'diode':'__diode_' in t.getInst().getMaster().getName(),'centerline_um':total,'wire_um_by_layer':dict(by_layer),
    'via_transitions':vias,'status':'PIN_BBOX_CENTERLINE_ATTACHMENT' if candidates else 'CHUA_KIEM_UNMAPPED_ROUTE_PIN'})
 return {'driver_db':drivers[0].getInst().getName()+'/'+drivers[0].getMTerm().getName(),
         'wire_um_by_layer':{k:v/unit for k,v in layer_totals.items()},'via_count':via_count,'branches':records,
         'method':'Shortest decoded centerline path with pin-bbox attachment; no pin-access legality claim'}

selected=set(target)
summary={}
for stage in ['39-openroad-resizertimingpostgrt','41-openroad-detailedrouting','42-soc-repairantennaspostdrt','51-odb-cellfrequencytables']:
 path=Path('/work/openlane/soc/runs/soc-25mhz-T042-d')/stage/'soc_top.odb'
 db=odb.dbDatabase.create();odb.read_db(db,str(path));block=db.getChip().getBlock();unit=block.getDbUnitsPerMicron();results={}
 for net in block.getNets():
  if net.getName().replace('\\','') not in selected:continue
  data=branch(net,unit)
  data['net_db']=net.getName();data['pins']=[{'instance_db':t.getInst().getName(),'pin':t.getMTerm().getName(),
       'master':t.getInst().getMaster().getName(),'bbox':bbox(t.getBBox()),'io':str(t.getIoType())} for t in net.getITerms()]
  boxes=[pin['bbox'] for pin in data['pins']]
  centers=[((b[0]+b[2])/2,(b[1]+b[3])/2) for b in boxes]
  data['hpwl_pin_center_um']=(max(p[0] for p in centers)-min(p[0] for p in centers)+max(p[1] for p in centers)-min(p[1] for p in centers))/unit
  results[net.getName().replace('\\','')]=data
 assert len(results)==len(selected),(stage,len(results),len(selected))
 output={'source_odb_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'stage':stage,'nets':results,
    'electrical_between_stages':'CHUA_KIEM: no RCX/9-corner STA was made here'}
 import gzip
 with gzip.open(OUT/('all-h1-branches-'+stage+'.json.gz'),'wt') as f:json.dump(output,f,separators=(',',':'))
 missing=sum(n.get('status')=='NO_DETAILED_WIRE' for n in results.values())
 summary[stage]={'nets':len(results),'nets_without_detailed_wire':missing,
     'unmapped_loads':None if missing else sum(r['centerline_um'] is None for n in results.values() for r in n.get('branches',[]))}
 odb.dbDatabase.destroy(db)
 print('H1_BRANCHES_READONLY',stage,summary[stage],flush=True)
(OUT/'top10-h1.json').write_text(json.dumps({'rankings':ranking,'stages':summary},indent=2)+'\n')
