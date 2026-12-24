#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
helper="$root/projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/crystalhd-detect"
fixture=$(mktemp -d)
trap 'rm -rf -- "$fixture"' EXIT
device() {
  mkdir -p "$fixture/$1"
  printf '%s\n' "$2" > "$fixture/$1/vendor"
  printf '%s\n' "$3" > "$fixture/$1/device"
}
device 0000:01:05.0 0x1002 0x791f
device 0000:03:00.0 0x14e4 0x4315
device 0000:04:00.0 0x10de 0x1615
out=$(sh "$helper" "$fixture")
grep -Fxq 'CRYSTALHD_STATE=absent' <<< "$out"
grep -Fxq 'CRYSTALHD_COUNT=0' <<< "$out"
grep -Fxq 'CRYSTALHD_DECODER_ENABLED=0' <<< "$out"
device 0000:02:00.0 0x14e4 0x1615
out=$(sh "$helper" "$fixture")
grep -Fxq 'CRYSTALHD_DEVICE=0000:02:00.0 MODEL=BCM70015 PCI=14e4:1615 DRIVER=unbound' <<< "$out"
grep -Fxq 'CRYSTALHD_STATE=detected-unvalidated' <<< "$out"
grep -Fxq 'CRYSTALHD_COUNT=1' <<< "$out"
ln -s /sys/bus/pci/drivers/crystalhd "$fixture/0000:02:00.0/driver"
device 0000:05:00.0 0x14e4 0x1612
out=$(sh "$helper" "$fixture")
grep -Fxq 'CRYSTALHD_DEVICE=0000:02:00.0 MODEL=BCM70015 PCI=14e4:1615 DRIVER=crystalhd' <<< "$out"
grep -Fxq 'CRYSTALHD_DEVICE=0000:05:00.0 MODEL=BCM70012 PCI=14e4:1612 DRIVER=unbound' <<< "$out"
grep -Fxq 'CRYSTALHD_COUNT=2' <<< "$out"
grep -Fxq 'CRYSTALHD_DECODER_ENABLED=0' <<< "$out"
rm -rf -- "$fixture/0000:02:00.0" "$fixture/0000:05:00.0"
out=$(sh "$helper" "$fixture")
grep -Fxq 'CRYSTALHD_STATE=absent' <<< "$out"
echo 'CRYSTALHD_DETECT_TEST=PASS (unrelated PCI, presence, binding, multiple cards, removal)'
