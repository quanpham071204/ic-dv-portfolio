"""Native binding diagnostic and full candidate mutation/STA rehearsal in RAM."""
from pathlib import Path
import traceback

from fix4_i7b_common import require, read, write, sha, norm, SS, parse_geometry, RUNTIME
from insert_t052 import tcl, quote
from repair_eco_i7b import configure_routes
from router_api_i7b import select_nets, empty_report

MODES = ('binding', 'end-to-end')


def describe(value):
    result = {'python_type': type(value).__module__ + '.' + type(value).__name__,
              'repr': repr(value)[:240], 'iterable': False}
    try:
        items = list(value)
        result['count'] = len(items)
        result['sample'] = [norm(x.getName()) if hasattr(x, 'getName') else repr(x) for x in items[:5]]
        result['iterable'] = True
    except TypeError as exc:
        result['iteration_error'] = str(exc)
    return result


def worker(request, mode):
    from openroad import Tech, Design
    require(mode == 'binding' and request['name'] == 'B600-ARE', 'Unregistered probe mode/input')
    out = Path(request['output'])
    out.mkdir(parents=True, exist_ok=True)
    calls, errors = [], []
    def call(label, operation):
        try:
            value = operation()
            calls.append({'api': label, 'result': describe(value)})
            write(out / 'calls.json', calls)
            print(label + ': ' + str(calls[-1]['result']), flush=True)
            return value
        except Exception as exc:
            errors.append({'api': label, 'error': str(exc), 'traceback': traceback.format_exc()})
            write(out / 'errors.json', errors)
            raise
    try:
        # ODB already contains LEF tech/masters. Deliberately no Liberty, SDC or STA.
        tech = Tech()
        design = Design(tech)
        call('Design.readDb (LEF embedded in sealed ODB)', lambda: design.readDb(request['source_views']['odb']))
        block = design.getBlock()
        gr = call('Design.getGlobalRouter', design.getGlobalRouter)
        cells = {i.getName(): (i.getMaster().getName(), tuple(i.getLocation()),
                 str(i.getOrient()), str(i.getPlacementStatus())) for i in block.getInsts()}
        nets = {norm(n.getName()): n for n in call('dbBlock.getNets', block.getNets)}
        selected = request['plan']['repair_nets']
        if mode == 'binding':
            call('GlobalRouter.clear (fresh)', gr.clear)
            # Opaque STL is expected and recorded, never coerced into an empty list.
            call('GlobalRouter.getDirtyNets', gr.getDirtyNets)
            call('GlobalRouter.getNetsToRoute (empty)', gr.getNetsToRoute)
            call('GlobalRouter.addNetToRoute (RAM only)', lambda: gr.addNetToRoute(nets[selected[0]]))
            call('GlobalRouter.getNetsToRoute (one)', gr.getNetsToRoute)
            call('GlobalRouter.clear (selection not reset by clear)', gr.clear)
            call('GlobalRouter.getNetsToRoute (after clear)', gr.getNetsToRoute)
        require(cells == {i.getName(): (i.getMaster().getName(), tuple(i.getLocation()),
                str(i.getOrient()), str(i.getPlacementStatus())) for i in block.getInsts()}, 'Probe changed cells')
        require(not list(out.rglob('*.odb')), 'Probe wrote an ODB')
        write(out / 'complete.json', {'mode': mode, 'compatibility_complete': True,
              'no_ODB_export': True, 'no_ECO': True, 'no_verdict': True, 'calls': calls})
    finally:
        write(out / 'calls.json', calls)



def end_to_end(request):
    """Execute production mutation AND fresh SS replay in RAM; publish no views.

    The selected child consumes a hashed, transient real checkpoint under /out.
    Successful handoffs delete it; failures retain it for the probe archive.
    All durable requests, logs, guides and reports stay below /out/probe.
    """
    import repair_eco_i7b as are
    from insert_t052 import partition_digest, signal_partition
    from container_exec_i7b import common_request, guard, call_odb
    from fix4_i7b_common import snapshot, diode_guard, guide_blocks
    from container_exec_i3 import _parse_grt_overflow_all
    doc, digest = guard()
    out = Path(request['output'])
    require(out == Path('/out/probe/end-to-end'), 'Wrong end-to-end output')
    mutation = Path('/out/probe/mutation')
    req = common_request(doc, 'B600-ARE', SS, mutation)
    req['probe_ram'] = True
    tech, design, records = are.session(req)
    diode_guard(records, doc['plan'])
    source_native = Path('/prior6/outputs/B600/before.segments')
    require(parse_geometry(mutation / 'source.segments', segments=True) ==
            parse_geometry(source_native, segments=True), 'Probe source routes differ from I6B')
    # This audit/partition comes from the actual mutated RAM design, not a fixture.
    audit = {'instances': {norm(n): v[:4] for n, v in snapshot(design.getBlock()).items()}}
    write(out / 'audit.json', audit)
    ins = read('/prior/outputs/B600/' + are.FINAL + '/insertion.json')
    ins['are_journal'] = records
    ins['final_raw_partition'] = partition_digest(signal_partition(design.getBlock()))
    ins['i7b_parent_sha256'] = digest
    # No final view is exported. STA runs on an independent guarded replay.
    ins['views'] = req['source_views']
    write(out / 'insertion.json', ins)
    write(out / 'mutation-complete.json', {'diodes': records, 'RAM_only': True})
    del design, tech
    import gc
    gc.collect()
    sta = out / 'sta' / SS
    sta_req = common_request(doc, 'B600-ARE', SS, sta)
    sta_req.update({'probe_ram': True, 'records': records, 'phase': 'G40',
        'phase_plan': __import__('container_exec_i4b').phase_plan(),
        'views': req['source_views'], 'state': req['source_views'],
        'insertion_path': str(out / 'insertion.json'), 'audit_path': str(out / 'audit.json'),
        'clk_seg_dir': None})
    call_odb(sta_req, 'sta', 'sta')
    validate_sta(sta, req['source_views']['def'])
    require(read(sta / 'worker.json')['complete'] == are.COMPLETE_MARKER,
            'Incomplete probe STA report writer')
    # Observe R6 overflow and convergence as measurements, never a probe verdict.
    overflow = {}
    for label, dest in (('mutation', mutation), ('STA_SS', sta)):
        overflow[label] = _parse_grt_overflow_all((dest / 'empty-report.log').read_text(), label)
        blocks = guide_blocks(dest / 'selected-route/selected.guide')
        require(set(blocks) == set(doc['plan']['repair_nets']), 'Probe selected guide scope differs')
    require(not list(Path('/out').rglob('*.odb')), 'Probe persisted an ODB')
    write(out / 'complete.json', {'mode': 'end-to-end', 'end_to_end_complete': True,
        'corner': SS, 'diodes': len(records), 'selected_nets': doc['plan']['repair_nets'],
        'mutation_and_STA_replay_routes_equal': True, 'overflow_observed': overflow,
        'post_repair_convergence': read(sta / 'post_repair_convergence.json'),
        'no_persisted_ODB': True, 'no_verdict': True})


def validate_sta(output, def_path):
    """Use existing report parsers/coverage policy; record measurements, no score."""
    import csv
    import math
    import re
    import measure_t052 as m
    output = Path(output)
    worker = read(output / 'worker.json')
    require(worker['complete'] in m.COMPLETE_MARKERS, 'Probe STA incomplete')
    require(all(sha(p) == value for p, value in worker['source_hashes'].items()),
            'Probe STA input/report hash changed')
    comps, nets, terms = m.def_components_and_nets(def_path)
    coverage = m.check_setup_coverage((output / 'coverage.rpt').read_text(), terms,
                                    m.def_conb_nets(comps, terms))
    require(coverage['missing_count'] == 0, 'Probe STA coverage missing')
    timing_slacks = {}
    for name in ['min', 'max', 'checks'] + [n + '-' + d for n in
            ('resetn', 'bank5_launch', 'bank5_capture', 'macro') for d in ('min', 'max')]:
        text = (output / (name + '.rpt')).read_text()
        m.require_single_marker(text, name)
        if name != 'checks':
            require(re.search(r'^\s*Startpoint:', text, re.M) is not None, 'Probe STA empty path group: ' + name)
            timing_slacks[name] = m.slack(output / (name + '.rpt'))
        else:
            m.checks(output / 'checks.rpt', marker='ANY_COMPLETE')
    table = list(csv.DictReader((output / 'leaves.tsv').open(), delimiter='\t'))
    universe = worker['clock_sink_universe']
    require(len(universe) == len(set(universe)) == 3001 and len(table) == 6002 and
            'g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0' in universe, 'Probe clock universe differs')
    for edge in ('rise', 'fall'):
        rows = [r for r in table if r['edge'] == edge]
        require(len(rows) == 3001 and {r['pin'] for r in rows} == set(universe) and
                all(math.isfinite(float(r['latency_ns'])) for r in rows), 'Probe clock coverage/nonfinite')
    ann = (output / 'annotation.rpt').read_text()
    counts = re.findall(r'(?im)^Found (\d+) (?:partially )?unannotated drivers\.', ann)
    unann = {norm(n) for n in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', ann)}
    ctx = read(output / 'annotation-context.json')
    derived = m.annotation_context_from_def(def_path, ann)
    require(len(counts) == 2 and int(counts[1]) == 0 and int(counts[0]) == len(unann) and
            ctx['exempt'] == derived['exempt'] and not unann - set(ctx['exempt']),
            'Probe STA annotation incomplete/invalid')
    write(output / 'probe-integrity.json', {'coverage': coverage, 'annotation_errors': 0,
          'clock_rows': len(table), 'source_hashes_verified': True, 'timing_slacks_ns': timing_slacks, 'no_verdict': True})

def run(doc, digest):
    from container_exec_i7b import common_request
    from runtime_i7b import run_openroad
    from container_exec_i7b import SCRIPT, guard
    from fix4_i7b_common import utc, SOURCE_COMMIT
    import subprocess
    out = Path('/out/probe')
    out.mkdir()
    version = subprocess.check_output(['openroad', '-version'], text=True).strip()
    require(SOURCE_COMMIT[:8] in version, 'Wrong probe OpenROAD: ' + version)
    write(out / 'started.json', {'parent_pre_spec_sha256': digest, 'utc': utc(), 'openroad_version': version})
    for mode in MODES:
        dest = out / mode
        dest.mkdir()
        req = common_request(doc, 'B600-ARE', SS, dest)
        path = dest / 'probe.request.json'
        write(path, req)
        guard()
        run_openroad(SCRIPT, path, dest, 'probe', 'probe-' + mode, sha(path),
            seconds=RUNTIME['probe_binding_timeout_s'] if mode == 'binding' else RUNTIME['probe_worker_timeout_s'])
        require(read(dest / 'complete.json')['compatibility_complete' if mode == 'binding' else 'end_to_end_complete'] is True,
                'Incomplete probe: ' + mode)
    guard()
    require(all(p.name in ('probe', 'host_command.json', 'host_stdout.log', 'host_stderr.log')
                for p in Path('/out').iterdir()), 'Probe wrote outside /out/probe')
    write(out / 'complete.json', {'parent_pre_spec_sha256': digest, 'utc': utc(),
          'openroad_version': version, 'modes': list(MODES), 'compatibility_complete': True,
          'RAM_ECO': True, 'no_persisted_ODB': True, 'no_verdict': True,
          'end_to_end_complete': True, 'corner': SS})
