"""Capture selected primary sources and Tcl help inside the pinned image."""
import hashlib
import json
from pathlib import Path
import subprocess
import openlane

package = Path(openlane.__file__).parent
files = {
    'scripts/openroad/common/io.tcl': [(180, 240), (310, 360)],
    'scripts/openroad/common/resizer.tcl': [(13, 58)],
    'scripts/openroad/repair_design_postgrt.tcl': [(13, 65)],
    'scripts/openroad/rcx.tcl': [(1, 100)],
    'scripts/openroad/common/dpl_cell_pad.tcl': [(1, 100)],
    'scripts/openroad/drt.tcl': [(13, 60)],
    'scripts/openroad/sta/corner.tcl': [(250, 338)],
}
data = {}
for rel, ranges in files.items():
    p = package / rel
    lines = p.read_text().splitlines()
    data[rel] = {'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
                 'excerpts': ['\n'.join(f'{i+1}: {lines[i]}' for i in range(a-1, min(b, len(lines)))) for a,b in ranges]}
elf = Path('/nix/store/zzypcxbrgw1qink1l7fwgwpbk7fvdwpg-openroad/bin/.openroad-wrapped')
tcl = '\n'.join('help ' + c for c in ('estimate_parasitics', 'repair_design', 'set_dont_touch',
    'unset_dont_touch', 'detailed_placement', 'check_placement', 'global_route', 'detailed_route',
    'repair_antennas', 'extract_parasitics', 'read_spef', 'report_parasitic_annotation'))
tcl += '\nputs {T043 REPAIR WRAPPER}\nputs [info body repair_design]\nputs {T043 ESTIMATE WRAPPER}\nputs [info body estimate_parasitics]\nputs {T043 API CAPTURE COMPLETE}\n'
r = subprocess.run(['openroad', '-exit', '/dev/stdin'], input=tcl, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
assert r.returncode == 0 and 'T043 API CAPTURE COMPLETE' in r.stdout
print(json.dumps({'package': str(package), 'binary': str(elf), 'binary_sha256': hashlib.sha256(elf.read_bytes()).hexdigest(),
    'source_files': data, 'help_and_wrappers': r.stdout, 'exit': r.returncode}, indent=2))
