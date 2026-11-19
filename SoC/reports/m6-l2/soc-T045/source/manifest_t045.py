"""Hash current T045 registration and frozen inherited physical/library inputs."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from prepare_t045 import BASE, ROOT, OLD, RAW, sha, PARENT_SHA

REVIEW='AI/T045-RASOAT.md'
ALLOCATION=str((BASE/'allocation.json').relative_to(ROOT))


def create():
    assert not (BASE/'runtime/soc-T045-1/started.txt').exists(), 'No refresh after started'
    assert not (BASE/'runtime/runs/soc-T045-1').exists(), 'Consumed tag'
    assert not (BASE/'manifest.json').exists(), 'Use --refresh-review; never silently rebaseline inputs'
    old=json.loads((OLD/'probe2/manifest.json').read_text())
    files={}
    # Retain every frozen PDK/library, RTL, physical view and helper input.
    # Historical T044 preparation/review/notes are not the T045 execution oracle.
    for n,wanted in old['files'].items():
        if n.startswith('/') or n.startswith('SoC/rtl/') or n.startswith('SoC/openlane/') or n.startswith('SoC/reports/m6-l2/soc-T043/'):
            p=Path(n) if n.startswith('/') else ROOT/n
            assert sha(p)==wanted, ('Frozen inherited input changed',n)
            files[n]=wanted
    paths=[*BASE.joinpath('source').glob('*'),*BASE.glob('*'),
        ROOT/'AI/AGENTS.md',ROOT/'AI/T045-DE.md',ROOT/'AI/T045-YEUCAU.md',
        ROOT/'AI/T045-RASOAT-DE.md',ROOT/REVIEW,ROOT/'SoC/openlane/soc/EXPERIMENTS.md',
        OLD/'preflight/legacy221.json',OLD/'probe2/manifest.json',RAW/'13-soc-t044h1finalaudit/final.json']
    parent=json.loads((BASE/'parent-stage07.json').read_text())
    paths.extend(ROOT/n for n in parent['files'])
    # Full frozen code and genuine report fixtures used to validate the new gate.
    paths.extend(p for p in (OLD/'source-probe2').glob('*') if p.is_file())
    paths.extend(p for p in (BASE/'offline-gates').glob('*') if p.is_file()
                 and p.name!='manifest-verification.json')
    consumed=json.loads((BASE/'offline-gates/input-hashes.json').read_text())
    for n,wanted in consumed.items():
        assert sha(ROOT/n)==wanted, ('Offline input changed since replay',n)
        paths.append(ROOT/n)
    for p in paths:
        if p.is_file() and p!=BASE/'manifest.json':files[str(p.relative_to(ROOT))]=sha(p)
    data={'tag':'soc-T045-1','branch':'claude/keen-ptolemy-87e1d3',
        'generated':datetime.now(timezone.utc).isoformat(),'execution_state':'PREPARATION_ONLY_REVIEW_BLOCKED',
        'parent_sha256':PARENT_SHA,'electrical_baseline':'NOT_MEASURED; fresh stage07 RCX/STA is mandatory',
        'inherited_frozen_inputs':len([n for n in files if n.startswith('/')]),
        'historical_manifest_sha256':sha(OLD/'probe2/manifest.json'),
        'files':dict(sorted(files.items())),
        'append_only_review':{'path':REVIEW,'bytes':(ROOT/REVIEW).stat().st_size,'sha256':sha(ROOT/REVIEW)}}
    (BASE/'manifest.json').write_text(json.dumps(data,indent=2)+'\n')
    print('T045_MANIFEST',len(files),'files; blocked')


def refresh_review():
    assert not (BASE/'runtime/soc-T045-1/started.txt').exists()
    assert not (BASE/'runtime/runs/soc-T045-1').exists()
    path=BASE/'manifest.json';data=json.loads(path.read_text());record=data['append_only_review']
    raw=(ROOT/REVIEW).read_bytes()
    assert len(raw)>=record['bytes'] and hashlib.sha256(raw[:record['bytes']]).hexdigest()==record['sha256'], 'Review must append only'
    for n,wanted in data['files'].items():
        if n not in (REVIEW,ALLOCATION):
            assert sha(Path(n) if n.startswith('/') else ROOT/n)==wanted, ('Frozen T045 input changed',n)
    allocation=json.loads((ROOT/ALLOCATION).read_text())
    assert allocation['eco_budget']==1 and allocation['full_budget']==0 and allocation['eco2_authorized'] is False
    if not allocation['execution_blockers']:
        assert allocation['independent_review']['result']=='PASS_NO_BLOCKERS'
        assert allocation['execution_authorized'] is True
        assert allocation['independent_review'].get('reviewed_head')
        assert allocation.get('claude_approval',{}).get('result')=='DUYET_ECO1'
    for n in (REVIEW,ALLOCATION):data['files'][n]=sha(ROOT/n)
    data['append_only_review']={'path':REVIEW,'bytes':len(raw),'sha256':sha(ROOT/REVIEW)}
    data['generated']=datetime.now(timezone.utc).isoformat();data['execution_state']=allocation['state']
    path.write_text(json.dumps(data,indent=2)+'\n')
    print('T045_REVIEW_REFRESH_COMPLETE; no execution')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--refresh-review',action='store_true');a=p.parse_args()
    refresh_review() if a.refresh_review else create()
