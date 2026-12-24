# U452 — native HDR10 playback on AMD Raven Ridge

Date: 2026-12-22. Branch: ion-legacy-kernel7 only.

## Hardware and tested image

- HP EliteDesk 705, Ryzen 2400G / Radeon Vega 11 (PCI 1002:15dd), amdgpu.
- TCL HDR-capable TV on HDMI-A-1; valid 256-byte EDID with BT.2020 and HDR
  static metadata support.
- U440 image BUILD_ID `a531373ae33c54fa760abf70bd2b6b6ef3b7a4f2`;
  Linux 7.4.0-rc6, Kodi OpenGL, Mesa radeonsi.
- U447–U451: DRM exposes HDR_OUTPUT_METADATA, HEVC Main10 VA-API VLD and
  10-bit framebuffer formats; the X11 backend does not implement native HDR
  signaling. U448's initial direct-display test was rejected because DISPLAY
  remained set. U449 succeeded after unsetting DISPLAY and WAYLAND_DISPLAY
  after sourcing the shell profile. U451 measured X11 after timed rollback,
  not the GBM test.

## Physical playback acceptance (U452)

On the existing image, temporarily stop Xorg, select Kodi's already-built
`--windowing=gbm` OpenGL backend and leave the Mesa VA-API path unchanged.
The test records the following simultaneous results during UHD Blu-ray playback:

- Kodi uses GBM/atomic DRM; HEVC Main10, 3840x2160 at 23.98 fps,
  BT.2020 / SMPTE ST 2084 (PQ) source.
- Decoder selection: `ff-hevc-vaapi`.
- OpenGL renderer reports `HDR passthrough: on`.
- HDMI connector colorspace: BT2020_RGB; HDR_OUTPUT_METADATA contains a
  nonzero static metadata blob with EOTF 2 (PQ).
- Active DRM mode: 3840x2160 at 23.976 Hz; active Kodi framebuffer:
  AR30 (10-bit RGB).
- TV explicitly displays HDR10, as confirmed by the tester.
- U452-HDR-Abnahme-20261222-104119.log SHA256:
  `21c8862a779810db674e661ade8718f941d196d8daa7044d4d568fc11c3b4c6b`.

Native HDR10 output and hardware-assisted HEVC Main10 playback are
confirmed on this AMD/HDMI configuration. The DRM state reports
output_bpc=0, so actual HDMI link bit depth is not independently established.
The disc includes a Dolby Vision stream; this test establishes HDR10 only,
not Dolby Vision, HDR10+, HLG, or other GPU/connector combinations.

## Integration boundary

No new kernel, graphics driver, Vulkan package, permanent configuration,
or runtime code was required for the test. X11 remains the normal image
backend; the test uses runtime-only service overrides and a timed rollback.
A reboot also removes those overrides.

Before enabling GBM persistently, preserve X11 for legacy NVIDIA/ION and
the existing X11 Flatpak launchers; validate graphics selection, application
handoff, audio, input (including the X11-specific keyboard-layout helper),
and fallback to X11. Do not mark the universal integration complete yet.
