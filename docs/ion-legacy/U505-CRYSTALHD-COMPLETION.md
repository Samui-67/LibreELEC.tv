# U505 – CrystalHD mailbox completion and TX-abort preflight

## U504 evidence (2026-12-23)
U504-Start-115051.log and U504-CrystalHD-20261223-115052-QT44kp.log:
HEAD 4d5da042d39db946c33c726de842644dff000a67, Linux 7.4.0-rc6.
- PCI detector fixtures: PASS.
- crystalhd.ko compiled: SHA256 819295e950b03d9a4f66157fb4e679b5dacbc36dc41c1df178f9530a60783f38.
- libcrystalhd.so.3.6 compiled and linked with the target sysroot, ELF64
  x86-64, DtsDeviceOpen/DtsDeviceClose/DtsProcInput/DtsProcOutput exported:
  SHA256 ec0e7754410eebf8e8f56cb7dcb2dfed0f15c8885a69424db312c6af37b0e71a.
- Pinned BCM70015 firmware:
  SHA256 8bf3a68f5c64686358a52274e40911a88c7f8c67ecbf6cf1557a49b4d7bc67c9.
- Pinned BCM70012 firmware:
  SHA256 43e7d6379bc939d30e6dec60a46327b07044389c331168c21bee04abcc836d22.
- CRYSTALHD_COMPILE_ONLY=PASS. Legacy compiler warnings remain.
  No module loaded, no firmware installed, no decode test.

## Changes
The original mailbox ISR retained a pointer to a function-local waitqueue.
Use a device-lifetime Linux completion and a pending flag instead; serialize
firmware calls (including pre/post command processing), wait for the ISR
to finish acknowledging the mailbox, and reject subsequent firmware commands
after a timeout. No proprietary firmware change.

The TX path used a spinlock while calling a DMA-stop routine that sleeps.
Serialize input submissions with a process-side mutex, poll without that
spinlock, mask and synchronize the device IRQ before polling, and check both
descriptor-valid bits even if the run bit is already clear. A final successful
poll no longer reports an error merely because the retry count reaches zero.
Synchronize the ISR before the TX caller's waitqueue and mapping disappear.

On a TX stop failure, reject further submissions, clear PCI bus mastering as
a best-effort fence, and retain the outstanding mapping and pools instead of
unpinning potentially active DMA. Reject further opens and ordinary ioctls.
Release/close keeps the faulted resources quarantined.

## Not approved for loading
The quarantine deliberately retains resources; safe reclamation after device
reset/removal remains to be implemented. PCI bus-master disable alone is not
proof that all DMA transactions have completed. Existing concurrent RX/FW
operations, RX stop timeout propagation and re-post prevention, late/pending
IRQ acknowledgement and normal close/remove lifetime remain review blockers.
Neither the module nor firmware is packaged; no automatic decoder activation.
The automatic read-only U504 PCI detector is unchanged. No FFmpeg, Kodi,
Mesa, Flatpak, kernel config, or reference branch changes.

## Validation
U505 patch applies cleanly to the U504 fixture; independent application
matches the modified fixture and git diff --check and bash syntax checks pass.
Target compile and the actual hardware tests are pending.
Run `bash scripts/ion-crystalhd-preflight` against the prepared target kernel,
without any concurrent LE build. It applies U497, U499, U504 and U505 in
order, builds just the module/library and records firmware hashes.
