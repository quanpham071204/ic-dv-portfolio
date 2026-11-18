"""Read-only inspection of pinned OpenDB and Tcl bindings; never mutate the DB."""
import collections
import hashlib
import json
from pathlib import Path
import openroad
import odb

BASE = Path('/work/reports/m6-l2/soc-T044-H1')
odb_path = Path('/work/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb')
tech = openroad.Tech()
design = openroad.Design(tech)
design.readDb(str(odb_path))
block = design.getBlock()
inst = next(iter(block.getInsts()))
net = next(n for n in block.getNets() if n.getWire())
term = next(iter(inst.getITerms()))
wire = net.getWire()
guide = next(iter(net.getGuides()), None)
def public(obj):
    return [n for n in dir(obj) if not n.startswith('_')]
api = {k: public(v) for k,v in {'inst':inst, 'net':net, 'iterm':term,
       'decoder':odb.dbWireDecoder(), 'guide':guide, 'wire':wire}.items()}
tcl = {}
for name in ('detailed_placement','global_route','repair_antennas','repair_design',
             'report_parasitic_annotation','check_antennas'):
    tcl[name] = design.evalTclString('info body '+name)
tcl['status_binding'] = design.evalTclString('info commands ::odb::dbInst_setPlacementStatus')
counts=collections.Counter(str(i.getPlacementStatus()) for i in block.getInsts())
netcounts=collections.Counter(str(n.getSigType()) for n in block.getNets())
result={'odb_sha256':hashlib.sha256(odb_path.read_bytes()).hexdigest(),
        'instance_status':dict(counts),'net_types':dict(netcounts),'api':api,'tcl':tcl}
(BASE/'preflight/bindings.json').write_text(json.dumps(result,indent=2)+'\n')
print('READ_ONLY_BINDINGS_COMPLETE',dict(counts),dict(netcounts),flush=True)
