#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
helper=${1:-projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/hardware-inventory}
case "$helper" in /*) ;; *) helper="$PWD/$helper" ;; esac
sh -n "$helper"
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT HUP INT TERM
sys="$root/sys"
reset() {
    rm -rf -- "$sys"
    mkdir -p "$sys/bus/pci/devices" "$sys/module/nvidia"
}
add() {
    p="$sys/bus/pci/devices/$1"
    mkdir -p "$p"
    printf '%s\n' "$2" > "$p/vendor"
    printf '%s\n' "$3" > "$p/device"
    printf '%s\n' "$4" > "$p/class"
    printf '%s\n' "$5" > "$p/boot_vga"
    if [ "$6" != unbound ]; then
        mkdir -p "$sys/bus/pci/drivers/$6"
        ln -s "../../drivers/$6" "$p/driver"
    fi
}
run() { "$helper" "$sys" > "$root/output"; }
expect() {
    printf '%b\n' "$1" > "$root/expected"
    diff -u "$root/expected" "$root/output"
    printf 'PASS: %s\n' "$2"
}
reset
run
expect 'CANDIDATE\tnone\tno-display-device' no-gpu
add 0000:01:00.0 0x10de 0x087d 0x030000 1 nvidia
printf '340.108\n' > "$sys/module/nvidia/version"
run
expect 'GPU\t0000:01:00.0\t0x10de\t0x087d\t0x030000\t1\tnvidia\tnvidia-340\nCANDIDATE\t0000:01:00.0\tboot-vga' ion-340
printf '580.1\n' > "$sys/module/nvidia/version"
run
expect 'GPU\t0000:01:00.0\t0x10de\t0x087d\t0x030000\t1\tnvidia\tnvidia-other\nCANDIDATE\t0000:01:00.0\tboot-vga' other-nvidia-version
rm "$sys/module/nvidia/version"
run
expect 'GPU\t0000:01:00.0\t0x10de\t0x087d\t0x030000\t1\tnvidia\tnvidia-version-unknown\nCANDIDATE\t0000:01:00.0\tboot-vga' unknown-nvidia-version
reset
add 0000:00:02.0 0x8086 0x0126 0x030000 1 i915
add 0000:00:1b.0 0x8086 0x1234 0x040300 0 snd_hda_intel
run
expect 'GPU\t0000:00:02.0\t0x8086\t0x0126\t0x030000\t1\ti915\tintel-mesa\nPCI\t0000:00:1b.0\t0x8086\t0x1234\t0x040300\tsnd_hda_intel\taudio\nCANDIDATE\t0000:00:02.0\tboot-vga' intel-i915-independent-audio
reset
add 0000:03:00.0 0x8086 0x56a0 0x030200 0 xe
run
expect 'GPU\t0000:03:00.0\t0x8086\t0x56a0\t0x030200\t0\txe\tintel-mesa\nCANDIDATE\t0000:03:00.0\tonly-device' xe-non-vga
reset
add 0000:05:00.0 0x1002 0x15bf 0x030000 1 amdgpu
add 0000:06:00.0 0x10de 0x087d 0x030200 0 unbound
run
expect 'GPU\t0000:05:00.0\t0x1002\t0x15bf\t0x030000\t1\tamdgpu\tamd-mesa\nGPU\t0000:06:00.0\t0x10de\t0x087d\t0x030200\t0\tunbound\tunbound\nCANDIDATE\t0000:05:00.0\tboot-vga' hybrid-amd-primary
printf '0\n' > "$sys/bus/pci/devices/0000:05:00.0/boot_vga"
run
expect 'GPU\t0000:05:00.0\t0x1002\t0x15bf\t0x030000\t0\tamdgpu\tamd-mesa\nGPU\t0000:06:00.0\t0x10de\t0x087d\t0x030200\t0\tunbound\tunbound\nCANDIDATE\tnone\tambiguous' ambiguous-multi-gpu
reset
add 0000:01:00.0 0x1002 0x68f9 0x030000 0 radeon
add 0000:02:00.0 0x10de 0x087d 0x030000 1 nouveau
run
expect 'GPU\t0000:01:00.0\t0x1002\t0x68f9\t0x030000\t0\tradeon\tamd-mesa\nGPU\t0000:02:00.0\t0x10de\t0x087d\t0x030000\t1\tnouveau\tnvidia-nouveau\nCANDIDATE\t0000:02:00.0\tboot-vga' nouveau-radeon
printf '1\n' > "$sys/bus/pci/devices/0000:01:00.0/boot_vga"
run
expect 'GPU\t0000:01:00.0\t0x1002\t0x68f9\t0x030000\t1\tradeon\tamd-mesa\nGPU\t0000:02:00.0\t0x10de\t0x087d\t0x030000\t1\tnouveau\tnvidia-nouveau\nCANDIDATE\tnone\tambiguous' conflicting-boot-hints
reset
add 0000:00:02.0 0x1234 0x1111 0x038000 0 mystery
rm "$sys/bus/pci/devices/0000:00:02.0/boot_vga"
run
expect 'GPU\t0000:00:02.0\t0x1234\t0x1111\t0x038000\tunknown\tmystery\tunknown\nCANDIDATE\t0000:00:02.0\tonly-device' unknown-controller
reset
add 0000:00:00.0 0x1022 0x14e8 0x060000 0 unbound
add 0000:00:14.0 0x1022 0x790b 0x0c0500 0 piix4_smbus
add 0000:01:00.0 0x1102 0x0004 0x040100 0 snd_emu10k1
add 0000:02:00.0 0x1002 0x15bf 0x030000 1 amdgpu
add 0000:03:00.0 0x8086 0x100e 0x020000 0 e1000
add 0000:04:00.0 0x1b21 0x1242 0x0c0330 0 xhci_hcd
add 0000:05:00.0 0x144d 0xa808 0x010802 0 nvme
mkdir -p "$sys/class/sound/card0" "$sys/bus/usb/devices/1-2:1.0" "$sys/bus/usb/drivers/snd-usb-audio"
printf 'Creative\n' > "$sys/class/sound/card0/id"
ln -s ../../../bus/pci/devices/0000:01:00.0 "$sys/class/sound/card0/device"
printf '01\n' > "$sys/bus/usb/devices/1-2:1.0/bInterfaceClass"
ln -s ../../drivers/snd-usb-audio "$sys/bus/usb/devices/1-2:1.0/driver"
run
expect 'PCI\t0000:00:00.0\t0x1022\t0x14e8\t0x060000\tunbound\tbridge\nPCI\t0000:00:14.0\t0x1022\t0x790b\t0x0c0500\tpiix4_smbus\tsmbus\nPCI\t0000:01:00.0\t0x1102\t0x0004\t0x040100\tsnd_emu10k1\taudio\nGPU\t0000:02:00.0\t0x1002\t0x15bf\t0x030000\t1\tamdgpu\tamd-mesa\nPCI\t0000:03:00.0\t0x8086\t0x100e\t0x020000\te1000\tnetwork\nPCI\t0000:04:00.0\t0x1b21\t0x1242\t0x0c0330\txhci_hcd\tusb-controller\nPCI\t0000:05:00.0\t0x144d\t0xa808\t0x010802\tnvme\tstorage\nCANDIDATE\t0000:02:00.0\tboot-vga\nALSA\tcard0\tCreative\t/bus/pci/devices/0000:01:00.0\nUSB-AUDIO\t1-2:1.0\tsnd-usb-audio' independent-audio-chipset
reset
add 0000:c6:00.5 0x1022 0x15e2 0x048000 0 snd_pci_ps
add 0000:c7:00.5 0x1022 0x15e2 0x048000 0 unbound
add 0000:c8:00.5 0x1022 0x1668 0x0c0340 0 thunderbolt
add 0000:c9:00.0 0x1234 0x1111 0x048000 0 unbound
run
expect 'PCI\t0000:c6:00.5\t0x1022\t0x15e2\t0x048000\tsnd_pci_ps\taudio\nPCI\t0000:c7:00.5\t0x1022\t0x15e2\t0x048000\tunbound\taudio\nPCI\t0000:c8:00.5\t0x1022\t0x1668\t0x0c0340\tthunderbolt\tusb4-controller\nPCI\t0000:c9:00.0\t0x1234\t0x1111\t0x048000\tunbound\tother\nCANDIDATE\tnone\tno-display-device' amd-acp-and-usb4
printf 'HARDWARE_INVENTORY_TESTS=PASS\n'
