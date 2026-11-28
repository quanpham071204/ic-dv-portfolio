"""Hash current T045 registration and frozen inherited physical/library inputs."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from prepare_t045 import BASE, ROOT, OLD, RAW, sha, PARENT_SHA

REVIEW='AI/T045-RASOAT-DE.md'
DECISION_DOCUMENTS=(REVIEW,'AI/T045-RASOAT.md','AI/T045-YEUCAU.md',
                    'AI/T045-DE.md','AI/T045-BAOCAO.md')
ALLOCATION=str((BASE/'allocation.json').relative_to(ROOT))


def decision_document_hashes(root):
    # Traceability at invocation time only; document hashes are never gates.
    return {n:sha(root/n) if (root/n).is_file() else None for n in DECISION_DOCUMENTS}


def registration():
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
        ROOT/'AI/AGENTS.md',ROOT/'SoC/openlane/soc/EXPERIMENTS.md',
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
        if p.is_file() and p!=BASE/'manifest.json' and str(p.relative_to(ROOT)) not in DECISION_DOCUMENTS:
            files[str(p.relative_to(ROOT))]=sha(p)
    data={'tag':'soc-T045-1','branch':'claude/keen-ptolemy-87e1d3',
        'generated':datetime.now(timezone.utc).isoformat(),'execution_state':'PREPARATION_ONLY_REVIEW_BLOCKED',
        'parent_sha256':PARENT_SHA,'electrical_baseline':'NOT_MEASURED; fresh stage07 RCX/STA is mandatory',
        'inherited_frozen_inputs':len([n for n in files if n.startswith('/')]),
        'historical_manifest_sha256':sha(OLD/'probe2/manifest.json'),
        'files':dict(sorted(files.items())),
        'review_path':REVIEW,
        'decision_documents':{'paths':list(DECISION_DOCUMENTS),'hash_policy':'invocation.json at start; not frozen inputs'}}
    assert not set(DECISION_DOCUMENTS)&set(files)
    return data


def create():
    assert not (BASE/'runtime/soc-T045-1/started.txt').exists(), 'No refresh after started'
    assert not (BASE/'runtime/runs/soc-T045-1').exists(), 'Consumed tag'
    assert not (BASE/'manifest.json').exists(), 'Use --refresh-review; never silently rebaseline inputs'
    data=registration()
    (BASE/'manifest.json').write_text(json.dumps(data,indent=2)+'\n')
    print('T045_MANIFEST',len(data['files']),'files; blocked')


def verify_frozen(data, mutable=()):
    assert data['parent_sha256']==PARENT_SHA, 'Frozen parent ODB hash changed'
    assert not set(DECISION_DOCUMENTS)&set(data['files']), 'Decision documents must not be frozen'
    assert data['review_path']==REVIEW, 'Review path mismatch'
    for n,wanted in data['files'].items():
        if n not in mutable:
            assert sha(Path(n) if n.startswith('/') else ROOT/n)==wanted, ('Frozen T045 input changed',n)


def refresh_review():
    assert not (BASE/'runtime/soc-T045-1/started.txt').exists()
    assert not (BASE/'runtime/runs/soc-T045-1').exists()
    path=BASE/'manifest.json';data=json.loads(path.read_text())
    verify_frozen(data,mutable=(ALLOCATION,))
    allocation=json.loads((ROOT/ALLOCATION).read_text())
    assert allocation['independent_review']['report']==REVIEW, 'Review path mismatch'
    assert allocation['eco_budget']==1 and allocation['full_budget']==0 and allocation['eco2_authorized'] is False
    if not allocation['execution_blockers']:
        assert allocation['independent_review']['result']=='PASS_NO_BLOCKERS'
        assert allocation['execution_authorized'] is True
        assert allocation['independent_review'].get('reviewed_head')
        assert allocation.get('claude_approval',{}).get('result')=='DUYET_ECO1'
    data['files'][ALLOCATION]=sha(ROOT/ALLOCATION)
    data['generated']=datetime.now(timezone.utc).isoformat();data['execution_state']=allocation['state']
    path.write_text(json.dumps(data,indent=2)+'\n')
    print('T045_REVIEW_REFRESH_COMPLETE; no execution')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--refresh-review',action='store_true');a=p.parse_args()
    refresh_review() if a.refresh_review else create()
