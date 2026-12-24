# ION Legacy — Linux 7.4 porting record

**Status: experimental, 2026-12-13. Not a release or a hardware compatibility claim.**

## Scope and baseline

The Linux 6.6.71 ION reference remains separate and unchanged. The experimental branch starts from LibreELEC fork commit `a0eb052be1ef471e113e5eb1b6179724087d7d5b` (upstream base `e5bcf0982d66f82e8ce08b1626993810268c8a57`). The locally built reference was `b97dd5c889`. The local migration was committed as `a46dbac905`, and the first target compilation and module installation completed successfully according to the supplied terminal evidence. The migration was synchronized through merge a9078e7a59. This is a compilation milestone, not a published kernel image or hardware compatibility claim.

## Source and configuration

- Linux 7.4-rc6: upstream commit `292ac9b693fa0ccb541abb54c60a8507507ce364`, tree `5f43bb84d59eb5f898bce1b91796831b3a30c1c0`.
- Analysis source: verified shallow upstream Git checkout; full object integrity check passed.
- Build archive: [upstream GitHub archive](https://github.com/torvalds/linux/archive/292ac9b693fa0ccb541abb54c60a8507507ce364.tar.gz), using the existing SHA256 pin from LibreELEC's Amlogic recipe for the same commit: `4b2e091fcdad03f9dacd75578aa4d9ba848c0d31cff4e8c1e805eca9398408bd`. Local SHA256 and gzip integrity checks passed; archive approximately 263 MiB.
- Generic 7.4 configuration is the starting point. Preserve generic x86-64 CPU baseline (no native CPU selection); retain Generic five-level paging configuration, with actual hardware fallback to be tested. Select lazy preemption as the candidate successor to voluntary preemption.
- Retain NTFS3 (required by the existing ION udevil mount helper), XTABLES_COMPAT, swap, ZRAM with LZ4 backend/default, simple framebuffer and SYSFB_SIMPLEFB, SATA_NV, FORCEDETH, NVIDIA MCP HDMI audio, ACPI sleep, and legacy HID support. Nouveau and SimpleDRM remain disabled for this candidate.
- Patched candidate configuration SHA256: `68bf6671169c52930dd2ef20db4448711498fe70ced28462869d37d812318b64`. Host GCC 14.2 Kconfig normalization passed, and the subsequent LibreELEC kernel target compilation completed. Final configuration and artifact hashes have been recorded. The previous ION firmware policy, glibc minimum-kernel setting and disabled perf build are retained for this experiment.

## Historical patch disposition

| Previous ION patch | Linux 7.4 candidate decision |
| --- | --- |
| OUYA | Port HID integration; original 131-line driver blob retained (`4344a47b40af982906d18b46611fbc9e1ee60fa2`); restore HID_OUYA=y. |
| PS3 remote autorepeat | Port V2 using input_enable_softrepeat before input registration; preserve 500 ms delay and 125 ms period. |
| iMON diagonal handling | Use LibreELEC Generic equivalent. |
| PM async suspend/resume | Use LibreELEC Generic equivalent. |
| Anysee short read | Already present upstream; reverse application and source conditions checked. |
| GCC C23 compatibility | Upstream GNU C11 flags cover kernel, realmode, compressed boot and EFI stub; first kernel target compilation passed. |
| ACPI bus_get_device revert | Omit for experimental kernel; driver-side compatibility unresolved. |
| registered_fb revert | Omit for experimental kernel; reference source and module inventory show no dependency on the two legacy framebuffer globals. Runtime confirmation pending. |

Selected patch set (in build order), SHA256:

| File | SHA256 |
| --- | --- |
| 0062-imon-pad-ignore-diagonal.patch | `6775b32fdcaa21fd91a723db7b794fca99f651d071179f1a0e5f65c1288d83e0` |
| 9900-i915-10bit-hack.patch | `79e95885b65f08fc5509eecac8d737e25ef3e1afcbeff6b647e63f97223e15a7` |
| 9901-pm-disable-async-suspend-resume-by-default.patch | `1f254ef3ec3e996e3c21fe81343224d993680db53277210613c314d270864626` |
| 0051-hid-ouya-linux-7.4.patch | `d0511a9ab8eab9e0cef984bbca1968a011dc489d61f44a2fcc7d9f10e03d5cb0` |
| 0058-hid-sony-ps3remote-autorepeat-v2.patch | `f265dffa11cc8e8deef51cf6ef3c7784fca860e27780b1318144120f7dd9d6f9` |

Combined application in an isolated kernel worktree passed: 9 files, 163 insertions, 2 deletions. GNU patch dry runs passed without fuzz; two Generic patches had line offsets. Patched Kconfig retained all eleven explicitly checked settings, with HID_OUYA=y the only delta from the prior normalized candidate. Actual patch inventory matched five files. Original patch authorship is retained.

## NVIDIA 340.108 compatibility

The reference module's 195 undefined symbols were compared with source-level export declarations: 165 regular candidates, 10 special-macro candidates, one cross-architecture classification false positive (__virt_addr_valid is regularly exported on x86), 19 with no direct export found. This is a preliminary source inventory, not Module.symvers or ABI validation. ACPICA's Linux export macro maps to EXPORT_SYMBOL.

Outstanding: acpi_bus_get_device, acpi_bus_register_driver and acpi_bus_unregister_driver. The old NVIF lookup is a presence check; notifier registration uses an ACPI handle. Modern ACPI device lookup helpers are GPL-only; do not alter symbol restrictions or the NVIDIA module license. Preserve existing notifier registration, synchronization, retirement, cleanup and ACPI behavior. A working replacement is not yet demonstrated. No direct reference to registered_fb or num_registered_fb was found in the reference module.

## Gates before claiming success

1. **PASS (compilation and installation):** Linux 7.4.0-rc6 target built; bzImage, vmlinux, System.map and Module.symvers verified present; 1,029 installed kernel module files. Build log and candidate configuration retained locally. Artifact hashes verified; runtime validation remains pending.
2. Port and build NVIDIA 340.108; verify modpost, module dependencies, license and ABI.
3. Build a private test image only after both targets pass.
4. Test ASRock ION 330: boot, shutdown/suspend, SATA/USB, HDMI audio, Kodi VDPAU 1080p and 1080i50 deinterlacing, GLX/OpenGL, browser and VacuumTube hardware acceleration, RetroArch, audio handoff/return, repositories and add-on installation, VNSI/timeshift, ZRAM, and regression against the working reference.
5. Additional GPU and CPU compatibility, LE14/X11 independence and public distribution require separate validation. No binary or image is published by this documentation change.

See [build and incident log](KERNEL7-BUILD-LOG.md).

## NVIDIA porting checkpoint

Compatibility commit: `a309a961aedffec381666d44d1bf2f097362b5f9`.

All six kernel artifact checksums passed. Reference b97dd5c889 remains unchanged.

Actual reference symbol audit: 195 imports, 179 available, 16 missing, zero GPL-only.

NVIDIA compilation: 22/24 C objects passed; 23/25 total objects present. ACPI and DRM remain incomplete. Build exit code: 2.

Partial symbol audit: 151 regular exports, one GPL-only import and 14 unresolved symbols. Final modpost remains pending.

| Patch | SHA256 |
| --- | --- |
| 0003-kbuild-use-ccflags-y.patch | b75a541aca4736bf25bfbc9edbfeee4df073f232a649bdaab5295ea4638858cf |
| 0004-conftest-enable-ms-extensions.patch | 4761bcf670dcab5868a3ac88fc543d07e2e9377a04f26a13484138464b72b302 |
| 0005-use-sysfb-primary-display.patch | 02e4c288adde1617f7be4d28fd164f2f3cbca8313e7e23eb3049759ddb24241d |
| 0006-use-timer-delete-sync.patch | 3430f50c4e6368e7a23bdbf11136af7d24de2680bcbce1dbb6924364014f67f1 |
| 0007-replace-in-irq.patch | 4f558f6e4c01cd11f681bab87ae0843d36d22cfdb0898e86a0b6945be3bed675 |

Kernel export restrictions and module license remain unchanged. Preserve ACPI, GEM/PRIME and VMA synchronization. No runtime or release claim.

## Verified kernel artifact checksums

```text
5330bb12a608e54d2743da5008b29391b859a90f4a6b2d46eaa7f8bf46a155ab  .config
337b608b35f41ad384baee91fffd94c70592d7630d3eb2ffe9645e81171030a6  arch/x86/boot/bzImage
cf63a6a8ed5f81cfc376bf4a9e994d72a6c4006e4073e3bb4d8397e7e2f1704a  vmlinux
94657616d58b266da42cecad9d2791985d4af9066613d4603f542d5201b18131  arch/x86/boot/compressed/vmlinux
86accec173b08590714a134f60d60d1ba72ff52c15c1cf736dab44f02a57e4d7  Module.symvers
2e767e463047c6a1e2ba49e649ff546b44c412fb92d01be9478a162e4298ba83  System.map
```

## Objtool release blocker

Experimental checkpoint, 2026-12-13. Patches 0008 (VMA), 0009 (DRM) and
0010 (ACPI) are compile-only candidates. All 24 C translation units and
25 objects were present; partial import audit: 191 regular kernel exports,
zero GPL-only imports and one unresolved symbol (__this_module).
This is not final modpost or ABI validation. NVIDIA build exit: 2.

The identical proprietary NVIDIA RM object from the 6.6 reference and 7.4
candidate triggers an unannotated intra-function call at .text+0xa34.
Crosscheck with unchanged validators:

| Linked input | Objtool 6.6 | Objtool 7.4 |
| --- | --- | --- |
| Reference | Warning, exit 0 | Error, exit 255 |
| Candidate | Warning, exit 0 | Error, exit 255 |

The earlier exit zero does not establish successful full validation.
Upstream intentional fatal-error handling: commit
`0b10177114d1e434af850b377cf5e6620dd1d525`, April 1, 2025;
https://lkml.iu.edu/hypermail/linux/kernel/2504.0/00143.html
The accompanying diagnostic change explicitly covers this error:
https://lkml.iu.edu/2504.0/00149.html

No validation bypass, kernel security configuration change or vendor binary
modification is made. A supported and verifiable solution for the RM object
is required before modpost, module loading, or an image build. VMA lifetime,
GEM/PRIME page ownership, ACPI event handling and ION hardware behavior
remain unvalidated. AGP and dynamic hotplug are outside the candidate scope.
No hardware compatibility or release claim. Keep the 6.6 reference unchanged.

## K7-018 follow-up: vendor metadata and independent Debian reproduction

The metadata inventory of the unchanged NVIDIA 340.108 resource manager
completed. Its ELF object has 13 sections; no debug or unwind sections or
additional vendor metadata sidecars were found by this inventory. All six
kernel artifact hashes and reference protection passed. This is an inventory,
not proof that no additional metadata exists elsewhere.

Independent evidence: Debian bug #1107953, reported 2025-06-17, describes
NVIDIA 340xx failing at the identical .text+0xa34 intra-function call.
Its Linux 6.12/6.15 comparison reports exit codes 0 and 255, respectively,
consistent with our Linux 6.6/7.4 crosscheck. The follow-up on 2025-09-20
reports a module-specific objtool exception for affected proprietary modules.
https://bugs.debian.org/cgi-bin/bugreport.cgi?bug=1107953

The Debian exception is not evidence of successful validation. It has not
been adopted in this branch. No kernel validation or GPL export restriction
has been changed. No complete module, final modpost or runtime result exists.
The remaining task is to establish a validation-preserving compatibility
approach with upstream expertise. Keep the experimental source checkpoint
separate from the working Linux 6.6 reference. No public binary release.

## Isolated NVIDIA module link milestone — 2026-12-13

Current status supersedes earlier statements that no final module exists.
Source checkpoint: `615a5ea4fd` (patches 0003–0010). An isolated local
compile-only experiment used the documented module-specific Debian objtool
exception for the linked NVIDIA object. The normal kernel and reference
configuration were not changed. The exception is not in the source branch.
The proprietary RM object remains unchanged.

- NVIDIA build exit 0; modpost and final module link completed.
- Driver 340.108, license NVIDIA, vermagic `7.4.0-rc6 SMP preempt mod_unload`.
- ELF64 x86-64 relocatable module, 14,471,032 bytes (unstripped).
- SHA256: `cf343760a0a2b1ec6077be07dfabd2b11df602a66214b1e1a9b20a00dc05a3aa`.
- Build ID: `d528807e4891f1bc85fa5b354657d77e468aceb1`.
- 191 final imports; zero unresolved and zero GPL-only imports in the
  comparison with the built kernel Module.symvers.
- Modpost warning: missing MODULE_DESCRIPTION(); nonfatal.
- All six kernel artifact hashes and module checksum passed again.
- Evidence: local logs Kernel7-31 through Kernel7-33.

Objtool validation of the linked NVIDIA object was NOT performed. K7-018
remains a validation blocker. The symbol inventory does not establish ABI,
control-flow, runtime, or hardware correctness. VMA lifetime, GEM/PRIME
ownership and ACPI behavior remain unvalidated. No module installed, loaded,
or included in an image by this checkpoint. No binary distribution.

## Native package experiment — 2026-12-13

Kernel7-35: util-macros:target, libvdpau:target, patchelf:host and
xorg-server:target all returned zero. Xorg 1.20.14 completed installation
into the package staging tree. Total elapsed time 3 min 42 sec; 51 GiB
available afterward. Kernel hashes and isolated module checksum passed.

Kernel7-36: native NVIDIA 340.108 package build completed with explicit
`ION_K7_EXPERIMENTAL_OBJTOOL=1`. The recipe defaults to normal validation;
its package stamp includes the experimental setting. Only the linked
NVIDIA object is excluded in the opt-in build, following Debian bug
1107953. Kernel configuration and objtool implementation are unchanged.
The two staged module copies matched the built module; final import audit
found no unresolved or GPL-only imports. The native package module SHA256:
`e3cfc5b5e0f6b68a543a7555b3692f75464e2233057d4a633afecc13f2414cb1`.

This is a private package-staging result, not a validated or distributed
image. No module loaded. K7-018 remains a validation limitation; VMA,
DRM/GEM/PRIME and ACPI runtime behavior are untested.

## Full private image and initial hardware milestone — 2026-12-13

This checkpoint supersedes earlier build-only status statements; previous
entries describe historical intermediate results.

- Tested source commit: `751718b7d80fb9beb6bb698f608af5f0c1cf6f29`.
- Full image build: exit 0; script and final integrity checks: exit 0.
- Kernel release: Linux 7.4.0-rc6; NVIDIA 340.108; LibreELEC 13 / Kodi 22.
- All six recorded kernel artifact checksums passed; reference protection
  passed. The staged NVIDIA module and the image staging copy matched.
- Remaining build-volume space: 33 GiB.
- Compressed private image: 366,416,131 bytes (approximately 349.4 MiB).
  The maintainer verified its SHA256 again after copying it.

| Artifact | Bytes | SHA256 |
| --- | ---: | --- |
| KERNEL | 34891264 | `337b608b35f41ad384baee91fffd94c70592d7630d3eb2ffe9645e81171030a6` |
| SYSTEM | 330756096 | `c77d6e2a74ce0efd32993a62e8eefddfd3daa28a28892e7de22240464385f4b9` |
| Private image (gzip) | 366416131 | `cbefe1aa589a60ba90eabc67f4d81daf035a8a9d76d6d310c43849cdfe22c4fd` |
| Staged NVIDIA module | — | `e3cfc5b5e0f6b68a543a7555b3692f75464e2233057d4a633afecc13f2414cb1` |

Initial ASRock ION 330 hardware observations reported by the maintainer:
boot/use of the system, VDR, SSH and hardware acceleration look OK.
These are preliminary functional observations, not an instrumented
performance or complete graphics validation. Flatpak installations are
in progress; no result is claimed for Chrome, Firefox, VacuumTube or
RetroArch on this kernel yet.

Remaining acceptance gates: collect runtime kernel/driver and graphics
evidence; confirm 1080p and 1080i50 playback, Flatpak acceleration,
RetroArch, HDMI audio handover and return to Kodi, ZRAM, ACPI/power
management, SATA/USB, remote controls, repositories and add-on installation;
compare performance with Linux 6.6; demonstrate a standard image build
from a fresh checkout without private scripts or prepared binaries.

K7-018 remains open: the linked proprietary NVIDIA object has not passed
objtool validation. A successful boot does not prove control-flow or
lifetime correctness. The current experimental package requires explicit
opt-in; the strict default remains unchanged. Do not equate this milestone
with a production release or independent clean-build reproducibility.
No binary or image is being distributed.

## Patch metadata normalization — 2026-12-13

Follow-up to the review comments on device profile commit
`e3fb5f18d641be5fb283071f10e6b392d3f0f4bb` and Kodi commit
`a04013a90898261036182064ee15cfca881f2b9e`.

Both branches already contain the complete original Generic X11 options
(blob `a67058d5140fdb39b39f3df40a781eec113a936f`) and the four reviewed
Kodi patches with Git diff headers, subjects, descriptions and attribution.
The eight new NVIDIA Linux 7.4 patches lacked Git diff headers and
explicit integration attribution. They have now been normalized without
changing their source-code payloads.

- Added a Git diff header for each of the 13 file sections.
- Added explicit integration attribution (Samui-67, AI-assisted), origin
  commit links and the [PATCH] subject prefix. Existing descriptions,
  upstream references and vendor authorship remain intact.
- All 41 unified-diff hunk lengths were checked before the updates.
- After publication, removing only the newly added metadata and subject
  prefix reproduced each original patch exactly (8/8).
- Original checkpoint: `35bfeda748a9b91a1d4996298ce9fdc9e59bcb37`.
- Formatting-only checkpoint: `39ddd36919a9c7350b063727726a5eb57b9fcf0c` (eight commits).

| Patch | New Git blob SHA-1 |
| --- | --- |
| 0003 | `ab472a70556623796b169db8b6043a888af8e119` |
| 0004 | `a02338ed7a7c2de186a6da7824d4a1c17c9b60ca` |
| 0005 | `3a6520bb30ba8a652e1f666cdfaf836e15ee68ac` |
| 0006 | `5e8d4de07e5c6264e6c1f9b0167e2b24fc2a752f` |
| 0007 | `5e299468f696dcd8154639c65645f78fd103f217` |
| 0008 | `bea1c823cb40f6ce4648749de51e04ac42c47833` |
| 0009 | `2d41590adbb660ae4e2eec8207b04e7e954a3286` |
| 0010 | `0cbd15821b926863a511b300593219c6bf7520c6` |

Earlier SHA256 entries identify the original historical patch artifacts,
not the reformatted files. The Git blob IDs above identify the new files.
The existing private image and its tested source commit are unchanged.
Actual patch application against a freshly unpacked source tree and a
standard clean build remain pending. No new runtime or objtool validation
is claimed. No changes were made to the Linux 6.6 branch.

## ZRAM runtime checkpoint — 2026-12-13

Maintainer-provided SSH terminal screenshot, approximately 15:37 local time,
from the private image based on `751718b7d8`:

- `uname -r`: 7.4.0-rc6.
- `/proc/swaps`: /dev/zram0, partition, 1,636,012 KiB, used 0 KiB,
  priority 100.
- `/sys/block/zram0/comp_algorithm`: [lz4] (active).
- `mm_stat`: 4096 64 20480 0 20480 0 0 0 0.
- `free -m`: 3,195 MiB total, 540 MiB used, 439 MiB free,
  26 MiB shared, 2,318 MiB buff/cache, 2,655 MiB available;
  swap 1,597 MiB total, 0 MiB used, 1,597 MiB free.

Result: runtime activation, swap registration and LZ4 selection confirmed.
Sustained compression under memory pressure and comparative performance
have not been measured. No new driver validation or release claim.

## Build resource defaults and starter compatibility review — 2026-12-13

Build-only change: `0df395defe3c572fa198ba613b6c8bcae843716b`.
The ION image entry point now sets a conservative default package/compiler
parallelism before the starter build, only for Generic / ION-legacy / x86_64
and only when neither THREADCOUNT nor CONCURRENCY_MAKE_LEVEL is specified.
The nominal job budget uses detected CPU count, total physical RAM (2 GiB
reserved, 1 GiB per nominal job) and a ceiling of 12. Explicit tuning is
left unchanged. This is a heuristic, not a hard memory or process limit;
large builds and container limits may require manual tuning.

Bash syntax check of the inserted block and seven simulated cases passed:
16 CPUs/14 GiB -> 3 workers x 4 jobs; 4 CPUs/4 GiB -> 1 x 2;
1 CPU/1 GiB -> 1 x 1; 64 CPUs/128 GiB -> 3 x 4; explicit 2 x 6
retained; a single explicit THREADCOUNT retained; other device unaffected.
The remote file was subsequently read back, and removal of the inserted
block reproduced the prior scripts/image content exactly. An initial
immediate read-back verification did not match; the subsequent read-back
and branch comparison confirmed the intended insertion only.
Full image rebuild and measured build-time benefit remain unverified.

Starter review against the pinned upstream baseline
`e5bcf0982d66f82e8ce08b1626993810268c8a57`:

| Package | Recipe comparison / decision |
| --- | --- |
| tools.gnupg | Identical recipe; candidate for official online delivery |
| flatpak.firefox | Identical recipe; candidate for official online delivery |
| flatpak.retroarch | Only project URL differs; candidate for official online delivery |
| flatpak.chrome | ION-specific revision and launch-argument policy |
| flatpak.vacuumtube | ION-specific revision, dependency and launch-argument policy |
| tools.flatpak | ION-specific dependencies, revision, X11 authentication and seccomp configuration |
| tools.externalhelper | ION-specific X11 implementation and dependency changes |

Recipe equivalence is not binary compatibility or evidence of official
repository availability. Shared build logic, native library ABI,
x86-64 ISA requirements, actual ZIP contents, dependencies, session
handling and install/update behavior must be checked before replacing
any starter. Preserve the existing seven-package seed and installed
applications until those checks pass. No additional repository or
offline catalogue is introduced by this checkpoint.

CPU review: TARGET_CPU remains x86-64; ION Go builds select GOAMD64=v1.
The Beetle PC-FX, Beetle SuperGrafx and Opera patches retain a software
count-leading-zero path by disabling the respective LZCNT implementation.
They are compatibility adaptations rather than general performance tuning.
A runtime-dispatch alternative needs upstream-source and actual Atom
runtime testing before replacement. No removal or ISA change is made.

The explicit experimental NVIDIA package opt-in remains necessary.
The unmodified standard make image command has not yet been validated
from a clean checkout. Do not silently relax the strict objtool default.
No change to the tested image, Linux 6.6 branch, installed applications
or NVIDIA runtime code is made by this checkpoint.

## Flatpak application runtime checkpoint — 2026-12-13

The maintainer reports successful installation and operation of all four
Flatpak applications (Chrome, Firefox, VacuumTube and RetroArch) on the
private ASRock ION 330 image from source commit `751718b7d8`.

Chrome streaming test (Kubb.tv), SSH observations at 15:48–15:49 local time:
- Running kernel: 7.4.0-rc6; NVIDIA-SMI and driver version: 340.108.
- GPU: ION; temperature 63 °C; GPU memory 72/253 MiB; performance state P12.
- GPU utilization not reported by this driver/hardware combination.
- CPU snapshot: 77.4% user, 18.9% system, 1.3% soft IRQ, 2.5% idle
  (rounding); load averages 5.08, 4.49, 3.68.
- RAM: 3,195 MiB total, 779 MiB used, 2,415 MiB available; swap 0 MiB used.
- Chrome process mappings contain NVIDIA libGL, libnvidia-glcore and
  libnvidia-tls 340.108, plus libva and libva-drm 2.2400.0.
  No libvdpau mapping was visible in the supplied filtered output.
- Maintainer reports occasional slight stutter, but acceptable playback.

This establishes initial application functionality and NVIDIA library
loading, not proof of hardware video decoding in Chrome or other Flatpak
applications. The snapshot is not a controlled benchmark; codec, resolution,
decoder selection and a matched Linux 6.6 comparison are not recorded.
ZRAM activation with LZ4 was separately confirmed; swap was unused.

Detailed acceleration, audio handover, sustained playback and remaining
regression checks, independent standard clean build and K7-018 validation
remain open. Preserve the tested image and Linux 6.6 reference. No public
binary distribution or production release is claimed.

## Audio handover runtime follow-up — 2026-12-13

The maintainer subsequently reports that audio handover and return to Kodi
also work across the tested external applications on the private ION 330
image (751718b7d8). This is a user-reported functional result; individual
session logs, repeated-cycle measurements and detailed decoder evidence
have not been supplied. The independent clean standard build, performance
comparison and K7-018 validation remain open.

## Firefox streaming follow-up — 2026-12-13

The maintainer reports smoother video streaming in Firefox than in Chrome
on the private Linux 7.4-rc6 ASRock ION 330 image from `751718b7d8`.
Chrome playback was acceptable with occasional slight stuttering. These
are qualitative observations, not a controlled comparison: codec,
resolution, decoder choice, frame-drop counts and matched CPU measurements
were not supplied for Firefox. No additional hardware-decoding claim is
made. Both browsers remain supported test applications; no runtime code
change or replacement of the tested image is required by this observation.
