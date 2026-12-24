#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
root=${1:-packages/addons/flatpak}
old=${2:-}
recipe() (
  set -euo pipefail
  DEVICE=$2 ADDON_VERSION=13.0.0
  unset PKG_FLATPAK_START_ARGS PKG_REV PKG_ADDON_REQUIRES
  source "$1"
  printf '%s\t%s\t%s\t%s\n' "$PKG_REV" "$PKG_ADDON_REQUIRES" "$PKG_FLATPAK_APPID" "${PKG_FLATPAK_START_ARGS-}"
)
for name in chrome firefox vacuumtube retroarch; do
  case $name in
    chrome) rev=5; app=com.google.Chrome ;;
    firefox) rev=3; app=org.mozilla.firefox ;;
    vacuumtube) rev=5; app=rocks.shy.VacuumTube ;;
    retroarch) rev=3; app=org.libretro.RetroArch ;;
  esac
  p="$root/flatpak.$name/package.mk"
  bash -n "$p"
  expected=$(printf '%s\t%s\t%s\t' "$rev" tools.flatpak:13.0.0.11 "$app")
  actual=$(recipe "$p" ION-legacy)
  [[ $actual == "$expected" ]] || { printf 'FAIL: %s: %s\n' "$name" "$actual"; exit 1; }
  if [[ -n $old ]]; then
    for dev in x11 GBM RPi5; do
      [[ $(recipe "$p" "$dev") == "$(recipe "$old/flatpak.$name/package.mk" "$dev")" ]]
    done
  fi
  echo "PASS: $name revision $rev, Flatpak dependency 11, no sandbox bypass"
done
# The seven integration packages are four application launchers and three
# support packages. Verify the actual seeder tuple, not just the four recipes.
python3 - <<'PYTEST'
import ast
from pathlib import Path
p=Path('projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/starter-seed')
expected=('tools.gnupg','tools.externalhelper','tools.flatpak','flatpak.chrome',
          'flatpak.firefox','flatpak.vacuumtube','flatpak.retroarch')
node=ast.parse(p.read_text())
values=[ast.literal_eval(a.value) for a in node.body if isinstance(a,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=='ADDONS' for t in a.targets)]
assert values==[expected], values
for name in expected:
    print('STARTER_INVENTORY',name)
print('SEVEN_STARTER_INVENTORY=PASS')
PYTEST
# Evaluate the real supporting recipes in a minimal, isolated build context.
# No build helpers, source download or actual add-on installation are invoked.
helper_recipe() (
  set -euo pipefail
  DEVICE=ION-legacy ADDON_VERSION=13.0.0 SYSROOT_PREFIX=/test-sysroot
  unset PKG_REV PKG_ADDON_REQUIRES
  get_install_dir() { printf '/test-install/%s' "$1"; }
  source "$1"
  [[ $PKG_IS_ADDON == yes ]]
  printf '%s|%s|%s\n' "$PKG_NAME" "$PKG_REV" "${PKG_ADDON_REQUIRES-}"
)
for name in gnupg externalhelper flatpak; do
  p="packages/addons/tools/$name/package.mk"
  bash -n "$p"
  actual=$(helper_recipe "$p")
  case $name in
    gnupg) expected='gnupg|1|' ;;
    externalhelper) expected='externalhelper|20|' ;;
    flatpak) expected='flatpak|11|tools.gnupg:0.0.0 tools.externalhelper:13.0.0.20' ;;
  esac
  [[ $actual == "$expected" ]] || { printf 'FAIL: %s: %s\n' "$name" "$actual"; exit 1; }
  echo "PASS: tools.$name: $actual"
done
echo 'SEVEN_STARTER_RECIPE_TESTS=PASS'
echo 'STARTER_DEPENDENCY_TESTS=PASS'
