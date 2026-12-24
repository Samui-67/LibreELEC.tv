#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Run the production configurator with a relocated root; no hardware commands.
from pathlib import Path
import re
import subprocess
import tempfile

repo = Path(__file__).resolve().parents[3]
source = (repo / 'packages/x11/xserver/xorg-server/scripts/xorg-configure').read_text()
for family, stack, version in [
    ('340', 'nvidia-legacy', '340.108'), ('580', 'nvidia-open', '580.196.11'),
    ('none', 'amdgpu', ''), ('nouveau', 'modesetting', ''),
    ('340', 'amdgpu', ''), ('580', 'i915', ''),
]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        stage = root/'run/kernel-overlays/ion-nvidia-stack'
        def write(path, content, mode=0o644):
            target = root/path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
            target.chmod(mode)
        write('usr/lib/ion-legacy/hades-stack-activate', 'fixture')
        write('usr/lib/ion-legacy/nvidia-open-session', '#!/bin/sh\nexit 0\n', 0o755)
        # Fail explicitly if a hardware-loading path is accidentally called.
        write('usr/lib/ion-legacy/nvidia-legacy-load', '#!/bin/sh\nexit 99\n', 0o755)
        write('run/kernel-overlays/nvidia-family', family+'\n')
        write('run/kernel-overlays/ion-nvidia-stack/driver', family+'\n')
        if version:
            write('sys/module/nvidia/version', version+'\n')
        for name in ['libGL.so','libGLX.so','libGLX_indirect.so.0','libglx.so',
                     'nvidia_drv.so','libnvidia-ml.so.1','libvdpau_nvidia.so.1',
                     'nvidia-smi','nvidia-xconfig','modules/nvidia.ko']:
            write('usr/lib/fixture/'+name, name)
            path = stage/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(root/'usr/lib/fixture'/name)
        for name in ['libGL.so','libGLX.so','libGLX_indirect.so.0','libglx.so']:
            write('usr/lib/mesa-fixture/'+name, name)
            path = stage/'mesa'/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(root/'usr/lib/mesa-fixture'/name)
        if stack == 'nvidia-open':
            write('run/libreelec/ion-xorg.conf', 'fixture')
        # Redirect all literal filesystem accesses, including the public paths.
        program = re.sub(r'(?<![A-Za-z0-9_])/(run|var|storage|etc|sys|usr)(?=/|[" ;\n])',
                         lambda m: str(root)+m.group(), source)
        write('configure', program, 0o755)
        args = ['sh', str(root/'configure'), stack]
        if stack == 'nvidia-open':
            args.append(str(root/'run/libreelec/ion-xorg.conf'))
        result = subprocess.run(args, capture_output=True, text=True)
        assert result.returncode == 0, (family, stack, result.stdout, result.stderr)
        linkbase = stage if stack.startswith('nvidia-') else stage/'mesa'
        for name in ['libGL.so','libGLX.so','libGLX_indirect.so.0','libglx.so']:
            assert (root/'var/lib'/name).readlink() == linkbase/name
        if stack.startswith('nvidia-'):
            for name in ['nvidia_drv.so','libnvidia-ml.so.1','libvdpau_nvidia.so.1','nvidia-smi']:
                assert (root/'var/lib'/name).readlink() == stage/name
        else:
            assert not (root/'var/lib/nvidia_drv.so').exists()
        # A foreign marker must not silently permit another family.
        (root/'var/run/xorg-configure.done').unlink()
        write('run/kernel-overlays/nvidia-family','unsupported\n')
        assert subprocess.run(args, capture_output=True).returncode != 0
        print('PASS public aliases', family, stack)
print('HADES_XORG_LINK_FIXTURES=PASS')
