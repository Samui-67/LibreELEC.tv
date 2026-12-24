#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

cd "$(dirname "$0")/.."
export PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64

if [[ $# != 2 || ( "$1" != --plan && "$1" != --build ) ]]; then
    echo "Usage: $0 --plan | --build <explicit-addon-id-list>" >&2
    exit 1
fi

MODE=$1
SELECTION=$2
# Resolve caller-relative paths before cd by requiring an absolute path.
[[ "$SELECTION" = /* && -s "$SELECTION" ]]
PLAN=$(python3 - "$SELECTION" <<'PY'
import runpy
import sys
from pathlib import Path

catalogue = runpy.run_path("tools/ion-legacy-addon-index.py")["offline_packages"]()
starters = runpy.run_path("tools/ion-legacy-online-plan.py")["STARTERS"]
ids = [line.strip() for line in Path(sys.argv[1]).read_text().splitlines()
       if line.strip() and not line.lstrip().startswith("#")]
if not ids or len(ids) != len(set(ids)):
    raise SystemExit("Empty or duplicate add-on selection")
for aid in ids:
    if aid not in catalogue or catalogue[aid] == "@controller" or aid in starters:
        raise SystemExit(f"Not an optional build recipe: {aid}")
    print(catalogue[aid], aid)
PY
)
mapfile -t recipes < <(printf '%s\n' "$PLAN" | awk '{print $1}' | LC_ALL=C sort -u)
[[ ${#recipes[@]} -gt 0 ]]
printf '%s\n' "$PLAN"
printf 'Selected recipes: %s\n' "${#recipes[@]}"
[[ "$MODE" = --build ]] || exit 0

test -z "$(git status --porcelain)"
mkdir -p target/ion-online
RUN=$(mktemp -d "$PWD/target/ion-online/packages.XXXXXXXX")
git rev-parse HEAD > "$RUN/source-commit.txt"
printf '%s\n' "$PLAN" > "$RUN/selection.txt"

TARGET_DIR="$RUN/packages" ADDON_OVERWRITE=yes ./scripts/create_addon "${recipes[@]}"

test "$(git rev-parse HEAD)" = "$(cat "$RUN/source-commit.txt")"
test -z "$(git status --porcelain)"

python3 - "$RUN" <<'PY'
import hashlib
import runpy
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

run = Path(sys.argv[1])
verify = runpy.run_path("tools/ion-legacy-addon-index.py")["verify_zip_members"]
expected = {line.split()[1] for line in (run / "selection.txt").read_text().splitlines()}
found = set()
checksums = []
for archive in sorted((run / "packages").rglob("*.zip")):
    if archive.is_symlink():
        raise ValueError(f"Unexpected symlink: {archive}")
    with zipfile.ZipFile(archive) as z:
        manifests = [name for name in z.namelist() if name.count("/") == 1 and name.endswith("/addon.xml")]
        if len(manifests) != 1:
            raise ValueError(f"Invalid manifest: {archive}")
        manifest = ET.fromstring(z.read(manifests[0]))
        aid, version = manifest.attrib["id"], manifest.attrib["version"]
        if (manifest.tag != "addon" or aid not in expected or aid in found or
                manifests[0] != f"{aid}/addon.xml" or archive.name != f"{aid}-{version}.zip"):
            raise ValueError(f"Unexpected package identity: {archive}")
        verify(z, aid)
        if z.testzip() is not None:
            raise ValueError(f"Corrupt ZIP: {archive}")
        found.add(aid)
    with archive.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    checksums.append(f"{digest}  {archive.relative_to(run).as_posix()}\n")
if found != expected:
    raise ValueError("Missing packages: " + ", ".join(sorted(expected - found)))
(run / "SHA256SUMS").write_text("".join(checksums))
print(f"Selected package integrity: {len(found)}/{len(expected)}")
PY

(cd "$RUN" && sha256sum --strict -c SHA256SUMS)
touch "$RUN/packages-complete"
echo "Selected package build: $RUN"
echo "ABI, ISA, dependency and runtime validation still required; not a publishable feed."
