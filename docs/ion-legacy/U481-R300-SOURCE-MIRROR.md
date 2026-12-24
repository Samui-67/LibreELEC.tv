# U481 — RS690M candidate source download

U480 local build reached the target install phase but waited in scripts/get
for mesa-r300-legacy: curl timed out (28) repeatedly after the upstream
archive redirect, and the LibreELEC package-name mirror returned 404.

This change only replaces the source URL of the opt-in R300 candidate
with the Void Linux source archive for the identical Mesa 25.1.9 release.
Official SHA256 remains
`412df33a1bb3c785ed698555a3972118a37c458e7accf6ae53f4bb87b3db454a`.
The LibreELEC downloader verifies this digest before extracting anything.

Sources:
- https://sources.voidlinux.org/mesa-25.1.9/ (archive listed, 47219748 bytes)
- https://docs.mesa3d.org/relnotes/25.1.9.html (official SHA256)
- https://archive.mesa3d.org/ (official archive listing)

No graphics, kernel, or storage changes in this commit. Full download and
build still require validation on the build host. Resume the same
`make system` command with existing caches; do not clean the build tree.
