# U381 – Intel Iris shared buffer backports

## Source and compatibility

YBLOD 0.6.1 (dangerouslaser/libreelec-yblod) identified a Mesa 26.3
shared-buffer tiling regression. Its 2026-12-18 resync carries four
Mesa upstream commits marked for stable backport. The ION branch uses
the same Mesa 26.3.2 release. These changes apply to the Iris Gallium
driver, independently of YBLOD's GBM-only Dolby Vision adapter.

Source: https://github.com/dangerouslaser/libreelec-yblod/tree/yblod-0.6.1/yblod/patches/mesa

| Upstream commit | Scope |
| --- | --- |
| 96f6be46e824 | Initialize the exported DRM modifier |
| edfc63e7283f | Correct the invalid-tiling assertion |
| a2dd41eb6fde | Exclude unsupported tiling for shared resources |
| c6351feafe91 | Map Yf tiling to its DRM modifier |

Original Git-format patches, authors, descriptions, review and attribution
are preserved byte-for-byte, in the ION device patch directory only.
The build system's scripts/unpack explicitly consumes this directory.
Remove these backports when the corresponding Mesa stable release includes them.

## Verification

Source-level preflight: retrieved iris_resource.c from the Mesa 26.3.2
tag (chaotic-cx/mesa-mirror; Git blob
35ed9148b16f4b1937dacc0ded00d483a095fe2f). All four patches applied in
order using GNU patch --fuzz=0 (line offsets 1–5, no fuzz). Reversal in
reverse order restored the exact source blob. Not a complete target compile.

The X11, NVIDIA 340/580, AMD, VAAPI/VDPAU selection and Kodi graphics
configuration are unchanged. Test actual Intel Iris GPU rendering and
buffer import after the target build. Regressions on ION/Ryzen still
require testing on the new image.

## Other YBLOD work

Standalone Kodi video-decoder, audio and HDR fixes are separate candidates.
Full Dolby Vision depends on the YBLOD engine, matching Kodi/FFmpeg
patches and patched DRM/KMS output (GBM/GLES), and is not included by
this commit. The current ION Kodi recipe uses X11 and GBM OpenGL,
not YBLOD's GBM/GLES design. No global service, runtime or driver override
has been imported. Preserve the source/credit/license notices of any
subsequent integration.
