# U459 — physical HDR10 / Flatpak handoff acceptance

Date: 2026-12-22. Branch: ion-legacy-kernel7 only.

## U458 physical runtime result

HP EliteDesk 705, Ryzen 2400G / Radeon Vega 11, TCL HDR-capable HDMI TV.
U454 image at 3fa901c4fc9b1e15003c2ec87be4f56648a75c76 with the
transactional ExternalHelper revision-21 update (U456) and runtime-only
validated-driver modetest correction (U457). Both fixes are committed.

- 11:10:02: Kodi releases Xorg and starts native OpenGL/GBM.
- 11:11:06–11:11:21: RetroArch selects Mesa GL, Kodi stops, Xorg and Fluxbox
  start, the managed HDMI ALSA sink is opened, RetroArch exits with status 0.
  Kodi releases Xorg and resumes native GBM at 11:11:22.
- 11:11:32–11:11:54: VacuumTube uses the same X11 handoff and private
  browser session, exits with status 0, and Kodi returns to GBM at 11:11:55.
- 11:12:00: HEVC playback resumes; the connected HDMI port advertises
  BT2020_RGB and has the same nonzero PQ HDR static metadata blob as U452.
  Mesa VA-API initializes successfully after both external sessions.
- U452 independently establishes active HEVC Main10 VA-API decoder
  selection, 10-bit framebuffer and the TV's HDR10 indication.
- U458-HDR-Flatpak-Abnahme-20261222-111334.log SHA256:
  `3829d23d06b3af1a2a564f8bbc61c21d5c3c7cf113a1d46e58c70ad05049b3bc`.

RetroArch reported nonfatal optional portal and ALSA sequencer messages;
it exited successfully. The tester confirmed menu sounds work normally
with BGM enabled. No audio driver, BGM preference or Flatpak settings
are changed by this integration.

## Automatic mode

Promote the tested HDR handoff to automatic selection by default.
Retain existing strict hardware/EDID/DRM eligibility checks and X11 recovery.
The old test marker `/storage/.config/ion-hdr-auto` is no longer needed.
An explicit `ion.hdr=0` kernel argument or
`/storage/.config/ion-hdr-disable` keeps X11. Ambiguous/multi-GPU layouts,
non-HDR displays, custom output overrides, legacy NVIDIA/ION, or unverified
ExternalHelper installations stay on X11. Native Kodi failure latches
X11 until the next boot.

No kernel, GPU driver, Vulkan package or extra desktop stack is introduced.
Only the Ryzen 2400G HDMI configuration is confirmed with native HDR10
and external-app return. Intel/NVIDIA/other AMD HDR paths are candidates
based on their actual capabilities, not claimed hardware-tested.
A final image build and boot without runtime overrides remain required.
