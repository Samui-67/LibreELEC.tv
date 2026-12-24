#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Synthetic selection/manifest/staging tests; never load a real module."""
import hashlib
import pathlib
import subprocess
import sys
import tempfile

repo = pathlib.Path(__file__).resolve().parents[3]
device = repo / "projects/Generic/devices/ION-legacy"
helpers = device / "filesystem/usr/lib/ion-legacy"
audit = device / "packages/ion-nvidia-580-proprietary-test/warning-audit.py"

def run(*args, expected=None, ok=True):
    p = subprocess.run([str(x) for x in args], text=True, capture_output=True)
    assert (p.returncode == 0) == ok, (args, p.returncode, p.stdout, p.stderr)
    if expected is not None:
        assert p.stdout.strip() == expected, (args, p.stdout, p.stderr)
    return p.stdout

with tempfile.TemporaryDirectory() as work:
    root = pathlib.Path(work)
    sysroot = root / "sys"
    pci = sysroot / "bus/pci/devices"
    prefix = root / "usr/lib/ion-nvidia/580.196.11"
    private = prefix / "proprietary-test-modules/7.4.0-rc6"
    opened = prefix / "modules/7.4.0-rc6"
    cmdline = root / "proc/cmdline"
    def put(path, value="test"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value + "\n")

    def gpu(address, vendor="0x10de", model="0x1380", sv="0x1043", sd="0x84bb"):
        for name, val in dict(vendor=vendor, device=model, subsystem_vendor=sv,
                              subsystem_device=sd, **{"class": "0x030000"}).items():
            put(pci / address / name, val)

    def payload(directory, variant):
        names = run(helpers / "nvidia-580-modules", "names", variant).split()
        lines = []
        for m in names:
            f = directory / (m + ".ko")
            put(f, m)
            lines.append(hashlib.sha256(f.read_bytes()).hexdigest() + "  ./" + f.name)
        put(directory / "SHA256SUMS", "\n".join(lines))
        run(helpers / "nvidia-580-modules", "verify", variant, directory)

    table = prefix / "metadata/pci-family.tsv"
    put(table, "\n".join([
        "0x1380\t-\t-\t580-proprietary-only-candidate",
        "0x1f02\t-\t-\t580-open-candidate",
        *[f"0x{0x2000+i:04x}\t-\t-\tother-legacy-candidate" for i in range(2311)]
    ]))
    put(cmdline, "quiet")
    gpu("0000:01:00.0")
    payload(opened, "modules")

    def check(variant, family, policy):
        run(helpers / "nvidia-580-modules", "variant", sysroot, expected=variant)
        run("sh", helpers / "hades-nvidia-family", sysroot, table, expected=family)
        run(helpers / "nvidia-boot-policy", sysroot, table, expected=policy)

    check("modules", "nouveau", "nouveau")
    payload(private, "proprietary-test-modules")
    put(private / "TEST_ONLY", "580.196.11:10de:1380:1043:84bb")
    check("proprietary-test-modules", "580", "open")
    # Full private userspace fixture, no real binaries.
    for f in ("xorg/drivers/nvidia_drv.so xorg/extensions/libglxserver_nvidia.so "
              "lib/libGLX_nvidia.so.0 lib/libEGL_nvidia.so.0 lib/libnvidia-ml.so.1 "
              "lib/libcuda.so.1 lib/libnvcuvid.so.1 lib/libnvidia-encode.so.1 "
              "lib/vdpau/libvdpau_nvidia.so.1 lib/libnvidia-egl-xcb.so.1 "
              "lib/libnvidia-egl-xlib.so.1 metadata/egl_vendor.d/10_nvidia.json "
              "metadata/egl_external_platform.d/20_nvidia_xcb.json "
              "metadata/egl_external_platform.d/20_nvidia_xlib.json bin/nvidia-smi").split():
        put(prefix / f)
    for f in ("libGL_glvnd.so.1 libGLX_glvnd.so.0 libGLX_mesa.so.0 "
              "xorg/modules/extensions/libglx_mesa.so").split():
        put(root / "usr/lib" / f)
    for variant, out in (("proprietary-test-modules", root / "prepared"),
                         ("modules", root / "prepared-open")):
        if variant == "modules":
            put(cmdline, "quiet ion.nvidia580_test=0")
            gpu("0000:01:00.0", model="0x1f02")
        run(helpers / "hades-stack-prepare", "580", root, "7.4.0-rc6", out)
        assert (out / "module-variant").read_text().strip() == variant
        assert str((out / "modules/nvidia.ko").readlink()).endswith(
            f"/{variant}/7.4.0-rc6/nvidia.ko")
        assert (out / "modules/nvidia-peermem.ko").is_symlink() == (variant == "modules")
    check("modules", "580", "open")
    gpu("0000:01:00.0")
    check("modules", "nouveau", "nouveau")
    put(cmdline, "quiet")
    gpu("0000:01:00.0", sd="0x9999")
    check("modules", "nouveau", "nouveau")
    gpu("0000:01:00.0")
    gpu("0000:02:00.0", vendor="0x1002", model="0x1234")
    check("modules", "nouveau", "nouveau")
    import shutil
    shutil.rmtree(pci / "0000:02:00.0")
    gpu("0000:01:00.0", model="0x0874")
    check("modules", "340", "legacy")
    gpu("0000:01:00.0", vendor="0x8086", model="0x1234")
    check("modules", "none", "skip")
    gpu("0000:01:00.0")
    put(sysroot / "module/nvidia/version", "580.196.11")
    check("proprietary-test-modules", "580", "open")
    shutil.rmtree(sysroot / "module/nvidia")
    (sysroot / "module/nouveau").mkdir()
    check("proprietary-test-modules", "580", "blocked")
    (sysroot / "module/nouveau").rmdir()
    put(private / "nvidia.ko", "corrupted")
    run(helpers / "nvidia-580-modules", "verify", "proprietary-test-modules", private, ok=False)
    payload(private, "proprietary-test-modules")
    (private / "TEST_ONLY").unlink()
    check("modules", "nouveau", "nouveau")
    log = root / "compile.log"
    put(log, "nvidia.o: warning: objtool: f+0x1: 'naked' return found in MITIGATION_RETHUNK build\n"
             "nvidia.o: warning: objtool: g+0x1: call without frame pointer save/setup")
    run(sys.executable, audit, log)
    for bad in ("nvidia-drm.o: warning: objtool: f: call without frame pointer save/setup",
                "nvidia.o: warning: objtool: unknown defect", "WARNING: modpost: unknown symbol",
                "Skipping objtool"):
        put(log, bad)
        run(sys.executable, audit, log, ok=False)

print("U436_SELECTION_MANIFEST_STAGING_WARNING_TEST=PASS")
