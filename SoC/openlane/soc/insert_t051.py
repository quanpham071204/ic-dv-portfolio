#!/usr/bin/env python3
"""Deterministic T051 topology/site rules and OpenROAD-only runtime worker.

The mapping algorithm is frozen by plan.json before the first tag. Names of
CTS600 nets are observations, never assumptions. No import performs EDA work.
"""
from __future__ import annotations

from collections import defaultdict
import fnmatch
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil

from measure_t051 import read, write, sha, norm, require, pin_edge, PVT

PREFIX = 'sky130_fd_sc_hd__'
TRANSPARENT = re.compile(r'__(?:buf|clkbuf|dlymetal\w*)_\d+$')


def map_def_sinks(path, manifest):
    text = Path(path).read_text()
    sections = list(re.finditer(r'^NETS\s+(\d+)\s*;(.*?)^END NETS\s*$', text, re.M | re.S))
    require(len(sections) == 1, 'Missing/ambiguous DEF NETS')
    section = sections[0]
    terminals, nets = {}, set()
    for statement in section[2].split(';'):
        match = re.match(r'\s*-\s+(\S+)', statement)
        if not match:
            continue
        net = norm(match[1])
        require(net not in nets, 'Duplicate DEF net')
        nets.add(net)
        for inst, pin in re.findall(r'\(\s*(\S+)\s+(\S+)\s*\)', statement.split('+', 1)[0]):
            key = norm(inst + '/' + pin)
            require(key not in terminals, 'Duplicate DEF terminal')
            terminals[key] = net
    require(len(nets) == int(section[1]), 'Incomplete DEF NETS')
    rows = []
    for row in manifest['nets']:
        require(all(p in terminals for p in row['functional_leaves']), 'Missing functional sink')
        sinks = {p: terminals[p] for p in row['functional_leaves']}
        rows.append({'anchor': row['net'], 'group': row['group'], 'sinks': sinks, 'mapped_nets': sorted(set(sinks.values()))})
    return {'unknown': 0, 'roots': rows}


def bbox(box):
    return [box.xMin(), box.yMin(), box.xMax(), box.yMax()]


def point(term):
    cell = term.getInst()
    return pin_edge(bbox(term.getBBox()), bbox(cell.getBBox()) if cell.getMaster().isBlock() else None)


def overlap(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def terminal_index(block):
    index = {}
    for inst in block.getInsts():
        for term in inst.getITerms():
            name = norm(inst.getName() + '/' + term.getMTerm().getName())
            require(name not in index, 'Ambiguous terminal name')
            index[name] = term
    return index


def map_by_functional_sinks(block, manifest):
    """Map all original functional leaves, then find each live source branch.

    Data roots retain their functional driver pin. For clocks walk backwards
    through noninverting buffers from each sink to the clock port. The first
    common net is the live branch ancestor; scan that whole subtree including
    low-HPWL branches around macros. Diodes belong to the current DB only.
    """
    terms = terminal_index(block)
    rows = []
    def ancestors(term):
        path, seen = [], set()
        net = term.getNet()
        while net:
            require(net.getName() not in seen, 'Clock buffer cycle')
            seen.add(net.getName()); path.append(net)
            drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
            if list(net.getBTerms()):
                break
            require(len(drivers) == 1, 'Clock ancestor has no unique driver')
            cell = drivers[0].getInst()
            if not TRANSPARENT.search(cell.getMaster().getName()):
                break
            inputs = [t for t in cell.getITerms() if str(t.getIoType()) == 'INPUT' and str(t.getSigType()) not in ['POWER', 'GROUND']]
            require(len(inputs) == 1, 'Clock buffer input ambiguity')
            net = inputs[0].getNet()
        return path
    for row in sorted(manifest['nets'], key=lambda r: r['net']):
        leaves = row['functional_leaves']
        require(leaves and all(p in terms and terms[p].getNet() for p in leaves), 'Unmapped functional leaf')
        sinks = {p: norm(terms[p].getNet().getName()) for p in leaves}
        if row['group'] != 'clock':
            require(row['driver']['pin'] in terms, 'Functional source disappeared')
            branch = terms[row['driver']['pin']].getNet()
            require(branch is not None, 'Disconnected root driver')
        else:
            chains = [ancestors(terms[p]) for p in leaves]
            common = set(n.getName() for n in chains[0])
            for chain in chains[1:]:
                common &= {n.getName() for n in chain}
            require(common, 'No common clock ancestor')
            branch = next(n for n in chains[0] if n.getName() in common)
        rows.append({'anchor': row['net'], 'group': row['group'], 'sinks': sinks,
                     'mapped_nets': sorted(set(sinks.values())), 'branch': norm(branch.getName())})
    return rows


def select_site(block, master, anchor, reserved=(), exclude=None):
    """Minimize Manhattan distance on actual row sites, ties y/x/orientation.

    Test oriented master bbox, row/site alignment, every placed/fixed/tap/decap,
    placement blockages and macro halo. Search the same fixed 80um radius for
    every invocation; no alternate master, off-grid placement or DPL rescue.
    """
    units = block.getDbUnitsPerMicron()
    width, height = master.getWidth(), master.getHeight()
    occupied = [bbox(i.getBBox()) for i in block.getInsts() if i != exclude and str(i.getPlacementStatus()) not in ['NONE', 'UNPLACED']]
    occupied += list(reserved)
    for inst in block.getInsts():
        if inst.getMaster().isBlock():
            a, b, c, d = bbox(inst.getBBox())
            occupied.append([a-20*units, b-20*units, c+20*units, d+20*units])
    occupied += [bbox(b.getBBox()) for b in block.getBlockages()]
    # Macro LEF OBS lie inside the halo; nonmacro OBS are inside occupied cells.
    bins = defaultdict(list)
    grid = 10*units
    def keys(box):
        return ((x, y) for x in range(box[0]//grid, (box[2]-1)//grid+1)
                for y in range(box[1]//grid, (box[3]-1)//grid+1))
    for box in occupied:
        for key in keys(box):
            bins[key].append(box)
    candidates = []
    ax, ay = anchor
    radius = 80 * units
    for row in block.getRows():
        rb = bbox(row.getBBox()); origin = row.getOrigin(); pitch = row.getSpacing()
        require(pitch > 0, 'Invalid row spacing')
        orient = str(row.getOrient())
        require(orient in ['R0', 'MX', 'MY', 'R180'], 'Unsupported row orientation')
        if height != row.getSite().getHeight() or abs(origin[1]-ay) > radius:
            continue
        lo, hi = max(rb[0], ax-radius), min(rb[2]-width, ax+radius)
        first = math.ceil((lo-origin[0])/pitch)
        last = math.floor((hi-origin[0])/pitch)
        for k in range(first, last+1):
            x, y = origin[0]+k*pitch, origin[1]
            box = [x, y, x+width, y+height]
            if y < rb[1] or y+height > rb[3]:
                continue
            candidates.append((abs(x+width/2-ax)+abs(y+height/2-ay), y, x, orient, row.getName()))
    for _, y, x, orient, row in sorted(candidates):
        box = [x, y, x+width, y+height]
        if not any(overlap(box, b) for key in keys(box) for b in bins.get(key, [])):
            return {'x': x, 'y': y, 'orient': orient, 'row': row, 'bbox': box}
    raise ValueError('No legal site for requested master; no fallback')


def tcl(design, command, output):
    """OpenROAD may return Tcl errors as strings; require an explicit catch tag."""
    with (Path(output) / 'commands.tcl').open('a') as f:
        f.write(command + '\n')
    reply = design.evalTclString('if {[catch {\n' + command + '\n} t051_reply]} '
                                 '{set t051_result "T051_ERROR:$t051_reply"} '
                                 'else {set t051_result "T051_OK:$t051_reply"}')
    require(isinstance(reply, str) and reply.startswith('T051_OK:'), 'Tcl failed: ' + command + ': ' + str(reply))
    return reply[len('T051_OK:'):]


def quote(s):
    s = str(s)
    require('{' not in s and '}' not in s and '\n' not in s, 'Unsafe Tcl literal')
    return '{' + s + '}'


def topology(block):
    return {norm(n.getName()): sorted([norm(t.getInst().getName()+'/'+t.getMTerm().getName()) for t in n.getITerms()]
                                     + ['PORT:'+norm(t.getName()) for t in n.getBTerms()]) for n in block.getNets()}


def contracted(block, inserted, ignored=()):
    """Contract A->X buffers; audit may omit only newly added diode terminals."""
    parent = {}
    def find(n):
        parent.setdefault(n, n)
        if parent[n] != n:
            parent[n] = find(parent[n])
        return parent[n]
    for name in inserted:
        inst = block.findInst(name)
        require(inst and re.search(r'__(?:buf|clkbuf)_\d+$', inst.getMaster().getName()), 'Unproved buffer function')
        a, x = [inst.findITerm(p).getNet().getName() for p in ['A', 'X']]
        parent[find(x)] = find(a)
    groups = defaultdict(set)
    for n in block.getNets():
        for p in topology_net(n):
            if p.rsplit('/', 1)[0] not in inserted and p.rsplit('/', 1)[0] not in ignored:
                groups[find(n.getName())].add(p)
    return sorted(sorted(v) for v in groups.values() if v)


def topology_net(n):
    return [norm(t.getInst().getName()+'/'+t.getMTerm().getName()) for t in n.getITerms()] + ['PORT:'+norm(t.getName()) for t in n.getBTerms()]


def signal_partition(block):
    return sorted(sorted(topology_net(n)) for n in block.getNets() if topology_net(n))


def insert_buffer(db, block, net, loads, master_name, site, serial):
    import odb
    require(loads and all(t.getNet() == net and str(t.getIoType()) != 'OUTPUT' for t in loads), 'Bad branch loads')
    master = db.findMaster(master_name)
    require(master is not None, 'Missing requested master')
    name = 'T051_buf_' + str(serial)
    require(block.findInst(name) is None, 'Duplicate insertion name')
    # Temporarily unlock exactly the terminals being reconnected, restoring
    # their original flags immediately. No global dont_touch expression is used.
    touched = {t.getInst(): t.getInst().isDoNotTouch() for t in loads}
    net_locked = net.isDoNotTouch()
    try:
        net.setDoNotTouch(False)
        for cell in touched:
            cell.setDoNotTouch(False)
        inst = odb.dbInst.create(block, master, name)
        inst.setOrient(site['orient']); inst.setLocation(site['x'], site['y'])
        inst.setPlacementStatus('FIRM')
        new = odb.dbNet.create(block, name + '_out')
        new.setSigType(str(net.getSigType()))
        for term in loads:
            term.disconnect(); term.connect(new)
        inst.findITerm('A').connect(net); inst.findITerm('X').connect(new)
        for pin, supply in [('VPWR', 'VPWR'), ('VPB', 'VPWR'), ('VGND', 'VGND'), ('VNB', 'VGND')]:
            terminal, power = inst.findITerm(pin), block.findNet(supply)
            require(terminal is not None and power is not None, 'Missing PG terminal/net: ' + pin)
            terminal.connect(power)
            require(terminal.getNet() == power, 'PG connection failed')
        actual = bbox(inst.getBBox())
        require(actual == site['bbox'], 'Orientation changes the selected bbox')
        return inst, new
    finally:
        net.setDoNotTouch(net_locked)
        for cell, flag in touched.items():
            cell.setDoNotTouch(flag)


def split_tree(db, block, net, master_name, serial, records, single=False, macro=False):
    """Partition live loads by side and fanout, recursively along a rectilinear tree.

    Sites follow actual pin edges and clear macro columns. Long branches receive
    additional 550um stages; fanout groups split at the median of the longest
    axis, including diodes. Structural conservation is checked after each tree.
    Electrical compliance is decided later by RCX, never this geometry estimate.
    """
    loads = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ['POWER', 'GROUND']]
    drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
    require(len(drivers) == 1 and loads and not list(net.getBTerms()), 'Invalid mutation root')
    source = point(drivers[0])
    master = db.findMaster(master_name)
    require(master is not None, 'Master missing')
    groups = [loads]
    if not single and not macro:
        while any(len(g) > 12 for g in groups):
            refined = []
            for g in groups:
                if len(g) <= 12:
                    refined.append(g); continue
                points = [point(t) for t in g]
                axis = max(range(2), key=lambda a: max(p[a] for p in points)-min(p[a] for p in points))
                ordered = sorted(g, key=lambda t: (point(t)[axis], norm(t.getInst().getName()+'/'+t.getMTerm().getName())))
                refined.extend([ordered[:len(g)//2], ordered[len(g)//2:]])
            groups = refined
    units = block.getDbUnitsPerMicron()
    for group in groups:
        points = [point(t) for t in group]
        target = [sum(p[a] for p in points)/len(points) for a in range(2)]
        if macro:
            target = source
        else:
            target = [(source[a]+target[a])/2 for a in range(2)]
            # Move the waypoint to the closest vertical corridor if the direct
            # anchor is inside a macro halo. Actual placement still tests all OBS.
            macros = [bbox(i.getBBox()) for i in block.getInsts() if i.getMaster().isBlock()]
            for a, b, c, d in macros:
                if a-20*units <= target[0] <= c+20*units and b-20*units <= target[1] <= d+20*units:
                    target[0] = min([a-35*units, c+35*units], key=lambda x: (abs(x-target[0]), x))
        site = select_site(block, master, target)
        serial += 1
        inst, new = insert_buffer(db, block, net, group, master_name, site, serial)
        records.append({'instance': inst.getName(), 'master': master_name, 'site': site,
                        'input_net': net.getName(), 'output_net': new.getName(),
                        'loads': sorted(norm(t.getInst().getName()+'/'+t.getMTerm().getName()) for t in group),
                        'pg': {p: inst.findITerm(p).getNet().getName() for p in ['VPWR', 'VPB', 'VGND', 'VNB']}})
        if not single and not macro:
            dist = max(abs(point(t)[0]-site['x'])+abs(point(t)[1]-site['y']) for t in group)/units
            if dist > 680:
                require(len(records) < 5000, 'Tree expansion bound reached')
                serial = split_tree(db, block, new, master_name, serial, records)
    return serial


def liberty_function(path, name):
    """Read the full output-function signature from the original Liberty cell."""
    text = Path(path).read_text()
    match = re.search(r'\bcell\s*\(\s*"?'+re.escape(name)+r'"?\s*\)\s*\{', text)
    require(match is not None, 'Cell missing in source Liberty: '+name)
    depth, cursor = 1, match.end()
    start = cursor
    while depth and cursor < len(text):
        if text[cursor] == '{': depth += 1
        if text[cursor] == '}': depth -= 1
        cursor += 1
    require(depth == 0, 'Truncated Liberty cell')
    body = text[start:cursor-1]
    functions = re.findall(r'\bfunction\s*:\s*"([^"]+)"', body)
    require(functions, 'No Liberty Boolean function')
    return sorted(re.sub(r'\s+', '', f) for f in functions)


def load_design(state, config, output, corners=('nom_tt_025C_1v80',)):
    from openroad import Design, Tech
    tech = Tech(); design = Design(tech)
    design.readDb(state['odb'])
    run = lambda c: tcl(design, c, output)
    run('define_corners ' + ' '.join(corners))
    for corner in corners:
        pvt = corner.split('_', 1)[1]
        libs = []
        for pattern, paths in config['LIB'].items():
            if fnmatch.fnmatch(corner, pattern) or fnmatch.fnmatch('*_' + pvt, pattern):
                libs.extend(paths)
        for macro in config['MACROS'].values():
            for pattern, paths in macro['lib'].items():
                if fnmatch.fnmatch(corner, pattern):
                    libs.extend(paths)
        require(libs, 'No matching corner libraries: ' + corner)
        for lib in dict.fromkeys(libs):
            require(Path(lib).is_file(), 'Missing Liberty: ' + lib)
            run('read_liberty -corner ' + corner + ' ' + quote(lib))
    run('read_sdc ' + quote(state['sdc']))
    run('set_propagated_clock [all_clocks]')
    return tech, design


def export_views(design, state, output):
    output = Path(output)
    views = {}
    for fmt, command, suffix in [('odb', 'write_db', '.odb'), ('def', 'write_def', '.def'),
                                 ('nl', 'write_verilog', '.nl.v'), ('pnl', 'write_verilog -include_pwr_gnd', '.pnl.v')]:
        path = output / ('soc_top' + suffix)
        tcl(design, command + ' ' + quote(path), output)
        require(path.is_file() and path.stat().st_size, 'Export failed: ' + fmt)
        views[fmt] = str(path)
    path = output / 'soc_top.sdc'
    shutil.copyfile(state['sdc'], path)
    require(sha(path) == sha(state['sdc']), 'SDC changed')
    views['sdc'] = str(path)
    return views


def mutate(request):
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    tech, design = load_design(request['state'], request['config'], output)
    block, db = design.getBlock(), tech.getDB()
    before = signal_partition(block)
    original_masters = {i.getName(): i.getMaster().getName() for i in block.getInsts()}
    manifest = read('/work/reports/m6-l2/soc-T051/manifest-324.json')
    mapping = map_by_functional_sinks(block, manifest)
    plan = request['phase_plan']
    records, swaps = [], []
    if plan['insertion']:
        index = {norm(n.getName()): n for n in block.getNets()}
        anchors = {r['anchor']: r for r in mapping}
        for name in sorted(plan['roots']):
            row = anchors[name]
            net = index[row['branch']]
            master = plan.get('buffer_master', PREFIX + ('buf_2' if row['group'] == 'macro_output' else 'buf_4' if row['group'] == 'data_short' else 'clkbuf_8'))
            if row['group'] == 'data_short' and request['phase'] == 'G40':
                whitelist = read('/work/reports/m6-l2/soc-T051/whitelist.json')
                driver = next(r['driver'] for r in manifest['nets'] if r['net'] == name)
                if driver in whitelist['logic']:
                    instname = driver['pin'].rsplit('/', 1)[0]
                    inst = terminal_index(block)[driver['pin']].getInst()
                    old = inst.getMaster().getName()
                    family, strength = old.rsplit('_', 1)
                    choices = [db.findMaster(family+'_'+str(n)) for n in [2, 4, 8, 16] if n > int(strength)]
                    choices = [m for m in choices if m is not None]
                    require(choices, 'No permitted whitelist drive')
                    replacement = choices[0]
                    # Same family preserves the Boolean function. Pin identity
                    # and all nets must survive swapMaster; placement is rechecked.
                    pins = {t.getMTerm().getName(): t.getNet() for t in inst.getITerms()}
                    require({t.getName() for t in replacement.getMTerms()} == set(pins), 'Upsize pin map differs')
                    proofs = []
                    for pattern, paths in request['config']['LIB'].items():
                        for path in paths:
                            old_function, new_function = liberty_function(path, old), liberty_function(path, replacement.getName())
                            require(old_function == new_function, 'Whitelist Boolean function changed')
                            proofs.append({'source': path, 'sha256': sha(path), 'before': old_function, 'after': new_function})
                    require(proofs, 'No whitelist function proof')
                    site = select_site(block, replacement, list(inst.getLocation()), exclude=inst)
                    require(inst.swapMaster(replacement), 'swapMaster rejected')
                    inst.setOrient(site['orient']); inst.setLocation(site['x'], site['y']); inst.setPlacementStatus('FIRM')
                    require(all(inst.findITerm(p).getNet() == n for p, n in pins.items()), 'Upsize connectivity differs')
                    swaps.append({'instance': instname, 'before': old, 'after': replacement.getName(), 'family': family,
                                  'function_proofs': proofs, 'site': site})
                    continue
            split_tree(db, block, net, master, len(records), records,
                       single=request['phase'] in ['QS', 'QU', 'QC'], macro=row['group'] == 'macro_output')
    inserted = [r['instance'] for r in records]
    terms = terminal_index(block)
    for row in records:
        # A recursive split may move an earlier record's loads downstream.
        row['load_nets'] = {p: terms[p].getNet().getName() for p in row['loads']}
    require(contracted(block, inserted) == before, 'Contracted netlist is not equivalent')
    require(not plan.get('buffer_count') or len(records) == plan['buffer_count'], 'Sample buffer count differs')
    tcl(design, 'check_placement -verbose', output)
    views = export_views(design, request['state'], output)
    # Fresh load proves all four exported views exist at the mutation boundary;
    # derived parasitics and inherited metrics are invalidated by the Flow step.
    _, reload = load_design({**request['state'], **views}, request['config'], output)
    require(signal_partition(reload.getBlock()) == signal_partition(block), 'ODB reload topology mismatch')
    write(output / 'insertion.json', {'phase': request['phase'], 'mapping': mapping, 'buffers': records, 'swaps': swaps,
                                     'original_masters': original_masters,
                                     'before_partition': before, 'after_contracted_partition': contracted(block, inserted),
                                     'source_hashes': {p: sha(p) for p in [request['state']['odb'], request['state']['sdc']]},
                                     'views': views, 'complete': 'T051_COMPLETE'})
    write(output / 'views.json', views)


def runtime_main():
    require(Path('/work').is_dir() and Path('/pdk').is_dir(), 'Runtime requires runner mounts')
    request = read(os.environ['T051_REQUEST'])
    output = Path(request['output']).resolve()
    require(output.is_relative_to(Path('/out')) and output != Path('/out'), 'Runtime writes must stay under /out')
    if request['mode'] == 'insert':
        mutate(request)
    else:
        from dryrun_t051 import runtime_worker
        runtime_worker(request)


if __name__ == '__main__':
    runtime_main()
