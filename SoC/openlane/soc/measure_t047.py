#!/usr/bin/env python3
"""Read DEF/LEF with the Python standard library, without modifying inputs.

The obstacle rule is literal: no point or segment may enter a macro interior.
An interior terminal is reported as undefined, never projected to an edge.
Outputs are JSON on stdout; --links emits CSV on stdout instead.
"""
import argparse
from collections import defaultdict, deque
import csv
import hashlib
import heapq
import io
import json
import math
from pathlib import Path
import re
import statistics
import sys

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'SoC/reports/m6-l2/soc-T043/baseline'
D_RUN = ROOT / 'SoC/openlane/soc/runs/soc-25mhz-T042-d'
INPUTS = {}


def read(path):
    path = Path(path)
    data = path.read_bytes()
    INPUTS[str(path)] = hashlib.sha256(data).hexdigest()
    return data.decode()


def load(path):
    return json.loads(read(path))


def clean(name):
    return name.replace('\\', '')


def host(path):
    if path.startswith('/pdk/'):
        return Path('/home/quanpham071204/m6-pdk') / path[5:]
    if path.startswith('/work/'):
        return ROOT / 'SoC' / path[6:]
    return Path(path)


def bbox(points):
    return [min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)]


def center(box):
    return ((box[0]+box[2])/2, (box[1]+box[3])/2)


def transform(p, orient, width, height):
    x,y = p
    return {'N': (x,y), 'FS': (x,height-y), 'FN': (width-x,y),
            'S': (width-x,height-y), 'W': (height-y,x),
            'E': (y,width-x), 'FW': (y,x),
            'FE': (height-y,width-x)}[orient]


def lef_models(resolved):
    paths = list(resolved['CELL_LEFS']) + list(resolved.get('EXTRA_LEFS') or [])
    for macro in resolved['MACROS'].values():
        paths.extend(macro['lef'])
    models = {}
    for path in dict.fromkeys(paths):
        text = read(host(path))
        for match in re.finditer(r'^MACRO\s+(\S+)\s*\n(.*?)^END\s+\1\s*$', text, re.M|re.S):
            name, body = match.groups()
            size = re.search(r'\bSIZE ([\d.]+) BY ([\d.]+)', body)
            origin = re.search(r'\bORIGIN ([\d.-]+) ([\d.-]+)', body)
            model = {'size': tuple(map(float,size.groups())), 'pins': {},
                     'origin': tuple(map(float,origin.groups())) if origin else (0,0)}
            assert model['origin'] == (0,0), 'Nonzero LEF origin requires explicit support'
            for pin in re.finditer(r'^\s+PIN (\S+)\s*\n(.*?)^\s+END \1\s*$', body, re.M|re.S):
                pn,pb = pin.groups()
                direction = re.search(r'\bDIRECTION (\w+)', pb)
                shapes = []
                for shape in re.finditer(r'\b(RECT|POLYGON)\s+([^;]+);',pb):
                    nums = list(map(float,shape[2].split()))
                    shapes += list(zip(nums[::2], nums[1::2]))
                assert shapes, (name,pn,'No supported pin shapes')
                model['pins'][pn] = {'bbox': bbox(shapes),
                                     'direction': direction[1] if direction else None}
            models[name] = model
    return models


def section(text,name):
    m = re.search(r'^'+name+r' \d+ ;\n(.*?)^END '+name+r'\s*$',text,re.M|re.S)
    if not m:
        return []
    return [x.strip() for x in m[1].split(';') if x.strip()]


class Design:
    def __init__(self, path, models):
        self.path = Path(path)
        self.text = read(path)
        self.units = float(re.search(r'UNITS DISTANCE MICRONS (\d+)',self.text)[1])
        self.models = models
        self.components = {}
        self.boxes = {}
        for entry in section(self.text,'COMPONENTS'):
            name, master = re.match(r'- (\S+) (\S+)',entry).groups()
            placement = re.search(r'\+ (?:FIXED|PLACED|COVER) \( (-?\d+) (-?\d+) \) (\w+)',entry)
            assert placement, (name,'unplaced')
            x,y = [float(v)/self.units for v in placement.groups()[:2]]
            name = clean(name)
            self.components[name] = (master,x,y,placement[3])
            if master.startswith('sky130_sram_'):
                w,h = models[master]['size']
                self.boxes[name] = [x,y,x+w,y+h]
        self.ports = {}
        self.port_directions = {}
        for entry in section(self.text,'PINS'):
            name = clean(re.match(r'- (\S+)',entry)[1])
            direction = re.search(r'\+ DIRECTION (\w+)',entry)
            self.port_directions[name] = direction[1]
            pos = re.search(r'\+ (?:FIXED|PLACED) \( (-?\d+) (-?\d+) \) (\w+)',entry)
            assert pos, name
            x,y = [float(v)/self.units for v in pos.groups()[:2]]
            shapes = []
            for m in re.finditer(r'\+ LAYER \S+ \( (-?\d+) (-?\d+) \) \( (-?\d+) (-?\d+) \)',entry):
                a,b,c,d = [float(v)/self.units for v in m.groups()]
                for point in [(a,b),(a,d),(c,b),(c,d)]:
                    tx,ty = transform(point,pos[3],0,0)
                    shapes.append((x+tx,y+ty))
            self.ports[name] = bbox(shapes)
        self.nets = {}
        self.pin_net = {}
        self.specialnets = {}
        for sec, target in [('NETS',self.nets),('SPECIALNETS',self.specialnets)]:
            for entry in section(self.text,sec):
                name = clean(re.match(r'- (\S+)',entry)[1])
                conn = entry.split('+',1)[0]
                pins = []
                for inst,pn in re.findall(r'\( (\S+) (\S+) \)',conn):
                    pins.append(clean(pn) if inst=='PIN' else clean(inst)+'/'+clean(pn))
                target[name] = pins
                if sec=='NETS':
                    for pin in pins:
                        assert pin not in self.pin_net, (pin,'duplicate net')
                        self.pin_net[pin] = name
        self._bbox = {}

    def pinbox(self,pin):
        if pin in self._bbox:
            return self._bbox[pin]
        if '/' not in pin:
            return self.ports[pin]
        inst,pn = pin.rsplit('/',1)
        master,x,y,o = self.components[inst]
        model = self.models[master]
        a,b,c,d = model['pins'][pn]['bbox']
        points = [transform(p,o,*model['size']) for p in [(a,b),(a,d),(c,b),(c,d)]]
        result = bbox([(x+px,y+py) for px,py in points])
        self._bbox[pin] = result
        return result

    def signature(self,pin):
        if '/' not in pin:
            return {'function':'PORT','direction':self.port_directions[pin]}
        inst,pn = pin.rsplit('/',1)
        master = self.components[inst][0]
        return {'function':re.sub(r'_\d+$','',master),
                'direction':self.models[master]['pins'][pn]['direction']}

    def reachable(self,source):
        start = self.pin_net[source]
        seen = set()
        reached = defaultdict(set)
        queue = deque([(start,0)])
        while queue:
            net,parity = queue.popleft()
            if (net,parity) in seen:
                continue
            seen.add((net,parity))
            for pin in self.nets[net]:
                reached[pin].add(parity)
                if '/' not in pin:
                    continue
                inst,pn = pin.rsplit('/',1)
                master = self.components[inst][0]
                function = re.sub(r'_\d+$','',master).split('__')[-1]
                if not re.fullmatch(r'(?:clkbuf|buf|clkinv|inv|dly\w*)',function):
                    continue
                model = self.models[master]
                if model['pins'][pn]['direction'] != 'INPUT':
                    continue
                for out,desc in model['pins'].items():
                    if desc['direction']=='OUTPUT' and inst+'/'+out in self.pin_net:
                        queue.append((self.pin_net[inst+'/'+out],parity ^ int('inv' in function)))
        return reached


def inside(point,box):
    x,y = point
    a,b,c,d = box
    return a+1e-8 < x < c-1e-8 and b+1e-8 < y < d-1e-8


def clear_segment(p,q,boxes):
    x,y = p; u,v = q
    for a,b,c,d in boxes:
        if abs(y-v)<1e-8 and b+1e-8<y<d-1e-8 and min(max(x,u),c)-max(min(x,u),a)>1e-8:
            return False
        if abs(x-u)<1e-8 and a+1e-8<x<c-1e-8 and min(max(y,v),d)-max(min(y,v),b)>1e-8:
            return False
    return True


def l1(p,q):
    return abs(p[0]-q[0])+abs(p[1]-q[1])


def mst(edges,n):
    parent = list(range(n))
    def find(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]];a=parent[a]
        return a
    result=[]
    for w,i,j in sorted(edges):
        a,b=find(i),find(j)
        if a!=b:
            parent[a]=b;result.append((w,i,j))
            if len(result)==n-1:break
    return result


def obstacle_tree(points,boxes):
    """Hanan grid, Dijkstra pair distances, then deterministic Kruskal."""
    if any(inside(p,b) for p in points for b in boxes):
        return None
    if len(points)<2:
        return []
    xs=sorted(set([p[0] for p in points]+[b[k] for b in boxes for k in (0,2)]))
    ys=sorted(set([p[1] for p in points]+[b[k] for b in boxes for k in (1,3)]))
    vertices=[(x,y) for x in xs for y in ys if not any(inside((x,y),b) for b in boxes)]
    valid=set(vertices); adj=defaultdict(list)
    for ix,x in enumerate(xs):
        for iy,y in enumerate(ys):
            p=(x,y)
            if p not in valid:continue
            for q in ([(xs[ix+1],y)] if ix+1<len(xs) else [])+ ([(x,ys[iy+1])] if iy+1<len(ys) else []):
                if q in valid and clear_segment(p,q,boxes):
                    w=l1(p,q);adj[p].append((q,w));adj[q].append((p,w))
    edges=[]
    for i,p in enumerate(points):
        dist={p:0.0};heap=[(0.0,p)]
        while heap:
            length,node=heapq.heappop(heap)
            if length!=dist[node]:continue
            for q,w in adj[node]:
                z=length+w
                if z<dist.get(q,math.inf):
                    dist[q]=z;heapq.heappush(heap,(z,q))
        for j in range(i+1,len(points)):
            if points[j] not in dist:return None
            edges.append((dist[points[j]],i,j))
    return mst(edges,len(points))


def targets():
    netdata=load(BASE/'target-nets.json')
    union=set().union(*netdata['checks'].values())
    geometry=load(BASE/'42-soc-repairantennaspostdrt-geometry.json')
    rows=list(csv.DictReader(io.StringIO(read(BASE/'violations.csv'))))
    data={r['net'] for r in rows if r['exempt']=='False' and r['net_group'] not in ('clock','from_macro')}
    selected=sorted(n for n in union & data if sum(geometry['nets'][n]['route']['wire_um_by_layer'].values())>600)
    assert len(union)==324 and len(data)==269 and len(selected)==250
    return selected,load(BASE/'target-anchors.json')


def summarize(values):
    if not values:return dict.fromkeys(['min','median','p95','max','sum'])
    v=sorted(values)
    return dict(min=v[0],median=statistics.median(v),p95=v[math.ceil(.95*len(v))-1],max=v[-1],sum=sum(v))


def selfcheck(models):
    design=Design(D_RUN/'42-soc-repairantennaspostdrt/soc_top.def',models)
    geometry=load(BASE/'42-soc-repairantennaspostdrt-geometry.json')
    pins={pin:desc['bbox_um'] for n in geometry['nets'].values() for pin,desc in n['pins'].items()}
    directions=defaultdict(lambda: {'total':0,'matched':0,'max_error_um':0})
    errors=[]
    for pin,expected in pins.items():
        actual=design.pinbox(pin)
        orient=design.components[pin.rsplit('/',1)[0]][3] if '/' in pin else 'PORT'
        e=max(abs(a-b) for a,b in zip(actual,expected))
        r=directions[orient];r['total']+=1;r['matched']+=int(e<=.01+1e-8);r['max_error_um']=max(r['max_error_um'],e)
        if e>.01+1e-8:errors.append({'pin':pin,'actual':actual,'expected':expected})
    macro=load(BASE/'macro-geometry.json')
    macro_errors=[]
    for row in macro['pins']:
        actual=design.pinbox(row['pin'])
        inst=row['pin'].rsplit('/',1)[0]
        if max(abs(a-b) for a,b in zip(actual,row['pin_bbox_um']))>.01+1e-8 or max(abs(a-b) for a,b in zip(design.boxes[inst],row['macro_bbox_um']))>.01+1e-8:
            macro_errors.append(row['pin'])
    total=sum(v['total'] for v in directions.values());matches=sum(v['matched'] for v in directions.values())
    return {'pin_geometry_pass':matches/total>=.99,'total':total,'matched':matches,
            'by_orientation':dict(directions),'errors':errors,
            'macro_geometry_pass':not macro_errors,'macro_pins_checked':len(macro['pins']),
            'macro_errors':macro_errors}


def measure(design,selected,anchors):
    links=[];unmapped=[]
    for name in selected:
        a=anchors[name];pins=list(dict.fromkeys([a['source']]+a['sinks']))
        failures=[]
        for pin in pins:
            try:
                sig=design.signature(pin)
                if sig!=a['signatures'][pin]:failures.append({'pin':pin,'actual':sig,'expected':a['signatures'][pin]})
                if pin not in design.pin_net:failures.append({'pin':pin,'error':'unconnected'})
            except KeyError as e:failures.append({'pin':pin,'error':'missing '+str(e)})
        if not failures:
            reached=design.reachable(a['source'])
            for pin in a['sinks']:
                if a['parity'][pin] not in reached[pin]:failures.append({'pin':pin,'error':'parity/reachability'})
        if failures:
            unmapped.append({'link':name,'failures':failures})
            links.append({'link':name,'mapped':False,'L_um':None,'detour':None,'straddle':None,'invalid_terminals':None,'detour_edges':None})
            continue
        points=[center(design.pinbox(p)) for p in pins]
        invalid=[{'pin':pin,'center_um':point,'macro':macro,'macro_bbox_um':box,
                  'nearest_edge_um':min(point[0]-box[0],box[2]-point[0],point[1]-box[1],box[3]-point[1])}
                 for pin,point in zip(pins,points) for macro,box in design.boxes.items() if inside(point,box)]
        tree=obstacle_tree(points,list(design.boxes.values()))
        edges=defaultdict(int);counts=defaultdict(int)
        if tree is not None:
            for w,i,j in tree:
                typ='–'.join(sorted(['macro' if p.rsplit('/',1)[0] in design.boxes else 'cell' for p in [pins[i],pins[j]]]))
                counts[typ]+=1
                if w-l1(points[i],points[j])>1.0:edges[typ]+=1
        span=bbox(points)
        straddle=any(box[0]<=span[0]<=span[2]<=box[2] and span[1]<=box[1] and span[3]>=box[3] for box in design.boxes.values())
        links.append({'link':name,'mapped':True,'L_um':sum(w for w,i,j in tree) if tree is not None else None,
                      'detour':bool(sum(edges.values())) if tree is not None else None,
                      'straddle':straddle,'invalid_terminals':invalid,
                      'mst_edges':dict(counts) if tree is not None else None,
                      'detour_edges':dict(edges) if tree is not None else None})
    complete=all(r['L_um'] is not None for r in links)
    values=[r['L_um'] for r in links if r['L_um'] is not None]
    result={'mapped':250-len(unmapped),'unmapped':unmapped,'complete':complete,
            'defined_links':len(values),'undefined_links':250-len(values),
            'interior_terminal_links':sum(bool(r['invalid_terminals']) for r in links),
            'N600':sum(v>600 for v in values) if complete else None,
            'detour':sum(r['detour'] for r in links) if complete else None,
            'straddle':sum(r['straddle'] for r in links) if not unmapped else None,
            'L_um':summarize(values) if complete else summarize([]),
            'defined_subset_L_um':summarize(values),
            'status':'MEASURED' if complete else 'CANNOT-VERIFY',
            'reason':None if complete else 'Missing anchors or terminal centers in forbidden macro interiors; no projection/escape exception is specified.'}
    # HPWL includes every connected signal pin except power and the root clock.
    hpwl=0.0
    rootclk=design.pin_net.get('clk')
    for net,pins in design.nets.items():
        if net in ('VPWR','VGND') or net==rootclk or not pins:continue
        box=bbox([center(design.pinbox(p)) for p in pins]);hpwl+=box[2]-box[0]+box[3]-box[1]
    result['chip_hpwl_um']=hpwl
    result['clock']=clock_measure(design,rootclk)
    result['buffers']=sum(bool(re.search(r'__(?:clkbuf|buf)_\d+$',v[0])) for v in design.components.values())
    result['macros']={k:{'master':design.components[k][0],'location_um':list(design.components[k][1:3]),'orientation':design.components[k][3]} for k in design.boxes}
    return result,links


def clock_measure(design,net):
    if net is None:return None
    pins=[p for p in design.nets[net] if p!='clk' and design.signature(p)['direction']=='INPUT']
    points=[center(design.pinbox(p)) for p in pins]
    k=min(10,len(points)-1)
    while True:
        candidates=set()
        for i,p in enumerate(points):
            for dist,j in heapq.nsmallest(k,((l1(p,q),j) for j,q in enumerate(points) if i!=j)):
                candidates.add((dist,min(i,j),max(i,j)))
        tree=mst(candidates,len(points))
        if len(tree)==len(points)-1:break
        k=min(len(points)-1,2*k)
    cp=center(design.pinbox('clk'))
    return {'method':'L1 k nearest neighbors, undirected union, Kruskal; double k until connected',
            'k':k,'sink_count':len(pins),'mst_um':sum(t[0] for t in tree),
            'clk_to_sink_max_um':max(l1(cp,q) for q in points)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selfcheck',action='store_true')
    parser.add_argument('--def',dest='def_path',type=Path)
    parser.add_argument('--resolved',type=Path,default=D_RUN/'resolved.json')
    parser.add_argument('--links',action='store_true')
    args=parser.parse_args()
    resolved=load(args.resolved);models=lef_models(resolved)
    if args.selfcheck:
        result=selfcheck(models)
    else:
        selected,anchors=targets();design=Design(args.def_path,models)
        result,links=measure(design,selected,anchors)
        if args.links:
            writer=csv.DictWriter(sys.stdout,fieldnames=['link','mapped','L_um','detour','straddle','interior_terminals'])
            writer.writeheader()
            for r in links:
                writer.writerow({k:('null' if r[k] is None else r[k]) for k in ['link','mapped','L_um','detour','straddle']} | {'interior_terminals':json.dumps(r['invalid_terminals'])})
            return
        result['links']=links
    result['source_sha256']=INPUTS
    result['script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
