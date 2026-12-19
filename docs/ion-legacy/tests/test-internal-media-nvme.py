#!/usr/bin/env python3
"""Exercise the actual media helper with synthetic sysfs and mountinfo.
Only filesystem paths and the physical block-device check are redirected.
All mount/blockdev arguments are captured by mocks; no host devices touched.
"""
from pathlib import Path
import os
import subprocess
import tempfile

root = Path(__file__).resolve().parents[3]
source = (root / "packages/sysutils/udevil/ion-legacy/removable-media").read_text()
rules = (root / "packages/sysutils/udevil/ion-legacy/95-udevil-mount.rules").read_text()
assert 'KERNEL=="nvme[0-9]*n[0-9]*"' in rules and 'DRIVERS=="nvme"' in rules
with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    for name in ("dev", "sys/class/block", "sys/dev/block", "sys/bus/pci/drivers/ahci",
                 "sys/bus/pci/drivers/nvme", "proc/self", "usr/bin", "usr/sbin", "run/media/root", "bin"):
        (p/name).mkdir(parents=True, exist_ok=True)
    (p/"sys/bus/pci/drivers/other").mkdir()
    def file(path, data=""):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data)
    def link(path, dest):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(dest)
    def disk(name, part, driver, major):
        controller = p/"sys/devices"/driver/name
        if not controller.exists():
            controller.mkdir(parents=True)
            link(controller/"subsystem", p/"sys/bus/pci")
            link(controller/"driver", p/"sys/bus/pci/drivers"/driver)
        base = controller/"block"/name
        partition = base/part
        file(partition/"partition", "1")
        file(partition/"dev", major)
        file(p/"dev"/part)
        link(p/"sys/class/block"/part, partition)
        link(p/"sys/dev/block"/major, partition)
    disk("sda","sda1","ahci","8:1")
    disk("sda","sda2","ahci","8:2")
    disk("sda","sda3","ahci","8:3")
    disk("sdb","sdb1","ahci","8:17")
    disk("nvme0n1","nvme0n1p1","nvme","259:1")
    disk("nvme0n1","nvme0n1p2","nvme","259:2")
    disk("nvme1n1","nvme1n1p1","other","259:3")
    file(p/"proc/self/mountinfo","1 0 8:1 / /flash rw - vfat /dev/sda1 rw\n2 0 8:2 / /storage rw - ext4 /dev/sda2 rw\n")
    # Translate literal absolute paths; synthetic devices are regular files.
    import re
    target = re.sub(r"(?<![A-Za-z0-9_/])/(?:sys|proc|dev|usr|run)(?=/|[\s\"']|$)",
                    lambda m: str(p)+m.group(), source)
    # Path substitutions are easiest to verify by inspecting the important ones.
    assert str(p)+"/sys/class/block" in target
    assert str(p)+"/sys/dev/block" in target
    assert str(p)+"/dev/$name" in target
    target = target.replace('[ -b "', '[ -e "')
    helper=p/"helper"
    file(helper,target)
    def executable(path,data):
        file(path,"#!/bin/sh\n"+data+"\n")
        path.chmod(0o755)
    executable(p/"bin/udevadm", '''
printf 'ID_FS_TYPE=%s\\nID_FS_UUID=%s\\n' "${TEST_TYPE:-ext4}" "${TEST_UUID:-test-volume}"
''')
    executable(p/"usr/sbin/blkid", 'printf "%s\\n" "$TEST_DEVICE"')
    executable(p/"usr/bin/busybox", '''
printf 'blockdev %s\\n' "$*" >> "$TEST_TRACE"
case "$2" in --getro) echo 1;; esac
''')
    executable(p/"usr/bin/udevil",'printf "mount %s\\n" "$*" >> "$TEST_TRACE"')
    env=dict(os.environ,PATH=str(p/"bin")+":"+os.environ["PATH"],TEST_TRACE=str(p/"trace"))
    def call(name, *args, **overrides):
        v=dict(env,TEST_DEVICE=str(p/"dev"/name),**overrides)
        return subprocess.run(["sh",str(helper),name,*args],env=v,capture_output=True,text=True)
    for name in ("sdb1","nvme0n1p2"):
        result=call(name)
        assert result.returncode==0,(name,result.stderr)
    for name in ("sda1","sda2","sda3","nvme1n1p1","../sda1"):
        assert call(name).returncode!=0,name
    assert call("nvme0n1p2",TEST_TYPE="swap").returncode!=0
    assert call("nvme0n1p2","mount").returncode==0
    trace=(p/"trace").read_text()
    assert "--setro" in trace and "--getro" in trace
    assert "ro,nosuid,nodev,noexec,noload" in trace
    assert "ion-sata-volume-test-volume" in trace
    file(p/"proc/self/mountinfo","1 0 259:1 / /flash rw - vfat /dev/nvme0n1p1 rw\n2 0 259:2 / /storage rw - ext4 /dev/nvme0n1p2 rw\n")
    assert call("nvme0n1p1").returncode!=0
    assert call("nvme0n1p2").returncode!=0
    assert call("sdb1").returncode==0
    print("INTERNAL_MEDIA_FIXTURE=PASS (NVMe/SATA eligibility, boot and foreign driver rejection, guarded read-only mount)")
