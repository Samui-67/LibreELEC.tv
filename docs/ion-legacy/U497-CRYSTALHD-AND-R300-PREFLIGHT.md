# U497/U498 — Gateway hardware acceleration preflight (2026-12-23)

Status: **compile/diagnostic candidate only**, not enabled in the image.
U484 (80b0115) remains the working baseline. Do not change the default
drivers, build profile, Flatpak sessions, boot settings or kernel 6.6 branch.

## Evidence and scope

- Gateway LT3108c: AMD Athlon X2 L310, ATI RS690M/Xpress X1270
  (1002:791f), X11 Mesa 25.1.9 private R300 path, native 1366x768.
- BCM70015 (14e4:1615) enumerated but unbound. No decoder device yet.
- USB Wi-Fi improved from 12 to 480 Mbit/s; user reports TV no longer
  buffers, but browser video still stutters. Flatpak VacuumTube used
  Mesa 26.2.8; VA-API initialization failed. Loaded libraries do not
  establish whether OpenGL rendering was hardware accelerated.
- CrystalHD can potentially offload supported H.264, MPEG-2 and VC-1
  streams. It does not decode VP9, AV1 or HEVC. An available kernel
  module alone will not accelerate current Kodi/FFmpeg or browsers.

## U497: reproducible driver compile

Source: https://github.com/dbason/crystalhd/tree/af931d9ae5a63adfefe398defb99f225ae181c24
API compatibility starting point: xddxdd/nur-packages,
pkgs/kernel-modules/crystalhd/fix.patch, blob
0f7e814ff4d4c152d5b53783fbc55db2661994ff; original driver license and
copyright notices remain unchanged. Kernel API reference: Linux commit
292ac9b693fa0ccb541abb54c60a8507507ce364 (mm.h, pci.h).

The attached patch incorporates DMA API/class creation/Kbuild adaptations,
uses pin_user_pages and matching unpin after DMA unmapping, corrects the
wrong PCI object freed on a probe error, and removes invalid init/exit
annotations from persistent callbacks. Driver-only legacy -Werror is
removed, not global kernel checking.

Run on the Ninyu build host with the already prepared U484 kernel tree:

    cd /mnt/Kernel-7-Devel/LibreELEC.tv
    git pull --ff-only origin ion-legacy-kernel7
    bash scripts/ion-crystalhd-preflight

The script verifies the exact source revision, applies the patch to an
isolated directory, invokes external-module Kbuild and checks the resulting
module alias and vermagic. It does not run make system, install firmware,
load the module, alter the stick, or enable autoload. Logs are in Downloads.

Validation so far: patch applies to an independently reconstructed fixture
of the five affected upstream files; git diff --check and shell syntax
checks pass. **Actual Kbuild against the user's kernel is pending.**
Even a successful compilation does not establish driver safety. Review
IRQ ordering, single-adapter lifecycle, failure unwind, character-device
lifetime, DMA scatterlist handling and pin lifetime before any load.
Then verify firmware provenance, decoder library and standalone H.264
playback before evaluating an FFmpeg/Kodi integration. No host firmware or
module is installed by this preflight.

## U498: Flatpak R300 evidence

Existing flatpak-gl-policy selects the default Mesa extension for AMD/Intel;
NVIDIA selects a version-specific proprietary extension. It intentionally
does not inject native libraries into a sandbox. Keep that policy for working
hardware. The native Mesa 25.1.9 R300 DRI2 path and the Flatpak GL stack are
separate. Determine installed runtime versions, extension metadata and
actually loaded libraries before building an isolated runtime-specific
R300 extension. Do not copy native LibreELEC libraries into Flatpak or
globally force software rendering. A supported Mesa GL extension would
accelerate rendering, not create CrystalHD video decoding.

Start VacuumTube video on the Gateway, then from Ninyu:

    bash scripts/ion-r300-flatpak-probe <IP address of the test PC>

This read-only SSH probe saves a U498 log in Downloads. The remaining
acceptance criteria are actual per-application renderer and decoder
evidence, smooth video, correct audio/session restoration and regression
tests on ION, GTX, Intel and Ryzen.

Only after validation should image changes be made using the existing
universal build/inventory gate. Keep the 580, R300 and objtool profile flags.

## Separate experimental candidate

Samsung GT-P5200: Intel Atom Z2560 is a 32-bit target with PowerVR GPU.
It cannot boot the current universal x86_64 image. A separate boot/kernel,
display/GPU, audio, touch and storage feasibility assessment is necessary;
no tablet flash or Android removal is authorized by this preflight.
