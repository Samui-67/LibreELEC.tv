# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2009-2016 Stephan Raue (stephan@openelec.tv)
# Copyright (C) 2019-present Team LibreELEC (https://libreelec.tv)

# Restored from LibreELEC libreelec-12.0 for an isolated legacy DDX build.
# ION ships it in a private module path, selected only by explicit opt-in.
PKG_NAME="xf86-video-ati"
PKG_VERSION="22.0.0"
PKG_SHA256="c8c8bb56d3f6227c97e59c3a3c85a25133584ceb82ab5bc05a902a743ab7bf6d"
PKG_ARCH="x86_64"
PKG_LICENSE="HPND-sell-variant AND MIT"
PKG_SITE="https://www.x.org/wiki/RadeonFeature/"
PKG_URL="https://xorg.freedesktop.org/archive/individual/driver/${PKG_NAME}-${PKG_VERSION}.tar.xz"
PKG_DEPENDS_TARGET="toolchain xorg-server"
PKG_LONGDESC="ATI/AMD Radeon video driver for the Xorg X server."
PKG_TOOLCHAIN="autotools"

PKG_CONFIGURE_OPTS_TARGET="--enable-glamor \
                           --with-xorg-module-dir=${XORG_PATH_MODULES}"

post_configure_target() {
  libtool_remove_rpath libtool
}

post_makeinstall_target() {
  if [ "${DEVICE}" = "ION-legacy" ]; then
    # Prevent Xorg automatic PCI matching or a global InputClass from
    # changing the established Mesa/ION paths merely by installing the DDX.
    local private="${INSTALL}/usr/lib/ion-legacy/radeon-ddx" module
    mkdir -p "${private}/drivers" "${INSTALL}/usr/share/ion-legacy/radeon-ddx"
    for module in ati_drv.so radeon_drv.so; do
      test -s "${INSTALL}${XORG_PATH_MODULES}/drivers/${module}" || return 1
      mv "${INSTALL}${XORG_PATH_MODULES}/drivers/${module}" "${private}/drivers/" || return 1
    done
    rm -f "${INSTALL}/usr/share/X11/xorg.conf.d/10-radeon.conf" \
      "${INSTALL}${XORG_PATH_MODULES}/drivers/ati_drv.la" \
      "${INSTALL}${XORG_PATH_MODULES}/drivers/radeon_drv.la"
    cp "${PKG_DIR}/config/xorg-radeon.conf" "${INSTALL}/usr/share/ion-legacy/radeon-ddx/"
  else
    mkdir -p "${INSTALL}/etc/X11"
    cp "${PKG_DIR}"/config/*.conf "${INSTALL}/etc/X11"
  fi
}
