# U369 — upstream graphics coverage audit (2026-12-20)

Scope: one portable x86-64 image, desktop/notebook/mini PC, X11 retained.
Baseline: 110a036d2f181a2effe4832d0caa56e6f3b44838.
Kernel 6.6 reference is unchanged. This audit introduces no runtime changes.

## Hardware evidence

U364 and U367b: ASUS P7Q57-M DO, GM107 GTX 750 Ti (10de:1380),
image f273e22. Nouveau binds and Xorg modesetting/glamor initializes NV117;
Kodi and SSH run, but all four DRM connectors are disconnected, all EDIDs
are empty, and VA-API only exposes VideoProc (no decode profiles).
The absence of /usr/lib/firmware/nouveau alone does not establish a missing
redistributable firmware fix. Nouveau documents decode limits and firmware
redistribution restrictions. See [VideoAcceleration](https://nouveau.freedesktop.org/VideoAcceleration.html)
and [Nouveau status](https://nouveau.freedesktop.org/).
U368 verified persistent STORAGE writes (12 bytes); U367b is 2283 bytes.
U366 connector work is separate from the decoder/driver issue and has
not yet been verified on physical hardware.

## Existing solutions first

- [LE 12 NVIDIA PCI rules](https://github.com/LibreELEC/LibreELEC.tv/blob/libreelec-12.0/packages/x11/driver/xf86-video-nvidia/udev.d/96-nvidia.rules)
  explicitly match 0x1380 and use the proprietary driver. LE 10 used 460.67,
  LE 11 used 470.161.03, LE 12 used 550.67; those versions are not proposed
  as kernel-7.4-compatible binaries.
- [LE master NVIDIA recipe](https://github.com/LibreELEC/LibreELEC.tv/blob/master/packages/x11/driver/xf86-video-nvidia/package.mk)
  and the current fork's corresponding recipe build 580.196.11 from the
  proprietary .run kernel/ directory. The fork's isolated 580 userspace
  package already pins the same version and archive hash. Do not select
  the ordinary LE global NVIDIA package alongside the isolated stacks.
- [Hades 580 proprietary package](https://github.com/hadesdevls/LibreELEC-Hades/blob/7ec96f132bbe886883edcd80c178c5222bf28e5e/packages/graphics/nvidia-legacy/package.mk)
  uses exactly 580.196.11, with a matching open-source NVKMS build,
  source identity checks for the DRM portions and isolated kernel overlays.
  [Hades stack-select](https://github.com/hadesdevls/LibreELEC-Hades/blob/7ec96f132bbe886883edcd80c178c5222bf28e5e/packages/graphics/nvidia/scripts/stack-select)
  selects by PCI ID. Its newer driver, windowing path and kernel settings
  must not be copied wholesale. Review its provenance and relevant
  patches against our actual kernel, license and existing isolation.
- [NVIDIA legacy support](https://nvidia.custhelp.com/app/answers/detail/a_id/3142):
  580 is the last branch for Maxwell/Pascal/Volta; 470 for Kepler.
  Open kernel modules require Turing or newer. The existing
  tools/ion-nvidia-eligibility.py already distinguishes protected ION,
  open-eligible, proprietary-only, other legacy and unknown PCI entries.
  Extend the existing selector rather than introducing a second one.
- [LE media packages](https://github.com/LibreELEC/LibreELEC.tv/blob/master/packages/virtual/mediacenter/package.mk)
  already include Intel's i965/iHD and NVIDIA NVDEC-backed VA-API
  mechanisms; [LE graphics configuration](https://github.com/LibreELEC/LibreELEC.tv/blob/master/config/graphic)
  defines Intel and AMD Mesa driver families.

## Coverage by x86 graphics generation

| Family | Driver path currently present in source | Gap / validation |
|---|---|---|
| Intel early GMA | i915 Mesa / kernel i915 where supported | Hardware generation and available decode engine; test |
| Intel older HD / Ivy Bridge-era and later legacy | crocus + Intel i965 where supported | test actual profiles |
| Intel modern HD/UHD/Iris/Arc | iris + i915 or Xe + Intel iHD where supported | test actual profiles and outputs |
| ATI/AMD R300–R500 | Mesa r300 / Radeon | render; no blanket video decode claim |
| ATI/AMD R600–Cayman | Mesa r600 / Radeon | test video engines and firmware |
| AMD GCN / Vega / RDNA and APUs | radeonsi / Radeon or AMDGPU | Ryzen 2400G tested; other generations pending |
| NVIDIA Tesla-era ION and other 340-listed devices | isolated 340.108 / Nouveau | only protected ION PCI IDs auto-select 340; expand only after eligibility and validation |
| NVIDIA Fermi | Nouveau; historical proprietary 390 where applicable | no validated 390 kernel-7 package; investigate before integration |
| NVIDIA Kepler | Nouveau; historical proprietary 470 where applicable | no validated 470 kernel-7 package; investigate before integration |
| NVIDIA Maxwell/Pascal/Volta | Nouveau; proprietary 580 candidate | confirmed GTX 750 Ti output and decode failure on current path; prioritize existing LE/Hades 580 approach |
| NVIDIA Turing and newer eligible IDs | isolated 580 open / Nouveau | hardware validation pending; future GPUs not assumed to be supported by this fixed driver |
| Hybrid / multiple GPUs | native DRM/Xorg discovery, U366 opt-in | test laptop panels, provider routing and vendor isolation |
| Virtual GPU and other x86 controllers | virgl, svga / relevant native drivers or framebuffer | inventory, test; no unsupported 3D or video decode promises |

The kernel source config already enables DRM_I915, DRM_XE, DRM_RADEON,
DRM_AMDGPU and DRM_NOUVEAU as modules. The ION device enables
crocus/i915/iris/r300/r600/radeonsi/nouveau and selects both Intel media
packages (i965 2.4.6 and media-driver 26.4.3); U367b confirms both installed
VA drivers. Mesa VA-API and the codecs are enabled due to the AMD selection.
Device firmware list includes amdgpu, i915, xe, radeon and nvidia.
These are package/configuration findings, not proof of working real devices.

## Integration gates

1. First compile the same-version proprietary 580 kernel path separately
   using LE's recipe and relevant Hades source changes, without enabling it
   in the default image. Check kernel release, interfaces, modpost, module
   ABI, objtool and license; do not extend the experimental 340 objtool
   exception, change symbol exports, relabel proprietary modules or weaken
   kernel-wide mitigations to make it pass. Stop on failure and record logs.
2. Only after a successful isolated build, stage modules away from open
   580 and 340, reuse matching isolated 580 userspace, then extend the
   existing Hades-derived activation policy with exact PCI/subsystem keys.
   Never load incompatible NVIDIA module variants simultaneously.
   Keep current fallback for unsupported/ambiguous systems.
3. For older generations, check exact vendor supported IDs, upstream
   availability, license and kernel compatibility before adding a package.
   Reuse LE/Hades implementations and do not install unverified firmware
   or obsolete Mesa VDPAU backends. Preserve Intel/AMD driver paths.
4. Test U366 display reprobe/EDID recovery independently and verify actual
   monitor output on GTX 750 Ti DVI/HDMI; normal automatic detection first.
   Test VGA, DP, LVDS, eDP, and DP-capable USB-C on suitable hardware.
   Do not infer direct cable capabilities from a port label.
5. On each GPU, verify active kernel driver, GL renderer (not llvmpipe),
   appropriate VAAPI/VDPAU or NVDEC-backed VAAPI decode profiles and actual
   video playback, HDMI/DP audio, Flatpak GPU runtime and RetroArch;
   additionally test resolution/refresh/HDR/3D where the complete
   hardware/software chain supports them. Intel and AMD are independent
   regression targets; first repeat ION and Ryzen boot and playback.
   Vulkan/GLES are currently disabled by device options and require
   independent upstream-based design and tests, not automatic claims.

Status: source audit only. No package built, no new kernel module activated,
no additional hardware validation, and no global configuration modification.
