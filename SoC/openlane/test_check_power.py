"""Fault-inject collected measurement evidence; run after run_power.sh."""
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile

out=Path('reports/m6/power')
files=['simulation.log','sta.log','mnist.saif','mnist-power.rpt',
       'default-power.rpt','activity-coverage.tsv','parasitic-annotation.rpt']
for case in ('valid','zero_duration','joint_zero_window','missing_annotation','sta_error','stale_report','infinite_power'):
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)
        for name in files: shutil.copy2(out/name,target/name)
        status=target/'status.json';status.write_text('{"status":"RUNNING"}')
        oldest=min((target/n).stat().st_mtime for n in files)
        os.utime(status,(oldest-1,oldest-1))
        if case in ('zero_duration','joint_zero_window'):
            p=target/'mnist.saif';s=p.read_text()
            p.write_text(re.sub(r'\(DURATION \d+\)','(DURATION 0)',s))
            if case=='joint_zero_window':
                p=target/'simulation.log';p.write_text(re.sub(r'window_cycles=\d+','window_cycles=0',p.read_text()))
        elif case=='missing_annotation':
            p=target/'activity-coverage.tsv';p.write_text(p.read_text().replace('unknown_noninternal_pins\t0','unknown_noninternal_pins\t1'))
        elif case=='sta_error':
            p=target/'sta.log';p.write_text(p.read_text()+'\nError: missing design\n')
        elif case=='stale_report':
            p=target/'mnist-power.rpt';os.utime(p,(oldest-2,oldest-2))
        elif case=='infinite_power':
            p=target/'mnist-power.rpt';p.write_text(re.sub(r'^Total\s+\S+','Total 1e999',p.read_text(),flags=re.M))
        result=subprocess.run(['python3','openlane/check_power.py',
             'openlane/nna/runs/m6-50mhz-14',str(target)],capture_output=True,text=True)
        assert (result.returncode==0)==(case=='valid'), (case,result.stdout,result.stderr)
        print('PASS',case)
