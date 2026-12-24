# U376 — native connector retry and hybrid discovery

Date: 2026-12-20. Baseline: c01846101c9ce453324379c9a54cdac95c97c1df.
U374 compiled successfully (6b34528); physical ION/Ryzen regression test pending.

The GTX 750 Ti U367b log showed native Nouveau/Xorg running but all
DRM outputs disconnected and all EDIDs empty. A mode override cannot
establish which connector or cable is attached. U366 already added
manual connector status/reprobe. Extend that existing implementation,
not a new display driver.

## Native connector recovery

[Linux DRM status_store](https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/drm_sysfs.c)
implements status=detect by clearing forcing and asking the connector
to fill modes. The kernel's [connector API](https://github.com/torvalds/linux/blob/master/include/uapi/drm/drm_mode.h)
describes startup/hotplug detection. Use this native mechanism once
before initial Xorg startup, for selected single PCI GPUs bound to
i915, xe, amdgpu, radeon or nouveau and no active/connected output.
Skip if custom Xorg layout, a proprietary NVIDIA module, explicit
video/EDID boot override, ambiguous DRM ownership, non-native driver,
or an enabled or connected output exists. Reprobe VGA, DVI-A/D/I,
HDMI-A/B, DP and DP-MST external connectors by the actual sysfs names;
stop when a connected output is detected. No automatic on/off,
synthetic EDID, forced resolution, firmware rewrite or persistent
configuration. Never force or explicitly reprobe LVDS/eDP internal
panels in this automatic step; native kernel/Xorg panel path stays.
USB-C DP alternate mode/docks remain native DP paths where hardware
supports them. The startup hook uses a timeout and continues on failure;
kernel-blocked I/O cannot always be interrupted immediately.
Boot option ion.display_reprobe=0 disables this extra retry.

## Hybrid graphics

U366 implemented optional native Xorg AutoAddGPU for all-Mesa systems.
Enable that same guarded path by default when multiple GPUs are already
bound to compatible Mesa drivers, the primary selection is unambiguous,
no proprietary NVIDIA driver is loaded, and no custom layout is present.
ion.mesa_prime=0 restores the previous single-screen restriction;
ion.mesa_prime=1 remains compatible. No automated RandR provider linking,
GPU power switch or mux forcing; hardware-dependent output routing still
requires physical tests. Single-GPU paths and NVIDIA family isolation
are unchanged.

## Tested and pending

Host fixtures pass automatic retry for i915, xe, radeon, amdgpu and
nouveau including external VGA, DVI-A/I/D, HDMI-A/B and DP-MST paths,
and guards for live panels, enabled outputs, custom boot settings,
multiple DRM owners and proprietary driver. Existing EDID dispatcher
tests pass. Xorg mocked hook, restart, concurrent setup and guarded
hybrid discovery tests pass. No physical GPU was used.
No default Vulkan/GLES change or activation of rejected proprietary
NVIDIA 580. U375 ATI DDX remains a separate compile candidate pending ABI
validation. Keep U374 and the previous confirmed image unchanged.
Test actual ION and Ryzen first, then GTX 750 Ti DVI/HDMI/VGA and other
Intel/AMD/notebook systems. API/EDID detection is not proof of output
or hardware decoding. All remaining work stays on kernel7.
