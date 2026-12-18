#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Run from the repository; no image build, module load or GPU modification.
set -eu
# Capture both stdout and stderr in a uniquely numbered Downloads log.
# Re-exec once with tee; PIPESTATUS is unavailable in POSIX sh, so write
# the child exit status to a separate file and propagate it.
if [ "${ION_HADES_TEST_LOGGED:-0}" != 1 ]; then
  logdir="${HOME:?}/Downloads"
  mkdir -p "$logdir"
  log="$logdir/U152-Hades-Startup-$(date +%Y%m%d-%H%M%S)-$.log"
  status_file=$(mktemp)
  trap 'rm -f "$status_file"' EXIT HUP INT TERM
  (
    ION_HADES_TEST_LOGGED=1 sh "$0"
    printf '%s\\n' "$?" > "$status_file"
  ) 2>&1 | tee "$log"
  status=$(cat "$status_file" 2>/dev/null || echo 1)
  printf 'LOG: %s\\n' "$log"
  exit "$status"
fi
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
cd "$repo"
for script in \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/hades-nvidia-family \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-boot-family \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-boot-policy \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-legacy-load \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-open-load \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-open-session \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/xorg-select \
  packages/sysutils/busybox/scripts/kernel-overlays-setup \
  packages/x11/xserver/xorg-server/scripts/xorg-configure \
  docs/ion-legacy/tests/test-hades-nvidia-family.sh \
  docs/ion-legacy/tests/test-nvidia-boot-family-no-nvidia.sh \
  docs/ion-legacy/tests/test-nvidia-open-x11-session.sh
do
  sh -n "$script"
  printf 'SYNTAX_PASS %s\n' "$script"
done
for test in \
  docs/ion-legacy/tests/test-hades-nvidia-family.sh \
  docs/ion-legacy/tests/test-nvidia-boot-family-no-nvidia.sh \
  docs/ion-legacy/tests/test-nvidia-open-x11-session.sh
do
  sh "$test"
  printf 'FIXTURE_PASS %s\n' "$test"
done
printf 'HADES_STARTUP_REGRESSIONS=PASS\n'
