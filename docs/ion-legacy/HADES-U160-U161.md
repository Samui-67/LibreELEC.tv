# U160 build result and U161 boot splash (18 December 2026)

Scope: ion-legacy-kernel7 only. U160 (source 7ce5f0e3194b2b3a65701d90174c261d8cbb4a2c) was built successfully on the Firebat; the local checkout and GitHub were identical before the build. U160-Hades-Universal-Image-20261218-201125-rqgeT0t3.log: BUILD_AND_SYSTEM_PREFLIGHT=PASS, RUN_EXIT=0 TEE_EXIT=0. All four actual SYSTEM stack preparation checks passed; the six changed production scripts were present byte-for-byte; the 340 base/private module copies matched.

| Artifact | SHA-256 |
| --- | --- |
| LibreELEC-ION-legacy.x86_64-13.0-devel-20261218201144-7ce5f0e.img.gz | 942e1874162e5e04e4f15744dd0d554f3d0d6d4265777a87dac43f38adc88ccb |
| .kernel (same stem) | adac18d241745441920dba9e4dea3547b5d087ee27c1f69fc35918b8e4615ade |
| .system (same stem) | d8ae246be2179fe02639b7d19bb36d9e58cff43f5cd682c14071d33fb7e8dae7 |

U160 contained GBM libraries and public GLES v1/v2 aliases to 340.108; no active GBM display path or application failure was demonstrated by the inventory. modinfo was unavailable. Hardware tests remain open. No USB media was written by U160.

## U161: evidence and change

The published splash-boot.png is 1920 × 1080 (PNG IHDR verified). The previous portable BIOS entry used vga=0x318 (1024x768) and the ION splash config preserved the framebuffer. EFI syslinux requested 1920x1080, but GRUB's Run entry had no explicit graphics payload. A PNG's dimensions do not determine the firmware framebuffer.

Source change 86d0f98fffc946ffde703d6b0cd724b3371ce57b: ION options request the best GOP modes via video=efifb:auto; scripts/mkimage and installer provide explicit 1920x1080 and no-EFI-request recovery entries, preserve the normal tested BIOS VBE mode and vga=ask mode discovery. ION GRUB portable/installed entries prefer 1920x1080, then 1280x720, then auto; safe entry clears gfxpayload. Installed ION boot prompt has a three-second timeout to make recovery selectable. Non-ION boot semantics unchanged. No post-handoff forced framebuffer resize. ION splash.conf enables a kernel-log record of actual geometry, fb driver, image path and renderer exit status in the early initramfs splash function.

References: [Linux VBE modes](https://docs.kernel.org/admin-guide/svga.html), [Linux EFI GOP implementation](https://github.com/torvalds/linux/blob/master/drivers/firmware/efi/libstub/gop.c), [GRUB gfxpayload](https://www.gnu.org/software/grub/manual/grub/html_node/gfxpayload.html). The Hades reference was consulted; retain LibreELEC's existing bootloader and ION safety path rather than importing a different bootloader.

Test log U161-Bootsplash-Modes-20261218-201945-Cwun9TZr.log: real configuration-generation sections run in isolated directories for ION and Generic, boot audit function exercised with simulated 1920x1080 and 1024x768 plus draw failure; RUN_EXIT=0 TEE_EXIT=0. Earlier fixture failed because dash does not permit a hyphen in a function name; fixed with a stub executable. Source tests are not real firmware tests.

Next: build incremental U161 and inspect actual image's boot configuration; boot the same USB on ION/Ryzen. For BIOS ION, use the existing run-video entry and scan the supported VBE modes; do not hardcode a guessed Full HD mode ID. Capture ION_BOOT_SPLASH from dmesg before claiming the first screen is HD. If BIOS offers no wide HD mode, the firmware framebuffer limits the first splash. Test Kodi/Flatpaks separately. Keep U160 and protected 6.6 and Nouveau references unchanged.
