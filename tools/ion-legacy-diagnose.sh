#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only

usage() {
  cat <<'USAGE'
Usage: ion-legacy-diagnose.sh [--playback-only] [--kodi-log PATH]
       ion-legacy-diagnose.sh --gpu-only

Write a read-only diagnostic report to stdout. Run once before playback and
once after playing each identified test clip. Save stdout separately if needed.
DISPLAY and XAUTHORITY are inherited. DISPLAY defaults to :0 on LibreELEC.
The Kodi log defaults to /storage/.kodi/temp/kodi.log. Review log excerpts
before sharing the report. --playback-only skips boot and API probes.
--gpu-only reports display and per-render-node video API capabilities.
USAGE
}

kodi_log=/storage/.kodi/temp/kodi.log
report_mode=full
case "$#:${1-}" in
  0:)
    ;;
  1:--help|1:-h)
    usage
    exit 0
    ;;
  1:--gpu-only)
    report_mode=gpu
    shift
    ;;
  1:--playback-only|3:--playback-only)
    report_mode=playback
    shift
    ;;
esac
case "$#:${1-}" in
  0:)
    ;;
  2:--kodi-log)
    kodi_log=$2
    [ -n "$kodi_log" ] && shift 2
    ;;
esac
if [ "$#" -ne 0 ]; then
  usage >&2
  exit 2
fi

LC_ALL=C
DISPLAY=${DISPLAY:-:0}
MESA_SHADER_CACHE_DISABLE=true
__GL_SHADER_DISK_CACHE=0
export LC_ALL DISPLAY MESA_SHADER_CACHE_DISABLE __GL_SHADER_DISK_CACHE

section() {
  printf '\n=== %s ===\n' "$1"
}

run_probe() {
  if command -v timeout >/dev/null 2>&1; then
    timeout 6 "$@"
  else
    "$@"
  fi
}

# Omit credential-bearing lines before writing diagnostic output.
redact() {
  awk '
    {
      line = tolower($0)
      if (line ~ /-----begin .*private key-----/) key = 1
      if (key) {
        if (line ~ /-----end .*private key-----/) key = 0
        next
      }
      if (line ~ /(password|passwd|passphrase|authorization|token|bearer[[:space:]]|secret|api[_ -]?key|cookie|:\/\/[^\/[:space:]@]+@)/) {
        print "[credential-bearing line omitted]"
        next
      }
      if (length($0) >= 48 && $0 ~ /^[[:space:]]*[A-Za-z0-9+\/=]+[[:space:]]*$/) next
      print substr($0, 1, 2000)
    }
  '
}

probe() {
  printf '\n$ %s\n' "$*"
  if ! command -v "$1" >/dev/null 2>&1; then
    printf 'MISSING TOOL: %s\n' "$1"
    return
  fi

  { run_probe "$@" 2>&1; printf 'Probe exit status: %s\n' "$?"; } | redact
}

cpu_report() {
  section 'CPU frequency and load'
  probe date -u '+%Y-%m-%dT%H:%M:%SZ'
  probe cat /proc/loadavg
  grep -E '^cpu MHz[[:space:]]*:' /proc/cpuinfo
  for policy in /sys/devices/system/cpu/cpufreq/policy*; do
    [ -d "$policy" ] || continue
    for key in affected_cpus scaling_driver scaling_governor scaling_cur_freq scaling_min_freq \
               scaling_max_freq cpuinfo_max_freq cpuinfo_cur_freq bios_limit stats/time_in_state; do
      [ -r "$policy/$key" ] && probe cat "$policy/$key"
    done
  done
  for count in /sys/devices/system/cpu/cpu*/thermal_throttle/*_throttle_count; do
    [ -r "$count" ] && probe cat "$count"
  done
}

playback_report() {
  section 'Kodi log markers from actual playback'
  printf 'Kodi log: %s\n' "$kodi_log"
  if [ -f "$kodi_log" ] && [ -r "$kodi_log" ]; then
    if ! tail -n 5000 < "$kodi_log" | redact |
        grep -Ei 'VDPAU|VAAPI|deinterlac|FFmpeg.*hwaccel|video decoder|fallback|dropped frames|CAESinkALSA|GL_(VENDOR|RENDERER|VERSION)' |
        tail -n 120 | grep .; then
      printf 'No matching Kodi log markers. Enable debug logging and replay the clip.\n'
    fi
  else
    printf 'Kodi log absent or unreadable. Supply --kodi-log PATH if needed.\n'
  fi

  section 'Flatpak handoff and recovery from the current boot'
  probe systemctl show kodi-run-external.service ion-external-recovery.service -p Id -p ActiveState -p SubState -p Result -p ExecMainStatus
  probe journalctl -b -u kodi-run-external.service -u ion-external-recovery.service --no-pager -n 100

  section 'Active ALSA playback parameters'
  for params in /proc/asound/card*/pcm*p/sub*/hw_params; do
    [ -r "$params" ] || continue
    probe cat "$params"
    if grep -q '^format:' "$params"; then
      probe cat "${params%/*}/status"
    fi
  done
  cpu_report

  section 'Playback acceptance'
  printf '%s\n' \
    'GL renderer and API queries establish driver state and advertised capabilities.' \
    'Match Kodi timestamps to the clip. Initialization and historical log entries do not prove playback.' \
    'For each clip, record the active Kodi decoder and deinterlacer, frame counters,' \
    'display refresh rate and any visual or audio errors. Check for software fallback.' \
    'Complete the actual playback tests on the ION before accepting a driver.'
}

# libva's native DRM backend selects the driver for the requested render node.
# Keep the normal X11 environment and global driver-selection policy unchanged.
probe_render_nodes() {
  sys_drm=${1:-/sys/class/drm}
  dev_dri=${2:-/dev/dri}
  found=0
  for entry in "$sys_drm"/renderD*; do
    [ -d "$entry" ] || continue
    name=${entry##*/}
    case ${name#renderD} in ''|*[!0-9]*) continue ;; esac
    node="$dev_dri/$name"
    [ -c "$node" ] || continue
    found=1
    pci=$(readlink -f "$entry/device" 2>/dev/null)
    driver=$(readlink "$entry/device/driver" 2>/dev/null)
    printf '\n%s device=%s driver=%s\n' "$node" "${pci##*/}" "${driver##*/}"
    if command -v timeout >/dev/null 2>&1; then
      (
        unset LIBVA_DRIVER_NAME LIBVA_DRIVERS_PATH LIBVA_DRI3_DISABLE
        probe vainfo --display drm --device "$node"
      )
    else
      printf '%s\n' 'SKIP: timeout not available for per-device probe.'
    fi
  done
  [ "$found" -ne 0 ] || printf '%s\n' 'No DRM render nodes; legacy X11 VDPAU may still work.'
}

# Optional isolated NVDEC VA-API probe; never override the default stack.
probe_nvidia_vaapi() {
  (
    sys=${1:-/sys}
    state=${2:-/run/libreelec/ion-gpu-stack}
    private=${3:-/usr/lib/ion-legacy/nvidia-vaapi}
    prefix=${4:-/usr/lib/ion-nvidia/580.196.11}
    dev_dri=${5:-/dev/dri}
    [ -r "$state" ] && [ -s "$private/nvidia_drv_video.so" ] || exit 0
    [ "$(cat "$sys/module/nvidia/version" 2>/dev/null)" = 580.196.11 ] || exit 0
    [ "$(cat "$sys/module/nvidia_drm/parameters/modeset" 2>/dev/null)" = Y ] || exit 0
    [ -s "$prefix/lib/libcuda.so.1" ] && [ -s "$prefix/lib/libnvcuvid.so.1" ] || exit 0
    bdf=$(awk -F '\t' '$1=="nvidia-open" && $3=="nvidia-580" && NF==4 {print $2}' "$state")
    printf '%s\n' "$bdf" | grep -Eq '^[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]$' || exit 0
    command -v timeout >/dev/null 2>&1 || exit 0
    for entry in "$sys/class/drm"/renderD*; do
      [ -d "$entry" ] || continue
      name=${entry##*/}
      case ${name#renderD} in ''|*[!0-9]*) continue ;; esac
      node="$dev_dri/$name"
      [ -c "$node" ] || continue
      pci=$(readlink -f "$entry/device" 2>/dev/null) || continue
      driver=$(readlink "$entry/device/driver" 2>/dev/null) || continue
      [ "${pci##*/}" = "$bdf" ] && [ "${driver##*/}" = nvidia ] || continue
      section 'Optional NVIDIA NVDEC VA-API direct backend'
      export LD_LIBRARY_PATH="$prefix/lib"
      export LIBVA_DRIVER_NAME=nvidia LIBVA_DRIVERS_PATH="$private" NVD_BACKEND=direct
      unset LIBVA_DRI3_DISABLE
      probe vainfo --display drm --device "$node"
      break
    done
  )
}

gpu_report() {
  section 'GPU and connector inventory'
  probe uname -smr
  probe lspci -nnk
  probe /usr/lib/ion-legacy/hardware-inventory
  probe /usr/lib/ion-legacy/display-edid status
  probe xrandr --query
  probe xrandr --listproviders
  section 'Active X11 renderer and video APIs'
  printf 'DISPLAY=%s VDPAU_DRIVER=%s LIBVA_DRIVER_NAME=%s\n' \
    "$DISPLAY" "${VDPAU_DRIVER:-auto}" "${LIBVA_DRIVER_NAME:-auto}"
  probe glxinfo -B
  if command -v vulkaninfo >/dev/null 2>&1 && command -v timeout >/dev/null 2>&1; then
    section 'Vulkan physical device inventory'
    probe vulkaninfo --summary
  fi
  probe vdpauinfo
  probe vainfo
  section 'Native VAAPI capabilities per DRM render node'
  probe_render_nodes
  probe_nvidia_vaapi
  printf '%s\n' 'Advertised profiles are not proof of actual accelerated playback.'
}

if [ "$report_mode" = gpu ]; then
  gpu_report
  exit 0
fi

if [ "$report_mode" = playback ]; then
  playback_report
  exit 0
fi

section 'System and active drivers'
probe date -u '+%Y-%m-%dT%H:%M:%SZ'
probe uname -smr
if [ -r /etc/os-release ]; then
  grep -E '^(NAME|VERSION|VERSION_ID|DISTRO_ARCH|DISTRO_DEVICE|DISTRO_ARCHITECTURE|LIBREELEC_ARCH|LIBREELEC_DEVICE|BUILD_ID)=' /etc/os-release
fi
if [ -r /proc/cpuinfo ]; then
  awk -F: '
    $1 ~ /^model name[[:space:]]*$/ && !model++ { print }
    $1 ~ /^(flags|Features)[[:space:]]*$/ && !flags++ { print }
    model && flags { exit }
  ' /proc/cpuinfo
fi
if [ -r /proc/mounts ]; then
  awk '$2 == "/flash" || $2 == "/storage" {
    printf "Mount %s source=%s type=%s options=%s\n", $2, $1, $3, $4
  }' /proc/mounts
fi
for field in sys_vendor product_name board_name; do
  path=/sys/class/dmi/id/$field
  [ -r "$path" ] && printf '%s: %s\n' "$field" "$(cat "$path")"
done
probe lspci -nnk
for device in /sys/bus/pci/devices/*; do
  [ -r "$device/vendor" ] && [ -r "$device/class" ] || continue
  [ "$(cat "$device/vendor")" = 0x10de ] || continue
  case "$(cat "$device/class")" in
    0x03*)
      driver=$(readlink "$device/driver" 2>/dev/null)
      printf 'PCI %s NVIDIA device=%s driver=%s\n' "${device##*/}" \
        "$(cat "$device/device")" "${driver##*/}"
      ;;
  esac
done
if [ -r /sys/module/nvidia/version ]; then
  printf 'Loaded NVIDIA module version: %s\n' "$(cat /sys/module/nvidia/version)"
fi
probe lsmod
for card in /sys/class/drm/card[0-9]*; do
  [ -r "$card/device/vendor" ] || continue
  printf '%s vendor=%s device=%s driver=%s\n' "$card" \
    "$(cat "$card/device/vendor")" "$(cat "$card/device/device")" \
    "$(readlink "$card/device/driver" 2>/dev/null)"
done
for node in /dev/dri/card* /dev/dri/renderD* /dev/nvidia[0-9]*; do
  [ -c "$node" ] && ls -l "$node"
done

section 'Firmware presence for Nouveau'
for name in nvac_fuc084 nvac_fuc085 nvac_fuc086 nvaa_fuc084 nvaa_fuc085 \
    nvaa_fuc086 vuc-vp3-h264-0 vuc-vp3-mpeg12-0 vuc-vp3-vc1-0; do
  path=/lib/firmware/nouveau/$name
  if [ -r "$path" ]; then
    printf '%s readable (%s bytes)\n' "$name" "$(wc -c < "$path" | tr -d '[:space:]')"
  else
    printf '%s absent or unreadable\n' "$name"
  fi
done
printf 'Only the kernel firmware names for the detected GPU are required with Nouveau.\n'

section 'Early DRM and Nouveau boot evidence'
if command -v journalctl >/dev/null 2>&1; then
  journalctl -k -b --no-pager -o short-monotonic 2>&1 |
    grep -Ei 'nouveau|drm|edid|ddc|i2c|hotplug|hpd|connector|display|firmware' |
    head -n 350 | redact
fi

if [ -x /usr/lib/ion-legacy/display-edid ]; then
  probe /usr/lib/ion-legacy/display-edid status
fi

section 'Kernel evidence from the current boot'
if command -v dmesg >/dev/null 2>&1; then
  if kernel_log=$(dmesg 2>&1); then
    printf '%s\n' "$kernel_log" |
      grep -Ei 'nouveau|nvrm|drm|firmware.*(nvac|nvaa|nv98)|invalid opcode|segfault' |
      tail -n 100 | redact
  else
    printf 'dmesg unavailable: %s\n' "$kernel_log"
  fi
else
  printf 'MISSING TOOL: dmesg\n'
fi
probe journalctl -b --no-pager -n 100 -u xorg.service -u xorg-configure@nvidia-legacy.service -u kodi.service

section 'VNSI client loaded by Kodi'
kodi_pid=$(systemctl show -p MainPID --value kodi.service 2>/dev/null)
case $kodi_pid in
  ''|0|*[!0-9]*) printf '%s\n' 'Kodi is not running.' ;;
  *)
    vnsi_paths=$(awk '$6 ~ /\/pvr[.]vdr[.]vnsi\/pvr[.]vdr[.]vnsi[.]so([.]|$)/ { print $6 }' \
      "/proc/$kodi_pid/maps" | sort -u)
    if [ -z "$vnsi_paths" ]; then
      printf '%s\n' 'Kodi has no VNSI client mapped.'
    else
      printf '%s\n' "$vnsi_paths" | while IFS= read -r library; do
        printf 'Mapped VNSI library: %s\n' "$library"
        case $library in
          /usr/share/kodi/addons/pvr.vdr.vnsi/pvr.vdr.vnsi.so*)
            probe /lib64/ld-linux-x86-64.so.2 --list "$library"
            ;;
          /storage/.kodi/addons/pvr.vdr.vnsi/pvr.vdr.vnsi.so*)
            printf '%s\n' 'VNSI loaded from STORAGE; mapped path reported without loader probe.'
            ;;
          *) printf '%s\n' 'Unexpected VNSI library path.' ;;
        esac
      done
    fi
    ;;
esac

section 'External application handoff and network counters'
probe systemctl show kodi-run-external -p ActiveState -p Result -p ExecMainStatus
probe journalctl -b -u kodi-run-external -u ion-external-recovery --no-pager -n 100
probe pactl list short sinks
probe cat /proc/net/snmp

section 'Storage devices and core service state'
probe /usr/lib/ion-legacy/storage-inventory
probe systemctl show dbus.service dbus.socket systemd-udevd.service connman.service kodi.service -p Id -p ActiveState -p SubState -p Result -p ExecMainStatus

section 'Services and recent boot events'
run_probe dmesg 2>&1 | tail -n 200 | redact
probe journalctl -b --no-pager -n 120
probe systemctl --failed --no-pager
probe systemctl status sshd.service --no-pager
probe journalctl -b -u sshd.service --no-pager -n 70

# Report only the allowlisted SSH policy value and aggregate account state.
# EnvironmentFile and shadow can also contain user data.
if [ -x /usr/lib/ion-legacy/sshd ]; then
  probe systemctl show sshd.service -p ActiveState -p MainPID -p EnvironmentFiles
  pid=$(systemctl show sshd.service -p MainPID --value 2>/dev/null)
  case "$pid" in
    ''|0|*[!0-9]*) ;;
    *)
      if [ -r "/proc/$pid/environ" ]; then
        printf '%s\n' 'Active SSH environment (auth mode only)'
        tr '\000' '\n' < "/proc/$pid/environ" |
          grep -E '^SSHD_DISABLE_PW_AUTH=(true|false|1|0)$'
      fi
      ;;
  esac
  ssh_password_auth=$(sed -nE 's/^SSHD_DISABLE_PW_AUTH="?((true|false|1|0))"?$/\1/p' \
    /storage/.cache/services/sshd.conf 2>/dev/null | tail -n 1)
  printf 'Saved SSH password disable setting: %s\n' "${ssh_password_auth:-unset}"
  for policy in /storage/.cache/services/sshd.conf /storage/.cache/services/sshd.disabled; do
    [ ! -f "$policy" ] || printf 'SSH settings marker: %s\n' "${policy##*/}"
  done
  if [ -r /etc/shadow ]; then
    awk -F: '$1=="root" {
      if ($2 ~ /^\$[[:alnum:]]+\$/) print "SSH root credential: hash present";
      else print "SSH root credential: none or unusable";
    }' /etc/shadow
  fi
  printf '\nEffective sshd settings from saved policy\n'
  SSHD_DISABLE_PW_AUTH=$ssh_password_auth run_probe /usr/lib/ion-legacy/sshd -T 2>/dev/null |
    grep -Ei '^(passwordauthentication|permitrootlogin|permitemptypasswords|kbdinteractiveauthentication|pubkeyauthentication|authenticationmethods|disableforwarding|strictmodes) (yes|no|without-password|prohibit-password|any)$'
fi

section 'Xorg log and display'
for log in /var/log/Xorg.0.log /var/log/Xorg.0.log.old; do
  [ -r "$log" ] && tail -n 100 < "$log" | redact
done
probe xrandr --verbose
for edid in /sys/class/drm/card*-*/edid; do
  [ -r "$edid" ] || continue
  probe od -An -v -tx1 -N 1024 "$edid"
done

section 'GPU rendering and advertised API capabilities'
printf 'DISPLAY=%s VDPAU_DRIVER=%s LIBVA_DRIVER_NAME=%s\n' \
  "$DISPLAY" "${VDPAU_DRIVER:-auto}" "${LIBVA_DRIVER_NAME:-auto}"
probe glxinfo -B
if command -v glxinfo >/dev/null 2>&1; then
  if glx_extensions=$(run_probe glxinfo 2>&1); then
    if printf '%s\n' "$glx_extensions" | grep -qE '(^|[[:space:],])GL_NV_vdpau_interop([[:space:],]|$)'; then
      printf 'GL_NV_vdpau_interop: advertised\n'
    else
      printf 'GL_NV_vdpau_interop: not advertised\n'
    fi
  else
    printf 'GL_NV_vdpau_interop: query failed (exit %s)\n' "$?"
  fi
fi
probe xrandr --current
probe vdpauinfo
probe vainfo

section 'Audio devices'
probe aplay -l
probe aplay -L
probe amixer -c NVidia contents
for audio in /proc/asound/cards /proc/asound/pcm /proc/asound/card*/codec#* /proc/asound/card*/eld*; do
  [ -r "$audio" ] && probe cat "$audio"
done

section 'Temperatures'
for zone in /sys/class/thermal/thermal_zone*; do
  [ -r "$zone/temp" ] && probe cat "$zone/type" "$zone/temp"
done
for hwmon in /sys/class/hwmon/hwmon*; do
  [ -r "$hwmon/name" ] || continue
  probe cat "$hwmon/name"
  for sensor in "$hwmon"/temp*_input; do
    [ -r "$sensor" ] || continue
    [ ! -r "${sensor%_input}_label" ] || probe cat "${sensor%_input}_label"
    probe cat "$sensor"
  done
done
probe nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader

section 'Recent Kodi events and crashes'
if [ -r "$kodi_log" ]; then
  tail -n 120 < "$kodi_log" | redact
fi
# Crash reports can include process memory. Take only signals and frames,
# discarding function arguments.
find /storage/.kodi/temp /storage -maxdepth 1 -name 'kodi_crashlog*' -type f 2>/dev/null |
  sort -r | head -n 3 | while IFS= read -r crash; do
    printf '\nCrash log %s\n' "${crash##*/}" | redact
    grep -E '^#([0-9]+)[[:space:]]|^Program terminated with signal' "$crash" |
      sed -E 's/\(.*//' | head -n 40 | redact
  done

playback_report

