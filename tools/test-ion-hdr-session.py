#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Isolated test doubles for native Kodi/X11 handoff and recovery."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
runtime = root / "projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/"
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    source = (runtime / "hdr-kodi-session").read_text()
    # Redirect fixed production paths only in this test copy.
    wrapper = tmp / "hdr-kodi-session"
    addon = tmp / "utils.py"
    addon.write_text("/run/libreelec/ion-windowing")
    wrapper.write_text(source.replace(
        "/storage/.kodi/addons/tools.externalhelper/resources/lib/externalhelper/utils.py",
        str(addon)).replace("/run/libreelec", str(tmp)))
    # The marker probe string is intentionally unchanged in production; the
    # fixture path rewrite also changes the literal grep, so mirror it here.
    addon.write_text(str(tmp) + "/ion-windowing")
    wrapper.chmod(0o755)
    scripts = {
        "systemctl": """#!/bin/sh
echo "systemctl $*" >> "$TEST_LOG"
case "$1" in
 show) echo fixture ;;
 is-active) [ "$3" = kodi.service ] ;;
 *) exit 0 ;;
esac
""",
        "pidof": "#!/bin/sh\nexit 1\n",
        "hdr-display-plan": "#!/bin/sh\nexit ${PLAN_RC:-0}\n",
        "kodi.bin": """#!/bin/sh
printf 'kodi DISPLAY=%s ARGS=%s\n' "${DISPLAY-unset}" "$*" >> "$TEST_LOG"
case "$*" in *--windowing=gbm*) exit "${GBM_RC:-0}" ;; esac
exit 0
""",
    }
    for name, script in scripts.items():
        p = tmp / name
        p.write_text(script)
        p.chmod(0o755)
    log = tmp / "test.log"
    env = dict(os.environ, PATH=str(tmp) + ":" + os.environ["PATH"],
               INVOCATION_ID="fixture", DISPLAY=":0", TEST_LOG=str(log))
    def run(**overrides):
        log.write_text("")
        subprocess.run([str(wrapper), str(tmp / "kodi.bin")],
                       env=dict(env, **overrides), check=True)
        return log.read_text()
    assert "kodi DISPLAY=unset ARGS=--windowing=gbm" in run()
    # A formerly native session whose EDID/policy is no longer eligible
    # restores Xorg rather than launching X11 Kodi with no X server.
    result = run(PLAN_RC="1")
    assert "systemctl start xorg.service windowmanager.service" in result
    assert "kodi DISPLAY=:0 ARGS=" in result
    result = run(GBM_RC="255")
    assert "systemctl stop windowmanager.service xorg.service" in result
    assert "kodi DISPLAY=unset ARGS=--windowing=gbm" in result
    assert "systemctl start xorg.service windowmanager.service" in result
    assert "kodi DISPLAY=:0 ARGS=" in result
    assert (tmp / "ion-hdr-failed").is_file()
    assert "windowing=gbm" not in run()
    print("HDR_KODI_FALLBACK=PASS")

    session = runpy.run_path(str(runtime / "external-session"))
    handoff = session["begin_gbm_handoff"]
    g = handoff.__globals__
    g["STATE"] = tmp / "external"
    events = []
    def fake(*args, **kwargs):
        # The restart journal must exist BEFORE the first stop/start.
        assert json.loads((g["STATE"] / "session.json").read_text())["restart"]
        events.append(args)
        return subprocess.CompletedProcess(args, 1 if args[0] == "pidof" else 0)
    g["command"] = fake
    g["kodi_running"] = lambda: False
    handoff()
    assert events == [
        ("systemctl", "stop", "kodi.service"), ("pidof", "kodi.bin"),
        ("systemctl", "start", "xorg.service", "windowmanager.service"),
        ("xrandr", "--current")]
    g["STATE"] = tmp / "external-failed"
    events.clear()
    g["kodi_running"] = lambda: True
    try:
        handoff()
    except RuntimeError:
        pass
    else:
        raise AssertionError("DRM owner not released")
    assert events == [("systemctl", "stop", "kodi.service")]
    assert json.loads((g["STATE"] / "session.json").read_text())["restart"]
    print("HDR_EXTERNAL_HANDOFF_JOURNAL=PASS")
