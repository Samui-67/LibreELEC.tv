# U370 — NVIDIA 580 proprietary compile-only preflight

Date: 2026-12-20. Kernel7 only. Baseline: U369
(`53cd3e7fd47576eb3f5d9591b1f3c8fe2d7e0447`).

## Purpose and provenance

U364/U367b on GTX 750 Ti (GM107, 10de:1380) show working Nouveau/Xorg
initialization but no physical display output and no VA-API decode profiles.
U369 identified the same-version proprietary NVIDIA path for Maxwell,
Pascal and Volta. Refer to U369 for the Intel, AMD and other GPU gaps.

Existing [LibreELEC proprietary NVIDIA package](https://github.com/LibreELEC/LibreELEC.tv/blob/master/packages/x11/driver/xf86-video-nvidia/package.mk)
uses the `kernel/` tree of NVIDIA's .run. The
[Hades same-version recipe](https://github.com/hadesdevls/LibreELEC-Hades/blob/7ec96f132bbe886883edcd80c178c5222bf28e5e/packages/graphics/nvidia-legacy/package.mk)
uses a source-built NVKMS core with the proprietary RM core unchanged.
U370 reuses that approach, the existing ion-nvidia-580-open package
(580.196.11, pinned sources), and its kernel-7.4 DRM and mitigation changes.
No new kernel patch is introduced. Hades uses different integration and
kernel conditions; U370 is not a proven build of its recipe.

## Scope and safeguards

The new device-local package ion-nvidia-580-proprietary-preflight is
explicitly invoked only. No options, boot policy, existing driver packages,
Xorg, Kodi, firmware, kernel config or image dependency lists are altered.
The package installs nothing into the image; no modules are loaded.

The NVIDIA archive is pinned to the same SHA256 as the existing LibreELEC
and ION 580 userspace recipes. Before changes, check the exact open-source
archive hash, byte identity of the two relevant DRM source files and shared
KAPI headers, and verify the source-built NVKMS output location. Transfer
only the two already-patched DRM files and the NVKMS object. The proprietary
RM object and DRM license declaration are preserved. No binary distribution
is performed; vendor licensing remains applicable to any local build.

Build only the four Hades modules using the kernel's target toolchain.
Require the existing kernel configuration and release, do not propagate
the 340 objtool opt-in, reject objtool/modpost warnings and audit output
module metadata, hashes and unresolved/GPL-only imports. The guards are
not a proof of successful or complete objtool analysis: review the verbose
real build log, including how the closed RM object is handled. Do not copy
an unverified .ko into SYSTEM or weaken kernel mitigations or licenses.

## Validation performed

Host log U370-host-20261220-174359.log (exit 0):

- Bash syntax check: PASS.
- Synthetic archive: matching source transfer, unchanged RM/license file,
  reject nonmatching source before changes, reject untrusted NVKMS link.
- Synthetic ELF module metadata/import test using host cc/nm/readelf:
  valid fixture accepted; wrong license, wrong version, missing module,
  missing symbol and GPL-only import from NVIDIA-licensed module rejected.
- SHELL_AND_FIXTURE_TESTS=PASS. All four unittest cases passed.

The fixtures contain no NVIDIA objects and do not test compilation with
the real kernel, modpost, hardware, driver activation or video output.
The actual source archive, compiler and kernel build are not available
in the current execution workspace. Real kernel build is still pending.

## Explicit local compile-only test

From a clean, synchronized checkout of ion-legacy-kernel7, run:

```bash
set -o pipefail
LOG="$HOME/Downloads/U370-NVIDIA580-$(date +%Y%m%d-%H%M%S).log"
(
  set -e
  test "$(git branch --show-current)" = ion-legacy-kernel7
  test -z "$(git status --porcelain)"
  git rev-parse HEAD
  PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64 \
    scripts/build ion-nvidia-580-proprietary-preflight
) 2>&1 | tee "$LOG"
rc=${PIPESTATUS[0]}
echo "EXIT_CODE=$rc LOG=$LOG" | tee -a "$LOG"
```

The separate kernel module compilation may fail, notably at the closed
RM/objtool boundary. Hold automatic selection and image integration until
the real build is reviewed. If preparation has modified the extracted
source and the build fails, clean/re-extract only this candidate's package
using LibreELEC's normal package clean process after preserving the log.
Do not delete existing images, the working repository or other build
directories. No hardware reboot is required for this compile-only step.
