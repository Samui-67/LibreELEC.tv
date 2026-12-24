# U471 — portable USB acceptance (U470 image)

Date: 2026-12-22. Build commit `fe648d6149db0d0a2a7a5d72dffb1db357250d05`.
Image: `LibreELEC-ION-legacy.x86_64-13.0-devel-20261222121156-fe648d6`.

## Build and automatic audio

U470 logged successful physical resolver probes on Ryzen 2400G for all
four managed applications using the live ELD/ALSA topology with an injected
bare sysdefault. The resolver chose the connected TCL TV PCM each time.
Regression tests for audio, HDR/GBM, X11 handoff, starter upgrade and
NVDEC staging passed. The final SYSTEM's external-session matched the
source; gzip integrity and KERNEL/SYSTEM/image copy checks passed.
Local and remote HEAD matched with a clean worktree. Docker was empty.

U470 log SHA256:
`693e5af279dd49de1be8903fdd651d73cf3e1e442540e575c6e031b1b70b7c1f`.

## Physical ION runtime

U471 confirms the U470 BUILD_ID, Linux 7.4.0-rc6, ASRock ION 330
(Atom 330, MCP79, C79 GPU 10de:087d, subsystem 1849:087d).
The NVIDIA 340.108 module is loaded, direct OpenGL rendering is Yes,
renderer ION/integrated/SSE2, OpenGL 3.3, and NVIDIA VDPAU 340.108
initializes. Advertised hardware decode includes MPEG-1, MPEG-2,
H.264 Main/High and selected VC-1 profiles, not HEVC, VP9 or AV1.
Kodi logs its native renderer and VDPAU context creation; sustained video
playback and per-app decoder utilization are separate tests.

HDMI-0 active at 1920x1080/60 Hz; hardware modules for SATA/AHCI, Ethernet,
USB, HDA audio and SMBus are loaded. The internal 1.8 T disk is mounted,
the optical device sr0 enumerates, and 1.6 GiB zram swap is active.

The Flatpak system installation contains all four apps, Mesa runtimes
and both NVIDIA GL extensions, 340-108 and 580-196-11. The current ION
session selects nvidia-340-108, not the 580 extension; portable runtime
coexistence is verified. RetroArch, Firefox and VacuumTube opened the
ION HDMI PCM and exited with status 0. Chrome is installed but its
U471 launch is not present in the journal. Core/game-specific and
browser video decoding performance are not established by this log.
The ION remains on X11, as intended.

No failed systemd units. USB descriptor timeout/enumeration errors on
ports 1-4 and 1-5 are logged; not attributed to a specific cause without
additional evidence. Optional portal/MIDI and Firefox namespace
messages do not prevent the three logged sessions from exiting normally.
The absent GBM marker and unavailable zramctl diagnostic are not evidence
of a failed ION graphics path or swap. The internal disk is 98% full.

U471 log SHA256:
`befe04e52d91f708bcd413460a2a45247aad928e9b724e80754023f589a73646`.

## Cross-device acceptance scope

The maintainer reports that the fresh U470 USB installation now runs
across the available GTX 750 Ti, Ryzen 2400G, Firebat Ryzen 7 and ION
systems, automatically installing the matching 580 and 340 Flatpak
extensions. U471 independently verifies the two extensions coexist
and the ION runtime selection. The other U470 systems are maintainer
reports rather than new device-specific diagnostic logs. Previous
GTX 750 Ti DVI/GL/VAAPI and Ryzen HDR10 evidence remains in U439 and U459.
No claim of universal hardware, all ports or all codec/game support.

Documentation only; no source or image change. The experimental NVIDIA
driver restrictions and warnings remain as previously documented.
