"""L61: replay the actual T045 gate on saved STA plus adversarial host fixtures."""
import ast
from copy import deepcopy
from decimal import Decimal
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
from audit_electrical_t045 import audit_reports, audit_electrical, tables, CORNERS, CLOCKS, validate_final_spefs
from evaluate_t045 import evaluate, register_baseline, read_snapshot
from collect_t045 import saved_metrics, collect
import audit_t045 as physical
from selector_t045 import forest
from supervise_t045 import check_authorization
from prepare_t045 import initial_state

BASE=Path(__file__).resolve().parent.parent;ROOT=BASE.parents[3]
OLD=BASE.parent/'soc-T044-H1';RAW=OLD/'runtime/runs/soc-T044-H1-2'
OUT=BASE/'offline-gates'
checks={};inputs={}


def remember(path):
    with Path(path).open('rb') as f:inputs[str(Path(path).relative_to(ROOT))]=hashlib.file_digest(f,'sha256').hexdigest()


def dump(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,default=str)+'\n')


def expect_error(fn):
    try:fn()
    except (ValueError,AssertionError,KeyError,FileNotFoundError):return
    raise AssertionError('Invalid input accepted')


def inventory():
    return {str(p):[p.stat().st_size,p.stat().st_mtime_ns] for d in
        (OLD/'runtime',OLD/'source-probe2',OLD/'offline-probe2',OLD/'soc-T044-H1-2')
        for p in d.rglob('*') if p.is_file()}


def main():
    # Pin expected results BEFORE invoking the new gate.
    expected={'d42_to_probe2':{'added':357,'removed':458,'retained':2206,'old':214,'new':143,
        'new_pins':99,'clock_coverage':15,'clock_comparisons':105,'clock_worse':56,'gate':'FAIL'},
        'probe2_self':{'count':2563,'added':0,'removed':0,'strict_subset':False,'gate':'PASS'},
        'parent_stage07_baseline':'NOT_MEASURED; future fresh same-view self-comparison required',
        'sites':{'stage07':90461,'historical_stage13':0},
        'forest':{'targets':315,'drivers':315,'driver_load_overlap':46},
        'unknown_clock_alone':'UNKNOWN; never PASS; persist differences',
        'missing_invalid_data':'DATA_ERROR; never zero or PASS'}
    dump('expected.json',expected)
    original=inventory()
    before=read_snapshot(OLD/'runtime/d42-manifest.json.gz')
    after=read_snapshot(RAW/'13-soc-t044h1finalaudit/final.json.gz')
    restored=read_snapshot(RAW/'03-soc-t044h1repair/restored.json.gz')
    baseline=RAW/'02-soc-t044h1baselinesta';final=RAW/'15-openroad-stapostpnr'
    metrics=saved_metrics(final)
    saved=json.loads((OLD/'offline-probe2/metrics-reconstructed.json').read_text())['metrics']
    assert metrics==saved
    exceptions=set(json.loads((ROOT/'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json').read_text()))
    result=evaluate(before,after,baseline,final,metrics,exceptions,OUT/'probe2-replay.json')
    assert result['status']=='FAIL' and result['new_violation_count']==357 and result['new_unique_pins']==99,result
    assert result['new_on_old_cells']==214 and result['new_on_new_cells']==143
    assert len(result['clock_coverage_changes'])==15 and result['clock_comparison_count']==105 and result['clock_regression_count']==56
    assert len(result['sets']['removed'])==458 and len(result['sets']['retained'])==2206
    assert result['clock_status']=='không so sánh được'
    for d in result['clock_coverage_changes']:
        assert d['status']=='không so sánh được' and d['symmetric_difference']
        assert d['reference_check_pins'] and d['measured_check_pins']
    ff='max_ff_n40C_1v95'
    assert result['counts'][ff]['cap']==282
    assert sum(x['corner']==ff and x['check']=='cap' for x in result['new_violations'])==13
    checks['actual_saved_18_check_90_clock_reports_new_gate_no_crash']=True
    print('PASS saved Probe2 replay',flush=True)
    checks['equal_total_282_detects_13_new_cap_names']=True
    r=evaluate(after,after,final,final,metrics,exceptions,OUT/'probe2-self.json',metrics)
    assert r['status']=='PASS' and r['sets']['measured_count']==2563
    assert not r['sets']['added'] and not r['sets']['removed'] and not r['sets']['strict_subset']
    checks['historical_self_is_not_stage07_electrical_baseline']=True
    selector=json.loads((BASE/'selector.json').read_text())
    f=forest(restored,selector['roots'],selector['children'])
    assert len(f['anchors'])==len(f['drivers'])==315 and f['driver_load_overlap']==46
    expect_error(lambda:forest(restored,selector['roots'],selector['children'][:-1]))
    checks['real_stage07_restored_forest_315_and_missing_child_rejected']=True
    # Mutation B: a preexisting load outside the driver set must stop before locks.
    load='ANTENNA_1175'
    assert load in set(f['loads'])-set(f['drivers'])
    changed={**restored,'instances':dict(restored['instances'])}
    changed['instances'][load]={**restored['instances'][load],'dont_touch':True}
    for gate in (lambda:forest(changed,selector['roots'],selector['children']),
                 lambda:physical.graph(changed,set(f['anchors'])),
                 lambda:physical.audit(changed,changed,set(f['anchors']),'init',probe2=True)):
        try:gate()
        except AssertionError as error:
            assert 'Preexisting load dont-touch' in str(error) and load in str(error),str(error)
        else:raise AssertionError('Preexisting load dont-touch mutation accepted')
    assert restored['instances'][load]['dont_touch'] is False
    checks['mutation_B_preexisting_nondriver_load_dont_touch_FAIL_names_ANTENNA_1175']=True
    # Same-size malicious graph mutations; the exact production forest rejects.
    child=f['net_to_root'];netname=next(n for n in child if n.replace('\\','') in selector['children'])
    changed={**restored,'nets':dict(restored['nets'])}
    changed['nets'][netname]={**restored['nets'][netname],'ports':['UNEXPECTED']}
    expect_error(lambda:forest(changed,selector['roots'],selector['children']))
    driver=f['anchors'][netname]['driver'][0]
    changed={**restored,'instances':dict(restored['instances'])}
    changed['instances'][driver]={**restored['instances'][driver],'master':'sky130_fd_sc_hd__inv_1'}
    expect_error(lambda:forest(changed,selector['roots'],selector['children']))
    checks['real_forest_bterm_and_inverted_cascade_rejected']=True
    targets=set(f['anchors'])
    good=physical.audit(restored,restored,targets,'restored',probe2=True)
    assert good['passed'],good['errors']
    assert good['protected_wire_summary']['historical_probe2_count']==105
    assert good['protected_wire_summary']['delta_from_historical_probe2']==-105
    filled=physical.audit(restored,after,targets,'restored',probe2=True)
    assert filled['passed'],filled['errors'][:20]
    assert len(filled['new_instances'])==432618
    checks['actual_before_and_after_filler_keeps_all_stage07_cells_including_7414_decap']=True
    # Shallow structural copies preserve the true fixture while mutating one field.
    for key,badvalue in [('master','invalid'),('location',[-1,-1]),('orient','INVALID'),('status','UNPLACED')]:
        bad={**restored,'instances':dict(restored['instances'])}
        name=next(iter(restored['instances']));bad['instances'][name]={**restored['instances'][name],key:badvalue}
        r=physical.audit(restored,bad,targets,'restored',probe2=True)
        assert not r['passed'] and any(e[0]=='old_instance_'+key for e in r['errors'])
    checks['actual_parent_118009_old_cells_self_and_geometry_mutations']=True
    protected=next(n for n,v in restored['nets'].items() if n not in targets and v['type']=='SIGNAL')
    for key,badvalue in [('terms',[]),('ports',['BAD']),('guides',[]),('pdn',[['BAD']])]:
        # Use a protected net with real guides for that mutation.
        n=protected if key!='guides' else next(n for n,v in restored['nets'].items() if n not in targets and v['type']=='SIGNAL' and v['guides'])
        bad={**restored,'nets':dict(restored['nets'])};bad['nets'][n]={**restored['nets'][n],key:badvalue}
        assert not physical.audit(restored,bad,targets,'restored',probe2=True)['passed'],key
    checks['actual_parent_terms_ports_guides_PDN_still_hard']=True
    # Lock state must preserve all original geometry and lock exactly 315 drivers.
    locked={**restored,'instances':{},'nets':{}}
    for n,d in restored['instances'].items():locked['instances'][n]={**d,'status':'FIRM' if d['status']=='PLACED' else d['status'],
        'dont_touch':d['dont_touch'] or n in set(f['drivers'])}
    for n,d in restored['nets'].items():locked['nets'][n]={**d,'dont_touch':d['dont_touch'] or (n not in targets and d['type'] not in ('POWER','GROUND'))}
    assert physical.audit(restored,locked,targets,'init',probe2=True)['passed']
    bad={**locked,'instances':dict(locked['instances'])};d=f['drivers'][0]
    bad['instances'][d]={**locked['instances'][d],'dont_touch':False}
    assert not physical.audit(restored,bad,targets,'init',probe2=True)['passed']
    checks['actual_parent_lock_cascade_and_illegal_unlock_rejected']=True
    print('PASS parent physical invariants',flush=True)
    # Keep the real rows, but trim irrelevant snapshot pins for repeated math tests.
    ref={c:tables(baseline/c/'h1-p2-checks.rpt') for c in CORNERS}
    cur={c:tables(final/c/'h1-p2-checks.rpt') for c in CORNERS}
    cr={c:{n:tables(baseline/c/f'h1-p2-clock-{i}.rpt',n) for i,n in enumerate(CLOCKS)} for c in CORNERS}
    cm={c:{n:tables(final/c/f'h1-p2-clock-{i}.rpt',n) for i,n in enumerate(CLOCKS)} for c in CORNERS}
    names={r['pin'] for groups in (ref,cur) for rows in groups.values() for r in rows}
    names.update(r['pin'] for groups in (cr,cm) for nets in groups.values() for rows in nets.values() for r in rows)
    def trim(s):
        inst={}
        for i,d in s['instances'].items():
            pins={p:v for p,v in d['pins'].items() if (i+'/'+p).replace('\\','') in names}
            if pins:inst[i]={'pins':pins}
        return {'instances':inst,'nets':s['nets']}
    b=trim(before);a=trim(after)
    # Coverage mismatch alone yields UNKNOWN, even when every numeric gate passes.
    met={**metrics}
    unknown=audit_electrical(a,a,cur,cur,met,exceptions,cm,cm)
    assert unknown['passed'] is True
    reduced=deepcopy(cm);c=sorted(CORNERS)[0];n=CLOCKS[0];reduced[c][n]=reduced[c][n][1:]
    unknown=audit_electrical(a,a,cur,cur,met,exceptions,cm,reduced)
    assert unknown['passed'] is None and unknown['clock_status']=='không so sánh được'
    dump('unknown-clock.json',unknown)
    checks['coverage_difference_alone_UNKNOWN_never_PASS']=True
    for c in CORNERS:
        for kind,minimum in [('setup',Decimal('4')),('hold',Decimal('0.010'))]:
            m={**met,f'timing__{kind}__ws__corner:{c}':str(minimum)}
            assert audit_electrical(a,a,cur,cur,m,exceptions,cm,cm)['passed'] is True
            m[f'timing__{kind}__ws__corner:{c}']=str(minimum-Decimal('1e-24'))
            assert audit_electrical(a,a,cur,cur,m,exceptions,cm,cm)['passed'] is False
    checks['all_9_corners_exact_4ns_001ns_and_1e24_below']=True
    for value in ('NaN','Infinity','-Infinity'):
        m={**met,f'timing__hold__ws__corner:{c}':value}
        expect_error(lambda:audit_electrical(a,a,cur,cur,m,exceptions,cm,cm))
    expect_error(lambda:audit_electrical(a,a,{c:cur[c]},cur,met,exceptions,cm,cm))
    r=deepcopy(cur);r[c].append(r[c][0]);expect_error(lambda:audit_electrical(a,a,r,cur,met,exceptions,cm,cm))
    checks['nonfinite_duplicate_missing_corner_rejected']=True
    with tempfile.TemporaryDirectory(prefix='t045-gate-') as td:
        td=Path(td);original_text=(final/c/'h1-p2-checks.rpt').read_text()
        for label,text in [('marker',original_text.replace('H1_P2_CHECKS_COMPLETE','')),
                           ('duplicate',original_text.replace('H1_P2_CHECKS_COMPLETE','H1_P2_CHECKS_COMPLETE\nH1_P2_CHECKS_COMPLETE')),
                           ('nonfinite','max slew\nBAD NaN Infinity 0 (VIOLATED)\nH1_P2_CHECKS_COMPLETE\n')]:
            p=td/(label+'.rpt');p.write_text(text);expect_error(lambda:tables(p))
        checks['real_report_marker_truncated_and_nonfinite_rows_rejected']=True
        # Wrapper always writes diagnostics for missing data, before a failure exit.
        result=evaluate(before,after,baseline,td,metrics,exceptions,td/'data-error.json')
        assert result['status']=='DATA_ERROR' and json.loads((td/'data-error.json').read_text())['error']
        result=collect(td,td/'missing-raw')
        assert result['collector_exit']==1 and (td/'collection.json').is_file()
        checks['collector_and_shared_gate_write_before_failure']=True
        # Registration uses a same-view historical fixture; no actual RCX is claimed.
        baseline_metrics=json.loads((baseline/'state_out.json').read_text(),parse_float=Decimal)['metrics']
        result=register_baseline(before,baseline,baseline_metrics,exceptions,metrics,td/'baseline-fixture.json')
        assert len(result['metrics'])==len(result['delta_from_historical'])==54
        assert result['delta_from_historical']['design__max_slew_violation__count__corner:max_ss_100C_1v60']=='55'
        checks['baseline_registration_same_view_not_forced_equal_to_historical']=True
    state=json.loads((RAW/'10-checker-wirelength/state_out.json').read_text())
    clean=initial_state(state)
    assert clean['metrics']=={} and clean['spef'] is None and clean['sdf'] is None and clean['lib'] is None
    assert clean['odb'].endswith('/07-odb-reportdisconnectedpins/soc_top.odb') and clean['sdc'].endswith('/03-soc-t044h1repair/soc_top.sdc')
    checks['initial_state_drops_stale_metrics_SPEF_STA_views']=True
    state=json.loads((final/'state_in.json').read_text())
    spefs={k:str(OLD/'runtime'/Path(v).relative_to('/out')) for k,v in state['spef'].items()}
    validate_final_spefs(spefs,RAW)
    bad=dict(spefs);bad['nom_*']=str(RAW/'01-soc-t044h1baselinercx/nom/soc_top.nom.spef')
    expect_error(lambda:validate_final_spefs(bad,RAW))
    checks['final_SPEF_baseline_substitution_rejected']=True
    expect_error(check_authorization)
    checks['pending_independent_review_blocks_before_any_process']=True
    from regression_flow_t045 import test_tcl,test_final_sta
    checks.update(test_tcl(restored))
    checks.update(test_final_sta(before,after,baseline,final,metrics,exceptions,spefs,RAW))
    # These are actual data hashes; not AST-only tests or the archived P2 suite.
    for stage in (baseline,final):
        for p in stage.rglob('*'):
            if p.is_file() and (p.name in ('h1-p2-checks.rpt','sta.log','state_in.json','state_out.json') or p.name.startswith('h1-p2-clock')):remember(p)
    for p in [OLD/'runtime/d42-manifest.json.gz',RAW/'13-soc-t044h1finalaudit/final.json.gz',
              RAW/'03-soc-t044h1repair/restored.json.gz',ROOT/'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json']:remember(p)
    assert original==inventory(), 'Read-only T044 input tree changed'
    for n,wanted in inputs.items():
        with (ROOT/n).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==wanted
    checks['T044_input_inventory_unchanged_and_all_consumed_hashes_rechecked']=True
    dump('input-hashes.json',inputs)
    dump('regression.json',{'passed':len(checks),'checks':checks,'input_files':len(inputs),
        'method':'T045 actual gate on saved STA; physical snapshot mutations; host only; no EDA',
        'original_inventory_files':len(original),'stage07_electrical_baseline':'NOT_MEASURED'})
    print('T045_REGRESSION',len(checks),'PASS')


if __name__=='__main__':main()
