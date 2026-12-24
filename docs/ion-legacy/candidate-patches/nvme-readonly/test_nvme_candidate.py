import os
import pathlib
import subprocess
import tempfile
import unittest

SOURCE = pathlib.Path(__file__).with_name('removable-media.candidate').read_text()
DATA = 'ebd0a0a2-b9e5-4433-87c0-68b6b72699c7'
LINUX = '0fc63daf-8483-4772-8e79-3d69d8477de4'
EFI = 'c12a7328-f81f-11d2-ba4b-00a0c93ec93b'
RECOVERY = 'de94bba4-06d1-4d40-a16a-bfd50179d6ac'
MSR = 'e3c9e316-0b5c-4db8-817d-f92df00215ae'

class CandidateTest(unittest.TestCase):
    def stub(self, name, content):
        path = self.root / 'bin' / name
        path.write_text(content)
        path.chmod(0o755)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        for directory in ['dev', 'sys/class/block', 'sys/dev/block', 'sys/bus/pci/drivers/nvme',
                          'sys/bus/pci/drivers/ahci', 'run/media/root', 'bin']:
            (self.root / directory).mkdir(parents=True, exist_ok=True)
        pci = self.root / 'sys/devices/pci0000:00/0000:00:01.0'
        nvme = pci / 'nvme/nvme0/nvme0n1'
        nvme.mkdir(parents=True)
        (pci / 'subsystem').symlink_to(self.root / 'sys/bus/pci')
        (pci / 'driver').symlink_to(self.root / 'sys/bus/pci/drivers/nvme')
        self.partition('nvme0n1p3', nvme, '259:3')
        usb = self.root / 'sys/devices/usbhost/sda'
        usb.mkdir(parents=True)
        self.partition('sda1', usb, '8:1')
        self.partition('sda2', usb, '8:2')
        self.mounts = self.root / 'mountinfo'
        self.mounts.write_text('10 1 8:1 / /flash ro - vfat /dev/sda1 ro\n'
                               '11 1 8:2 / /storage rw - ext4 /dev/sda2 rw\n')
        self.properties = self.root / 'properties'
        self.calls = self.root / 'calls'
        self.stub('udevadm', '#!/bin/sh\ncat "$PROPS"\n')
        self.stub('blkid', '#!/bin/sh\nprintf "%s\\n" "$BLKID_OUT"\n')
        self.stub('busybox', '#!/bin/sh\nprintf "%s\\n" "$*" >> "$CALLS"\n[ "$2" != --getro ] || echo 1\n')
        self.stub('udevil', '#!/bin/sh\nprintf "%s\\n" "$*" >> "$CALLS"\n')
        s = SOURCE.replace('[ -b "/dev/$name" ]', '[ -e "/dev/$name" ]')
        for a,b in [('/proc/self/mountinfo', str(self.mounts)),
                    ('/sys/class/block', str(self.root/'sys/class/block')),
                    ('/sys/dev/block', str(self.root/'sys/dev/block')),
                    ('/sys/bus/pci', str(self.root/'sys/bus/pci')),
                    ('/usr/sbin/blkid', str(self.root/'bin/blkid')),
                    ('/usr/bin/busybox', str(self.root/'bin/busybox')),
                    ('/usr/bin/udevil', str(self.root/'bin/udevil')),
                    ('/run/media/root', str(self.root/'run/media/root')),
                    ('/dev/$name', str(self.root/'dev/$name'))]:
            s = s.replace(a,b)
        self.script = self.root/'candidate'
        self.script.write_text(s)
        self.env = dict(os.environ, PATH=str(self.root/'bin')+':'+os.environ['PATH'],
                        PROPS=str(self.properties), CALLS=str(self.calls),
                        BLKID_OUT=str(self.root/'dev/nvme0n1p3'))

    def partition(self, name, disk, dev):
        p=disk/name
        p.mkdir()
        (p/'partition').write_text('1\n')
        (p/'dev').write_text(dev+'\n')
        (self.root/'sys/class/block'/name).symlink_to(p)
        (self.root/'sys/dev/block'/dev).symlink_to(p)
        (self.root/'dev'/name).touch()

    def run_candidate(self, parttype=DATA, fstype='ntfs', mode='mount'):
        self.properties.write_text(f'ID_FS_TYPE={fstype}\nID_FS_UUID=TEST-123\nID_PART_ENTRY_TYPE={parttype}\n')
        return subprocess.run(['sh', str(self.script), 'nvme0n1p3', mode], env=self.env,
                              capture_output=True, text=True)

    def test_data_partition_is_read_only(self):
        r=self.run_candidate()
        self.assertEqual(r.returncode, 0, r.stderr)
        s=self.calls.read_text()
        self.assertIn('blockdev --setro',s)
        self.assertIn('--mount -o ro,nosuid,nodev,noexec',s)
        self.assertLess(s.index('blockdev --setro'), s.index('--mount'))

    def test_ext4_noload(self):
        r=self.run_candidate(LINUX,'ext4')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('ro,nosuid,nodev,noexec,noload',self.calls.read_text())

    def test_protected_or_unknown_types_rejected(self):
        for kind in (EFI,RECOVERY,MSR,'','not-a-guid'):
            with self.subTest(kind=kind):
                self.assertNotEqual(self.run_candidate(kind).returncode, 0)
                self.assertFalse(self.calls.exists())

    def test_boot_disk_excluded(self):
        self.mounts.write_text('11 1 259:3 / /storage rw - ntfs /dev/nvme0n1p3 rw\n'
                               '10 1 8:1 / /flash ro - vfat /dev/sda1 ro\n')
        self.assertNotEqual(self.run_candidate().returncode,0)
        self.assertFalse(self.calls.exists())

    def test_already_mounted_rejected(self):
        with self.mounts.open('a') as f: f.write('12 1 259:3 / /elsewhere rw - ntfs /dev/nvme0n1p3 rw\n')
        self.assertNotEqual(self.run_candidate().returncode,0)
        self.assertFalse(self.calls.exists())

    def test_duplicate_uuid_rejected(self):
        self.env['BLKID_OUT'] += '\n/dev/another'
        self.assertNotEqual(self.run_candidate().returncode,0)
        self.assertFalse(self.calls.exists())

    def test_unknown_boot_device_rejected(self):
        self.mounts.write_text('10 1 8:1 / /flash ro - vfat /dev/sda1 ro\n')
        self.assertNotEqual(self.run_candidate().returncode, 0)
        self.assertFalse(self.calls.exists())

    def test_set_readonly_failure_prevents_mount(self):
        self.stub('busybox', '#!/bin/sh\nprintf "%s\\n" "$*" >> "$CALLS"\nexit 1\n')
        self.assertNotEqual(self.run_candidate().returncode, 0)
        self.assertNotIn('--mount', self.calls.read_text())

if __name__ == '__main__': unittest.main(verbosity=2)
