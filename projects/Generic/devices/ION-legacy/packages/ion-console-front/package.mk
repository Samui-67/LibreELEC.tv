# SPDX-License-Identifier: GPL-2.0-only
PKG_NAME="ion-console-front"
PKG_VERSION="1.0"
PKG_LICENSE="GPL-2.0-only"
PKG_DEPENDS_INIT="toolchain gcc:init"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Bring the text console in front of the boot splash when there is something to read."
PKG_TOOLCHAIN="manual"

make_init() {
  ${CC} ${CFLAGS} ${LDFLAGS} -Wall -o ion-console-front ion-console-front.c
}

makeinstall_init() {
  install -Dm755 ion-console-front ${INSTALL}/usr/bin/ion-console-front
}

make_target() {
  make_init
}

makeinstall_target() {
  makeinstall_init
}
