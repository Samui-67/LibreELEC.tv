# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2009-2016 Stephan Raue (stephan@openelec.tv)
# Copyright (C) 2018-present Team LibreELEC (https://libreelec.tv)

PKG_NAME="xf86-input-evdev"
PKG_VERSION="2.11.0"
PKG_SHA256="730022de934cc366bb12439daf202a7bfff52a028cf4573e457642e25a071315"
PKG_LICENSE="MIT"
PKG_SITE="https://www.X.org"
PKG_URL="https://xorg.freedesktop.org/archive/individual/driver/${PKG_NAME}-${PKG_VERSION}.tar.xz"
PKG_DEPENDS_TARGET="toolchain xorg-server util-macros libevdev mtdev systemd"
if [ "${DEVICE}" = "ION-legacy" ]; then
  # The input module must be rebuilt when the X server SDK changes.
  PKG_NEED_UNPACK+=" $(get_pkg_directory xorg-server)"
fi
PKG_LONGDESC="Evdev is an Xorg input driver for Linux's generic event devices."
PKG_TOOLCHAIN="autotools"

PKG_CONFIGURE_OPTS_TARGET="--disable-silent-rules \
                           --with-xorg-module-dir=${XORG_PATH_MODULES} \
                           --with-gnu-ld"

pre_configure_target() {
  if [ "${DEVICE}" = "ION-legacy" ]; then
    "${PKG_CONFIG}" --exact-version=1.20.14 xorg-server &&
      [ "$("${PKG_CONFIG}" --variable=abi_xinput xorg-server)" = "24.1" ] ||
      die "ION-legacy requires the Xorg 1.20.14 input SDK (ABI 24.1)"
  fi
}
