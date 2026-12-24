# U485 — fixed private Universal build and inventory gate

Date: 2026-12-22. Scope: ion-legacy-kernel7 only; no GPU dispatch,
package, kernel, bootloader, or reference-branch changes.

## U483 failure and U484 correction

U483 used the R300 and objtool flags but omitted
`ION_K7_NVIDIA580_TEST=1`. The build completed (390/390), yet the
explicitly opted-in proprietary 580 package from the accepted U470 profile
was absent. SYSTEM shrank to 676.84 MiB. This was an invocation regression,
not a deletion of the NVIDIA package from source.

U484 restored the missing flag alongside the other two. Its supplied log
shows both `mesa-r300-legacy` and `ion-nvidia-580-proprietary-test`
installed, 391/391 steps complete, seven starter integrity checks and
permission audit passed; SYSTEM is 761.45 MiB. The corrected artifact is
`LibreELEC-ION-legacy.x86_64-13.0-devel-20261222213139-80b0115.system`.
The corresponding .kernel exists. Reference U470:
`LibreELEC-ION-legacy.x86_64-13.0-devel-20261222121156-fe648d6.system`
(reported rounded size 758 MiB). U483 must not replace the accepted pair.

Input log SHA256:
- U483: `b19de2fa7d7c0d9432e25f7cf3e1bc73064204a884b243d6497d5acadb65d595`
- U484: `106270c5352290c9b6c5558a261194787c7493dcf743e24068a88eb0ef7ec47d`

## Canonical incremental build

From the repository on the build host, with no other build running:

```sh
git pull --ff-only origin ion-legacy-kernel7
bash scripts/ion-universal-build
```

The versioned wrapper fixes all three experimental flags, selects
Generic/ION-legacy/x86_64, refuses a tracked dirty or unsynchronized
branch, invokes only `make system`, requires exactly one fresh matching
SYSTEM and its corresponding KERNEL, and automatically creates a unique
log in ~/Downloads. It neither cleans the tree nor accesses the USB
device. The ordinary opt-in build policy and hardware selectors remain
unchanged. The full-image command in README remains an explicit separate
private build, not a bypass of the inventory gate for upgrades.

The default reference is the exact accepted U470 SYSTEM in target/.
Preserve it and its KERNEL for rollback. If the reference has been moved,
use `--reference /path/to/accepted.system` with that exact file (or a
subsequently hardware-accepted full profile, not a failed/test image).
The reference must contain all four proprietary 580 modules, marker and
checksum manifest.

To audit the existing U484 artifacts without recompiling:

```sh
bash scripts/ion-universal-build --verify-only \
  target/LibreELEC-ION-legacy.x86_64-13.0-devel-20261222213139-80b0115.system
```

The gate uses installed unsquashfs (or the existing toolchain's copy)
and Python 3, not root or extraction to the stick. It lists both
SquashFS files with numeric ownership, blocks any removed paths, changed
permissions/ownership/symlink targets, files unexpectedly becoming empty,
and missing/non-resolving required NVIDIA/R300 payload files. All additions
and regular-file size changes are logged, and artifact SHA256 sums are
recorded on pass. Intentional removal or replacement of a baseline path
requires explicit review and a versioned gate change; there is no silent
ignore list. Explicit versioned driver paths must be updated if a future
kernel/Mesa/NVIDIA upgrade changes them.

This is an inventory gate, not a byte-for-byte comparison of every
shared file or a hardware test. Existing content changes of equal size
are not detected; changes in file size are logged for review. The paired
KERNEL is checked for presence and hashed, not boot-tested. A passing gate
does not establish Kodi playback or driver stability. The U484 real
artifact audit must run on the build host before USB update.

## Verification

`python3 tests/test-ion-universal-build.py`: 11 simulated tests pass,
including omitted NVIDIA, missing R300 or unrelated component, wrong
reference, dangling link/owner change, incomplete listing, ordinary size
change, successful build/verify-only, rejected incomplete SYSTEM and
rejected failed make. The tests simulate the builder and unsquashfs
listing; parser format was checked against squashfs-tools'
`print_filename`/numeric listing implementation. Actual U470/U484
SquashFS comparison passed as recorded below; hardware regression is pending.

## Real artifact inventory acceptance — 2026-12-22 21:39 CET

The maintainer ran the new wrapper in verify-only mode on the exact U470
and U484 artifacts. Git fast-forward to `c9fbdce0d7` is confirmed by the
outer log. Both SquashFS listings were read successfully:

| Check | Result |
| --- | --- |
| U470 reference paths | 20,212 |
| U484 candidate paths | 20,230 |
| Added paths | 18 (private R300 payload only) |
| Shared files with changed sizes | 3 (gpu-session-exec, xorg-busid-config, xorg-select) |
| Removed paths or blocking mode/owner/symlink/empty-file discrepancies | 0 |
| NVIDIA_580_AND_R300_PAYLOAD | PASS |
| UNIVERSAL_SYSTEM_INVENTORY | PASS |
| UNIVERSAL_BUILD_GATE | PASS |
| HARDWARE_VALIDATION | PENDING |

Sizes and recorded SHA256:
- U470 SYSTEM: 794472448 bytes, `c55be2eecfda0af37e5fec91a24e941a8e581ad658d9aec9eb622493c0543de7`
- U484 SYSTEM: 798441472 bytes, `2660f94ea58f09f0f1a1fc9f3d5f9d4eaa060c00d16085f363a29f7940cecf9d`
- U484 KERNEL: 31766016 bytes, `a77063b6306ae7a9f4983fc7c0dea5fcd9d501c3cd55ef2b3b4454670943e9fb`

Verification logs SHA256:
- U485-Systemvergleich-20261222-213948.log: `dc7e5013348c2a2e224192ae62df92733bce5e7a1727c5daa0a1bc4a90f111b3`
- ION-Universal-20261222-213948-XTnLdM.log: `5242f8748188fd64bb43afbf2cc90aaae58480c2a35f40c02f3fa8c871d415f3`

U484 is eligible for a controlled hardware test with rollback to the
U470 pair; no claim of byte-identical shared content or runtime success.
This follow-up is documentation only; the tested artifacts remain at
`80b0115` and do not require a rebuild.
