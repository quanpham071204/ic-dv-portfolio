"""Read-only comparison of the three persisted DBs from failed D4 probe2."""
from collections import Counter
import hashlib
import json
from pathlib import Path

import odb

ROOT = Path('/work')
STAGE = ROOT / 'openlane/soc/runs/soc-T043-probe2/03-soc-t043repairelectrical'
TARGETS = set(json.loads((ROOT / 'reports/m6-l2/soc-T043/baseline/target-nets.json')
                        .read_text())['probe1_data_nets'])


def decode(name):
    return name.replace('\\', '')


def read(path):
    db = odb.dbDatabase.create()
    odb.read_db(db, str(path))
    block = db.getChip().getBlock()
    nets = {}
    for net in block.getNets():
        terms = {decode(t.getInst().getName()) + '/' + t.getMTerm().getName():
                 (t.getInst().getMaster().getName(), tuple(t.getInst().getLocation()))
                 for t in net.getITerms()}
        nets[decode(net.getName())] = {
            'terms': terms, 'ports': sorted(t.getName() for t in net.getBTerms()),
            'type': str(net.getSigType()), 'dont_touch': net.isDoNotTouch(),
            'guides': len(list(net.getGuides())), 'has_wire': bool(net.getWire()),
        }
    instances = {decode(i.getName()): {
        'master': i.getMaster().getName(), 'location': tuple(i.getLocation()),
        'orientation': str(i.getOrient()), 'status': str(i.getPlacementStatus()),
        'macro': i.getMaster().isBlock(),
        'power_ground': sorted((t.getMTerm().getName(),
                                decode(t.getNet().getName()) if t.getNet() else None)
                               for t in i.getITerms()
                               if str(t.getSigType()) in ('POWER', 'GROUND')),
    } for i in block.getInsts()}
    masters = Counter(i['master'] for i in instances.values())
    die = block.getDieArea()
    result = {
        'source': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'nets': nets, 'instances': instances,
        'totals': {
            'instances': len(instances), 'nets': len(nets),
            'diodes': sum(c for m, c in masters.items() if '__diode_' in m),
            'buffers': sum(c for m, c in masters.items() if '__buf_' in m or '__clkbuf_' in m),
        },
        'die_dbu': [die.xMin(), die.yMin(), die.xMax(), die.yMax()],
    }
    odb.dbDatabase.destroy(db)
    return result


def compare(before, after):
    an, bn = before['nets'], after['nets']
    ai, bi = before['instances'], after['instances']
    changed = {}
    for name, old in an.items():
        if old['type'] in ('POWER', 'GROUND'):
            continue
        new = bn.get(name)
        if new and old['terms'] == new['terms'] and old['ports'] == new['ports']:
            continue
        old_terms, new_terms = old['terms'], new['terms'] if new else {}
        common = set(old_terms) & set(new_terms)
        changed[name] = {
            'target': name in TARGETS, 'clock': old['type'] == 'CLOCK',
            'protected': old['dont_touch'],
            'connectivity_changed': set(old_terms) != set(new_terms)
                                    or old['ports'] != (new['ports'] if new else []),
            'master_changed_pins': sorted(p for p in common if old_terms[p][0] != new_terms[p][0]),
            'moved_pins': sorted(p for p in common if old_terms[p][1] != new_terms[p][1]),
        }
    new_nets = sorted(set(bn) - set(an))
    new_instances = sorted(set(bi) - set(ai))
    macros = [n for n, i in ai.items() if i['macro']]
    protected = [n for n, v in changed.items() if v['protected']]
    return {
        'totals': after['totals'],
        'buffer_delta': after['totals']['buffers'] - before['totals']['buffers'],
        'diode_delta': after['totals']['diodes'] - before['totals']['diodes'],
        'original_signal_nets_changed': len(changed),
        'original_target_nets_changed': sum(v['target'] for v in changed.values()),
        'outside_target_nets_changed': sum(not v['target'] for v in changed.values()),
        'clock_nets_changed': sum(v['clock'] for v in changed.values()),
        'protected_changed_net_names': protected,
        'protected_connectivity_changes': [n for n in protected if changed[n]['connectivity_changed']],
        'protected_master_changes': [n for n in protected if changed[n]['master_changed_pins']],
        'protected_placement_changes': [n for n in protected if changed[n]['moved_pins']],
        'resized_instances': [n for n in ai.keys() & bi.keys() if ai[n]['master'] != bi[n]['master']],
        'buffer_membership_changes': {
            n: [ai[n]['master'], bi[n]['master']] for n in sorted(ai.keys() & bi.keys())
            if any(x in ai[n]['master'] for x in ('__buf_', '__clkbuf_'))
            != any(x in bi[n]['master'] for x in ('__buf_', '__clkbuf_'))},
        'moved_existing_instances': [n for n in ai.keys() & bi.keys() if ai[n]['location'] != bi[n]['location']],
        'new_instances': {n: bi[n] for n in new_instances},
        'removed_instances': sorted(set(ai) - set(bi)),
        'new_nets': {n: {k: bn[n][k] for k in ('guides', 'has_wire', 'type')} for n in new_nets},
        'removed_nets': sorted(set(an) - set(bn)),
        'unchanged_macro_count': sum(ai[n] == bi.get(n) for n in macros),
        'die_unchanged': before['die_dbu'] == after['die_dbu'],
        'original_power_ground_connections_changed': [
            n for n in ai.keys() & bi.keys() if ai[n]['power_ground'] != bi[n]['power_ground']],
        'changed_nets': changed,
    }


def main():
    snapshots = {label: read(STAGE / filename) for label, filename in (
        ('before', 'before-repair.odb'), ('repair', 'after-repair.odb'),
        ('placement', 'after-placement.odb'))}
    before = snapshots['before']
    parent = read(ROOT / 'openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.odb')
    parent_comparison = compare(parent, before)
    assert parent_comparison['original_signal_nets_changed'] == 0
    assert parent['instances'] == before['instances']
    assert parent['die_dbu'] == before['die_dbu']
    assert all(before['nets'][n]['dont_touch'] == (n not in TARGETS)
               for n in before['nets'])
    result = {
        'scope': 'Persisted snapshots before failed DRT; no final post-route/signoff DB exists',
        'source_sha256': {s['source']: s['sha256'] for s in snapshots.values()},
        'analysis_source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'before_totals': before['totals'],
        'parent_sha256': parent['sha256'],
        'parent_before_signal_terms_instances_and_die_equal': True,
        'protected_nets': sum(n['dont_touch'] for n in before['nets'].values()),
        'target_nets': len(TARGETS),
        'protected_clocks': sum(n['type'] == 'CLOCK' and n['dont_touch']
                                for n in before['nets'].values()),
        'after_repair': compare(before, snapshots['repair']),
        'after_placement': compare(before, snapshots['placement']),
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
