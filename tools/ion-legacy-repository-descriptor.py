#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generate the ION repository descriptor for a fixed feed generation."""

import argparse
from pathlib import Path
import re
import runpy
import xml.etree.ElementTree as ET

GENERIC = runpy.run_path(str(Path(__file__).with_name(
    "ion-legacy-online-plan.py")))["GENERIC"]

REPOSITORY_ID = "repository.ionlegacy.online"


def descriptor(base, version):
    base = base.rstrip("/")

    if not re.fullmatch(
        r"https://[A-Za-z0-9.-]+"
        r"(?::[0-9]+)?"
        r"(?:/[A-Za-z0-9._~-]+)+",
        base
    ):
        raise ValueError("Expected a static HTTPS feed URL")

    if any(part in {".", ".."} for part in base.split("/")):
        raise ValueError("Invalid repository path")

    if not re.search(
        r"/generations/[A-Za-z0-9_-]+$", base
    ):
        raise ValueError("Expected a dedicated feed generation")

    if not re.fullmatch(
        r"[0-9]+(?:\.[0-9]+){1,3}", version
    ):
        raise ValueError("Invalid repository version")

    root = ET.Element("addon", {
        "id": REPOSITORY_ID,
        "version": version,
        "name": "ION Legacy Online Add-ons",
        "provider-name": "ION Legacy",
    })

    repo = ET.SubElement(
        root, "extension",
        point="xbmc.addon.repository"
    )

    for origin, datadir in (
        ("generic", GENERIC),
        ("ion", base + "/ion"),
    ):
        directory = ET.SubElement(repo, "dir")
        index = base + "/" + origin + "/addons.xml.gz"

        ET.SubElement(directory, "info").text = index

        ET.SubElement(
            directory, "checksum", verify="sha256"
        ).text = index + ".sha256"

        ET.SubElement(
            directory, "datadir", zip="true"
        ).text = datadir

        ET.SubElement(
            directory, "hashes"
        ).text = "sha256"

    metadata = ET.SubElement(
        root, "extension",
        point="xbmc.addon.metadata"
    )

    ET.SubElement(metadata, "summary").text = (
        "ION Legacy compatible add-ons"
    )

    ET.SubElement(metadata, "description").text = (
        "Independent repository for ION Legacy. "
        "Not an official LibreELEC repository."
    )

    ET.SubElement(metadata, "platform").text = (
        "linux-x86_64"
    )

    ET.indent(root)

    return ET.tostring(
        root, encoding="utf-8",
        xml_declaration=True
    ) + b"\n"


def self_test():
    base = "https://example.invalid/generations/test-001"

    data = descriptor(base, "1.0.0")
    root = ET.fromstring(data)

    assert root.get("id") == REPOSITORY_ID
    assert root.get("provider-name") == "ION Legacy"

    dirs = root.findall("./extension/dir")

    assert len(dirs) == 2

    assert dirs[0].findtext("datadir") == GENERIC
    assert dirs[1].findtext("datadir") == base + "/ion"

    for directory, origin in zip(
            dirs, ("generic", "ion"), strict=True):

        index = base + "/" + origin + "/addons.xml.gz"

        assert directory.findtext("info") == index

        assert directory.findtext("checksum") == (
            index + ".sha256"
        )

        assert directory.find("checksum").get(
            "verify"
        ) == "sha256"

        assert directory.findtext("hashes") == "sha256"

    assert descriptor(base, "1.0.0") == data

    for url in (
        "http://example.invalid/generations/test",
        "https://example.invalid/latest",
        "https://example.invalid/../generations/test",
        "https://user@example.invalid/generations/test",
    ):
        try:
            descriptor(url, "1.0.0")
        except ValueError:
            pass
        else:
            raise AssertionError(url)

    print("PASS: independent repository identity")
    print("PASS: official Generic download directory")
    print("PASS: separate ION download directory")
    print("PASS: SHA256 configuration")
    print("PASS: deterministic descriptor")
    print("PASS: invalid repository URLs rejected")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--base")
    parser.add_argument("--version")
    parser.add_argument("--output", type=Path)

    args = parser.parse_args()

    if args.self_test:
        self_test()
    else:
        if not all((args.base, args.version, args.output)):
            parser.error("--base, --version and --output required")

        data = descriptor(args.base, args.version)

        with args.output.open("xb") as stream:
            stream.write(data)
