#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only

import gzip
import hashlib
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

EXPECTED = {
    "tools.gnupg",
    "tools.externalhelper",
    "tools.flatpak",
    "flatpak.chrome",
    "flatpak.firefox",
    "flatpak.vacuumtube",
    "flatpak.retroarch",
}

run = Path(sys.argv[1]).resolve(strict=True)
system = Path(sys.argv[2]).resolve(strict=True)

head = subprocess.check_output(
    ["git", "rev-parse", "HEAD"],
    text=True
).strip()

assert (run / "starters-complete").is_file()
assert (run / "source-commit.txt").read_text().strip() == head

seed = run / "seed"
assert seed.is_dir()

for path in seed.rglob("*"):
    assert not path.is_symlink(), path
    assert path.is_file() or path.is_dir(), path

def verify(path):
    checksum = Path(str(path) + ".sha256")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()

    assert checksum.read_text().split() == [
        digest, path.name
    ], path

    return {path, checksum}

index = seed / "addons.xml.gz"
files = verify(index)

root = ET.fromstring(gzip.decompress(index.read_bytes()))
assert root.tag == "addons"

seen = set()

for addon in root:
    assert addon.tag == "addon"

    aid = addon.attrib["id"]
    version = addon.attrib["version"]

    assert aid in EXPECTED
    assert aid not in seen
    assert re.fullmatch(r"[A-Za-z0-9.+~_-]+", version)

    archive = seed / aid / f"{aid}-{version}.zip"
    files.update(verify(archive))

    seen.add(aid)
    print("STARTER INTEGRITY PASS:", aid, version)

assert seen == EXPECTED

actual = {
    p for p in seed.rglob("*") if p.is_file()
}

assert actual == files, "Unexpected starter seed content"

manifest = system / "usr/share/kodi/system/addon-manifest.xml"
tree = ET.parse(manifest)

service = "service.ion-legacy-starters"

service_file = (
    system / "usr/share/kodi/addons" / service / "addon.xml"
)

assert ET.parse(service_file).getroot().get("id") == service

assert tree.getroot().tag == "addons"

destination = system / "usr/share/ion-legacy/starter-seed"
assert not destination.exists()

destination.parent.mkdir(parents=True, exist_ok=True)

shutil.copytree(seed, destination)

if not any(
    node.text == service
    for node in tree.getroot().findall("addon")
):
    ET.SubElement(tree.getroot(), "addon").text = service

tree.write(
    manifest,
    encoding="utf-8",
    xml_declaration=True
)

print("Kodi registration manifest: PASS")
print("Starter seed staged:", destination)
print("Seven required packages: PASS")
