#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Stage a pinned NVIDIA installer privately. Never install or load a driver."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

VERSION = '580.196.11'
# Each destination is relative to the private, versioned prefix.
FILES = {
    'nvidia_drv.so': 'xorg/drivers/nvidia_drv.so',
    f'libglxserver_nvidia.so.{VERSION}': 'xorg/extensions/libglxserver_nvidia.so',
    **{f'{name}.so.{VERSION}': f'lib/{name}.so.{VERSION}' for name in (
        'libGLX_nvidia', 'libEGL_nvidia', 'libnvidia-eglcore', 'libnvidia-glcore',
        'libnvidia-glsi', 'libnvidia-gpucomp', 'libnvidia-tls', 'libnvidia-ml',
        'libcuda', 'libnvcuvid')},
    'nvidia-smi': 'bin/nvidia-smi', 'nvidia-xconfig': 'bin/nvidia-xconfig',
    '10_nvidia.json': 'metadata/10_nvidia.json',
    f'nvidia-application-profiles-{VERSION}-rc': 'metadata/application-profiles-rc',
}
ALIASES = {'libGLX_nvidia.so.0': 'libGLX_nvidia', 'libEGL_nvidia.so.0': 'libEGL_nvidia',
           'libnvidia-ml.so.1': 'libnvidia-ml', 'libcuda.so.1': 'libcuda',
           'libnvcuvid.so.1': 'libnvcuvid'}


def contained(root, name):
    path = (root / name).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f'Invalid installer member: {name}')
    return path


def stage(source, destination):
    root = source.resolve(strict=True)
    if destination.exists() or destination.is_symlink():
        raise ValueError('Refusing to overwrite staging destination')
    files = dict(FILES)
    firmware = sorted((root / 'firmware').glob('gsp*.bin'))
    if not firmware:
        raise ValueError('No GSP firmware found in installer')
    for path in firmware:
        files[str(path.relative_to(root))] = f'firmware/nvidia/{VERSION}/{path.name}'
    # Validate all inputs before publishing anything.
    checked = {dest: contained(root, name) for name, dest in files.items()}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.nvidia-stage-', dir=destination.parent) as tmp:
        work = Path(tmp) / 'payload'
        work.mkdir()
        for dest, path in checked.items():
            target = work / dest
            target.parent.mkdir(parents=True, exist_ok=True)
            if dest.startswith(('lib/', 'bin/', 'xorg/')):
                header = subprocess.check_output(['readelf', '-h', str(path)], text=True, env={'PATH':'/usr/bin:/bin','LC_ALL':'C'})
                if 'ELF64' not in header or 'Advanced Micro Devices X86-64' not in header:
                    raise ValueError(f'Not an x86-64 ELF: {path.name}')
            shutil.copyfile(path, target)
            target.chmod(0o755 if dest.startswith('bin/') else 0o644)
        for alias, name in ALIASES.items():
            (work / 'lib' / alias).symlink_to(f'{name}.so.{VERSION}')
        for alias, target in [('libcuda.so', 'libcuda.so.1'), ('libnvcuvid.so', 'libnvcuvid.so.1'), ('libEGL_nvidia.so','libEGL_nvidia.so.0')]:
            (work / 'lib' / alias).symlink_to(target)
        manifest = []
        for path in sorted(work.rglob('*')):
            if path.is_file() and not path.is_symlink():
                with path.open('rb') as f:
                    digest = hashlib.file_digest(f, 'sha256').hexdigest()
                manifest.append(f'{digest}  {path.relative_to(work)}')
        (work / 'SHA256SUMS').write_text('\n'.join(manifest)+'\n', encoding='ascii')
        work.rename(destination)
    print(f'MODERN_PRIVATE_STAGE=PASS files={len(checked)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    stage(args.source, args.destination)


if __name__ == '__main__':
    main()
