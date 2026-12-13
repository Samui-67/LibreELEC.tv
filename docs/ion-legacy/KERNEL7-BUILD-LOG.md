# ION Legacy — Linux 7.4 build and incident log

**Last documented: 2026-12-13.** Local terminal evidence, summarized without private machine names, user paths or raw logs. The locally reported migration commit is `a46dbac905`. The target build and installed module inventory were verified from local terminal output; the migration was synchronized through merge a9078e7a59.

## Milestones

| Stage | Result |
| --- | --- |
| Separate development branch/worktree and source cache | PASS |
| Verified upstream source checkout, alternate build archive and checksums | PASS |
| Generic-to-ION Kconfig migration and required-option checks | PASS (host configuration only) |
| Eight historical ION kernel patches classified; two HID patches ported | PASS (static review; ACPI driver replacement pending) |
| Combined five-patch application and GNU patch dry run | PASS |
| Patched Kconfig (eleven exact assertions) | PASS |
| LibreELEC package recipe, patch files and configuration staged | PASS |
| First local migration commit and linux:target build | PASS (local terminal evidence; `a46dbac905`) |
| NVIDIA target build, private image and hardware regression | PENDING |

See [porting record](KERNEL7-PORTING.md) for source pins, patch hashes, configuration decisions and remaining acceptance gates.

## Incident register

### K7-001 — Worktree directory permissions

- Symptom: worktree creation failed because its parent was not writable; the local branch already existed.
- Cause: filesystem permissions at the new worktree location.
- Correction: create the new directory with appropriate ownership, then attach the existing local branch. Do not change the reference worktree.
- Evidence: separate worktree created on the pinned remote baseline; reference and development worktrees confirmed clean.
- Files/commit: filesystem setup only, no source commit.
- Status: resolved.

### K7-002 — Kernel source download failure

- Symptom: primary kernel.org download left an empty partial archive after redirect; LibreELEC mirror returned HTTP 404.
- Cause: source retrieval failure; precise upstream/network cause not established.
- Correction: verify the exact upstream tag/commit through a separate Git checkout for analysis; obtain the same commit's archive from GitHub using the checksum already pinned by LibreELEC's Amlogic recipe.
- Files: ION-specific block in `packages/linux/package.mk` (local migration).
- Evidence: upstream HEAD/tree and full Git integrity check; archive SHA256 and gzip checks; source cache registered after verification.
- Commit: `a46dbac905` (locally confirmed).
- Status: resolved; kernel target build and module installation completed.

### K7-003 — Missing host Kconfig tools

- Symptom: Kconfig failed with exit 127 when flex was unavailable.
- Cause: missing host build dependency.
- Correction: install flex 2.6.4 and bison 3.8.2 on the Debian build host.
- Evidence: listnewconfig/olddefconfig then completed successfully.
- Files/commit: host dependencies only, no source commit.
- Status: resolved.

### K7-004 — Unintended Generic build

- Symptom: separate Generic build reached kernel-firmware, although only Kconfig validation was intended.
- Cause: not established. The Kconfig run itself completed, and no persistent build-process or make-alias issue was established.
- Correction: stop unintended build; archive its thread logs and verify the archive before removing only the erroneous build directory. Run Kconfig from the explicit kernel tree with inherited make variables removed.
- Evidence: reference unchanged; subsequent Kconfig validation passed without recreating the unintended Generic build.
- Files/commit: local workspace only, no source commit.
- Status: recovered; initiating cause remains unknown.

### K7-005 — Patch directory removed during migration

- Symptom: after removing the eight old patch files, cp failed with “Not a directory”.
- Cause: git rm removed the now-empty device kernel patch directory; the migration script omitted mkdir -p before copying replacements.
- Correction: inspect partial staged/unstaged changes; recreate the directory and install the two verified patches and candidate configuration; register the verified archive cache. Do not reset the branch.
- Files: `packages/linux/package.mk`, device kernel patch directory, device kernel configuration.
- Evidence: patch bytes match verified originals; archive and config checksum checks passed.
- Commit: `a46dbac905` (locally confirmed).
- Status: resolved. A reported console crash occurred around this step; its independent cause is unknown.

### K7-006 — Nested patch whitespace false positives

- Symptom: outer git diff --cached --check flagged context lines inside the two added patch files (leading context space followed by tab; blank context lines).
- Cause: the outer diff treats the inner unified-diff context as newly added text.
- Correction: preserve the patch bytes; verify the actual patched source with git diff --check; check other staged files separately; validate all five selected patches using GNU patch dry run with fuzz=0.
- Files: two new HID patch files; validation procedure only, no global Git whitespace setting changed.
- Evidence: all five patch dry runs passed; exact inventory matched, candidate configuration matched; final migration staged (11 files, 1461 insertions, 924 deletions). Reference worktree remained clean at b97dd5c889.
- Commit: `a46dbac905` (locally confirmed).
- Status: resolved.

## First Linux 7.4 target build — 2026-12-13

- Source: local migration commit `a46dbac905`; clean development worktree after build.
- Target: Generic / ION-legacy / x86_64; Linux release `7.4.0-rc6`.
- Build parallelism increased from four to eight by restarting the build; compilation continued, with no reported build error or apparent loss of overall progress. Exact reuse of individual objects was not measured.
- Final build output shows module installation and DEPMOD. Subsequent artifact verification found:

| Artifact | Size / count |
| --- | ---: |
| bzImage | 34,891,264 bytes |
| vmlinux | 106,994,496 bytes |
| Module.symvers | 1,299,274 bytes |
| System.map | 14,399,570 bytes |
| Installed kernel module files | 1,029 |

- Reference worktree remains clean at `b97dd5c889`; 52 GiB of build-volume space available.
- Result: kernel target compilation and module installation passed on the reported local evidence. The restarted build's numeric exit status, runtime boot validation have not yet been recorded. Artifact hashes were subsequently verified.
- Next: use the actual Module.symvers for NVIDIA driver compatibility analysis and build/modpost verification. No NVIDIA target build or hardware test has yet passed.

## Additional observations, not build failures

- A historical framebuffer revert is malformed at its final hunk; the experimental patch set omits it because the reference module does not import the two framebuffer globals. Runtime behavior remains untested.
- The ACPI source audit identified three obsolete interfaces used by the reference NVIDIA module. Driver-side compatibility is an open blocker, not a resolved incident.
- The source-level symbol audit cannot substitute for a target build and modpost. No changes to kernel symbol restrictions or the NVIDIA module license are planned.

## Next evidence to record

For each target build: exact source commit, target configuration, compiler version, relevant log excerpt, exit status, artifact hashes, root cause of failures, affected files, fix commit and regression result. Retain the Linux 6.6 reference. No public image, modified driver binary or claim of Linux 7.4 hardware compatibility is made here.

## NVIDIA porting incidents

Compatibility patch commit: `a309a961ae`.

### K7-007 - Obsolete ACPI source path

Diagnostic lookup of video.c failed. Current source is acpi_video.c. Subsequent lookup passed. Resolved.

### K7-008 - NVIDIA archive filename

Incorrect assumed cache filename. Native LibreELEC unpack and all 17 historical patches passed. Resolved.

### K7-009 - Kbuild compatibility

Missing nvtypes.h due to obsolete EXTRA_CFLAGS. Patch 0003 uses ccflags-y. Original compiler error resolved.

### K7-010 - Conftest compatibility

Patch 0004 adds -fms-extensions. All 56 structure diagnostics eliminated across 104 compiler invocations. Resolved.

### K7-011 - SYSFB compatibility

Patch 0005 replaces screen_info with sysfb_primary_display.screen in nv.c and os-interface.c. Both objects compiled.

### K7-012 - Timer compatibility

Patch 0006 replaces del_timer_sync with timer_delete_sync. Regular export verified; nv.o compiled.

### K7-013 - ACPI architecture

nv-acpi.c fails because struct acpi_driver and associated registration APIs were removed. Preserve VGA and NVIF lifecycle. Open.

### K7-014 - DRM architecture

nv-drm.c fails because drm/drm_legacy.h was removed. Preserve GEM/PRIME and device lifecycle. Open.

### K7-015 - Interrupt compatibility

Patch 0007 replaces three in_irq calls with in_hardirq. os-interface.o compiled successfully.

### K7-016 - VMA compatibility

Partial symbol audit found GPL-only __vma_start_write in nv-mmap.o. Preserve locking and export restrictions. Open.

### K7-017 - Host command collision

Shell install command invoked APT. Explicit /usr/bin/install and byte comparison passed. Resolved.

All six kernel artifact checksums passed.
Reference b97dd5c889 remains unchanged.
Runtime validation and final modpost remain pending.

### K7-018 - Objtool fatal error in vendor RM object

- Symptom: combined NVIDIA object links, then objtool fails at .text+0xa34
  (unannotated intra-function call), exit 255; make exits 2.
- Evidence: Kernel7-23 through Kernel7-27 diagnostics. All four crosschecks
  reproduce the same diagnostic. Both old and new linked inputs pass the old
  tool's exit-code check but fail the new tool. No complete validation proven.
- Vendor RM SHA256: `3f96873b00a2252fbb6610eb3ecc315ccc5b685a2fc7dd61a24a43ccac34b12e`.
- Cause: pre-existing vendor object incompatibility exposed by stricter fatal
  error handling. Exact valid control-flow annotation remains unestablished.
- Files: unchanged vendor nv-kernel.o and kernel tools/objtool/check.c.
- Correction: none yet. Preserve candidate source changes and the evidence.
- Status: OPEN, release blocker. No final modpost or module produced.

### Candidate checkpoint for K7-013, K7-014 and K7-016

| Patch | SHA256 | Status |
| --- | --- | --- |
| 0008-vma-mapping-actions-candidate.patch | `5255ddd78966a3342e393337c5f292932a7bc32b0a61f61f68b9a5b8a361265c` | Compiler and partial symbol audit passed; runtime lifetime unverified |
| 0009-drm-gem-prime-candidate.patch | `94f2dca1571c45b5364a0475b68fed53f97c95573a3c91c9dad143de88caa27f` | Compiler passed; page ownership and device lifecycle require review |
| 0010-acpi-handle-notifiers-candidate.patch | `ad647251306f49b08e34597fd01cc97162e3b85f73cc763a3f44b6aa01422e55` | Compiler passed; native video policy and notifier lifecycle require runtime validation |

All six kernel artifact checksums and reference protection passed.
Source patches and this documentation are recorded together in the local
experimental checkpoint; no binary redistribution or automatic push.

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

### K7-019 - Post-build diagnostic interruption

- Symptom: the isolated module build returned zero but its diagnostic script
  stopped at missing host modinfo. A subsequent inspection stopped after
  readelf note output, without completing essential checks; exact reason
  for the latter interruption was not established.
- Cause: first failure was a missing host command in the effective PATH;
  the second script did not complete its diagnostic sequence.
- Correction: independent target readelf and nm checks with exit codes;
  essential metadata and symbol checks precede optional note decoding.
- Files: local diagnostic scripts only; no kernel or driver source change.
- Evidence: Kernel7-33 reports metadata, final symbol audit, section inventory,
  note decoder exit 0 and final integrity PASS. No rebuild needed.
- Status: resolved for artifact inspection. Runtime validation pending.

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
