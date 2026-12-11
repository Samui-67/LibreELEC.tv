#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

cd "$(dirname "$0")/.."

export PROJECT=Generic
export DEVICE=ION-legacy
export ARCH=x86_64

PLAN=$(python3 tools/ion-legacy-addon-index.py --list)

mapfile -t recipes < <(
    printf '%s\n' "$PLAN" |
    awk '$1 != "@controller" {print $1}' |
    sort -u
)

controllers=$(printf '%s\n' "$PLAN" |
    awk '$1 == "@controller" {n++} END {print n+0}')

case "${1:-}" in
    --plan)
        printf 'Add-on recipes: %s\n' "${#recipes[@]}"
        printf 'Controller profiles: %s\n' "$controllers"
        printf 'Total catalogue: %s\n' \
            "$((${#recipes[@]} + controllers))"
        exit 0
        ;;
    --build)
        ;;
    *)
        echo "Usage: $0 --plan | --build" >&2
        exit 1
        ;;
esac

test -z "$(git status --porcelain)"

mkdir -p target/ion-offline
RUN=$(mktemp -d "$PWD/target/ion-offline/packages.XXXXXXXX")

git rev-parse HEAD > "$RUN/source-commit.txt"

TARGET_DIR="$RUN" ADDON_OVERWRITE=yes \
    ./scripts/create_addon "${recipes[@]}"

./scripts/build ion-kodi-controller-data

CTRL_INSTALL=$(bash -c '
    . config/options ion-kodi-controller-data
    printf "%s" "$PKG_INSTALL"
')

python3 - "$CTRL_INSTALL" "$RUN" <<'PYTHON'
import sys
import runpy
from pathlib import Path

generator = runpy.run_path("tools/ion-legacy-addon-index.py")
catalogue = generator["offline_packages"]()

controllers = [
    aid for aid, recipe in catalogue.items()
    if recipe == "@controller"
]

source = Path(sys.argv[1]) / "usr/share/ion-legacy-controller-data"
destination = Path(sys.argv[2]) / "controllers"

generator["pack_controllers"](source, destination, controllers)
PYTHON

test "$(git rev-parse HEAD)" = "$(cat "$RUN/source-commit.txt")"
test -z "$(git status --porcelain)"

(
    cd "$RUN"
    find . -type f -name '*.zip' -print0 |
        sort -z |
        xargs -0 -r sha256sum > SHA256SUMS

    test -s SHA256SUMS
    sha256sum -c SHA256SUMS
)

python3 - "$RUN" <<'PYTHON'
import sys
import runpy
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

g = runpy.run_path("tools/ion-legacy-addon-index.py")
expected = set(g["offline_packages"]())
found = set()

for archive in sorted(Path(sys.argv[1]).rglob("*.zip")):
    with zipfile.ZipFile(archive) as z:
        manifests = [
            name for name in z.namelist()
            if name.count("/") == 1 and name.endswith("/addon.xml")
        ]

        if len(manifests) != 1:
            raise ValueError(f"Invalid manifest: {archive}")

        manifest = ET.fromstring(z.read(manifests[0]))
        aid = manifest.attrib["id"]
        version = manifest.attrib["version"]

        if aid not in expected or aid in found:
            raise ValueError(f"Unexpected or duplicate add-on: {aid}")

        if archive.name != f"{aid}-{version}.zip":
            raise ValueError(f"Invalid archive name: {archive}")

        g["verify_zip_members"](z, aid)

        if z.testzip() is not None:
            raise ValueError(f"Corrupt ZIP: {archive}")

        found.add(aid)

missing = expected - found

if missing:
    raise ValueError("Missing packages: " + ", ".join(sorted(missing)))

print(f"Complete package catalogue: {len(found)}/{len(expected)}")
PYTHON

touch "$RUN/packages-complete"

echo "Package build directory: $RUN"
echo "Package build completed; verification still required."
