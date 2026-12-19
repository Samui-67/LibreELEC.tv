# U179b – CB1 MVC decoder integration

- Branch: `ion-legacy-kernel7` (Kernel 6.6 reference untouched).
- Symptom/goal: add H.264 MVC decoder support to the universal LibreELEC 13 / Kodi 22 image.
- Provenance: pinned `sources/CB1`, `projects/Generic/patches/ffmpeg/ffmpeg-9910-mvc.patch`.
- Source SHA256: `58886cc463a811a226024da50e5014dd561f79230d6fa9dd9b94b6e84acce5e6`.
- Change: copy the upstream CB1 MVC patch into `projects/Generic/patches/ffmpeg/ffmpeg-9910-cb1-mvc.patch`.
- Preflight: `patch --batch --forward --dry-run -p1` on unpacked FFmpeg 9.0.3 passed (U178b/U179b).
- Build/runtime status: NOT YET TESTED. A successful dry-run is not a successful build or playback test.
- Scope: FFmpeg patch only; no NVIDIA 340, VDPAU, kernel, Kodi or GPU switching changes.
- Follow-up: build FFmpeg, verify MVC playback and regressions on Ryzen and ION.
