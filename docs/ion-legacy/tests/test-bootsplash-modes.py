#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Test actual boot-config generation and splash audit using isolated files."""
from pathlib import Path
import os
import re
import subprocess
import tempfile

repo = Path(__file__).resolve().parents[3]
device = repo / 'projects/Generic/devices/ION-legacy'
params = re.search(r'^SYSLINUX_PARAMETERS="([^"]+)"', (device/'options').read_text(), re.M).group(1)
assert 'vga=0x318' in params and 'video=efifb:auto' in params
mkimage = (repo/'scripts/mkimage').read_text()
installer = (repo/'packages/tools/installer/scripts/installer').read_text()
def stanza(config, label):
    return re.search(r'^LABEL '+re.escape(label)+r'\s*\n(.*?)(?=\n(?:LABEL|SAY)\s|\Z)', config, re.M|re.S).group(1)
def test_config(syslinux, grub, installed):
    normal='linux' if installed else 'run'
    efi=normal+'-efi-hd'
    safe=normal+'-safe'
    video=normal+'-video'
    for label, args in [(normal, ('vga=0x318','video=efifb:auto')),
                        (efi, ('vga=0x318','video=efifb:1920x1080')),
                        (safe, ('vga=0x318',)), (video, ('vga=ask',))]:
        for arg in args:
            assert arg in stanza(syslinux,label), (label,arg)
    assert 'video=efifb:' not in stanza(syslinux,safe)
    assert 'vga=0x318' not in stanza(syslinux,video)
    assert 'set gfxpayload=1920x1080,1280x720,auto' in grub
    assert 'unset gfxpayload' in grub
    assert 'UUID=system' in syslinux and 'UUID=storage' in syslinux
    assert 'UUID=system' in grub and 'UUID=storage' in grub

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    (root/'part1/EFI/BOOT').mkdir(parents=True)
    env=dict(os.environ,IMG_TMP=tmp,TMPDIR=tmp,DEVICE='ION-legacy',SYSLINUX_PARAMETERS=params,UUID_SYSTEM='system',UUID_STORAGE='storage',KERNEL_NAME='KERNEL',DISTRO='ION')
    start=mkimage.index('  ION_SYSLINUX_ARGS=""')
    end=mkimage.index('  mcopy "${IMG_TMP}/syslinux.cfg"',start)
    subprocess.run(['bash','-eu','-c',mkimage[start:end]],env=env,check=True)
    test_config((root/'syslinux.cfg').read_text(),(root/'grub.cfg').read_text(),False)
    print('PASS actual image boot configuration')
    env['DEVICE']='Generic'
    subprocess.run(['bash','-eu','-c',mkimage[start:end]],env=env,check=True)
    assert 'run-safe' not in (root/'syslinux.cfg').read_text()
    assert 'gfxpayload' not in (root/'grub.cfg').read_text()
    print('PASS non-ION image configuration unchanged in behavior')

    start=installer.index('    ION_BOOT_PROMPT=0')
    end=installer.index('    # uefi boot / hybrid mode',start)
    osrel=root/'os-release'
    osrel.write_text('DISTRO_DEVICE="ION-legacy"\n')
    snippet=installer[start:end].replace('/etc/os-release',str(osrel))
    subprocess.run(['sh','-eu','-c',snippet],env=env,check=True)
    test_config((root/'part1/syslinux.cfg').read_text(),(root/'part1/EFI/BOOT/grub.cfg').read_text(),True)
    assert 'TIMEOUT 30' in (root/'part1/syslinux.cfg').read_text()
    print('PASS actual installed boot configuration')
    osrel.write_text('DISTRO_DEVICE="Generic"\n')
    subprocess.run(['sh','-eu','-c',snippet],env=env,check=True)
    assert 'linux-safe' not in (root/'part1/syslinux.cfg').read_text()
    assert 'gfxpayload' not in (root/'part1/EFI/BOOT/grub.cfg').read_text()
    print('PASS non-ION installed configuration unchanged in behavior')

    init=(repo/'packages/sysutils/busybox/scripts/init').read_text()
    func=init[init.index('load_splash() {'):init.index('\ndo_reboot() {')]
    (root/'splash').mkdir()
    (root/'dev').mkdir()
    (root/'sys/class/graphics/fb0').mkdir(parents=True)
    (root/'dev/fb0').touch()
    (root/'dev/kmsg').touch()
    (root/'sys/class/graphics/fb0/name').write_text('fixturefb\n')
    (root/'splash/splash-boot.png').touch()
    (root/'splash/splash.conf').write_text((device/'splash/splash.conf').read_text().replace('/splash/',str(root)+'/splash/'))
    for src in ['/dev/fb0','/dev/kmsg','/sys/class/graphics/fb0/name','/splash/splash.conf']:
        func=func.replace(src,str(root)+src)
    (root/'bin').mkdir()
    ply=root/'bin/ply-image'
    ply.write_text('#!/bin/sh\nexit "$DRAW"\n')
    ply.chmod(0o755)
    env['PATH']=str(root/'bin')+':'+env['PATH']
    stub='''progress() { :; }
debug_msg() { :; }
fbset() {
    [ "$#" -eq 0 ] || exit 99
    printf 'geometry %s %s %s %s 32\\n' "$X" "$Y" "$X" "$Y"
}
'''
    for x,y,draw in [(1920,1080,0),(1024,768,0),(1920,1080,1)]:
        env.update(X=str(x),Y=str(y),DRAW=str(draw))
        subprocess.run(['sh','-c',stub+func+'\nload_splash'],env=env,check=True)
        record=(root/'dev/kmsg').read_text()
        assert f'geometry={x}x{y} depth=32' in record and f'draw_exit={draw}' in record
        print(f'PASS first splash audit {x}x{y} exit={draw}')
print('BOOT_SPLASH_MODE_FIXTURES=PASS')
