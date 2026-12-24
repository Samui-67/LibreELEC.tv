# U372 — NVIDIA 580 proprietary preflight result

Date: 2026-12-20. Tested source: d1e07f6ca19945af419d8bbfab9dc82087706935.
Evidence: U372-NVIDIA580-20261220-174944.log (15,403,057 bytes).
Kernel: 7.4.0-rc6; NVIDIA 580.196.11. Build host's existing tree.
Exit code: 1. No proprietary stack activation or image build.

## Evidence

- NVIDIA archive checksum calculated and archive integrity verified.
- Matching open module build passed MODULE_IMPORT_AUDIT; the log records
  all five module checksum checks as OK.
- SAME_RELEASE_DRM_SOURCE_CHECK=PASS.
- Proprietary RM hash: d1f1b681b4dcbfe084b912917672ee4ac0a5885405e1d0dcafb1072c267333e9.
- Source-built NVKMS hash: f36cd26d6c89e7e6ed1c03d94b590225c3e3641c2145afad7f0aef788cf3708f.
- The proprietary build reached MODPOST and linked nvidia.ko,
  nvidia-modeset.ko, nvidia-drm.ko and nvidia-uvm.ko.
- 93,474 objtool warning lines, all for nvidia.o after the same-release
  source check: 89,962 naked returns in the RETHUNK build and 3,512
  calls without frame-pointer setup. The preflight rejects the warnings;
  the proprietary post-build module import audit was not reached.
- No physical load or playback verification.

## Upstream comparison

[LibreELEC master NVIDIA recipe](https://github.com/LibreELEC/LibreELEC.tv/blob/master/packages/x11/driver/xf86-video-nvidia/package.mk)
uses the vendor module build. The [Generic config](https://github.com/LibreELEC/LibreELEC.tv/blob/master/projects/Generic/linux/linux.x86_64.conf)
and our device both enable RETHUNK, FRAME_POINTER and OBJTOOL while
OBJTOOL_WERROR is unset. Ordinary completion with warnings is not a
strict preflight pass.
[Hades same-version recipe](https://github.com/hadesdevls/LibreELEC-Hades/blob/7ec96f132bbe886883edcd80c178c5222bf28e5e/packages/graphics/nvidia-legacy/package.mk)
retains the proprietary RM and rebuilds NVKMS, as adapted in U370.
The remaining warning location is consistent with the closed RM object;
the current evidence does not establish a safe source-only RM fix.

[NVIDIA developer forum report](https://forums.developer.nvidia.com/t/objtool-naked-return-found-in-mitigation-rethunk-build-with-pre-compiled-blobs-on-kernel-6-19/360610)
describes the analogous precompiled-object issue and a later 595 fix
reported by a forum participant. That does not establish a fixed 580
binary or support for Maxwell on 595. Do not copy warning suppression,
disable mitigations, modify the proprietary object, or substitute an
incompatible driver.

## Decision

The strict gate works as intended. No selection policy, kernel config,
package or source changes. Keep the 580 open build candidate separate
from the rejected closed RM. Investigate an officially corrected,
hardware-compatible 580 binary and continue native Nouveau connector
diagnosis independently. Do not repeat the same preflight unchanged.
The ION/Intel/AMD paths remain unchanged. Runtime hardware tests pending.
