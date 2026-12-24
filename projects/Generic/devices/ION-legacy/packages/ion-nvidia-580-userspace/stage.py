#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Install the exact pinned userspace payload into a private versioned prefix."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import tempfile


def digest(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
        return h.hexdigest()


def relative(value):
    p = PurePosixPath(value)
    if p.is_absolute() or not p.parts or '..' in p.parts or str(p) != value:
        raise ValueError(f'Unsafe member: {value}')
    return p


def stage(source, destination, manifest):
    source = source.resolve(strict=True)
    if destination.exists() or destination.is_symlink():
        raise ValueError('Refusing to overwrite destination')
    data = json.loads(manifest.read_text())
    if data['version'] != '580.196.11' or len(data['files']) != 29 or len(data['aliases']) != 14:
        raise ValueError('Unexpected payload manifest')
    files = {}
    for row in data['files']:
        src = (source / relative(row['source'])).resolve(strict=True)
        dst = relative(row['destination'])
        if dst.parts[0] not in ('bin','lib','xorg','metadata','firmware') or dst in files:
            raise ValueError(f'Unexpected destination: {dst}')
        if not src.is_relative_to(source) or not src.is_file() or src.stat().st_size != row['bytes'] or digest(src) != row['sha256']:
            raise ValueError(f'Source integrity failure: {src.name}')
        files[dst] = (src, row['sha256'])
    aliases = {}
    for row in data['aliases']:
        dst = relative(row['path']); target = relative(row['target'])
        if len(target.parts) != 1 or dst in aliases or dst in files or dst.parent / target not in files:
            raise ValueError(f'Unexpected alias: {dst}')
        aliases[dst] = target
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.ion580-stage-', dir=destination.parent) as tmp:
        work = Path(tmp) / 'payload'; work.mkdir(mode=0o755)
        for dst, (src, sha) in sorted(files.items()):
            target = work / dst; target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, target); target.chmod(0o755 if dst.parts[0]=='bin' else 0o644)
            if digest(target) != sha: raise ValueError(f'Copy integrity failure: {dst}')
        for dst,target in sorted(aliases.items()):
            (work / dst).symlink_to(str(target))
        # Do not publish a module tree, global EGL metadata or global GL aliases.
        for path in work.rglob('*'):
            if path.is_symlink() and (not path.resolve(strict=True).is_relative_to(work) or not path.resolve().is_file()):
                raise ValueError(f'Invalid alias: {path}')
        (work/'SHA256SUMS').write_text(''.join(f'{sha}  {dst}\n' for dst,(_,sha) in sorted(files.items())))
        (work/'SYMLINKS').write_text(''.join(f'{dst} -> {target}\n' for dst,target in sorted(aliases.items())))
        (work/'SHA256SUMS').chmod(0o644); (work/'SYMLINKS').chmod(0o644)
        # The private prefix remains inaccessible until all copies are checked.
        if destination.exists() or destination.is_symlink(): raise ValueError('Destination collision')
        work.rename(destination)
    print('PACKAGE_PAYLOAD=PASS', len(files), 'files', len(aliases), 'aliases')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path); parser.add_argument('destination',type=Path); parser.add_argument('manifest',type=Path)
    a=parser.parse_args(); stage(a.source,a.destination,a.manifest)
