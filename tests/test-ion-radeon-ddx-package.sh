#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
PKG_DIR=${1:-packages/x11/driver/xf86-video-ati}
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
INSTALL="$root/stage"
XORG_PATH_MODULES=/usr/lib/xorg/modules
DEVICE=ION-legacy
. "$PKG_DIR/package.mk"
mkdir -p "$INSTALL$XORG_PATH_MODULES/drivers" "$INSTALL/usr/share/X11/xorg.conf.d"
for mod in ati radeon; do
    printf fixture > "$INSTALL$XORG_PATH_MODULES/drivers/${mod}_drv.so"
    printf fixture > "$INSTALL$XORG_PATH_MODULES/drivers/${mod}_drv.la"
done
printf fixture > "$INSTALL/usr/share/X11/xorg.conf.d/10-radeon.conf"
post_makeinstall_target
for mod in ati radeon; do
    test -s "$INSTALL/usr/lib/ion-legacy/radeon-ddx/drivers/${mod}_drv.so"
    test ! -e "$INSTALL$XORG_PATH_MODULES/drivers/${mod}_drv.so"
    test ! -e "$INSTALL$XORG_PATH_MODULES/drivers/${mod}_drv.la"
done
test ! -e "$INSTALL/usr/share/X11/xorg.conf.d/10-radeon.conf"
test ! -e "$INSTALL/etc/X11/xorg-radeon.conf"
cmp "$PKG_DIR/config/xorg-radeon.conf" "$INSTALL/usr/share/ion-legacy/radeon-ddx/xorg-radeon.conf"
echo 'RADEON_DDX_PACKAGE_ISOLATION=PASS'
