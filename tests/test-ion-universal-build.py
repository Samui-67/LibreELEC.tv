#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Regression tests for the audited private Universal build profile."""
import os
import pathlib
import runpy
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
AUDIT = runpy.run_path(str(ROOT / "scripts/ion-universal-audit.py"))
NVIDIA = AUDIT["NVIDIA_REQUIRED"]
R300 = AUDIT["R300_REQUIRED"]
parse = AUDIT["parse_listing"]
compare = AUDIT["compare"]
BASE = "LibreELEC-ION-legacy.x86_64-13.0-devel-20261222121156-fe648d6.system"
NEW = "LibreELEC-ION-legacy.x86_64-13.0-devel-20261222213139-80b0115.system"


def listing(paths, overrides=()):
    entries = {"": "drwxr-xr-x 0/0 123 2026-12-22 12:00 squashfs-root"}
    for path in paths:
        entries[path] = f"-rw-r--r-- 0/0 12 2026-12-22 12:00 squashfs-root/{path}"
    entries.update(dict(overrides))
    return "\n".join(entries.values()) + "\n"


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.old = parse(listing(NVIDIA + ("usr/bin/kodi", "lib/firmware/file with space")))
        self.new = parse(listing(NVIDIA + R300 + ("usr/bin/kodi", "lib/firmware/file with space")))

    def test_complete(self):
        self.assertFalse(compare(self.old, self.new)[0])

    def test_missing_nvidia(self):
        self.new.pop(NVIDIA[0])
        errors, _ = compare(self.old, self.new)
        self.assertIn("CANDIDATE_MISSING_REQUIRED " + NVIDIA[0], errors)
        self.assertIn("REMOVED " + NVIDIA[0], errors)

    def test_missing_unrelated_component(self):
        self.new.pop("usr/bin/kodi")
        self.assertIn("REMOVED usr/bin/kodi", compare(self.old, self.new)[0])

    def test_missing_reference_driver(self):
        self.old.pop(NVIDIA[0])
        self.assertIn("REFERENCE_MISSING_REQUIRED " + NVIDIA[0], compare(self.old, self.new)[0])

    def test_missing_r300(self):
        self.new.pop(R300[0])
        self.assertIn("CANDIDATE_MISSING_REQUIRED " + R300[0], compare(self.old, self.new)[0])

    def test_symlink_target_and_owner(self):
        prefix = "usr/lib/ion-r300-legacy/"
        link, actual = prefix + "libGLX_mesa.so.0", prefix + "libGLX_mesa.so.0.0.0"
        self.new = parse(listing(NVIDIA + R300 + (actual, "usr/bin/kodi", "lib/firmware/file with space"),
                                 [(link, f"lrwxrwxrwx 0/0 20 2026-12-22 12:00 squashfs-root/{link} -> libGLX_mesa.so.0.0.0")]))
        self.assertFalse(compare(self.old, self.new)[0])
        self.new.pop(actual)
        self.assertIn("CANDIDATE_MISSING_REQUIRED " + link, compare(self.old, self.new)[0])
        self.new["usr/bin/kodi"] = AUDIT["Entry"]("-rw-r--r--", 12, "0/81")
        self.assertTrue(any(x.startswith("OWNER_CHANGED") for x in compare(self.old, self.new)[0]))

    def test_incomplete_listing(self):
        with self.assertRaises(ValueError):
            parse("not a SquashFS listing")
        with self.assertRaises(ValueError):
            parse(listing(NVIDIA) + "broken squashfs-root/file\n")

    def test_regular_size_change_is_reported(self):
        self.new["usr/bin/kodi"] = AUDIT["Entry"]("-rw-r--r--", 20, "0/0")
        errors, changes = compare(self.old, self.new)
        self.assertFalse(errors)
        self.assertIn("SIZE_CHANGED 12 -> 20 usr/bin/kodi", changes)


class WrapperTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        for directory in ("scripts", "bin", "target", "home"):
            (self.root / directory).mkdir()
        for filename in ("ion-universal-build", "ion-universal-audit.py"):
            shutil.copy2(ROOT / "scripts" / filename, self.root / "scripts")
        self.fake("unsquashfs", '#!/bin/sh\n[ "$1" = -lln ] || exit 2\ncat "$2"\n')
        self.fake("git", '#!/bin/sh\ncase "$1" in\n branch) echo ion-legacy-kernel7 ;;\n status|fetch) : ;;\n rev-parse) echo 80b0115789d7af882155104e311ef2d056c36601 ;;\n *) exit 2 ;;\nesac\n')
        self.fake("make", f'''#!/bin/sh
set -eu
[ "$1" = system ]
[ "$ION_K7_NVIDIA580_TEST" = 1 ]
[ "$ION_R300_DRI2_TEST" = 1 ]
[ "$ION_K7_EXPERIMENTAL_OBJTOOL" = 1 ]
[ "$PROJECT:$DEVICE:$ARCH" = Generic:ION-legacy:x86_64 ]
[ -z "${{BUILD_SUFFIX:-}}" ]
# Outlast the timestamp granularity of the file system for find -newer.
sleep 0.05
cp fixture target/{NEW}
printf kernel > target/{NEW[:-7]}.kernel
''')
        (self.root / "target" / BASE).write_text(listing(NVIDIA + ("usr/bin/kodi",)))
        (self.root / "fixture").write_text(listing(NVIDIA + R300 + ("usr/bin/kodi",)))
        self.env = dict(os.environ, HOME=str(self.root / "home"),
                        PATH=str(self.root / "bin") + ":" + os.environ["PATH"],
                        ION_K7_NVIDIA580_TEST="0", ION_R300_DRI2_TEST="0",
                        ION_K7_EXPERIMENTAL_OBJTOOL="0", BUILD_SUFFIX="ion-vulkan")

    def fake(self, name, content):
        path = self.root / "bin" / name
        path.write_text(content)
        path.chmod(0o755)

    def run_wrapper(self, *args):
        return subprocess.run([str(self.root / "scripts/ion-universal-build"), *args],
                              env=self.env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True)

    def test_build_and_verify(self):
        result = self.run_wrapper()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("UNIVERSAL_BUILD_GATE=PASS", result.stdout)
        self.fake("make", "#!/bin/sh\nexit 99\n")
        result = self.run_wrapper("--verify-only", "target/" + NEW)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("UNIVERSAL_BUILD_GATE=PASS", result.stdout)
        self.assertTrue(list((self.root / "home/Downloads").glob("ION-Universal-*.log")))

    def test_fail_closed(self):
        (self.root / "fixture").write_text(listing(R300 + ("usr/bin/kodi",)))
        result = self.run_wrapper()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("UNIVERSAL_BUILD_GATE=FAIL", result.stdout)
        self.assertNotIn("UNIVERSAL_BUILD_GATE=PASS", result.stdout)

    def test_make_failure(self):
        self.fake("make", "#!/bin/sh\nexit 99\n")
        result = self.run_wrapper()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("UNIVERSAL_BUILD_GATE=PASS", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
