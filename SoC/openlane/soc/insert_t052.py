#!/usr/bin/env python3
"""Deterministic T052 topology/site rules and OpenROAD-only runtime worker.

The mapping algorithm is frozen by plan.json before the first tag. Names of
CTS600 nets are observations, never assumptions. No import performs EDA work.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import fnmatch
import hashlib
import heapq
import json
import math
import os
from pathlib import Path
import re
import shutil

try:
    from measure_t052 import read, write, sha, norm, require, pin_edge, PVT
except ModuleNotFoundError:
    from measure_t051 import read, write, sha, norm, require, pin_edge, PVT

PREFIX = 'sky130_fd_sc_hd__'
TRANSPARENT = re.compile(r'__(?:buf|clkbuf|dlymetal\w*|dlygate\w*)_\d+$')
COMPLETE_MARKER = 'T052_COMPLETE'
MAX_SPAN_UM = 680.0
MAX_DETOUR_WIRE_UM = 600.0
MAX_GROUP_DETOUR_UM = 450.0
MAX_SPLIT_DEPTH = 12


def report_path(filename):
    for base in ('/work/reports/m6-l2/soc-T052', '/agy2_soc/reports/m6-l2/soc-T052', '/work/reports/m6-l2/soc-T051'):
        candidate = Path(base) / filename
        if candidate.is_file():
            return candidate
    return Path('/work/reports/m6-l2/soc-T051') / filename


_STDCELL_OUTPUT_PINS = frozenset({'X', 'Y', 'Q', 'Q_N', 'HI', 'LO', 'COUT', 'COUT_N', 'SUM'})


def _is_def_output_pin(master, pin):
    if TRANSPARENT.search(master):
        return pin == 'X'
    if '__diode_' in master:
        return False
    if master == 'sky130_sram_2kbyte_1rw1r_32x512_8' or 'sram' in master.lower():
        return pin.startswith(('dout0[', 'dout1['))
    return pin in _STDCELL_OUTPUT_PINS


def _resolve_manifest_branches(manifest, has_term, term_net, net_ports, net_drivers,
                               net_loads, trans_in_net, trans_out_net):
    """Deterministically resolve live branch nets from manifest functional_leaves."""

    def ancestors(leaf_pin):
        path, seen = [], set()
        cur = term_net(leaf_pin)
        while cur is not None:
            require(cur not in seen, 'Buffer cycle on ' + cur)
            seen.add(cur)
            path.append(cur)
            ports = net_ports(cur)
            drivers = net_drivers(cur)
            if ports:
                require(not drivers, 'Ancestor net has both port and cell driver: ' + cur)
                break
            require(len(drivers) == 1, 'Ancestor net has no unique driver: ' + cur)
            drv_pin, master = drivers[0]
            if not TRANSPARENT.search(master):
                break
            cur = trans_in_net(drv_pin, master)
        return path

    def forward_leaves(start_net):
        found, seen = set(), set()
        stack = [start_net]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            for pname, is_in in net_ports(cur):
                if not is_in:
                    found.add(pname)
            for inst_name, pin_name, master in net_loads(cur):
                if '__diode_' in master:
                    continue
                if TRANSPARENT.search(master):
                    out_net = trans_out_net(inst_name, pin_name, master)
                    if out_net is None:
                        continue
                    stack.append(out_net)
                else:
                    if inst_name.startswith('clkload'):
                        continue
                    found.add(inst_name + '/' + pin_name)
        return found

    rows = []
    seen_branches = {}
    for row in sorted(manifest['nets'], key=lambda r: norm(r['net'])):
        anchor = norm(row['net'])
        require('driver' in row and 'pin' in row['driver'], 'Manifest missing driver pin on ' + anchor)
        leaves = sorted(norm(p) for p in row['functional_leaves'])
        require(leaves and len(leaves) == len(set(leaves)) and all(has_term(p) and term_net(p) is not None for p in leaves),
                'Unmapped functional leaf on ' + anchor)
        sinks = {p: term_net(p) for p in leaves}
        chains = [ancestors(p) for p in leaves]
        common = set(chains[0])
        for chain in chains[1:]:
            common &= set(chain)
        require(bool(common), 'No common ancestor for ' + anchor)
        first_common = {next(n for n in ch if n in common) for ch in chains}
        require(len(first_common) == 1, 'Ambiguous common ancestor ordering for ' + anchor)
        lca = next(n for n in chains[0] if n in common)
        leaf_set = set(leaves)
        dpin = norm(row['driver']['pin'])

        if row['group'] != 'clock':
            dnet = term_net(dpin) if has_term(dpin) else None
            d_drvs = net_drivers(dnet) if dnet is not None else []
            if (
                dnet is not None and
                len(d_drvs) == 1 and
                d_drvs[0][0] == dpin and
                dnet in common and
                forward_leaves(dnet) == leaf_set
            ):
                branch = dnet
                resolution = 'direct_driver'
                inferred = False
            else:
                reason = 'driver_pin_missing' if dnet is None else 'driver_reassigned'
                lca_drvs = net_drivers(lca)
                require(len(lca_drvs) == 1 and not net_ports(lca), 'Invalid inferred LCA driver on ' + anchor)
                lca_leaves = forward_leaves(lca)
                require(
                    lca_leaves == leaf_set,
                    f'Ambiguous inferred branch {lca} for {anchor}: '
                    f'extra={sorted(lca_leaves - leaf_set)[:3]}, missing={sorted(leaf_set - lca_leaves)[:3]}',
                )
                branch = lca
                resolution = 'inferred_lca:' + reason
                inferred = True
        else:
            lca_drvs = net_drivers(lca)
            require(len(lca_drvs) == 1 and not net_ports(lca), 'Invalid clock LCA driver on ' + anchor)
            lca_leaves = forward_leaves(lca)
            real_expected = {p for p in leaf_set if not p.startswith('clkload')}
            real_observed = {p for p in lca_leaves if not p.startswith('clkload')}
            require(
                bool(real_expected) and real_observed == real_expected,
                f'Ambiguous clock LCA branch {lca} for {anchor}: '
                f'extra={sorted(real_observed - real_expected)[:3]}, missing={sorted(real_expected - real_observed)[:3]}',
            )
            dnet = term_net(dpin) if has_term(dpin) else None
            dpin_ok = dnet is not None and dnet == lca
            branch = lca
            if dpin_ok:
                resolution = 'clock_lca'
            elif dnet is None:
                resolution = 'clock_lca:driver_pin_missing'
            else:
                resolution = 'clock_lca:driver_reassigned'
            inferred = not dpin_ok

        require(branch not in seen_branches, f'Duplicate live branch {branch} between {seen_branches.get(branch)} and {anchor}')
        seen_branches[branch] = anchor
        b_drvs = net_drivers(branch)
        require(len(b_drvs) == 1, 'Branch lacks unique driver: ' + branch)
        rows.append({
            'anchor': anchor,
            'group': row['group'],
            'sinks': sinks,
            'mapped_nets': sorted(set(sinks.values())),
            'branch': branch,
            'branch_driver': b_drvs[0][0],
            'manifest_driver': dpin,
            'resolution': resolution,
            'inferred': inferred,
        })
    return rows


def map_def_sinks(path, manifest):
    text = Path(path).read_text()
    comp_matches = list(re.finditer(r'^COMPONENTS\s+(\d+)\s*;(.*?)^END COMPONENTS\s*$', text, re.M | re.S))
    require(len(comp_matches) == 1, 'Missing/ambiguous DEF COMPONENTS')
    components = {}
    for inst, master in re.findall(r'^\s*-\s+(\S+)\s+(\S+)\b', comp_matches[0][2], re.M):
        key = norm(inst)
        require(key not in components, 'Duplicate DEF component')
        components[key] = master
    require(len(components) == int(comp_matches[0][1]), 'Incomplete DEF COMPONENTS')

    port_dirs = {}
    pins_matches = list(re.finditer(r'^PINS\s+(\d+)\s*;(.*?)^END PINS\s*$', text, re.M | re.S))
    if pins_matches:
        require(len(pins_matches) == 1, 'Ambiguous DEF PINS')
        for stmt in pins_matches[0][2].split(';'):
            pm = re.match(r'\s*-\s+(\S+)', stmt)
            if not pm:
                continue
            dm = re.search(r'\+\s*DIRECTION\s+(\S+)', stmt)
            if dm:
                port_dirs[norm(pm[1])] = dm[1]

    sections = list(re.finditer(r'^NETS\s+(\d+)\s*;(.*?)^END NETS\s*$', text, re.M | re.S))
    require(len(sections) == 1, 'Missing/ambiguous DEF NETS')
    section = sections[0]
    terminals, nets = {}, {}
    for statement in section[2].split(';'):
        match = re.match(r'\s*-\s+(\S+)', statement)
        if not match:
            continue
        net = norm(match[1])
        require(net not in nets, 'Duplicate DEF net')
        pairs = []
        for inst, pin in re.findall(r'\(\s*(\S+)\s+(\S+)\s*\)', statement.split('+', 1)[0]):
            ni, np = norm(inst), norm(pin)
            pairs.append((ni, np))
            if ni != 'PIN':
                require(ni in components, 'Unknown DEF component in NETS: ' + ni)
                key = ni + '/' + np
                require(key not in terminals, 'Duplicate DEF terminal')
                terminals[key] = net
        nets[net] = pairs
    require(len(nets) == int(section[1]), 'Incomplete DEF NETS')

    net_drvs = {}
    net_lds = {}
    net_prts = {}
    for nname, pairs in nets.items():
        drvs, lds, raw_ports = [], [], []
        for inst, pin in pairs:
            if inst == 'PIN':
                raw_ports.append(pin)
                continue
            master = components[inst]
            if _is_def_output_pin(master, pin):
                drvs.append((inst + '/' + pin, master))
            else:
                lds.append((inst, pin, master))
        drvs.sort(key=lambda x: x[0])
        lds.sort(key=lambda x: (x[0], x[1]))
        ports = [(p, (port_dirs[p] == 'INPUT') if p in port_dirs else (not drvs)) for p in sorted(raw_ports)]
        net_drvs[nname] = drvs
        net_lds[nname] = lds
        net_prts[nname] = ports

    def trans_in_net(drv_pin, _master):
        inst = drv_pin.rsplit('/', 1)[0]
        return terminals.get(inst + '/A')

    def trans_out_net(inst_name, pin_name, _master):
        require(pin_name == 'A', 'Unexpected transparent input pin on ' + inst_name)
        out_net = terminals.get(inst_name + '/X')
        if out_net is None and inst_name.startswith('clkload'):
            return None
        require(out_net is not None, 'Disconnected transparent buffer output: ' + inst_name)
        return out_net

    rows = _resolve_manifest_branches(
        manifest,
        has_term=lambda p: p in terminals,
        term_net=lambda p: terminals.get(p),
        net_ports=lambda n: net_prts.get(n, []),
        net_drivers=lambda n: net_drvs.get(n, []),
        net_loads=lambda n: net_lds.get(n, []),
        trans_in_net=trans_in_net,
        trans_out_net=trans_out_net,
    )
    inferred_rows = [
        {
            'anchor': r['anchor'],
            'group': r['group'],
            'manifest_driver': r['manifest_driver'],
            'branch': r['branch'],
            'branch_driver': r['branch_driver'],
            'resolution': r['resolution'],
        }
        for r in rows if r['inferred']
    ]
    return {
        'unknown': 0,
        'resolution_counts': dict(sorted(Counter(r['resolution'] for r in rows).items())),
        'inferred_count': len(inferred_rows),
        'inferred_roots': inferred_rows,
        'roots': rows,
    }


def bbox(box):
    return [box.xMin(), box.yMin(), box.xMax(), box.yMax()]


def point(term):
    cell = term.getInst()
    return pin_edge(bbox(term.getBBox()), bbox(cell.getBBox()) if cell.getMaster().isBlock() else None)


def overlap(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def same_net(a, b):
    """Compare OpenDB dbNet proxies by name because SWIG proxies lack pointer equality."""
    return a is b if (a is None or b is None) else a.getName() == b.getName()


def terminal_index(block):
    index = {}
    for inst in block.getInsts():
        for term in inst.getITerms():
            name = norm(inst.getName() + '/' + term.getMTerm().getName())
            require(name not in index, 'Ambiguous terminal name')
            index[name] = term
    return index


def map_by_functional_sinks(block, manifest):
    """Map all original functional leaves, then resolve each live source branch.

    Intact non-clock roots whose manifest driver pin still drives their exact
    functional-leaf subtree keep direct_driver. Renamed/reassigned buffer roots
    and clocks walk backwards through transparent buffers from functional_leaves
    and require a unique order-independent lowest common ancestor (LCA).
    """
    terms = terminal_index(block)
    net_objs = {}
    for n in block.getNets():
        if n.isSpecial() or str(n.getSigType()) in ['POWER', 'GROUND']:
            continue
        nn = norm(n.getName())
        require(nn not in net_objs, 'Ambiguous normalized ODB net: ' + nn)
        net_objs[nn] = n

    def net_ports(nname):
        net = net_objs[nname]
        return sorted((norm(b.getName()), str(b.getIoType()) == 'INPUT') for b in net.getBTerms())

    def net_drivers(nname):
        net = net_objs[nname]
        return sorted(
            (norm(t.getInst().getName() + '/' + t.getMTerm().getName()), t.getInst().getMaster().getName())
            for t in net.getITerms()
            if str(t.getIoType()) == 'OUTPUT' and str(t.getSigType()) not in ['POWER', 'GROUND']
        )

    def net_loads(nname):
        net = net_objs[nname]
        return sorted(
            (norm(t.getInst().getName()), norm(t.getMTerm().getName()), t.getInst().getMaster().getName())
            for t in net.getITerms()
            if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ['POWER', 'GROUND']
        )

    def trans_in_net(drv_pin, _master):
        cell = terms[drv_pin].getInst()
        inputs = sorted(
            [t for t in cell.getITerms() if str(t.getIoType()) == 'INPUT' and str(t.getSigType()) not in ['POWER', 'GROUND']],
            key=lambda t: norm(t.getMTerm().getName()),
        )
        require(len(inputs) == 1, 'Transparent buffer input ambiguity: ' + norm(cell.getName()))
        in_net = inputs[0].getNet()
        return norm(in_net.getName()) if in_net is not None else None

    def trans_out_net(inst_name, pin_name, _master):
        in_term = terms.get(inst_name + '/' + pin_name)
        require(in_term is not None, 'Missing transparent terminal: ' + inst_name + '/' + pin_name)
        cell = in_term.getInst()
        in_terms = [t for t in cell.getITerms() if str(t.getIoType()) == 'INPUT' and str(t.getSigType()) not in ['POWER', 'GROUND']]
        out_terms = [t for t in cell.getITerms() if str(t.getIoType()) == 'OUTPUT' and str(t.getSigType()) not in ['POWER', 'GROUND']]
        require(len(in_terms) == 1 and len(out_terms) == 1, 'Transparent buffer pin ambiguity: ' + inst_name)
        require(pin_name == norm(in_terms[0].getMTerm().getName()), 'Unexpected transparent input pin on ' + inst_name)
        out_net = out_terms[0].getNet()
        if out_net is None and inst_name.startswith('clkload'):
            return None
        require(out_net is not None, 'Disconnected transparent buffer output: ' + inst_name)
        return norm(out_net.getName())

    return _resolve_manifest_branches(
        manifest,
        has_term=lambda p: p in terms,
        term_net=lambda p: norm(terms[p].getNet().getName()) if (p in terms and terms[p].getNet() is not None) else None,
        net_ports=net_ports,
        net_drivers=net_drivers,
        net_loads=net_loads,
        trans_in_net=trans_in_net,
        trans_out_net=trans_out_net,
    )


def select_site(block, master, anchor, reserved=(), exclude=None):
    """Minimize Manhattan distance on actual row sites, ties y/x/orientation.

    Test oriented master bbox, row/site alignment, every placed/fixed/tap/decap,
    placement blockages and macro halo. Search the same fixed 80um radius for
    every invocation; no alternate master, off-grid placement or DPL rescue.
    """
    units = block.getDbUnitsPerMicron()
    width, height = master.getWidth(), master.getHeight()
    exclude_name = None if exclude is None else exclude.getName()
    occupied = [bbox(i.getBBox()) for i in block.getInsts() if i.getName() != exclude_name and str(i.getPlacementStatus()) not in ['NONE', 'UNPLACED']]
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
    reply = design.evalTclString('if {[catch {\n' + command + '\n} t052_reply]} '
                                 '{set t052_result "T052_ERROR:$t052_reply"} '
                                 'else {set t052_result "T052_OK:$t052_reply"}')
    require(isinstance(reply, str) and reply.startswith('T052_OK:'), 'Tcl failed: ' + command + ': ' + str(reply))
    return reply[len('T052_OK:'):]


def quote(s):
    s = str(s)
    require('{' not in s and '}' not in s and '\n' not in s, 'Unsafe Tcl literal')
    return '{' + s + '}'


def topology(block):
    return {norm(n.getName()): sorted([norm(t.getInst().getName()+'/'+t.getMTerm().getName()) for t in n.getITerms()]
                                     + ['PORT:'+norm(t.getName()) for t in n.getBTerms()]) for n in block.getNets()}


def is_allowed_post_repair_buffer(name, master):
    """Permit standard noninverting buffers and hold-repair dlygate4sd3_1 cells."""
    if re.fullmatch(r'sky130_fd_sc_hd__(?:buf|clkbuf)_\d+', master):
        return True
    return master == 'sky130_fd_sc_hd__dlygate4sd3_1' and bool(re.fullmatch(r'hold\d+', norm(name)))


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
        require(inst is not None and is_allowed_post_repair_buffer(name, inst.getMaster().getName()),
                'Unproved buffer function')
        sig_pins = {
            t.getMTerm().getName(): str(t.getIoType())
            for t in inst.getITerms()
            if str(t.getSigType()) not in ['POWER', 'GROUND']
        }
        require(sig_pins == {'A': 'INPUT', 'X': 'OUTPUT'}, 'Unproved buffer pin signature')
        a_net, x_net = [inst.findITerm(p).getNet() for p in ['A', 'X']]
        require(a_net is not None and x_net is not None, 'Disconnected buffer pin')
        parent[find(x_net.getName())] = find(a_net.getName())
    inserted_names = {norm(x) for x in inserted}
    ignored_names = {norm(x) for x in ignored}
    groups = defaultdict(set)
    for n in block.getNets():
        for p in topology_net(n):
            inst_name = p.rsplit('/', 1)[0]
            if inst_name not in inserted_names and inst_name not in ignored_names:
                groups[find(n.getName())].add(p)
    return sorted(sorted(v) for v in groups.values() if v)


def topology_net(n):
    return [norm(t.getInst().getName()+'/'+t.getMTerm().getName()) for t in n.getITerms()] + ['PORT:'+norm(t.getName()) for t in n.getBTerms()]


def signal_partition(block):
    return sorted(sorted(topology_net(n)) for n in block.getNets() if topology_net(n))


def partition_digest(part):
    payload = json.dumps(part, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return {
        'net_count': len(part),
        'terminal_count': sum(len(group) for group in part),
        'sha256': hashlib.sha256(payload).hexdigest(),
    }


def map_digest(mapping):
    payload = json.dumps(mapping, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return {
        'net_count': len(mapping),
        'terminal_count': sum(len(terms) for terms in mapping.values()),
        'sha256': hashlib.sha256(payload).hexdigest(),
    }


def odb_signal_topology(block):
    """Extract canonical signal netlist and routed-net connectivity from OpenDB."""
    all_nets = {}
    routed_nets = {}
    unrouted_multipin = []
    for n in block.getNets():
        if n.isSpecial() or str(n.getSigType()) in ['POWER', 'GROUND']:
            continue
        terms = sorted(topology_net(n))
        if not terms:
            continue
        name = norm(n.getName())
        require(name not in all_nets, 'Ambiguous normalized ODB net: ' + name)
        all_nets[name] = terms
        if n.getWire() is not None:
            routed_nets[name] = terms
        elif len(terms) >= 2:
            unrouted_multipin.append(name)
    return {
        'all_nets': all_nets,
        'routed_nets': routed_nets,
        'unrouted_multipin_nets': sorted(unrouted_multipin),
    }


def spef_signal_topology(spef_path):
    """Parse signal net connectivity (*NAME_MAP and *D_NET/*CONN) from SPEF."""
    nmap = {}
    spef_nets = {}
    mode = None
    cur_net = None
    cur_terms = None
    saw_conn = False
    with Path(spef_path).open('r', encoding='utf-8') as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith('//'):
                continue
            if s == '*NAME_MAP':
                require(mode is None, 'Unexpected *NAME_MAP in SPEF')
                mode = 'MAP'
                continue
            if s == '*PORTS':
                mode = 'PORTS'
                continue
            if s.startswith('*D_NET '):
                require(cur_net is None, 'Unclosed *D_NET before: ' + s)
                parts = s.split()
                require(len(parts) >= 3, 'Malformed *D_NET: ' + s)
                tok = parts[1]
                require(not (tok.startswith('*') and tok[1:].isdigit()) or tok in nmap,
                        'Unmapped SPEF net token: ' + tok)
                cur_net = norm(nmap.get(tok, tok))
                require(cur_net not in spef_nets, 'Duplicate *D_NET: ' + cur_net)
                cur_terms = []
                saw_conn = False
                mode = 'NET'
                continue
            if mode == 'MAP' and s.startswith('*'):
                k, v = s.split(None, 1)
                require(k not in nmap, 'Duplicate *NAME_MAP key: ' + k)
                nmap[k] = v.strip()
            elif mode == 'NET':
                if s == '*CONN':
                    saw_conn = True
                    mode = 'CONN'
                elif s == '*END':
                    require(saw_conn, 'Missing *CONN in *D_NET: ' + cur_net)
                    spef_nets[cur_net] = sorted(cur_terms)
                    cur_net = None
                    cur_terms = None
                    mode = None
            elif mode == 'CONN':
                if s == '*END':
                    require(len(cur_terms) == len(set(cur_terms)), 'Duplicate SPEF terminal on ' + cur_net)
                    spef_nets[cur_net] = sorted(cur_terms)
                    cur_net = None
                    cur_terms = None
                    mode = None
                elif s.startswith(('*CAP', '*RES')):
                    mode = 'NET_BODY'
                elif s.startswith('*P '):
                    tok = s.split()[1]
                    require(not (tok.startswith('*') and tok[1:].isdigit()) or tok in nmap,
                            'Unmapped SPEF port token: ' + tok)
                    cur_terms.append('PORT:' + norm(nmap.get(tok, tok)))
                elif s.startswith('*I '):
                    tok = s.split()[1]
                    require(':' in tok, 'Malformed *I token: ' + tok)
                    inst_tok, pin = tok.rsplit(':', 1)
                    require(not (inst_tok.startswith('*') and inst_tok[1:].isdigit()) or inst_tok in nmap,
                            'Unmapped SPEF inst token: ' + inst_tok)
                    cur_terms.append(norm(nmap.get(inst_tok, inst_tok)) + '/' + norm(pin))
            elif mode == 'NET_BODY':
                if s == '*END':
                    require(len(cur_terms) == len(set(cur_terms)), 'Duplicate SPEF terminal on ' + cur_net)
                    spef_nets[cur_net] = sorted(cur_terms)
                    cur_net = None
                    cur_terms = None
                    mode = None
    require(cur_net is None, 'Truncated *D_NET in SPEF: ' + str(cur_net))
    return spef_nets


def compare_odb_and_spef_topology(d42_topo, rcx_topo, spef_nets):
    """Compare signal netlists across d42 ODB, RCX-parent ODB, and SPEF *D_NET/*CONN."""
    d42_all = d42_topo['all_nets']
    rcx_all = rcx_topo['all_nets']
    d42_routed = d42_topo['routed_nets']
    rcx_routed = rcx_topo['routed_nets']
    odb_diff = [k for k in set(d42_all) | set(rcx_all) if d42_all.get(k) != rcx_all.get(k)]
    odb_routed_diff = [k for k in set(d42_routed) | set(rcx_routed) if d42_routed.get(k) != rcx_routed.get(k)]
    spef_diff = [k for k in set(d42_routed) | set(spef_nets) if d42_routed.get(k) != spef_nets.get(k)]
    unannotated_multipin = [
        k for k, terms in d42_all.items()
        if len(terms) >= 2 and k not in spef_nets
    ]
    bad_multipin = sorted(
        set(d42_topo['unrouted_multipin_nets'])
        | set(rcx_topo['unrouted_multipin_nets'])
        | set(unannotated_multipin)
    )
    expected = {
        'odb_all': map_digest(d42_all),
        'routed': map_digest(d42_routed),
        'odb_diff_count': 0,
        'odb_routed_diff_count': 0,
        'spef_diff_count': 0,
        'bad_multipin_count': 0,
    }
    observed = {
        'odb_all': map_digest(rcx_all),
        'routed': map_digest(spef_nets),
        'odb_diff_count': len(odb_diff),
        'odb_routed_diff_count': len(odb_routed_diff),
        'spef_diff_count': len(spef_diff),
        'bad_multipin_count': len(bad_multipin),
    }
    return expected, observed


def insert_buffer(db, block, net, loads, master_name, site, serial):
    import odb
    require(loads and all(same_net(t.getNet(), net) and str(t.getIoType()) != 'OUTPUT' for t in loads), 'Bad branch loads')
    master = db.findMaster(master_name)
    require(master is not None, 'Missing requested master')
    name = 'T052_buf_' + str(serial)
    require(block.findInst(name) is None, 'Duplicate insertion name')
    # Temporarily unlock exactly the terminals being reconnected, restoring
    # their original flags immediately. No global dont_touch expression is used.
    touched = {}
    for t in loads:
        cell = t.getInst()
        cell_name = cell.getName()
        if cell_name not in touched:
            touched[cell_name] = (cell, cell.isDoNotTouch())
    net_locked = net.isDoNotTouch()
    try:
        net.setDoNotTouch(False)
        for cell, _flag in touched.values():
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
            require(same_net(terminal.getNet(), power), 'PG connection failed')
        actual = bbox(inst.getBBox())
        require(actual == site['bbox'], 'Orientation changes the selected bbox')
        return inst, new
    finally:
        net.setDoNotTouch(net_locked)
        for cell, flag in touched.values():
            cell.setDoNotTouch(flag)


def site_center(site):
    """Return center coordinate [x, y] in DBU of a selected site bbox."""
    a, b, c, d = site['bbox']
    return [(a + c) / 2.0, (b + d) / 2.0]


def macro_boxes(block):
    """Return all macro bounding boxes in DBU for the given OpenDB block."""
    return [bbox(i.getBBox()) for i in block.getInsts() if i.getMaster().isBlock()]


def push_outside_halos(target, macros, units):
    """Move a waypoint outside any macro 20um halo into the nearest vertical corridor."""
    pt = [float(target[0]), float(target[1])]
    for _ in range(max(1, len(macros))):
        moved = False
        for a, b, c, d in macros:
            if a - 20 * units <= pt[0] <= c + 20 * units and b - 20 * units <= pt[1] <= d + 20 * units:
                pt[0] = min([a - 35 * units, c + 35 * units], key=lambda x: (abs(x - pt[0]), x))
                moved = True
                break
        if not moved:
            break
    return pt


def detour_path_dbu(p, q, macros, margin=0):
    """Compute shortest rectilinear obstacle-avoiding path (length_dbu, waypoints) around macro boxes."""
    p0 = [float(p[0]), float(p[1])]
    q0 = [float(q[0]), float(q[1])]
    if not macros:
        return abs(q0[0] - p0[0]) + abs(q0[1] - p0[1]), [p0, q0]
    xs = sorted({p0[0], q0[0]} | {float(m[0] - margin) for m in macros} | {float(m[2] + margin) for m in macros})
    ys = sorted({p0[1], q0[1]} | {float(m[1] - margin) for m in macros} | {float(m[3] + margin) for m in macros})

    def seg_blocked(a, b):
        xlo, xhi = min(a[0], b[0]), max(a[0], b[0])
        ylo, yhi = min(a[1], b[1]), max(a[1], b[1])
        for mx0, my0, mx1, my1 in macros:
            if a[0] == b[0]:
                if mx0 < a[0] < mx1 and max(ylo, my0) < min(yhi, my1):
                    return True
            else:
                if my0 < a[1] < my1 and max(xlo, mx0) < min(xhi, mx1):
                    return True
        return False

    idx_x = {x: i for i, x in enumerate(xs)}
    idx_y = {y: i for i, y in enumerate(ys)}
    start = (idx_x[p0[0]], idx_y[p0[1]])
    goal = (idx_x[q0[0]], idx_y[q0[1]])
    dist = {start: 0.0}
    prev = {}
    pq = [(0.0, start)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == goal:
            path = []
            cur = u
            while cur in prev:
                path.append([xs[cur[0]], ys[cur[1]]])
                cur = prev[cur]
            path.append([xs[start[0]], ys[start[1]]])
            path.reverse()
            return d, path
        if d > dist.get(u, 1e30):
            continue
        ix, iy = u
        cur_pt = (xs[ix], ys[iy])
        for nix, niy in ((ix - 1, iy), (ix + 1, iy), (ix, iy - 1), (ix, iy + 1)):
            if 0 <= nix < len(xs) and 0 <= niy < len(ys):
                nxt_pt = (xs[nix], ys[niy])
                if not seg_blocked(cur_pt, nxt_pt):
                    nd = d + abs(nxt_pt[0] - cur_pt[0]) + abs(nxt_pt[1] - cur_pt[1])
                    if nd < dist.get((nix, niy), 1e30):
                        dist[(nix, niy)] = nd
                        prev[(nix, niy)] = u
                        heapq.heappush(pq, (nd, (nix, niy)))
    return abs(q0[0] - p0[0]) + abs(q0[1] - p0[1]), [p0, q0]


def mst_detour_dbu(points, macros):
    """Compute rectilinear obstacle-avoiding minimum spanning tree length in DBU."""
    if len(points) <= 1:
        return 0.0
    in_tree = {0}
    total = 0.0
    while len(in_tree) < len(points):
        best_d, best_j = min(
            (detour_path_dbu(points[i], points[j], macros)[0], j)
            for i in in_tree for j in range(len(points)) if j not in in_tree
        )
        total += best_d
        in_tree.add(best_j)
    return total


def path_midpoint(path):
    """Return [x, y] at half arclength along a rectilinear path."""
    segs = [abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(path, path[1:])]
    half = sum(segs) / 2.0
    acc = 0.0
    for (a, b), slen in zip(zip(path, path[1:]), segs):
        if acc + slen >= half and slen > 0:
            t = (half - acc) / slen
            return [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])]
        acc += slen
    return list(path[-1])


def estimate_wire_um(source_pt, load_pts, macros, units, floor_wire_um=0.0):
    """Estimate conservative wirelength (detour MST/HPWL/span/floor) and max span in microns."""
    span_um = max((abs(p[0] - source_pt[0]) + abs(p[1] - source_pt[1])) / units for p in load_pts)
    all_pts = [source_pt] + list(load_pts)
    hpwl_um = ((max(p[0] for p in all_pts) - min(p[0] for p in all_pts)) +
               (max(p[1] for p in all_pts) - min(p[1] for p in all_pts))) / units
    pair_um = max(detour_path_dbu(source_pt, p, macros)[0] / units for p in load_pts)
    mst_um = mst_detour_dbu(all_pts, macros) / units
    return max(span_um, hpwl_um, pair_um, mst_um, float(floor_wire_um)), span_um


def choose_waypoint_target(source_pt, load_pts, macros, units):
    """Pick a halo-cleared waypoint balancing upstream and downstream macro-detour lengths."""
    cent = [sum(p[a] for p in load_pts) / len(load_pts) for a in range(2)]
    direct_mid = push_outside_halos([(source_pt[a] + cent[a]) / 2.0 for a in range(2)], macros, units)
    cent_clear = push_outside_halos(cent, macros, units)
    _, dpath = detour_path_dbu(source_pt, cent_clear, macros, margin=25 * units)
    detour_mid = push_outside_halos(path_midpoint(dpath), macros, units)
    candidates = [direct_mid, detour_mid, cent_clear]
    best = None
    for cand in candidates:
        up_um = detour_path_dbu(source_pt, cand, macros)[0] / units
        dn_um = mst_detour_dbu([cand] + list(load_pts), macros) / units
        score = (max(up_um, dn_um), up_um + dn_um)
        if best is None or score < best[0]:
            best = (score, cand)
    return best[1]


def _term_anchor_point(term):
    """Return site bbox center for inserted T052 buffers or pin edge for baseline cells."""
    inst = term.getInst()
    if inst.getName().startswith('T052_buf_'):
        return site_center({'bbox': bbox(inst.getBBox())})
    return point(term)


def _append_buffer_record(records, inst, master_name, site, in_net, out_net, group):
    records.append({
        'instance': inst.getName(),
        'master': master_name,
        'site': site,
        'input_net': in_net.getName(),
        'output_net': out_net.getName(),
        'loads': sorted(norm(t.getInst().getName() + '/' + t.getMTerm().getName()) for t in group),
        'pg': {p: inst.findITerm(p).getNet().getName() for p in ['VPWR', 'VPB', 'VGND', 'VNB']},
    })


def refresh_buffer_records(block, records):
    """Refresh input_net, output_net, and live loads after recursive upstream/downstream splits."""
    for row in records:
        inst = block.findInst(row['instance'])
        require(inst is not None, 'Inserted buffer missing during record refresh: ' + row['instance'])
        in_net = inst.findITerm('A').getNet()
        out_net = inst.findITerm('X').getNet()
        require(in_net is not None and out_net is not None, 'Disconnected inserted buffer: ' + row['instance'])
        live_loads = sorted(
            norm(t.getInst().getName() + '/' + t.getMTerm().getName())
            for t in out_net.getITerms()
            if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ['POWER', 'GROUND']
        )
        require(live_loads, 'Inserted buffer drives no loads: ' + row['instance'])
        row['input_net'] = in_net.getName()
        row['output_net'] = out_net.getName()
        row['loads'] = live_loads


def split_upstream_segment(db, block, net, load_term, master_name, records, macros, depth):
    """Recursively split an upstream source->site segment after macro-halo push."""
    require(depth <= MAX_SPLIT_DEPTH and len(records) < 5000,
            'Fail-closed: upstream split bound exceeded on ' + norm(net.getName()))
    drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
    require(len(drivers) == 1 and not list(net.getBTerms()), 'Invalid upstream segment root')
    units = block.getDbUnitsPerMicron()
    source_pt = _term_anchor_point(drivers[0])
    dst_pt = _term_anchor_point(load_term)
    old_wire, _ = estimate_wire_um(source_pt, [dst_pt], macros, units)
    target = choose_waypoint_target(source_pt, [dst_pt], macros, units)
    master = db.findMaster(master_name)
    require(master is not None, 'Master missing')
    site = select_site(block, master, target)
    c_pt = site_center(site)
    up_wire, up_span = estimate_wire_um(source_pt, [c_pt], macros, units)
    dn_wire, dn_span = estimate_wire_um(c_pt, [dst_pt], macros, units)
    require(max(up_wire, dn_wire) < old_wire * 0.95,
            'Fail-closed: upstream split made no progress on ' + norm(net.getName()))
    inst, new = insert_buffer(db, block, net, [load_term], master_name, site, len(records) + 1)
    _append_buffer_record(records, inst, master_name, site, net, new, [load_term])
    if up_wire > MAX_DETOUR_WIRE_UM or up_span > MAX_SPAN_UM:
        split_upstream_segment(db, block, net, inst.findITerm('A'), master_name, records, macros, depth + 1)
    if dn_wire > MAX_DETOUR_WIRE_UM or dn_span > MAX_SPAN_UM:
        split_upstream_segment(db, block, new, load_term, master_name, records, macros, depth + 1)


def split_tree(db, block, net, master_name, serial, records, single=False, macro=False, floor_wire_um=0.0, depth=0):
    """Partition live loads by side and detour span, recursively along an obstacle-aware tree.

    Sites follow actual pin edges and clear macro halos; distances are measured from
    site bbox centers consistently with measure_t052. Long detour branches and pushed
    upstream source->site segments split recursively until within bounds or fail closed.
    """
    require(depth <= MAX_SPLIT_DEPTH and len(records) < 5000,
            'Fail-closed: split_tree bound exceeded on ' + norm(net.getName()))
    loads = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ['POWER', 'GROUND']]
    drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
    require(len(drivers) == 1 and loads and not list(net.getBTerms()), 'Invalid mutation root')
    source = _term_anchor_point(drivers[0])
    master = db.findMaster(master_name)
    require(master is not None, 'Master missing')
    macros = macro_boxes(block)
    units = block.getDbUnitsPerMicron()
    groups = [loads]
    if not single and not macro:
        while any(
            len(g) > 12 or (len(g) > 1 and mst_detour_dbu([_term_anchor_point(t) for t in g], macros) / units > MAX_GROUP_DETOUR_UM)
            for g in groups
        ):
            refined = []
            for g in groups:
                if len(g) <= 12 and not (len(g) > 1 and mst_detour_dbu([_term_anchor_point(t) for t in g], macros) / units > MAX_GROUP_DETOUR_UM):
                    refined.append(g)
                    continue
                points = [_term_anchor_point(t) for t in g]
                axis = max(range(2), key=lambda a: max(p[a] for p in points) - min(p[a] for p in points))
                ordered = sorted(g, key=lambda t: (_term_anchor_point(t)[axis], norm(t.getInst().getName() + '/' + t.getMTerm().getName())))
                refined.extend([ordered[:len(g) // 2], ordered[len(g) // 2:]])
            groups = refined
    for group in groups:
        points = [_term_anchor_point(t) for t in group]
        pre_wire, _ = estimate_wire_um(source, points, macros, units, floor_wire_um=floor_wire_um if len(groups) == 1 else 0.0)
        target = list(source) if macro else choose_waypoint_target(source, points, macros, units)
        site = select_site(block, master, target)
        c_pt = site_center(site)
        inst, new = insert_buffer(db, block, net, group, master_name, site, len(records) + 1)
        _append_buffer_record(records, inst, master_name, site, net, new, group)
        if not single and not macro:
            up_wire, up_span = estimate_wire_um(source, [c_pt], macros, units)
            if up_wire > MAX_DETOUR_WIRE_UM or up_span > MAX_SPAN_UM:
                split_upstream_segment(db, block, net, inst.findITerm('A'), master_name, records, macros, depth + 1)
            dn_wire, dn_span = estimate_wire_um(c_pt, points, macros, units)
            if dn_wire > MAX_DETOUR_WIRE_UM or dn_span > MAX_SPAN_UM:
                if len(group) == 1:
                    require(dn_wire < pre_wire * 0.95,
                            'Fail-closed: downstream split made no progress on ' + norm(new.getName()))
                split_tree(db, block, new, master_name, len(records), records, single=False, macro=False, floor_wire_um=0.0, depth=depth + 1)
    if not single and not macro:
        rem = [t for t in net.getITerms() if str(t.getIoType()) != 'OUTPUT' and str(t.getSigType()) not in ['POWER', 'GROUND']]
        if len(rem) > 1:
            rem_wire, rem_span = estimate_wire_um(source, [_term_anchor_point(t) for t in rem], macros, units)
            if len(rem) > 12 or rem_wire > MAX_SPAN_UM or rem_span > MAX_SPAN_UM:
                split_tree(db, block, net, master_name, len(records), records, single=False, macro=False, floor_wire_um=0.0, depth=depth + 1)
    if depth == 0:
        refresh_buffer_records(block, records)
    return len(records)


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
    manifest = read(report_path('manifest-324.json'))
    manifest_by_net = {r['net']: r for r in manifest['nets']}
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
                whitelist = read(report_path('whitelist.json'))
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
                    pins = {t.getMTerm().getName(): (t.getNet().getName() if t.getNet() is not None else None) for t in inst.getITerms()}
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
                    require(all((inst.findITerm(p).getNet().getName() if inst.findITerm(p).getNet() is not None else None) == n for p, n in pins.items()), 'Upsize connectivity differs')
                    swaps.append({'instance': instname, 'before': old, 'after': replacement.getName(), 'family': family,
                                  'function_proofs': proofs, 'site': site})
                    continue
            split_tree(db, block, net, master, len(records), records,
                       single=request['phase'] in ['QS', 'QU', 'QC'], macro=row['group'] == 'macro_output',
                       floor_wire_um=manifest_by_net[name]['wire_um'])
    refresh_buffer_records(block, records)
    inserted = [r['instance'] for r in records]
    terms = terminal_index(block)
    for row in records:
        row['load_nets'] = {p: terms[p].getNet().getName() for p in row['loads']}
    after_contracted = contracted(block, inserted)
    require(after_contracted == before, 'Contracted netlist is not equivalent')
    require(not plan.get('buffer_count') or len(records) == plan['buffer_count'], 'Sample buffer count differs')
    tcl(design, 'check_placement -verbose', output)
    views = export_views(design, request['state'], output)
    # Fresh load in a clean OpenROAD subprocess proves all four exported views
    # exist at the mutation boundary without hitting ORD-0047 singleton DB state.
    from dryrun_t052 import spawn_worker
    reloaded = spawn_worker({'mode': 'reload_partition', 'output': str(output / 'reload-check'), 'state': {**request['state'], **views}, 'config': request['config']})
    require(reloaded['partition_digest'] == partition_digest(signal_partition(block)), 'ODB reload topology mismatch')
    write(output / 'insertion.json', {'phase': request['phase'], 'mapping': mapping, 'buffers': records, 'swaps': swaps,
                                     'original_masters': original_masters,
                                     'before_partition': partition_digest(before),
                                     'after_contracted_partition': partition_digest(after_contracted),
                                     'source_hashes': {p: sha(p) for p in [request['state']['odb'], request['state']['sdc']]},
                                     'views': views, 'complete': COMPLETE_MARKER})
    write(output / 'views.json', views)


def runtime_main():
    require(Path('/work').is_dir() and Path('/pdk').is_dir(), 'Runtime requires runner mounts')
    req_path = os.environ.get('T052_REQUEST') or os.environ['T051_REQUEST']
    request = read(req_path)
    output = Path(request['output']).resolve()
    require(output.is_relative_to(Path('/out')) and output != Path('/out'), 'Runtime writes must stay under /out')
    if request['mode'] == 'insert':
        mutate(request)
    else:
        from dryrun_t052 import runtime_worker
        runtime_worker(request)


if __name__ == '__main__':
    runtime_main()
