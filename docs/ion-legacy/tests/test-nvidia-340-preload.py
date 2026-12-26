#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""libpthread is preloaded for the native 340 driver only, never for Flatpak."""
import os, pathlib, subprocess, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[3]
LIB = ROOT / 'projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy'
SHOW = ['/bin/sh', '-c', 'printf "%s" "${LD_PRELOAD-unset}"']


def run(argv, preload=None):
    env = {k: v for k, v in os.environ.items() if k != 'LD_PRELOAD'}
    if preload is not None:
        env['LD_PRELOAD'] = preload
    r = subprocess.run(argv, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    session = d / 'gpu-session-exec'
    session.write_text((LIB / 'gpu-session-exec').read_text())
    session.chmod(0o755)
    profile = d / 'gpu-runtime-profile'
    for name, expected in (('nvidia-340', 'libpthread.so.0'), ('mesa', 'unset')):
        profile.write_text(f'#!/bin/sh\necho {name}\n')
        profile.chmod(0o755)
        assert run([str(session), *SHOW]) == expected, name
    profile.write_text('#!/bin/sh\necho nvidia-340\n')
    assert run([str(session), *SHOW], 'libm.so.6') == 'libpthread.so.0:libm.so.6'

policy = [str(LIB / 'flatpak-gl-policy'), '--exec', *SHOW]
assert run(policy) == 'unset'
assert run(policy, 'libpthread.so.0') == 'unset'
assert run(policy, 'libpthread.so.0:libm.so.6') == 'libm.so.6'
assert run(policy, 'libm.so.6') == 'libm.so.6'
print('NVIDIA_340_PRELOAD=PASS')
