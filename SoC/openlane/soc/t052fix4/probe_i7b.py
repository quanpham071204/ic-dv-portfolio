"""Native compatibility probe on sealed B600 in RAM; no ECO, ODB export or verdict."""
from pathlib import Path
import traceback

from fix4_i7b_common import require, read, write, sha, norm, SS, parse_geometry, RUNTIME
from insert_t052 import tcl, quote
from repair_eco_i7b import configure_routes
from router_api_i7b import select_nets, empty_report

MODES = ('binding', 'selection', 'reporting')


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
    require(mode in MODES and request['name'] == 'B600-ARE', 'Unregistered probe mode/input')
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
        else:
            call('routing setup (no RC/STA)', lambda: configure_routes(
                tech, design, request['config'], SS, out, None, setup_rc=False))
            if mode == 'selection':
                call('exact Tcl dbNet lookup + grt::add_net_to_route x39',
                     lambda: select_nets(design, nets, selected, out))
                call('set_global_routing_random', lambda: tcl(design,
                     'set_global_routing_random -seed 0 -capacities_perturbation_percentage 0', out))
                call('global_route (selected 39, one search in RAM)', lambda: tcl(design,
                    'global_route -allow_congestion -critical_nets_percentage 0 -guide_file ' +
                    quote(out / 'selected.guide') + ' -congestion_iterations ' +
                    str(request['config']['GRT_OVERFLOW_ITERS']) + ' -verbose', out))
                from fix4_i7b_common import guide_blocks
                require(set(guide_blocks(out / 'selected.guide')) == set(selected), 'Probe guide selection scope differs')
            else:
                call('read_guides (all sealed routes)', lambda: tcl(design,
                     'read_guides ' + quote(request['source_guide']), out))
                call('write_global_route_segments (before clear)', lambda: tcl(design,
                     'write_global_route_segments ' + quote(out / 'before.segments'), out))
                call('GlobalRouter.clear (imported state)', gr.clear)
                call('read_guides (reload all sealed routes)', lambda: tcl(design,
                     'read_guides ' + quote(request['source_guide']), out))
                call('global_route start/end_incremental EMPTY + write_guides + native guard',
                     lambda: empty_report(design, out, request['config']['GRT_OVERFLOW_ITERS']))
            call('write_global_route_segments', lambda: tcl(design,
                 'write_global_route_segments ' + quote(out / 'after.segments'), out))
            after = parse_geometry(out / 'after.segments', segments=True)
            if mode == 'selection':
                require(set(after) == set(selected), 'Probe native selection scope differs')
            else:
                require(after == parse_geometry(out / 'before.segments', segments=True), 'Probe full routes changed')
        require(cells == {i.getName(): (i.getMaster().getName(), tuple(i.getLocation()),
                str(i.getOrient()), str(i.getPlacementStatus())) for i in block.getInsts()}, 'Probe changed cells')
        require(not list(out.rglob('*.odb')), 'Probe wrote an ODB')
        write(out / 'complete.json', {'mode': mode, 'compatibility_complete': True,
              'no_ODB_export': True, 'no_ECO': True, 'no_verdict': True, 'calls': calls})
    finally:
        write(out / 'calls.json', calls)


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
        run_openroad(SCRIPT, path, dest, 'probe', 'probe-' + mode, sha(path), seconds=RUNTIME['probe_worker_timeout_s'])
        require(read(dest / 'complete.json')['compatibility_complete'] is True, 'Incomplete probe: ' + mode)
    guard()
    write(out / 'complete.json', {'parent_pre_spec_sha256': digest, 'utc': utc(),
          'openroad_version': version, 'modes': list(MODES), 'compatibility_complete': True,
          'no_ECO': True, 'no_ODB_export': True, 'no_verdict': True})
