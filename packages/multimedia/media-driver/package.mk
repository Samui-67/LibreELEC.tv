# SPDX-License-Identifier: GPL-2.0-only
# Copyright (C) 2019-present Team LibreELEC (https://libreelec.tv)

PKG_NAME="media-driver"
PKG_VERSION="26.4.5"
PKG_SHA256="810ad83fe2f06dac926fbde57f72dfa8227105203f6556c714a06586875d5116"
PKG_ARCH="x86_64"
PKG_LICENSE="MIT"
PKG_SITE="https://01.org/linuxmedia"
PKG_URL="https://github.com/intel/media-driver/archive/intel-media-${PKG_VERSION}.tar.gz"
PKG_DEPENDS_TARGET="toolchain libva libdrm gmmlib"
PKG_LONGDESC="media-driver: The Intel(R) Media Driver for VAAPI is a new VA-API (Video Acceleration API) user mode driver supporting hardware accelerated decoding, encoding, and video post processing for GEN based graphics hardware."

pre_configure_target() {
  # intel media-driver triggers array-bounds errors; upstream bug: https://github.com/intel/media-driver/issues/1922
  export CXXFLAGS+=" -Wno-error=array-bounds="
  if [ "${DEVICE}" = "ION-legacy" ]; then
    # Intel media-driver 26.x has very large compiler argument lists.
    PKG_CMAKE_OPTS_TARGET+=" -DCMAKE_NINJA_FORCE_RESPONSE_FILE=ON"
  fi
}

PKG_CMAKE_OPTS_TARGET="-DBUILD_CMRTLIB=OFF \
                       -DBUILD_KERNELS=ON \
                       -DBUILD_TYPE=release \
                       -DENABLE_NONFREE_KERNELS=ON \
                       -DMEDIA_BUILD_FATAL_WARNINGS=ON \
                       -DMEDIA_RUN_TEST_SUITE=OFF"

post_configure_target() {
  [ "${DEVICE}" = "ION-legacy" ] || return 0
  # GCC also serializes options into COLLECT_GCC_OPTIONS. Shorten only
  # source-tree include arguments, preserving their targets and order.
  # Based on the meta-intel long-build-path approach (Yogesh Tyagi).
  python3 - "${PKG_BUILD}" "${PWD}" <<'IONPY'
from pathlib import Path
import re, sys
src, cwd = map(Path, sys.argv[1:])
assert src.is_absolute() and cwd.parent == src, (src, cwd)
p = cwd / "build.ninja"
s = p.read_text()
lines = s.splitlines(keepends=True)
old = new = count = 0
prefix = " -I" + str(src) + "/"
for i, line in enumerate(lines):
    if not re.match(r"^\s*INCLUDES\s*=", line):
        continue
    old = max(old, len(line.encode()))
    count += line.count(prefix)
    lines[i] = line.replace(prefix, " -I../")
    new = max(new, len(lines[i].encode()))
assert old > 0, "No generated Ninja INCLUDES found"
assert count > 0 or old < 65536, "No eligible absolute includes to shorten"
assert new < 120 * 1024, "Include list still near the per-string Linux limit"
assert "rspfile_content" in (cwd / "CMakeFiles/rules.ninja").read_text(), "No response-file rules generated"
p.write_text("".join(lines))
print(f"ION_MEDIA_DRIVER_INCLUDE_REWRITE={count} MAX_BYTES_BEFORE={old} MAX_BYTES_AFTER={new}")
IONPY
}
