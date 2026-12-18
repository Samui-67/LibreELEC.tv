#!/usr/bin/env python3
import os
import pathlib
import subprocess
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / 'projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/storage-inventory'

class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.sys = self.root / 'sys'
        self.blocks = self.sys / 'class/block'
        self.blocks.mkdir(parents=True)
        self.mounts = self.root / 'mountinfo'
        self.mounts.write_text('')

    def disk(self, name, dev, removable='0', parts=()):
        path = self.sys / 'devices' / name
        path.mkdir(parents=True)
        (path / 'dev').write_text(dev + '\n')
        (path / 'removable').write_text(removable + '\n')
        (self.blocks / name).symlink_to(path)
        for part, partdev in parts:
            partpath = path / part
            partpath.mkdir()
            (partpath / 'dev').write_text(partdev + '\n')
            (partpath / 'partition').write_text('1\n')
            (self.blocks / part).symlink_to(partpath)

    def run_inventory(self):
        return subprocess.run(['sh', str(SCRIPT), str(self.sys), str(self.mounts)],
                              capture_output=True, text=True, check=True).stdout.splitlines()

    def test_multiple_controllers_and_system_partition(self):
        self.disk('sda', '8:0', parts=[('sda1', '8:1')])
        self.disk('sdb', '8:16', removable='1', parts=[('sdb1', '8:17')])
        self.disk('nvme0n1', '259:0', parts=[('nvme0n1p1', '259:1')])
        self.disk('mmcblk0', '179:0', parts=[('mmcblk0p1', '179:1')])
        self.mounts.write_text('21 1 8:17 / /storage rw - ext4 /dev/sdb1 rw\n'
                               '22 1 259:1 / /media/disk ro - ext4 /dev/nvme0n1p1 ro\n')
        lines = self.run_inventory()
        self.assertIn('BLOCK\tsdb1\tscsi\tsdb\t1\tyes\tyes', lines)
        self.assertIn('BLOCK\tnvme0n1p1\tnvme\tnvme0n1\t0\tyes\tno', lines)
        self.assertIn('BLOCK\tmmcblk0p1\tmmc\tmmcblk0\t0\tno\tno', lines)
        self.assertIn('BLOCK\tsda1\tscsi\tsda\t0\tno\tno', lines)
        self.assertIn('BLOCK\tsdb\tscsi\tsdb\t1\tno\tno', lines)

    def test_unknown_properties_and_no_private_labels(self):
        self.disk('nvme1n1', '259:2')
        (self.sys / 'devices/nvme1n1/removable').unlink()
        (self.sys / 'devices/nvme1n1/dev').unlink()
        lines = self.run_inventory()
        self.assertIn('BLOCK\tnvme1n1\tnvme\tnvme1n1\tunknown\tunknown\tunknown', lines)

    def test_missing_mountinfo_fails(self):
        self.mounts.unlink()
        result = subprocess.run(['sh', str(SCRIPT), str(self.sys), str(self.mounts)],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)

if __name__ == '__main__':
    unittest.main(verbosity=2)
