"""Extract saved SPEF net capacitances; no EDA, processes or source writes."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
RAW = OUT.parent / 'soc-T044-H1/runtime/runs/soc-T044-H1-2'
rows = json.loads((OUT / 'new-violation-trace.json').read_text())
nets = {r['net'] for r in rows} | {r['before_net'] for r in rows if r['before_net']}
result, hashes = {}, {}
for rc in ('nom', 'min', 'max'):
    result[rc] = {}
    for label, stage in (('before', '01-soc-t044h1baselinercx'), ('after', '14-openroad-rcx')):
        path = RAW / stage / rc / f'soc_top.{rc}.spef'
        h = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                h.update(block)
        hashes[str(path.relative_to(ROOT))] = h.hexdigest()
        mapping, totals = {}, {}
        name_map = False
        with path.open() as stream:
            for line in stream:
                if line.startswith('*C_UNIT'):
                    assert line.split()[1:] == ['1', 'PF']
                elif line.startswith('*NAME_MAP'):
                    name_map = True
                elif line.startswith('*PORTS') or line.startswith('*D_NET'):
                    name_map = False
                if name_map:
                    parts = line.split()
                    if len(parts) == 2 and parts[0][1:].isdigit():
                        mapping[parts[0]] = parts[1].replace('\\', '')
                if line.startswith('*D_NET'):
                    _, key, cap = line.split()
                    name = mapping.get(key, key).replace('\\', '')
                    if name in nets:
                        totals[name] = str(Decimal(cap))
        result[rc][label] = totals
changed = []
for row in rows:
    if not row['old_cell']:
        continue
    rc = row['corner'].split('_', 1)[0]
    a = result[rc]['before'].get(row['before_net'])
    b = result[rc]['after'].get(row['net'])
    changed.append({'corner': row['corner'], 'check': row['check'], 'pin': row['pin'],
                    'before_net': row['before_net'], 'net': row['net'],
                    'spef_before_net_cap_pf': a, 'spef_after_net_cap_pf': b,
                    'delta_pf': str(Decimal(b)-Decimal(a)) if a is not None and b is not None else None,
                    'pin_net_changed': row['pin_net_changed'],
                    'same_net_terms_changed': row['same_net_terms_changed'],
                    'same_net_wire_changed': row['same_net_wire_changed']})
output = {'units': 'pF; SPEF PIN_CAP NONE, excludes Liberty pin capacitance',
          'input_sha256': hashes, 'net_caps': result, 'old_pin_records': changed,
          'unchanged_topology_and_wire': [r for r in changed if not any(r[k] for k in
              ('pin_net_changed', 'same_net_terms_changed', 'same_net_wire_changed'))]}
(OUT / 'spef-trace.json').write_text(json.dumps(output, indent=2, ensure_ascii=False) + '\n')
for pin in ('wire3485/X', 'wire35/X', 'fanout57/X'):
    if pin == 'fanout57/X':
        print(pin, {rc: data['after'].get('net10857') for rc, data in result.items()})
    else:
        print(pin, [r for r in changed if r['pin'] == pin])
