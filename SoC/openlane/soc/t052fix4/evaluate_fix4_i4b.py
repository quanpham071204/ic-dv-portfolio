"""H-B adapter; the registered I4 evaluator remains the scoring authority."""
from __future__ import annotations

from pathlib import Path
import re

import evaluate_fix4_i4 as i4
from evaluate_fix4_i import (_evaluate_grt_violations_and_worsened,
                             _trace_all_clock_tree_cells)
from fix4_i4b_common import (compose_verdict, guarded_spec, number, read, require,
                             sha, verify_control_seal, views, write)


def boundary(before, after, clone):
    names = {c['instance']: c for c in clone['cells']}
    traced, _ = _trace_all_clock_tree_cells(before['terminal_nets'], before['instances'], names)
    return i4._diff_audits(before, after, traced, names,
                           {name for name, value in before['instances'].items() if value[3] == 'FIRM'},
                           {name: value[0] for name, value in before['instances'].items()})


def additions(delta, audit, clone):
    """List every addition and its signal nets, including its clock membership."""
    names = {c['instance']: c for c in clone['cells']}
    traced, _ = _trace_all_clock_tree_cells(audit['terminal_nets'], audit['instances'], names)
    clock_nets = {'clk'}
    for inst in traced:
        for pin in ('A', 'X', 'Y'):
            net = audit['terminal_nets'].get(inst + '/' + pin)
            if net:
                clock_nets.add(net)
    by_inst = {}
    for pin, net in audit['terminal_nets'].items():
        if pin.rsplit('/', 1)[-1] not in ('VPWR', 'VGND', 'VPB', 'VNB', 'vccd1', 'vssd1') and net:
            by_inst.setdefault(pin.rsplit('/', 1)[0], set()).add(net)
    result = []
    for name in delta['added']:
        master = audit['instances'][name][0]
        nets = sorted(by_inst.get(name, ()))
        result.append({'instance': name, 'master': master, 'signal_nets': nets,
                       'on_clock': bool(set(nets) & clock_nets),
                       'kind': 'diode' if '__diode_' in master else
                               'hold' if re.fullmatch(r'hold\d+', name) else 'other'})
    return {'count': len(result), 'diode_count': sum(r['kind'] == 'diode' for r in result),
            'hold_count': sum(r['kind'] == 'hold' for r in result),
            'on_clock_count': sum(r['on_clock'] for r in result), 'rows': result}


def history(scratch, parent_sha, *, partial=False):
    root = scratch / ('outputs/K1_39' if partial else 'inputs/k1_39')
    if not partial:
        spec = guarded_spec(scratch / 'registration/pre_spec.json', parent_sha)
        verify_control_seal(root, spec, parent_sha)
    clone = read(scratch / 'inputs/k1_base/clock_clone_spec.json')
    previous = read(root / 'audits/k1-read/worker.json')
    result = {}
    for ordinal in (37, 38, 39):
        current = read(root / f'audits/{ordinal}/worker.json')
        delta = boundary(previous, current, clone)
        result[str(ordinal)] = {'delta': delta, 'additions': additions(delta, current, clone)}
        previous = current
    doc = {'strict_l70_original_pass': (None if partial else
            all(r['delta']['changes_count'] == 0 for r in result.values())),
           'complete_sealed_control': not partial,
           'allowlist': [], 'boundaries': result}
    write(scratch / 'evaluation/k1_39_history.json', doc)
    return doc


def verify_antenna_measurement(root, job):
    measurement = read(root / 'check-antennas/measurement.json')
    require(measurement == job['antenna_measurement'], 'Antenna job/measurement mismatch')
    require(measurement['level'] == 'GRT' and measurement['routing'] == 'full_chip_auxiliary'
            and measurement['step_id'] == 'T052.CheckGRTAntennas'
            and measurement['input_views_unchanged'] is True
            and measurement['exports_design_views'] is False
            and measurement['used_for_sta_clock'] is False
            and measurement['replaces_post_DRT_check'] is False,
            'Invalid auxiliary antenna measurement policy')
    require(job['sta_clock_routing'] == 'K1_39_incremental_eco_replay', 'STA routing policy drift')
    require(measurement['source_view_sha256'] ==
            {key: sha(path) for key, path in views(root / job['final_views_dir']).items()},
            'Antenna measured different design views')
    require(set(measurement['artifacts']) ==
            {'after_grt.guide', 'reports/antenna.rpt', 'reports/antenna_summary.rpt'},
            'Missing antenna artifacts')
    for rel, digest in measurement['artifacts'].items():
        require(sha(root / 'check-antennas' / rel) == digest, 'Antenna artifact hash mismatch')
    from fix4_i4b_common import antenna_count
    require(antenna_count(read(root / 'check-antennas/state_out.json')) ==
            measurement['antenna_count'] == job['antenna_count'], 'Antenna metric mismatch')
    return measurement


def evaluate_candidate(repo, scratch, home, variant, parent_sha):
    inputs = scratch / 'inputs'
    root = scratch / 'outputs' / variant
    dest = scratch / 'evaluation'
    dest.mkdir(exist_ok=True)
    historical = history(scratch, parent_sha)
    job = read(root / 'job_done.json')
    antenna_measurement = verify_antenna_measurement(root, job)
    # Keep the complete unchanged I4 score, including original K1 L70 and d39 gates.
    original = i4.evaluate_i4_run(root, repo, dest, home,
              inputs / 'worker_pre_spec.json', inputs / 'worker_pre_spec.sha256',
              variant, dest / f'{variant}.i4.json', inputs)
    k139 = inputs / 'k1_39'
    k139_audit = read(k139 / 'audits/39/worker.json')
    final = read(root / 'audits/openroad-resizertimingpostgrt/worker.json')
    clone = read(k139 / 'clock_clone_spec.json')
    base_clock = read(repo / 'SoC/reports/m6-l2/soc-T052/BASE-r2/clock-leaves.json')
    clock = i4._evaluate_clock_deltas_i4(root, k139, base_clock, clone, final, k139_audit)
    require(clock['total_leaves'] == 3001, 'Expected exactly 3001 clock leaves')
    exceptions = set(read(repo / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    base = home / 'soc-teleport-agy3-r2/SoC/openlane/soc/runs/soc-T052-BASE-r2'
    grt = _evaluate_grt_violations_and_worsened(root, k139, base / 'd39/sta', base / 'd36/sta',
                                               exceptions, final, k139_audit)
    ins = read(root / '40-soc-insertchannelwaypoints/insertion.json')
    delta = boundary(k139_audit, final, clone)
    buffers = {b['instance'] for b in ins['buffers']}
    swaps = {s['instance'] for s in ins['swaps']}
    allowed_swaps = {r['pin'].rsplit('/', 1)[0] for r in
                    read(repo / 'SoC/reports/m6-l2/soc-T052/whitelist.json')['logic']} - {'_22312_'}
    insertion_ok = (not delta['removed'] and swaps <= allowed_swaps
                    and set(delta['added']) == buffers
                    and all(change['instance'] in buffers | swaps for change in delta['changes'])
                    and ins['l70_invariant']['baseline_non_swapped_diffs'] == 0
                    and ins['l70_invariant']['k1_clock_diffs'] == 0
                    and ins['evictions'] == [])
    macro = original['zero_margin_residual']['macro_summary']
    macro_ok = all(number(macro[key], 'macro ' + key) == 51
                   for key in ('total', 'env_pass', 'stub_le_25', 'cap_le_018'))
    formula = compose_verdict(original['verdict'],
              clock['outside_4roots_max_abs_delta_vs_k1_raw_ns'],
              grt['vs_k1']['new_non_exception_count'], historical['strict_l70_original_pass'],
              insertion_ok, job['antenna_count'], job['pass2_converged'], macro_ok)
    control_job = read(k139 / 'job_done.json')
    require(set(control_job['grt_overflow_standard_steps']) == {'38', '39'}, 'Standard-step overflow missing')
    control_routing_pass = all(number(value, 'standard-step overflow') == 0
                              for value in control_job['grt_overflow_standard_steps'].values())
    formula = {key: passed and control_routing_pass for key, passed in formula.items()}
    result = {'variant': variant, 'status': 'MEASURED', 'parent_pre_spec_sha256': parent_sha,
              'original_i4_verdict': original['verdict'],
              'raw_d39_metrics': original['clock_analysis']['raw'],
              'gate_metrics': original['g40_metrics'],
              'clock_vs_k1_39_and_d39_d36': clock,
              'grt_vs_k1_39_d39_d36': grt,
              'strict_l70_original_pass': historical['strict_l70_original_pass']
                                           and original['l70_invariant']['l70_pass'],
              'l70_k1_39_insertion_pass': insertion_ok,
              'l70_k1_39_to_candidate_delta': delta,
              'macro_51_pass': macro_ok, 'macro_summary': macro, 'antenna_count': job['antenna_count'],
              'antenna_measurement': antenna_measurement,
              'sta_clock_routing': job['sta_clock_routing'],
              'control_routing_pass': control_routing_pass,
              'buffers': job['buffers'], 'pass2_converged': job['pass2_converged'],
              'residual_slew_cap': [original['g40_metrics']['zero_margin_residual_upper_slew'],
                                    original['g40_metrics']['zero_margin_residual_upper_cap']],
              'offline_formula_pass': formula, 'offline_screen_pass': all(formula.values()),
              'pin_access': None, 'calibrated_model': None, 'full_gates_pass': None,
              'plan_compatible': False, 'plan_conflict': 'plan.json:529 inserts before 37/38/39; H-B inserts after 39',
              'post_DRT_antenna': None, 'DRT': None, 'RCX': None, 'Magic': None}
    write(dest / f'{variant}.json', result)
    return result


def evaluate_control(repo, scratch, home, parent_sha):
    historical = history(scratch, parent_sha)
    root = scratch / 'inputs/k1_39'
    clone = read(root / 'clock_clone_spec.json')
    aud = read(root / 'audits/39/worker.json')
    k1 = home / 't052-fix4-A-scratch/a3/variants/K1'
    clock = i4._evaluate_clock_deltas_i4(root, k1,
            read(repo / 'SoC/reports/m6-l2/soc-T052/BASE-r2/clock-leaves.json'), clone, aud,
            read(k1 / 'audits/post-eco/worker.json'))
    require(clock['total_leaves'] == 3001, 'Expected exactly 3001 control clock leaves')
    # Validate all control reports with the same parser used by I4, and their source hashes.
    from evaluate_fix4_i import STA_RPTS
    from fix4_i4b_common import sha
    counts = {}
    coverage_missing, annotation_errors = 0, 0
    def_path = root / 'frozen/soc_top.def'
    components, _, terminals = i4.m.def_components_and_nets(def_path)
    conb = i4.m.def_conb_nets(components, terminals)
    for corner in i4.CORNERS_NOM:
        cdir = root / 'sta' / corner
        for report in STA_RPTS:
            path = cdir / (report + '.rpt')
            i4.m.require_single_marker(path.read_text(), path)
            if report != 'checks':
                coverage_missing += not bool(re.search(r'^\s*Startpoint:', path.read_text(), re.M))
        coverage_missing += i4.m.check_setup_coverage((cdir / 'coverage.rpt').read_text(),
                                                     terminals, conb)['missing_count']
        annotation = (cdir / 'annotation.rpt').read_text()
        context = read(cdir / 'annotation-context.json')
        derived_context = i4.m.annotation_context_from_def(def_path, annotation)
        matches = re.findall(r'(?im)^Found (\d+) (?:partially )?unannotated drivers\.', annotation)
        unannotated = {i4.m.norm(pin) for pin in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', annotation)}
        annotation_errors += len(unannotated - set(context['exempt']))
        annotation_errors += not (len(matches) == 2 and int(matches[1]) == 0
            and len(unannotated) == int(matches[0]) and context['exempt'] == derived_context['exempt'])
        worker = read(cdir / 'worker.json')
        require(worker['complete'] == 'T052_COMPLETE', 'Incomplete control STA')
        require(worker['source_hashes'], 'Missing control STA source hashes')
        required = [str(Path('/out/sta') / corner / (name + '.rpt')) for name in STA_RPTS]
        required += [str(Path('/out/sta') / corner / name) for name in
                     ('leaves.tsv', 'annotation-context.json', 'fresh.guide')]
        required += ['/out/frozen/soc_top' + ext for ext in ('.odb', '.def', '.nl.v', '.pnl.v', '.sdc')]
        if corner == 'nom_ss_100C_1v60':
            required.append('/out/sta/' + corner + '/segments.json')
        require(all(key in worker['source_hashes'] for key in required), 'Missing control STA source-hash key')
        require(set(worker['clock_sink_universe']) ==
                {row['pin'] for row in i4.csv.DictReader((cdir / 'leaves.tsv').open(), delimiter='\t')},
                'Control clock universe missing')
        for raw, expected in worker['source_hashes'].items():
            path = i4._map_container_path(raw, root, scratch / 'inputs', home / 'm6-pdk', repo)
            require(path.is_file() and sha(path) == expected, f'Control STA source mismatch: {raw}')
        counts[corner] = len(worker['source_hashes'])
    audit_errors = {key: sum(row['expected'] != row['observed'] for row in rows)
                    for key, rows in aud['comparisons'].items()}
    require(all(key in audit_errors for key in ('placement_errors', 'pg_errors', 'topology_errors')),
            'Control audit counters missing')
    job = read(root / 'job_done.json')
    require(set(job['grt_overflow_by_corner']) == set(i4.CORNERS_NOM), 'Control overflow corner missing')
    overflows = {key: number(value, 'control overflow ' + key)
                 for key, value in job['grt_overflow_by_corner'].items()}
    result = {'variant': 'K1_39', 'status': 'MEASURED', 'parent_pre_spec_sha256': parent_sha,
              'strict_l70_original_pass': historical['strict_l70_original_pass'],
              'clock_vs_k1_d39_d36': clock, 'verified_sta_source_counts': counts,
              'audit_error_counts': audit_errors, 'coverage_missing': coverage_missing,
              'guide_annotation_errors': annotation_errors, 'grt_overflow_by_corner': overflows,
              'grt_overflow_standard_steps': job['grt_overflow_standard_steps'],
              'antenna_count': number(job['antenna_count'], 'control antenna'),
              'offline_screen_pass': None, 'full_gates_pass': None,
              'plan_compatible': False, 'pin_access': None}
    write(scratch / 'evaluation/K1_39.json', result)
    return result
