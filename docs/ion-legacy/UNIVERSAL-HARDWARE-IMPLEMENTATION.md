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

## UH-004 — Correct SOF bus dependencies and case-sensitive ACP symbols

UH-003 deferred ACP5x/ACP6x and SOF platform options. The pinned kernel scripts/config uppercases symbols unless --keep-case is passed; ACP5x and ACP6x are case-sensitive. Intel SOF platform symbols use full names (e.g. APOLLOLAKE, TIGERLAKE, ALDERLAKE), and PCI/ACPI enumeration must be enabled first. Sources at Linux commit 292ac9b693fa0ccb541abb54c60a8507507ce364: scripts/config, sound/soc/amd/Kconfig, sound/soc/sof/{Kconfig,intel/Kconfig,amd/Kconfig}, drivers/soundwire/Kconfig. Apply modular enumeration, supported platform and codec selections using independent Kconfig groups and verify the source roundtrip. Exclude Intel SOF developer-only Skylake/Kaby Lake, Broadwell (not recommended for distributions) and Merrifield (not a target). Preserve existing SST, AVS and HDA configuration; no forced DSP selection. The only allowed reduction is the AMD SOF tristate menu from y to m when SOUNDWIRE_AMD=m requires that limit; no formerly enabled implementation symbol may be reduced. This is a deliberate documented menu dependency change, not a driver regression waiver.

Group results:

```text
ACCEPTED amd-acp5: SND_SOC_AMD_ACP5x=m
ACCEPTED amd-acp6: SND_SOC_AMD_ACP6x=m
DEFERRED amd-vangogh-machine: SND_SOC_AMD_VANGOGH_MACH=m
ACCEPTED amd-yellowcarp-machine: SND_SOC_AMD_YC_MACH=m
ACCEPTED soundwire-amd: SOUNDWIRE_AMD=m SND_SOC_SOF_AMD_TOPLEVEL=m
ACCEPTED soundwire-intel: SOUNDWIRE_INTEL=m
ACCEPTED sof-pci: SND_SOC_SOF_PCI=m SND_SOC_SOF_SKYLAKE=n SND_SOC_SOF_KABYLAKE=n SND_SOC_SOF_MERRIFIELD=n
ACCEPTED sof-acpi: SND_SOC_SOF_ACPI=m SND_SOC_SOF_BAYTRAIL=m SND_SOC_SOF_BROADWELL=n
ACCEPTED sof-intel-APOLLOLAKE: SND_SOC_SOF_APOLLOLAKE=m
ACCEPTED sof-intel-GEMINILAKE: SND_SOC_SOF_GEMINILAKE=m
ACCEPTED sof-intel-CANNONLAKE: SND_SOC_SOF_CANNONLAKE=m
ACCEPTED sof-intel-COFFEELAKE: SND_SOC_SOF_COFFEELAKE=m
ACCEPTED sof-intel-COMETLAKE: SND_SOC_SOF_COMETLAKE=m
ACCEPTED sof-intel-ICELAKE: SND_SOC_SOF_ICELAKE=m
ACCEPTED sof-intel-JASPERLAKE: SND_SOC_SOF_JASPERLAKE=m
ACCEPTED sof-intel-TIGERLAKE: SND_SOC_SOF_TIGERLAKE=m
ACCEPTED sof-intel-ELKHARTLAKE: SND_SOC_SOF_ELKHARTLAKE=m
ACCEPTED sof-intel-ALDERLAKE: SND_SOC_SOF_ALDERLAKE=m
ACCEPTED sof-intel-METEORLAKE: SND_SOC_SOF_METEORLAKE=m
ACCEPTED sof-intel-LUNARLAKE: SND_SOC_SOF_LUNARLAKE=m
ACCEPTED sof-intel-PANTHERLAKE: SND_SOC_SOF_PANTHERLAKE=m
ACCEPTED sof-intel-NOVALAKE: SND_SOC_SOF_NOVALAKE=m
ACCEPTED sof-hda: SND_SOC_SOF_HDA_LINK=y SND_SOC_SOF_HDA_AUDIO_CODEC=y
ACCEPTED sof-intel-soundwire: SND_SOC_SOF_INTEL_SOUNDWIRE=m
ACCEPTED sof-amd-RENOIR: SND_SOC_SOF_AMD_RENOIR=m
ACCEPTED sof-amd-REMBRANDT: SND_SOC_SOF_AMD_REMBRANDT=m
ACCEPTED sof-amd-VANGOGH: SND_SOC_SOF_AMD_VANGOGH=m
ACCEPTED sof-amd-ACP63: SND_SOC_SOF_AMD_ACP63=m
ACCEPTED sof-amd-ACP70: SND_SOC_SOF_AMD_ACP70=m
ACCEPTED sof-amd-ACP7X: SND_SOC_SOF_AMD_ACP7X=m
ACCEPTED sof-amd-soundwire: SND_SOC_SOF_AMD_SOUNDWIRE=m
ACCEPTED acp-soundwire: SND_SOC_AMD_SOUNDWIRE=m
ACCEPTED codec-RT700_SDW: SND_SOC_RT700_SDW=m
ACCEPTED codec-RT711_SDW: SND_SOC_RT711_SDW=m
ACCEPTED codec-RT711_SDCA_SDW: SND_SOC_RT711_SDCA_SDW=m
ACCEPTED codec-RT712_SDCA_SDW: SND_SOC_RT712_SDCA_SDW=m
ACCEPTED codec-RT712_SDCA_DMIC_SDW: SND_SOC_RT712_SDCA_DMIC_SDW=m
ACCEPTED codec-RT715_SDW: SND_SOC_RT715_SDW=m
ACCEPTED codec-RT715_SDCA_SDW: SND_SOC_RT715_SDCA_SDW=m
ACCEPTED codec-RT721_SDCA_SDW: SND_SOC_RT721_SDCA_SDW=m
ACCEPTED codec-RT722_SDCA_SDW: SND_SOC_RT722_SDCA_SDW=m
ACCEPTED codec-RT1308_SDW: SND_SOC_RT1308_SDW=m
ACCEPTED codec-RT1316_SDW: SND_SOC_RT1316_SDW=m
ACCEPTED codec-RT1318_SDW: SND_SOC_RT1318_SDW=m
ACCEPTED codec-RT1320_SDW: SND_SOC_RT1320_SDW=m
ACCEPTED codec-RT5682_SDW: SND_SOC_RT5682_SDW=m
ACCEPTED codec-CS35L56_SDW: SND_SOC_CS35L56_SDW=m
ACCEPTED codec-MAX98373_SDW: SND_SOC_MAX98373_SDW=m

```

Normalized Kconfig delta:

```text
 SND_SOC_AMD_ACP5x n -> m
 SND_SOC_AMD_ACP6x n -> m
 SND_SOC_CS35L56_SDW n -> m
 SND_SOC_MAX98373_SDW n -> m
 SND_SOC_RT1308_SDW n -> m
 SND_SOC_RT1316_SDW n -> m
 SND_SOC_RT1318_SDW n -> m
 SND_SOC_RT1320_SDW n -> m
 SND_SOC_RT5682_SDW n -> m
 SND_SOC_RT700_SDW n -> m
 SND_SOC_RT711_SDCA_SDW n -> m
 SND_SOC_RT711_SDW n -> m
 SND_SOC_RT712_SDCA_DMIC_SDW n -> m
 SND_SOC_RT712_SDCA_SDW n -> m
 SND_SOC_RT715_SDCA_SDW n -> m
 SND_SOC_RT715_SDW n -> m
 SND_SOC_RT721_SDCA_SDW n -> m
 SND_SOC_RT722_SDCA_SDW n -> m
 SND_SOC_SOF_ACPI n -> m
 SND_SOC_SOF_AMD_TOPLEVEL y -> m
 SND_SOC_SOF_PCI n -> m
 SOUNDWIRE_AMD n -> m
 SOUNDWIRE_INTEL n -> m
+CRC8 m
+FUEL_GAUGE_STC3117 n
+FW_CS_DSP m
+REGMAP_SOUNDWIRE m
+REGMAP_SOUNDWIRE_MBQ m
+SND_INTEL_BYT_PREFER_SOF n
+SND_SOC_AMD_SOUNDWIRE m
+SND_SOC_AMD_YC_MACH m
+SND_SOC_CS35L56 m
+SND_SOC_CS35L56_CAL_DEBUGFS n
+SND_SOC_CS35L56_CAL_PERFORM_CTRL n
+SND_SOC_CS35L56_CAL_SET_CTRL n
+SND_SOC_CS35L56_SHARED m
+SND_SOC_CS_AMP_LIB m
+SND_SOC_HDAC_HDA m
+SND_SOC_INTEL_CML_LP_DA7219_MAX98357A_MACH n
+SND_SOC_INTEL_EHL_RT5660_MACH n
+SND_SOC_INTEL_GLK_DA7219_MAX98357A_MACH n
+SND_SOC_INTEL_GLK_RT5682_MAX98357A_MACH n
+SND_SOC_INTEL_SKL_HDA_DSP_GENERIC_MACH n
+SND_SOC_INTEL_SOF_CML_RT1011_RT5682_MACH n
+SND_SOC_INTEL_SOF_CS42L42_MACH n
+SND_SOC_INTEL_SOF_DA7219_MACH n
+SND_SOC_INTEL_SOF_ES8336_MACH n
+SND_SOC_INTEL_SOF_NAU8825_MACH n
+SND_SOC_INTEL_SOF_PCM512x_MACH n
+SND_SOC_INTEL_SOF_RT5682_MACH n
+SND_SOC_INTEL_SOF_SSP_AMP_MACH n
+SND_SOC_INTEL_SOF_WM8804_MACH n
+SND_SOC_MAX98373 m
+SND_SOC_RT700 m
+SND_SOC_RT711 m
+SND_SOC_RT715 m
+SND_SOC_RT_SDW_COMMON m
+SND_SOC_SDW_UTILS m
+SND_SOC_SOF m
+SND_SOC_SOF_ACPI_DEV m
+SND_SOC_SOF_ACP_PROBES m
+SND_SOC_SOF_ALDERLAKE m
+SND_SOC_SOF_AMD_ACP63 m
+SND_SOC_SOF_AMD_ACP70 m
+SND_SOC_SOF_AMD_ACP7X m
+SND_SOC_SOF_AMD_COMMON m
+SND_SOC_SOF_AMD_REMBRANDT m
+SND_SOC_SOF_AMD_RENOIR m
+SND_SOC_SOF_AMD_SOUNDWIRE m
+SND_SOC_SOF_AMD_SOUNDWIRE_LINK_BASELINE m
+SND_SOC_SOF_AMD_VANGOGH m
+SND_SOC_SOF_APOLLOLAKE m
+SND_SOC_SOF_BAYTRAIL m
+SND_SOC_SOF_BROADWELL n
+SND_SOC_SOF_CANNONLAKE m
+SND_SOC_SOF_CLIENT m
+SND_SOC_SOF_COFFEELAKE m
+SND_SOC_SOF_COMETLAKE m
+SND_SOC_SOF_COMPRESS y
+SND_SOC_SOF_DEBUG_PROBES m
+SND_SOC_SOF_DEVELOPER_SUPPORT n
+SND_SOC_SOF_ELKHARTLAKE m
+SND_SOC_SOF_GEMINILAKE m
+SND_SOC_SOF_HDA m
+SND_SOC_SOF_HDA_AUDIO_CODEC y
+SND_SOC_SOF_HDA_COMMON m
+SND_SOC_SOF_HDA_GENERIC m
+SND_SOC_SOF_HDA_LINK y
+SND_SOC_SOF_HDA_LINK_BASELINE m
+SND_SOC_SOF_HDA_MLINK m
+SND_SOC_SOF_HDA_PROBES m
+SND_SOC_SOF_ICELAKE m
+SND_SOC_SOF_INTEL_APL m
+SND_SOC_SOF_INTEL_ATOM_HIFI_EP m
+SND_SOC_SOF_INTEL_CNL m
+SND_SOC_SOF_INTEL_COMMON m
+SND_SOC_SOF_INTEL_HIFI_EP_IPC m
+SND_SOC_SOF_INTEL_ICL m
+SND_SOC_SOF_INTEL_LNL m
+SND_SOC_SOF_INTEL_MTL m
+SND_SOC_SOF_INTEL_NVL m
+SND_SOC_SOF_INTEL_PTL m
+SND_SOC_SOF_INTEL_SOUNDWIRE m
+SND_SOC_SOF_INTEL_SOUNDWIRE_LINK_BASELINE m
+SND_SOC_SOF_INTEL_TGL m
+SND_SOC_SOF_IPC3 y
+SND_SOC_SOF_IPC4 y
+SND_SOC_SOF_JASPERLAKE m
+SND_SOC_SOF_KABYLAKE n
+SND_SOC_SOF_LUNARLAKE m
+SND_SOC_SOF_MERRIFIELD n
+SND_SOC_SOF_METEORLAKE m
+SND_SOC_SOF_NOVALAKE m
+SND_SOC_SOF_PANTHERLAKE m
+SND_SOC_SOF_PCI_DEV m
+SND_SOC_SOF_PROBE_WORK_QUEUE y
+SND_SOC_SOF_SKYLAKE n
+SND_SOC_SOF_TIGERLAKE m
+SND_SOC_SOF_XTENSA m
+SND_SOC_WM_ADSP m
+SND_SOF_SOF_HDA_SDW_BPT m
+SOUNDWIRE_CADENCE m
+SOUNDWIRE_GENERIC_ALLOCATION m
```

Firmware path declarations are captured in the local log and separate private evidence file. The firmware audit from UH-003 found no intel/sof or intel/sof-tplg in the pinned linux-firmware cache; AMD SOF directories exist but completeness is not verified. Do not build or boot the expanded audio stack until suitable firmware/topology and userspace integration have been resolved. No module compilation, target boot, runtime test, or public binary release is claimed.

## UH-005 — Runtime firmware selection and Intel SOF firmware package

UH-004 enabled modular DSP, ACP and SoundWire configurations; firmware was not yet packaged. The pinned linux-firmware 20261124 cache contains AMD/Intel GPU families and AMD SOF files but lacks Intel SOF. Extend only the ION-legacy x86-64 firmware list, retaining the upstream defaults. Validate selected families and dereferenced paths against the pinned cache. Add a device-local Intel SOF package from upstream sof-bin v2026.09.2. The archive SHA-256 is pinned to the Freedesktop SDK sof-firmware component reference (https://freedesktop-sdk.gitlab.io/documentation/reference/api-reference/fdsdk/elements/components/sof-firmware.html), and the actual archive must match before staging. Copy firmware, topology and library trees with symlinks preserved; exclude host tools. The standalone staging test checks the actual authenticated payload, not a synthetic file list. Add the package to the existing device's ADDITIONAL_PACKAGES. No other device or branch is changed.

This is runtime firmware integration only. Built-in i915/amdgpu/radeon need a separate early-firmware or modular-probe solution before target boot; do not embed all graphics firmware in the resident kernel merely to make probes succeed. AMD early microcode and firmware overlay/cleanup ordering also require separate verification. Intel AVS topology completeness, the deferred Van Gogh machine driver, codec-specific firmware, Bluetooth and real audio output remain open. No target build, module load or hardware compatibility claim is made. Preserve the existing ION boot graphics and original NVIDIA stack. Do not publish a binary image.

Selected runtime firmware families (pinned cache):

```text
# UH-005: runtime firmware families for the universal x86-64 image.
# Retain the upstream default any.dat and x86_64.dat selections.
amdgpu
i915
xe
radeon
amd-ucode
amd/sof
amd/sof-tplg
intel/avs
cirrus
```

## UH-006 — Early x86 firmware and modular DRM preflight

UH-005 provides runtime GPU and DSP firmware, but built-in DRM probes precede the normal SYSTEM firmware path. The current ION kernel recipe also embeds Intel microcode only. Linux 7.4 AMD early microcode explicitly checks `firmware_request_builtin()` before searching the early initrd. Restore the existing x86 kernel-firmware unpack dependency for ION-legacy and extend the ION-only early firmware selection to AMD microcode and the small e100/rtl_nic firmware families already used by the Generic kernel recipe. Preserve Intel microcode selection. Copy only the listed families, never embed the large GPU trees; derive the manifest from the current input files so stale build files cannot become new embedded firmware. Validate the extracted recipe block against the actual pinned cache in a temporary directory, including the complete generated manifest and byte hashes. A full kernel build and actual early microcode update remain unverified.

The next DRM integration requires converting built-in i915/amdgpu/radeon to modules and ensuring they probe after kernel-overlays-setup and SYSTEM firmware are available. An isolated olddefconfig experiment below records the actual dependency changes without applying any of them to the production kernel configuration. Xorg/udev selection, DRM symbol availability for NVIDIA 340, GPU firmware probe timing, boot splash regression, and runtime validation are explicit gates. No other branch, device or previously tested artifact is modified; no image is published.

Modular DRM configuration preflight (not applied):

```text
 CEC_CORE y -> m
 DRM_AMDGPU y -> m
 DRM_BUDDY y -> m
 DRM_DISPLAY_HELPER y -> m
 DRM_EXEC y -> m
 DRM_I915 y -> m
 DRM_PANEL_BACKLIGHT_QUIRKS y -> m
 DRM_RADEON y -> m
 DRM_SCHED y -> m
 DRM_SUBALLOC_HELPER y -> m
```

## UH-007 — Modular Intel and AMD DRM configuration

The existing built-in i915, amdgpu and radeon drivers can probe before SYSTEM firmware is available. UH-006 demonstrated exactly ten y-to-m transitions (three GPU drivers and seven shared DRM/CEC helpers). Apply only the three explicit GPU module choices and require a fresh isolated olddefconfig from the actual source configuration to reproduce the complete reviewed delta. Retain DRM core, firmware loader, module loading, existing Xe module and disabled Nouveau state. No storage, audio or other normalized configuration change is accepted in this step.

The legacy NVIDIA module's imports from the previous build are inspected against export definitions in the pinned DRM/CEC source for potentially modularized helpers. This is a conservative source-only check, not a proof of the new module's symbol availability or ABI; the next kernel build must verify Module.symvers, module dependencies and modpost, and an ION boot must verify loading, GLX and VDPAU. Kernel overlays are prepared before switch_root; the runtime image must still prove that udev probes the new DRM modules after firmware is visible. No changes to the existing Xorg startup, proprietary driver payload or boot splash in this step. Nouveau remains disabled until conflict prevention is implemented. No full build or physical hardware validation performed here.

Validated normalized delta:

```text
 CEC_CORE y -> m
 DRM_AMDGPU y -> m
 DRM_BUDDY y -> m
 DRM_DISPLAY_HELPER y -> m
 DRM_EXEC y -> m
 DRM_I915 y -> m
 DRM_PANEL_BACKLIGHT_QUIRKS y -> m
 DRM_RADEON y -> m
 DRM_SCHED y -> m
 DRM_SUBALLOC_HELPER y -> m
```

## UH-008 — Mesa hardware backends and dual video interfaces

The ION device-local Mesa 24.0.9 recipe provided only swrast, without hardware Gallium drivers, LLVM or Gallium VA. Migrate to the existing pinned upstream Mesa 26.3.2 recipe (SHA-256 a517285df253e605b5f5cb3ed600c2b2d44540e32ce46aa118d244bec89b103d) so the generic dependency, patch, host-tool and codec configuration is shared instead of duplicated. The first UH-008 attempt stopped before edits because the device recipe also contained the Mesa 24.0.9 glibc C23 call_once patch (blob f863e40df8ef40d617efa226a689122e206de1a8). The corrected migration checks the complete tracked inventory and patch applicability against the hash-verified Mesa archive. Patch disposition: ARCHIVED_REVERSE_APPLIES; unchanged patch preserved at docs/ion-legacy/archived-patches/mesa-24.0.9/0001-glibc-c23-call-once.patch. An archived patch is not applied automatically; glibc C23 compilation is still a mandatory build gate. If patch context differs and the fix cannot be verified, the migration stops before edits. Add ION-only GLVND and llvmpipe software fallback; keep the independent NVIDIA 340.108 GLX/VDPAU libraries, Xorg 1.20.14 and x86-64 CPU baseline unchanged. Do not yet enable GLES or Vulkan, since legacy GLES library ownership and NVIDIA/Xorg isolation require separate work. Nouveau and newer proprietary NVIDIA are not enabled in this commit.

The explicit device driver set is crocus, i915, iris, r300, r600, radeonsi, nvidia-legacy, vmware and virtio. The existing graphics function now enables both VAAPI and VDPAU in Kodi/FFmpeg and the upstream Intel i965/iHD package dependencies; Radeon VA comes from Mesa. Actual Mesa source archive hash and Gallium option choices are checked; proposed options and recipe pass Bash syntax validation and the graphics flag function passes a source-only test. This is not a Meson configure or package build. Newer GPU coverage (especially Xe generations), LLVM and CPU ISA baseline, Xorg GLX ABI compatibility, real VA/VDPAU output, package footprint, all installed library links, and deterministic multi-GPU selection remain mandatory validation gates. No runtime GPU policy changes, boot splash changes, image build or public binary distribution in this step.

## UH-009 — Central device-scoped Xorg stack selection

Symptom: upstream Xorg configuration is initiated by multiple udev-triggered service instances, and the first instance wins the global xorg-configure.done marker. The Xorg launcher only waits for /run/libreelec/xorg-settings.conf. This cannot reliably select a userspace stack on mixed GPU systems. Device-only systemd drop-ins now skip the old instance services and run xorg-select once before xorg.service. Existing xorg-configure, GLVND links, Xorg 1.20.14, legacy configuration and the framebuffer release helper remain unchanged. The central helper calls the existing framebuffer release only for the selected NVIDIA-340 stack, and reuses an existing completed selection across Xorg restarts. It verifies the dispatch link and records the selected stack, PCI BDF, profile and GPU count in /run/libreelec/ion-gpu-stack after configuration. No live module rebinding, library switching or global udev rule change.

The read-only selector uses the common hardware inventory. Unique boot_vga is a firmware hint, not proof of actual display routing. A single supported device is sufficient; otherwise ambiguous selection is rejected. For multiple GPUs an explicit user Xorg configuration is required until BusID/output routing has been implemented and validated. Unbound NVIDIA IDs remain limited to the three PCI IDs in the existing ION udev rule; an already bound NVIDIA module must report 340.108. Other NVIDIA generations and Nouveau intentionally remain unsupported by this selector until their module/library isolation is implemented. No headless or unknown-GPU software fallback is claimed. Xe and virtio use modesetting; Intel i915, AMDGPU, Radeon and VMware retain the existing configurator's names. Selection waits up to nine seconds between retries for PCI module binding. Failed or incomplete configuration is not switched live. No change to audio or Flatpak behavior here.

Validation: shell syntax, 16 synthetic selection tests (including mixed and conflicting GPU hints, unsupported NVIDIA and unbound AMD) and the existing hardware inventory tests. Real build host selection is a read-only observation, not a LibreELEC test. Next gates: systemd ordering and target installation audit, kernel/module and Mesa build, Xorg ABI, actual ION/Intel/AMD boot, multi-GPU BusID and fallback, NVIDIA generation coverage, and consumption of the selected profile by external sessions. No image built or public binaries published.

## UH-010 — Flatpak graphics policy follows the selected Xorg stack

The common managed X11 session previously forced the NVIDIA 340.108 Flatpak GL extension for all hardware using the ION-legacy device. The device-scoped gpu-runtime-profile helper now validates the completed Xorg selection record and exposes nvidia-340 or mesa. Chrome, Firefox, VacuumTube and RetroArch keep their existing managed-session and sandbox policy. Mesa uses the standard default GL extension and does not inherit the legacy ANGLE/Firefox acceleration overrides; explicit GPU-off browser settings are retained. The existing NVIDIA extension and RetroArch GPU-off choice remain unchanged. The external-session preflight independently validates the selected profile against FLATPAK_GL_DRIVERS before Kodi stops. No extension is automatically downloaded and no hardware decode capability is inferred. Existing private homes, sandbox checks, audio routing, profile journals and restoration remain unchanged. Missing/invalid state fails closed; the revised Flatpak addon (ION revision 9) requires the new image and must not be published to the tested older-image feed before compatibility is resolved.

Validation: 13 runtime-profile fixtures, Python AST parsing, package shell syntax, and nine isolated actual preflight-function scenarios covering the four apps and mismatched GL policy. Full application launches, VA-API/VDPAU acceleration, modern display routing, audio selection and repository publication remain pending. The GPU-off RetroArch setting still selects default GL rather than proving software-only rendering. No image build or public binary release.

## UH-011 — Common starter audio and display defaults

Symptom: the common external session assumed NVIDIA HDMI and fixed 1080p/60 Hz on every ION-legacy device. The existing active Xorg profile now selects automatic defaults: legacy uses the established NVIDIA HDMI output and 1080p timings (Firefox 59.94 Hz, others 60 Hz), Mesa uses Kodi's ALSA output and current display mode. Explicit settings remain authoritative, including old stored settings. HDMI selection on Mesa accepts Kodi's exact listed HDMI PCM or a single ALSA HDMI candidate; ambiguous/missing candidates fail before starting the managed session. This is PCM-name selection, not proof of an attached monitor or audible playback. PulseAudio/PIPEWIRE Kodi devices are not misinterpreted as ALSA. The existing private Chrome/VacuumTube workers still require a dedicated ALSA PCM when audio is enabled; Bluetooth/PulseAudio-only routing for those private workers is pending. The mode selector supports DP/eDP/HDMI and other XRandR outputs on Mesa, choosing a single active output or unique primary; explicit requests on ambiguous outputs fail safely. Legacy HDMI path, profile restoration, sandbox, browser homes and RetroArch journals are retained. The four starter recipes are audited, not rewritten. Existing stored HDMI, 1080p and refresh settings must be changed to auto by the user if desired. Externalhelper revision 19 and Flatpak revision 10 (dependency 19) require the new image; no publication to older-image feeds. Fresh profile defaults and actual transformed selection functions are covered by isolated tests; physical sound, display changes, PulseAudio-only routing, codec acceleration, and full starter launch/return remain unverified. No image build or push.

### UH-012 — Shared starter dependency coherence and development checkpoint

UNIVERSAL-13 pins all four ION-legacy starter recipes to Flatpak add-on revision 10 (externalhelper revision 19). Chrome/VacuumTube advance to revision 4; Firefox/RetroArch to revision 2. Device-scoped recipe evaluation verifies all four application IDs, dependency versions and absence of sandbox bypasses, and compares non-ION recipe values before/after. The seven-entry starter inventory and all seven recipe versions and dependencies are checked; GnuPG revision 1 remains unchanged. Existing starter and graphics profile tests are rerun before staging. UNIVERSAL-HARDWARE-CHECKPOINT.md records the actual eleven preceding implementation commits and distinguishes source/staging evidence from outstanding compile and hardware acceptance. No runtime or binary compatibility is claimed. No image build or push.

## UH-013 — Expand chipset controllers and audio machine support

The existing ION configuration contains many boot-critical SATA/PATA, USB, NVMe and MMC drivers, but leaves additional PCI storage controllers, chipset SMBus/GPIO and laptop audio machine drivers disabled. Extend the boot storage candidates as built-in and the non-boot candidates as modules, only where the pinned Linux 7.4-rc6 source declares the symbol and Kconfig resolves the request. This includes additional Marvell, Promise, Silicon Image, Intel SCH, ServerWorks, HighPoint and ITE storage candidates; ALi, AMD, Intel, Zhaoxin and ACPI SMBus candidates; and AMD/Intel platform controllers. Review Intel AVS and SOF board-machine drivers and retry the previously deferred Van Gogh machine. Preserve every previously enabled y/m option; no exceptions, no forced probing, no firmware security overrides. Record unavailable or dependency-blocked candidates rather than silently claiming support. No new fan or power policy is applied.

Group results:

```text
ACCEPTED sata-marvell: SATA_MV=y
ACCEPTED sata-promise: SATA_PROMISE=y
ACCEPTED pata-promise: PATA_PDC2027X=y
ACCEPTED pata-silicon-image: PATA_SIL680=y
ACCEPTED pata-intel-sch: PATA_SCH=y
ACCEPTED pata-serverworks: PATA_SERVERWORKS=y
ACCEPTED pata-highpoint: PATA_HPT37X=y
ACCEPTED pata-ite: PATA_IT821X=y
ACCEPTED smbus-ALI1535: I2C_ALI1535=m
ACCEPTED smbus-ALI1563: I2C_ALI1563=m
ACCEPTED smbus-ALI15X3: I2C_ALI15X3=m
ACCEPTED smbus-AMD756: I2C_AMD756=m
ACCEPTED smbus-AMD8111: I2C_AMD8111=m
ACCEPTED smbus-AMD_MP2: I2C_AMD_MP2=m
ACCEPTED smbus-ISMT: I2C_ISMT=m
ACCEPTED smbus-DESIGNWARE_PCI: I2C_DESIGNWARE_PCI=m
ACCEPTED smbus-ZHAOXIN: I2C_ZHAOXIN=m
ACCEPTED smbus-SCMI: I2C_SCMI=m
DEFERRED amd-pinctrl: PINCTRL_AMD=m
ACCEPTED amd-gpio: GPIO_AMDPT=m
ACCEPTED amd-legacy-gpio: GPIO_AMD8111=m
ACCEPTED intel-lpc: LPC_ICH=m
ACCEPTED intel-sch-gpio: GPIO_SCH=m
ACCEPTED acpi-ac: ACPI_AC=m
ACCEPTED pci-hotplug: HOTPLUG_PCI=y HOTPLUG_PCI_PCIE=y
ACCEPTED hda-acpi: SND_HDA_ACPI=m
DEFERRED amd-vangogh-machine: SND_SOC_AMD_VANGOGH_MACH=m
ACCEPTED avs-DA7219: SND_SOC_INTEL_AVS_MACH_DA7219=m
ACCEPTED avs-ES8336: SND_SOC_INTEL_AVS_MACH_ES8336=m
ACCEPTED avs-MAX98927: SND_SOC_INTEL_AVS_MACH_MAX98927=m
ACCEPTED avs-MAX98357A: SND_SOC_INTEL_AVS_MACH_MAX98357A=m
ACCEPTED avs-MAX98373: SND_SOC_INTEL_AVS_MACH_MAX98373=m
ACCEPTED avs-NAU8825: SND_SOC_INTEL_AVS_MACH_NAU8825=m
ACCEPTED avs-PCM3168A: SND_SOC_INTEL_AVS_MACH_PCM3168A=m
ACCEPTED avs-RT274: SND_SOC_INTEL_AVS_MACH_RT274=m
ACCEPTED avs-RT286: SND_SOC_INTEL_AVS_MACH_RT286=m
ACCEPTED avs-RT298: SND_SOC_INTEL_AVS_MACH_RT298=m
ACCEPTED avs-RT5514: SND_SOC_INTEL_AVS_MACH_RT5514=m
ACCEPTED avs-RT5640: SND_SOC_INTEL_AVS_MACH_RT5640=m
ACCEPTED avs-RT5663: SND_SOC_INTEL_AVS_MACH_RT5663=m
ACCEPTED avs-RT5682: SND_SOC_INTEL_AVS_MACH_RT5682=m
ACCEPTED avs-SSM4567: SND_SOC_INTEL_AVS_MACH_SSM4567=m
ACCEPTED intel-machine-CML_LP_DA7219_MAX98357A: SND_SOC_INTEL_CML_LP_DA7219_MAX98357A_MACH=m
ACCEPTED intel-machine-EHL_RT5660: SND_SOC_INTEL_EHL_RT5660_MACH=m
ACCEPTED intel-machine-GLK_DA7219_MAX98357A: SND_SOC_INTEL_GLK_DA7219_MAX98357A_MACH=m
ACCEPTED intel-machine-GLK_RT5682_MAX98357A: SND_SOC_INTEL_GLK_RT5682_MAX98357A_MACH=m
ACCEPTED intel-machine-SKL_HDA_DSP_GENERIC: SND_SOC_INTEL_SKL_HDA_DSP_GENERIC_MACH=m
ACCEPTED intel-machine-SOF_CML_RT1011_RT5682: SND_SOC_INTEL_SOF_CML_RT1011_RT5682_MACH=m
ACCEPTED intel-machine-SOF_CS42L42: SND_SOC_INTEL_SOF_CS42L42_MACH=m
ACCEPTED intel-machine-SOF_DA7219: SND_SOC_INTEL_SOF_DA7219_MACH=m
ACCEPTED intel-machine-SOF_ES8336: SND_SOC_INTEL_SOF_ES8336_MACH=m
ACCEPTED intel-machine-SOF_NAU8825: SND_SOC_INTEL_SOF_NAU8825_MACH=m
ACCEPTED intel-machine-SOF_PCM512x: SND_SOC_INTEL_SOF_PCM512x_MACH=m
ACCEPTED intel-machine-SOF_RT5682: SND_SOC_INTEL_SOF_RT5682_MACH=m
ACCEPTED intel-machine-SOF_SSP_AMP: SND_SOC_INTEL_SOF_SSP_AMP_MACH=m
ACCEPTED intel-machine-SOF_WM8804: SND_SOC_INTEL_SOF_WM8804_MACH=m

```

Normalized Kconfig delta:

```text
 ACPI_AC n -> m
 GENERIC_PHY n -> y
 GPIO_AMD8111 n -> m
 GPIO_AMDPT n -> m
 GPIO_SCH n -> m
 HOTPLUG_PCI n -> y
 I2C_ALI1535 n -> m
 I2C_ALI1563 n -> m
 I2C_ALI15X3 n -> m
 I2C_AMD756 n -> m
 I2C_AMD8111 n -> m
 I2C_AMD_MP2 n -> m
 I2C_DESIGNWARE_PCI n -> m
 I2C_ISMT n -> m
 I2C_SCMI n -> m
 I2C_ZHAOXIN n -> m
 LPC_ICH n -> m
 PATA_HPT37X n -> y
 PATA_IT821X n -> y
 PATA_PDC2027X n -> y
 PATA_SCH n -> y
 PATA_SERVERWORKS n -> y
 PATA_SIL680 n -> y
 SATA_MV n -> y
 SATA_PROMISE n -> y
 SND_HDA_ACPI n -> m
 SND_SOC_CS35L41_I2C n -> m
 SND_SOC_CS42L42 n -> m
 SND_SOC_ES8326 n -> m
 SND_SOC_INTEL_AVS_MACH_DA7219 n -> m
 SND_SOC_INTEL_AVS_MACH_ES8336 n -> m
 SND_SOC_INTEL_AVS_MACH_MAX98357A n -> m
 SND_SOC_INTEL_AVS_MACH_MAX98373 n -> m
 SND_SOC_INTEL_AVS_MACH_MAX98927 n -> m
 SND_SOC_INTEL_AVS_MACH_NAU8825 n -> m
 SND_SOC_INTEL_AVS_MACH_PCM3168A n -> m
 SND_SOC_INTEL_AVS_MACH_RT274 n -> m
 SND_SOC_INTEL_AVS_MACH_RT286 n -> m
 SND_SOC_INTEL_AVS_MACH_RT298 n -> m
 SND_SOC_INTEL_AVS_MACH_RT5514 n -> m
 SND_SOC_INTEL_AVS_MACH_RT5640 n -> m
 SND_SOC_INTEL_AVS_MACH_RT5663 n -> m
 SND_SOC_INTEL_AVS_MACH_RT5682 n -> m
 SND_SOC_INTEL_AVS_MACH_SSM4567 n -> m
 SND_SOC_INTEL_CML_LP_DA7219_MAX98357A_MACH n -> m
 SND_SOC_INTEL_EHL_RT5660_MACH n -> m
 SND_SOC_INTEL_GLK_DA7219_MAX98357A_MACH n -> m
 SND_SOC_INTEL_GLK_RT5682_MAX98357A_MACH n -> m
 SND_SOC_INTEL_SKL_HDA_DSP_GENERIC_MACH n -> m
 SND_SOC_INTEL_SOF_CML_RT1011_RT5682_MACH n -> m
 SND_SOC_INTEL_SOF_CS42L42_MACH n -> m
 SND_SOC_INTEL_SOF_DA7219_MACH n -> m
 SND_SOC_INTEL_SOF_ES8336_MACH n -> m
 SND_SOC_INTEL_SOF_NAU8825_MACH n -> m
 SND_SOC_INTEL_SOF_PCM512x_MACH n -> m
 SND_SOC_INTEL_SOF_RT5682_MACH n -> m
 SND_SOC_INTEL_SOF_SSP_AMP_MACH n -> m
 SND_SOC_INTEL_SOF_WM8804_MACH n -> m
 SND_SOC_MAX98373_I2C n -> m
 SND_SOC_MAX98390 n -> m
 SND_SOC_NAU8315 n -> m
 SND_SOC_PCM3168A_I2C n -> m
 SND_SOC_PCM512x_I2C n -> m
 SND_SOC_SSM4567 n -> m
 SND_SOC_TAS2781_I2C n -> m
 SND_SOC_WM8804_I2C n -> m
+ASUS_WMI n
+EEEPC_LAPTOP n
+GPIO_GENERIC m
+GPIO_ICH n
+HOTPLUG_PCI_ACPI n
+HOTPLUG_PCI_CPCI n
+HOTPLUG_PCI_OCTEONEP n
+HOTPLUG_PCI_PCIE y
+HOTPLUG_PCI_SHPC n
+SND_SOC_CS35L41 m
+SND_SOC_CS35L41_LIB m
+SND_SOC_CS42L42_CORE m
+SND_SOC_INTEL_HDA_DSP_COMMON m
+SND_SOC_INTEL_SOF_BOARD_HELPERS m
+SND_SOC_INTEL_SOF_CIRRUS_COMMON m
+SND_SOC_INTEL_SOF_MAXIM_COMMON m
+SND_SOC_INTEL_SOF_NUVOTON_COMMON m
+SND_SOC_INTEL_SOF_REALTEK_COMMON m
+SND_SOC_INTEL_SOF_TI_COMMON m
+SND_SOC_NAU8825 m
+SND_SOC_PCM3168A m
+SND_SOC_PCM512x m
+SND_SOC_RL6347A m
+SND_SOC_RT1011 m
+SND_SOC_RT1015 m
+SND_SOC_RT1015P m
+SND_SOC_RT1308 m
+SND_SOC_RT274 m
+SND_SOC_RT286 m
+SND_SOC_RT298 m
+SND_SOC_RT5514 m
+SND_SOC_RT5660 m
+SND_SOC_RT5663 m
+SND_SOC_RT5682S m
+SND_SOC_TAS2781_COMLIB m
+SND_SOC_TAS2781_COMLIB_I2C m
+SND_SOC_TAS2781_FMWLIB m
+SND_SOC_WM8804 m
```

The log captures resolved boot storage configuration and source references for audio firmware/topology requirements. UH-005 staged selected runtime firmware and Intel SOF; UH-006 staged early firmware. This does not establish complete AVS/ASoC topology coverage. Remaining firmware, machine quirks, platform power management, network and USB compatibility, boot timing, module compilation and real hardware operation require separate verification. No build, boot, binary release or push is claimed.

## UH-014 — AMD pin control and Van Gogh audio prerequisites

UH-013 accepted 54 groups and deferred PINCTRL_AMD and SND_SOC_AMD_VANGOGH_MACH. The pinned Kconfig declares PINCTRL_AMD as bool, not tristate. Request y. The Van Gogh machine requires ACP5x, I2C and SPI_MASTER; the SPI_MASTER bool defaults to SPI. Enable SPI and verify the resolved dependency and machine module together. Retain all previously enabled y/m symbols. Do not enable raw SPI userspace access or perform any flash operations. Report any still-blocked group. No claim is made that an actual Steam Deck or other Van Gogh machine has working audio.

Group results:

```text
ACCEPTED amd-pinctrl: PINCTRL_AMD=y
ACCEPTED amd-vangogh-machine: SPI=y SPI_MASTER=y SND_SOC_AMD_VANGOGH_MACH=m

```

Normalized Kconfig delta:

```text
 PINCTRL_AMD n -> y
 SND_SOC_MAX98388 n -> m
 SND_SOC_NAU8821 n -> m
 SPI n -> y
+ADIN1140 n
+CXD2880_SPI_DRV n
+DRM_PANEL_AUO_A030JTN01 n
+DRM_PANEL_ILITEK_ILI9341 n
+DRM_PANEL_MIPI_DBI n
+DRM_PANEL_ORISETECH_OTA5601A n
+DRM_PANEL_WIDECHIPS_WS2401 n
+DRM_PIXPAPER n
+DRM_ST7586 n
+DRM_ST7735R n
+DRM_ST7920 n
+DVB_CXD2880 n
+DVB_NETUP_UNIDVB n
+EEPROM_93XX46 n
+EEPROM_AT25 n
+ENC28J60 n
+ENCX24J600 n
+FB_TFT n
+GPIO_74X164 n
+GPIO_MAX3191X n
+GPIO_MAX7301 n
+GPIO_MC33880 n
+GPIO_PISOSR n
+GPIO_XRA1403 n
+HID_GOODIX_SPI n
+INTEL_MEI_VSC_HW n
+JOYSTICK_PSXPAD_SPI n
+KEYBOARD_APPLESPI n
+LAN865X n
+LATTICE_ECP3_CONFIG n
+LEDS_DAC124S085 n
+LEDS_SPI_BYTE n
+LIBERTAS_SPI n
+LMK04832 n
+MEDIA_TUNER_MSI001 n
+MFD_ARIZONA_SPI n
+MFD_CS40L50_SPI n
+MFD_DA9052_SPI n
+MFD_INTEL_M10_BMC_SPI n
+MFD_MC13XXX_SPI n
+MFD_OCELOT n
+MFD_TPS65912_SPI n
+MFD_TPS6594_SPI n
+MFD_WM831X_SPI n
+MMC_SPI n
+NET_VENDOR_ADI y
+P54_SPI n
+PHY_NXP_TJA1145 n
+REGMAP_SPI y
+REGULATOR_TPS6524X n
+RMI4_SPI n
+RTC_DRV_DS1302 n
+RTC_DRV_DS1305 n
+RTC_DRV_DS1343 n
+RTC_DRV_DS1347 n
+RTC_DRV_DS1390 n
+RTC_DRV_M41T93 n
+RTC_DRV_M41T94 n
+RTC_DRV_MAX6902 n
+RTC_DRV_MAX6916 n
+RTC_DRV_MCP795 n
+RTC_DRV_PCF2123 n
+RTC_DRV_R9701 n
+RTC_DRV_RS5C348 n
+RTC_DRV_RX4581 n
+SENSORS_AD7314 n
+SENSORS_ADCXX n
+SENSORS_ADS7871 n
+SENSORS_ADT7310 n
+SENSORS_LM70 n
+SENSORS_LTC2947_SPI n
+SENSORS_MAX1111 n
+SENSORS_MAX31722 n
+SERIAL_MAX3100 n
+SND_HDA_SCODEC_CS35L41_SPI n
+SND_HDA_SCODEC_CS35L56_SPI n
+SND_HDA_SCODEC_TAS2781_SPI n
+SND_SOC_ADAU1372_SPI n
+SND_SOC_ADAU1761_SPI n
+SND_SOC_ADAU1977_SPI n
+SND_SOC_AK4104 n
+SND_SOC_AMD_VANGOGH_MACH m
+SND_SOC_CS35L41_SPI m
+SND_SOC_CS35L45_SPI n
+SND_SOC_CS35L56_SPI n
+SND_SOC_CS4271_SPI n
+SND_SOC_CS42XX8_SPI n
+SND_SOC_CS48L32 n
+SND_SOC_CS530X_SPI n
+SND_SOC_ES8328_SPI n
+SND_SOC_IDT821034 n
+SND_SOC_PCM179X_SPI n
+SND_SOC_PCM186X_SPI n
+SND_SOC_PCM3060_SPI n
+SND_SOC_PCM3168A_SPI n
+SND_SOC_PCM512x_SPI n
+SND_SOC_PEB2466 n
+SND_SOC_SSM2602_SPI n
+SND_SOC_TLV320AIC23_SPI n
+SND_SOC_TLV320AIC32X4_SPI n
+SND_SOC_TLV320AIC3X_SPI n
+SND_SOC_WM8731_SPI n
+SND_SOC_WM8770 n
+SND_SOC_WM8804_SPI n
+SND_SOC_ZL38060 n
+SND_SPI y
+SPI_ALTERA n
+SPI_AXI_SPI_ENGINE n
+SPI_BITBANG n
+SPI_CADENCE n
+SPI_CH341 n
+SPI_DEBUG n
+SPI_DESIGNWARE n
+SPI_DYNAMIC y
+SPI_GPIO n
+SPI_LANTIQ_SSC n
+SPI_LOOPBACK_TEST n
+SPI_MASTER y
+SPI_MEM n
+SPI_MICROCHIP_CORE_QSPI n
+SPI_MICROCHIP_CORE_SPI n
+SPI_MUX n
+SPI_MXIC n
+SPI_OC_TINY n
+SPI_PCI1XXXX n
+SPI_PXA2XX n
+SPI_SC18IS602 n
+SPI_SIFIVE n
+SPI_SLAVE n
+SPI_SPIDEV n
+SPI_TLE62X0 n
+SPI_VIRTIO n
+SPI_XCOMM n
+SPI_XILINX n
+SURFACE3_WMI n
+TINYDRM_HX8357D n
+TINYDRM_ILI9163 n
+TINYDRM_ILI9225 n
+TINYDRM_ILI9341 n
+TINYDRM_ILI9486 n
+TINYDRM_MI0283QT n
+TINYDRM_REPAPER n
+TINYDRM_SHARP_MEMORY n
+TOUCHSCREEN_AD7877 n
+TOUCHSCREEN_ADS7846 n
+TOUCHSCREEN_GOODIX_BERLIN_SPI n
+TOUCHSCREEN_SURFACE3_SPI n
+TOUCHSCREEN_TSC2005 n
+USB_MAX3421_HCD n
+USB_MSI2500 n
+VIDEO_GS1662 n
+VIDEO_S5C73M3 n
+WILC1000_SPI n
+ZL3073X_SPI n
```

The literal firmware audit below compares AMD SOF topology names and Intel AVS firmware declarations with the verified local kernel-firmware staging tree. Missing entries remain open; the comparison does not enumerate dynamically constructed names, all firmware providers, or prove runtime coverage. No firmware is downloaded or modified. No image build, hardware test or push is claimed.

Firmware coverage (read-only):

```text
MISSING amd/sof-tplg/sof-acp-rmb.tplg
MISSING amd/sof-tplg/sof-acp.tplg
MISSING amd/sof-tplg/sof-acp7b.tplg
MISSING amd/sof-tplg/sof-acp7f.tplg
MISSING amd/sof-tplg/sof-acp_6_3-rt711-l0-rt1316-l0-rt714-l1.tplg
MISSING amd/sof-tplg/sof-acp_6_3.tplg
MISSING amd/sof-tplg/sof-acp_7_0-rt722-l0.tplg
MISSING amd/sof-tplg/sof-acp_7_0.tplg
MISSING amd/sof-tplg/sof-rmb-nau8825-max98360.tplg
MISSING amd/sof-tplg/sof-rmb-rt5682s-rt1019.tplg
MISSING amd/sof-tplg/sof-rn-rt5682-max98360.tplg
MISSING amd/sof-tplg/sof-rn-rt5682-rt1019.tplg
MISSING amd/sof-tplg/sof-vangogh-nau8821-max.tplg
MISSING intel/avs/adl/dsp_basefw.bin
MISSING intel/avs/adl_n/dsp_basefw.bin
PRESENT intel/avs/apl/dsp_basefw.bin
PRESENT intel/avs/cnl/dsp_basefw.bin
MISSING intel/avs/ehl/dsp_basefw.bin
MISSING intel/avs/icl/dsp_basefw.bin
MISSING intel/avs/jsl/dsp_basefw.bin
PRESENT intel/avs/lkf/dsp_basefw.bin
PRESENT intel/avs/skl/dsp_basefw.bin
MISSING intel/avs/tgl/dsp_basefw.bin
MISSING intel/fcl/dsp_basefw.bin
FIRMWARE_LITERAL_REQUESTS=24
FIRMWARE_LITERAL_MISSING=20

```

## UH-015 — SPI controller and audio firmware provenance

UH-014 resolved both deferred Kconfig groups, but SPI_MASTER alone does not provide a hardware-specific controller. Evaluate AMD, DesignWare and Intel/PXA2xx controller groups and SPI-attached HDA codec drivers against the pinned kernel. Require no enabled-symbol regressions or newly enabled raw SPI/flash interfaces. Keep unresolved groups explicit. Do not force probe any hardware. The firmware audit verifies the pinned archive SHA-256, records exact requested paths in the copied staging tree, WHENCE and archive inventory, and distinguishes missing from compressed-only and alternate locations. Matching basenames do not authorize relinking or copying firmware from another device. No firmware is modified or fetched; unresolved topology and AVS support remains open.

Group results:

```text
ACCEPTED spi-amd: SPI_MEM=y SPI_AMD=m
ACCEPTED spi-designware: SPI_DESIGNWARE=m SPI_DW_PCI=m SPI_DW_MMIO=m
ACCEPTED spi-intel-lpss: SPI_PXA2XX=m SPI_PXA2XX_PCI=m
ACCEPTED hda-spi-cirrus: SND_HDA_SCODEC_CS35L41_SPI=m
ACCEPTED hda-spi-cirrus56: SND_HDA_SCODEC_CS35L56_SPI=m
ACCEPTED hda-spi-ti: SND_HDA_SCODEC_TAS2781_SPI=m

```

Normalized Kconfig delta:

```text
 SND_HDA_SCODEC_CS35L41_SPI n -> m
 SND_HDA_SCODEC_CS35L56_SPI n -> m
 SND_HDA_SCODEC_TAS2781_SPI n -> m
 SPI_DESIGNWARE n -> m
 SPI_MEM n -> y
 SPI_PXA2XX n -> m
+SND_HDA_CIRRUS_SCODEC m
+SND_HDA_SCODEC_CS35L41 m
+SND_HDA_SCODEC_CS35L56 m
+SND_HDA_SCODEC_CS35L56_CAL_DEBUGFS n
+SND_HDA_SCODEC_TAS2781 m
+SPI_AMD m
+SPI_DW_DMA n
+SPI_DW_MMIO m
+SPI_DW_PCI m
+SPI_INTEL_PCI n
+SPI_INTEL_PLATFORM n
+SPI_PXA2XX_PCI m
+SPI_ZYNQMP_GQSPI n
```

The literal firmware audit is limited to static AMD SOF and Intel AVS declarations and does not prove complete dynamically generated topology coverage. Compressed-only files are not treated as installed because the existing configuration has FW_LOADER_COMPRESS disabled. Other-path files are evidence for follow-up, not aliases. Actual source/archive and staged firmware are recorded separately. No image build, hardware test or push is claimed.

Firmware coverage (read-only):

```text
MISSING amd/sof-tplg/sof-acp-rmb.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-acp.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-acp7b.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-acp7f.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-acp_6_3-rt711-l0-rt1316-l0-rt714-l1.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-acp_6_3.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-acp_7_0-rt722-l0.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-acp_7_0.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-rmb-nau8825-max98360.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-rmb-rt5682s-rt1019.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-rn-rt5682-max98360.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-rn-rt5682-rt1019.tplg whence=0 archive=0
MISSING amd/sof-tplg/sof-vangogh-nau8821-max.tplg whence=0 archive=0
MISSING amd/sof/sof-acp7b.ri whence=0 archive=0
MISSING amd/sof/sof-acp7f.ri whence=0 archive=0
MISSING amd/sof/sof-acp_6_3.ri whence=0 archive=0
MISSING amd/sof/sof-acp_7_0.ri whence=0 archive=0
MISSING amd/sof/sof-rmb.ri whence=0 archive=0
MISSING amd/sof/sof-rn.ri whence=0 archive=0
MISSING amd/sof/sof-vangogh.ri whence=0 archive=0
MISSING intel/avs/adl/dsp_basefw.bin whence=0 archive=0
  SAME_BASENAME_OTHER_PATH intel/avs/apl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/cnl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/lkf/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/skl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/catpt/bdw/dsp_basefw.bin
MISSING intel/avs/adl_n/dsp_basefw.bin whence=0 archive=0
  SAME_BASENAME_OTHER_PATH intel/avs/apl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/cnl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/lkf/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/skl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/catpt/bdw/dsp_basefw.bin
PRESENT intel/avs/apl/dsp_basefw.bin whence=1 archive=1
PRESENT intel/avs/cnl/dsp_basefw.bin whence=1 archive=1
MISSING intel/avs/ehl/dsp_basefw.bin whence=0 archive=0
  SAME_BASENAME_OTHER_PATH intel/avs/apl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/cnl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/lkf/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/skl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/catpt/bdw/dsp_basefw.bin
MISSING intel/avs/icl/dsp_basefw.bin whence=0 archive=0
  SAME_BASENAME_OTHER_PATH intel/avs/apl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/cnl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/lkf/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/skl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/catpt/bdw/dsp_basefw.bin
MISSING intel/avs/jsl/dsp_basefw.bin whence=0 archive=0
  SAME_BASENAME_OTHER_PATH intel/avs/apl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/cnl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/lkf/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/skl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/catpt/bdw/dsp_basefw.bin
PRESENT intel/avs/lkf/dsp_basefw.bin whence=1 archive=1
PRESENT intel/avs/skl/dsp_basefw.bin whence=1 archive=1
MISSING intel/avs/tgl/dsp_basefw.bin whence=0 archive=0
  SAME_BASENAME_OTHER_PATH intel/avs/apl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/cnl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/lkf/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/skl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/catpt/bdw/dsp_basefw.bin
MISSING intel/fcl/dsp_basefw.bin whence=0 archive=0
  SAME_BASENAME_OTHER_PATH intel/avs/apl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/cnl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/lkf/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/avs/skl/dsp_basefw.bin
  SAME_BASENAME_OTHER_PATH intel/catpt/bdw/dsp_basefw.bin
FIRMWARE_LITERAL_REQUESTS=31
FIRMWARE_PRESENT=4
FIRMWARE_COMPRESSED_ONLY=0
FIRMWARE_DECLARED_NOT_STAGED=0
FIRMWARE_ARCHIVE_ONLY=0
FIRMWARE_MISSING=27
FIRMWARE_LITERAL_UNRESOLVED=27

```

## UH-016 — Explicit PCI BusID for unambiguous multi-GPU selection

UH-009 required a manually written Xorg configuration on every multi-GPU system even when boot_vga identified a unique supported candidate. Generate a transient single-screen configuration in /run/libreelec only when there is a unique selected GPU and no user configuration; retain the old single-GPU path unchanged. Convert hexadecimal PCI BDF to decimal Xorg BusID (PCI:bus@domain:device:function; omit domain zero). Use modesetting for i915, Radeon and Xe/virtio, amdgpu for AMDGPU and vmware for VMware. For NVIDIA 340, derive from the existing ION configuration, retaining every option; reject unexpected template shapes. Disable automatic secondary GPU addition to avoid mixing incompatible userspace stacks. Do not bind/unbind PCI devices, force a driver probe or change the GLX links. Existing global or device-specific system configs other than the reviewed legacy template require explicit layout. The generic configurator accepts exactly the transient path when supplied by the device helper, after both user-config checks and before defaults. Other devices keep their existing invocation and precedence. Xorg ABI, connected display routing, multi-GPU fallback, hybrid offload and other NVIDIA generations still require implementation and target tests. No assumption that boot_vga means the monitor is connected. Test the BDF conversion, legacy options preservation, rejection of malformed inputs and unchanged existing selector/profile tests. Xorg itself has not run.

Firmware follow-up from UH-015: the 31 literal paths checked in the pinned linux-firmware archive yield 4 present and 27 unresolved. The count is not a hardware failure count; AMD ACP can also request signed split code/data binaries dynamically. The sof-bin v2026.09.2 release notes (https://github.com/thesofproject/sof-bin/releases/tag/v2026.09.2) describe Intel platform binaries; do not treat them as proven coverage of AMD or Intel AVS. No verified redistributable source for the outstanding paths was established in this step. Do not fabricate aliases, copy firmware between unrelated devices, alter signature checks or globally force DSP selection. Preserve existing HDA and native ACP support and leave the outstanding platform firmware requirements explicit. No image build or public release.

## UH-017 — Connected-display GPU selection

Use read-only DRM connector status and resolve the DRM card device back to its PCI function, including child devices. A unique connected GPU takes priority over boot_vga on multi-GPU systems. Multiple connected GPUs retain a unique boot primary only when that primary has a connected output; otherwise fail explicitly. Unsupported connected devices remain unsupported rather than silently selecting a headless GPU. Unknown or absent connector data preserves previous firmware-based selection; NVIDIA 340 has no KMS connector guarantee. Explicit user layouts retain the previous selection policy. Single-GPU paths are unchanged. No live driver rebinding, display hotplug switching, or automatic fallback after an Xorg launch failure. Tests exercise connected, disconnected, unknown, ambiguous, unsupported and manual-layout cases. Actual Xorg and display routing remain target tests.

## UH-018 — Guarded modular Nouveau integration

UNIVERSAL-19 stopped before applying any source changes on 2026-12-14: kernel normalization passed, but the verified Mesa 26.3.2 archive was absent from the source cache. UNIVERSAL-09b used a temporary download when the archive was absent and removed its temporary workspace at exit. UNIVERSAL-19b attempted the original download endpoint with HTTPS-only redirects, but the server redirected to HTTP and curl rejected the transfer before source changes. UNIVERSAL-19c uses the official release archive directly (https://archive.mesa3d.org/mesa-26.3.2.tar.xz), retaining HTTPS-only redirects and the identical pinned SHA256. A verified download may be published atomically in the active Kernel 7 source cache without replacing an existing entry; no unverified archive is published. A failed transfer or checksum mismatch stops before source changes. UNIVERSAL-19c verified and published the Mesa archive, confirmed the Nouveau Gallium option, and verified the pinned linux-firmware archive. Its NVIDIA firmware family contained 491 entries totalling 560,380,109 bytes (534.42 MiB including dereferenced links), exceeding the original 512 MiB review ceiling by 23,509,197 bytes. No repository source edits were applied. UNIVERSAL-19d raises only that ceiling to 544 MiB (570,425,344 bytes), retains the pinned archive checksum and firmware link/provenance checks, and records the largest entries for subsequent size review. This is a provisional uncompressed firmware payload budget, not the compressed SYSTEM or image size; the actual image footprint and possible deduplication remain to be measured. No files are discarded based solely on size. The original logs are preserved. The complete validation sequence is rerun against the same protected source checkpoint.

The NVIDIA 340.108 module is already blacklisted for PCI alias loading and is deliberately loaded by the legacy Xorg path. Enabling Nouveau without equivalent control would allow it to claim the tested ION GPU. Configure DRM_NOUVEAU as a module, validate olddefconfig without existing driver downgrades, add the Nouveau Gallium driver and target libdrm backend only for ION-legacy, use the built-in modesetting DDX and Mesa Flatpak policy, and include the NVIDIA firmware family from the pinned firmware source (size checked, no unverified firmware). The firmware family is not evidence that every GPU-specific request is satisfied.

Blacklist Nouveau alias autoload; explicit modprobe is gated by a read-only PCI inventory. Do not load it when any of the three established legacy PCI IDs (0874/0876/087d) is present, or a proprietary NVIDIA module is loaded/bound. Do not bind a device assigned to vfio or unload/rebind an existing driver. Xorg refuses to load 340 when Nouveau is present, and generates a modesetting BusID configuration for Nouveau even with one GPU, unless the user supplies a layout. Other GPU paths retain existing behavior. A mixed legacy/new NVIDIA system is intentionally not supported by this first integration; the gate is not an absolute prohibition against root overriding module policy. 340's existing device rule, package and framebuffer handoff remain unchanged. The proprietary modern NVIDIA 580 stack remains separate and unresolved; its module name, GLX/DDX and EGL/firmware payload overlap requires independent isolation before it can be enabled. No ABI bypass or module license modification.

Validation: pinned kernel config normalization, Mesa option availability, pinned firmware cache provenance and size, graphics flags, synthetic loader and selection tests, existing hardware inventory/BusID/Flatpak tests. Actual kernel and Mesa compilation, module availability in SYSTEM, boot ordering, Nouveau hardware acceleration/firmware, multi-GPU and ION regression tests remain pending. No proprietary modern driver or Vulkan enabled. No public binary or branch push.

## UH-019 — Modern NVIDIA private payload staging

The existing upstream xorg NVIDIA recipe pins 580.196.11 and SHA256 cb77267538bfc7823ff14fb1a7834a91e541d8568c93b2ab7ead63f8f7ddea5d. Its normal global module, DDX, GLX and vendor library installation is not compatible with installing 340.108 alongside it without further isolation. Add a private staging tool for the pinned extracted installer, with a version-specific prefix, explicit file map, contained source symlinks, x86-64 ELF validation, private library aliases and firmware paths, and content hashes. Validate all required members before publication; reject existing destinations and invalid inputs. Download only by HTTPS, verify the existing recipe hash, and keep only the verified original archive in the Kernel 7 source cache. The staging payload is temporary; the repository contains only source tooling/tests and documentation. No vendor files are modified or published.

Initial attempt UNIVERSAL-20 stopped before staging because the build mount root was not writable (mktemp: Permission denied). UNIVERSAL-20b creates an ignored, private temporary directory inside the Kernel 7 NVIDIA source cache on the same filesystem as the verified archive. No sudo, ownership or mount permission changes are required.

Validation: synthetic staging tests including missing members, path escape, invalid ELF, absent GSP and existing destination; verified real installer extraction and private staging with manifest and ELF dependency report; existing Nouveau, GPU and Flatpak selection regressions. The dependency report is an inventory, not proof of resolved runtime dependencies. The modern kernel modules have not been built, their ABI/imports/license have not been validated, and no new graphics stack is selected or installed. A separate module loading design, GLVND/Xorg integration, compatible PCI-ID policy, driver version/runtime extension matching and practical tests remain necessary. No change to legacy or Nouveau loading policies, no image build or public binary/push.

## UH-020 — Modern NVIDIA Linux 7.4 DRM API port and strict reference-kernel compilation

UNIVERSAL-21 failed after compiling the NVIDIA core and UVM sources: Linux 7.4 removed the plane/CRTC reset callbacks and moved drm_fb_helper.h. The guarded private source transformation uses the new atomic_create_state callbacks, retains the NVIDIA subclass allocations, initializes their base state with the unrestricted kernel helpers and propagates allocation failure using ERR_PTR(-ENOMEM). It uses the relocated drm/clients/drm_fbdev_helper.h header. Parallel jobs are capped at 12 and sized from available RAM with a 2 GiB host reserve. The pahole warning was not the cause of the original failure.

Build the verified 580.196.11 proprietary installer kernel source against a private copy of the previously built Linux 7.4.0-rc6 kernel tree, using the existing LibreELEC target compiler and linker. Do not write to the reference tree, install/load modules, alter export licenses, enable modpost warning bypasses or apply the NVIDIA 340 experimental objtool exception. Keep module name collisions isolated by not installing any modern module yet. The initial result concerns the previous kernel configuration, not the subsequently expanded universal kernel configuration. The private kernel copy and extracted installer are removed after the audit. The validated source patch is retained under candidate-patches for later device-specific packaging; it is not automatically applied to the existing generic NVIDIA recipe. No binary is committed or published.

Strict build and metadata/import audit results (reference configuration only):

```text
MODULE nvidia-drm.ko: name=nvidia_drm license=MIT vermagic=7.4.0-rc6 SMP preempt mod_unload  depends=nvidia-modeset,nvidia version=580.196.11
SHA256 ee9def49f8d130a16ebf389cb57847d75515fa4c60c92fc39ff8f2d1ca6cb50d nvidia-drm.ko
IMPORTS nvidia-drm.ko: strong=249 weak=0 unresolved=0 gpl_export=0
MODULE nvidia-modeset.ko: name=nvidia_modeset license=NVIDIA vermagic=7.4.0-rc6 SMP preempt mod_unload  depends=nvidia version=580.196.11
SHA256 102df9eca4a09c6feebca51eb9772aa2c9375ca6dac1487777bd6b37ec790a53 nvidia-modeset.ko
IMPORTS nvidia-modeset.ko: strong=96 weak=0 unresolved=0 gpl_export=0
MODULE nvidia-peermem.ko: name=nvidia_peermem license=Linux-OpenIB vermagic=7.4.0-rc6 SMP preempt mod_unload  depends= version=580.196.11
SHA256 b74d9d572dd3d6f8da4a98fcbade26b18b12faba358c7a3b8ff3f54fbfafd26e nvidia-peermem.ko
IMPORTS nvidia-peermem.ko: strong=3 weak=0 unresolved=0 gpl_export=0
MODULE nvidia-uvm.ko: name=nvidia_uvm license=Dual MIT/GPL vermagic=7.4.0-rc6 SMP preempt mod_unload  depends=nvidia version=580.196.11
SHA256 0af3dc326db94d41a427280162eb41ed130809e7d1b884e704d7546f48aa4153 nvidia-uvm.ko
IMPORTS nvidia-uvm.ko: strong=258 weak=0 unresolved=0 gpl_export=0
MODULE nvidia.ko: name=nvidia license=NVIDIA vermagic=7.4.0-rc6 SMP preempt mod_unload  depends= version=580.196.11
SHA256 0e3e3265b6d732d83b8255cc7098664423b29ecfadaa835ca248af69783b23a5 nvidia.ko
IMPORTS nvidia.ko: strong=281 weak=0 unresolved=0 gpl_export=0

```

The full universal kernel must be rebuilt and the modules revalidated against its exact configuration and exports. Runtime loader, PCI-ID policy, userspace integration, firmware and physical NVIDIA testing remain open.

### UNIVERSAL-21b / 21c validation qualification

The 2026-12-14 reference-kernel build completed with 11 parallel jobs and exit 0. All five modules passed strict modpost, metadata and import checks; there were no unresolved strong imports or GPL-only imports in the audit. However, the log contains 49,243 objtool warning lines (46,737 in nvidia.o and 2,506 in nvidia-modeset.o), including naked returns in a RETHUNK build and calls without frame-pointer setup. This is compilation evidence, not a clean objtool validation or authorization to load/install/distribute the modules. Investigate the open kernel-module variant separately, retaining the vendor's actual license and kernel mitigations; its GPU coverage differs from the proprietary variant. Keep modern NVIDIA disabled in the universal runtime until the warning/compatibility assessment, exact universal-kernel rebuild, loader isolation and hardware tests are complete. No module binaries were retained by the private build workspace.

UNIVERSAL-21b exited 2 only after the successful build, during the outer Git whitespace check on the stored unified diff. UNIVERSAL-21c removes ten single-space blank-context prefixes from the candidate patch (no changed C code); GNU patch and git apply fixture tests verify equivalent output. It does not recompile or modify kernel sources.

UNIVERSAL-21c stopped before modifying the staged files because the original build log was missing from Downloads. UNIVERSAL-21d can recover the exact uploaded original into a private workspace, verify its unchanged SHA256, and run the same checkpoint checks without recompilation. No raw log is added to Git.

Build log SHA256: `82a142e6304d29b3334fa3884f0bd9a104f5988f46ad552049e835a2d8316b3c`. Original candidate patch SHA256: `b7e2970e4bf11a6a586cd7e4596e21295a3838efc13d912b8b7683f131dae3a6`. Normalized candidate patch SHA256: `dac96744410f4f5afb184e4bbc2bc8ef119320f9eff04dd240d2f824dd4cda5d`.

## UH-021 — Open NVIDIA 580 reference build (UNIVERSAL-22 / 22b)

- U22 stopped during host preflight because `modinfo` was unavailable. U22b used the existing target `readelf` to inspect ELF `.modinfo` instead; no additional host package was installed. No previous compilation was repeated.
- On 2026-12-14 the SHA-pinned 580.196.11 installer supplied `kernel-open/` and its prebuilt OS-independent core objects. All five DRM patch hunks from UH-020 matched exactly and applied with zero fuzz. GCC 16.2.0, GNU ld 2.47.20260726, Linux 7.4.0-rc6 reference kernel, 11 compiler jobs on 16 logical CPUs with 2 GiB RAM reserve. The universal kernel configuration has not been built.
- Compilation and modpost succeeded; all five expected modules were present with matching version and vermagic. Strong and weak unresolved imports were zero. Authentic GPL-compatible metadata was preserved: nvidia (74 GPL imports), modeset (1), DRM (1), UVM (13), peermem (0), a total of 89 module-symbol imports (not necessarily distinct symbols). No export bypass, new objtool exception or module installation/loading.
- Objtool emitted 14,128 warning lines (nvidia.o 10,911; nvidia-modeset.o 3,217), versus 49,243 for UH-020. Of these, 13,598 were naked returns in the RETHUNK build, 301 concerned !ENDBR and 229 concerned frame-pointer setup. The open installer variant therefore still fails the mitigation-readiness review; the modeset count increased from 2,506. Missing pahole was nonfatal. RETHUNK, IBT, objtool and stack validation remained enabled.
- K6/K7 reference checksums and local Git states passed. U22b used an isolated copy and preserved its modules privately. Free disk space after the experiment: 37 GiB. No new image, runtime qualification or automatic modern NVIDIA activation.
- Evidence: original U22b log SHA256 `bc8ff0aff3e31e47c5359dc0ac161aafb414005d67a91adfbc8ba2f862a477ba`; raw build log SHA256 `bb09205f3d41f867a094f4c18f71932b12c819e2e30f151c510fa48ae2a32e3c`. Candidate patch SHA256 unchanged: `dac96744410f4f5afb184e4bbc2bc8ef119320f9eff04dd240d2f824dd4cda5d`. Raw private logs and module binaries are not committed.
- Next: build the open OS-independent cores from NVIDIA's exact matching upstream source, with return-thunk/IBT and frame-pointer compatibility checks, before deciding whether modern NVIDIA can be integrated. Keep separate userspace, GPU coverage, firmware, Xorg and runtime tests pending. This is a reference-build checkpoint, not a release.

## UH-022 — NVIDIA 580 full-source reference build (UNIVERSAL-22c)

- Source: NVIDIA open-gpu-kernel-modules tag 580.196.11, commit `853787f5371efe9ddcaf02b139e68b5032045d7d`. The SHA-pinned UH-020 DRM patch matched all five hunks. Both OS-independent cores were compiled from source (not installer core objects), using the existing isolated Linux 7.4.0-rc6 reference kernel and GCC 16.2.0. No kernel configuration changes; 11 compiler jobs, 16 logical CPUs, 2 GiB RAM reserve.
- Candidate changes in `src/nvidia/Makefile` and `src/nvidia-modeset/Makefile`: `-mfunction-return=thunk-extern -fno-omit-frame-pointer -fcf-protection=branch`; compiler probe verified ENDBR64 and external return/indirect thunks. Source candidate also contains the existing DRM API adaptation; SHA256 `4a4d9af3beb38ac6b5c84ce385e22ef87c78495f5c327b641e895cdf78c1f7ff`. No exception, bypass, or altered license.
- Build, modpost, module metadata, strong and weak import audits passed for all five modules. 89 GPL-compatible module-symbol imports; zero unresolved imports. Both cores are generated symlinks into the pinned source build output. Reference artifacts and U22b modules verified unchanged; no module loaded, universal image built, or runtime integration performed.
- Objtool warning lines reduced from 49,243 (proprietary) to 14,128 (open installer) to 288 (full source). All 288 remaining warnings are `data relocation to !ENDBR` from `.eh_frame` in `nvidia-modeset.o`; `nvidia.o` emitted none. No naked-return or frame-pointer warning lines remain. This is a compilation result, not a mitigation or runtime acceptance claim.
- U22d next tests kernel-style unwind-table compiler flags in the modeset core only. Linux x86 Makefile uses `-fno-asynchronous-unwind-tables`; the candidate adds this and `-fno-unwind-tables`, without removing sections post-link, suppressing objtool warnings or changing kernel configuration. Preserve previous outputs and verify normal modpost/objtool results before integration. Actual GPU eligibility, Xorg ABI, userspace/firmware, runtime and universal configuration remain open.
- U22c full log SHA256 `45c537123f5b8caa0fbe939745d7c36f8bfd3a692580aa6d7b26347a91346418`; raw build log SHA256 `ff80cb046a33e90388090a0ff250b372b510817af622aac5392d762343582d9c`. End state: `EXIT_CODE=0`, `REFERENCE_PROTECTION=PASS`, 37 GiB free. Private build artifacts and logs not published. UH-021 parent `335d07dd7830b9f80627e134b2f94d6cfe1c04cd`. This commit records U22c evidence only.

## UH-023 — NVIDIA 580 open core mitigation candidate

- U22d (2026-12-14): retained U22c modules and modeset object cache; rebuilt only the modeset core with -fno-asynchronous-unwind-tables -fno-unwind-tables, consistent with the x86 kernel unwind policy and frame-pointer unwinder. Both core Makefiles retain external return thunks, frame pointers and branch protection. The compiler probe preserved ENDBR and both indirect/return thunks. No post-build section removal, objtool bypass or license change.
- Result: modeset core and linked modeset object lack .eh_frame; normal objtool relink with IBT, RETHUNK and stack validation produced zero warnings (incremental run). U22c full-source build had 288 modeset-only .eh_frame diagnostics and zero RM diagnostics; U22d reuses the unchanged RM core. Five modules passed modpost and metadata/import audit (996 strong imports, zero unresolved, 89 GPL-compatible imports). Runtime not tested; universal kernel/image not built. Reference protection passed. 11 jobs, 37 GiB free.
- Candidate patch: docs/ion-legacy/candidate-patches/nvidia-580.196.11/0002-open-core-linux-7.4-mitigation-flags.patch (SHA256 4b690a16d563fc42c561d6dcd63026ee927ec7eebe8b7a9715e7f885c76851a1), applies to pinned NVIDIA open source 853787f5371efe9ddcaf02b139e68b5032045d7d, independently of existing DRM candidate (apply that patch from kernel-open/). Exact fixture application compared byte-for-byte to tested Makefiles. Neither candidate is activated in the image build by this commit.
- Evidence: U22d log SHA256 14d949ae44508357adf09d01cf0d97043828505fd9c386aa21efe79977f5fc8c; private relink log ed151460aebc2fa882e3325d78b15e3b1e5a50706731a368afc3848ba96595b5; combined experimental diff e10056c6d692690b57175133e892dc5cef035f41651bc3ba99df4da0171e737a. Private raw logs and binary artifacts are not published. Parent 4ee9d9a55d400e788a526ee6e7c1930958049c33.
- Next: authoritative GPU/subsystem eligibility, Xorg video ABI, versioned userspace/GSP dependency and module isolation. U23 read-only runtime inventory collects evidence without restaging U20. No automatic activation before verification on the universal kernel and physical hardware.

## UH-024 — NVIDIA PCI eligibility candidate and private runtime payload plan

- Source: verified NVIDIA 580.196.11 supported-gpus.json (SHA256 f8d43b150af4c2de345023994312f06d3bf4d94b70d800112056b34d82ba785e). U23 log SHA256 6d906849ec7f4b20a00ad7831cc0051161341d6064b332735de77b8b33b22172. 2313 rows, 826 explicitly kernelopen, 278 340.xx, 303 current non-open and 906 other legacy rows. Counts include subsystem variants, not hardware acceptance.
- tools/ion-nvidia-eligibility.py is a standalone host-side candidate; exact subsystem match overrides generic device match, missing or conflicting data fails closed, protected ION IDs retain priority. All metadata keys plus synthetic conflicting and unknown fixtures tested. No runtime selection or module loading. Mixed-generation coexistence is not enabled.
- Private X11/media payload plan includes version-matched VDPAU, NVDEC, NVENC, EGL X11/GBM vendor extensions, GLX and vendor libraries, without replacing system GLVND. The private manifest records ELF dependencies, SONAMEs, hashes and GSP files. Static audit only; dynamic dlopen dependencies, final system closure, Xorg runtime ABI, Flatpak and hardware tests remain open. No private binary or raw log committed.
- Existing kernel/module/reference images protected; no rebuild. Parent 4e26287408c9cbd04a1b29b53f188df74e382ee4. Static ABI extraction attempted using actual Xorg 1.20.14 structure offsets and NVIDIA ELF relocations; see private U24 log for result. No IgnoreABI or bypass.

## UH-025 — relocation-aware Xorg ABI audit and private NVIDIA staging

- U24 failed to decode a pointer relocation at 0x684a00; this was a limitation of the RELATIVE-only audit, not a proven Xorg ABI mismatch. U24 log SHA256 09ba7d6c57801edf2c7e38f19498253eebc8e1b2ca128ceba2bb6df23c81a90a. Parent a66e28c83660c1781c3c6d57d0309263b5b5aad1.
- tools/ion-xorg-abi-audit.py reads ELF64 x86-64 relocation records, including RELATIVE, defined-symbol absolute relocations and packed RELR, without loading the driver. Header-derived offsets and ABI class verified if decoding succeeds. Static result: UNRESOLVED. Static metadata is not Xorg loader or hardware acceptance. No IgnoreABI.
- Private stage: 22 ELF userspace candidates, four EGL metadata files, two verified GSP firmware files, five reference-only modules and official GPU metadata. File hashes and relative aliases verified. No system libraries replaced, no modules installed or loaded, no binaries committed. Existing 340/Mesa paths untouched. Final Mesa 26 dependency closure, dynamic dependencies, full expanded-kernel rebuild, runtime policy and hardware acceptance remain open.

## UH-026 — nullable Xorg ABI metadata and reference symbol-version audit

- U25 private staging passed (34 regular payload members, 14 aliases). U25 log SHA256 363253ae07f391bf2fcc43d20859d0c50ff5458ad43a0ba3531165ca8d3a8527. Its ELF parser could resolve the version structure but found no relocation at the ABI class pointer (0x684a00).
- The audit now distinguishes an actual zero-valued unrelocated nullable pointer from an unsupported nonzero unrelocated pointer. It records the target header layout, raw version bytes and nearby relocations, never assumes missing metadata is an ABI match. Result: UNDECLARED_CLASS_RUNTIME_REQUIRED. The exact local Xorg loader source policy is retained in the private audit output. NVIDIA 580.196.11 explicitly lists Xorg 1.20 as supported: https://download.nvidia.com/XFree86/Linux-x86_64/580.196.11/README/minimumrequirements.html (checked 2026-12-14). This is vendor support evidence, not proof of local runtime compatibility; Linux 7.4-rc6 is outside the stated stable-kernel support policy.
- Private payload reused without copying or recompiling. Relative aliases and GNU ELF version requirements checked against private libraries and the previous target package tree. This does not establish full symbol binding, runtime dlopen closure or final Mesa 26 image compatibility. No IgnoreABI, module loading, global library replacement, published binary or raw log. Parent 9119309b08bacefc5523de16de98babb955c7982.

## UH-027 — reproducible isolated NVIDIA 580 userspace package

- Parent e1b93395ed7cf8c8de810b49e09dd402bf977d8c. U26 log SHA256 b2a5e836b26ece1b3f42eb8afc838930f8c677218bd5754a489c1f560a2cf5a6. Xorg ABI class is genuinely NULL, not a missing relocation; Xorg runtime acceptance remains required. 75 version requirement groups matched the reference package tree, zero gaps.
- projects/Generic/devices/ION-legacy/packages/ion-nvidia-580-userspace is a device-local, not-yet-selected LibreELEC package. It uses the official SHA256-pinned 580.196.11 installer, an explicit member manifest derived from the verified U24/U25 plan, and a private staging helper. Twenty-nine regular userspace, metadata and firmware members plus fourteen relative aliases; exact hashes and modes checked. Existing global Mesa and 340 libraries, global EGL configuration and module tree are untouched. No reference kernel modules in the package.
- Test: executed the new package makeinstall_target against the already extracted installer into a new isolated temporary INSTALL; checked byte equivalence and exact file/alias sets against U25. The fixture was removed after verification. This is not a full LibreELEC package-manager build or a runtime test. No source download, driver compilation, image generation, activation, binary publication or push. Next: reproducible open module package against the final expanded kernel, gated boot selection and runtime namespace, final image dependency closure and hardware acceptance.

## UH-028 — reproducible NVIDIA 580 open kernel module package

- Parent 25514cf790ff75f1da9ebef2771cc2063e1fcea7. U27 log SHA256 7fbf03006e4717dd530f2362cfbe349a018338593d5d5075d4401e08b26f06a8: 29 members and 14 aliases reproduced, zero reference modules in userspace package.
- projects/Generic/devices/ION-legacy/packages/ion-nvidia-580-open uses NVIDIA commit 853787f5371efe9ddcaf02b139e68b5032045d7d, official archive SHA256 c682c88caecd21ff5b0bad2bef166f279ae304b3ff904d499258e7c7aab664ca. Compared every regular source member and relative symlink with the pinned local Git archive before extraction. Both candidate patches are retained byte-for-byte; applied at their original source roots with zero fuzz. All four modified tracked files match U22d.
- Build recipe compiles both cores and all five modules against the selected expanded kernel, requires the existing mitigation settings, rejects objtool warning lines, checks module metadata and symbol imports, and installs modules into a private versioned directory outside the global module tree. No reference binary inputs, no licence changes, no global module registration, no activation. Existing NVIDIA 340 package is unchanged.
- Validation in U28: source archive and patch fixture only; no kernel or module compilation repeated, no LibreELEC package-manager build. A fresh full-source build against the final expanded kernel and boot/runtime integration remain mandatory. No image, release or GitHub push.

## UH-029 — exclusive NVIDIA boot-family arbitration

- Parent 7c5edb5fdb07e975d7e39219027182fcb098cb23; U28 log verified, both new NVIDIA packages remain unselected. Generate a deterministic device/subsystem category table from pinned vendor metadata during userspace package installation; no vendor table committed. The existing candidate parser is the single source of classification rules.
- projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-boot-policy is a dormant read-only policy helper. It checks all NVIDIA display PCI functions, exact subsystem overrides, three protected ION IDs, loaded module versions and conflicting driver bindings. Mixed generations, unknown or incomplete identities, malformed table and incompatible loaded drivers fail closed. No loading, unloading, rebinding, environment changes or existing startup service modifications. Broader 340 eligibility is a candidate, not a runtime support claim.
- Test: 2313 metadata rows and existing eligibility audit; exact generated table comparison and 19 synthetic sysfs policy cases. Actual package-manager installation, activation, firmware visibility, private module dependency handling, Xorg and client runtime integration remain open. No image or GitHub push.

## UH-030 — private NVIDIA open-module loader and firmware visibility

- Parent acc770af192e179173389d153431b9f4d6df50a6; U29 log SHA256 f1bce201f57ee9888aebc490e2e3e65687e71a7d562a2ee8d6c52a95a809e33b, 19 arbitration fixtures passed. Add projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-open-load with read-only plan mode and explicit root-only activation for the fixed running kernel and private module prefix. Recheck exclusive policy before every insertion, verify exact five-module SHA256 manifest, require both firmware files in the standard search path and matching private bytes, and reject existing incompatible DRM mode. Explicit insmod order: nvidia, nvidia-modeset, nvidia-drm modeset=1, nvidia-uvm. Do not autoload optional nvidia-peermem (RDMA). No unloading, forced binding, global depmod entries, or automatic fallback after partial failure. Activation lock prevents concurrent instances of this helper; existing boot hooks are not changed in this commit.
- Userspace package creates two versioned GSP firmware aliases in the base kernel overlay using get_full_firmware_dir. Absolute links refer to the private package prefix; fixture verifies link targets and rejects overwrite. Final merged overlay visibility remains unverified.
- Validation: 12 synthetic read-only loader cases (including 340, checksum/manifest corruption, firmware mismatch, incompatible loaded version, already loaded DRM without KMS, and idempotent plan), shell syntax and firmware link fixture. No module inserted or real hardware activated; package selection, serialized startup wiring, client environment and expanded kernel/image build remain open. No GitHub push.

## UH-031 — NVIDIA 580 X11 session namespace and explicit stack selection

- U31 first attempt stopped during the isolated source edit: the gpu-stack-select anchor omitted the closing brace before the Intel branch. Reference protection passed; no commit or live activation. U31b corrects the exact anchor and reruns the original fixtures. Failed log SHA256 1a97e88d7c465ab9541d189b36cbb67260d0851362447c5bdf73ac0fbeca2466.
- Parent 29b806bb7d38563fe35f42bbe35b41e53c6bbf69; U30 log SHA256 057c50889a721dd7f9a4d6afe3be9a6277d2e639b949ecbf640cc80c8d690190 confirms 12 loader-plan fixtures and firmware-link fixture.
- Introduce projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-open-session: validate private native session members, reject global dispatch-library shadows, generate a PCI-specific Xorg configuration using the versioned NVIDIA module path followed by the normal Xorg module path, and emit fixed process-local environment assignments for GLVND/EGL/VDPAU/CUDA libraries. The standard Xorg GLX extension is intended to remain the dispatcher; do not add IgnoreABI. No modification of running Xorg or global links.
- Recognize exact 580.196.11 in hardware inventory. gpu-stack-select permits nvidia-open only when explicitly passed the PCI policy table, the policy permits open, the selected GPU is bound to nvidia and no protected ION exists. Existing two-argument startup does not select the new path. gpu-runtime-profile recognizes the exact new state; consumers still need explicit integration. Native and Flatpak launch paths must not mix host and sandbox libraries.
- Validation: existing GPU connector and runtime-profile fixture suites against isolated modified scripts; private payload presence, dispatch shadow rejection, decimal PCI domain conversion, malformed input, explicit policy opt-in, wrong loaded driver, Nouveau conflict, modern state and environment. No kernel module activation, Xorg launch, native application test, Flatpak integration, package selection or image build. Next: connect serialized startup, standard GLX dispatcher and native process environment; keep the old ION path and resolve final image dependencies. No GitHub push.

## UH-032 — package-gated NVIDIA Xorg and native Kodi startup

- Parent 45240903eaad016be01483757b8eb8cfbad8db8d; U31b log SHA256 5822b75e0ffbe4b4760ce3577f9dc2dd77d742dfb9d40cb8522b599aa283a454 records successful source correction and GPU/profile/session fixtures.
- Add package-presence gate: absent private prefix preserves original startup; incomplete package, unknown/mixed NVIDIA inventory or unsupported legacy candidate fails closed. Only three protected ION PCI IDs may use the automatic 340 family until the 340.108 authoritative support table is verified. For the new enabled path, a blocked NVIDIA inventory stops serialized Xorg startup, even if a separate Mesa device exists; recovery policy remains open.
- Connect the existing boot policy, private open-module loader and Xorg stack selection in xorg-select; keep Nouveau gated even for deliberate modprobe; legacy explicit modprobe checks exclusive family before releasing framebuffer and loading 340. No module unload or live rebind. Xorg modern path generates explicit BusID/ModulePath, rejects custom layouts pending review, uses standard Xorg GLX dispatcher and private vendor links, no IgnoreABI. Existing legacy and Mesa paths retained. Native Xorg and Kodi launch consume exact selected profile; only 580 processes receive private vendor environment. No Flatpak host-library injection is added. Device-node creation, GLES dispatch, Flatpak environment isolation, hardware media decoding, restart/recovery and final dependency closure need target testing.
- Validation: syntax, eight synthetic package/family cases, existing GPU connector/profile tests and private session payload check. No real module insertion, Xorg launch or Kodi launch performed; packages are still not selected for image build. No GitHub push.

## UH-033 — Flatpak graphics profile and exact NVIDIA runtime selection

- Parent 662fd0618596ab82b64bc960613cf9a5c3d9f14d; U32 log SHA256 940c6d62972fdf34b4d269d0acea60787a97c5215955c6d43d992607f97a68dc verifies source startup integration fixtures. Add nvidia-580 profile to Flatpak and external-session without changing legacy 340 or Mesa GL policy; modern audio/display defaults remain independent of GPU vendor.
- Select nvidia-580-196-11 for accelerated applications and require exact x86_64 GL extension branch 1.4 in the appropriate installation before launch. A user application may also use the system runtime. Missing extension is explicit failure, not automatic host library injection or a silent downgrade. Modern software request uses default GL and LIBGL_ALWAYS_SOFTWARE. Existing 340 policy retained. Strip private native 580 environment before invoking Flatpak host commands and session wrapper. No network download, installation or hardware test performed; exact Flathub runtime availability and sandbox GPU/decode/audio must be checked on the actual target. Source: https://docs.flatpak.org/en/latest/extension.html
- ION-only addon revisions: externalhelper 20, flatpak 11, Chrome/VacuumTube 5, Firefox/RetroArch 3. Require updated support packages; gnupg remains 1. Existing starter/audio/display/dependency fixture tests and 30 GL policy cases. No changes to official repositories or generic device recipes outside ION conditional blocks.

### UH-035 — universal image package selection
- U34 synchronized all 13 UH-021..033 commits to `fc242c0da54b4c01350263f8fa70d41681dac864`; protected remote branches and reference artifacts verified. The exact Flathub runtime `runtime/org.freedesktop.Platform.GL.nvidia-580-196-11/x86_64/1.4` exists (remote commit `ee1a8a9be13e3fc1d1bcc193a3ea7b3b29f2c77a547727c809aff606d00dce5f`); no app/runtime install or hardware test was performed.
- Select `ion-nvidia-580-userspace` and `ion-nvidia-580-open` via ION device `ADDITIONAL_PACKAGES` (image -> misc-packages); retain NVIDIA 340, Mesa, Nouveau and all previous device options. Sources are pinned and verified, with separate normal package caches. No prebuilt reference kernel modules are substituted.
- Check the actual target recipe dependencies and required source Kconfig settings before build. The expanded kernel and both package builds, image closure and runtime tests remain pending. A separate build/target directory is required to preserve the existing reference trees. Storage threshold is a conservative planning estimate, not a measured peak; no files are removed.
- Existing NVIDIA 340 experimental linked-object exception remains private and explicit; the open NVIDIA package must pass strict objtool checks. No binary distribution or claim of universal runtime support.


## UH-036 — Intel media-driver 26.4.3 long build-path correction (U42)

- U41 attempted the published experimental README command in a fresh checkout with a warm source-archive cache. The image build stopped at media-driver:target after successful source verification and CMake configuration: Ninja could not spawn a command (E2BIG). Original private failure log SHA256: `6c0f77fa3792eb8da34c532f7981eb1eba87b98de7cc832a38c8d7610cd58884`. The reference checks passed; no universal image was produced.
- The large include lists in media-driver 26.x are a known source of argument-length failures (see Yogesh Tyagi, meta-intel: https://www.mail-archive.com/meta-intel%40lists.yoctoproject.org/msg02246.html and the follow-up long-build-path discussion at https://lists.yoctoproject.org/g/meta-intel/topics). Response files shorten Ninja's command; relative source-tree include paths also reduce GCC's internal options string.
- Change `packages/multimedia/media-driver/package.mk` only for DEVICE=ION-legacy: force Ninja response files, then replace the exact absolute package-source prefix in generated INCLUDES assignments with ../ from the verified child build directory. Preserve order and all driver features. Verify response-file rules and report include sizes. No global toolchain or warning-policy changes.
- U42 target package build exited successfully, produced a package stamp and a nonempty iHD library. This is a package-build result only; full image completion, clean-checkout retest of the corrected commit and hardware validation remain open. No private binary or raw log published.
- Measured U42 include rewrite: 1,160,385 substitutions; maximum generated INCLUDES assignment reduced from 140,927 to 44,189 bytes. All 1,909 Ninja tasks completed; the stripped x86-64 ELF iHD driver SHA256 is `c6da72186b315220aca0dd5e2518271a66a3c42ffbb653a0f9a83a06818b0c47`. CMake reported the force-response-file variable unused by the project, but generated response-file rules were present (checked by the recipe). The contribution of each change in isolation was not tested. U42 initially stopped only at Git commit because the fresh checkout lacked an author identity; U42b recovers the commit without rebuilding.

## UH-037 — Intel Xorg SDK cross-compilation checks (U44)

- Parent `f9fae559e3a16faa706388da1b994a6663e0c3ff`. The incremental U43 image build stopped at xf86-video-intel:target (step 370/379, configure failure: DRI3 requested but prerequisites not found). Full private U43 log SHA256: `733fb7a9db81f50b8d28beaa64c6bd1d8ca311b4626a00b0445df5ca25300a55`.
- Xorg 1.20.14 had already built DRI3 and exported DRI2, DRI3 and PRESENT in its target SDK header. The older extension check used pkg-config --variable=sdkdir, which does not supply the cross-compilation compiler flags. Correct only the ION-legacy Intel package after autoreconf: use pkg-config --cflags xorg-server instead of the raw SDK include path. Six generated configure occurrences were replaced. No global toolchain, Xorg ABI, or feature-policy change.
- U44 downloaded and checksum-verified the pinned Intel source, rebuilt the target package, and completed successfully. Configure detects DRI2, DRI3, PRESENT, SNA, UXA and KMS; DRI2 and SNA remain defaults. Generated config.h contains HAVE_DRI2, HAVE_DRI3 and HAVE_PRESENT set to 1. Xorg video ABI 24.1 retained. The staged intel_drv.so is a stripped x86-64 ELF shared object, SHA256 `65c500e950bd3153c5f55f6752f4a1d014d689021c7e2808fed1f0ae7916d4d7`. Private U44 log SHA256: `cc1beb5a748cae62784f4ec470bfc1182354e57e33a6b9bb5a0af7152aec0ba1`.
- Compiler warnings remain (including ignored regparm attributes and unused variables). No feature removal, hardware execution, complete image, clean-checkout image retest or binary distribution. Free build space at U44 completion was 6.9 GiB; capacity for the remaining image build is not proven. U43/U44 are incremental continuation of U41/U42, not a clean reproducibility test.

### UH-038 candidate — universal Kodi EGL/GLX integration (U46/U47)

U46 failed while linking `kodi.bin` (step 1851/1851) with unresolved `eglGetProcAddress` and `VAAPI::CVaapiTexturePool` / `VAAPI::CVaapi2Texture` symbols. The universal configuration enabled VAAPI but retained the legacy EGL-disabled X11 build policy.

U47 adds `libglvnd` as an explicit ION-device Kodi dependency, removes the global `ENABLE_EGL=OFF` override, requires EGL alongside OpenGL and GLX in the device CMake patch, and moves the forced GLX runtime argument to the `nvidia-340` profile only. VDPAU and VAAPI remain enabled. The original boot artwork is unchanged.

Evidence: `Universal-47.log` records a successful targeted Kodi build and final link (1864/1864), installed binary SHA256 `cc291c7d6e065e31b31674fd9e89b0b5a0ae807b9211e7441967e9043f158b2b`, EGL and VAAPI ELF dependencies, and matching pinned Kodi splash SHA256 `3db5d4d9927be849ffa71d0fda22586e47dbe34ce05662086f0891a69d18b37d`. U47 exit 0. No image, clean universal build, GitHub synchronization or hardware validation was completed by U47. Runtime dependency resolution and GPU-specific decoding remain to be tested on hardware. U48 attempts the normal incremental image build using this source commit; results will be recorded separately.

### UH-038 incremental image verification (U48b/U49)

Image source commit: `bd1ea489f9294178c136bf727ebca15bf1c15985`.

The normal incremental image build succeeded in U48b. Artifact sizes: compressed disk image 732890267 bytes, SYSTEM 703344640 bytes, KERNEL 29881856 bytes. The final clean-tree guard stopped because the README-only PNG was changed during the operation. U49 rechecked the original artifact manifest, gzip integrity, SYSTEM Kodi binary and second splash hashes, both source boot artwork hashes, and the sole tracked README PNG delta.

Artifact SHA256 values:

```text
9a6149effed8b73604815b7c278a8e30ce99e0bfaddc8b067b0b482797c8bf7a  LibreELEC-ION-legacy.x86_64-13.0-devel-20261215185006-bd1ea48.img.gz
5ac6c5a3ccd2e8d8539d626f749e8c3903e195a17b522a128e488dc6c636d8be  LibreELEC-ION-legacy.x86_64-13.0-devel-20261215185006-bd1ea48.kernel
1b1ebb3d0eb0681171955ed6aee203aa26e257b111bda7de0832cd485492bad3  LibreELEC-ION-legacy.x86_64-13.0-devel-20261215185006-bd1ea48.system
```

README artwork is isolated in documentation commit `771cf7bd59bfe2278f162cc2de985b6254f38c62`; neither source boot image was modified. No fresh full build, disk-partition content audit, or hardware/runtime verification is claimed. Private USB testing remains required.

### Kernel 7 branding follow-up — 2026-12-15

Replace only the second (Kodi) boot splash in the Kernel 7 universal device with the existing Magenta-Cyan ION Legacy and Beyond README PNG, byte-for-byte (1672 x 941, 8-bit RGB). The source is documentation blob `fcbbe722fddc9db32d1d0a51064aea7252ec808c`. Update the corresponding SHA-256 entry from `3db5d4d9927be849ffa71d0fda22586e47dbe34ce05662086f0891a69d18b37d` to `477217cdd70c7a0d785c9186285285a9d2488e2e854a4288d18f2da15feac252`; retain the first Syslinux boot splash and its checksum unchanged. The Kodi package already installs the branding PNG as `/usr/share/kodi/media/splash.png`, and the image recipe checks both source artwork hashes and the staged Kodi splash. No change to either recipe or to the driver stack is necessary. PNG headers and the old/new SHA-256 values were checked against repository bytes. The existing U48b artifact retains its original splash and historical checksums. A subsequent image build, final image-content check and actual display test of the new splash remain pending. Kernel 6.6 and the separate Nouveau branches are not changed.

### U50-U54: Incremental Kodi source archive recovery

- U50: Published README build command executed at 224272cfab.
- All seven starter packages passed.
- Kodi build failed because required DVD source archives were missing.
- U51: Restored libdvdcss, libdvdread and libdvdnav using scripts/get.
- All three SHA-256 checks passed.
- U52: Identified direct CMake references to local DVD source archives.
- U53: Added device-scoped automatic recovery before Kodi configuration.
- Shell syntax and git diff checks passed.
- U54: Source fix prepared for GitHub synchronization.
- Automatic recovery runtime test and final image verification pending.
- Published README build command remains unchanged.

### U55-U56: Source recovery working-directory correction

- U55 confirmed execution of the new recovery hook.
- Recovery failed because scripts/get was resolved relative to the Kodi build directory.
- U56 executes the standard downloader from ROOT in a subshell.
- Published README build command remains unchanged.
- Syntax and diff checks performed.
- Full functional validation remains pending.

### U57-U65 — Universal image build and first hardware diagnostics (2026-12-15)

Image source commit: `f48637c0a08227d32ff6d7a09224c9f4bdf77715`. This follow-up is documentation only; the tested image still belongs to that source commit, not the documentation commit.

- **U57 (build PASS):** The normal incremental README build completed (19:10–19:24 CET). The preflight reported missing libdvdcss 1.5.0, libdvdread 7.0.1 and libdvdnav 7.0.0 archives; the corrected recovery hook restored all three, and the final `DVD_SOURCE_CHECK=PASS` confirms their presence. Seven required starter packages, registration manifest and both source artwork checksum checks passed. The generated private artifact was `LibreELEC-ION-legacy.x86_64-13.0-devel-20261215191110-f48637c.img.gz` (699 MiB as displayed by the build); SYSTEM approximately 671 MiB and KERNEL approximately 29 MiB. Evidence: completed `Universal-57(1).log`; the earlier `Universal-57.log` is a partial capture. This is not a clean rebuild or a hardware acceptance result.
- **U58 (reported image verification PASS):** Previous handover records successful image and boot-art verification, second Kodi splash SHA256 `477217cdd70c7a0d785c9186285285a9d2488e2e854a4288d18f2da15feac252`, unchanged first splash SHA256 `4cb5df34bca2a2e48310d0139dabcfd8275c0839531145a8a4f1a57002a637d1`. Original U58 log was not available for independent re-reading during this documentation pass; this is a carried-forward handover finding.
- **First private USB hardware tests (reported in handover):** Same stick booted on HP EliteDesk 705 / Ryzen 5 2400G and ASRock ION 330. Kernel boot passed on both. Kodi started on Ryzen, but networking/system D-Bus failed; Kodi repeatedly crashed on ION (SIGSEGV in/around `gconv_init()`). Shared reported D-Bus symptom: `DBus connection failed: org.freedesktop.DBus.Error.NoServer Failed to connect to socket /run/dbus/system_bus_socket: Connection refused`. This is a symptom, not a proven root cause. No universal runtime acceptance, GPU decoding acceptance or confirmed Kodi crash fix.
- **U59 (offline inventory):** USB LIBREELEC and STORAGE partitions found; Kodi log located on STORAGE. Evidence: `Universal-59.log`. No internal drive modification is required for subsequent tests.
- **U60 (offline diagnostics preparation, reported in handover):** Temporary STORAGE `.config/autostart.sh` was prepared to capture diagnostics into `/storage/U60-Ryzen-Diagnostics.log`. The previous ION attempt yielded a zero-byte file; it is not valid Ryzen evidence. Original U60 log was unavailable for independent re-reading. Ryzen diagnostic execution remains pending.
- **U61 (read-only audit):** glibc 2.44, dbus-daemon, dbus.service/socket and their enablement links, UTF-32 gconv module, and NVIDIA TLS files were present in the universal staged tree. No glibc/D-Bus recipe difference was shown by the selected comparison. `Universal-61.log`.
- **U62 (read-only audit):** Compared NVIDIA 340 recipe, core recipes, ELF metadata, D-Bus unit/configuration and dependencies. Direct dbus-daemon DT_NEEDED entries are libdbus-1.so.3, libexpat.so.1, libsystemd.so.0 and libc.so.6, not libnvidia-tls. The latter observation does not rule out indirect loading or runtime environment effects. The NVIDIA recipe's private objtool experiment remains explicitly scoped; no change was made. `Universal-62.log`.
- **U63 (read-only reference comparison):** Across staged 6.6 reference, Kernel 7 ION and Kernel 7 universal trees, dbus-daemon, libdbus-1.so.3, UTF-32.so, NVIDIA 340 TLS and systemd executable had matching recorded hashes. libc.so.6, ld-linux-x86-64.so.2 and libsystemd.so.0 differed between 6.6 and Kernel 7, but matched between the two Kernel 7 trees. The dbus account/group (81:81) matched; no D-Bus configuration delta was printed by the comparison. The universal runtime diff includes hardware stack selection and profile-scoped vendor environment. These are staged-tree comparisons, not proof of healthy runtime or loaded-library identity. `Universal-63.log`.
- **U64 (read-only configuration audit):** The three glibc builds recorded the baseline `-march=x86-64` target flags. The comparable kernel configurations enabled the inspected BPF, cgroup, namespace, event/socket-support-related facilities (including epoll, signalfd, timerfd and eventfd), seccomp and tmpfs. The device glibc minimum kernel stays 6.6.0; the normal recipe is glibc 2.44. The selected checks do not prove complete kernel configuration parity or isolate the failure. `Universal-64.log`.
- **U65 (preparation PASS, runtime pending):** Diagnostic autostart script captures kernel/command line, failed units, dbus.service/socket and socket directory, dependent services, PCI bindings, network interfaces, storage, loaded modules, dmesg and current-boot journal. It writes the output to `/storage/U60-Ryzen-Diagnostics.log` in the background, then emits `DIAGNOSTICS_COMPLETE` and runs sync. Previous waiting condition removed. `U65_PREPARATION=PASS` validates preparation only, not execution on Ryzen. Evidence: `Universal-65.log`.

**Next diagnostic gate:** boot the already prepared USB stick on the Ryzen system, obtain a nonempty diagnostic log with its completion marker, verify hardware identity and preserve it privately. Restore/remove the temporary diagnostic autostart after capture as appropriate, preserving any previous user configuration. Inspect the first D-Bus service/socket failure and dependency chain before the ION-specific Kodi crash. Do not substitute glibc, gconv, NVIDIA TLS or other libraries without evidence; do not rebuild while the cause is unknown. Use numbered Universal logs; document and synchronize any justified source changes on `ion-legacy-kernel7` only. All other branches and reference builds remain untouched. Initial targeted cause analysis is limited to one hour. The goal is a single universal image, not a separate ION-only replacement.

No raw device logs, private images or binary payloads are added here. The published README build command remains unchanged. Universal release and hardware validation remain open.


### Source-reuse audit — 2026-12-16 (preparation after U65, no runtime changes)

Following the updated [portable-system requirements](UNIVERSAL-HARDWARE-REQUIREMENTS.md), reviewed specific integration points at project commit `2d20d47fe573254fc0a8c4d503bfd234c61576ef`. This is a read-only source audit, not a U66 hardware test or completed port. U57 hardware acceptance remains failed; the U65 runtime diagnosis remains pending. No new code or external assets were imported.

**Early driver selection: reuse the existing LibreELEC overlay machinery.** Upstream commits [ad9e8dc372a5](https://github.com/LibreELEC/LibreELEC.tv/commit/ad9e8dc372a5048e88e9e941b8948bac7e5a3947) (kernel overlays) and [8f1344f6fd17](https://github.com/LibreELEC/LibreELEC.tv/commit/8f1344f6fd174ee64fdceb6b3a5586e91e83cfc0) (move setup to init) already establish the architecture. Our [busybox init](https://github.com/Samui-67/LibreELEC.tv/blob/2d20d47fe573254fc0a8c4d503bfd234c61576ef/packages/sysutils/busybox/scripts/init#L1042) invokes /usr/sbin/kernel-overlays-setup before switch_root to systemd; our [overlay implementation](https://github.com/Samui-67/LibreELEC.tv/blob/2d20d47fe573254fc0a8c4d503bfd234c61576ef/packages/sysutils/busybox/scripts/kernel-overlays-setup) is the same text as the inspected upstream implementation at `887b8169d290f31aee05cae573d7c34a7c37e60f` in the relevant path and uses /run/kernel-overlays for module/firmware views. Hades commit `7ec96f132bbe886883edcd80c178c5222bf28e5e` adds [early NVIDIA selection](https://github.com/hadesdevls/LibreELEC-Hades/blob/7ec96f132bbe886883edcd80c178c5222bf28e5e/packages/sysutils/busybox/scripts/kernel-overlays-setup#L85-L105), [stack target validation and redirects](https://github.com/hadesdevls/LibreELEC-Hades/blob/7ec96f132bbe886883edcd80c178c5222bf28e5e/packages/graphics/nvidia/scripts/stack-functions), [runtime links](https://github.com/hadesdevls/LibreELEC-Hades/blob/7ec96f132bbe886883edcd80c178c5222bf28e5e/packages/graphics/nvidia/scripts/stack-links), and [PCI-list generation](https://github.com/hadesdevls/LibreELEC-Hades/blob/7ec96f132bbe886883edcd80c178c5222bf28e5e/packages/graphics/nvidia-legacy/scripts/legacy-pci-ids.py). The inspected scripts declare GPL-2.0-only and the Hades copyright; preserve applicable headers and attribution if code is reused. Hades generates the legacy PCI list from the intersection of appropriate supported-gpus.json records for two driver releases. Reuse the concept while retaining our existing PCI/subsystem matching, exclusive-family guards, 340 compatibility restrictions and checksum checks; do not copy the default open-stack fallback for unknown hardware or the 615/580 version assumptions blindly. The current ION stack has distinct GLX and VDPAU requirements. Validate that only the intended family is exposed (including module aliases, depmod, firmware, user overlays and GL/EGL/GLX/VDPAU paths), and leave common services untouched. No new initramfs architecture is needed.

**Kodi combined windowing: runtime registration already exists.** In exact U57 Kodi revision `4c614489bb7ca6ac0bce113b105bd617c8e0810f`, [PlatformLinux.cpp lines 70–92](https://github.com/xbmc/xbmc/blob/4c614489bb7ca6ac0bce113b105bd617c8e0810f/xbmc/platform/linux/PlatformLinux.cpp#L70-L92) independently registers X11 and GBM GL contexts when compiled with the relevant defines. GPL-2.0-or-later. [Buildroot Config.in](https://github.com/buildroot/buildroot/blob/a9ff53a13a95a6ed8c139bc05931d65d86cc31f7/package/kodi/Config.in) and [kodi.mk](https://github.com/buildroot/buildroot/blob/a9ff53a13a95a6ed8c139bc05931d65d86cc31f7/package/kodi/kodi.mk) provide independently enabled platforms, GBM DMA-BUF/libudev requirements and backend-specific dependency accumulation; VDPAU requires X11/desktop GL. Use these as a configuration reference rather than import Buildroot's build infrastructure. A further regression risk is `CALSAHControlMonitor`, whose registration/de-registration in the pinned Kodi source is compile-time guarded by absence of HAVE_X11 (lines 140–152); in a combined build, verify GBM HDMI/audio hotplug and review the condition before claiming identical audio functionality. Test both backends, renderer and addon ABI using one executable and shared user data. No Kodi patch or build has been executed.

**Shared Flatpak installation is already implemented, but session selection is coupled to the device name.** Our [Flatpak recipe](https://github.com/Samui-67/LibreELEC.tv/blob/2d20d47fe573254fc0a8c4d503bfd234c61576ef/packages/addons/tools/flatpak/package.mk) configures the system installation at /storage/flatpak and add-on binaries at /storage/.kodi/addons/tools.flatpak. These paths must remain shared. Preserve existing Flatpak IDs, application settings, userdata, scope discovery and exact driver-extension policy. The [project flatpak.py](https://github.com/Samui-67/LibreELEC.tv/blob/2d20d47fe573254fc0a8c4d503bfd234c61576ef/packages/addons/tools/flatpak/source/resources/lib/flatpakhelper/flatpak.py) branches on is_ion_legacy() and forces wayland=False plus X11 socket/backend arguments for all four starter apps on the ION device target, even on Mesa hardware. In [externalhelper utils.py](https://github.com/Samui-67/LibreELEC.tv/blob/2d20d47fe573254fc0a8c4d503bfd234c61576ef/packages/addons/tools/externalhelper/source/resources/lib/externalhelper/utils.py), is_ion_legacy() is a distro-device check, not a graphics capability check; run_external_program() therefore enters the managed X11 branch and rejects missing DISPLAY or an explicitly configured Wayland session. The original upstream Wayland path remains present immediately after that branch. Compare [upstream utils.py](https://github.com/LibreELEC/LibreELEC.tv/blob/887b8169d290f31aee05cae573d7c34a7c37e60f/packages/addons/tools/externalhelper/source/resources/lib/externalhelper/utils.py) and [upstream flatpak.py](https://github.com/LibreELEC/LibreELEC.tv/blob/887b8169d290f31aee05cae573d7c34a7c37e60f/packages/addons/tools/flatpak/source/resources/lib/flatpakhelper/flatpak.py): GPL-2.0-or-later source headers, existing compositor-session and display/audio handling. Restore upstream compositor dependencies within the same device package where needed; derive session policy from actual selected runtime windowing/graphics capability, not device name, and keep the ION-specific working audio/display/sandbox behavior only where applicable. The existing [flatpak-gl-policy](https://github.com/Samui-67/LibreELEC.tv/blob/2d20d47fe573254fc0a8c4d503bfd234c61576ef/projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/flatpak-gl-policy) checks exact vendor runtime extensions and removes native vendor-library environment before sandbox execution; reuse it rather than inject host libraries. Validate matching runtime extensions on each machine (including the existing legacy 340 path); do not delete user data or require repeated app installations.

Prioritized implementation checkpoints, once the common D-Bus/ION failure is diagnosed: (1) early overlay-based GPU selection and fixture tests; (2) targeted Kodi X11+GBM configuration and build with GL, GLX/EGL, VAAPI/VDPAU and runtime backend checks; (3) actual-backend-scoped starters and audio recovery; (4) same-USB round trip with one Flatpak/Kodi data installation. Keep old source commits, independently document provenance, modifications and license of each adoption, and verify on real hardware. No guarantees of first-build success or universal device support. No change to README, image build or protected reference branches.
