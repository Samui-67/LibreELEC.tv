#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
policy=$root/projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/windowing-plan
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sys=$tmp/sys
pci=$sys/bus/pci/devices/0000:01:00.0
state=$tmp/state
mkdir -p "$pci" "$sys/class/drm/card0" "$sys/class/drm/card0-HDMI-A-1" "$sys/bus/pci/drivers"
ln -s "$pci" "$sys/class/drm/card0/device"
echo connected > "$sys/class/drm/card0-HDMI-A-1/status"
echo 1920x1080 > "$sys/class/drm/card0-HDMI-A-1/modes"
bind() {
  mkdir -p "$sys/bus/pci/drivers/$1"
  rm -f "$pci/driver"
  ln -s "$sys/bus/pci/drivers/$1" "$pci/driver"
}
expect() {
  printf '%s\t0000:01:00.0\t%s\t%s\n' "$1" "$2" "$3" > "$state"
  actual=$("$policy" "$sys" "$state")
  [ "$actual" = "$4" ] || { echo "FAIL $1 $2 $3 expected=$4 actual=$actual"; exit 1; }
  echo "PASS $1 $2 $3 $4"
}
bind amdgpu
expect amdgpu amd-mesa 1 gbm
expect amdgpu amd-mesa 2 x11
echo disconnected > "$sys/class/drm/card0-HDMI-A-1/status"
expect amdgpu amd-mesa 1 x11
echo connected > "$sys/class/drm/card0-HDMI-A-1/status"
bind i915
expect i915 intel-mesa 1 gbm
bind xe
expect modesetting intel-mesa 1 gbm
bind radeon
expect radeon amd-mesa 1 x11
bind nouveau
expect modesetting nvidia-nouveau 1 x11
bind nvidia
expect nvidia-legacy nvidia-340 1 x11
expect nvidia-open nvidia-580 1 x11
mkdir -p "$sys/module/nvidia_drm/parameters"
echo Y > "$sys/module/nvidia_drm/parameters/modeset"
expect nvidia-open nvidia-580 1 gbm
echo WINDOWING_POLICY=PASS
