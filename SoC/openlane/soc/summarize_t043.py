#!/usr/bin/env python3
"""Join measured geometry, final SPEF and Liberty; retain the limits of each model."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[3]
SOC = ROOT / 'SoC'
BASE = SOC / 'reports/m6-l2/soc-T043/baseline'
RUN = SOC / 'openlane/soc/runs/soc-25mhz-T042-d'


def write_csv(name, rows):
    with (BASE / name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    top = json.loads((BASE / 'top-nets.json').read_text())
    names = {n for v in top.values() for n in v['nets']}
    manifest = {}
    caps = {}
    for rc in ('nom', 'min', 'max'):
        p = RUN / f'52-openroad-rcx/{rc}/soc_top.{rc}.spef'
        manifest[str(p.relative_to(ROOT))] = hashlib.sha256(p.read_bytes()).hexdigest()
        mapping = {}
        values = {}
        with p.open() as f:
            for line in f:
                if line.startswith('*C_UNIT'):
                    assert line.strip() == '*C_UNIT 1 PF'
                m = re.fullmatch(r'\*(\d+) (\S+)\n', line)
                if m:
                    mapping[m[1]] = m[2].replace('\\', '')
                if line.startswith('*D_NET '):
                    _, token, cap = line.split()
                    name = mapping[token[1:]] if token.startswith('*') else token
                    values[name] = float(cap)
        caps[rc] = values
    loads = {(r['net'], r['PVT'].removeprefix('*_')): r for r in csv.DictReader((BASE / 'pin-loads.csv').open())}
    rows = []
    for name in sorted(names):
        for rc in caps:
            for pvt in ('tt_025C_1v80', 'ss_100C_1v60', 'ff_n40C_1v95'):
                load = loads[name, pvt]
                rows.append({'net': name, 'RC': rc, 'PVT': pvt, 'wire_RCX_pF': caps[rc][name],
                    'pin_Cin_pF': load['Cin_known_pF'], 'diode_Cin_pF': load['diode_Cin_pF'],
                    'wire_plus_pin_screen_pF': caps[rc][name] + float(load['Cin_known_pF']),
                    'missing_pins': load['missing_liberty_pins'],
                    'note': 'SPEF PIN_CAP NONE; D_NET is extracted wire capacitance. STA effective load can differ.'})
    write_csv('top-net-loads.csv', rows)
    stages = [json.loads(p.read_text()) for p in sorted(BASE.glob('*-geometry.json')) if re.match(r'\d', p.name)]
    rows = []
    for stage in stages:
        for name in sorted(names):
            n = stage['nets'][name]
            route = n.get('route', {})
            rows.append({'stage': stage['stage'], 'net': name, 'status': n.get('status', 'PRESENT'),
                'total_diodes_DB': stage['total_diodes'], 'total_buffers_DB': stage['total_buffers'],
                'net_diodes': n.get('diodes'), 'fanout_iterms': sum(v['direction'] != 'OUTPUT' for v in n.get('pins', {}).values()),
                'guides': n.get('guide_count'), 'route_status': route.get('status'),
                'route_centerline_um': sum(route.get('wire_um_by_layer', {}).values()) if 'wire_um_by_layer' in route else '',
                'vias': route.get('via_count', ''), 'source_odb_sha256': stage['source_odb_sha256']})
    write_csv('top-net-stages.csv', rows)
    risks = []
    targets = set(json.loads((BASE / 'target-nets.json').read_text())['probe1_data_nets'])
    for corner in json.loads((BASE / 'resolved.json').read_text())['STA_CORNERS']:
        for rel in (f'53-openroad-stapostpnr/{corner}/min.rpt',):
            p = RUN / rel
            text = p.read_text()
            second = text.find('\nStartpoint:', text.find('Startpoint:') + 1)
            if second >= 0:
                text = text[:second]
            dest = BASE / 'hold-baseline' / corner / 'min.rpt'
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text + '\n# T043 selected first path; original full report hashed in supplemental-source-sha256.json\n')
            manifest[str(p.relative_to(ROOT))] = hashlib.sha256(p.read_bytes()).hexdigest()
            nets = [s.strip() for s in re.findall(r'^\s+(\S+) \(net\)$', text, re.M)]
            arrivals = re.findall(r'([-\d.]+)\s+data arrival time', text)
            clocks = re.findall(r'([-\d.]+) [\^v] ([^\s]+/CLK) \(', text)
            risks.append({'corner': corner, 'path_source': rel,
                'startpoint': re.search(r'^Startpoint: (.*)', text, re.M)[1],
                'endpoint': re.search(r'^Endpoint: (.*)', text, re.M)[1],
                'data_arrival_ns': float(arrivals[0]), 'launch_capture_CLK_time_ns': clocks,
                'min_data_delay_from_launch_clock_ns': float(arrivals[0]) - float(clocks[0][0]) if clocks else None,
                'target_nets_on_reported_path': sorted(set(nets) & targets),
                'risk': 'Buffer insertion/resizing can change min data delay; legalization can change clock wire RC even with fixed clock topology.'})
    (BASE / 'hold-risk.json').write_text(json.dumps(risks, indent=2) + '\n')
    (BASE / 'supplemental-source-sha256.json').write_text(json.dumps(manifest, indent=2) + '\n')
    # The geometry screen must never be promoted into a routed feasibility proof.
    macro = list(csv.DictReader((BASE / 'macro-51-screening.csv').open()))
    summary = {'macro_pins': len({r['pin'] for r in macro}),
        'screen_Cin_wire_min_pF': min(float(r['screen_Cin_wire_pF']) for r in macro),
        'screen_Cin_wire_max_pF': max(float(r['screen_Cin_wire_pF']) for r in macro),
        'all_screens_below_limit': all(float(r['screen_Cin_wire_pF']) < float(r['limit_pF']) for r in macro),
        'no_impossibility_claim': True, 'via_coupling_pin_access': 'UNPROVEN',
        'model_limits': 'Straight minimum-width met1 screening only; no assertion of a legal route or RCX upper/lower bound.'}
    (BASE / 'screening-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
