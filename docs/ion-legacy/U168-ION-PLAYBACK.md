# U168 — ION physical playback validation (19 December 2026)

Scope: ion-legacy-kernel7, physical ASRock ION 330. Source image U161,
`5bb60c4970867298e90aaefbee5236f374e4443b`, Linux 7.4.0-rc6,
Kodi 22.0-RC2 (21.90.902), FFmpeg 9.0.3. The private U168 read-only
SSH collection completed with status 0. No new playback or hardware
changes were initiated by the collector.

## Observed results

- NVIDIA 340.108, NVIDIA ION renderer, OpenGL 3.3 and profile
  nvidia-340 are active.
- Three actual H.264 playback starts create a VDPAU context, output
  surface and mixer, initialize VDPAU/OpenGL interop, and explicitly
  select the VDPAU rendering method. Two are 1920×800 at 23.976 fps,
  one is 1280×720 at 50 fps. All reach the normal close sequence.
- Kodi selects HDMI 1920×1080 at 23.97 or 50 Hz according to the source;
  this verifies the media display mode, not the early boot splash.
  HDMI ALSA opens successfully and the MCP79 LPCM preference is logged.
- Three playback opens use the internal-volume mount path, confirming
  internal media access on the ION with this private image.
- Driver capability enumeration lists MPEG-1, MPEG-2, H.264 Main/High
  (level 4.1) and VC-1 profiles. These are capabilities, not playback
  tests of every listed codec. A separate 640×272 MPEG-4 Part 2
  playback uses a software decode/GL shader path; no VDPAU use is
  asserted for that format.
- Warning: `LinuxRendererGL::Configure: SetVideoOutput failed` appears
  with both VDPAU and the other GL playback path, followed by renderer
  selection. Buffer-wait warnings occur near close and at the start of
  the 720p50 stream; the latter also initially lacks H.264 extradata
  but successfully opens after the stream updates. No blanket
  error-free or sustained-performance claim is made.

Evidence: private U168 log (19 December), lines 232–234 (driver),
386–484 and 497–594 (internal-volume H.264 playback and VDPAU),
607–656 (MPEG-4 Part 2), 675–773 (720p50 stream and VDPAU).
Raw log, media paths, addresses and identifiers are not published.

## Open points

- User reports all Flatpak launchers working on ION following their
  add-on installation; the Kodi-only log does not independently
  prove hardware acceleration inside those applications.
- Same USB on Ryzen: external apps return to Kodi, cause not established.
  Inspect full external-session journal, not just Kodi's log.
- U164/U169 storage corrections are newer than the running U161
  image. Ryzen NVMe, general internal SATA and DVD/BD load/eject
  tests remain pending on the corrected image.

Documentation only; no runtime changes.
