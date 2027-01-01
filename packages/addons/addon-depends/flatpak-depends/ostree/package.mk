# SPDX-License-Identifier: GPL-2.0-only
# Copyright (C) 2026-present Team LibreELEC (https://libreelec.tv)

PKG_NAME="ostree"
PKG_VERSION="2026.8"
PKG_SHA256="d21add5ffaabfdbacfe267be3d6dfefb739935f07ae8e105ff0d3c1c32c6efb9"
PKG_LICENSE="LGPL-2.0-or-later"
PKG_SITE="https://github.com/ostreedev/ostree"
PKG_URL="https://github.com/ostreedev/ostree/releases/download/v${PKG_VERSION}/libostree-${PKG_VERSION}.tar.xz"
PKG_DEPENDS_TARGET="toolchain curl e2fsprogs fuse3 glib gpgme libassuan libgpg-error libarchive xz zlib"
if [ "${DEVICE}" = "ION-legacy" ]; then
  PKG_DEPENDS_TARGET+=" patchelf:host"
fi
PKG_DEPENDS_CONFIG="gpgme libassuan"
PKG_LONGDESC="Operating system and container binary deployment and upgrades"
PKG_BUILD_FLAGS="-sysroot"

PKG_CONFIGURE_OPTS_TARGET="--disable-man \
                           --without-avahi \
                           --without-composefs \
                           --with-curl \
                           --without-dracut \
                           --with-gpgme \
                           --with-gpg-error-prefix=${SYSROOT_PREFIX}/usr \
                           --without-grub2 \
                           --with-libarchive \
                           --without-libsystemd \
                           --without-modern-grub \
                           --without-soup3 \
                           --without-soup \
                           --without-smack"

pre_configure_target() {
  export OT_DEP_LIBARCHIVE_CFLAGS="$(${PKG_CONFIG} --cflags --static libarchive)"
  export OT_DEP_LIBARCHIVE_LIBS="$(${PKG_CONFIG} --libs --static libarchive)"

  export CFLAGS+=" -I$(get_install_dir gpgme)/usr/include"
  export LDFLAGS+=" -L$(get_install_dir gpgme)/usr/lib"
}

post_makeinstall_target() {

  # ION: remove build-only ELF search paths from target packages.
  if [ "${DEVICE}" = "ION-legacy" ]; then
    local elf dynamic rpath entry before after
    local gpgme_lib
    gpgme_lib="$(get_install_dir gpgme)/usr/lib"
    test -d "${gpgme_lib}" || return 1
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
          "${gpgme_lib}")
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
}
