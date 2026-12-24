# Display connector extension — U366 (2026-12-20)

Branch: ion-legacy-kernel7 only. Baseline: 05c8fdfdf61b8c49021e4933e981dbbe93513402.
The kernel 6.6 reference and existing images are not changed.

## Evidence and upstream precedents

U364: ASUS P7Q57-M DO, GeForce GTX 750 Ti (GM107, PCI 10de:1380).
Nouveau binds, Xorg modesetting/glamor initializes NV117 and Kodi reaches its
main loop. SSH works. DVI and HDMI DDC detect attempts report missing EDID;
Xorg reports all connectors disconnected. No display output or hardware video
decoding was verified. U365 connector-level hardware evidence is pending.

Official LibreELEC precedents:
- [EDID documentation](https://wiki.libreelec.tv/configuration/edid) and
  [getedid](https://github.com/LibreELEC/LibreELEC.tv/blob/libreelec-12.0/packages/sysutils/busybox/scripts/getedid):
  capture EDID and provide explicit firmware/Xorg override. The LE 9.2, 10,
  11 and 12 scripts share Git blob 4cf91b2435f88869fddef37185183b0bfd9f5379.
  The fork already has the newer equivalent; it classified NVIDIA by PCI
  vendor, not the live driver. Chewitt's Nouveau branch also retains this
  vendor classification.
- [Laptop displays](https://wiki.libreelec.tv/hardware/intel-x86-64-generic/laptops):
  use native DRM connector status and per-connector video= settings.
- [Linux EDID firmware override](https://docs.kernel.org/admin-guide/edid.html);
  CONFIG_DRM_LOAD_EDID_FIRMWARE is already enabled.
- [Linux DRM connector status implementation](https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/drm_sysfs.c):
  detect/on/on-digital are existing kernel mechanisms.
- [Xorg AutoAddGPU](https://manpages.debian.org/bullseye/xserver-xorg-core/xorg.conf.5.en.html):
  use native Xorg GPU discovery/RandR rather than an independent GPU loader.
- [Linux Type-C UCSI](https://github.com/torvalds/linux/blob/master/drivers/usb/typec/ucsi/Kconfig)
  and [Type-C alternate modes](https://docs.kernel.org/driver-api/usb/typec_bus.html).
  UCSI and Type-C DP Alt Mode were disabled in the inspected LE 10/11/12
  Generic kernel configurations and the kernel7 profile.

## Changes and boundaries

1. Extend existing getedid: recognize the validated ION Xorg runtime
   selection. Do not send Nouveau to the proprietary NVIDIA EDID workflow.
   Do not use the legacy global override for multi-GPU configurations.
   Non-ION devices retain the original dispatch.
2. Native DRM connector diagnostics: getedid inspect identifies all DRM
   connector names, owning PCI GPU, status, EDID validity, available modes,
   and backlight/Type-C/Thunderbolt class entries. VGA, DVI, HDMI, DP,
   eDP and LVDS are not hard-coded discovery exclusions. Proprietary
   legacy drivers without DRM connectors still require their existing Xorg path.
   getedid capture cardN-CONNECTOR saves a valid connected EDID only,
   keyed by PCI and connector plus its SHA256; does not apply or overwrite
   it. EDID can contain display serial information: keep captures private.
   The new display-edid helper supports explicit reprobe and temporary
   force for a named external connector where no connected output is
   reported. It never forces internal panels or guesses a modeline/EDID.
   A reprobe restores automatic detection. A kernel force request is not
   proof of physical output; assess the actual XRandR modes before changing
   the display mode. No automatic boot/storage rewrite.
3. Opt-in ion.mesa_prime=1 makes the transient Xorg configuration permit
   native secondary GPU discovery only when multiple GPUs are already bound
   to recognized Mesa drivers, early family is none/Nouveau, and no
   proprietary NVIDIA module or explicit custom Xorg layout is present.
   Without this option the existing AutoAddGPU=false configuration stays
   unchanged. The actual RandR provider routing, display hotplug, lid,
   docking and secondary output activation still need real hybrid hardware;
   no automatic provider-binding behavior is claimed for Xorg 1.20.14.
4. Prepare modular upstream USB Type-C UCSI/ACPI, DisplayPort Alt Mode,
   Thunderbolt Alt Mode and USB role switch Kconfig selections. This is
   a source configuration candidate, not an olddefconfig/build result.
   Existing USB4 support is retained. Physical USB-C ports must support
   DP Alt Mode and the applicable controller/mux/firmware; USB display
   adapters (DisplayLink), docking protocols and vendor-specific platform
   drivers are separate validation targets.

Existing single-GPU paths, protected NVIDIA 340/580 family activation,
Kodi/FFmpeg and the Mesa recipe are not changed. Mesa 26.3.2 already
enables Gallium VA-API for this image's AMD driver selection; do not
attempt to reinstall the removed Mesa VDPAU state tracker or mix unrelated
binary backends. GM107 video decoding and firmware availability must be
verified separately using the actual VA-API capabilities and playback.
NVIDIA's open kernel modules require Turing or newer, not GM107.

## Validation

Host fixture log U366-display-preparation.log (exit 0):
- DISPLAY_EDID_FIXTURES=PASS (valid/invalid EDID, explicit external force,
  reprobe, no overwrites, reject internal force, unsafe paths and competing
  connected outputs; synthetic sysfs, no physical connector).
- GETEDID_ION_DISPATCH=PASS (Nouveau, AMD, Intel, NVIDIA 340 and 580;
  Nouveau and mixed-GPU legacy override rejected).
- MULTIGPU_CONFIG_TESTS=PASS, MESA_PRIME_GENERATOR=PASS,
  GPU_CONNECTOR_TESTS=PASS.
- XORG_RETRY_AND_RESTART=PASS, XORG_CONCURRENT_START=PASS, PRIME_GUARD=PASS
  for enabled/disabled/unknown-secondary fixtures.
- Shell syntax checks passed.

No kernel build, Kconfig dependency resolution, actual X server start,
GPU module change, connector mode set or hardware test was performed.
Before release: confirm effective kernel configuration after olddefconfig,
build a separate image, test ION/Ryzen regression, then U365/GTX 750 Ti DVI
and HDMI, followed by Intel/AMD/Nouveau and mixed laptop eDP/LVDS, DP,
VGA, USB-C and dock tests. Do not apply a shared EDID override to a
portable installation across unrelated systems.
