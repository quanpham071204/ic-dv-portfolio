#!/usr/bin/env python3
"""Seven runner-owned T052 modes, with an explicit verified partial-flow tail.

All OpenLane imports are deferred to the container entrypoint. No host execution
of this module can implicitly launch a flow. The source SoCT040 stays unchanged.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys

try:
    from measure_t052 import (read, write, sha, require, norm, PVT, CORNERS,
                              DEFAULT_SERIES, normalize_series, phase_tag, phase_report_dir_name,
                              guard_frozen_series_dir)
except ModuleNotFoundError:
    from measure_t051 import read, write, sha, require, norm, PVT, CORNERS
    DEFAULT_SERIES = 'r3'

    def normalize_series(series=None):
        val = (os.environ.get('T052_SERIES', '') if series is None else str(series)).strip()
        return '' if val.lower() in ('', 'r1', 'none') else val

    def phase_tag(phase, series=None):
        s = normalize_series(series)
        if phase == 'dry':
            return f'dry-T052-{s}' if s else 'dry-T052'
        return f'soc-T052-{phase}-{s}' if s else f'soc-T052-{phase}'

    def phase_report_dir_name(phase, series=None):
        if phase == 'B0':
            return 'B0'
        s = normalize_series(series)
        return f'{phase}-{s}' if s else phase

    def guard_frozen_series_dir(rep_dir, phase, series=None, plan_doc=None):
        return None

from insert_t052 import COMPLETE_MARKER, spef_signal_topology, compare_odb_and_spef_topology

BASE = '/work/openlane/soc/runs/soc-25mhz-T042-d'
ACTIVE = {}
FLOW_CLASS = None


def report_dir():
    """Return the active T052 (or fallback T051) report directory without import-time I/O."""
    for candidate in (Path('/work/reports/m6-l2/soc-T052'), Path('/agy2_soc/reports/m6-l2/soc-T052')):
        if candidate.is_dir():
            return candidate
    return Path('/work/reports/m6-l2/soc-T051')


def source_path(name):
    require(isinstance(name, str), 'Missing source path')
    if name.startswith('SoC/'):
        name = '/work/' + name[4:]
    path = Path(name)
    require(name.startswith(('/work/', '/pdk/')), 'Source outside read-only mounts: '+name)
    require('..' not in path.parts, 'Parent traversal in source path')
    require(any(path.resolve().is_relative_to(root) for root in [Path('/work'), Path('/pdk')]),
            'Source escapes read-only mounts: '+name)
    return path


def container_state(state, state_path, series=None):
    """Resolve C600 /out views against its actual producing step under /work.

    This binding comes from measure.checkpoint36, never a guessed ordinal.
    Other /work and /pdk support views must exist before any flow is started.
    """
    state_path = Path(state_path)
    c600_root = '/work/openlane/soc/runs/' + phase_tag('C600', series)
    def transform(value):
        if isinstance(value, dict):
            return {k: transform(v) for k, v in value.items()}
        if isinstance(value, list):
            return [transform(v) for v in value]
        if isinstance(value, str) and value.startswith('/out/'):
            require(state_path.is_relative_to(Path(c600_root)), 'Unbound inherited /out')
            value = c600_root + '/' + value[5:]
        if isinstance(value, str):
            value = str(source_path(value))
            require(Path(value).is_file(), 'Missing supporting view: '+value)
        return value
    result = transform({k: v for k, v in state.items() if k != 'metrics'})
    for key in ['odb', 'def', 'nl', 'pnl', 'sdc']:
        require(isinstance(result.get(key), str) and Path(result[key]).is_file(), 'Missing initial '+key)
    # No timing/parasitics metrics from a historical run may reach a gate.
    for key in ['spef', 'sdf', 'lib']:
        if key in result:
            result[key] = None
    result['metrics'] = {}
    return result


def initial_state(phase, plan, series=None):
    name = plan['initial_state']
    if phase != 'G40':
        path = source_path(name)
    else:
        require(name == 'C600:checkpoint36', 'G40 needs symbolic C600 checkpoint')
        rep = report_dir()
        c600_dir = rep / phase_report_dir_name('C600', series)
        c600_tag = phase_tag('C600', series)
        measure = read(c600_dir / 'measure.json')
        verdict = read(c600_dir / 'verdict.json')
        seal = read(c600_dir / 'runner-seal.json')
        require(verdict['status'] == 'PASS' and verdict['unknown'] == 0, 'C600 is not PASS')
        path = source_path(measure['checkpoint36'])
        require(path.parent.parent == Path('/work/openlane/soc/runs/' + c600_tag) and
                re.fullmatch(r'\d+-openroad-repairdesignpostgrt', path.parent.name), 'Wrong C600 producing step')
        config = read(path.parent/'config.json')
        require(config['meta']['step'] == 'OpenROAD.RepairDesignPostGRT', 'C600 checkpoint metadata differs')
        for seal_name, expected in seal.items():
            require(sha(source_path(seal_name)) == expected, 'C600 phase seal changed: '+seal_name)
        require(measure['sink_map'] in seal and measure['checkpoint36'] in seal, 'Checkpoint/mapping is unsealed')
    require(path.is_file(), 'Missing initial state')
    return path, container_state(read(path), path, series=series)


def worker_request(state, mode, output, corner=None, parasitics=None, spef=None):
    from openlane.state import DesignFormat
    value = {k: str(state[next(f for f in DesignFormat if f.value.id == k)]) for k in ['odb', 'def', 'nl', 'pnl', 'sdc']}
    return {'mode': mode, 'phase': ACTIVE['phase'], 'phase_plan': ACTIVE['plan'], 'config': ACTIVE['config'],
            'state': value, 'output': str(output), 'corner': corner, 'parasitics': parasitics, 'spef': spef}


def measure_state(state, directory, parasitics):
    from dryrun_t052 import spawn_worker
    corners = ['nom_'+p for p in PVT] if parasitics == 'GRT' else CORNERS
    spefs = None
    if parasitics != 'GRT':
        from openlane.state import DesignFormat
        spefs = state[DesignFormat.SPEF]
        require(spefs and set(spefs) == {'nom_*', 'min_*', 'max_*'}, 'Three fresh sample SPEFs required')
    for corner in corners:
        spef = str(spefs[corner.split('_', 1)[0]+'_*']) if spefs else None
        if spef:
            require(Path(spef).is_relative_to(Path('/out')), 'Sample SPEF borrowed from a source run')
        spawn_worker(worker_request(state, 'sta', Path(directory)/corner, corner, parasitics, spef))


def registered_flow():
    global FLOW_CLASS
    if FLOW_CLASS is not None:
        return FLOW_CLASS
    from openlane.steps import Step
    from openlane.flows import Flow
    from openlane.state import DesignFormat
    from flow_t040 import SoCT040
    formats = {f.value.id: f for f in DesignFormat}

    @Step.factory.register()
    class InsertChannelWaypoints(Step):
        id = 'SoC.InsertChannelWaypoints'
        name = 'Insert Registered Channel Waypoints'
        inputs = [formats[k] for k in ['odb', 'def', 'nl', 'pnl', 'sdc']]
        outputs = inputs + [DesignFormat.SPEF, DesignFormat.SDF, DesignFormat.LIB]

        def run(self, state_in, **kwargs):
            # The pinned enum uses NETLIST/POWERED_NETLIST, whose format IDs
            # are nl/pnl. Runtime introspection in dry checks these identities.
            request = worker_request(state_in, 'insert', self.step_dir)
            spawn_worker_insert(request)
            views = read(Path(self.step_dir)/'views.json')
            from openlane.common import Path as OLPath
            update = {fmt: OLPath(views[fmt.value.id]) for fmt in self.inputs}
            update.update({DesignFormat.SPEF: None, DesignFormat.SDF: None, DesignFormat.LIB: None})
            return update, {}

    @Step.factory.register()
    class STAMidPNR3Corner(Step):
        id = 'SoC.STAMidPNR3Corner'
        name = 'Fresh Nominal GRT TT SS FF STA'
        inputs = InsertChannelWaypoints.inputs
        outputs = []

        def run(self, state_in, **kwargs):
            out_root = Path(ACTIVE.get('out_root', '/out'))
            sub = str(out_root / ('sta' if ACTIVE['phase'] in ['C600', 'G40'] else 'grt-sta'))
            measure_state(state_in, sub, 'GRT')
            return {}, {}

    class FinalSTA(Step):
        id = 'OpenROAD.STAPostPNR'
        name = 'Fresh Topology-Matched RCX Nine-Corner STA'
        inputs = InsertChannelWaypoints.inputs + [DesignFormat.SPEF]
        outputs = []

        def run(self, state_in, **kwargs):
            out_root = Path(ACTIVE.get('out_root', '/out'))
            measure_state(state_in, str(out_root / 'sta'), 'RCX')
            return {}, {}

    @Flow.factory.register()
    class SoCT052(SoCT040):
        # Override the inherited substitutions: the parent's antenna insertion
        # already exists in Steps and must never be applied a second time.
        Substitutions = {'+OpenROAD.RepairDesignPostGRT': InsertChannelWaypoints,
                         'OpenROAD.STAMidPNR-3': STAMidPNR3Corner,
                         'OpenROAD.STAPostPNR': FinalSTA}

        def run(self, initial_state, frm=None, to=None, **kwargs):
            ids = [s.id for s in self.Steps]
            expected = ACTIVE['plan']['step_ids']
            require(frm == expected[0] and to == expected[-1], 'Unregistered flow boundary')
            actual = ids[ids.index(frm):ids.index(to)+1]
            require(actual == expected and not any(re.search('magic|streamout|klayout|netgen|lvs', s, re.I) for s in actual), 'Factory segment differs from frozen plan')
            out_root = Path(ACTIVE.get('out_root', '/out'))
            write(out_root / 'flow-ids.json', {'factory': ids, 'requested': actual})
            # OpenLane's CLI owns its bookkeeping under <out_root>/runtime. Its step
            # outputs go directly in out_root, as required by runner.checkpoint36.
            self.run_dir = str(out_root)
            if ACTIVE.get('startup_probe'):
                require(Path(self.design_dir).resolve() == (out_root / 'runtime').resolve(),
                        'Startup probe design_dir differs from writable runtime directory: ' + str(self.design_dir))
                cts_len = int(self.config['CTS_CLK_MAX_WIRE_LENGTH'])
                expected_cts = ACTIVE['plan']['config_overrides'].get('CTS_CLK_MAX_WIRE_LENGTH')
                if expected_cts is not None:
                    require(cts_len == int(expected_cts), 'Startup probe CTS_CLK_MAX_WIRE_LENGTH mismatch')
                instantiated = [cls(config=self.config, state_in=initial_state) for cls in self.Steps]
                first_step = next(s for s in instantiated if s.id == frm)
                first_step_dir = Path(self.dir_for_step(first_step))
                require(first_step_dir.parent.resolve() == out_root.resolve(),
                        'Startup probe step_dir outside out_root: ' + str(first_step_dir))
                write(out_root / 'startup-probe.json', {
                    'phase': ACTIVE['phase'],
                    'series': ACTIVE.get('series', ''),
                    'cli_parsed': True,
                    'flow_started': True,
                    'design_dir': str(self.design_dir),
                    'run_dir': str(self.run_dir),
                    'first_step_dir': str(first_step_dir),
                    'runtime_dir_exists': (out_root / 'runtime').is_dir(),
                    'cts_clk_max_wire_length': cts_len,
                    'stopped_before_step': frm,
                    'requested_steps': actual,
                    'complete': COMPLETE_MARKER,
                })
                return initial_state, []
            result = super().run(initial_state, frm=frm, to=to, **kwargs)
            finalize_observations(ACTIVE['phase'])
            return result

    FLOW_CLASS = SoCT052
    # Preserve the factory IDs and standard implementations, adding read-only
    # snapshots after the real 38/39/42 steps. Their configs remain unchanged.
    from dryrun_t052 import spawn_worker
    def audited(cls):
        def run(self, state_in, **kwargs):
            views, metrics = cls.run(self, state_in, **kwargs)
            from openlane.state import State
            state = State(state_in, overrides=views)
            out_root = Path(ACTIVE.get('out_root', '/out'))
            spawn_worker(worker_request(state, 'audit', out_root / 'audits' / self.id.lower().replace('.', '-')))
            return views, metrics
        return type(cls.__name__+'T052Audit', (cls,), {'id': cls.id, 'run': run})
    SoCT052.Steps = [audited(s) if s.id in ['OpenROAD.RepairAntennas', 'OpenROAD.ResizerTimingPostGRT',
                                         'SoC.RepairAntennasPostDRT'] else s for s in SoCT052.Steps]
    return SoCT052


def finalize_observations(phase):
    out_root = Path(ACTIVE.get('out_root', '/out'))
    comparisons = {'parent_errors': [], 'flow_id_errors': [], 'inherited_metrics_used': [],
                   'waypoint_audit_errors': [], 'equivalence_errors': []}
    parent = read(out_root / 'initial-state.json')
    comparisons['inherited_metrics_used'].append({'subject': 'initial metrics', 'expected': {}, 'observed': parent['metrics']})
    ids = read(out_root / 'flow-ids.json')['requested']
    comparisons['flow_id_errors'].append({'subject': 'complete requested IDs', 'expected': ACTIVE['plan']['step_ids'], 'observed': ids})
    path, state = initial_state(phase, ACTIVE['plan'], series=ACTIVE.get('series'))
    comparisons['parent_errors'].append({'subject': 'initial ODB', 'expected': sha(state['odb']), 'observed': sha(parent['odb'])})
    hooks = list(out_root.glob('*-soc-insertchannelwaypoints/insertion.json'))
    require(len(hooks) == 1, 'No unique insertion evidence')
    insertion = read(hooks[0])
    comparisons['equivalence_errors'].append({'subject': 'contract noninverting buffers', 'expected': insertion['before_partition'],
                                              'observed': insertion['after_contracted_partition']})
    hashes = {str(hooks[0]): sha(hooks[0]), str(path): sha(path)}
    audits = list((out_root / 'audits').glob('*/worker.json'))
    expected_audits = {s.lower().replace('.', '-') for s in ids if s in [
        'OpenROAD.RepairAntennas', 'OpenROAD.ResizerTimingPostGRT', 'SoC.RepairAntennasPostDRT']}
    require({p.parent.name for p in audits} == expected_audits, 'Missing post-repair audit')
    for audit in audits:
        doc = read(audit)
        require(doc['complete'] == COMPLETE_MARKER, 'Incomplete post-repair audit')
        hashes[str(audit)] = sha(audit)
        for category, rows in doc['comparisons'].items():
            comparisons.setdefault(category, []).extend(rows)
        observed = doc['instances']
        for row in insertion['buffers']:
            wanted = [row['master'], [row['site']['x'], row['site']['y']], row['site']['orient']]
            got = observed.get(row['instance'])
            comparisons['waypoint_audit_errors'].append({'subject': str(audit)+':'+row['instance'], 'expected': wanted,
                                                       'observed': got[:3] if got else None})
            connections = {row['instance']+'/A': row['input_net'], row['instance']+'/X': row['output_net'],
                           **row['load_nets']}
            for pin, net in connections.items():
                comparisons['waypoint_audit_errors'].append({'subject': str(audit)+':'+pin, 'expected': norm(net),
                                                           'observed': doc['terminal_nets'].get(norm(pin))})
        comparisons['equivalence_errors'].append({'subject': str(audit)+':contract noninverting buffers',
            'expected': insertion['before_partition'], 'observed': doc['contracted_partition']})
    if not insertion['buffers']:
        comparisons['waypoint_audit_errors'].append({'subject': 'insertion disabled', 'expected': False, 'observed': ACTIVE['plan']['insertion']})
    # Source hashes include primitive reports, not producer status summaries.
    for p in out_root.rglob('worker.json'):
        doc = read(p)
        hashes[str(p)] = sha(p)
        hashes.update(doc.get('source_hashes', {}))
    if phase in ['QS', 'QU', 'QC']:
        import shutil
        source = out_root / 'sta/max_ss_100C_1v60/segments.json'
        require(source.is_file(), 'No measured sample segments')
        shutil.copyfile(source, out_root / 'segments.json')
    mapping_rows = insertion.get('mapping', [])
    inferred_rows = [
        {
            'anchor': r['anchor'],
            'group': r['group'],
            'manifest_driver': r.get('manifest_driver'),
            'branch': r['branch'],
            'branch_driver': r.get('branch_driver'),
            'resolution': r.get('resolution', 'legacy'),
        }
        for r in mapping_rows if r.get('inferred')
    ]
    branch_mapping = {
        'root_count': len(mapping_rows),
        'resolution_counts': dict(sorted(Counter(r.get('resolution', 'legacy') for r in mapping_rows).items())),
        'inferred_count': len(inferred_rows),
        'inferred_roots': inferred_rows,
    }
    write(out_root / 'observations.json', {'phase': phase, 'comparisons': comparisons,
                                           'branch_mapping': branch_mapping,
                                           'source_hashes': hashes, 'complete': COMPLETE_MARKER})


def spawn_worker_insert(request):
    import subprocess
    output = Path(request['output'])
    require(output.resolve().is_relative_to(Path('/out')), 'Insertion writes outside /out')
    output.mkdir(parents=True, exist_ok=True)
    path = output/'request.json'
    write(path, request)
    env = {**os.environ, 'T052_REQUEST': str(path), 'HOME': '/out', 'TMPDIR': '/out', 'PYTHONDONTWRITEBYTECODE': '1'}
    with (output/'insertion.log').open('w') as log:
        subprocess.run(['openroad', '-exit', '-no_splash', '-python', '/work/openlane/soc/insert_t052.py'],
                       cwd=output, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)


def run_baseline(plan):
    from dryrun_t052 import spawn_worker
    comparisons = {'baseline_mutations': [], 'topology_spef_errors': []}
    hashes = {}
    odb_cache = {}
    spef_cache = {}

    def load_odb_topo(odb_path, tag):
        if odb_path not in odb_cache:
            topo_dir = Path('/out/topology') / tag
            spawn_worker({'mode': 'odb_topology', 'phase': 'BASE', 'output': str(topo_dir), 'state': {'odb': odb_path}})
            topo_file = topo_dir / 'topology.json'
            odb_cache[odb_path] = read(topo_file)
            topo_file.unlink()
            hashes[odb_path] = sha(odb_path)
            hashes[str(topo_dir / 'worker.json')] = sha(topo_dir / 'worker.json')
        return odb_cache[odb_path]

    for request in plan['measurements']:
        path = source_path(request['state'])
        ordinal = path.parent.name.split('-', 1)[0]
        stage = 'd'+ordinal
        source = read(path)
        state = container_state(source, path)
        config = read(path.parent/'config.json')
        # Read-only GRT builds guides/parasitics in RAM, never exports the DB.
        for rc in request['rc']:
            for pvt in PVT:
                corner = rc+'_'+pvt
                spef = None
                extra_immutable = []
                if request['parasitics'] == 'd52-SPEF':
                    require(stage == 'd42', 'SPEF may only annotate d42')
                    rcx_state_path = Path(BASE)/'52-openroad-rcx/state_out.json'
                    rcx_state = read(rcx_state_path)
                    rcx_odb = str(source_path(rcx_state['odb']))
                    spef = str(source_path(rcx_state['spef'][rc+'_*']))
                    d42_topo = load_odb_topo(state['odb'], 'd42')
                    rcx_topo = load_odb_topo(rcx_odb, 'd51-rcx')
                    if spef not in spef_cache:
                        spef_cache[spef] = spef_signal_topology(spef)
                    expected_topo, observed_topo = compare_odb_and_spef_topology(d42_topo, rcx_topo, spef_cache[spef])
                    comparisons['topology_spef_errors'].append({
                        'subject': corner + ' ODB/SPEF signal topology equivalence',
                        'expected': expected_topo,
                        'observed': observed_topo,
                    })
                    extra_immutable = [str(rcx_state_path), rcx_odb]
                out = Path('/out')/stage/'sta'/corner
                before = {p: sha(p) for p in [str(path), state['odb'], state['sdc']] + extra_immutable}
                result = spawn_worker({'mode': 'sta', 'phase': 'BASE', 'output': str(out), 'state': state,
                      'config': config, 'corner': corner, 'parasitics': 'GRT' if spef is None else 'RCX', 'spef': spef})
                hashes.update(result['source_hashes'])
                for p, h in before.items():
                    hashes[p] = h
                    comparisons['baseline_mutations'].append({'subject': p, 'expected': h, 'observed': sha(p)})
    write('/out/observations.json', {'phase': 'BASE', 'comparisons': comparisons, 'source_hashes': hashes, 'complete': COMPLETE_MARKER})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase', choices=['BASE', 'C600', 'QS', 'QU', 'QC', 'G40'], required=True)
    p.add_argument('--series', default=os.environ.get('T052_SERIES', DEFAULT_SERIES))
    p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--startup-probe', action='store_true', help='Validate CLI parse and Flow startup before step 0 without running EDA steps')
    args = p.parse_args()
    out_root = args.output.resolve()
    require(Path('/work').is_dir() and Path('/pdk').is_dir(), 'Runner mounts required')
    if args.startup_probe:
        require(args.phase != 'BASE', 'Startup probe is only for flow phases')
        require(out_root.is_relative_to(Path('/out')) and out_root != Path('/out'), 'Startup probe output must stay inside /out subdir')
        out_root.mkdir(parents=True, exist_ok=True)
    else:
        require(out_root == Path('/out'), 'Runner /out mount required')
    series = normalize_series(args.series)
    plan_doc = read(args.plan)
    guard_frozen_series_dir(report_dir(), args.phase, series, plan_doc=plan_doc)
    plan = plan_doc['phases'][args.phase]
    if args.phase == 'BASE':
        require(plan['mode'] == 'read-only-sta' and plan['step_ids'] == [], 'Wrong BASE mode')
        run_baseline(plan)
        return
    path, state = initial_state(args.phase, plan, series=series)
    runtime_dir = out_root / 'runtime'
    runtime_dir.mkdir(parents=True, exist_ok=True)
    config = read(Path(BASE)/'resolved.json')
    config['meta'] = {'flow': 'SoCT052'}
    config['DESIGN_DIR'] = str(runtime_dir)
    require(plan['config_overrides'] == ({'CTS_CLK_MAX_WIRE_LENGTH': 600} if args.phase in ['C600', 'G40'] else {}), 'Unapproved override')
    config.update(plan['config_overrides'])
    ACTIVE.update(phase=args.phase, plan=plan, config=config, series=series,
                  startup_probe=bool(args.startup_probe), out_root=str(out_root))
    registered_flow()
    write(out_root / 'runtime-config.json', config)
    write(out_root / 'initial-state.json', state)
    # Use the image CLI, without dockerized mode, package download, overwrite,
    # retry or any phase expansion. Every writable path is under out_root.
    from openlane.__main__ import cli
    rc = cli.main(args=['--manual-pdk', '--pdk-root', '/pdk', '--pdk', 'sky130A', '--design-dir', str(runtime_dir),
                        '--run-tag', 'runtime', '--with-initial-state', str(out_root / 'initial-state.json'),
                        '--from', plan['step_ids'][0], '--to', plan['step_ids'][-1], str(out_root / 'runtime-config.json')],
                  standalone_mode=False)
    if rc not in (None, 0):
        sys.exit(int(rc))


if __name__ == '__main__':
    main()
