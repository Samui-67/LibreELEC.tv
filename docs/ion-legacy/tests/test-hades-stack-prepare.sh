#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Isolated test of the Hades-style prepared link/module tree; no actual load.
set -eu
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
helper="$repo/projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/hades-stack-prepare"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
root="$tmp/root"
release=7.4.0-rc6
prefix=usr/lib/ion-nvidia/580.196.11
mkdir "$root" "$tmp/run"
file() {
    mkdir -p "$root/${1%/*}"
    printf 'fixture-%s\n' "$1" > "$root/$1"
}
for f in usr/lib/libGL_glvnd.so.1 usr/lib/libGLX_glvnd.so.0 \
    usr/lib/libGLX_mesa.so.0 usr/lib/xorg/modules/extensions/libglx_mesa.so \
    usr/lib/nvidia-legacy/nvidia.ko usr/lib/libGL_nvidia-legacy.so.1 \
    usr/lib/xorg/modules/extensions/libglx_nvidia-legacy.so \
    usr/lib/xorg/modules/drivers/nvidia-legacy_drv.so \
    usr/lib/libnvidia-ml.so.340.108 usr/lib/vdpau/libvdpau_nvidia-legacy.so.1 \
    usr/bin/nvidia-legacy-smi usr/bin/nvidia-legacy-xconfig
do file "$f"; done
for f in xorg/drivers/nvidia_drv.so xorg/extensions/libglxserver_nvidia.so \
    lib/libGLX_nvidia.so.0 lib/libEGL_nvidia.so.0 lib/libnvidia-ml.so.1 \
    lib/libcuda.so.1 lib/libnvcuvid.so.1 lib/libnvidia-encode.so.1 \
    lib/vdpau/libvdpau_nvidia.so.1 lib/libnvidia-egl-xcb.so.1 lib/libnvidia-egl-xlib.so.1 \
    metadata/egl_vendor.d/10_nvidia.json metadata/egl_external_platform.d/20_nvidia_xcb.json \
    metadata/egl_external_platform.d/20_nvidia_xlib.json bin/nvidia-smi
do file "$prefix/$f"; done
for m in nvidia nvidia-modeset nvidia-drm nvidia-uvm nvidia-peermem; do
    file "$prefix/modules/$release/$m.ko"
done
(cd "$root/$prefix/modules/$release" && sha256sum ./*.ko > SHA256SUMS)
prepare() { sh "$helper" "$1" "$root" "$release" "$tmp/run/$2"; }
for f in none nouveau 340 580; do
    prepare "$f" "$f"
    [ "$(cat "$tmp/run/$f/driver")" = "$f" ]
done
for f in none nouveau; do
    [ "$(readlink "$tmp/run/$f/libGL.so")" = /usr/lib/libGL_glvnd.so.1 ]
    [ -z "$(ls -A "$tmp/run/$f/modules")" ]
    [ ! -L "$tmp/run/$f/nvidia_drv.so" ]
done
[ "$(readlink "$tmp/run/340/modules/nvidia.ko")" = /usr/lib/nvidia-legacy/nvidia.ko ]
[ "$(readlink "$tmp/run/340/libGLX.so")" = /usr/lib/libGL_nvidia-legacy.so.1 ]
[ "$(readlink "$tmp/run/580/modules/nvidia.ko")" = "/$prefix/modules/$release/nvidia.ko" ]
[ "$(readlink "$tmp/run/580/libGLX_indirect.so.0")" = "/$prefix/lib/libGLX_nvidia.so.0" ]
[ "$(find "$tmp/run/580/modules" -type l | wc -l)" -eq 5 ]
reject() {
    if prepare "$1" "$2"; then echo "FAIL accepted $2" >&2; exit 1; fi
    [ ! -e "$tmp/run/$2" ]
}
reject mixed mixed
rm "$root/usr/lib/libGL_nvidia-legacy.so.1"
reject 340 missing340
printf 'bad\n' > "$root/$prefix/modules/$release/nvidia.ko"
reject 580 badhash
rm "$root/usr/lib/libGL_glvnd.so.1"
ln -s /etc/passwd "$root/usr/lib/libGL_glvnd.so.1"
reject none escaped
if prepare nouveau 340; then exit 1; fi
[ "$(cat "$tmp/run/340/driver")" = 340 ]
echo HADES_STACK_PREPARE_FIXTURES=PASS
