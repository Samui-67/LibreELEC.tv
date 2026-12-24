# U503 – RS690M Flatpak image candidate

## Evidence
U502 (2026-12-23 11:28:50) confirmed direct GLX rendering on ATI RS690:
DRI2=1, DRI3=0, OpenGL 2.1 Mesa 25.1.9, GL_ERROR=0x0 in all three
runtime sandboxes. Flatpak listed Chrome/VacuumTube on GL 26.08 and
Firefox/RetroArch on GL 25.08. All test-added refs were removed
(FLATPAK_REF_RESTORE=PASS); Kodi remained active. Missing optional drirc
files were informational. This is GPU rendering evidence, not proof of
video hardware decoding, EGL contexts, browser compositing or playback.

## Candidate
- Source-only commit: stage both exact U502-approved U501 bundles from
  Downloads when ION_R300_FLATPAK_BUNDLE_DIR is supplied. Hash-check both.
  These local compiled artifacts are not in Git; a fresh checkout without
  the two approved bundles cannot reproduce this candidate as-is.
- Select only for the actual U480 native DRI2 path, Radeon PCI 1002:791f,
  a managed system-scope app, GPU enabled, and a tested runtime commit.
  Install missing extension on demand from immutable SYSTEM. Do not
  overwrite an existing extension of a different commit, touch other
  runtimes, or introduce a repository. Fall back to the existing driver
  if any gate fails. Runtime updates need renewed validation.
- Pass only extension-relative sandbox GL variables; clean native Mesa
  library-path leakage at the existing Flatpak policy boundary. Retain
  the private Chrome/VacuumTube unit and original sandbox, audio and
  display recovery. Existing installed add-ons need no manual patch.
- No changes to the kernel configuration, CrystalHD, global GL drivers,
  user profiles, boot flags, other GPU policy or the 6.6 reference.

## Build and regression gates
Run `bash scripts/ion-r300-flatpak-system` after pulling the branch.
The wrapper reuses the U485 universal build (including NVIDIA 580 and
R300), with the known-good U484 SYSTEM as the reference. Require
no inventory removals/mode/owner/symlink changes, compare the two bundle
hashes and the three helper hashes inside SYSTEM, then copy only the
verified KERNEL and SYSTEM pair to a unique Downloads folder.

Local static syntax checks and five launcher unit tests passed.
Actual SYSTEM build and application playback on Gateway and regression
tests on other hardware remain pending. CrystalHD is not loaded by U503.
