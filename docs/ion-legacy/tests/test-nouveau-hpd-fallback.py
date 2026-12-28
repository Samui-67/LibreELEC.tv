#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Isolated test of the actual kernel source's HPD status policy (no GPU access)."""
import pathlib
import re
import subprocess
import sys
import tempfile

if len(sys.argv) > 2:
    raise SystemExit("usage: test-nouveau-hpd-fallback.py [PATH/TO/outp.c]")
if len(sys.argv) == 2:
    path = pathlib.Path(sys.argv[1])
else:
    # Default: the kernel unpacked in the ION build directory.
    found = sorted(pathlib.Path(__file__).resolve().parents[3].glob(
        "build.*ION-legacy*/build/linux-[0-9]*/drivers/gpu/drm/nouveau/nvkm/engine/disp/outp.c"),
        key=lambda p: p.stat().st_mtime)
    if not found:
        raise SystemExit("no unpacked ION kernel found")
    path = found[-1]
print("SOURCE", path)
source = path.read_text()
match = re.search(r"^int\nnvkm_outp_detect\(struct nvkm_outp \*outp\)\n\{[\s\S]*?\n\}", source, re.M)
if not match:
    raise SystemExit("nvkm_outp_detect() not found")
harness = r"""
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#define DCB_GPIO_UNUSED 255
#define DCB_OUTPUT_DP 6
#define DCB_OUTPUT_TMDS 2
struct nvkm_gpio { int result; };
struct nvkm_device { struct nvkm_gpio *gpio; };
struct subdev_stub { struct nvkm_device *device; };
struct engine_stub { struct subdev_stub subdev; };
struct disp_stub { struct engine_stub engine; };
struct conn_info_stub { int hpd; };
struct conn_stub { struct conn_info_stub info; };
struct outp_info_stub { int type; };
struct nvkm_outp { struct disp_stub *disp; struct conn_stub *conn; struct outp_info_stub info; };
static int nvkm_gpio_get(struct nvkm_gpio *gpio, int index, int tag, int line)
{
    (void)index; (void)tag; (void)line;
    return gpio->result;
}
""" + match.group(0) + r"""
int main(void)
{
    struct nvkm_gpio gpio = {0};
    struct nvkm_device device = {&gpio};
    struct disp_stub disp = {{{&device}}};
    struct conn_stub conn = {{1}};
    struct nvkm_outp outp = {&disp, &conn, {DCB_OUTPUT_TMDS}};
    assert(nvkm_outp_detect(&outp) == -EINVAL);
    puts("TMDS_HPD_LOW_FALLBACK=PASS");
    outp.info.type = DCB_OUTPUT_DP;
    assert(nvkm_outp_detect(&outp) == 0);
    puts("DP_HPD_LOW_UNCHANGED=PASS");
    for (int type = 0; type <= 6; ++type) {
        outp.info.type = type;
        gpio.result = 1;
        assert(nvkm_outp_detect(&outp) == 1);
        gpio.result = -EIO;
        assert(nvkm_outp_detect(&outp) == -EIO);
        conn.info.hpd = DCB_GPIO_UNUSED;
        assert(nvkm_outp_detect(&outp) == -EINVAL);
        conn.info.hpd = 1;
        gpio.result = 0;
        assert(nvkm_outp_detect(&outp) == (type == DCB_OUTPUT_DP ? 0 : -EINVAL));
    }
    puts("HPD_HIGH_GPIO_ERROR_MISSING_GPIO=PASS");
    puts("SYNTHETIC_HPD_STATUS_TEST=PASS");
    return 0;
}
"""
with tempfile.TemporaryDirectory() as name:
    root = pathlib.Path(name)
    (root / "test.c").write_text(harness)
    subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                    str(root / "test.c"), "-o", str(root / "test")], check=True)
    subprocess.run([str(root / "test")], check=True)
