# U384 – NVK and Zink candidate

Mesa documents NVK as its Vulkan driver for supported NVIDIA hardware
(Kepler and later). Turing and newer use NVK+Zink for Mesa OpenGL since
Mesa 25.1. This is relevant to the Nouveau fallback, independently of
NVIDIA 340 VDPAU, NVIDIA 580 or YBLOD's Dolby Vision engine.

Sources:
- https://docs.mesa3d.org/drivers/nvk.html
- Mesa 26.3.2 meson.build, meson.options and subprojects/*.wrap
- LibreELEC's existing Rust, bindgen-cli, cbindgen and Meson recipes
- Buildroot's Mesa Rust cross-build approach:
  https://lists.buildroot.org/pipermail/buildroot/2025-June/780896.html
- Gentoo's use of the Meson packagecache to avoid download during configure:
  https://gitweb.gentoo.org/repo/gentoo.git/commit/?id=92860b9146e02479dd67de74585f3d170f8c03e1

## Implementation

Only the explicit ION BUILD_SUFFIX=ion-vulkan-nvk profile adds Nouveau
Vulkan and Zink Gallium alongside ANV, HASVK and RADV. Normal ION and the
Intel/AMD-only ion-vulkan profile retain their previous selections. This
is a separate validation build/cache, not another final distribution.

Upstream Mesa 26.3.2 requires Rust, bindgen, cbindgen and libelf for this
path. Existing LibreELEC recipes supply the tools (Rust 1.100.1, bindgen
0.73.2, cbindgen 0.29.4 and Meson 1.12.1), and the existing Mesa LLVM
path already includes elfutils. Six pinned Rust sources are added as
unpack-only device packages. Each source URL, filename and SHA256
matches the corresponding Mesa 26.3.2 wrap exactly. They are staged in
Meson's packagecache with a checksum check so LibreELEC can retain
--wrap-mode=nodownload. No runtime Rust crate package is selected.

The Mesa-specific additional cross/native files distinguish target Rust
code from native proc macros, using the existing LE compiler and Rust
target. No global Meson compiler configuration changes are made.

## Verification and next gate

Fixture tests passed for profile isolation, expected package dependencies,
the checksum-fail path, cache seeding and cross/native machine file
generation. Exact recipe metadata was compared with the six upstream
wraps. No real crate downloads, Rust compilation, Mesa target build or
GPU execution occurred in this preflight; additional build-time
dependencies could still be identified by the target build.

From the configured build container at the repository root, preflight
the Mesa package with BUILD_SUFFIX=ion-vulkan-nvk, PROJECT=Generic,
DEVICE=ION-legacy and ARCH=x86_64. Use the normal project logging,
maximum safe concurrency and check free disk space before building.
Do not start multiple full suffix builds unless storage permits.
Preserve the known-good image and the existing normal build tree.

Validate actual NVIDIA PCI GPUs with the correct kernel driver, firmware,
Vulkan device, X11 OpenGL renderer and real hardware video decoding.
NVK/Zink rendering is not proof of video decoding. Do not select or force
Zink globally, disable security features, or disturb ION 340 or Ryzen
Mesa dispatch. Promote new drivers to the normal universal image only
after successful target build and hardware regression tests.
