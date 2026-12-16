# Kernel 7 universal image — U67/U68 permission regression (2026-12-16)

Scope: `ion-legacy-kernel7` only. Tested image BUILD_ID `f48637c0a08227d32ff6d7a09224c9f4bdf77715`, Linux 7.4.0-rc6, Ryzen 5 PRO 2400G. U67 diagnostics completed; U68 inspected the actual USB SYSTEM SquashFS read-only. U68b reports 1,331 directories with mode 0700, including glibc gconv and public D-Bus directories. The current interactive build-shell umask was 0002, which does not establish the historical build umask.

## Confirmed failure

D-Bus service is configured to run as UID 81 (`dbus`). Journal reports `Looking up user ID 81: Permission denied`, `Unknown username "root"`, and `Failed to open "/etc/dbus-1/system.conf": Permission denied`. Repeated service failures cause socket start-limit exhaustion and connection refusal. The actual SYSTEM metadata has `/etc` owned by root:root with mode 0700, while `/etc/dbus-1/system.conf` is 0644. The parent-directory traversal denial explains this failure independently of graphics hardware. Public D-Bus interfaces/services/system-services also have 0700. 57 distinct systemd configuration files are logged as world-inaccessible. This points to a broader permission regression, not a missing network or NVMe driver.

## Other observations

Ryzen: AMD graphics driver amdgpu, Realtek r8169 and NVMe driver loaded; internal 238.5 GiB NVMe enumerated; eth0 exists but is down; LZ4 ZRAM 3.6 GiB active. PulseAudio repeatedly segfaults. User reports ION crash; earlier backtrace involved gconv_init/UTF-32. No proven common cause of the ION crash or PulseAudio crash. Both require retesting following permissions repair.

## Next steps / status

Compare existing image and known-good reference metadata, locate staging and the build environment that created restrictive modes; restore only justified public permissions, keeping intentionally private paths protected. Repack and validate SYSTEM without recompiling kernel or NVIDIA if feasible. Do not blanket chmod or run D-Bus as root. Verify bus connectivity and dependent services on Ryzen, then ION boot/Kodi/graphics/audio. Do not modify the kernel-6 reference or other branches. No implementation fix or hardware retest has yet been completed.

Reference for metadata modifications in SquashFS tooling: https://github.com/plougher/squashfs-tools/blob/master/Documentation/manpages/mksquashfs.1 (pseudo file definitions). Raw hardware logs are retained locally and not published here.

## U69/U69b continuation

Local checkout fast-forwarded to `252257b17ebfa3700fdfb403ae8695cfde7a7bcc`. Kernel-6 reference artifact `LibreELEC-ION-legacy.x86_64-13.0-devel-20261212164650-b97dd5c.system` has zero mode-0700 directories; `/etc` is 0755, and public gconv and D-Bus service directories are 0775. The U57 universal artifact has 1,331 mode-0700 directories. This confirms a packaging permission regression rather than expected LibreELEC metadata. Build volume reports about 11 GiB available; retain the reference and investigate actual active build location before rebuilding.

Implementation candidates: `ad7e8e1601b6a0da9fc730c9344f21ec96a2fc37` establishes umask 022 in ION image builds and rejects inaccessible public SYSTEM paths before SquashFS packing. `252257b17ebfa3700fdfb403ae8695cfde7a7bcc` requests both X11 and GBM Kodi OpenGL backends, retaining GLX/VDPAU and adding libinput/libdisplay-info. Shell syntax verified only. Existing cached permissions, runtime graphics mode switching, external application session handling, hardware acceleration and HDR are not yet validated. No new image has been built. The existing GPU stack selection still happens inside Xorg's ExecStartPre; separating driver preparation from display-server startup is necessary for GBM. Source basis: Kodi revision 4c614489bb7ca6ac0bce113b105bd617c8e0810f, cmake/scripts/common/Platform.cmake and xbmc/platform/linux/PlatformLinux.cpp.
