# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2009-2016 Stephan Raue (stephan@openelec.tv)
# Copyright (C) 2018-present Team LibreELEC (https://libreelec.tv)

PKG_NAME="xorg-server"
PKG_VERSION="21.1.24"
PKG_SHA256="1a4eb36ca65cc3b1b936566d677a9786e13c11cd5806e951ac55f3f5ce3984af"
if [ "${DEVICE}" = "ION-legacy" ]; then
  PKG_VERSION="1.20.14"
  PKG_SHA256="5cc5b70b9be89443e2594b93656c60bd5e82cd7f01deb4ce4faf81dcf546a16b"
  # The source release contains configure. The ION patches only change C.
  PKG_TOOLCHAIN="configure"
fi
PKG_LICENSE="MIT"
PKG_SITE="http://www.X.org"
PKG_URL="https://www.x.org/releases/individual/xserver/${PKG_NAME}-${PKG_VERSION}.tar.xz"
PKG_DEPENDS_TARGET="toolchain util-macros font-util xorgproto libpciaccess libX11 libXfont2 libXinerama libxcvt libxshmfence libxkbfile libdrm openssl freetype pixman systemd xorg-launch-helper"
if [ "${DEVICE}" = "ION-legacy" ]; then
  PKG_DEPENDS_TARGET+=" patchelf:host"
fi
PKG_NEED_UNPACK="$(get_pkg_directory xf86-video-nvidia)"
PKG_LONGDESC="X.Org Server is the free and open-source implementation of the X Window System display server."

if [ "${DEVICE}" = "ION-legacy" ]; then
  PKG_PATCH_DIRS+=" hostent"
  PKG_NEED_UNPACK="$(get_pkg_directory xf86-video-nvidia-legacy)"
fi

get_graphicdrivers

if [ ! "${OPENGL}" = "no" ]; then
  PKG_DEPENDS_TARGET+=" ${OPENGL} libepoxy"
fi

if [ "${COMPOSITE_SUPPORT}" = "yes" ]; then
  PKG_DEPENDS_TARGET+=" libXcomposite"
fi

if [ "${DEVICE}" = "ION-legacy" ]; then
  # The 1.20 Autotools build uses its own CVT code and Xorg video ABI 24.1.
  PKG_CONFIGURE_OPTS_TARGET="--enable-xorg --disable-xvfb --disable-xnest --disable-xephyr \
    --disable-xwin --disable-xquartz --disable-dmx --disable-install-setuid --disable-suid-wrapper \
    --disable-strict-compilation --disable-unit-tests --disable-docs --disable-devel-docs \
    --disable-xdmcp --disable-xdm-auth-1 --disable-secure-rpc --disable-tcp-transport \
    --enable-unix-transport --disable-local-transport --disable-ipv6 --enable-glx \
    --enable-dri --enable-dri2 --enable-dri3 --enable-glamor --enable-pciaccess \
    --enable-config-udev --enable-config-udev-kms --disable-systemd-logind \
    --disable-linux-acpi --disable-linux-apm --disable-libunwind --enable-dpms \
    --with-sha1=libcrypto --with-int10=x86emu --with-os-vendor=LibreELEC \
    --with-module-dir=${XORG_PATH_MODULES} --with-xkb-path=${XORG_PATH_XKB} \
    --with-xkb-bin-directory=/usr/bin --with-xkb-output=/var/cache/xkb --with-log-dir=/var/log \
    --with-default-font-path=/usr/share/fonts/misc,built-ins"
else

  PKG_MESON_OPTS_TARGET="-Dxorg=true \
                         -Dxephyr=false \
                         -Dxnest=false \
                         -Dxvfb=false \
                         -Dxwin=false \
                         -Dxquartz=false \
                         -Dbuilder_addr=${BUILDER_NAME} \
                         -Dlog_dir="/var/log" \
                         -Dmodule_dir=${XORG_PATH_MODULES} \
                         -Ddefault_font_path="/usr/share/fonts/misc,built-ins" \
                         -Dxdmcp=false \
                         -Dxdm-auth-1=false \
                         -Dsecure-rpc=false \
                         -Dipv6=false \
                         -Dinput_thread=true \
                         -Dxkb_dir=${XORG_PATH_XKB} \
                         -Dxkb_output_dir="/var/cache/xkb" \
                         -Dvendor_name="LibreELEC" \
                         -Dvendor_name_short="LE" \
                         -Dvendor_web="https://libreelec.tv/" \
                         -Dlisten_tcp=false \
                         -Dlisten_unix=true \
                         -Dlisten_local=false \
                         -Dint10=x86emu \
                         -Dpciaccess=true \
                         -Dudev=true \
                         -Dudev_kms=true \
                         -Dhal=false \
                         -Dsystemd_logind=false \
                         -Dvgahw=true \
                         -Ddpms=true \
                         -Dxf86bigfont=false \
                         -Dscreensaver=false \
                         -Dxres=true \
                         -Dxace=false \
                         -Dxselinux=false \
                         -Dxinerama=true \
                         -Dxcsecurity=false \
                         -Dxv=true \
                         -Dxvmc=false \
                         -Ddga=true \
                         -Dlinux_apm=false \
                         -Dlinux_acpi=false \
                         -Dmitshm=true \
                         -Dsha1="libcrypto" \
                         -Ddri2=true \
                         -Ddri3=true \
                         -Ddrm=true \
                         -Dxpbproxy=false \
                         -Dlibunwind=false \
                         -Ddocs=false \
                         -Ddevel-docs=false"

  if [ ! "${OPENGL}" = "no" ]; then
    PKG_MESON_OPTS_TARGET+=" -Dglx=true \
                             -Ddri1=true \
                             -Dglamor=true"
  else
    PKG_MESON_OPTS_TARGET+=" -Dglx=false \
                             -Ddri1=false \
                             -Dglamor=false"
  fi
fi

post_makeinstall_target() {

  # ION: remove build-only ELF search paths from target packages.
  if [ "${DEVICE}" = "ION-legacy" ]; then
    local elf dynamic rpath entry before after
    local -a entries

    while IFS= read -r -d '' elf; do
      if ! dynamic=$(readelf -dW "${elf}" 2>/dev/null); then
        continue
      fi

      rpath=$(printf '%s\n' "${dynamic}" |
        sed -nE 's/.*\((RPATH|RUNPATH)\).*\[([^]]*)\].*/\2/p')

      case "${rpath}" in
        */build.LibreELEC-ION-legacy.*) ;;
        *) continue ;;
      esac

      if [[ "${rpath}" == *$'\n'* || "${rpath}" == :* ||
            "${rpath}" == *: || "${rpath}" == *::* ]]; then
        echo "Invalid RPATH: ${elf}" >&2
        return 1
      fi

      IFS=: read -r -a entries <<< "${rpath}"

      for entry in "${entries[@]}"; do
        case "${entry}" in
          */build.LibreELEC-ION-legacy.*/toolchain/lib|\
          */build.LibreELEC-ION-legacy.*/toolchain/x86_64-libreelec-linux-gnu/sysroot/usr/lib|\
          */build.LibreELEC-ION-legacy.*/install_pkg/gpgme-2.2.0/usr/lib)
            ;;
          *)
            echo "Unexpected mixed RPATH: ${elf}: ${entry}" >&2
            return 1
            ;;
        esac
      done

      before=$(printf '%s\n' "${dynamic}" |
        grep '(NEEDED)' || true)

      patchelf --remove-rpath "${elf}" || return 1

      dynamic=$(readelf -dW "${elf}") || return 1

      after=$(printf '%s\n' "${dynamic}" |
        grep '(NEEDED)' || true)

      if [ "${before}" != "${after}" ] ||
         printf '%s\n' "${dynamic}" |
           grep -Eq '\((RPATH|RUNPATH)\)'; then
        echo "ELF verification failed: ${elf}" >&2
        return 1
      fi

      echo "ION: removed build RPATH from ${elf}"

    done < <(find "${INSTALL}/usr" -type f -print0)
  fi

  rm -rf ${INSTALL}/var/cache/xkb

  mkdir -p ${INSTALL}/usr/lib/xorg
    cp -P ${PKG_DIR}/scripts/xorg-configure ${INSTALL}/usr/lib/xorg
    if [ "${DEVICE}" = "ION-legacy" ]; then
      sed -i -e "s|@NVIDIA_LEGACY_VERSION@|$(get_pkg_version xf86-video-nvidia-legacy)|g" ${INSTALL}/usr/lib/xorg/xorg-configure
      sed -i 's|@NVIDIA_LEGACY_ABI_ARGS@||g' ${INSTALL}/usr/lib/xorg/xorg-configure
    else
      sed -i -e "s|@NVIDIA_VERSION@|$(get_pkg_version xf86-video-nvidia)|g" ${INSTALL}/usr/lib/xorg/xorg-configure
    fi

  sed -i 's|@NVIDIA_LEGACY_ABI_ARGS@| -ignoreABI|g' ${INSTALL}/usr/lib/xorg/xorg-configure

  if [ ! "${OPENGL}" = "no" ]; then
    if [ -f ${INSTALL}/usr/lib/xorg/modules/extensions/libglx.so ]; then
      mv ${INSTALL}/usr/lib/xorg/modules/extensions/libglx.so \
         ${INSTALL}/usr/lib/xorg/modules/extensions/libglx_mesa.so # rename for cooperate with nvidia drivers
      ln -sf /var/lib/libglx.so ${INSTALL}/usr/lib/xorg/modules/extensions/libglx.so
    fi
  fi

  mkdir -p ${INSTALL}/etc/X11
    if find_file_path config/xorg.conf; then
      cp ${FOUND_PATH} ${INSTALL}/etc/X11
    fi
}

post_install() {
  enable_service xorg.service
}
