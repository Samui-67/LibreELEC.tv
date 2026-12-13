# ION Legacy — Linux 7.4 build and incident log

**Last documented: 2026-12-13.** Local terminal evidence, summarized without private machine names, user paths or raw logs. Commit links refer to confirmed Git objects only. The migration commit SHA and build result are pending local confirmation.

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
| First local migration commit and linux:target build | Command provided; execution/result not yet confirmed |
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
- Commit: local migration commit SHA pending.
- Status: source acquisition resolved; actual package build still pending.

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
- Commit: local migration commit SHA pending.
- Status: resolved. A reported console crash occurred around this step; its independent cause is unknown.

### K7-006 — Nested patch whitespace false positives

- Symptom: outer git diff --cached --check flagged context lines inside the two added patch files (leading context space followed by tab; blank context lines).
- Cause: the outer diff treats the inner unified-diff context as newly added text.
- Correction: preserve the patch bytes; verify the actual patched source with git diff --check; check other staged files separately; validate all five selected patches using GNU patch dry run with fuzz=0.
- Files: two new HID patch files; validation procedure only, no global Git whitespace setting changed.
- Evidence: all five patch dry runs passed; exact inventory matched, candidate configuration matched; final migration staged (11 files, 1461 insertions, 924 deletions). Reference worktree remained clean at b97dd5c889.
- Commit: local migration commit SHA pending.
- Status: resolved.

## Additional observations, not build failures

- A historical framebuffer revert is malformed at its final hunk; the experimental patch set omits it because the reference module does not import the two framebuffer globals. Runtime behavior remains untested.
- The ACPI source audit identified three obsolete interfaces used by the reference NVIDIA module. Driver-side compatibility is an open blocker, not a resolved incident.
- The source-level symbol audit cannot substitute for a target build and modpost. No changes to kernel symbol restrictions or the NVIDIA module license are planned.

## Next evidence to record

For each target build: exact source commit, target configuration, compiler version, relevant log excerpt, exit status, artifact hashes, root cause of failures, affected files, fix commit and regression result. Retain the Linux 6.6 reference. No public image, modified driver binary or claim of Linux 7.4 hardware compatibility is made here.
