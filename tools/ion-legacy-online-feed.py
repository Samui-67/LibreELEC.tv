#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Stage a local test feed; never certify or publish packages."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import runpy
import shutil
import tempfile
import xml.etree.ElementTree as ET
import zipfile

VERIFY = runpy.run_path(str(Path(__file__).with_name(
    "ion-legacy-addon-index.py")))["verify_zip_members"]

ID = re.compile(r"[A-Za-z0-9._-]+(?:@[A-Za-z0-9._-]+)?")
VERSION = re.compile(r"[A-Za-z0-9.+~:_-]+")
SHA = re.compile(r"[0-9a-f]{64}")

ION_ONLY = {
    "tools.gnupg",
    "tools.externalhelper",
    "tools.flatpak",
    "flatpak.chrome",
    "flatpak.firefox",
    "flatpak.vacuumtube",
    "flatpak.retroarch",
    "pvr.vdr.vnsi",
    "inputstream.ffmpegdirect",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checksum(path, value):
    path.with_name(path.name + ".sha256").write_text(
        f"{value}  {path.name}\n", encoding="ascii")


def stage(selection, destination):
    rows = json.loads(selection.read_text(encoding="utf-8"))

    if (not isinstance(rows, list)
            or destination.exists()
            or destination.is_symlink()):
        raise ValueError("Invalid selection or output already exists")

    indices = {
        key: ET.Element("addons")
        for key in ("generic", "ion")
    }

    seen = set()
    records = []

    with tempfile.TemporaryDirectory(
            dir=destination.parent) as tmp:

        root = Path(tmp) / "feed"
        root.mkdir()

        for origin in indices:
            (root / origin).mkdir()

        for row in rows:
            aid, version, origin, expected = (
                row[k] for k in
                ("id", "version", "origin", "sha256")
            )

            if (
                not ID.fullmatch(aid)
                or aid in {".", ".."}
                or aid in seen
                or not VERSION.fullmatch(version)
                or origin not in indices
                or not SHA.fullmatch(expected)
                or origin == "generic" and aid in ION_ONLY
            ):
                raise ValueError(
                    f"Invalid or conflicting selection: {aid}")

            archive = Path(row["archive"])
            filename = f"{aid}-{version}.zip"

            if (
                archive.name != filename
                or archive.is_symlink()
                or not archive.is_file()
                or digest(archive) != expected
            ):
                raise ValueError(
                    f"Package identity/hash mismatch: {aid}")

            with zipfile.ZipFile(archive) as z:
                VERIFY(z, aid)

                manifest = ET.fromstring(
                    z.read(f"{aid}/addon.xml"))

                if (
                    manifest.tag != "addon"
                    or manifest.get("id") != aid
                    or manifest.get("version") != version
                    or manifest.findall(
                        "./extension[@point='xbmc.addon.metadata']/path")
                    or z.testzip() is not None
                ):
                    raise ValueError(
                        f"Invalid package manifest or CRC: {aid}")

            package = root / origin / aid / filename
            package.parent.mkdir()

            # Never duplicate original LibreELEC ZIPs.
            if origin == "ion":
                shutil.copyfile(archive, package)

                if digest(package) != expected:
                    raise ValueError(
                        f"Copied package hash mismatch: {aid}")

            if digest(archive) != expected:
                raise ValueError(
                    f"Input changed during staging: {aid}")

            checksum(package, expected)
            indices[origin].append(manifest)
            seen.add(aid)

            records.append({
                "id": aid,
                "version": version,
                "origin": origin,
                "sha256": expected,
            })

        for origin, index in indices.items():
            index[:] = sorted(
                index, key=lambda node: node.attrib["id"])

            data = gzip.compress(
                ET.tostring(
                    index,
                    encoding="utf-8",
                    xml_declaration=True),
                mtime=0)

            path = root / origin / "addons.xml.gz"
            path.write_bytes(data)
            checksum(path, digest(path))

        (root / "TEST-FEED-ONLY").write_text(
            "No compatibility or release approval.\n")

        (root / "packages.json").write_text(
            json.dumps(
                sorted(records, key=lambda row: row["id"]),
                indent=2) + "\n")

        root.rename(destination)

    print(
        f"Test feed: {len(seen)} selected packages; "
        "no release approval")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--test-feed", action="store_true", required=True)

    parser.add_argument("selection", type=Path)
    parser.add_argument("destination", type=Path)

    args = parser.parse_args()
    stage(args.selection, args.destination)
