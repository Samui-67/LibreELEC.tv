# ION Legacy and Beyond – Development Audit

Audit date (UTC): 2026-12-19

## Repository

- Repository: https://github.com/Samui-67/LibreELEC.tv
- Development branch: `ion-legacy-kernel7`
- Audited HEAD: `6d3631bf23f35deb1fb9b5a546a68d781b999395`
- Reference branch `ion-legacy`: no changes requested.

## Development principles

- Preserve the single universal x86-64 image.
- Prefer LibreELEC, Kodi, Hades, CB1 and kernel upstream solutions.
- Keep commits small, focused and reviewable.
- Avoid unnecessary upstream divergence.
- Keep source provenance and applicable licenses.
- Use online add-on repositories.
- Record build and hardware test evidence separately.

## Source provenance

- Hades: https://github.com/hadesdevls/LibreELEC-Hades
  - Local source revision: `221ceeda886afcf69747b9f8226c9f792a3f68d2`
- CB1: https://github.com/CroqueMr/libreelec-CB1
  - Local source revision: `41cccaef4df850e7f2c61a0c3597da3b2103ad87`

These are the inspected source snapshots, not a complete
file-by-file attribution or license audit.

## MVC integration

Kodi MVC patch series: `0083` through `0089`.

The X11 MVC fallback currently does not establish automatic
stereoscopic display detection.

## Outstanding verification

- Full Kodi and image build evidence must be retained.
- MVC disc playback and stereoscopic output on real hardware.
- 4K HDR output on a capable GPU and display.
- Mesa/GBM and X11/GLX runtime behavior.
- Flatpak and RetroArch launch on ION and Ryzen.
- Ryzen storage detection.
- Add-on installation and audio switching.
- Effective libbluray version (1.5.0 vs CB1 1.5.2).
- Complete patch-by-patch license and upstream divergence audit.

These items are NOT marked as passed by this audit.

## Recent commits

- `6d3631bf23` docs: credit Hades and CB1 with verified source revisions
- `affa24b125` docs: document universal graphics MVC HDR and upstream credits
- `f273e223c8` ion-legacy: restore Hades MVC policy with safe X11 fallback
- `61148ca996` ion-legacy: integrate Hades MVC disc API into Kodi build
- `328cedaedb` ion-legacy: restore Hades MVC disc selection API
- `7ea5666cb2` ion-legacy: align Kodi BDJ check with CB1 libbluray 1.5.2
- `24a77af386` ion-legacy: reconcile Hades MVC with Blu-ray patches
- `1c51362e13` ion-legacy: align Blu-ray overlay header patch with MVC includes
- `44ae3fcbd6` ion-legacy: reconcile Blu-ray overlay includes with MVC
- `a77365fcf6` ion-legacy: fix MVC demux patch context for Kodi unpack
- `5df010b4dd` ion-legacy: prepare retained Blu-ray menu palettes
- `d6d78ca27b` ion-legacy: update CB1 libbluray source to 1.5.2
- `e5406bf35c` ion-legacy: integrate Hades MVC stream selection and Kodi settings
- `56bbe643db` ion-legacy: add Hades MVC Blu-ray playlist metadata parsing
- `9765645e5e` ion-legacy: add Hades Blu-ray MVC demux and input stream support
- `2818870c1b` ion-legacy: integrate Hades MVC decoder into Kodi VideoPlayer
- `6be286e0d2` ion-legacy: stage Hades MVC foundation for Kodi
- `f42a488ce7` ion-legacy: regression coverage for unique and ambiguous HDMI PCM selection
- `bc202a13d3` ion-legacy: regression test isolated browsers cannot keep Kodi active
- `1f206987e7` ion-legacy: never keep Kodi active for isolated Chrome or VacuumTube sessions

## Follow-up patch metadata audit (2026-12-20)

The review of the two GitHub comments from 13 December confirmed the
complete local X11 device defaults and the four originally reviewed Kodi
patch headers in both branches. The following nine later patches in the
kernel7 branch needed metadata normalization:

| Scope | Files | Correction commit |
| --- | ---: | --- |
| CB1 FFmpeg MVC import | 1 | `8a630ce8f3367178db85d127cf6e2f5fa689cb9a` |
| Kodi MVC series 0083–0089 | 7 | `e9c28a398206137e123d149b7cecf6279be2c15b` |
| ION Blu-ray retained palette foundation 0086 | 1 | `54e70392b7cb094ccc4c8e4ea52e776747afe66b` |

Each now has a subject, rationale, source attribution and original ION
integration commit, plus Git-style diff section headers. The CB1 FFmpeg
source at the pinned revision was verified to have the identical Git blob
before normalization. That source checksum remains a provenance claim for
the original import, not a checksum of the metadata-normalized patch.
The Hades source series and its existing notices were inspected; Dom Cobley
(popcornmix) is credited where the Hades upstream patches identify him.

Verification: all nine original diff bodies were reconstructed exactly by
removing only the inserted diff metadata; all nine before/after
`git apply --numstat` outputs matched. GitHub read-back at the correction
commits matched the prepared patch contents byte for byte. The comparison
against the preceding HEAD `9b539b641e6a48571328401493fcd29ce8f04dd0`
contained only the nine expected patch files, before this audit update.
No code hunks, build configuration or images changed. Kernel 6.6 remains
unchanged. This is a scoped formatting and provenance check, not a rebuild,
runtime test, complete license audit or review of every historical commit.
