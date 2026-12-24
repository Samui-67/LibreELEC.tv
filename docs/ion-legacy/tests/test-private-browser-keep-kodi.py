#!/usr/bin/env python3
"""Regression: isolated browser sessions must not inherit KEEP_KODI."""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "packages/addons/tools/externalhelper/source/resources/lib/externalhelper/utils.py"


def load_options():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    fn = next(node for node in tree.body
              if isinstance(node, ast.FunctionDef) and node.name == "ion_session_options")
    code = compile(ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[])),
                   str(SOURCE), "exec")
    namespace = {
        "selected_gpu_profile": lambda: "mesa",
        "starter_display_policy": lambda *args: {},
        "settings": type("Settings", (), {
            "getString": lambda self, key: "background" if key == "ion_return" else "",
            "getBool": lambda self, key: False,
        })(),
        "json": __import__("json"),
        "xbmc": type("XBMC", (), {
            "executeJSONRPC": lambda self, _: '{"result":[]}',
        })(),
    }
    exec(code, namespace)
    return namespace["ion_session_options"]


class KeepKodiTests(unittest.TestCase):
    def test_isolated_browsers_never_keep_kodi(self):
        options = load_options()
        for app in ("com.google.Chrome", "rocks.shy.VacuumTube"):
            with self.subTest(app=app):
                self.assertNotIn("ION_EXTERNAL_KEEP_KODI",
                                 options(app, None, None, False))

    def test_other_apps_preserve_background_policy(self):
        options = load_options()
        self.assertEqual(options("org.libretro.RetroArch", None, None, False)
                         .get("ION_EXTERNAL_KEEP_KODI"), "1")


if __name__ == "__main__":
    unittest.main()
