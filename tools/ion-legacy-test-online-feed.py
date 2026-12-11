#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only

import gzip
import json
import runpy
import tempfile
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

m = runpy.run_path(str(Path(__file__).with_name(
    "ion-legacy-online-feed.py")))

with tempfile.TemporaryDirectory() as d:
    root = Path(d)

    def package(aid, origin):
        path = root / f"{aid}-1.0.0.zip"

        with zipfile.ZipFile(path, "x") as z:
            z.writestr(
                f"{aid}/addon.xml",
                f'<addon id="{aid}" version="1.0.0"/>')

        return {
            "id": aid,
            "version": "1.0.0",
            "origin": origin,
            "archive": str(path),
            "sha256": m["digest"](path),
        }

    generic = package("audioencoder.flac", "generic")
    ion = package("pvr.vdr.vnsi", "ion")

    selection = root / "selection.json"

    def stage(rows, name):
        selection.write_text(json.dumps(rows))
        m["stage"](selection, root / name)

    stage([generic, ion], "valid")

    for row in [generic, ion]:
        base = root / "valid" / row["origin"]
        name = f"{row['id']}-{row['version']}.zip"
        index = base / "addons.xml.gz"

        assert (
            index.with_suffix(".gz.sha256")
            .read_text().split()[0]
            == m["digest"](index)
        )

        assert (
            ET.fromstring(
                gzip.decompress(index.read_bytes())
            )[0].get("id") == row["id"]
        )

        p = base / row["id"] / name

        assert (
            p.with_suffix(".zip.sha256")
            .read_text().split()[0] == row["sha256"]
        )

        assert p.exists() == (row["origin"] == "ion")

        if p.exists():
            assert m["digest"](p) == row["sha256"]

    assert (root / "valid" / "TEST-FEED-ONLY").is_file()

    stage([ion, generic], "repeat")

    for origin in ("generic", "ion"):
        assert (
            (root / "valid" / origin / "addons.xml.gz")
            .read_bytes()
            ==
            (root / "repeat" / origin / "addons.xml.gz")
            .read_bytes()
        )

    invalid = (
        [generic, generic],
        [dict(generic, sha256="0" * 64)],
        [dict(ion, origin="generic")],
        [dict(generic, version="2.0.0")],
    )

    for n, rows in enumerate(invalid):
        name = f"bad-{n}"

        try:
            stage(rows, name)
        except ValueError:
            pass
        else:
            raise AssertionError(name)

        assert not (root / name).exists()

    stage([], "empty")

    assert not list((root / "empty").rglob("*.zip"))

    print("PASS: layout, original ZIP omission, hashes")
    print("PASS: deterministic indices, rejection, empty feed")
