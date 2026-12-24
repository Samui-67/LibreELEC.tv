# U375 — historical LibreELEC X11 graphics audit

Date: 2026-12-20. Baseline: 6b34528169f1f67a12c8a7be4f89635bf935784b. U374 is a separate
running image build. No changes to its local tree or to the default image selection.

## ATI / AMD X11 driver

LibreELEC's [8.2](https://github.com/LibreELEC/LibreELEC.tv/blob/libreelec-8.2/packages/x11/driver/xf86-video-ati/package.mk),
[9.2](https://github.com/LibreELEC/LibreELEC.tv/blob/libreelec-9.2/packages/x11/driver/xf86-video-ati/package.mk),
[10](https://github.com/LibreELEC/LibreELEC.tv/blob/libreelec-10.0/packages/x11/driver/xf86-video-ati/package.mk)
and [12](https://github.com/LibreELEC/LibreELEC.tv/blob/libreelec-12.0/packages/x11/driver/xf86-video-ati/package.mk)
branches carried xf86-video-ati versions 7.8.0, 19.0.1, 19.1.0 and 22.0.0.
Upstream commit [7dedee0](https://github.com/LibreELEC/LibreELEC.tv/commit/7dedee0f7c4c6dba53fdf606f362051df1b8f227)
by heitbaum on 2024-11-30 removed this DDX, its config and the default
r300/r600 selection from the X11 device. Our device restores the Mesa
r300/r600 selection, but not the historical Radeon-specific Xorg DDX.
The generic modesetting route is retained.

Upstream commit [f1d35b7](https://github.com/LibreELEC/LibreELEC.tv/commit/f1d35b7df6a9d576c3f7003210fbbb4e8406c36a)
by lrusak records the historical DRI2/EXA versus DRI3/glamor choice.
This is a candidate for legacy hardware that fails the generic path;
the old config comments do not establish the default behavior of every
new DDX release. Do not force EXA/DRI2 globally.

Restore the two original LE12 package files with copyright and archive
hash intact. Only switch the download URL to HTTPS and mark the recipe
unselected. Current `config/graphic` does not add the ati Xorg driver,
and `packages/virtual/x11/package.mk` selects drivers based on
XORG_DRIVERS. No change to either of those files, kernel or default runtime.
The official archive still lists xf86-video-ati-22.0.0.tar.xz.
Host syntax check: ATI_RECIPE_SYNTAX=PASS; package compile not performed.

After U374 completes and the source is synchronized, test this recipe in
isolation with the existing ION Xorg 1.20.14 SDK. Verify module ABI,
dependencies and actual Xorg startup on a Radeon test machine before
considering installation/selection. Do not use ignoreABI for this driver.
The DDX does not supply missing Mesa R100/R200 rendering or new
hardware decoder capabilities. No physical validation is claimed.

## Intel X11 driver

[LibreELEC 2016 modesetting change](https://github.com/LibreELEC/LibreELEC.tv/commit/802317dd03c4a90c18cd12678129d6fdfda9e00f)
and [revert](https://github.com/LibreELEC/LibreELEC.tv/commit/7e3518f04e8deb878bc8760176c608128de022a3)
show the project has used both routes. Current [official Intel DDX recipe](https://github.com/LibreELEC/LibreELEC.tv/blob/master/packages/x11/driver/xf86-video-intel/package.mk)
pins 4a64400 and enables SNA, UXA, DRI2 and DRI3.
Our fork already contains that version and an SDK fix. Current LE
defaults that package to DRI2 unless Vulkan is enabled. Keep the existing
Intel driver and native modesetting route rather than globally forcing
one DDX, particularly on notebook/hybrid configurations.

## Vulkan and hybrid graphics

Official [Generic-legacy options](https://github.com/LibreELEC/LibreELEC.tv/blob/master/projects/Generic/devices/Generic-legacy/options)
disable Vulkan and native GLES, as does our X11 device. Generic GBM
uses GLES, but likewise disables Vulkan. Hades Generic also disables
Vulkan. The existing LibreELEC Vulkan loader/tools recipes already have
X11 XCB/Xlib support. The Mesa recipe can select Vulkan via existing
VULKAN_SUPPORT and VULKAN_DRIVERS_MESA; config/graphic currently maps
iris to intel and radeonsi to amd. Those options are not active here.
Investigate an isolated Vulkan/GLES build before changing default
settings, including historical Intel HASVK, native Mesa NVK/Zink
requirements, ION library isolation and DRI3 implications.
[Mesa NVK](https://docs.mesa3d.org/drivers/nvk.html) and
[RADV](https://docs.mesa3d.org/drivers/radv.html) document hardware-specific
capabilities. GCN 1/2 RADV needs amdgpu rather than radeon.
Do not globally force amdgpu or claim a Vulkan benefit for an old
GPU without support. Flatpak runtimes are an independent GPU/API path.

Existing U366 opt-in Mesa PRIME enables native Xorg secondary GPU
discovery. U373 tests VAAPI per DRM node. Retain the single-GPU default
and NVIDIA family isolation. For hardware using multiple displays,
test Xorg providers, native per-application DRI_PRIME and panel/port routing
before broadening automatic selection.

Status: historical upstream recipe restored but unselected; no build,
runtime, image or hardware approval. Kernel 6 reference unchanged.
