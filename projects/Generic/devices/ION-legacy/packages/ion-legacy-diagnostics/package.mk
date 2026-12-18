# SPDX-License-Identifier: GPL-2.0-only

PKG_NAME="ion-legacy-diagnostics"
PKG_VERSION="1"
PKG_LICENSE="GPL-2.0-only"
PKG_DEPENDS_TARGET="toolchain"
PKG_NEED_UNPACK="${ROOT}/tools/ion-legacy-diagnose.sh"
PKG_TOOLCHAIN="manual"
PKG_LONGDESC="Record local boot and Kodi playback diagnostics on ION Legacy."

makeinstall_target() {
  install -Dm755 "${ROOT}/tools/ion-legacy-diagnose.sh" "${INSTALL}/usr/bin/ion-legacy-diagnose.sh"
  install -Dm755 "${PKG_DIR}/scripts/collect-ion-legacy-diagnostics" "${INSTALL}/usr/lib/ion-legacy/collect-diagnostics"
  install -Dm755 "${PKG_DIR}/scripts/shutdown-log" "${INSTALL}/usr/lib/ion-legacy/shutdown-log"
  install -Dm755 "${PKG_DIR}/scripts/hdmi-test" "${INSTALL}/usr/bin/ion-legacy-hdmi-test"
  install -Dm755 "${PKG_DIR}/scripts/cpu-policy" "${INSTALL}/usr/lib/ion-legacy/cpu-policy"
}

post_install() {
  enable_service ion-legacy-cpu-policy.service
  enable_service ion-legacy-diagnostics.timer
}
