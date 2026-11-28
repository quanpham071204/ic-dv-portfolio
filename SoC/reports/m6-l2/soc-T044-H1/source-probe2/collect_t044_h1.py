"""Collect only completed H1 evidence; never replace untested results by zero."""
from collections import Counter
from datetime import datetime, timezone
import gzip
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
from decimal import Decimal
from audit_electrical_t044_h1 import audit_reports, validate_final_spefs

ROOT=Path(__file__).resolve().parents[5]
BASE=ROOT/'SoC/reports/m6-l2/soc-T044-H1'
OUT=BASE/'soc-T044-H1-2'
RAW=BASE/'runtime/runs/soc-T044-H1-2'


def load_gzip(path):
    with gzip.open(path,'rt') as f:return json.load(f)


def evaluate_final(sta,gates):
    sys.path.insert(0,str(ROOT/'SoC/openlane/soc'))
    from analyze_t042 import tables
    state=json.loads((sta/'state_out.json').read_text())
    metrics=state['metrics']
    # Container paths are mapped to the same host runtime, without accepting
    # baseline RCX views from this tag as a substitute for final RCX.
    spefs={k:str(BASE/'runtime'/v.removeprefix('/out/')) for k,v in state['spef'].items()
           if v.startswith('/out/')}
    validate_final_spefs(spefs,RAW)
    corners=json.loads((BASE/'preflight/resolved.json').read_text())['STA_CORNERS']
    assert len(corners)==9
    restored=load_gzip(next(RAW.glob('*-soc-t044h1finalaudit/final.json.gz')))
    before=load_gzip(BASE/'runtime/d42-manifest.json.gz')
    baselinesta=list(RAW.glob('*-soc-t044h1baselinesta'))
    assert len(baselinesta)==1, 'Missing unique fresh d42 STA'
    gate=load_gzip(OUT/'restored-audit.json.gz')
    targets={n.replace('\\','') for n in gate['allowed_target_descendants']}
    pinmap={('/'.join([i,p])).replace('\\',''):v['net'].replace('\\','')
            for i,inst in restored['instances'].items() for p,v in inst['pins'].items() if v['net']}
    exceptions=set(json.loads((ROOT/'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json').read_text()))
    electrical=audit_reports(before,restored,baselinesta[0],sta,
        json.loads((sta/'state_out.json').read_text(),parse_float=Decimal)['metrics'],exceptions)
    reference=list(csv.DictReader((ROOT/'SoC/reports/m6-l2/soc-T043/baseline/violations.csv').open()))
    measured={};ratios={'slew':[],'cap':[]};new_errors=[]
    for corner in corners:
        path=sta/corner/'checks.rpt'
        assert path.exists() and path.stat().st_size and path.stat().st_mtime >= __import__('datetime').datetime.fromisoformat((OUT/'started.txt').read_text().strip()).timestamp()
        rows=tables(path)
        counts={'slew_raw':sum(r['check']=='slew' for r in rows),'slew':0,'cap':0,'H1_slew':0,'H1_cap':0}
        old={(r['check'],r['pin']) for r in reference if r['corner']==corner and r['exempt']=='False'}
        for r in rows:
            if r['check']=='slew' and r['pin'] in exceptions:continue
            counts[r['check']]+=1
            if (r['check'],r['pin']) not in old:new_errors.append([corner,r['check'],r['pin']])
            if pinmap.get(r['pin']) in targets:
                counts['H1_'+r['check']]+=1;ratios[r['check']].append(r['ratio'])
        for kind in ('setup','hold'):
            counts[kind+'_ns']=metrics[f'timing__{kind}__ws__corner:{corner}']
            counts[kind+'_negative_paths']=metrics[f'timing__{kind}_vio__count__corner:{corner}']
        measured[corner]=counts
    assert len(state['spef'])==3
    for path in state['spef'].values():
        assert path.startswith('/out/runs/soc-T044-H1-2/'), 'Inherited SPEF is not final RCX'
    worst=measured['max_ss_100C_1v60']
    setup=min(r['setup_ns'] for r in measured.values());hold=min(r['hold_ns'] for r in measured.values())
    oldtargets=json.loads((ROOT/'SoC/reports/m6-l2/soc-T043/baseline/target-nets.json').read_text())['probe1_data_nets']
    named={n.replace('\\',''):n for n in before['nets']}
    split=sum(before['nets'][named[n]]['terms']!=restored['nets'][named[n]]['terms'] for n in oldtargets)
    buffer_delta=restored['counts']['buffers']-before['counts']['buffers']
    diode_delta=restored['counts']['diodes']-before['counts']['diodes']
    other_corners_ok=all(all(sum(r['check']==kind and r['exempt']=='False' and r['corner']==corner for r in reference)>=v[kind]
                        for kind in ('slew','cap')) for corner,v in measured.items() if corner!='max_ss_100C_1v60')
    pred={};thresholds={}
    def score(key,predicted,accepted):pred[key]='DUNG' if predicted else 'SAI';thresholds[key]=bool(accepted)
    score('chain_complete',True,True)
    score('old_cells_scope_clock_wire_guide',all(v['passed'] and not v['protected_wire_summary']['count'] for v in gates.values()),all(v['passed'] for v in gates.values()))
    score('H1_slew_maxSS',315<=worst['H1_slew']<=346,worst['H1_slew']<=346)
    score('H1_cap_maxSS',207<=worst['H1_cap']<=226,worst['H1_cap']<=226)
    score('chip_maxSS',316<=worst['slew']<=347 and 262<=worst['cap']<=281,worst['slew']<=347 and worst['cap']<=281 and not new_errors)
    score('other_corners',other_corners_ok,other_corners_ok and not new_errors)
    score('split_nets',18<=split<=72,1<=split<=72)
    score('buffers',22<=buffer_delta<=88,1<=buffer_delta<=88)
    score('diodes',0<=diode_delta<=88,0<=diode_delta<=88)
    score('setup',4<=setup<=5.5,setup>=4 and all(v['setup_negative_paths']==0 for v in measured.values()))
    score('hold',.010<=hold<=.060,hold>=.010 and all(v['hold_negative_paths']==0 for v in measured.values()))
    score('H1_ratios',max(ratios['slew'],default=0)<=1.66282 and max(ratios['cap'],default=0)<=1.43098,
          max(ratios['slew'],default=0)<=1.66282 and max(ratios['cap'],default=0)<=1.43098)
    cap_ratio=max((r['ratio'] for corner in corners for r in tables(sta/corner/'checks.rpt') if r['check']=='cap'),default=0)
    score('chip_cap_ratio',cap_ratio<=1.5837808417997097,cap_ratio<=1.5837808417997097)
    antenna=metrics.get('antenna__violating__nets')
    drc=metrics.get('route__drc_errors')
    disconnected=metrics.get('design__disconnected_pin__count')
    clean=antenna==drc==disconnected==0 and metrics.get('antenna__violating__pins')==0
    score('antenna_routing_disconnected',clean,clean)
    pred['KLayout_LVS_Magic']='CHUA_KIEM'
    wire=gates['post-drt']['protected_wire_summary']
    score('protected_wire_count_101',wire['count']==101,True)
    score('protected_clock_wire_count_5',wire['clock_count']==5,True)
    finalwire=gates['final']['protected_wire_summary']
    score('final_protected_wire_101_clock5',finalwire['count']==101 and finalwire['clock_count']==5,True)
    score('new_violation_count_0',electrical['new_violation_count']==0,electrical['new_violation_count']==0)
    score('clock_pin_regression_count_0',electrical['clock_regression_count']==0,electrical['clock_regression_count']==0)
    score('P2_3_electrical',electrical['passed'],electrical['passed'])
    return {'corners':measured,'setupmin_ns':setup,'holdmin_ns':hold,'split_nets':split,
            'buffer_delta':buffer_delta,'diode_delta':diode_delta,'new_errors':new_errors,
            'ratios':{k:max(v,default=0) for k,v in ratios.items()},'chip_cap_ratio':cap_ratio,
            'P2_3_electrical_audit':electrical,
            'predictions':pred,'thresholds':thresholds,'all_thresholds_pass':all(thresholds.values())}

def main():
 assert (OUT/'started.txt').exists(), 'No launched probe to collect'
 rc=int((OUT/'exit.txt').read_text())
 log=(OUT/'console.log').read_text(errors='replace')
 gates={}
 for p in [*RAW.glob('*-soc-t044h1repair/*.json'),*RAW.glob('*-soc-t044h1finalaudit/*.json')]:
  if p.name in ('config.json','state_in.json','or_metrics_out.json'):continue
  try:d=json.loads(p.read_text())
  except (ValueError,OSError):continue
  if 'passed' not in d or 'mode' not in d:continue
  errors=d['errors']
  gates[p.stem]={'passed':d['passed'],'mode':d['mode'],'counts_at_this_stage':d['counts'],
    'error_count':len(errors),'error_types':dict(Counter(e[0] for e in errors)),
    'error_sample':errors[:20],'outside_target_changed':d['outside_target_changed'],
    'clock_changed':d['clock_changed'],'new_instance_count':len(d['new_instances']),
    'legacy221_total':d['legacy221_total'],'legacy221_changed':d['legacy221_changed'],
    'changed_wire':sum(x['wire'] for x in d['changed_nets'].values()),
    'changed_guide':sum(x['guides'] or x['guide_via'] for x in d['changed_nets'].values()),
    'protected_wire_summary':d['protected_wire_summary'],
    'protected_wire_changes':d['protected_wire_changes'],
    'raw_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
  with gzip.open(OUT/(p.stem+'-audit.json.gz'),'wt') as f:json.dump(d,f,separators=(',',':'))
 failures={k:v for k,v in gates.items() if not v['passed']}
 required={'locked','init','before-repair','repair','placement','pre-drt','post-drt','antenna-final','restored','final'}
 for round in re.findall(r'H1_DRT_BEGIN antenna-(\d+)',log):
  required.update({'antenna-before-'+round,'antenna-pre-drt-'+round,'antenna-'+round})
 missing=sorted(required-set(gates))
 completed='H1_TECHNICAL_SEQUENCE_COMPLETE' in log and not failures and not missing
 # The original return code is retained independently from collection status.
 result={'started':(OUT/'started.txt').read_text().strip(),'finished':(OUT/'finished.txt').read_text().strip(),
  'original_flow_exit':rc,'technical_sequence_complete':completed,'gates':gates,
  'diode_delta_status':'delta diode: không kiểm, đã miễn theo quyết định',
  'first_failed_gate':next(iter(failures),None),'after_repair_signoff':'CHUA_KIEM',
  'final_electrical':None,'full_flow':'CHUA_KIEM','KLayout':'CHUA_KIEM','LVS':'CHUA_KIEM','Magic':'CHUA_KIEM',
  'missing_required_audits':missing,
  'prediction_rows':{'chain_complete':'SAI' if not completed else 'CHUA_KIEM',
    'all_final_electrical_and_buffer_diode_timing_rows':'CHUA_KIEM'},
  'collector_exit':1,'collected':datetime.now(timezone.utc).isoformat()}
 # A completed sequence also requires actual final fresh RCX and STA files.
 finalsta=next(RAW.glob('*-openroad-stapostpnr'),None)
 if finalsta and (finalsta/'p2-electrical-audit.json').exists():
  result['P2_3_step_audit']=json.loads((finalsta/'p2-electrical-audit.json').read_text())
  (OUT/'p2-electrical-audit.json').write_text(json.dumps(result['P2_3_step_audit'],indent=2)+'\n')
 wire_reference=json.loads((BASE/'probe2/probe1-wire-reference.json').read_text())
 for gate in gates.values():
  names=set(gate['protected_wire_changes']);old=set(wire_reference['protected_wire_names'])
  gate['wire_comparison_to_probe1']={'added_names':sorted(names-old),'removed_names':sorted(old-names),
    'same_name_set':names==old}
 if completed and finalsta and (finalsta/'state_out.json').exists():
  try:
   result['final_electrical']=evaluate_final(finalsta,gates)
   result['prediction_rows']=result['final_electrical']['predictions']
   result['after_repair_signoff']='FRESH_RCXS_STA_NINE_CORNERS_PROBE_ONLY'
   result['collector_exit']=0 if rc==0 and result['final_electrical']['all_thresholds_pass'] else 1
  except Exception as err:
   result['collector_error']=repr(err)
   result['collector_exit']=1
 else:
  result['after_break']='EVERY_SUBSEQUENT_RESULT_IS_CHUA_KIEM'
 for phase in ('before','after'):
  p=OUT/('kernel-'+phase+'.txt')
  if p.exists():
   text=p.read_text(errors='replace')
   result['kernel_'+phase+'_oom_lines']=[re.sub(r'^\[[^]]+\]\s*','',s) for s in text.splitlines()
           if re.search(r'oom|out of memory|killed process',s,re.I)]
 supervision=json.loads((OUT/'supervisor-result.json').read_text())
 result['kernel_readable']=supervision['kernel_before_exit']==supervision['kernel_after_exit']==0
 if result['kernel_readable']:
  result['new_kernel_oom_lines']=list((Counter(result['kernel_after_oom_lines'])-Counter(result['kernel_before_oom_lines'])).elements())
 inspection=json.loads((OUT/'container-inspect.json').read_text())
 result['container_state']=inspection[0]['State']
 result['cgroup_memory_limit']=inspection[0]['HostConfig']['Memory']
 result['network_mode']=inspection[0]['HostConfig']['NetworkMode']
 samples=[json.loads(s) for s in (OUT/'memory.jsonl').read_text().splitlines()]
 result['memory']={'samples':len(samples),'min_available_bytes':min(s['available_bytes'] for s in samples),
  'max_swap_used_bytes':max(s['swap_used_bytes'] for s in samples),'C5_triggered':any(s['stop'] for s in samples)}
 (OUT/'collection.json').write_text(json.dumps(result,indent=2)+'\n')
 print('COLLECTED',rc,'failed_gate',result['first_failed_gate'],'final_electrical',result['after_repair_signoff'])
 (OUT/'collector-exit.txt').write_text(str(result['collector_exit'])+'\n')
 raise SystemExit(result['collector_exit'])

if __name__=='__main__':main()
