#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import os, pathlib, re, subprocess, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[3]
source=(ROOT/'projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/gpu-session-exec').read_text()
with tempfile.TemporaryDirectory() as d:
    p=pathlib.Path(d)
    for sub in ['run/libreelec','usr/lib/ion-r300-legacy/dri','usr/lib/ion-r300-legacy/gbm','usr/lib/kodi','scripts']:
        (p/sub).mkdir(parents=True)
    def write(name, s, executable=False):
        f=p/name
        f.write_text(s)
        if executable: f.chmod(0o755)
    write('scripts/gpu-session-exec',re.sub(r'(?<![A-Za-z0-9_])/(run|usr)(?=/)',lambda m:d+m.group(),source),True)
    write('scripts/gpu-runtime-profile','#!/bin/sh\necho mesa\n',True)
    write('usr/lib/kodi/kodi.bin','#!/bin/sh\nprintf "%s\\n" "${LIBGL_DRIVERS_PATH:-unset}" "${LIBGL_DRI3_DISABLE:-unset}" "${LD_LIBRARY_PATH:-unset}" "${__EGL_VENDOR_LIBRARY_FILENAMES:-unset}" "${GBM_BACKENDS_PATH:-unset}" "$*"\n',True)
    for f in ['libGLX_mesa.so.0','libEGL_mesa.so.0','libgbm.so.1','gbm/dri_gbm.so','dri/libdril_dri.so','dri/r300_dri.so','dri/swrast_dri.so','50_mesa.json']:
        write('usr/lib/ion-r300-legacy/'+f,'fixture')
    env=dict(os.environ)
    for name in ['LIBGL_DRIVERS_PATH','LIBGL_DRI3_DISABLE','LD_LIBRARY_PATH','__GLX_VENDOR_LIBRARY_NAME','__EGL_VENDOR_LIBRARY_FILENAMES','GBM_BACKENDS_PATH']:
        env.pop(name,None)
    for mark,selected,expect in [(True,True,True),(False,True,False),(True,False,False)]:
        write('run/libreelec/ion-xorg.conf','    # ION U480 RS690M DRI2\n' if mark else 'normal\n')
        write('run/libreelec/xorg-settings.conf',f'XORG_ARGS="-s 0 -config {d}/run/libreelec/ion-xorg.conf"\n' if selected else 'XORG_ARGS="-s 0"\n')
        # The relocated source also relocates the embedded config argument.
        result=subprocess.run([str(p/'scripts/gpu-session-exec'),str(p/'usr/lib/kodi/kodi.bin')],env=env,capture_output=True,text=True)
        assert result.returncode==0,result.stderr
        lines=result.stdout.splitlines()
        assert (lines[0]==str(p/'usr/lib/ion-r300-legacy/dri'))==expect,result.stdout
        assert (lines[1]=='1')==expect,result.stdout
        assert (lines[3]==str(p/'usr/lib/ion-r300-legacy/50_mesa.json'))==expect,result.stdout
        assert (lines[4]==str(p/'usr/lib/ion-r300-legacy/gbm'))==expect,result.stdout
        assert ('--gl-interface=glx' in lines[-1])==expect,result.stdout
        print('NATIVE_SESSION_ISOLATION=PASS',mark,selected)
