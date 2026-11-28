"""Host-only Probe 2 manifest registration/refresh; never invoke EDA or rewrite d42."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[5]
BASE=ROOT/'SoC/reports/m6-l2/soc-T044-H1'
PROBE=BASE/'probe2'
PARENT='0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4'
DECISION_SHA='8a736650fae56df6c61e539901bf370d7d7f22af4f63afd574f550f6ea2f719f'
# 8045a36 prepended the Probe 1 result header and appended section 12. Its
# committed report is the initial P2 report reference, not the pre-run hash.
PROBE1_RESULT_REPORT_SHA='3094849a0446560448c7cf56cfbfcec053749b8303c1a0453e98339ebb6545cd'
REVIEW='AI/T044-H1-RASOAT-CHAY.md'
APPEND_ONLY={REVIEW,'AI/T044-H1-BAOCAO.md','AI/NOTES.md'}


def has_hashed_prefix(content,wanted):
    digest=hashlib.sha256()
    if digest.hexdigest()==wanted:return True
    for b in content:
        digest.update(bytes([b]))
        if digest.hexdigest()==wanted:return True
    return False


def prepare():
    assert not (BASE/'soc-T044-H1-2/started.txt').exists(), 'Consumed Probe 2 tag'
    assert not (BASE/'runtime/runs/soc-T044-H1-2').exists(), 'Consumed Probe 2 runtime'
    manifest=PROBE/'manifest.json'
    initial=not manifest.exists()
    old=json.loads((BASE/'manifest.json' if initial else manifest).read_text())
    assert old['parent_sha256']==PARENT
    decision='AI/T044-H1-RASOAT-DE.md'
    assert hashlib.sha256((ROOT/decision).read_bytes()).hexdigest()==DECISION_SHA
    mutable={str(p.relative_to(ROOT)) for p in (BASE/'source-probe2').glob('*') if p.is_file()}
    mutable.add(str((PROBE/'allocation.json').relative_to(ROOT)))
    files={}
    for name,wanted in old['files'].items():
        path=Path(name) if name.startswith('/') else ROOT/name
        data=path.read_bytes();actual=hashlib.sha256(data).hexdigest()
        approved=(actual==wanted or name in mutable
                  or (name in APPEND_ONLY and has_hashed_prefix(data,wanted))
                  or (initial and name=='AI/T044-H1-BAOCAO.md'
                      and has_hashed_prefix(data,PROBE1_RESULT_REPORT_SHA))
                  or (initial and name==decision and actual==DECISION_SHA))
        assert approved, ('Unapproved input change',name)
        files[name]=actual
    # Keep all 1,269 inherited physical/library/source inputs, plus Probe 1's
    # original registration. Probe 1 source, prediction and manifest stay frozen.
    evidence=[*BASE.joinpath('source-probe2').glob('*'),
              *PROBE.glob('*'),BASE/'manifest.json',BASE/'allocation.json',
              BASE/'experiments-entry.md',BASE/'prediction.md',
              BASE/'soc-T044-H1-1/post-drt-audit.json.gz',
              BASE/'soc-T044-H1-1/collection.json']
    for path in evidence:
        if not path.is_file() or path==manifest:continue
        files[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
    parent=[h for n,h in files.items() if n.endswith('/42-soc-repairantennaspostdrt/soc_top.odb')]
    assert parent==[PARENT], 'Physical parent changed'
    branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()
    assert branch==old['branch']=='claude/keen-ptolemy-87e1d3'
    allocation=json.loads((PROBE/'allocation.json').read_text())
    assert allocation['tag']=='soc-T044-H1-2' and allocation['isolated_entry_accepted']
    new={'generated':datetime.now(timezone.utc).isoformat(),'tag':'soc-T044-H1-2',
         'role':'second and final H1 probe; preparation only until independent review',
         'branch':branch,'parent_sha256':PARENT,'physical_parent':'T042-d stage42',
         'preparation_parent_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
         'execution_state':allocation['state'],'probe1_manifest_sha256':hashlib.sha256((BASE/'manifest.json').read_bytes()).hexdigest(),
         'probe1_result_report_sha256':PROBE1_RESULT_REPORT_SHA,
         'refresh_method':'No EDA; retain and verify every inherited input; hash-verified append-only review/report/notes; Probe 1 frozen',
         'files':dict(sorted(files.items()))}
    manifest.write_text(json.dumps(new,indent=2)+'\n')
    print('PROBE2_MANIFEST_COMPLETE',len(files),'files; no started; no EDA')


if __name__=='__main__':prepare()
