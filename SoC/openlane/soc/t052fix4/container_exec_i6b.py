#!/usr/bin/env python3
"""Guarded I6B guide-only antenna worker. This file contains no routing operation."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from fix4_i6b_common import (POLICY, SOURCE_COMMIT, SS, registration_guard, read, write,
    sha, require, utc, digest_object, parse_geometry, parse_antenna_report,
    measurements_for_targets, snapshot)
from container_exec_i3 import _run_or

OUT = Path('/out')


def guard():
    digest = os.environ['I6B_PRE_SPEC_SHA256']
    return registration_guard('/guard/pre_spec.json', digest, container=True, execution=True), digest


def measure(request):
    from insert_t052 import load_design, quote, tcl, topology
    doc, parent = guard()
    name = request['name']
    plan = doc['measurements'][name]
    require(request == {'name': name, 'parent_pre_spec_sha256': parent}, 'Unregistered worker request')
    source = plan['container_views']
    guide = Path(plan['container_guide'])
    require({k: sha(v) for k, v in source.items()} == plan['view_sha256'] and
            sha(guide) == plan['guide_sha256'], 'Source ODB/views/guide changed')
    before_views = {k: sha(v) for k, v in source.items()}
    cfg = read('/scratch_in/k1_base/b_c600_request.json')['config']
    write(OUT / 'config.json', cfg)
    _tech, design = load_design(source, cfg, OUT, corners=(SS,))
    block = design.getBlock()
    insts, terms = snapshot(block), topology(block)
    names = [n.getName() for n in block.getNets()]
    from measure_t052 import norm
    existing = {norm(n) for n in names}
    require(len(existing) == len(names), 'Ambiguous normalized live net names')
    require(not any(n.getWire() for n in block.getNets() if not n.isSpecial()),
            'Unexpected detailed wires; refuse mixed detailed/GRT measurement')
    clock_lo = cfg['RT_CLOCK_MIN_LAYER'] or cfg['RT_MIN_LAYER']
    clock_hi = cfg['RT_CLOCK_MAX_LAYER'] or cfg['RT_MAX_LAYER']
    tcl(design, 'set_routing_layers -signal ' + cfg['RT_MIN_LAYER'] + '-' + cfg['RT_MAX_LAYER'] +
        ' -clock ' + clock_lo + '-' + clock_hi, OUT)
    tcl(design, 'set_macro_extension ' + str(cfg['GRT_MACRO_EXTENSION']), OUT)
    tcl(design, 'read_guides ' + quote(guide), OUT)
    # Export native segments on each side of checking, not a new route search.
    tcl(design, 'write_global_route_segments ' + quote(OUT / 'before.segments'), OUT)
    native_before = parse_geometry(OUT / 'before.segments', segments=True)
    imported = parse_geometry(guide)
    tcl(design, 'check_antennas -verbose -report_file ' + quote(OUT / 'antenna-all.rpt'), OUT)
    count = tcl(design, 'ant::antenna_violation_count', OUT)
    require(count.strip().isdigit(), 'Missing antenna violation count')
    tcl(design, 'write_global_route_segments ' + quote(OUT / 'after.segments'), OUT)
    native_after = parse_geometry(OUT / 'after.segments', segments=True)
    require(native_before == native_after, 'CheckAntennas changed native route segments')
    require(snapshot(block) == insts and topology(block) == terms, 'CheckAntennas changed cells/connectivity')
    require(not any(n.getWire() for n in block.getNets() if not n.isSpecial()),
            'Temporary antenna wires were not removed')
    require(before_views == {k: sha(v) for k, v in source.items()} and sha(guide) == plan['guide_sha256'],
            'Source files changed during measurement')
    report = parse_antenna_report(OUT / 'antenna-all.rpt')
    violations = sorted(n for n, r in report.items() if r['violated'] is True)
    require(len(violations) == int(count), 'Report/engine antenna count mismatch')
    targets = plan['target_nets']
    # Native segments are required too: a skipped guide is not a measurement.
    geometry = {n: imported[n] for n in set(imported) & set(native_before)}
    values = measurements_for_targets(targets, report, geometry, existing)
    outside = set(native_before) - set(targets)
    write(OUT / 'route-invariance.json', {
        'all_routes_equal': True, 'outside_target_route_count': len(outside),
        'outside_target_routes_sha256': digest_object({n: native_before[n] for n in sorted(outside)}),
        'all_routes_sha256': digest_object(native_before),
        'cell_snapshot_sha256': digest_object(insts), 'topology_sha256': digest_object(terms),
        'temporary_wires_removed': True, 'source_files_unchanged': True})
    write(OUT / 'report-sections.json', report)
    write(OUT / 'measurement.json', {
        'name': name, 'parent_pre_spec_sha256': parent, 'rules_sha256': doc['rules_sha256'],
        'policy': POLICY, 'source_view_sha256': before_views, 'guide_sha256': plan['guide_sha256'],
        'target_nets': targets, 'targets_sha256': digest_object(targets), 'values': values,
        'missing_nets': sorted(n for n, v in values.items() if v is None),
        'violating_nets': sorted(n for n, v in values.items() if v is True),
        'background_violating_nets': sorted(set(violations) - set(targets)),
        'all_violating_count': len(violations), 'live_net_names': sorted(existing),
        'artifacts': {n: sha(OUT / n) for n in ('config.json', 'antenna-all.rpt', 'report-sections.json',
            'before.segments', 'after.segments', 'route-invariance.json', 'commands.tcl')},
        'measured_utc': utc(), 'complete': True})
    guard()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', choices=('B600', 'B560', 'C'))
    parser.add_argument('--odb-worker', action='store_true')
    args = parser.parse_args()
    doc, digest = guard()
    if args.odb_worker:
        path = Path(os.environ['T052_REQUEST'])
        require(path.parent == OUT and sha(path) == os.environ['I6B_REQUEST_SHA256'], 'Worker request SHA mismatch')
        measure(read(path))
        return
    require(args.name in doc['measurements'], 'Missing registered measurement name')
    version = subprocess.check_output(['openroad', '-version'], text=True).strip()
    require(SOURCE_COMMIT[:8] in version, 'Unexpected OpenROAD commit: ' + version)
    request = OUT / 'measure.request.json'
    write(request, {'name': args.name, 'parent_pre_spec_sha256': digest})
    _run_or(HERE / 'container_exec_i6b.py', request, OUT, 'antenna',
            extra_args=('--odb-worker',), extra_env={'I6B_REQUEST_SHA256': sha(request)})
    guard()
    measurement = read(OUT / 'measurement.json')
    require(measurement['complete'] is True and measurement['parent_pre_spec_sha256'] == digest,
            'Missing/incomplete fresh measurement')
    write(OUT / 'job_done.json', {'complete': True, 'i6b_parent_sha256': digest,
        'name': args.name, 'openroad_version': version, 'measurement_sha256': sha(OUT / 'measurement.json'),
        'finished_utc': utc()})


if __name__ == '__main__':
    main()
