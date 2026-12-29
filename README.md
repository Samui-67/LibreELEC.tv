# LibreELEC 13 – ION Legacy

> **Nouveau-Legacy experiment (7.4-rc6):** This branch contains a separate
> source-level candidate device based on the Nouveau work linked in the
> [integration notes](docs/ion-legacy/nouveau-reference/README.md).
> No Nouveau image has been built or hardware-tested yet. The existing
> ION-legacy device continues to use NVIDIA 340.108. See the integration
> notes for the distinct experimental device and its limitations.

**Preserve. Repair. Improve. Reuse.**

![ION Legacy](docs/ion-legacy/ION-Legacy.png)

An independent development branch restoring support for legacy
NVIDIA ION hardware within the current LibreELEC build system.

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

## Beyond ION: preserving legacy NVIDIA hardware

ION is the starting point, not necessarily the limit of this project.
The NVIDIA 340.108 driver supports a much wider range of GPUs,
including first- and second-generation ION, selected GeForce
desktop and mobile GPUs, and selected Quadro models.

See NVIDIA's [original supported GPU list](https://download.nvidia.com/XFree86/Linux-x86_64/340.108/README/supportedchips.html)
for exact GPU and PCI device IDs.

The x86-64 build is not inherently restricted to Intel Atom processors.
Owners of other Intel or AMD x86-64 systems with GPUs supported by
NVIDIA 340.108 are welcome to build and test ION Legacy and report their
results. Please include the CPU, GPU model and PCI device ID, tested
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

The current focus is complete add-on compatibility,
repository integration, regression testing and
redistribution compliance.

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

## Building ION Legacy

ION Legacy is integrated into the standard LibreELEC build
system as a dedicated Generic device.

After installing the standard LibreELEC build dependencies:

```bash
git clone -b ion-legacy https://github.com/Samui-67/LibreELEC.tv.git
cd LibreELEC.tv
PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64 make image
```

The goal is to build from the published source tree without
private build environments or privately prepared binary
components from this project.

Independent clean-build reproducibility and source availability
remain part of the final validation process.

Standard build documentation:
https://wiki.libreelec.tv/development/build-basics

## Linux kernel strategy

ION Legacy maintains two independent development branches:

| Branch | Kernel | Status |
| --- | --- | --- |
| [ion-legacy](https://github.com/Samui-67/LibreELEC.tv/tree/ion-legacy) | Linux 6.6.71 | Established hardware reference |
| [ion-legacy-kernel7](https://github.com/Samui-67/LibreELEC.tv/tree/ion-legacy-kernel7) | Linux 7.4-rc6 | Experimental; first private image and initial hardware tests successful |

### Experimental Linux 7.4 build — 13 December 2026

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

The current candidate uses an explicitly enabled, module-specific
experimental exception: the linked NVIDIA object has not passed objtool
validation. Successful compilation and initial hardware operation do not
establish full driver correctness or production readiness.

### Build and validation status

For this experimental branch, select `ion-legacy-kernel7` instead of
`ion-legacy` in the clone command above. The standard LibreELEC build
procedure remains the target.
The current experimental package still requires an explicit opt-in;
the unmodified standard command on a fresh checkout is **not yet
validated for Linux 7.4**. See the technical documentation for the
current build checkpoint and limitations. No private scripts or
prebuilt project binaries are intended to be required in the final
experimental build procedure.

Further validation includes Kodi VDPAU 1080p and 1080i50 deinterlacing,
X11/OpenGL, Flatpak application acceleration, sustained RetroArch tests,
repeated audio handover cycles, ACPI/power management, ZRAM under load,
SATA/USB, add-on availability and performance against the Linux 6.6 reference.
Independent standard-build reproducibility is a mandatory acceptance
criterion. Other GPU models remain untested.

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

The code of these people and projects is part of this branch:

- Blu-ray menus and subtitles: [CB1](https://github.com/CroqueMr/libreelec-CB1) (CroqueMr), [LibreELEC-Hades](https://github.com/hadesdevls/LibreELEC-Hades), SamuriHL, avdvplus, matthane, 78andyp
- NVIDIA: NVIDIA (drivers), [elFarto](https://github.com/elFarto/nvidia-vaapi-driver), graysky, [warpme](https://github.com/warpme/minimyth2), kelebek333, Joan Bruguera Micó, Andreas Beckmann (Debian)
- Controllers and remotes: OUYA, Gregorios Leach, Lukas Rusak, Stefan Saraev, David Dillow

The [full list of credits](https://github.com/Samui-67/LibreELEC.tv/blob/ion-legacy-kernel7/README.md#credits-and-licence) is in the README of the main branch. The links name sources and do not imply endorsement.

## Source and development history

- [Development commits](https://github.com/Samui-67/LibreELEC.tv/commits/ion-legacy/)
- [Changes against upstream baseline](https://github.com/Samui-67/LibreELEC.tv/compare/e5bcf0982d66f82e8ce08b1626993810268c8a57...ion-legacy)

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
