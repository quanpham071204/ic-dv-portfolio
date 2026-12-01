#!/usr/bin/env python3
"""Runner-owned scratch capability probes and read-only per-corner STA workers.

Only main() and runtime_worker() execute tools; imports are inert. Every generated
script, database, report and temporary directory belongs to /out.
"""
from __future__ import annotations

import argparse
import csv
import inspect
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import traceback
from unittest.mock import patch

_SOC_DIR = str(Path(__file__).resolve().parent)
if _SOC_DIR not in sys.path:
    sys.path.insert(0, _SOC_DIR)

from measure_t052 import (read, write, sha, require, norm, pin_edge, PVT, checks,
                          walk_paths, annotation_context, sta_target_groups,
                          sta_worker_source_hashes, grt_guide_wire_um,
                          DEFAULT_SERIES, normalize_series, guard_frozen_series_dir)

from insert_t052 import (COMPLETE_MARKER, TRANSPARENT, load_design, tcl, quote, bbox, point,
                         terminal_index, same_net, insert_buffer, select_site, signal_partition,
                         partition_digest, map_digest, odb_signal_topology,
                         is_allowed_post_repair_buffer, export_views, contracted,
                         liberty_function, map_by_functional_sinks, map_def_sinks, split_tree,
                         site_center, push_outside_halos, estimate_wire_um,
                         refresh_buffer_records, compare_odb_and_spef_topology,
                         report_path)


def output_path(path):
    p = Path(path).resolve()
    require(p.is_relative_to(Path('/out')), 'Write outside /out')
    return p


def spawn_worker(request):
    output = output_path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    path = output / 'request.json'
    write(path, request)
    env = {**os.environ, 'T052_REQUEST': str(path), 'HOME': '/out', 'TMPDIR': '/out', 'PYTHONDONTWRITEBYTECODE': '1'}
    with (output / 'openroad.log').open('w') as log:
        result = subprocess.run(['openroad', '-exit', '-no_splash', '-python', '/work/openlane/soc/insert_t052.py'],
                                env=env, cwd=output, stdout=log, stderr=subprocess.STDOUT, check=False)
    require(result.returncode == 0, 'OpenROAD worker exit ' + str(result.returncode) + ': ' + str(output))
    return read(output / 'worker.json')


def configure_grt(tech, design, config, corner, output):
    """Use the source nominal TLEF and source routing policy, without repair."""
    run = lambda c: tcl(design, c, output)
    paths = [v for k, v in config['TECH_LEFS'].items() if k.startswith('nom')]
    require(len(paths) == 1, 'No unique source nominal TLEF')
    path = paths[0]
    if isinstance(path, list):
        require(len(path) == 1, 'Ambiguous nominal TLEF'); path = path[0]
    text = Path(path).read_text()
    rc = []
    for name, body in re.findall(r'^LAYER (\S+)\s*\n(.*?)^END \1\s*$', text, re.M | re.S):
        layer = tech.getDB().getTech().findLayer(name)
        resistance = re.search(r'RESISTANCE\s+(?:RPERSQ\s+)?([\d.eE+-]+)', body)
        if layer is None or not resistance:
            continue
        r = float(resistance[1]); cap = 0
        if layer.getRoutingLevel() > 0:
            width = float(re.search(r'\bWIDTH\s+([\d.eE+-]+)', body)[1])
            area = float(re.search(r'CAPACITANCE\s+CPERSQDIST\s+([\d.eE+-]+)', body)[1])
            edge = float(re.search(r'EDGECAPACITANCE\s+([\d.eE+-]+)', body)[1])
            cap = width*area+2*edge
            r = r/width*1e6
        run('rsz::set_layer_rc_cmd [[ord::get_db_tech] findLayer ' + name + '] [sta::find_corner ' + corner + '] ' + str(r) + ' ' + str(cap*1e-6))
        rc.append({'layer': name, 'r_si': r, 'c_si': cap*1e-6})
    run('set_wire_rc -signal -corner ' + corner + ' -layers {met1 met2 met3 met4 met5}')
    run('set_wire_rc -clock -corner ' + corner + ' -layers {met1 met2 met3 met4 met5}')
    clock_lo = config['RT_CLOCK_MIN_LAYER'] or config['RT_MIN_LAYER']
    clock_hi = config['RT_CLOCK_MAX_LAYER'] or config['RT_MAX_LAYER']
    run('set_routing_layers -signal ' + config['RT_MIN_LAYER'] + '-' + config['RT_MAX_LAYER'] +
        ' -clock ' + clock_lo + '-' + clock_hi)
    run('set_global_routing_layer_adjustment * ' + str(config['GRT_ADJUSTMENT']))
    layers = sorted([x for x in tech.getDB().getTech().getLayers() if x.getRoutingLevel() > 0], key=lambda x: x.getRoutingLevel())
    adjustments = config['GRT_LAYER_ADJUSTMENTS']
    if isinstance(adjustments, str):
        adjustments = adjustments.split()
    require(len(adjustments) <= len(layers), 'Layer adjustment count differs')
    for layer, value in zip(layers, adjustments):
        run('set_global_routing_layer_adjustment ' + layer.getName() + ' ' + str(value))
    run('set_macro_extension ' + str(config['GRT_MACRO_EXTENSION']))
    guide = Path(output) / 'fresh.guide'
    run('global_route -guide_file ' + quote(guide) + ' -congestion_iterations ' + str(config['GRT_OVERFLOW_ITERS']) + ' -verbose')
    require(guide.is_file() and guide.stat().st_size > 0, 'No fresh GRT guide')
    run('estimate_parasitics -global_routing')
    return {'tlef': path, 'sha256': sha(path), 'layers': rc, 'guide': str(guide), 'guide_sha256': sha(guide)}


def wire_geometry(wire):
    import odb
    require(wire is not None, 'No routed wire')
    decoder = odb.dbWireDecoder(); decoder.begin(wire)
    junctions, layer, previous, length, points_ext = {}, None, None, 0, 0
    while True:
        op = decoder.next()
        if op == odb.dbWireDecoder.END_DECODE:
            break
        if op in [odb.dbWireDecoder.PATH, odb.dbWireDecoder.SHORT, odb.dbWireDecoder.VWIRE]:
            layer, previous = decoder.getLayer(), None
        elif op == odb.dbWireDecoder.JUNCTION:
            previous, layer = junctions[decoder.getJunctionValue()]
        elif op in [odb.dbWireDecoder.POINT, odb.dbWireDecoder.POINT_EXT]:
            xy = list(decoder.getPoint())[:2]
            require(len(xy) == 2, 'Decoder point binding differs')
            if previous is not None:
                length += abs(xy[0]-previous[0])+abs(xy[1]-previous[1])
            previous = xy
            junctions[decoder.getJunctionId()] = (xy, layer)
            points_ext += int(op == odb.dbWireDecoder.POINT_EXT)
        elif op in [odb.dbWireDecoder.VIA, odb.dbWireDecoder.TECH_VIA]:
            via = decoder.getVia() if op == odb.dbWireDecoder.VIA else decoder.getTechVia()
            lo, hi = via.getBottomLayer(), via.getTopLayer()
            layer = hi if layer.getName() == lo.getName() else lo
            junctions[decoder.getJunctionId()] = (previous, layer)
    return {'length_dbu': length, 'points_ext': points_ext}


def probe(request):
    output = output_path(request['output'])
    tech, design = load_design(request['state'], request['config'], output)
    block, db = design.getBlock(), tech.getDB()
    comparisons = {}
    def compare(category, subject, expected, observed):
        comparisons.setdefault(category, []).append({'subject': subject, 'expected': expected, 'observed': observed})
    import odb
    capabilities = {name: dir(value) for name, value in [('Tech', tech), ('DB', db), ('Block', block),
                   ('ITerm', next(iter(terminal_index(block).values()))), ('WireDecoder', odb.dbWireDecoder())]}
    write(output / 'capabilities.json', {'dir': capabilities,
          'helpers': {f.__name__: inspect.getsource(f) for f in [tcl, load_design, select_site, wire_geometry, pin_edge]}})
    compare('api_errors', 'Tech.getDB/findMaster', True, db.findMaster('sky130_fd_sc_hd__buf_2') is not None)
    for master in ['buf_2', 'clkbuf_8', 'buf_4']:
        compare('api_errors', master, True, db.findMaster('sky130_fd_sc_hd__'+master) is not None)
    caught = design.evalTclString('if {[catch {error T052_INTENTIONAL} msg]} {set reply "CAUGHT:$msg"} else {set reply BAD}')
    compare('tcl_errors', 'catch error string', 'CAUGHT:T052_INTENTIONAL', caught)
    compare('context_errors', 'propagated clocks', '1', tcl(design, 'expr {[llength [all_clocks]] > 0}', output))
    def check_sta_context():
        # Exercise the same clock and slew binding used by BASE/candidates, without
        # registering these scratch values as baseline measurements.
        pin = 'g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0'
        reply = tcl(design, 'set p [get_pins -quiet '+quote(pin)+']; '
                    'if {[llength $p]!=1} {error {Missing bank5 probe pin}}; '
                    'set clocks [get_property $p clocks]; '
                    'if {[llength $clocks]!=1} {error {Missing bank5 clock}}; '
                    'set clk [lindex $clocks 0]; set waveform [$clk waveform]; if {[llength $waveform]!=2} {error {Missing bank5 waveform}}; '
                    'set n 0; foreach v [$p vertices] {if {$v!="NULL"} {foreach edge {rise fall} {'
                    'if {[llength [$v arrivals_clk $edge $clk $edge]]!=2} {error {Arrival binding differs}}; '
                    'set s [$v slew_corner $edge [sta::find_corner nom_tt_025C_1v80] max]; incr n}}}; set n', output)
        compare('context_errors', 'bank5 arrival/slew binding both edges', '2', reply)
        tcl(design, 'report_clock_latency -corner nom_tt_025C_1v80 > '+quote(output/'scratch-clock.rpt'), output)
        tcl(design, 'report_parasitic_annotation -report_unannotated > '+quote(output/'annotation.rpt'), output)
        compare('guide_annotation_errors', 'annotation report exists', True, (output/'annotation.rpt').is_file())
        require(annotation_context is not None, 'measure_t052.annotation_context is required')
        exempt = annotation_context(design, output)
        unannotated = {norm(x) for x in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', (output/'annotation.rpt').read_text())}
        compare('guide_annotation_errors', 'unexplained unannotated drivers', 0, len(unannotated - set(exempt)))
    extra_hashes = []
    wires = [n for n in block.getNets() if n.getWire() is not None and not n.isSpecial()]
    if wires:
        measured = []
        for net in sorted(wires, key=lambda n: n.getName()):
            geometry = wire_geometry(net.getWire())
            if geometry['points_ext']:
                measured = [net.getName(), geometry]; break
        compare('decoder_errors', 'extension path decoded', True, bool(measured))
        write(output / 'decoded-wire.json', measured)
        # Load nominal RCX SPEF on the unmodified post-DRT DB before scratch mutation.
        rcx_state = read(Path(request['state']['odb']).parent.parent / '52-openroad-rcx/state_out.json')
        spef = rcx_state['spef']['nom_*']
        require(Path(spef).is_file(), 'Missing post-DRT nominal SPEF')
        tcl(design, 'read_spef -corner nom_tt_025C_1v80 ' + quote(spef), output)
        check_sta_context()
        extra_hashes.append(spef)
    else:
        # d36 has no routed signal wires. Probe the extension decoder on d42;
        # absence of signal routing at d36 is explicitly recorded.
        compare('decoder_errors', 'pre-DRT signal wires', 0, len(wires))
    before = partition_digest(signal_partition(block))
    root = next(n for n in block.getNets() if norm(n.getName()) == '_16400_')
    master = db.findMaster('sky130_fd_sc_hd__clkbuf_8')
    loads = [t for t in root.getITerms() if str(t.getIoType()) != 'OUTPUT']
    driver = next(t for t in root.getITerms() if str(t.getIoType()) == 'OUTPUT')
    site = select_site(block, master, point(driver))
    inst, net = insert_buffer(db, block, root, loads, master.getName(), site, 999999)
    compare('swap_reconnect_errors', 'moved live loads', True, all(same_net(t.getNet(), net) for t in loads))
    compare('swap_reconnect_errors', 'swap same master', True, bool(inst.swapMaster(master)))
    for status in ['FIRM', 'LOCKED', 'PLACED']:
        inst.setPlacementStatus(status)
        compare('placement_status_errors', status, status, str(inst.getPlacementStatus()))
    inst.setPlacementStatus('FIRM')
    for pin, name in [('VPWR', 'VPWR'), ('VPB', 'VPWR'), ('VGND', 'VGND'), ('VNB', 'VGND')]:
        compare('pg_errors', pin, name, inst.findITerm(pin).getNet().getName())
    tcl(design, 'check_placement -verbose', output)
    tcl(design, 'detailed_placement', output)
    tcl(design, 'optimize_mirroring', output)
    compare('placement_status_errors', 'FIRM position after DPL', [site['x'], site['y']], list(inst.getLocation()))
    compare('placement_status_errors', 'FIRM orient after mirroring', site['orient'], str(inst.getOrient()))
    views = export_views(design, request['state'], output)
    reloaded = spawn_worker({'mode': 'reload_partition', 'output': str(output / 'reload-check'), 'state': {**request['state'], **views}, 'config': request['config']})
    compare('reload_errors', 'ODB topology reload', partition_digest(signal_partition(block)), reloaded['partition_digest'])
    # Load each exported netlist with technology LEFs, Liberty, and constraints
    # in a fresh OpenROAD subprocess so the singleton DB stays isolated.
    for fmt in ['nl', 'pnl']:
        synced = spawn_worker({'mode': 'view_sync', 'output': str(output / ('view-' + fmt)), 'fmt': fmt, 'verilog': views[fmt], 'sdc': views['sdc'], 'cell': inst.getName(), 'config': request['config']})
        compare('view_sync_errors', fmt+' new buffer visible', '1', synced['cell_count'])
    if not wires:
        configure_grt(tech, design, request['config'], 'nom_tt_025C_1v80', output)
        check_sta_context()
    write(output / 'worker.json', {'comparisons': comparisons, 'source_hashes': {p: sha(p) for p in [request['state']['odb'], request['state']['sdc']] + extra_hashes},
                                 'before_partition': before, 'scratch_views': views, 'complete': COMPLETE_MARKER})


def sta_worker(request):
    output = output_path(request['output'])
    corner = request['corner']
    tech, design = load_design(request['state'], request['config'], output, [corner])
    run = lambda c: tcl(design, c, output)
    sources = {request['state'][k]: sha(request['state'][k]) for k in ['odb', 'def', 'nl', 'pnl', 'sdc']}
    for name in walk_paths(request['config']):
        if re.search(r'\.(lib|lef|tlef)(\.gz)?$', name):
            sources[name] = sha(name)
    if request['parasitics'] == 'GRT':
        parasitics = configure_grt(tech, design, request['config'], corner, output)
        sources[parasitics['tlef']] = parasitics['sha256']
        sources[parasitics['guide']] = parasitics['guide_sha256']
    else:
        spef = request['spef']
        require(Path(spef).is_file(), 'Missing topology-matched SPEF')
        run('read_spef -corner ' + corner + ' ' + quote(spef))
        sources[spef] = sha(spef)
    # Query with a large positive slack ceiling: preserve signed positive WS.
    for delay, name in [('max', 'max'), ('min', 'min')]:
        path = output / (name + '.rpt')
        run('report_checks -corner '+corner+' -path_delay '+delay+' -group_count 1000000000 -endpoint_count 1 '
            '-unique_paths_to_endpoint -fields {slew cap fanout} -format full_clock_expanded -digits 17 > '+quote(path))
        with path.open('a') as f:
            f.write(COMPLETE_MARKER + '\n')
    run('report_check_types -corner '+corner+' -max_slew -max_capacitance -violators -digits 17 -no_line_splits > '+quote(output/'checks.rpt'))
    with (output/'checks.rpt').open('a') as f:
        f.write(COMPLETE_MARKER + '\n')
    run('report_parasitic_annotation -report_unannotated > '+quote(output/'annotation.rpt'))
    require(annotation_context is not None, 'measure_t052.annotation_context is required')
    annotation_context(design, output)
    run('check_setup -verbose > '+quote(output/'coverage.rpt'))
    with (output/'coverage.rpt').open('a') as f:
        f.write(COMPLETE_MARKER + '\n')
    # With exactly one corner there are two analysis points (min/max). The
    # pinned Graph.i exposes arrivals_clk and slew_corner, both in SI units.
    # Subtract the corresponding source clock edge to obtain leaf latency.
    block = design.getBlock()
    sinks = sorted(norm(i.getName()+'/'+t.getMTerm().getName()) for i in block.getInsts() for t in i.getITerms()
                   if str(t.getIoType()) == 'INPUT' and (t.getMTerm().getName() in ['CLK', 'clk0', 'clk1']))
    require(sinks, 'No clock sink universe')
    leaves = output/'leaves.tsv'
    pins_tcl = ' '.join(quote(pin) for pin in sinks)
    command = '\n'.join([
        'set f [open ' + quote(leaves) + ' w]',
        r'puts $f [join {pin edge clock latency_ns} "\t"]',
        'foreach pin [list ' + pins_tcl + '] {',
        '  set p [get_pins -quiet $pin]',
        '  if {[llength $p] != 1} {error "Missing clock pin: $pin"}',
        '  set clocks [get_property $p clocks]',
        '  if {[llength $clocks] != 1} {error "Clock domain missing/ambiguous: $pin"}',
        '  set clk [lindex $clocks 0]',
        '  set waveform [$clk waveform]',
        '  if {[llength $waveform] != 2} {error "Clock waveform missing/ambiguous: $pin"}',
        '  foreach edge {rise fall} origin $waveform {',
        '    set values {}',
        '    foreach v [$p vertices] { if {$v != "NULL"} {',
        '      foreach a [$v arrivals_clk $edge $clk $edge] { lappend values [expr {($a-$origin)*1e9}] }',
        '    }}',
        '    if {[llength $values] != 2} {error "Analysis point count differs: $pin $edge"}',
        '    set latency [lindex [lsort -real $values] end]',
        '    if {abs($latency)>1000} {error "Unconstrained clock arrival: $pin $edge"}',
        r'    puts $f [join [list $pin $edge [get_full_name $clk] $latency] "\t"]',
        '  }',
        '}',
        'close $f',
    ])
    run(command)
    run('report_clock_latency -corner '+corner+' > '+quote(output/'clock-extrema.rpt'))
    if (
        (request['phase'] in ['QS', 'QU', 'QC'] and corner in ('nom_ss_100C_1v60', 'max_ss_100C_1v60')) or
        (request['phase'] == 'G40' and corner == 'nom_ss_100C_1v60')
    ):
        segment_observations(design, request, output)
    # Explicit path sets prove bank5 launch/capture, macro and reset coverage via measure_t052.
    groups = sta_target_groups()
    for name, selector in groups.items():
        for delay in ['min', 'max']:
            path = output/(name+'-'+delay+'.rpt')
            run('report_checks -corner '+corner+' '+selector+' -path_delay '+delay+' -group_count 1000000000 '
                '-unique_paths_to_endpoint -digits 17 > '+quote(path))
            with path.open('a') as f:
                f.write(COMPLETE_MARKER + '\n')
    sources = sta_worker_source_hashes(output, sources)
    write(output/'worker.json', {'phase': request['phase'], 'corner': corner, 'parasitics': request['parasitics'],
                                'clock_sink_universe': sinks, 'source_hashes': sources, 'complete': COMPLETE_MARKER})


def segment_observations(design, request, output):
    corner = request['corner']
    hooks = list(Path('/out').glob('*-soc-insertchannelwaypoints/insertion.json'))
    require(len(hooks) == 1, 'No insertion provenance for segments')
    insertion = read(hooks[0])
    buffers = insertion['buffers']
    block = design.getBlock()
    index = {norm(n.getName()): n for n in block.getNets()}
    dbu_per_um = float(block.getDbUnitsPerMicron())
    guide_path = output / 'fresh.guide'
    req_seen, required, core_nets = set(), [], set()

    def add_req(net_name, core=True):
        nn = norm(net_name)
        if core:
            core_nets.add(nn)
        if nn not in req_seen:
            req_seen.add(nn)
            required.append(nn)

    if request['phase'] == 'G40':
        for m_row in insertion.get('mapping', []):
            add_req(m_row['branch'], core=True)
        for row in buffers:
            add_req(row['input_net'], core=True)
            add_req(row['output_net'], core=True)
        wl = read(report_path('whitelist.json'))
        inst_by_norm = {norm(i.getName()): i for i in block.getInsts()}
        for item in wl['logic']:
            inst_name = norm(item['pin']).rsplit('/', 1)[0]
            inst = block.findInst(inst_name) or inst_by_norm.get(inst_name)
            if inst is None:
                continue
            for term in inst.getITerms():
                if str(term.getIoType()) != 'OUTPUT' and str(term.getSigType()) not in ['POWER', 'GROUND'] and term.getNet() is not None:
                    add_req(term.getNet().getName(), core=False)
    else:
        require(len(buffers) >= 1, 'Sample insertion must contain at least one buffer')
        for row in buffers:
            add_req(row['input_net'], core=True)
            add_req(row['output_net'], core=True)

    guide_lengths = grt_guide_wire_um(guide_path, req_seen, dbu_per_um) if guide_path.is_file() else {}
    segments = []
    tmp_rpt = output / 'segment-check.rpt'
    for number, name in enumerate(required):
        if name not in index:
            require(name not in core_nets, 'Sample segment disappeared: ' + name)
            continue
        net = index[name]
        drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
        loads, slews = [], []
        for term in net.getITerms():
            if str(term.getIoType()) == 'OUTPUT' or str(term.getSigType()) in ['POWER', 'GROUND']:
                continue
            pin = norm(term.getInst().getName()+'/'+term.getMTerm().getName())
            loads.append(pin)
        if not drivers or not loads:
            require(name not in core_nets, 'Incomplete segment terminals on ' + name)
            continue
        require(len(drivers) == 1, 'Multiple drivers on segment ' + name)
        n = quote(name)
        values = tcl(design, 'set n [get_nets -quiet '+n+']; if {[llength $n]!=1} {error {Missing net}}; '
                      'set c [sta::find_corner '+corner+']; '
                      'list [expr {[$n wire_capacitance $c max]*1e12}] [expr {[$n pin_capacitance $c max]*1e12}]', output).split()
        require(len(values) == 2, 'Missing total wire/pin capacitance')
        report = (output / f'segment-{number}.rpt') if request['phase'] in ['QS', 'QU', 'QC'] else tmp_rpt
        tcl(design, 'report_check_types -net '+n+' -corner '+corner+' -max_slew -max_capacitance '
            '-digits 17 -no_line_splits > '+quote(report), output)
        parsed = checks(report)
        limits = [float(r['limit']) for (kind, pin), r in parsed.items() if kind == 'cap']
        require(len(limits) == 1, 'No unique measured segment driver cap limit')
        for pin in loads:
            reply = tcl(design, 'set p [get_pins -quiet '+quote(pin)+']; set result {}; '
                        'foreach v [$p vertices] {if {$v!="NULL"} {foreach e {rise fall} {'
                        'lappend result [expr {[$v slew_corner $e [sta::find_corner '+corner+'] max]*1e9}]}}}; set result', output)
            slews.extend(float(x) for x in reply.split())
        require(slews, 'Missing segment load slews on ' + name)
        if net.getWire() is not None:
            wire_um = wire_geometry(net.getWire())['length_dbu'] / dbu_per_um
        else:
            wire_um = float(guide_lengths.get(name, 0.0))
        segments.append({'net': name, 'wire_pf': float(values[0]), 'pin_diode_pf': [float(values[1])],
                         'wire_um': wire_um, 'loads': sorted(loads),
                         'slew_ss_ns': slews, 'liberty_limit_pf': limits[0],
                         'macro_stub': drivers[0].getInst().getMaster().isBlock()})
    if tmp_rpt.is_file():
        tmp_rpt.unlink()
    roots = request['phase_plan'].get('roots', sorted(r['anchor'] for r in insertion.get('mapping', [])))
    write(output/'segments.json', {'roots': roots, 'inserted_buffers': [x['instance'] for x in buffers],
                                  'required_nets': [s['net'] for s in segments], 'segments': segments})


def audit_worker(request):
    output = output_path(request['output'])
    tech, design = load_design(request['state'], request['config'], output)
    block = design.getBlock()
    hooks = list(Path('/out').glob('*-soc-insertchannelwaypoints/insertion.json'))
    require(len(hooks) == 1, 'No unique insertion provenance for audit')
    insertion = read(hooks[0])
    original = insertion['original_masters']
    inserted = [r['instance'] for r in insertion['buffers']]
    ignored, functions = [], []
    for inst in block.getInsts():
        name, master = inst.getName(), inst.getMaster().getName()
        if name not in original and name not in inserted:
            if re.fullmatch(r'sky130_fd_sc_hd__diode_\d+', master):
                ignored.append(name)
            else:
                require(is_allowed_post_repair_buffer(name, master), 'Unproved post-repair cell: '+name)
                if master == 'sky130_fd_sc_hd__dlygate4sd3_1':
                    proofs = []
                    for paths in request['config']['LIB'].values():
                        for path in paths:
                            proofs.append({
                                'subject': name+':'+path,
                                'expected': liberty_function(path, 'sky130_fd_sc_hd__buf_2'),
                                'observed': liberty_function(path, master),
                            })
                    require(proofs, 'Missing post-repair delay function proof')
                    functions.extend(proofs)
                inserted.append(name)
        elif name in original and original[name] != master:
            # Repair may resize an existing cell, but must preserve its function.
            require(original[name].rsplit('_', 1)[0] == master.rsplit('_', 1)[0], 'Post-repair cell family changed: '+name)
            proofs = []
            for paths in request['config']['LIB'].values():
                for path in paths:
                    proofs.append({'subject': name+':'+path, 'expected': liberty_function(path, original[name]),
                                   'observed': liberty_function(path, master)})
            require(proofs, 'Missing post-repair function proof')
            functions.extend(proofs)
    partition = contracted(block, inserted, ignored)
    terminal_nets = {pin: norm(t.getNet().getName()) if t.getNet() else None
                     for pin, t in terminal_index(block).items()}
    instances = {}
    pg, topology_checks, placement = [], [], []
    occupied = {}
    scale = block.getDbUnitsPerMicron()*20
    def cells_for(box):
        return [(x, y) for x in range(box[0]//scale, (box[2]-1)//scale+1)
                for y in range(box[1]//scale, (box[3]-1)//scale+1)]
    from insert_t052 import overlap
    for inst in block.getInsts():
        box = bbox(inst.getBBox()); name = norm(inst.getName())
        instances[name] = [inst.getMaster().getName(), list(inst.getLocation()), str(inst.getOrient()), str(inst.getPlacementStatus())]
        if not inst.getMaster().isBlock():
            conflicts = set()
            bins = cells_for(box)
            for key in bins:
                for other, otherbox in occupied.get(key, []):
                    if overlap(box, otherbox):
                        conflicts.add(other)
            placement.append({'subject': name, 'expected': [], 'observed': sorted(conflicts)})
            for key in bins:
                occupied.setdefault(key, []).append((name, box))
        for term in inst.getITerms():
            pin = term.getMTerm().getName()
            if pin in ['VPWR', 'VPB', 'VGND', 'VNB', 'vccd1', 'vssd1']:
                expected = 'VPWR' if pin in ['VPWR', 'VPB', 'vccd1'] else 'VGND'
                pg.append({'subject': name+'/'+pin, 'expected': expected,
                           'observed': term.getNet().getName() if term.getNet() else None})
    for net in block.getNets():
        if net.isSpecial() or str(net.getSigType()) in ['POWER', 'GROUND']:
            continue
        terms = list(net.getITerms())
        count = sum(str(t.getIoType()) == 'OUTPUT' for t in terms)
        count += sum(str(t.getIoType()) == 'INPUT' for t in net.getBTerms())
        if len(terms)+len(list(net.getBTerms())) > 1:
            topology_checks.append({'subject': norm(net.getName()), 'expected': 1, 'observed': count})
    macro_pin_points = {
        norm(inst.getName() + '/' + t.getMTerm().getName()): point(t)
        for inst in block.getInsts()
        if inst.getMaster().isBlock()
        for t in inst.getITerms()
        if str(t.getSigType()) not in ['POWER', 'GROUND']
    }
    write(output/'worker.json', {'comparisons': {'placement_errors': placement, 'pg_errors': pg, 'topology_errors': topology_checks,
                                               **({'equivalence_errors': functions} if functions else {})},
          'instances': instances, 'terminal_nets': terminal_nets, 'macro_pin_points': macro_pin_points,
          'contracted_partition': partition_digest(partition),
          'source_hashes': {p: sha(p) for p in [request['state']['odb'], request['state']['sdc']] +
                            [str(hooks[0])] + [p for paths in request['config']['LIB'].values() for p in paths]},
          'complete': COMPLETE_MARKER})


def reload_partition_worker(request):
    output = output_path(request['output'])
    _, reload = load_design(request['state'], request['config'], output)
    write(output / 'worker.json', {
        'partition_digest': partition_digest(signal_partition(reload.getBlock())),
        'source_hashes': {},
        'complete': COMPLETE_MARKER,
    })


def view_sync_worker(request):
    output = output_path(request['output'])
    from openroad import Design, Tech
    cfg = request['config']
    t = Tech(); d = Design(t)
    nom_paths = [v for k, v in cfg['TECH_LEFS'].items() if k.startswith('nom')]
    require(len(nom_paths) == 1, 'No unique source nominal TLEF')
    nom_tlef = nom_paths[0]
    if isinstance(nom_tlef, list):
        require(len(nom_tlef) == 1, 'Ambiguous nominal TLEF')
        nom_tlef = nom_tlef[0]
    tcl(d, 'read_lef ' + quote(nom_tlef), output)
    for lef in cfg['CELL_LEFS']:
        tcl(d, 'read_lef ' + quote(lef), output)
    for macro in cfg['MACROS'].values():
        for lef in macro['lef']:
            tcl(d, 'read_lef ' + quote(lef), output)
    for lib in cfg['LIB']['*_tt_025C_1v80']:
        tcl(d, 'read_liberty ' + quote(lib), output)
    for macro in cfg['MACROS'].values():
        for lib in macro['lib']['*']:
            tcl(d, 'read_liberty ' + quote(lib), output)
    tcl(d, 'read_verilog ' + quote(request['verilog']), output)
    tcl(d, 'link_design ' + quote(cfg['DESIGN_NAME']), output)
    tcl(d, 'read_sdc ' + quote(request['sdc']), output)
    count = tcl(d, 'llength [get_cells -quiet ' + quote(request['cell']) + ']', output)
    write(output / 'worker.json', {
        'fmt': request['fmt'],
        'cell_count': count,
        'source_hashes': {},
        'complete': COMPLETE_MARKER,
    })


def odb_topology_worker(request):
    output = output_path(request['output'])
    from openroad import Design, Tech
    tech = Tech(); design = Design(tech)
    design.readDb(request['state']['odb'])
    topo = odb_signal_topology(design.getBlock())
    write(output / 'topology.json', topo)
    write(output / 'worker.json', {
        'all_digest': map_digest(topo['all_nets']),
        'routed_digest': map_digest(topo['routed_nets']),
        'unrouted_multipin_count': len(topo['unrouted_multipin_nets']),
        'source_hashes': {request['state']['odb']: sha(request['state']['odb'])},
        'complete': COMPLETE_MARKER,
    })


def runtime_worker(request):
    output = output_path(request['output'])
    try:
        if request['mode'] == 'probe':
            probe(request)
        elif request['mode'] == 'sta':
            sta_worker(request)
        elif request['mode'] == 'audit':
            audit_worker(request)
        elif request['mode'] == 'reload_partition':
            reload_partition_worker(request)
        elif request['mode'] == 'view_sync':
            view_sync_worker(request)
        elif request['mode'] == 'odb_topology':
            odb_topology_worker(request)
        else:
            raise ValueError('Unregistered runtime mode')
    except BaseException as e:
        write(output/'error.json', {'error': str(e), 'traceback': traceback.format_exc(), 'measurement_status': 'CHƯA KIỂM'})
        raise


def self_test():
    """Run offline fixture tests covering P1A-1, P1A-2, P1A-3 (a-d), and Bug #6."""
    import types
    tests = []

    def check(label, cond):
        if not cond:
            raise AssertionError('Self-test failed: ' + label)
        tests.append(label)

    class _Box:
        def __init__(self, x0, y0, x1, y1):
            self._b = (int(x0), int(y0), int(x1), int(y1))
        def xMin(self): return self._b[0]
        def yMin(self): return self._b[1]
        def xMax(self): return self._b[2]
        def yMax(self): return self._b[3]

    class _MTerm:
        def __init__(self, name, io_type='INPUT', sig_type='SIGNAL'):
            self._name, self._io, self._sig = name, io_type, sig_type
        def getName(self): return self._name
        def getIoType(self): return self._io
        def getSigType(self): return self._sig

    class _Master:
        def __init__(self, name, w=2000, h=2720, is_block=False, pins=None):
            self._name, self._w, self._h, self._blk = name, int(w), int(h), is_block
            self._pins = pins or [_MTerm('A', 'INPUT'), _MTerm('X', 'OUTPUT')] + [
                _MTerm(p, 'INOUT', 'POWER' if p.startswith('VP') else 'GROUND')
                for p in ('VPWR', 'VPB', 'VGND', 'VNB')
            ]
        def getName(self): return self._name
        def getWidth(self): return self._w
        def getHeight(self): return self._h
        def isBlock(self): return self._blk
        def getMTerms(self): return list(self._pins)

    class _ITerm:
        def __init__(self, inst, mterm, box=None):
            self._inst, self._mterm = inst, mterm
            self._net = None
            self._box = box
        def getInst(self): return self._inst
        def getMTerm(self): return self._mterm
        def getIoType(self): return self._mterm.getIoType()
        def getSigType(self): return self._mterm.getSigType()
        def getNet(self): return self._net
        def connect(self, net):
            if self._net is not None and self in self._net._iterms:
                self._net._iterms.remove(self)
            self._net = net
            if net is not None and self not in net._iterms:
                net._iterms.append(self)
        def disconnect(self):
            if self._net is not None and self in self._net._iterms:
                self._net._iterms.remove(self)
            self._net = None
        def getBBox(self):
            if self._box is not None:
                return _Box(*self._box)
            bx = self._inst.getBBox()
            cx = (bx.xMin() + bx.xMax()) // 2
            cy = (bx.yMin() + bx.yMax()) // 2
            return _Box(cx - 50, cy - 50, cx + 50, cy + 50)

    class _Inst:
        def __init__(self, block, master, name, x=0, y=0, orient='R0', status='PLACED', pin_boxes=None):
            self._block, self._master, self._name = block, master, name
            self._x, self._y, self._orient, self._status = int(x), int(y), orient, status
            self._dnt = False
            self._iterms = {m.getName(): _ITerm(self, m, (pin_boxes or {}).get(m.getName())) for m in master.getMTerms()}
        def getName(self): return self._name
        def getMaster(self): return self._master
        def getITerms(self): return list(self._iterms.values())
        def findITerm(self, pin): return self._iterms.get(pin)
        def getLocation(self): return [self._x, self._y]
        def setLocation(self, x, y): self._x, self._y = int(x), int(y)
        def getOrient(self): return self._orient
        def setOrient(self, o): self._orient = o
        def getPlacementStatus(self): return self._status
        def setPlacementStatus(self, s): self._status = s
        def isDoNotTouch(self): return self._dnt
        def setDoNotTouch(self, v): self._dnt = bool(v)
        def getBBox(self): return _Box(self._x, self._y, self._x + self._master.getWidth(), self._y + self._master.getHeight())

    class _Net:
        def __init__(self, name, sig_type='SIGNAL', special=False):
            self._name, self._sig, self._special = name, sig_type, special
            self._iterms, self._bterms = [], []
            self._dnt = False
        def getName(self): return self._name
        def getITerms(self): return list(self._iterms)
        def getBTerms(self): return list(self._bterms)
        def getSigType(self): return self._sig
        def setSigType(self, s): self._sig = s
        def isSpecial(self): return self._special
        def getWire(self): return None
        def isDoNotTouch(self): return self._dnt
        def setDoNotTouch(self, v): self._dnt = bool(v)

    class _Row:
        def __init__(self, name, x0, y0, count, pitch=460, height=2720, orient='R0'):
            self._name, self._x0, self._y0, self._count, self._pitch = name, int(x0), int(y0), int(count), int(pitch)
            self._height, self._orient = int(height), orient
            self._site = types.SimpleNamespace(getHeight=lambda: self._height)
        def getName(self): return self._name
        def getOrigin(self): return [self._x0, self._y0]
        def getSpacing(self): return self._pitch
        def getOrient(self): return self._orient
        def getSite(self): return self._site
        def getBBox(self): return _Box(self._x0, self._y0, self._x0 + self._count * self._pitch, self._y0 + self._height)

    class _Block:
        def __init__(self, rows):
            self._insts, self._nets, self._rows, self._blockages = [], [], list(rows), []
            for p in ('VPWR', 'VGND'):
                self._nets.append(_Net(p, 'POWER' if p == 'VPWR' else 'GROUND', special=True))
        def getDbUnitsPerMicron(self): return 1000
        def getInsts(self): return list(self._insts)
        def getNets(self): return list(self._nets)
        def getRows(self): return list(self._rows)
        def getBlockages(self): return list(self._blockages)
        def findInst(self, name): return next((i for i in self._insts if i.getName() == name), None)
        def findNet(self, name): return next((n for n in self._nets if n.getName() == name), None)

    class _DB:
        def __init__(self, masters):
            self._masters = dict(masters)
        def findMaster(self, name): return self._masters.get(name)

    def make_env(rows, masters_extra=()):
        masters = {
            'sky130_fd_sc_hd__buf_2': _Master('sky130_fd_sc_hd__buf_2', 2000, 2720),
            'sky130_fd_sc_hd__buf_4': _Master('sky130_fd_sc_hd__buf_4', 4000, 2720),
            'sky130_fd_sc_hd__clkbuf_8': _Master('sky130_fd_sc_hd__clkbuf_8', 6000, 2720),
            'sky130_fd_sc_hd__dfxtp_1': _Master('sky130_fd_sc_hd__dfxtp_1', 6000, 2720, pins=[_MTerm('CLK', 'INPUT'), _MTerm('D', 'INPUT'), _MTerm('Q', 'OUTPUT')]),
            'sky130_fd_sc_hd__dlygate4sd3_1': _Master('sky130_fd_sc_hd__dlygate4sd3_1', 3000, 2720),
            'sky130_sram_2kbyte_1rw1r_32x512_8': _Master('sky130_sram_2kbyte_1rw1r_32x512_8', 683100, 416540, is_block=True, pins=[_MTerm('dout1[0]', 'OUTPUT'), _MTerm('dout1[1]', 'OUTPUT'), _MTerm('dout0[0]', 'OUTPUT'), _MTerm('clk0', 'INPUT')]),
            'sky130_fd_sc_hd__conb_1': _Master('sky130_fd_sc_hd__conb_1', 1380, 2720, pins=[_MTerm('HI', 'OUTPUT')]),
            'sky130_fd_sc_hd__clkload_1': _Master('sky130_fd_sc_hd__clkload_1', 1380, 2720, pins=[_MTerm('Y', 'OUTPUT')]),
        }
        for m in masters_extra:
            masters[m.getName()] = m
        block = _Block(rows)
        db = _DB(masters)
        return db, block, masters

    def db_inst_create(block, master, name, x=0, y=0, orient='R0', status='PLACED'):
        inst = _Inst(block, master, name, x=x, y=y, orient=orient, status=status)
        block._insts.append(inst)
        return inst

    def db_net_create(block, name):
        net = _Net(name)
        block._nets.append(net)
        return net

    fake_odb = types.SimpleNamespace(
        dbInst=types.SimpleNamespace(create=db_inst_create),
        dbNet=types.SimpleNamespace(create=db_net_create),
    )

    # 1. P1A-1 fixture: measure_t052.annotation_context rejects broken logic/buffer/loaded-dout1/dout0
    require(annotation_context is not None, 'measure_t052.annotation_context missing')
    db1, blk1, m1 = make_env([])
    conb = db_inst_create(blk1, m1['sky130_fd_sc_hd__conb_1'], 'conb_0')
    conb.findITerm('HI').connect(db_net_create(blk1, 'const_net'))
    clkld = db_inst_create(blk1, m1['sky130_fd_sc_hd__clkload_1'], 'clkload0')
    sram = db_inst_create(blk1, m1['sky130_sram_2kbyte_1rw1r_32x512_8'], 'g_cpu_sram.u_cpu_ram.g_bank[0].u_macro')
    sram.findITerm('dout1[0]').connect(db_net_create(blk1, 'dout1_unused_0'))
    n_loaded = db_net_create(blk1, 'dout1_loaded')
    sram.findITerm('dout1[1]').connect(n_loaded)
    brk = db_inst_create(blk1, m1['sky130_fd_sc_hd__buf_2'], 'broken_buf')
    brk.findITerm('A').connect(n_loaded)
    brk.findITerm('X').connect(db_net_create(blk1, 'broken_deg1'))
    sram.findITerm('dout0[0]').connect(db_net_create(blk1, 'dout0_deg1'))
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        (out / 'annotation.rpt').write_text(
            'Found 6 unannotated drivers.\n'
            ' conb_0/HI\n'
            ' clkload0/Y\n'
            ' g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/dout1[0]\n'
            ' g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/dout1[1]\n'
            ' broken_buf/X\n'
            ' g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/dout0[0]\n'
            'Found 0 partially unannotated drivers.\n'
        )
        design1 = types.SimpleNamespace(getBlock=lambda: blk1)
        ex = annotation_context(design1, out)
        check('P1A-1 exempts only conb, open clkload, and degree-1 dout1_unused',
              ex == {
                  'conb_0/HI': 'constant-driver',
                  'clkload0/Y': 'unconnected-dummy-output',
                  'g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/dout1[0]': 'unconnected-dummy-output',
              })

    # Also verify real d36/d42 DEF annotation breakdown via measure_t052 when repo artifacts exist
    repo_root = Path(__file__).resolve().parents[3]
    for candidate_root in (repo_root, Path('/home/quanpham071204/soc-teleport')):
        d36_def = candidate_root / 'SoC/openlane/soc/runs/soc-25mhz-T042-d/36-openroad-repairdesignpostgrt/soc_top.def'
        d42_def = candidate_root / 'SoC/openlane/soc/runs/soc-25mhz-T042-d/42-soc-repairantennaspostdrt/soc_top.def'
        ann_d36 = candidate_root / 'agy-20261122-1551/artifacts/dry-probe-v4/scratch/source0/annotation.rpt'
        ann_d42 = candidate_root / 'agy-20261122-1551/artifacts/dry-probe-v4/scratch/source1/annotation.rpt'
        if d36_def.is_file() and d42_def.is_file() and ann_d36.is_file() and ann_d42.is_file():
            from measure_t052 import annotation_context_from_def, DOUT1_UNUSED_DRIVERS
            for tag, dp, ap in (('d36', d36_def, ann_d36), ('d42', d42_def, ann_d42)):
                atxt = ap.read_text()
                ctx = annotation_context_from_def(dp, atxt)['exempt']
                unann = {norm(x) for x in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', atxt)}
                check(f'P1A-1 real {tag} DEF 1059=160+387+512',
                      len(unann) == 1059 and len(unann - set(ctx)) == 0 and
                      sum(1 for r in ctx.values() if r == 'constant-driver') == 160 and
                      sum(1 for p in ctx if p in DOUT1_UNUSED_DRIVERS) == 512 and
                      sum(1 for p, r in ctx.items() if r == 'unconnected-dummy-output' and p not in DOUT1_UNUSED_DRIVERS) == 387)
            break

    # 2. P1A-2 fixture: TRANSPARENT matches dlygate* + map_by_functional_sinks + Liberty function
    check('P1A-2 TRANSPARENT matches buf/clkbuf/dlymetal/dlygate and rejects inv',
          all(TRANSPARENT.search('sky130_fd_sc_hd__' + c) for c in (
              'buf_2', 'clkbuf_8', 'dlymetal6s2s_1', 'dlygate4sd1_1', 'dlygate4sd2_1', 'dlygate4sd3_1')) and
          not any(TRANSPARENT.search('sky130_fd_sc_hd__' + c) for c in ('inv_2', 'clkinv_8', 'nand2_1')) and
          is_allowed_post_repair_buffer('hold1961', 'sky130_fd_sc_hd__dlygate4sd3_1') and
          not is_allowed_post_repair_buffer('other', 'sky130_fd_sc_hd__dlygate4sd3_1'))
    db2, blk2, m2 = make_env([])
    drv2 = db_inst_create(blk2, m2['sky130_fd_sc_hd__clkbuf_8'], 'clk_root_buf')
    dly2 = db_inst_create(blk2, m2['sky130_fd_sc_hd__dlygate4sd3_1'], 'hold1961')
    sink2a = db_inst_create(blk2, m2['sky130_fd_sc_hd__dfxtp_1'], 'ff_clk_a')
    sink2b = db_inst_create(blk2, m2['sky130_fd_sc_hd__dfxtp_1'], 'ff_clk_b')
    n_c0, n_c1 = db_net_create(blk2, 'clk_branch'), db_net_create(blk2, 'clk_leaf')
    drv2.findITerm('X').connect(n_c0)
    sink2a.findITerm('CLK').connect(n_c0)
    dly2.findITerm('A').connect(n_c0)
    dly2.findITerm('X').connect(n_c1)
    sink2b.findITerm('CLK').connect(n_c1)
    mapped = map_by_functional_sinks(blk2, {'nets': [{'net': 'clk_branch', 'group': 'clock',
                                                      'driver': {'pin': 'clk_root_buf/X'},
                                                      'functional_leaves': ['ff_clk_a/CLK', 'ff_clk_b/CLK']}]})
    check('P1A-2 map_by_functional_sinks walks through dlygate4sd3_1', mapped[0]['branch'] == 'clk_branch')
    with tempfile.TemporaryDirectory() as td:
        lp = Path(td) / 'test.lib'
        lp.write_text('cell(sky130_fd_sc_hd__buf_2){pin(X){function:"A";}}\n'
                      'cell(sky130_fd_sc_hd__dlygate4sd3_1){pin(X){function:"(A)";}}\n'
                      'cell(sky130_fd_sc_hd__inv_2){pin(Y){function:"(!A)";}}\n')
        check('P1A-2 liberty_function checks A vs !A',
              liberty_function(lp, 'sky130_fd_sc_hd__dlygate4sd3_1') == ['(A)'] and
              liberty_function(lp, 'sky130_fd_sc_hd__inv_2') != ['(A)'])

    # 3. P1A-3 (a, b, c, d) fixtures with mock odb
    with patch.dict(sys.modules, {'odb': fake_odb}):
        # (a) Macro-detour forked rdata[*]-like net: span ~462 um < 680 um, macro 683.1x416.54 um, wire_um 1296
        rows_a = [_Row(f'r_{y}', 0, y * 2720, 6000) for y in range(200, 480)]
        db_a, blk_a, ma = make_env(rows_a)
        mac_a = db_inst_create(blk_a, ma['sky130_sram_2kbyte_1rw1r_32x512_8'], 'u_mac', x=900000, y=677000, status='FIXED')
        drv_a = db_inst_create(blk_a, ma['sky130_fd_sc_hd__buf_2'], 'drv_a', x=1248000, y=649000)
        ld_near = db_inst_create(blk_a, ma['sky130_fd_sc_hd__dfxtp_1'], 'ld_near', x=1245000, y=646000)
        ld_far = db_inst_create(blk_a, ma['sky130_fd_sc_hd__buf_2'], 'ld_far', x=1244000, y=1105000)
        net_a = db_net_create(blk_a, 'rdata_test')
        drv_a.findITerm('X').connect(net_a)
        ld_near.findITerm('D').connect(net_a)
        ld_far.findITerm('A').connect(net_a)
        before_a = signal_partition(blk_a)
        recs_a = []
        split_tree(db_a, blk_a, net_a, 'sky130_fd_sc_hd__clkbuf_8', 0, recs_a, floor_wire_um=1296.0)
        macros_a = [bbox(mac_a.getBBox())]
        all_nets_ok = True
        for n in blk_a.getNets():
            if n.isSpecial(): continue
            ds = [t for t in n.getITerms() if t.getIoType() == 'OUTPUT']
            ls = [t for t in n.getITerms() if t.getIoType() != 'OUTPUT']
            if ds and ls:
                sp = site_center({'bbox': bbox(ds[0].getInst().getBBox())}) if ds[0].getInst().getName().startswith('T052_buf_') else point(ds[0])
                lps = [site_center({'bbox': bbox(t.getInst().getBBox())}) if t.getInst().getName().startswith('T052_buf_') else point(t) for t in ls]
                w_um, s_um = estimate_wire_um(sp, lps, macros_a, 1000)
                if w_um > 600.0 or s_um > 680.0:
                    all_nets_ok = False
        check('P1A-3(a) macro-detour forked net split cleanly & contracted equivalent',
              len(recs_a) >= 2 and all_nets_ok and
              contracted(blk_a, [r['instance'] for r in recs_a]) == before_a)

        # (b) Upstream source -> site split after push_outside_halos
        rows_b = [_Row(f'r_{y}', 0, y * 2720, 6000) for y in range(200, 560)]
        db_b, blk_b, mb = make_env(rows_b)
        db_inst_create(blk_b, mb['sky130_sram_2kbyte_1rw1r_32x512_8'], 'u_mac_b', x=900000, y=677000, status='FIXED')
        drv_b = db_inst_create(blk_b, mb['sky130_fd_sc_hd__buf_2'], 'drv_b', x=1200000, y=640000)
        ld_b = db_inst_create(blk_b, mb['sky130_fd_sc_hd__dfxtp_1'], 'ld_b', x=1200000, y=1450000)
        net_b = db_net_create(blk_b, 'upstream_test')
        drv_b.findITerm('X').connect(net_b)
        ld_b.findITerm('D').connect(net_b)
        before_b = signal_partition(blk_b)
        recs_b = []
        split_tree(db_b, blk_b, net_b, 'sky130_fd_sc_hd__clkbuf_8', 0, recs_b)
        check('P1A-3(b) upstream source->site split + live record refresh + equivalence',
              len(recs_b) >= 3 and
              contracted(blk_b, [r['instance'] for r in recs_b]) == before_b and
              all(len(r['loads']) >= 1 and blk_b.findInst(r['instance']).findITerm('A').getNet().getName() == r['input_net'] for r in recs_b))

        # (c) depth >= 3 multi-stage split + fail-closed when no legal site/progress exists
        rows_c = [_Row('r_0', 0, 0, 7000)]
        db_c, blk_c, mc = make_env(rows_c)
        drv_c = db_inst_create(blk_c, mc['sky130_fd_sc_hd__buf_2'], 'drv_c', x=0, y=0)
        ld_c = db_inst_create(blk_c, mc['sky130_fd_sc_hd__dfxtp_1'], 'ld_c', x=2200000, y=0)
        net_c = db_net_create(blk_c, 'deep_2200um')
        drv_c.findITerm('X').connect(net_c)
        ld_c.findITerm('D').connect(net_c)
        before_c = signal_partition(blk_c)
        recs_c = []
        split_tree(db_c, blk_c, net_c, 'sky130_fd_sc_hd__clkbuf_8', 0, recs_c)
        check('P1A-3(c1) depth>=3 multi-stage split (no depth>=2 stop)',
              len(recs_c) >= 3 and contracted(blk_c, [r['instance'] for r in recs_c]) == before_c)

        db_fc, blk_fc, mfc = make_env([])
        drv_fc = db_inst_create(blk_fc, mfc['sky130_fd_sc_hd__buf_2'], 'drv_fc', x=0, y=0)
        ld_fc = db_inst_create(blk_fc, mfc['sky130_fd_sc_hd__dfxtp_1'], 'ld_fc', x=900000, y=0)
        net_fc = db_net_create(blk_fc, 'blocked_fc')
        drv_fc.findITerm('X').connect(net_fc)
        ld_fc.findITerm('D').connect(net_fc)
        fc_raised = False
        try:
            split_tree(db_fc, blk_fc, net_fc, 'sky130_fd_sc_hd__clkbuf_8', 0, [])
        except ValueError:
            fc_raised = True
        check('P1A-3(c2) unsplitable net fails closed with ValueError', fc_raised)

        # (d) site_center distance vs (site['x'], site['y']) origin inside split_tree
        # Wide cell bbox [0, 0, 20000, 2720] -> origin (0,0), center (10000, 1360).
        # Source at (685000, 0), load at (-675000, 0): midpoint (5000, 0) snaps to x=0 because x<0 up to -80000 has no row.
        # Origin distance to load (-675000, 0) is 675.0 <= 680, whereas site_center distance is 686.36 > 680,
        # which triggers downstream split AND proves upstream source->site_center (676.36 > 600) also splits!
        wide_buf = _Master('wide_buf_8', 20000, 2720)
        rows_d = [_Row('r_d_far', -700000, 0, 1200), _Row('r_d_mid', 0, 0, 1600)]
        db_d, blk_d, md = make_env(rows_d, masters_extra=[wide_buf])
        drv_d = db_inst_create(blk_d, md['sky130_fd_sc_hd__buf_2'], 'drv_d', x=684000, y=0)
        ld_d = db_inst_create(blk_d, md['sky130_fd_sc_hd__dfxtp_1'], 'ld_d', x=-678000, y=0)
        net_d = db_net_create(blk_d, 'center_test')
        drv_d.findITerm('X').connect(net_d)
        ld_d.findITerm('D').connect(net_d)
        recs_d = []
        split_tree(db_d, blk_d, net_d, 'wide_buf_8', 0, recs_d)
        site_d = {'x': 0, 'y': 0, 'orient': 'R0', 'row': 'r_d_mid', 'bbox': [0, 0, 20000, 2720]}
        c_d = site_center(site_d)
        w_d, s_d = estimate_wire_um(c_d, [[-675000.0, 0.0]], [], 1000)
        origin_d = (abs(-675000.0 - site_d['x']) + abs(0.0 - site_d['y'])) / 1000.0
        check('P1A-3(d) site_center differs from (x,y) across 680um boundary & triggers split_tree',
              c_d == [10000.0, 1360.0] and origin_d <= 680.0 and s_d > 680.0 and w_d > 680.0 and len(recs_d) >= 3)

    # 4. Bug #6 topology equivalence fixture
    t_base = {'all_nets': {'n0': ['a/X', 'b/A']}, 'routed_nets': {'n0': ['a/X', 'b/A']}, 'unrouted_multipin_nets': []}
    exp_ok, obs_ok = compare_odb_and_spef_topology(t_base, t_base, {'n0': ['a/X', 'b/A']})
    exp_bad, obs_bad = compare_odb_and_spef_topology(t_base, t_base, {'n0': ['a/X']})
    check('Bug #6 topology comparator passes exact match and catches mismatch',
          exp_ok == obs_ok and exp_bad != obs_bad)

    # 5. Merge wiring: measure_t052.{sta_target_groups,annotation_context,sta_worker_source_hashes} + GRT segment_observations
    tg = sta_target_groups()
    check('Merge wiring: sta_target_groups supplies bank5_launch/capture, macro, resetn',
          set(tg) == {'bank5_launch', 'bank5_capture', 'macro', 'resetn'} and '{*u_macro/*}' in tg['macro'])
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        (tp / 'checks.rpt').write_text('check ok\n')
        (tp / 'leaves.tsv').write_text('pin\tedge\tclock\tlatency_ns\n')
        (tp / 'annotation-context.json').write_text('{"exempt":{}}\n')
        (tp / 'segments.json').write_text('{"segments":[]}\n')
        sh = sta_worker_source_hashes(tp, {'base': 'abc'})
        check('Merge wiring: sta_worker_source_hashes hashes reports + leaves + annotation-context + segments',
              sh['base'] == 'abc' and all(str(tp / x) in sh for x in ('checks.rpt', 'leaves.tsv', 'annotation-context.json', 'segments.json')))

    # Exercise segment_observations on GRT nom_ss_100C_1v60 (getWire()==None + fresh.guide) under /out/tmp_seg_test if writable, else skip cleanly
    db_s, blk_s, ms = make_env([])
    mac_s = db_inst_create(blk_s, ms['sky130_sram_2kbyte_1rw1r_32x512_8'], 'g_cpu_sram.u_cpu_ram.g_bank[0].u_macro')
    buf_s = db_inst_create(blk_s, ms['sky130_fd_sc_hd__buf_2'], 'T052_buf_0')
    sink_s = db_inst_create(blk_s, ms['sky130_fd_sc_hd__dfxtp_1'], '_u1_')
    n_in, n_out = db_net_create(blk_s, 'g_cpu_sram.u_cpu_ram.rdata[0]'), db_net_create(blk_s, 'T052_net_0')
    mac_s.findITerm('dout0[0]').connect(n_in)
    buf_s.findITerm('A').connect(n_in)
    buf_s.findITerm('X').connect(n_out)
    sink_s.findITerm('D').connect(n_out)
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        (tp / '40-soc-insertchannelwaypoints').mkdir()
        write(tp / '40-soc-insertchannelwaypoints/insertion.json', {
            'mapping': [{'anchor': 'g_cpu_sram.u_cpu_ram.rdata[0]', 'branch': 'g_cpu_sram.u_cpu_ram.rdata[0]'}],
            'buffers': [{'instance': 'T052_buf_0', 'input_net': 'g_cpu_sram.u_cpu_ram.rdata[0]', 'output_net': 'T052_net_0'}],
        })
        out_seg = tp / 'grt-sta/nom_ss_100C_1v60'
        out_seg.mkdir(parents=True)
        (out_seg / 'fresh.guide').write_text('g_cpu_sram.u_cpu_ram.rdata[0]\n(\n0 0 21000 3000 met2\n)\nT052_net_0\n(\n0 0 123000 3000 met2\n)\n')
        def fake_tcl(design_obj, cmd, out_dir):
            if 'wire_capacitance' in cmd:
                return '0.015 0.005'
            if 'report_check_types' in cmd:
                rpt = Path(cmd.split('>')[-1].strip().strip('{}'))
                rpt.write_text('max slew\n\nmax capacitance\n\nT052_buf_0/X 0.200000 0.020000 0.180000 (MET)\n')
                return ''
            if 'slew_corner' in cmd:
                return '0.35 0.36'
            return ''
        orig_path = Path
        with patch.object(sys.modules[__name__], 'tcl', fake_tcl), \
             patch.object(sys.modules[__name__], 'Path', lambda p: tp if p == '/out' else orig_path(p)):
            segment_observations(types.SimpleNamespace(getBlock=lambda: blk_s),
                                 {'phase': 'QS', 'corner': 'nom_ss_100C_1v60', 'phase_plan': {'roots': ['g_cpu_sram.u_cpu_ram.rdata[0]']}},
                                 out_seg)
        seg_doc = read(out_seg / 'segments.json')
        check('Merge wiring: GRT segment_observations computes fresh.guide wire_um & nom_ss metrics',
              len(seg_doc['segments']) == 2 and
              seg_doc['segments'][0]['wire_um'] == 18.0 and seg_doc['segments'][0]['macro_stub'] is True and
              seg_doc['segments'][1]['wire_um'] == 120.0 and seg_doc['segments'][1]['macro_stub'] is False)
        wl_tmp = tp / 'whitelist.json'
        write(wl_tmp, {'logic': [{'pin': 'T052_buf_0/X'}], 'delay_preserved': [], 'policy': 'test'})
        g40_seg_dir = tp / 'g40-sta/nom_ss_100C_1v60'
        g40_seg_dir.mkdir(parents=True)
        (g40_seg_dir / 'fresh.guide').write_text((out_seg / 'fresh.guide').read_text())
        with patch.object(sys.modules[__name__], 'tcl', fake_tcl), \
             patch.object(sys.modules[__name__], 'report_path', lambda _fn: wl_tmp), \
             patch.object(sys.modules[__name__], 'Path', lambda p: tp if p == '/out' else orig_path(p)):
            segment_observations(types.SimpleNamespace(getBlock=lambda: blk_s),
                                 {'phase': 'G40', 'corner': 'nom_ss_100C_1v60', 'phase_plan': {}},
                                 g40_seg_dir)
        g40_seg_doc = read(g40_seg_dir / 'segments.json')
        check('Merge wiring: G40 GRT segment_observations emits branch, buffer out, and upstream nets without temp rpt',
              set(g40_seg_doc['required_nets']) == {'g_cpu_sram.u_cpu_ram.rdata[0]', 'T052_net_0'} and
              not (g40_seg_dir / 'segment-check.rpt').exists())

    # 6. flow_t052 offline branch coverage: /out/runtime mkdir, exit code propagation, G40 -r2 seal, finalize_observations
    import flow_t052
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        work_mock = tp / 'work'
        pdk_mock = tp / 'pdk'
        out_mock = tp / 'out'
        pdk_mock.mkdir()
        write(work_mock / 'openlane/soc/runs/soc-25mhz-T042-d/resolved.json', {'EXISTING': 1})
        write(work_mock / 'openlane/soc/runs/soc-25mhz-T042-d/29-openroad-detailedplacement/state_out.json', {
            'odb': '/work/openlane/soc/runs/soc-25mhz-T042-d/29-openroad-detailedplacement/soc_top.odb',
            'def': '/work/openlane/soc/runs/soc-25mhz-T042-d/29-openroad-detailedplacement/soc_top.def',
            'nl': '/work/openlane/soc/runs/soc-25mhz-T042-d/29-openroad-detailedplacement/soc_top.nl.v',
            'pnl': '/work/openlane/soc/runs/soc-25mhz-T042-d/29-openroad-detailedplacement/soc_top.pnl.v',
            'sdc': '/work/openlane/soc/runs/soc-25mhz-T042-d/29-openroad-detailedplacement/soc_top.sdc',
            'metrics': {'stale': 1},
        })
        for fn in ('soc_top.odb', 'soc_top.def', 'soc_top.nl.v', 'soc_top.pnl.v', 'soc_top.sdc'):
            (work_mock / 'openlane/soc/runs/soc-25mhz-T042-d/29-openroad-detailedplacement' / fn).write_text(fn + '\n')

        plan_file = tp / 'plan.json'
        write(plan_file, {
            'phases': {
                'C600': {
                    'initial_state': 'SoC/openlane/soc/runs/soc-25mhz-T042-d/29-openroad-detailedplacement/state_out.json',
                    'step_ids': ['OpenROAD.CTS', 'SoC.InsertChannelWaypoints', 'OpenROAD.RepairAntennas',
                                 'OpenROAD.ResizerTimingPostGRT', 'SoC.STAMidPNR3Corner'],
                    'config_overrides': {'CTS_CLK_MAX_WIRE_LENGTH': 600},
                    'insertion': False,
                },
                'G40': {
                    'initial_state': 'C600:checkpoint36',
                    'step_ids': ['SoC.InsertChannelWaypoints', 'OpenROAD.RepairAntennas',
                                 'OpenROAD.ResizerTimingPostGRT', 'SoC.STAMidPNR3Corner'],
                    'config_overrides': {'CTS_CLK_MAX_WIRE_LENGTH': 600},
                    'insertion': True,
                },
            }
        })

        orig_path = Path
        def map_container_path(p):
            sp = str(p)
            if sp == '/work' or sp.startswith('/work/'):
                return work_mock / sp[6:] if sp != '/work' else work_mock
            if sp == '/pdk' or sp.startswith('/pdk/'):
                return pdk_mock / sp[5:] if sp != '/pdk' else pdk_mock
            if sp == '/out' or sp.startswith('/out/'):
                return out_mock / sp[5:] if sp != '/out' else out_mock
            return orig_path(p)

        fake_cli_calls = []
        fake_cli_rc = {'val': 0}
        fake_cli = types.SimpleNamespace(main=lambda args=None, standalone_mode=True: (fake_cli_calls.append(args), fake_cli_rc['val'])[1])
        fake_ol = types.ModuleType('openlane')
        fake_ol.__main__ = types.ModuleType('openlane.__main__')
        fake_ol.__main__.cli = fake_cli

        out_c600 = out_mock
        out_c600.mkdir(parents=True, exist_ok=True)
        with patch.object(flow_t052, 'Path', map_container_path), \
             patch.object(flow_t052, 'registered_flow', lambda: None), \
             patch.dict(flow_t052.ACTIVE, {}, clear=True), \
             patch.dict(sys.modules, {'openlane': fake_ol, 'openlane.__main__': fake_ol.__main__}), \
             patch.object(sys, 'argv', ['flow_t052.py', '--phase', 'C600', '--series', 'r2',
                                        '--plan', str(plan_file), '--output', '/out']):
            flow_t052.main()
        check('flow_t052 C600 creates /out/runtime, overrides DESIGN_DIR, & merges CTS600 override',
              (out_c600 / 'runtime').is_dir() and len(fake_cli_calls) == 1 and
              read(out_c600 / 'runtime-config.json')['CTS_CLK_MAX_WIRE_LENGTH'] == 600 and
              read(out_c600 / 'runtime-config.json')['DESIGN_DIR'] == str(out_c600 / 'runtime') and
              read(out_c600 / 'initial-state.json')['metrics'] == {})

        fake_cli_rc['val'] = 2
        rc_exited = None
        try:
            with patch.object(flow_t052, 'Path', map_container_path), \
                 patch.object(flow_t052, 'registered_flow', lambda: None), \
                 patch.dict(flow_t052.ACTIVE, {}, clear=True), \
                 patch.dict(sys.modules, {'openlane': fake_ol, 'openlane.__main__': fake_ol.__main__}), \
                 patch.object(sys, 'argv', ['flow_t052.py', '--phase', 'C600', '--series', 'r2',
                                            '--plan', str(plan_file), '--output', '/out/scratch/c600-startup', '--startup-probe']):
                flow_t052.main()
        except SystemExit as exc:
            rc_exited = exc.code
        check('flow_t052 --startup-probe creates probe runtime & propagates non-zero cli.main return code',
              rc_exited == 2 and (out_mock / 'scratch/c600-startup/runtime').is_dir())

        # G40 -r2 initial_state validates C600-r2 runner-seal.json and rejects tampered seal or CANNOT-VERIFY r1
        c600_step_dir = work_mock / 'openlane/soc/runs/soc-T052-C600-r2/36-openroad-repairdesignpostgrt'
        ckpt_views = {}
        for fn, ext in [('odb', 'soc_top.odb'), ('def', 'soc_top.def'), ('nl', 'soc_top.nl.v'), ('pnl', 'soc_top.pnl.v'), ('sdc', 'soc_top.sdc')]:
            vp = c600_step_dir / ext
            vp.parent.mkdir(parents=True, exist_ok=True)
            vp.write_text(ext + '\n')
            ckpt_views[fn] = '/out/36-openroad-repairdesignpostgrt/' + ext
        write(c600_step_dir / 'config.json', {'meta': {'step': 'OpenROAD.RepairDesignPostGRT'}})
        ckpt_state_path = c600_step_dir / 'state_out.json'
        write(ckpt_state_path, {**ckpt_views, 'metrics': {'old': 1}})
        rep_r2 = work_mock / 'reports/m6-l2/soc-T052/C600-r2'
        write(rep_r2 / 'verdict.json', {'status': 'PASS', 'unknown': 0})
        sink_map_p = rep_r2 / 'sink-map.json'
        write(sink_map_p, {'unknown': 0, 'roots': []})
        write(rep_r2 / 'measure.json', {
            'checkpoint36': 'SoC/openlane/soc/runs/soc-T052-C600-r2/36-openroad-repairdesignpostgrt/state_out.json',
            'sink_map': 'SoC/reports/m6-l2/soc-T052/C600-r2/sink-map.json',
        })
        seal_r2 = {
            'SoC/openlane/soc/runs/soc-T052-C600-r2/36-openroad-repairdesignpostgrt/state_out.json': sha(ckpt_state_path),
            'SoC/reports/m6-l2/soc-T052/C600-r2/sink-map.json': sha(sink_map_p),
        }
        write(rep_r2 / 'runner-seal.json', seal_r2)
        write(work_mock / 'reports/m6-l2/soc-T052/C600/verdict.json', {'status': 'CANNOT-VERIFY', 'unknown': 23})
        write(work_mock / 'reports/m6-l2/soc-T052/C600/measure.json', {})
        write(work_mock / 'reports/m6-l2/soc-T052/C600/runner-seal.json', {})

        with patch.object(flow_t052, 'Path', map_container_path), \
             patch.object(flow_t052, 'report_dir', lambda: work_mock / 'reports/m6-l2/soc-T052'):
            g40_path, g40_st = flow_t052.initial_state('G40', read(plan_file)['phases']['G40'], series='r2')
            tamper_rejected = False
            write(rep_r2 / 'runner-seal.json', {**seal_r2, 'SoC/reports/m6-l2/soc-T052/C600-r2/sink-map.json': '0' * 64})
            try:
                flow_t052.initial_state('G40', read(plan_file)['phases']['G40'], series='r2')
            except ValueError:
                tamper_rejected = True
            r1_rejected = False
            try:
                flow_t052.initial_state('G40', read(plan_file)['phases']['G40'], series='r1')
            except ValueError:
                r1_rejected = True
        check('flow_t052 G40 -r2 initial_state resolves soc-T052-C600-r2 & rejects tampered seal / r1',
              g40_st['odb'].endswith('/soc-T052-C600-r2/36-openroad-repairdesignpostgrt/soc_top.odb') and
              g40_st['metrics'] == {} and tamper_rejected and r1_rejected)

        # B2 & B3 end-to-end seal + G40 immutability checks via measure_t052.seal_phase
        import measure_t052
        seal_root = tp / 'seal_root'
        seal_soc = seal_root / 'SoC'
        seal_c_dir = seal_soc / 'openlane/soc/runs/soc-T052-C600-r2/36-openroad-repairdesignpostgrt'
        seal_c_views = {}
        for fn, ext in [('odb', 'soc_top.odb'), ('def', 'soc_top.def'), ('nl', 'soc_top.nl.v'), ('pnl', 'soc_top.pnl.v'), ('sdc', 'soc_top.sdc')]:
            vp = seal_c_dir / ext
            vp.parent.mkdir(parents=True, exist_ok=True)
            vp.write_text(ext + '\n')
            seal_c_views[fn] = '/out/36-openroad-repairdesignpostgrt/' + ext
        write(seal_c_dir / 'config.json', {'meta': {'step': 'OpenROAD.RepairDesignPostGRT'}})
        seal_ckpt = seal_c_dir / 'state_out.json'
        write(seal_ckpt, {**seal_c_views, 'metrics': {}})
        obs_rel = 'SoC/openlane/soc/runs/soc-T052-C600-r2/observations.json'
        write(seal_root / obs_rel, {'phase': 'C600', 'complete': COMPLETE_MARKER})
        seal_rep = seal_root / 'SoC/reports/m6-l2/soc-T052/C600-r2'
        write(seal_rep / 'started.json', {'parent_hashes': {}})
        write(seal_rep / 'finished.json', {'exit': 0})
        write(seal_rep / 'verdict.json', {'status': 'PASS', 'unknown': 0})
        seal_sink = seal_rep / 'sink-map.json'
        write(seal_sink, {'unknown': 0, 'roots': []})
        write(seal_rep / 'measure.json', {
            'checkpoint36': 'SoC/openlane/soc/runs/soc-T052-C600-r2/36-openroad-repairdesignpostgrt/state_out.json',
            'sink_map': 'SoC/reports/m6-l2/soc-T052/C600-r2/sink-map.json',
            'sources': {obs_rel: sha(seal_root / obs_rel)},
        })
        sealed = measure_t052.seal_phase(seal_root, 'C600', series='r2')
        def map_seal_path(p):
            sp = str(p)
            if sp == '/work' or sp.startswith('/work/'):
                return seal_soc / sp[6:] if sp != '/work' else seal_soc
            return orig_path(p)
        with patch.object(flow_t052, 'Path', map_seal_path), \
             patch.object(flow_t052, 'report_dir', lambda: seal_soc / 'reports/m6-l2/soc-T052'):
            _gp, gst_ok = flow_t052.initial_state('G40', read(plan_file)['phases']['G40'], series='r2')
            write(seal_sink, {'unknown': 0, 'roots': ['tampered']})
            reseal_err = False
            try:
                measure_t052.seal_phase(seal_root, 'C600', series='r2')
            except ValueError:
                reseal_err = True
            collect_err = False
            try:
                measure_t052.collect(seal_root, 'C600', series='r2')
            except ValueError:
                collect_err = True
            g40_still_rejects = False
            try:
                flow_t052.initial_state('G40', read(plan_file)['phases']['G40'], series='r2')
            except ValueError:
                g40_still_rejects = True
        r1_other_wt = tp / 'other_wt'
        write(r1_other_wt / 'SoC/reports/m6-l2/soc-T052/B0/verdict.json', {'status': 'PASS'})
        write(r1_other_wt / 'SoC/reports/m6-l2/soc-T052/BASE/verdict.json', {'status': 'PASS', 'unknown': 0})
        r1_seal_err = False
        try:
            measure_t052.seal_phase(r1_other_wt, 'BASE', series='r1')
        except ValueError:
            r1_seal_err = True
        r1_collect_err = False
        try:
            measure_t052.collect(r1_other_wt, 'BASE', series='r1')
        except ValueError:
            r1_collect_err = True
        check('B2/B3 seal_phase & G40 reject re-seal, collect-after-seal, tampered sink-map, & other_wt r1',
              obs_rel in sealed and gst_ok['metrics'] == {} and
              reseal_err and collect_err and g40_still_rejects and r1_seal_err and r1_collect_err)

        # finalize_observations on C600 (buffers=[], 2 audits)
        fin_out = out_mock / 'fin_c600'
        init_src = work_mock / 'openlane/soc/runs/soc-25mhz-T042-d/29-openroad-detailedplacement/soc_top.odb'
        write(fin_out / 'initial-state.json', {'odb': str(init_src), 'metrics': {}})
        c600_ids = read(plan_file)['phases']['C600']['step_ids']
        write(fin_out / 'flow-ids.json', {'requested': c600_ids})
        write(fin_out / '40-soc-insertchannelwaypoints/insertion.json', {
            'buffers': [], 'before_partition': {'sha256': 'x'}, 'after_contracted_partition': {'sha256': 'x'},
        })
        for aud in ('openroad-repairantennas', 'openroad-resizertimingpostgrt'):
            write(fin_out / 'audits' / aud / 'worker.json', {
                'complete': COMPLETE_MARKER, 'comparisons': {'pg_errors': []}, 'instances': {},
                'terminal_nets': {}, 'contracted_partition': {'sha256': 'x'}, 'source_hashes': {},
            })
        with patch.object(flow_t052, 'Path', map_container_path), \
             patch.dict(flow_t052.ACTIVE, {'phase': 'C600', 'series': 'r2', 'plan': read(plan_file)['phases']['C600'],
                                           'out_root': str(fin_out)}, clear=True):
            flow_t052.finalize_observations('C600')
        fin_obs = read(fin_out / 'observations.json')
        check('flow_t052 finalize_observations validates C600 empty buffers & 2 audits',
              fin_obs['complete'] == COMPLETE_MARKER and
              fin_obs['comparisons']['waypoint_audit_errors'] == [{'subject': 'insertion disabled', 'expected': False, 'observed': False}])

        # 7. Fix3-1: Renamed & reassigned driver buffer DB + clock renamed buffer + order-independence + DEF & observations audit
        db_f3, blk_f3, m_f3 = make_env([])
        drv_a = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'drv_a')
        buf_a = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__buf_2'], 'wire_new_a')
        buf_a1 = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__buf_2'], 'wire_new_a1')
        ff_a1 = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'ff_a1')
        ff_a2 = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'ff_a2')
        na0, na1, na2 = db_net_create(blk_f3, 'n_root_a'), db_net_create(blk_f3, 'n_branch_a'), db_net_create(blk_f3, 'n_leaf_a2')
        drv_a.findITerm('Q').connect(na0)
        buf_a.findITerm('A').connect(na0)
        buf_a.findITerm('X').connect(na1)
        ff_a1.findITerm('D').connect(na1)
        buf_a1.findITerm('A').connect(na1)
        buf_a1.findITerm('X').connect(na2)
        ff_a2.findITerm('D').connect(na2)

        drv_b = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'drv_b')
        buf_b = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__buf_4'], 'wire_new_b')
        ff_b1 = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'ff_b1')
        ff_b2 = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'ff_b2')
        nb0, nb1 = db_net_create(blk_f3, 'n_root_b'), db_net_create(blk_f3, 'n_leaf_b')
        drv_b.findITerm('Q').connect(nb0)
        buf_b.findITerm('A').connect(nb0)
        buf_b.findITerm('X').connect(nb1)
        ff_b1.findITerm('D').connect(nb1)
        ff_b2.findITerm('D').connect(nb1)

        # Collision cell using old manifest driver name wire5037/X on an unrelated cone
        drv_u = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'drv_u')
        buf_u = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__buf_2'], 'wire5037')
        ff_u = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'ff_u')
        nu0, nu1 = db_net_create(blk_f3, 'n_u0'), db_net_create(blk_f3, 'n_u1')
        drv_u.findITerm('Q').connect(nu0)
        buf_u.findITerm('A').connect(nu0)
        buf_u.findITerm('X').connect(nu1)
        ff_u.findITerm('D').connect(nu1)

        # Renamed clock buffer + clkload dummy cap cell
        clk_src = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'clk_src')
        clk_buf = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__clkbuf_8'], 'max_length10')
        clk_ld = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__clkbuf_8'], 'clkload0')
        ff_c1 = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'ff_c1')
        ff_c2 = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'ff_c2')
        nc0, nc1 = db_net_create(blk_f3, 'n_clk_0'), db_net_create(blk_f3, 'n_clk_1')
        clk_src.findITerm('Q').connect(nc0)
        clk_buf.findITerm('A').connect(nc0)
        clk_buf.findITerm('X').connect(nc1)
        clk_ld.findITerm('A').connect(nc1)
        ff_c1.findITerm('CLK').connect(nc1)
        ff_c2.findITerm('CLK').connect(nc1)

        manifest_f3 = {'nets': [
            {'net': 'net_d42_a', 'group': 'data_long', 'driver': {'pin': 'wire5100/X'}, 'functional_leaves': ['ff_a1/D', 'ff_a2/D']},
            {'net': 'net_d42_b', 'group': 'data_long', 'driver': {'pin': 'wire5037/X'}, 'functional_leaves': ['ff_b1/D', 'ff_b2/D']},
            {'net': 'net6044', 'group': 'clock', 'driver': {'pin': 'max_length6/X'}, 'functional_leaves': ['ff_c1/CLK', 'ff_c2/CLK']},
        ]}
        map_fwd = map_by_functional_sinks(blk_f3, manifest_f3)
        manifest_rev = {'nets': [dict(r, functional_leaves=list(reversed(r['functional_leaves']))) for r in reversed(manifest_f3['nets'])]}
        blk_f3._insts.reverse()
        map_rev = map_by_functional_sinks(blk_f3, manifest_rev)
        by_anc = {r['anchor']: r for r in map_fwd}

        f3_def = tp / 'fix3.def'
        f3_comps = [
            ('drv_a', 'sky130_fd_sc_hd__dfxtp_1'), ('wire_new_a', 'sky130_fd_sc_hd__buf_2'),
            ('wire_new_a1', 'sky130_fd_sc_hd__buf_2'),
            ('ff_a1', 'sky130_fd_sc_hd__dfxtp_1'), ('ff_a2', 'sky130_fd_sc_hd__dfxtp_1'),
            ('drv_b', 'sky130_fd_sc_hd__dfxtp_1'), ('wire_new_b', 'sky130_fd_sc_hd__buf_4'),
            ('ff_b1', 'sky130_fd_sc_hd__dfxtp_1'), ('ff_b2', 'sky130_fd_sc_hd__dfxtp_1'),
            ('drv_u', 'sky130_fd_sc_hd__dfxtp_1'), ('wire5037', 'sky130_fd_sc_hd__buf_2'),
            ('ff_u', 'sky130_fd_sc_hd__dfxtp_1'),
            ('clk_src', 'sky130_fd_sc_hd__dfxtp_1'), ('max_length10', 'sky130_fd_sc_hd__clkbuf_8'),
            ('clkload0', 'sky130_fd_sc_hd__clkbuf_8'),
            ('ff_c1', 'sky130_fd_sc_hd__dfxtp_1'), ('ff_c2', 'sky130_fd_sc_hd__dfxtp_1'),
        ]
        f3_nets_def = [
            ('n_root_a', [('drv_a', 'Q'), ('wire_new_a', 'A')]),
            ('n_branch_a', [('wire_new_a', 'X'), ('ff_a1', 'D'), ('wire_new_a1', 'A')]),
            ('n_leaf_a2', [('wire_new_a1', 'X'), ('ff_a2', 'D')]),
            ('n_root_b', [('drv_b', 'Q'), ('wire_new_b', 'A')]),
            ('n_leaf_b', [('wire_new_b', 'X'), ('ff_b1', 'D'), ('ff_b2', 'D')]),
            ('n_u0', [('drv_u', 'Q'), ('wire5037', 'A')]),
            ('n_u1', [('wire5037', 'X'), ('ff_u', 'D')]),
            ('n_clk_0', [('clk_src', 'Q'), ('max_length10', 'A')]),
            ('n_clk_1', [('max_length10', 'X'), ('clkload0', 'A'), ('ff_c1', 'CLK'), ('ff_c2', 'CLK')]),
        ]
        def _write_test_def(path, comps, nets_list):
            lines = ['VERSION 5.8 ;', 'DESIGN soc_top ;', f'COMPONENTS {len(comps)} ;']
            lines += [f'- {i} {m} + PLACED ( 0 0 ) N ;' for i, m in comps]
            lines += ['END COMPONENTS', f'NETS {len(nets_list)} ;']
            for nn, pairs in nets_list:
                lines.append('- ' + nn + ' ' + ' '.join(f'( {i} {p} )' for i, p in pairs) + ' ;')
            lines += ['END NETS', 'END DESIGN']
            path.write_text('\n'.join(lines) + '\n')
        _write_test_def(f3_def, f3_comps, f3_nets_def)
        def_map_f3 = map_def_sinks(f3_def, manifest_f3)
        fin_out_f3 = out_mock / 'fin_f3'
        write(fin_out_f3 / 'initial-state.json', {'odb': str(init_src), 'metrics': {}})
        write(fin_out_f3 / 'flow-ids.json', {'requested': c600_ids})
        write(fin_out_f3 / '40-soc-insertchannelwaypoints/insertion.json', {
            'mapping': map_fwd, 'buffers': [], 'before_partition': {'sha256': 'x'}, 'after_contracted_partition': {'sha256': 'x'},
        })
        for aud in ('openroad-repairantennas', 'openroad-resizertimingpostgrt'):
            write(fin_out_f3 / 'audits' / aud / 'worker.json', {
                'complete': COMPLETE_MARKER, 'comparisons': {'pg_errors': []}, 'instances': {},
                'terminal_nets': {}, 'contracted_partition': {'sha256': 'x'}, 'source_hashes': {},
            })
        with patch.object(flow_t052, 'Path', map_container_path), \
             patch.dict(flow_t052.ACTIVE, {'phase': 'C600', 'series': 'r3', 'plan': read(plan_file)['phases']['C600'],
                                           'out_root': str(fin_out_f3)}, clear=True):
            flow_t052.finalize_observations('C600')
        obs_f3 = read(fin_out_f3 / 'observations.json')
        check('Fix3-1 renamed/reassigned driver DB + clock + order-independence + DEF + observations audit',
              map_fwd == map_rev and def_map_f3['roots'] == map_fwd and def_map_f3['inferred_count'] == 3 and
              by_anc['net_d42_a']['branch'] == 'n_branch_a' and by_anc['net_d42_a']['branch_driver'] == 'wire_new_a/X' and
              by_anc['net_d42_a']['resolution'] == 'inferred_lca:driver_pin_missing' and
              by_anc['net_d42_b']['branch'] == 'n_leaf_b' and by_anc['net_d42_b']['branch_driver'] == 'wire_new_b/X' and
              by_anc['net_d42_b']['resolution'] == 'inferred_lca:driver_reassigned' and
              by_anc['net6044']['branch'] == 'n_clk_1' and by_anc['net6044']['branch_driver'] == 'max_length10/X' and
              by_anc['net6044']['resolution'] == 'clock_lca:driver_pin_missing' and
              obs_f3['branch_mapping']['inferred_count'] == 3 and len(obs_f3['branch_mapping']['inferred_roots']) == 3)

        # 8. Fix3-2: Ambiguous / non-unique branch fails closed (extra leaf, duplicate branch, no common ancestor)
        def _raises_ve(fn):
            try:
                fn()
                return False
            except ValueError:
                return True
        ff_extra = db_inst_create(blk_f3, m_f3['sky130_fd_sc_hd__dfxtp_1'], 'ff_extra')
        ff_extra.findITerm('D').connect(na1)
        f3_def_extra = tp / 'fix3_extra.def'
        _write_test_def(f3_def_extra, f3_comps + [('ff_extra', 'sky130_fd_sc_hd__dfxtp_1')],
                        [(n, ps + ([('ff_extra', 'D')] if n == 'n_branch_a' else [])) for n, ps in f3_nets_def])
        extra_fail = (_raises_ve(lambda: map_by_functional_sinks(blk_f3, manifest_f3)) and
                      _raises_ve(lambda: map_def_sinks(f3_def_extra, manifest_f3)))
        ff_extra.findITerm('D').disconnect()

        dup_manifest = {'nets': [
            manifest_f3['nets'][0],
            {'net': 'net_d42_dup', 'group': 'data_long', 'driver': {'pin': 'wire_new_a/X'}, 'functional_leaves': ['ff_a1/D', 'ff_a2/D']},
        ]}
        # Add ff_a3 on n_root_a and point dup_manifest[1] to n_root_a leaves if needed: actually n_root_a == LCA for both if both miss driver!
        dup_manifest = {'nets': [
            manifest_f3['nets'][0],
            {'net': 'net_d42_dup', 'group': 'data_long', 'driver': {'pin': 'wire9999/X'}, 'functional_leaves': ['ff_a1/D', 'ff_a2/D']},
        ]}
        dup_fail = (_raises_ve(lambda: map_by_functional_sinks(blk_f3, dup_manifest)) and
                    _raises_ve(lambda: map_def_sinks(f3_def, dup_manifest)))

        split_manifest = {'nets': [
            {'net': 'split_net', 'group': 'data_long', 'driver': {'pin': 'missing/X'}, 'functional_leaves': ['ff_a1/D', 'ff_b1/D']},
        ]}
        split_fail = (_raises_ve(lambda: map_by_functional_sinks(blk_f3, split_manifest)) and
                      _raises_ve(lambda: map_def_sinks(f3_def, split_manifest)))
        check('Fix3-2 ambiguous extra leaf, duplicate live branch, and split cone fail closed in ODB & DEF',
              extra_fail and dup_fail and split_fail)

        # 9. Fix3-3: Intact root DB keeps direct_driver/clock_lca (inferred=False) and identical DEF/ODB output
        db_int, blk_int, m_int = make_env([])
        idrv_l = db_inst_create(blk_int, m_int['sky130_fd_sc_hd__buf_2'], 'wire100')
        ilf_l = db_inst_create(blk_int, m_int['sky130_fd_sc_hd__dfxtp_1'], 'lf_l')
        in_l = db_net_create(blk_int, 'intact_long')
        idrv_l.findITerm('X').connect(in_l)
        ilf_l.findITerm('D').connect(in_l)
        idrv_s = db_inst_create(blk_int, m_int['sky130_fd_sc_hd__dfxtp_1'], '_19994_')
        ilf_s = db_inst_create(blk_int, m_int['sky130_fd_sc_hd__dfxtp_1'], 'lf_s')
        in_s = db_net_create(blk_int, 'intact_short')
        idrv_s.findITerm('Q').connect(in_s)
        ilf_s.findITerm('D').connect(in_s)
        idrv_m = db_inst_create(blk_int, m_int['sky130_sram_2kbyte_1rw1r_32x512_8'], 'u_mac_i')
        ilf_m = db_inst_create(blk_int, m_int['sky130_fd_sc_hd__dfxtp_1'], 'lf_m')
        in_m = db_net_create(blk_int, 'intact_macro')
        idrv_m.findITerm('dout0[0]').connect(in_m)
        ilf_m.findITerm('D').connect(in_m)
        idrv_c = db_inst_create(blk_int, m_int['sky130_fd_sc_hd__clkbuf_8'], 'clkbuf_0')
        ilf_c = db_inst_create(blk_int, m_int['sky130_fd_sc_hd__dfxtp_1'], 'lf_c')
        in_c = db_net_create(blk_int, 'intact_clk')
        idrv_c.findITerm('X').connect(in_c)
        ilf_c.findITerm('CLK').connect(in_c)
        manifest_int = {'nets': [
            {'net': 'intact_clk', 'group': 'clock', 'driver': {'pin': 'clkbuf_0/X'}, 'functional_leaves': ['lf_c/CLK']},
            {'net': 'intact_long', 'group': 'data_long', 'driver': {'pin': 'wire100/X'}, 'functional_leaves': ['lf_l/D']},
            {'net': 'intact_macro', 'group': 'macro_output', 'driver': {'pin': 'u_mac_i/dout0[0]'}, 'functional_leaves': ['lf_m/D']},
            {'net': 'intact_short', 'group': 'data_short', 'driver': {'pin': '_19994_/Q'}, 'functional_leaves': ['lf_s/D']},
        ]}
        int_odb = map_by_functional_sinks(blk_int, manifest_int)
        int_def_p = tp / 'intact.def'
        _write_test_def(int_def_p, [
            ('wire100', 'sky130_fd_sc_hd__buf_2'), ('lf_l', 'sky130_fd_sc_hd__dfxtp_1'),
            ('_19994_', 'sky130_fd_sc_hd__dfxtp_1'), ('lf_s', 'sky130_fd_sc_hd__dfxtp_1'),
            ('u_mac_i', 'sky130_sram_2kbyte_1rw1r_32x512_8'), ('lf_m', 'sky130_fd_sc_hd__dfxtp_1'),
            ('clkbuf_0', 'sky130_fd_sc_hd__clkbuf_8'), ('lf_c', 'sky130_fd_sc_hd__dfxtp_1'),
        ], [
            ('intact_long', [('wire100', 'X'), ('lf_l', 'D')]),
            ('intact_short', [('_19994_', 'Q'), ('lf_s', 'D')]),
            ('intact_macro', [('u_mac_i', 'dout0[0]'), ('lf_m', 'D')]),
            ('intact_clk', [('clkbuf_0', 'X'), ('lf_c', 'CLK')]),
        ])
        int_def = map_def_sinks(int_def_p, manifest_int)
        check('Fix3-3 intact DB retains direct_driver/clock_lca (inferred=False) identically in ODB & DEF',
              int_odb == int_def['roots'] and int_def['inferred_count'] == 0 and
              all(not r['inferred'] and r['branch'] == r['anchor'] for r in int_odb) and
              {r['resolution'] for r in int_odb} == {'direct_driver', 'clock_lca'})

        # 10. Fix3-4: DEFAULT_SERIES == 'r3', flow_t052 r3 seal resolution, and frozen r2 rejection in flow_t052.main()
        frozen_plan = tp / 'frozen_r2_plan.json'
        write(frozen_plan, {
            **read(plan_file),
            'active_series': 'r3',
            'series_registry': {'r2': {'status': 'frozen_historical'}},
        })
        r2_flow_blocked = False
        try:
            with patch.object(flow_t052, 'Path', map_container_path), \
                 patch.object(flow_t052, 'report_dir', lambda: work_mock / 'reports/m6-l2/soc-T052'), \
                 patch.object(sys, 'argv', ['flow_t052.py', '--phase', 'C600', '--series', 'r2',
                                            '--plan', str(frozen_plan), '--output', '/out']):
                flow_t052.main()
        except ValueError:
            r2_flow_blocked = True
        c600_r3_sdir = work_mock / 'openlane/soc/runs/soc-T052-C600-r3/36-openroad-repairdesignpostgrt'
        c600_r3_views = {}
        for fn, ext in [('odb', 'soc_top.odb'), ('def', 'soc_top.def'), ('nl', 'soc_top.nl.v'), ('pnl', 'soc_top.pnl.v'), ('sdc', 'soc_top.sdc')]:
            vp = c600_r3_sdir / ext
            vp.parent.mkdir(parents=True, exist_ok=True)
            vp.write_text(ext + '\n')
            c600_r3_views[fn] = '/out/36-openroad-repairdesignpostgrt/' + ext
        write(c600_r3_sdir / 'config.json', {'meta': {'step': 'OpenROAD.RepairDesignPostGRT'}})
        c600_r3_ckpt = c600_r3_sdir / 'state_out.json'
        write(c600_r3_ckpt, {**c600_r3_views, 'metrics': {}})
        rep_r3 = work_mock / 'reports/m6-l2/soc-T052/C600-r3'
        write(rep_r3 / 'verdict.json', {'status': 'PASS', 'unknown': 0})
        smap_r3_p = rep_r3 / 'sink-map.json'
        write(smap_r3_p, {'unknown': 0, 'roots': []})
        write(rep_r3 / 'measure.json', {
            'checkpoint36': 'SoC/openlane/soc/runs/soc-T052-C600-r3/36-openroad-repairdesignpostgrt/state_out.json',
            'sink_map': 'SoC/reports/m6-l2/soc-T052/C600-r3/sink-map.json',
        })
        write(rep_r3 / 'runner-seal.json', {
            'SoC/openlane/soc/runs/soc-T052-C600-r3/36-openroad-repairdesignpostgrt/state_out.json': sha(c600_r3_ckpt),
            'SoC/reports/m6-l2/soc-T052/C600-r3/sink-map.json': sha(smap_r3_p),
        })
        with patch.object(flow_t052, 'Path', map_container_path), \
             patch.object(flow_t052, 'report_dir', lambda: work_mock / 'reports/m6-l2/soc-T052'):
            _gp3, gst_r3 = flow_t052.initial_state('G40', read(plan_file)['phases']['G40'], series='r3')
        check('Fix3-4 DEFAULT_SERIES is r3, G40 -r3 seal resolves cleanly, and flow_t052 rejects frozen r2 series',
              DEFAULT_SERIES == 'r3' and flow_t052.DEFAULT_SERIES == 'r3' and r2_flow_blocked and
              gst_r3['odb'].endswith('/soc-T052-C600-r3/36-openroad-repairdesignpostgrt/soc_top.odb'))

    return {'status': 'PASS', 'tests_passed': len(tests), 'tests': tests}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test', action='store_true', help='Run offline fixture tests for P1A-1, P1A-2, P1A-3, Bug #6, and flow_t052')
    p.add_argument('--phase', choices=['dry'])
    p.add_argument('--series', default=os.environ.get('T052_SERIES', DEFAULT_SERIES))
    p.add_argument('--plan', type=Path)
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    if args.self_test:
        print(json.dumps(self_test(), ensure_ascii=False, indent=2))
        return
    require(args.phase is not None and args.plan is not None and args.output is not None,
            'Specify --self-test or --phase dry --plan ... --output ...')
    require(args.output.resolve() == Path('/out') and Path('/work').is_dir() and Path('/pdk').is_dir(), 'Runner mounts required')
    from flow_t052 import registered_flow, container_state, source_path, report_dir
    plan_doc = read(args.plan)
    guard_frozen_series_dir(report_dir(), 'dry', args.series, plan_doc=plan_doc)
    plan = plan_doc['phases']['dry']
    require(plan['mode'] == 'capability-probes' and plan['scratch_only'] is True and plan['step_ids'] == [], 'Wrong dry mode')
    cls = registered_flow()
    config = read(Path('/work/openlane/soc/runs/soc-25mhz-T042-d/resolved.json'))
    config['meta'] = {'flow': 'SoCT052'}
    config['DESIGN_DIR'] = '/out/dry-design'
    Path('/out/dry-design').mkdir(exist_ok=True)
    # Instantiate without start(): validate registered classes/config in the
    # pinned image before opening BASE or a candidate tag.
    instance = cls(config, design_dir='/out/dry-design', pdk_root='/pdk')
    write('/out/flow-capabilities.json', {'constructor': str(inspect.signature(cls)),
                                        'start': str(inspect.signature(instance.start)),
                                        'enum': {f.value.id: f.name for f in __import__('openlane.state', fromlist=['DesignFormat']).DesignFormat}})
    ids = [s.id for s in cls.Steps]
    comparisons = {'flow_id_errors': [], 'standard_steps_missing': [], 'tail_forbidden_steps': []}
    actual = ids[ids.index('OpenROAD.CTS'):ids.index('OpenROAD.STAPostPNR')+1]
    expected = read(args.plan)['phases']['C600']['step_ids']
    comparisons['flow_id_errors'].append({'subject': 'C600 segment', 'expected': expected, 'observed': actual[:len(expected)]})
    series_arg = normalize_series(args.series)
    startup_cmd = [sys.executable, '/work/openlane/soc/flow_t052.py', '--phase', 'C600',
                   '--series', series_arg or 'r1', '--plan', str(args.plan),
                   '--output', '/out/scratch/c600-startup', '--startup-probe']
    subprocess.run(startup_cmd, check=True)
    sp = read('/out/scratch/c600-startup/startup-probe.json')
    comparisons['flow_id_errors'].append({
        'subject': 'C600 cli.main startup probe',
        'expected': [COMPLETE_MARKER, True, True, 600, 'OpenROAD.CTS'],
        'observed': [sp.get('complete'), sp.get('flow_started'), sp.get('runtime_dir_exists'),
                     sp.get('cts_clk_max_wire_length'), sp.get('stopped_before_step')],
    })
    for name in ['Odb.DiodesOnPorts', 'OpenROAD.RepairAntennas', 'OpenROAD.ResizerTimingPostGRT', 'SoC.RepairAntennasPostDRT']:
        comparisons['standard_steps_missing'].append({'subject': name, 'expected': 1, 'observed': ids.count(name)})
    comparisons['tail_forbidden_steps'].append({'subject': 'sample tail', 'expected': [],
          'observed': [x for x in actual if re.search('magic|streamout|klayout|netgen|lvs', x, re.I)]})
    hashes = {}
    for number, state_name in enumerate(plan['source_states']):
        path = source_path(state_name)
        state = container_state(read(path), path)
        config = read(path.parent/'config.json')
        request = {'mode': 'probe', 'phase': 'dry', 'output': str(args.output/'scratch'/('source'+str(number))),
                   'state': state, 'config': config}
        result = spawn_worker(request)
        hashes[str(path)] = sha(path)
        hashes.update(result['source_hashes'])
        for key, rows in result['comparisons'].items():
            comparisons.setdefault(key, []).extend(rows)
    write(args.output/'observations.json', {'phase': 'dry', 'comparisons': comparisons,
          'flow_ids': ids, 'source_hashes': hashes, 'complete': COMPLETE_MARKER})


if __name__ == '__main__':
    main()
