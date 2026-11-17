#!/usr/bin/env python3
"""Read existing reports to answer T043 review R2/R4; never modify a design."""
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
from analyze_t042 import tables

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'SoC/openlane/soc/runs/soc-25mhz-T042-d'
BASE = ROOT / 'SoC/reports/m6-l2/soc-T043/baseline'
OUT = BASE.parent / 'post-review'
OUT.mkdir(exist_ok=True)
manifest = {}


def record(p):
    manifest[str(p.relative_to(ROOT))] = hashlib.sha256(p.read_bytes()).hexdigest()


target = set(json.loads((BASE / 'target-nets.json').read_text())['probe1_data_nets'])
corners = json.loads((BASE / 'resolved.json').read_text())['STA_CORNERS']
risks = []
for corner in corners:
    p = RUN / f'53-openroad-stapostpnr/{corner}/min.rpt'
    record(p)
    parts = p.read_text().split('Startpoint:')[1:]
    matches = []
    for part in parts:
        nets = set(re.findall(r'^\s*(\S+) \(net\)$', part, re.M))
        crossed = sorted(nets & target)
        if not crossed:
            continue
        slack = re.search(r'([-\d.]+)\s+slack \((?:MET|VIOLATED)\)', part)
        arrival = re.search(r'([-\d.]+)\s+data arrival time', part)
        clocks = re.findall(r'([-\d.]+) [\^v] (\S+/(?:CLK|clk0|clk1)) \(', part)
        if not slack or not arrival or len(clocks) < 2:
            continue
        matches.append((float(slack[1]), part, crossed, float(arrival[1]), clocks))
    assert matches, corner
    slack, part, crossed, arrival, clocks = min(matches, key=lambda x: x[0])
    (OUT / f'target-hold-{corner}.rpt').write_text('Startpoint:' + part)
    risks.append({'corner': corner, 'scope': 'Worst among existing reported target paths with expanded launch/capture clocks; not all logical paths',
        'source': str(p.relative_to(ROOT)), 'reported_paths': len(parts),
        'matching_target_paths_with_two_clocks': len(matches), 'target_nets': crossed,
        'startpoint': part.splitlines()[0].strip(), 'endpoint': re.search(r'^Endpoint: (.*)', part, re.M)[1],
        'hold_slack_ns': slack, 'launch_clock_ns': float(clocks[0][0]),
        'capture_clock_ns': float(clocks[-1][0]), 'clock_pins_time_ns': clocks,
        'data_arrival_ns': arrival, 'data_delay_from_launch_clock_ns': arrival - float(clocks[0][0]),
        'measurement_timing': 'POST-PROBE supplemental read of original d reports; not a pre-run prediction or post-repair measurement'})
(OUT / 'target-hold-risk.json').write_text(json.dumps(risks, indent=2) + '\n')
stage = RUN / '40-openroad-stamidpnr-3'
for name in ('checks.rpt', 'state_in.json', 'state_out.json'):
    record(stage / name)
    shutil.copyfile(stage / name, OUT / ('grt40-' + name))
record(stage / 'openroad-stamidpnr-3.log')
rows = tables(stage / 'checks.rpt')
assert sum(r['check'] == 'slew' for r in rows) == 208
assert not any(r['check'] == 'cap' for r in rows)
top = json.loads((BASE / 'top-nets.json').read_text())
names = {n for kind in top.values() for n in kind['nets']}
geom = json.loads((BASE / '39-openroad-resizertimingpostgrt-geometry.json').read_text())
pin_nets = {pin: name for name, net in geom['nets'].items() for pin in net['pins']}
by_net = defaultdict(list)
for row in rows:
    if row['pin'] in pin_nets:
        by_net[pin_nets[row['pin']]].append(row)
history = []
for name in sorted(names):
    for kind in ('slew', 'cap'):
        values = [r for r in by_net[name] if r['check'] == kind]
        history.append({'stage': 'GRT39 measured at STA40', 'corner': 'nom_tt_025C_1v80',
            'RC_model': 'GRT estimated; no detailed-route RCX', 'net': name, 'check': kind,
            'violating_pins': len(values), 'violating_pin_names': '|'.join(r['pin'] for r in values),
            'reported_limits': '|'.join(str(r['limit']) for r in values),
            'reported_actuals': '|'.join(str(r['actual']) for r in values),
            'max_violating_ratio': max((r['ratio'] for r in values), default='NO_VIOLATION_ROW'),
            'unit': 'ns' if kind == 'slew' else 'pF',
            'nonviolating_actual': 'NOT_REPORTED; no violation row is not actual=0'})
with (OUT / 'top-net-grt40-electrical.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(history[0]))
    w.writeheader()
    w.writerows(history)
(OUT / 'grt40-scope.json').write_text(json.dumps({'fresh_report_corner': 'nom_tt_025C_1v80',
    'fresh_slew_raw': 208, 'fresh_slew_outside_exception': 0, 'fresh_cap': 0,
    'source_odb': json.loads((stage / 'state_in.json').read_text())['odb'],
    'other_corner_metrics': 'Inherited in state; not newly measured at STA40. Do not treat as fresh stage values.',
    'DRT41_electrical_RCXS_STA': 'UNMEASURED; geometry only',
    'antenna42_electrical': 'Fresh probe pre-repair RCX/9-corner STA equals final d, with identical signal topology/positions d42-d51',
    'final_d_electrical': 'Original SPEF52/STA53; baseline tables',
    'attribution_limit': 'Different GRT/RCX models; missing DRT41 extraction prevents assigning all differences to diode or routing.'}, indent=2) + '\n')
(OUT / 'source-sha256.json').write_text(json.dumps(manifest, indent=2) + '\n')
print('Read-only post-review supplement:', len(risks), 'target hold paths;', len(history), 'top-net GRT rows')
