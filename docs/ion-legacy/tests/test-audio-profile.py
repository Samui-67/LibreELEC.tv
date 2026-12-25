#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Move one stick between simulated PCs and check Kodi's audio settings."""
import os
from pathlib import Path
import runpy
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/audio-profile"
ION_DEVICE = "ALSA:hdmi:CARD=NVidia,DEV=0|HDA NVidia"
RYZEN_HDMI = "hdmi:CARD=Generic,DEV=0"


class PowerCut(Exception):
    pass


class AudioProfile(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.storage = self.dir / "storage"
        self.gui = self.storage / ".kodi/userdata/guisettings.xml"
        self.gui.parent.mkdir(parents=True)
        self.pcs = {}
        self.pc("ion", "NVidia", None)
        self.pc("ryzen", "Generic", RYZEN_HDMI)
        self.pc("gtx", "NVidia", "hdmi:CARD=NVidia,DEV=1")
        self.pc("analog", "Intel", None)
        self.module = runpy.run_path(str(SCRIPT))
        self.kodi({"audiooutput.audiodevice": ION_DEVICE, "audiooutput.channels": "8"})

    def pc(self, name, card, hdmi):
        base = self.dir / name
        dmi = base / "sys/class/dmi/id"
        dmi.mkdir(parents=True)
        (dmi / "board_name").write_text(name + "\n")
        (base / "proc/asound").mkdir(parents=True)
        (base / "proc/asound/cards").write_text(f" 0 [{card:<15}]: HDA-Intel - HDA {card}\n")
        self.pcs[name] = hdmi

    def kodi(self, values):
        """The user changes settings in Kodi."""
        if self.gui.exists():
            root = ET.fromstring(self.gui.read_text())
        else:
            root = ET.fromstring('<settings version="2"><setting id="audiooutput.guisoundmode">2</setting>'
                                 '<setting id="audiooutput.config" default="true">2</setting>'
                                 '<setting id="lookandfeel.skin">skin.estuary</setting></settings>')
        for key, value in values.items():
            for e in root.findall("setting"):
                if e.get("id") == key:
                    root.remove(e)
            ET.SubElement(root, "setting", id=key).text = value
        self.gui.write_text(ET.tostring(root, encoding="unicode"))

    def boot(self, name, cut=None):
        writes = 0
        real = os.replace

        def replace(*args):
            nonlocal writes
            writes += 1
            if cut == writes:
                raise PowerCut
            real(*args)
        os.replace = replace
        try:
            self.module["main"](self.storage, self.dir / name / "sys", self.dir / name / "proc",
                                lambda proc: self.pcs[name])
        except PowerCut:
            pass
        finally:
            os.replace = real
        return writes

    def values(self):
        root = ET.fromstring(self.gui.read_text())
        self.assertEqual(root.get("version"), "2")
        shared = {e.get("id"): e.text for e in root}
        self.assertEqual(shared["audiooutput.guisoundmode"], "2")
        self.assertEqual(shared["lookandfeel.skin"], "skin.estuary")
        return self.module["explicit"](root)

    def test_existing_settings_stay_on_the_ion(self):
        self.boot("ion")
        want = {"audiooutput.audiodevice": ION_DEVICE, "audiooutput.channels": "8"}
        self.assertEqual(self.values(), want)
        self.assertEqual(self.boot("ion"), 0, "a normal boot must not write")
        self.boot("ryzen")
        self.assertEqual(self.values(), {"audiooutput.audiodevice": "ALSA:" + RYZEN_HDMI})
        self.kodi({"audiooutput.passthrough": "true"})
        self.boot("ion")
        self.assertEqual(self.values(), want)
        self.boot("ryzen")
        self.assertEqual(self.values()["audiooutput.passthrough"], "true")

    def test_first_run_on_another_pc_returns_settings_to_their_owner(self):
        for other in ("ryzen", "gtx", "analog"):
            with self.subTest(other):
                self.setUp()
                self.boot(other)
                self.assertNotIn("audiooutput.channels", self.values())
                self.boot("ion")
                self.assertEqual(self.values()["audiooutput.channels"], "8")
                self.assertEqual(self.values()["audiooutput.audiodevice"], ION_DEVICE)

    def test_same_card_name_in_two_pcs(self):
        self.boot("ion")
        self.boot("gtx")
        self.assertEqual(self.values(), {"audiooutput.audiodevice": "ALSA:hdmi:CARD=NVidia,DEV=1"})
        self.boot("ion")
        self.assertEqual(self.values()["audiooutput.audiodevice"], ION_DEVICE)

    def test_unknown_output_is_left_to_kodi(self):
        self.boot("ion")
        self.boot("analog")
        self.assertEqual(self.values(), {})

    def test_power_cut_after_every_write(self):
        for after in ("ryzen", "ion", "gtx"):
            for cut in range(1, 12):
                with self.subTest(after=after, cut=cut):
                    self.setUp()
                    self.boot("ion")
                    self.boot("ryzen")
                    self.kodi({"audiooutput.passthrough": "true"})
                    ryzen = self.values()
                    self.boot("ion")
                    ion = self.values()
                    self.boot("ryzen", cut)
                    self.boot(after)
                    self.boot("ryzen")
                    self.assertEqual(self.values(), ryzen)
                    self.boot("ion")
                    self.assertEqual(self.values(), ion)

    def test_power_cut_on_the_very_first_run(self):
        for cut in range(1, 12):
            for after in ("ryzen", "ion"):
                with self.subTest(cut=cut, after=after):
                    self.setUp()
                    self.boot("ryzen", cut)
                    self.boot(after)
                    self.boot("ion")
                    self.assertEqual(self.values().get("audiooutput.audiodevice"), ION_DEVICE)
                    self.assertEqual(self.values().get("audiooutput.channels"), "8")

    def test_damaged_files(self):
        self.boot("ion")
        state = self.storage / ".config/ion-audio"
        for text in ("", "{", "[]", "{}", '{"pc": "../x"}'):
            (state / "current.json").write_text(text)
            self.boot("ion")
            self.assertEqual(self.values()["audiooutput.audiodevice"], ION_DEVICE)
        self.assertEqual(sorted(p.name for p in self.storage.rglob(".ion-audio-*")), [])
        self.gui.unlink()
        self.boot("ryzen")
        self.assertFalse(self.gui.exists())


if __name__ == "__main__":
    unittest.main()
