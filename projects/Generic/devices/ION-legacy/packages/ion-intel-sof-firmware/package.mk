# SPDX-License-Identifier: GPL-2.0-only
PKG_NAME="ion-intel-sof-firmware"
PKG_VERSION="2026.09.2"
PKG_SHA256="5f7bc30b2b5c1e6b0da55a33fc44e2b7f56ae9b06952edcde614f51ef6b943e1"
PKG_LICENSE="LicenseRef-SOF-Firmware"
PKG_SITE="https://github.com/thesofproject/sof-bin"
PKG_URL="https://github.com/thesofproject/sof-bin/releases/download/v${PKG_VERSION}/sof-bin-${PKG_VERSION}.tar.gz"
PKG_SOURCE_NAME="sof-bin-${PKG_VERSION}.tar.gz"
PKG_SOURCE_DIR="sof-bin-${PKG_VERSION}"
PKG_DEPENDS_TARGET="toolchain"
PKG_LONGDESC="Pinned Intel SOF DSP firmware, libraries and topology data (no host tools)."
PKG_TOOLCHAIN="manual"
PKG_BUILD_FLAGS="-strip"

makeinstall_target() {
  local dest="${INSTALL}/$(get_full_firmware_dir)/intel"
  local entry name
  mkdir -p "${dest}" || return 1
  for entry in "${PKG_BUILD}"/sof*; do
    [ -d "${entry}" ] || continue
    name=${entry##*/}
    case "${name}" in
      sof|sof-* ) cp -a "${entry}" "${dest}/" || return 1 ;;
    esac
  done
  [ -d "${dest}/sof" ] && [ -d "${dest}/sof-tplg" ] && [ -d "${dest}/sof-ipc4" ] || return 1
  # Retain upstream notices, when provided in the release root.
  mkdir -p "${INSTALL}/usr/share/licenses/${PKG_NAME}" || return 1
  for entry in "${PKG_BUILD}"/LICENSE* "${PKG_BUILD}"/LICENCE* "${PKG_BUILD}"/COPYING*; do
    [ -f "${entry}" ] || continue
    cp -a "${entry}" "${INSTALL}/usr/share/licenses/${PKG_NAME}/" || return 1
  done
}
