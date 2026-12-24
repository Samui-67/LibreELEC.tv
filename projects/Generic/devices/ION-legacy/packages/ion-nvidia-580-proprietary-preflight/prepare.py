#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Adapted from Hades' same-version nvidia-legacy source checks. Only the two
# DRM files changed by our existing kernel-7.4 patch are transferred.
import hashlib
import os
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile

DRM = ("nvidia-drm/nvidia-drm-crtc.c", "nvidia-drm/nvidia-drm-drv.c")
HEADERS = ("common/inc/nvkms-kapi.h", "common/inc/nvkms-api-types.h")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def replace(source, destination):
    # Replace the directory entry, not a potential symlink target.
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        shutil.copyfile(source, tmp_path)
        shutil.copymode(source, tmp_path)
        os.replace(tmp_path, destination)
    finally:
        tmp_path.unlink(missing_ok=True)


def main(closed, opened, archive, top):
    opened = opened.resolve()
    rm = closed / "nvidia/nv-kernel.o_binary"
    modeset = closed / "nvidia-modeset/nv-modeset-kernel.o_binary"
    linked = opened / "kernel-open/nvidia-modeset/nv-modeset-kernel.o_binary"
    nv_core = linked.resolve()
    require(rm.is_file() and rm.stat().st_size, "Missing proprietary RM core")
    require(modeset.is_file() and modeset.stat().st_size, "Missing original NVKMS core")
    require(linked.is_symlink() and nv_core.is_file() and nv_core.stat().st_size
            and nv_core.is_relative_to(opened / "src/nvidia-modeset"),
            "NVKMS source build output missing or outside expected tree")
    rm_sha = digest(rm)
    # Complete comparisons before modifying any file. The archive is pinned
    # and hash-checked by package.mk. Never copy nvidia-drm-linux.c (license).
    with tarfile.open(archive, "r:gz") as source:
        for name in DRM + HEADERS:
            original = source.extractfile(f"{top}/kernel-open/{name}").read()
            local = closed / name
            patched = opened / "kernel-open" / name
            require(local.is_file() and local.read_bytes() == original,
                    f"Proprietary source differs from pristine same-release source: {name}")
            require(patched.is_file(), f"Missing open source: {name}")
            if name in HEADERS:
                require(patched.read_bytes() == original, f"Unexpected modified KAPI header: {name}")
            else:
                require(patched.read_bytes() != original, f"Expected DRM port is missing: {name}")
    for name in DRM:
        replace(opened / "kernel-open" / name, closed / name)
    replace(nv_core, modeset)
    require(digest(rm) == rm_sha, "Proprietary RM core unexpectedly changed")
    print("SAME_RELEASE_DRM_SOURCE_CHECK=PASS")
    print("PROPRIETARY_RM_SHA256=" + rm_sha)
    print("SOURCE_BUILT_NVKMS_SHA256=" + digest(modeset))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
