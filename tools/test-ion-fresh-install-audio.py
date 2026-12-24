#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Regression fixtures for the fresh-install generic PCM failure (U465/U466)."""
from pathlib import Path
import runpy
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
session = runpy.run_path(str(root / "projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/external-session"))
detect = session["detected_default_alsa"]
resolve = session["resolve_session_alsa"]
g = resolve.__globals__
listing = """null
    Discard all samples
hdmi:CARD=Generic,DEV=0
    HD-Audio Generic, TCL SMART TV
    HDMI Audio Output
hdmi:CARD=Generic,DEV=1
    HD-Audio Generic, HDMI 1
    HDMI Audio Output
hdmi:CARD=Generic,DEV=2
    HD-Audio Generic, HDMI 2
    HDMI Audio Output
sysdefault:CARD=Generic_1
    HD-Audio Generic, CX20632 Analog
    Default Audio Device
"""
with tempfile.TemporaryDirectory() as d:
    proc = Path(d)
    (proc / "cards").write_text(" 0 [Generic        ]: HDA-Intel - HD-Audio Generic\n 1 [Generic_1      ]: HDA-Intel - HD-Audio Generic\n")
    card = proc / "card0"
    card.mkdir()
    def eld(n, present, valid, name=""):
        (card / f"eld#0.{n}").write_text(f"monitor_present {present}\neld_valid {valid}\nmonitor_name {name}\n")
    eld(0, 1, 1, "TCL SMART TV")
    eld(1, 0, 0)
    eld(2, 0, 0)
    assert detect(listing, proc) == "hdmi:CARD=Generic,DEV=0"
    g["command"] = lambda *args: subprocess.CompletedProcess(args, 0, listing, "")
    for app in ("com.google.Chrome", "org.mozilla.firefox", "rocks.shy.VacuumTube", "org.libretro.RetroArch"):
        env = dict(ION_EXTERNAL_APP=app, ION_EXTERNAL_ALSA="sysdefault", KODI_FLATPAK_PULSEAUDIO="yes")
        assert resolve("mesa", env, proc) == "hdmi:CARD=Generic,DEV=0"
        assert env["ION_EXTERNAL_ALSA"] == "hdmi:CARD=Generic,DEV=0"
        assert env["KODI_FLATPAK_PULSEAUDIO"] == "yes"
    env = dict(ION_EXTERNAL_APP="org.libretro.RetroArch", ION_EXTERNAL_ALSA="sysdefault")
    assert resolve("nvidia-340", env, proc) == "sysdefault"
    env["ION_EXTERNAL_ALSA"] = "hdmi:CARD=Generic,DEV=2"
    assert resolve("mesa", env, proc) == "hdmi:CARD=Generic,DEV=2"
    eld(0, 0, 0)
    eld(1, 1, 1, "TCL SMART TV")
    moved = listing.replace("TCL SMART TV", "HDMI 0").replace("HDMI 1", "TCL SMART TV")
    assert detect(moved, proc) == "hdmi:CARD=Generic,DEV=1"
    eld(2, 1, 1, "another monitor")
    assert detect(moved, proc) is None
    env = dict(ION_EXTERNAL_APP="com.google.Chrome", ION_EXTERNAL_ALSA="default", KODI_FLATPAK_PULSEAUDIO="yes")
    assert resolve("mesa", env, proc) == ""
    assert "ION_EXTERNAL_ALSA" not in env and env["KODI_FLATPAK_PULSEAUDIO"] == "no"
    eld(1, 0, 0)
    eld(2, 0, 0)
    assert detect(listing, proc) == "sysdefault:CARD=Generic_1"
    eld(0, 1, 0)
    assert detect(listing, proc) is None
print("FRESH_INSTALL_AUDIO_SELECTION=PASS")
