#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
sed -n '/^probe_nvidia_vaapi() {$/,/^}$/p' "${1:-tools/ion-legacy-diagnose.sh}" > "$root/probe.sh"
. "$root/probe.sh"
mkdir -p "$root/sys/module/nvidia" "$root/sys/module/nvidia_drm/parameters" "$root/sys/class/drm/renderD128" "$root/sys/class/drm/renderD129" "$root/dev" "$root/pci/0000:01:00.0" "$root/pci/0000:00:02.0" "$root/private" "$root/prefix/lib"
printf '%s\n' 580.196.11 > "$root/sys/module/nvidia/version"
printf '%s\n' Y > "$root/sys/module/nvidia_drm/parameters/modeset"
ln -s "$root/pci/0000:01:00.0" "$root/sys/class/drm/renderD128/device"
ln -s "$root/pci/0000:00:02.0" "$root/sys/class/drm/renderD129/device"
ln -s /drivers/nvidia "$root/pci/0000:01:00.0/driver"
ln -s /drivers/i915 "$root/pci/0000:00:02.0/driver"
ln -s /dev/null "$root/dev/renderD128"
ln -s /dev/null "$root/dev/renderD129"
for f in "$root/private/nvidia_drv_video.so" "$root/prefix/lib/libcuda.so.1" "$root/prefix/lib/libnvcuvid.so.1"; do echo fixture > "$f"; done
printf 'nvidia-open\t0000:01:00.0\tnvidia-580\t1\n' > "$root/state"
section() { :; }
probe() {
  test "$#" -eq 5
  test "$*" = "vainfo --display drm --device $root/dev/renderD128"
  test "$LIBVA_DRIVER_NAME:$NVD_BACKEND" = nvidia:direct
  test "$LIBVA_DRIVERS_PATH:$LD_LIBRARY_PATH" = "$root/private:$root/prefix/lib"
  test -z "${LIBVA_DRI3_DISABLE+x}"
  echo called >> "$root/calls"
}
export LIBVA_DRIVER_NAME=forced LIBVA_DRI3_DISABLE=1
run() { probe_nvidia_vaapi "$root/sys" "$root/state" "$root/private" "$root/prefix" "$root/dev"; }
run
test "$LIBVA_DRIVER_NAME:$LIBVA_DRI3_DISABLE" = forced:1
printf '%s\n' N > "$root/sys/module/nvidia_drm/parameters/modeset"
run
printf '%s\n' Y > "$root/sys/module/nvidia_drm/parameters/modeset"
printf '%s\n' 340.108 > "$root/sys/module/nvidia/version"
run
printf '%s\n' 580.196.11 > "$root/sys/module/nvidia/version"
printf 'mesa\t0000:01:00.0\tmesa\t1\n' > "$root/state"
run
printf 'nvidia-open\t0000:01:00.0\tnvidia-580\t1\n' > "$root/state"
rm "$root/private/nvidia_drv_video.so"
run
test "$(wc -l < "$root/calls")" -eq 1
echo 'NVDEC probe isolation: PASS'
