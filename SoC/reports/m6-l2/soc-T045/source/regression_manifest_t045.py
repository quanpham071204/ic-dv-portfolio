"""Exercise production registration/refresh/invocation with exact repository paths."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
import manifest_t045 as module
import supervise_t045 as supervisor
from prepare_t045 import sha

BASE=module.BASE
ROOT=module.ROOT
SOURCE=str((BASE/'source/selector_t045.py').relative_to(ROOT))
PREDICTION=str((BASE/'prediction.md').relative_to(ROOT))
CONFIG=str((BASE/'config-soc-T045-1.json').relative_to(ROOT))
PARENT=str((module.RAW/'07-odb-reportdisconnectedpins/soc_top.odb').relative_to(ROOT))
PARENT_RECORD=str((BASE/'parent-stage07.json').relative_to(ROOT))


def test(case,registration):
    with tempfile.TemporaryDirectory(prefix='t045-manifest-') as td:
        root=Path(td);base=root/BASE.relative_to(ROOT);base.mkdir(parents=True)
        # Preserve production names and file contents. Never patch REVIEW or edit live files.
        for name in (*module.DECISION_DOCUMENTS,SOURCE,PREDICTION,CONFIG,PARENT_RECORD,module.ALLOCATION):
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
        parent=root/PARENT;parent.parent.mkdir(parents=True);parent.symlink_to(ROOT/PARENT)
        allocation=root/module.ALLOCATION;a=json.loads(allocation.read_text())
        assert a['independent_review']['report']==module.REVIEW=='AI/T045-RASOAT-DE.md'
        frozen=(SOURCE,PREDICTION,CONFIG,PARENT,PARENT_RECORD,module.ALLOCATION)
        data={**registration,'files':{n:registration['files'][n] for n in frozen}}
        mf=base/'manifest.json';mf.write_text(json.dumps(data));original=mf.read_bytes()
        accepted=case in ('unchanged','append_real_review','edit_decision_documents',
                          'review_pass_with_approval','invocation_current_document_hashes')
        def replace(name,content):
            p=root/name
            if p.is_symlink():p.unlink()
            p.write_text(content)
        if case=='append_real_review':
            p=root/module.REVIEW;p.write_text(p.read_text()+'\nT045-FINAL: FAIL\n')
        elif case in ('edit_decision_documents','invocation_current_document_hashes'):
            for n in module.DECISION_DOCUMENTS:replace(n,'Updated decision: '+n+'\n')
        elif case in ('source_changed','prediction_changed','config_changed','parent_odb_changed','parent_record_changed'):
            n={'source_changed':SOURCE,'prediction_changed':PREDICTION,'config_changed':CONFIG,
               'parent_odb_changed':PARENT,'parent_record_changed':PARENT_RECORD}[case]
            replace(n,'changed frozen input\n')
        elif case=='source_missing':(root/SOURCE).unlink()
        elif case=='parent_hash_changed':
            data['parent_sha256']='0'*64;mf.write_text(json.dumps(data));original=mf.read_bytes()
        elif case=='started':
            (base/'runtime/soc-T045-1').mkdir(parents=True);(base/'runtime/soc-T045-1/started.txt').touch()
        elif case=='runtime_used':(base/'runtime/runs/soc-T045-1').mkdir(parents=True)
        elif case=='eco2':a['eco2_authorized']=True
        elif case=='wrong_review_path':a['independent_review']['report']='AI/T045-RASOAT.md'
        elif case in ('unapproved_clear','review_pass_with_approval'):
            a.update(execution_blockers=[],execution_authorized=True,
                     independent_review={'result':'PASS_NO_BLOCKERS','reviewed_head':'fixture-head','report':module.REVIEW})
            if case=='review_pass_with_approval':a['claude_approval']={'result':'DUYET_ECO1'}
        allocation.write_text(json.dumps(a))
        with patch.object(module,'ROOT',root),patch.object(module,'BASE',base),contextlib.redirect_stdout(io.StringIO()):
            try:module.refresh_review()
            except (AssertionError,FileNotFoundError) as error:
                assert not accepted,(case,str(error))
                assert mf.read_bytes()==original
                if case.endswith('_changed'):
                    assert 'Frozen' in str(error),(case,str(error))
            else:
                assert accepted,case
                new=json.loads(mf.read_text())
                assert not set(module.DECISION_DOCUMENTS)&set(new['files'])
                assert {n:v for n,v in new['files'].items() if n!=module.ALLOCATION}=={
                    n:v for n,v in data['files'].items() if n!=module.ALLOCATION}
                # The same verifier is called by real preflight; document edits do not gate it.
                module.verify_frozen(new)
                with patch.object(supervisor,'ROOT',root):
                    supervisor.record_invocation(base,{'head':'fixture-head','committer_epoch':1,
                        'started':'2026-11-19T00:00:00+00:00'})
                invocation=json.loads((base/'invocation.json').read_text())
                assert invocation['decision_document_hashes']=={n:sha(root/n) for n in module.DECISION_DOCUMENTS}
                assert invocation['head']=='fixture-head' and invocation['tag']=='soc-T045-1'
        return True


def main():
    original_allocation=(BASE/'allocation.json').read_bytes()
    registration=module.registration()
    assert not set(module.DECISION_DOCUMENTS)&set(registration['files'])
    assert registration['parent_sha256']==module.PARENT_SHA
    assert all(n in registration['files'] for n in (SOURCE,PREDICTION,CONFIG,PARENT,PARENT_RECORD))
    checks={'actual_registration_excludes_all_five_documents_keeps_source_config_prediction_parent':True}
    for case in ('unchanged','append_real_review','edit_decision_documents','source_changed','source_missing',
                 'prediction_changed','config_changed','parent_odb_changed','parent_record_changed',
                 'parent_hash_changed','started','runtime_used','eco2','unapproved_clear',
                 'wrong_review_path','review_pass_with_approval','invocation_current_document_hashes'):
        checks[case]=test(case,registration)
    assert (BASE/'allocation.json').read_bytes()==original_allocation
    out=BASE/'offline-gates/manifest-regression.json'
    out.write_text(json.dumps({'passed':len(checks),'cases':checks,'live_allocation_unchanged':True,
        'review_path':module.REVIEW,'decision_documents':list(module.DECISION_DOCUMENTS),
        'method':'Actual registration, refresh, verifier and invocation writer; exact repo-relative paths under temporary root; no EDA'},indent=2)+'\n')
    print('MANIFEST_REGRESSION',len(checks),'PASS')


if __name__=='__main__':main()
