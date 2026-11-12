"""Recheck bounded register-mutation survivors at depth 16, preserving traces.
Run after formal_mutations.py has completed. Bounded PASS remains inconclusive.
"""
import json,subprocess,os,shutil,tempfile
from pathlib import Path
os.environ['PATH']=str(Path.home()/'tools/oss-cad-suite/bin')+':'+os.environ['PATH']
root=Path(__file__).resolve().parents[1]
r=json.loads(sorted((root/'build-formal-mutations').glob('*/results.json'))[-1].read_text())
answers=[]
for x in r:
 if x['verdict']!='SURVIVED_BOUNDED':continue
 evidence=Path(x['evidence']);d=Path(tempfile.mkdtemp(prefix='nna-reg-bmc16-'))
 for n in ('rtl','formal'):shutil.copytree(evidence/n,d/n)
 p=d/'formal/nna_safety.sby';s=p.read_text().replace('regs: depth 8','regs: depth 16');(d/'formal/reachable.sby').write_text(s)
 with (d/'reachable.log').open('w') as log:
  rc=subprocess.run(['timeout','--kill-after=5','60','sby','-f','--prefix',str(d/'reachable'),'reachable.sby','regs'],cwd=d/'formal',stdout=log,stderr=subprocess.STDOUT).returncode
 log=(d/'reachable.log').read_text()
 verdict='COUNTEREXAMPLE' if 'DONE (FAIL' in log else ('SURVIVED_BOUNDED' if rc==0 else 'INCONCLUSIVE')
 target=evidence/'depth16';target.mkdir(exist_ok=True);(target/'run.log').write_text(log);shutil.copy2(d/'formal/reachable.sby',target/'reachable.sby')
 for q in d.glob('reachable*'):
  if q.is_dir():
   for f in q.rglob('*'):
    if f.is_file() and f.suffix in ('.vcd','.yw'):
     out=target/f.relative_to(d);out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,out)
 y=dict(name=x['name'],verdict=verdict,returncode=rc,evidence=str(target),depth=16);answers.append(y)
 (root/'build-m3-audit/register_mutant_bmc.json').write_text(json.dumps(answers,indent=2));print(y,flush=True)
