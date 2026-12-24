#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the existing starter transaction for the targeted HDR upgrade."""
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import zipfile

root = Path(__file__).resolve().parents[1]
g = runpy.run_path(str(root / "projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/starter-seed"))
upgrade = g["externalhelper_upgrade"]
functions = upgrade.__globals__

with tempfile.TemporaryDirectory() as d:
    storage = Path(d) / "storage"
    repo = Path(d) / "repo"
    cache = storage / ".cache/ion-legacy"
    cache.mkdir(parents=True)
    addon = storage / ".kodi/addons/tools.externalhelper"
    utils = addon / "resources/lib/externalhelper/utils.py"
    utils.parent.mkdir(parents=True)
    utils.write_text("original revision 20\n")
    functions["EXTERNALHELPER_20_SHA256"] = hashlib.sha256(utils.read_bytes()).hexdigest()
    old = "12.80.8.20"
    new = "12.80.8.21"
    (addon/"addon.xml").write_text(f'<addon id="tools.externalhelper" version="{old}"/>')
    other = addon.parent / "tools.flatpak"
    other.mkdir()
    (other/"keep").write_text("unchanged")
    profile = storage / ".kodi/userdata/addon_data/tools.externalhelper"
    profile.mkdir(parents=True)
    (profile/"settings.xml").write_text("settings preserved")
    (repo/"tools.externalhelper").mkdir(parents=True)
    index = repo/"addons.xml.gz"
    index.write_bytes(gzip.compress(f'<addons><addon id="tools.externalhelper" version="{new}"/></addons>'.encode()))
    archive = repo / "tools.externalhelper" / f"tools.externalhelper-{new}.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("tools.externalhelper/addon.xml", f'<addon id="tools.externalhelper" version="{new}"/>')
        z.writestr("tools.externalhelper/resources/lib/externalhelper/utils.py", "revision 21\n")
    for p in (index,archive):
        Path(str(p)+".sha256").write_text(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n")

    assert upgrade(storage,repo)
    utils.write_text("custom modification")
    assert not upgrade(storage,repo)
    utils.write_text("original revision 20\n")
    for name in ("starter-seed-installed", "starter-seed-enabled"):
        (cache/name).write_text('{"addons":{}}')
    marker = Path(d)/"boot"
    g["handle_boot"](storage,repo,marker)
    assert marker.exists()
    assert utils.read_text() == "revision 21\n"
    assert (other/"keep").read_text() == "unchanged"
    assert (profile/"settings.xml").read_text() == "settings preserved"
    assert set(json.loads((cache/"starter-seed-installed").read_text())["addons"]) == {"tools.externalhelper"}
    assert not upgrade(storage,repo)
    # Force rollback to verify that both the executable files and registration
    # state participate in the existing journal transaction.
    g["finish"](storage,cache,rollback=True)
    assert utils.read_text() == "original revision 20\n"
    assert (other/"keep").read_text() == "unchanged"
    assert (profile/"settings.xml").read_text() == "settings preserved"
    assert not (cache/"starter-seed-pending").exists()
    assert upgrade(storage,repo)
    print("HDR_EXTERNALHELPER_UPGRADE_AND_ROLLBACK=PASS")
