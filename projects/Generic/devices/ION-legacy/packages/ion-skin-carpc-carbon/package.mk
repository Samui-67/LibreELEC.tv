# SPDX-License-Identifier: GPL-2.0-only
PKG_NAME="ion-skin-carpc-carbon"
PKG_VERSION="2.1.0"
PKG_LICENSE="LicenseRef-CC-BY-SA-3.0-US AND OFL-1.1"
PKG_SITE="https://github.com/idorel77/CarPc-Carbon-K18"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Touch skin CarPc-Carbon by idorel77, adapted to Kodi 22 with a colour button."
PKG_TOOLCHAIN="manual"

makeinstall_target() {
  mkdir -p ${INSTALL}/usr/share/kodi/addons
  cp -r ${PKG_DIR}/sources/skin.CarPc-Carbon ${INSTALL}/usr/share/kodi/addons/
}
