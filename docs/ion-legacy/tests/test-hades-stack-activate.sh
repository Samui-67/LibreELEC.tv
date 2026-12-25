#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Isolated early activation test; no actual module loading or depmod.
set -eu
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
helper="$repo/projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/hades-stack-activate"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
root="$tmp/root"
release=7.4.0-rc6
prefix=usr/lib/ion-nvidia/580.196.11
mkdir "$root" "$tmp/run"
file() {
    mkdir -p "$root/${1%/*}"
    printf 'fixture-%s\n' "$1" > "$root/$1"
}
for f in usr/lib/libGL_glvnd.so.1 usr/lib/libGLX_glvnd.so.0 \
    usr/lib/libGLX_mesa.so.0 usr/lib/xorg/modules/extensions/libglx_mesa.so \
    usr/lib/nvidia-legacy/nvidia.ko usr/lib/libGL_nvidia-legacy.so.1 \
    usr/lib/xorg/modules/extensions/libglx_nvidia-legacy.so \
    usr/lib/xorg/modules/drivers/nvidia-legacy_drv.so \
    usr/lib/libnvidia-ml.so.340.108 usr/lib/vdpau/libvdpau_nvidia-legacy.so.1 \
    usr/bin/nvidia-legacy-smi usr/bin/nvidia-legacy-xconfig
do file "$f"; done
for f in xorg/drivers/nvidia_drv.so xorg/extensions/libglxserver_nvidia.so \
    lib/libGLX_nvidia.so.0 lib/libEGL_nvidia.so.0 lib/libnvidia-ml.so.1 \
    lib/libcuda.so.1 lib/libnvcuvid.so.1 lib/libnvidia-encode.so.1 \
    lib/vdpau/libvdpau_nvidia.so.1 lib/libnvidia-egl-xcb.so.1 lib/libnvidia-egl-xlib.so.1 \
    metadata/egl_vendor.d/10_nvidia.json metadata/egl_external_platform.d/20_nvidia_xcb.json \
    metadata/egl_external_platform.d/20_nvidia_xlib.json bin/nvidia-smi
do file "$prefix/$f"; done
for m in nvidia nvidia-modeset nvidia-drm nvidia-uvm nvidia-peermem; do
    file "$prefix/modules/$release/$m.ko"
done
(cd "$root/$prefix/modules/$release" && sha256sum ./*.ko > SHA256SUMS)
# Recreate U157's actual base/private duplication and runtime overlay symlink.
base_dir="$root/usr/lib/kernel-overlays/base/lib/modules/$release/nvidia"
mkdir -p "$base_dir" "$root/usr/sbin"
cp "$root/usr/lib/nvidia-legacy/nvidia.ko" "$base_dir/nvidia.ko"
cat > "$root/usr/sbin/depmod" <<'STUB'
#!/bin/sh
[ "$#" -eq 1 ] && [ "$1" = -a ] || exit 2
if [ -e "$FAIL_DEPMOD" ]; then exit 19; fi
printf 'depmod fixture\n' >> "$DEPMOD_LOG"
STUB
chmod 755 "$root/usr/sbin/depmod"
export FAIL_DEPMOD="$tmp/depmod-fail" DEPMOD_LOG="$tmp/depmod.log"
setup() {
    run="$tmp/run/$1"
    mkdir -p "$run/modules/$release/nvidia"
    ln -s "$base_dir/nvidia.ko" "$run/modules/$release/nvidia/nvidia.ko"
}
activate() { sh "$helper" "$1" "$root" "$release" "$run"; }
for f in 340 580 none nouveau; do
    setup "$f"
    activate "$f"
    [ "$(cat "$run/ion-nvidia-stack/driver")" = "$f" ]
    old="$run/modules/$release/nvidia"
    case "$f" in
      340)
        [ "$(readlink "$old/nvidia.ko")" = /usr/lib/nvidia-legacy/nvidia.ko ]
        [ "$(find "$old" -type l | wc -l)" -eq 1 ] ;;
      580)
        [ "$(find "$old" -type l | wc -l)" -eq 5 ]
        for m in nvidia nvidia-modeset nvidia-drm nvidia-uvm nvidia-peermem; do
            [ "$(readlink "$old/$m.ko")" = "/$prefix/modules/$release/$m.ko" ]
        done ;;
      none|nouveau)
        [ -z "$(ls -A "$old")" ] ;;
    esac
    [ ! -e "$run/.ion-activate.lock" ]
    echo "PASS overlay $f"
done
[ "$(wc -l < "$DEPMOD_LOG")" -eq 4 ]
reject() {
    if activate "$1"; then echo "FAIL accepted $1" >&2; exit 1; fi
    [ ! -e "$run/ion-nvidia-stack" ]
    [ "$(readlink "$run/modules/$release/nvidia/nvidia.ko")" = "$base_dir/nvidia.ko" ]
    [ ! -e "$run/.ion-activate.lock" ]
}
# Execute the actual boot entry against the same isolated payload. The only
# stubs are PCI selection, depmod, and the kernel log sink; real cp -rfs and the
# production activation helper must install the boot-time links.
mkdir -p "$root/usr/lib/ion-legacy"
for f in hades-stack-activate hades-stack-prepare nvidia-open-session nvidia-580-modules; do
    cp "${helper%/*}/$f" "$root/usr/lib/ion-legacy/$f"
done
printf '#!/bin/sh\nprintf "%%s\\n" "$FIXTURE_FAMILY"\n' > "$root/usr/lib/ion-legacy/hades-nvidia-family"
export FIXTURE_FAMILY=580
entry="$repo/packages/sysutils/busybox/scripts/kernel-overlays-setup"
sed -e "s|KVER=\$(uname -r)|KVER=$release|" \
    -e "s|/usr/lib/|$root/usr/lib/|g" \
    -e "s|/storage/|$root/storage/|g" \
    -e "s|/run/kernel-overlays|$tmp/boot-run|g" \
    -e "s|/dev/kmsg|$tmp/kmsg|g" \
    -e "s|/usr/sbin/depmod|$root/usr/sbin/depmod|g" \
    -e "s|\" / \"|\" $root \"|" "$entry" > "$tmp/boot-entry"
sh "$tmp/boot-entry"
[ "$(cat "$tmp/boot-run/nvidia-family")" = 580 ]
[ "$(cat "$tmp/boot-run/ion-nvidia-stack/driver")" = 580 ]
[ "$(readlink "$tmp/boot-run/modules/$release/nvidia/nvidia.ko")" = "/$prefix/modules/$release/nvidia.ko" ]
echo 'PASS actual kernel-overlays-setup boot entry'
rm -rf "$tmp/boot-run"
touch "$FAIL_DEPMOD"
sh "$tmp/boot-entry"
[ "$(cat "$tmp/boot-run/nvidia-family")" = unsupported ]
[ ! -e "$tmp/boot-run/ion-nvidia-stack" ]
[ "$(readlink "$tmp/boot-run/modules/$release/nvidia/nvidia.ko")" = "$base_dir/nvidia.ko" ]
rm "$FAIL_DEPMOD"
echo 'PASS actual boot entry rejects depmod failure'
setup rollback
touch "$FAIL_DEPMOD"
reject 580
rm "$FAIL_DEPMOD"
activate 580
echo 'PASS depmod rollback and retry'
setup live
mkdir -p "$root/sys/module/nvidia"
reject 580
rmdir "$root/sys/module/nvidia"
echo 'PASS already-loaded GPU module rejected'
setup foreign
touch "$run/modules/$release/nvidia-drm.ko"
reject 580
echo 'PASS conflicting overlay rejected'
setup ambiguity
reject mixed
echo 'PASS ambiguous family rejected'
# Module indexes of the image replace depmod, except with overlays of the user.
index="$root/usr/lib/ion-legacy/module-index/$release"
for f in 340 none modules; do
    mkdir -p "$index/$f"
    printf '%s\n' "$f" > "$index/$f/modules.dep.bin"
done
: > "$DEPMOD_LOG"
for f in 340:340 580:modules none:none nouveau:none; do
    setup "index-${f%:*}"
    printf 'base\n' > "$run/base"
    ln -s "$run/base" "$run/modules/$release/modules.dep.bin"
    activate "${f%:*}"
    [ "$(cat "$run/modules/$release/modules.dep.bin")" = "${f#*:}" ]
    [ "$(cat "$run/base")" = base ]
done
[ ! -s "$DEPMOD_LOG" ]
echo 'PASS module index without depmod'
mkdir -p "$root/storage/.cache/kernel-overlays"
printf 'user\n' > "$root/storage/.cache/kernel-overlays/50-user.conf"
setup index-user
activate 340
[ "$(wc -l < "$DEPMOD_LOG")" -eq 1 ]
[ ! -e "$run/modules/$release/modules.dep.bin" ]
rm -r "$root/storage"
rm "$index/none/modules.dep.bin"
setup index-incomplete
activate none
[ "$(wc -l < "$DEPMOD_LOG")" -eq 2 ]
rm -r "$index"
echo 'PASS depmod with user overlay or incomplete index'
setup missing
rm "$root/usr/lib/libGL_nvidia-legacy.so.1"
reject 340
echo 'PASS missing userspace rejected'
setup invalid580
printf 'bad\n' > "$root/$prefix/modules/$release/nvidia.ko"
reject 580
echo 'PASS invalid manifest rejected'
echo HADES_STACK_ACTIVATE_FIXTURES=PASS
