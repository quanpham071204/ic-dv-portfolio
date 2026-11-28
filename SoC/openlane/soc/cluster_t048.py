#!/usr/bin/env python3
"""Build the registered T048 clusters offline; never write a source DEF."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path('/home/quanpham071204/soc-teleport')
REPORT = ROOT / 'SoC/reports/m6-l2/soc-T048'
RUNS = ROOT / 'SoC/openlane/soc/runs'
sys.path.insert(0, str(ROOT / 'SoC/reports/m6-l2/soc-T047'))
import collect_screen as C
M, R = C.M, C.R


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def macro_cluster(inst):
    m = re.fullmatch(r'g_(cpu|tensor)_sram\.u_\1_ram\.g_bank\[(\d)\]\.u_macro', inst)
    assert m, inst
    return '%s-%d' % (m[1], int(m[2]) % 4)


def windows():
    return {f'{ram}-{j}': [round(119.60 + 845.48*j, 2), ys[0],
                           round(802.70 + 845.48*j, 2), ys[1]]
            for ram, ys in [('cpu', (546.22, 830.48)),
                            ('tensor', (2267.98, 2552.24))] for j in range(4)}


def net_graph(netlist, design):
    """Expand the synthesis concatenations; no aliases exist in this netlist."""
    synth = RUNS / 'soc-T047-s2/02-yosys-synthesis/soc_top.nl.v'
    assert not re.search(r'^\s*assign\b', synth.read_text(), re.M), 'unsupported aliases'
    net_pins, pin_net, cell_pins = defaultdict(list), {}, defaultdict(list)
    for inst, (master, ports) in netlist.items():
        for port, expr in ports.items():
            bits = expr[1:-1].split(',') if expr.startswith('{') else [expr]
            for i, net in enumerate(bits):
                assert not any(x in net for x in '{}'), (inst, port, expr)
                pn = '%s[%d]' % (port, len(bits)-1-i) if len(bits) > 1 else port
                assert pn in design.models[master]['pins'], (inst, pn)
                pin = inst + '/' + pn
                net_pins[net].append(pin)
                pin_net[pin] = net
                cell_pins[inst].append(pin)
    return net_pins, pin_net, cell_pins


def allocate(design, assignments, desired, boxes):
    """Nearest free origin on a cut row; tie break by y, x, orientation."""
    rowfile = RUNS / 'soc-T047-s2/13-openroad-cutrows/soc_top.def'
    text = M.read(rowfile)
    units = int(re.search(r'UNITS DISTANCE MICRONS (\d+)', text)[1])
    rows = []
    for m in re.finditer(r'^ROW (\S+) (\S+) (-?\d+) (-?\d+) (\w+) DO (\d+) BY (\d+) STEP (\d+) (\d+) ;', text, re.M):
        name, site, x, y, orient, nx, ny, dx, dy = m.groups()
        assert site == 'unithd' and int(ny) == 1 and int(dx) == 460 and int(dy) == 0
        rows.append((int(x), int(y), int(nx), orient, name))
    assert units == 1000 and rows
    # Confirm dimensions against the technology LEF rather than relying on a name.
    resolved = M.load(RUNS / 'soc-T047-s2/resolved.json')
    tech = '\n'.join(M.read(M.host(p)) for p in resolved['TECH_LEFS'].values())
    site_body = re.search(r'^SITE unithd\s*\n(.*?)^END unithd', tech, re.M | re.S)[1]
    assert re.search(r'SIZE 0\.46 BY 2\.72', site_body)
    fixed_by_y = defaultdict(list)
    fixed = set()
    for e in M.section(design.text, 'COMPONENTS'):
        if not re.search(r'\+ (?:FIXED|COVER) ', e):
            continue
        inst = M.clean(re.match(r'- (\S+)', e)[1])
        fixed.add(inst)
        if inst in design.boxes:
            continue
        master, x, y, _ = design.components[inst]
        w, h = design.models[master]['size']
        assert abs(h - 2.72) < 1e-6, (inst, h)
        fixed_by_y[round(y*1000)].append((round(x*1000), round((x+w)*1000)))
    row_choices = defaultdict(list)
    for cluster, box in boxes.items():
        a, b, c, d = [round(z*1000) for z in box]
        for x, y, n, orient, name in rows:
            if b <= y and y+2720 <= d:
                lo = max(0, math.ceil((a-x)/460))
                hi = min(n-1, math.floor((c-x)/460))
                if lo <= hi:
                    row_choices[cluster].append((x, y, lo, hi, orient, name, n))
    targets, used = {}, set()
    for inst in sorted(assignments):
        cluster = assignments[inst]['cluster']
        assert inst not in fixed
        width = round(design.models[design.components[inst][0]]['size'][0]*1000)
        tx, ty = (v*1000 for v in desired[inst])
        best = None
        for x, y, lo, hi, orient, name, row_n in row_choices[cluster]:
            hi = min(hi, math.floor((boxes[cluster][2]*1000-width-x)/460))
            if hi < lo:
                continue
            # A full cell must fit the cut row, not just its origin.
            hi = min(hi, row_n - math.ceil(width/460))
            if hi < lo:
                continue
            k = min(hi, max(lo, round((tx-x)/460)))
            candidates = []
            for direction in (-1, 1):
                i = k
                while lo <= i <= hi:
                    sx = x+i*460
                    if (sx, y) not in used and not any(sx < q and sx+width > p
                                                          for p, q in fixed_by_y[y]):
                        candidates.append(sx)
                        break
                    i += direction
            for sx in candidates:
                key = (abs(sx-tx)+abs(y-ty), y, sx, orient, name)
                if best is None or key < best:
                    best = key
        assert best is not None, (inst, 'no site')
        _, y, x, orient, row_name = best
        assert (x, y) not in used
        assert not any(x < q and x+width > p for p, q in fixed_by_y[y])
        used.add((x, y))
        targets[inst] = {'location': [x/1000, y/1000], 'orientation': orient,
                         'row': row_name}
    return targets, {'cut_row_count': len(rows), 'fixed_instances': len(fixed),
                     'target_count': len(targets), 'duplicate_sites': 0,
                     'fixed_overlap_count': 0, 'site_um': [0.46, 2.72]}


def build(k):
    assert k in (1, 2)
    run = RUNS / 'soc-T047-s2'
    M.INPUTS.clear()
    resolved = M.load(run / 'resolved.json')
    models = M.lef_models(resolved)
    design = M.Design(run / '23-openroad-globalplacement/soc_top.def', models)
    synth = run / '02-yosys-synthesis/soc_top.nl.v'
    assert sha(synth) == 'b2923de8e741a56a976ebcc1adfae06c02fdb8d516bf9772e432484d3b5c0ba4'
    netlist = C.structural_netlist(synth)
    assert all(n in design.components and design.components[n][0] == m
               for n, (m, _) in netlist.items())
    nets, pin_net, cell_pins = net_graph(netlist, design)
    cells = set(netlist) - set(design.boxes)
    tie = {n for n in cells if re.search(r'__(?:conb|tie)', netlist[n][0])}
    clock_pins = {p for p in pin_net if p.rsplit('/', 1)[1] in ('CLK', 'CLK_N', 'GATE', 'clk0', 'clk1')}
    clock_nets = {pin_net[p] for p in clock_pins}
    reset_nets = {n for n in nets if re.search(r'reset|rst', n, re.I)}
    reset_nets |= {pin_net[p] for p in pin_net
                   if p.rsplit('/', 1)[1] in ('RESET_B', 'SET_B', 'RESET', 'SET')}
    constant_nets = {n for n in nets if "'" in n} | {pin_net[p] for t in tie for p in cell_pins[t]}
    fanout = {n: sum(design.models[netlist[p.rsplit('/',1)[0]][0]]['pins'][p.rsplit('/',1)[1]]['direction'] == 'INPUT'
                     for p in pins) for n, pins in nets.items()}
    excluded = clock_nets | reset_nets | constant_nets
    seeds = defaultdict(set)
    for inst in design.boxes:
        for pin in cell_pins[inst]:
            pn = pin.rsplit('/', 1)[1]
            if re.fullmatch(r'(?:din0|dout0|wmask0|addr0)(?:\[\d+\])|csb0|web0', pn):
                seeds[pin_net[pin]].add(pin)
    touches = defaultdict(set)
    for net, pins in seeds.items():
        if net in excluded:
            continue
        for p in nets[net]:
            inst = p.rsplit('/', 1)[0]
            if inst in cells - tie:
                touches[inst].update(pins)
    assignments, shared, reasons = {}, {}, {}
    for inst, pins in touches.items():
        clusters = {macro_cluster(p.rsplit('/', 1)[0]) for p in pins}
        if len(clusters) > 1:
            shared[inst] = sorted(clusters)
            reasons[inst] = 'multi_macro_cluster'
        else:
            assignments[inst] = {'cluster': next(iter(clusters)), 'level': 1,
                                 'macro_pins': sorted(pins)}
    level1 = dict(assignments)
    if k == 2:
        for inst in sorted(cells - set(assignments) - set(shared) - tie):
            neighbors = set()
            blocked = False
            for pin in cell_pins[inst]:
                net = pin_net[pin]
                if net in excluded or fanout[net] > 16:
                    continue
                for p in nets[net]:
                    other = p.rsplit('/', 1)[0]
                    if other in shared:
                        blocked = True
                    if other in level1:
                        neighbors.add(other)
            clusters = {level1[n]['cluster'] for n in neighbors}
            if neighbors and len(clusters) == 1 and not blocked:
                assignments[inst] = {'cluster': next(iter(clusters)), 'level': 2,
                                     'level1_neighbors': sorted(neighbors)}
            elif neighbors:
                reasons[inst] = 'multi_level1_cluster' if len(clusters) > 1 or blocked else 'no_level1'
    boxes = windows()
    desired = {}
    for inst in sorted(assignments, key=lambda n: (assignments[n]['level'], n)):
        a = assignments[inst]
        points = [R.terminal(design, p)[0] for p in a['macro_pins']] if a['level'] == 1 else [desired[n] for n in a['level1_neighbors']]
        assert all(p is not None for p in points)
        x, y = [sum(p[j] for p in points)/len(points) for j in (0,1)]
        b = boxes[a['cluster']]
        desired[inst] = [min(b[2], max(b[0], x)), min(b[3], max(b[1], y))]
    targets, checks = allocate(design, assignments, desired, boxes)
    for inst, t in targets.items():
        x, y = t['location']; b = boxes[assignments[inst]['cluster']]
        assert b[0] <= x <= b[2] and b[1] <= y <= b[3]
        assert abs((x-5.52)/.46-round((x-5.52)/.46)) < 1e-6
        assert abs((y-10.88)/2.72-round((y-10.88)/2.72)) < 1e-6
    selected, anchors = M.targets()
    links = {}
    counts = Counter()
    lower_bounds = []
    d = M.Design(RUNS / 'soc-25mhz-T042-d/23-openroad-globalplacement/soc_top.def', models)
    for link in selected:
        pins = list(dict.fromkeys([anchors[link]['source']] + anchors[link]['sinks']))
        cell_anchors = sorted({p.rsplit('/',1)[0] for p in pins if p.rsplit('/',1)[0] not in design.boxes})
        assert all(n in cells for n in cell_anchors)
        membership = {n: assignments[n]['cluster'] if n in assignments else 'chung' if n in shared else 'không gán' for n in cell_anchors}
        clusters = set(membership.values())
        own = next(iter(clusters)) if len(clusters) == 1 and clusters <= set(boxes) else None
        if own: counts[own] += 1
        links[link] = {'cell_anchors': membership, 'cluster': own}
        mp = [p for p in pins if p.rsplit('/',1)[0] in d.boxes]
        if len(mp) == 2 and len(cell_anchors) == 1:
            p, q = [R.terminal(d, pin)[0] for pin in mp]
            mb = [d.boxes[pin.rsplit('/',1)[0]] for pin in mp]
            assert abs(p[0]-q[0]) < 1e-6 and abs(mb[0][0]-mb[1][0]) < 1e-6
            bound = abs(p[1]-q[1]) + 2*min(p[0]-mb[0][0], mb[0][2]-p[0])
            lower_bounds.append({'link': link, 'macro_pins': mp, 'bound_um': bound})
    assert len(lower_bounds) == 122 and len(links) == 250
    m1 = min(boxes, key=lambda n: (-counts[n], 0 if n.startswith('cpu') else 1, int(n[-1])))
    unassigned = defaultdict(list)
    for n in sorted(cells - set(assignments) - set(shared)):
        unassigned['tie_cell' if n in tie else reasons.get(n, 'no_unique_cluster')].append(n)
    assert len(assignments)+len(shared)+sum(map(len,unassigned.values())) == len(cells)
    for n, a in assignments.items():
        a['desired_um'] = desired[n]
        a['target'] = targets[n]
    checks.update({'all_names_in_synthesis_and_def': True, 'classified_links': 250,
                   'multiple_cluster_cells': 0, 'all_targets_in_window_grid_and_row': True})
    result = {'K': k, 'windows_um': boxes, 'assignments': assignments,
              'shared_cells': shared, 'shared_reason': 'multi_macro_cluster',
              'unassigned_by_reason': dict(unassigned),
              'examined_cell_count': len(cells),
              'cluster_counts': {c: dict(Counter(a['level'] for a in assignments.values() if a['cluster']==c)) for c in boxes},
              'links': links, 'eligible_links_per_cluster': dict(counts), 'm1_cluster': m1,
              'd_two_bank_lower_bounds': {'count': len(lower_bounds), 'N600': sum(r['bound_um']>600 for r in lower_bounds), 'links': lower_bounds},
              'checks': checks, 'source_sha256': dict(M.INPUTS) | {str(synth):sha(synth),str(Path(__file__)):sha(__file__)},
              'edge_exclusions': {'max_fanout':16, 'clock_nets':sorted(clock_nets), 'reset_nets':sorted(reset_nets), 'tie_cells':len(tie)}}
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--K', type=int, choices=(1,2), required=True)
    args = ap.parse_args()
    result = build(args.K)
    out = REPORT / 'cluster-map.json'
    # The K1 map is preserved before the explicitly permitted K2 calculation.
    if out.exists():
        old = json.loads(out.read_text())
        assert old['K'] == 1 and args.K == 2
        with (REPORT/'cluster-map-K1.json').open('x') as f:
            f.write(out.read_text())
    out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
    print(json.dumps({k:result[k] for k in ['K','cluster_counts','eligible_links_per_cluster','m1_cluster','checks']},ensure_ascii=False))


if __name__ == '__main__':
    main()
