"""Fail closed unless placement annotation explicitly covers every target driver."""
import json
from pathlib import Path
import re
import sys

text=Path(sys.argv[1]).read_text()
anchors=json.loads(Path('/work/reports/m6-l2/soc-T044-H1/preflight/target-anchors.json').read_text())
drivers={'/'.join(a['driver']).replace('\\','') for a in anchors.values()}
missing={p for p in drivers if p in text.replace('\\','')}
counts=re.findall(r'Found (\d+) (?:partially )?unannotated drivers',text)
assert counts, 'Missing annotation summary; no assumption of complete coverage'
assert not missing, f'Unannotated target drivers: {sorted(missing)}'
if any(int(v) for v in counts):
    # The report must list the driver names if the count is nonzero.
    candidates=re.findall(r'\S+/\S+',text)
    assert len(candidates)>=max(map(int,counts)), 'Incomplete unannotated driver listing'
print('H1_TARGET_ANNOTATION_PASS',len(drivers))
