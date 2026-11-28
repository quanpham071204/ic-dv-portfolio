"""Read-only baseline manifest and independent per-net flags for failed T043 D4."""
from collections import Counter
import gzip
import json
from pathlib import Path
from audit_t044_h1 import snapshot, graph, digest

BASE=Path('/work/reports/m6-l2/soc-T044-H1')
RUN=Path('/work/openlane/soc/runs')
OUT=BASE/'preflight'
RAW=Path('/out')
labels={
 'd42':RUN/'soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb',
 'before':RUN/'soc-T043-probe2/03-soc-t043repairelectrical/before-repair.odb',
 'repair':RUN/'soc-T043-probe2/03-soc-t043repairelectrical/after-repair.odb',
 'placement':RUN/'soc-T043-probe2/03-soc-t043repairelectrical/after-placement.odb'}
snaps={}
for label,path in labels.items():
 print('READ_ONLY_SNAPSHOT',label,flush=True)
 snaps[label]=snapshot(path)
 with gzip.open(RAW/(label+'-manifest.json.gz'),'wt') as f:json.dump(snaps[label],f,separators=(',',':'))
 print('READ_ONLY_SNAPSHOT_COMPLETE',label,snaps[label]['counts'],flush=True)
# Keep raw names authoritative; normalization must be one-to-one.
before=snaps['d42'];mapping={n.replace('\\',''):n for n in before['nets']}
assert len(mapping)==len(before['nets'])
targets={mapping[n] for n in json.loads(Path('/work/reports/m6-l2/soc-T043/baseline/target-nets.json').read_text())['probe1_data_nets']}
anchors,drivers,loads=graph(before,targets)
result={'source_sha256':{k:v['source_sha256'] for k,v in snaps.items()},'counts':before['counts'],
 'status':dict(Counter(i['status'] for i in before['instances'].values())),
 'protected_signal_clock_nets':sum(n['type'] not in ('POWER','GROUND') and name not in targets for name,n in before['nets'].items()),
 'driver_count':len(drivers),'load_instances':len(loads),'diode_loads':sum('__diode_' in before['instances'][i]['master'] for i in loads),
 'functional_loads':sum('__diode_' not in before['instances'][i]['master'] for i in loads),
 'driver_load_intersection':len(drivers&loads),'snapshots':{}}
for label in ('repair','placement'):
 current=snaps[label];rows=[]
 for net,old in before['nets'].items():
  if old['type'] in ('POWER','GROUND'):continue
  new=current['nets'].get(net)
  common=set(map(tuple,old['terms']))&set(map(tuple,new['terms'])) if new else set()
  flags={k:False for k in ('master_changed','location_changed','orient_changed','pin_geometry_changed')}
  for i,p in common:
   a,b=before['instances'][i],current['instances'][i]
   for k,f in (('master','master_changed'),('location','location_changed'),('orient','orient_changed')):
    flags[f]|=a[k]!=b[k]
   flags['pin_geometry_changed']|=a['pins'][p]['bbox']!=b['pins'][p]['bbox']
  flags['connectivity_changed']=new is None or old['terms']!=new['terms'] or old['ports']!=new['ports']
  rows.append({'net_db':net,'target':net in targets,**flags})
 import csv
 with (OUT/(label+'-net-flags.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 fields=list(flags)
 result['snapshots'][label]={'all':{k:sum(r[k] for r in rows) for k in fields},
  'outside':{k:sum(r[k] and not r['target'] for r in rows) for k in fields},
  'union_master_location_orient':sum(any(r[k] for k in fields[:3]) for r in rows),
  'union_master_location_pin_geometry':sum(any(r[k] for k in ('master_changed','location_changed','pin_geometry_changed')) for r in rows),
  'orient_not_pin_geometry':sum(r['orient_changed'] and not r['pin_geometry_changed'] for r in rows),
  'pin_geometry_not_orient':sum(r['pin_geometry_changed'] and not r['orient_changed'] for r in rows),
  'outside_union_master_location_orient':sum(any(r[k] for k in ('master_changed','location_changed','orient_changed')) and not r['target'] for r in rows),
  'outside_union_master_location_pin_geometry':sum(any(r[k] for k in ('master_changed','location_changed','pin_geometry_changed')) and not r['target'] for r in rows),
  'outside_difference':sum((int(any(r[k] for k in ('master_changed','location_changed','orient_changed')))-int(any(r[k] for k in ('master_changed','location_changed','pin_geometry_changed')))) for r in rows if not r['target']),
  'old_instances_orient_changed':sum(before['instances'][i]['orient']!=v['orient'] for i,v in current['instances'].items() if i in before['instances'])}
(OUT/'baseline-geometry-summary.json').write_text(json.dumps(result,indent=2)+'\n')
(OUT/'target-anchors.json').write_text(json.dumps(anchors,indent=2)+'\n')
print('READ_ONLY_COMPLETE',json.dumps(result),flush=True)
