#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Based on ion-nvidia-580-open/audit.py; closed modules retain vendor licenses.
import collections
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

GPL_COMPATIBLE = {"GPL", "GPL v2", "GPL and additional rights", "Dual BSD/GPL",
                  "Dual MIT/GPL", "Dual MPL/GPL"}
NAMES = {"nvidia", "nvidia-modeset", "nvidia-drm", "nvidia-uvm"}


def audit(root, sym, nm, readelf):
    mods = sorted(root.glob("*.ko"))
    if {p.stem for p in mods} != NAMES:
        raise SystemExit("Unexpected or missing proprietary module set")
    exports = collections.defaultdict(set)
    for path in (sym, root / "Module.symvers"):
        for line in path.read_text().splitlines():
            fields = line.split()
            if len(fields) >= 4:
                exports[fields[1]].add(fields[3])
    failed = False
    for p in mods:
        raw = subprocess.check_output([readelf, "-p", ".modinfo", str(p)], text=True,
                                      env={**os.environ, "LC_ALL": "C"})
        fields = collections.defaultdict(list)
        for line in raw.splitlines():
            match = re.match(r"^\s*\[\s*[0-9a-fA-F]+\]\s+([^=]+)=(.*)$", line)
            if match:
                fields[match[1]].append(match[2])
        for field in ("name", "license", "vermagic", "version", "depends"):
            if len(fields[field]) != 1:
                raise SystemExit(f"{p.name}: invalid .modinfo {field}: {fields[field]!r}")
        info = {k: v[0] for k, v in fields.items()}
        print("MODULE", p.name, {k: info[k] for k in ("name", "license", "vermagic", "version", "depends")})
        print("SHA256", hashlib.sha256(p.read_bytes()).hexdigest(), p.name)
        imported = set()
        for line in subprocess.check_output([nm, "-u", str(p)], text=True).splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[-2] in ("U", "w", "v"):
                imported.add(parts[-1])
        missing = imported - exports.keys()
        gpl = {s for s in imported if any("GPL" in flag for flag in exports.get(s, ()))}
        incompatible_gpl = gpl if info["license"] not in GPL_COMPATIBLE else set()
        print("UNRESOLVED", sorted(missing), "INCOMPATIBLE_GPL_IMPORTS", sorted(incompatible_gpl))
        if (missing or incompatible_gpl or
                not info["vermagic"].startswith("7.4.0-rc6 ") or
                info["version"] != "580.196.11" or
                info["name"] != p.stem.replace("-", "_") or
                (p.stem == "nvidia" and info["license"] != "NVIDIA")):
            failed = True
    if failed:
        raise SystemExit("Proprietary module import/metadata audit failed")
    print("PROPRIETARY_MODULE_IMPORT_AUDIT=PASS")


if __name__ == "__main__":
    audit(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4])
