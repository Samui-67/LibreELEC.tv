# Universal hardware development checkpoint — 2026-12-14

Status: development source checkpoint through UH-020, not a release. The previous working ION image predates these changes. The universal kernel and image have not been built or boot-tested. Preserve the existing device and all reference branches. This document supplements UNIVERSAL-HARDWARE-REQUIREMENTS.md, UNIVERSAL-HARDWARE-IMPLEMENTATION.md and UNIVERSAL-HARDWARE-CHECKPOINT.md. Per-commit diffs are authoritative for exact changed paths.

Base: `a7dd2b9d5394cd4e5a4b1b1a638705ab632c3312`. Implementation head: `1785da5c734e6423d6bb387669b2e4fa1eb48386`. Twenty implementation commits follow; preserve individual commits and do not squash or rewrite history.

| ID | Commit | Step | Change | Evidence / limit |
|---|---|---|---|---|
| UH-001 | `18ddee896b06c25c5a6b9a6804f22ec85bf1bf48` | U02/03 | Hardware inventory; PCI, ALSA and USB roles, GPU profiles, unique boot GPU; AMD ACP class 0480 and USB4 corrections. | 13 fixtures; live Debian host inventory; source only. |
| UH-002 | `6ef01c1d92f41820a276e5e1687573298de6f3ae` | U03 | AMD PS audio, USB4, SiS I2C modules. | Kconfig normalization; no kernel rebuild. |
| UH-003 | `81dcd2043961650ce8d34388ae9f3b83fee9b8db` | U04 | SoundWire, AMD ACP7x/PS machine, Intel AVS/DMIC, SOF top levels, CS8409, FireWire audio, USB4 networking; alsa-ucm-conf. | Kconfig roundtrip; 12 groups accepted, 14 deferred. |
| UH-004 | `4842c69ff776d52947802221d373b7836758ab64` | U05 | SOF ACPI/PCI and Intel/AMD DSP platforms, SoundWire codecs; preserve case-sensitive ACP symbols. | 47 groups accepted; Vangogh machine deferred; Kconfig only. |
| UH-005 | `dab867b5067e7f54a1a0933ba227934af5e95106` | U06 | Device-specific runtime firmware list; pinned Intel SOF 2026.09.2 package. | 3,488 family files, 205,381,122 bytes; SOF staging 57 MiB; SHA verified. |
| UH-006 | `04ef4957b7c76b25fa3a44ecc1fc174c3b04f46c` | U07 | AMD early microcode and e100/rtl_nic firmware in device-scoped linux recipe; keep Intel. | 208 files, 19,745,587 bytes; modular GPU preflight; older AMD initrd path unproven. |
| UH-007 | `b1fc704eb3902193f5f4c0c446bbdb344c22d874` | U08 | AMDGPU/i915/Radeon y to m; Xe remains m, DRM core y. | 10 normalized transitions including dependent DRM/CEC helpers; Kconfig only. |
| UH-008 | `202d8a1c0d040c0e4d767f7ddccd4873e7357d1a` | U09b | Mesa 26.3.2, GLVND and llvmpipe for ION-legacy; crocus/i915/iris/r300/r600/radeonsi/svga/virgl. Archive old Mesa patch byte-identically. | Verified archive and build flags; U09 stopped on tracked patch; source only. |
| UH-009 | `58f497e9e024a422730087643a08d765dd4541cd` | U10 | Central gpu-stack-select/xorg-select, delayed selection, systemd ExecStartPre and old udev activation suppression. | 16 selector fixtures and inventory; host AMD detected; source only. |
| UH-010 | `69d55adb6feba69731a615f62f4ea6ec867d16f9` | U11 | gpu-runtime-profile and Flatpak device/session separation; Mesa default GL, NVIDIA 340 extension only for legacy. Flatpak rev 9. | 13 profile fixtures and mocked preflight; source only. |
| UH-011 | `77ff5d4b6b2c52e34a9c819c9145c57cb9f13c6a` | U12 | Auto audio/display defaults and active output selection for non-ION GPU; keep ION MCP79 settings and explicit preferences. externalhelper 19, flatpak 10. | Policy tests; private PulseAudio/Bluetooth paths still open; source only. |
| UH-012 | `092cf3c253a0de6c3033e84656f5e4d1d0971061` | U13 | All seven starter packages checked; four application starters depend on tools.flatpak revision 10; checkpoint with commit/path audit. | Seven package and dependency tests; source only. |
| UH-013 | `71b5a9cb6d329bb17dd49afd923b214e260e1813` | U14 | Legacy boot-critical SATA/PATA; SMBus, GPIO, LPC, ACPI, PCI hotplug; AVS/SOF machine and codec dependencies. | Kconfig groups/roundtrip; PINCTRL_AMD and Vangogh deferred. |
| UH-014 | `527a2b3f2c1e71995f3520a4b2f1a9544a0dd1a1` | U15 | PINCTRL_AMD=y, SPI and SPI_MASTER=y, AMD Vangogh machine=m. | Deferred groups resolved; literal firmware path audit started; Kconfig only. |
| UH-015 | `9292bffcfc13368805fd076f249019a85ded17f0` | U16 | SPI AMD/DesignWare/PXA2xx and Cirrus/TI HDA SPI codec support; firmware provenance audit. | 6 groups, 10 options; 4/31 literal paths present, 27 unresolved; no fabricated aliases. |
| UH-016 | `f34bf4b8d6042b4c261aad8f6249a0876fa9dca9` | U17 | xorg-busid-config, decimal PCI domain/bus conversion, generated config for unambiguous multi-GPU and manual layout precedence. | BusID fixtures; source only. |
| UH-017 | `86b00f839980ec737e8a52f6dc8843f32d547a8f` | U18 | Connected DRM display prioritization with firmware-primary tie handling and manual-layout protection. | 23 selector fixtures, host 780M correct, BusID/Flatpak/inventory tests; source only. |
| UH-018 | `9ccf33a86681c8e64c5c6e50e6b19deed4d51e2e` | U19d | Guarded modular Nouveau, target libdrm/Gallium, modesetting Xorg path, Mesa Flatpak policy, NVIDIA firmware family. | 14 isolation and 26 selector fixtures; Kconfig, Mesa SHA, firmware budget; source only. |
| UH-019 | `b4921b5de3ff5e03195f688aa757e6296e20d9a6` | U20b | Isolated NVIDIA 580.196.11 payload staging helper and tests; no system install. | Verified installer, 18 files, ELF dependencies/SONAMEs, 376 MiB, six fixtures; staging only. |
| UH-020 | `1785da5c734e6423d6bb387669b2e4fa1eb48386` | U21d | Candidate DRM API patch for NVIDIA 580, atomic_create_state and relocated fbdev helper header; reference compilation audit. | 5 modules built; zero unresolved and GPL-only imports; 49,243 objtool warnings; checkpoint only. |

## Build and regression boundary

The existing Linux 7.4.0-rc6 kernel, GCC 16.2.0 and GNU ld 2.47.20260726 were used in an isolated copy for the NVIDIA 580 proprietary build. The candidate patch is `docs/ion-legacy/candidate-patches/nvidia-580.196.11/0001-linux-7.4-drm-state-api.patch`; it is not applied by the image build. The private module files were temporary and are not release assets. The verified build had 11 compiler jobs; no additional objtool exception, module license change or GPL export bypass. Compilation and modpost completed, but objtool emitted 46,737 warnings on nvidia.o and 2,506 on nvidia-modeset.o (49,243 total). Missing pahole was a warning, not the demonstrated failure. Do not equate compilation with mitigation integrity or runtime readiness.

```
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

Original build log SHA256: `82a142e6304d29b3334fa3884f0bd9a104f5988f46ad552049e835a2d8316b3c`. Patch normalized SHA256: `dac96744410f4f5afb184e4bbc2bc8ef119320f9eff04dd240d2f824dd4cda5d`. No private raw logs or proprietary binaries belong in the repository.

## Recorded failures and recoveries

- U09 stopped before modifying sources because the old Mesa glibc C23 patch was tracked; U09b archived the unchanged patch and verified the newer Mesa archive.
- U19: Mesa archive missing; U19b HTTPS redirect to HTTP rejected; U19c verified direct HTTPS download and cached it, then stopped at the 512 MiB NVIDIA firmware review limit. U19d raised the review limit to 544 MiB for the verified 560,380,109-byte family (491 files), including large GSP duplicates/aliases. Final compressed image growth is unmeasured; review actual requested versions and deduplication semantics.
- U20: workspace under mount root lacked permissions; U20b used the writable device source cache, verified the official installer and staged isolated files. The invalid ELF diagnostic was an intended negative fixture.
- U21: removed plane/CRTC reset API and relocated framebuffer header stopped compilation. U21b ported to atomic_create_state with subclass state initialization and ERR_PTR(-ENOMEM), and fixed header include. Successful module build then failed the outer Git whitespace check on unified-diff blank context lines. U21c could not find local original log; U21d verified the uploaded original and normalized ten blank context prefixes; git/patch fixture equivalence passed and UH-020 committed. No rebuild during checkpoint recovery.

## Remaining work in priority order

1. Test the open NVIDIA 580 kernel modules from the same verified installer against an isolated reference kernel copy, apply the candidate DRM changes only after verifying exact source contexts. Keep strict objtool/modpost and authentic license metadata. Compare actual warnings, symbol dependencies, and GPU coverage. Open kernel modules cannot replace the older proprietary stack for all hardware. No modern module auto-activation before validation.
2. Implement version-isolated runtime selection, authoritative PCI/subsystem support tables, Xorg ABI compatibility, GLVND/GLX/EGL/VDPAU/VAAPI and Flatpak extensions, module/firmware and library dependencies. Protect NVIDIA 340.108 and avoid simultaneous conflicting NVIDIA modules. Nouveau is modular and deliberately gated on absence of protected 0874/0876/087d IDs and proprietary modules. Mixed legacy/new NVIDIA remains unsupported. A physical fallback and delayed connector discovery still require tests.
3. Complete independent audio backend selection and handover (PulseAudio, Bluetooth, HDMI/DP, analog, SPDIF, USB, AC97), resolve missing DSP firmware only from verified redistributable sources; review chipset/CPU baseline and runtime dispatch, optional video decode backends, network/USB/storage, and all seven online starter integrations. Kodi repositories remain unchanged, no offline ZIP catalog or MakeMKV.
4. Review space and RAM before building; use dynamic parallelism on the 16-thread host with a RAM reserve. Preserve reference image and build trees. Build and verify the actual expanded universal kernel, Mesa, modules, dependencies, addons, private image and clean checkout. Measure image size, boot time, RAM/ZRAM, CPU/video decode and regression tests on ION, Intel, AMD and appropriate NVIDIA hardware. Report failures and limits accurately. No public image release or claims of certified support without validation and licensing review.

Existing test evidence is limited to source tests, Kconfig normalization, firmware/driver staging and the old reference-kernel compilation. The previous ION hardware run applies to its old source commit only. All commits must remain separate, with English implementation documentation and honest test-status labels.
