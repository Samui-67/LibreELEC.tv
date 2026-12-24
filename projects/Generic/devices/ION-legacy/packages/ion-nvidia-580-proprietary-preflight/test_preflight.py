#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Synthetic archive/ELF tests; no real NVIDIA code, modules or hardware.
import io
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

import audit
import prepare


class PrepareTests(unittest.TestCase):
    def fixture(self, path):
        closed, opened, archive = path / "closed", path / "open", path / "sources.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            for name in prepare.DRM + prepare.HEADERS:
                original = name.encode()
                member = tarfile.TarInfo("top/kernel-open/" + name)
                member.size = len(original)
                tar.addfile(member, io.BytesIO(original))
                for root in (closed, opened / "kernel-open"):
                    f = root / name
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_bytes(original + (b" patched" if root != closed and name in prepare.DRM else b""))
        for name in ("nvidia/nv-kernel.o_binary", "nvidia-modeset/nv-modeset-kernel.o_binary",
                     "nvidia-drm/nvidia-drm-linux.c"):
            f = closed / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"vendor original")
        core = opened / "src/nvidia-modeset/_out/nv-modeset-kernel.o"
        core.parent.mkdir(parents=True)
        core.write_bytes(b"source built")
        link = opened / "kernel-open/nvidia-modeset/nv-modeset-kernel.o_binary"
        link.parent.mkdir(parents=True)
        link.symlink_to(core)
        return closed, opened, archive

    def test_valid(self):
        with tempfile.TemporaryDirectory() as td:
            closed, opened, archive = self.fixture(Path(td))
            prepare.main(closed, opened, archive, "top")
            for name in prepare.DRM:
                self.assertEqual((closed / name).read_bytes(), (opened / "kernel-open" / name).read_bytes())
            self.assertEqual((closed / "nvidia/nv-kernel.o_binary").read_bytes(), b"vendor original")
            self.assertEqual((closed / "nvidia-drm/nvidia-drm-linux.c").read_bytes(), b"vendor original")
            self.assertEqual((closed / "nvidia-modeset/nv-modeset-kernel.o_binary").read_bytes(), b"source built")

    def test_refuse_source_mismatch_before_changes(self):
        with tempfile.TemporaryDirectory() as td:
            closed, opened, archive = self.fixture(Path(td))
            first = (closed / prepare.DRM[0]).read_bytes()
            (closed / prepare.DRM[1]).write_bytes(b"wrong release")
            with self.assertRaises(SystemExit):
                prepare.main(closed, opened, archive, "top")
            self.assertEqual((closed / prepare.DRM[0]).read_bytes(), first)

    def test_refuse_untrusted_core(self):
        with tempfile.TemporaryDirectory() as td:
            closed, opened, archive = self.fixture(Path(td))
            link = opened / "kernel-open/nvidia-modeset/nv-modeset-kernel.o_binary"
            link.unlink()
            link.symlink_to(closed / "nvidia/nv-kernel.o_binary")
            with self.assertRaises(SystemExit):
                prepare.main(closed, opened, archive, "top")


class AuditTests(unittest.TestCase):
    def fixture(self, root, *, main_license="NVIDIA", version="580.196.11", symbol="plain_sym"):
        sym = root / "kernel.symvers"
        sym.write_text("0x00\tplain_sym\tvmlinux\tEXPORT_SYMBOL\n0x00\tgpl_sym\tvmlinux\tEXPORT_SYMBOL_GPL\n")
        (root / "Module.symvers").write_text("")
        for name in sorted(audit.NAMES):
            license = main_license if name == "nvidia" else "Dual MIT/GPL"
            fields = {"name": name.replace("-", "_"), "license": license,
                      "vermagic": "7.4.0-rc6 SMP", "version": version, "depends": ""}
            declarations = "\n".join(
                f'__attribute__((section(".modinfo"),used)) static const char info_{i}[] = "{key}={value}";'
                for i, (key, value) in enumerate(fields.items()))
            imported = symbol if name == "nvidia" else "plain_sym"
            text = declarations + f"\nextern void {imported}(void); void fn(void) {{ {imported}(); }}\n"
            subprocess.run(["cc", "-x", "c", "-c", "-o", str(root / (name + ".ko")), "-"],
                           input=text, text=True, check=True)
        return sym

    def test_valid_and_reject_bad_inputs(self):
        for params in ({}, {"main_license": "GPL"}, {"version": "wrong"},
                       {"symbol": "gpl_sym"}, {"symbol": "missing_sym"}):
            with self.subTest(params=params), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                sym = self.fixture(root, **params)
                if params:
                    with self.assertRaises(SystemExit):
                        audit.audit(root, sym, "nm", "readelf")
                else:
                    audit.audit(root, sym, "nm", "readelf")
                    (root / "nvidia-drm.ko").unlink()
                    with self.assertRaises(SystemExit):
                        audit.audit(root, sym, "nm", "readelf")


if __name__ == "__main__":
    unittest.main(verbosity=2)
