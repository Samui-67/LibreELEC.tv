#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
source "${1:-packages/multimedia/nvidia-vaapi-driver/package.mk}"
for DEVICE in ION-legacy Generic; do
  INSTALL="$root/$DEVICE"
  mkdir -p "$INSTALL/usr/lib/dri"
  echo nvidia > "$INSTALL/usr/lib/dri/nvidia_drv_video.so"
  echo intel > "$INSTALL/usr/lib/dri/iHD_drv_video.so"
  post_makeinstall_target
  if [ "$DEVICE" = ION-legacy ]; then
    test ! -e "$INSTALL/usr/lib/dri/nvidia_drv_video.so"
    grep -qx nvidia "$INSTALL/usr/lib/ion-legacy/nvidia-vaapi/nvidia_drv_video.so"
  else
    grep -qx nvidia "$INSTALL/usr/lib/dri/nvidia_drv_video.so"
    test ! -e "$INSTALL/usr/lib/ion-legacy/nvidia-vaapi"
  fi
  grep -qx intel "$INSTALL/usr/lib/dri/iHD_drv_video.so"
done
echo 'NVDEC staging isolation: PASS'

# Exercise the real GStreamer base runtime allowlist in a scratch install.
safe_remove() {
  local entry
  for entry in "$@"; do
    case "$entry" in "$root"/*) rm -rf -- "$entry" ;; *) return 1 ;; esac
  done
}
source packages/multimedia/gstreamer/gst-plugins-base/package.mk
fixture() {
  mkdir -p "$INSTALL/usr/lib/gstreamer-1.0" "$INSTALL/usr/bin" "$INSTALL/usr/share"
  local lib
  for lib in libgstvideo libgstallocators; do
    printf '%s\n' "$lib" > "$INSTALL/usr/lib/$lib-1.0.so.0.2902.0"
    ln -s "$lib-1.0.so.0.2902.0" "$INSTALL/usr/lib/$lib-1.0.so.0"
    ln -s "$lib-1.0.so.0" "$INSTALL/usr/lib/$lib-1.0.so"
  done
  touch "$INSTALL/usr/lib/libgstaudio-1.0.so.0" \
        "$INSTALL/usr/lib/gstreamer-1.0/plugin.so" "$INSTALL/usr/bin/tool"
}
DEVICE=ION-legacy
INSTALL="$root/gst-ion"
fixture
post_makeinstall_target
test "$(find "$INSTALL" \( -type f -o -type l \) | wc -l)" -eq 4
for lib in libgstvideo libgstallocators; do
  test -s "$INSTALL/usr/lib/$lib-1.0.so.0"
  test -L "$INSTALL/usr/lib/$lib-1.0.so.0"
  grep -qx "$lib" "$INSTALL/usr/lib/$lib-1.0.so.0"
done
test ! -e "$INSTALL/usr/bin"
test ! -e "$INSTALL/usr/share"
test ! -e "$INSTALL/usr/lib/gstreamer-1.0"

INSTALL="$root/gst-ion-missing"
fixture
rm "$INSTALL/usr/lib/libgstallocators-1.0.so.0"
if post_makeinstall_target; then
  echo 'Missing runtime dependency accepted' >&2
  exit 1
fi
test -e "$INSTALL/usr/bin/tool"

DEVICE=Generic
INSTALL="$root/gst-generic"
fixture
post_makeinstall_target
test ! -e "$INSTALL"
echo 'ION NVDEC base runtime allowlist: PASS'
