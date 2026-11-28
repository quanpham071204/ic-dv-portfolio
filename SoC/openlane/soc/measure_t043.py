"""Read-only OpenDB geometry, topology and fixed functional target anchors."""
import bisect
from collections import Counter, defaultdict
import heapq
import json
import math
from pathlib import Path
import sys
import hashlib

import odb
from trace_t042_targets import (decode, pin_name, source_pin, paths_to_sinks,
    functional_signatures, net_inversions, inversion_parities)

BASE = Path('/work/reports/m6-l2/soc-T043/baseline')
RUN = Path('/work/openlane/soc/runs/soc-25mhz-T042-d')


def box(r): return [r.xMin(),r.yMin(),r.xMax(),r.yMax()]
def overlap(a,b): return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
def distance(a,b): return max(a[0]-b[2],b[0]-a[2],0)+max(a[1]-b[3],b[1]-a[3],0)


def route(net, terms, unit):
    """Decode centerlines, split T junctions and measure each driver-load branch."""
    if not net.getWire(): return {'status':'NO_DETAILED_WIRES','branches':[]}
    d=odb.dbWireDecoder(); d.begin(net.getWire());prev=None;edges=[];vias=0;points=set()
    junctions={}
    while True:
        op=d.next()
        if op==d.END_DECODE:break
        if op in (d.PATH,d.SHORT,d.VWIRE):prev=None
        elif op==d.JUNCTION:
            prev=junctions[d.getJunctionValue()]
        elif op in (d.POINT,d.POINT_EXT):
            p=(*d.getPoint()[:2],d.getLayer().getName());points.add(p);junctions[d.getJunctionId()]=p
            if prev is not None and prev!=p:edges.append((prev,p))
            prev=p
        elif op in (d.VIA,d.TECH_VIA):
            q=(prev[0],prev[1],d.getLayer().getName());points.add(q);edges.append((prev,q));prev=q;vias+=1
    graph=defaultdict(list);lengths=Counter()
    for a,b in edges:
        if a[2]!=b[2]: parts=[a,b]
        else:
            parts=sorted((p for p in points if p[2]==a[2] and
                          min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and
                          min(a[1],b[1])<=p[1]<=max(a[1],b[1])),key=lambda p:abs(p[0]-a[0])+abs(p[1]-a[1]))
            lengths[a[2]]+=abs(a[0]-b[0])+abs(a[1]-b[1])
        for x,y in zip(parts,parts[1:]):
            w=abs(x[0]-y[0])+abs(x[1]-y[1]);graph[x].append((w,y));graph[y].append((w,x))
    pins={}
    for name,t in terms.items():
        r=box(t.getBBox())
        inside=[p for p in points if r[0]<=p[0]<=r[2] and r[1]<=p[1]<=r[3]]
        pins[name]=inside
    drivers=[n for n,t in terms.items() if str(t.getIoType())=='OUTPUT']
    if len(drivers)!=1:return {'status':'NO_UNIQUE_ITERM_DRIVER','wire_um_by_layer':{k:v/unit for k,v in lengths.items()},'via_count':vias,'branches':[]}
    src=drivers[0]; dist={p:0 for p in pins[src]};queue=[(0,p) for p in pins[src]];heapq.heapify(queue)
    while queue:
        v,p=heapq.heappop(queue)
        if v!=dist[p]:continue
        for w,q in graph[p]:
            if v+w<dist.get(q,math.inf):dist[q]=v+w;heapq.heappush(queue,(v+w,q))
    branches=[]
    for name in sorted(terms):
        if name==src:continue
        value=min((dist.get(p,math.inf) for p in pins[name]),default=math.inf)
        branches.append({'driver':src,'load':name,'centerline_um':None if not math.isfinite(value) else value/unit,
                         'status':'MEASURED_PIN_BBOX_ATTACHMENT' if math.isfinite(value) else 'UNMAPPED_ROUTE_PIN'})
    return {'status':'DECODED','wire_um_by_layer':{k:v/unit for k,v in lengths.items()},'via_count':vias,'branches':branches}


def main():
    target=json.loads((BASE/'target-nets.json').read_text())
    top=json.loads((BASE/'top-nets.json').read_text())
    selected=set(n for k in top.values() for n in k['nets'])
    stages=['39-openroad-resizertimingpostgrt','41-openroad-detailedrouting','42-soc-repairantennaspostdrt','51-odb-cellfrequencytables']
    for stage in stages:
        file=RUN/stage/'soc_top.odb';db=odb.dbDatabase.create();odb.read_db(db,str(file));b=db.getChip().getBlock();unit=b.getDbUnitsPerMicron()
        nets={decode(n.getName()):n for n in b.getNets()}
        wanted=selected | (set.union(*(set(v) for v in target['checks'].values())) if stage.startswith(('42','51')) else set())
        result={}
        for name in sorted(wanted):
            n=nets.get(name)
            if n is None:result[name]={'status':'NET_ABSENT_AT_STAGE'};continue
            terms={pin_name(t):t for t in n.getITerms() if str(t.getSigType()) not in ('POWER','GROUND')}
            result[name]={'signal_type':str(n.getSigType()),'dont_touch':n.isDoNotTouch(),'guide_count':len(list(n.getGuides())),
                          'pins':{pn:{'cell':t.getInst().getMaster().getName(),'direction':str(t.getIoType()),'bbox_um':[x/unit for x in box(t.getBBox())],
                                      'inst_xy_um':[x/unit for x in t.getInst().getLocation()]} for pn,t in terms.items()},
                          'diodes':sum('__diode_' in t.getInst().getMaster().getName() for t in terms.values()),
                          'route':route(n,terms,unit)}
        if stage.startswith('51'):
            signatures=functional_signatures(b);inv=net_inversions(b);anchors={}
            outputs={pin_name(t):t.getNet() for i in b.getInsts() for t in i.getITerms() if str(t.getIoType())=='OUTPUT' and t.getNet()}
            outputs.update({decode(t.getName()):t.getNet() for t in b.getBTerms() if str(t.getIoType())=='INPUT' and t.getNet()})
            for name in sorted(set.union(*(set(v) for v in target['checks'].values()))):
                src=source_pin(nets[name]);sinks=sorted(paths_to_sinks(nets[name]));paths=paths_to_sinks(outputs[src]);parity=inversion_parities(inv,paths)
                anchors[name]={'source':src,'sinks':sinks,'signatures':{p:signatures[p] for p in [src,*sinks]},'parity':{p:parity[p] for p in sinks}}
            (BASE/'target-anchors.json').write_text(json.dumps(anchors,indent=2)+'\n')
        if stage.startswith('42'):
            # Row cuts preserve the original macro halo. No filler removal or placement is performed.
            rows=sorted(b.getRows(),key=lambda r:(r.getOrigin()[1],r.getOrigin()[0])); occupied=defaultdict(list)
            row_y=sorted({r.getOrigin()[1] for r in rows});height=rows[0].getSite().getHeight()
            for inst in b.getInsts():
                r=box(inst.getBBox())
                for y in row_y[bisect.bisect_right(row_y,r[1]-height):bisect.bisect_left(row_y,r[3])]:occupied[y].append((r[0],r[2]))
            free=[]
            for row in rows:
                x,y=row.getOrigin();step=row.getSpacing();end=x+step*row.getSiteCount();cursor=x
                for lo,hi in sorted(occupied[y]):
                    if hi<=cursor or lo>=end:continue
                    if lo>cursor:free.append((cursor,min(lo,end),y,x,step,str(row.getOrient())))
                    cursor=max(cursor,hi)
                if cursor<end:free.append((cursor,end,y,x,step,str(row.getOrient())))
            master=db.findMaster('sky130_fd_sc_hd__buf_1');width=master.getWidth();macro=[]
            old=json.loads(Path('/work/reports/m6-l2/soc-T042/attempt-d/connectivity.json').read_text())
            names=sorted({d['pin'] for n in target['checks']['cap'] for d in old['nets'][n]['drivers'] if d['cell'].startswith('sky130_sram_')})
            assert len(names)==51
            for pn in names:
                instname,pin=pn.rsplit('/',1);inst=next(i for i in b.getInsts() if decode(i.getName())==instname)
                term=next(t for t in inst.getITerms() if decode(t.getMTerm().getName())==pin);r=box(term.getBBox());best=None
                for lo,hi,y,origin,step,orient in free:
                    left=origin+math.ceil((lo-origin)/step)*step;right=origin+math.floor((hi-width-origin)/step)*step
                    if right<left:continue
                    ideal=(r[0]+r[2]-width)//2
                    x=min(right,max(left,origin+round((ideal-origin)/step)*step));bb=[x,y,x+width,y+height]
                    value=distance(r,bb)
                    if best is None or (value,x,y)<best[:3]:best=(value,x,y,bb,orient,[lo/unit,hi/unit])
                # Obstructions are measured in the macro master's frame (N / FS only in d).
                ix,iy=inst.getLocation();mh=inst.getMaster().getHeight();obs=[]
                for ob in inst.getMaster().getObstructions():
                    z=box(ob)
                    if str(inst.getOrient())=='MX':z=[z[0],mh-z[3],z[2],mh-z[1]]
                    else:assert str(inst.getOrient())=='R0',str(inst.getOrient())
                    z=[z[0]+ix,z[1]+iy,z[2]+ix,z[3]+iy]
                    if distance(z,r)<=10000:obs.append({'layer':ob.getTechLayer().getName(),'bbox_um':[v/unit for v in z],'distance_um':distance(z,r)/unit})
                macro.append({'pin':pn,'net':decode(term.getNet().getName()),'pin_bbox_um':[v/unit for v in r],
                              'buffer_master':'sky130_fd_sc_hd__buf_1','buffer_wh_um':[width/unit,height/unit],
                              'macro_bbox_um':[v/unit for v in box(inst.getBBox())],
                              'nearest_vacant_site':None if best is None else {'row_orient':best[4],'bbox_um':[v/unit for v in best[3]],'vacant_row_interval_um':best[5], 'l1_pin_to_cell_lower_bound_um':best[0]/unit},
                              'pin_shapes':[{'layer':s.getTechLayer().getName(),'master_bbox_um':[v/unit for v in box(s)]} for mp in term.getMTerm().getMPins() for s in mp.getGeometry()],
                              'metal_obstructions_within_10um':obs,'pin_access_route':'UNPROVEN: geometric distance is a lower bound; no layer/via/DRC route was created',
                              'existing_loads':result.get(decode(term.getNet().getName()),{}).get('pins',{})})
            (BASE/'macro-geometry.json').write_text(json.dumps({'source_odb_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'stage':stage,'DPL_CELL_PADDING':0,'row_free_intervals':len(free),'method':'Nearest unoccupied aligned buf_1 rectangle in cut d rows; all existing instances block sites; distance to pin bbox is geometric lower bound, not a legal routing claim','pins':macro},indent=2)+'\n')
        counts=Counter(i.getMaster().getName() for i in b.getInsts())
        out={'stage':stage,'source_odb_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),
             'total_diodes':sum(v for k,v in counts.items() if '__diode_' in k),
             'total_buffers':sum(v for k,v in counts.items() if '__buf_' in k or '__clkbuf_' in k),
             'nets':result}
        (BASE/(stage+'-geometry.json')).write_text(json.dumps(out,indent=2)+'\n')
        print(stage,len(result),'nets',out['total_diodes'],'diodes',flush=True);odb.dbDatabase.destroy(db)


if __name__=='__main__':main()
