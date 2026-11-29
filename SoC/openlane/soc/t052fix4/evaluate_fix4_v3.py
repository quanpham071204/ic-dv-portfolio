#!/usr/bin/env python3
"""I6B evaluation: unchanged production v2 rules, replacing R4 with fresh R4'."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import evaluate_fix4_v2 as v2
from fix4_i6b_common import (HOME, PRIOR, I5, FINAL, POLICY, RULES_SHA, CORNERS,
    read, write, sha, require, digest_object, parse_geometry, parse_antenna_report,
    measurements_for_targets)


def rule_r4_prime(targets, values, *, background_violations=()):
    """The production decision function, also called directly by self-tests."""
    require(targets == sorted(set(targets)) and targets, 'Invalid frozen ECO target list')
    require(set(values) <= set(targets), 'Measurements contain unregistered targets')
    require(all(v is None or type(v) is bool for v in values.values()), 'Invalid antenna measurement value')
    rows = {net: values.get(net) for net in targets}
    missing = sorted(net for net, value in rows.items() if value is None)
    violated = sorted(net for net, value in rows.items() if value is True)
    return {'pass': not missing and not violated, 'target_count': len(targets),
            'measured_count': len(targets) - len(missing), 'values': rows,
            'missing_nets': missing, 'violating_nets': violated,
            'background_violating_nets_reference_only': sorted(set(background_violations) - set(targets)),
            'status': 'CHƯA KIỂM' if missing else 'MEASURED', 'post_DRT_antenna': None}


def validate_measurement(root, name, registration, parent):
    root = Path(root)
    plan = registration['measurements'][name]
    job, result = read(root / 'job_done.json'), read(root / 'measurement.json')
    require(job['complete'] is True and job['i6b_parent_sha256'] == parent and
            job['name'] == name and job['measurement_sha256'] == sha(root / 'measurement.json'),
            'Worker completion chain invalid')
    require(result['complete'] is True and result['name'] == name and
            result['parent_pre_spec_sha256'] == parent and result['rules_sha256'] == RULES_SHA,
            'Wrong fresh antenna provenance')
    require(datetime.fromisoformat(result['measured_utc']) > datetime.fromisoformat(registration['frozen_utc']),
            'Historical measurement cannot be scored under v3')
    require(result['policy'] == POLICY and result['source_view_sha256'] == plan['view_sha256'] and
            result['guide_sha256'] == plan['guide_sha256'], 'Wrong source/protocol')
    require(result['target_nets'] == plan['target_nets'] and result['targets_sha256'] ==
            digest_object(plan['target_nets']), 'Frozen ECO set changed')
    required = {'config.json', 'antenna-all.rpt', 'report-sections.json', 'before.segments',
                'after.segments', 'route-invariance.json', 'commands.tcl'}
    require(set(result['artifacts']) == required, 'Antenna artifact coverage missing')
    for rel, expected in result['artifacts'].items():
        require(sha(root / rel) == expected, 'Fresh antenna artifact changed: ' + rel)
    before = parse_geometry(root / 'before.segments', segments=True)
    after = parse_geometry(root / 'after.segments', segments=True)
    require(before == after, 'Native route segments changed')
    inv = read(root / 'route-invariance.json')
    outside = {n: before[n] for n in sorted(set(before) - set(plan['target_nets']))}
    require(inv['all_routes_equal'] is True and inv['temporary_wires_removed'] is True and
            inv['source_files_unchanged'] is True and inv['all_routes_sha256'] == digest_object(before) and
            inv['outside_target_routes_sha256'] == digest_object(outside) and
            inv['outside_target_route_count'] == len(outside), 'Route invariance evidence invalid')
    commands = (root / 'commands.tcl').read_text().splitlines()
    require(sum(c.startswith('read_guides ') for c in commands) == 1 and
            sum(c.startswith('check_antennas ') for c in commands) == 1 and
            not any(c.startswith(('global_route ', 'repair_', 'detailed_route', 'write_db',
                                  'source ', 'estimate_parasitics')) for c in commands),
            'Unexpected routing/repair/export in guide-only measurement')
    report = parse_antenna_report(root / 'antenna-all.rpt')
    require(report == read(root / 'report-sections.json'), 'Report section parser drift')
    imported = parse_geometry(plan['host_guide'])
    geom = {n: imported[n] for n in set(imported) & set(before)}
    values = measurements_for_targets(plan['target_nets'], report, geom, set(result['live_net_names']))
    require(values == result['values'], 'Antenna coverage/value mismatch')
    violations = {n for n, r in report.items() if r['violated'] is True}
    require(result['all_violating_count'] == len(violations) and
            result['background_violating_nets'] == sorted(violations - set(plan['target_nets'])) and
            result['missing_nets'] == sorted(n for n, v in values.items() if v is None) and
            result['violating_nets'] == sorted(n for n, v in values.items() if v is True),
            'Antenna summaries disagree with raw report')
    return result


def combine_rules(rules):
    required = ('R1', 'R2', 'R3', 'R4_prime', 'R5', 'R6')
    require(set(rules) == set(required), 'Incomplete v3 rule inventory')
    values = [rules[k]['pass'] for k in required]
    require(all(v is None or type(v) is bool for v in values), 'Invalid rule verdict')
    return False if False in values else None if None in values else True


def evaluate_non_antenna(repo, scratch, variant):
    require(variant in ('B600', 'B560'), 'Unregistered candidate')
    root, control = PRIOR / 'outputs' / variant, I5 / 'outputs/C-antenna'
    inputs, dest = PRIOR / 'inputs', scratch / 'evaluation'
    dest.mkdir(exist_ok=True)
    # Reuse sealed non-antenna evidence and recalculate every unchanged v2 rule.
    # Never write a new v2 score or alter the historical I5B FAIL.
    legacy = v2.old.evaluate_i4_run(root, repo, dest, HOME, inputs / 'worker_pre_spec.json',
        inputs / 'worker_pre_spec.sha256', variant, dest / (variant + '.legacy-i4.json'), inputs)
    ca = read(inputs / 'k1_39/audits/39/worker.json')
    fresh_ca = read(control / 'audits/39/worker.json')
    require(fresh_ca['instances'] == ca['instances'] and fresh_ca['terminal_nets'] == ca['terminal_nets'],
            'Sealed no-ECO control changed cells/topology')
    aa = read(root / 'audits/openroad-resizertimingpostgrt/worker.json')
    ins = read(root / FINAL / 'insertion.json')
    clone = read(inputs / 'k1_39/clock_clone_spec.json')
    whitelist = read(repo / 'SoC/reports/m6-l2/soc-T052/whitelist.json')
    exceptions = set(read(repo / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    base = HOME / 'soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-BASE-r2'
    grt = v2._evaluate_grt_violations_and_worsened(root, control, base / 'd39/sta', base / 'd36/sta',
                                                exceptions, aa, ca)
    r1 = v2.rule_r1(ca, aa, whitelist, ins['swaps'])
    r2 = v2.rule_r2(ca, aa, clone, ins['buffers'])
    r5 = v2.rule_r5(ca, aa, ins, clone)
    ci, ct = v2.normalized_audit(ca)
    ai, at = v2.normalized_audit(aa)
    universe = set(next(iter(v2.load_clock(control).values())))
    roots_c = v2._trace_four_root_leaves(clone, ct, ci, universe)
    roots_a = v2._trace_four_root_leaves(clone, at, ai, universe)
    require(roots_c == roots_a and len(roots_c) == 4, 'Clock root membership changed')
    r3 = v2.rule_r3(v2.load_clock(control), v2.load_clock(root), universe - set().union(*roots_c.values()),
                    legacy['clock_analysis']['raw'])
    zero = v2._evaluate_zero_margin_residual(root, repo, exceptions, ins, aa, clone,
        {'k1_clock_diffs_count': sum(ci.get(r['instance']) != ai.get(r['instance']) for r in clone['cells'])})
    r6 = v2.rule_r6(legacy['g40_metrics'], legacy['clock_analysis']['raw'], grt, zero,
                    read(root / 'job_done.json'))
    control_checks = v2.validate_control_reports(control, repo, HOME, inputs)
    r6['control_validation'] = control_checks
    r6['checks']['control_evidence_valid'] = control_checks['pass']
    r6['checks']['auxiliary_candidate_overflow'] = v2.auxiliary_overflow(root) == 0
    r6['checks']['auxiliary_control_overflow'] = v2.auxiliary_overflow(control) == 0
    # No new congestion search was run. These are the sealed v2 overflow checks.
    r6['pass'] = all(r6['checks'].values())
    return {'R1': r1, 'R2': r2, 'R3': r3, 'R5': r5, 'R6': r6}, legacy


def evaluate(repo, scratch, variant, registration, parent):
    unchanged, legacy = evaluate_non_antenna(repo, scratch, variant)
    cm = validate_measurement(scratch / 'outputs/C', 'C', registration, parent)
    am = validate_measurement(scratch / 'outputs' / variant, variant, registration, parent)
    require(read(scratch / 'outputs/C/config.json') == read(scratch / 'outputs' / variant / 'config.json'),
            'C and candidate used different measurement config')
    targets = registration['measurements'][variant]['target_nets']
    r4 = rule_r4_prime(targets, am['values'], background_violations=am['background_violating_nets'])
    common = sorted(set(targets) & set(cm['values']))
    r4['control_reference'] = {'same_existing_names': common,
        'values': {n: cm['values'][n] for n in common},
        'candidate_only_names': sorted(set(targets) - set(common)),
        'background_violating_nets': cm['background_violating_nets'], 'affects_verdict': False}
    r4['measurement_sha256'] = sha(scratch / 'outputs' / variant / 'measurement.json')
    rules = {**unchanged, 'R4_prime': r4}
    result = {'variant': variant, 'rules_sha256': RULES_SHA, 'parent_pre_spec_sha256': parent,
        'status': 'MEASURED' if not r4['missing_nets'] else 'INCOMPLETE', 'rules': rules,
        'offline_v3_pass': combine_rules(rules), 'historical_I5B_v2_pass': False,
        'rules_changed_after_observing_I5B': True,
        'non_antenna_evidence': 'sealed I4B candidate and I5B no-ECO control; unchanged v2 rules recalculated',
        'legacy_i4_verdict': legacy['verdict'], 'legacy_original_l70_pass': legacy['l70_invariant']['l70_pass'],
        'legacy_clock_vs_original_K1': legacy['clock_analysis']['outside_4roots_max_abs_delta_vs_k1_raw_ns'],
        'plan_compatible': False, 'plan_conflict': 'plan.json:529', 'full_gates_pass': None,
        'post_DRT_antenna': None, 'DRT': None, 'RCX': None, 'Magic': None,
        'pin_access': None, 'calibrated_model': None}
    write(scratch / 'evaluation' / (variant + '.v3.json'), result)
    return result
