#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Isolated test of the actual selector with redirected paths and stub configurator.
# No Xorg, kernel module, or real GPU operation is performed.
import pathlib, tempfile, subprocess, sys, time
root=pathlib.Path(__file__).resolve().parents[3]
p='projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/xorg-select'
for variant in [root]:
 with tempfile.TemporaryDirectory() as d:
  f=pathlib.Path(d)
  for dir in ['run/libreelec','run/kernel-overlays','var/run','var/lib','storage/.config','etc/X11','sys/module','usr/lib/ion-legacy','usr/lib/xorg/modules/extensions','usr/lib/xorg','usr/sbin']:
   (f/dir).mkdir(parents=True,exist_ok=True)
  def write(path,s,mode=0o644):
   t=f/path;t.write_text(s);t.chmod(mode)
  write('run/kernel-overlays/nvidia-family','none\n')
  (f/'run/kernel-overlays/ion-nvidia-stack/mesa').mkdir(parents=True)
  write('run/kernel-overlays/ion-nvidia-stack/driver','none\n')
  write('usr/lib/ion-legacy/nvidia-boot-family','#!/bin/sh\necho skip\n',0o755)
  write('usr/lib/ion-legacy/gpu-stack-select','#!/bin/sh\nprintf "amdgpu\\t0000:01:00.0\\tamd-mesa\\t1\\n"\n',0o755)
  for name in ['usr/lib/libGL_glvnd.so.1','usr/lib/libGLX_glvnd.so.0','usr/lib/libGLX_mesa.so.0','usr/lib/xorg/modules/extensions/libglx_mesa.so']:
   write(name,'fixture')
  for name,target in {'libGL.so':'usr/lib/libGL_glvnd.so.1','libGLX.so':'usr/lib/libGLX_glvnd.so.0','libGLX_indirect.so.0':'usr/lib/libGLX_mesa.so.0','libglx.so':'usr/lib/xorg/modules/extensions/libglx_mesa.so'}.items():
   (f/'run/kernel-overlays/ion-nvidia-stack/mesa'/name).symlink_to(f/target)
  write('usr/lib/xorg/xorg-configure',f'''#!/bin/sh
if [ -e "{f}/wait" ]; then
  touch "{f}/waiting"
  while [ -e "{f}/wait" ]; do sleep 0.05; done
fi
touch "{f}/var/run/xorg-configure.done"
printf 'XORG_ARGS=""\n' > "{f}/run/libreelec/xorg-settings.conf"
for link in libGL.so libGLX.so libGLX_indirect.so.0 libglx.so; do
  ln -sf "{f}/run/kernel-overlays/ion-nvidia-stack/mesa/$link" "{f}/var/lib/$link"
done
if [ -e "{f}/fail" ]; then ln -sf "{f}/wrong" "{f}/var/lib/libGL.so"; fi
''',0o755)
  # Relocate the production selector only; do not invoke real Xorg or modules.
  s=(variant/p).read_text()
  import re
  s=re.sub(r'(?<![A-Za-z0-9_])/(run|var|storage|etc|sys|usr)(?=/|[" ;\n])',lambda m:str(f)+m.group(),s)
  write('xorg-select',s,0o755)
  write('fail','')
  first=subprocess.run(['sh',str(f/'xorg-select')],capture_output=True,text=True)
  print(first.stdout+first.stderr,end='')
  print(variant,'FIRST_RC',first.returncode,'MARKER',(f/'var/run/xorg-configure.done').exists(),'ARGS',(f/'run/libreelec/xorg-settings.conf').exists())
  assert first.returncode!=0
  assert not (f/'var/run/xorg-configure.done').exists()
  assert not (f/'run/libreelec/xorg-settings.conf').exists()
  (f/'fail').unlink()
  second=subprocess.run(['sh',str(f/'xorg-select')],capture_output=True,text=True)
  print(second.stdout+second.stderr,end='')
  print(variant,'RETRY_RC',second.returncode)
  assert second.returncode == 0
  third=subprocess.run(['sh',str(f/'xorg-select')],capture_output=True,text=True)
  assert third.returncode == 0
  print('XORG_RETRY_AND_RESTART=PASS')
  for path in ['var/run/xorg-configure.done','run/libreelec/xorg-settings.conf','run/libreelec/ion-gpu-stack']:
   (f/path).unlink()
  write('wait','')
  first=subprocess.Popen(['sh',str(f/'xorg-select')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
  try:
   deadline=time.monotonic()+5
   while not (f/'waiting').exists() and time.monotonic()<deadline:
    time.sleep(0.05)
   assert (f/'waiting').exists(), 'first selector did not enter configurator'
   second=subprocess.run(['sh',str(f/'xorg-select')],capture_output=True,text=True,timeout=5)
   assert second.returncode != 0 and 'already running' in second.stderr
   (f/'wait').unlink()
   output,_=first.communicate(timeout=5)
   print(output,end='')
   assert first.returncode == 0
  finally:
   if first.poll() is None:
    (f/'wait').unlink(missing_ok=True)
    first.terminate()
    first.communicate(timeout=5)
  print('XORG_CONCURRENT_START=PASS')
