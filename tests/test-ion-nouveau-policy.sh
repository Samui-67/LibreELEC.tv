#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
helper=${1:-projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nouveau-load}
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT HUP INT TERM
s=$tmp/sys
reset() { rm -rf "$s"; mkdir -p "$s/bus/pci/devices" "$s/module"; }
add() {
    p=$s/bus/pci/devices/$1; mkdir -p "$p"
    printf '%s\n' "$2" > "$p/vendor"; printf '%s\n' "$3" > "$p/device"; printf '%s\n' "$4" > "$p/class"
    [ "$5" = unbound ] || ln -s "/drivers/$5" "$p/driver"
}
expect() { [ "$("$helper" --policy "$s")" = "$2" ] || { echo "FAIL: $1"; exit 1; }; echo "PASS: $1"; }
a=0000:01:00.0; b=0000:02:00.0
reset; expect no-gpu skip
reset; add "$a" 0x1002 0x1900 0x030000 amdgpu; expect amd skip
reset; add "$a" 0x8086 0x0116 0x030000 i915; expect intel skip
for id in 0x0874 0x0876 0x087d; do reset; add "$a" 0x10de "$id" 0x030000 unbound; expect "legacy-$id" blocked; done
reset; add "$a" 0x10de 0x2684 0x030000 unbound; expect new-nvidia allow
reset; add "$a" 0x10de 0x2684 0x030000 nouveau; expect bound-nouveau allow
reset; add "$a" 0x10de 0x2684 0x030000 nvidia; expect bound-proprietary blocked
reset; add "$a" 0x10de 0x2684 0x030000 unbound; mkdir "$s/module/nvidia"; expect loaded-proprietary blocked
reset; add "$a" 0x10de 0x2684 0x030000 unbound; add "$b" 0x10de 0x087d 0x030000 unbound; expect mixed-legacy blocked
reset; add "$a" 0x10de 0x2684 0x030000 vfio-pci; expect vfio skip
reset; add "$a" 0x10de 0x10f0 0x040300 unbound; expect hdmi-audio-only skip
reset; add "$a" 0x10de 0x2684 0x030200 unbound; add "$b" 0x1002 0x1900 0x030000 amdgpu; expect hybrid allow
printf 'NOUVEAU_POLICY_TESTS=PASS\n'
