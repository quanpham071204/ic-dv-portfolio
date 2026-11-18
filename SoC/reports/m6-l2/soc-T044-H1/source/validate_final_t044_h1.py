"""Validate the final config and parse Tcl scripts, without executing their bodies."""
from pathlib import Path
import json
import subprocess
import validate_config_t044_h1
BASE=Path('/work/reports/m6-l2/soc-T044-H1')
script='''
foreach path [glob /work/reports/m6-l2/soc-T044-H1/source/*.tcl] {
 set f [open $path r]
 if {![info complete [read $f]]} {error "Incomplete Tcl $path"}
 close $f
 puts "H1_TCL_PARSE_COMPLETE $path"
}
'''
r=subprocess.run(['openroad','-exit','/dev/stdin'],input=script,text=True,capture_output=True)
(BASE/'preflight/tcl-syntax.log').write_text(r.stdout+r.stderr)
assert r.returncode==0 and r.stdout.count('H1_TCL_PARSE_COMPLETE')==4,r.stdout+r.stderr
(BASE/'preflight/tcl-syntax.json').write_text(json.dumps({'balanced_scripts':4,
 'bodies_executed':False,'exit':r.returncode,'host_tclsh':'not installed; used pinned OpenROAD interpreter'},indent=2)+'\n')
print('H1_TCL_PARSE_VALID: four scripts; no mutation command executed')
