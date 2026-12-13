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
