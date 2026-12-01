#!/usr/bin/env python3
"""Guarded H-B worker: K1 -> real steps 37/38/39; then two fixed data ECOs."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from fix4_i4b_common import (CORNERS, STEPS, antenna_count, guarded_spec, read,
                             require, sha, snapshot, validate_mapping, verify_files,
                             verify_seal, verify_control_seal, views, write)
from container_exec_i3 import _parse_grt_overflow_all, _run_openlane_step, _run_or

OUT = Path('/out')
GUARD = Path('/guard/pre_spec.json')
INPUT = Path('/scratch_in')
SCRIPT = Path('/work/openlane/soc/t052fix4/container_exec_i4b.py')
STEP_CONFIG_SOURCE = Path('/t042d/resolved.json')


def guard():
    parent_sha = os.environ['I4B_PRE_SPEC_SHA256']
    doc = guarded_spec(GUARD, parent_sha)
    require(doc['registration_mode'] == 'execution', 'Dry-run preview cannot authorize EDA')
    verify_files(doc['files'], container=True)
    return doc, parent_sha


def derived_guard():
    doc, parent_sha = guard()
    seal = verify_control_seal(INPUT / 'k1_39', doc, parent_sha)
    path = INPUT / 'worker_pre_spec.json'
    worker_sha = path.with_suffix('.sha256').read_text().split()[0]
    worker = guarded_spec(path, worker_sha)
    require(worker['parent_pre_spec_sha256'] == parent_sha, 'Worker parent mismatch')
    require(worker['k1_39_seal_sha256'] == sha(INPUT / 'k1_39/seal.json'), 'Worker seal mismatch')
    require(worker['variants'] == doc['variants'], 'Worker variants differ from pre-registration')
    require(worker['k1_base']['soc_top_odb_sha256'] == seal['files']['frozen/soc_top.odb'],
            'Worker K1_39 ODB mismatch')
    require(worker['k1_base']['clock_clone_spec_sha256'] == seal['files']['clock_clone_spec.json'],
            'Worker clone-spec mismatch')
    os.environ['I4B_WORKER_SHA256'] = worker_sha
    return doc, worker_sha


def call_odb(request, mode, label):
    guard()
    output = Path(request['output'])
    require(output.is_relative_to(OUT) and output != OUT, 'Output must stay below /out')
    output.mkdir(parents=True, exist_ok=True)
    request_path = output / (label + '.request.json')
    write(request_path, request)
    _run_or(SCRIPT, request_path, output, label, extra_args=('--odb-mode', mode),
            extra_env={'I4B_REQUEST_SHA256': sha(request_path)})
    guard()


def phase_plan():
    plan = read('/work/reports/m6-l2/soc-T052/plan.json')['phases']['G40']
    manifest = read('/work/reports/m6-l2/soc-T052/manifest-324.json')
    roots = {row['net'] for row in manifest['nets'] if row['group'] != 'clock'}
    result = {**plan, 'roots': [root for root in plan['roots'] if root in roots]}
    require(len(roots) == len(result['roots']) == 320, 'Expected 320 data roots')
    return result


def config():
    return read(INPUT / 'k1_base/b_c600_request.json')['config']


def step_config():
    cfg = read(STEP_CONFIG_SOURCE)
    runtime = OUT / 'runtime'
    runtime.mkdir(parents=True, exist_ok=True)
    # Config.load validates DESIGN_DIR before starting a step. Also prove that
    # the container UID can write here under the read-only root filesystem.
    write(runtime / 'ready.json', {'design_dir': str(runtime)})
    cfg['DESIGN_DIR'] = str(runtime)
    cfg['CTS_CLK_MAX_WIRE_LENGTH'] = 600
    from openlane.flows.classic import Classic
    gates = Classic.gating_config_vars.get('Odb.HeuristicDiodeInsertion', [])
    require(gates and all(not cfg.get(key) for key in gates), 'Heuristic diode step must stay OFF')
    write(OUT / 'step_config.json', cfg)
    return cfg


def mapped_root_nets(block, mapping):
    """Resolve the mapper's normalized names to unique live OpenDB objects."""
    from insert_t052 import norm
    index = {}
    for net in block.getNets():
        if net.isSpecial() or str(net.getSigType()) in ('POWER', 'GROUND'):
            continue
        name = norm(net.getName())
        require(name not in index, 'Ambiguous normalized ODB net: ' + name)
        index[name] = net
    result = []
    for row in mapping:
        name = row['branch']
        net = index.get(name)
        require(net is not None, f'Mapped root disappeared: anchor={row["anchor"]} branch={name}')
        result.append(net)
    return result


def snapshot_read_current(state_path, destination):
    """Run only the standard read_current_odb prologue, through OpenLane's API."""
    from openlane.steps.openroad import GlobalRouting

    class ReadSnapshot(GlobalRouting):
        id = 'T052.ReadCurrentODBSnapshot'
        outputs = []

        def get_script_path(self):
            return str(HERE / 'read_snapshot_i4b.tcl')

    guard()
    cfg = step_config()
    # OpenLane 2.3.10 Step.load accepts a config path or Config, not a plain dict.
    allowed = {v.name for v in ReadSnapshot.get_all_config_variables()}
    filtered = {key: value for key, value in cfg.items() if key in allowed}
    filtered_path = destination.parent / 'read_snapshot_config.json'
    write(filtered_path, filtered)
    instance = ReadSnapshot.load(str(filtered_path), str(state_path), pdk_root=cfg['PDK_ROOT'])
    instance.start(step_dir=str(destination))
    guard()
    raw = read(destination.parent / 'remap/placement.json')
    observed = {}
    for line in (destination / 'placement.tsv').read_text().splitlines():
        name, master, x, y, orient, status, dont_touch = line.split('\t')
        require(name not in observed and dont_touch in ('0', '1'), 'Invalid runtime placement row')
        observed[name] = [master, [int(x), int(y)], orient, status, bool(int(dont_touch))]
    write(destination / 'comparison.json', {'pass': observed == raw,
          'instance_count': len(raw), 'source_odb_sha256': sha(read(state_path)['odb'])})
    require(observed == raw, 'Placement changed on read_current_odb')


def odb_remap(request):
    """Rebuild mapping, geometry, occupancy and pin/diode loads from this ODB."""
    from insert_t052 import (bbox, contracted, load_design, map_by_functional_sinks,
                             norm, partition_digest, quote, signal_partition, tcl)
    cfg, output = request['config'], Path(request['output'])
    tech, design = load_design(request['state'], cfg, output, ('nom_ss_100C_1v60',))
    block = design.getBlock()
    manifest = read('/work/reports/m6-l2/soc-T052/manifest-324.json')
    manifest['nets'] = [r for r in manifest['nets'] if r['group'] != 'clock']
    mapping = map_by_functional_sinks(block, manifest)
    validate_mapping(mapping, mapping)
    if request.get('before_mapping'):
        validate_mapping(read(request['before_mapping']), mapping)
    write(output / 'mapping.json', mapping)
    write(output / 'placement.json', snapshot(block))
    write(output / 'occupancy.json', {i.getName(): bbox(i.getBBox()) for i in block.getInsts()})
    write(output / 'original_masters.json', {i.getName(): i.getMaster().getName() for i in block.getInsts()})
    nets = mapped_root_nets(block, mapping)
    write(output / 'root_net_names.json', [
        {'anchor': row['anchor'], 'branch': row['branch'], 'odb_name': net.getName()}
        for row, net in zip(mapping, nets)])
    from dryrun_t052 import configure_grt
    configure_grt(tech, design, cfg, 'nom_ss_100C_1v60', output)
    caps = []
    from fix4_i4b_common import number
    for row, net in zip(mapping, nets):
        # OpenSTA uses the normalized spelling; OpenDB retains DEF escapes.
        value = tcl(design, 'set n [get_nets -quiet ' + quote(row['branch']) + ']; '
                    'if {[llength $n] != 1} {error {Missing/ambiguous STA root net}}; '
                    'set c [sta::find_corner nom_ss_100C_1v60]; '
                    'expr {[$n pin_capacitance $c max]*1e12}', output)
        cap = number(float(value), row['anchor'] + ' pin cap')
        require(cap >= 0, 'Negative pin cap')
        diodes = [{'instance': t.getInst().getName(), 'master': t.getInst().getMaster().getName(),
                   'pin': t.getMTerm().getName()} for t in net.getITerms()
                  if '__diode_' in t.getInst().getMaster().getName()]
        caps.append({'anchor': row['anchor'], 'branch': row['branch'],
                     'pin_including_diode_pf': cap, 'diodes': diodes})
    write(output / 'root_loads.json', caps)
    require(len(caps) == 320, 'Missing live root load')
    clone = read(INPUT / 'k1_base/clock_clone_spec.json')
    for cell in clone['cells']:
        inst = block.findInst(cell['instance'])
        require(inst is not None and inst.getMaster().getName() == cell['master'],
                'Clock clone missing or master changed')
        cell['location'] = {'x': inst.getLocation()[0], 'y': inst.getLocation()[1],
                            'orient': str(inst.getOrient()), 'bbox': bbox(inst.getBBox()),
                            'placement_status': str(inst.getPlacementStatus())}
    write(output / 'clock_clone_spec.json', clone)
    write(output / 'partition.json', partition_digest(signal_partition(block)))
    # This digest retains all data logic and contracts only the registered clock ECO.
    write(output / 'clock_contracted_partition.json',
          partition_digest(contracted(block, [c['instance'] for c in clone['cells']])))


def audit(state, destination):
    call_odb({'mode': 'audit', 'phase': 'G40', 'phase_plan': phase_plan(),
              'config': config(), 'state': state, 'output': str(destination)}, 'audit', 'audit')


def standard_step(step_id, state, output):
    require(step_id in STEPS, 'Unregistered H-B step')
    require(not output.exists(), f'Refuse to overwrite standard step: {output}')
    guard()
    result = _run_openlane_step(step_id, OUT / 'step_config.json', state, output)
    guard()
    return result


def measure_grt_antennas(state_path, destination):
    """Use the standard antenna parser with a routing-aware, read-only script.

    Full-chip GRT may reroute clocks (L71). Its in-memory design is discarded;
    neither its routes nor its ODB are passed to incremental STA replay.
    """
    from openlane.steps.openroad import CheckAntennas, GlobalRouting

    class GRTAntennas(CheckAntennas):
        id = 'T052.CheckGRTAntennas'
        config_vars = GlobalRouting.config_vars
        outputs = []

        def get_script_path(self):
            return str(HERE / 'check_grt_antennas_i4b.tcl')

    require(not destination.exists(), 'Refuse to overwrite antenna measurement')
    guard()
    before = read(state_path)
    sources = {key: sha(before[key]) for key in views(destination)}
    cfg = step_config()
    allowed = {v.name for v in GRTAntennas.get_all_config_variables()}
    config_path = destination.parent / 'grt_antenna_config.json'
    write(config_path, {key: value for key, value in cfg.items() if key in allowed})
    step = GRTAntennas.load(str(config_path), str(state_path), pdk_root=cfg['PDK_ROOT'])
    step.start(step_dir=str(destination))
    path = destination / 'state_out.json'
    after = read(path)
    # State.load expands absent formats to null; compare all populated views.
    require({k: v for k, v in after.items() if k != 'metrics' and v is not None} ==
            {k: v for k, v in before.items() if k != 'metrics' and v is not None},
            'Antenna step changed design views')
    require(sources == {key: sha(before[key]) for key in sources}, 'Antenna step overwrote input views')
    require(not list(destination.rglob('*.odb')), 'Antenna step must not export an ODB')
    evidence = ('after_grt.guide', 'reports/antenna.rpt', 'reports/antenna_summary.rpt')
    require((destination / evidence[0]).stat().st_size > 0, 'Missing auxiliary GRT guide')
    measurement = {'level': 'GRT', 'routing': 'full_chip_auxiliary', 'step_id': GRTAntennas.id,
          'antenna_count': antenna_count(after), 'source_view_sha256': sources,
          'input_views_unchanged': True, 'exports_design_views': False,
          'used_for_sta_clock': False, 'replaces_post_DRT_check': False,
          'artifacts': {name: sha(destination / name) for name in evidence}}
    write(destination / 'measurement.json', measurement)
    guard()
    return measurement


def measure_control(state, clone):
    overflow = {}
    for corner in CORNERS:
        dest = OUT / 'sta' / corner
        call_odb({'mode': 'sta', 'phase': 'G40', 'phase_plan': phase_plan(),
                  'config': config(), 'state': state, 'output': str(dest), 'corner': corner,
                  'parasitics': 'GRT', 'spef': None}, 'sta', 'sta')
        overflow[corner] = _parse_grt_overflow_all((dest / 'sta.stdout.log').read_text(), corner)
    dest = OUT / 'clock_segments_ss'
    dest.mkdir(exist_ok=True)
    ref = dest / 'clock_ref.json'
    write(ref, {'parent_nets': clone['parent_nets'], 'buffers': [
        {'instance': c['instance'], 'root_group': c['root_group'], 'role': c['role'],
         'output_net': c['child_net']} for c in clone['cells']]})
    call_odb({'state': state, 'config': config(), 'output': str(dest),
              'insertion_path': str(ref)}, 'clock-segments', 'clock_seg')
    return overflow


def k1_39():
    doc, parent_sha = guard()
    step_config()
    state = {**views(INPUT / 'k1_base'), 'metrics': {},
             'json_h': '/t042d/01-yosys-jsonheader/soc_top.h.json',
             'vh': '/t042d/24-odb-writeverilogheader/soc_top.vh'}
    write(OUT / 'state_k1.json', state)
    initial = OUT / 'initial/remap'
    call_odb({'state': state, 'config': config(), 'output': str(initial),
              'before_mapping': '/scratch_in/k1_mapping_registered.json'}, 'remap', 'remap')
    snapshot_read_current(OUT / 'state_k1.json', OUT / 'initial/read-current-odb')
    # Real audit provenance: these are existing registered K1 clock cells, no data ECO.
    clone = read(INPUT / 'k1_base/clock_clone_spec.json')
    insertion_dir = OUT / '40-soc-insertchannelwaypoints'
    insertion_dir.mkdir()
    write(insertion_dir / 'insertion.json', {
        'complete': 'T052_COMPLETE', 'provenance_kind': 'K1_control_no_data_ECO',
        'original_masters': read(initial / 'original_masters.json'),
        'buffers': [{'instance': c['instance'], 'root_group': c['root_group'],
                     'role': c['role'], 'input_net': c['parent_net'], 'output_net': c['child_net']}
                    for c in clone['cells']], 'swaps': [],
        'mapping': read(initial / 'mapping.json')})
    audit(state, OUT / 'audits/k1-read')
    path = OUT / 'state_k1.json'
    executed = []
    step_overflow = {}
    for ordinal, step in zip((37, 38, 39), STEPS):
        dest = OUT / f'{ordinal}-{step.lower().replace(".", "-")}'
        path = standard_step(step, path, dest)
        if ordinal in (38, 39):
            logs = [p for p in dest.rglob('*.log')
                    if '[INFO GRT-0096] Final congestion report:' in p.read_text(errors='replace')]
            require(logs, f'Missing standard step {ordinal} congestion measurement')
            step_overflow[str(ordinal)] = max(_parse_grt_overflow_all(p.read_text(), str(p)) for p in logs)
        state = read(path)
        audit(state, OUT / 'audits' / str(ordinal))
        executed.append({'ordinal': ordinal, 'id': step, 'state': str(path)})
    final = OUT / 'final/remap'
    call_odb({'state': state, 'config': config(), 'output': str(final),
              'before_mapping': str(initial / 'mapping.json')}, 'remap', 'remap')
    snapshot_read_current(path, OUT / 'final/read-current-odb')
    frozen = OUT / 'frozen'
    call_odb({'state': state, 'config': config(), 'output': str(frozen)}, 'export', 'export')
    final_views = views(frozen)
    overflow = measure_control(final_views, clone)
    antenna = antenna_count(state)
    guard()
    write(OUT / 'job_done.json', {'complete': True, 'variant_id': 'K1_39',
          'parent_pre_spec_sha256': parent_sha, 'executed_steps': executed,
          'antenna_count': antenna, 'grt_overflow_by_corner': overflow,
          'grt_overflow_standard_steps': step_overflow,
          'final_views_dir': 'frozen'})


def candidate(variant):
    doc, worker_sha = derived_guard()
    step_config()
    opts = doc['variants'][variant]
    state = views(INPUT / 'k1_39/frozen')
    base = {'phase': 'G40', 'phase_plan': phase_plan(), 'config': config(),
            'fix4_options': opts, 'expected_pre_spec_sha256': worker_sha,
            'pre_spec_path': '/scratch_in/worker_pre_spec.json',
            'pre_spec_sha_path': '/scratch_in/worker_pre_spec.sha256',
            'pre_spec_env_key': 'I4B_WORKER_SHA256'}
    dest = OUT / '40-soc-insertchannelwaypoints'
    call_odb({**base, 'state': state, 'output': str(dest)}, 'insert', 'insert')
    ins = read(dest / 'insertion.json')
    require(ins['mapping'] == read(INPUT / 'k1_39/final/remap/mapping.json'), 'Insertion mapping drift')
    write(OUT / 'state_insert.json', {**ins['views'], 'metrics': {}})
    # Antenna routing lives only in this auxiliary process, never in the STA ODB.
    antenna = measure_grt_antennas(OUT / 'state_insert.json', OUT / 'check-antennas')
    aud = OUT / 'audits/openroad-resizertimingpostgrt'
    audit(ins['views'], aud)
    overflow = {}
    for corner in CORNERS:
        dest_sta = OUT / 'sta' / corner
        call_odb({**base, 'k1_state': state, 'state': ins['views'], 'views': ins['views'],
                  'corner': corner, 'output': str(dest_sta), 'insertion_path': str(dest / 'insertion.json'),
                  'audit_path': str(aud / 'worker.json'),
                  'clk_seg_dir': '/out/clock_segments_ss' if corner == CORNERS[1] else None},
                 'sta-incremental', 'sta')
        overflow[corner] = _parse_grt_overflow_all((dest_sta / 'sta.stdout.log').read_text(), corner)
    clone = read(INPUT / 'k1_base/clock_clone_spec.json')
    call_odb({'state': ins['views'], 'config': config(), 'output': '/out/d36_equiv_check',
              'contract_instances': [b['instance'] for b in ins['buffers']] + [c['instance'] for c in clone['cells']],
              'original_masters': read(INPUT / 'k1_39/initial/remap/original_masters.json'),
              'auto_collect_post_std': True, 'g40_buffers_count': len(ins['buffers']),
              'k1_cells_count': len(clone['cells'])}, 'd36-equivalence', 'd36_equiv')
    derived_guard()
    write(OUT / 'job_done.json', {'complete': True, 'variant_id': variant,
          'pre_spec_sha256': worker_sha, 'parent_pre_spec_sha256': os.environ['I4B_PRE_SPEC_SHA256'],
          'variant_spec': opts, 'buffers': len(ins['buffers']), 'swaps': len(ins['swaps']),
          'pass2_converged': ins['pass2_converged'], 'pass2_rounds': ins['pass2_rounds'],
          'final_views_dir': '40-soc-insertchannelwaypoints', 'antenna_count': antenna['antenna_count'],
          'antenna_measurement': antenna, 'sta_clock_routing': 'K1_39_incremental_eco_replay',
          'grt_overflow_by_corner': overflow, 'grt_overflow_max': max(overflow.values())})


def odb_dispatch(mode, request):
    guard()
    if mode in ('insert', 'sta-incremental', 'pin-access'):
        derived_guard()
        import insert_fix4_i4b as worker
        {'insert': worker.mutate_i4, 'sta-incremental': worker.sta_incremental_worker,
         'pin-access': worker.pin_access_check_worker}[mode](request)
    elif mode == 'remap':
        odb_remap(request)
    elif mode == 'export':
        from insert_t052 import load_design, export_views
        _, design = load_design(request['state'], request['config'], Path(request['output']))
        export_views(design, request['state'], request['output'])
    elif mode in ('audit', 'sta'):
        from dryrun_t052 import runtime_worker
        runtime_worker(request)
    elif mode == 'clock-segments':
        from clock_clone_worker import measure_segments_worker
        measure_segments_worker(request)
    elif mode == 'd36-equivalence':
        from container_exec_i3 import _d36_equiv_check
        _d36_equiv_check(Path(os.environ['T052_REQUEST']))
    else:
        raise ValueError(f'Unknown ODB mode: {mode}')
    guard()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('k1-39', 'b600', 'b560', 'pin-b600', 'pin-b560'))
    parser.add_argument('--odb-mode')
    args = parser.parse_args()
    guard()
    if args.odb_mode:
        path = Path(os.environ['T052_REQUEST'])
        require(sha(path) == os.environ['I4B_REQUEST_SHA256'], 'ODB request SHA mismatch')
        odb_dispatch(args.odb_mode, read(path))
    elif args.stage == 'k1-39':
        k1_39()
    elif args.stage in ('b600', 'b560'):
        candidate(args.stage.upper())
    elif args.stage in ('pin-b600', 'pin-b560'):
        derived_guard()
        variant = args.stage.removeprefix('pin-').upper()
        call_odb({'odb_path': '/candidate/40-soc-insertchannelwaypoints/soc_top.odb',
                  'insertion_path': '/candidate/40-soc-insertchannelwaypoints/insertion.json',
                  'output': '/out/pin-access', 'label': variant}, 'pin-access', 'pin_access')
    else:
        parser.error('--stage or --odb-mode is required')


if __name__ == '__main__':
    main()
