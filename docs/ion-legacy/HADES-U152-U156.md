# Hades startup work: U152–U156 (2026-12-18)
 
Scope: `ion-legacy-kernel7` only. Baseline `0ca1f596a6635b42670eec2d8b814fcdb5370d38`. Hades source reference: [pinned 221ceeda](https://github.com/hadesdevls/LibreELEC-Hades/tree/221ceeda886afcf69747b9f8226c9f792a3f68d2). The build machine and its actual SYSTEM are not mounted in the test environment. All results below are source/fixture tests, not hardware results.
 
| Step | Symptom / observed evidence | Change | Commit | Result |
| --- | --- | --- | --- | --- |
| U152 | Failed child skipped status write (set -e), leaving empty status; tee failure needed explicit status | test-hades-startup-regressions.sh: unique log, preserve child and logger statuses | c58672e09c76e7414c073315654b7ed7f3e8912c | Success 0, injected child 23, actual tee /dev/full failure 1 |
| U153 | Fixed suffix .nvidia-family.$: isolated stale symlink overwritten sentinel and published symlink | kernel-overlays-setup: mktemp, chmod, atomic move | 3b30c772f37be010f1f2df805e48ba2a53503da8 | Sentinel intact, regular 340 marker |
| U154 | Already-bound non-ION Nouveau blocked without optional 580 package | nvidia-boot-family: accept only all valid non-ION NVIDIA displays bound to Nouveau, with no competing NVIDIA modules; extend test-nvidia-boot-family-no-nvidia.sh | b88079b4e057fc0b5e9ebc1a25ebb2bf5ca4d5f3 | Mesa/off allowed for bound device; protected ION, malformed ID, competing module, unbound second GPU rejected |
| U155 | Invalid GL link left Xorg marker and args; next attempt rejected | xorg-select: lock and clear owned uncommitted state, atomic state publication; test-xorg-select-restart.py integrated | 51019a4021080bf200eae1f5e5827df5d45d099b | Failed attempt cleared marks, retry and restart succeeded, competing concurrent invocation rejected. Paths relocated, Xorg and hardware calls stubbed. |
| U156 | Hades early overlay and matching vendor-file link concept not yet implemented as a coherent tree for ION package paths | hades-stack-prepare: stage all selected module and core X11/GLX/VDPAU vendor links as one validated tree; test-hades-stack-prepare.sh | f9ed550b0cb155735c5622166dafacd0652bc415 | Synthetic 340, 580, Mesa, Nouveau trees pass; missing GL, invalid module hash, path escape, ambiguous family and existing tree rejected |
 
U156 final verification: 34 local source blobs exactly match remote Git tree at f9ed550b; cumulative test suite, test exit 0 and tee exit 0. No other branch was written. Reference image on ION: `660578ce21a666fce349edac1fe35318a3ff45d6`.
 
## Logs (private Downloads, not published raw)
- U152-PinnedSource-FKZdPNZI.log
- U152-WrapperFaults-s7tE9rzR.log
- U152-WrapperRegression-dYjEpMSd.log
- U153-AtomicFamily-UHt8R0V2.log
- U154-NouveauMissing580-OdaRJi4h.log
- U154-NouveauRegression-K8TnJZrW.log
- U155-XorgFailure-4CYAaXAv.log
- U155-XorgRetryRegression-f13eApAd.log
- U155-XorgConcurrency-Ot2nRNCe.log
- U156-HadesStackPrepare-7CnQTeOy.log
- U156-GitHubVerification-BnXbEGm6.log
 
## Next gate
Hades performs PCI selection, overlay application and vendor links before systemd; the ION prepare helper is **not wired into activation** yet. Audit the actual SYSTEM file against the prepared links first; check the 340 base/private module copy, 580 manifest and actual Mesa dispatch links. Then integrate one early overlay+links owner, point public links at it, and remove redundant late family switching while retaining safe display selection and framebuffer handoff. No new SYSTEM, KERNEL, image or device test is claimed.
 
The legacy package currently installs NVIDIA 340 GLES public names regardless of hardware; actual image presence and dependency resolution must be checked before changing them. The 580 userspace source manifest includes a GBM external-platform library and JSON; this is a source finding, not proof of an active GBM display path or the exact final image inventory. Audit separately. The Flatpak 340.108 extension is listed in Flathub's driver build source, but this is not a verified current installable ref. Check the trusted configured remote and actual sandbox renderer/audio on real ION.
 
Protect the 6.6 reference. No new image or release until source integration, actual SYSTEM verification and the hardware tests on ION and Ryzen.
