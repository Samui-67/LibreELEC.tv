#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Inventory online candidates; this is not a binary compatibility certificate."""
import argparse
import collections
import gzip
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import xml.etree.ElementTree as ET

STARTERS = {"tools.gnupg", "tools.externalhelper", "tools.flatpak", "flatpak.chrome",
            "flatpak.firefox", "flatpak.vacuumtube", "flatpak.retroarch"}
GENERIC = "https://addons.libreelec.tv/12.80.8/Generic/x86_64"
KODI = "https://mirrors.kodi.tv/addons/piers"


def verified_index(index, checksum):
    data = index.read_bytes()
    tokens = checksum.read_text(encoding="ascii").split()
    digest = hashlib.sha256(data).hexdigest()
    if not tokens or not re.fullmatch(r"[a-fA-F0-9]{64}", tokens[0]) or tokens[0].lower() != digest:
        raise ValueError(f"Index checksum mismatch: {index}")
    root = ET.fromstring(gzip.decompress(data))
    if root.tag != "addons":
        raise ValueError(f"Unexpected index root: {index}")
    entries = collections.defaultdict(list)
    for node in root:
        if node.tag != "addon":
            continue
        aid, version = node.attrib["id"], node.attrib["version"]
        if not re.fullmatch(r"[A-Za-z0-9._-]+(?:@[A-Za-z0-9._-]+)?", aid):
            raise ValueError(f"Invalid add-on ID: {aid}")
        if not re.fullmatch(r"[A-Za-z0-9.+~:_-]+", version):
            raise ValueError(f"Invalid add-on version: {aid}")
        entry = {"version": version,
                 "platform": node.findtext("./extension[@point='xbmc.addon.metadata']/platform", "").split()}
        if entry not in entries[aid]:
            entries[aid].append(entry)
    if not entries:
        raise ValueError(f"Empty index: {index}")
    return entries, digest


def classify(catalogue, graph, generic, kodi):
    result = []
    for aid, recipe in sorted(catalogue.items()):
        deps = graph.get(aid)
        le = generic.get(aid, [])
        kd = kodi.get(aid, [])
        if aid in STARTERS:
            state = "starter-seed"
        elif recipe == "@controller":
            state = "kodi-data-candidate" if any(x["platform"] == ["all"] for x in kd) else "controller-review"
        elif aid == "script.module.inputstreamhelper" and any(
                x["platform"] == ["all"] for x in kd):
            state = "kodi-platform-independent-candidate"
        elif deps is None or deps.get("recipe") != recipe or deps.get("unresolved"):
            state = "dependency-review"
        elif not le and not any(
                not x["platform"] or
                set(x["platform"]) & {"all", "linux", "linux-x86_64"}
                for x in kd):
            state = "local-build-candidate"
        elif deps.get("changed_dependencies"):
            state = "compare-or-rebuild"
        elif le:
            state = "generic-candidate"
        elif kd:
            state = "kodi-candidate-review"
        else:
            state = "missing-upstream-review"
        result.append({"id": aid, "recipe": recipe, "state": state,
                       "changed_dependencies": None if deps is None else deps.get("changed_dependencies"),
                       "unresolved": None if deps is None else deps.get("unresolved"),
                       "generic_versions": le, "kodi_versions": kd,
                       "compatibility_proven": False})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot", type=Path)
    p.add_argument("dependencies", type=Path)
    args = p.parse_args()
    base = args.snapshot
    catalogue = runpy.run_path(str(Path(__file__).with_name("ion-legacy-addon-index.py")))["offline_packages"]()
    generic, gh = verified_index(base / "generic.xml.gz", base / "generic.sha256")
    kodi, kh = verified_index(base / "kodi.xml.gz", base / "kodi.sha256")
    graph = json.loads(args.dependencies.read_text())
    result = classify(catalogue, graph, generic, kodi)
    summary = collections.Counter(row["state"] for row in result)
    plan = {"schema": 1, "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "dependency_graph_advisory": True,
            "dependency_graph_sha256": hashlib.sha256(args.dependencies.read_bytes()).hexdigest(),
            "indices": {"generic": {"url": GENERIC, "sha256": gh}, "kodi": {"url": KODI, "sha256": kh}},
            "summary": dict(summary), "addons": result}
    with (base / "plan.json").open("x") as out:
        json.dump(plan, out, indent=2, sort_keys=True)
        out.write("\n")
    for state in sorted(summary):
        with (base / (state + ".txt")).open("x") as out:
            for row in result:
                if row["state"] == state:
                    print(row["id"], file=out)
        print(f"{state}: {summary[state]}")
    print(f"Total catalogue: {len(result)}; binary compatibility certificates: 0")
    print(f"Planning snapshot: {base}")


if __name__ == "__main__":
    main()
