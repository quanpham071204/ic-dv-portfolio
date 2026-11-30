#!/usr/bin/env python3
"""I7B: fresh non-antenna checks, unchanged v2/v3 thresholds, scoped ARE guards."""
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import evaluate_fix4_v2 as v2
from evaluate_fix4_v3 import rule_r4_prime, combine_rules
from fix4_i7b_common import (HOME, PRIOR, I6, FINAL, CORNERS, SS, RULES_SHA, V2_SHA,
    read, write, sha, require, diode_guard, exact_old_cells, route_guard,
    routing_commands_guard, parse_geometry, views, norm, POLICY, guide_blocks, extract_selected_guides)
from antenna_meter_i7b import validate as validate_meter
from router_api_i7b import empty_report_guard


def rule_r2_are(control, candidate, clone, buffers, records, plan):
    diode_guard(records, plan)
    # The immutable v2 classifier recognizes the earlier producer spelling.
    # Map this categorical label ONLY, after enforcing I7B's stronger provenance.
    compat = [{**r, 'producer': 'registered_eco_repair_i5b'} for r in records]
    result = v2.rule_r2(control, candidate, clone, buffers, compat)
    result['registered_producer'] = 'registered_eco_repair_i7b'
    result['diode_records'] = records
    result['pass'] = result['pass'] and not result['clock_diodes']
    return result


def validate_output(root, name, doc, parent):
    root = Path(root)
    job = read(root / 'job_done.json')
    start = read(root / 'started.json')
    require(job['complete'] is True and job['name'] == name and job['i7b_parent_sha256'] == parent and
            start['parent_pre_spec_sha256'] == parent, 'Wrong/incomplete output parent')
    require(datetime.fromisoformat(doc['frozen_utc']) < datetime.fromisoformat(start['utc']) <
            datetime.fromisoformat(job['finished_utc']), 'Run predates pre-spec seal')
    candidate = name == 'B600-ARE'
    source = doc['sources'][name]
    audit = read(root / 'audits/openroad-resizertimingpostgrt/worker.json')
    src_audit = read(source['host_audit'])
    old, _ = v2.normalized_audit(src_audit)
    current, terms = v2.normalized_audit(audit)
    exact_old_cells(old, current)
    records = read(root / 'mutation/repair.json')['diodes'] if candidate else []
    if candidate:
        diode_guard(records, doc['plan'])
    require(set(current) - set(old) == {r['instance'] for r in records}, 'Unexpected cell addition')
    old_terms = v2.normalized_audit(src_audit)[1]
    require(all(terms.get(p) == n for p, n in old_terms.items()), 'Existing terminal changed')
    require(set(terms) - set(old_terms) == {r['instance'] + '/' + p for r in records
            for p in ('DIODE', 'VPWR', 'VPB', 'VGND', 'VNB')}, 'Unregistered added terminal')
    for r in records:
        site = r['site']
        require(current[r['instance']] == [r['master'], [site['x'], site['y']], site['orient'], 'FIRM'] and
                terms[r['instance'] + '/DIODE'] == r['net'], 'Diode audit/journal mismatch')
    expected_before = parse_geometry(source['host_native_segments'], segments=True)
    dirs = ([root / 'mutation'] if candidate else []) + [root / 'sta' / c for c in CORNERS]
    for dest in dirs:
        proof = read(dest / 'session-proof.json')
        before = parse_geometry(dest / 'source.segments', segments=True)
        after = parse_geometry(dest / 'routed.segments', segments=True)
        require(before == expected_before, 'Initial native routes differ from I6B source')
        touched = doc['plan']['repair_nets'] if candidate else []
        changed = route_guard(before, after, touched)
        require(proof['allowed_dirty_nets'] == touched and proof['changed_routes'] == changed and
                proof['diodes'] == records and proof['source_views_sha256'] == source['views_sha256'] and
                proof['source_guide_sha256'] == source['guide_sha256'], 'Session proof/provenance mismatch')
        exact_old_cells(proof['cells_before'], proof['cells_after'])
        require({norm(n): v[:4] for n, v in proof['cells_before'].items()} == old and
                {norm(n): v[:4] for n, v in proof['cells_after'].items()} == current,
                'Session snapshots do not match source/final audits')
        require(all(proof[k] is True for k in ('existing_cells_unchanged',
            'existing_terminals_unchanged', 'functional_partition_unchanged')), 'Incomplete session invariance')
        routing_commands_guard((dest / 'commands.tcl').read_text().splitlines(), candidate)
        require(proof['native_incremental_dirty_nets'] == [] and proof['routing_protocol'] == POLICY['routing'],
                'Reporting session was not empty/current protocol')
        empty_report_guard((dest / 'empty-report.log').read_text())
        require(proof['empty_reporting_evidence'] == {
            'method': 'fresh_parent_no_dirty_API_no_DB_operations_between_callbacks',
            'native_reroute_messages': 0, 'full_chip_congestion_report': True,
            'log_sha256': sha(dest / 'empty-report.log')}, 'Reporting native log proof differs')
        if candidate:
            child = dest / 'selected-route'
            selection = read(child / 'selection.json')
            chosen = set(touched)
            require(selection['selected_nets'] == touched and selection['no_guide_import'] is True and
                    selection['all_cells_unchanged'] is True and
                    selection['input_odb_sha256'] == sha(dest / 'route-input.odb') and
                    selection['guide_sha256'] == sha(child / 'selected.guide') and
                    selection['segments_sha256'] == sha(child / 'selected.segments'),
                    'Isolated route proof/input mismatch')
            require(set(guide_blocks(child / 'selected.guide')) == chosen and
                    set(parse_geometry(child / 'selected.segments', segments=True)) == chosen,
                    'Isolated route artifact scope differs')
            # Recompute extraction proof without accepting DB-export background as source.
            raw = guide_blocks(child / 'raw-export.guide')
            embedded = guide_blocks(child / 'embedded-before.guide')
            old_source = guide_blocks(source['host_guide'])
            require(set(raw) == set(embedded) == set(old_source) and
                    all(raw[n] == embedded[n] for n in raw if n not in chosen) and
                    all(guide_blocks(child / 'selected.guide')[n] == raw[n] for n in chosen),
                    'Raw guide extraction/background proof differs')
            require(selection['extraction'] == {
                'raw_export_blocks': len(raw), 'selected_blocks': 39,
                'background_db_guide_blocks_unchanged': len(raw) - 39,
                'raw_guide_sha256': sha(child / 'raw-export.guide'),
                'embedded_before_sha256': sha(child / 'embedded-before.guide'),
                'source_guide_sha256': source['guide_sha256']}, 'Extraction SHA proof differs')
            old_guide, new_guide = guide_blocks(source['host_guide']), guide_blocks(dest / 'merged.guide')
            require(list(old_guide) == list(new_guide) and all(new_guide[n] == old_guide[n]
                    for n in old_guide if n not in chosen), 'Background guide block changed')
            require(all(new_guide[n] == guide_blocks(child / 'selected.guide')[n] for n in chosen),
                    'Merged repair guide differs from selected route')
            commands = (child / 'commands.tcl').read_text().splitlines()
            routes = [s for s in commands if s.startswith('global_route ')]
            require(len(routes) == 1 and '-critical_nets_percentage 0' in routes[0] and
                    '-allow_congestion' in routes[0] and 'incremental' not in routes[0] and
                    not any(s.startswith(('read_guides ', 'read_global_route_segments ', 'repair_',
                                          'detailed_', 'source ')) for s in commands),
                    'Unsafe isolated routing command')
        if dest != root / 'mutation' and candidate:
            require(after == parse_geometry(root / 'mutation/routed.segments', segments=True),
                    'Corner STA routed a different design')
    targets = doc['plan']['target_nets'] if candidate else doc['control_targets']
    meter = validate_meter(root / 'antenna', targets)
    require(datetime.fromisoformat(start['utc']) < datetime.fromisoformat(meter['measured_utc']) <
            datetime.fromisoformat(job['finished_utc']), 'Stale antenna measurement')
    commands = (root / 'antenna/commands.tcl').read_text().splitlines()
    require(sum(s.startswith('read_guides ') for s in commands) == 1 and
            sum(s.startswith('check_antennas ') for s in commands) == 1 and
            not any(s.startswith(('global_route ', 'repair_', 'detailed_', 'source ', 'write_db')) for s in commands),
            'Meter performed route search or changed design')
    if not candidate:
        require({k: sha(p) for k, p in views(root / 'frozen').items()} == source['views_sha256'],
                'C source views changed')
    return meter


def evaluate(repo, scratch, doc, parent):
    root, control = scratch / 'outputs/B600-ARE', scratch / 'outputs/C'
    cm = validate_output(control, 'C', doc, parent)
    am = validate_output(root, 'B600-ARE', doc, parent)
    dest, inputs = scratch / 'evaluation', PRIOR / 'inputs'
    dest.mkdir(exist_ok=True)
    legacy = v2.old.evaluate_i4_run(root, repo, dest, HOME, inputs / 'worker_pre_spec.json',
        inputs / 'worker_pre_spec.sha256', 'B600', dest / 'B600-ARE.legacy-i4.json', inputs)
    ca = read(inputs / 'k1_39/audits/39/worker.json')
    fresh_ca = read(control / 'audits/39/worker.json')
    require(ca['instances'] == fresh_ca['instances'] and ca['terminal_nets'] == fresh_ca['terminal_nets'],
            'No-ECO C changed')
    aa = read(root / 'audits/openroad-resizertimingpostgrt/worker.json')
    ins = read(root / FINAL / 'insertion.json')
    source_ins = read(PRIOR / 'outputs/B600' / FINAL / 'insertion.json')
    for key in ('mapping', 'buffers', 'swaps', 'eco_journal', 'fix4_options', 'before_partition',
                'after_contracted_partition', 'pre_spec_sha256'):
        require(ins[key] == source_ins[key], 'ARE changed earlier ECO provenance: ' + key)
    records = read(root / 'mutation/repair.json')['diodes']
    require(ins['are_journal'] == records and ins['i7b_parent_sha256'] == parent, 'ARE journal parent mismatch')
    clone = read(inputs / 'k1_39/clock_clone_spec.json')
    whitelist = read(repo / 'SoC/reports/m6-l2/soc-T052/whitelist.json')
    exceptions = set(read(repo / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    base = HOME / 'soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-BASE-r2'
    grt = v2._evaluate_grt_violations_and_worsened(root, control, base / 'd39/sta', base / 'd36/sta',
                                                exceptions, aa, ca)
    r1 = v2.rule_r1(ca, aa, whitelist, ins['swaps'])
    r1['ARE_all_B600_cells_exact'] = True  # validated independently above, no swap exceptions here
    r2 = rule_r2_are(ca, aa, clone, ins['buffers'], records, doc['plan'])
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
    job = read(root / 'job_done.json')
    r6 = v2.rule_r6(legacy['g40_metrics'], legacy['clock_analysis']['raw'], grt, zero, job)
    ccheck = v2.validate_control_reports(control, repo, HOME, inputs)
    r6['control_validation'] = ccheck
    r6['checks']['control_evidence_valid'] = ccheck['pass']
    convergence = read(root / 'sta' / SS / 'post_repair_convergence.json')
    require(job['post_repair_convergence'] == convergence and job['pass2_converged'] == convergence['pass'],
            'Convergence metadata mismatch')
    from insert_fix4_i4b import evaluate_post_final_check
    dl_nets = {norm(m['branch']) for m in ins['mapping'] if m['group'] == 'data_long'}
    dl_nets.update(norm(b['output_net']) for b in ins['buffers'] if b['root_group'] == 'data_long')
    rec, passed = evaluate_post_final_check(dl_nets, root / 'sta' / SS / 'fresh.guide',
        convergence['wire_um'], convergence['slew_ns'], ins['fix4_options']['data_long_target_um'],
        True, ins['fix4_options']['dl_slew_threshold_ns'])
    require(passed == convergence['pass'] and rec == convergence['measurement'], 'Convergence result drift')
    r6['checks']['fresh_convergence_recomputed'] = passed
    r6['pass'] = all(r6['checks'].values())
    # v2 additionally requires no NEW violating net on the whole chip. Use exactly
    # the same new guide-only adapter for C and ARE; keep every net in the report.
    r4v2 = v2.rule_r4(cm['all_violating_nets'], am['all_violating_nets'], doc['meter'], doc['meter'])
    r4v2['subset_pass_before_coverage_check'] = r4v2['pass']
    r4v2['missing_checked_nets'] = am['missing_nets']
    r4v2['pass'] = r4v2['pass'] and not am['missing_nets']
    r4 = rule_r4_prime(doc['plan']['target_nets'], am['values'],
                       background_violations=am['background_violating_nets'])
    r4['control_reference'] = {'affects_verdict': False, 'values': cm['values']}
    rules = {'R1': r1, 'R2': r2, 'R3': r3, 'R4_prime': r4, 'R5': r5, 'R6': r6}
    v2rules = {k if k != 'R4_prime' else 'R4': v if k != 'R4_prime' else r4v2 for k, v in rules.items()}
    result = {'variant': 'B600-ARE', 'status': 'MEASURED', 'rules_sha256': RULES_SHA,
        'v2_rules_sha256': V2_SHA, 'parent_pre_spec_sha256': parent, 'rules': rules,
        'v2_rules': v2rules, 'offline_v3_pass': combine_rules(rules),
        'offline_v2_pass': all(v['pass'] is True for v in v2rules.values()),
        'v2_missing_antenna_nets_reference': am['missing_nets'],
        'legacy_i4_verdict': legacy['verdict'], 'legacy_original_l70_pass': legacy['l70_invariant']['l70_pass'],
        'legacy_clock_vs_original_K1': legacy['clock_analysis']['outside_4roots_max_abs_delta_vs_k1_raw_ns'],
        'full_gates_pass': None, 'plan_compatible': False, 'plan_conflict': 'plan.json:529',
        'post_DRT_antenna': None, 'DRT': None, 'RCX': None, 'Magic': None, 'pin_access': None,
        'calibrated_model': None}
    write(dest / 'B600-ARE.json', result)
    return result
