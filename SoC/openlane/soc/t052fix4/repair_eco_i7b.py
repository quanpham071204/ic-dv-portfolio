"""Direct B600 diode ECO, strictly scoped incremental routing and fresh STA."""
from pathlib import Path
from contextlib import contextmanager
import shutil
import tempfile
from router_api_i7b import select_nets, empty_report
import re

from fix4_i7b_common import (POLICY, DIODE, FINAL, SS, CORNERS, read, write, sha,
    require, views, norm, snapshot, exact_old_cells, diode_guard, route_guard,
    routing_commands_guard, parse_geometry, digest_object, splice_guides, guide_blocks, extract_selected_guides)
from insert_t052 import (COMPLETE_MARKER, bbox, contracted, export_views, load_design,
    partition_digest, signal_partition, quote, tcl, terminal_index, point, topology, same_net)
from insert_fix4_i2 import ParamHaloSiteIndex
from segments_i7b import segment_observations
from insert_fix4_i4b import evaluate_post_final_check, _query_dl_slews_in_design_strict
from measure_t052 import grt_guide_wire_um
from dryrun_t052 import (annotation_context, sta_target_groups,
    sta_worker_source_hashes, walk_paths)

OUT_ROOT = Path('/out')


def checked_route_db(request):
    """Bind child reads to real, regular checkpoints in the writable mount."""
    path, out = Path(request['route_views']['odb']), Path(request['output'])
    require(path.is_absolute() and path.resolve() == path and path.is_file()
            and path.is_relative_to(OUT_ROOT), 'Isolated ODB is not a real /out file')
    if request.get('probe_ram'):
        require(out.is_relative_to(OUT_ROOT / 'probe') and path.name == 'route-input.odb'
                and path.parent.parent == out.parent and path.parent.name.startswith('route-checkpoint-'),
                'Probe checkpoint escapes its session')
    else:
        require(path == out.parent / 'route-input.odb', 'Unregistered isolated ODB path')
    require(sha(path) == request['route_odb_sha256'], 'Unbound isolated ODB')
    return path


def checked_anchor(net, name, terms_index):
    """Compare database identity by name, never Python/SWIG proxy identity."""
    sink = terms_index.get(name)
    checks = {
        'exists': sink is not None,
        'same_net': sink is not None and same_net(sink.getNet(), net),
        'input': sink is not None and str(sink.getIoType()) == 'INPUT',
        'non_clock': sink is not None and sink.getMTerm().getName() not in ('CLK', 'clk0', 'clk1'),
        'non_block': sink is not None and not sink.getInst().getMaster().isBlock(),
    }
    failed = [key for key, value in checks.items() if not value]
    require(not failed, f'Invalid/clock/non-gate diode anchor: anchor={name!r} '
            f'net={net.getName() if net is not None else None!r} failed={failed}')
    return sink


def insert_diode(db, block, event, plan, index, net_index, terms_index):
    """Check row/site/obstructions on both mutation and each independent replay."""
    import odb
    require(event['master'] == DIODE and event['producer'] == 'registered_eco_repair_i7b' and
            event['net'] in plan['repair_nets'] and
            event['sink'] in plan['gate_anchors'][event['net']], 'Unregistered diode operation')
    net, master = net_index.get(event['net']), db.findMaster(DIODE)
    require(net is not None and master is not None and not net.isSpecial() and
            str(net.getSigType()) == 'SIGNAL', 'Diode target is not a data signal')
    sink = checked_anchor(net, event['sink'], terms_index)
    require(block.findInst(event['instance']) is None, 'Duplicate diode instance')
    signals = [t for t in master.getMTerms() if str(t.getSigType()) not in ('POWER', 'GROUND')]
    require(len(signals) == 1 and signals[0].getName() == 'DIODE' and
            str(signals[0].getIoType()) == 'INPUT', 'Unexpected diode terminal schema')
    anchor, site = point(sink), event['site']
    selected = index.select_site_exact(master, anchor, radius_um=POLICY['site_radius_um'])
    require(selected == site, 'Diode site not deterministic/legal in replay')
    inst = odb.dbInst.create(block, master, event['instance'])
    inst.setOrient(site['orient'])
    inst.setLocation(site['x'], site['y'])
    inst.setPlacementStatus('FIRM')
    require(bbox(inst.getBBox()) == site['bbox'], 'Diode bbox/row mismatch')
    locked = net.isDoNotTouch()
    try:
        net.setDoNotTouch(False)
        inst.findITerm('DIODE').connect(net)
        for pin, supply in [('VPWR', 'VPWR'), ('VPB', 'VPWR'), ('VGND', 'VGND'), ('VNB', 'VGND')]:
            term, power = inst.findITerm(pin), block.findNet(supply)
            require(term is not None and power is not None, 'Missing diode supply ' + pin)
            term.connect(power)
            require(same_net(term.getNet(), power),
                    f'Diode PG connection failed: instance={event["instance"]} '
                    f'anchor={event["sink"]!r} supply={pin}')
    finally:
        net.setDoNotTouch(locked)
    pin = point(inst.findITerm('DIODE'))
    distance = (abs(pin[0] - anchor[0]) + abs(pin[1] - anchor[1])) / index.units
    require(distance <= POLICY['max_pin_manhattan_um'], 'Diode too far from gate')
    if 'pin_manhattan_um' in event:
        require(event['pin_manhattan_um'] == distance, 'Diode distance replay mismatch')
    event['pin_manhattan_um'] = distance
    index.update_inst(inst.getName(), bbox(inst.getBBox()))
    return inst


@contextmanager
def route_input(design, request):
    out = Path(request['output'])
    probe = request.get('probe_ram') is True
    if probe:
        require(out.is_relative_to(OUT_ROOT / 'probe') and out.resolve() == out,
                'RAM probe output escapes /out/probe')
        directory = Path(tempfile.mkdtemp(prefix='route-checkpoint-', dir=out))
        path = directory / 'route-input.odb'
    else:
        directory, path = None, out / 'route-input.odb'
    before, completed = None, False
    try:
        # OpenROAD writes <path>.1 then renames it: /proc/*/fd cannot support that.
        tcl(design, 'write_db ' + quote(path), out)
        require(path.resolve() == path and path.is_file(), 'Checkpoint is not a real regular file')
        before = sha(path)
        write(out / 'route-input-integrity.json', {'path': str(path), 'before_sha256': before,
              'after_sha256': None, 'probe': probe, 'retained': True, 'completed': False})
        yield path
        completed = True
    finally:
        after = sha(path) if path.is_file() else None
        unchanged = before is not None and before == after and path.resolve() == path
        # Success removes only the transient probe checkpoint. Failure retains the
        # checkpoint and any writer sidecar for the normal immutable probe archive.
        removed = bool(probe and completed and unchanged)
        if removed:
            shutil.rmtree(directory)
        write(out / 'route-input-integrity.json', {'path': str(path), 'before_sha256': before,
              'after_sha256': after, 'unchanged': unchanged, 'probe': probe,
              'retained': not removed, 'completed': completed and unchanged})
        if completed:
            require(unchanged, 'Route checkpoint changed during child use')


def session(request):
    """Always start at sealed B600/C, never replay the earlier 657 data ECOs."""
    out, name = Path(request['output']), request['name']
    out.mkdir(parents=True, exist_ok=True)
    candidate = name == 'B600-ARE'
    cfg, corner, plan = request['config'], request['corner'], request['plan']
    tech, design = load_design(request['source_views'], cfg, out, (corner,))
    configure_routes(tech, design, cfg, corner, out, request['source_guide'])
    block, db = design.getBlock(), tech.getDB()
    before_cells, before_topology = snapshot(block), topology(block)
    before_terms = {p: norm(t.getNet().getName()) if t.getNet() else None
                    for p, t in terminal_index(block).items()}
    raw_before = partition_digest(signal_partition(block))
    tcl(design, 'write_global_route_segments ' + quote(out / 'source.segments'), out)
    before_routes = parse_geometry(out / 'source.segments', segments=True)
    records, touched = [], plan['repair_nets'] if candidate else []
    index = ParamHaloSiteIndex(block, POLICY['macro_halo_um']) if candidate else None
    net_index = {norm(n.getName()): n for n in block.getNets()}
    terms_index = terminal_index(block)
    replay = request.get('records')
    if replay is not None and candidate:
        diode_guard(replay, plan)
    gr = design.getGlobalRouter()
    for net_name in touched:
        for sink in plan['gate_anchors'][net_name]:
            for _ in range(POLICY['diodes_per_reported_gate']):
                if replay is None:
                    master = db.findMaster(DIODE)
                    require(master is not None, 'Missing diode master')
                    gate = checked_anchor(net_index[net_name], sink, terms_index)
                    event = {'op': 'insert_diode', 'stage': 'i7b_ARE',
                        'instance': 'T052_ARE_diode_' + str(len(records) + 1), 'master': DIODE,
                        'net': net_name, 'sink': sink, 'producer': 'registered_eco_repair_i7b',
                        'site': index.select_site_exact(master, point(gate), radius_um=POLICY['site_radius_um'])}
                else:
                    event = dict(replay[len(records)])
                    require(event['net'] == net_name and event['sink'] == sink, 'Replay journal order drift')
                insert_diode(db, block, event, plan, index, net_index, terms_index)
                records.append(event)
    if candidate:
        # Never incrementally reroute read_guides state: initNetlist has already
        # populated pending FastRoute IDs without a completed run/tree lifecycle.
        # The child starts from a NEW Design and selects only the registered nets.
        from container_exec_i7b import call_odb
        with route_input(design, request) as route_db:
            route_views = {**request['source_views'], 'odb': str(route_db)}
            child = {**request, 'output': str(out / 'selected-route'), 'route_views': route_views,
                     'route_odb_sha256': sha(route_db)}
            call_odb(child, 'selected-route', 'selected')
        splice_guides(request['source_guide'], out / 'selected-route/selected.guide',
                      touched, out / 'merged.guide')
        gr.clear()
        tcl(design, 'read_guides ' + quote(out / 'merged.guide'), out)
    # With no callbacks installed during insertion, this is an EMPTY incremental
    # session. reportCongestion computes FULL imported 3D usage, including all
    # untouched background routes, rather than the isolated child's overflow.
    reporting = empty_report(design, out, cfg['GRT_OVERFLOW_ITERS'])
    tcl(design, 'write_global_route_segments ' + quote(out / 'routed.segments'), out)
    after_routes = parse_geometry(out / 'routed.segments', segments=True)
    changed = route_guard(before_routes, after_routes, touched)
    after_cells = snapshot(block)
    exact_old_cells(before_cells, after_cells)
    require(set(after_cells) - set(before_cells) == {r['instance'] for r in records}, 'Unregistered added cell')
    after_terms = {p: norm(t.getNet().getName()) if t.getNet() else None
                   for p, t in terminal_index(block).items()}
    require(all(after_terms.get(p) == net for p, net in before_terms.items()), 'Existing terminal rewired')
    require(partition_digest(contracted(block, [], [r['instance'] for r in records])) == raw_before,
            'ARE changed functional topology')
    if candidate:
        diode_guard(records, plan)
    routing_commands_guard((out / 'commands.tcl').read_text().splitlines(), candidate)
    write(out / 'session-proof.json', {'existing_cells_unchanged': True,
        'existing_terminals_unchanged': True, 'functional_partition_unchanged': True,
        'cells_before': before_cells, 'cells_after': after_cells,
        'topology_before_sha256': digest_object(before_topology), 'changed_routes': changed,
        'allowed_dirty_nets': touched, 'native_incremental_dirty_nets': [], 'empty_reporting_evidence': reporting,
        'routing_protocol': POLICY['routing'], 'diodes': records,
        'source_guide_sha256': sha(request['source_guide']),
        'source_views_sha256': {k: sha(v) for k, v in request['source_views'].items()}})
    return tech, design, records


def mutate(request):
    tech, design, records = session(request)
    ins = read(request['source_insertion'])
    require(partition_digest(signal_partition(design.getBlock())) != ins['final_raw_partition'],
            'ARE mutation did not add terminals')
    ins['are_journal'] = records
    ins['final_raw_partition'] = partition_digest(signal_partition(design.getBlock()))
    final = Path('/out') / FINAL
    final.mkdir()
    ins['views'] = export_views(design, request['source_views'], final)
    ins['i7b_parent_sha256'] = request['parent_pre_spec_sha256']
    write(final / 'insertion.json', ins)
    write(Path(request['output']) / 'repair.json', {'diodes': records, 'policy': POLICY,
        'parent_pre_spec_sha256': request['parent_pre_spec_sha256'], 'complete': True})


def sta_worker(request):
    tech, design, _records = session(request)
    out = Path(request['output'])
    audit = read(request['audit_path'])
    observed = {norm(n): v[:4] for n, v in snapshot(design.getBlock()).items()}
    require(observed == audit['instances'], 'Fresh STA replay differs from final ODB audit')
    ins = read(request['insertion_path'])
    require(partition_digest(signal_partition(design.getBlock())) == ins['final_raw_partition'],
            'STA replay/final partition mismatch')
    if request['name'] == 'B600-ARE':
        reference = (Path('/out/probe/mutation/routed.segments') if request.get('probe_ram')
                     else Path('/out/mutation/routed.segments'))
        require(parse_geometry(out / 'routed.segments', segments=True) == parse_geometry(reference, segments=True),
                'STA replay route differs from mutation (including untouched nets)')
    tcl(design, 'estimate_parasitics -global_routing', out)
    report_sta(tech, design, request)


def report_sta(tech, design, request):
    """Same I5B report writer; new STA comes from the guarded direct ARE session."""
    from clock_clone_worker import EXTRA_DATA_SLEW_PINS, _measure_nets_ss
    output, corner = Path(request['output']), request['corner']
    cfg = request['config']
    ins_doc = read(request['insertion_path'])
    opts = ins_doc['fix4_options']
    block = design.getBlock()
    run = lambda c: tcl(design, c, output)
    if request['name'] == 'B600-ARE' and corner == SS:
        dl_nets = {norm(m['branch']) for m in ins_doc['mapping'] if m['group'] == 'data_long'}
        dl_nets.update(norm(b['output_net']) for b in ins_doc['buffers'] if b['root_group'] == 'data_long')
        lengths = grt_guide_wire_um(output / 'fresh.guide', dl_nets, dbu_per_um=float(block.getDbUnitsPerMicron()))
        slews = _query_dl_slews_in_design_strict(design, block, corner, dl_nets, output)
        rec, passed = evaluate_post_final_check(dl_nets, output / 'fresh.guide', lengths, slews,
                    opts['data_long_target_um'], True, opts['dl_slew_threshold_ns'])
        write(output / 'post_repair_convergence.json', {'pass': passed, 'measurement': rec,
              'wire_um': lengths, 'slew_ns': slews})
    views = request['views']
    sources = {views[k]: sha(views[k]) for k in ('odb', 'def', 'nl', 'pnl', 'sdc')}
    for name in walk_paths(cfg):
        if re.search(r'\.(lib|lef|tlef)(\.gz)?$', name):
            sources[name] = sha(name)
    nom_tlefs = [v for k, v in cfg['TECH_LEFS'].items() if k.startswith('nom')]
    tlef_p = nom_tlefs[0][0] if isinstance(nom_tlefs[0], list) else nom_tlefs[0]
    sources[tlef_p] = sha(tlef_p)
    sources[str(output / 'fresh.guide')] = sha(output / 'fresh.guide')

    for delay, name in (('max', 'max'), ('min', 'min')):
        path = output / (name + '.rpt')
        run('report_checks -corner ' + corner + ' -path_delay ' + delay + ' -group_count 1000000000 -endpoint_count 1 '
            '-unique_paths_to_endpoint -fields {slew cap fanout} -format full_clock_expanded -digits 17 > ' + quote(path))
        with path.open('a', encoding='utf-8') as f:
            f.write(COMPLETE_MARKER + '\n')
    run('report_check_types -corner ' + corner + ' -max_slew -max_capacitance -violators -digits 17 -no_line_splits > ' + quote(output / 'checks.rpt'))
    with (output / 'checks.rpt').open('a', encoding='utf-8') as f:
        f.write(COMPLETE_MARKER + '\n')
    run('report_parasitic_annotation -report_unannotated > ' + quote(output / 'annotation.rpt'))
    annotation_context(design, output)
    run('check_setup -verbose > ' + quote(output / 'coverage.rpt'))
    with (output / 'coverage.rpt').open('a', encoding='utf-8') as f:
        f.write(COMPLETE_MARKER + '\n')

    sinks = sorted(
        norm(i.getName() + '/' + t.getMTerm().getName())
        for i in block.getInsts() for t in i.getITerms()
        if str(t.getIoType()) == 'INPUT' and t.getMTerm().getName() in ('CLK', 'clk0', 'clk1')
    )
    require(sinks, 'No clock sink universe')
    leaves = output / 'leaves.tsv'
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
    run('report_clock_latency -corner ' + corner + ' > ' + quote(output / 'clock-extrema.rpt'))

    if corner == 'nom_ss_100C_1v60':
        segment_observations(design, request, output)
        if request.get('clk_seg_dir'):
            clk_dir = Path(request['clk_seg_dir'])
            clk_dir.mkdir(parents=True, exist_ok=True)
            (clk_dir / 'fresh.guide').write_bytes((output / 'fresh.guide').read_bytes())
            clone_spec = read(opts['clock_clone_spec_path'])
            specs, seen = [], set()
            for pnet, rgroup in clone_spec['parent_nets']:
                key = (norm(pnet), rgroup)
                if key not in seen:
                    seen.add(key)
                    specs.append((norm(pnet), rgroup, 'parent'))
            for row in clone_spec['cells']:
                key = (norm(row['child_net']), row['root_group'])
                if key not in seen:
                    seen.add(key)
                    specs.append((norm(row['child_net']), row['root_group'], row['role']))
            guide_wl = grt_guide_wire_um(clk_dir / 'fresh.guide', {s[0] for s in specs}, dbu_per_um=float(block.getDbUnitsPerMicron()))
            segs, extra_slews = _measure_nets_ss(design, block, float(block.getDbUnitsPerMicron()), specs, guide_wl, EXTRA_DATA_SLEW_PINS, clk_dir)
            write(clk_dir / 'clock_segments.json', {
                'complete': COMPLETE_MARKER,
                'corner': corner,
                'remaining_clk_nets_gt600_count': sum(1 for s in segs if s['role'] != 'parent' and s['wire_um'] > 600.0),
                'remaining_clk_nets_gt600': [],
                'segments': [s for s in segs if s['role'] != 'parent'],
                'parent_segments': [s for s in segs if s['role'] == 'parent'],
                'extra_data_slews_ns': extra_slews,
            })

    for name, selector in sta_target_groups().items():
        for delay in ('min', 'max'):
            path = output / (name + '-' + delay + '.rpt')
            run('report_checks -corner ' + corner + ' ' + selector + ' -path_delay ' + delay + ' -group_count 1000000000 '
                '-unique_paths_to_endpoint -digits 17 > ' + quote(path))
            with path.open('a', encoding='utf-8') as f:
                f.write(COMPLETE_MARKER + '\n')

    sources = sta_worker_source_hashes(output, sources)
    write(output / 'worker.json', {
        'phase': request['phase'],
        'corner': corner,
        'parasitics': 'GRT_INCREMENTAL',
        'clock_sink_universe': sinks,
        'source_hashes': sources,
        'complete': COMPLETE_MARKER,
    })


def selected_route(request):
    """Fresh FastRoute execution with exactly 39 registered nets, no guide import."""
    out = Path(request['output'])
    require(request['name'] == 'B600-ARE' and len(request['plan']['repair_nets']) == 39,
            'Invalid isolated route request')
    route_db = checked_route_db(request)
    tech, design = load_design(request['route_views'], request['config'], out, (request['corner'],))
    configure_routes(tech, design, request['config'], request['corner'], out, None)
    before = snapshot(design.getBlock())
    nets = {norm(n.getName()): n for n in design.getBlock().getNets()}
    selected = request['plan']['repair_nets']
    tcl(design, 'write_guides ' + quote(out / 'embedded-before.guide'), out)
    select_nets(design, nets, selected, out)
    tcl(design, 'set_global_routing_random -seed 0 -capacities_perturbation_percentage 0', out)
    tcl(design, 'global_route -allow_congestion -critical_nets_percentage 0 -guide_file ' +
        quote(out / 'raw-export.guide') + ' -congestion_iterations ' +
        str(request['config']['GRT_OVERFLOW_ITERS']) + ' -verbose', out)
    tcl(design, 'write_global_route_segments ' + quote(out / 'selected.segments'), out)
    extraction = extract_selected_guides(out / 'raw-export.guide', out / 'selected.segments',
        request['source_guide'], selected, out / 'selected.guide', out / 'embedded-before.guide')
    exact_old_cells(before, snapshot(design.getBlock()))
    write(out / 'selection.json', {'selected_nets': selected, 'guide_sha256': sha(out / 'selected.guide'),
        'segments_sha256': sha(out / 'selected.segments'), 'input_odb_sha256': sha(route_db),
        'no_guide_import': True, 'all_cells_unchanged': True, 'extraction': extraction})


def configure_routes(tech, design, config, corner, output, guide, *, setup_rc=True):
    """Copy inherited RC/layer setup, then import guides without full GRT."""
    run = lambda c: tcl(design, c, output)
    if setup_rc:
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
    if guide is not None:
        tcl(design, 'read_guides ' + quote(guide), output)
