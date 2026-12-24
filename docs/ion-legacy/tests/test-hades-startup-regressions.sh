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
  log=$(mktemp "$logdir/U152-Hades-Startup-$(date +%Y%m%d-%H%M%S)-XXXXXXXX.log")
  status_file=$(mktemp)
  trap 'rm -f "$status_file"' EXIT
  trap 'exit 1' HUP INT TERM
  if (
    if ION_HADES_TEST_LOGGED=1 sh "$0"; then
      child_status=0
    else
      child_status=$?
    fi
    printf '%s\n' "$child_status" > "$status_file"
    printf 'TEST_EXIT=%s\n' "$child_status"
  ) 2>&1 | tee "$log"; then
    tee_status=0
  else
    tee_status=$?
  fi
  status=$(cat "$status_file" 2>/dev/null || true)
  case "$status" in
    ''|*[!0-9]*) status=125 ;;
  esac
  # Record the logger's own exit status and propagate a logging failure too.
  if ! printf 'TEE_EXIT=%s\nLOG: %s\n' "$tee_status" "$log" >> "$log"; then
    [ "$tee_status" -ne 0 ] || tee_status=1
  fi
  printf 'TEE_EXIT=%s\nLOG: %s\n' "$tee_status" "$log"
  [ "$status" -eq 0 ] || exit "$status"
  exit "$tee_status"
fi
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
cd "$repo"
for script in \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/hades-nvidia-family \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/hades-stack-prepare \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/hades-stack-activate \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-boot-family \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-boot-policy \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-580-modules \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-legacy-load \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-open-load \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/nvidia-open-session \
  projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/xorg-select \
  packages/sysutils/busybox/scripts/kernel-overlays-setup \
  packages/x11/xserver/xorg-server/scripts/xorg-configure \
  docs/ion-legacy/tests/test-hades-nvidia-family.sh \
  docs/ion-legacy/tests/test-nvidia-boot-family-no-nvidia.sh \
  docs/ion-legacy/tests/test-nvidia-open-x11-session.sh \
  docs/ion-legacy/tests/test-hades-stack-prepare.sh \
  docs/ion-legacy/tests/test-hades-stack-activate.sh
do
  sh -n "$script"
  printf 'SYNTAX_PASS %s\n' "$script"
done
for test in \
  docs/ion-legacy/tests/test-hades-nvidia-family.sh \
  docs/ion-legacy/tests/test-nvidia-boot-family-no-nvidia.sh \
  docs/ion-legacy/tests/test-nvidia-open-x11-session.sh \
  docs/ion-legacy/tests/test-hades-stack-prepare.sh \
  docs/ion-legacy/tests/test-hades-stack-activate.sh
do
  sh "$test"
  printf 'FIXTURE_PASS %s\n' "$test"
done
python3 docs/ion-legacy/tests/test-xorg-select-restart.py
printf 'FIXTURE_PASS docs/ion-legacy/tests/test-xorg-select-restart.py\n'
python3 docs/ion-legacy/tests/test-hades-xorg-links.py
printf 'FIXTURE_PASS docs/ion-legacy/tests/test-hades-xorg-links.py\n'
python3 docs/ion-legacy/tests/test-nvidia-580-proprietary-test.py
printf 'HADES_STARTUP_REGRESSIONS=PASS\n'
