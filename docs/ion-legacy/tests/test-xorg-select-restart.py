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
  for dir in ['proc','run/libreelec','run/kernel-overlays','var/run','var/lib','storage/.config','etc/X11','sys/module','usr/lib/ion-legacy','usr/lib/xorg/modules/extensions','usr/lib/xorg','usr/sbin']:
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
  s=re.sub(r'(?<![A-Za-z0-9_])/(run|var|storage|etc|sys|usr|proc)(?=/|[" ;\n])',lambda m:str(f)+m.group(),s)
  write('xorg-select',s,0o755)
  write('proc/cmdline','quiet\n')
  write('usr/lib/ion-legacy/display-edid',f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{f}/reprobe-calls"\n',0o755)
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
  assert (f/'reprobe-calls').read_text().splitlines() == ['auto-reprobe 0000:01:00.0']*2
  print('XORG_REPROBE_HOOK=PASS')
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

  write('usr/lib/ion-legacy/gpu-stack-select','#!/bin/sh\nprintf "amdgpu\\t0000:01:00.0\\tamd-mesa\\t2\\n"\n',0o755)
  generator=(variant/'projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/xorg-busid-config').read_text()
  write('usr/lib/ion-legacy/xorg-busid-config',generator,0o755)
  for opt, second_profile, want in [('ion.mesa_prime=1','intel-mesa','true'), ('quiet','intel-mesa','true'), ('ion.mesa_prime=0','intel-mesa','false'), ('quiet','unbound','false'), ('ion.mesa_prime=1','unbound','false')]:
   for path in ['var/run/xorg-configure.done','run/libreelec/xorg-settings.conf','run/libreelec/ion-gpu-stack','run/libreelec/ion-xorg.conf']:
    (f/path).unlink(missing_ok=True)
   write('proc/cmdline',opt+'\n')
   write('usr/lib/ion-legacy/hardware-inventory',f'#!/bin/sh\nprintf "GPU\\t0000:01:00.0\\t0x1002\\t0x1900\\t0x030000\\t1\\tamdgpu\\tamd-mesa\\nGPU\\t0000:00:02.0\\t0x8086\\t0x0116\\t0x030000\\t0\\ti915\\t{second_profile}\\n"\n',0o755)
   result=subprocess.run(['sh',str(f/'xorg-select')],capture_output=True,text=True)
   assert result.returncode==0, (opt,second_profile,result.stderr)
   assert f'Option "AutoAddGPU" "{want}"' in (f/'run/libreelec/ion-xorg.conf').read_text()
   print('PRIME_GUARD=PASS',opt,second_profile,want)

  # The private DDX is only exposed when explicitly requested on one Radeon.
  (f/'usr/lib/ion-legacy/radeon-ddx/drivers').mkdir(parents=True)
  write('usr/lib/ion-legacy/radeon-ddx/drivers/radeon_drv.so','fixture')
  for stack, profile, opt, want in [
      ('radeon','amd-mesa','ion.radeon_ddx=1',True),
      ('radeon','amd-mesa','quiet',False),
      ('amdgpu','amd-mesa','ion.radeon_ddx=1',False),
      ('i915','intel-mesa','ion.radeon_ddx=1',False)]:
   for path in ['var/run/xorg-configure.done','run/libreelec/xorg-settings.conf','run/libreelec/ion-gpu-stack','run/libreelec/ion-xorg.conf']:
    (f/path).unlink(missing_ok=True)
   write('proc/cmdline',opt+'\n')
   write('usr/lib/ion-legacy/gpu-stack-select',f'#!/bin/sh\nprintf "{stack}\\t0000:01:00.0\\t{profile}\\t1\\n"\n',0o755)
   result=subprocess.run(['sh',str(f/'xorg-select')],capture_output=True,text=True)
   assert result.returncode==0, result.stderr
   config=f/'run/libreelec/ion-xorg.conf'
   assert config.exists()==want
   if want:
    assert 'ModulePath "/usr/lib/ion-legacy/radeon-ddx"' in config.read_text()
   print('RADEON_DDX_GUARD=PASS',stack,opt,want)

  # Access real PCI identity checks through a redirected sysfs fixture.
  import os
  pci=f/'sys/bus/pci/devices/0000:01:00.0'
  pci.mkdir(parents=True)
  write('sys/bus/pci/devices/0000:01:00.0/vendor','0x1002\n')
  write('sys/bus/pci/devices/0000:01:00.0/class','0x030000\n')
  paths=['var/run/xorg-configure.done','run/libreelec/xorg-settings.conf',
         'run/libreelec/ion-gpu-stack','run/libreelec/ion-xorg.conf']
  def clear_selection():
   for path in paths:
    (f/path).unlink(missing_ok=True)

  # Accelerate the real retry loop with a sleep stub. The bound-card selection
  # itself remains stubbed; the production loop and PCI ID checks execute.
  (f/'bin').mkdir()
  write('bin/sleep','#!/bin/sh\nexit 0\n',0o755)
  env=dict(os.environ,PATH=str(f/'bin')+':'+os.environ['PATH'])
  for device, second_gpu, success_at, want_count, want_success in [
      ('0x791f',False,13,13,True),
      ('0x791f',False,100,45,False),
      ('0x791e',False,13,10,False),
      ('0x791f',True,13,10,False)]:
   clear_selection()
   write('proc/cmdline','quiet\n')
   write('sys/bus/pci/devices/0000:01:00.0/device',device+'\n')
   other=f/'sys/bus/pci/devices/0000:00:02.0'
   if second_gpu:
    other.mkdir(exist_ok=True)
    (other/'class').write_text('0x030000\n')
   elif other.exists():
    (other/'class').unlink(missing_ok=True)
    other.rmdir()
   write('probe-count','0\n')
   write('usr/lib/ion-legacy/gpu-stack-select',f'''#!/bin/sh
n=$(cat "{f}/probe-count")
n=$((n+1))
echo "$n" > "{f}/probe-count"
[ "$n" -ge {success_at} ] || exit 1
printf "radeon\\t0000:01:00.0\\tamd-mesa\\t1\\n"
''',0o755)
   result=subprocess.run(['sh',str(f/'xorg-select')],capture_output=True,text=True,env=env,timeout=10)
   assert (int((f/'probe-count').read_text())==want_count),result.stderr
   assert (result.returncode==0)==want_success,result.stderr
   if not want_success:
    assert not (f/'run/libreelec/ion-gpu-stack').exists()
    assert not (f/'run/libreelec/ion-xorg-select.lock').exists()
   print('RS690M_RETRY=PASS',device,second_gpu,want_count,want_success)

  # Automatic U480 path: only exact RS690M and only with the private payload.
  (f/'usr/lib/ion-r300-legacy/dri').mkdir(parents=True)
  (f/'usr/lib/ion-r300-legacy/gbm').mkdir()
  for lib in ['libGLX_mesa.so.0','libEGL_mesa.so.0','libgbm.so.1','gbm/dri_gbm.so','dri/libdril_dri.so','dri/r300_dri.so','dri/swrast_dri.so','50_mesa.json']:
   write('usr/lib/ion-r300-legacy/'+lib,'fixture')
  for device, count, opts, custom, payload, want in [
      ('0x791f',1,'quiet',False,True,True),
      ('0x791f',1,'ion.r300_dri2=0',False,True,False),
      ('0x791e',1,'quiet',False,True,False),
      ('0x791f',2,'quiet',False,True,False),
      ('0x791f',1,'quiet',True,True,False),
      ('0x791f',1,'quiet',False,False,False)]:
   clear_selection()
   write('proc/cmdline',opts+'\n')
   write('sys/bus/pci/devices/0000:01:00.0/device',device+'\n')
   if custom:
    write('storage/.config/xorg.conf','custom layout')
   else:
    (f/'storage/.config/xorg.conf').unlink(missing_ok=True)
   if payload:
    write('usr/lib/ion-r300-legacy/libGLX_mesa.so.0','fixture')
   else:
    (f/'usr/lib/ion-r300-legacy/libGLX_mesa.so.0').unlink(missing_ok=True)
   write('usr/lib/ion-legacy/gpu-stack-select',f'#!/bin/sh\nprintf "radeon\\t0000:01:00.0\\tamd-mesa\\t{count}\\n"\n',0o755)
   result=subprocess.run(['sh',str(f/'xorg-select')],capture_output=True,text=True,env=env,timeout=10)
   assert result.returncode==0,result.stderr
   config=f/'run/libreelec/ion-xorg.conf'
   actual=config.exists() and '# ION U480 RS690M DRI2' in config.read_text()
   assert actual==want,(device,count,opts,custom,payload,result.stderr)
   if want:
    assert 'Option "AccelMethod" "EXA"' in config.read_text()
    assert 'Option "DRI" "2"' in config.read_text()
   print('RS690M_DRI2_AUTO=PASS',device,count,opts,custom,payload,want)
