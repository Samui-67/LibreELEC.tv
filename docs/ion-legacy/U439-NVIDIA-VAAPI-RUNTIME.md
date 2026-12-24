# U439 — minimal NVIDIA VA-API runtime dependency fix

Date: 2026-12-21. Branch: ion-legacy-kernel7 only.

## Hardware evidence (U437)

ASUS GTX 750 Ti (GM107), kernel 7.4.0-rc6, U436 experimental
proprietary module set. Driver 580.196.11 loaded all four modules.
DVI-D-1 has a valid 128-byte EDID; Xorg runs at native 1680x1050.
Direct GL rendering reports NVIDIA GeForce GTX 750 Ti and OpenGL 4.6.
NVIDIA-SMI reports Xorg and Kodi as GPU processes. The VDPAU capability
query succeeds and reports MPEG-1/2, H.264, VC-1 and MPEG-4 profiles.
HEVC, VP9 and AV1 are not advertised. Kodi is active. The filtered boot
log contains normal proprietary module taint messages but no Xid, Oops
or BUG evidence. Actual decoded playback and broader GPU regressions
still require testing; successful capability queries alone do not prove
playback or correct kernel mitigations.

The VA-API query fails to dlopen the selected NVIDIA NVDEC bridge:
`libgstvideo-1.0.so.0` is missing. In the U438 build-host readelf
output, that library directly requires `libgstallocators-1.0.so.0`,
GStreamer core/base, GLib/GObject, libm and libc. Core/base are already
retained by the existing GStreamer recipe; the gst-plugins-base recipe
removed its entire runtime installation. U438's SSH test did not run
because the test PC was powered off.

## Minimal packaging correction

Retain only the versioned runtime libraries and SONAME symlinks for
libgstvideo and libgstallocators when DEVICE=ION-legacy. No GStreamer
plugins, tools, development files, new packages or Vulkan are added.
Generic and other devices retain the original removal logic. Existing
NVIDIA, AMD, Intel, kernel configuration and GPU selection are unchanged.

The stage fixture checks both required SONAMEs resolve, unrelated
runtime content is removed, a missing dependency is rejected and
Generic still removes its complete staging directory.

## Build and runtime verification (U440–U442)

- U440, 2026-12-21: incremental image build succeeded with the explicit
  NVIDIA 580 test flag. The final SYSTEM contains resolving SONAMEs for
  libgstvideo, libgstallocators and libgstcodecparsers, the private NVDEC
  VA-API bridge and the exact ASUS-only test marker. KERNEL and SYSTEM
  copies compare byte-for-byte with the target artifacts.
  Image: `LibreELEC-ION-legacy.x86_64-13.0-devel-20261221202147-a531373`.
  KERNEL SHA256: `ec36aecd97742cad7892c08ec2912320ce0839341b71beec9995d7d9d01179ff`.
  SYSTEM SHA256: `3ddb568536f0506d72589d4e27e1af5ccfb65869715313c1a678eb7c8722fb80`.
- U441: local and remote HEAD both
  `a531373ae33c54fa760abf70bd2b6b6ef3b7a4f2`; worktree clean
  before this documentation update.
- U442: physical ASUS GTX 750 Ti booted the exact U440 BUILD_ID above,
  Linux 7.4.0-rc6 and 580.196.11 proprietary test variant. DVI EDID
  valid (128 bytes), native 1680x1050; direct OpenGL 4.6 reports the
  NVIDIA GTX 750 Ti, not a software renderer. VDPAU capability query
  succeeds as in U437. VA-API now initializes successfully:
  `va_openDriver() returns 0`, driver `VA-API NVDEC driver [direct backend]`.
  Advertised VLD profiles: MPEG-2 Simple/Main, VC-1 Simple/Main/Advanced,
  H.264 Main/High/Constrained Baseline, JPEG Baseline. These are advertised
  capabilities, not a claim of decoded playback for every profile.
  Kodi is active and visible in NVIDIA-SMI as C+G; the filtered kernel
  log contains the normal NVRM load message and no reported Xid/Oops/BUG.

## Acceptance status

The missing-library defect is resolved on the physical test GPU. Build,
image staging, driver loading, monitor detection, GLX and VA-API/VDPAU
initialization are verified. No actual decoder-selection log entry or
video-decoder utilization sample was present in U442; sustained Kodi
hardware-decoded playback remains a separate acceptance test. RetroArch
integration, HDMI/DP/VGA paths, other GPUs and the known proprietary
objtool warning risk are not newly validated by this DVI boot. Keep the
proprietary test opt-in and retain the known-good image. No runtime code
or kernel changes are made by this documentation update.
