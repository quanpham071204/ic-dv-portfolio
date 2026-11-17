#!/usr/bin/env python3
"""Join the 51 macro-pin measurements with their original extracted wire loads."""
import csv
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'SoC/reports/m6-l2/soc-T043'
BASE = OUT / 'baseline'
geometry = json.loads((BASE / 'macro-geometry.json').read_text())['pins']
loads = {(r['net'], r['PVT'].removeprefix('*_')): r
         for r in csv.DictReader((BASE / 'pin-loads.csv').open())}
violations = {(r['pin'], r['corner']): r for r in csv.DictReader((BASE / 'violations.csv').open()) if r['check'] == 'cap'}
screen = {(r['pin'], r['PVT'].removeprefix('*_'), r['RC'].split('_')[0]): r
          for r in csv.DictReader((BASE / 'macro-51-screening.csv').open())}
rows = []
manifest = {}
for rc in ('nom', 'min', 'max'):
    p = ROOT / f'SoC/openlane/soc/runs/soc-25mhz-T042-d/52-openroad-rcx/{rc}/soc_top.{rc}.spef'
    names = {}
    caps = {}
    with p.open() as f:
        for line in f:
            if line.startswith('*C_UNIT'):
                assert line.strip() == '*C_UNIT 1 PF'
            match = re.fullmatch(r'\*(\d+) (\S+)\n', line)
            if match:
                names[match[1]] = match[2].replace('\\', '')
            elif line.startswith('*D_NET '):
                _, token, cap = line.split()
                caps[names[token[1:]] if token.startswith('*') else token] = float(cap)
    manifest[str(p.relative_to(ROOT))] = hashlib.sha256(p.read_bytes()).hexdigest()
    for pin in geometry:
        for pvt in ('tt_025C_1v80', 'ss_100C_1v60', 'ff_n40C_1v95'):
            load = loads[pin['net'], pvt]
            corner = rc + '_' + pvt
            violation = violations.get((pin['pin'], corner))
            bound = screen[pin['pin'], pvt, rc]
            rows.append({'pin': pin['pin'], 'net': pin['net'], 'corner': corner,
                'limit_pF': 0.02756, 'reported_violation_actual_pF': violation['actual'] if violation else 'NO_VIOLATION_ROW',
                'current_wire_RCX_D_NET_pF': caps[pin['net']],
                'current_pin_Cin_pF': load['Cin_known_pF'], 'current_diode_Cin_pF': load['diode_Cin_pF'],
                'current_wire_plus_pin_screen_pF': caps[pin['net']] + float(load['Cin_known_pF']),
                'missing_current_liberty_pins': load['missing_liberty_pins'],
                'current_loads_master_pin_xy_um': json.dumps({k: {'cell': v['cell'], 'xy_um': v['inst_xy_um']}
                    for k,v in pin['existing_loads'].items() if v['direction'] != 'OUTPUT'}, separators=(',', ':')),
                'pin_bbox_um': json.dumps(pin['pin_bbox_um']),
                'nearest_vacant_site_bbox_um': json.dumps(pin['nearest_vacant_site']['bbox_um']),
                'vacant_row_interval_um': json.dumps(pin['nearest_vacant_site']['vacant_row_interval_um']),
                'metal_obstructions_within_10um_count': len(pin['metal_obstructions_within_10um']),
                'candidate_buffer': bound['buffer'], 'candidate_Cin_conservative_pF': bound['Cin_conservative_pF'],
                'geometric_length_lower_bound_um': bound['geometric_length_lower_bound_um'],
                'candidate_Cin_met1_screen_pF': bound['screen_Cin_wire_pF'],
                'candidate_via_coupling_pin_access': 'UNPROVEN; no legal route claim or impossibility proof'})
assert len(rows) == 51 * 9 and all(not r['missing_current_liberty_pins'] for r in rows)
with (OUT / 'macro-51-current-and-screen.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
(OUT / 'macro-supplemental-spef-sha256.json').write_text(json.dumps(manifest, indent=2) + '\n')
print('Read-only original d macro measurements:', len(rows), 'rows; no mutation')
