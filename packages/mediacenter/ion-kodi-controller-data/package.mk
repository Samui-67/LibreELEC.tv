# SPDX-License-Identifier: GPL-2.0-only

PKG_NAME="ion-kodi-controller-data"
PKG_VERSION="e080ad2e0e25d74db3870f86b3b5f93d64a5ff08"
PKG_SHA256="e54ff6b75ee14e47e08c108d699209c1e9f6d794087cc30dd39a7581ea187536"
PKG_LICENSE="ODbL-1.0"
PKG_SITE="https://github.com/kodi-game/controller-topology-project"
PKG_URL="${PKG_SITE}/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Source for optional offline Kodi controller layout add-ons"
PKG_TOOLCHAIN="manual"

makeinstall_target() {
  install -d "${INSTALL}/usr/share/ion-legacy-controller-data"
  cp -R "${PKG_BUILD}/addons" "${PKG_BUILD}/LICENSE-ODBL.md" \
    "${INSTALL}/usr/share/ion-legacy-controller-data/"
}
