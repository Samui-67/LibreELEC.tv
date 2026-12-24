# U487 — Gateway LT3108c, first Kodi runtime acceptance

Date: 2026-12-22 (maintainer test). Candidate U484 build
`20261222213139-80b0115`; the U485 inventory gate already passed against
U470. The maintainer states the Gateway boots, but Wi-Fi is not recognized.
Five screenshots of Kodi's system information provide direct visual evidence:

- Kodi 22.0-RC2 (21.90.902), LibreELEC 13.0 development build
  `20261222213139-80b0115` (the correct U484 candidate).
- ATI RS690 renderer, Mesa OpenGL 2.1 / Mesa 25.1.9, X11.
  This confirms selection of the isolated R300 Mesa path, rather than the
  previous incompatible default Mesa runtime.
- Internal display at native 1366×768, 60.02 Hz, fullscreen.
- AMD Athlon X2 L310; 303 MB of 1702 MB RAM in use in the screenshots.
- /flash and /storage mounted; three internal SATA partitions also
  visibly mounted. Kodi interface and navigation are working.
- No network connection/IP address in the system information.

Earlier Gateway PCI/USB diagnostic logs for the same machine identify
RS690M `1002:791f`, wired Realtek RTL810xE `10ec:8136` and Broadcom
Crystal HD video decoder BCM70015 `14e4:1615`, but no enumerated WLAN
adapter. Whether the Crystal HD occupies the former WLAN slot or WLAN is
disabled/absent is not established. Do not add a speculative Wi-Fi driver.

This is a successful Kodi/X11 graphics and boot test, not yet proof of
automatic BIOS VBE fallback (manual 323 entry not reported), hardware video
decoding, actual playback performance, Crystal HD integration, or regression
acceptance on other PCs. Those tests remain separate. Screenshots are
summarized rather than published; this commit is documentation only.
