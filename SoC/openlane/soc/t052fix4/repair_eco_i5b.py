"""Explicit net-scoped diode insertion and incremental STA replay for I5B.

The replay below is copied from the immutable I4B function, adding only the
insert_diode journal operation and a fresh post-repair data-long convergence
measurement. No native global repair or placement optimization is invoked.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import re
from fix4_i5b_common import (DIODE, FINAL, POLICY, read, write, sha, require, views)
from fix4_i4b_common import snapshot
from insert_t052 import (COMPLETE_MARKER, bbox, contracted, export_views, insert_buffer,
    load_design, norm, partition_digest, quote, refresh_buffer_records, signal_partition,
    tcl, terminal_index, point)
from measure_t052 import grt_guide_wire_um
from insert_fix4_i2 import ParamHaloSiteIndex
from insert_fix4_i4b import (enforce_prespec, evaluate_post_final_check,
                            _query_dl_slews_in_design_strict)
from dryrun_t052 import (annotation_context, configure_grt, segment_observations,
                        sta_target_groups, sta_worker_source_hashes, walk_paths)


def insert_diode(db, block, event):
    """Apply the same checked operation during mutation and every STA replay."""
    import odb
    require(event['master'] == DIODE and event['producer'] == 'registered_eco_repair_i5b',
            'Unregistered diode operation')
    require(re.fullmatch(r'T052_buf_\d+_out', event['net']), 'Diode outside ECO output')
    net = block.findNet(event['net'])
    master = db.findMaster(DIODE)
    require(net is not None and master is not None and not list(net.getBTerms()), 'Invalid diode target/master')
    require(str(net.getSigType()) == 'SIGNAL' and not net.isSpecial(), 'Diode target is not a data signal')
    require(block.findInst(event['instance']) is None, 'Duplicate diode instance')
    signals = [t for t in master.getMTerms() if str(t.getSigType()) not in ('POWER', 'GROUND')]
    require(len(signals) == 1 and signals[0].getName() == 'DIODE'
            and str(signals[0].getIoType()) == 'INPUT', 'Unexpected diode terminal schema')
    inst = odb.dbInst.create(block, master, event['instance'])
    site = event['site']
    inst.setOrient(site['orient'])
    inst.setLocation(site['x'], site['y'])
    inst.setPlacementStatus('FIRM')
    require(bbox(inst.getBBox()) == site['bbox'], 'Diode bbox differs from selected row site')
    locked = net.isDoNotTouch()
    try:
        net.setDoNotTouch(False)
        inst.findITerm('DIODE').connect(net)
        for pin, supply in [('VPWR', 'VPWR'), ('VPB', 'VPWR'), ('VGND', 'VGND'), ('VNB', 'VGND')]:
            term, power = inst.findITerm(pin), block.findNet(supply)
            require(term is not None and power is not None, 'Missing diode supply ' + pin)
            term.connect(power)
            require(term.getNet().getName() == supply, 'Diode PG connection failed')
        require(inst.findITerm('DIODE').getNet().getName() == event['net'], 'Diode connection failed')
    finally:
        net.setDoNotTouch(locked)
    return inst, net


def repair(request):
    out = Path(request['output'])
    out.mkdir(parents=True, exist_ok=True)
    plan = request['variant_plan']
    require(plan['repair'] == POLICY and sha(request['state']['odb']) == plan['source_odb_sha256'],
            'Repair input/policy mismatch')
    tech, design = load_design(request['state'], request['config'], out, ('nom_ss_100C_1v60',))
    block, db = design.getBlock(), tech.getDB()
    before = snapshot(block)
    before_terms = {pin: t.getNet().getName() if t.getNet() else None for pin, t in terminal_index(block).items()}
    raw_before = partition_digest(signal_partition(block))
    ins = read(request['insertion_path'])
    require(raw_before == ins['final_raw_partition'], 'Source insertion/ODB partition mismatch')
    index = ParamHaloSiteIndex(block, POLICY['macro_halo_um'])
    master = db.findMaster(DIODE)
    require(master is not None, 'diode_2 missing in PDK')
    records = []
    for net_name in plan['target_nets']:
        require(re.fullmatch(r'T052_buf_\d+_out', net_name), 'Unapproved target net')
        net = block.findNet(net_name)
        require(net is not None and str(net.getSigType()) == 'SIGNAL', 'Target is not data SIGNAL')
        drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
        require(len(drivers) == 1 and drivers[0].getInst().getName().startswith('T052_buf_'),
                'Target is not driven by ECO buffer')
        loads = sorted((t for t in net.getITerms() if str(t.getIoType()) == 'INPUT'
                        and str(t.getSigType()) not in ('POWER', 'GROUND')
                        and '__diode_' not in t.getInst().getMaster().getName()),
                        key=lambda t: norm(t.getInst().getName() + '/' + t.getMTerm().getName()))
        require(loads, 'No functional load on ECO net')
        for load in loads:
            anchor = point(load)
            sink = norm(load.getInst().getName() + '/' + load.getMTerm().getName())
            for _ in range(POLICY['diodes_per_functional_sink']):
                require(len(records) < POLICY['max_diodes'], 'Diode bound exceeded')
                site = index.select_site_exact(master, anchor, radius_um=POLICY['site_radius_um'])
                event = {'op': 'insert_diode', 'stage': 'i5b_antenna_repair',
                    'instance': 'T052_AR_diode_' + str(len(records) + 1), 'master': DIODE,
                    'net': net_name, 'sink': sink, 'site': site, 'producer': 'registered_eco_repair_i5b'}
                inst, _net = insert_diode(db, block, event)
                pin_pt = point(inst.findITerm('DIODE'))
                distance = (abs(pin_pt[0] - anchor[0]) + abs(pin_pt[1] - anchor[1])) / index.units
                require(distance <= POLICY['max_pin_manhattan_um'], 'Diode too far from functional sink')
                event['pin_manhattan_um'] = distance
                index.update_inst(inst.getName(), bbox(inst.getBBox()))
                records.append(event)
    after = snapshot(block)
    require(all(after.get(k) == v for k, v in before.items()), 'Repair changed an existing cell')
    require(set(after) - set(before) == {r['instance'] for r in records}, 'Unexpected added cell')
    after_terms = terminal_index(block)
    require(all((after_terms[p].getNet().getName() if after_terms[p].getNet() else None) == n
                for p, n in before_terms.items()), 'Repair rewired an existing terminal')
    ignored = [r['instance'] for r in records]
    require(partition_digest(contracted(block, [], ignored)) == raw_before,
            'Repair changed functional topology')
    ins['eco_journal'].extend(records)
    ins['final_raw_partition'] = partition_digest(signal_partition(block))
    refresh_buffer_records(block, ins['buffers'])
    for row in ins['buffers']:
        row['load_nets'] = {pin: after_terms[pin].getNet().getName() for pin in row['loads']}
    final = Path('/out') / FINAL
    final.mkdir()
    ins['views'] = export_views(design, request['state'], final)
    ins['i5b_parent_sha256'] = request['parent_sha256']
    ins['i5b_repair_count'] = len(records)
    write(final / 'insertion.json', ins)
    write(out / 'repair.json', {'complete': COMPLETE_MARKER, 'policy': POLICY, 'diodes': records,
        'existing_cells_unchanged': True, 'existing_terminals_unchanged': True,
        'input_odb_sha256': plan['source_odb_sha256'], 'output_odb_sha256': sha(final / 'soc_top.odb'),
        'parent_pre_spec_sha256': request['parent_sha256'], 'raw_before': raw_before,
        'raw_after': ins['final_raw_partition']})


def prepare_replay_guide(journal, control_no_eco, initial_guide, output):
    """The empty control replay must retain its initial full-GRT guide."""
    if journal:
        if initial_guide.is_file():
            initial_guide.unlink()
    else:
        require(control_no_eco is True, 'Empty journal is only legal for C')
        require(initial_guide.is_file() and initial_guide.stat().st_size > 0,
                'Missing no-ECO control guide')
        (output / 'fresh.guide').write_bytes(initial_guide.read_bytes())


def sta_incremental_worker(request: dict):
    """Replay eco_journal per stage using incremental GRT, verify DB identity, run STA."""
    from clock_clone_worker import EXTRA_DATA_SLEW_PINS, _measure_nets_ss
    output = Path(request['output'])
    output.mkdir(parents=True, exist_ok=True)
    opts = dict(request['fix4_options'])
    pre_spec_path = Path(request.get('pre_spec_path', '/scratch_in/i3_pre_spec.json'))
    pre_spec_sha_path = Path(request.get('pre_spec_sha_path', '/scratch_in/i3_pre_spec.sha256'))
    env_key = request.get('pre_spec_env_key', 'I3_PRE_SPEC_SHA256')
    enforce_prespec(
        opts, request['expected_pre_spec_sha256'], odb_path=request['k1_state']['odb'],
        pre_spec_path=pre_spec_path, pre_spec_sha_path=pre_spec_sha_path, env_key=env_key,
    )

    corner = request['corner']
    ins_doc = read(request['insertion_path'])
    aud_doc = read(request['audit_path'])
    cfg = request['config']

    tech, design = load_design(request['k1_state'], cfg, output, [corner])
    init_dir = output / 'init_k1_grt'
    init_dir.mkdir(parents=True, exist_ok=True)
    configure_grt(tech, design, cfg, corner, init_dir)
    init_g = init_dir / 'fresh.guide'
    prepare_replay_guide(ins_doc['eco_journal'], request.get('control_no_eco'), init_g, output)

    block, db = design.getBlock(), tech.getDB()
    terms_idx = terminal_index(block)
    net_by_norm = {norm(n.getName()): n for n in block.getNets()}
    gr = design.getGlobalRouter()
    iters = str(cfg['GRT_OVERFLOW_ITERS'])

    by_stage = defaultdict(list)
    stage_order = []
    for ev in ins_doc['eco_journal']:
        st = ev['stage']
        if st not in by_stage:
            stage_order.append(st)
        by_stage[st].append(ev)

    for s_idx, st in enumerate(stage_order):
        tcl(design, 'global_route -start_incremental', output)
        for ev in by_stage[st]:
            if ev['op'] == 'swap':
                inst = block.findInst(ev['instance'])
                require(inst is not None, 'Replay missing swap inst: ' + ev['instance'])
                rep = db.findMaster(ev['after'])
                require(rep is not None, 'Replay missing swap master: ' + ev['after'])
                dnt = inst.isDoNotTouch()
                try:
                    inst.setDoNotTouch(False)
                    require(inst.swapMaster(rep), 'Replay swapMaster failed: ' + ev['instance'])
                    inst.setOrient(ev['site']['orient'])
                    inst.setLocation(ev['site']['x'], ev['site']['y'])
                    inst.setPlacementStatus('FIRM')
                finally:
                    inst.setDoNotTouch(dnt)
                for it in inst.getITerms():
                    if it.getNet() is not None and not it.getNet().isSpecial():
                        gr.addDirtyNet(it.getNet())
            elif ev['op'] == 'insert_buffer':
                net = net_by_norm[ev['input_net']]
                moved = [terms_idx[lp] for lp in ev['moved_loads']]
                inst, new_net = insert_buffer(db, block, net, moved, ev['master'], ev['site'], ev['serial'])
                require(inst.getName() == ev['instance'] and norm(new_net.getName()) == ev['output_net'], 'Replay buffer mismatch')
                for t in inst.getITerms():
                    terms_idx[norm(inst.getName() + '/' + t.getMTerm().getName())] = t
                net_by_norm[ev['output_net']] = new_net
                gr.addDirtyNet(net)
                gr.addDirtyNet(new_net)
            elif ev['op'] == 'insert_diode':
                _inst, diode_net = insert_diode(db, block, ev)
                gr.addDirtyNet(diode_net)
            else:
                raise ValueError('Unknown eco_journal op: ' + str(ev.get('op')))

        is_last = (s_idx == len(stage_order) - 1)
        gpath = (output / 'fresh.guide') if is_last else (output / f'stage_{st}.guide')
        tcl(design, f'global_route -end_incremental -guide_file {quote(gpath)} -congestion_iterations {iters} -verbose', output)
        require(gpath.is_file() and gpath.stat().st_size > 0, 'Missing incremental guide for ' + st)
        if not is_last:
            gpath.unlink()

    require(partition_digest(signal_partition(block)) == ins_doc['final_raw_partition'], 'Replay raw partition mismatch!')
    replay_insts = {
        norm(i.getName()): [i.getMaster().getName(), list(i.getLocation()), str(i.getOrient()), str(i.getPlacementStatus())]
        for i in block.getInsts()
    }
    aud_insts = {norm(k): v for k, v in aud_doc['instances'].items()}
    require(replay_insts == aud_insts, 'Replay instances state mismatch vs audit worker.json!')

    run = lambda c: tcl(design, c, output)
    run('estimate_parasitics -global_routing')
    if corner == 'nom_ss_100C_1v60' and not request.get('control_no_eco'):
        dl_nets = {norm(r['branch']) for r in ins_doc['mapping'] if r['group'] == 'data_long'}
        dl_nets.update(norm(r['output_net']) for r in ins_doc['buffers'] if r.get('root_group') == 'data_long')
        guide = output / 'fresh.guide'
        lengths = grt_guide_wire_um(guide, dl_nets, dbu_per_um=float(block.getDbUnitsPerMicron()))
        slews = _query_dl_slews_in_design_strict(design, block, corner, dl_nets, output)
        rec, passed = evaluate_post_final_check(dl_nets, guide, lengths, slews,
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
