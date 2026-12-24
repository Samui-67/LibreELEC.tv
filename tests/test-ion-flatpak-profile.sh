#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
helper=${1:-projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/gpu-runtime-profile}
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT HUP INT TERM
s=$tmp/stack
pass() { printf '%b\n' "$1" > "$s"; [ "$("$helper" "$s")" = "$2" ]; }
fail() { printf '%b\n' "$1" > "$s"; if "$helper" "$s"; then exit 1; fi; }
if "$helper" "$s"; then exit 1; fi
pass 'nvidia-legacy\t0000:01:00.0\tnvidia-340\t1' nvidia-340
pass 'i915\t0000:00:02.0\tintel-mesa\t1' mesa
pass 'modesetting\t0000:00:02.0\tintel-mesa\t1' mesa
pass 'amdgpu\t0000:c6:00.0\tamd-mesa\t1' mesa
pass 'radeon\t0000:01:00.0\tamd-mesa\t1' mesa
pass 'vmware\t0000:00:02.0\tvirtual-mesa\t1' mesa
pass 'modesetting\t0000:00:02.0\tvirtual-mesa\t2' mesa
fail 'nvidia-legacy\t0000:01:00.0\tamd-mesa\t1'
fail 'nvidia\t0000:01:00.0\tnvidia-other\t1'
fail 'amdgpu\t0000:01:00.0\tamd-mesa\t0'
fail 'amdgpu\t0000:01:00.0\tamd-mesa\t1\nextra'
fail 'amdgpu\tinvalid\tamd-mesa\t1'
pass 'modesetting\t0000:01:00.0\tnvidia-nouveau\t1' mesa
fail 'nvidia-legacy\t0000:01:00.0\tnvidia-nouveau\t1'
echo 'FLATPAK_PROFILE_TESTS=PASS'
