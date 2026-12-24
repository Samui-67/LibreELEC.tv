#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Fail closed if a portable SYSTEM loses files from its accepted reference."""
import argparse
import hashlib
import pathlib
import posixpath
import re
import subprocess
import sys
from dataclasses import dataclass

NVIDIA = "usr/lib/ion-nvidia/580.196.11/proprietary-test-modules/7.4.0-rc6/"
NVIDIA_REQUIRED = tuple(NVIDIA + p for p in (
    "nvidia.ko", "nvidia-modeset.ko", "nvidia-drm.ko", "nvidia-uvm.ko",
    "SHA256SUMS", "TEST_ONLY"))
R300 = "usr/lib/ion-r300-legacy/"
R300_REQUIRED = tuple(R300 + p for p in (
    "libGLX_mesa.so.0", "libgallium-25.1.9.so", "libEGL_mesa.so.0",
    "libgbm.so.1", "gbm/dri_gbm.so", "dri/libdril_dri.so",
    "dri/r300_dri.so", "dri/swrast_dri.so", "50_mesa.json"))
ENTRY = re.compile(
    r"^([bcdlps-][rwxstST-]{9})\s+(\S+/\S+)\s+(\d+(?:,\s*\d+)?)"
    r"\s+\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}(?::\d{2})?"
    r"\s+squashfs-root(?:/(.*))?$")


@dataclass(frozen=True)
class Entry:
    mode: str
    size: int
    owner: str
    target: str = ""


def parse_listing(listing):
    manifest = {}
    root = False
    for line in listing.splitlines():
        if "squashfs-root" not in line:
            continue
        match = ENTRY.fullmatch(line)
        if not match:
            raise ValueError("Unrecognized SquashFS entry: " + line)
        mode, owner, size, path = match.groups()
        if path is None:
            if mode[0] != "d" or root:
                raise ValueError("Invalid duplicate or non-directory root")
            root = True
            continue
        target = ""
        if mode[0] == "l":
            path, separator, target = path.partition(" -> ")
            if not separator or not target:
                raise ValueError("Malformed symlink: " + line)
        if not path or path in manifest:
            raise ValueError("Invalid/duplicate path: " + path)
        manifest[path] = Entry(mode, int(size) if "," not in size else 0, owner, target)
    if not root or not manifest:
        raise ValueError("Empty or incomplete SquashFS listing")
    return manifest


def read_manifest(tool, image):
    output = subprocess.run([tool, "-lln", str(image)], check=True,
                            stdout=subprocess.PIPE, text=True, errors="strict")
    return parse_listing(output.stdout)


def nonempty_file(manifest, path):
    seen = set()
    while path not in seen:
        seen.add(path)
        entry = manifest.get(path)
        if entry is None:
            return False
        if entry.mode[0] == "-":
            return entry.size > 0
        if entry.mode[0] != "l":
            return False
        target = entry.target
        path = posixpath.normpath(target.lstrip("/") if target.startswith("/")
                                 else posixpath.join(posixpath.dirname(path), target))
        if path == ".." or path.startswith("../"):
            return False
    return False


def compare(reference, candidate):
    errors = []
    changes = []
    for path in NVIDIA_REQUIRED:
        if not nonempty_file(reference, path):
            errors.append("REFERENCE_MISSING_REQUIRED " + path)
    for path in NVIDIA_REQUIRED + R300_REQUIRED:
        if not nonempty_file(candidate, path):
            errors.append("CANDIDATE_MISSING_REQUIRED " + path)
    for path, old in sorted(reference.items()):
        new = candidate.get(path)
        if new is None:
            errors.append("REMOVED " + path)
            continue
        if old.mode != new.mode:
            errors.append(f"MODE_CHANGED {path}: {old.mode} -> {new.mode}")
        if old.owner != new.owner:
            errors.append(f"OWNER_CHANGED {path}: {old.owner} -> {new.owner}")
        if old.mode[0] == "l" and old.target != new.target:
            errors.append(f"SYMLINK_CHANGED {path}: {old.target} -> {new.target}")
        if old.mode[0] == new.mode[0] == "-":
            if old.size > 0 and new.size == 0:
                errors.append("BECAME_EMPTY " + path)
            if old.size != new.size:
                changes.append(f"SIZE_CHANGED {old.size} -> {new.size} {path}")
    for path in sorted(candidate.keys() - reference.keys()):
        changes.append("ADDED " + path)
    return errors, changes


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    print(f"{h.hexdigest()}  {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unsquashfs", default="unsquashfs")
    parser.add_argument("reference", type=pathlib.Path)
    parser.add_argument("candidate", type=pathlib.Path)
    args = parser.parse_args()
    try:
        if args.reference.suffix != ".system" or args.candidate.suffix != ".system":
            raise ValueError("Expected two .system files")
        if args.reference.resolve() == args.candidate.resolve():
            raise ValueError("Reference and candidate must differ")
        kernel = args.candidate.with_suffix(".kernel")
        for path in (args.reference, args.candidate, kernel):
            if not path.is_file() or path.stat().st_size == 0:
                raise ValueError("Missing or empty artifact: " + str(path))
            print(f"ARTIFACT {path.stat().st_size} bytes {path}")
        old = read_manifest(args.unsquashfs, args.reference)
        new = read_manifest(args.unsquashfs, args.candidate)
        errors, changes = compare(old, new)
        print(f"REFERENCE_PATHS={len(old)} CANDIDATE_PATHS={len(new)}")
        for item in changes + errors:
            print(item)
        if errors:
            raise ValueError(f"{len(errors)} blocking inventory discrepancies")
        print("NVIDIA_580_AND_R300_PAYLOAD=PASS")
        for path in (args.reference, args.candidate, kernel):
            digest(path)
        print("UNIVERSAL_SYSTEM_INVENTORY=PASS")
        print("HARDWARE_VALIDATION=PENDING")
        return 0
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError) as exc:
        print("UNIVERSAL_SYSTEM_INVENTORY=FAIL: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
