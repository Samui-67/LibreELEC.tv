# U504 – CrystalHD automatic PCI discovery and lifetime preflight

## Evidence
The U499 kernel-module compile passed against Linux 7.4.0-rc6 (SHA256
`3c52a74b36db2db6aeade2c7916b5ec978be085dd877a17d9b65d194413f2ead`).
No module was loaded. U502 proved R300 rendering in all three Flatpak
runtimes; U503 has a gated image candidate. Do not lose that baseline.

## Automatically detect, never falsely report decoder readiness
The new udev rules match only vendor 14e4/device 1615 (BCM70015) or 1612
(BCM70012) on PCI enumeration, including enumeration after a hardware
switch. They request an isolated, read-only systemd inventory service.
On other hardware no service is requested. The helper also supports a
fresh on-demand sysfs scan without relying on possibly stale boot state.
A match, even with a driver already bound, is **detected-unvalidated**, not
a working decoder. U504 includes no CrystalHD kernel module, firmware or
FFmpeg change in SYSTEM and never calls modprobe. Actual automatic
activation remains a future gate after DMA/IRQ/lifetime and decode tests.

## Driver-only changes / residual blockers
The U504 source patch introduces a process-side read/write lifetime lock.
Open, release, mode/ring reconfiguration, PCI probe/remove and PM take
exclusive locks; regular input/output ioctls can still operate concurrently.
Per-file generation prevents a stale open from reaching a re-probed
adapter, and release invalidates the slot even when copying back to the
client fails. Prevent NULL hardware context access and bound input FIFO
busy retries. Idle suspend/resume avoids dereferencing an absent hardware
context; a live decoder context defers suspend in this candidate.

**Not approved for module loading.** The inherited DMA cancellation,
including sleeping under a spinlock in TX cancel, failure to propagate
RX/TX stop timeouts, teardown vs IRQ callback races, and active-device
remove resource cleanup are still unresolved. The new lock protects
process-side adapter lifetime, not asynchronous hardware/IRQ access.
Do not enable PCI module alias autoload or grant browser sandbox
access to raw device IO. Hardware validation is not yet possible.

## Userspace preflight
The existing pinned dbason source includes libcrystalhd 3.6, plus
unmodified firmware binaries. Compile and inspect the library against
LibreELEC's C++ sysroot in the standalone U504 build, check the exported
Dts APIs, and record SHA256 of the Git-verified firmware. Preserve the
Broadcom redistribution notice in libcrystalhd_fwcmds.cpp if firmware is
ever packaged. No files are installed by the compile-only workflow.
FFmpeg's historical CrystalHD implementation from the 6.x era is a
possible porting reference; the active LE recipe is FFmpeg 9.0.3.
A restored decoder and actual Kodi selection are separate implementation
work. The R300 GL driver does not implement CrystalHD decode.

## Validation / commands
Run `bash scripts/ion-crystalhd-preflight` on the build host with the
prepared kernel; do not run it concurrently with make system.
Local U504 patch application, shell syntax and PCI fixture detection
tests passed. The fixture tests unrelated PCI devices, both IDs,
bound/unbound state, multiple cards, removal and the disabled state.
Actual U504 target kernel/userspace compilation and on-device decoding
are pending. The U503 image build wrapper additionally tests and verifies
the U504 detector/rule/service hashes within SYSTEM if run later.
No changes to the previously accepted graphics profile, kernel config,
FFmpeg/Kodi packages, storage, or 6.6 reference.
