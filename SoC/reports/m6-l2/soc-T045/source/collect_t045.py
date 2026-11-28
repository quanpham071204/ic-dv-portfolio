"""Collect diagnostics on failure too; replay the exact final-STA electrical gate."""
import json
from datetime import datetime, timezone
from pathlib import Path
import re
from decimal import Decimal
from evaluate_t045 import evaluate, read_snapshot, electrical_metrics, report_sets, compare_named_sets
from audit_electrical_t045 import CORNERS, validate_final_spefs, pin_nets, tables, number

BASE=Path(__file__).resolve().parent.parent
ROOT=BASE.parents[3]


def saved_metrics(sta):
    metrics={}
    for c in sorted(CORNERS):
        text=(sta/c/'sta.log').read_text()
        for key,value in re.findall(r'%OL_METRIC_[IF]\s+(\S+)\s+(\S+)',text):
            if '__corner:' in key and key.endswith(':'+c):
                if key in metrics:raise ValueError('Duplicate STA metric '+key)
                metrics[key]=value
    return electrical_metrics(metrics)


def one(raw,pattern):
    paths=list(raw.glob(pattern))
    if len(paths)!=1:raise ValueError('Missing unique '+pattern)
    return paths[0]


def collect(out,raw):
    out=Path(out);raw=Path(raw)
    result={'collector_exit':1,'electrical':None,'status':'INCOMPLETE',
        'collected':datetime.now(timezone.utc).isoformat(),
        'baseline_stage07':'CHUA_KIEM','signoff':'CHUA_KIEM',
        'full_authorized':False,'eco2_authorized':False}
    try:
        supervision=json.loads((out/'supervisor-result.json').read_text())
        result['supervision']=supervision
        gates={}
        for p in [*raw.glob('*-soc-t045repair/*.json'),*raw.glob('*-soc-t045finalaudit/final.json')]:
            d=json.loads(p.read_text())
            if 'mode' in d and 'passed' in d:gates[p.stem]=d
        required={'locked','init','before-repair','repair','placement','pre-drt','post-drt','antenna-final','restored','final'}
        log=(out/'console.log').read_text()
        for r in re.findall(r'H1_DRT_BEGIN antenna-(\d+)',log):
            required.update({'antenna-before-'+r,'antenna-pre-drt-'+r,'antenna-'+r})
        result['missing_audits']=sorted(required-set(gates))
        result['failed_audits']=sorted(k for k,v in gates.items() if not v['passed'])
        result['audits']={k:{'passed':d['passed'],'errors':d['errors'],
            'protected_wire_summary':d['protected_wire_summary'],
            'protected_wire_changes':d['protected_wire_changes']} for k,d in gates.items()}
        historical=set(json.loads((BASE/'wire-reference.json').read_text())['protected_wire_names'])
        for d in result['audits'].values():
            names=set(d['protected_wire_changes'])
            d['comparison_to_historical_probe2']={'added_names':sorted(names-historical),
                'removed_names':sorted(historical-names),'same_name_set':names==historical}
        baseline=one(raw,'*-soc-t045baselinesta')
        registration=json.loads((baseline/'baseline-registration.json').read_text())
        if registration['origin']!='FRESH_STAGE07_RCX_STA' or registration['status']!='PASS':
            raise ValueError('Missing fresh stage07 electrical baseline')
        result['baseline_stage07']=registration
        sta=one(raw,'*-openroad-stapostpnr')
        state_in=json.loads((sta/'state_in.json').read_text(),parse_float=Decimal)
        spefs={k:str(raw.parents[1]/Path(v).relative_to('/out')) for k,v in state_in['spef'].items()}
        validate_final_spefs(spefs,raw)
        final_state=sta/'state_out.json'
        if final_state.exists():metrics=json.loads(final_state.read_text(),parse_float=Decimal)['metrics']
        else:
            metrics=saved_metrics(sta)
            result['metric_origin']='Diagnostics from saved STA logs; final state missing; original flow failure preserved'
        before=read_snapshot(raw.parents[1]/'parent.json.gz')
        after=read_snapshot(one(raw,'*-soc-t045finalaudit/final.json.gz'))
        exceptions=set(json.loads((ROOT/'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json').read_text()))
        electrical=evaluate(before,after,baseline,sta,metrics,exceptions,out/'electrical-audit.json')
        result['electrical']=electrical
        d42=BASE.parent/'soc-T044-H1/runtime/runs/soc-T044-H1-2/02-soc-t044h1baselinesta'
        result['named_set_comparison_to_T042_d']=compare_named_sets(report_sets(d42),report_sets(sta),exceptions)
        result['d42_comparison_role']='Historical observation; electrical acceptance uses fresh stage07 direct parent'
        checker_states={}
        # Antenna is measured by OpenROAD.CheckAntennas; do not accept a zero
        # inherited by some unrelated checker as proof that it ran here.
        for p in [*raw.glob('*-checker-*/state_out.json'),*raw.glob('*-openroad-checkantennas*/state_out.json')]:
            checker_states[p.parent.name]=json.loads(p.read_text())['metrics']
        result['checker_states']=sorted(checker_states)
        required_sources={'antenna__violating__nets':'-openroad-checkantennas',
            'antenna__violating__pins':'-openroad-checkantennas','route__drc_errors':'-checker-trdrc',
            'design__disconnected_pin__count':'-checker-disconnectedpins'}
        clean={k:any(d.get(k)==0 and stage in name for name,d in checker_states.items())
               for k,stage in required_sources.items()}
        result['completed_zero_checks']=clean
        result['physical_complete']=not result['missing_audits'] and not result['failed_audits'] and all(clean.values())
        result['status']='PASS' if (electrical['status']=='PASS' and result['physical_complete']
            and final_state.exists() and supervision['supervisor_exit']==0
            and 'H1_TECHNICAL_SEQUENCE_COMPLETE' in log) else 'FAIL'
        result['collector_exit']=0 if result['status']=='PASS' else 1
        result['_raw']=str(raw)
        result['predictions']=score_predictions(before,after,electrical,gates,result)
        result.pop('_raw',None)
    except Exception as exc:
        result['error']=f'{type(exc).__name__}: {exc}'
    prediction=json.loads((BASE/'prediction.json').read_text())
    result.setdefault('predictions',{})
    for name in prediction:result['predictions'].setdefault(name,{'score':'CHUA_KIEM'})
    (out/'collection.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,default=str)+'\n')
    (out/'collector-exit.txt').write_text(str(result['collector_exit'])+'\n')
    return result


def score_predictions(before,after,e,gates,result):
    prediction=json.loads((BASE/'prediction.json').read_text());values={};scores={}
    for c,d in e['counts'].items():
        values[c+'/slew']=d['slew_outside_exceptions'];values[c+'/cap']=d['cap_outside_exceptions']
    values.update(vi=e['sets']['measured_count'],new_old=e['new_on_old_cells'],new_new=e['new_on_new_cells'],
        new_old_pins=len({r['pin'] for r in e['new_violations'] if r['old_cell']}),
        new_new_pins=len({r['pin'] for r in e['new_violations'] if not r['old_cell']}),
        buffers=after['counts']['buffers'],buffer_delta=after['counts']['buffers']-before['counts']['buffers'],
        diodes=after['counts']['diodes'],diode_delta=after['counts']['diodes']-before['counts']['diodes'],
        setup=Decimal(e['setupmin_ns']),hold=Decimal(e['holdmin_ns']))
    if 'final' in gates:
        w=gates['final']['protected_wire_summary'];values.update(wire=w['count'],clock_wire=w['clock_count'])
        allowed=set(gates['final'].get('allowed_target_descendants',[]))
        if allowed and 'sets' in e:
            pinmap=pin_nets(after)
            for kind in ('slew','cap'):
                ratios=[number(r['actual'])/number(r['limit']) for r in e['new_violations']
                        if r['check']==kind and pinmap.get(r['pin']) in allowed]
                # Include retained violations using the real final reports too.
                sta=one(Path(result['_raw']),'*-openroad-stapostpnr') if '_raw' in result else None
                if sta:
                    ratios=[number(r['actual'])/number(r['limit']) for c in CORNERS
                        for r in tables(sta/c/'h1-p2-checks.rpt') if r['check']==kind
                        and pinmap.get(r['pin']) in allowed]
                    values['ratio_'+kind]=max(ratios,default=Decimal('1'))
    selector=json.loads((BASE/'selector.json').read_text())['targets']
    mapping={n.replace('\\',''):n for n in before['nets']}
    values['split']=sum(before['nets'][mapping[n]]['terms']!=after['nets'][mapping[n]]['terms'] for n in selector)
    values['hard_errors']=sum(len(d['errors']) for d in gates.values())
    for key,source in [('antenna_nets','antenna__violating__nets'),('antenna_pins','antenna__violating__pins'),
                       ('routing_drc','route__drc_errors'),('disconnected','design__disconnected_pin__count')]:
        if result['completed_zero_checks'][source]:values[key]=0
    for name,ranges in prediction.items():
        if not isinstance(ranges,dict):continue
        observations={k:values.get(k) for k in ranges}
        if any(v is None for v in observations.values()):score='CHUA_KIEM'
        else:score='DUNG' if all(Decimal(str(bounds[0]))<=observations[k]<=Decimal(str(bounds[1])) for k,bounds in ranges.items()) else 'SAI'
        scores[name]={'score':score,'observed':observations}
    return scores


if __name__=='__main__':
    out=BASE/'runtime/soc-T045-1';r=collect(out,BASE/'runtime/runs/soc-T045-1');raise SystemExit(r['collector_exit'])
