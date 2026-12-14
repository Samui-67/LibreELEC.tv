#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
base=${1:-projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy}
case "$base" in /*) ;; *) base="$PWD/$base" ;; esac
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT HUP INT TERM
sys="$root/sys"
reset() { rm -rf "$sys"; mkdir -p "$sys/bus/pci/devices" "$sys/module/nvidia"; }
add() {
    p="$sys/bus/pci/devices/$1"; mkdir -p "$p"
    printf '%s\n' "$2" > "$p/vendor"; printf '%s\n' "$3" > "$p/device"
    printf '%s\n' "$4" > "$p/class"; printf '%s\n' "$5" > "$p/boot_vga"
    [ "$6" = unbound ] || ln -s "/drivers/$6" "$p/driver"
}
select_stack() { "$base/gpu-stack-select" "$sys" "$base/hardware-inventory"; }
expect() { actual=$(select_stack); expected=$(printf '%s\t%s\t%s\t%s' "$2" "$3" "$4" "$5"); [ "$actual" = "$expected" ] || { printf 'FAIL %s: %s\n' "$1" "$actual"; exit 1; }; echo "PASS: $1"; }
reject() { if select_stack; then echo "FAIL: $1"; exit 1; fi; echo "PASS: $1"; }
a=0000:01:00.0; b=0000:02:00.0
reset; reject no-gpu
reset; add "$a" 0x10de 0x087d 0x030000 1 unbound; expect legacy-unbound nvidia-legacy "$a" nvidia-340 1
reset; add "$a" 0x10de 0x087d 0x030000 1 nvidia; echo 340.108 > "$sys/module/nvidia/version"; expect legacy-bound nvidia-legacy "$a" nvidia-340 1
reset; add "$a" 0x10de 0x2684 0x030000 1 nvidia; echo 580.01 > "$sys/module/nvidia/version"; reject modern-not-integrated
reset; add "$a" 0x10de 0x2684 0x030000 1 unbound; reject unknown-nvidia
reset; add "$a" 0x8086 0x0116 0x030000 1 i915; expect intel i915 "$a" intel-mesa 1
reset; add "$a" 0x8086 0x56a0 0x030200 1 xe; expect xe modesetting "$a" intel-mesa 1
reset; add "$a" 0x1002 0x1900 0x030000 1 amdgpu; expect amd amdgpu "$a" amd-mesa 1
reset; add "$a" 0x1002 0x9598 0x030000 0 radeon; expect radeon radeon "$a" amd-mesa 1
reset; add "$a" 0x15ad 0x0405 0x030000 1 vmwgfx; expect vmware vmware "$a" virtual-mesa 1
reset; add "$a" 0x1af4 0x1050 0x030000 1 virtio-pci; expect virtio modesetting "$a" virtual-mesa 1
reset; add "$a" 0x1002 0x1900 0x030000 1 amdgpu; add "$b" 0x10de 0x087d 0x030000 0 unbound; expect amd-primary amdgpu "$a" amd-mesa 2
reset; add "$a" 0x1002 0x1900 0x030000 0 amdgpu; add "$b" 0x8086 0x0116 0x030000 0 i915; reject ambiguous
reset; add "$a" 0x1002 0x1900 0x030000 1 amdgpu; add "$b" 0x8086 0x0116 0x030000 1 i915; reject conflicting-primary
reset; add "$a" 0x10de 0x087d 0x030000 1 nouveau; reject nouveau-not-integrated
reset; add "$a" 0x1002 0x1900 0x030000 1 unbound; reject wait-for-kernel
printf 'GPU_STACK_TESTS=PASS\n'
