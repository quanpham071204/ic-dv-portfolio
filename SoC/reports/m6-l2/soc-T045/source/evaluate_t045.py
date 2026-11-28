"""Shared report collector; always persist data errors and UNKNOWN before exit."""
import gzip
import json
from decimal import Decimal
from pathlib import Path
from audit_electrical_t045 import audit_reports, CORNERS, number, tables

PREFIXES=('design__max_slew_violation__count','design__max_cap_violation__count',
          'timing__setup__ws','timing__hold__ws','timing__setup_vio__count','timing__hold_vio__count')


def electrical_metrics(metrics):
    result={f'{p}__corner:{c}':str(number(metrics[f'{p}__corner:{c}']))
            for p in PREFIXES for c in sorted(CORNERS)}
    assert len(result)==54
    return result


def read_snapshot(path):
    with gzip.open(path,'rt') as f:return json.load(f)


def evaluate(before,after,baseline,final,metrics,exceptions,output,reference_metrics=None):
    try:
        result=audit_reports(before,after,baseline,final,metrics,exceptions,reference_metrics)
        result['status']='PASS' if result['passed'] is True else ('FAIL' if result['passed'] is False else 'UNKNOWN')
    except Exception as exc:
        result={'status':'DATA_ERROR','passed':False,'error':f'{type(exc).__name__}: {exc}'}
    Path(output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return result


def compare_named_sets(reference,measured,exceptions):
    """Observation against a historical view; never replace the direct-parent gate."""
    if set(reference)!=CORNERS or set(measured)!=CORNERS:
        raise ValueError('Exactly nine named-set corners required')
    def keys(groups):
        return {(c,r['check'],r['pin']) for c,rows in groups.items() for r in rows
                if r['violated'] and not (r['check']=='slew' and r['pin'] in exceptions)}
    old,new=keys(reference),keys(measured)
    return {'reference_count':len(old),'measured_count':len(new),'strict_subset':new<old,
            'retained':sorted(old&new),'removed':sorted(old-new),'added':sorted(new-old)}


def report_sets(stage):
    return {c:tables(Path(stage)/c/'h1-p2-checks.rpt') for c in sorted(CORNERS)}


def register_baseline(before,sta,metrics,exceptions,historical,output,historical_sta=None):
    # This uses fresh reports, never the inherited metrics of the stage07 state.
    result=evaluate(before,before,sta,sta,metrics,exceptions,output,reference_metrics=metrics)
    if result['status']!='PASS':raise ValueError('Fresh stage07 baseline failed self-check')
    fresh=electrical_metrics(metrics);history=electrical_metrics(historical)
    result.update(origin='FRESH_STAGE07_RCX_STA',metrics=fresh,
        historical_view='Probe 2 after FillInsertion; not the T045 electrical parent',
        delta_from_historical={k:str(Decimal(v)-Decimal(history[k])) for k,v in fresh.items()})
    if historical_sta is not None:
        result['named_set_delta_from_historical']=compare_named_sets(report_sets(historical_sta),report_sets(sta),exceptions)
    Path(output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return result
