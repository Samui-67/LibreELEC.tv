#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Test only the U501 ref; do not start an application, alter overrides or update runtimes.
set -eu
d=$1
export PATH="/storage/.kodi/addons/tools.flatpak/bin:$PATH"
export FLATPAK_SYSTEM_DIR=/storage/flatpak
id=org.freedesktop.Platform.GL.ion-r300-dri2
export FLATPAK_GL_DRIVERS=ion-r300-dri2
prefix=/usr/lib/x86_64-linux-gnu/GL/ion-r300-dri2
echo '=== U502 HARDWARE GATE ==='
uname -a
cat /run/libreelec/ion-gpu-stack
test "$(cat /sys/bus/pci/devices/0000:01:05.0/vendor)" = 0x1002
test "$(cat /sys/bus/pci/devices/0000:01:05.0/device)" = 0x791f
test "$(basename "$(readlink /sys/bus/pci/devices/0000:01:05.0/driver)")" = radeon
grep -q 'amd-mesa' /run/libreelec/ion-gpu-stack
systemctl is-active --quiet kodi.service || { echo 'Return to Kodi before testing.'; exit 1; }
for unit in kodi-run-external ion-chrome-private ion-firefox-private ion-vacuumtube-private ion-retroarch-private; do
  if systemctl is-active --quiet "$unit.service"; then echo "Close active $unit first."; exit 1; fi
done
command -v flatpak
flatpak --version
flatpak --gl-drivers
printf '=== SHA256 ===\n'
cd "$d"
cat <<'HASHES' | sha256sum -c
2c2f06f983489575bf11356f425471099429b2ccf3bf3c057dbd9934f6dc33c3  U501-ion-r300-dri2-26.08.flatpak
95885f4ca18940da8c75a471be34e5bf8e355a4d5ade0f99eecbd5c1bdf4f649  U501-ion-r300-dri2-25.08.flatpak
HASHES
pid=$(pidof kodi.bin | awk '{print $1}')
test -n "$pid"
display=$(tr '\000' '\n' < "/proc/$pid/environ" | sed -n 's/^DISPLAY=//p' | head -1)
auth=$(tr '\000' '\n' < "/proc/$pid/environ" | sed -n 's/^XAUTHORITY=//p' | head -1)
export DISPLAY="${display:-:0}"
if [ -n "$auth" ]; then export XAUTHORITY="$auth"; fi
echo "DISPLAY=$DISPLAY"
flatpak list --system --columns=ref | sort > "$d/before"
added=''
cleanup() {
  result=$?
  trap - EXIT
  for ref in $added; do
    if flatpak info --system "$ref" >/dev/null 2>&1; then
      flatpak uninstall --system --noninteractive -y --no-related --runtime "$ref" || result=1
    fi
  done
  flatpak list --system --columns=ref | sort > "$d/after" || result=1
  if cmp -s "$d/before" "$d/after"; then echo 'FLATPAK_REF_RESTORE=PASS'; else
    echo 'FLATPAK_REF_RESTORE=FAIL'
    diff -u "$d/before" "$d/after" || true
    result=1
  fi
  exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
for branch in 26.08 25.08; do
  runtime="org.freedesktop.Platform/x86_64/$branch"
  case "$branch" in
    26.08) expected_runtime=55c0997eecae4eeeb6701b6f95c830388eee17280bb4d9e48f5e50368200188b
           expected_ext=0f8b6367fc430d2022615f643fef3368b939d52238034b0b638f21e69140b167 ;;
    25.08) expected_runtime=a567a7c84ac71e89f5a42ccfb49b9c9ba82290878b91f76de4d70206e55d283b
           expected_ext=5d6220549804eac5a7f830f042b17c401c2d9c5eb806dbfbfdcb9ce5d87338e5 ;;
  esac
  ref="$id/x86_64/$branch"
  actual=$(flatpak info --system --show-commit "$runtime")
  echo "$runtime COMMIT=$actual"
  test "$actual" = "$expected_runtime" || { echo 'Runtime differs from U501 build; stop.'; exit 1; }
  if flatpak info --system "$ref" >/dev/null 2>&1; then
    echo "Existing ref $ref; will not replace or remove."
  else
    added="$added $ref"
    flatpak install --system --noninteractive -y --no-deps --no-related --bundle "$d/U501-ion-r300-dri2-$branch.flatpak"
  fi
  actual=$(flatpak info --system --show-commit "$ref")
  echo "$ref COMMIT=$actual"
  test "$actual" = "$expected_ext"
done
failed=0
for runtime in org.freedesktop.Platform/x86_64/26.08 org.freedesktop.Platform/x86_64/25.08 org.kde.Platform/x86_64/6.11; do
  echo "=== RUNTIME $runtime ==="
  if ! flatpak info --system "$runtime" >/dev/null 2>&1; then
    echo "PROBE=$runtime MISSING"; failed=1; continue
  fi
  out="$d/probe"
  if timeout 45 flatpak run --system --socket=x11 --device=dri --command=sh \
      --env=LIBGL_DRI3_DISABLE=1 --env=LIBGL_DEBUG=verbose \
      --env=__GLX_VENDOR_LIBRARY_NAME=mesa "$runtime" -eu -c '
        p=/usr/lib/x86_64-linux-gnu/GL/ion-r300-dri2
        grep -E "^(runtime|runtime-extensions)=" /.flatpak-info || true
        test -x "$p/bin/ion-r300-glx-probe"
        export LD_LIBRARY_PATH="$p/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
        export LIBGL_DRIVERS_PATH="$p/lib/dri"
        exec "$p/bin/ion-r300-glx-probe"
      ' > "$out" 2>&1; then
    cat "$out"
    if grep -q '^DRI2=1 ' "$out" &&
       grep -q '^Direct rendering: yes$' "$out" &&
       grep -Ei '^GL_RENDERER=.*(RS690|Radeon|R300|Xpress|ATI)' "$out" >/dev/null &&
       ! grep -Ei '^GL_RENDERER=.*(llvmpipe|softpipe|swrast|software)' "$out" >/dev/null &&
       grep -q '^GL_VERSION=.*Mesa 25\.1\.9' "$out" &&
       grep -q '^GL_ERROR=0x0$' "$out"; then
      echo "PROBE=$runtime PASS"
    else
      echo "PROBE=$runtime FAIL (not confirmed hardware rendering)"
      failed=1
    fi
  else
    cat "$out"
    echo "PROBE=$runtime FAIL (command)"
    failed=1
  fi
done
echo '=== KODI STATUS ==='
systemctl is-active kodi.service
test "$failed" = 0
echo 'U502_GLX_PROBES=PASS (not video decode or actual app playback)'
