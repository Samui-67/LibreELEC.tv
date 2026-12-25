# SPDX-License-Identifier: GPL-2.0-only

PKG_NAME="script.module.inputstreamhelper"
PKG_VERSION="0.8.6"
PKG_SHA256="7f7b636781dfeff1d700eeeb34b7096c5785b114c4cad512281a310518e062dd"
PKG_ARCH="any"
PKG_LICENSE="MIT"
PKG_SITE="https://github.com/emilsvennesson/script.module.inputstreamhelper"
PKG_URL="${PKG_SITE}/archive/refs/tags/v${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Source-only Kodi InputStream Helper module"
PKG_TOOLCHAIN="manual"
PKG_IS_ADDON="yes"
PKG_ADDON_PROJECTS="ION-legacy"

addon() {
  install -d "${ADDON_BUILD}/${PKG_ADDON_ID}"
  cp -R "${PKG_BUILD}/addon.xml" "${PKG_BUILD}/default.py" "${PKG_BUILD}/lib" \
    "${PKG_BUILD}/resources" "${PKG_BUILD}/LICENSE.txt" "${ADDON_BUILD}/${PKG_ADDON_ID}/"
}
