# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2009-2016 Stephan Raue (stephan@openelec.tv)
# Copyright (C) 2016-present Team LibreELEC (https://libreelec.tv)

PKG_NAME="xf86-video-nvidia-legacy"
PKG_VERSION="340.108"
PKG_SHA256="995d44fef587ff5284497a47a95d71adbee0c13020d615e940ac928f180f5b77"
PKG_ARCH="x86_64"
PKG_LICENSE="LicenseRef-nonfree"
PKG_SITE="https://www.nvidia.com/en-us/drivers/unix/"
PKG_URL="https://download.nvidia.com/XFree86/Linux-x86_64/${PKG_VERSION}/NVIDIA-Linux-x86_64-${PKG_VERSION}-no-compat32.run"
PKG_DEPENDS_TARGET="util-macros xorg-server libvdpau patchelf:host"
PKG_NEED_UNPACK="${LINUX_DEPENDS}"
PKG_LONGDESC="The Xorg driver for NVIDIA GPUs supporting the GeForce 500 Series & older devices."

PKG_TOOLCHAIN="manual"
PKG_BUILD_FLAGS="-strip"

PKG_IS_KERNEL_PKG="yes"

# Separate strict and private experimental package cache entries.
PKG_STAMP="ion-k7-experimental-objtool=${ION_K7_EXPERIMENTAL_OBJTOOL:-0}"

unpack() {
  [ -d ${PKG_BUILD} ] && rm -rf ${PKG_BUILD}

  sh ${SOURCES}/${PKG_NAME}/${PKG_SOURCE_NAME} --extract-only --target ${PKG_BUILD}
}

make_target() {
  unset LDFLAGS

  cd kernel
    # K7-018: explicit private compile-only experiment, Debian bug 1107953.
    # Never change the kernel configuration or the kernel's objtool rules.
    case "${ION_K7_EXPERIMENTAL_OBJTOOL:-0}" in
      0)
        if grep -Fq 'ION_K7_EXPERIMENTAL_LINKED_OBJECT' Makefile; then
          echo "Unexpected experimental rule in strict build; unpack again" >&2
          return 1
        fi
        ;;
      1)
        [ "${DEVICE}" = "ION-legacy" ] || return 1
        [ "$(cat "$(kernel_path)/include/config/kernel.release")" = "7.4.0-rc6" ] || return 1
        [ ! -e Kbuild ] || return 1
        if ! grep -Fq 'ION_K7_EXPERIMENTAL_LINKED_OBJECT' Makefile; then
          printf '\n# ION_K7_EXPERIMENTAL_LINKED_OBJECT: private test only\nnvidia.o: private override objtool-enabled =\n' >> Makefile
        fi
        echo "WARNING: linked NVIDIA object has no objtool validation; experimental package only" >&2
        ;;
      *) echo "Invalid experimental objtool setting" >&2; return 1 ;;
    esac
    make module CC=${CC} LD=${LD} SYSSRC=$(kernel_path) SYSOUT=$(kernel_path) || return 1
    ${STRIP} --strip-debug nvidia.ko
  cd ..
}

makeinstall_target() {
  mkdir -p ${INSTALL}/${XORG_PATH_MODULES}/drivers
    cp -P nvidia_drv.so ${INSTALL}/${XORG_PATH_MODULES}/drivers/nvidia-legacy_drv.so
    ln -sf /var/lib/nvidia_drv.so ${INSTALL}/${XORG_PATH_MODULES}/drivers/nvidia_drv.so

  mkdir -p ${INSTALL}/${XORG_PATH_MODULES}/extensions
  # rename to not conflicting with Mesa libGL.so
    cp -P libglx.so* ${INSTALL}/${XORG_PATH_MODULES}/extensions/libglx_nvidia-legacy.so

  mkdir -p ${INSTALL}/etc/X11
    cp ${PKG_DIR}/config/*.conf ${INSTALL}/etc/X11

  mkdir -p ${INSTALL}/usr/lib
    cp -P libnvidia-glcore.so.${PKG_VERSION} ${INSTALL}/usr/lib
    cp -P libnvidia-ml.so.${PKG_VERSION} ${INSTALL}/usr/lib
      ln -sf /var/lib/libnvidia-ml.so.1 ${INSTALL}/usr/lib/libnvidia-ml.so.1
    local tls_library="${INSTALL}/usr/lib/libnvidia-tls.so.${PKG_VERSION}"
    cp "tls/libnvidia-tls.so.${PKG_VERSION}" "${tls_library}"
    # glibc 2.34 moved pthread symbols into libc; the legacy driver still
    # looks up the libpthread SONAME to initialize its thread callbacks.
    local needed
    needed=$("${TOOLCHAIN}/bin/patchelf" --print-needed "${tls_library}") || return 1
    if ! grep -Fxq libpthread.so.0 <<<"${needed}"; then
      "${TOOLCHAIN}/bin/patchelf" --add-needed libpthread.so.0 "${tls_library}" || return 1
    fi
    needed=$("${TOOLCHAIN}/bin/patchelf" --print-needed "${tls_library}") || return 1
    [ "$(grep -Fxc libpthread.so.0 <<<"${needed}")" = 1 ] || return 1
  # rename to not conflicting with Mesa libGL.so
    cp -P libGL.so* ${INSTALL}/usr/lib/libGL_nvidia-legacy.so.1

  # Native NVIDIA GLES runtime for official Generic binary add-ons.
  # Preserve desktop OpenGL, GLX and the existing EGL configuration.
    install -m755 "libGLESv2.so.${PKG_VERSION}" "${INSTALL}/usr/lib/"
    ln -sf "libGLESv2.so.${PKG_VERSION}" "${INSTALL}/usr/lib/libGLESv2.so.2"
    ln -sf libGLESv2.so.2 "${INSTALL}/usr/lib/libGLESv2.so"

    install -m755 "libGLESv1_CM.so.${PKG_VERSION}" "${INSTALL}/usr/lib/"
    ln -sf "libGLESv1_CM.so.${PKG_VERSION}" "${INSTALL}/usr/lib/libGLESv1_CM.so.1"
    ln -sf libGLESv1_CM.so.1 "${INSTALL}/usr/lib/libGLESv1_CM.so"

    cmp -s "libGLESv2.so.${PKG_VERSION}" "${INSTALL}/usr/lib/libGLESv2.so.${PKG_VERSION}" || return 1
    cmp -s "libGLESv1_CM.so.${PKG_VERSION}" "${INSTALL}/usr/lib/libGLESv1_CM.so.${PKG_VERSION}" || return 1

  mkdir -p ${INSTALL}/$(get_full_module_dir)/nvidia
    cp kernel/nvidia.ko ${INSTALL}/$(get_full_module_dir)/nvidia/nvidia.ko

  mkdir -p ${INSTALL}/usr/lib/nvidia-legacy
    cp kernel/nvidia.ko ${INSTALL}/usr/lib/nvidia-legacy

  mkdir -p ${INSTALL}/usr/bin
    ln -s /var/lib/nvidia-smi ${INSTALL}/usr/bin/nvidia-smi
    cp nvidia-smi ${INSTALL}/usr/bin/nvidia-legacy-smi
    ln -s /var/lib/nvidia-xconfig ${INSTALL}/usr/bin/nvidia-xconfig
    cp nvidia-xconfig ${INSTALL}/usr/bin/nvidia-legacy-xconfig

  mkdir -p ${INSTALL}/usr/lib/vdpau
    cp libvdpau_nvidia.so* ${INSTALL}/usr/lib/vdpau/libvdpau_nvidia-legacy.so.1
    ln -sf /var/lib/libvdpau_nvidia.so ${INSTALL}/usr/lib/vdpau/libvdpau_nvidia.so
    ln -sf /var/lib/libvdpau_nvidia.so.1 ${INSTALL}/usr/lib/vdpau/libvdpau_nvidia.so.1

  # Pass the licence on together with the driver.
  install -Dm644 "${PKG_BUILD}/LICENSE" "${INSTALL}/usr/share/licenses/${PKG_NAME}/LICENSE" || return 1
}
