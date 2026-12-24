# U516 – CrystalHD / FFmpeg 9.0.3

## Ausgangspunkt
- Original: FFmpeg 6.1.3, libavcodec/crystalhd.c
- CrystalHD-Bibliothek: dbason/crystalhd, Stand U506
- Ziel: FFmpeg 9.0.3 im ION Legacy Universal-Build

## Ergebnisse
- U513: fünf Decoder-Objektsymbole kompiliert.
- U514: Pixelformat-Makrofehler festgestellt.
- U515: korrigierte Registrierung mit CODEC_PIXFMTS.
- U515: 16 erforderliche Dts-Symbole, 0 fehlende.
- Bibliothek-SONAME: libcrystalhd.so.3.

## Sicherheitsstatus
- Nur isolierter Objekt-Build und Symbolprüfung.
- Keine vollständige FFmpeg-Verlinkung durchgeführt.
- Keine Kodi-Laufzeitintegration nachgewiesen.
- CrystalHD-Kernelmodul weiterhin nicht laden.
- DMA-/IRQ-/Teardown-Validierung weiterhin erforderlich.
- Keine automatische Aktivierung des Decoders.
- Keine Änderung am Universal-Image.

## Weiteres Vorgehen
1. Decoder reproduzierbar in die FFmpeg-Paket-Buildlogik einbinden.
2. libcrystalhd als optionale Abhängigkeit paketieren.
3. Vollständigen FFmpeg-Linktest durchführen.
4. Kernel-Treiber unabhängig sicherheitstechnisch validieren.
5. Erst danach Hardwaretest auf BCM70015 und automatische Auswahl prüfen.
