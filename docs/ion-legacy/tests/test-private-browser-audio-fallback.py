#!/usr/bin/env python3
"""Regression tests for the ION private-browser audio handoff.

Run on the build host: python3 docs/ion-legacy/tests/test-private-browser-audio-fallback.py
No LibreELEC target, Kodi process or audio hardware is required.
"""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "packages/addons/tools/externalhelper/source/resources/lib/externalhelper/utils.py"


def load_handoff():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    fn = next(node for node in tree.body
              if isinstance(node, ast.FunctionDef) and node.name == "run_external_program")
    # Inspect the exact handoff region, not a string somewhere else in the file.
    try_node = next(node for node in ast.walk(fn)
                    if isinstance(node, ast.Try) and any(
                        isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                        and n.func.attr == "update"
                        and n.args and isinstance(n.args[0], ast.Call)
                        and isinstance(n.args[0].func, ast.Name)
                        and n.args[0].func.id == "ion_session_options"
                        for statement in node.body for n in ast.walk(statement)))
    return ast.unparse(ast.Module(body=try_node.body, type_ignores=[]))


class PrivateBrowserAudioFallback(unittest.TestCase):
    def setUp(self):
        self.handoff = load_handoff()

    def simulate(self, app, audio, alsa):
        environment = {"KODI_FLATPAK_PULSEAUDIO": audio}
        if alsa:
            environment["ION_EXTERNAL_ALSA"] = alsa
        logs = []
        class XBMC:
            LOGWARNING = 2
            @staticmethod
            def log(message, level):
                logs.append(message)
        scope = {
            "environment": environment, "app": app, "xbmc": XBMC,
            "ion_session_options": lambda *args: {},
            "gbm": False, "displayconfig": None, "audiodevice": None, "pulseaudio": True,
        }
        exec(self.handoff, scope)
        return environment, logs

    def test_vacuumtube_without_alsa_disables_private_audio(self):
        env, logs = self.simulate("rocks.shy.VacuumTube", "yes", None)
        self.assertEqual(env["KODI_FLATPAK_PULSEAUDIO"], "no")
        self.assertTrue(logs)

    def test_chrome_without_alsa_disables_private_audio(self):
        env, _ = self.simulate("com.google.Chrome", "yes", None)
        self.assertEqual(env["KODI_FLATPAK_PULSEAUDIO"], "no")

    def test_vacuumtube_with_alsa_keeps_audio(self):
        env, logs = self.simulate("rocks.shy.VacuumTube", "yes", "hdmi:CARD=PCH,DEV=0")
        self.assertEqual(env["KODI_FLATPAK_PULSEAUDIO"], "yes")
        self.assertEqual(logs, [])

    def test_retroarch_is_untouched(self):
        env, _ = self.simulate("org.libretro.RetroArch", "yes", None)
        self.assertEqual(env["KODI_FLATPAK_PULSEAUDIO"], "yes")

    def test_audio_disabled_remains_disabled(self):
        env, _ = self.simulate("rocks.shy.VacuumTube", "no", None)
        self.assertEqual(env["KODI_FLATPAK_PULSEAUDIO"], "no")


if __name__ == "__main__":
    unittest.main()
