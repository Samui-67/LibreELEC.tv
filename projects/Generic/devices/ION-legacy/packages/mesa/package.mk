# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2009-2016 Stephan Raue (stephan@openelec.tv)
# Copyright (C) 2018-present Team LibreELEC (https://libreelec.tv)

PKG_NAME="mesa"
PKG_VERSION="24.0.9"
PKG_SHA256="51aa686ca4060e38711a9e8f60c8f1efaa516baf411946ed7f2c265cd582ca4c"
PKG_LICENSE="MIT"
PKG_SITE="https://mesa3d.org/"
PKG_URL="https://archive.mesa3d.org/mesa-${PKG_VERSION}.tar.xz"
PKG_DEPENDS_TARGET="toolchain expat libdrm Mako:host libglvnd xorgproto libXext libXdamage libXfixes libXxf86vm libxcb libX11 libxshmfence libXrandr"
PKG_LONGDESC="Mesa provides the GL build interfaces for ION Legacy. Xorg selects NVIDIA's GLX and VDPAU libraries at runtime."

PKG_MESON_OPTS_TARGET="-Dplatforms=x11 \
                       -Dglx=dri \
                       -Ddri3=enabled \
                       -Dglvnd=true \
                       -Dgallium-drivers=swrast \
                       -Dopengl=true \
                       -Dshared-glapi=enabled \
                       -Dgbm=enabled \
                       -Degl=enabled \
                       -Dgles1=disabled \
                       -Dgles2=disabled \
                       -Dllvm=disabled \
                       -Ddraw-use-llvm=false \
                       -Dgallium-vdpau=disabled \
                       -Dgallium-va=disabled \
                       -Dgallium-omx=disabled \
                       -Dgallium-opencl=disabled \
                       -Dvulkan-drivers= \
                       -Dvalgrind=disabled \
                       -Dlibunwind=disabled \
                       -Dlmsensors=disabled \
                       -Dbuild-tests=false"
