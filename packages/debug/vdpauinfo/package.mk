# SPDX-License-Identifier: GPL-2.0-or-later

PKG_NAME="vdpauinfo"
PKG_VERSION="1.5"
PKG_SHA256="b8eb3fafc3b0ecabd2a58d4d843d80f83e10b3a89625ee1f6467d58fa9c8882c"
PKG_ARCH="x86_64"
PKG_LICENSE="MIT"
PKG_SITE="https://gitlab.freedesktop.org/vdpau/vdpauinfo"
PKG_URL="${PKG_SITE}/-/archive/${PKG_VERSION}/${PKG_NAME}-${PKG_VERSION}.tar.bz2"
PKG_DEPENDS_TARGET="toolchain libvdpau libX11"
PKG_TOOLCHAIN="manual"
PKG_LONGDESC="Report decoder and video mixer capabilities exposed by a VDPAU driver."

make_target() {
  ${CXX} ${CPPFLAGS} ${CXXFLAGS} ${LDFLAGS} -o vdpauinfo vdpauinfo.cpp -lvdpau -lX11
}

makeinstall_target() {
  install -Dm755 vdpauinfo "${INSTALL}/usr/bin/vdpauinfo"
}
