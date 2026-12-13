# Nouveau-Legacy experimental integration — 6.6.71

This separate development branch starts at ION Legacy commit `b3f7ae452377c74bf40706ee366d0d6ea9f5c317`.
It adds a new device, `Nouveau-Legacy`, without replacing the existing
`ION-legacy` NVIDIA 340.108 device. The original working branches are not
changed by this experiment.

**Status: source integration candidate only. No successful build, boot,
graphics acceleration, audio or application test is claimed.**

## Source and attribution

The device configuration and package recipes are based on Christian Hewitt's
[Nouveau branch at 21a7143e969ecd54f3535325f5e8680888607f7c](https://github.com/chewitt/LibreELEC.tv/tree/21a7143e969ecd54f3535325f5e8680888607f7c).
Original package copyright and license headers are retained.

- Device options: original blob `31daef63bc7208c7f6ebb6b20c6119e54c7defc2`;
  local x86-64, repository and swap options added.
- Mesa: original recipe blob `f74b17d48e862ec1aedae0ad5af1208007d275c1`,
  pinned to 25.0.3 to retain Gallium VDPAU; GLVND enabled for the current
  Xorg client library setup. This older Mesa release and newer dependencies
  have not been built together here.
- xf86-video-nouveau: original recipe blob
  `aad002ad97814d44b5c83188e3e13f388d21a89b`, source revision
  `8bf766606f1502fa481f1103ff704cc9dd13c337`.
- Kernel configuration: copied from the corresponding ION Legacy kernel
  reference, with DRM_NOUVEAU=m. Actual resolved Kconfig remains to be checked.
- Graphics selection: Nouveau Gallium, Xorg DDX, composite and VDPAU support;
  libdrm Nouveau target enabled. New device-specific udev rule selects
  the Mesa Xorg path.
- Kernel recipe: existing 6.6.71 pin extended to the new device;
  glibc minimum kernel and swap stamp settings extended. The generic firmware
  handling remains in place and requires validation.

## HDMI audio patch

[Original patch](bugzilla-307360.patch) is stored byte-for-byte unchanged
(blob `50ca009406a0110dbdd92caf9423b55158e7f307`) from
[Hewitt's audio commit](https://github.com/chewitt/LibreELEC.tv/commit/21a7143e969ecd54f3535325f5e8680888607f7c).
It is deliberately outside active kernel patch directories.

Source examined: [6.6.71 disp.c](https://github.com/gregkh/linux/blob/v6.6.71/drivers/gpu/drm/nouveau/dispnv50/disp.c).

The Linux 6.6.71 source already initializes `u8 scdc = 0` and uses `nvif_outp_acquire_tmds(..., scdc, hda)`. The later patch targets a different HDMI API, so it is not applied.

## Intended build entry point

After a fresh checkout of `ion-legacy-nouveau` with standard LibreELEC build
dependencies, the candidate device uses the normal build entry point:

```bash
PROJECT=Generic DEVICE=Nouveau-Legacy ARCH=x86_64 make image
```

This command has not yet been executed for this device. No production image
or public binary release is provided. Do not treat this branch as a
replacement for an existing installation. First validate package discovery,
Mesa/libdrm/Xorg build compatibility, firmware availability and licensing,
resolved kernel configuration, absence of the proprietary NVIDIA module in
the resulting image, boot, Xorg/GLX, VDPAU, HDMI audio and shutdown. The
ION-specific Flatpak starter integration and its application/session
behavior are not ported to this separate device yet.

The purpose is to investigate an open-source graphics alternative while
preserving both tested proprietary-driver configurations. No claim is
made that Nouveau can currently match their performance or video decoding.
