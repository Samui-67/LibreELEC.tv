#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Test audit provenance with a synthetic SquashFS fixture."""

import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import zipfile

TOOLS = Path(__file__).resolve().parent

m = runpy.run_path(str(
    TOOLS / "ion-legacy-package-audit.py"
))

with tempfile.TemporaryDirectory(
        prefix="ion-audit-test-") as tmp:

    root = Path(tmp)
    fixture = root / "fixture"

    (fixture / "etc").mkdir(parents=True)
    (fixture / "usr/lib/xorg").mkdir(parents=True)

    (fixture / "etc/os-release").write_text(
        'DISTRO_DEVICE="ION-legacy"\n'
        'BUILD_ID="synthetic-test"\n'
    )

    shutil.copyfile(
        TOOLS.parent /
        "packages/x11/xserver/xorg-server/scripts/xorg-configure",
        fixture / "usr/lib/xorg/xorg-configure"
    )

    # Placeholder only: this tests provenance, not NVIDIA.
    (fixture / "usr/lib/libGL_nvidia-legacy.so.1").write_bytes(
        b"synthetic fixture"
    )

    (fixture / "usr/lib/libGL.so.1").symlink_to(
        "/var/lib/libGL.so"
    )

    system = root / "SYSTEM"

    subprocess.run([
        "mksquashfs",
        str(fixture), str(system),
        "-noappend", "-no-progress",
        "-no-xattrs", "-all-root",
        "-processors", "1"
    ], check=True)

    aid = "test.ion.data"
    package = root / f"{aid}-1.0.0.zip"

    with zipfile.ZipFile(package, "x") as archive:
        archive.writestr(
            f"{aid}/addon.xml",
            f'<addon id="{aid}" version="1.0.0"/>'
        )
        archive.writestr(
            f"{aid}/data.txt",
            b"synthetic test data"
        )

    row = {
        "id": aid,
        "version": "1.0.0",
        "origin": "kodi",
        "archive": str(package),
        "sha256": m["digest"](package),
    }

    selection = root / "selection.json"
    selection.write_text(json.dumps([row]))

    output = root / "audit.json"

    m["audit"](system, selection, output)

    report = json.loads(output.read_text())

    assert report["system_sha256"] == m["digest"](system)

    assert report["selection_sha256"] == m["digest"](selection)

    assert report["system_release"]["BUILD_ID"] == "synthetic-test"

    assert report["diagnostic_only"] is True

    assert report["system_source_commit_verified"] is False

    assert report["compatibility_certificates"] == 0

    result = report["diagnostics"]["packages"][0]

    assert result["state"] == "no-direct-elf"

    assert result["observed_sha256"] == row["sha256"]

    print("PASS: SYSTEM and selection provenance")
    print("PASS: observed package hash")
    print("PASS: no false compatibility certificate")

    try:
        m["audit"](system, selection, output)
    except ValueError:
        print("PASS: existing report protected")
    else:
        raise AssertionError("existing report overwritten")

    selection.write_text(json.dumps([
        dict(row, sha256="0" * 64)
    ]))

    bad = root / "mismatch.json"

    m["audit"](system, selection, bad)

    result = json.loads(bad.read_text())[
        "diagnostics"
    ]["packages"][0]

    assert result["state"] == "review-required"
    assert result["observed_sha256"] == row["sha256"]

    print("PASS: mismatched package hash reported")

print("PASS: static package audit provenance")
