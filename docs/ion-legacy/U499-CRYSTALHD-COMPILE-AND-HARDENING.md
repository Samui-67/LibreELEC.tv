# U497 result / U499 hardening candidate (2026-12-23)

U497 compile-only passed on Ninyu, Linux 7.4.0-rc6, source
c02d868d3072954b233e12d662187d302a26038f. Both U497-Start and
U497-CrystalHD logs agree. PCI aliases include 14e4:1615 and 14e4:1612;
vermagic 7.4.0-rc6 SMP preempt mod_unload; module SHA256
012b9d179469a2d28cf13f87fcdab30ac46be517a5789e0e1e59a8fd6e35c27e.
Kbuild/objtool/MODPOST completed, with missing-prototype compiler warnings
but no objtool/modpost warning found. No device was bound or module installed.

## U499 candidate

Additional source review found that DMA scatterlist merging can invalidate
the driver's page-index-based Y/UV split. Preserve individual mappings,
check user buffers and descriptor bounds, unwind partial mappings before
releasing pinned pages, and correct the UV descriptor address. RX must have
DWORD-aligned sizes/offsets; TX uses its existing coherent tail buffer.
Correct allocator mismatch, failed char-device and BAR allocation unwind.
Initialize software command state and DMA capabilities before IRQ/device
publication, avoid a start/free cycle during PCI probe, and reject a second
adapter in the existing single-adapter design. Raw ioctl/open requires
CAP_SYS_RAWIO. These are isolated driver changes, not SYSTEM changes.

Run the same preflight (now applies U497 followed by U499).
Patch validation and shell syntax checked locally; U499 actual build pending.

This is still **not approved for loading**. The inherited open/close/remove
and IRQ concurrency, stale file handles, active DMA cancellation/timeout
and suspend paths need further review. No claims of safe playback,
firmware initialization, browser acceleration or device binding. The
working U484 image, other drivers and 6.6 branch remain unchanged.
