#!/usr/bin/env python3
"""Exercise the actual HDMI selection function without Kodi or audio hardware."""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "packages/addons/tools/externalhelper/source/resources/lib/externalhelper/utils.py"


def selector():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
              and node.name == "choose_external_alsa")
    scope = {}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[])),
                 str(SOURCE), "exec"), scope)
    return scope["choose_external_alsa"]


class HDMISelectionTests(unittest.TestCase):
    def setUp(self):
        self.choose = selector()

    def test_mesa_kodi_pulse_with_single_hdmi(self):
        self.assertEqual(self.choose("mesa", "auto", "PULSE:Default",
                                     ["hdmi:CARD=Generic,DEV=0"]),
                         "hdmi:CARD=Generic,DEV=0")

    def test_mesa_kodi_pulse_with_multiple_hdmi(self):
        self.assertIsNone(self.choose("mesa", "auto", "PULSE:Default",
                                      ["hdmi:CARD=Generic,DEV=0",
                                       "hdmi:CARD=Generic,DEV=1"]))

    def test_mesa_explicit_valid_hdmi(self):
        self.assertEqual(self.choose("mesa", "kodi", "ALSA:hdmi:CARD=Generic,DEV=1",
                                     ["hdmi:CARD=Generic,DEV=0",
                                      "hdmi:CARD=Generic,DEV=1"]),
                         "hdmi:CARD=Generic,DEV=1")

    def test_mesa_stale_hdmi_not_used(self):
        self.assertIsNone(self.choose("mesa", "kodi", "ALSA:hdmi:CARD=Old,DEV=0",
                                      ["hdmi:CARD=Generic,DEV=0",
                                       "hdmi:CARD=Generic,DEV=1"]))

    def test_nvidia_340_unchanged(self):
        self.assertEqual(self.choose("nvidia-340", "auto", None, []),
                         "hdmi:CARD=NVidia,DEV=0")

    def test_pulse_preference_disables_dedicated_pcm(self):
        self.assertIsNone(self.choose("mesa", "pulse", "ALSA:hdmi:CARD=Generic,DEV=0",
                                      ["hdmi:CARD=Generic,DEV=0"]))


if __name__ == "__main__":
    unittest.main()
