# U506 — CrystalHD RX-DMA and teardown preflight

Scope: experimental, compile-only driver candidate, never installed or loaded.
Target: ion-legacy-kernel7, Linux 7.4-rc6. No image, GPU, Flatpak, kernel
configuration, firmware, or reference branch changes.

## U505 result (2026-12-23)
The supplied U505-CrystalHD-20261223-115805-NIg11a.log reports kernel,
userspace and firmware source checks passing. Module SHA256:
a9802c4ba416c30a27c34eabf0562088ac130192f715994319048daae0b64e19.
Library SHA256:
ec0e7754410eebf8e8f56cb7dcb2dfed0f15c8885a69424db312c6af37b0e71a.
The firmware binaries match the pinned Git objects. This is not hardware
validation.

## U506 changes
The old RX stop routines could report success without establishing that both
requested planes were complete. IRQ-side refill could race with teardown.
The patch gates submissions, distinguishes timeout/failure from successful
stop, adds queue ownership checks, gates interrupt access to the context,
and consolidates the release/close/remove path. DMA fault state is shared
between TX and RX; uncertain mappings and descriptor rings are retained
rather than knowingly released. Start/stop return-value inconsistencies and
a partial allocation error path are also addressed.

The legacy PCI interface is retained (upstream commit
af931d9ae5a63adfefe398defb99f225ae181c24). PCI shutdown reference:
https://docs.kernel.org/6.12/PCI/pci.html.

## Verification and remaining blockers
Patch application against the U505 source fixture, diff consistency and
shell syntax have passed. Kernel cross-compilation of U506 is pending on the
existing LibreELEC build host. Run scripts/ion-crystalhd-preflight; logs and
candidate artifacts remain under Downloads, not in the live system.

No hardware or DMA safety claim follows from a successful compile. In
particular fault quarantine can retain allocations and pinned pages, recovery
and surprise-removal semantics are unresolved, and hardware interrupt/stop
behavior requires validation before any load. Do not copy, load or bind this
candidate. Firmware packaging, actual decoding, Kodi/FFmpeg and browser
integration remain separate gates. PCI detection alone is not decode support.
