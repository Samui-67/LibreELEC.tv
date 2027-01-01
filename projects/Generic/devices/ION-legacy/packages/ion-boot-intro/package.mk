# SPDX-License-Identifier: GPL-2.0-only
PKG_NAME="ion-boot-intro"
PKG_VERSION="1.0"
PKG_LICENSE="GPL-2.0-or-later"
PKG_DEPENDS_INIT="toolchain gcc:init nasm:host"
PKG_DEPENDS_TARGET="toolchain nasm:host libX11"
PKG_DEPENDS_UNPACK="ffmpeg"
PKG_LONGDESC="Animated boot splash that adapts to the boot time of each PC."
PKG_TOOLCHAIN="manual"

# A private FFmpeg with nothing but the H.264 decoder keeps the initramfs small.
build_player() {
  mkdir -p ${PKG_BUILD}/.ffmpeg-${1}
  cd ${PKG_BUILD}/.ffmpeg-${1}
  # The tree of the ffmpeg package is configured already and cannot be shared.
  tar --strip-components=1 -xf ${SOURCES}/ffmpeg/ffmpeg-$(get_pkg_version ffmpeg).tar.xz
  ./configure \
    --arch=x86_64 --target-os=linux --enable-cross-compile \
    --cross-prefix=${TARGET_PREFIX} --cc="${CC}" --host-cc="${HOST_CC}" \
    --x86asmexe=${TOOLCHAIN}/bin/nasm --enable-runtime-cpudetect \
    --disable-everything --disable-autodetect --disable-programs --disable-doc \
    --disable-avdevice --disable-avformat --disable-avfilter --disable-swscale \
    --disable-swresample --disable-network --disable-pthreads --disable-debug \
    --enable-decoder=h264 --enable-static --disable-shared --enable-pic
  make -j${CONCURRENCY_MAKE_LEVEL}
  cd ${PKG_BUILD}
  ${CC} ${CFLAGS} -Wall -I.ffmpeg-${1} -o ion-boot-intro.${1} \
    ion-boot-intro.c .ffmpeg-${1}/libavcodec/libavcodec.a .ffmpeg-${1}/libavutil/libavutil.a \
    ${LDFLAGS} -lm
}

make_init() {
  build_player init
}

makeinstall_init() {
  install -Dm755 ion-boot-intro.init ${INSTALL}/usr/bin/ion-boot-intro
  install -Dm644 intro.h264 ${INSTALL}/splash/intro.h264
  install -Dm644 intro-small.h264 ${INSTALL}/splash/intro-small.h264
  install -Dm644 final.h264 ${INSTALL}/splash/final.h264
}

make_target() {
  build_player target
  ${CC} ${CFLAGS} -Wall -I.ffmpeg-target -o ion-boot-root ion-boot-root.c \
    .ffmpeg-target/libavcodec/libavcodec.a .ffmpeg-target/libavutil/libavutil.a \
    ${LDFLAGS} -lX11 -lm
}

makeinstall_target() {
  install -Dm755 ion-boot-intro.target ${INSTALL}/usr/bin/ion-boot-intro
  install -Dm755 ion-boot-root ${INSTALL}/usr/bin/ion-boot-root
  install -Dm644 final.h264 ${INSTALL}/usr/share/ion-boot-intro/final.h264
}

post_install() {
  enable_service ion-boot-intro.service
  enable_service ion-boot-root.service
}
