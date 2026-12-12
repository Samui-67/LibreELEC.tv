# LibreELEC 13 – ION Legacy

**Preserve. Repair. Improve. Reuse.**

![ION Legacy](projects/Generic/devices/ION-legacy/splash/splash-boot.png)

An independent development branch restoring support for legacy
NVIDIA ION hardware within the current LibreELEC build system.

## Project goals

- LibreELEC 13 with Kodi 22 Piers
- Native NVIDIA 340.108 graphics support
- Hardware-accelerated VDPAU video decoding
- Native X11 and OpenGL rendering
- Intel Atom Bonnell CPU compatibility
- HDMI audio and Blu-ray playback support
- Flatpak applications and RetroArch
- A complete, compatible online add-on repository

## Extended functionality through Flatpak

ION Legacy extends the traditional LibreELEC media centre
experience with optional external applications, while retaining
Kodi as the primary user interface.

- Google Chrome and Mozilla Firefox
- VacuumTube for a dedicated YouTube experience
- MakeMKV for extended optical media support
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

## Development status

**Work in progress – not yet a production release.**

Initial hardware testing on the ASRock ION 330 has been
successful, including application launchers, Flatpak
applications and RetroArch.

The current focus is complete add-on compatibility,
repository integration, regression testing and
redistribution compliance.

Compatible upstream packages are preferred. Custom packages
are introduced only where technically necessary.

## Development approach

Based directly on the upstream LibreELEC source tree,
with individual, traceable commits and device-specific
changes wherever possible.

## Acknowledgements

Thanks to the LibreELEC and Kodi developers and contributors
who make this project possible.

Special thanks to chewitt for his technical guidance
and recommendations.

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
