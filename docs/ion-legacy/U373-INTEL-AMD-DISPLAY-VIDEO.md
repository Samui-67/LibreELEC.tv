# U373 — Intel and AMD display and video acceleration audit

Date: 2026-12-20. Baseline: d1e07f6ca19945af419d8bbfab9dc82087706935.
Scope: portable x86-64 image, including desktop, notebook and hybrid graphics.
Follow-up to U366/U369. Kernel 6.6 reference stays unchanged.

## Reuse the LibreELEC native paths

Compared the device configuration with [LibreELEC master](https://github.com/LibreELEC/LibreELEC.tv/blob/master/projects/Generic/linux/linux.x86_64.conf)
and [LE 12](https://github.com/LibreELEC/LibreELEC.tv/blob/libreelec-12.0/projects/Generic/linux/linux.x86_64.conf).
The ION device already enables i915, xe, radeon and amdgpu as modules,
including the applicable Intel display and AMD SI/CIK settings. The firmware
manifest includes i915, xe, radeon and amdgpu. Mesa includes i915, crocus,
iris, r300, r600 and radeonsi; the Intel VA drivers i965 (2.4.6) and
iHD (26.4.3) and Mesa VA drivers are selected. Kodi and FFmpeg enable VAAPI.
These are source/configuration findings, not new physical test results.

Preserve X11 modesetting, native DRM connector detection and the existing
ION driver selector. Do not introduce a universal LIBVA_DRIVER_NAME or
force a secondary GPU. [libva 2.24.1 DRM selection](https://github.com/intel/libva/blob/2.24.1/va/drm/va_drm_utils.c)
already maps i915 to iHD/i965, xe to iHD, radeon to r600/radeonsi and amdgpu
to radeonsi. [X11 selection](https://github.com/intel/libva/blob/2.24.1/va/x11/va_x11.c)
uses DRI3/DRI2. Explicit [vainfo DRM device selection](https://github.com/intel/libva-utils/blob/master/common/va_display_drm.c)
is useful for secondary cards without changing the boot policy.

## Generation coverage and limitations

| Family | Available path | Validation |
|---|---|---|
| Intel early GMA | i915 Mesa/kernel where supported | Render and actual decode untested |
| GMA 500/600/3600/3650 PowerVR | Not ordinary i915; GMA500 disabled in LE and device | No validated accelerated path |
| Intel legacy HD | crocus and i965 as applicable | Untested |
| Intel Broadwell and newer | iris/iHD as applicable, i915 or xe | Untested |
| Intel Arc / modern Xe | Xe or i915, iris/iHD as applicable | Untested |
| ATI R100/R200 | Historical classic Mesa, not present in current Mesa | No validated Kodi 22 path |
| ATI R300–R500 | radeon/r300 | Untested; do not assume video decode |
| AMD R600–Cayman | radeon/r600 | Untested; engine and firmware dependent |
| AMD GCN/Vega/RDNA/APUs | radeon or amdgpu/radeonsi | Ryzen 2400G user-reported working, UHD Blu-ray 2160/24 without HDR; others untested |

[Official Intel media-driver platforms](https://github.com/intel/media-driver)
and [legacy Intel VA driver](https://github.com/intel/intel-vaapi-driver)
describe hardware-dependent codec support. No assumption that every listed
device can decode H.264, HEVC, VP9, AV1, high bit depth or 4K.
LE 8–10 included the older R200 classic driver; current Mesa does not.
[Mesa Amber](https://docs.mesa3d.org/amber.html) is a possible historical
research path, not a proven Kodi 22 solution. Do not add a competing Mesa
installation or obsolete VDPAU state tracker without a separate build
and compatibility test.

## Connectors and testing

DRM EDID firmware override, HDMI/DP, relevant panel/backlight settings and
HDMI audio are present. U366 added USB-C alternate-mode settings and
explicit EDID/reprobe diagnostics. Native DP does not require the optional
DP AUX character device. LVDS/eDP, VGA, DVI, HDMI, DP, USB-C DP Alt Mode,
docks and hybrid routing must be tested on hardware; no generic forced
EDID or output selection. X11 is retained; HDR support is not established
by 2160/24 playback. [LibreELEC Generic documentation](https://wiki.libreelec.tv/hardware/intel-x86-64-generic).

## Diagnostic change

Add a manual `--gpu-only` mode to the existing diagnostic script. It
reports connector status, active X11 GL and video APIs and separately
queries each available DRM render node using native libva auto-selection,
with a bounded timeout. No service, kernel, firmware, Mesa, Kodi or boot
configuration changes; the default and playback-only modes are unchanged.
Synthetic shell test covers an i915 and an amdgpu node, invalid names,
non-character nodes, no render nodes and environment isolation. It does
not call actual hardware or validate codecs.

On a test image containing this change, via SSH:

```sh
LOG="/storage/U373-GPU-$(date +%Y%m%d-%H%M%S).log"
ion-legacy-diagnose.sh --gpu-only 2>&1 | tee "$LOG"
sync
wc -c "$LOG"
printf 'LOG: %s\n' "$LOG"
```

For each device record PCI ID, kernel driver, connector status/EDID,
X11 GL renderer (not llvmpipe), advertised decoder profiles, Kodi actual
decoder/frame counters and audio/Flatpak results. Confirm the real
playback path separately; API initialization alone is insufficient.
Do not interrupt U372 or resynchronize its source tree while it builds.
