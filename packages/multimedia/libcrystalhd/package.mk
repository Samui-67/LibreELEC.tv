# SPDX-License-Identifier: GPL-2.0-or-later
# Broadcom Crystal HD userspace decoder library.
# Build CrystalHD kernel module and stage firmware.
# The module is loaded by its PCI alias, only where a card is present.
# Driver, library and firmware by Broadcom, source maintained by dbason.
# The firmware licence is quoted in linux_lib/libcrystalhd/libcrystalhd_fwcmds.cpp.

PKG_NAME="libcrystalhd"
PKG_VERSION="af931d9ae5a63adfefe398defb99f225ae181c24"
PKG_SHA256="fd58b2ff880c6b1123d086ef068e71b812113f82992b24acf6fae32fdda1161b"
PKG_LICENSE="GPL-2.0-only AND LGPL-2.1-only AND LicenseRef-firmware-CrystalHD"
PKG_SITE="https://github.com/dbason/crystalhd"
PKG_URL="https://github.com/dbason/crystalhd/archive/${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain linux"
PKG_TOOLCHAIN="manual"
PKG_IS_KERNEL_PKG="yes"
PKG_BUILD_FLAGS="-sysroot"
PKG_LONGDESC="Broadcom Crystal HD userspace decoder library."

pre_make_target() {
  local kdir="${BUILD}/build/linux-7.4"
  if [ ! -d "${kdir}" ]; then
    kdir="$(find "${BUILD}/build" -maxdepth 1 -type d -name 'linux-7.4*' | head -1)"
  fi
  test -n "${kdir}" && test -d "${kdir}" || {
    echo "CrystalHD kernel source missing"
    return 1
  }

  # The upstream driver ships Makefile.in, not a Kbuild Makefile.
  # Build only the CrystalHD objects against the prepared target kernel.
  cat > "${PKG_BUILD}/driver/linux/Makefile" <<'KBUILD'
obj-m += crystalhd.o
crystalhd-y := $(patsubst $(src)/%.c,%.o,$(filter-out $(src)/crystalhd_mod.c,$(wildcard $(src)/crystalhd_*.c)))
ccflags-y += -I$(src)/../../include -I$(src)/../../include/link -I$(src)/../../include/flea
KBUILD

  make -C "${kdir}" \
    M="${PKG_BUILD}/driver/linux" \
    ARCH=x86_64 \
    CROSS_COMPILE="${TARGET_PREFIX}" \
    modules
}

make_target() {
  make -C linux_lib/libcrystalhd \
    BCGCC="${CXX}" \
    CPPFLAGS="-D__LINUX_USER__ -I. -I../../include -I../../include/link -O2 -Wall -fPIC -shared -fstrict-aliasing -msse2" \
    LDFLAGS="-Wl,-soname,libcrystalhd.so.3 -pthread"
}

makeinstall_target() {
  local kmod="${PKG_BUILD}/driver/linux/crystalhd.ko"
  test -s "${kmod}" || return 1

  mkdir -p "${INSTALL}/$(get_full_module_dir)/extra"
  cp "${kmod}" "${INSTALL}/$(get_full_module_dir)/extra/"

  mkdir -p "${INSTALL}/$(get_full_firmware_dir)"
  cp "${PKG_BUILD}/firmware/fwbin/70012/bcm70012fw.bin" \
     "${INSTALL}/$(get_full_firmware_dir)/"
  cp "${PKG_BUILD}/firmware/fwbin/70015/bcm70015fw.bin" \
     "${INSTALL}/$(get_full_firmware_dir)/"

  mkdir -p "${INSTALL}/usr/share/licenses/${PKG_NAME}"
  cp "${ROOT}/licenses/LicenseRef-firmware-CrystalHD.txt" "${INSTALL}/usr/share/licenses/${PKG_NAME}/"

  mkdir -p "${INSTALL}/usr/lib"
  mkdir -p "${INSTALL}/usr/include/libcrystalhd"

  cp linux_lib/libcrystalhd/libcrystalhd.so.3.6 \
    "${INSTALL}/usr/lib/"

  ln -sfn libcrystalhd.so.3.6 \
    "${INSTALL}/usr/lib/libcrystalhd.so.3"

  ln -sfn libcrystalhd.so.3.6 \
    "${INSTALL}/usr/lib/libcrystalhd.so"

  cp linux_lib/libcrystalhd/libcrystalhd_if.h \
    "${INSTALL}/usr/include/libcrystalhd/"

  cp include/bc_dts_defs.h \
    include/bc_dts_types.h \
    include/libcrystalhd_version.h \
    "${INSTALL}/usr/include/libcrystalhd/"
}

post_makeinstall_target() {
  mkdir -p "${SYSROOT_PREFIX}/usr/lib"
  mkdir -p "${SYSROOT_PREFIX}/usr/include/libcrystalhd"

  cp -a "${INSTALL}/usr/lib"/libcrystalhd.so* "${SYSROOT_PREFIX}/usr/lib/"
  cp -a "${INSTALL}/usr/include/libcrystalhd/."     "${SYSROOT_PREFIX}/usr/include/libcrystalhd/"
}
