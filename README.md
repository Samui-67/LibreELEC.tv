# LibreELEC 13 – ION Legacy

**Preserve. Repair. Improve. Reuse.**

![ION Legacy](docs/ion-legacy/ION-Legacy.png)

An independent, unofficial LibreELEC development branch restoring support for aging NVIDIA ION hardware and reducing electronic waste.

**Linux 6.6.71 · Kodi 22 Piers · x86-64**

## Hardware and features

- ASRock ION 330 / Intel Atom Bonnell / NVIDIA MCP79 as the established hardware reference.
- NVIDIA 340.108, native X11/OpenGL/GLX and VDPAU for hardware-accelerated HD playback.
- HDMI audio, ZRAM with LZ4, and optional external applications.
- Blu-ray and side-by-side 3D are development/validation targets; not all media modes are verified.

**Tested on ASRock ION 330:** Kodi playback with VDPAU, VDR, Flatpak application launchers, RetroArch and audio handover (maintainer-reported hardware tests).

Other legacy GPUs and x86-64 systems are not yet validated. NVIDIA's [supported GPU list](https://download.nvidia.com/XFree86/Linux-x86_64/340.108/README/supportedchips.html) is a starting point for testing, not a compatibility guarantee.

## Applications and add-ons

- Optional Chrome, Firefox, VacuumTube and RetroArch launchers in Kodi, with managed X11 sessions, audio handover and return to Kodi.
- GnuPG, Externalhelper, Flatpak and the four launchers provide integration; applications and runtimes are downloaded from Flathub on demand.
- Official Kodi and LibreELEC Generic online add-on repositories; no bundled offline catalogue or separate repository. Binary add-on compatibility still requires testing.
- Initial installation and first launches may take longer on Atom systems (up to a minute for initial launches). RetroArch integration is not limited to Flatpak.

## SSH access

Password authentication is disabled by default. Enable SSH in **Settings > LibreELEC > Services** and use an authorized key. For password access, disable **Disable SSH Password**, set a new password and connect as `root`. Verify the host key on first connection.

## Build

Install the [standard LibreELEC build dependencies](https://wiki.libreelec.tv/development/build-basics), then run:

```bash
git clone -b ion-legacy https://github.com/Samui-67/LibreELEC.tv.git
cd LibreELEC.tv
PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64 make image
```

This branch remains the Linux 6.6 reference. For the experimental universal image, see [ION Legacy and Beyond – Linux 7.4](https://github.com/Samui-67/LibreELEC.tv/tree/ion-legacy-kernel7); use a separate checkout.

## Documentation and support

- [Technical reference and previous README](https://github.com/Samui-67/LibreELEC.tv/blob/45e0b5fcf5e285d82a138de2f293e2d71cad15de/README.md) — original build notes, validation details and development history.
- [Development commits](https://github.com/Samui-67/LibreELEC.tv/commits/ion-legacy/)
- [Changes against upstream baseline](https://github.com/Samui-67/LibreELEC.tv/compare/e5bcf0982d66f82e8ce08b1626993810268c8a57...ion-legacy)

This is a work in progress, not an official LibreELEC release. Hardware test reports are welcome: include CPU, GPU/PCI ID, source commit and relevant logs. Report fork-specific issues to this repository.

## Acknowledgements

Thanks to the LibreELEC and Kodi developers and contributors, and the Linux and other upstream projects that make this work possible.

The code of these people and projects is part of this branch:

- Blu-ray menus and subtitles: [CB1](https://github.com/CroqueMr/libreelec-CB1) (CroqueMr), [LibreELEC-Hades](https://github.com/hadesdevls/LibreELEC-Hades), SamuriHL, avdvplus, matthane, 78andyp
- NVIDIA: NVIDIA (drivers), [elFarto](https://github.com/elFarto/nvidia-vaapi-driver), graysky, [warpme](https://github.com/warpme/minimyth2), kelebek333, Joan Bruguera Micó, Andreas Beckmann (Debian)
- Controllers and remotes: OUYA, Gregorios Leach, Lukas Rusak, Stefan Saraev, David Dillow

The [full list of credits](https://github.com/Samui-67/LibreELEC.tv/blob/ion-legacy-kernel7/README.md#credits-and-licence) is in the README of the main branch. The links name sources and do not imply endorsement.

## Licensing

LibreELEC original code is [GPLv2](https://www.gnu.org/licenses/gpl-2.0.html); upstream components retain their own licenses and copyright notices. Source code is available for private experimental builds; no public binary release is offered. Redistribution must comply with all applicable licenses, including the proprietary NVIDIA 340.108 license. Modified proprietary binaries must not be redistributed where prohibited.

<details>
<summary>Original LibreELEC project information, license and copyright</summary>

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

</details>
