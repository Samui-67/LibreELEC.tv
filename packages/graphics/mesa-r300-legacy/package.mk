# SPDX-License-Identifier: GPL-2.0-only
# Isolated, opt-in build candidate for RS690M / Radeon EXA DRI2.
PKG_NAME="mesa-r300-legacy"
PKG_VERSION="25.1.9"
PKG_SHA256="412df33a1bb3c785ed698555a3972118a37c458e7accf6ae53f4bb87b3db454a"
PKG_ARCH="x86_64"
PKG_LICENSE="MIT"
PKG_SITE="https://mesa3d.org"
# U481: the upstream archive redirect timed out; Void hosts the same release.
# Retain the official Mesa release checksum unchanged.
PKG_URL="https://sources.voidlinux.org/mesa-${PKG_VERSION}/mesa-${PKG_VERSION}.tar.xz"
PKG_SOURCE_DIR="mesa-${PKG_VERSION}"
PKG_DEPENDS_TARGET="toolchain expat libdrm zlib zstd Mako:host pyyaml:host xorgproto libX11 libXext libXdamage libXfixes libXxf86vm libxcb libxshmfence libXrandr libglvnd"
PKG_LONGDESC="Private Mesa R300 and softpipe for native X11 DRI2 compatibility tests."
PKG_TOOLCHAIN="meson"

PKG_MESON_OPTS_TARGET="--libdir=lib/ion-r300-legacy \
                      -Dplatforms=x11 \
                      -Dgallium-drivers=r300,softpipe \
                      -Dvulkan-drivers= \
                      -Dlegacy-x11=dri2 \
                      -Dglx=dri \
                      -Dglvnd=enabled \
                      -Dopengl=true \
                      -Degl=enabled \
                      -Dgbm=enabled \
                      -Dgles1=disabled \
                      -Dgles2=disabled \
                      -Dllvm=disabled \
                      -Ddraw-use-llvm=false \
                      -Dgallium-va=disabled \
                      -Dgallium-vdpau=disabled \
                      -Dgallium-rusticl=false \
                      -Dshader-cache=enabled \
                      -Dvalgrind=disabled \
                      -Dlibunwind=disabled \
                      -Dlmsensors=disabled \
                      -Dbuild-tests=false"

# Mesa 25.1 builds the Xorg DRI loader stub (DRIL) only with GBM.
# DRIL enumerates configs through EGL on GBM. Keep these libraries and
# their vendor manifest private too; never install into the shared sysroot.
makeinstall_target() {
  local stage="${PKG_REAL_BUILD}/.ion-stage"
  local relative="usr/lib/ion-r300-legacy"
  local private="${stage}/${relative}"
  local manifest="${stage}/usr/share/glvnd/egl_vendor.d/50_mesa.json"
  local library
  local required="libGLX_mesa.so.0 libgallium-${PKG_VERSION}.so libEGL_mesa.so.0 libgbm.so.1 gbm/dri_gbm.so dri/libdril_dri.so dri/r300_dri.so dri/swrast_dri.so"
  rm -rf "${stage}"
  DESTDIR="${stage}" ninja install || return 1
  for library in ${required}; do
    test -s "${private}/${library}" || { echo "Missing private R300 runtime: ${library}" >&2; return 1; }
  done
  test -s "${manifest}" || { echo "Missing private Mesa EGL manifest" >&2; return 1; }
  mkdir -p "${INSTALL}/${relative}/dri" "${INSTALL}/${relative}/gbm"
  cp -a "${private}"/libGLX_mesa.so* "${private}"/libEGL_mesa.so* "${private}"/libgbm.so* "${private}/libgallium-${PKG_VERSION}.so" "${INSTALL}/${relative}/" || return 1
  cp -a "${private}/dri/libdril_dri.so" "${private}/dri/r300_dri.so" "${private}/dri/swrast_dri.so" "${INSTALL}/${relative}/dri/" || return 1
  cp -a "${private}/gbm/dri_gbm.so" "${INSTALL}/${relative}/gbm/" || return 1
  # The vendor JSON is not published to the global GLVND vendor directory.
  # An absolute library path prevents an accidental modern Mesa selection.
  sed 's|"libEGL_mesa.so.0"|"/usr/lib/ion-r300-legacy/libEGL_mesa.so.0"|' "${manifest}" > "${INSTALL}/${relative}/50_mesa.json" || return 1
  grep -Fq '"/usr/lib/ion-r300-legacy/libEGL_mesa.so.0"' "${INSTALL}/${relative}/50_mesa.json" || return 1
  for library in ${required} 50_mesa.json; do
    test -s "${INSTALL}/${relative}/${library}" || { echo "Incomplete private R300 runtime: ${library}" >&2; return 1; }
  done
}
