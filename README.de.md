# LibreELEC 13 – ION Legacy and Beyond

[English](README.md) · **Deutsch**

**Erhalten. Reparieren. Verbessern. Weiterverwenden.**

![ION Legacy and Beyond](docs/ion-legacy/ION-Legacy.png)

**Funktionierende Computer gehören nicht auf den Schrott.** Dieses Projekt macht aus alten PCs und Laptops wieder brauchbare Fernseher und Filmspieler und läuft auch auf modernen Geräten. Das spart Geld und Elektroschrott, vor allem dort, wo ein neues Gerät schwer zu bezahlen ist.

**Ein USB-Stick. Eine Installation. Viele PCs.** Der Stick lässt sich einfach von einem PC in den nächsten stecken: Bei jedem Start wird der passende Treiber für Intel, AMD oder NVIDIA gewählt. Kodi-Einstellungen, Add-ons und Apps bleiben erhalten.

> **Experimentell.** Ein unabhängiger Ableger und keine offizielle LibreELEC-Version. Grundlage sind Linux 7.4 und Kodi 22. Ein fertiges Test-Image gibt es unter [Releases](https://github.com/Samui-67/LibreELEC.tv/releases). Man kann es auch [selbst bauen](#selbst-bauen).
>
> **Keine Gewähr:** Dies ist ein experimentelles Image. Es wird so bereitgestellt, wie es ist, ohne jede Gewährleistung. Die Nutzung erfolgt auf eigene Gefahr, bitte vorher die eigenen Daten sichern. Der Installer löscht das ausgewählte Laufwerk.

## Was es kann

- **Animierter Start:** Während der PC startet, läuft ein Intro von 30 Sekunden, siehe [unten](#der-animierte-start)
- Live-TV über VDR/VNSI, Filme, DVD und Blu-ray als Ordner oder ISO-Datei
- Videos über den Grafikchip abspielen (VDPAU, VAAPI), wo die Hardware es unterstützt
- **Broadcom-Crystal-HD-Karten funktionieren wieder**, mit aktuellem Kernel und FFmpeg, für Laptops, deren Grafikchip kein HD-Video entschlüsseln kann
- **4K mit HDR10, schaltet sich von selbst ein**, wo die Hardware es kann, siehe [unten](#4k-und-hdr10)
- **Blu-ray-Menüs und Blu-ray 3D eingebaut**, siehe [unten](#blu-ray-menüs-und-3d)
- Chrome, Firefox, VacuumTube und RetroArch als zusätzliche Flatpak-Apps, mit Rückkehr zu Kodi. Die Starter sind enthalten: anwählen und bestätigen, dann wird die App geladen und installiert
- Spiele für RetroArch einfach in einen Ordner je Konsole legen, siehe [unten](#retroarch)
- Touch-Oberfläche CarPc-Carbon in sechs Farben für kleine Touch-PCs, siehe [unten](#pipo-x8-und-die-touch-oberfläche)
- Offizielle Add-on-Quellen von Kodi und LibreELEC
- Komprimierter Arbeitsspeicher (ZRAM) für PCs mit wenig RAM

## Was man braucht

- Einen PC mit **64-Bit**-Prozessor von Intel oder AMD, der von USB starten kann
- Einen USB-Stick, für die Flatpak-Apps am besten ab 16 GB
- Der kleinste PC in unseren Tests hat 2 GB Arbeitsspeicher

## Der erste Start

**Einfach nichts drücken.** Es erscheint kurz eine Auswahl. Nach fünf Sekunden startet `run` von selbst, und der Stick bereitet sich ohne weiteres Zutun vor. Danach startet der PC einmal neu, bitte so lange nicht ausschalten. Die Festplatte des PCs wird dabei nicht verändert.

**Auf Festplatte installieren:** Nur wer das möchte, tippt in den fünf Sekunden `installer` ein. **Dabei wird die ausgewählte Festplatte gelöscht.**

**Danach** startet der Stick immer direkt, ohne Auswahl. Wer sie braucht, etwa bei Bildproblemen, hält beim Start die Umschalttaste gedrückt; F1 zeigt dann die Einträge, zum Beispiel `run-safe`.

## Der animierte Start

![Animierter Start, Vorschau in dreifachem Tempo](docs/ion-legacy/animated-start.gif)

*Vorschau in dreifachem Tempo und kleiner Größe.*

Während der PC startet, läuft ein Intro von 30 Sekunden, danach übernimmt Kodi. Es passt sich dem Bildschirm an, auch dem gedrehten Display des PiPO X8. Beim ersten Start auf einem PC kann es kurz anhalten, während der Grafiktreiber den Bildschirm umschaltet; ab dem zweiten Start wartet es das ab.

Kodi erscheint später als ohne Intro. Eine kürzere Zeit, 2 bis 60 Sekunden, lässt sich über SSH einstellen, zum Beispiel 5 Sekunden:

```
mkdir -p /storage/.cache/ion-boot-intro
echo 5 > /storage/.cache/ion-boot-intro/seconds
```

Bekannt: Mit einer NVIDIA-Karte wird der Bildschirm zwischen Intro und Kodi kurz schwarz. Am ASRock ION 330 hält das Intro außerdem nach etwa 6 Sekunden einmal kurz an.

## Getestete Hardware

| Gerät | Ergebnis |
| --- | --- |
| ASRock ION 330 (NVIDIA ION) | [OpenGL, VDPAU, Fernsehen und Wechsel zu Flatpak-Apps](docs/ion-legacy/U471-PORTABLE-USB-ACCEPTANCE.md), Filme und 3D-Dateien, siehe unten. Animierter Start in voller Größe mit dem Image 2027.01.01 (Angabe des Betreuers) |
| ASUS GTX 750 Ti | Läuft (Angabe des Betreuers), [DVI, OpenGL, Start von VAAPI und VDPAU](docs/ion-legacy/U439-NVIDIA-VAAPI-RUNTIME.md). Animierter Start mit dem Image 2027.01.01 (Angabe des Betreuers) |
| Zotac GeForce GTX 650 (Pentium E5800, 4 GB RAM) | Mit dem freien Treiber Nouveau: 1080p-Film und HD-Fernsehen laufen, die Videos berechnet der Prozessor. Ton nicht geprüft. Image 2027.01.01 |
| AMD Ryzen 5 2400G (Vega 11) | [4K HDR10, HEVC Main10 und Wechsel zu Flatpak-Apps](docs/ion-legacy/U459-HDR-FLATPAK-ACCEPTANCE.md), 4K-Blu-ray mit Menü, siehe unten. Läuft mit dem Image 2026.12.30 (Angabe des Betreuers) |
| Firebat Ryzen 7 | Läuft (Angabe des Betreuers) |
| HP EliteBook 2530p | Live-TV, Flatpak-Apps und Ton (Angabe des Betreuers) |
| Gateway LT3108c (Athlon X2 L310, Radeon X1270, Crystal HD) | HD-Fernsehen, 1080p-Filme und Ton, siehe unten. Läuft mit dem Image 2026.12.30 (Angabe des Betreuers) |
| PiPO X8 (Atom Z3735F, 7-Zoll-Touchscreen, 2 GB RAM) | Touch, Lautsprecher, WLAN, HDMI, Fernsehen und Flatpak-Apps (Angabe des Betreuers), siehe [unten](#pipo-x8-und-die-touch-oberfläche) |

Nicht jede Funktion wurde auf jedem PC geprüft. Weitere Wege für Intel, NVIDIA und Nouveau sind eingebaut, warten aber noch auf einen Test an echter Hardware.

**NVIDIA-Karten ohne passenden NVIDIA-Treiber im Image** laufen mit dem freien Treiber Nouveau. Er wird von selbst gewählt. Die Videos berechnet dabei der Prozessor.

### Beispiel: ein kleiner PC mit NVIDIA ION

Der ASRock ION 330 hat einen Intel Atom 330 mit 1,6 GHz. Der NVIDIA-Chip übernimmt fast die ganze Videoarbeit. Gemessen im Dezember 2026:

| Inhalt | Ergebnis | Prozessorlast |
| --- | --- | --- |
| Live-TV in 720p50, H.264 | 50 Bilder pro Sekunde | 15 % |
| Live-TV in 576i, MPEG-2 | flüssig, mit Halbbild-Korrektur | 12 % |
| Film in Full-HD-Breite, 24 Bilder, H.264 | volle Geschwindigkeit | 9 % |
| 3D-Film mit zwei Bildern nebeneinander | volle Geschwindigkeit, räumlich an einem 3D-Fernseher | 8 % |
| VacuumTube, Chrome, Firefox, RetroArch | starten in etwa 20 bis 45 Sekunden, Kodi ist nach etwa 10 Sekunden zurück | |

### Beispiel: ein kleiner Laptop mit Crystal-HD-Karte

Der Gateway LT3108c hat einen Zweikern-Prozessor mit 1,2 GHz und einen Grafikchip, der kein H.264 entschlüsseln kann. Das übernimmt eine Broadcom-BCM70015-Steckkarte. Gemessen im Dezember 2026:

| Inhalt | Entschlüsselt von | Ergebnis |
| --- | --- | --- |
| Live-TV in 720p50, H.264 | Crystal-HD-Karte | 47 bis 57 Bilder pro Sekunde, nötig sind 50 |
| Film in 1080p24, H.264 | Crystal-HD-Karte | volle Geschwindigkeit, etwa 17 ms Übertragung pro Bild, Prozessor zu etwa 40 % ausgelastet |
| 1080p24, MPEG-2 | Crystal-HD-Karte | volle Geschwindigkeit, kein Bild verloren |
| DivX/XviD in 720p | Prozessor | volle Geschwindigkeit, kein Bild verloren |
| VC-1 | Crystal-HD-Karte | eingebaut, noch nicht getestet |
| Fernsehen mit Halbbildern (1080i) | Prozessor | noch nicht beschleunigt |
| YouTube in VacuumTube | Prozessor | **nicht flüssig**, braucht einen schnelleren PC |

### PiPO X8 und die Touch-Oberfläche

Der PiPO X8 ist ein kleiner PC mit eingebautem 7-Zoll-Touchscreen (1280x800). Er startet vom Stick oder vom internen Speicher, und das Bild steht richtig herum. Steckt man ein HDMI-Kabel ein, wechseln Bild und Ton auf den Fernseher; zieht man es ab, kommen sie auf den kleinen Bildschirm zurück.

Eine neue Installation auf diesem PC startet mit dem Skin **CarPc-Carbon**. Im Kreis der Startseite läuft das Video oder bei Musik ein Visualizer, und ein Knopf wechselt die Farbe: Blau, Grün, Rot, Orange, Violett oder Weiß. Auf allen anderen PCs startet eine neue Installation mit der normalen Kodi-Oberfläche. Dort lässt sich der Skin unter Einstellungen > Benutzeroberfläche > Skin auswählen.

Der Skin stammt von [idorel77](https://github.com/idorel77/CarPc-Carbon-K18) und baut auf Estouchy auf, dem Touch-Skin von Kodi. Er ist frei unter der Lizenz [CC BY-SA 3.0 US](https://creativecommons.org/licenses/by-sa/3.0/us/). Unsere Fassung ist verändert und bleibt unter derselben Lizenz.

Das System erkennt den PiPO X8 an seinen BIOS-Angaben. Alle drei Werte müssen stimmen, denn der Name der Hauptplatine ist nur ein Platzhalter, den auch andere Geräte haben:

| Angabe | PiPO X8 | Datei |
| --- | --- | --- |
| Hauptplatine | `Aptio CRB` | `/sys/class/dmi/id/board_name` |
| BIOS-Version | `X8` | `/sys/class/dmi/id/bios_version` |
| BIOS-Datum | `08/10/2015` (10. August 2015) | `/sys/class/dmi/id/bios_date` |

- **Bild, Touch und Lautsprecher** werden bei jedem Start eingerichtet, egal wo der Stick vorher benutzt wurde. Auf anderen PCs und auf einem Fernseher am HDMI-Kabel wird nichts gedreht. Das BIOS-Logo und das Startmenü des BIOS bleiben gedreht.
- **Der Skin** wird nur ausgewählt, wenn es noch keine Kodi-Einstellungen gibt. Bei einem Stick für mehrere PCs entscheidet der erste Start: Läuft er zuerst am PiPO X8, erscheint der Touch-Skin auch auf den anderen PCs, bis man ihn umstellt. Läuft er zuerst an einem anderen PC, wählt man den Skin am PiPO X8 von Hand aus. Eine vorhandene Installation behält nach dem Update ihr Aussehen.
- **Ein PiPO X8 mit anderem BIOS** wird nicht erkannt. Dann kann das Bild gedreht sein und die Lautsprecher können stumm bleiben. Bitte ein Issue mit den drei Werten öffnen, dann lässt er sich ergänzen.

Die Uhr im Soundchip dieses PCs beginnt alle 224 Sekunden wieder bei null, und seine Firmware verzählt sich dabei. Der Ton blieb dann hängen. Jetzt zählt der Treiber mit. Bleibt der Chip doch einmal stehen, startet der Treiber den Ton nach einer ganz kurzen Lücke neu.

Wer bei einer älteren Installation nur `KERNEL` und `SYSTEM` austauscht, ergänzt in `EFI/BOOT/grub.cfg` die Zeile `set gfxpayload=1920x1080,1280x720,auto`. Sonst steht das erste Startbild gedreht.

## 4K und HDR10

Bei jedem Start prüft das System, ob Grafikchip und angeschlossener Fernseher 4K mit HDR10 können. Wenn ja, nutzt Kodi HDR von selbst, einzustellen ist nichts. Sonst bleibt es bei der normalen Bildausgabe. So läuft derselbe Stick auch an einem alten PC mit altem Fernseher.

Gemessen im Dezember 2026 mit einer 4K-Blu-ray auf einem AMD Ryzen 5 2400G (Vega 11) an einem TCL-Fernseher:

| Geprüft | Ergebnis |
| --- | --- |
| HDR | HDR10-Signal mit BT.2020-Farben, der Fernseher zeigt HDR10 an |
| Bild | 3840x2160 mit 23,98 Hz, passend zum Film |
| Tempo | rund 24 Bilder pro Sekunde, volle Geschwindigkeit |
| Entschlüsselung | HEVC mit 10 Bit durch den Grafikchip, Prozessorlast 1 % |

Ausgegeben wird HDR10. Eine Ausgabe in Dolby Vision oder HDR10+ wird nicht unterstützt. Auf neuerer Grafik von Intel und NVIDIA ist HDR eingebaut, aber noch nicht getestet.

## Blu-ray-Menüs und 3D

| Funktion | Was enthalten ist | Stand |
| --- | --- | --- |
| Blu-ray-Menüs | Die Java-Umgebung für BD-J-Menüs steckt im Image, ein extra Add-on ist nicht nötig. Kodi wurde bei Einblendungen, Menügrafik, Ton und nahtlosen Szenen verbessert. | Bestätigt mit einer 4K-Blu-ray auf dem Ryzen 5 2400G |
| 3D-Dateien | Filme, die beide Bilder schon nebeneinander enthalten (Side by Side), laufen wie normale Videos. Das 3D-Bild erzeugt der Fernseher. | Bestätigt auf dem ASRock ION 330 |
| Blu-ray 3D | FFmpeg und Kodi entschlüsseln beide Ansichten einer MVC-Disc oder -Datei, aufbauend auf der Arbeit von LibreELEC-Hades und CB1. | Eingebaut, Test an einem 3D-Bildschirm steht noch aus |

Für 3D braucht man einen 3D-Bildschirm, für Blu-ray 3D zusätzlich einen schnellen Prozessor. Lässt sich die zweite Ansicht nicht zeigen, soll der Film in 2D laufen. Gemeint sind Discs und Dateien ohne Kopierschutz.

## RetroArch

Eigene Spiele kommen unter `emulators` in den Ordner der jeweiligen Konsole. Beim Start von RetroArch liest ein Helfer sie ein, lädt den passenden Emulator (Core) vom Libretro-Server und ordnet ihn zu.

- Ordner: `nes`, `snes`, `gb`, `gbc`, `gba`, `n64`, `mastersystem`, `megadrive`, `gamegear`, `megacd`, `psx`, `pcengine`, `atari2600`, `psp`, `dreamcast`
- Der erste Start mit neuen Spielen braucht eine Internetverbindung
- N64, PSP und Dreamcast brauchen einen schnelleren PC
- Spiele, BIOS-Dateien und Cores sind nicht enthalten. BIOS-Dateien aus der eigenen Konsole gehören nach `emulators/bios`, fehlt eine nötige, nennt der Helfer sie

Der Helfer ist neu. Bisher ist er mit einem Testspiel für NES geprüft, Berichte zu den anderen Konsolen sind willkommen.

## In Arbeit

- Test von Blu-ray 3D an einem 3D-Bildschirm
- HDR10 mit Grafik von Intel und NVIDIA
- Sender mit Halbbildern auf Crystal-HD-Karten
- Schnellere Flatpak-Apps auf alten Radeon-Chips
- Tests auf weiterer Hardware

## Selbst bauen

Nötig sind ein Linux-PC, die [Bauwerkzeuge für LibreELEC](https://wiki.libreelec.tv/development/build-basics), viel freier Speicherplatz und beim ersten Mal mehrere Stunden Zeit.

```bash
git clone -b ion-legacy-kernel7 https://github.com/Samui-67/LibreELEC.tv.git
cd LibreELEC.tv
ION_K7_NVIDIA580_TEST=1 ION_R300_DRI2_TEST=1 ION_K7_EXPERIMENTAL_OBJTOOL=1 PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64 make image
```

Danach `target/*.img.gz` mit einem Image-Schreibprogramm auf einen USB-Stick schreiben. **Dabei wird der ganze Stick gelöscht.** Den PC vom Stick starten, der Rest geschieht von selbst, siehe [Der erste Start](#der-erste-start).

Die drei Schalter `ION_…` aktivieren experimentelle Treiber und eine Ausnahme für NVIDIA 340.108. Ein vollständiger Bau auf einem fremden PC ist noch nicht bestätigt, Rückmeldungen sind willkommen.

<details>
<summary>Einen vorhandenen Bau aktualisieren</summary>

```bash
git pull --ff-only origin ion-legacy-kernel7
bash scripts/ion-universal-build
```

Dafür wird das geprüfte Vergleichs-SYSTEM benötigt. Die [Bau- und Prüfstufe](docs/ion-legacy/U485-UNIVERSAL-BUILD-GATE.md) behält alle nötigen Schalter bei, prüft, ob KERNEL und SYSTEM zusammengehören, und vergleicht den Inhalt. Einen Test an echter Hardware ersetzt sie nicht. Das letzte funktionierende Paar aus KERNEL und SYSTEM immer aufheben.

</details>

## Mithelfen

Liegt noch ein alter PC im Schrank? Einfach ausprobieren und das Ergebnis unter [Issues](https://github.com/Samui-67/LibreELEC.tv/issues) melden: Prozessor, Grafikchip, Version und was läuft oder nicht läuft. Auch Probleme gehören dorthin, bitte nicht an das LibreELEC-Team.

- [Technische Dokumentation](docs/ion-legacy/) (Englisch)
- [Referenzzweig mit Linux 6.6](https://github.com/Samui-67/LibreELEC.tv/tree/ion-legacy)
- SSH: unter Einstellungen > LibreELEC > Dienste einschalten und einen hinterlegten Schlüssel verwenden, die Anmeldung mit Passwort ist ab Werk aus

## Dank und Lizenz

Der Code dieser Menschen und Projekte steckt in diesem Fork. Viele Namen stehen auch in den einzelnen Patches.

| Bereich | Dank an |
| --- | --- |
| Grundsystem | [LibreELEC](https://libreelec.tv), OpenELEC (Stephan Raue) und OpenBricks/GeeXboX, [Kodi](https://kodi.tv), FFmpeg, libbluray (VideoLAN), Mesa, X.Org, GStreamer, VDPAU, Flatpak, Linux und alle, die daran mitarbeiten |
| Blu-ray-Menüs und Untertitel | [CB1](https://github.com/CroqueMr/libreelec-CB1/tree/41cccaef4df850e7f2c61a0c3597da3b2103ad87) (CroqueMr), SamuriHL, avdvplus, matthane, 78andyp, Kacper Michajłow und Martin Penkava (libbluray), [Azul Zulu](https://www.azul.com/downloads/) (Java) |
| Blu-ray 3D | [LibreELEC-Hades](https://github.com/hadesdevls/LibreELEC-Hades/tree/221ceeda886afcf69747b9f8226c9f792a3f68d2), Dom Cobley ([popcornmix](https://github.com/popcornmix)), [cinemaONE](https://github.com/cinema-ONE), CB1 |
| Wiedergabe, Dolby-Vision-Daten und Bildausgabe mit AMD | [YBLOD](https://github.com/dangerouslaser/libreelec-yblod) (Bryan Hoban, big-fella), Kacper Michajłow |
| Crystal HD | Broadcom mit Prasad Bolisetty und Naren Sankar (Treiber, Bibliothek und Firmware), Jarod Wilson, Scott Davilla, [Dan Bason](https://github.com/dbason/crystalhd) und die anderen Mitwirkenden am Treiber, [xddxdd](https://github.com/xddxdd/nur-packages), Philip Langdale (FFmpeg-Decoder) |
| NVIDIA | NVIDIA (Treiber), [Nouveau](https://nouveau.freedesktop.org/) (freier Treiber), [elFarto](https://github.com/elFarto/nvidia-vaapi-driver) (VA-API-Treiber), graysky, [warpme](https://github.com/warpme/minimyth2), kelebek333, Joan Bruguera Micó, Andreas Beckmann (Debian), Manjaro, Hades (Auswahl des passenden Treibers) |
| Mesa und Intel-Grafik | Dave Airlie, Piero-93, Yogesh Tyagi (meta-intel) |
| Controller und Fernbedienungen | OUYA, Gregorios Leach, Lukas Rusak, Stefan Saraev, David Dillow, Matt DeVillier, [Kodi controller topology project](https://github.com/kodi-game/controller-topology-project) |
| Apps und Spiele | Rudi Heitbaum (Flatpak-Add-on von LibreELEC), [Flathub](https://flathub.org), [RetroArch und libretro](https://www.libretro.com) |
| Touch-Skin CarPc-Carbon | [idorel77](https://github.com/idorel77/CarPc-Carbon-K18), Team Kodi (Estouchy) |
| Intel-Ton-Firmware | [Sound Open Firmware](https://github.com/thesofproject/sof-bin) |

**Besonderer Dank an chewitt vom LibreELEC-Team für Rat, Hinweise und Geduld im Forum.**

Fehlt jemand? Bitte unter [Issues](https://github.com/Samui-67/LibreELEC.tv/issues) melden, dann wird es ergänzt. Die Verweise nennen nur die Quelle und bedeuten keine Empfehlung.

**KI-Hinweis:** Die Code-Änderungen, Skripte, README und Startbilder dieses Forks entstanden mit Hilfe von ChatGPT und Claude. Der Betreuer des Projekts gibt die Ziele vor und testet auf eigener Hardware.

Beide Startbilder sind eigene Bilder dieses Forks. Dies ist keine offizielle LibreELEC-Ausgabe.

Originalcode von LibreELEC: [GPLv2](https://www.gnu.org/licenses/gpl-2.0.html). Andere Bestandteile behalten ihre eigenen Lizenzen und Urheberrechte. Fertige Images sind unabhängige Fassungen und keine offizielle LibreELEC-Ausgabe. Wer ein selbst gebautes Image weitergibt, muss alle Lizenzen einhalten, auch die Bedingungen für NVIDIA-Treiber und Broadcom-Firmware. Siehe die [ursprünglichen Urheber- und Projekthinweise von LibreELEC](docs/ion-legacy/UPSTREAM-LIBREELEC-NOTICES.md).
