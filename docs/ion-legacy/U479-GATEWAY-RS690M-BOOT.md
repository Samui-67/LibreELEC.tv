# U479: Gateway LT31 / RS690M late graphics binding

Status: boot dependency failure reproduced; temporary wait validated on hardware;
image-level retry fixture passed. Kodi GUI and video playback NOT accepted on
this GPU. No new image has been built or booted for this commit.

## Evidence

Device: Gateway LT31, Athlon X2 L310, ATI RS690M PCI ID 1002:791f,
internal LVDS 1366x768, build fe648d6149db0d0a2a7a5d72dffb1db357250d05.
The journal from boot f8984bde-08e8-4eae-bfc4-a9f8cd3e2dc9 shows
ion-graphics-prepare failing at 21:20:32 (ten selection attempts),
followed by dependency failures for Xorg/Kodi. Radeon initialized at
21:20:52, approximately 20 seconds too late.

With a temporary STORAGE systemd wait and user Radeon DDX/DRI3 config,
boot f9e10271-de37-4bf6-ab2f-1cd3fccf128e shows Radeon initialized
21:29:33, Xorg started 21:29:37 and Kodi started 21:29:39. Thus the
dependency failure was bypassed. The GPU and LVDS were correctly
reported; glxinfo returned success with ATI RS690, accelerated=yes,
OpenGL 2.1, Mesa 26.3.2. However, both glxinfo and Kodi report
dri3_alloc_render_buffer / xcb_dri3_pixmap_from_buffer[s] failed,
X error 11, and Kodi segfaults at the same libgallium offset as the
original DRI2 crash. A white cursor is not GUI acceptance.

Mesa removed X11 DRI2 support in 25.2:
https://docs.mesa3d.org/relnotes/25.2.0.html
The Radeon DDX manual cautions about DRI3 with EXA:
https://manpages.debian.org/bookworm/xserver-xorg-video-radeon/radeon.4.en.html

## Change

Only extend the existing bounded xorg-select loop if selection is
unresolved, the early NVIDIA family is skip, and exactly one display
PCI device is present with vendor/device 1002:791f and pending
driver or DRM binding. Allow up to 45 probes instead of 10; return
as soon as the existing selector succeeds. Continue to fail closed
when the limit is reached; preserve state cleanup and user layouts.
The ID is independent of PCI bus address. No new packages, module
rebinds, global delays, Mesa changes or DRI3 default changes.

## Checks

- sh -n xorg-select: PASS.
- Existing Xorg retry/restart/locking, PRIME and Radeon DDX opt-in
  fixture regression tests: PASS.
- Isolated simulated late RS690M selection succeeds on probe 13,
  permanently unresolved RS690M exits at probe 45, different ID
  and multi-GPU cases exit at probe 10; failed selection clears
  published state and lock: PASS.
- Hardware acceptance: only the temporary wait is proven; the
  committed retry code still needs a new build and boot test.

## Open

Do not make DRI3/EXA the default for RS690M: the hardware test failed.
Investigate a privately staged Mesa 25.1.x DRI2-enabled R300 stack
or a verified upstream DRI3 buffer-sharing fix, keeping Mesa 26.3.2
and all established GPU paths intact. Software rendering was not
conclusively tested after the dependency failure. The BIOS VBE mode
prompt is a separate issue. The ZRAM timeout and lack of working
VA-API/VDPAU on this chip remain separate observations.

Before testing the new image, remove only the temporary user-created
90-gateway-wait.conf and xorg-radeon.conf (if not pre-existing), and
any temporary kodi.conf. Do not remove Kodi profiles or other settings.
