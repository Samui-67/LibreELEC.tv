# LibreELEC 13 – ION Legacy and Beyond

**English** · [Deutsch](README.de.md)

**Preserve. Repair. Improve. Reuse.**

![ION Legacy and Beyond](docs/ion-legacy/ION-Legacy.png)

**Working computers do not belong in the scrap.** This project turns old PCs and laptops into useful TV and film players again, and runs on modern ones too. That saves money and electronic waste, above all where a new device is hard to afford.

**One USB stick. One installation. Many PCs.** Move the stick from one PC to the next: the right Intel, AMD or NVIDIA driver is chosen at every start, and Kodi settings, add-ons and apps stay as they are.

> **Experimental.** An independent fork, not an official LibreELEC release. Based on Linux 7.4 and Kodi 22. A ready-made test image is available under [Releases](https://github.com/Samui-67/LibreELEC.tv/releases). You can also [build it yourself](#build-it-yourself).
>
> **No warranty:** This is an experimental image, provided "as is", without warranty of any kind. Use it at your own risk and back up your data first. The installer erases the selected drive.

## What it can do

- **Animated start:** a 30 second intro runs while the PC starts, see [below](#the-animated-start)
- Live TV through VDR/VNSI, films, DVD and Blu-ray folders or ISO files
- Video decoding by the graphics chip (VDPAU, VAAPI) where the hardware supports it
- **Broadcom Crystal HD cards work again** with a current kernel and FFmpeg, for laptops whose graphics chip cannot decode HD video
- **4K HDR10, switched on automatically** on capable hardware, see [below](#4k-and-hdr10)
- **Blu-ray menus and Blu-ray 3D built in**, see [below](#blu-ray-menus-and-3d)
- Chrome, Firefox, VacuumTube and RetroArch as optional Flatpak apps, with return to Kodi. The starters are included: select one and confirm, then the app is downloaded and installed
- Games for RetroArch simply go into one folder per console, see [below](#retroarch)
- Touch surface CarPc-Carbon in six colours for small touch PCs, see [below](#pipo-x8-and-the-touch-surface)
- Official Kodi and LibreELEC add-on repositories
- Compressed memory (ZRAM) for PCs with little RAM

## What you need

- A PC with a **64-bit** Intel or AMD processor that can boot from USB
- A USB stick, 16 GB or larger if you want to use the Flatpak apps
- The smallest PC in our tests has 2 GB of RAM

## The first start

**Just press nothing.** A short menu appears. After five seconds `run` starts on its own and the stick prepares itself without any further input. The PC then restarts once, please do not turn it off until then. The hard disk of the PC is not changed.

**Installing on a hard disk:** Only if you want this, type `installer` within the five seconds. **This erases the selected disk.**

**After that** the stick always starts directly, without a menu. If you need it, for example when there is no picture, hold Shift while starting; F1 then lists the entries, such as `run-safe`.

## The animated start

![Animated start, preview at triple speed](docs/ion-legacy/animated-start.gif)

*Preview at triple speed and small size.*

While the PC starts, an intro of 30 seconds runs, then Kodi takes over. It adapts to the screen, also to the turned display of the PiPO X8. On the first start on a PC it may pause while the graphics driver switches the screen; from the second start on it waits for that.

Kodi appears later than without the intro. A shorter time, from 2 to 60 seconds, can be set via SSH, for example 5 seconds:

```
mkdir -p /storage/.cache/ion-boot-intro
echo 5 > /storage/.cache/ion-boot-intro/seconds
```

Known: with an NVIDIA card the screen goes black for a moment between the intro and Kodi. On the ASRock ION 330 the intro also stops briefly once, after about 6 seconds.

## Tested hardware

| System | Result |
| --- | --- |
| ASRock ION 330 (NVIDIA ION) | [OpenGL, VDPAU, TV and Flatpak switching](docs/ion-legacy/U471-PORTABLE-USB-ACCEPTANCE.md), films and 3D files, see below. Animated start in full screen with the 2027.01.01 image (maintainer report) |
| ASUS GTX 750 Ti | Works (maintainer report), [DVI, OpenGL, VAAPI and VDPAU initialisation](docs/ion-legacy/U439-NVIDIA-VAAPI-RUNTIME.md). Animated start with the 2027.01.01 image (maintainer report) |
| Zotac GeForce GTX 650 (Pentium E5800, 4 GB RAM) | With the free Nouveau driver: 1080p film and HD TV play, the processor decodes the video. Sound not checked. 2027.01.01 image |
| AMD Ryzen 5 2400G (Vega 11) | [4K HDR10, HEVC Main10 and Flatpak switching](docs/ion-legacy/U459-HDR-FLATPAK-ACCEPTANCE.md), 4K Blu-ray with menu, see below. Works with the 2026.12.30 image (maintainer report) |
| Firebat Ryzen 7 | Works (maintainer report) |
| HP EliteBook 2530p | Live TV, Flatpak apps and sound (maintainer report) |
| Gateway LT3108c (Athlon X2 L310, Radeon X1270, Crystal HD) | HD TV, 1080p films and sound, see below. Works with the 2026.12.30 image (maintainer report) |
| PiPO X8 (Atom Z3735F, 7" touch screen, 2 GB RAM) | Touch, speakers, WLAN, HDMI, TV and Flatpak apps (maintainer report), see [below](#pipo-x8-and-the-touch-surface) |

Not every function has been tested on every PC. More Intel, NVIDIA and Nouveau paths are included but still wait for a test on real hardware.

**NVIDIA cards without a matching NVIDIA driver in the image** use the free Nouveau driver. It is chosen automatically. The processor then decodes the video.

### Example: a small PC with NVIDIA ION

The ASRock ION 330 has an Intel Atom 330 with 1.6 GHz. The NVIDIA chip does almost all of the video work. Measured in December 2026:

| Content | Result | Processor load |
| --- | --- | --- |
| Live TV in 720p50, H.264 | 50 pictures per second | 15 % |
| Live TV in 576i, MPEG-2 | smooth, deinterlaced | 12 % |
| Film in full HD width, 24 pictures, H.264 | full speed | 9 % |
| 3D film with two pictures side by side | full speed, 3D effect on a 3D TV | 8 % |
| VacuumTube, Chrome, Firefox, RetroArch | start in about 20 to 45 seconds, Kodi is back after about 10 seconds | |

### Example: a small laptop with a Crystal HD card

The Gateway LT3108c has a dual-core processor with 1.2 GHz and a graphics chip that cannot decode H.264. A Broadcom BCM70015 mini card does that instead. Measured in December 2026:

| Content | Decoded by | Result |
| --- | --- | --- |
| 720p50 H.264 live TV | Crystal HD card | 47 to 57 pictures per second, 50 are needed |
| 1080p24 H.264 film | Crystal HD card | full speed, about 17 ms to transfer a picture, about 40 % of the processor in use |
| 1080p24 MPEG-2 | Crystal HD card | full speed, no picture lost |
| 720p DivX/XviD | processor | full speed, no picture lost |
| VC-1 | Crystal HD card | enabled, not tested yet |
| Interlaced TV (1080i) | processor | not accelerated yet |
| YouTube in VacuumTube | processor | **not smooth**, needs a faster PC |

### PiPO X8 and the touch surface

The PiPO X8 is a small PC with a built-in 7" touch screen (1280x800). It starts from the stick or from its internal storage, with the picture the right way round. Plug in an HDMI cable and picture and sound move to the TV, unplug it and they return to the small screen.

A new installation on this PC starts with the skin **CarPc-Carbon**. Video or a music visualizer runs inside the circle of the home screen, and a button changes the colour: blue, green, red, orange, violet or white. On all other PCs a new installation starts with the normal Kodi surface. The skin can be selected there under Settings > Interface > Skin.

The skin was made by [idorel77](https://github.com/idorel77/CarPc-Carbon-K18) and is based on Estouchy, the touch skin of Kodi. It is free under [CC BY-SA 3.0 US](https://creativecommons.org/licenses/by-sa/3.0/us/). Our version is changed and stays under the same licence.

The system recognises the PiPO X8 by its BIOS data. All three values must match, because the board name alone is only a placeholder that other devices use as well:

| Value | PiPO X8 | File |
| --- | --- | --- |
| Board name | `Aptio CRB` | `/sys/class/dmi/id/board_name` |
| BIOS version | `X8` | `/sys/class/dmi/id/bios_version` |
| BIOS date | `08/10/2015` | `/sys/class/dmi/id/bios_date` |

- **Picture, touch and speakers** are set up at every start, no matter where the stick was used before. Nothing is turned on other PCs or on a TV connected by HDMI. The BIOS logo and the boot menu of the BIOS stay turned.
- **The skin** is only chosen when there are no Kodi settings yet. For a stick used on several PCs the first start decides: started on the PiPO X8 first, the touch skin also appears on the other PCs until you change it. Started on another PC first, select the skin by hand on the PiPO X8. An existing installation keeps its look after an update.
- **A PiPO X8 with another BIOS** is not recognised. Its picture may be turned and the speakers may stay silent. Please open an issue with the three values, then it can be added.

The clock in the sound chip of this PC starts again at zero every 224 seconds, and its firmware loses count. The sound then used to hang. The driver now does the counting. If the chip ever stops anyway, the driver restarts the sound after a very short gap.

If you replace only `KERNEL` and `SYSTEM` of an older installation, add the line `set gfxpayload=1920x1080,1280x720,auto` to `EFI/BOOT/grub.cfg`. Otherwise the first boot picture is turned.

## 4K and HDR10

At every start the system checks whether the graphics chip and the connected TV can do 4K with HDR10. If both can, Kodi uses HDR by itself, there is nothing to set. Otherwise it keeps the normal picture output, so the same stick also works on an old PC with an old TV.

Measured in December 2026 with a 4K Blu-ray on an AMD Ryzen 5 2400G (Vega 11) and a TCL TV:

| Checked | Result |
| --- | --- |
| HDR | HDR10 signal with BT.2020 colours, the TV shows HDR10 |
| Picture | 3840x2160 at 23.98 Hz, matching the film |
| Speed | about 24 pictures per second, full speed |
| Decoding | HEVC with 10 bits by the graphics chip, processor load 1 % |

The output is HDR10. Dolby Vision and HDR10+ output is not supported. On newer Intel and NVIDIA graphics HDR is included but not tested yet.

## Blu-ray menus and 3D

| Function | What is included | Status |
| --- | --- | --- |
| Blu-ray menus | The Java runtime for BD-J menus is part of the image, no extra add-on needed. Kodi received corrections for overlays, menu graphics, sound and seamless scenes. | Confirmed with a 4K Blu-ray on the Ryzen 5 2400G |
| 3D files | Films that already contain both pictures side by side play like normal videos. The TV creates the 3D picture. | Confirmed on the ASRock ION 330 |
| Blu-ray 3D | FFmpeg and Kodi decode both views of an MVC disc or file, based on the work of LibreELEC-Hades and CB1. | Built in, test on a 3D display still pending |

3D needs a 3D display, and Blu-ray 3D also needs a fast processor. If the second view cannot be shown, the film is meant to play in 2D. This describes discs and files without copy protection.

## RetroArch

Put your own games below `emulators`, into the folder of the console. When RetroArch starts, a helper reads them, downloads the matching emulator (core) from the Libretro server and assigns it.

- Folders: `nes`, `snes`, `gb`, `gbc`, `gba`, `n64`, `mastersystem`, `megadrive`, `gamegear`, `megacd`, `psx`, `pcengine`, `atari2600`, `psp`, `dreamcast`
- The first start with new games needs an internet connection
- N64, PSP and Dreamcast need a faster PC
- Games, BIOS files and cores are not included. BIOS files from your own console belong into `emulators/bios`, the helper names a required one that is missing

The helper is new. So far it is tested with one test game for NES, reports about the other consoles are welcome.

## In development

- Test of Blu-ray 3D on a 3D display
- HDR10 on Intel and NVIDIA graphics
- Interlaced channels on Crystal HD cards
- Faster Flatpak apps on old Radeon chips
- Tests on more hardware

## Build it yourself

You need a Linux PC, the [LibreELEC build dependencies](https://wiki.libreelec.tv/development/build-basics), plenty of disk space and several hours for the first build.

```bash
git clone -b ion-legacy-kernel7 https://github.com/Samui-67/LibreELEC.tv.git
cd LibreELEC.tv
ION_K7_NVIDIA580_TEST=1 ION_R300_DRI2_TEST=1 ION_K7_EXPERIMENTAL_OBJTOOL=1 PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64 make image
```

Write `target/*.img.gz` to a USB stick with an image writer. **This erases the whole stick.** Start the PC from the stick, the rest happens on its own, see [The first start](#the-first-start).

The three `ION_…` switches enable experimental drivers and an objtool exception for NVIDIA 340.108. A clean build on another PC has not been confirmed yet, reports are welcome.

<details>
<summary>Updating an existing build</summary>

```bash
git pull --ff-only origin ion-legacy-kernel7
bash scripts/ion-universal-build
```

This needs the accepted reference SYSTEM. The [build and audit gate](docs/ion-legacy/U485-UNIVERSAL-BUILD-GATE.md) keeps all required switches, checks that KERNEL and SYSTEM belong together and compares the content with the reference. It does not replace a test on real hardware. Always keep the last working KERNEL and SYSTEM.

</details>

## Help the project

You have an old PC in a drawer? Try it and tell us your result under [Issues](https://github.com/Samui-67/LibreELEC.tv/issues): processor, graphics chip, version, and what works or does not. Problems belong there too, please do not report them to the LibreELEC team.

- [Technical documentation](docs/ion-legacy/)
- [Linux 6.6 reference branch](https://github.com/Samui-67/LibreELEC.tv/tree/ion-legacy)
- SSH: enable it in Settings > LibreELEC > Services and use an authorised key, password login is off by default

## Credits and licence

The code of these people and projects is part of this fork. Many names are also in the individual patches.

| Area | Thanks to |
| --- | --- |
| Base system | [LibreELEC](https://libreelec.tv), OpenELEC (Stephan Raue) and OpenBricks/GeeXboX, [Kodi](https://kodi.tv), FFmpeg, libbluray (VideoLAN), Mesa, X.Org, GStreamer, VDPAU, Flatpak, Linux and everyone who contributes to them |
| Blu-ray menus and subtitles | [CB1](https://github.com/CroqueMr/libreelec-CB1/tree/41cccaef4df850e7f2c61a0c3597da3b2103ad87) (CroqueMr), SamuriHL, avdvplus, matthane, 78andyp, Kacper Michajłow and Martin Penkava (libbluray), [Azul Zulu](https://www.azul.com/downloads/) (Java) |
| Blu-ray 3D | [LibreELEC-Hades](https://github.com/hadesdevls/LibreELEC-Hades/tree/221ceeda886afcf69747b9f8226c9f792a3f68d2), Dom Cobley ([popcornmix](https://github.com/popcornmix)), [cinemaONE](https://github.com/cinema-ONE), CB1 |
| Playback, Dolby Vision data and AMD picture output | [YBLOD](https://github.com/dangerouslaser/libreelec-yblod) (Bryan Hoban, big-fella), Kacper Michajłow |
| Crystal HD | Broadcom with Prasad Bolisetty and Naren Sankar (driver, library and firmware), Jarod Wilson, Scott Davilla, [Dan Bason](https://github.com/dbason/crystalhd) and the other contributors to the driver, [xddxdd](https://github.com/xddxdd/nur-packages), Philip Langdale (FFmpeg decoder) |
| NVIDIA | NVIDIA (drivers), [Nouveau](https://nouveau.freedesktop.org/) (free driver), [elFarto](https://github.com/elFarto/nvidia-vaapi-driver) (VA-API driver), graysky, [warpme](https://github.com/warpme/minimyth2), kelebek333, Joan Bruguera Micó, Andreas Beckmann (Debian), Manjaro, Hades (choice of the matching driver) |
| Mesa and Intel graphics | Dave Airlie, Piero-93, Yogesh Tyagi (meta-intel) |
| Controllers and remotes | OUYA, Gregorios Leach, Lukas Rusak, Stefan Saraev, David Dillow, Matt DeVillier, [Kodi controller topology project](https://github.com/kodi-game/controller-topology-project) |
| Apps and games | Rudi Heitbaum (LibreELEC Flatpak add-on), [Flathub](https://flathub.org), [RetroArch and libretro](https://www.libretro.com) |
| Touch skin CarPc-Carbon | [idorel77](https://github.com/idorel77/CarPc-Carbon-K18), Team Kodi (Estouchy) |
| Intel sound firmware | [Sound Open Firmware](https://github.com/thesofproject/sof-bin) |

**Special thanks to chewitt from the LibreELEC team for advice, hints and patience in the forum.**

Someone is missing? Please tell us under [Issues](https://github.com/Samui-67/LibreELEC.tv/issues), it will be added. The links name sources and do not imply endorsement.

**AI disclosure:** The code changes, scripts, README and boot images of this fork were created with the help of ChatGPT and Claude. The maintainer sets the goals and tests on his own hardware.

Both boot images are own artwork of this fork. This is not an official LibreELEC release.

LibreELEC original code: [GPLv2](https://www.gnu.org/licenses/gpl-2.0.html). Other components keep their own licences and copyrights. Ready-made images are independent builds and not an official LibreELEC release. Anyone who passes on a built image must comply with all licences, including the terms for NVIDIA drivers and Broadcom firmware. See the [original LibreELEC copyright and project information](docs/ion-legacy/UPSTREAM-LIBREELEC-NOTICES.md).
