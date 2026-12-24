#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

cd "$(dirname "$0")/.."

export PROJECT=Generic
export DEVICE=ION-legacy
export ARCH=x86_64

recipes=(
    gnupg
    externalhelper
    flatpak
    flatpak.chrome
    flatpak.firefox
    flatpak.vacuumtube
    flatpak.retroarch
)

case "${1:-}" in
    --plan)
        printf '%s\n' "${recipes[@]}"
        echo "Starter packages: ${#recipes[@]}"
        exit 0
        ;;
    --build)
        test "$#" -le 2
        RESULT_FILE="${2:-}"
        ;;
    *)
        echo "Usage: $0 --plan | --build [result-file]" >&2
        exit 1
        ;;
esac

test -z "$(git status --porcelain)"

mkdir -p target/ion-starters

RUN=$(mktemp -d "$PWD/target/ion-starters/build.XXXXXXXX")

git rev-parse HEAD > "$RUN/source-commit.txt"

TARGET_DIR="$RUN/packages" ADDON_OVERWRITE=yes \
    ./scripts/create_addon "${recipes[@]}"

test "$(git rev-parse HEAD)" = "$(cat "$RUN/source-commit.txt")"
test -z "$(git status --porcelain)"

python3 - "$RUN" <<'PY'
import gzip
import hashlib
import runpy
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

run = Path(sys.argv[1])

expected = {
    "tools.gnupg",
    "tools.externalhelper",
    "tools.flatpak",
    "flatpak.chrome",
    "flatpak.firefox",
    "flatpak.vacuumtube",
    "flatpak.retroarch",
}

verify = runpy.run_path(
    "tools/ion-legacy-addon-index.py"
)["verify_zip_members"]

found = {}
seed = run / "seed"
seed.mkdir()

def checksum(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    Path(str(path) + ".sha256").write_text(
        f"{digest}  {path.name}\n",
        encoding="ascii"
    )

for archive in sorted((run / "packages").rglob("*.zip")):
    with zipfile.ZipFile(archive) as z:
        manifests = [
            name for name in z.namelist()
            if name.count("/") == 1
            and name.endswith("/addon.xml")
        ]

        if len(manifests) != 1:
            raise ValueError(f"Invalid manifest: {archive}")

        manifest = ET.fromstring(z.read(manifests[0]))
        aid = manifest.attrib["id"]
        version = manifest.attrib["version"]

        if aid not in expected or aid in found:
            raise ValueError(f"Unexpected or duplicate package: {aid}")

        if manifests[0] != f"{aid}/addon.xml":
            raise ValueError(f"Invalid package directory: {aid}")

        if archive.name != f"{aid}-{version}.zip":
            raise ValueError(f"Invalid archive filename: {archive}")

        verify(z, aid)

        if z.testzip() is not None:
            raise ValueError(f"Corrupt archive: {archive}")

        found[aid] = manifest

        directory = seed / aid
        directory.mkdir()

        destination = directory / archive.name
        shutil.copy2(archive, destination)
        checksum(destination)

        print("STARTER PACKAGE PASS:", aid, version)

if set(found) != expected:
    raise ValueError(
        "Missing packages: " + ", ".join(sorted(expected - set(found)))
    )

index = ET.Element("addons")

for aid in sorted(found):
    index.append(found[aid])

indexfile = seed / "addons.xml.gz"

indexfile.write_bytes(
    gzip.compress(
        ET.tostring(index, encoding="utf-8", xml_declaration=True),
        mtime=0
    )
)

checksum(indexfile)

print("Starter packages verified:", len(found))
print("Starter seed:", seed)
PY

(
    cd "$RUN/seed"

    while IFS= read -r -d '' CHECKSUM
    do
        (
            cd "$(dirname "$CHECKSUM")"
            sha256sum --strict -c "$(basename "$CHECKSUM")"
        )
    done < <(find . -type f -name '*.sha256' -print0)
)

touch "$RUN/starters-complete"

# Return the verified run directory to the image builder.
if [ -n "${RESULT_FILE}" ]; then
    printf '%s\n' "$RUN" > "$RESULT_FILE"
fi

echo "=== STARTER BUILD PASS ==="
echo "Directory: $RUN"
