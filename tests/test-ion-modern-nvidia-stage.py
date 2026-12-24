#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

p = Path(sys.argv[1] if len(sys.argv)>1 else 'tools/ion-modern-nvidia-stage.py')
spec = importlib.util.spec_from_file_location('modern_stage', p)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
    root = Path(d); src = root/'source'; src.mkdir(); out = root/'private'/m.VERSION
    for name, dest in m.FILES.items():
        if dest.startswith(('lib/', 'bin/', 'xorg/')):
            shutil.copyfile('/bin/true', src/name)
        else:
            (src/name).write_text('test metadata\n')
    (src/'firmware').mkdir(); (src/'firmware/gsp-test.bin').write_bytes(b'test')
    m.stage(src,out)
    assert (out/'lib/libGLX_nvidia.so.0').resolve().is_file()
    assert (out/'lib/libcuda.so').resolve().is_file()
    assert not (root/'usr').exists()
    subprocess.run(['sha256sum','-c','SHA256SUMS'],cwd=out,check=True,stdout=subprocess.DEVNULL)
    print('PASS: isolated payload, aliases and hashes')
    def reject(dest):
        try: m.stage(src,dest)
        except (ValueError, FileNotFoundError, subprocess.CalledProcessError): pass
        else: raise AssertionError('unsafe payload accepted')
    reject(out); print('PASS: existing target protected')
    n=src/'nvidia_drv.so'; n.unlink(); reject(root/'missing'); assert not (root/'missing').exists(); print('PASS: missing member rejected')
    n.symlink_to('/bin/true'); reject(root/'escape'); assert not (root/'escape').exists(); print('PASS: outside symlink rejected')
    n.unlink(); n.write_text('not ELF'); reject(root/'bad'); assert not (root/'bad').exists(); print('PASS: invalid ELF rejected')
    shutil.copyfile('/bin/true',n); (src/'firmware/gsp-test.bin').unlink(); reject(root/'no-fw'); print('PASS: missing GSP rejected')
print('MODERN_STAGE_TESTS=PASS')
