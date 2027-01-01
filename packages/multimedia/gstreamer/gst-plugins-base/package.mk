# SPDX-License-Identifier: GPL-2.0-only
# Copyright (C) 2022-present Team LibreELEC (https://libreelec.tv)

PKG_NAME="gst-plugins-base"
PKG_VERSION="1.29.2"
PKG_SHA256="eaaaa0bb455812e2277d14c9be8dd3136e2c607e34efd401a33d4b384b2f0253"
PKG_LICENSE="LGPL-2.1-or-later"
PKG_SITE="https://gstreamer.freedesktop.org/modules/gst-plugins-base.html"
PKG_URL="https://gstreamer.freedesktop.org/src/gst-plugins-base/${PKG_NAME}-${PKG_VERSION}.tar.xz"
PKG_DEPENDS_TARGET="toolchain gstreamer"
PKG_LONGDESC="Base GStreamer plugins and helper libraries"
PKG_BUILD_FLAGS="-gold"

pre_configure_target() {
  PKG_MESON_OPTS_TARGET="-Dgl=disabled \
                         -Dadder=disabled \
                         -Dapp=disabled \
                         -Daudioconvert=disabled \
                         -Daudiomixer=disabled \
                         -Daudiorate=disabled \
                         -Daudioresample=disabled \
                         -Daudiotestsrc=disabled \
                         -Dcompositor=disabled \
                         -Dencoding=disabled \
                         -Dgio=disabled \
                         -Dgio-typefinder=disabled \
                         -Doverlaycomposition=disabled \
                         -Dpbtypes=disabled \
                         -Dplayback=disabled \
                         -Drawparse=enabled \
                         -Dsubparse=enabled \
                         -Dtcp=disabled \
                         -Dtypefind=disabled \
                         -Dvideoconvertscale=disabled \
                         -Dvideorate=disabled \
                         -Dvideotestsrc=disabled \
                         -Dvolume=disabled \
                         -Dalsa=disabled \
                         -Dcdparanoia=disabled \
                         -Dlibvisual=disabled \
                         -Dogg=disabled \
                         -Dopus=disabled \
                         -Dpango=disabled \
                         -Dtheora=disabled \
                         -Dtremor=disabled \
                         -Dvorbis=disabled \
                         -Dx11=disabled \
                         -Dxshm=disabled \
                         -Dxi=disabled \
                         -Dxvideo=disabled \
                         -Dexamples=disabled \
                         -Dtests=disabled \
                         -Dtools=disabled \
                         -Dintrospection=disabled \
                         -Dnls=disabled \
                         -Dorc=disabled \
                         -Dglib_debug=disabled \
                         -Dglib_assert=false \
                         -Dglib_checks=false \
                         -Dpackage-name=gst-plugins-base \
                         -Dpackage-origin=LibreELEC.tv \
                         -Ddoc=disabled"
}

post_makeinstall_target() {
  # The NVDEC-to-VAAPI bridge links against libgstvideo; that library in
  # turn links against libgstallocators. Keep only the two runtime SONAMEs
  # and their versioned targets for ION, not GStreamer plugins or tools.
  if [ "${DEVICE}" != "ION-legacy" ]; then
    safe_remove "${INSTALL}"
    return
  fi

  local entry lib
  for lib in libgstvideo libgstallocators; do
    test -s "${INSTALL}/usr/lib/${lib}-1.0.so.0" || return 1
  done
  for entry in "${INSTALL}"/usr/lib/*; do
    case "${entry##*/}" in
      libgstvideo-1.0.so.0|libgstvideo-1.0.so.0.*|libgstallocators-1.0.so.0|libgstallocators-1.0.so.0.*) ;;
      *) safe_remove "${entry}" || return 1 ;;
    esac
  done
  for entry in "${INSTALL}"/usr/*; do
    [ "${entry##*/}" = "lib" ] || safe_remove "${entry}" || return 1
  done
  for entry in "${INSTALL}"/*; do
    [ "${entry##*/}" = "usr" ] || safe_remove "${entry}" || return 1
  done
  for lib in libgstvideo libgstallocators; do
    test -s "${INSTALL}/usr/lib/${lib}-1.0.so.0" || return 1
  done
}
