"""Replaceable measurement-v1 adapter; retain the I6B parser and coverage rules.

Input: an already loaded design with existing GRT routes, a writable output,
the frozen target list and normalized live net names. Output: values for EVERY
target, bool or null, plus raw reports and route invariance. No route search.
Changing this implementation or its interface requires a new sealed pre-spec.
"""
from pathlib import Path
from fix4_i7b_common import (METER, read, write, sha, require, utc, digest_object,
    parse_geometry, parse_antenna_report, measurements_for_targets, snapshot)


def measure(design, output, targets, existing):
    from insert_t052 import tcl, quote, topology
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    block = design.getBlock()
    before_cells, before_terms = snapshot(block), topology(block)
    require(not any(n.getWire() for n in block.getNets() if not n.isSpecial()),
            'Mixed detailed/global routes are forbidden')
    tcl(design, 'write_global_route_segments ' + quote(output / 'before.segments'), output)
    before = parse_geometry(output / 'before.segments', segments=True)
    tcl(design, 'check_antennas -verbose -report_file ' + quote(output / 'antenna-all.rpt'), output)
    count = tcl(design, 'ant::antenna_violation_count', output).strip()
    require(count.isdigit(), 'Missing antenna engine violation count')
    tcl(design, 'write_global_route_segments ' + quote(output / 'after.segments'), output)
    after = parse_geometry(output / 'after.segments', segments=True)
    require(before == after, 'Antenna checking changed GRT routes')
    require(snapshot(block) == before_cells and topology(block) == before_terms,
            'Antenna checking changed cells/terminals')
    require(not any(n.getWire() for n in block.getNets() if not n.isSpecial()),
            'Antenna temporary wires remain')
    report = parse_antenna_report(output / 'antenna-all.rpt')
    violations = sorted(n for n, r in report.items() if r['violated'] is True)
    require(len(violations) == int(count), 'Antenna raw report/engine count mismatch')
    # Native routes exported from the imported guide (or its incremental repair)
    # are the geometry authority. Missing short-net geometry still yields null.
    values = measurements_for_targets(targets, report, before, existing)
    write(output / 'report-sections.json', report)
    write(output / 'route-invariance.json', {'all_routes_equal': True,
        'all_routes_sha256': digest_object(before), 'temporary_wires_removed': True,
        'cells_sha256': digest_object(before_cells), 'topology_sha256': digest_object(before_terms)})
    result = {'complete': True, 'meter': METER, 'measured_utc': utc(),
        'target_nets': targets, 'targets_sha256': digest_object(targets), 'values': values,
        'live_net_names': sorted(existing), 'all_violating_nets': violations,
        'missing_nets': sorted(n for n, v in values.items() if v is None),
        'violating_nets': sorted(n for n, v in values.items() if v is True),
        'background_violating_nets': sorted(set(violations) - set(targets)),
        'artifacts': {n: sha(output / n) for n in METER['required_artifacts']}}
    write(output / 'measurement.json', result)
    return result


def validate(output, targets):
    output = Path(output)
    m = read(output / 'measurement.json')
    require(m['complete'] is True and m['meter'] == METER and m['target_nets'] == targets and
            m['targets_sha256'] == digest_object(targets), 'Wrong meter/target set')
    require(set(m['artifacts']) == set(METER['required_artifacts']), 'Missing meter artifact')
    for n, expected in m['artifacts'].items():
        require(sha(output / n) == expected, 'Antenna artifact hash mismatch: ' + n)
    before = parse_geometry(output / 'before.segments', segments=True)
    require(before == parse_geometry(output / 'after.segments', segments=True), 'Meter changed routes')
    inv = read(output / 'route-invariance.json')
    require(inv['all_routes_equal'] is True and inv['temporary_wires_removed'] is True and
            inv['all_routes_sha256'] == digest_object(before), 'Bad meter invariance proof')
    parsed = parse_antenna_report(output / 'antenna-all.rpt')
    require(parsed == read(output / 'report-sections.json'), 'Antenna parser drift')
    values = measurements_for_targets(targets, parsed, before, set(m['live_net_names']))
    violations = sorted(n for n, r in parsed.items() if r['violated'] is True)
    require(values == m['values'] and violations == m['all_violating_nets'] and
            m['missing_nets'] == sorted(n for n, v in values.items() if v is None) and
            m['violating_nets'] == sorted(n for n, v in values.items() if v is True) and
            m['background_violating_nets'] == sorted(set(violations) - set(targets)),
            'Meter summary/coverage mismatch')
    return m
