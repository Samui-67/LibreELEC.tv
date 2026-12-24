# U498/U499 confirmation; U500 private Flatpak R300 extension candidate

2026-12-23. U484 working universal image remains unchanged.

## U498 findings

Gateway PCI 1002:791f Radeon RS690M / R300. Native Xorg reports EXA,
DRI2, hardware render acceleration, AIGLX r300; DRI3 explicitly disabled
after U479 native DRI3/pixmap failure. Both default Flatpak GL extensions
already contain r300_dri.so but use Mesa 26.2.8. Chrome and VacuumTube
use Freedesktop 26.08, Firefox uses 25.08, RetroArch KDE 6.11 declares
the Freedesktop GL extension versions 25.08, 25.08-extra and 1.4.
VacuumTube loads the 26.2.8 GLX/Gallium objects; VA-API fails and WebGL1
is blocklisted. Actual renderer still requires a context test.

Root cause for the direct X11 path: Mesa removed DRI2 starting in 25.2.
Mesa project's announcement:
https://marc.info/?l=mesa3d-announce&m=175450038101000&w=2
The installed R300 DRI driver cannot by itself restore that loader.
Do not globally downgrade or replace current Mesa/default GL extensions;
native DRI3 is not qualified for this chipset. A custom R300-only GL
extension built against each application's SDK is a targeted alternative.
Flatpak extension reference: https://docs.flatpak.org/en/latest/extension.html
The upstream Flatpak active-driver code in common/flatpak-utils.c uses
FLATPAK_GL_DRIVERS as a replacement list when set. Exact per-session
selection is planned, not enabled by this commit.

## U499 result

U499 CrystalHD compile-only PASS at 807dc49362e44739cb8f9a5ed1d0c21ecf410b26.
The produced module matches 14e4:1615, vermagic 7.4.0-rc6.
SHA256 3c52a74b36db2db6aeade2c7916b5ec978be085dd877a17d9b65d194413f2ead.
No load, bind or decoding acceptance yet. Lifecycle and DMA shutdown
review remain mandatory.

## U500 build-only candidate

From Ninyu, with sufficient disk space for the two SDKs:

    bash scripts/ion-r300-flatpak-build --install-sdk

Optional branch arguments allow a single build, e.g. 26.08 first.
The opt-in --install-sdk installs missing SDK/Platform refs in the build
host user installation from Flathub. No changes to the Gateway or
existing host applications/graphics extensions. The script reuses the
pinned Mesa 25.1.9 source (native source checksum) and the existing
upstream C23 compatibility patch. It builds each extension with its
matching SDK and preserves the R300/softpipe DRI2 loader along with GLX,
EGL and GLES2. No Vulkan, VA-API or VDPAU in this extension. The old
Mesa source is an experimental compatibility candidate; it is not a
maintained current browser graphics stack.

Outputs: independent org.freedesktop.Platform.GL.ion-r300-dri2 runtime
refs (25.08 and 26.08), checked local .flatpak bundles and logs in Downloads.
The helper GLX probe reports renderer, API, direct rendering and DRI
extensions using a real context. Build scripts are versioned, but the
actual SDK build and runtime use remain untested. Do not select or ship
the extension automatically before that verification. Keep normal
Flatpak security policies and Chromium blocklists intact. Do not expose
host-native LibreELEC libraries to sandboxes.

Next gate: confirm actual renderer in each runtime, then selective
activation only on the existing R300 DRI2 session; use the existing
image/inventory regression gate. No CrystalHD browser decoding is
provided by R300 graphics acceleration.
