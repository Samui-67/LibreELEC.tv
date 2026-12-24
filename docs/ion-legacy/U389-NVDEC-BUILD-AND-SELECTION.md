# U389 – NVDEC build and isolated image selection

## Evidence (20 December 2026)

- U388-NVDEC-Build-20261220-185826.log; user-provided build log.
- Tested commit: `723dd48ba0da4667fbe30e5ce91fac5269775dc1`.
- Standard Generic/ION-legacy/x86_64 build; 16 threads, performance profile.
- Upstream LibreELEC package nvidia-vaapi-driver 0.0.19; see U380 for provenance.
- Source checksum matched recipe; all 18 compilation/link steps completed.
- NVDEC staging isolation and probe isolation tests passed.
- x86-64 ELF shared object: 165 KiB (rounded), SHA256
  `733b0716e45e103cae72e94cbc2c8188ca467a51520249a8415454330a9f3a4e`.
- Staged path: `usr/lib/ion-legacy/nvidia-vaapi/nvidia_drv_video.so`.
- Global staged `usr/lib/dri/nvidia_drv_video.so` absent.
- ELF NEEDED: libm.so.6, libEGL.so.1, libgstcodecparsers-1.0.so.0, libc.so.6.
- NVDEC_BUILD=PASS; NVDEC_ISOLATION=PASS; EXIT_CODE=0.

## Change

Commit `d9cd5b1c9216304283eb823a2e7bbff77b8c926b` adds the compiled
package to ION-legacy ADDITIONAL_PACKAGES. Upstream dependency installation
is retained. The private library path and U380's strictly scoped diagnostic
remain unchanged. This supersedes U380's unselected-package status.
No default decoder, global libva environment, X11 or Flatpak selection change.
The Kernel 6 reference is not modified.

## Remaining verification

- Full image build and actual image contents, including ELF dependencies.
- On matching NVIDIA 580 hardware, check DRM render node, private CUDA and
  CUVID libraries, isolated VA-API decoder profiles and real playback.
- Kodi/Flatpak integration and actual acceleration are not established by this
  package build; no automatic decoder activation is implied.
- Retest DVI/VGA/HDMI/DP/panels as available and prior ION 330 / Ryzen 2400G.
- GTX 750 Ti remains a separate unresolved Nouveau/display/decoder case.
- Retain the previous bootable image and Kernel 6 reference.
