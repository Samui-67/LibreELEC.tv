# SPDX-License-Identifier: GPL-2.0-only
# Private NVIDIA 580 X11 userspace payload, not a kernel driver package.
PKG_NAME="ion-nvidia-580-userspace"
PKG_VERSION="580.196.11"
PKG_SHA256="cb77267538bfc7823ff14fb1a7834a91e541d8568c93b2ab7ead63f8f7ddea5d"
PKG_ARCH="x86_64"
PKG_LICENSE="LicenseRef-nonfree"
PKG_SITE="https://www.nvidia.com/en-us/drivers/unix/"
PKG_URL="https://download.nvidia.com/XFree86/Linux-x86_64/${PKG_VERSION}/NVIDIA-Linux-x86_64-${PKG_VERSION}-no-compat32.run"
PKG_SOURCE_NAME="NVIDIA-Linux-x86_64-${PKG_VERSION}-no-compat32.run"
PKG_DEPENDS_TARGET="toolchain xorg-server libglvnd libvdpau"
PKG_LONGDESC="Version-isolated NVIDIA 580 X11 media userspace and GSP firmware. No auto activation."
PKG_TOOLCHAIN="manual"
PKG_NEED_UNPACK="${ROOT}/tools/ion-nvidia-eligibility.py"
PKG_BUILD_FLAGS="-strip"

unpack() {
  # This is the new package's own build directory, not the existing driver.
  [ "${PKG_BUILD##*/}" = "${PKG_NAME}-${PKG_VERSION}" ] || return 1
  [ ! -e "${PKG_BUILD}" ] || rm -rf -- "${PKG_BUILD}"
  sh "${SOURCES}/${PKG_NAME}/${PKG_SOURCE_NAME}" --extract-only --target "${PKG_BUILD}"
}

make_target() {
  :
}

makeinstall_target() {
  python3 "${PKG_DIR}/stage.py" "${PKG_BUILD}" \
    "${INSTALL}/usr/lib/ion-nvidia/${PKG_VERSION}" "${PKG_DIR}/payload.json" || return 1
  python3 "${ROOT}/tools/ion-nvidia-eligibility.py" \
    "${PKG_BUILD}/supported-gpus/supported-gpus.json" --emit-table \
    "${INSTALL}/usr/lib/ion-nvidia/${PKG_VERSION}/metadata/pci-family.tsv" || return 1
  chmod 644 "${INSTALL}/usr/lib/ion-nvidia/${PKG_VERSION}/metadata/pci-family.tsv" || return 1
  ion_install_gsp_links || return 1

  # NVIDIA allows redistribution only together with its licence.
  install -Dm644 "${PKG_BUILD}/LICENSE" "${INSTALL}/usr/share/licenses/${PKG_NAME}/LICENSE" || return 1
}

# Kernel firmware search path is the base overlay; keep one private copy.
ion_install_gsp_links() {
  local dest f source
  dest="${INSTALL}/$(get_full_firmware_dir)/nvidia/${PKG_VERSION}"
  mkdir -p "${dest}" || return 1
  for f in gsp_ga10x.bin gsp_tu10x.bin; do
    source="/usr/lib/ion-nvidia/${PKG_VERSION}/firmware/nvidia/${PKG_VERSION}/${f}"
    [ -s "${INSTALL}${source}" ] || return 1
    [ ! -e "${dest}/${f}" ] && [ ! -L "${dest}/${f}" ] || return 1
    ln -s "${source}" "${dest}/${f}" || return 1
  done
}
