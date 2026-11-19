"""Host-only registration. Does not launch any EDA or alter saved T044 inputs."""
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
from selector_t045 import forest
from sites_t045 import screen

BASE=Path(__file__).resolve().parent.parent
ROOT=BASE.parents[3]
OLD=BASE.parent/'soc-T044-H1'
RAW=OLD/'runtime/runs/soc-T044-H1-2'
PARENT_SHA='88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835'
DEF_SHA='3692926a736e2160ccdc397bb2806bf2c2980a35f1e3f70a4517ed719818d9e1'
PDK=Path.home()/'m6-pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref'


def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def dump(name,data):
    (BASE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')


def initial_state(source):
    retained={'odb','def','sdc','nl','pnl','json_h','vh'}
    # Explicitly discard every generated STA view, SPEF and all inherited metrics.
    result={k:None for k in source if k!='metrics'}
    for k in retained:
        v=source.get(k)
        if v is not None:
            assert isinstance(v,str)
            result[k]=v.replace('/out/','/work/reports/m6-l2/soc-T044-H1/runtime/',1) if v.startswith('/out/') else v
    result['metrics']={}
    return result


def prepare():
    assert not (BASE/'runtime/soc-T045-1/started.txt').exists(), 'No refresh after started'
    assert not (BASE/'runtime/runs/soc-T045-1').exists(), 'Consumed raw tag'
    odb=RAW/'07-odb-reportdisconnectedpins/soc_top.odb';deff=odb.with_suffix('.def')
    assert sha(odb)==PARENT_SHA and sha(deff)==DEF_SHA
    state10=json.loads((RAW/'10-checker-wirelength/state_out.json').read_text())
    state11=json.loads((RAW/'11-openroad-fillinsertion/state_in.json').read_text())
    for k in ('odb','def','sdc'):assert state10[k]==state11[k]
    assert state10['odb']=='/out/runs/soc-T044-H1-2/07-odb-reportdisconnectedpins/soc_top.odb'
    assert state10['def']==state10['odb'].replace('.odb','.def')
    snapshot_path=RAW/'03-soc-t044h1repair/restored.json.gz'
    with gzip.open(snapshot_path,'rt') as f:before=json.load(f)
    assert before['source_sha256']==sha(RAW/'03-soc-t044h1repair/restored.odb')
    assert before['counts']=={'instances':118009,'nets':35044,'diodes':2505,'buffers':9350}
    # Independently map all DEF components to the saved restored snapshot.
    components=deff.read_text().split('COMPONENTS 118009 ;',1)[1].split('END COMPONENTS',1)[0]
    found={}
    orient={'N':'R0','FS':'MX','FN':'MY','S':'R180'}
    for body in re.findall(r'^\s*- (.*?);',components,re.M|re.S):
        name,master=body.split()[:2]
        m=re.search(r'\+ (?:PLACED|FIXED|COVER) \( (\d+) (\d+) \) (\w+)',body)
        assert m and name not in found
        found[name]=(master,list(map(int,m.groups()[:2])),orient[m[3]])
    assert set(found)==set(before['instances'])
    for n,(master,location,o) in found.items():
        old=before['instances'][n]
        assert (master,location,o)==(old['master'],old['location'],old['orient']), n
    assert sum('__decap_3' in i['master'] for i in before['instances'].values())==7414
    assert not any('__fill_' in i['master'] for i in before['instances'].values())
    roots=json.loads((ROOT/'SoC/reports/m6-l2/soc-T043/baseline/target-nets.json').read_text())['probe1_data_nets']
    children=[f'net{i}' for i in range(10849,10895)]
    graph=forest(before,roots,children)
    dump('selector.json',{'roots':roots,'children':children,'targets':sorted([*roots,*children]),'counts':graph['counts']})
    dump('forest-stage07.json',graph)
    dump('target-anchors.json',graph['anchors'])
    (BASE/'target-nets.tcl').write_text('set t043_target_names {'+' '.join(sorted([*roots,*children]))+'}\n')
    fresh=initial_state(state10)
    for k,v in fresh.items():
        if v is not None and k!='metrics':assert (ROOT/'SoC'/Path(v).relative_to('/work')).is_file(), (k,v)
    dump('initial-state.json',fresh)
    inputs=[odb,deff,RAW/'03-soc-t044h1repair/soc_top.sdc',RAW/'10-checker-wirelength/state_out.json',
        RAW/'11-openroad-fillinsertion/state_in.json',snapshot_path,RAW/'03-soc-t044h1repair/restored.odb']
    for v in fresh.values():
        if isinstance(v,str):inputs.append(ROOT/'SoC'/Path(v).relative_to('/work'))
    dump('parent-stage07.json',{'physical_parent':'Probe 2 stage07; before FillInsertion',
        'parent_sha256':PARENT_SHA,'expected_counts':before['counts'],'old_decap_3':7414,
        'electrical_baseline':'NOT_MEASURED; fresh RCX/STA required before mutation',
        'def_snapshot_instance_differences':0,'hash_origin':'Codex B review; rehashed here',
        'limitation':'No historical independent stage07 hash before B; restored binary differs by 114 bytes; no OpenDB reload',
        'files':{str(p.relative_to(ROOT)):sha(p) for p in inputs}})
    lefs=[PDK/'sky130_fd_sc_hd/lef/sky130_fd_sc_hd.lef',PDK/'sky130_fd_sc_hd/lef/sky130_ef_sc_hd.lef',
          PDK/'sky130_sram_macros/lef/sky130_sram_2kbyte_1rw1r_32x512_8.lef']
    sites=screen(deff,lefs,118009)
    assert sites['intervals_fitting_buf_1_width']==90461 and sites['free_intervals']==95764
    sites['role']='Current parent rectangular screening; not a placement proof'
    dump('parent-stage07-sites.json',sites)
    historical=screen(RAW/'13-soc-t044h1finalaudit/soc_top.def',lefs,550627)
    assert historical['intervals_fitting_buf_1_width']==0
    historical['role']='Historical post-filler fixture; not the current parent'
    dump('historical-stage13-sites.json',historical)
    metrics=json.loads((OLD/'offline-probe2/metrics-reconstructed.json').read_text())['metrics']
    dump('historical-metrics.json',metrics)
    wire_path=RAW/'13-soc-t044h1finalaudit/final.json'
    wire=json.loads(wire_path.read_text())
    assert len(wire['protected_wire_changes'])==105
    dump('wire-reference.json',{'role':'Historical Probe 2 d42-to-final delta, not the stage07 electrical baseline or a wire ceiling',
        'source':str(wire_path),'sha256':sha(wire_path),'protected_wire_names':sorted(wire['protected_wire_changes']),
        'count':105,'clock_count':5})
    print('T045_PREPARED_STAGE07; 315 targets; 90461 rectangular intervals; baseline NOT_MEASURED; no EDA')


if __name__=='__main__':prepare()
