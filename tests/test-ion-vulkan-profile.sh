#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -eo pipefail
root=${1:-.}
# Same token matching semantics as config/functions. No build side effects.
listcontains() {
  [[ -n "$1" && -n "$2" && $1 =~ (^|[[:space:]])$2($|[[:space:]]) ]]
}
# MTADDONBUILD is disabled for this fixture.
listremoveitem() { echo "unexpected addon configuration" >&2; return 1; }
profile() (
  DEVICE=ION-legacy
  BUILD_SUFFIX="$1"
  MTADDONBUILD=no
  source "$root/projects/Generic/devices/ION-legacy/options"
  source "$root/config/graphic"
  get_graphicdrivers
  test "$DISPLAYSERVER:$OPENGL:$OPENGLES:$VAAPI_SUPPORT:$VDPAU_SUPPORT" = x11:mesa:no:yes:yes
  if [ "$BUILD_SUFFIX" = ion-vulkan-nvk ]; then
    test "$GALLIUM_DRIVERS" = 'crocus i915 iris nouveau r300 r600 radeonsi svga virgl zink'
  else
    test "$GALLIUM_DRIVERS" = 'crocus i915 iris nouveau r300 r600 radeonsi svga virgl'
  fi
  test "$XORG_DRIVERS" = 'amdgpu intel nouveau nvidia-legacy vmware'
  if [ "$BUILD_SUFFIX" = ion-vulkan-nvk ]; then
    test "$VULKAN:$VULKAN_SUPPORT" = vulkan-loader:yes
    test "$VULKAN_DRIVERS_MESA" = 'amd intel intel_hasvk nouveau'
  elif [ "$BUILD_SUFFIX" = ion-vulkan ]; then
    test "$VULKAN:$VULKAN_SUPPORT" = vulkan-loader:yes
    test "$VULKAN_DRIVERS_MESA" = 'amd intel intel_hasvk'
  else
    test "$VULKAN:$VULKAN_SUPPORT" = no:no
    test "$VULKAN_DRIVERS_MESA" = 'amd intel'
  fi
)
profile ''
profile ion-vulkan
profile ion-vulkan-nvk
profile other
# The new Intel HASVK mapping is device-specific.
(
  DEVICE=Generic
  BUILD_SUFFIX=ion-vulkan
  OPENGL=mesa
  VULKAN=vulkan-loader
  GRAPHIC_DRIVERS='crocus iris radeonsi'
  MTADDONBUILD=no
  source "$root/config/graphic"
  get_graphicdrivers
  test "$VULKAN_DRIVERS_MESA" = 'amd intel'
)
echo 'ION Vulkan candidate profile isolation: PASS'
