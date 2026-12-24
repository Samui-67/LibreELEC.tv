# Universal x86-64 hardware integration — development checkpoint

Status: 2026-12-14, after UNIVERSAL-12 (source/configuration/staging tests only).
This is a checkpoint, not a release or a claim of hardware certification.
One Generic / ION-legacy / x86_64 image is the target. Preserve the existing
ION 340.108 X11 path and add independent hardware discovery, drivers, firmware,
userspace and shared starters for other x86-64 platforms. The original ION
reference and the previously tested private kernel-7 image remain protected.

## Implementation history

The following commits are recorded from the actual local Git history. Detailed
changes, rationale and test limitations are in UNIVERSAL-HARDWARE-IMPLEMENTATION.md.

| Commit | Subject |
| --- | --- |
| `18ddee896b06c25c5a6b9a6804f22ec85bf1bf48` | ion-legacy: inventory independent GPU, audio and chipset hardware |
| `6ef01c1d92f41820a276e5e1687573298de6f3ae` | ion-legacy: enable initial modular AMD audio and chipset drivers |
| `81dcd2043961650ce8d34388ae9f3b83fee9b8db` | ion-legacy: extend validated audio and platform configuration |
| `4842c69ff776d52947802221d373b7836758ab64` | ion-legacy: resolve modular SOF and ACP audio dependencies |
| `dab867b5067e7f54a1a0933ba227934af5e95106` | ion-legacy: package selected x86-64 runtime and Intel SOF firmware |
| `04ef4957b7c76b25fa3a44ecc1fc174c3b04f46c` | ion-legacy: stage AMD early microcode and essential Ethernet firmware |
| `b1fc704eb3902193f5f4c0c446bbdb344c22d874` | ion-legacy: configure modular Intel and AMD DRM drivers |
| `202d8a1c0d040c0e4d767f7ddccd4873e7357d1a` | ion-legacy: integrate generic Mesa hardware backends with legacy GLVND dispatch |
| `58f497e9e024a422730087643a08d765dd4541cd` | ion-legacy: centralize Xorg graphics stack selection |
| `69d55adb6feba69731a615f62f4ea6ec867d16f9` | ion-legacy: select Flatpak graphics policy from active Xorg stack |
| `77ff5d4b6b2c52e34a9c819c9145c57cb9f13c6a` | ion-legacy: apply hardware-scoped starter audio and display defaults |

## Changed paths by implementation commit

```text
18ddee896b06c25c5a6b9a6804f22ec85bf1bf48 ion-legacy: inventory independent GPU, audio and chipset hardware

A	docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md
A	projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/hardware-inventory
A	tests/test-ion-hardware-inventory.sh
6ef01c1d92f41820a276e5e1687573298de6f3ae ion-legacy: enable initial modular AMD audio and chipset drivers

M	docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md
M	projects/Generic/devices/ION-legacy/linux/linux.x86_64.conf
81dcd2043961650ce8d34388ae9f3b83fee9b8db ion-legacy: extend validated audio and platform configuration

M	docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md
M	projects/Generic/devices/ION-legacy/linux/linux.x86_64.conf
M	projects/Generic/devices/ION-legacy/options
4842c69ff776d52947802221d373b7836758ab64 ion-legacy: resolve modular SOF and ACP audio dependencies

M	docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md
M	projects/Generic/devices/ION-legacy/linux/linux.x86_64.conf
dab867b5067e7f54a1a0933ba227934af5e95106 ion-legacy: package selected x86-64 runtime and Intel SOF firmware

M	docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md
A	projects/Generic/devices/ION-legacy/config/kernel-firmware-x86_64.dat
M	projects/Generic/devices/ION-legacy/options
A	projects/Generic/devices/ION-legacy/packages/ion-intel-sof-firmware/package.mk
04ef4957b7c76b25fa3a44ecc1fc174c3b04f46c ion-legacy: stage AMD early microcode and essential Ethernet firmware

M	docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md
M	packages/linux/package.mk
b1fc704eb3902193f5f4c0c446bbdb344c22d874 ion-legacy: configure modular Intel and AMD DRM drivers

M	docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md
M	projects/Generic/devices/ION-legacy/linux/linux.x86_64.conf
202d8a1c0d040c0e4d767f7ddccd4873e7357d1a ion-legacy: integrate generic Mesa hardware backends with legacy GLVND dispatch

M	docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md
R100	projects/Generic/devices/ION-legacy/packages/mesa/patches/0001-glibc-c23-call-once.patch	docs/ion-legacy/archived-patches/mesa-24.0.9/0001-glibc-c23-call-once.patch
M	packages/graphics/mesa/package.mk
M	projects/Generic/devices/ION-legacy/options
D	projects/Generic/devices/ION-legacy/packages/mesa/package.mk
58f497e9e024a422730087643a08d765dd4541cd ion-legacy: centralize Xorg graphics stack selection

M	docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md
A	projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/gpu-stack-select
A	projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/xorg-select
A	projects/Generic/devices/ION-legacy/filesystem/usr/lib/systemd/system/xorg-configure@.service.d/20-ion-central-selection.conf
A	projects/Generic/devices/ION-legacy/filesystem/usr/lib/systemd/system/xorg.service.d/20-ion-stack-selection.conf
A	tests/test-ion-gpu-stack-select.sh
69d55adb6feba69731a615f62f4ea6ec867d16f9 ion-legacy: select Flatpak graphics policy from active Xorg stack

M	docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md
M	packages/addons/tools/flatpak/package.mk
M	packages/addons/tools/flatpak/source/resources/lib/flatpakhelper/flatpak.py
M	projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/external-session
A	projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/gpu-runtime-profile
A	tests/test-ion-flatpak-profile.sh
77ff5d4b6b2c52e34a9c819c9145c57cb9f13c6a ion-legacy: apply hardware-scoped starter audio and display defaults

M	docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md
M	packages/addons/tools/externalhelper/package.mk
M	packages/addons/tools/externalhelper/source/resources/lib/externalhelper/utils.py
M	packages/addons/tools/externalhelper/source/resources/settings.xml
M	packages/addons/tools/flatpak/package.mk
M	projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/external-session
A	tests/test-ion-starter-policy.py

```

## Recorded integration correction

UNIVERSAL-09 stopped before modifying the source because the device Mesa
package included a tracked glibc/C23 patch. UNIVERSAL-09b checked the pinned
26.3.2 source, verified that the reverse patch applied and preserved the
original patch byte-for-byte in the archived-patches directory. This is
source-level evidence, not a successful Mesa compile.

## Evidence and remaining acceptance gates

| Area | Evidence through UNIVERSAL-12 | Remaining proof |
| --- | --- | --- |
| Independent hardware inventory | PCI GPU/audio/chipset and ALSA/USB fixtures; live Debian host inventory | Target boot, broader board/codec coverage |
| Audio and platform drivers | Normalized Kconfig, regression checks; AMD ACP, SOF, SoundWire | Compile, actual codec/PCM/HDMI/DP/USB/SPDIF/Bluetooth operation; Vangogh machine dependency deferred |
| Firmware | Runtime families and pinned Intel SOF isolated staging; early microcode and Ethernet staging | Final image placement, boot and device-specific firmware load |
| Graphics | Modular Intel/AMD DRM Kconfig; NVIDIA import source review; Mesa 26.3.2 archive and flags; C23 patch reverse-applies and preserved | New kernel and Mesa build, module exports, Xorg ABI, hardware decode and rendering |
| Xorg selection | Simulated stack selection and read-only AMD host result | Target boot, automatic multi-GPU screen selection, unsupported GPU paths, modern NVIDIA and Nouveau isolation |
| Shared starters | Graphics and audio/display policy fixtures; preserved session/sandbox logic | Real Flatpak extensions, browser/RetroArch acceleration, all audio routes, Kodi restoration |
| Platform resource use | Existing ION policy retained | Measured memory, boot and playback regressions on ION, Intel and AMD |
| Add-on distribution | Existing online-only architecture retained | Rebuild and validate coherent add-on feed, versions, dependency and ABI compatibility; no publication yet |

## UNIVERSAL-13 starter dependency policy

All seven integration packages must remain available regardless of selected GPU.
The four application launchers (Chrome, Firefox, VacuumTube, RetroArch) depend
on three support packages (tools.flatpak, tools.externalhelper, tools.gnupg).
The actual seven-entry starter inventory and all seven recipe versions and
dependencies are checked. GnuPG revision 1 is unchanged; Flatpak revision 10
requires externalhelper revision 19 and GnuPG. For ION-legacy only, Chrome and VacuumTube revision 4 and Firefox and RetroArch
revision 2 require tools.flatpak revision 10, which requires externalhelper
revision 19. Existing sandbox policy is retained; no new startup arguments are
introduced. Non-ION device recipes are unchanged in simulated evaluation.
No squash: retain every implementation commit and later create a tested milestone.

The next required work includes authenticated PulseAudio/Bluetooth routing for
private browser sessions, broader chipset/audio coverage, graphics isolation
and build/runtime validation. This checkpoint does not replace the requirements
or final compatibility and test reports. No push or public image release.
