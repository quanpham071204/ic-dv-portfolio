"""Read-only audit of d, the protected pre-repair DB and the final d DB."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import odb

ROOT = Path('/work')
RUN = ROOT / 'openlane/soc/runs'
BASE = ROOT / 'reports/m6-l2/soc-T043/baseline'


def decode(name):
    return name.replace('\\', '')


def read(path):
    db = odb.dbDatabase.create()
    odb.read_db(db, str(path))
    block = db.getChip().getBlock()
    nets = {}
    for n in block.getNets():
        if str(n.getSigType()) in ('POWER', 'GROUND'):
            continue
        nets[decode(n.getName())] = sorted(
            (decode(t.getInst().getName()), decode(t.getMTerm().getName()),
             t.getInst().getMaster().getName(), tuple(t.getInst().getLocation()))
            for t in n.getITerms())
    flags = {decode(n.getName()): n.isDoNotTouch() for n in block.getNets()}
    clocks = [decode(n.getName()) for n in block.getNets() if str(n.getSigType()) == 'CLOCK']
    macros = {decode(i.getName()): [tuple(i.getLocation()), str(i.getOrient()), str(i.getPlacementStatus())]
              for i in block.getInsts() if i.getMaster().isBlock()}
    result = {'nets': nets, 'flags': flags, 'clocks': clocks, 'macros': macros}
    odb.dbDatabase.destroy(db)
    return result


paths = [RUN / 'soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb',
         RUN / 'soc-T043-probe1/03-soc-t043repairelectrical/before-repair.odb',
         RUN / 'soc-25mhz-T042-d/51-odb-cellfrequencytables/soc_top.odb']
a, b, c = [read(p) for p in paths]
targets = set(json.loads((BASE / 'target-nets.json').read_text())['probe1_data_nets'])
assert a['nets'] == b['nets'] == c['nets']
assert a['macros'] == b['macros'] == c['macros'] and len(a['macros']) == 16
assert all(b['flags'][n] == (a['flags'][n] or n not in targets) for n in a['flags'])
assert all(b['flags'][n] for n in b['clocks'])
print(json.dumps({'source_sha256': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
    'd42_d51_and_pre_repair_signal_net_signatures_equal': True,
    'signal_net_signatures_compared': len(a['nets']),
    'pre_repair_dont_touch_exactly_as_declared': True,
    'protected_nets': sum(b['flags'].values()), 'unprotected_target_nets': len(targets),
    'protected_clock_nets': len(b['clocks']), 'unchanged_fixed_macros': len(a['macros']),
    'after_repair_scope': 'UNVERIFIED: no persisted after-repair DB'}, indent=2))
