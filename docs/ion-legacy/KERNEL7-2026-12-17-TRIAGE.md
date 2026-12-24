# Kernel 7 diagnostic checkpoint — 17 December 2026

This checkpoint records evidence and open questions, not a release or a claim that the problems are fixed. The original diagnostic logs may contain private information and are not committed.

## NVIDIA 340.108 and image build

- U99, source commit `3ffeff904291c0a3b594198a38272c5e1bf8792b`, failed at step 380/382: objtool reported `nvidia.o: .text+0xa34: unannotated intra-function call` and exited 255.
- Debian independently reports the same offset for NVIDIA 340.108: https://bugs.debian.org/1107953.
- The package already contains an opt-in compile-only experiment, introduced in `751718b7d80fb9beb6bb698f608af5f0c1cf6f29`: `ION_K7_EXPERIMENTAL_OBJTOOL=1`. Its target-specific override skips objtool validation for linked `nvidia.o`; the normal build remains strict. This is not a validated release fix.
- Kernel IBT and return-thunk mitigation are configured. Skipping objtool can also remove module metadata and mitigation transformations. Compare module sections, load and hardware behavior before any use in an image. A successful link alone is insufficient.
- Status: strict image build failed; no new fix, complete image or runtime test established here.

## ION 330 hardware results

Evidence: saved `Kernel-7-Devel-033-Pruefung.log` and `Kernel-7-Devel-034-Auswertung.log`.

- Photos show NVIDIA 340.108, X11/OpenGL, and 1920x1080 at 50 Hz.
- The ION Kodi log records VDPAU rendering, mixer and GL interop during 720x576 playback. This applies to that recorded session.
- Photos show an internal 1.8 TB volume mounted under the ION SATA media path. This does not establish Ryzen behavior.
- VDR playback was reported working; VNSI channel-group errors are also present.
- The analyzed ION session ended via the shutdown menu; it does not establish a Kodi crash for that session.

## Flatpak on ION and Ryzen

Evidence: saved `Kernel-7-Devel-034.log`, its analysis, and 035/036 comparison.

- All four application deployments have active system-installation metadata. This does not establish that they launch.
- No active `org.freedesktop.Platform.GL.nvidia-340-108//1.4` extension was found on the inspected STORAGE partition. With the NVIDIA 340 profile and GPU enabled, `external-session` checks that exact ref before starting.
- This is a plausible ION launch blocker, not proof of the complete runtime failure. Actual launch output and trusted remote availability still need checking.
- Mesa uses a different path. The Ryzen launch/return issue is not explained by the missing NVIDIA extension.
- The inspected Hades and LibreELEC generic Flatpak helper matched each other; copying that helper alone is not a demonstrated NVIDIA 340/X11 fix.

## Internal storage and Hades

The ION helper handles USB and PCI AHCI `sd*` media; it does not cover NVMe or eMMC. Hades identifies NVMe and eMMC too, but its internal-disk policy and supporting components are distinct: internal volumes may be hidden by default for USB boots, and access is governed by its settings and read-only safety checks. Copying one rule alone would not reproduce Hades behavior. Confirm the Ryzen disk type and visibility on the target before deciding on a change.

## Audio and D-Bus

The Ryzen Kodi log records attempts to use the previous NVIDIA HDMI audio device followed by fallback to Generic. Why the old selection recurs remains open. The analyzed D-Bus shutdown error occurs after shutdown was requested; it does not by itself establish the cause of earlier boot problems.

## Next verification

1. Preserve the strict build path. On the build host, inspect the U99 failure and the already-existing private experiment; compare objtool output and required mitigation metadata before modifying defaults.
2. On ION, capture the actual Flatpak preflight failure and inspect the configured trusted remote for the exact NVIDIA extension.
3. On Ryzen, obtain block-device, filesystem and mount information and the external-session journal. Compare observed behavior with Hades policy.
4. Record any change with its commit, build evidence, target-device test and remaining limitations.
