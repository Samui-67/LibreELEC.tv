#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Read-only fixture tests for the staged Hades-style NVIDIA PCI selector.
# Usage: sh docs/ion-legacy/tests/test-hades-nvidia-family.sh
set -eu
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
selector="$repo/projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/hades-nvidia-family"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
sys="$tmp/sys"
mkdir -p "$sys/bus/pci/devices"
table="$tmp/pci-family.tsv"
printf '0x1e04\t-\t-\t580-open-candidate\n0x1b80\t-\t-\t580-proprietary-only-candidate\n' > "$table"
gpu() {
  path="$sys/bus/pci/devices/$1"
  mkdir -p "$path"
  printf '%s\n' "$2" > "$path/vendor"
  printf '%s\n' "$3" > "$path/device"
  printf '0x030000\n' > "$path/class"
  printf '0x0000\n' > "$path/subsystem_vendor"
  printf '0x0000\n' > "$path/subsystem_device"
}
check() {
  expected=$1
  actual=$(sh "$selector" "$sys" "$table")
  [ "$actual" = "$expected" ] || {
    printf 'FAIL expected=%s actual=%s\n' "$expected" "$actual" >&2
    exit 1
  }
  printf 'PASS %s\n' "$expected"
}
check none
mv "$table" "$table.saved"
check none
mv "$table.saved" "$table"
# Non-NVIDIA graphics must not change the NVIDIA-family decision.
gpu 0000:00:02.0 0x8086 0x1234
check none
rm -rf "$sys/bus/pci/devices/0000:00:02.0"
# AMD display and NVIDIA audio must not trigger NVIDIA graphics selection.
gpu 0000:00:02.0 0x1002 0x15dd
gpu 0000:00:03.0 0x10de 0x10f8
printf '0x040300\n' > "$sys/bus/pci/devices/0000:00:03.0/class"
check none
rm -rf "$sys/bus/pci/devices/0000:00:02.0" "$sys/bus/pci/devices/0000:00:03.0"
gpu 0000:01:00.0 0x10de 0x0874
check 340
# NVIDIA 340 must be recognized even without the optional 580 metadata.
mv "$table" "$table.saved"
check 340
mv "$table.saved" "$table"
rm -rf "$sys/bus/pci/devices/0000:01:00.0"
gpu 0000:01:00.0 0x10de 0x1e04
check 580
# A different 340-candidate PCI ID is not supported by the ION-only 340 loader.
printf '0x1234\t-\t-\t340-candidate\n' >> "$table"
printf '0x1234\n' > "$sys/bus/pci/devices/0000:01:00.0/device"
check unsupported
printf '0x1e04\n' > "$sys/bus/pci/devices/0000:01:00.0/device"
sed -i '$d' "$table"
check 580
# A subsystem-specific PCI entry must take precedence over a generic one.
printf '0x1e04\t0x0000\t0x0000\tother-legacy-candidate\n' >> "$table"
check nouveau
sed -i '$d' "$table"
check 580
mv "$table" "$table.saved"
check unavailable
mv "$table.saved" "$table"
rm -rf "$sys/bus/pci/devices/0000:01:00.0"
gpu 0000:01:00.0 0x10de 0x1b80
check nouveau
rm -rf "$sys/bus/pci/devices/0000:01:00.0"
gpu 0000:01:00.0 0x10de 0xffff
check unsupported
# Reject malformed PCI device and subsystem identifiers before table lookup.
printf '0xGGGG\n' > "$sys/bus/pci/devices/0000:01:00.0/device"
check unsupported
printf '0x1e04\n' > "$sys/bus/pci/devices/0000:01:00.0/device"
printf 'missing\n' > "$sys/bus/pci/devices/0000:01:00.0/subsystem_vendor"
check unsupported
printf '0x0000\n' > "$sys/bus/pci/devices/0000:01:00.0/subsystem_vendor"
gpu 0000:02:00.0 0x10de 0x0876
check mixed
# All supported legacy PCI IDs must map to the same 340 family.
rm -rf "$sys/bus/pci/devices/0000:01:00.0" "$sys/bus/pci/devices/0000:02:00.0"
gpu 0000:01:00.0 0x10de 0x0876
gpu 0000:02:00.0 0x10de 0x087d
check 340
printf 'HADES_NVIDIA_FAMILY_FIXTURES=PASS\n'
