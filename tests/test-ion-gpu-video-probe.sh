#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
script=${1:-tools/ion-legacy-diagnose.sh}
sh -n "$script"
sh "$script" --help | grep -q -- '--gpu-only'
if sh "$script" --gpu-only --invalid >/dev/null 2>&1; then
  echo 'Unexpected acceptance of invalid arguments' >&2
  exit 1
fi
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT HUP INT TERM
sed -n '/^probe_render_nodes() {$/,/^}$/p' "$script" > "$root/probe.sh"
. "$root/probe.sh"
mkdir -p "$root/sys" "$root/dev" "$root/pci/0000:00:02.0" "$root/pci/0000:03:00.0"
mkdir -p "$root/sys/renderD128" "$root/sys/renderD129" "$root/sys/renderD130" "$root/sys/renderDinvalid"
ln -s "$root/pci/0000:00:02.0" "$root/sys/renderD128/device"
ln -s "$root/pci/0000:03:00.0" "$root/sys/renderD129/device"
ln -s /drivers/i915 "$root/pci/0000:00:02.0/driver"
ln -s /drivers/amdgpu "$root/pci/0000:03:00.0/driver"
ln -s /dev/null "$root/dev/renderD128"
ln -s /dev/null "$root/dev/renderD129"
touch "$root/dev/renderD130"
ln -s /dev/null "$root/dev/renderDinvalid"
export LIBVA_DRIVER_NAME=forced LIBVA_DRIVERS_PATH=/forced LIBVA_DRI3_DISABLE=1
probe() {
  test "$#" -eq 5
  test "$1 $2 $3 $4" = 'vainfo --display drm --device'
  test -z "${LIBVA_DRIVER_NAME+x}${LIBVA_DRIVERS_PATH+x}${LIBVA_DRI3_DISABLE+x}"
  printf '%s\n' "$5" >> "$root/calls"
}
# The fake character nodes are never opened; probe is replaced above.
probe_render_nodes "$root/sys" "$root/dev" > "$root/result"
test "$(wc -l < "$root/calls")" -eq 2
grep -Fx "$root/dev/renderD128" "$root/calls"
grep -Fx "$root/dev/renderD129" "$root/calls"
grep -q 'device=0000:00:02.0 driver=i915' "$root/result"
grep -q 'device=0000:03:00.0 driver=amdgpu' "$root/result"
test "$LIBVA_DRIVER_NAME:$LIBVA_DRIVERS_PATH:$LIBVA_DRI3_DISABLE" = forced:/forced:1
mkdir "$root/empty"
probe_render_nodes "$root/empty" "$root/dev" | grep -q 'No DRM render nodes'
echo 'GPU probe tests: PASS'
