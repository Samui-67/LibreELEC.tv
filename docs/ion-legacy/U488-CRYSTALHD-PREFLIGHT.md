# U488 — planned Crystal HD recovery experiment

Recorded 2026-12-22; planned for 2026-12-23. No implementation or build
change. Preserve U484 (and the accepted U470 rollback pair), the U485
inventory gate and all currently working graphics paths.

## Gateway hardware observation

The maintainer's photographs identify the installed Broadcom
BCM70015KFBG Crystal HD card in the only populated/available WLAN
Mini PCIe slot. The WLAN antenna leads are unused. The maintainer
reports that the front WLAN switch activates the Crystal HD card.
Earlier PCI diagnostics identify `14e4:1615` but no WLAN controller.
Treat the WLAN switch as an activation prerequisite; PCI enumeration
with the switch off/on still needs recording. Do not remove the card
or infer functional decode from enumeration.

## Candidate sources (inspection only)

- Kernel driver removed from staging in Linux 3.17:
  https://git.zx2c4.com/linux-rng/log/drivers/staging/crystalhd?showmsg=1
- Later out-of-tree driver and userspace source:
  https://github.com/dbason/crystalhd/tree/af931d9ae5a63adfefe398defb99f225ae181c24
- Nix community package and newer kernel API patch:
  https://github.com/xddxdd/nur-packages/tree/master/pkgs/kernel-modules/crystalhd
- Kodi archive describes removal beginning with v14:
  https://kodi.wiki/view/Archive:Broadcom_Crystal_HD
- Current Generic FFmpeg package is 9.0.3. Upstream Crystal HD removal
  documented in Buildroot's 9.0.2 update:
  https://lists.buildroot.org/pipermail/buildroot/2026-November/815748.html

These are leads, not verified compatibility with kernel 7.4-rc6.
Check licenses and source/firmware integrity before porting.

## Next steps

1. Record actual PCI enumeration and switch state, preserving U484.
2. Review the pinned external driver and existing API fixes against
   our exact kernel; compile an isolated module with strict modpost/objtool
   checks. No global weakening of kernel protections.
3. Build the matching libcrystalhd and firmware separately; verify
   device binding and decoder initialization.
4. Demonstrate actual H.264 playback/decode via a standalone probe,
   recording resolution, frames, CPU use and errors; only then evaluate
   a minimal FFmpeg 9/Kodi 22 decoder integration and automatic detection.
5. Apply the U485 Universal inventory gate and hardware regression
   checks before accepting anything into the normal profile. Wi-Fi can
   be provided separately via USB.

Status: planned only. Neither driver compilation nor video decoding has
been demonstrated on this kernel.
