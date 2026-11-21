import pathlib,shutil,subprocess,time,os,json,sys,datetime
out=pathlib.Path('/out')
base=pathlib.Path('/nix/store/ss2cw3sxbrwwx9jl0rrppbw4kgcmgi2n-python3-3.11.9-env/lib/python3.11/site-packages/openlane/scripts/magic')
for name in ('drc.tcl','wrapper.tcl'):
    p=base/name
    if p.exists(): shutil.copyfile(p,out/('reference-'+name))
print('MAGIC_BINARY',shutil.which('magic'),flush=True)
(out/'READY').write_text(datetime.datetime.now(datetime.timezone.utc).isoformat()+'\n')
while not (out/'GO').exists(): time.sleep(1)
cmd=['magic','-dnull','-noconsole','-rcfile','/pdk/sky130A/libs.tech/magic/sky130A.magicrc','/out/check.tcl']
(out/'magic-command.json').write_text(json.dumps(cmd,indent=2)+'\n')
start=datetime.datetime.now(datetime.timezone.utc).isoformat()
with (out/'magic.log').open('w') as f:
    code=subprocess.call(cmd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,cwd=out)
(out/'magic-exit.json').write_text(json.dumps({'started_utc':start,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'exit_code':code},indent=2)+'\n')
sys.exit(code)
