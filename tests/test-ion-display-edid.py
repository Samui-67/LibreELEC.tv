#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import contextlib
import io
import re
import runpy
import subprocess
import tempfile

repo = Path(__file__).resolve().parents[1]
src = repo / 'projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy'
lib = runpy.run_path(str(src / 'display-edid'))
action, valid, status = (lib[x] for x in ('action', 'edid_valid', 'status'))
data = bytearray(128)
data[:8] = bytes.fromhex('00ffffffffffff00')
data[-1] = -sum(data) % 256
assert valid(data)
assert not valid(data[:-1])
data_bad = bytearray(data)
data_bad[10] ^= 1
assert not valid(data_bad)

def rejected(callback):
    try:
        callback()
    except ValueError:
        return
    raise AssertionError('unsafe operation accepted')

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    sysfs, storage = root/'sys', root/'storage'
    pci = sysfs/'devices/pci0000:00/0000:01:00.0'
    pci.mkdir(parents=True)
    drm = sysfs/'class/drm'
    (drm/'card0').mkdir(parents=True)
    (drm/'card0/device').symlink_to(pci)
    external = ['DVI-D-1', 'DVI-I-1', 'DVI-A-1', 'VGA-1', 'HDMI-A-1', 'HDMI-B-1', 'DP-1', 'DP-1-2']
    ports = external + ['eDP-1', 'LVDS-1']
    for port in ports:
        p = drm/f'card0-{port}'
        p.mkdir()
        (p/'status').write_text('disconnected\n')
        (p/'modes').write_text('')
        (p/'edid').write_bytes(b'')
    p = drm/'card0-DVI-D-1'
    rejected(lambda: action(sysfs, storage, 'capture', p.name))
    rejected(lambda: action(sysfs, storage, 'force', 'card0-eDP-1'))
    rejected(lambda: action(sysfs, storage, 'force', 'card0-LVDS-1'))
    rejected(lambda: action(sysfs, storage, 'force', '../../etc/passwd'))
    for port in ['DVI-D-1', 'VGA-1', 'HDMI-A-1', 'DP-1', 'DP-1-2']:
        p = drm/f'card0-{port}'
        action(sysfs, storage, 'force', p.name)
        assert (p/'status').read_text() == ('on-digital\n' if port.startswith('DVI') else 'on\n')
        action(sysfs, storage, 'reprobe', p.name)
        assert (p/'status').read_text() == 'detect\n'
        (p/'status').write_text('disconnected\n')
    p = drm/'card0-DVI-D-1'
    (p/'status').write_text('connected\n')
    (p/'edid').write_bytes(data_bad)
    rejected(lambda: action(sysfs, storage, 'capture', p.name))
    (p/'edid').write_bytes(data)
    action(sysfs, storage, 'capture', p.name)
    files = list((storage/'.config/ion-display').glob('*.bin'))
    assert len(files) == 1 and files[0].read_bytes() == data
    action(sysfs, storage, 'capture', p.name)
    assert len(list((storage/'.config/ion-display').glob('*.bin'))) == 1
    rejected(lambda: action(sysfs, storage, 'force', 'card0-HDMI-A-1'))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        status(sysfs)
    assert 'pci=0000:01:00.0 status=connected edid_bytes=128 edid_valid=True' in buf.getvalue()
    for port in ports:
        assert 'card0-'+port in buf.getvalue()
    # The boot recovery uses native detect only. Fake sysfs never calls a driver.
    reprobe = lib['auto_reprobe']
    pcibus = sysfs/'bus/pci/devices'
    pcibus.mkdir(parents=True)
    (pcibus/pci.name).symlink_to(pci)
    driver = pci/'driver'
    driver.symlink_to('/drivers/nouveau')
    def reset_ports():
        for port in ports:
            (drm/f'card0-{port}'/'status').write_text('disconnected\n')
    for native in ['nouveau', 'i915', 'xe', 'radeon', 'amdgpu']:
        driver.unlink()
        driver.symlink_to('/drivers/'+native)
        reset_ports()
        reprobe(sysfs, pci.name, 'quiet video=efifb:auto')
        for port in ports:
            assert (drm/f'card0-{port}'/'status').read_text() == (
                'detect\n' if port in external else 'disconnected\n')
    for policy in ['video=DVI-D-1:d', 'drm.edid_firmware=x.bin', 'ion.display_reprobe=0']:
        reset_ports()
        reprobe(sysfs, pci.name, policy)
        assert all((drm/f'card0-{port}'/'status').read_text() == 'disconnected\n' for port in ports)
    (drm/'card0-eDP-1'/'status').write_text('connected\n')
    reprobe(sysfs, pci.name, 'quiet')
    assert (drm/'card0-DVI-D-1'/'status').read_text() == 'disconnected\n'
    reset_ports()
    enabled = drm/'card0-DVI-D-1'/'enabled'
    enabled.write_text('enabled\n')
    reprobe(sysfs, pci.name, 'quiet')
    assert (drm/'card0-DVI-D-1'/'status').read_text() == 'disconnected\n'
    enabled.unlink()
    # Do not touch the selected GPU if another DRM owner exists.
    other = drm/'card1-HDMI-A-1'
    other.mkdir()
    (other/'status').write_text('disconnected\n')
    reprobe(sysfs, pci.name, 'quiet')
    assert (drm/'card0-DVI-D-1'/'status').read_text() == 'disconnected\n'
    (other/'status').unlink()
    other.rmdir()
    reset_ports()
    driver.unlink()
    driver.symlink_to('/drivers/nvidia')
    reprobe(sysfs, pci.name, 'quiet')
    assert (drm/'card0-DVI-D-1'/'status').read_text() == 'disconnected\n'
    print('AUTO_REPROBE_FIXTURES=PASS')
    print('DISPLAY_EDID_FIXTURES=PASS')

    # Relocate the production getedid dispatcher and simulate a validated ION profile.
    edid_script = (repo/'packages/sysutils/busybox/scripts/getedid').read_text()
    edid_script = re.sub(r'(?<![A-Za-z0-9_])/(run|usr)(?=/)', lambda m: str(root)+m.group(), edid_script)
    prog = root/'getedid'
    prog.write_text(edid_script)
    helper = root/'usr/lib/ion-legacy/gpu-runtime-profile'
    helper.parent.mkdir(parents=True)
    helper.write_text('#!/bin/sh\nexit 0\n')
    helper.chmod(0o755)
    state = root/'run/libreelec/ion-gpu-stack'
    state.parent.mkdir(parents=True)
    for stack, profile, count, label in [
        ('modesetting','nvidia-nouveau',1,'nouveau'),
        ('amdgpu','amd-mesa',2,'intel/amd'),
        ('i915','intel-mesa',1,'intel/amd'),
        ('nvidia-legacy','nvidia-340',1,'nvidia'),
        ('nvidia-open','nvidia-580',1,'nvidia'),
    ]:
        state.write_text(f'{stack}\t0000:01:00.0\t{profile}\t{count}\n')
        res = subprocess.run(['sh',str(prog),'gpu'],capture_output=True,text=True)
        assert res.returncode == 0 and res.stdout.strip() == label, res
        if profile == 'nvidia-nouveau' or count > 1:
            for cmd in ('create','delete'):
                res = subprocess.run(['sh',str(prog),cmd],capture_output=True,text=True)
                assert res.returncode == 7, res
    print('GETEDID_ION_DISPATCH=PASS')
