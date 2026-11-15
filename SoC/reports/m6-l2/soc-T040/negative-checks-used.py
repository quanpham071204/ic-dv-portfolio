import importlib.util, pathlib, shutil, tempfile
root=pathlib.Path('/home/quanpham071204/soc-teleport')
spec=importlib.util.spec_from_file_location('collector',root/'SoC/openlane/soc/collect_t040.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
source=root/'SoC/openlane/soc/runs/soc-25mhz-T040'
evidence=root/'SoC/reports/m6-l2/soc-T040'
for case in ['missing_corner','empty_klayout']:
 with tempfile.TemporaryDirectory(prefix='t040-negative-') as tmp:
  tmp=pathlib.Path(tmp); run=tmp/'run'; run.mkdir(); out=tmp/'out'; out.mkdir()
  for p in source.iterdir(): (run/p.name).symlink_to(p,target_is_directory=p.is_dir())
  for name in ['exit.txt','finished.txt','dmesg-before.txt','dmesg-after.txt']:
   shutil.copyfile(evidence/name,out/name)
  if case=='missing_corner':
   stage=m.one(run,'*-openroad-stapostpnr'); stage.unlink(); stage.mkdir()
   original=source/stage.name
   corners=sorted(p for p in original.iterdir() if p.is_dir())
   for c in corners[:-1]: (stage/c.name).symlink_to(c,target_is_directory=True)
   expected='Missing '
  else:
   stage=m.one(run,'*-klayout-drc'); stage.unlink(); stage.mkdir()
   original=source/stage.name
   for p in original.iterdir():
    if p.name!='reports':(stage/p.name).symlink_to(p,target_is_directory=p.is_dir())
   (stage/'reports').mkdir()
   (stage/'reports/drc_violations.klayout.xml').symlink_to(original/'reports/drc_violations.klayout.xml')
   (stage/'reports/drc_violations.klayout.json').write_text('{}\n')
   expected='Incomplete KLayout rule report'
  try: m.collect(run,out)
  except AssertionError as e:
   assert expected in str(e),(case,str(e)); print('PASS rejected',case,':',e)
  else: raise RuntimeError('Collector accepted '+case)
