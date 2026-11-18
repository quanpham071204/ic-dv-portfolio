"""Hash all pre-probe inputs and register immutable baseline/prediction evidence."""
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[5]
SOC=ROOT/'SoC'
BASE=SOC/'reports/m6-l2/soc-T044-H1'


def has_hashed_prefix(content,wanted):
 """Prove the old bytes are a prefix; legacy manifests store only SHA256."""
 prefix=hashlib.sha256()
 if prefix.hexdigest()==wanted:return True
 for offset in range(len(content)):
  prefix.update(content[offset:offset+1])
  if prefix.hexdigest()==wanted:return True
 return False


def refresh_manifest_only():
 """Rehash prepared evidence without rewriting baseline or invoking EDA tools."""
 old=json.loads((BASE/'manifest.json').read_text())
 assert old['parent_sha256']=='0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4'
 mutable={str(p.relative_to(ROOT)) for p in (BASE/'source').glob('*') if p.is_file()}
 mutable.update(str((BASE/p).relative_to(ROOT)) for p in ('allocation.json','preparation-commit.json','preflight/regression-b3-decision.json'))
 mutable.update({'AI/T044-H1-BAOCAO.md','AI/NOTES.md'})
 decision='AI/T044-H1-RASOAT-DE.md'
 assert hashlib.sha256((ROOT/decision).read_bytes()).hexdigest()=='674c64065c34e9c5b79d0aecc082fb21e275301b5d777b609fa2881cdc07fd57', 'Unexpected coordinator decision'
 mutable.add(decision)
 review='AI/T044-H1-RASOAT-CHAY.md'
 refreshed={}
 for name,wanted in old['files'].items():
  p=Path(name) if name.startswith('/') else ROOT/name
  content=p.read_bytes()
  actual=hashlib.sha256(content).hexdigest()
  assert (name in mutable or actual==wanted
          or (name==review and has_hashed_prefix(content,wanted))), ('Unapproved input change',name)
  refreshed[name]=actual
 evidence=mutable|{review,'AI/T044-H1-BAOCAO.md','AI/NOTES.md'}
 for name in sorted(evidence):
  if name not in refreshed:
   refreshed[name]=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
 parent=next(v for k,v in refreshed.items() if k.endswith('/42-soc-repairantennaspostdrt/soc_top.odb'))
 assert parent==old['parent_sha256'], 'Physical parent changed'
 new={**old,'generated':datetime.now(timezone.utc).isoformat(),
      'preparation_parent_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
      'refresh_method':'Rehash all existing inputs; review append-only verified by prefix SHA256; reject other changes outside corrective scope; no EDA tools',
      'execution_state':json.loads((BASE/'allocation.json').read_text())['state'],
      'files':dict(sorted(refreshed.items()))}
 assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()==old['branch']=='claude/keen-ptolemy-87e1d3'
 assert not (BASE/'soc-T044-H1-1/started.txt').exists()
 assert not (BASE/'runtime/runs/soc-T044-H1-1').exists()
 (BASE/'manifest.json').write_text(json.dumps(new,indent=2)+'\n')
 print('MANIFEST_REFRESHED',len(refreshed),'files; all old immutable inputs matched; no started')


if '--refresh-manifest-only' in sys.argv:
 refresh_manifest_only()
 raise SystemExit(0)

REF=SOC/'reports/m6-l2/soc-T043'
RUN=SOC/'openlane/soc/runs'
OUT=BASE/'baseline'
OUT.mkdir(exist_ok=True)
files={}
def record(p):
 p=Path(p)
 key=str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)
 files[key]=hashlib.sha256(p.read_bytes()).hexdigest()
 return files[key]
def read(p):return json.loads(Path(p).read_text())
def map_path(s):
 if s.startswith('/work/'):return SOC/s[6:]
 if s.startswith('/pdk/'):return Path.home()/'m6-pdk'/s[5:]
 return None
for name in ('AGENTS.md','T044-YEUCAU.md','T044-H1-DE-merged.md','T044-H1-RASOAT-DE.md','T044-H1-RASOAT-CHAY.md','T044-H1-DE.md','T044-H1-DE-alt.md','T044-H1-BAOCAO.md','NOTES.md'):
 record(ROOT/'AI'/name)
for p in (BASE/'source').glob('*'):
 if p.is_file():record(p)
for p in (SOC/'openlane/soc').glob('*'):
 if p.is_file() and p.suffix in ('.py','.tcl','.json','.sdc','.v','.sh'):record(p)
for p in (SOC/'rtl').rglob('*'):
 if p.is_file() and p.suffix in ('.sv','.v'):record(p)
for p in (REF/'baseline').rglob('*'):
 if p.is_file():record(p)
for p in (BASE/'preflight').rglob('*'):
 if p.is_file():record(p)
for name in ('prediction.md','experiments-entry.md','allocation.json','preparation-commit.json','.gitignore','.gitattributes'):
 record(BASE/name)
record(BASE/'runtime/d42-manifest.json.gz')
for external,wanted in [
 (Path.home()/'soc-teleport-H1/SoC/reports/m6-l2/soc-T044-H1/drt0218-and-api-audit.json','fce0b3d2c14f23b49d80f0e1c303c928311eec2d72e566636ac4f121c71414e0'),
 (Path.home()/'soc-teleport-H1/SoC/reports/m6-l2/soc-T044-H1-alt/probe1-probe2-diagnosis.json','6783ac3c3a3428cadaa07925a8970968d289eaf32e34e0c237bf054a01909000')]:
 assert record(external)==wanted,(external,'Source mismatch')
for stage in ('42-soc-repairantennaspostdrt','51-odb-cellfrequencytables'):
 for name in ('soc_top.odb','soc_top.def','state_out.json'):
  record(RUN/'soc-25mhz-T042-d'/stage/name)
record(RUN/'soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.sdc')
for run in ('soc-25mhz-T042-d','soc-T043-probe2'):
 record(RUN/run/'resolved.json')
 resolved=read(RUN/run/'resolved.json')
 def walk(x):
  if isinstance(x,dict):
   for v in x.values():walk(v)
  elif isinstance(x,list):
   for v in x:walk(v)
  elif isinstance(x,str):
   p=map_path(x)
   if p and p.is_file():record(p)
 walk(resolved)

refsta=RUN/'soc-T043-probe2/02-soc-t043baselinesta'
finalsta=RUN/'soc-25mhz-T042-d/53-openroad-stapostpnr'
a,b=read(refsta/'state_out.json'),read(finalsta/'state_out.json')
prefixes=('design__max_slew_violation__count','design__max_cap_violation__count','timing__setup__ws',
          'timing__hold__ws','timing__setup_vio__count','timing__hold_vio__count')
keys=[k for k in a['metrics'] if '__corner:' in k and k.split('__corner:')[0] in prefixes]
assert len(keys)==54 and all(a['metrics'][k]==b['metrics'][k] for k in keys)
check_hashes={}
for p in sorted(refsta.glob('*/checks.rpt')):
 q=finalsta/p.parent.name/p.name
 assert p.read_bytes()==q.read_bytes(),p
 check_hashes[p.parent.name]=record(p);record(q)
 record(p.parent/'sta.log')
 for ep in p.parent.glob('_env*.tcl'):record(ep)
for stage in ('01-soc-t043baselinercx','02-soc-t043baselinesta'):
 for name in ('state_in.json','state_out.json','config.json'):
  p=RUN/'soc-T043-probe2'/stage/name
  if p.exists():record(p)
for path in read(RUN/'soc-T043-probe2/01-soc-t043baselinercx/state_out.json')['spef'].values():record(map_path(path))
for path in read(RUN/'soc-25mhz-T042-d/53-openroad-stapostpnr/state_in.json')['spef'].values():record(map_path(path))
assert read(refsta/'state_in.json')['odb']==a['odb']
assert a['odb'].endswith('/42-soc-repairantennaspostdrt/soc_top.odb')
rows=list(csv.DictReader((REF/'baseline/violations.csv').open()))
assert len(rows)==4536
with gzip.open(BASE/'runtime/d42-manifest.json.gz','rt') as f:raw_manifest=json.load(f)
anchors=read(BASE/'preflight/target-anchors.json')
driver_masters={raw_manifest['instances'][a['driver'][0]]['master'] for a in anchors.values()}
tt=next(Path(p) for h in read(BASE/'preflight/hold-paths.json') if h['corner'].startswith('nom_tt')
        for p in h['libs'] if '/sky130_fd_sc_hd/lib/' in p)
libpath=map_path(str(tt));libtext=libpath.read_text()
positions=list(re.finditer(r'\bcell\s*\(\s*"([^"]+)"\s*\)\s*\{',libtext))
functions={}
for index,match in enumerate(positions):
 name=match[1]
 if name not in driver_masters:continue
 text=libtext[match.start():positions[index+1].start() if index+1<len(positions) else len(libtext)]
 functions[name]={'functions':sorted(set(re.findall(r'\bfunction\s*:\s*"([^"]+)"',text))),
                  'has_ff_or_latch':bool(re.search(r'\b(?:ff|latch)\s*\(',text))}
assert set(functions)==driver_masters
assert not any(v['has_ff_or_latch'] for v in functions.values())
delay={n:{'master':raw_manifest['instances'][n]['master'],
          **functions[raw_manifest['instances'][n]['master']]} for n in ('wire1977','wire3585','hold1936')}
assert all(v['functions'] and all(re.sub(r'[()\s]','',s)=='A' for s in v['functions']) for v in delay.values())
(OUT/'driver-functions.json').write_text(json.dumps({'source':str(libpath),'sha256':record(libpath),
     'driver_instances':len(anchors),'driver_masters':functions,'delay_cells':delay},indent=2)+'\n')
pinmap={('/'.join([i,p])).replace('\\',''):'/'.join([i,p])
        for i,inst in raw_manifest['instances'].items() for p in inst['pins']}
netmap={n.replace('\\',''):n for n in raw_manifest['nets']}
assert len(pinmap)==sum(len(i['pins']) for i in raw_manifest['instances'].values())
assert len(netmap)==len(raw_manifest['nets'])
with gzip.open(BASE/'preflight/all-h1-branches-42-soc-repairantennaspostdrt.json.gz','rt') as f:branches=json.load(f)['nets']
for row in rows:
 row.update(pin_db=pinmap[row['pin']],driver_db=pinmap[row['driver']],net_db=netmap[row['net']],
            in_h1=row['net'] in branches,
            hpwl_pin_center_um=branches[row['net']]['hpwl_pin_center_um'] if row['net'] in branches else 'OUTSIDE_H1_SCOPE',
            geometry_odb_sha256=raw_manifest['source_sha256'])
(OUT/'pin-name-map.json').write_text(json.dumps({n:pinmap[n] for n in sorted({r['pin'] for r in rows}|{r['driver'] for r in rows})},indent=2)+'\n')
for corner in sorted({r['corner'] for r in rows}):
 values=[r for r in rows if r['corner']==corner]
 with (OUT/('violations-'+corner+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(values[0]));w.writeheader();w.writerows(values)
summary={corner:{kind:sum(r['corner']==corner and r['check']==kind and r['exempt']=='False' for r in rows)
          for kind in ('slew','cap')} for corner in check_hashes}
(OUT/'reference-audit.json').write_text(json.dumps({'odb42_sha256':record(map_path(a['odb'])),
 'reference':'T043-probe2 baseline RCX/STA on d42; fresh before original repair',
 'metrics_equal':{k:a['metrics'][k] for k in keys},'metric_count':len(keys),'checks_sha256':check_hashes,
 'violation_rows':len(rows),'corners':summary,'inherited_stage40_not_used':True,
 'query_limit_targets':1,'STA_MAX_VIOLATOR_COUNT':read(REF/'baseline/resolved.json').get('STA_MAX_VIOLATOR_COUNT'),
 'default_sta_limit_if_null':999999999},indent=2)+'\n')
for name in ('top-nets.json','top-net-loads.csv','top-net-stages.csv'):
 (OUT/name).write_bytes((REF/'baseline'/name).read_bytes())
for p in OUT.glob('*'):record(p)
(BASE/'manifest.json').write_text(json.dumps({'generated':datetime.now(timezone.utc).isoformat(),
 'branch':subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
 'preparation_parent_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
 'tag':'soc-T044-H1-1','role':'one probe only','physical_parent':'T042-d stage42',
 'parent_sha256':'0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4',
 'files':files},indent=2)+'\n')
print('MANIFEST_COMPLETE',len(files),'files; 54 metrics; 4536 rows')
