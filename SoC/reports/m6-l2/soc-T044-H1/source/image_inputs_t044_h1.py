"""Read-only input hashes and complete 3D guide/pin-layer metadata for d42."""
import gzip
import hashlib
import json
from pathlib import Path
import odb
from audit_t044_h1 import box,read
BASE=Path('/work/reports/m6-l2/soc-T044-H1')
RAW=Path('/out')
data=read(RAW/'d42-manifest.json.gz')
source=Path('/work/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb')
assert hashlib.sha256(source.read_bytes()).hexdigest()==data['source_sha256']
db=odb.dbDatabase.create();odb.read_db(db,str(source));block=db.getChip().getBlock()
master_layers={}
for i in block.getInsts():
 name=i.getMaster().getName()
 if name not in master_layers:
  master_layers[name]={t.getName():sorted({s.getTechLayer().getName() for mp in t.getMPins() for s in mp.getGeometry()}) for t in i.getMaster().getMTerms()}
 for pn,p in data['instances'][i.getName()]['pins'].items():p['layers']=master_layers[name][pn]
for n in block.getNets():
 data['nets'][n.getName()]['guide_via']=sorted([g.getLayer().getName(),g.getViaLayer().getName(),*box(g.getBox())] for g in n.getGuides())
with gzip.open(RAW/'d42-manifest.json.gz','wt') as f:json.dump(data,f,separators=(',',':'))
package=Path('/nix/store/ss2cw3sxbrwwx9jl0rrppbw4kgcmgi2n-python3-3.11.9-env/lib/python3.11/site-packages/openlane')
files=[package/'scripts/base.sdc',package/'scripts/openroad/common/io.tcl',package/'scripts/openroad/common/resizer.tcl',
 package/'scripts/openroad/rcx.tcl',package/'scripts/openroad/sta/corner.tcl',package/'scripts/openroad/common/set_rc.tcl',
 package/'scripts/openroad/common/dpl_cell_pad.tcl',package/'scripts/openroad/common/set_power_nets.tcl',
 Path('/nix/store/zzypcxbrgw1qink1l7fwgwpbk7fvdwpg-openroad/bin/.openroad-wrapped')]
for r in json.loads((BASE/'preflight/hold-paths.json').read_text()):
 files.extend([Path(r['source_sdc']),Path(r['source_spef']),*map(Path,r['libs'])])
result={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(files))}
(BASE/'preflight/image-inputs.json').write_text(json.dumps({'files':result,
 'd42_manifest_sha256':hashlib.sha256((RAW/'d42-manifest.json.gz').read_bytes()).hexdigest(),
 'guides_include_via_layer':True,'pins_include_layers':True},indent=2)+'\n')
print('H1_IMAGE_INPUT_HASHES',len(result),'3D guide metadata complete',flush=True)
