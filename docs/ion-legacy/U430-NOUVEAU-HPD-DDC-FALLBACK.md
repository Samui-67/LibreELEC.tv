# U430 — Nouveau non-DP HPD/DDC fallback

Date: 2026-12-21. Kernel7 only. Baseline: `0c8e63b2232ac0adb696161135cbf383717b6ccc`.

## Evidence

- U424 proved the GTX 750 Ti (GM107, 10de:1380) binds to Nouveau, Xorg and Kodi start, but the monitor loses signal when KMS takes over. All connector EDIDs were empty.
- U425 forced a DVI-D-2 mode without restoring the actual display. U426 loaded the dedicated Nouveau Xorg driver; the PC subsequently rebooted and the boot failure remained. The reason for that reboot is not established.
- U428: all four proprietary 580 modules passed the ABI/import check, but U372's closed-object objtool warnings remain. User explicitly requires warning-free drivers; preserve the strict preflight and do not stage or activate those modules.
- U429 (2026-12-21 18:32): no I2C transaction occurred during the DVI-D-1 reprobe. DVI-D-2 (bus 8) and HDMI-A-1 (bus 6) attempted an address-0x50 read and returned `-6` (ENXIO). No monitor EDID or connected output was obtained.

## Source defect

Upstream [a69eeb37f90d](https://github.com/torvalds/linux/commit/a69eeb37f90d) added HPD-based output detection for the GSP-RM preparation. In `nvkm_outp_detect()`, a non-DP GPIO low (0) falls through to `return ret` even though the accompanying comment explicitly describes returning UNKNOWN to allow DDC detection. The NVIF mapping treats 0 as NOT_PRESENT and negative values as UNKNOWN. In `nouveau_connector_ddc_detect()`, NOT_PRESENT skips the DDC bus.

The same function is present in upstream [v7.4-rc6](https://github.com/torvalds/linux/blob/v7.4-rc6/drivers/gpu/drm/nouveau/nvkm/engine/disp/outp.c) and the master snapshot examined. The exact upstream file blob used for the patch check was `5360b4e223af8a16e9e4bdbcd64cddd05455479d`. Similar symptoms on earlier NVIDIA cards are reported in [Nouveau issue 385](https://gitlab.freedesktop.org/drm/nouveau/-/issues/385) and [Ubuntu bug 2101794](https://bugs.launchpad.net/bugs/2101794). These reports do not establish that the same defect causes all their symptoms.

## Change and scope

Change the final return in the native `nvkm_outp_detect()` function to `-EINVAL`. This restores the documented DDC fallback when non-DP HPD is low; DP low HPD still returns NOT_PRESENT, high HPD remains PRESENT, missing GPIO and GPIO errors remain UNKNOWN. No fake EDID, permanent connector force, firmware substitution or cross-driver policy changes. The proprietary ION 340, Intel, AMD and NVIDIA open 580 paths, kernel mitigations, Xorg selection, Vulkan and all existing driver packages remain unchanged. Other Nouveau paths retain their existing EDID validation.

## Tests

In the analysis workspace: patch applied cleanly to the exact upstream v7.4-rc6 file; extracted source function compiled as an isolated fixture with `cc -Wall -Wextra -Werror`. TMDS low HPD -> UNKNOWN, DP low -> NOT_PRESENT, high HPD, missing GPIO and GPIO error fixtures passed. The fixture is committed alongside the patch and may be run against the patched build source using:

```bash
python3 docs/ion-legacy/tests/test-nouveau-hpd-fallback.py /path/to/linux-7.4-rc6/drivers/gpu/drm/nouveau/nvkm/engine/disp/outp.c
```

At the time of the U430 change, actual kernel compilation, warning check, image integration and physical display testing were pending on the build PC. In a subsequent trace, expect the previously skipped DVI-D-1 DDC check if its encoder exposes I2C. DVI-D-2 and HDMI's observed ENXIO may have another cause; do not claim a display repair until a valid EDID and picture are proven. Test ION 330 and Ryzen without regressions before release.


## U431–U433 validation (2026-12-21)

- U431: the device patch was applied during a clean kernel build; the modified `outp.o` and `nouveau.ko` compiled and the module was installed. All four synthetic status checks passed. No Nouveau compilation warnings were found in the log; unrelated Kconfig lexer and WireGuard warnings were present.
- U433: the running image identifies itself as `devel-20261221184144-ebabc8c`, BUILD_ID `ebabc8c7a9fc3e3d75e299efa70ef305c63ead60`, Linux 7.4.0-rc6. On the ASUS GTX 750 Ti (GM107, 10de:1380), the previously unrecognized DVI-D-1 is now connected with a valid 128-byte EDID and active 1680x1050 at 59.95 Hz. Xorg modesetting and Kodi are running; the user reported a positive result. GLX direct rendering and Mesa NV117 hardware acceleration are active (OpenGL 4.3; Mesa 26.3.2). This confirms the monitor-detection repair for the tested DVI-D-1 setup. Other outputs were disconnected, and ION/AMD/Intel regression checks are still required.
- Separate video-decode limitation: `vdpauinfo` cannot open `libvdpau_nouveau.so`; Mesa removed its VDPAU frontend in [25.3](https://docs.mesa3d.org/relnotes/25.3.0.html). The native Nouveau VA-API driver initializes successfully but exposes only `VAProfileNone / VAEntrypointVideoProc`, not codec decoding profiles. The [Nouveau video acceleration matrix](https://nouveau.pages.freedesktop.org/wiki/VideoAcceleration.html) lists NV117 as VP6, for which native codec decoding remains unimplemented. This is separate from the corrected display detection. Do not claim hardware video decoding or activate the rejected proprietary 580 modules. NVK Vulkan Video is not a solution for the GM107 (the initial implementation relies on GSP on Turing and later).
- Residual runtime observations: one Nouveau PRIVRING MMIO-read fault and repeated empty-EDID reports on unconnected DVI-D-2 and HDMI were logged. No blanket claim of a warning-free boot or support for every connector is made. Preserve the successful display path; verify the remaining connector types and existing ION/Ryzen paths independently.

Status: **DVI-D-1 monitor recognition and accelerated OpenGL confirmed on the tested GTX 750 Ti; video decode not available through the tested stack.** No additional code or image changes were made for this validation.
