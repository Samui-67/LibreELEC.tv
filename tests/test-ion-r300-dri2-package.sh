#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
PKG_DIR=${1:-packages/graphics/mesa-r300-legacy}
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
INSTALL="$root/install"
PKG_REAL_BUILD="$root/build"
SYSROOT_PREFIX="$root/sysroot"
mkdir -p "$PKG_REAL_BUILD" "$SYSROOT_PREFIX" "$INSTALL"
. "$PKG_DIR/package.mk"
# A stub of Mesa 25.1 DRIL, GBM backend and GLVND install layout.
ninja() {
  test "$1" = install
  local libs="$DESTDIR/usr/lib/ion-r300-legacy"
  mkdir -p "$libs/dri" "$libs/gbm" "$DESTDIR/usr/include" "$DESTDIR/usr/share/glvnd/egl_vendor.d"
  printf fixture > "$libs/libGLX_mesa.so.0.0.0"
  ln -s libGLX_mesa.so.0.0.0 "$libs/libGLX_mesa.so.0"
  ln -s libGLX_mesa.so.0 "$libs/libGLX_mesa.so"
  printf fixture > "$libs/libgallium-${PKG_VERSION}.so"
  printf fixture > "$libs/dri/libdril_dri.so"
  ln -s libdril_dri.so "$libs/dri/r300_dri.so"
  ln -s libdril_dri.so "$libs/dri/swrast_dri.so"
  printf fixture > "$libs/libEGL_mesa.so.0.0.0"
  ln -s libEGL_mesa.so.0.0.0 "$libs/libEGL_mesa.so.0"
  ln -s libEGL_mesa.so.0 "$libs/libEGL_mesa.so"
  printf fixture > "$libs/libgbm.so.1.0.0"
  ln -s libgbm.so.1.0.0 "$libs/libgbm.so.1"
  ln -s libgbm.so.1 "$libs/libgbm.so"
  printf fixture > "$libs/gbm/dri_gbm.so"
  printf '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_mesa.so.0"}}\n' > "$DESTDIR/usr/share/glvnd/egl_vendor.d/50_mesa.json"
  printf fixture > "$DESTDIR/usr/include/unwanted.h"
  printf fixture > "$DESTDIR/usr/share/unwanted"
}
makeinstall_target
test -s "$INSTALL/usr/lib/ion-r300-legacy/libGLX_mesa.so.0"
test -s "$INSTALL/usr/lib/ion-r300-legacy/dri/r300_dri.so"
test -s "$INSTALL/usr/lib/ion-r300-legacy/dri/swrast_dri.so"
test -s "$INSTALL/usr/lib/ion-r300-legacy/dri/libdril_dri.so"
test -s "$INSTALL/usr/lib/ion-r300-legacy/gbm/dri_gbm.so"
test -s "$INSTALL/usr/lib/ion-r300-legacy/libgbm.so.1"
test -s "$INSTALL/usr/lib/ion-r300-legacy/libEGL_mesa.so.0"
grep -Fq '"/usr/lib/ion-r300-legacy/libEGL_mesa.so.0"' "$INSTALL/usr/lib/ion-r300-legacy/50_mesa.json"
test ! -e "$INSTALL/usr/lib/libgbm.so.1"
test ! -e "$INSTALL/usr/lib/libEGL_mesa.so.0"
test -z "$(find "$SYSROOT_PREFIX" -mindepth 1 -print -quit)"
test ! -e "$INSTALL/usr/lib/libGLX_mesa.so.0"
test ! -e "$INSTALL/usr/include"
test ! -e "$INSTALL/usr/share"
echo 'PRIVATE_R300_PACKAGE_STAGING=PASS'
