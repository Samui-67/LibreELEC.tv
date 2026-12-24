# U382 – Reuse standalone YBLOD Kodi fixes

Source: https://github.com/dangerouslaser/libreelec-yblod/tree/yblod-0.6.1/yblod/patches/kodi

Original Git-format patches by Bryan Hoban are preserved without changes,
including descriptions and credits. The HDR mastering-luminance fix also
credits CroqueMr's CB1 approach. These are standalone Kodi corrections,
not the YBLOD Dolby Vision integration.

| Patch | Purpose |
| --- | --- |
| 9903 | Retry the audio sink after a failed initialization / HDMI display reset |
| 9906 | Derive VAAPI surface format from the decoded software pixel format |
| 9907 | Continue draining a hardware decoder after a consumed frame |
| 9910 | Compare mastering luminance rational values rather than representation |

## Preflight

The ION recipe pins Kodi 4c614489bb7ca6ac0bce113b105bd617c8e0810f.
Retrieved the affected source files from that exact xbmc/xbmc commit.
Inspected the 47 existing top-level package, Generic project, and ION
device Kodi patches for changes to those files. Applied the relevant
existing MVC-decoder and VDPAU-lifetime changes to the FFmpeg codec source
first, then each original YBLOD patch in order with GNU patch --fuzz=0.
All applied; offsets were reported but no fuzz was needed. This is a
source-level preflight, not a Kodi compile or playback test.

The original X11/GBM OpenGL build, NVIDIA 340/580, AMD/Intel drivers,
VDPAU/VAAPI selection, Flatpak environment and add-on repositories
are unchanged. No Dolby Vision engine, global runtime variables, skin,
or unrelated YBLOD components are imported.

## Acceptance

- ION 330: H.264 and MPEG-2 VDPAU including end of stream, Blu-ray/DVD
  playback and chapter transitions; HDMI audio and Flatpak return.
- Ryzen 2400G and Intel: VAAPI 8/10-bit streams, especially live TV;
  check correct decoder, output format, frames dropped, HDR stream
  continuity and HDMI audio following refresh-rate changes.
- MVC and Blu-ray seamless playitem transition regression.
- Check fresh Kodi startup and existing settings. Keep the known-good
  image until these regressions are tested.

Further YBLOD candidates: 9909 Hable tone mapping default also applied
during preflight but is intentionally not imported, since this would
change defaults for new profiles. Live audio passthrough (9904), live-TV
startup/preroll (9908), and VRR (9990) require independent ION/PVR and
display regression checks. Full Dolby Vision requires a separately
validated GBM/GLES pipeline, matching FFmpeg/Kodi/kernel components
and preserved source notices.
