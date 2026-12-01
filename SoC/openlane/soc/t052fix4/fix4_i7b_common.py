"""I7B ARE contracts. Pure guards shared by host, OpenDB worker and tests."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re

from fix4_i6b_common import (HOME, PRIOR, I5, IMAGE, FINAL, CORNERS, SS, RULES,
    RULES_SHA, SOURCE_COMMIT, CONTROL_SHA, read, write, sha, require, utc,
    digest_object, parse_geometry, parse_antenna_report, measurements_for_targets,
    snapshot)
from fix4_i4b_common import verify_files, views, number
from fix4_i5b_common import DIODE, output_seal, tree_files
from measure_t052 import norm

SCRATCH = HOME / 't052-fix4-I7B-scratch'
I6 = HOME / 't052-fix4-I6B-scratch'
BASE_HEAD = '2aa7d55b7560b665cad3f12872043b0dd586f34e'
RESULTS_SHA = '99717d846ff27609d59e6dc7de73dfa949b2c48318d1eb022a7d6b860fc60160'
V2_SHA = 'efb08d2c8a96bb2eff708e975efc41c05d60a5ca988549e2d5be23499abcc06d'
NAMES = ('C', 'B600-ARE')
# This is an explicit replacement interface, not a runtime plugin selector.
# A future adapter requires a NEW registration binding code, policy and all inputs.
METER = {'interface': 'measure(design, output, targets, existing) -> measurement-v1',
         'id': 'I6B-guide-ratios-v1', 'missing_value': None,
         'missing_is_fail': True, 'route_search': False,
         'required_artifacts': ['antenna-all.rpt', 'before.segments', 'after.segments',
                                'report-sections.json', 'route-invariance.json']}
POLICY = {'method': 'B600_explicit_registered_39_net_ARE', 'master': DIODE,
    'passes': 1, 'diodes_per_reported_gate': 4, 'max_diodes_per_net': 20,
    'max_diodes': 196, 'site_radius_um': 40, 'max_pin_manhattan_um': 40,
    'macro_halo_um': 20, 'move_existing_cells': False, 'resize_existing_cells': False,
    'flip_existing_cells': False, 'dpl': False, 'native_repair_antennas': False,
    'routing': 'fresh_process_selected_39_GRT_then_splice_guides_and_empty_incremental_report',
    'allow_congestion_to_disable_native_expansion_and_DPL': True,
    'accept_overflow': False, 'max_attempts': 1, 'STA_corners': list(CORNERS)}
RUNTIME = {'container_timeout_s': 1800, 'worker_timeout_s': 600,
           'kill_grace_s': 10, 'lock_wait_s': 60,
           'host_watchdog_s': 1890, 'probe_timeout_s': 800,
           'probe_worker_timeout_s': 700, 'probe_binding_timeout_s': 45, 'probe_host_watchdog_s': 880, 'logs': 'direct_file_descriptors_unbuffered_python'}


def derive_plan():
    """Derive all 39 nets and gate anchors from immutable I6B raw evidence."""
    require(sha(I6 / 'results.json') == RESULTS_SHA, 'I6B results SHA changed')
    result = read(I6 / 'results.json')
    # I6B deliberately reports INCOMPLETE because 128 targets have no measurement.
    # That is the baseline being repaired, not a corrupted execution.
    require(not result['errors'] and result['results']['B600']['status'] == 'INCOMPLETE' and
            result['results']['B600']['offline_v3_pass'] is False, 'Invalid I6B run')
    r4 = result['results']['B600']['rules']['R4_prime']
    repair_nets = r4['violating_nets']
    targets = sorted(r4['values'])
    require(repair_nets == sorted(set(repair_nets)) and len(repair_nets) == 39,
            'Expected exact 39 I6B violating nets')
    require(len(targets) == 995 and len(r4['missing_nets']) == 128 and
            all(r4['values'][n] is True for n in repair_nets), 'I6B baseline drift')
    require(sum(bool(re.fullmatch(r'T052_buf_\d+_out', n)) for n in repair_nets) == 22,
            'Expected 22 ECO outputs and 17 checked background nets')
    raw = I6 / 'outputs/B600/antenna-all.rpt'
    # This parsed table is bound by I6B's output/score seals. Parsing every
    # background section again is unnecessary when deriving just 39 anchors.
    parsed = read(I6 / 'outputs/B600/report-sections.json')
    pieces = re.split(r'(?m)^Net:\s+(\S+)\s*$', raw.read_text())
    sections = {norm(k): v for k, v in zip(pieces[1::2], pieces[2::2])}
    gates = {}
    for net in repair_nets:
        require(parsed[net]['violated'] is True, 'I6B raw report/result mismatch')
        pins = sorted({norm(p) for p in re.findall(r'(?m)^\s*Pin:\s+(\S+)\s+\(', sections[net])})
        require(pins, 'Missing preregistered gate anchor')
        gates[net] = pins
    require(sum(map(len, gates.values())) == 49, 'Expected 49 reported gate anchors')
    source = PRIOR / 'outputs/B600'
    guide = source / 'sta' / SS / 'fresh.guide'
    spec = read(I6 / 'registration/pre_spec.json')['measurements']['B600']
    require(targets == spec['target_nets'] and sha(guide) == spec['guide_sha256'],
            'I6B source/target mismatch')
    return {'repair_nets': repair_nets, 'repair_nets_sha256': digest_object(repair_nets),
        'gate_anchors': gates, 'gate_anchors_sha256': digest_object(gates),
        'expected_diodes': 196, 'per_net_diodes': {n: len(gates[n]) * 4 for n in repair_nets},
        'target_nets': targets, 'targets_sha256': digest_object(targets),
        'baseline_missing_nets': r4['missing_nets'], 'I6B_results_sha256': RESULTS_SHA,
        'I6B_raw_report_sha256': sha(raw), 'source_guide_sha256': sha(guide),
        'source_views_sha256': {k: sha(v) for k, v in views(source / FINAL).items()},
        'source_insertion_sha256': sha(source / FINAL / 'insertion.json')}


def registration_guard(path, expected, *, container=False, execution=False):
    path = Path(path)
    require(sha(path) == expected == path.with_suffix('.sha256').read_text().split()[0],
            'I7B pre-spec/sidecar SHA mismatch')
    doc = read(path)
    require(doc['schema'] == 'T052-fix4-I7B-ARE-v1' and doc['base_head'] == BASE_HEAD,
            'Wrong I7B registration')
    require(doc['policy'] == POLICY and doc['meter'] == METER and doc['names'] == list(NAMES),
            'Unregistered policy/meter/variant')
    require(doc.get('runtime') == RUNTIME, 'Unregistered runtime deadlines/logging')
    require(doc['rules_sha256'] == RULES_SHA and doc['v2_rules_sha256'] == V2_SHA,
            'Rules registration changed')
    for name, value in (('v3', RULES_SHA), ('v2', V2_SHA)):
        p = Path('/rules/rules-' + name + '.md') if container else HOME / ('t052-fix4-rules-' + name + '.md')
        require(sha(p) == value, 'Frozen ' + name + ' rule bytes changed')
    if execution:
        require(doc['registration_mode'] == 'execution', 'Preview cannot authorize execution')
    verify_files(doc['files'], container=container)
    if not container:
        verify_files(doc['host_only_files'])
        require(doc['plan'] == derive_plan(), 'Frozen repair/measurement set drift')
    return doc


def exact_old_cells(before, after):
    differences = [{'instance': n, 'before': v, 'after': after.get(n)}
                   for n, v in sorted(before.items()) if after.get(n) != v]
    require(not differences, 'Existing cell changed: ' + str(differences))
    return differences


def diode_guard(records, plan):
    """Require complete provenance, exact count and exact gate scope per net."""
    require(len(records) == len({r['instance'] for r in records}) == plan['expected_diodes']
            <= POLICY['max_diodes'], 'Missing/duplicate/excess diode')
    counts = Counter()
    gates = Counter()
    for r in records:
        require(r['op'] == 'insert_diode' and r['master'] == DIODE and
                r['producer'] == 'registered_eco_repair_i7b' and
                re.fullmatch(r'T052_ARE_diode_\d+', r['instance']), 'Unregistered diode provenance')
        require(r['net'] in plan['repair_nets'] and r['sink'] in plan['gate_anchors'][r['net']],
                'Diode outside preregistered net/gate')
        require(0 <= number(r['pin_manhattan_um'], 'diode distance') <= POLICY['max_pin_manhattan_um'],
                'Diode too far from gate')
        require(r['site']['orient'] in ('R0', 'MX', 'MY', 'R180'), 'Illegal diode orientation')
        counts[r['net']] += 1
        gates[(r['net'], r['sink'])] += 1
    require(dict(counts) == plan['per_net_diodes'] and max(counts.values()) <= POLICY['max_diodes_per_net'],
            'Per-net diode count/scope mismatch')
    require(dict(gates) == {(n, p): POLICY['diodes_per_reported_gate']
            for n, pins in plan['gate_anchors'].items() for p in pins}, 'Per-gate diode count mismatch')


def route_guard(before, after, touched):
    require(set(touched) <= set(before) | set(after), 'Unknown dirty route')
    changed = sorted(n for n in set(before) | set(after) if before.get(n) != after.get(n))
    outside = sorted(set(changed) - set(touched))
    require(not outside, 'Routing changed outside registered repair nets: ' + str(outside))
    return changed


def routing_commands_guard(lines, candidate):
    routes = [s for s in lines if s.startswith('global_route ')]
    require(not any(s.startswith(('repair_', 'detailed_placement', 'detailed_route', 'source '))
                    for s in lines), 'Forbidden native repair/placement/full flow')
    require(len(routes) == 2 and routes[0] == 'global_route -start_incremental' and
            routes[1].startswith('global_route -end_incremental ') and
            '-allow_congestion' in routes[1].split(), 'Unsafe/nonincremental routing command')
    # In attempt 3 BOTH sessions are empty; candidate search occurs only in a
    # separate process with an explicitly nonempty 39-net selection.


def guide_blocks(path):
    """Retain exact bytes of each guide block; reject ambiguity and truncation."""
    blocks, name, body = {}, None, []
    for line in Path(path).read_bytes().decode('utf-8').splitlines(keepends=True):
        token = line.strip()
        if name is None:
            require(token and token not in ('(', ')') and len(token.split()) == 1,
                    'Invalid guide net header')
            name, body = norm(token), [line]
            require(name not in blocks, 'Duplicate/aliased guide net: ' + name)
        else:
            body.append(line)
            if len(body) == 2:
                require(token == '(', 'Guide block missing opening parenthesis')
            elif token == ')':
                blocks[name] = ''.join(body)
                name, body = None, []
            else:
                fields = token.split()
                require(len(fields) == 5, 'Invalid guide rectangle')
                [int(v) for v in fields[:4]]
    require(name is None and blocks, 'Empty/truncated guide file')
    return blocks


def splice_guides(source, selected, touched, output):
    old, new = guide_blocks(source), guide_blocks(selected)
    require(touched and len(touched) == len(set(touched)), 'Empty/duplicate route selection')
    require(set(new) == set(touched) <= set(old), 'Selected route output is not exactly repair set')
    Path(output).write_bytes(''.join(new.get(n, text) for n, text in old.items()).encode('utf-8'))
    merged = guide_blocks(output)
    require(list(merged) == list(old) and all(merged[n] == old[n] for n in old if n not in touched)
            and all(merged[n] == new[n] for n in touched),
            'Background guide bytes changed')
    return merged


def extract_selected_guides(raw, native_segments, source, touched, output, embedded_before):
    """The DB writer exports all dbGuides; only native routed nets may be new.

    Keep that raw export for inspection, verify its inherited DB background, then
    create a distinct artifact with exactly the registered fresh blocks. Splicing
    remains strict and can never fall back to the raw export's background.
    """
    chosen = set(touched)
    require(len(touched) == len(chosen) == 39, 'Expected exact 39-net extraction')
    native = parse_geometry(native_segments, segments=True)
    require(set(native) == chosen and all(native[n] for n in chosen),
            'Isolated native segment scope differs')
    full, old = guide_blocks(raw), guide_blocks(source)
    embedded = guide_blocks(embedded_before)
    require(set(full) == set(embedded) == set(old) and chosen <= set(full),
            'Raw/embedded guide universe differs from source')
    require(all(full[n] == embedded[n] for n in full if n not in chosen),
            'Selected router changed embedded background guides')
    Path(output).write_bytes(''.join(full[n] for n in full if n in chosen).encode('utf-8'))
    selected = guide_blocks(output)
    require(set(selected) == chosen and all(selected[n] == full[n] for n in chosen),
            'Extracted guide scope/content differs')
    return {'raw_export_blocks': len(full), 'selected_blocks': len(selected),
            'background_db_guide_blocks_unchanged': len(full) - len(chosen),
            'raw_guide_sha256': sha(raw), 'embedded_before_sha256': sha(embedded_before),
            'source_guide_sha256': sha(source)}
