#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -eo pipefail
root=${1:-.}
root=$(realpath "$root")
listcontains() {
  [[ -n "$1" && -n "$2" && $1 =~ (^|[[:space:]])$2($|[[:space:]]) ]]
}
profile() (
  DEVICE=ION-legacy
  ARCH=x86_64
  MTADDONBUILD=no
  BUILD_SUFFIX="$1"
  USE_REUSABLE=no
  source "$root/projects/Generic/devices/ION-legacy/options"
  source "$root/config/graphic"
  source "$root/packages/graphics/mesa/package.mk"
  if [ "$BUILD_SUFFIX" != ion-vulkan-nvk ]; then
    test -z "${PKG_NVK_CRATES:-}"
    if listcontains "$PKG_DEPENDS_TARGET" 'bindgen-cli:host'; then exit 1; fi
    pre_configure_target
    exit 0
  fi
  listcontains "$PKG_DEPENDS_TARGET" 'rust:host'
  listcontains "$PKG_DEPENDS_TARGET" 'bindgen-cli:host'
  listcontains "$PKG_DEPENDS_TARGET" 'cbindgen:host'
  [[ "$PKG_MESON_OPTS_TARGET" = *'-Dvulkan-drivers=amd,intel,intel_hasvk,nouveau'* ]]
  [[ "$PKG_MESON_OPTS_TARGET" = *'-Dgallium-drivers=crocus,i915,iris,nouveau,r300,r600,radeonsi,svga,virgl,zink,llvmpipe'* ]]
  test "$(wc -w <<< "$PKG_NVK_CRATES")" -eq 6
  for pkg in $PKG_NVK_CRATES; do
    listcontains "$PKG_DEPENDS_UNPACK" "$pkg"
    (
      source "$root/projects/Generic/devices/ION-legacy/packages/mesa-nvk-crates/$pkg/package.mk"
      test "$PKG_NAME" = "$pkg"
      [[ "$PKG_SHA256" =~ ^[0-9a-f]{64}$ ]]
      [[ "$PKG_SOURCE_NAME" = *.tar.gz ]]
    )
  done

  # Simulated verified archives and toolchain paths: test cache staging and
  # generated machine files without a real downloads or Rust toolchain.
  fixture=$(mktemp -d)
  trap 'rm -rf "$fixture"' EXIT
  SOURCES="$fixture/sources"
  PKG_BUILD="$fixture/mesa"
  PKG_REAL_BUILD="$fixture/build"
  TOOLCHAIN="$fixture/toolchain"
  TARGET_NAME=x86_64-libreelec-linux-gnu
  TARGET_CC="$TOOLCHAIN/bin/$TARGET_NAME-gcc"
  HOST_CC="$TOOLCHAIN/bin/host-gcc"
  mkdir -p "$PKG_REAL_BUILD"
  for pkg in $PKG_NVK_CRATES; do
    mkdir -p "$SOURCES/$pkg"
    echo "$pkg" > "$SOURCES/$pkg/$pkg.tar.gz"
  done
  get_pkg_variable() {
    case "$2" in
      PKG_SOURCE_NAME) echo "$1.tar.gz" ;;
      PKG_SHA256) sha256sum "$SOURCES/$1/$1.tar.gz" | cut -d' ' -f1 ;;
    esac
  }
  pre_configure_target
  test "$(find "$PKG_BUILD/subprojects/packagecache" -type f | wc -l)" -eq 6
  grep -F -- "--target=$TARGET_NAME" "$PKG_REAL_BUILD/nvk-rust-cross.ini"
  grep -F -- "$TARGET_CC" "$PKG_REAL_BUILD/nvk-rust-cross.ini"
  grep -F -- "$HOST_CC" "$PKG_REAL_BUILD/nvk-rust-native.ini"
  [[ "$PKG_MESON_OPTS_TARGET" = *"--cross-file=$PKG_REAL_BUILD/nvk-rust-cross.ini"* ]]
  [[ "$PKG_MESON_OPTS_TARGET" = *"--native-file=$PKG_REAL_BUILD/nvk-rust-native.ini"* ]]
  # Corrupt/unverified archives must fail staging.
  get_pkg_variable() {
    case "$2" in
      PKG_SOURCE_NAME) echo "$1.tar.gz" ;;
      PKG_SHA256) printf '%064d\n' 0 ;;
    esac
  }
  if pre_configure_target >/dev/null 2>&1; then
    echo 'Unexpected acceptance of bad checksum' >&2
    exit 1
  fi
)
profile ''
profile ion-vulkan
profile ion-vulkan-nvk
echo 'NVK selection and Rust machine/cache preflight: PASS'
