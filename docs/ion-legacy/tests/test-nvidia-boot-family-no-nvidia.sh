#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# AMD/Intel-only systems must not depend on the optional NVIDIA 580 package.
set -eu
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
helper="$repo/projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-boot-family"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
sys="$tmp/sys"
mkdir -p "$sys/bus/pci/devices/0000:00:02.0" "$sys/module"
printf '0x1002\n' > "$sys/bus/pci/devices/0000:00:02.0/vendor"
printf '0x030000\n' > "$sys/bus/pci/devices/0000:00:02.0/class"
check() {
  expected=$1
  actual=$(sh "$helper" "$sys" "$tmp/missing-nvidia-580" 7.4.0-rc6)
  [ "$actual" = "$expected" ] || {
    printf 'FAIL expected=%s actual=%s\n' "$expected" "$actual" >&2
    exit 1
  }
  printf 'PASS %s\n' "$expected"
}
check skip
# Intel-only display hardware follows the same package-independent path.
printf '0x8086\n' > "$sys/bus/pci/devices/0000:00:02.0/vendor"
check skip
printf '0x1002\n' > "$sys/bus/pci/devices/0000:00:02.0/vendor"
# NVIDIA non-display PCI functions must not force a display-driver policy.
mkdir -p "$sys/bus/pci/devices/0000:00:03.0"
printf '0x10de\n' > "$sys/bus/pci/devices/0000:00:03.0/vendor"
printf '0x040300\n' > "$sys/bus/pci/devices/0000:00:03.0/class"
check skip
# Also skip when the optional package exists but is incomplete.
mkdir -p "$tmp/missing-nvidia-580"
check skip
# A loaded NVIDIA module without a corresponding PCI device is ambiguous.
mkdir -p "$sys/module/nvidia"
check blocked
rmdir "$sys/module/nvidia"
# NVIDIA display hardware must not bypass the existing package integrity gate.
printf '0x10de\n' > "$sys/bus/pci/devices/0000:00:02.0/vendor"
check blocked
rmdir "$tmp/missing-nvidia-580"
check off
# Without the 580 package, a loaded 340 module is the only supported
# proprietary fallback. A loaded 580/unknown module must be rejected.
mkdir -p "$sys/module/nvidia"
printf '580.196.11\n' > "$sys/module/nvidia/version"
check blocked
printf '340.108\n' > "$sys/module/nvidia/version"
# Only ION PCI IDs may use the already-loaded 340 fallback.
printf '0x1e04\n' > "$sys/bus/pci/devices/0000:00:02.0/device"
check blocked
printf '0x0874\n' > "$sys/bus/pci/devices/0000:00:02.0/device"
check off
# An already loaded Nouveau stack or NVIDIA companion module must not
# silently pass the package-absent fallback.
mkdir -p "$sys/module/nouveau"
check blocked
rmdir "$sys/module/nouveau"
mkdir -p "$sys/module/nvidia_drm"
check blocked
rmdir "$sys/module/nvidia_drm"
rm -rf "$sys/module/nvidia"
# Bound Nouveau is usable with Mesa even when the optional 580 package
# is absent. Never permit this for an ION ID or a mixed/competing stack.
gpu="$sys/bus/pci/devices/0000:00:02.0"
mkdir -p "$sys/module/nouveau" "$sys/bus/pci/drivers/nouveau"
ln -s "$sys/bus/pci/drivers/nouveau" "$gpu/driver"
check blocked # protected ION ID
printf '0x1b80\n' > "$gpu/device"
check off
mkdir "$sys/module/nvidia_modeset"
check blocked
rmdir "$sys/module/nvidia_modeset"
rm "$gpu/driver"
check blocked # absent driver binding
ln -s "$sys/bus/pci/drivers/nouveau" "$gpu/driver"
printf '0xGGGG\n' > "$gpu/device"
check blocked
printf '0x1b80\n' > "$gpu/device"
mkdir "$sys/bus/pci/devices/0000:00:04.0"
printf '0x10de\n' > "$sys/bus/pci/devices/0000:00:04.0/vendor"
printf '0x030000\n' > "$sys/bus/pci/devices/0000:00:04.0/class"
printf '0x1e04\n' > "$sys/bus/pci/devices/0000:00:04.0/device"
check blocked # second device unbound
rm -rf "$sys/bus/pci/devices/0000:00:04.0" "$sys/module/nouveau" "$gpu/driver"
# An unavailable PCI inventory must never be treated as an AMD/Intel system.
mv "$sys/bus/pci/devices" "$sys/bus/pci/devices.hidden"
check blocked
mv "$sys/bus/pci/devices.hidden" "$sys/bus/pci/devices"
printf 'NVIDIA_BOOT_FAMILY_NO_NVIDIA=PASS\n'
