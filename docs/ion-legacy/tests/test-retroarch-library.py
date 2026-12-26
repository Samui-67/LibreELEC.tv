#!/usr/bin/env python3
"""RetroArch library helper on temporary folders; no downloads."""
import importlib.util
import io
import json
import re
from pathlib import Path
import sys
import tempfile
import types
from unittest.mock import Mock, patch
import zipfile
import zlib

root = Path(__file__).resolve().parents[3]
source = root / "packages/addons/tools/flatpak/source/resources"
spec = importlib.util.spec_from_file_location("retroarch", source / "lib/flatpakhelper/retroarch.py")
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)
CORE = b"\x7fELF test"
requests = []

def server(url, limit, crc=zlib.crc32(CORE)):
    requests.append(url)
    name = url.rpartition("/")[2]
    if name == ".index-extended":
        cores = {c for s in r.SYSTEMS for c in (s.core, s.light_core)}
        return "".join(f"2026-01-01 {crc:08x} {c}_libretro.so.zip\n" for c in cores).encode()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        if name == "PPSSPP.zip":
            z.writestr("PPSSPP/lang/de.ini", "new")
            z.writestr("PPSSPP/font.zim", "new")
            return z.close() or out.getvalue()
        z.writestr(name.removesuffix(".zip"), CORE)
    return out.getvalue()

def offline(url, limit):
    raise OSError("offline")

defaults = (source / "retroarch.cfg").read_text()
with tempfile.TemporaryDirectory() as tmp:
    lib = r.RetroArchLibrary(tmp, light=False, fetch=server)
    cfg, playlists = lib.config / "retroarch.cfg", lib.config / "playlists"
    # New profile: menu, language and the paths of the application.
    lib.prepare_config(defaults, "de")
    text = cfg.read_text()
    assert 'user_language = "4"' in text and 'menu_driver = "xmb"' in text and 'audio_driver = "pulse"' in text
    assert all(f'{k} = "{v}"' in text for k, (_, v) in r.APP_PATHS.items())
    keys = re.findall(r"^(\w+) =", text, re.M)
    assert len(keys) == len(set(keys))
    lib.prepare_config(defaults, "en")
    assert cfg.read_text() == text

    # Empty console folders: nothing to download, no lists.
    assert lib.update() == (0, [], []) and not requests and not playlists.exists()
    games = lib.games
    (games / "nes/Sub").mkdir()
    for name in ("nes/B.NES", "nes/Sub/a.zip", "nes/.hidden.nes", "nes/readme.txt", "psx/G (Disc 1).cue",
                 "psx/G (Disc 1).bin", "psx/G (Disc 2).cue", "megacd/X.chd"):
        (games / name).touch()
    (games / "psx/G.m3u").write_text("#EXTM3U\nG (Disc 1).cue\nG (Disc 2).cue\n")
    result = lib.update()
    assert result.games == 4 and not result.failed_cores
    assert [(s.folder, need) for s, need in result.missing_bios] == [("megacd", True), ("psx", False)]
    nes = playlists / "Nintendo - Nintendo Entertainment System.lpl"
    load = lambda p: json.loads(p.read_text())
    assert [i["label"] for i in load(nes)["items"]] == ["a", "B"]
    assert [i["label"] for i in load(playlists / "Sony - PlayStation.lpl")["items"]] == ["G"]
    assert load(nes)["default_core_path"].endswith("/fceumm_libretro.so")

    # Choices of the user survive, vanished games go, nothing is loaded twice.
    data = load(nes)
    data["items"][1].update(label="My name", core_path="/other.so")
    data["items"].append({"path": "/media/usb/C.nes", "label": "C"})
    own = lib.config / "cores/own_libretro.so"
    own.touch()
    data["default_core_path"] = str(own)
    nes.write_text(json.dumps(data))
    (games / "nes/Sub/a.zip").rename(games / "a.zip")
    (games / "bios/bios_CD_E.bin").touch()
    requests.clear()
    result = lib.update()
    assert not requests and [s.folder for s, _ in result.missing_bios] == ["psx"]
    assert [i["label"] for i in load(nes)["items"]] == ["My name", "C"]
    assert load(nes)["default_core_path"] == str(own)

    # A damaged list is kept and does not stop the others.
    nes.write_text("old format")
    (games / "gb/T.gb").touch()
    messages = []
    lib.update(log=messages.append)
    assert nes.read_text() == "old format" and len(messages) == 1
    assert (playlists / "Nintendo - Game Boy.lpl").exists()

    # Offline or a wrong checksum: the list exists, no core is stored.
    (games / "snes/S.sfc").touch()
    for bad in (offline, lambda u, l: server(u, l, crc=1)):
        lib = r.RetroArchLibrary(tmp, light=False, fetch=bad)
        assert [s.folder for s in lib.update().failed_cores] == ["snes"]
        assert not (lib.config / "cores/snes9x_libretro.so").exists()
    calls = Mock(side_effect=OSError("offline"))
    (games / "gba/A.gba").touch()
    assert len(r.RetroArchLibrary(tmp, light=False, fetch=calls).update().failed_cores) == 2
    assert calls.call_count == 1
    assert r.RetroArchLibrary(tmp, light=True, fetch=server).update().failed_cores == []
    assert (lib.config / "cores/snes9x2010_libretro.so").exists()

# PSP: free data files next to the BIOS files, once, without replacing any.
with tempfile.TemporaryDirectory() as tmp:
    for name in ("emulators/psp/A.cso", "emulators/bios/PPSSPP/font.zim"):
        Path(tmp, name).parent.mkdir(parents=True, exist_ok=True)
        Path(tmp, name).write_text("own")
    broken = lambda url, limit: offline(url, limit) if "assets" in url else server(url, limit)
    result = r.RetroArchLibrary(tmp, light=False, fetch=broken).update()
    assert [s.folder for s in result.failed_cores] == ["psp"]
    assert r.RetroArchLibrary(tmp, light=False, fetch=server).update() == (1, [], [])
    assert Path(tmp, "emulators/bios/PPSSPP/lang/de.ini").read_text() == "new"
    assert Path(tmp, "emulators/bios/PPSSPP/font.zim").read_text() == "own"
    requests.clear()
    assert r.RetroArchLibrary(tmp, light=False, fetch=server).update() == (1, [], []) and not requests

# Existing profile: repair empty default folders only.
with tempfile.TemporaryDirectory() as tmp:
    lib = r.RetroArchLibrary(tmp, light=False, fetch=offline)
    own = "~/.var/app/org.libretro.RetroArch/config/retroarch"
    for folder in ("shaders", "system", "cores"):
        (lib.config / folder).mkdir(parents=True)
        (lib.config / folder / "used").touch()
    cfg = lib.config / "retroarch.cfg"
    cfg.write_text(f'menu_driver = "ozone"\njoypad_autoconfig_dir = "{own}/autoconfig"\n'
                   f'video_shader_dir = "{own}/shaders"\nsystem_directory = "{own}/system"\n'
                   f'libretro_info_path = "{own}/cores"\noverlay_directory = "/storage/mine"\n')
    lib.prepare_config(defaults, "de")
    text = cfg.read_text()
    assert 'menu_driver = "ozone"' in text and "user_language" not in text
    assert 'joypad_autoconfig_dir = "/app/share/libretro/autoconfig"' in text
    assert 'libretro_info_path = "/app/share/libretro/info"' in text
    assert f'video_shader_dir = "{own}/shaders"' in text and 'overlay_directory = "/storage/mine"' in text
    assert lib.bios_folder() == lib.config / "system"

# The launcher shows what is missing and never stops the start.
for name in ("externalhelper", "externalhelper.utils", "xbmc", "xbmcaddon", "xbmcgui"):
    sys.modules[name] = Mock()
sys.modules["externalhelper"].utils = sys.modules["externalhelper.utils"]
sys.path.insert(0, str(source / "lib"))
from flatpakhelper import gui as g
texts = {}
for lang in ("en_gb", "de_de"):
    po = (source / f"language/resource.language.{lang}/strings.po").read_text()
    entries = re.findall(r'msgctxt "#(\d+)"\nmsgid "(.*)"\nmsgstr "(.*)"', po)
    texts[lang] = {int(n): (translated or english).replace("\\n", "\n") for n, english, translated in entries}
assert set(texts["de_de"]) == set(range(30024, 30029)) <= set(texts["en_gb"])
for strings in texts.values():
    gui = g.FlatpakGui.__new__(g.FlatpakGui)
    gui.addon_name, gui.addon_path = "Flatpak", str(source.parent)
    gui.ls = strings.__getitem__
    gui.toast, gui.toast_error = Mock(), Mock()
    g.xbmc.getLanguage.return_value = "de"
    g.xbmcgui.Dialog.reset_mock()
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("psx/A.chd", "megacd/B.chd"):
            path = Path(tmp, "emulators", name)
            path.parent.mkdir(parents=True)
            path.touch()
        with patch.object(g, "RetroArchLibrary", lambda: g_library(tmp)):
            g_library = lambda home: r.RetroArchLibrary(home, light=False, fetch=server)
            gui.prepare_retroarch()
            message = g.xbmcgui.Dialog.return_value.ok.call_args.args[1]
            assert "bios_CD_E.bin" in message and f"{tmp}/emulators/bios" in message
            assert "PlayStation" in gui.toast.call_args.args[0] and not gui.toast_error.called
            g.xbmcgui.DialogProgressBG.return_value.update.assert_called()
        with patch.object(g, "RetroArchLibrary", side_effect=OSError("full")):
            gui.prepare_retroarch()
print("RETROARCH_LIBRARY=PASS")
