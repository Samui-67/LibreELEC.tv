# Universal x86-64 hardware implementation

## UH-001 — Read-only hardware inventory

Baseline: `a7dd2b9d5394cd4e5a4b1b1a638705ab632c3312` (ion-legacy-kernel7).

Problem: the device name does not identify the active GPU, sound hardware or chipset. The existing Xorg configuration uses a first-event-wins marker, the ION Mesa recipe builds swrast only, and the Flatpak helper requests a fixed NVIDIA 340 GL extension. Changing driver selection before establishing hardware identity would risk the working ION stack.

Change: add `/usr/lib/ion-legacy/hardware-inventory`, a POSIX shell diagnostic included via the existing device filesystem overlay, plus host fixture tests. It reads sysfs only; no driver loads, binds, service changes, dependencies, or startup hooks. PCI devices are identified by BDF, vendor/device IDs, class and bound driver. Non-display devices are classified independently (audio, bridges, storage, network, USB controllers, SMBus, system and other). ALSA card IDs and device paths and USB audio interfaces are reported separately. The NVIDIA profile uses the loaded module version, not a guess based on PCI vendor. A sole boot-VGA hint or sole display device is a candidate only; ambiguous multi-GPU systems are explicitly reported. No candidate is asserted to be the GPU actually driving Xorg.

Output is tab-separated: GPU (BDF, vendor, device, class, boot_vga, bound driver, profile); PCI (BDF, vendor, device, class, bound driver, role); CANDIDATE (BDF or none, reason); ALSA (card, ID, sysfs-relative device path); USB-AUDIO (interface, bound driver). Unknown and unbound states are explicit. Run the helper without arguments for live sysfs; an optional alternate sysfs root is for fixture testing.

Validation: `tests/test-ion-hardware-inventory.sh` exercises twelve synthetic sysfs scenarios, including 340.108, other/unknown NVIDIA versions, i915, Xe, AMD, Nouveau, unknown and ambiguous GPUs, plus independent PCI/ALSA/USB sound and chipset inventory. Host shell fixture tests passed in the preparation environment (dash and BusyBox ash); these are not target image or physical hardware tests. Repeat locally before committing and on the target after a private image build. The commit containing this document identifies the change; no image build or runtime integration is claimed.

Open: ACPI/platform/codec and firmware inventory, actual Xorg GPU and connector selection, NVIDIA module and ABI isolation, hardware Mesa and video decoding, modern/legacy ALSA and Bluetooth userspace, chipset/firmware and boot coverage, Flatpak GPU/audio/display profiles. Do not remove ION-specific behavior until regression-tested. No driver support is added by this diagnostic alone.

## Efficiency and acceptance measurements

Record baseline and candidate using the same machine, media, display mode and settings. Compare compressed image and SYSTEM size, boot time to usable Kodi, idle RAM and CPU, ZRAM behavior, video dropped frames/deinterlacing, loaded modules and firmware, and repeated audio handover. Record actual GL renderer and decode backend independently. Any regression must be explained and investigated; no arbitrary threshold is asserted without measurements. Preserve online add-on compatibility, branding and the x86-64 baseline. Keep boot-critical drivers available early and optional drivers modular when practical. No public binary release without licensing review.

### UH-001 follow-up — FIREBAT host inventory, 2026-12-14

The first twelve fixture scenarios passed locally on the development host. The Debian host inventory reports AMD 1002:1900 (amdgpu), two HDA controllers, AMD 1022:15e2 (snd_pci_ps), SMBus, Intel igc Ethernet, Realtek rtw89_8852be, NVMe, xHCI and USB4 controllers. These are host observations, not LibreELEC target validation. PCI class 0480 was initially classified as other despite the AMD audio binding; class 0c0340 was not distinguished from ordinary USB controllers. Recognize the AMD ACP ID and sound drivers for class 0480, without treating all multimedia-other devices as audio. Report USB4 separately. The additional fixture and live-host assertions passed before this commit. No driver loading or boot integration was changed.

## UH-002 — Initial modular audio and chipset coverage

The FIREBAT Debian host reports an AMD ACP device (1022:15e2, snd_pci_ps) and USB4 controllers. Source configuration lacked SND_SOC_AMD_PS and USB4. Enable those options as modules, alongside three disabled legacy SiS SMBus controller drivers (I2C_SIS5595, I2C_SIS630, I2C_SIS96X). Keep existing built-in storage and chipset drivers, audio codecs and NVIDIA MCP support unchanged. The SiS modules are compatibility candidates, not detected FIREBAT devices.

Validation: both baseline and candidate were normalized using the pinned Linux 7.4-rc6 source and target compiler in separate temporary Kconfig output directories. All five requested options remained modular; no previously enabled normalized symbol was disabled or downgraded. Source config records the five requested options; dependency resolution is performed by Kconfig during the real build. Normalized delta:

```text
 I2C_SIS5595 n -> m
 I2C_SIS630 n -> m
 I2C_SIS96X n -> m
 SND_SOC_AMD_PS n -> m
 USB4 n -> m
+DRM_DISPLAY_DP_TUNNEL y
+DRM_I915_DP_TUNNEL y
+DRM_XE_DP_TUNNEL y
+SND_AMD_SOUNDWIRE_ACPI m
+SND_SOC_ACPI_AMD_MATCH m
+SND_SOC_ACPI_AMD_SDCA_QUIRKS y
+SND_SOC_AMD_PS_MACH n
+SND_SOC_AMD_SOUNDWIRE_LINK_BASELINE m
+USB4_CONFIGFS m
+USB4_DEBUGFS_WRITE n
+USB4_DMA_TEST n
+USB4_NET n
+USB4_STREAM n
```

Open: compile and inspect installed modules and aliases, confirm firmware/topology (including AMD ACP and Intel SOF), expand additional audio machine/codec and chipset drivers, and test actual output and USB4 on target hardware. GPU firmware must be available when built-in DRM probes; broad firmware is not enabled blindly here. No image build, Mesa change, active GPU selection, Bluetooth audio or runtime proof is claimed. The existing private image is not rebuilt or replaced.

## UH-003 — Expanded audio/platform configuration and ALSA UCM

Enable additional audio and USB4 networking candidates in independent Kconfig groups: SoundWire, AMD ACP generations and machine support, Intel/AMD SOF, Intel AVS, Cirrus HDA and FireWire audio. Only groups whose requested values survive olddefconfig and preserve every previously enabled symbol are accepted. A dependency may promote a requested module to built-in; actual resolved values are recorded in the delta. Deferred groups are not implemented and need individual dependency review. The persisted source configuration was normalized in a third isolated output directory and compared with the accepted candidate. No active build or kernel tree was changed.

Group results:

```text
ACCEPTED soundwire: SOUNDWIRE=m
DEFERRED amd-acp5: SND_SOC_AMD_ACP5x=m
DEFERRED amd-acp6: SND_SOC_AMD_ACP6x=m
ACCEPTED amd-acp7: SND_SOC_AMD_ACP7X=m
ACCEPTED amd-ps-machine: SND_SOC_AMD_PS_MACH=m
ACCEPTED sof-core: SND_SOC_SOF_TOPLEVEL=y
ACCEPTED sof-intel: SND_SOC_SOF_INTEL_TOPLEVEL=y
DEFERRED sof-intel-APL: SND_SOC_SOF_APL=m
DEFERRED sof-intel-CNL: SND_SOC_SOF_CNL=m
DEFERRED sof-intel-ICL: SND_SOC_SOF_ICL=m
DEFERRED sof-intel-TGL: SND_SOC_SOF_TGL=m
DEFERRED sof-intel-ADL: SND_SOC_SOF_ADL=m
DEFERRED sof-intel-MTL: SND_SOC_SOF_MTL=m
DEFERRED sof-intel-LNL: SND_SOC_SOF_LNL=m
ACCEPTED sof-amd: SND_SOC_SOF_AMD_TOPLEVEL=y
DEFERRED sof-amd-RENOIR: SND_SOC_SOF_AMD_RENOIR=m
DEFERRED sof-amd-REMBRANDT: SND_SOC_SOF_AMD_REMBRANDT=m
DEFERRED sof-amd-VANGOGH: SND_SOC_SOF_AMD_VANGOGH=m
DEFERRED sof-amd-ACP63: SND_SOC_SOF_AMD_ACP63=m
DEFERRED sof-amd-ACP70: SND_SOC_SOF_AMD_ACP70=m
ACCEPTED avs-hda: SND_SOC_INTEL_AVS_MACH_HDAUDIO=m
ACCEPTED avs-dmic: SND_SOC_INTEL_AVS_MACH_DMIC=m
ACCEPTED cirrus-hda: SND_HDA_CODEC_CS8409=m
ACCEPTED firewire-tascam: SND_FIREWIRE_TASCAM=m
ACCEPTED firewire-motu: SND_FIREWIRE_MOTU=m
ACCEPTED usb4-network: USB4_NET=m

```

Normalized Kconfig delta:

```text
 SND_FIREWIRE_MOTU n -> m
 SND_FIREWIRE_TASCAM n -> m
 SND_HDA_CODEC_CS8409 n -> m
 SND_SOC_AMD_ACP7X n -> m
 SND_SOC_AMD_PS_MACH n -> m
 SND_SOC_INTEL_AVS_MACH_DMIC n -> m
 SND_SOC_INTEL_AVS_MACH_HDAUDIO n -> m
 SND_SOC_SOF_TOPLEVEL n -> y
 SOUNDWIRE n -> m
 USB4_NET n -> m
+MFD_CS42L43_SDW n
+SND_FIREWIRE_LIB m
+SND_SOC_CS35L56_SDW n
+SND_SOC_CS42L42_SDW n
+SND_SOC_ES9356 n
+SND_SOC_MAX98363 n
+SND_SOC_MAX98373_SDW n
+SND_SOC_PM4125_SDW n
+SND_SOC_RT1017_SDCA_SDW n
+SND_SOC_RT1308_SDW n
+SND_SOC_RT1316_SDW n
+SND_SOC_RT1318_SDW n
+SND_SOC_RT1320_SDW n
+SND_SOC_RT5682_SDW n
+SND_SOC_RT700_SDW n
+SND_SOC_RT711_SDCA_SDW n
+SND_SOC_RT711_SDW n
+SND_SOC_RT712_SDCA_DMIC_SDW n
+SND_SOC_RT712_SDCA_SDW n
+SND_SOC_RT715_SDCA_SDW n
+SND_SOC_RT715_SDW n
+SND_SOC_RT721_SDCA_SDW n
+SND_SOC_RT722_SDCA_SDW n
+SND_SOC_SDCA_CLASS n
+SND_SOC_SDW_MOCKUP n
+SND_SOC_SN624X_SDCA_SDW n
+SND_SOC_SOF_ACPI n
+SND_SOC_SOF_AMD_TOPLEVEL y
+SND_SOC_SOF_INTEL_TOPLEVEL y
+SND_SOC_SOF_PCI n
+SND_SOC_TAC5XX2_SDW n
+SND_SOC_TAS2783_SDW n
+SND_SOC_WCD937X_SDW n
+SND_SOC_WCD938X_SDW n
+SND_SOC_WCD939X_SDW n
+SND_SOC_WSA881X n
+SND_SOC_WSA883X n
+SND_SOC_WSA884X n
+SOUNDWIRE_AMD n
+SOUNDWIRE_INTEL n
+SOUNDWIRE_QCOM n
```

Include the existing alsa-ucm-conf package in the ION device image for ALSA use-case profiles. This is not a substitute for DSP firmware or binary topology files. The existing kernel recipe embeds only Intel microcode for ION; early GPU firmware and SOF/ACP firmware/topology selection remain open. No new firmware is installed in this commit. Audit the pinned firmware package, boot-phase availability, size and license before changing its selection. Verify UCM installation, module aliases, ALSA playback, Bluetooth and application audio handover after building. No module compilation, target boot, runtime test, or public binary release is claimed.
