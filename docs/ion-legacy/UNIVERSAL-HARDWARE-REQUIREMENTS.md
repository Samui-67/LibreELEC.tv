# ION Legacy — universal x86-64 hardware requirements

Date: 2026-12-13
Status: agreed development requirements; implementation and validation pending.

## Scope

- Develop universal hardware support in ion-legacy-kernel7 only, retaining PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64.
- Preserve the generic x86-64 CPU baseline (including Atom); do not introduce mandatory AVX/AVX2 or vendor-specific CPU requirements.
- Keep the working Linux 6.6 reference, other branches, existing README files, branding and proven ION functionality intact.
- One image with automatic GPU detection and selection of the appropriate graphics stack for supported Intel, AMD and NVIDIA generations. Isolate incompatible proprietary NVIDIA stacks and load only the appropriate modules and libraries. Preserve the existing NVIDIA 340.108 implementation and its experimental kernel-7 validation caveat. Use hardware decoding (VA-API, VDPAU or other supported interfaces) according to actual GPU capabilities.
- Do not claim universal compatibility before hardware tests.

## Mandatory audio requirements

Audio detection must be independent of GPU detection. HDMI is not the only audio output. Include relevant x86-64 ALSA sound drivers as modules where supported, with automatic hardware-based module loading and all required firmware and topology files. Preserve the existing MCP79/ION HDMI fix and audio handover behavior.

Support and validate, where the underlying hardware provides them:

- HDMI and DisplayPort audio for Intel, AMD and NVIDIA.
- Analog headphone/line outputs, internal speakers and relevant HDA/AC97 codecs.
- Optical and coaxial S/PDIF.
- USB audio devices and DACs.
- Relevant legacy PCI sound cards and modern Intel/AMD onboard audio.
- Bluetooth audio, subject to validation of the Bluetooth and audio userspace stack.

Provide automatic sound-device discovery, sensible default selection, and manual output selection in Kodi. Preserve audio handover to and from external Flatpak applications and RetroArch. Do not assume HDMI is available or force it as the only output. Test analog, digital and USB outputs independently of GPU type.

## Mandatory motherboard and chipset requirements

Universal support includes the complete x86-64 platform, not only CPU, GPU and audio. Preserve old NVIDIA nForce/MCP79, Intel ICH/PCH, AMD southbridge/FCH and other relevant legacy chipset support (including VIA and SiS where supported by Linux), alongside modern Intel and AMD Ryzen platforms. Detect hardware independently using standard PCI, ACPI, USB and kernel driver matching; load only the required modules.

Audit and validate relevant drivers, dependencies and firmware for:

- Legacy BIOS and UEFI boot, ACPI, PCI/PCIe, interrupts, CPU microcode, power management, thermal sensors and reboot/shutdown.
- PATA/IDE, SATA/AHCI, supported storage controllers, NVMe, USB storage/UAS and SD/MMC readers. Boot-critical drivers and firmware must be available before mounting the system and storage partitions.
- USB 1.x/2.0/3.x host controllers and hubs, HID, keyboards, mice, remotes and game controllers.
- Integrated and discrete Ethernet, Wi-Fi and Bluetooth controllers, including required firmware.
- SMBus/I2C, hardware monitoring, fan and temperature reporting, relevant GPIO, platform and laptop-specific drivers; preserve existing platform quirks.
- Suspend/resume, wake and HDMI/DP audio behavior where supported. Verify IOMMU compatibility rather than assuming it is required on every platform.

Use modules for optional hardware where practical; retain built-in support where needed for boot or dependencies. Do not remove working ION-specific support or enable unrelated architectures indiscriminately. Keep the CPU baseline generic x86-64; automatic chipset and peripheral detection must not depend on GPU vendor.

Source audit (same kernel configuration blob as below): EFI, ACPI, PCI/PCIe, NVMe, AHCI, ATA_PIIX, SATA_NV, xHCI/EHCI/OHCI/UHCI, USB storage/UAS, E1000/E1000E/IGB/IGC/FORCEDETH/R8169, I2C_I801/I2C_PIIX4/I2C_NFORCE2, hardware monitoring, MMC/SDHCI, AMD and Intel IOMMU are already enabled. WLAN and Bluetooth framework support are enabled, but individual device drivers, firmware and userspace coverage still require review. The watchdog subsystem is disabled; assess relevance before changing it. This audit is not proof of installed modules or complete chipset compatibility.

## Configuration audit (source-only)

Audited kernel-7 configuration:
projects/Generic/devices/ION-legacy/linux/linux.x86_64.conf
Git blob: 20fa8e62e029f6722096173cc6e2d9e7dd2aea5e

ALSA, PCI audio, HDA, Realtek and other HDA codecs, vendor HDMI codecs (including NVIDIA MCP), USB audio and selected AC97/PCI/AMD/Intel ASoC drivers are already enabled. The current configuration has gaps:

- CONFIG_SND_SOC_SOF_TOPLEVEL is not set.
- CONFIG_SOUNDWIRE is not set.
- CONFIG_SND_SOC_AMD_ACP5x, CONFIG_SND_SOC_AMD_ACP6x, CONFIG_SND_SOC_AMD_PS and CONFIG_SND_SOC_AMD_ACP7X are not set.
- Several legacy PCI drivers, modern codec/amplifier drivers and Intel AVS machine drivers are disabled.

Audit relevant Kconfig dependencies, module installation, firmware, topology, userspace audio and Bluetooth support before enabling appropriate options. Do not enable unrelated architectures or indiscriminately enable incompatible drivers. Configuration alone is not proof of working audio or installed modules.

## Acceptance

Record every change, build result, regression and hardware test. Verify the original ION hardware behavior first, and test Intel and AMD systems with non-HDMI audio where available. Validate boot, storage, USB, network, power management and relevant onboard peripherals on each test platform. No change to source code or runtime behavior is made by this requirements document.


---

## 2026-12-16 — portability contract and architecture research after U65

**Status: agreed mandatory requirements and source-level feasibility research; not an implementation, build, release, or successful hardware acceptance.** This section extends the 2026-12-13 requirements above. The existing source and all earlier evidence remain intact. The implementation log records the U57–U65 incidents and observations. The active branch remains `ion-legacy-kernel7`; the Linux 6.6 reference and other branches are not to be modified.

### Non-negotiable end-user behavior: one installation, one system

The objective is to move the same bootable LibreELEC USB device from the original ASRock ION 330 to as many supported legacy and modern x86-64 PCs, laptops and mini PCs as technically possible, without reinstalling or configuring a second system. Linux 7.4 remains the experimental development target, LibreELEC 13 / Kodi 22 the application baseline. This is not a promise of compatibility with every x86-64 device ever made.

- One bootable image, one shared system installation and one persistent STORAGE partition; no separate user-facing distributions or platform-specific installations.
- Move the USB device after a clean shutdown. Hardware detection and stack selection must be automatic on every boot, with no user selection of a graphics driver or windowing system required for supported configurations.
- Software installed once, updates, Kodi add-ons (including compatible binary add-ons), media databases, sources, watched status, playback progress, favourites, skins, subtitles, application preferences, browser profiles, and RetroArch cores, configuration and saved games must remain usable across supported hardware configurations. Preserve the same Kodi identity and userdata, not separate X11/GBM user profiles.
- Chrome, Firefox, VacuumTube, RetroArch and the seven existing starter/helper packages remain available on both legacy and modern graphics paths. Flatpak applications and compatible runtimes are installed on demand, not bundled as a complete catalogue. Profile-specific GPU extensions can be installed or selected as necessary without deleting or reinstalling the user applications or their data.
- Preserve network profiles and user preferences, but discover each machine's network interfaces, storage devices, GPU, display, audio endpoints and game controllers independently. Remember user choices where portable; resolve hardware-specific choices per device or capability with sensible defaults and no loss of unrelated settings. Do not copy machine-specific device paths or audio sink identifiers blindly. Installed software and logical user settings remain a single shared system.
- The system must select SDR on hardware/displays without HDR support and use HDR where the complete supported GPU/driver/display/format chain allows it. The user must not need to switch images to obtain HDR. Preserve original ION native VDPAU acceleration and tested X11/GLX operation.
- Keep the Kodi and LibreELEC online add-on repositories unchanged wherever compatible; introduce project-specific packages only when required. Audit renderer/API, CPU baseline, library and binary-add-on ABI compatibility before claiming packages are portable. No full offline ZIP catalogue.
- Preserve both distinct boot images, audio handover and automatic return to Kodi, RetroArch/controller operation and all original ION release criteria. Internal disks must not be modified by the portable boot/testing procedure.

### Proposed technical architecture — alternatives to be verified, not accepted yet

1. **Common system layer:** one kernel, userspace, systemd, system D-Bus, udev, ConnMan, storage, firmware and audio/controller stack; GPU selection must not control the availability of these essential services. Preserve old and modern platform controllers as specified above. The immediate priority is a healthy common base before restructuring graphics.
2. **Early hardware inventory and driver isolation:** inventory PCI/USB/ACPI devices independently; select mutually compatible graphics kernel modules and their matching userspace libraries before conflicting drivers are loaded. Keep NVIDIA generations in distinct module/library locations; use deterministic PCI and subsystem IDs, capability checks, integrity checks and explicit unsupported/ambiguous-hardware behavior. No live driver-family switching and no global vendor-library override of unrelated system services. Investigate existing initramfs/kernel-overlay implementation as the early selection boundary; preserve tested safeguards in our current selector.
3. **Windowing and rendering:** prefer one Kodi desktop-OpenGL build supporting both X11 and GBM, with runtime backend selection. Legacy NVIDIA 340 uses X11/GLX/VDPAU; modern Intel/AMD and compatible NVIDIA use DRM/GBM/EGL and appropriate hardware decoding/HDR. Other older Radeon/Intel/Nouveau devices use the best proven path supported by their actual capabilities. Do not assume every card supports GBM, HDR, VAAPI or VDPAU. An isolated two-binary solution is a fallback research option only if the combined build proves infeasible; even then there must be one installation, common Kodi userdata and compatible add-ons. No separate user-facing profile.
4. **External applications:** retain the working ION X11 session path and evaluate reuse of upstream minimal Wayland sessions for compatible GBM systems. Kodi must release the display/audio resources before launching an application and recover them when the application exits; keep common application IDs, Flatpak app data, runtime/extension management, add-on versions and user settings. Verify Chrome, Firefox, VacuumTube and RetroArch on both paths rather than assuming matching launchers establish compatibility.
5. **Driver coverage:** retain the generic x86-64/SSE2 CPU baseline and all existing supported platform groups. Audit old ATI/AMD (r300, r600, Radeon) and modern AMD (radeonsi/AMDGPU), Intel i915/Crocus/Iris and Xe where applicable, NVIDIA 340/580 and Nouveau, plus virtual graphics (VMware/virtio). The current NVIDIA 580 *open* modules support Turing and later; Maxwell/Pascal/Volta require the proprietary flavour for NVIDIA's driver, or an independently validated alternative such as Nouveau. Do not claim that open 580 covers those older cards. Evaluate further eligible NVIDIA families only with exact support lists, license constraints and hardware verification.
6. **Independent peripherals:** retain all earlier audio, ACPI, BIOS/UEFI, storage, network, DVB, USB, Bluetooth, firmware and input requirements. Hardware-specific audio/controller/display preferences should be resolved and, where needed, stored per detected machine while all shared application data stays together. Do not discard currently working drivers merely to simplify a graphics change.
7. **Security, maintenance and licensing:** preserve normal user security settings and compatible driver isolation; evaluate licenses and retain attribution for any reused code. Do not publish unvalidated images or mix libraries from incompatible builds. A successful incremental build is not proof of clean-build reproducibility or runtime operation.

### External reference implementations — source research, 2026-12-15/16

The following sources demonstrate individual building blocks, not a fully validated equivalent of this project's target. Where a commit is specified it identifies the inspected or recorded source revision; no external binary was tested as part of this research.

| Reference | Relevant existing solution | Limitation / decision |
| --- | --- | --- |
| [LibreELEC LE11 release](https://libreelec.tv/2023/03/06/libreelec-nexus-11-0-0/), [T400 support discussion (2022)](https://forum.libreelec.tv/thread/25765-t400-support/) | Historical X11 Generic supported multiple GPU vendors; automatic 470/340 NVIDIA PCI-ID selection documented by a LibreELEC maintainer. | Reuse the concept; an unknown ID must not blindly select an incompatible old driver. Historic X11 does not provide HDR passthrough. |
| [LibreELEC OpenGL core profile discussion (2025)](https://forum.libreelec.tv/thread/29484-using-opengl-core-profile-for-x86-generic-build/), [render-system discussion](https://forum.libreelec.tv/thread/29682-question-about-render-system/) | GBM with desktop OpenGL and HDR development; binary add-on compatibility and broad hardware testing explicitly identified as concerns. | Verify exact renderer, dependencies and add-on ABI rather than switching everything globally. |
| [Upstream LibreELEC Generic options](https://github.com/LibreELEC/LibreELEC.tv/blob/887b8169d290f31aee05cae573d7c34a7c37e60f/projects/Generic/devices/Generic/options), [Kodi package](https://github.com/LibreELEC/LibreELEC.tv/blob/887b8169d290f31aee05cae573d7c34a7c37e60f/packages/mediacenter/kodi/package.mk) | GBM path selected by DISPLAYSERVER=no; desktop GL option and modern GPU support. | Upstream recipe selects one windowing path; combining them requires device-scoped build and startup changes. |
| [LibreELEC-Hades](https://github.com/hadesdevls/LibreELEC-Hades/tree/7ec96f132bbe886883edcd80c178c5222bf28e5e) | Modern HDR/SDR support, PCI-selected NVIDIA stacks before module loading, matching userspace link manifests in /run/nvidia. See [stack-select](https://github.com/hadesdevls/LibreELEC-Hades/blob/7ec96f132bbe886883edcd80c178c5222bf28e5e/packages/graphics/nvidia/scripts/stack-select) and [stack-links](https://github.com/hadesdevls/LibreELEC-Hades/blob/7ec96f132bbe886883edcd80c178c5222bf28e5e/packages/graphics/nvidia/scripts/stack-links). | No 340 stack or verified X11/GBM automatic switching. Its 580 path uses the older GPU-compatible proprietary core; do not confuse it with our open-only 580 package. Avoid importing unrelated HDR/Dolby Vision patches or branding. |
| [PocketHandyBox](https://github.com/PocketHandyBox/pocket-handybox/blob/916558d01bae10e047763ac6c10b9e016e9b11ae/README.md) | Portable Debian/Devuan system, PCI-based selection and isolated SquashFS modules for NVIDIA 340/390/470/580. | Uses a different kernel for 340 (5.10); no proof of LibreELEC/Kodi or kernel-7.4 compatibility. |
| [Kodi-Docker Dockerfile](https://github.com/smallmain/kodi-docker/blob/37d7d59eed61f4f0757651bb8739d5e8ca9c4ef5/Dockerfile), [entrypoint](https://github.com/smallmain/kodi-docker/blob/37d7d59eed61f4f0757651bb8739d5e8ca9c4ef5/docker/entrypoint.sh) | One Kodi 21.3 build with X11/Wayland/GBM and GL, selectable backend and shared configuration volume. | Host kernel/drivers required; backend selection is configured rather than PCI-driven. |
| [Buildroot Kodi recipe](https://github.com/buildroot/buildroot/blob/a9ff53a13a95a6ed8c139bc05931d65d86cc31f7/package/kodi/kodi.mk) | Accumulates enabled GBM/Wayland/X11 platforms into KODI_CORE_PLATFORM_NAME and passes the complete list to CMake, with backend-specific dependencies. | Strong source reference for combined build configuration, not a guarantee of ION 340 operation or LibreELEC package integration. |
| [Official external-application discussion](https://forum.libreelec.tv/thread/30432-chromium-firefox-retroarch-supertuxkart-and-terminal-add-ons-for-le13/), [upstream externalhelper recipe](https://github.com/LibreELEC/LibreELEC.tv/blob/887b8169d290f31aee05cae573d7c34a7c37e60f/packages/addons/tools/externalhelper/package.mk) | Existing minimal Wayland sessions using labwc, wlroots, seatd and Flatpak while Kodi is stopped. | Upstream targets GBM rather than legacy X11; combine the two session policies without splitting apps or data. |
| [Batocera PCI lists](https://github.com/batocera-linux/nvidia-lists), [340 issue](https://github.com/batocera-linux/batocera.linux/issues/11062), [NVIDIA open-module official compatibility](https://github.com/NVIDIA/open-gpu-kernel-modules#compatible-gpus) | GPU-generation eligibility information and multi-driver experience. | No blanket compatibility guarantee; older closed-driver and kernel ABI constraints remain. |
| [Kodi standalone service examples](https://github.com/graysky2/kodi-standalone-service), [Debian Kodi](https://wiki.debian.org/Kodi) | Runtime backends and service selection references. | Not a portable LibreELEC solution by themselves. |
| [NVIDIA 340 community porting discussion](https://forums.developer.nvidia.com/t/nvidia-340-108-working-on-linux-6-17-community-kernel-patches-and-procfs-reload-fix/382931) | Community kernel compatibility work. | No proof of our complete GLX/VDPAU/7.4 runtime path. |

Additional references: [CB1-derived LibreELEC fork](https://github.com/dangerouslaser/intel-dv-libreelec) for multiple modern NVIDIA branches; [Kodi Linux build documentation](https://github.com/xbmc/xbmc/blob/master/docs/README.Linux.md) for backend options. The research did not identify a publicly documented system proven to satisfy all of the above requirements simultaneously, including NVIDIA 340 on kernel 7.4. This is a bounded search result, not a claim of worldwide novelty.

### Exact project source audit and reusable work

Audited project tree: `fb0a627da36e878c511b88fb553a36f20119a37c` (documentation-only successor to the U57 image source `f48637c0a08227d32ff6d7a09224c9f4bdf77715`).

- [Device options](https://github.com/Samui-67/LibreELEC.tv/blob/fb0a627da36e878c511b88fb553a36f20119a37c/projects/Generic/devices/ION-legacy/options) currently set DISPLAYSERVER=x11. [Kodi package](https://github.com/Samui-67/LibreELEC.tv/blob/fb0a627da36e878c511b88fb553a36f20119a37c/packages/mediacenter/kodi/package.mk) chooses X11 or GBM at compile time; the X11 ION build enables GLX/OpenGL, but GBM is not currently compiled into that image. Review GBM dependencies (GBM, DRM, EGL, libinput, xkbcommon, udev, libdisplay-info), appliance settings, power-key/udev handling, renderer registration and start environment, not merely a single flag.
- The exact Kodi source used by the U57 image, `4c614489bb7ca6ac0bce113b105bd617c8e0810f`, has [X11](https://github.com/xbmc/xbmc/blob/4c614489bb7ca6ac0bce113b105bd617c8e0810f/cmake/platform/linux/x11.cmake) and [GBM](https://github.com/xbmc/xbmc/blob/4c614489bb7ca6ac0bce113b105bd617c8e0810f/cmake/platform/linux/gbm.cmake) platform definitions supporting desktop GL. [ArchSetup.cmake](https://github.com/xbmc/xbmc/blob/4c614489bb7ca6ac0bce113b105bd617c8e0810f/cmake/scripts/linux/ArchSetup.cmake) disables VDPAU only when X11 is absent from the platform list and enables GLX for explicitly enabled VDPAU with X11. [CMakeLists.txt](https://github.com/xbmc/xbmc/blob/4c614489bb7ca6ac0bce113b105bd617c8e0810f/CMakeLists.txt) iterates platform source lists. Candidate configuration: `-DCORE_PLATFORM_NAME="x11 gbm" -DAPP_RENDER_SYSTEM=gl -DENABLE_VDPAU=ON -DENABLE_VAAPI=ON`. This is a proposed targeted configuration test, not a complete working build command; validate required dependencies, existing patches, GL/GLES/FFmpeg interactions, GLX and EGL isolation, runtime backend selection and ABI on both GPU classes.
- The existing device scripts `hardware-inventory`, `gpu-stack-select`, `nvidia-boot-policy`, `nvidia-boot-family`, `nvidia-open-load`, `nvidia-open-session`, `gpu-runtime-profile`, `xorg-select` and corresponding fixtures provide reusable inventory, PCI guards, module integrity, exclusivity and process-scoped graphics configuration. Actual 580 selection is invoked from the Xorg startup path; compare with early initramfs stack selection. Current 340 auto-path is restricted to the protected ION IDs; other legacy GPUs are not validated. The current policy identifies proprietary-only and other legacy NVIDIA candidates separately and routes those candidates to Nouveau, not to the open 580 package.
- Our [externalhelper recipe](https://github.com/Samui-67/LibreELEC.tv/blob/fb0a627da36e878c511b88fb553a36f20119a37c/packages/addons/tools/externalhelper/package.mk) currently disables the upstream compositor package dependencies for DEVICE=ION-legacy and uses the existing managed X11 implementation. Evaluate a device-scoped package containing both session capabilities, with backend selected at runtime; do not remove the working legacy integration.
- Preserve all successful fixes, inventories, tests, boot artwork and prior commits. No reset, rebase, force-push or blanket rollback is warranted by this audit.

### First repair gate — common D-Bus failure and ION crash

U57 image booted on both Ryzen 2400G and ION 330 but failed acceptance. Ryzen Kodi GUI and HDMI audio were reported working; system D-Bus, network, LibreELEC settings and the power menu did not operate normally. ION repeatedly crashed in the UTF-32/gconv path. Device logs reported refusal at /run/dbus/system_bus_socket; individual consequences and common root cause are still unproven.

- Source-level comparison shows systemd 262.2 and glibc 2.44 recipes identical between the current 6.6 and kernel-7 branch versions. D-Bus 1.16.4 is installed in staged images; prior U61–U64 hash and configuration checks are recorded in the implementation log. Hades uses systemd 262.2 too. These observations do not establish loaded-binary identity or rule out build/runtime differences. Do not substitute glibc, gconv, D-Bus or NVIDIA TLS components on suspicion.
- [Current kodi-autostart.service](https://github.com/Samui-67/LibreELEC.tv/blob/fb0a627da36e878c511b88fb553a36f20119a37c/packages/mediacenter/kodi/system.d/kodi-autostart.service) is ordered after network-online.target and graphical.target. Its dependency on the normal boot path could impede diagnostics when services fail; this is a hypothesis, not a proven explanation for the earlier zero-byte capture. The prepared U65 boot diagnostic is pending on Ryzen.
- Use an independent temporary diagnostic service on STORAGE, if needed, without a dependency on Kodi, Xorg or network-online. Preserve the original user autostart, verify that the service was loaded and output was flushed, capture the boot ID and hardware identity, complete journal, failed units, D-Bus service/socket state, /run/dbus and Unix socket state, effective unit overrides, dependent services, kernel and hardware driver bindings, actual interfaces/storage, loader errors and ABI evidence. Use the supported [LibreELEC custom systemd service mechanism](https://wiki.libreelec.tv/configuration/hidden-wifi) and [systemd socket activation documentation](https://www.freedesktop.org/software/systemd/man/latest/systemd.socket.html). This diagnostic service is proposed, not installed or tested here. Remove its temporary files after capture and preserve original configuration. Keep raw device logs private.
- Determine the first D-Bus failure (missing listener, launch failure, timeout, dependency, permissions, loader or crash) from actual runtime evidence. Connection refused alone is not a root-cause diagnosis. Verify the repaired bus with a real method call, then dependent services independently.
- For ION, test UTF-32 conversion separately from Kodi/graphics with the matching target libraries and compare to the healthy reference; inspect the actual loaded libraries and crash address/backtrace. The presence of libnvidia-tls in another thread is not proof that it caused the crash. No verified exact matching public fix was found.
- Initially limit active root-cause analysis to one hour, then review the evidence before further builds. Do not make multiple unrelated source changes in a single troubleshooting attempt. No speculative full rebuild.

### Acceptance matrix and execution order

| Gate | Mandatory evidence |
| --- | --- |
| A — common base | Same USB boots on ION, Ryzen and further available platforms; system bus method call succeeds, network/storage/power/services operate; no ION Kodi crash. Cross-check actual module/firmware bindings and functionality. |
| B — graphics | Automatic eligible driver/backend selection; ION native GLX/VDPAU; compatible modern GBM/EGL with hardware decoding; no accidental software fallback or mixed NVIDIA kernel/userspace families. Correct HDR where supported and SDR where not. |
| C — one installation | On ION install a test add-on/application and create a Kodi setting, media/watched record, browser preference and RetroArch save. Clean shutdown, physically move the same USB device to AMD/Intel/NVIDIA hardware, verify all artifacts and user preferences without reinstall or separate profile; modify them there and verify on return to ION. Record any intentionally hardware-specific settings. |
| D — external sessions | All four launcher applications start in the suitable graphics session, use supported acceleration, access shared data, support controllers and restore Kodi display/audio on repeated exit; validate runtime extension selection and audio handover. |
| E — broader platform regression | Test old/new AMD/Intel/NVIDIA, UEFI/BIOS, laptop/desktop/mini PC and relevant peripherals as available. Record exact PCI IDs, source commit, driver/backend, individual test results and unsupported cases rather than declaring blanket support. |
| F — reproducibility/release | Static and isolated package tests precede expensive image build; final artifact identities/checksums, clean reproducibility, licensing and actual hardware acceptance required before any public binary release. |

This research and contract supplement the [implementation and incident history](UNIVERSAL-HARDWARE-IMPLEMENTATION.md). They do not change runtime behavior. The existing build command, README, other branches and functional reference are preserved. No new code, binaries, private logs or artwork were imported; source reuse is subject to review and attribution. All new justified corrections must be small, traceable commits on the active experimental branch with a numbered Universal log and measured acceptance evidence.

**Preserve. Repair. Improve. Reuse.**
