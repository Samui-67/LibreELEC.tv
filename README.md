# LibreELEC 13 – ION Legacy and Beyond

**Preserve. Repair. Improve. Reuse.**

![ION Legacy and Beyond](docs/ion-legacy/ION-Legacy.png)

An independent, unofficial development branch extending the useful life of
existing x86-64 hardware within the current LibreELEC build system.
Starting with NVIDIA ION, the experimental Linux 7.4 branch now extends
its scope to other Intel, AMD and NVIDIA platforms while preserving the
established Linux 6.6 ION reference.

## Current milestone — 18–19 December 2026

The [Hades-inspired graphics initialization](docs/ion-legacy/HADES-U157-U159.md)
has reached physical testing with U161. The pinned
[LibreELEC-Hades reference](https://github.com/hadesdevls/LibreELEC-Hades/tree/221ceeda886afcf69747b9f8226c9f792a3f68d2)
was adapted for the existing ION package structure, retaining X11,
the native NVIDIA and Mesa stacks, and LibreELEC's bootloader.

The private U161 image (source `5bb60c4970867298e90aaefbee5236f374e4443b`)
boots on the HP EliteDesk 705 G4 (Ryzen 5 2400G, Radeon Vega 11).
U163 verifies direct AMDGPU/Mesa rendering, network, D-Bus and
RetroArch installation; the physical early splash is reported visible.
On the ASRock ION 330, the U168 physical Kodi log confirms NVIDIA
340.108, OpenGL 3.3, actual H.264 VDPAU rendering at 1920×800/23.976
and 1280×720/50, HDMI 1920×1080 output, and playback from the
internal-volume path. The log also contains non-fatal output and
buffer warnings. See [U168 ION playback validation](docs/ion-legacy/U168-ION-PLAYBACK.md).
The maintainer reports that all four Flatpak applications now start
on ION after installation, but return immediately to Kodi on Ryzen
when booting the same USB. The actual Ryzen external-session error
has not yet been captured.
The Firebat is solely the compilation and remote management host,
not a hardware test target.

The NVMe automount and Flatpak graphics-runtime corrections have
passed isolated source regression tests; U169 additionally covers
native IDE/SATA controllers and controller-independent optical events.
See [U163–U166 validation](docs/ion-legacy/U163-U166-RUNTIME-VALIDATION.md)
and [U169 media coverage](docs/ion-legacy/U169-UNIVERSAL-MEDIA.md).
Physical Ryzen mounts, optical media, accelerated decoding on other
GPUs, and cross-device application regression tests remain open.
No public binary release is offered.

## Historical milestone — 15 December 2026

**The first universal x86-64 incremental image has been built and its
basic artifact checks have passed. Private hardware testing is next.**

- LibreELEC 13, Kodi 22 Piers, FFmpeg 9 and experimental Linux 7.4-rc6.
- Native X11/OpenGL with both GLX and EGL enabled; VDPAU and VAAPI retained.
- Separate NVIDIA 340.108 legacy and NVIDIA 580.196.11 open-kernel-module
  stacks, plus Mesa-based Intel, AMD and Nouveau graphics paths.
- Hardware-scoped GPU selection, independent audio/chipset inventory,
  selected firmware and modular platform support.
- Seven integrated external-application starter/helper packages and the
  official online add-on repository strategy retained.
- The U48b image retains the original early boot and Kodi splash artwork.
  The branch now also uses the new Magenta-Cyan ION Legacy and Beyond
  banner as its second (Kodi) splash for subsequent image builds.
  The early boot splash remains unchanged.

The image was built from source commit
[`bd1ea489f9294178c136bf727ebca15bf1c15985`](https://github.com/Samui-67/LibreELEC.tv/commit/bd1ea489f9294178c136bf727ebca15bf1c15985).
U48b completed the incremental image build; U49 verified the artifacts
and established that the final source-tree guard failure was attributable
to the README-only PNG change. U49 and the milestone README update were
documentation-only changes. The later Kodi splash replacement changes
the next image's artwork, not the existing verified U48b artifacts.

| Artifact | Size (bytes) |
| --- | ---: |
| Compressed disk image | 732,890,267 |
| SYSTEM | 703,344,640 |
| KERNEL | 29,881,856 |

SHA-256 manifests, gzip integrity, the SYSTEM Kodi binary and Kodi splash,
and both source boot artwork hashes were checked successfully.
The disk-image partition-content audit, fresh full-build reproducibility
and physical hardware validation remain open. No public binary release
is being offered. See [the implementation log](docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md)
for exact provenance, hashes, fixes and limitations.

## Project goals

- LibreELEC 13 with Kodi 22 Piers
- Native NVIDIA 340.108 graphics support
- Hardware-accelerated VDPAU video decoding
- Native X11 and OpenGL rendering
- Intel Atom Bonnell CPU compatibility, including Atom 330
- NVIDIA MCP79 first-generation ION graphics
- Full HD (1080p) hardware-accelerated video playback
- Side-by-side 3D playback and compatible TV detection
  as part of hardware validation
- HDMI audio and Blu-ray playback support
- Flatpak applications and RetroArch
- Access to the original Kodi and LibreELEC add-on repositories

## Beyond ION: universal x86-64 hardware development

The goal is a single portable x86-64 USB installation with hardware-specific
boot, graphics, audio and application profiles rather than separate builds
for every PC. This is a development goal, not a universal compatibility guarantee.

| Graphics path | Intended coverage | Universal candidate status |
| --- | --- | --- |
| NVIDIA 340.108 / GLX / VDPAU | Original ION and eligible legacy NVIDIA | Built; original ION regression test pending |
| NVIDIA 580.196.11 / open kernel modules | Eligible newer NVIDIA GPUs | Integrated; target hardware test pending |
| Mesa / Intel i915 and Xe | Supported Intel graphics | Integrated; target hardware test pending |
| Mesa / AMDGPU and Radeon | Supported AMD graphics | Integrated; target hardware test pending |
| Mesa / Nouveau and virtual graphics | Supported alternative and virtual GPU paths | Integrated; target hardware test pending |

The boot policy isolates NVIDIA driver families and blocks ambiguous or
unsupported NVIDIA configurations rather than mixing incompatible stacks.
The 340 automatic path is currently restricted to the protected ION PCI IDs;
broader legacy NVIDIA eligibility is not yet a runtime support claim.
Kodi uses a forced GLX context only for the NVIDIA 340 profile; other
profiles retain EGL/GLX selection. GPU, audio and chipset detection are
independent. Actual rendering, decoding, firmware, display selection and
session recovery require verification on each hardware class.

### Preserving legacy NVIDIA hardware

ION is the starting point, not necessarily the limit of this project.
The NVIDIA 340.108 driver supports a much wider range of GPUs,
including first- and second-generation ION, selected GeForce
desktop and mobile GPUs, and selected Quadro models.

See NVIDIA's [original supported GPU list](https://download.nvidia.com/XFree86/Linux-x86_64/340.108/README/supportedchips.html)
for exact GPU and PCI device IDs.

The x86-64 build is not inherently restricted to Intel Atom processors.
Owners of other Intel or AMD x86-64 systems, including systems with
integrated graphics or supported discrete GPUs, are welcome to build and
privately test ION Legacy and Beyond and report their results. Please include the CPU, GPU model and PCI device ID, tested
branch and source commit, and any relevant boot, display, video or audio
observations. The supported GPU list is a starting point for testing,
not a guarantee that every listed system will work.

With upstream LibreELEC planning to retire X11 for LE14, retaining
a working X11, GLX/OpenGL and VDPAU stack independently is an
important long-term goal for this fork.

The ASRock ION 330 remains the current hardware reference.
Other systems, GPU models and hardware-decoding capabilities require
individual validation; inclusion in NVIDIA's driver list does not
establish compatibility with this project.

The wider aim is to extend the useful life of existing hardware
through continued software development and reduce unnecessary
electronic waste, wherever technically feasible.

## Extended functionality through Flatpak

ION Legacy extends the traditional LibreELEC media centre
experience with optional external applications, while retaining
Kodi as the primary user interface.

- Google Chrome and Mozilla Firefox
- VacuumTube for a dedicated YouTube experience
- RetroArch integration for retro gaming
- Dedicated application launchers accessible from Kodi
- Managed X11 application sessions
- Hardware-accelerated rendering and video decoding where supported
- Automatic audio handover between Kodi and external applications
- Automatic return to Kodi when an external application is closed

### Installation and first launch

**Please be patient during the initial installation and first
launch of Flatpak applications.**

Due to the limited processing power of first-generation Intel
Atom processors, initial Flatpak installation and runtime
integration can take a considerable amount of time.

After installation, the first application launches may take
up to one minute while application resources, caches and
configuration files are being initialized.

This is expected behaviour and does not necessarily indicate
a malfunction. Subsequent launches are generally faster.

External applications remain optional and can be installed
when required, keeping the base operating system lightweight.

RetroArch integration is not limited to Flatpak.

## SSH access

SSH password authentication is disabled by default for security.
SSH public-key authentication remains available when SSH is enabled
and an authorized key has been configured.

To use password-based SSH access:

1. Open **Settings > LibreELEC > Services** in Kodi.
2. Enable SSH if it is not already enabled.
3. Turn off **Disable SSH Password**.
4. Set a new SSH password when prompted.
5. Connect as `root` using the device's IP address and the new password.

After a fresh installation, verify the new SSH host key before
accepting it in your SSH client.

## ZRAM

ZRAM with LZ4 compression is enabled by default on ION Legacy.

## Development status

**Work in progress – not yet a production release.**

Initial hardware testing of the Linux 6.6 reference on the ASRock ION 330
has been successful, including application launchers, Flatpak applications
and RetroArch. The Linux 7.4 candidate has passed its first private image
build and initial hardware checks. All four Flatpak applications have
been installed and reported working; detailed regression tests remain open.

The earlier ION-only Linux 7.4 results do not establish the operation of
the new universal image. U161 has booted on the Ryzen test system; storage
and external application issues remain under investigation. The HP EliteDesk
705 G4 and ASRock ION 330 are the two physical test devices. Additional
Intel, AMD and NVIDIA systems require individual validation.

The current focus is disk-image inspection, GPU and audio regression testing,
add-on compatibility, clean-build reproducibility and redistribution compliance.

Compatible upstream packages are preferred. Custom packages
are introduced only where technically necessary.

## Add-on repository strategy

ION Legacy uses the original Kodi and LibreELEC Generic online add-on
repositories. Regular add-ons are installed and updated on demand through
Kodi; there is no separate ION Legacy add-on repository.

For external application integration, the image includes only the seven
required starter and helper packages:
GnuPG, Externalhelper, Flatpak and the Chrome, Firefox, VacuumTube and
RetroArch launchers. These provide the integration needed to start
external applications from Kodi, including managed X11 sessions and
audio handover.

The actual Flatpak applications and their runtimes are not bundled in
the image. They are downloaded from Flathub when needed and receive
their application updates through Flatpak.

- No full offline add-on catalogue bundled inside SYSTEM.
- No independently hosted add-on repository or custom online catalogue.
- Standard Kodi and LibreELEC add-ons are obtained from their official
  online repositories.
- Locally built add-on packages are retained for development and
  compatibility testing.

The maintainer reports that the official repositories are accessible
and add-ons are available for installation on the tested ION system.
Individual binary add-on compatibility remains subject to hardware
and ABI validation. Updates to the bundled integration helpers are
maintained separately from Flatpak application updates.

## Development approach

Based directly on the upstream LibreELEC source tree,
with individual, traceable commits and device-specific
changes wherever possible.

## Building ION Legacy and Beyond

ION Legacy is integrated into the standard LibreELEC build
system as a dedicated Generic device.

After installing the standard LibreELEC build dependencies:

### Linux 6.6.71 — established reference

```bash
git clone -b ion-legacy https://github.com/Samui-67/LibreELEC.tv.git
cd LibreELEC.tv
PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64 make image
```

### Linux 7.4-rc6 — experimental universal build

```bash
git clone -b ion-legacy-kernel7 https://github.com/Samui-67/LibreELEC.tv.git
cd LibreELEC.tv
ION_K7_EXPERIMENTAL_OBJTOOL=1 PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64 make image
```

Use a separate clean checkout for each branch. The explicit
`ION_K7_EXPERIMENTAL_OBJTOOL=1` opt-in is currently required for the
experimental NVIDIA 340.108 build. It excludes only the linked NVIDIA
object from objtool validation; the strict default remains unchanged.
This is for private experimental testing, not a production-ready build.
The universal image was successfully produced by an incremental continuation
of a fresh-checkout build after the documented Intel and Kodi corrections.
Independent full clean-checkout reproduction of the final source commit
remains pending.

The goal is to build from the published source tree without
private build environments or privately prepared binary
components from this project.

Independent clean-build reproducibility and source availability
remain part of the final validation process.

Standard build documentation:
https://wiki.libreelec.tv/development/build-basics

## Linux kernel strategy

ION Legacy and Beyond maintains separate kernel and graphics development branches:

| Branch | Kernel | Status |
| --- | --- | --- |
| [ion-legacy](https://github.com/Samui-67/LibreELEC.tv/tree/ion-legacy) | Linux 6.6.71 | Established hardware reference |
| [ion-legacy-kernel7](https://github.com/Samui-67/LibreELEC.tv/tree/ion-legacy-kernel7) | Linux 7.4-rc6 | Experimental universal image boots on Ryzen; storage and external app regression tests remain open |
| [ion-legacy-nouveau](https://github.com/Samui-67/LibreELEC.tv/tree/ion-legacy-nouveau) | Linux 6.6 series | Separate Nouveau development branch |
| [ion-legacy-kernel7-nouveau](https://github.com/Samui-67/LibreELEC.tv/tree/ion-legacy-kernel7-nouveau) | Linux 7.4 series | Separate experimental Nouveau development branch |

### Historical ION-only Linux 7.4 build — 13 December 2026

The experimental branch integrates NVIDIA 340.108 with Linux 7.4-rc6,
LibreELEC 13 and Kodi 22 using the existing LibreELEC build system.
A complete private image was built from source commit
`751718b7d80fb9beb6bb698f608af5f0c1cf6f29` and its checksums verified.
Initial tests on the ASRock ION 330 report working boot, VDR, SSH
and hardware acceleration. ZRAM with LZ4 is active. Chrome, Firefox,
VacuumTube and RetroArch have been installed and reported working.
Audio handover and return to Kodi are also reported working across the
tested external applications.
Initial browser video streaming on the Linux 7.4 candidate:

- Google Chrome: acceptable playback with occasional slight stuttering.
- Mozilla Firefox: smoother playback than Chrome, as reported by the maintainer.

These are qualitative observations, not controlled performance benchmarks.
Hardware video decoding in the Flatpak applications remains to be verified.

The Linux 6.6 configuration remains the reference. The experimental
branch is available as source code, not as a public binary release.

The NVIDIA 340.108 path still uses an explicitly enabled, module-specific
experimental exception: the linked NVIDIA object has not passed objtool
validation. This exception is not applied to the NVIDIA 580 open modules. Successful compilation and initial hardware operation do not
establish full driver correctness or production readiness.

### Build and validation status

Use the experimental Linux 7.4-rc6 build command in the Building ION
Legacy and Beyond section above. Selecting the branch alone is not sufficient:
the explicit objtool opt-in is still required. The standard LibreELEC
build command without the additional option remains the target and
is **not yet validated for Linux 7.4**. See the technical documentation
for the current build checkpoint and limitations. No private scripts
or prebuilt project binaries are intended to be required in the final
experimental build procedure.

Further validation includes Kodi VDPAU 1080p and 1080i50 deinterlacing,
X11/OpenGL, Flatpak application acceleration, sustained RetroArch tests,
repeated audio handover cycles, ACPI/power management, ZRAM under load,
SATA/USB, add-on availability and performance against the Linux 6.6 reference.
Independent standard-build reproducibility is a mandatory acceptance
criterion. Other GPU models remain untested on the universal candidate.
Also verify actual GPU binding and GL renderer, VAAPI on supported Intel/AMD
hardware, correct NVIDIA module-family selection, firmware availability,
HDMI/DP/analog/USB audio independently of GPU selection, storage and network,
all seven starter packages, official add-on access, and portability of the
same USB installation between machines.

- [Universal hardware requirements](docs/ion-legacy/UNIVERSAL-HARDWARE-REQUIREMENTS.md)
- [Universal hardware checkpoint](docs/ion-legacy/UNIVERSAL-HARDWARE-CHECKPOINT.md)
- [Universal implementation, incident fixes and image verification](docs/ion-legacy/UNIVERSAL-HARDWARE-IMPLEMENTATION.md)

- [Kernel 7 porting notes](docs/ion-legacy/KERNEL7-PORTING.md)
- [Kernel 7 build and incident log](docs/ion-legacy/KERNEL7-BUILD-LOG.md)
- [Experimental development commits](https://github.com/Samui-67/LibreELEC.tv/commits/ion-legacy-kernel7/)
- [Changes relative to Linux 6.6](https://github.com/Samui-67/LibreELEC.tv/compare/ion-legacy...ion-legacy-kernel7)

## Licensing and redistribution

Public binary releases are conditional on compliance with
all applicable software licenses, including the NVIDIA
340.108 proprietary driver license.

Modified proprietary NVIDIA binaries must not be redistributed
where prohibited by their license.

Source code availability does not automatically establish
permission to redistribute proprietary binary components.

## ION-specific support

Questions and issues specific to ION Legacy should be directed
to the maintainer of this development fork:

https://github.com/Samui-67/LibreELEC.tv

ION Legacy is an independent development effort and should
not be treated as an officially supported LibreELEC release.

## Acknowledgements

Thanks to the LibreELEC and Kodi developers and contributors
who make this project possible.

## Source and development history

- [Kernel 7 universal development commits](https://github.com/Samui-67/LibreELEC.tv/commits/ion-legacy-kernel7/)
- [Kernel 6.6 reference commits](https://github.com/Samui-67/LibreELEC.tv/commits/ion-legacy/)
- [Kernel 7 changes against the fork baseline](https://github.com/Samui-67/LibreELEC.tv/compare/e5bcf0982d66f82e8ce08b1626993810268c8a57...ion-legacy-kernel7)

This is an unofficial development project and is not
an official LibreELEC release.

---

# LibreELEC

LibreELEC is a 'Just enough OS' Linux distribution for the award-winning [Kodi](https://kodi.tv) software on popular mediacentre hardware. Further information on the project can be found on the [LibreELEC website](https://libreelec.tv).

**Documentation**

- [CONTRIBUTING.md](CONTRIBUTING.md) — how to report issues and submit pull requests
- [STANDARDS.md](STANDARDS.md) — coding standards for build scripts and package files
- [packages/README.md](packages/README.md) — detailed guide to `package.mk` structure and variables

**Issues & Support**

Please ask questions in the [LibreELEC forum: Help & Support](https://forum.libreelec.tv/forum-3.html) or ask a member of project staff in the #libreelec IRC channel on Libera.Chat. Please report bugs via [GitHub Issues](https://github.com/LibreELEC/LibreELEC.tv/issues).

**Donations**

Contributions towards current project funding goals can be made via [OpenCollective](https://opencollective.com/libreelec/donate).

**License**

LibreELEC original code is released under [GPLv2](https://www.gnu.org/licenses/gpl-2.0.html).

**Copyright**

As LibreELEC includes code from many upstream projects it has many copyright owners; notably [OpenELEC](https://openelec.tv) which we forked from after disagreeing with project direction and management, and [OpenBricks/GeeXboX](https://github.com/OpenBricks/openbricks/blob/master/AUTHORS) the uncredited source of the original 2009 build system. LibreELEC makes no claim of copyright on any upstream code. However all original LibreELEC authored code is copyright LibreELEC.tv. Patches to upstream code have the same license as the upstream project unless specified otherwise. For a complete copyright list please checkout the source code to examine license headers. Unless expressly stated otherwise all code submitted to the LibreELEC project (in any form) is licensed under [GPLv2](https://www.gnu.org/licenses/gpl-2.0.html) and copyright is donated to the project. This approach gives the project freedom to maintain the code without the overhead of preserving contact with every submitter, e.g. GPLv3. You are free to retain copyright by adding your copyright header to each submitted code page. If you submit code that is not your own work it is your responsibility to place a header stating the copyright.
