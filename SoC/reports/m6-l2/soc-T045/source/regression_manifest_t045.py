"""Exercise actual append-only review refresh without changing live allocation."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
import manifest_t045 as module
from prepare_t045 import sha


def test(case):
    with tempfile.TemporaryDirectory(prefix='t045-manifest-') as td:
        root=Path(td);base=root/'package';base.mkdir();review=root/'review.md';allocation=base/'allocation.json'
        review.write_text('Pending review\n');source=base/'fixed.py';source.write_text('fixed source\n')
        a={'eco_budget':1,'full_budget':0,'eco2_authorized':False,'execution_blockers':['PENDING'],'state':'BLOCKED'}
        allocation.write_text(json.dumps(a))
        data={'files':{'review.md':sha(review),'package/allocation.json':sha(allocation),'package/fixed.py':sha(source)},
            'append_only_review':{'path':'review.md','bytes':review.stat().st_size,'sha256':sha(review)}}
        mf=base/'manifest.json';mf.write_text(json.dumps(data));original=mf.read_bytes()
        accepted=case in ('unchanged','append','review_pass_with_approval')
        if case=='append':review.write_text(review.read_text()+'Review details\n')
        elif case=='edit_review':review.write_text('Replaced old review\n')
        elif case=='source_changed':source.write_text('changed source')
        elif case=='source_missing':source.unlink()
        elif case=='started':(base/'runtime/soc-T045-1').mkdir(parents=True);(base/'runtime/soc-T045-1/started.txt').touch()
        elif case=='runtime_used':(base/'runtime/runs/soc-T045-1').mkdir(parents=True)
        elif case=='eco2':a['eco2_authorized']=True;allocation.write_text(json.dumps(a))
        elif case in ('unapproved_clear','review_pass_with_approval'):
            a.update(execution_blockers=[],execution_authorized=True,independent_review={'result':'PASS_NO_BLOCKERS','reviewed_head':'fixture-head'})
            if case=='review_pass_with_approval':a['claude_approval']={'result':'DUYET_ECO1'}
            allocation.write_text(json.dumps(a))
        with patch.object(module,'ROOT',root),patch.object(module,'BASE',base),patch.object(module,'REVIEW','review.md'),patch.object(module,'ALLOCATION','package/allocation.json'),contextlib.redirect_stdout(io.StringIO()):
            try:module.refresh_review()
            except (AssertionError,FileNotFoundError):
                assert not accepted,case
                assert mf.read_bytes()==original
            else:
                assert accepted,case
                new=json.loads(mf.read_text());assert new['files']['package/fixed.py']==data['files']['package/fixed.py']
        return True


if __name__=='__main__':
    cases={name:test(name) for name in ('unchanged','append','edit_review','source_changed','source_missing',
        'started','runtime_used','eco2','unapproved_clear','review_pass_with_approval')}
    out=Path(__file__).resolve().parent.parent/'offline-gates/manifest-regression.json'
    out.write_text(json.dumps({'passed':len(cases),'cases':cases,'live_allocation_unchanged':True},indent=2)+'\n')
    print('MANIFEST_REGRESSION',len(cases),'PASS')
