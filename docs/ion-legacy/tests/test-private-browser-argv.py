#!/usr/bin/env python3
"""Check the real private-browser worker argument rewrites without importing systemd code."""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/external-session"
WRAPPER = "/storage/.kodi/addons/tools.flatpak/bin/flatpak-run-wrapper"


def worker_audio_off_rewrite(worker):
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == worker)
    candidates = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "argv":
            if isinstance(node.value, ast.List) and any(isinstance(v, ast.Constant) and v.value == "--nosocket=pulseaudio" for v in node.value.elts):
                candidates.append(node)
    if len(candidates) != 1:
        raise AssertionError(f"{worker}: expected exactly one no-audio rewrite, got {len(candidates)}")
    expression = ast.Expression(candidates[0].value)
    return compile(ast.fix_missing_locations(expression), str(SOURCE), "eval")


class PrivateBrowserArgvTests(unittest.TestCase):
    def test_browser_workers_preserve_system_selector(self):
        for worker, app in (
            ("private_chrome_worker", "com.google.Chrome"),
            ("private_vacuumtube_worker", "rocks.shy.VacuumTube"),
        ):
            with self.subTest(worker=worker):
                argv = [WRAPPER, "--system", "--env=DISPLAY=:0", "--socket=x11", app]
                updated = eval(worker_audio_off_rewrite(worker), {"argv": argv})
                self.assertEqual(updated[0], WRAPPER)
                self.assertEqual(updated[1], "--system")
                self.assertEqual(updated[2], "--nosocket=pulseaudio")
                self.assertEqual(updated[3:], argv[2:])
                # The managed wrapper itself adds `flatpak run`; flatpakhelper
                # supplies only the installation scope, options and app ID.
                self.assertNotIn("run", updated[1:])
                self.assertEqual(updated.count("--nosocket=pulseaudio"), 1)


if __name__ == "__main__":
    unittest.main()
