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
assert 'KERNEL=="mmcblk[0-9]*", SUBSYSTEMS=="mmc"' in rules
assert 'ATTRS{class}=="0x0101*|0x0106*"' in rules
optical_rules = [line for line in rules.splitlines() if 'KERNEL=="sr*"' in line]
assert len(optical_rules) == 2 and all('SUBSYSTEMS' not in line and 'ID_CDROM' in line for line in optical_rules)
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
    for driver in ("ata_piix", "sata_nv"):
        (p/"sys/bus/pci/drivers"/driver).mkdir()
    disk("sdc","sdc1","ata_piix","8:33")
    file(p/"sys/devices/ata_piix/sdc/class", "0x01018a\n")
    disk("sdd","sdd1","sata_nv","8:49")
    file(p/"sys/devices/sata_nv/sdd/class", "0x010600\n")
    disk("sde","sde1","other","8:65")
    file(p/"sys/devices/other/sde/class", "0x030000\n")
    # eMMC below an ACPI host, without any PCI device.
    card = p/"sys/devices/platform/mmc1:0001"
    card.mkdir(parents=True)
    link(card/"subsystem", p/"sys/bus/mmc")
    (p/"sys/bus/mmc").mkdir()
    for number, major in (("1","179:1"),("2","179:2")):
        partition = card/"block/mmcblk1"/("mmcblk1p"+number)
        file(partition/"partition", number)
        file(partition/"dev", major)
        file(p/"dev"/partition.name)
        link(p/"sys/class/block"/partition.name, partition)
        link(p/"sys/dev/block"/major, partition)
    # Optical with a non-AHCI/non-USB PCI controller.
    optical = p/"sys/devices/other/sr0"
    file(optical/"dev", "11:0")
    file(p/"dev/sr0")
    link(p/"sys/class/block/sr0", optical)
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
printf 'ID_FS_TYPE=%s\\nID_FS_UUID=%s\\nID_CDROM=%s\\nID_PATH=%s\\n' "${TEST_TYPE:-ext4}" "${TEST_UUID:-test-volume}" "${TEST_CDROM:-0}" "pci-test-optical"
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
    for name in ("sdb1","nvme0n1p2","sdc1","sdd1","mmcblk1p2"):
        result=call(name)
        assert result.returncode==0,(name,result.stderr)
    for name in ("sda1","sda2","sda3","nvme1n1p1","sde1","../sda1"):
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
    (p/"trace").unlink()
    assert call("mmcblk1p2","mount").returncode==0
    assert "--setro" in (p/"trace").read_text()
    file(p/"proc/self/mountinfo","1 0 179:1 / /flash rw - vfat /dev/mmcblk1p1 rw\n2 0 179:2 / /storage rw - ext4 /dev/mmcblk1p2 rw\n")
    assert call("mmcblk1p2").returncode!=0
    assert call("sr0",TEST_TYPE="udf",TEST_CDROM="0").returncode!=0
    assert call("sr0",TEST_TYPE="ext4",TEST_CDROM="1").returncode!=0
    assert call("sr0","mount",TEST_TYPE="udf",TEST_CDROM="1").returncode==0
    assert call("sr0","mount",TEST_TYPE="iso9660",TEST_CDROM="1").returncode==0
    trace=(p/"trace").read_text()
    assert "mount --mount -o ro,nosuid,nodev,noexec " in trace
    assert "ion-sata-optical-pci-test-optical" in trace
    print("INTERNAL_MEDIA_FIXTURE=PASS (NVMe/AHCI/IDE/SATA/eMMC and optical eligibility, boot and foreign driver rejection, guarded read-only mount)")
