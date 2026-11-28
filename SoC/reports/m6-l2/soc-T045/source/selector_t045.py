"""Validate the fixed 269-root forest and its 46 existing child nets."""
import re


def forest(snapshot, roots, children):
    nets=snapshot['nets'];insts=snapshot['instances']
    names={n.replace('\\',''):n for n in nets}
    assert len(names)==len(nets), 'Duplicate normalized net'
    assert len(roots)==269 and len(set(roots))==269, '269 unique roots required'
    assert set(children)=={f'net{i}' for i in range(10849,10895)}, 'Exact 46 children required'
    targets={names[n] for n in [*roots,*children]}
    assert len(targets)==315, 'Missing/overlapping target names'
    anchors={};drivers=set();loads=set();edges={}
    for name in sorted(targets):
        n=nets[name]
        assert n['type']=='SIGNAL' and not n['ports'] and not n['dont_touch'], name
        outs=[p for p in n['terms'] if insts[p[0]]['pins'][p[1]]['direction']=='OUTPUT']
        assert len(outs)==1, ('Unique driver required',name,outs)
        driver=outs[0];drivers.add(driver[0]);leaves=[];edges[name]=[]
        for i,p in n['terms']:
            if [i,p]==driver:continue
            loads.add(i)
            if '__diode_' in insts[i]['master']:continue
            leaves.append([i,p])
            output=[v['net'] for v in insts[i]['pins'].values() if v['direction']=='OUTPUT']
            if len(output)==1 and output[0] in targets:
                assert re.search(r'__(?:clk)?buf_\d+$',insts[i]['master']) and p=='A', ('Parity/structure',i)
                edges[name].append(output[0])
        anchors[name]={'driver':driver,'loads':sorted(leaves)}
    assert len(drivers)==315 and len(drivers&loads)==46, 'Cascade driver/load mismatch'
    assert not any(insts[n]['dont_touch'] for n in loads), ('Preexisting load dont-touch',
        sorted(n for n in loads if insts[n]['dont_touch']))
    assignment={}
    def visit(n,root,path):
        assert n not in path, ('Forest cycle',n,path)
        assert n not in assignment, ('Multiple root/path',n)
        assignment[n]=root
        for child in edges[n]:visit(child,root,path+[n])
    for root in roots:visit(names[root],names[root],[])
    assert set(assignment)==targets, ('UNMAPPED', sorted(targets-set(assignment)))
    assert {i['status'] for i in insts.values()}<={'PLACED','FIRM','LOCKED'}
    return {'anchors':anchors,'net_to_root':assignment,'drivers':sorted(drivers),
            'loads':sorted(loads),'driver_load_overlap':len(drivers&loads),
            'counts':{'roots':269,'children':46,'targets':315},'passed':True}
