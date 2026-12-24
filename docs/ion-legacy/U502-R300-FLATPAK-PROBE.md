# U502 – isolated RS690M Flatpak validation

U501 host build passed for both Freedesktop SDK branches, with the
following independently exported commits (local bundles not deployed):

| GL branch | OSTree commit |
| --- | --- |
| 26.08 | `0f8b6367fc430d2022615f643fef3368b939d52238034b0b638f21e69140b167` |
| 25.08 | `5d6220549804eac5a7f830f042b17c401c2d9c5eb806dbfbfdcb9ce5d87338e5` |

U502 is a developer-side probe, not an image modification. It checks U501
bundle SHA256, exact installed runtime commits, RS690M PCI identity and
radeon driver, with Kodi running and external apps closed. Temporarily installs
only two independent extensions, then launches a GLX test in the three
installed runtime sandboxes (Freedesktop 26.08, 25.08 and KDE 6.11).
The test requires direct rendering on R300/RS690, Mesa 25.1.9, DRI2 and
successful glClear/glFinish. No app is launched, no profile/override changed,
no system runtime updated; only test-added refs are uninstalled on exit and
the before/after ref lists compared. The local bundle installation may create
Flatpak administrative metadata; it is not a byte-for-byte storage rollback.
The test does not alter KERNEL, SYSTEM or the working NVIDIA/Intel/modern
AMD selection. It does not enable video decoding, change browser sandbox
flags, load CrystalHD or change system configuration.

Run from the Kernel 7 checkout after returning to Kodi:

    bash scripts/ion-r300-flatpak-test <IP address of the test PC>

The full result is saved to Downloads. Runtime validation is pending.
Only after PASS: validate actual application rendering in the private
application sessions, then design hardware-gated image integration.
