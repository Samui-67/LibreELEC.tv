# SPDX-License-Identifier: GPL-2.0-only
# Copyright (C) 2022-present Team LibreELEC (https://libreelec.tv)

PKG_NAME="nvidia-vaapi-driver"
PKG_VERSION="0.0.19"
PKG_SHA256="5decce34d4ebf2640aad6d694218e985f33af6b126b70ab8616c287192d5f677"
PKG_LICENSE="MIT"
PKG_SITE="https://github.com/elFarto/nvidia-vaapi-driver"
PKG_URL="https://github.com/elFarto/nvidia-vaapi-driver/archive/v${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain libva nv-codec-headers gst-plugins-bad"
PKG_LONGDESC="A VA-API implementation using NVIDIA's NVDEC"

# ION keeps the optional NVDEC translation layer out of libva's global
# search path. Its activation requires the separately validated 580 stack.
post_makeinstall_target() {
  if [ "${DEVICE}" = "ION-legacy" ]; then
    local driver="${INSTALL}/usr/lib/dri/nvidia_drv_video.so"
    local private="${INSTALL}/usr/lib/ion-legacy/nvidia-vaapi"
    test -s "${driver}" || return 1
    mkdir -p "${private}" || return 1
    mv "${driver}" "${private}/" || return 1
  fi
}

