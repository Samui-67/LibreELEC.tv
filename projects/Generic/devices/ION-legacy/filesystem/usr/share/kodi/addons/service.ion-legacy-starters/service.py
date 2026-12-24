# SPDX-License-Identifier: GPL-2.0-or-later
import fcntl
import json
import os
from pathlib import Path

import xbmc
import xbmcvfs

CACHE = Path("/storage/.cache/ion-legacy")
STORAGE_ADDONS = Path("/storage/.kodi/addons")


def register():
    if not (CACHE / "starter-seed-installed").is_file():
        return

    with (CACHE / "starter-seed-register.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return

        register_once()


def rpc(method, addon, **parameters):
    request = dict(jsonrpc="2.0", id=1, method=f"Addons.{method}",
                   params=dict(addonid=addon, **parameters))
    return json.loads(xbmc.executeJSONRPC(json.dumps(request))).get("result")

def register_once():
    installed = CACHE / "starter-seed-installed"
    enabled = CACHE / "starter-seed-enabled"
    if not installed.is_file():
        return
    version = installed.read_bytes()
    if enabled.is_file() and enabled.read_bytes() == version:
        return
    expected = json.loads(version)["addons"]
    xbmc.executebuiltin("UpdateLocalAddons", True)
    monitor = xbmc.Monitor()

    def detail(addon):
        result = rpc("GetAddonDetails", addon, properties=["enabled", "version", "path"])
        data = (result or {}).get("addon", {})
        if (data.get("version") == expected[addon]["version"]
                and Path(xbmcvfs.translatePath(data.get("path", ""))).resolve()
                == (STORAGE_ADDONS / addon).resolve()):
            return data
        return {}

    for _ in range(20):
        for addon in expected:
            data = detail(addon)
            if data and not data["enabled"]:
                rpc("SetAddonEnabled", addon, enabled=True)
        if all(detail(addon).get("enabled") for addon in expected):
            temporary = enabled.with_suffix(".tmp")
            with temporary.open("wb") as stream:
                stream.write(version)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(enabled)
            fd = os.open(CACHE, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            xbmc.log("ION Legacy browser starters registered and enabled", xbmc.LOGINFO)
            return
        if monitor.waitForAbort(0.5):
            return
    xbmc.log("ION Legacy starter registration incomplete, will retry at next startup", xbmc.LOGERROR)

if __name__ == "__main__":
    register()
