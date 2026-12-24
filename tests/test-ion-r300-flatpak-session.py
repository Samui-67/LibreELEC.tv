#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import importlib.machinery
import importlib.util
from pathlib import Path
import os
import subprocess
import unittest
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
script = root / "projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/external-session"
loader = importlib.machinery.SourceFileLoader("ion_external", str(script))
module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(module)


class R300Flatpak(unittest.TestCase):
    def setUp(self):
        self.argv = ["/storage/.kodi/addons/tools.externalhelper/bin/start-plain-session",
                     module.FLATPAK_WRAPPER, "--system", "--socket=x11",
                     "--env=LIBGL_DRI3_DISABLE=0", "rocks.shy.VacuumTube", "--ozone-platform=x11"]
        self.preflight = ("mesa", True, "--system", "/flatpak", "rocks.shy.VacuumTube",
                          "org.freedesktop.Platform/x86_64/26.08")
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {"FLATPAK_GL_DRIVERS": "default"}).start()
        patch.object(Path, "is_dir", return_value=True).start()
        patch.object(Path, "is_file", return_value=True).start()
        self.command = patch.object(module, "command", return_value=subprocess.CompletedProcess(
            [], 0, "ion-r300-dri2\n", "")).start()

    def test_select_and_preserve_private_launcher(self):
        result = module.r300_flatpak_session(self.argv, self.preflight)
        self.assertEqual(os.environ["FLATPAK_GL_DRIVERS"], "ion-r300-dri2")
        self.assertEqual(result[:3], self.argv[:3])
        self.assertEqual(result[-2:], self.argv[-2:])
        self.assertIn("--env=LIBGL_DRI3_DISABLE=1", result)
        self.assertNotIn("--env=LIBGL_DRI3_DISABLE=0", result)
        self.assertIn("--socket=x11", result)
        module.check_private_vacuumtube_args(result[1:])

    def test_nvidia_and_gpu_off_unchanged(self):
        for profile in ("nvidia-340", "nvidia-580"):
            self.assertEqual(module.r300_flatpak_session(self.argv, (profile, *self.preflight[1:])), self.argv)
        self.assertEqual(module.r300_flatpak_session(self.argv, ("mesa", False, *self.preflight[2:])), self.argv)
        self.assertEqual(os.environ["FLATPAK_GL_DRIVERS"], "default")
        self.command.assert_not_called()

    def test_helper_failure_preserves_default(self):
        self.command.return_value = subprocess.CompletedProcess([], 1, "", "not validated")
        self.assertEqual(module.r300_flatpak_session(self.argv, self.preflight), self.argv)
        self.assertEqual(os.environ["FLATPAK_GL_DRIVERS"], "default")

    def test_missing_payload(self):
        with patch.object(Path, "is_dir", return_value=False):
            self.assertEqual(module.r300_flatpak_session(self.argv, self.preflight), self.argv)
        self.command.assert_not_called()

    def test_user_scope_unchanged(self):
        self.assertEqual(module.r300_flatpak_session(self.argv, ("mesa", True, "--user", *self.preflight[3:])), self.argv)
        self.command.assert_not_called()


if __name__ == "__main__":
    unittest.main()
