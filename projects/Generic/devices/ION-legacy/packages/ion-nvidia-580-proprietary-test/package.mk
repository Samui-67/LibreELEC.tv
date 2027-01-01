# SPDX-License-Identifier: GPL-2.0-only
# Copyright (C) 2021-present Team LibreELEC (https://libreelec.tv)
# Copyright (C) 2026-present Hades
# Explicitly opted-in test using the already audited preflight adaptation.
PKG_NAME="ion-nvidia-580-proprietary-test"
PKG_VERSION="580.196.11"
PKG_SHA256="cb77267538bfc7823ff14fb1a7834a91e541d8568c93b2ab7ead63f8f7ddea5d"
PKG_ARCH="x86_64"
PKG_LICENSE="LicenseRef-nonfree"
PKG_SITE="https://www.nvidia.com/en-us/drivers/unix/"
PKG_URL="https://download.nvidia.com/XFree86/Linux-x86_64/${PKG_VERSION}/NVIDIA-Linux-x86_64-${PKG_VERSION}-no-compat32.run"
PKG_SOURCE_NAME="NVIDIA-Linux-x86_64-${PKG_VERSION}-no-compat32.run"
PKG_DEPENDS_TARGET="toolchain linux ion-nvidia-580-open"
PKG_NEED_UNPACK="${LINUX_DEPENDS} $(get_pkg_directory ion-nvidia-580-open) $(get_pkg_directory ion-nvidia-580-proprietary-preflight)"
PKG_LONGDESC="Isolated proprietary NVIDIA 580 test for the ASUS GTX 750 Ti; not installed by default."
PKG_TOOLCHAIN="manual"
PKG_IS_KERNEL_PKG="yes"
PKG_BUILD_FLAGS="-strip"

unpack() {
  [ "${PKG_BUILD##*/}" = "${PKG_NAME}-${PKG_VERSION}" ] || return 1
  [ ! -e "${PKG_BUILD}" ] || rm -rf -- "${PKG_BUILD}" || return 1
  sh "${SOURCES}/${PKG_NAME}/${PKG_SOURCE_NAME}" --extract-only --target "${PKG_BUILD}"
}

make_target() {
  local k open archive top buildlog rc opt rm_core rm_hash preflight
  [ "${ION_K7_NVIDIA580_TEST:-0}" = 1 ] || return 1
  preflight=$(get_pkg_directory ion-nvidia-580-proprietary-preflight) || return 1
  [ "${DEVICE}" = "ION-legacy" ] || return 1
  k=$(kernel_path) || return 1
  [ "$(cat "${k}/include/config/kernel.release")" = "7.4.0" ] || return 1
  [ -s "${k}/Module.symvers" ] || return 1
  for opt in CONFIG_X86_KERNEL_IBT CONFIG_MITIGATION_RETHUNK CONFIG_OBJTOOL CONFIG_STACK_VALIDATION CONFIG_UNWINDER_FRAME_POINTER; do
    grep -qx "${opt}=y" "${k}/.config" || return 1
  done
  grep -qx "# CONFIG_OBJTOOL_WERROR is not set" "${k}/.config" || return 1
  open=$(get_build_dir ion-nvidia-580-open) || return 1
  [ "$(get_pkg_version ion-nvidia-580-open)" = "${PKG_VERSION}" ] || return 1
  archive="${SOURCES}/ion-nvidia-580-open/ion-nvidia-580-open-580.196.11.tar.gz"
  top="open-gpu-kernel-modules-853787f5371efe9ddcaf02b139e68b5032045d7d"
  echo "c682c88caecd21ff5b0bad2bef166f279ae304b3ff904d499258e7c7aab664ca  ${archive}" | sha256sum -c - || return 1
  python3 "${preflight}/prepare.py" "${PKG_BUILD}/kernel" "${open}" "${archive}" "${top}" || return 1
  rm_core="${PKG_BUILD}/kernel/nvidia/nv-kernel.o_binary"
  rm_hash=$(sha256sum "${rm_core}") || return 1

  buildlog="${PKG_BUILD}/U436-proprietary-build.log"
  (
    unset MAKEFLAGS MFLAGS MAKEOVERRIDES KBUILD_OUTPUT KBUILD_EXTMOD KBUILD_MODPOST_WARN KBUILD_MODPOST_NOFINAL KBUILD_EXTRA_SYMBOLS KBUILD_EXTRA_WARN KBUILD_CFLAGS KCFLAGS KCPPFLAGS CFLAGS CXXFLAGS CPPFLAGS LDFLAGS LLVM LLVM_IAS SKIP_STACK_VALIDATION OBJECT_FILES_NON_STANDARD ION_K7_EXPERIMENTAL_OBJTOOL IGNORE_CC_MISMATCH IGNORE_PREEMPT_RT_PRESENCE NV_EXCLUDE_KERNEL_MODULES NV_KERNEL_MODULES
    make -C "${PKG_BUILD}/kernel" modules V=1 \
      NV_KERNEL_MODULES="nvidia nvidia-uvm nvidia-modeset nvidia-drm" \
      ARCH=x86_64 TARGET_ARCH=x86_64 CC="${CC}" CXX="${CXX}" \
      LD="${LD}" AR="${AR}" NM="${NM}" OBJCOPY="${OBJCOPY}" \
      OBJDUMP="${OBJDUMP}" STRIP_CMD="${STRIP}" CROSS_COMPILE="${TARGET_PREFIX}" \
      SYSSRC="${k}" SYSOUT="${k}" NV_VERBOSE=1
  ) > "${buildlog}" 2>&1 || { rc=$?; cat "${buildlog}"; return "${rc}"; }
  [ -s "${buildlog}" ] || return 1
  cat "${buildlog}"
  python3 "${PKG_DIR}/warning-audit.py" "${buildlog}" || return 1
  [ "$(sha256sum "${rm_core}")" = "${rm_hash}" ] || return 1
  python3 "${preflight}/audit.py" "${PKG_BUILD}/kernel" "${k}/Module.symvers" "${NM}" "${TARGET_PREFIX}readelf" || return 1
}

makeinstall_target() {
  local k dest m
  [ "${ION_K7_NVIDIA580_TEST:-0}" = 1 ] || return 1
  k=$(kernel_path) || return 1
  [ "$(cat "${k}/include/config/kernel.release")" = 7.4.0 ] || return 1
  dest="${INSTALL}/usr/lib/ion-nvidia/${PKG_VERSION}/proprietary-test-modules/7.4.0"
  mkdir -p "${dest}" || return 1
  for m in nvidia nvidia-modeset nvidia-drm nvidia-uvm; do
    install -m644 "${PKG_BUILD}/kernel/${m}.ko" "${dest}/${m}.ko" || return 1
  done
  (cd "${dest}" && sha256sum ./*.ko > SHA256SUMS && sha256sum -c SHA256SUMS) || return 1
  printf "%s\n" "580.196.11:10de:1380:1043:84bb" > "${dest}/TEST_ONLY"
}
