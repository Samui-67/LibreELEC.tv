#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Fixture test: NVIDIA 580 X11 session must not require GBM/Wayland.
set -eu
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
helper="$repo/projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-open-session"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
for f in \
  xorg/drivers/nvidia_drv.so \
  xorg/extensions/libglxserver_nvidia.so \
  lib/libGLX_nvidia.so.0 \
  lib/libEGL_nvidia.so.0 \
  lib/libnvidia-ml.so.1 \
  lib/libcuda.so.1 \
  lib/libnvcuvid.so.1 \
  lib/libnvidia-encode.so.1 \
  lib/vdpau/libvdpau_nvidia.so.1 \
  lib/libnvidia-egl-xcb.so.1 \
  lib/libnvidia-egl-xlib.so.1 \
  metadata/egl_vendor.d/10_nvidia.json \
  metadata/egl_external_platform.d/20_nvidia_xcb.json \
  metadata/egl_external_platform.d/20_nvidia_xlib.json
do
  mkdir -p "$tmp/${f%/*}"
  printf 'fixture\n' > "$tmp/$f"
done
sh "$helper" --check "$tmp"
printf 'PASS X11 without GBM\n'
rm "$tmp/lib/libGLX_nvidia.so.0"
if sh "$helper" --check "$tmp" >/dev/null 2>&1; then
  echo 'FAIL: missing GLX library accepted' >&2
  exit 1
fi
printf 'PASS missing GLX rejected\n'
# Verify X11 PCI BusID generation and NVIDIA GLX/EGL/VDPAU environment.
config=$(sh "$helper" --config 0000:01:00.0)
printf '%s\n' "$config" | grep -Fq 'BusID "PCI:1:0:0"'
printf '%s\n' "$config" | grep -Fq 'ModulePath "/usr/lib/xorg/modules"'
if sh "$helper" --config invalid >/dev/null 2>&1; then
  echo 'FAIL invalid PCI address accepted' >&2
  exit 1
fi
envtext=$(sh "$helper" --environment)
printf '%s\n' "$envtext" | grep -Fq '__GLX_VENDOR_LIBRARY_NAME=nvidia'
printf '%s\n' "$envtext" | grep -Fq 'VDPAU_DRIVER=nvidia'
printf 'PASS X11 PCI configuration and GLX/VDPAU environment\n'
printf 'NVIDIA_OPEN_X11_FIXTURES=PASS\n'
