# U378/U379 — Radeon DDX build evidence and guarded inclusion

Date: 2026-12-20. U378 source b2578f9ba823586d4cde12a05351d51e8c71fcf9.
U377 synchronization passed with no local-only commits.
Evidence: U378-ATI-Radeon-20261220-182033.log (user supplied output).
LibreELEC12 xf86-video-ati 22.0.0 download matched the original pinned
SHA256; Xorg SDK, glamor and DRI3 checks passed. Both ati_drv.so and
radeon_drv.so were built as x86-64 ELF shared objects. ATI_BUILD=PASS,
EXIT_CODE=0; normal autotools/compiler warnings were reported.
The package linked against the existing ION Xorg 1.20.14 SDK. Actual
Xorg ABI load and physical output are not yet proven.

U379 adds the existing package to ION-legacy's image dependencies.
Only on ION, stage its two driver modules under
/usr/lib/ion-legacy/radeon-ddx/drivers, remove the upstream global
10-radeon.conf and keep the original LibreELEC configuration as a
reference under /usr/share/ion-legacy/radeon-ddx. This prevents a new
global Driver match from changing the current Intel/NVIDIA/AMDGPU path.
Other devices retain the original package install behavior.
The existing Xorg selector accepts the explicit boot option
ion.radeon_ddx=1 only for one native radeon GPU, no proprietary NVIDIA
module, no custom Xorg layout, and a present private module.
The generated native Xorg Files/ModulePath section exposes the private
module plus the normal module directory. No ignoreABI.
The regular modesetting path, Ryzen amdgpu and ION NVIDIA stay unchanged.
Mixed GPU systems retain the U376 native Mesa PRIME logic.

Source fixtures: RADEON_DDX_PACKAGE_ISOLATION=PASS,
RADEON_DDX_GENERATOR=PASS, RADEON_DDX_GUARD=PASS.
Existing Xorg retry/restart/PRIME and connector fixtures passed.
These tests use fake files, not hardware. The modified package staging
and image inclusion still need a real incremental build and U374
ION/Ryzen regression comparison.

A separate follow-up fixes U376's automatic detection gate to exempt the
device's existing exact video=efifb:auto argument. Other video= and EDID
overrides still inhibit automatic retry; fixture tests cover the exception.
No change to the actual boot arguments or forced EDID.

Before making Radeon DDX the default for any PCI family, validate its
physical output and acceleration with the appropriate Radeon hardware.
Keep existing verified images. No activation of proprietary 580 or
global Vulkan/GLES change. Kernel 6 remains untouched.
