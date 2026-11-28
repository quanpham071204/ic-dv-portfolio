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
import traceback

from measure_t051 import read, write, sha, require, norm, pin_edge, PVT, checks, walk_paths
from insert_t051 import (load_design, tcl, quote, bbox, point, terminal_index,
                         insert_buffer, select_site, signal_partition, export_views, contracted, liberty_function)


def output_path(path):
    p = Path(path).resolve()
    require(p.is_relative_to(Path('/out')), 'Write outside /out')
    return p


def spawn_worker(request):
    output = output_path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    path = output / 'request.json'
    write(path, request)
    env = {**os.environ, 'T051_REQUEST': str(path), 'HOME': '/out', 'TMPDIR': '/out', 'PYTHONDONTWRITEBYTECODE': '1'}
    with (output / 'openroad.log').open('w') as log:
        result = subprocess.run(['openroad', '-exit', '-no_splash', '-python', '/work/openlane/soc/insert_t051.py'],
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
    from openroad import Design, Tech
    capabilities = {name: dir(value) for name, value in [('Tech', tech), ('DB', db), ('Block', block),
                   ('ITerm', next(iter(terminal_index(block).values()))), ('WireDecoder', odb.dbWireDecoder())]}
    write(output / 'capabilities.json', {'dir': capabilities,
          'helpers': {f.__name__: inspect.getsource(f) for f in [tcl, load_design, select_site, wire_geometry, pin_edge]}})
    compare('api_errors', 'Tech.getDB/findMaster', True, db.findMaster('sky130_fd_sc_hd__buf_2') is not None)
    for master in ['buf_2', 'clkbuf_8', 'buf_4']:
        compare('api_errors', master, True, db.findMaster('sky130_fd_sc_hd__'+master) is not None)
    caught = design.evalTclString('if {[catch {error T051_INTENTIONAL} msg]} {set reply "CAUGHT:$msg"} else {set reply BAD}')
    compare('tcl_errors', 'catch error string', 'CAUGHT:T051_INTENTIONAL', caught)
    compare('context_errors', 'propagated clocks', '1', tcl(design, 'expr {[llength [all_clocks]] > 0}', output))
    wires = [n for n in block.getNets() if n.getWire() is not None and not n.isSpecial()]
    if wires:
        measured = []
        for net in sorted(wires, key=lambda n: n.getName()):
            geometry = wire_geometry(net.getWire())
            if geometry['points_ext']:
                measured = [net.getName(), geometry]; break
        compare('decoder_errors', 'extension path decoded', True, bool(measured))
        write(output / 'decoded-wire.json', measured)
    else:
        # d36 has no routed signal wires. Probe the extension decoder on d42;
        # absence of signal routing at d36 is explicitly recorded.
        compare('decoder_errors', 'pre-DRT signal wires', 0, len(wires))
    before = signal_partition(block)
    root = next(n for n in block.getNets() if norm(n.getName()) == '_16400_')
    master = db.findMaster('sky130_fd_sc_hd__clkbuf_8')
    loads = [t for t in root.getITerms() if str(t.getIoType()) != 'OUTPUT']
    driver = next(t for t in root.getITerms() if str(t.getIoType()) == 'OUTPUT')
    site = select_site(block, master, point(driver))
    inst, net = insert_buffer(db, block, root, loads, master.getName(), site, 999999)
    compare('swap_reconnect_errors', 'moved live loads', True, all(t.getNet() == net for t in loads))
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
    views = export_views(design, request['state'], output)
    _, reload = load_design({**request['state'], **views}, request['config'], output)
    compare('reload_errors', 'ODB topology reload', signal_partition(block), signal_partition(reload.getBlock()))
    # Load each exported netlist with the same Liberty and constraints in a
    # fresh STA context. No candidates leave this disposable scratch directory.
    for fmt in ['nl', 'pnl']:
        t = Tech(); d = Design(t)
        for lib in request['config']['LIB']['*_tt_025C_1v80']:
            tcl(d, 'read_liberty '+quote(lib), output)
        for macro in request['config']['MACROS'].values():
            for lib in macro['lib']['*']:
                tcl(d, 'read_liberty '+quote(lib), output)
        tcl(d, 'read_verilog '+quote(views[fmt]), output)
        tcl(d, 'link_design '+request['config']['DESIGN_NAME'], output)
        tcl(d, 'read_sdc '+quote(views['sdc']), output)
        compare('view_sync_errors', fmt+' new buffer visible', '1', tcl(d, 'llength [get_cells -quiet '+quote(inst.getName())+']', output))
    configure_grt(tech, design, request['config'], 'nom_tt_025C_1v80', output)
    # Exercise the same clock and slew binding used by BASE/candidates, without
    # registering these scratch values as baseline measurements.
    pin = 'g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0'
    reply = tcl(design, 'set p [get_pins -quiet '+quote(pin)+']; '
                'if {[llength $p]!=1} {error {Missing bank5 probe pin}}; '
                'set clocks [get_clocks -of_objects $p]; '
                'if {[llength $clocks]!=1} {error {Missing bank5 clock}}; '
                'set clk [lindex $clocks 0]; set waveform [get_property $clk waveform]; '
                'set n 0; foreach v [$p vertices] {if {$v!="NULL"} {foreach edge {rise fall} {'
                'if {[llength [$v arrivals_clk $edge $clk $edge]]!=2} {error {Arrival binding differs}}; '
                'set s [$v slew_corner $edge [sta::find_corner nom_tt_025C_1v80] max]; incr n}}}; set n', output)
    compare('context_errors', 'bank5 arrival/slew binding both edges', '2', reply)
    tcl(design, 'report_clock_latency -corner nom_tt_025C_1v80 > '+quote(output/'scratch-clock.rpt'), output)
    tcl(design, 'report_parasitic_annotation -report_unannotated > '+quote(output/'annotation.rpt'), output)
    compare('guide_annotation_errors', 'annotation report exists', True, (output/'annotation.rpt').is_file())
    write(output / 'worker.json', {'comparisons': comparisons, 'source_hashes': {p: sha(p) for p in [request['state']['odb'], request['state']['sdc']]},
                                 'before_partition': before, 'scratch_views': views, 'complete': 'T051_COMPLETE'})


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
            f.write('T051_COMPLETE\n')
    run('report_check_types -corner '+corner+' -max_slew -max_capacitance -violators -digits 17 -no_line_splits > '+quote(output/'checks.rpt'))
    with (output/'checks.rpt').open('a') as f:
        f.write('T051_COMPLETE\n')
    run('report_parasitic_annotation -report_unannotated > '+quote(output/'annotation.rpt'))
    annotation_context(design, output)
    run('check_setup -verbose > '+quote(output/'coverage.rpt'))
    with (output/'coverage.rpt').open('a') as f:
        f.write('T051_COMPLETE\n')
    run('report_checks -corner '+corner+' -from [get_ports resetn] -path_delay min -group_count 1000000000 '
        '-unique_paths_to_endpoint -digits 17 > '+quote(output/'resetn-min.rpt'))
    with (output/'resetn-min.rpt').open('a') as f:
        f.write('T051_COMPLETE\n')
    # With exactly one corner there are two analysis points (min/max). The
    # pinned Graph.i exposes arrivals_clk and slew_corner, both in SI units.
    # Subtract the corresponding source clock edge to obtain leaf latency.
    block = design.getBlock()
    sinks = sorted(norm(i.getName()+'/'+t.getMTerm().getName()) for i in block.getInsts() for t in i.getITerms()
                   if str(t.getIoType()) == 'INPUT' and (t.getMTerm().getName() in ['CLK', 'clk0', 'clk1']))
    require(sinks, 'No clock sink universe')
    leaves = output/'leaves.tsv'
    with leaves.open('w') as f:
        f.write('pin\tedge\tclock\tlatency_ns\n')
    for pin in sinks:
        command = '\n'.join([
            'set p [get_pins -quiet '+quote(pin)+']',
            'if {[llength $p] != 1} {error {Missing clock pin}}',
            'set clocks [get_clocks -of_objects $p]',
            'if {[llength $clocks] != 1} {error {Clock domain missing/ambiguous}}',
            'set clk [lindex $clocks 0]',
            'set waveform [get_property $clk waveform]',
            'set f [open '+quote(leaves)+' a]',
            'foreach edge {rise fall} origin $waveform {',
            '  set values {}',
            '  foreach v [$p vertices] { if {$v != "NULL"} {',
            '    foreach a [$v arrivals_clk $edge $clk $edge] { lappend values [expr {$a*1e9-$origin}] }',
            '  }}',
            '  if {[llength $values] != 2} {error {Analysis point count differs}}',
            '  set latency [lindex [lsort -real $values] end]',
            '  if {abs($latency)>1000} {error {Unconstrained clock arrival}}',
            '  puts $f [join [list '+quote(pin)+' $edge [get_full_name $clk] $latency] "\t"]',
            '}', 'close $f'])
        run(command)
    run('report_clock_latency -corner '+corner+' > '+quote(output/'clock-extrema.rpt'))
    if request['phase'] in ['QS', 'QU', 'QC'] and corner == 'max_ss_100C_1v60':
        segment_observations(design, request, output)
    # Explicit path sets prove bank5 launch/capture, macro and reset coverage.
    bank5 = '^'+re.escape('g_cpu_sram.u_cpu_ram.g_bank[5].u_macro')+'$'
    groups = {'bank5_launch': '-from [get_cells -regexp '+quote(bank5)+']',
              'bank5_capture': '-to [get_cells -regexp '+quote(bank5)+']',
              'macro': '-through [get_pins {*u_macro*}]', 'resetn': '-from [get_ports resetn]'}
    for name, selector in groups.items():
        for delay in ['min', 'max']:
            path = output/(name+'-'+delay+'.rpt')
            run('report_checks -corner '+corner+' '+selector+' -path_delay '+delay+' -group_count 1000000000 '
                '-unique_paths_to_endpoint -digits 17 > '+quote(path))
            with path.open('a') as f:
                f.write('T051_COMPLETE\n')
    sources.update({str(p): sha(p) for p in output.glob('*.rpt')})
    write(output/'worker.json', {'phase': request['phase'], 'corner': corner, 'parasitics': request['parasitics'],
                                'clock_sink_universe': sinks, 'source_hashes': sources, 'complete': 'T051_COMPLETE'})


def segment_observations(design, request, output):
    hooks = list(Path('/out').glob('*-soc-insertchannelwaypoints/insertion.json'))
    require(len(hooks) == 1, 'No insertion provenance for segments')
    insertion = read(hooks[0])
    buffers = insertion['buffers']
    require(len(buffers) == 1, 'Sample insertion must contain one buffer')
    row = buffers[0]
    block = design.getBlock()
    index = {norm(n.getName()): n for n in block.getNets()}
    required = [norm(row['input_net']), norm(row['output_net'])]
    segments = []
    for number, name in enumerate(required):
        require(name in index, 'Sample segment disappeared')
        net = index[name]
        n = quote(name)
        values = tcl(design, 'set n [get_nets -quiet '+n+']; if {[llength $n]!=1} {error {Missing net}}; '
                      'set c [sta::find_corner max_ss_100C_1v60]; '
                      'list [expr {[$n wire_capacitance $c max]*1e12}] [expr {[$n pin_capacitance $c max]*1e12}]', output).split()
        require(len(values) == 2, 'Missing total wire/pin capacitance')
        report = output/('segment-'+str(number)+'.rpt')
        tcl(design, 'report_check_types -net '+n+' -corner max_ss_100C_1v60 -max_slew -max_capacitance '
            '-digits 17 -no_line_splits > '+quote(report), output)
        parsed = checks(report)
        limits = [float(r['limit']) for (kind, pin), r in parsed.items() if kind == 'cap']
        require(len(limits) == 1, 'No unique measured segment driver cap limit')
        loads, slews = [], []
        for term in net.getITerms():
            if str(term.getIoType()) == 'OUTPUT' or str(term.getSigType()) in ['POWER', 'GROUND']:
                continue
            pin = norm(term.getInst().getName()+'/'+term.getMTerm().getName())
            loads.append(pin)
            reply = tcl(design, 'set p [get_pins -quiet '+quote(pin)+']; set result {}; '
                        'foreach v [$p vertices] {if {$v!="NULL"} {foreach e {rise fall} {'
                        'lappend result [expr {[$v slew_corner $e [sta::find_corner max_ss_100C_1v60] max]*1e9}]}}}; set result', output)
            slews.extend(float(x) for x in reply.split())
        geometry = wire_geometry(net.getWire())
        drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
        require(len(drivers) == 1 and loads and slews, 'Incomplete segment terminals')
        segments.append({'net': name, 'wire_pf': float(values[0]), 'pin_diode_pf': [float(values[1])],
                         'wire_um': geometry['length_dbu']/block.getDbUnitsPerMicron(), 'loads': sorted(loads),
                         'slew_ss_ns': slews, 'liberty_limit_pf': limits[0],
                         'macro_stub': drivers[0].getInst().getMaster().isBlock()})
    write(output/'segments.json', {'roots': request['phase_plan']['roots'], 'inserted_buffers': [x['instance'] for x in buffers],
                                  'required_nets': required, 'segments': segments})


def annotation_context(design, output):
    """Justify only constant or open-output annotation omissions from this DB."""
    text = (output/'annotation.rpt').read_text()
    terms = terminal_index(design.getBlock())
    exempt = {}
    for pin in [norm(x) for x in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', text)]:
        if pin not in terms:
            continue
        term = terms[pin]; net = term.getNet()
        master = term.getInst().getMaster().getName()
        if master.startswith('sky130_fd_sc_hd__conb_'):
            exempt[pin] = 'constant-driver'
        elif net is None:
            exempt[pin] = 'unconnected-dummy-output'
    write(output/'annotation-context.json', {'exempt': exempt})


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
                require(re.search(r'__(?:buf|clkbuf)_\d+$', master), 'Unproved post-repair cell: '+name)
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
    from insert_t051 import overlap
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
    write(output/'worker.json', {'comparisons': {'placement_errors': placement, 'pg_errors': pg, 'topology_errors': topology_checks,
                                               **({'equivalence_errors': functions} if functions else {})},
          'instances': instances, 'terminal_nets': terminal_nets, 'contracted_partition': partition,
          'source_hashes': {p: sha(p) for p in [request['state']['odb'], request['state']['sdc']] +
                            [str(hooks[0])] + [p for paths in request['config']['LIB'].values() for p in paths]},
          'complete': 'T051_COMPLETE'})


def runtime_worker(request):
    output = output_path(request['output'])
    try:
        if request['mode'] == 'probe':
            probe(request)
        elif request['mode'] == 'sta':
            sta_worker(request)
        elif request['mode'] == 'audit':
            audit_worker(request)
        else:
            raise ValueError('Unregistered runtime mode')
    except BaseException as e:
        write(output/'error.json', {'error': str(e), 'traceback': traceback.format_exc(), 'measurement_status': 'CHƯA KIỂM'})
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase', choices=['dry'], required=True)
    p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    require(args.output.resolve() == Path('/out') and Path('/work').is_dir() and Path('/pdk').is_dir(), 'Runner mounts required')
    plan = read(args.plan)['phases']['dry']
    require(plan['mode'] == 'capability-probes' and plan['scratch_only'] is True and plan['step_ids'] == [], 'Wrong dry mode')
    from flow_t051 import registered_flow, container_state, source_path
    cls = registered_flow()
    config = read(Path('/work/openlane/soc/runs/soc-25mhz-T042-d/resolved.json'))
    config['meta'] = {'flow': 'SoCT051'}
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
          'flow_ids': ids, 'source_hashes': hashes, 'complete': 'T051_COMPLETE'})


if __name__ == '__main__':
    main()
