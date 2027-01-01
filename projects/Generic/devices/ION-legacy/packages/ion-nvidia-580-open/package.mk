# SPDX-License-Identifier: GPL-2.0-only
# Full NVIDIA open sources; private module directory, no modalias registration.
PKG_NAME="ion-nvidia-580-open"
PKG_VERSION="580.196.11"
PKG_SHA256="c682c88caecd21ff5b0bad2bef166f279ae304b3ff904d499258e7c7aab664ca"
PKG_ARCH="x86_64"
PKG_LICENSE="MIT OR GPL-2.0-only"
PKG_SITE="https://github.com/NVIDIA/open-gpu-kernel-modules"
PKG_URL="https://github.com/NVIDIA/open-gpu-kernel-modules/archive/853787f5371efe9ddcaf02b139e68b5032045d7d.tar.gz"
PKG_SOURCE_NAME="ion-nvidia-580-open-580.196.11.tar.gz"
PKG_SOURCE_DIR="open-gpu-kernel-modules-853787f5371efe9ddcaf02b139e68b5032045d7d"
PKG_DEPENDS_TARGET="toolchain linux"
PKG_NEED_UNPACK="${LINUX_DEPENDS}"
PKG_LONGDESC="Full-source NVIDIA 580 open modules, privately staged for guarded boot selection."
PKG_TOOLCHAIN="manual"
PKG_IS_KERNEL_PKG="yes"
PKG_BUILD_FLAGS="-strip"

post_unpack() {
  patch --batch --forward --fuzz=0 -p1 -d "${PKG_BUILD}/kernel-open" < "${PKG_DIR}/0001-linux-7.4-drm-state-api.patch" || return 1
  patch --batch --forward --fuzz=0 -p1 -d "${PKG_BUILD}" < "${PKG_DIR}/0002-open-core-linux-7.4-mitigation-flags.patch" || return 1
}

make_target() {
  local k jobs mem cpu buildlog rc opt core
  k=$(kernel_path) || return 1
  [ "${DEVICE}" = "ION-legacy" ] || return 1
  [ "$(cat "${k}/include/config/kernel.release")" = "7.4.0" ] || return 1
  [ -s "${k}/Module.symvers" ] || return 1
  for opt in CONFIG_X86_KERNEL_IBT CONFIG_MITIGATION_RETHUNK CONFIG_OBJTOOL CONFIG_STACK_VALIDATION CONFIG_UNWINDER_FRAME_POINTER; do
    grep -qx "${opt}=y" "${k}/.config" || return 1
  done
  [ ! -e "${PKG_BUILD}/kernel-open/nvidia/nv-kernel.o_binary" ] || return 1
  [ ! -e "${PKG_BUILD}/kernel-open/nvidia-modeset/nv-modeset-kernel.o_binary" ] || return 1
  mem=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo); cpu=$(nproc)
  jobs=$(( (mem-2097152)/786432 )); [ "${jobs}" -gt 0 ] || return 1
  [ "${jobs}" -le "${cpu}" ] || jobs=${cpu}
  [ "${jobs}" -le 12 ] || jobs=12
  if [[ ${CONCURRENCY_MAKE_LEVEL:-} =~ ^[1-9][0-9]*$ ]] && [ "${jobs}" -gt "${CONCURRENCY_MAKE_LEVEL}" ]; then jobs=${CONCURRENCY_MAKE_LEVEL}; fi
  echo "NVIDIA_OPEN_BUILD_JOBS=${jobs}"
  buildlog="${PKG_BUILD}/ion-open-build.log"
  (
    unset MAKEFLAGS MFLAGS MAKEOVERRIDES KBUILD_OUTPUT KBUILD_EXTMOD KBUILD_MODPOST_WARN KBUILD_MODPOST_NOFINAL KBUILD_EXTRA_SYMBOLS KBUILD_EXTRA_WARN KBUILD_CFLAGS KCFLAGS KCPPFLAGS CFLAGS CPPFLAGS LDFLAGS LLVM LLVM_IAS SKIP_STACK_VALIDATION OBJECT_FILES_NON_STANDARD ION_K7_EXPERIMENTAL_OBJTOOL IGNORE_CC_MISMATCH IGNORE_PREEMPT_RT_PRESENCE NV_EXCLUDE_KERNEL_MODULES NV_KERNEL_MODULES
    make -C "${PKG_BUILD}" -j"${jobs}" modules ARCH=x86_64 TARGET_ARCH=x86_64 \
      CC="${CC}" CXX="${CXX}" LD="${LD}" AR="${AR}" NM="${NM}" \
      OBJCOPY="${OBJCOPY}" OBJDUMP="${OBJDUMP}" STRIP_CMD="${STRIP}" \
      CROSS_COMPILE="${TARGET_PREFIX}" SYSSRC="${k}" SYSOUT="${k}" NV_VERBOSE=1
  ) > "${buildlog}" 2>&1 || { rc=$?; cat "${buildlog}"; return "${rc}"; }
  cat "${buildlog}"
  if grep -Ei 'warning.*objtool|objtool.*warning' "${buildlog}"; then
    echo 'Open module build requires zero objtool warnings' >&2; return 1
  fi
  for core in nvidia/nv-kernel.o_binary nvidia-modeset/nv-modeset-kernel.o_binary; do
    [ -L "${PKG_BUILD}/kernel-open/${core}" ] && [ -s "${PKG_BUILD}/kernel-open/${core}" ] || return 1
    case "$(realpath "${PKG_BUILD}/kernel-open/${core}")" in "${PKG_BUILD}/src/"*) ;; *) return 1 ;; esac
  done
  python3 "${PKG_DIR}/audit.py" "${PKG_BUILD}/kernel-open" "${k}/Module.symvers" "${NM}" "${TARGET_PREFIX}readelf" || return 1
}

makeinstall_target() {
  local k dest name
  k=$(kernel_path) || return 1
  dest="${INSTALL}/usr/lib/ion-nvidia/580.196.11/modules/$(cat "${k}/include/config/kernel.release")"
  [ ! -e "${dest}" ] || return 1
  mkdir -p "${dest}" || return 1
  for name in nvidia nvidia-modeset nvidia-drm nvidia-uvm nvidia-peermem; do
    [ -s "${PKG_BUILD}/kernel-open/${name}.ko" ] || return 1
    install -m644 "${PKG_BUILD}/kernel-open/${name}.ko" "${dest}/${name}.ko" || return 1
  done
  (cd "${dest}" && sha256sum ./*.ko > SHA256SUMS && sha256sum -c SHA256SUMS) || return 1
}
