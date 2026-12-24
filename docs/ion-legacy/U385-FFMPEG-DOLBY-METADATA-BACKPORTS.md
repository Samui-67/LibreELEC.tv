# U385 – Independent Dolby Vision input/parser backports

Source: https://github.com/dangerouslaser/libreelec-yblod/tree/yblod-0.6.1/yblod-engine/patches/ffmpeg

The branch pins FFmpeg 9.0.3. Two independent fixes from the YBLOD
patch series apply to this version without the YBLOD Vulkan engine.

- ffmpeg-9901: recognizes AV1-based Dolby Vision MP4 sample entry dav1
  as AV1; original YBLOD patch by Bryan Hoban.
- ffmpeg-9902: handles the extra byte of alignment padding before the
  Dolby Vision RPU CRC/terminator; upstream FFmpeg commit
  5e95a3ddfbdb68e81bbe58db10c75961566c7c02 by Kacper Michajłow,
  backported in YBLOD and CroqueMr's CB1.

Both original patches, authors, descriptions and credit are retained
without changes. They are scoped to the ION device, after the existing
Generic CB1 MVC patch. Remove when the corresponding FFmpeg release
already contains the fixes.

## Verification

Retrieved libavformat/isom_tags.c and libavcodec/dovi_rpudec.c from
FFmpeg n9.0.3, source blobs c0c239d3934852cd0e9504f99f6b415b9d8729fb
and 00005049be17fe03ea400973c78a04302849c93f. Inspected existing
LibreELEC postproc/libreelec patches and the Generic CB1 MVC patch:
none touch these two files. Both backports applied with GNU patch
--fuzz=0 (the RPU patch had an 11-line offset); reversing them restored
the exact original blobs. No full FFmpeg build or playback test yet.

The patch to enlarge the public AVDOVIDmData struct (YBLOD 9900) is
deliberately not imported on its own. It changes ABI/layout and needs a
matching FFmpeg/Kodi/engine build and compatibility audit, including
binary add-ons. The two imported patches do not change that layout.

This improves media recognition and metadata parsing; it does not
enable HDR signaling, Dolby Vision output, hardware AV1 decoding on
unsupported GPUs, or the GBM/GLES engine. Existing MVC, VDPAU, VAAPI,
X11 paths and package selection are unchanged. Regressions to validate:
ordinary H.264/HEVC playback, 3D MVC discs, AV1 on capable hardware,
Dolby Vision RPU parsing, and non-DV playback.
