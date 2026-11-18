"""Read-only canonical snapshots and fail-closed audits for the single H1 probe."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import odb


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def box(r):
    return [r.xMin(), r.yMin(), r.xMax(), r.yMax()]


def guide_geometry(guides):
    """Canonical union per routing layer; ignore duplicate/partitioned boxes."""
    levels={'li1':0,**{'met'+str(k):k for k in range(1,6)}}
    layers={}
    for lo,hi,x0,y0,x1,y1 in guides:
        assert x0<x1 and y0<y1, 'Invalid guide rectangle'
        a,b=sorted((levels[lo],levels[hi]))
        for layer in range(a,b+1):layers.setdefault(layer,set()).add((x0,y0,x1,y1))
    canonical=[]
    for layer,rects in sorted(layers.items()):
        xs=sorted({x for r in rects for x in (r[0],r[2])})
        strips=[]
        for xa,xb in zip(xs,xs[1:]):
            ys=sorted((y0,y1) for x0,y0,x1,y1 in rects if x0<=xa and xb<=x1)
            merged=[]
            for a,b in ys:
                if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
                else:merged.append((a,b))
            key=tuple(merged)
            if not key:continue
            if strips and strips[-1][1]==xa and strips[-1][2]==key:
                strips[-1]=(strips[-1][0],xb,key)
            else:strips.append((xa,xb,key))
        canonical.append((layer,tuple(strips)))
    return tuple(canonical)


def canonical_wire(net):
    """Decode geometry, not DB object IDs or serialization order."""
    wire = net.getWire()
    if not wire:
        return None
    dec = odb.dbWireDecoder()
    dec.begin(wire)
    prev = None
    junctions, shapes = {}, []
    width, wire_type = None, None
    while True:
        op = dec.next()
        if op == dec.END_DECODE:
            break
        if op in (dec.PATH, dec.SHORT, dec.VWIRE):
            prev = None
            width = dec.getLayer().getWidth()
            wire_type = str(dec.getWireType())
        elif op == dec.RULE:
            width = dec.getRule().getWidth()
        elif op == dec.JUNCTION:
            prev = junctions[dec.getJunctionValue()]
        elif op in (dec.POINT, dec.POINT_EXT):
            point = list(dec.getPoint())
            curr = (point[0], point[1], dec.getLayer().getName())
            junctions[dec.getJunctionId()] = curr
            if prev is not None and prev != curr:
                shapes.append(('segment', *sorted((prev, curr)), width, wire_type))
            if op == dec.POINT_EXT:
                shapes.append(('extension', curr, tuple(point[2:])))
            prev = curr
        elif op in (dec.VIA, dec.TECH_VIA):
            via = dec.getVia() if op == dec.VIA else dec.getTechVia()
            shapes.append(('via', prev[:2], via.getName(),
                           tuple(sorted((v.getTechLayer().getName(), *box(v)) for v in via.getBoxes()))))
            prev = (prev[0], prev[1], dec.getLayer().getName())
        elif op == dec.RECT:
            # Public dbWire accessors decode the four RECT operands because
            # the pinned SWIG wrapper has no int-reference output typemap.
            idx = dec.getJunctionId()
            delta = tuple(wire.getData(idx+k) for k in range(4))
            shapes.append(('rect', dec.getLayer().getName(), prev, delta))
        elif op == dec.ITERM:
            t = dec.getITerm()
            shapes.append(('iterm', t.getInst().getName(), t.getMTerm().getName(), prev))
        elif op == dec.BTERM:
            shapes.append(('bterm', dec.getBTerm().getName(), prev))
        else:
            raise ValueError(f'Unsupported wire opcode {op} on {net.getName()}')
    return digest(sorted(shapes, key=repr))


def snapshot(path):
    db = odb.dbDatabase.create()
    odb.read_db(db, str(path))
    block = db.getChip().getBlock()
    insts, nets = {}, {}
    master_layers={}
    for i in block.getInsts():
        master_name=i.getMaster().getName()
        if master_name not in master_layers:
            master_layers[master_name]={t.getName():sorted({s.getTechLayer().getName()
                for mp in t.getMPins() for s in mp.getGeometry()}) for t in i.getMaster().getMTerms()}
        insts[i.getName()] = {
            'master': i.getMaster().getName(), 'location': list(i.getLocation()),
            'origin': list(i.getOrigin()), 'orient': str(i.getOrient()),
            'bbox': box(i.getBBox()), 'status': str(i.getPlacementStatus()),
            'dont_touch': i.isDoNotTouch(), 'macro': i.getMaster().isBlock(),
            'pins': {t.getMTerm().getName(): {
                'direction': str(t.getIoType()), 'type': str(t.getSigType()),
                'bbox': box(t.getBBox()), 'net': t.getNet().getName() if t.getNet() else None,
                'layers':master_layers[master_name][t.getMTerm().getName()],
            } for t in i.getITerms()},
        }
    for n in block.getNets():
        nets[n.getName()] = {
            'type': str(n.getSigType()), 'dont_touch': n.isDoNotTouch(),
            'terms': sorted([t.getInst().getName(), t.getMTerm().getName()] for t in n.getITerms()),
            'ports': sorted(t.getName() for t in n.getBTerms()),
            'wire': canonical_wire(n),
            'guides': sorted([g.getLayer().getName(), *box(g.getBox())] for g in n.getGuides()),
            'guide_via': sorted([g.getLayer().getName(),g.getViaLayer().getName(), *box(g.getBox())] for g in n.getGuides()),
            'pdn': sorted([str(s.getWireType()), sorted(
                [v.getTechLayer().getName() if v.getTechLayer() else 'VIA', *box(v)]
                for v in s.getWires())] for s in n.getSWires()),
        }
    counts = Counter(v['master'] for v in insts.values())
    out = {'source_sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest(),
           'dbu_per_micron': block.getDbUnitsPerMicron(),
           'instances': insts, 'nets': nets, 'die': box(block.getDieArea()),
           'counts': {'instances': len(insts), 'nets': len(nets),
                      'diodes': sum(c for m, c in counts.items() if '__diode_' in m),
                      'buffers': sum(c for m, c in counts.items() if re.search(r'__(?:clk)?buf_', m))}}
    odb.dbDatabase.destroy(db)
    return out


def graph(before, targets):
    insts, nets = before['instances'], before['nets']
    drivers, loads, anchors = set(), set(), {}
    for name in sorted(targets):
        n = nets[name]
        assert not n['ports'] and n['type'] == 'SIGNAL' and not n['dont_touch'], name
        ds = [p for p in n['terms'] if insts[p[0]]['pins'][p[1]]['direction'] == 'OUTPUT']
        assert len(ds) == 1, (name, ds)
        ls = [p for p in n['terms'] if p not in ds]
        drivers.add(ds[0][0])
        loads.update(p[0] for p in ls)
        anchors[name] = {'driver': ds[0], 'loads': [p for p in ls if '__diode_' not in insts[p[0]]['master']]}
    assert len(drivers) == 269 and not drivers.intersection(loads)
    assert not any(insts[n]['dont_touch'] for n in loads), 'Preexisting load dont-touch'
    assert {i['status'] for i in insts.values()} <= {'PLACED', 'FIRM', 'LOCKED'}
    return anchors, drivers, loads


def audit(before, after, targets, mode, seeds=None, round_before=None,
          antenna_diodes=None, antenna_round=None, probe2=False):
    anchors, drivers, _ = graph(before, targets)
    ai, bi = before['instances'], after['instances']
    an, bn = before['nets'], after['nets']
    errors, changes, displacements = [], {}, {}
    # P2.2 carries forward B3 only for registered antenna-born diodes.
    # Never manufacture a seed from the position returned by repair_antennas.
    diode_records = {n: dict(v) for n, v in (antenna_diodes or {}).items()}
    if antenna_round is not None:
        assert type(antenna_round) is int and 1 <= antenna_round <= 4
        assert mode == 'pre-drt' and round_before is not None
        for name in set(bi) - set(round_before['instances']):
            if '__diode_' in bi[name]['master'] and name not in ai:
                if name in diode_records or (seeds and name in seeds['instances']):
                    errors.append(['antenna_diode_birth_conflict', name])
                else:
                    diode_records[name] = {'round': antenna_round, 'master': bi[name]['master']}
    diode_total = sum('__diode_' in v['master'] for v in bi.values())
    if diode_total > 2587:
        errors.append(['diode_total_exceeded', diode_total])
    diode_positions = {}
    for name, record in sorted(diode_records.items()):
        new = bi.get(name)
        if (name in ai or '__diode_' not in record['master']
                or type(record['round']) is not int or not 1 <= record['round'] <= 4
                or (seeds and name in seeds['instances'])):
            errors.append(['invalid_antenna_diode_record', name])
        if new is None:
            errors.append(['removed_antenna_diode', name])
        elif new['master'] != record['master']:
            errors.append(['resized_antenna_diode', name])
        else:
            diode_positions[name] = {**record, 'location_dbu': new['location'],
                'orient': new['orient'], 'status': new['status']}
    init = mode == 'init'
    restored = mode == 'restored'
    for name, old in ai.items():
        new = bi.get(name)
        if new is None:
            errors.append(['removed_instance', name]); continue
        for key in ('master', 'location', 'origin', 'orient', 'bbox', 'macro'):
            if old[key] != new[key]:
                errors.append(['old_instance_' + key, name])
        expected = old['status'] if restored or old['status'] != 'PLACED' else 'FIRM'
        if new['status'] != expected:
            errors.append(['old_instance_status', name, expected, new['status']])
        expected_dt = old['dont_touch'] or (not restored and name in drivers)
        if new['dont_touch'] != expected_dt:
            errors.append(['old_instance_dont_touch', name])
        for pin, oldp in old['pins'].items():
            newp = new['pins'].get(pin)
            if newp is None:
                errors.append(['missing_pin', name, pin]); continue
            if {k:v for k,v in oldp.items() if k != 'net'} != {k:v for k,v in newp.items() if k != 'net'}:
                errors.append(['old_pin_geometry_or_type', name, pin])
            if oldp['net'] not in targets or init or oldp['type'] in ('POWER', 'GROUND'):
                if oldp['net'] != newp['net']:
                    errors.append(['old_protected_connection', name, pin])
    added = set(bi) - set(ai)
    if init and (added or set(bn) != set(an)):
        errors.append(['init_added_or_removed_objects', sorted(added)])
    for name, old in an.items():
        new = bn.get(name)
        if new is None:
            errors.append(['removed_net', name]); continue
        for side,value in (('before',old),('after',new)):
            if sorted([g[0],*g[2:]] for g in value['guide_via'])!=value['guides']:
                errors.append(['inconsistent_guide_metadata',side,name])
        expected_dt = old['dont_touch'] or (not restored and name not in targets and old['type'] not in ('POWER', 'GROUND'))
        if new['dont_touch'] != expected_dt:
            errors.append(['net_dont_touch', name])
        flags = {k: old[k] != new[k] for k in ('terms', 'ports', 'wire', 'guides', 'guide_via', 'pdn', 'type')}
        if flags['guides'] or flags['guide_via']:
            different=guide_geometry(old['guide_via'])!=guide_geometry(new['guide_via'])
            flags['guides']=different;flags['guide_via']=different
        flags.update(master_changed=False,location_changed=False,orient_changed=False,pin_geometry_changed=False)
        common=set(map(tuple,old['terms'])) & set(map(tuple,new['terms']))
        for inst,pin in common:
            if inst not in ai or inst not in bi:
                continue
            for key in ('master','location','orient'):
                flags[key+'_changed'] |= ai[inst][key]!=bi[inst][key]
            flags['pin_geometry_changed'] |= ai[inst]['pins'][pin]['bbox']!=bi[inst]['pins'][pin]['bbox']
        if any(flags.values()):
            changes[name] = flags
        if old['type'] in ('POWER', 'GROUND'):
            if any(flags[k] for k in ('pdn','wire','guides','guide_via','ports')):
                errors.append(['power_geometry', name])
            removed = set(map(tuple, old['terms'])) - set(map(tuple, new['terms']))
            newterms = set(map(tuple, new['terms'])) - set(map(tuple, old['terms']))
            if removed or any(i not in added for i,p in newterms):
                errors.append(['power_old_connection', name])
        elif name not in targets or init:
            # P2.1 permits wire observation only after primary DRT. All earlier
            # gates stay strict. Later antenna pre-DRT retains the measured
            # collateral but still checks every other field against d42.
            observe_wire = probe2 and (mode in ('post-drt','antenna','restored')
                or (mode == 'pre-drt' and round_before is not None
                    and antenna_diodes is not None and antenna_round is not None))
            hard_flags = {k:v for k,v in flags.items() if k != 'wire' or not observe_wire}
            if any(hard_flags.values()):
                errors.append(['protected_net_changed', name, flags])
    allowed = set(targets)
    for root, anchor in anchors.items():
        src = anchor['driver']
        start = bi[src[0]]['pins'][src[1]]['net']
        reached, stack, leaves = set(), [(start, ())], []
        while stack:
            netname, path = stack.pop()
            if netname in path or netname not in bn:
                errors.append(['loop_or_unmapped', root, netname]); break
            if netname in reached:
                errors.append(['duplicate_route_path', root, netname]); break
            reached.add(netname)
            n = bn[netname]
            if n['ports']:
                errors.append(['new_bterm', root, netname])
            outs = [p for p in n['terms'] if bi[p[0]]['pins'][p[1]]['direction'] == 'OUTPUT']
            if len(outs) != 1:
                errors.append(['multi_or_missing_driver', root, netname])
            for i,p in n['terms']:
                if [i,p] in outs or '__diode_' in bi[i]['master']:
                    continue
                if i in ai:
                    leaves.append([i,p]); continue
                if not re.search(r'__(?:clk)?buf_\d+$', bi[i]['master']):
                    errors.append(['unmapped_new_logic', i]); continue
                inputs = [q for q,v in bi[i]['pins'].items() if v['direction'] == 'INPUT' and v['type'] not in ('POWER', 'GROUND')]
                outputs = [v['net'] for v in bi[i]['pins'].values() if v['direction'] == 'OUTPUT']
                if inputs != [p] or len(outputs) != 1:
                    errors.append(['new_buffer_structure', i]); continue
                stack.append((outputs[0], path + (netname,)))
        if sorted(leaves) != sorted(anchor['loads']):
            errors.append(['anchor_changed', root])
        allowed.update(reached)
    for name in set(bn) - set(an):
        if name not in allowed:
            errors.append(['unmapped_new_net', name])
    for name in added:
        master=bi[name]['master']
        signal_pins=[v for v in bi[name]['pins'].values() if v['type'] not in ('POWER','GROUND')]
        if signal_pins:
            if not re.search(r'__(?:(?:clk)?buf|diode)_\d+$',master):
                errors.append(['unclassified_new_signal_cell',name,master])
        elif not re.search(r'__(?:fill|decap|tapvpwrvgnd)_\d+$',master):
            errors.append(['unclassified_new_physical_cell',name,master])
        for p,v in bi[name]['pins'].items():
            if v['net'] is None:
                errors.append(['new_disconnected_pin', name, p])
            if v['type'] in ('POWER','GROUND') and v['net'] not in an:
                errors.append(['new_power_missing', name, p])
            elif v['type'] in ('POWER','GROUND') and an[v['net']]['type']!=v['type']:
                errors.append(['new_power_polarity_wrong',name,p])
        antenna_diode = name in diode_records and '__diode_' in master
        if '__diode_' in master and not antenna_diode:
            errors.append(['unregistered_new_diode', name])
        # The coordinator waived only antenna-diode delta. Buffers still need
        # their real pre-legalize repair_design seeds at every legalized gate.
        if signal_pins and not antenna_diode and mode not in ('init','repair'):
            if seeds is None or name not in seeds['instances']:
                errors.append(['missing_prelegalize_seed',name])
            elif (not isinstance(seeds.get('dbu_per_micron'),int)
                  or seeds['dbu_per_micron']<=0
                  or seeds['dbu_per_micron']!=after.get('dbu_per_micron')):
                errors.append(['missing_or_mismatched_seed_units',name])
            else:
                seed=seeds['instances'][name]['location']
                delta=[a-b for a,b in zip(bi[name]['location'],seed)]
                displacements[name]={'seed_dbu':seed,'location_dbu':bi[name]['location'],
                                     'delta_dbu':delta,'seed_source_sha256':seeds['source_sha256']}
                if len(delta)!=2 or any(abs(d)>225*seeds['dbu_per_micron'] for d in delta):
                    errors.append(['new_displacement_exceeded',name])
        if round_before and name in round_before['instances']:
            prior=round_before['instances'][name]
            if prior['status'] in ('FIRM','LOCKED'):
                for key in ('master','location','origin','orient','bbox','pins'):
                    if prior[key]!=bi[name][key]:
                        errors.append(['previous_new_fixed_cell_changed',name,key])
    if mode == 'pre-drt':
        if round_before is None:
            errors.append(['missing_round_before'])
        # d42 remains the scope/placement reference. The topology and wire
        # reference is the snapshot immediately before THIS mutation only.
        rn=round_before['nets'] if round_before else {}
        for name in allowed:
            topology_changed=(name not in rn or any(bn[name][k]!=rn[name][k] for k in ('terms','ports')))
            if name in rn and topology_changed and bn[name]['wire'] is not None:
                errors.append(['stale_split_wire',name,{'round_before_wire':rn[name]['wire'],
                                                     'current_wire':bn[name]['wire']}])
            if len(bn[name]['terms']) > 1 and topology_changed:
                if not bn[name]['guides']:
                    errors.append(['missing_new_guides', name])
                for i,p in bn[name]['terms']:
                    bb=bi[i]['pins'][p]['bbox']
                    if not any(bb[0] <= g[3] and g[1] <= bb[2] and bb[1] <= g[4] and g[2] <= bb[3] for g in bn[name]['guides']):
                        errors.append(['pin_outside_guides', name, i,p])
                # Guides are 3D boxes. Every signal pin must reach one common
                # connected guide component, including the via-layer span.
                levels={'li1':0,**{'met'+str(k):k for k in range(1,6)}}
                gs=bn[name]['guide_via'];parent=list(range(len(gs)))
                def root(k):
                    while parent[k]!=k:
                        parent[k]=parent[parent[k]];k=parent[k]
                    return k
                spans=[sorted((levels[g[0]],levels[g[1]])) for g in gs]
                for a,ga in enumerate(gs):
                    for b,gb in enumerate(gs[:a]):
                        if (ga[2]<=gb[4] and gb[2]<=ga[4] and ga[3]<=gb[5] and gb[3]<=ga[5]
                            and spans[a][0]<=spans[b][1]+1 and spans[b][0]<=spans[a][1]+1):
                            parent[root(a)]=root(b)
                common=None
                for i,p in bn[name]['terms']:
                    if '__diode_' in bi[i]['master']:
                        continue
                    pin=bi[i]['pins'][p];bb=pin['bbox']
                    components={root(a) for a,g in enumerate(gs)
                        if bb[0]<=g[4] and g[2]<=bb[2] and bb[1]<=g[5] and g[3]<=bb[3]
                        and any(spans[a][0]<=levels[layer]<=spans[a][1] for layer in pin['layers'])}
                    common=components if common is None else common & components
                if not common:
                    errors.append(['disconnected_guide_components_or_pin_layers',name])
    result = {'mode':mode, 'passed':not errors, 'errors':errors,
              'counts':after['counts'], 'changed_nets':changes,
              'new_instances':sorted(added), 'allowed_target_descendants':sorted(allowed),
              'new_signal_displacements':displacements,
              'antenna_diodes':diode_records,
              'new_antenna_diode_positions':diode_positions,
              'diode_total':diode_total, 'dbu_per_micron':after.get('dbu_per_micron'),
              'antenna_diodes_sha256':digest(diode_records),
              'diode_delta_status':'delta diode: không kiểm, đã miễn theo quyết định',
              'round_before_sha256':round_before['source_sha256'] if round_before else None,
              'outside_target_changed':sum(n not in targets and an[n]['type'] not in ('POWER','GROUND') for n in changes),
              'clock_changed':sum(an[n]['type']=='CLOCK' for n in changes)}
    protected_wire = {n:{'clock':an[n]['type']=='CLOCK', 'type':an[n]['type'],
                         'before_wire_sha256':an[n]['wire'], 'after_wire_sha256':bn[n]['wire']}
                      for n,f in sorted(changes.items()) if f['wire'] and n not in targets
                      and an[n]['type'] not in ('POWER','GROUND')}
    result['protected_wire_changes'] = protected_wire
    result['protected_wire_summary'] = {'count':len(protected_wire),
        'clock_count':sum(v['clock'] for v in protected_wire.values()),
        'nonclock_count':sum(not v['clock'] for v in protected_wire.values()),
        'probe1_count':101, 'delta_from_probe1':len(protected_wire)-101,
        'policy':'P2.1 observation after DRT' if probe2 else 'strict Probe 1 gate'}
    return result


def read(path):
    with gzip.open(path,'rt') as f:
        return json.load(f)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('odb',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--before',type=Path);p.add_argument('--mode',default='init')
    p.add_argument('--seeds',type=Path)
    p.add_argument('--round-before',type=Path)
    p.add_argument('--antenna-diodes',type=Path)
    p.add_argument('--initialize-antenna-diodes',action='store_true')
    p.add_argument('--record-antenna-round',type=int)
    p.add_argument('--probe2',action='store_true')
    args=p.parse_args()
    data=snapshot(args.odb)
    with gzip.open(str(args.output)+'.json.gz','wt') as f:
        json.dump(data,f,separators=(',',':'))
    targets0=json.loads(Path('/work/reports/m6-l2/soc-T043/baseline/target-nets.json').read_text())['probe1_data_nets']
    mapped={n.replace('\\',''):n for n in data['nets']}
    assert len(mapped)==len(data['nets']), 'Non-bijective name normalization'
    targets={mapped[n] for n in targets0}
    if args.before:
        if args.initialize_antenna_diodes:
            assert args.mode == 'init' and args.antenna_diodes is not None
            assert not args.antenna_diodes.exists(), 'Antenna ledger already exists'
            args.antenna_diodes.write_text('{}\n')
        diode_records = json.loads(args.antenna_diodes.read_text()) if args.antenna_diodes else {}
        result=audit(read(args.before),data,targets,args.mode,read(args.seeds) if args.seeds else None,
                     read(args.round_before) if args.round_before else None,
                     diode_records,args.record_antenna_round,probe2=args.probe2)
        legacy=json.loads((Path(__file__).resolve().parents[1]/'preflight/legacy221.json').read_text())
        assert len(legacy)==221 and not (set(legacy)&targets)
        result['legacy221_total']=len(legacy)
        result['legacy221_changed']=len(set(legacy)&set(result['changed_nets']))
        if result['passed'] and args.record_antenna_round is not None:
            assert args.antenna_diodes is not None, 'Missing antenna ledger path'
            args.antenna_diodes.write_text(json.dumps(result['antenna_diodes'],indent=2)+'\n')
    else:
        anchors,drivers,loads=graph(data,targets)
        result={'passed':True,'counts':data['counts'],'anchors':anchors,
                'drivers':sorted(drivers),'loads':sorted(loads),
                'status':dict(Counter(i['status'] for i in data['instances'].values())),
                'net_types':dict(Counter(n['type'] for n in data['nets'].values()))}
    args.output.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
    print('H1_AUDIT',args.mode,'PASS' if result['passed'] else 'FAIL',flush=True)
    if not result['passed']:
        raise SystemExit(3)


if __name__=='__main__':
    main()
