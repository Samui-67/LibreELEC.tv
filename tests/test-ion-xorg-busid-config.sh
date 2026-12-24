#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
helper=${1:-projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/xorg-busid-config}
legacy=${2:-projects/Generic/devices/ION-legacy/packages/xf86-video-nvidia-legacy/config/xorg-nvidia-legacy.conf}
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
check() {
    "$helper" "$1" "$2" "$legacy" > "$work/conf"
    grep -Fq "BusID \"$3\"" "$work/conf"
    grep -Eq "Driver[[:space:]]+\"$4\"" "$work/conf"
    grep -Fq 'Option "AutoAddGPU" "false"' "$work/conf"
    echo "PASS: $1 $2 -> $3"
}
check amdgpu 0000:c6:00.0 PCI:198:0:0 amdgpu
check i915 0000:00:02.0 PCI:0:2:0 modesetting
check radeon 0000:0a:1f.7 PCI:10:31:7 modesetting
check modesetting 000a:ab:01.3 PCI:171@10:1:3 modesetting
check vmware 0000:01:00.0 PCI:1:0:0 vmware
check nvidia-legacy 0000:03:00.0 PCI:3:0:0 nvidia
# Removing the inserted fields yields the original legacy template exactly,
# apart from any terminal newline needed by the generator.
python3 - "$legacy" "$work/conf" <<'PYTEST'
from pathlib import Path
import sys
old,new=(Path(p).read_text().splitlines() for p in sys.argv[1:])
assert new[-3:]==['Section "ServerFlags"','    Option "AutoAddGPU" "false"','EndSection']
assert [l for l in new[:-3] if l.strip()!='BusID "PCI:3:0:0"']==old
PYTEST
for bdf in '0000:01:20.0' '0000:01:00.8' 'bad' '0000:01:00.0;evil'; do
    if "$helper" amdgpu "$bdf" "$legacy" > "$work/conf"; then exit 1; fi
    echo "PASS: invalid BDF rejected"
done
if "$helper" nvidia 0000:01:00.0 "$legacy" > "$work/conf"; then exit 1; fi
if "$helper" nvidia-legacy 0000:01:00.0 "$work/missing" > "$work/conf"; then exit 1; fi
printf 'Section "Device"\n Driver "nvidia"\n BusID "PCI:0:0:0"\nEndSection\nSection "Screen"\nEndSection\n' > "$work/bad"
if "$helper" nvidia-legacy 0000:01:00.0 "$work/bad" > "$work/conf"; then exit 1; fi
printf 'MULTIGPU_CONFIG_TESTS=PASS\n'
"$helper" i915 0000:00:02.0 "$legacy" mesa-prime > "$work/conf"
grep -Fq 'Option "AutoAddGPU" "true"' "$work/conf"
if "$helper" nvidia-legacy 0000:01:00.0 "$legacy" mesa-prime > "$work/conf"; then exit 1; fi
if "$helper" vmware 0000:01:00.0 "$legacy" mesa-prime > "$work/conf"; then exit 1; fi
if "$helper" i915 0000:00:02.0 "$legacy" invalid > "$work/conf"; then exit 1; fi
echo 'MESA_PRIME_GENERATOR=PASS'
"$helper" radeon 0000:01:00.0 "$legacy" radeon-ddx > "$work/conf"
grep -Fq 'ModulePath "/usr/lib/ion-legacy/radeon-ddx"' "$work/conf"
grep -Fq 'ModulePath "/usr/lib/xorg/modules"' "$work/conf"
grep -Fq 'Driver "radeon"' "$work/conf"
grep -Fq 'Option "AutoAddGPU" "false"' "$work/conf"
if "$helper" amdgpu 0000:01:00.0 "$legacy" radeon-ddx > "$work/conf"; then exit 1; fi
if "$helper" nvidia-legacy 0000:01:00.0 "$legacy" radeon-ddx > "$work/conf"; then exit 1; fi
echo 'RADEON_DDX_GENERATOR=PASS'
