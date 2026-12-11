#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check stereo LPCM on active NVIDIA X11 HDMI outputs without relying on ELD."""

import re
import subprocess


def supports_stereo_pcm(edid):
    if (len(edid) < 128 or edid[:8] != bytes.fromhex("00ffffffffffff00")
            or sum(edid[:128]) % 256 or len(edid) < 128 * (1 + edid[126])):
        return False

    for offset in range(128, 128 * (1 + edid[126]), 128):
        cta = edid[offset:offset + 128]
        if cta[0] != 2 or sum(cta) % 256:
            continue
        if cta[3] & 0x40:  # CTA basic audio includes two-channel 48 kHz, 16-bit LPCM.
            return True
        end = cta[2]
        index = 4
        while index < end <= 127:
            header = cta[index]
            stop = index + 1 + (header & 31)
            if stop > end:
                break
            if header >> 5 == 1:
                for pos in range(index + 1, stop - 2, 3):
                    encoding, rates, width = cta[pos:pos + 3]
                    if (encoding >> 3 == 1 and encoding & 7 and rates & 4 and width & 1):
                        return True
            index = stop
    return False


def active_hdmi_with_audio(output):
    for connector in re.split(r"(?m)^(?=\S)", output):
        if not re.match(r"HDMI-\S+ connected (?:primary )?\d+x\d+[+-]\d+[+-]\d+", connector):
            continue
        prop = re.search(r"(?m)^[ \t]+EDID:[ \t]*\n((?:[ \t]+[a-fA-F0-9]{32}[ \t]*\n)+)", connector)
        if prop and supports_stereo_pcm(bytes.fromhex(prop[1])):
            return True
    return False


if __name__ == "__main__":
    try:
        display = subprocess.run(["xrandr", "--current", "--verbose"], text=True,
                                 capture_output=True, timeout=4, check=True)
    except (OSError, subprocess.SubprocessError):
        raise SystemExit(1)
    raise SystemExit(0 if active_hdmi_with_audio(display.stdout) else 1)
