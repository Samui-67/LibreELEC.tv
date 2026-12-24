# U467 — fresh-install automatic audio handoff

Date: 2026-12-22. Branch: ion-legacy-kernel7 only.

## Reproduced defect

U462 fresh USB installation (build c822b4b772b8d0d06519490c5c02bafe0b39ddc9), Ryzen 2400G / TCL
HDMI TV. U465 confirms all four applications, their Mesa GL extensions
and ExternalHelper revision 21 installed successfully. HDR/GBM and the
X11 handoff started. RetroArch and Firefox failed before application
launch when PulseAudio attempted to open bare `sysdefault`. U466
confirms the same ALSA initialization failure in the isolated Chrome
and VacuumTube PulseAudio services. Kodi's saved audio setting is
`Default`; the TV itself is detected correctly. U458 previously
worked with the explicit `hdmi:CARD=Generic,DEV=0` PCM.

U466: card Generic, three HDMI PCM names, one valid ELD monitor
(TCL SMART TV), and one analog card Generic_1. The live ALSA description
matches DEV=0 uniquely. No port order or GPU vendor assumption is needed.

- U465 log SHA256: 2bc51b91b50468faef067b8de435a2641fee327e7c8e2603a734debe7b04fedb
- U466 log SHA256: 5d12d9302e5113ad376a8d833597fe92e2010c6b9f1cb39d91f423f6fedb3520

## Minimal system-side correction

Only the ION external-session helper is changed. For the four managed
Flatpaks on non-340 paths, resolve bare default/sysdefault at session
start using the ALSA card names, live ELD validity and sink descriptions.
Preserve explicit PCM choices and the NVIDIA 340/ION policy unchanged.
Use a unique card-qualified analog default if no ELD monitor is present.
Do not guess between multiple active monitors, invalid ELD, or ambiguous
PCMs. In that case retain normal shared audio routing for Firefox and
RetroArch; private browsers can start without audio rather than trying
an invalid PCM. An explicit valid audio choice remains supported.

No kernel, GPU, Vulkan, HDR, Flatpak application, addon revision,
or private browser isolation changes. Existing installed add-ons can
use the correction immediately after updating SYSTEM.

## Tests

- `python3 tools/test-ion-fresh-install-audio.py`: all four apps;
  multi-connector HDMI, moved monitor, ambiguity, analog fallback,
  invalid ELD, explicit and NVIDIA 340 routes — PASS.
- Actual U466 log replay selected hdmi:CARD=Generic,DEV=0 — PASS.
- HDR handoff and fallback regression — PASS.

## U468 physical handoff

The tester reported successful application operation after U467 was
temporarily bind-mounted on the U462 image. The U468 journal independently
records RetroArch using Mesa, opening `hdmi:CARD=Generic,DEV=0` and exiting
with status 0; VacuumTube opens its isolated HDMI sink on the same PCM,
starts under X11 and loads the application. The log stops during
VacuumTube execution. It does not record a post-fix Chrome/Firefox
session or the explicit automatic-PCM selection message, so a saved
explicit HDMI choice cannot be excluded. These distinctions are
intentional: the synthetic U466 replay verifies the selection algorithm;
the U468 runtime confirms the working HDMI handoff, not a fully logged
clean-install acceptance on every application.

U469 confirms the bind-mounted helper SHA256 and the stored concrete
`ALSA:hdmi:CARD=Generic,DEV=0|HD-Audio Generic` selection. The tester
reports no manual audio change and that the fresh USB installation was
first started on the GTX 750 PC before being moved to the Ryzen. The
observed runtime successes used the concrete PCM; this does not alone
prove invocation of the new generic-default resolver. A direct live
resolver probe supplies that separate hardware check.

U468 log SHA256:
`cfd731e5f7b2621644ea6022c8c51e45a6ec649ff8697b9dcffee3f99fa7dc09`.

The default-setting runtime check, final image build and boot without the
temporary bind mount remain acceptance gates. No claim is made for all
possible multi-monitor or audio configurations.
