"""P2.3 final electrical audit, shared by the STA step and host collector."""
from decimal import Decimal
from pathlib import Path
import json
import re

CORNERS = {f'{rc}_{pvt}' for rc in ('nom','min','max')
           for pvt in ('tt_025C_1v80','ss_100C_1v60','ff_n40C_1v95')}
CLOCKS = ('clknet_leaf_69_clk','clknet_leaf_459_clk','clknet_leaf_461_clk',
          'clknet_3_4_0_clk','clknet_6_33__leaf_clk')
ROW = re.compile(r'^(\S+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+\((MET|VIOLATED)\)$')


def number(value):
    if isinstance(value,bool) or not isinstance(value,(str,int,float,Decimal)):
        raise ValueError(f'Invalid electrical number: {value!r}')
    n=Decimal(str(value))
    if not n.is_finite():raise ValueError(f'Non-finite electrical number: {value!r}')
    return n


def tables(path, clock=None):
    """Parse full-precision constrained checks; missing evidence never means 0."""
    text=Path(path).read_text()
    marker='H1_P2_CHECKS_COMPLETE' if clock is None else 'H1_P2_CLOCK_COMPLETE '+clock
    if text.splitlines().count(marker)!=1:raise ValueError(f'Missing/duplicate completion: {path}')
    section=None;rows=[];seen=set()
    for line in text.splitlines():
        if line=='max slew':section='slew'
        elif line=='max capacitance':section='cap'
        elif line.startswith('H1_P2_'):section=None
        m=ROW.fullmatch(line.strip()) if section else None
        if m:
            pin,limit,actual,slack,status=m.groups()
            pin=pin.replace('\\','')
            key=(section,pin)
            if key in seen:raise ValueError(f'Duplicate check: {key}')
            seen.add(key)
            limit,actual,slack=map(number,(limit,actual,slack))
            if limit<=0 or actual<0 or ((actual>limit)!=(status=='VIOLATED')):
                raise ValueError(f'Invalid electrical row: {line}')
            rows.append({'check':section,'pin':pin,'limit':str(limit),'actual':str(actual),
                         'ratio':str(actual/limit),'violated':status=='VIOLATED'})
        elif '(VIOLATED)' in line or '(MET)' in line:
            raise ValueError(f'Unparsed electrical row: {line}')
    if clock and {r['check'] for r in rows}!={'slew','cap'}:
        raise ValueError(f'Incomplete constrained clock checks: {clock}')
    return rows


def pin_nets(snapshot):
    result={}
    for inst,data in snapshot['instances'].items():
        for pin,p in data['pins'].items():
            name=(inst+'/'+pin).replace('\\','')
            if name in result:raise ValueError('Non-bijective normalized pin names')
            result[name]=p['net'].replace('\\','') if p['net'] else None
    return result


def audit_electrical(before,after,reference,measured,metrics,exceptions,clock_reference,clock_measured,clock_nets=CLOCKS):
    """Fail on new named violations, per-pin clock regression or timing limits.

    Old cells include pins reconnected to target descendants. All new-cell
    violations are also rejected by the existing 5.2 gate. No cap exemption.
    """
    if not (set(reference)==set(measured)==set(clock_reference)==set(clock_measured)==CORNERS):
        raise ValueError('Exactly nine RC/PVT corners required')
    oldpins=pin_nets(before);newpins=pin_nets(after)
    oldnets={n.replace('\\',''):v for n,v in before['nets'].items()}
    if len(oldnets)!=len(before['nets']):raise ValueError('Non-bijective normalized net names')
    errors=[];new_errors=[];clock_regressions=[];clock_comparisons=[];timing={};counts={}
    oldset=set();newset=set()
    clock_coverage_changes=[]
    for corner in sorted(CORNERS):
        def checked_rows(rows):
            out={}
            for row in rows:
                key=(row['check'],row['pin'])
                if key in out or row['check'] not in ('slew','cap'):
                    raise ValueError('Duplicate/unknown check')
                limit=number(row['limit']);actual=number(row['actual'])
                if limit<=0 or actual<0 or bool(row['violated'])!=(actual>limit):
                    raise ValueError('Invalid actual/limit/violation flag')
                out[key]=row
            return out
        ref=checked_rows(reference[corner]);cur=checked_rows(measured[corner])
        if any(p not in oldpins for _,p in ref):raise ValueError('Unmapped d42 check pin')
        if any(p not in newpins for _,p in cur):raise ValueError('Unmapped final check pin')
        for rows,dest in ((ref,oldset),(cur,newset)):
            dest.update((corner,k,p) for (k,p),r in rows.items()
                        if r['violated'] and not (k=='slew' and p in exceptions))
        counts[corner]={}
        for kind in ('slew','cap'):
            count=sum(k==kind and r['violated'] for (k,p),r in cur.items())
            metric=number(metrics[f'design__max_{kind}_violation__count__corner:{corner}'])
            if count!=metric:raise ValueError(f'Truncated final checks: {corner} {kind}')
            counts[corner][kind]=count
            counts[corner][kind+'_outside_exceptions']=sum(k==kind and r['violated']
                and not (kind=='slew' and p in exceptions) for (k,p),r in cur.items())
        for (kind,pin),row in cur.items():
            if not row['violated'] or (kind=='slew' and pin in exceptions):continue
            if (kind,pin) not in ref or not ref[kind,pin]['violated']:
                record={'corner':corner,'check':kind,'pin':pin,'net':newpins[pin],
                        'old_cell':pin in oldpins,'actual':row['actual'],'limit':row['limit']}
                new_errors.append(record)
                errors.append(['new_slew_cap_violation',record])
        if set(clock_reference[corner])!=set(clock_nets) or set(clock_measured[corner])!=set(clock_nets):
            raise ValueError('All five Probe 1 clock nets required')
        for net in clock_nets:
            if oldnets.get(net,{}).get('type')!='CLOCK':raise ValueError('Clock baseline mismatch')
            cr=checked_rows(clock_reference[corner][net]);cm=checked_rows(clock_measured[corner][net])
            # Validate names even in mismatching coverage; a typo is data error.
            if any(oldpins.get(p)!=net for _,p in cr) or any(newpins.get(p)!=net for _,p in cm):
                raise ValueError('Unmapped clock check')
            if not cr or set(cr)!=set(cm):
                clock_coverage_changes.append({'corner':corner,'net':net,
                    'status':'không so sánh được',
                    'reference_check_pins':sorted(cr),'measured_check_pins':sorted(cm),
                    'reference_only':sorted(set(cr)-set(cm)),
                    'measured_only':sorted(set(cm)-set(cr)),
                    'symmetric_difference':sorted(set(cr)^set(cm))})
                continue
            for (kind,pin),row in cm.items():
                if oldpins.get(pin)!=net or newpins.get(pin)!=net:raise ValueError('Unmapped clock check')
                old=cr[kind,pin]
                rec={'corner':corner,'net':net,'check':kind,'pin':pin,'before':old,'after':row}
                clock_comparisons.append(rec)
                if number(row['limit'])!=number(old['limit']) or number(row['actual'])>number(old['actual']):
                    clock_regressions.append(rec);errors.append(['clock_pin_worse_than_d42',rec])
        timing[corner]={}
        for kind,minimum in (('setup',Decimal('4.0')),('hold',Decimal('0.010'))):
            slack=number(metrics[f'timing__{kind}__ws__corner:{corner}'])
            negative=number(metrics[f'timing__{kind}_vio__count__corner:{corner}'])
            timing[corner][kind+'_ns']=str(slack)
            timing[corner][kind+'_negative_paths']=str(negative)
            if slack<minimum or negative!=0:errors.append(['timing_gate',corner,kind,str(slack),str(negative)])
    return {'policy':'T045/P2.3','passed':False if errors else (None if clock_coverage_changes else True),
            'clock_status':'không so sánh được' if clock_coverage_changes else ('FAIL' if clock_regressions else 'PASS'),
            'sets':{'parent_count':len(oldset),'measured_count':len(newset),
                    'strict_subset':newset<oldset,'retained':sorted(oldset&newset),
                    'removed':sorted(oldset-newset),'added':sorted(newset-oldset)},
            'new_on_old_cells':sum(r['old_cell'] for r in new_errors),
            'new_on_new_cells':sum(not r['old_cell'] for r in new_errors),
            'clock_coverage_changed':bool(clock_coverage_changes),
            'clock_coverage_changes':clock_coverage_changes,
            'errors':errors,'corners':timing,'counts':counts,
            'new_violations':new_errors,'new_violation_count':len(new_errors),
            'new_unique_pins':len({r['pin'] for r in new_errors}),
            'clock_regressions':clock_regressions,'clock_regression_count':len(clock_regressions),
            'clock_pin_comparisons':clock_comparisons,'clock_comparison_count':len(clock_comparisons),
            'clock_nets':list(clock_nets),'setupmin_ns':str(min(number(x['setup_ns']) for x in timing.values())),
            'holdmin_ns':str(min(number(x['hold_ns']) for x in timing.values()))}


def audit_reports(before,after,baseline_sta,final_sta,metrics,exceptions,reference_metrics=None):
    if len(exceptions)!=208:raise ValueError('Exactly 208 named slew exceptions required')
    baseline_metrics=reference_metrics if reference_metrics is not None else json.loads((Path(baseline_sta)/'state_out.json').read_text(),parse_float=Decimal)['metrics']
    reference={};measured={};clock_reference={};clock_measured={}
    oldnets={n.replace('\\',''):v for n,v in before['nets'].items()}
    newnets={n.replace('\\',''):v for n,v in after['nets'].items()}
    changed={n for n,v in oldnets.items() if v['type']=='CLOCK' and v['wire']!=newnets.get(n,{}).get('wire')}
    selected=list(CLOCKS)+sorted(changed-set(CLOCKS))
    full=list(CLOCKS)+sorted(n for n,v in oldnets.items() if v['type']=='CLOCK' and n not in CLOCKS)
    indices={n:i for i,n in enumerate(full)}
    for corner in sorted(CORNERS):
        reference[corner]=tables(Path(baseline_sta)/corner/'h1-p2-checks.rpt')
        measured[corner]=tables(Path(final_sta)/corner/'h1-p2-checks.rpt')
        for kind in ('slew','cap'):
            if sum(r['check']==kind and r['violated'] for r in reference[corner])!=number(
                    baseline_metrics[f'design__max_{kind}_violation__count__corner:{corner}']):
                raise ValueError('Incomplete d42 check report')
        for dest,stage in ((clock_reference,baseline_sta),(clock_measured,final_sta)):
            dest[corner]={net:tables(Path(stage)/corner/f'h1-p2-clock-{i}.rpt',net)
                          for net in selected for i in [indices[net]]}
    return audit_electrical(before,after,reference,measured,metrics,exceptions,clock_reference,clock_measured,selected)


def validate_final_spefs(spefs,raw):
    if not isinstance(spefs,dict) or set(spefs)!={'nom_*','min_*','max_*'}:
        raise ValueError('Fresh final RCX must supply nom/min/max SPEFs')
    for value in spefs.values():
        path=Path(value)
        if (not path.is_relative_to(Path(raw)) or not path.parent.parent.name.endswith('-openroad-rcx')
                or not path.is_file() or not path.stat().st_size):
            raise ValueError('Missing/inherited SPEF, expected final OpenROAD.RCX: '+str(path))
