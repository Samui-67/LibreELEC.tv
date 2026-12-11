#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Bind static add-on diagnostics to an exact SYSTEM image."""

import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile

TOOLS = Path(__file__).resolve().parent

DIAGNOSTICS = TOOLS / "ion-legacy-elf-diagnostics.py"

INSPECT = runpy.run_path(str(DIAGNOSTICS))[
    "inspect_selection"
]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(
            stream, "sha256"
        ).hexdigest()


def package_hash(path):
    if path.is_symlink() or not path.is_file():
        return None

    return digest(path)


def audit(system, selection, output):
    if (
        system.is_symlink()
        or not system.is_file()
        or output.exists()
        or output.is_symlink()
    ):
        raise ValueError("Invalid SYSTEM or existing output")

    system = system.absolute()
    system_hash = digest(system)
    system_size = system.stat().st_size

    selection_data = selection.read_bytes()

    rows = json.loads(selection_data)

    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected nonempty package selection")

    archives = []

    for row in rows:
        path = Path(row["archive"])

        if not path.is_absolute():
            raise ValueError(
                "Use absolute package archive paths"
            )

        archives.append(path)

    before = [package_hash(p) for p in archives]

    checker_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        cwd=TOOLS.parent,
        text=True
    ).strip()

    tools = {
        name: digest(TOOLS / name)
        for name in (
            "ion-legacy-package-audit.py",
            "ion-legacy-elf-diagnostics.py",
            "ion-legacy-addon-index.py",
        )
    }

    with tempfile.TemporaryDirectory(
            prefix="ion-package-audit-") as tmp:

        work = Path(tmp)
        runtime = work / "system"
        frozen = work / "selection.json"

        frozen.write_bytes(selection_data)

        subprocess.run([
            "unsquashfs",
            "-no-progress",
            "-processors", "2",
            "-d", str(runtime),
            str(system)
        ], check=True)

        report = INSPECT(runtime, frozen)

        release = {}

        for line in (
            runtime / "etc/os-release"
        ).read_text().splitlines():

            key, _, value = line.partition("=")

            if key in {
                "DISTRO_DEVICE",
                "VERSION",
                "VERSION_ID",
                "BUILD_ID",
                "LIBREELEC_BUILD",
            }:
                release[key] = value.strip('"')

    if digest(system) != system_hash:
        raise ValueError("SYSTEM changed during inspection")

    if before != [package_hash(p) for p in archives]:
        raise ValueError("Package changed during inspection")

    if selection.read_bytes() != selection_data:
        raise ValueError("Selection changed during inspection")

    if any(
        digest(TOOLS / name) != expected
        for name, expected in tools.items()
    ):
        raise ValueError("Audit tools changed during inspection")

    if subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        cwd=TOOLS.parent,
        text=True
    ).strip() != checker_commit:
        raise ValueError("Source commit changed during inspection")

    for result, observed in zip(
            report["packages"], before, strict=True):

        result["observed_sha256"] = observed

    receipt = {
        "schema": 1,
        "diagnostic_only": True,
        "compatibility_certificates": 0,
        "checker_source_commit": checker_commit,
        "system_source_commit_verified": False,
        "system_sha256": system_hash,
        "system_size": system_size,
        "system_release": release,
        "selection_sha256": hashlib.sha256(
            selection_data
        ).hexdigest(),
        "tool_sha256": tools,
        "diagnostics": report,
    }

    with output.open("x") as stream:
        json.dump(
            receipt, stream,
            indent=2, sort_keys=True
        )
        stream.write("\n")

    print(report["summary"])
    print("SYSTEM SHA256:", system_hash)
    print("Static diagnostics only; no release approval.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument("system", type=Path)
    parser.add_argument("selection", type=Path)
    parser.add_argument("output", type=Path)

    args = parser.parse_args()

    audit(args.system, args.selection, args.output)
