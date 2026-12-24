# U436: isolated GeForce GTX 750 Ti video-decoder test

Date: 2026-12-21. Active branch: ion-legacy-kernel7 only.

## Evidence and scope

U430 fixed the Nouveau non-DP HPD/DDC path. U433 confirmed DVI EDID, native
1680x1050 and the hardware GLX renderer on ASUS GM107 (10de:1380,
1043:84bb), but no hardware codec profile in the VAAPI probe. U428's
proprietary 580.196.11 module ABI audit passed. The closed RM object
still emits naked-return and frame-pointer objtool warnings (U372).
U435 documented upstream LibreELEC's existing nonfatal objtool policy.
The user has now authorized an isolated proprietary test, superseding
the previous rejection of that test only.

## Changes

- Reuse the pinned NVIDIA archive and previously audited proprietary
  preflight source adaptation; retain its strict ABI/import and RM
  hash checks. The original strict compile-only preflight is unchanged.
- The separate test package accepts only the two known objtool warnings
  in nvidia.o; all build messages remain visible. No kernel protection
  settings, firmware, Vulkan, or NVIDIA 340 code are changed.
- Build with ION_K7_NVIDIA580_TEST=1 to install the immutable four-module
  private test set. Ordinary images have no such payload. Verify its
  checksum manifest before publishing the early boot overlay. Selection
  is limited to the exact single-display ASUS PCI/subsystem ID above,
  with the existing 580 X11 userspace and private NVDEC-to-VAAPI layer.
  Other cards retain the original selectors. The internal 580 family
  labels are unchanged; module-variant identifies the actual module set.
- Emergency boot parameter ion.nvidia580_test=0 returns to the ordinary
  Nouveau path on that board. Keep the known-working KERNEL/SYSTEM pair
  from U432 separately, for rollback. Never live-switch kernel modules.

## Tests and acceptance

Local synthetic selection/manifest/staging/warning tests, shell syntax
checks and the full existing Hades startup regression suite passed. Run:
```sh
python3 docs/ion-legacy/tests/test-nvidia-580-proprietary-test.py
```
Image build uses the same ordinary build directory:
```sh
ION_K7_NVIDIA580_TEST=1 ION_K7_EXPERIMENTAL_OBJTOOL=1 PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64 make image
```
The second flag is the existing ION340 build requirement, not a way to
suppress proprietary 580 warnings. Actual image compilation, module
loading, Xorg and DVI native mode, VAAPI H.264 and Kodi playback remain
hardware acceptance gates. The proprietary binary has not been repaired
and a crash or incomplete mitigations remain possible. Do not promise
HEVC hardware decode on GM107 or claim universal runtime success.
