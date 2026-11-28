#!/usr/bin/env python3
"""Measure Liberty pin loads and LEF screening bounds without modifying PDK."""
from collections import defaultdict
import csv
import fnmatch
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'SoC/reports/m6-l2/soc-T043/baseline'
OLD=ROOT/'SoC/reports/m6-l2/soc-T042/attempt-d'


def blocks(text,kind):
    pattern=re.compile(r'\b'+kind+r'\s*\(\s*"?([^"()]+?)"?\s*\)\s*\{')
    for m in pattern.finditer(text):
        depth=1;i=m.end()
        while depth:
            if text[i]=='{':depth+=1
            elif text[i]=='}':depth-=1
            i+=1
        yield m[1],text[m.end():i-1]


def main():
    cfg=json.loads((BASE/'resolved.json').read_text());cells=set()
    conn=json.loads((OLD/'connectivity.json').read_text())
    for n in conn['nets'].values():cells.update(t['cell'] for t in n['drivers']+n['loads'] if t['cell']!='PORT')
    cells.update(['sky130_fd_sc_hd__buf_1','sky130_fd_sc_hd__buf_2'])
    data={};manifest={}
    for pvt,paths in cfg['LIB'].items():
        path=Path(paths[0].replace('/pdk/',str(Path.home()/'m6-pdk')+'/'));text=path.read_text()
        manifest[str(path)]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        pins={}
        for cell,body in blocks(text,'cell'):
            if cell not in cells:continue
            area=re.search(r'\barea\s*:\s*([\d.eE+-]+)',body)
            pins[cell]={'area_um2':float(area[1]) if area else None,'pins':{}}
            for pin,part in blocks(body,'pin'):
                props={}
                for k in ('capacitance','rise_capacitance','fall_capacitance','max_capacitance','max_transition'):
                    m=re.search(r'\b'+k+r'\s*:\s*([\d.eE+-]+)',part)
                    if m:props[k]=float(m[1])
                pins[cell]['pins'][pin]=props
        data[pvt]=pins
    excluded={}
    for key in ('PNR_EXCLUDED_CELL_FILE','SYNTH_EXCLUDED_CELL_FILE'):
        p=Path(cfg[key].replace('/pdk/',str(Path.home()/'m6-pdk')+'/'))
        excluded[key]=p.read_text()
        manifest[str(p)]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    excluded['EXTRA_EXCLUDED_CELLS']=cfg['EXTRA_EXCLUDED_CELLS']
    # Save the literal flow-resolved exclusions, rather than inferring dont-use from cell names.
    macro_lib=Path(cfg['MACROS']['sky130_sram_2kbyte_1rw1r_32x512_8']['lib']['*'][0].replace('/pdk/',str(Path.home()/'m6-pdk')+'/'))
    manifest[str(macro_lib)]={'sha256':hashlib.sha256(macro_lib.read_bytes()).hexdigest()}
    for cell,body in blocks(macro_lib.read_text(),'cell'):
        macro_pins={}
        for pin,part in blocks(body,'pin'):
            macro_pins[pin]={k:float(m[1]) for k in ('capacitance','rise_capacitance','fall_capacitance','max_capacitance','max_transition')
                             if (m:=re.search(r'\b'+k+r'\s*:\s*([\d.eE+-]+)',part))}
        for lib in data.values():lib[cell]={'pins':macro_pins,'source':'Macro TT reused'}
    tlefs={}
    for rc,paths in cfg['TECH_LEFS'].items():
        p=Path(paths.replace('/pdk/',str(Path.home()/'m6-pdk')+'/'));t=p.read_text();manifest[str(p)]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        layer=t.split('LAYER met1\n',1)[1].split('END met1',1)[0]
        def number(k):return float(re.search(k+r'\s+([\d.eE+-]+)',layer)[1])
        width=number(r'WIDTH');edge=number(r'EDGECAPACITANCE');area=number(r'CAPACITANCE CPERSQDIST')
        tlefs[rc]={'width_um':width,'edge_pF_per_um':edge,'area_pF_per_um2':area,'met1_pF_per_um':2*edge+width*area}
    loads=[]
    for name,n in conn['nets'].items():
        for pvt,lib in data.items():
            cap=0;missing=[];diode=0
            for t in n['loads']:
                pin=t['pin'].rsplit('/',1)[-1];info=lib.get(t['cell'],{}).get('pins',{}).get(pin,{})
                value=info.get('capacitance')
                if value is None:missing.append(t['pin'])
                else:
                    cap+=value
                    if '__diode_' in t['cell']:diode+=value
            loads.append({'net':name,'PVT':pvt,'Cin_known_pF':cap,'diode_Cin_pF':diode,'missing_liberty_pins':'|'.join(missing)})
    with (BASE/'pin-loads.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(loads[0]));w.writeheader();w.writerows(loads)
    out={'units':'pF, ns, um','macro_liberty':'TT reused for all PVT; not SS/FF characterized',
         'flow_resolved_excluded_cells':excluded,'libraries':data,'tlef':tlefs,'source_manifest':manifest,
         'bound_warning':'Cin + straight minimum-width met1 is a screening estimate. No via, coupling, pin access or legal route is proved.'}
    (BASE/'liberty-lef.json').write_text(json.dumps(out,indent=2)+'\n')
    if (BASE/'macro-geometry.json').exists():
        rows=[]
        for p in json.loads((BASE/'macro-geometry.json').read_text())['pins']:
            for pvt,lib in data.items():
                a=lib['sky130_fd_sc_hd__buf_1']['pins']['A']
                cin=max(a[k] for k in ('capacitance','rise_capacitance','fall_capacitance'))
                for rc,tl in tlefs.items():
                    length=p['nearest_vacant_site']['l1_pin_to_cell_lower_bound_um']
                    rows.append({'pin':p['pin'],'net':p['net'],'PVT':pvt,'RC':rc,'limit_pF':0.02756,'buffer':'sky130_fd_sc_hd__buf_1',
                                 'Cin_conservative_pF':cin,'geometric_length_lower_bound_um':length,'screen_Cin_wire_pF':cin+length*tl['met1_pF_per_um'],
                                 'via_coupling_pF':'UNMEASURED','legal_pin_access':'UNPROVEN','conclusion':'NO_IMPOSSIBILITY_CLAIM'})
        with (BASE/'macro-51-screening.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('Read Liberty and TLEF:',len(manifest),'files')


if __name__=='__main__':main()
