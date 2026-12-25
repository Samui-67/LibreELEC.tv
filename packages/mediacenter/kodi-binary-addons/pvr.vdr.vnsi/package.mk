# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2009-2016 Stephan Raue (stephan@openelec.tv)
# Copyright (C) 2018-present Team LibreELEC (https://libreelec.tv)

PKG_NAME="pvr.vdr.vnsi"
PKG_VERSION="22.3.3-Piers"
PKG_SHA256="7eda51eba53402e44f1702d6dc13c29ab41ccaefe8ab3e7d6cfec5ab58849bb1"
PKG_REV="2"
PKG_ARCH="any"
PKG_LICENSE="GPL-2.0-or-later"
PKG_SITE="https://github.com/kodi-pvr/pvr.vdr.vnsi"
PKG_URL="https://github.com/kodi-pvr/pvr.vdr.vnsi/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain tinyxml ${MEDIACENTER}:host"
PKG_SECTION=""
PKG_SHORTDESC="pvr.vdr.vnsi"
PKG_LONGDESC="pvr.vdr.vnsi"

PKG_IS_ADDON="yes"
PKG_ADDON_TYPE="xbmc.pvrclient"

if [ "${DEVICE}" = "ION-legacy" ]; then
  # Match Kodi's X11/GL renderer instead of the Generic GBM/GLES add-on.
  PKG_REV="4"
  PKG_CMAKE_OPTS_TARGET="-DAPP_RENDER_SYSTEM=gl"
fi

if [ "${OPENGLES_SUPPORT}" = "yes" ]; then
  PKG_DEPENDS_TARGET+=" ${OPENGLES}"
fi

if [ "${OPENGL_SUPPORT}" = "yes" ]; then
  PKG_DEPENDS_TARGET+=" ${OPENGL}"
fi

pre_configure_target() {
  if [ "${DEVICE}" = "ION-legacy" ]; then
    # FindOpenGl.cmake otherwise falls back to the standalone libOpenGL.
    PKG_CMAKE_OPTS_TARGET+=" -DOPENGL_gl_LIBRARY:FILEPATH=${SYSROOT_PREFIX}/usr/lib/libGL.so"
  fi
}
