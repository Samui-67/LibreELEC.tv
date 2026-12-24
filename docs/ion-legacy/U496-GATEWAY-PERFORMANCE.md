# U496 — Gateway runtime and performance follow-up

Recorded 2026-12-22. Documentation only; no change to KERNEL, SYSTEM, source build flags, boot configuration or existing installations.

Baseline: U484, build `20261222213139-80b0115`, Linux 7.4.0-rc6, Kodi 22 RC2. Gateway LT3108c: Athlon X2 L310, 2 GB RAM, ATI Radeon Xpress X1270 (RS690M, `1002:791f`), Broadcom BCM70015 (`14e4:1615`). See [U487](U487-GATEWAY-RUNTIME.md) and [U488](U488-CRYSTALHD-PREFLIGHT.md).

| Evidence | Finding |
| --- | --- |
| U489 SSH diagnostic | Native Xorg and Kodi map the isolated Mesa 25.1.9 GLX/Gallium libraries. PCI Radeon driver bound; BCM70015 enumerates without a bound driver or device node. Flatpak default Mesa 26.2.8 is installed for runtimes 25.08 and 26.08; both NVIDIA extensions remain installed. |
| U491 playback | VacuumTube maps runtime Mesa 26.2.8, opens a DRM render node, and CPU utilization reaches 98%. DRM access alone does not establish hardware rendering. |
| U492 switch | Card still enumerates after switch actuation; RFKill for USB WLAN not blocked. Kernel reports unknown key e056, no recorded PCI removal. This does not establish whether the switch affects electrical power or decoder operation; the U488 activation-prerequisite assumption remains unproven. |
| U492 USB | RTL8188ETV (`0bda:0179`) initially encountered high-speed descriptor timeout, disconnected and re-enumerated via OHCI at full speed. |
| U494 USB | SanDisk system stick 480 Mbit/s throughout. USB Wi-Fi changed from 12 to 480 Mbit/s after reconnection; maintainer reports HD VNSI playback no longer buffers, with about 42% CPU load and software decoding. USB negotiated rate is not actual Wi-Fi throughput. |
| U495 playback | VacuumTube at USB 2.0 still stutters; CPU 98.2%, available RAM about 1176 MiB, runtime 26.08 and default Mesa 26.2.8. Repeated `vaInitialize failed: resource allocation failed`. |

Maintainer reports Chrome, Firefox and VacuumTube can play video with varying stutter; RetroArch starts but its menu is very slow. The native ATI RS690 renderer is identified by U487; exact Flatpak renderer, video codec, dropped-frame counts and hardware video decoding remain unverified. SSH recovered; cause of initial unreachability is not conclusively known.

## Next steps

- Preserve U484 and the U470 rollback reference. Use the [U485 inventory gate](U485-UNIVERSAL-BUILD-GATE.md).
- Verify the actual GL renderer and video codec in each relevant Flatpak application. Evaluate a runtime-compatible, automatically selected R300/DRI2 GL extension for the 25.08 and 26.08 runtimes, without changing unrelated GPUs or application profiles.
- Continue the [Crystal HD port plan](U488-CRYSTALHD-PREFLIGHT.md). Verify device binding and standalone H.264 decoding before Kodi/FFmpeg integration. Investigate VA-API only after the hardware path works, respecting codec/hardware limits and application requirements.
- Perform playback and regression tests before accepting a new universal image. No Crystal HD or Flatpak-R300 integration is claimed by this record.
