#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Fixtures for strict HDR/DRM selection; no graphics hardware required."""
import runpy
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
plan = runpy.run_path(str(root / "projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/hdr-display-plan"))

def checksum(data):
    data[-1] = -sum(data[:-1]) % 256
    return bytes(data)

base = bytearray(128)
base[:8] = bytes.fromhex("00ffffffffffff00")
base[126] = 1
cta = bytearray(128)
cta[:12] = bytes.fromhex("02030c00e305c301e3060f01")
valid = checksum(base) + checksum(cta)
assert plan["hdr_edid"](valid)
assert not plan["hdr_edid"](valid[:-1])
sdr = bytearray(cta)
sdr[10] = 1
assert not plan["hdr_edid"](checksum(base) + checksum(sdr))
properties = """110 109 connected HDMI-A-1 1210x680 36 109
  112 max bpc:
    flags: range
    values: 8 16
  114 Colorspace:
    flags: enum
    enums: Default=0 BT2020_RGB=9 BT2020_YCC=10
    value: 0
  8 HDR_OUTPUT_METADATA:
    flags: blob
    value:
"""
assert plan["connector_properties"](properties, "HDMI-A-1")
assert not plan["connector_properties"](properties.replace("HDR_OUTPUT_METADATA", "missing"), "HDMI-A-1")
assert not plan["connector_properties"](properties.replace("8 16", "8 8"), "HDMI-A-1")
assert not plan["connector_properties"](properties, "DP-1")
with tempfile.TemporaryDirectory() as d:
    config = Path(d) / "config"
    config.mkdir()
    assert plan["automatic_enabled"]([], config)
    assert not plan["automatic_enabled"](["ion.hdr=0"], config)
    (config / "ion-hdr-disable").touch()
    assert not plan["automatic_enabled"](["ion.hdr=auto"], config)
    (config / "ion-hdr-disable").unlink()
    assert plan["automatic_enabled"]([], config)
    sysroot = Path(d) / "sys"
    pci = sysroot / "bus/pci/devices/0000:01:00.0"
    pci.mkdir(parents=True)
    card = sysroot / "class/drm/card0"
    card.mkdir(parents=True)
    (card / "device").symlink_to(pci)
    connector = card.parent / "card0-HDMI-A-1"
    connector.mkdir()
    (connector / "status").write_text("connected\n")
    (connector / "modes").write_text("3840x2160\n")
    (connector / "edid").write_bytes(valid)
    state = Path(d) / "state"
    state.write_text("amdgpu\t0000:01:00.0\tamd-mesa\t1\n")

    def probe(argv):
        if argv[0] == "modetest":
            assert argv == ["modetest", "-M", "amdgpu", "-a", "-c"]
            return properties
        return "gbm"

    assert plan["eligible"](sysroot, state, probe)
    (connector / "modes").write_text("1920x1080\n")
    assert not plan["eligible"](sysroot, state, probe)
    (connector / "modes").write_text("3840x2160\n")
    (card.parent / "card1").mkdir()
    assert not plan["eligible"](sysroot, state, probe)
print("HDR_DISPLAY_POLICY=PASS")
