#!/usr/bin/env python3
"""Offline rules v2. Production R1--R6 functions are also used by self-tests."""
from __future__ import annotations
import csv
from pathlib import Path
import re
import sys
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import evaluate_fix4_i4 as old
from evaluate_fix4_i import (_evaluate_grt_violations_and_worsened,
                             _evaluate_zero_margin_residual, _trace_four_root_leaves)
from evaluate_fix4_i4b import additions, boundary, verify_antenna_measurement
from fix4_i5b_common import (CORNERS, DIODE, FINAL, RULES_SHA, read, write, sha,
                            require, number, views)


def normalized_audit(audit):
    insts = {old.m.norm(k): v for k, v in audit['instances'].items()}
    terms = {old.m.norm(k): old.m.norm(v) if v else None
             for k, v in audit['terminal_nets'].items()}
    require(len(insts) == len(audit['instances']) and len(terms) == len(audit['terminal_nets']),
            'Ambiguous normalized audit')
    return insts, terms


def rule_r1(control, candidate, whitelist, swaps):
    """Only the exact 15 whitelist swap records (including their selected site) are exempt."""
    ci, _ = normalized_audit(control)
    ai, _ = normalized_audit(candidate)
    allowed = {old.m.norm(r['pin'].rsplit('/', 1)[0]): r['master']
               for r in whitelist['logic'] if r['pin'].rsplit('/', 1)[0] != '_22312_'}
    require(len(allowed) == 15, 'Expected 15 frozen swap exceptions')
    swap_map = {old.m.norm(r['instance']): r for r in swaps}
    require(len(swap_map) == len(swaps), 'Duplicate swap record')
    errors, exempt = [], []
    for name, before in sorted(ci.items()):
        after = ai.get(name)
        if after == before:
            continue
        rec = swap_map.get(name)
        # The whitelist swap exception includes its recorded legal placement.
        # Compare against that exact record; all other C cells remain exact.
        valid = (after is not None and rec is not None and name in allowed
                 and before[0] == allowed[name] == rec['before']
                 and after[0] == rec['after']
                 and rec['before'].rsplit('_', 1)[0] == rec['after'].rsplit('_', 1)[0]
                 and after[3] == 'FIRM' and rec['site']['x'] == after[1][0]
                 and rec['site']['y'] == after[1][1] and rec['site']['orient'] == after[2]
                 and all(p['before'] == p['after'] for p in rec['function_proofs'])
                 and len(rec['function_proofs']) == 3)
        row = {'instance': name, 'before': before, 'after': after}
        (exempt if valid else errors).append(row)
    for name in sorted(set(swap_map) - set(allowed)):
        errors.append({'instance': name, 'reason': 'Swap outside frozen whitelist'})
    return {'pass': not errors, 'differences': errors, 'exempt_swaps': exempt}


def rule_r2(control, candidate, clone, buffers, diode_records=(), hold_records=()):
    ci, _ = normalized_audit(control)
    ai, terms = normalized_audit(candidate)
    delta = {'added': sorted(set(ai) - set(ci))}
    listing = additions(delta, candidate, clone)['rows']
    buf = {r['instance']: r for r in buffers}
    require(len(buf) == len(buffers), 'Duplicate ECO buffer record')
    diodes = {r['instance']: r for r in diode_records}
    holds = {r['instance']: r for r in hold_records}
    require(len(diodes) == len(diode_records) and len(holds) == len(hold_records),
            'Duplicate addition provenance')
    errors = []
    for row in listing:
        name, master = row['instance'], row['master']
        row['kind'] = 'unapproved'
        if (re.fullmatch(r'T052_buf_.+', name) and name in buf
                and master == buf[name]['master'] and re.fullmatch(r'sky130_fd_sc_hd__(?:clkbuf|buf)_\d+', master)):
            row['kind'] = 'ECO_buffer'
        elif master == DIODE and name in diodes:
            record = diodes[name]
            if (record['producer'] in ('registered_eco_repair_i5b', 'OpenROAD.RepairAntennas')
                    and record['master'] == master and row['signal_nets'] == [record['net']]
                    and terms.get(name + '/DIODE') == record['net']):
                row['kind'] = 'registered_antenna_diode'
        elif name in holds and holds[name]['producer'] == 'OpenROAD.ResizerTimingPostGRT':
            if holds[name]['master'] == master and holds[name]['signal_nets'] == row['signal_nets']:
                row['kind'] = 'post_GRT_hold'
        if row['kind'] == 'unapproved':
            errors.append(row)
    observed = {r['instance'] for r in listing}
    missing = sorted((set(buf) | set(diodes) | set(holds)) - observed)
    return {'pass': not errors and not missing, 'all_additions': listing,
            'unapproved': errors, 'missing_registered_additions': missing,
            'clock_diodes': [r for r in listing if r['master'] == DIODE and r['on_clock']]}


def load_clock(root):
    tables = {}
    for corner in CORNERS:
        rows = list(csv.DictReader((Path(root) / 'sta' / corner / 'leaves.tsv').open(), delimiter='\t'))
        for edge in ('rise', 'fall'):
            selected = [r for r in rows if r['edge'] == edge]
            vals = {r['pin']: number(float(r['latency_ns']), 'clock latency') for r in selected}
            require(len(vals) == len(selected) == 3001 and all(r['clock'] == 'clk' for r in selected),
                    'Clock requires 3001 unique leaves per corner/edge')
            tables[(corner, edge)] = vals
        require(len(rows) == 6002, 'Unexpected clock rows or edge')
    return tables


def rule_r3(control_tables, candidate_tables, outside, raw):
    require(set(control_tables) == set(candidate_tables) ==
            {(c, e) for c in CORNERS for e in ('rise', 'fall')}, 'Missing clock corner/edge')
    require(outside, 'Empty outside-root universe')
    differences = []
    maximum = 0.0
    universe = None
    for key in sorted(control_tables):
        ci, ai = control_tables[key], candidate_tables[key]
        require(len(ci) == len(ai) == 3001 and set(ci) == set(ai), 'Clock leaf coverage mismatch')
        if universe is None:
            universe = set(ci)
        require(set(ci) == universe and set(outside) <= universe, 'Clock universe drift')
        for pin in sorted(ci):
            diff = abs(number(ai[pin], 'leaf') - number(ci[pin], 'control leaf'))
            if pin in outside:
                maximum = max(maximum, diff)
                if diff > 0.03:
                    differences.append({'corner': key[0], 'edge': key[1], 'pin': pin, 'abs_delta_ns': diff})
    limits = {'tt_rise_latency_ns': 3.197331, 'nom_ss_leaf_latency_max_ns': 7.5,
              'skew_delta_max_vs_d39_ns': 0.25,
              'latency_delta_code_max_vs_d39_ns': 0.50,
              'latency_delta_gates918_max_vs_d39_ns': 0.50}
    checks = {k: number(raw[k], k) <= value for k, value in limits.items()}
    return {'pass': maximum <= 0.03 and all(checks.values()), 'max_outside_delta_ns': maximum,
            'leaves': 3001, 'corners': 3, 'edges': 2, 'outside_leaves': len(outside),
            'violating_leaves': differences, 'absolute_checks_both_formulas': checks,
            'raw_d39_metrics': raw}


def antenna_nets(report):
    text = Path(report).read_text()
    sections = re.split(r'(?m)^Net:\s+(\S+)\s*$', text)
    require(len(sections) > 1, 'No antenna net sections')
    return {old.m.norm(sections[i]) for i in range(1, len(sections), 2)
            if '(VIOLATED)' in sections[i + 1]}


def rule_r4(control_nets, candidate_nets, control_protocol, candidate_protocol):
    require(control_protocol == candidate_protocol, 'Antenna protocols differ')
    new = sorted(set(candidate_nets) - set(control_nets))
    return {'pass': not new, 'control_count': len(control_nets), 'candidate_count': len(candidate_nets),
            'new_nets': new, 'resolved_nets': sorted(set(control_nets) - set(candidate_nets)),
            'measurement_protocol': control_protocol, 'post_DRT_antenna': None}


def rule_r5(control, candidate, insertion, clone):
    ci, ct = normalized_audit(control)
    ai, at = normalized_audit(candidate)
    errors = []
    for r in insertion['buffers']:
        name = old.m.norm(r['instance'])
        site = r['site']
        if ai.get(name) != [r['master'], [site['x'], site['y']], site['orient'], 'FIRM']:
            errors.append({'instance': name, 'reason': 'ECO placement/master/status'})
        expected = {name + '/A': r['input_net'], name + '/X': r['output_net'], **r['load_nets']}
        for pin, net in expected.items():
            if at.get(old.m.norm(pin)) != old.m.norm(net):
                errors.append({'pin': pin, 'expected_net': net, 'observed': at.get(old.m.norm(pin))})
    require(len(clone['cells']) == 11, 'Expected 11 K1 cells in C')
    for r in clone['cells']:
        name = old.m.norm(r['instance'])
        if name not in ci or ai.get(name) != ci.get(name):
            errors.append({'instance': name, 'reason': 'K1 cell differs from C'})
        for pin in ('A', 'X'):
            if at.get(name + '/' + pin) != ct.get(name + '/' + pin):
                errors.append({'instance': name, 'reason': 'K1 terminal differs from C', 'pin': pin})
    return {'pass': not errors, 'errors': errors, 'ECO_buffers': len(insertion['buffers']), 'K1_cells': 11}


def rule_r6(metrics, raw, grt, zero, job):
    checks = {}
    for key in ('coverage_missing', 'marker_hash_errors', 'placement_errors', 'pg_errors',
                'topology_errors', 'equivalence_errors', 'guide_annotation_errors'):
        checks[key] = number(metrics[key], key) == 0
    require(set(job['grt_overflow_by_corner']) == set(CORNERS), 'Missing overflow corner')
    checks['overflow'] = all([number(v, 'overflow') == 0 for v in job['grt_overflow_by_corner'].values()])
    for ref in ('vs_k1', 'vs_base_d39'):
        checks['new_grt_' + ref] = number(grt[ref]['new_non_exception_count'], 'new GRT') == 0
    for key, limit in {'setup_min_ns': 4, 'hold_min_ns': .02, 'tt_setup_ns': 12,
                       'tt_hold_ns': .15, 'ff_hold_ns': .035, 'ss_resetn_hold_ns': .30}.items():
        checks[key] = number(raw[key], key) >= limit
    for kind in ('slew', 'cap'):
        checks['bound_' + kind] = number(zero['zero_margin_residual_upper_' + kind], 'bound') <= 60
        checks['reduction_' + kind] = number(zero['zero_margin_reduction_' + kind], 'reduction') >= 150
    checks['model_new_v'] = number(zero['model_new_v'], 'model new violations') == 0
    checks['macro_51'] = all([number(zero['macro_summary'][k], k) == 51
                             for k in ('total', 'env_pass', 'stub_le_25', 'cap_le_018')])
    require(isinstance(job['pass2_converged'], bool), 'Missing convergence flag')
    checks['data_long_converged'] = job['pass2_converged']
    return {'pass': all(checks.values()), 'checks': checks, 'zero_margin_residual': zero,
            'grt_analysis': grt, 'metrics': metrics}


def protocol_signature(measurement, script_sha, config):
    # Source design bytes and outcome deliberately differ; algorithm/config do not.
    return {'script_sha256': script_sha, 'config': config,
            **{k: measurement[k] for k in ('level', 'routing', 'step_id', 'input_views_unchanged',
                'exports_design_views', 'used_for_sta_clock', 'replaces_post_DRT_check')}}


def validate_control_reports(root, repo, home, inputs):
    """Validate the sealed C reports without writing into their evidence tree."""
    from evaluate_fix4_i import STA_RPTS
    aud = read(root / 'audits/39/worker.json')
    components, _, terms = old.m.def_components_and_nets(root / 'frozen/soc_top.def')
    conb = old.m.def_conb_nets(components, terms)
    counts = {key: sum(row['expected'] != row['observed'] for row in rows)
              for key, rows in aud['comparisons'].items()}
    require(all(key in counts for key in ('placement_errors', 'pg_errors', 'topology_errors')),
            'Control audit counters missing')
    coverage, annotations, hashes = 0, 0, 0
    for corner in CORNERS:
        cdir = root / 'sta' / corner
        worker = read(cdir / 'worker.json')
        require(worker['complete'] == 'T052_COMPLETE' and worker['source_hashes'], 'Incomplete control STA')
        required = [str(Path('/out/sta') / corner / (name + '.rpt')) for name in STA_RPTS]
        required += [str(Path('/out/sta') / corner / name) for name in
                     ('leaves.tsv', 'annotation-context.json', 'fresh.guide')]
        required += ['/out/frozen/soc_top' + ext for ext in ('.odb', '.def', '.nl.v', '.pnl.v', '.sdc')]
        if corner == 'nom_ss_100C_1v60':
            required.append('/out/sta/' + corner + '/segments.json')
        require(all(name in worker['source_hashes'] for name in required), 'Control hash coverage missing')
        for name in STA_RPTS:
            report = cdir / (name + '.rpt')
            text = report.read_text()
            old.m.require_single_marker(text, report)
            if name != 'checks':
                coverage += not bool(re.search(r'^\s*Startpoint:', text, re.M))
        coverage += old.m.check_setup_coverage((cdir / 'coverage.rpt').read_text(), terms, conb)['missing_count']
        annotation = (cdir / 'annotation.rpt').read_text()
        context = read(cdir / 'annotation-context.json')
        derived = old.m.annotation_context_from_def(root / 'frozen/soc_top.def', annotation)
        matches = re.findall(r'(?im)^Found (\d+) (?:partially )?unannotated drivers\.', annotation)
        unannotated = {old.m.norm(p) for p in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', annotation)}
        annotations += len(unannotated - set(context['exempt']))
        annotations += not (len(matches) == 2 and int(matches[1]) == 0
            and len(unannotated) == int(matches[0]) and context['exempt'] == derived['exempt'])
        for raw, expected in worker['source_hashes'].items():
            path = old._map_container_path(raw, root, inputs, home / 'm6-pdk', repo)
            require(path.is_file() and sha(path) == expected, 'Control STA source hash mismatch: ' + raw)
            hashes += 1
    job = read(root / 'job_done.json')
    require(set(job['grt_overflow_by_corner']) == set(CORNERS)
            and set(job['grt_overflow_standard_steps']) == {'38', '39'}, 'Control overflow coverage missing')
    overflow = [number(v, 'control overflow') for values in
                (job['grt_overflow_by_corner'], job['grt_overflow_standard_steps']) for v in values.values()]
    return {'pass': not any(counts.values()) and coverage == annotations == 0 and all(v == 0 for v in overflow),
            'audit_error_counts': counts, 'coverage_missing': coverage,
            'annotation_errors': annotations, 'verified_source_hashes': hashes, 'overflows': overflow}


def auxiliary_overflow(root):
    from container_exec_i3 import _parse_grt_overflow_all
    path = root / 'check-antennas/t052-checkgrtantennas.log'
    return _parse_grt_overflow_all(path.read_text(), str(path))


def evaluate(repo, scratch, home, variant, registration, *, control_ready=True):
    prior = home / 't052-fix4-I4B-scratch'
    source = variant.removesuffix('-AR')
    root = scratch / 'outputs' / variant if variant.endswith('-AR') else prior / 'outputs' / variant
    dest = scratch / 'evaluation'
    dest.mkdir(exist_ok=True)
    inputs = prior / 'inputs'
    # Run the unchanged evaluator as an independent historical score.
    legacy = old.evaluate_i4_run(root, repo, dest, home, inputs / 'worker_pre_spec.json',
            inputs / 'worker_pre_spec.sha256', source, dest / (variant + '.legacy-i4.json'), inputs)
    sealed_control = inputs / 'k1_39'
    control = scratch / 'outputs/C-antenna' if control_ready else sealed_control
    ca = read(sealed_control / 'audits/39/worker.json')
    if control_ready:
        fresh_ca = read(control / 'audits/39/worker.json')
        require(fresh_ca['instances'] == ca['instances']
                and fresh_ca['terminal_nets'] == ca['terminal_nets'], 'C changed during no-ECO measurement')
    aa = read(root / 'audits/openroad-resizertimingpostgrt/worker.json')
    ins = read(root / FINAL / 'insertion.json')
    clone = read(sealed_control / 'clock_clone_spec.json')
    whitelist = read(repo / 'SoC/reports/m6-l2/soc-T052/whitelist.json')
    exceptions = set(read(repo / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    base = home / 'soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-BASE-r2'
    grt = _evaluate_grt_violations_and_worsened(root, control, base / 'd39/sta', base / 'd36/sta',
                                               exceptions, aa, ca)
    r1 = rule_r1(ca, aa, whitelist, ins['swaps'])
    repair = read(root / 'repair/repair.json') if variant.endswith('-AR') else {'diodes': []}
    r2 = rule_r2(ca, aa, clone, ins['buffers'], repair['diodes'])
    r5 = rule_r5(ca, aa, ins, clone)
    ct, at = normalized_audit(ca)[1], normalized_audit(aa)[1]
    universe = set(next(iter(load_clock(control).values())))
    roots_c = _trace_four_root_leaves(clone, ct, normalized_audit(ca)[0], universe)
    roots_a = _trace_four_root_leaves(clone, at, normalized_audit(aa)[0], universe)
    require(roots_c == roots_a and len(roots_c) == 4, 'Clock root membership changed')
    r3 = rule_r3(load_clock(control), load_clock(root), universe - set().union(*roots_c.values()),
                 legacy['clock_analysis']['raw'])
    # Recompute envelopes with C-relative K1 geometry; do not subtract displayed counts.
    ci, _ = normalized_audit(ca)
    ai, _ = normalized_audit(aa)
    c_clock_diffs = sum(ci.get(r['instance']) != ai.get(r['instance']) for r in clone['cells'])
    zero = _evaluate_zero_margin_residual(root, repo, exceptions, ins, aa, clone,
                                         {'k1_clock_diffs_count': c_clock_diffs})
    r6 = rule_r6(legacy['g40_metrics'], legacy['clock_analysis']['raw'], grt, zero, read(root / 'job_done.json'))
    control_checks = validate_control_reports(control, repo, home, inputs)
    r6['control_validation'] = control_checks
    r6['checks']['control_evidence_valid'] = control_checks['pass']
    r6['checks']['auxiliary_candidate_overflow'] = auxiliary_overflow(root) == 0
    r6['pass'] = all(r6['checks'].values())
    measurement = verify_antenna_measurement(root, read(root / 'job_done.json'))
    candidate_nets = antenna_nets(root / 'check-antennas/reports/antenna.rpt')
    require(len(candidate_nets) == measurement['antenna_count'], 'Antenna parsed count mismatch')
    script_sha = registration['antenna_script_sha256']
    cfg = read(root / 'grt_antenna_config.json')
    cp = scratch / 'outputs/C-antenna'
    if control_ready and (cp / 'job_done.json').exists():
        require({k: sha(v) for k, v in views(control / 'frozen').items()} ==
                {k: sha(v) for k, v in views(sealed_control / 'frozen').items()},
                'No-ECO control views differ from sealed C')
        cm = read(cp / 'check-antennas/measurement.json')
        require(cm == read(cp / 'job_done.json')['antenna_measurement'], 'Control antenna metadata mismatch')
        require(cm['source_view_sha256'] == {k: sha(v) for k, v in views(control / 'frozen').items()},
                'Control antenna measured wrong ODB/views')
        for rel, digest in cm['artifacts'].items():
            require(sha(cp / 'check-antennas' / rel) == digest, 'Control antenna artifact changed')
        cn = antenna_nets(cp / 'check-antennas/reports/antenna.rpt')
        require(len(cn) == cm['antenna_count'] ==
                read(cp / 'check-antennas/state_out.json')['metrics']['route__antenna_violation__count'],
                'Control antenna count mismatch')
        r6['checks']['auxiliary_control_overflow'] = auxiliary_overflow(cp) == 0
        r6['pass'] = all(r6['checks'].values())
        r4 = rule_r4(cn, candidate_nets,
                     protocol_signature(cm, script_sha, read(cp / 'grt_antenna_config.json')),
                     protocol_signature(measurement, script_sha, cfg))
    else:
        r4 = {'pass': None, 'status': 'CHƯA KIỂM', 'reason': 'C needs same auxiliary GRT measurement',
              'candidate_count': len(candidate_nets), 'new_nets': None, 'resolved_nets': None}
    rules = dict(zip(('R1', 'R2', 'R3', 'R4', 'R5', 'R6'), (r1, r2, r3, r4, r5, r6)))
    # Fail closed: an unmeasured required rule never produces an official verdict.
    complete = all(r['pass'] is not None for r in rules.values())
    passed = all(r['pass'] is True for r in rules.values()) if complete else None
    result = {'variant': variant, 'rules_sha256': RULES_SHA,
              'status': 'MEASURED' if complete else 'INCOMPLETE', 'rules': rules,
              'offline_v2_pass': passed, 'legacy_i4_verdict': legacy['verdict'],
              'legacy_original_l70_pass': legacy['l70_invariant']['l70_pass'],
              'legacy_clock_vs_original_K1': legacy['clock_analysis']['outside_4roots_max_abs_delta_vs_k1_raw_ns'],
              'plan_compatible': False, 'plan_conflict': 'plan.json:529', 'full_gates_pass': None,
              'post_DRT_antenna': None, 'DRT': None, 'RCX': None, 'Magic': None,
              'pin_access': None, 'calibrated_model': None}
    write(dest / (variant + '.v2.json'), result)
    return result
