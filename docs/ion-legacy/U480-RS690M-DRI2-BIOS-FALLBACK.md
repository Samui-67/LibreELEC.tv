# U480 — Gateway LT31 / RS690M: automatic BIOS fallback and private DRI2 candidate

## Findings and scope

- BIOS supplies modes 0x323, 0x317 and 0x322, but not the existing ION
  boot request 0x318. The old kernel setup prompts before Linux starts.
  This is separate from the Kodi crash.
- U479 records the late Radeon binding and DRI3 pixmap failure. Both
  Kodi and the previous GL probe crashed inside Mesa 26.3.2. The DRI2
  client path was removed in Mesa 25.2. The Radeon EXA DDX is already
  available privately and its DRI3 route is not proven on this GPU.
- Do not change global Mesa 26.3.2, NVIDIA stacks, Flatpak runtimes,
  the persistent STORAGE partition, the reference branch or boot files.

## Source changes

1. Device-specific Linux patch at arch/x86/boot/video.c: if the *initial*
   0x318 request fails under BIOS, try advertised 0x323, 0x317, 0x322;
   if none succeeds, keep the current mode. Explicit ASK_VGA and other
   modes keep the original behaviour. EFI is not this code path.
   Source checked at kernel commit
   292ac9b693fa0ccb541abb54c60a8507507ce364.
2. Opt-in build package mesa-r300-legacy uses the official Mesa 25.1.9
   release with its upstream `legacy-x11=dri2` option and R300/softpipe
   only. No global headers, libraries or pkgconfig files are installed.
   Native GLX is used; LLVM, EGL, GBM, Vulkan and video acceleration
   frontends are excluded from this candidate. This is not a global Mesa
   downgrade. RS690M has no proven Kodi hardware decode path here.
3. When the complete package is present, xorg-select automatically
   selects the private Radeon DDX, EXA and DRI2 for a sole Radeon
   1002:791f under the non-NVIDIA policy. A custom Xorg layout, multiple
   GPU selection, missing payload, other PCI ID, or
   `ion.r300_dri2=0` preserves the old selection.
4. gpu-session-exec selects the private library directory and DRI2 for
   native Xorg/Kodi when that generated config is actually selected.
   Kodi is started with GLX. Global dispatch symlinks are unchanged.

## References

- https://docs.mesa3d.org/relnotes/25.1.9.html (release checksum)
- https://github.com/chaotic-cx/mesa-mirror/blob/mesa-25.1.9/meson.options
- https://github.com/chaotic-cx/mesa-mirror/blob/mesa-25.1.9/src/glx/meson.build
- https://github.com/chaotic-cx/mesa-mirror/blob/mesa-25.1.9/src/glx/glxext.c
- https://github.com/XQuartz/xorg-server/blob/server-1.20-branch/glx/glxdricommon.c
- https://github.com/torvalds/linux/blob/292ac9b693fa0ccb541abb54c60a8507507ce364/arch/x86/boot/video.c

## Build only KERNEL and SYSTEM

From a clean checkout of ion-legacy-kernel7, with the established toolchain:

```bash
ION_R300_DRI2_TEST=1 ION_K7_EXPERIMENTAL_OBJTOOL=1 PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64 make system
```

The existing Makefile system target builds the matched target/*.kernel and
target/*.system artifacts without a disk image. The test image needs both
files. Back up the current KERNEL and SYSTEM before replacing them on the
existing boot partition, powering down first. Preserve the bootloader
configuration, STORAGE and the existing user data. Do not mix builds.

## Source validation and outstanding acceptance

- Validated patch against exact Linux source and exercised the patched
  setup function with simulated advertised modes and failures.
- Shell syntax, private package staging fixture, existing Xorg selector
  and BusID tests, auto-selection/opt-out/custom-layout/multi-GPU/missing
  package fixtures and native session environment fixture checked.
- The full target build, actual DRI2/Xorg/Kodi runtime, BIOS boot without
  interaction and GPU/hardware playback regressions are **not yet
  validated**. The first generation of this image is experimental.
- Gateway test: start normally without command or keyboard selection,
  inspect Xorg log for EXA + DRI2 + AIGLX r300; match Kodi GL renderer
  and playback diagnostics; establish that no software renderer is
  silently selected. No assumption of working video acceleration.
- Repeat normal boot and playback on previously functioning ION/NVIDIA,
  Intel and AMD systems before enabling this package in the default build.
