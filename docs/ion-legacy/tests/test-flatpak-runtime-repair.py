#!/usr/bin/env python3
"""Actual addon methods, isolated Kodi/Flatpak mocks; no host downloads."""
from contextlib import nullcontext
from pathlib import Path
import sys
import types
from unittest.mock import Mock, patch
from subprocess import CompletedProcess

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "packages/addons/tools/flatpak/source/resources/lib"))
eh = types.ModuleType("externalhelper.utils")
eh.is_ion_legacy = Mock(return_value=True)
eh.settings = Mock()
eh.settings.getBool.return_value = True
externalhelper = types.ModuleType("externalhelper")
externalhelper.utils = eh
sys.modules["externalhelper"] = externalhelper
sys.modules["externalhelper.utils"] = eh
xbmc = types.ModuleType("xbmc")
xbmc.LOGERROR = 3
xbmc.LOGWARNING = 2
xbmc.log = Mock()
sys.modules["xbmc"] = xbmc
sys.modules["xbmcaddon"] = types.ModuleType("xbmcaddon")
sys.modules["xbmcgui"] = types.ModuleType("xbmcgui")
sys.modules["xbmcgui"].Dialog = Mock()
from flatpakhelper import flatpak as f
from flatpakhelper.gui import FlatpakGui

# Covered by test-retroarch-library.py; must not touch /storage here.
FlatpakGui.prepare_retroarch = Mock()

def ok(stdout=""):
    return CompletedProcess([], 0, stdout, "")

def bad():
    return CompletedProcess([], 1, "", "test failure")

fp = f.Flatpak("/mock/flatpak", "/mock/run")
with patch.object(f.os.path, "isfile", return_value=True),      patch.object(f.subprocess, "check_output", side_effect=["nvidia-340\n", "nvidia-340-108\n"]) as co:
    assert fp._graphics_driver(f.ION_RETROARCH, True) == ("nvidia-340", "nvidia-340-108")
    assert co.call_args.args[0] == [f.ION_GL_POLICY, "--driver", "nvidia-340", f.ION_RETROARCH, "1"]
with patch.object(fp, "_graphics_driver", return_value=("nvidia-340","nvidia-340-108")),      patch.object(fp, "app_scope", return_value="--system"):
    for app in f.ION_MANAGED:
        assert fp.required_graphics_runtime(app) == ("--system","nvidia-340-108")
    assert fp.required_graphics_runtime("unrelated.app") is None
    with patch.object(fp, "graphics_runtime_present", return_value=False):
        assert fp._transaction_driver() == "nvidia-340-108:default"
    with patch.object(fp, "graphics_runtime_present", return_value=True):
        assert fp._transaction_driver() == "nvidia-340-108:nvidia-580-196-11:default"
with patch.object(fp, "_graphics_driver", return_value=("mesa","default")), patch.object(fp, "app_scope", return_value="--system"):
    assert fp.required_graphics_runtime(f.ION_RETROARCH) == ("--system","default")
    with patch.object(fp, "graphics_runtime_present", return_value=False):
        assert fp._transaction_driver() == "default"
    with patch.object(fp, "graphics_runtime_present", side_effect=lambda scope, driver: driver == "nvidia-340-108"):
        assert fp._transaction_driver() == "default:nvidia-340-108"
with patch.object(fp, "_graphics_driver", return_value=("nvidia-340","default")), patch.object(fp, "app_scope", return_value="--system"):
    assert fp.required_graphics_runtime(f.ION_RETROARCH) == ("--system","default")

# Mesa branches come from the runtime of the application.
GL = "runtime/org.freedesktop.Platform.GL.default/x86_64/"
def installed(*refs, remote="https://dl.flathub.org/repo/"):
    def run(args):
        if "--show-runtime" in args:
            return ok("org.kde.Platform/x86_64/6.11\n")
        if "--show-metadata" in args:
            assert args[-1] == "runtime/org.kde.Platform/x86_64/6.11"
            return ok("[Runtime]\nname=org.kde.Platform\n[Extension org.freedesktop.Platform.GL]\n"
                      "versions = 26.08;26.08-extra;1.4\nversion = 1.4\n")
        if args[0] == "remotes":
            return ok(f"flathub {remote}\n")
        return ok() if args[-1] in refs else bad()
    return run
with patch.object(fp, "_run", side_effect=installed()):
    assert fp.default_graphics_refs("--system", f.ION_RETROARCH) == [GL + "26.08", GL + "26.08-extra"]
    assert not fp.default_graphics_present("--system", f.ION_RETROARCH)
with patch.object(fp, "_run", side_effect=installed(GL + "26.08")), \
     patch.object(fp, "_transaction_driver", return_value="default:nvidia-340-108"), \
     patch.object(fp, "_run_dbus", side_effect=[ok(), bad()]) as dbus:
    assert fp.default_graphics_present("--system", f.ION_RETROARCH)
    assert fp.install_default_graphics("--system", f.ION_RETROARCH), "missing codec variant must not block"
    assert [c.args[0][-1] for c in dbus.call_args_list] == [GL + "26.08", GL + "26.08-extra"]
    assert all(c.kwargs["driver"] == "default:nvidia-340-108" for c in dbus.call_args_list)
with patch.object(fp, "_run", side_effect=installed(remote="https://untrusted.invalid/repo")), \
     patch.object(fp, "_run_dbus") as dbus:
    assert not fp.install_default_graphics("--system", f.ION_RETROARCH)
    dbus.assert_not_called()
with patch.object(fp, "_graphics_driver", return_value=("nvidia-580","nvidia-580-196-11")),      patch.object(fp, "app_scope", return_value="--user"):
    assert fp.required_graphics_runtime(f.ION_FIREFOX) == ("--user","nvidia-580-196-11")
eh.is_ion_legacy.return_value = False
with patch.object(fp, "_graphics_driver") as gpu:
    assert fp.required_graphics_runtime(f.ION_RETROARCH) is None
    assert fp._transaction_driver() is None
    gpu.assert_not_called()
eh.is_ion_legacy.return_value = True

with patch.object(fp, "graphics_runtime_present", side_effect=[False, True]),      patch.object(fp, "_run", return_value=ok("flathub\thttps://dl.flathub.org/repo/\n")),      patch.object(fp, "_run_dbus", return_value=ok()) as dbus:
    assert fp.install_graphics_runtime("--system","nvidia-340-108")
    dbus.assert_called_once_with(["install","--system","--noninteractive","-y","flathub",
         "runtime/org.freedesktop.Platform.GL.nvidia-340-108/x86_64/1.4"], driver="nvidia-340-108")
with patch.object(fp, "graphics_runtime_present", return_value=False),      patch.object(fp, "_run", return_value=ok("flathub https://untrusted.invalid/repo\n")),      patch.object(fp, "_run_dbus") as dbus:
    assert not fp.install_graphics_runtime("--system","nvidia-340-108")
    dbus.assert_not_called()
with patch.object(fp, "graphics_runtime_present", return_value=False),      patch.object(fp, "_run", return_value=ok("flathub https://dl.flathub.org/repo/\n")),      patch.object(fp, "_run_dbus", return_value=bad()):
    assert not fp.install_graphics_runtime("--system","nvidia-340-108")
with patch.object(fp, "graphics_runtime_present", return_value=False),      patch.object(fp, "_run", return_value=ok("flathub https://dl.flathub.org/repo/\n")),      patch.object(fp, "_run_dbus", return_value=ok()):
    assert not fp.install_graphics_runtime("--system","nvidia-340-108")
assert not fp.install_graphics_runtime("--system","nvidia-unknown")
assert not fp.install_graphics_runtime("--invalid","nvidia-340-108")

with patch.object(fp, "_transaction_driver", return_value="nvidia-340-108"),      patch.object(fp, "app_scope", return_value="--system"),      patch.object(fp, "_run_dbus", return_value=ok()) as dbus:
    assert fp.install(f.ION_RETROARCH,"flathub")
    assert dbus.call_args.kwargs["driver"] == "nvidia-340-108"
    assert fp.update(f.ION_RETROARCH)
    assert dbus.call_args.kwargs["driver"] == "nvidia-340-108"
    assert fp.uninstall_unused("--system")
    assert dbus.call_args.kwargs["driver"] == "nvidia-340-108"
with patch.object(f.subprocess, "run", return_value=ok()) as run,      patch.object(f.os.path,"isfile",return_value=True):
    fp._run_dbus(["install","--system","test"],driver="nvidia-340-108")
    assert run.call_args.kwargs["env"]["FLATPAK_GL_DRIVERS"] == "nvidia-340-108"
    fp._run_dbus(["install","--system","test"])
    assert run.call_args.kwargs["env"] is None

gui = FlatpakGui.__new__(FlatpakGui)
gui.addon_name = "Flatpak"
gui.ls = lambda n: "Install {name}?"
gui.toast_error = Mock()
gui.progress_dialog = lambda _: nullcontext()
gui.flatpak = Mock()
gui.flatpak.get_commit.return_value = "installed"
gui.flatpak.start.return_value = True
dialog = sys.modules["xbmcgui"].Dialog.return_value
dialog.yesno.return_value = True
gui.flatpak.required_graphics_runtime.return_value = ("--system","nvidia-340-108")
gui.flatpak.graphics_runtime_present.return_value = False
gui.flatpak.install_graphics_runtime.return_value = True
assert gui.start(f.ION_RETROARCH)
dialog.yesno.assert_called_once()
gui.flatpak.install_graphics_runtime.assert_called_once_with("--system","nvidia-340-108")
gui.flatpak.start.assert_called_once()
gui.flatpak.start.reset_mock()
gui.flatpak.install_graphics_runtime.return_value = False
assert not gui.start(f.ION_RETROARCH)
gui.flatpak.start.assert_not_called()
gui.toast_error.assert_called_once()
gui.flatpak.install_graphics_runtime.reset_mock()
dialog.yesno.return_value = False
assert not gui.start(f.ION_RETROARCH)
gui.flatpak.install_graphics_runtime.assert_not_called()
gui.flatpak.start.assert_not_called()
dialog.yesno.reset_mock()
gui.flatpak.graphics_runtime_present.return_value = True
assert gui.start(f.ION_RETROARCH)
dialog.yesno.assert_not_called()
gui.flatpak.required_graphics_runtime.return_value = None
assert gui.start(f.ION_RETROARCH)
dialog.yesno.assert_not_called()
# Mesa missing: offer the repair, but never keep a browser from starting.
gui.flatpak.required_graphics_runtime.return_value = ("--system","default")
gui.flatpak.default_graphics_present.return_value = False
for answer, installed_ok in ((True, True), (True, False), (False, None)):
    dialog.yesno.return_value = answer
    gui.flatpak.install_default_graphics.reset_mock()
    gui.flatpak.install_default_graphics.return_value = installed_ok
    assert gui.start(f.ION_FIREFOX)
    assert gui.flatpak.install_default_graphics.called == answer
gui.flatpak.default_graphics_present.return_value = True
dialog.yesno.reset_mock()
assert gui.start(f.ION_RETROARCH)
dialog.yesno.assert_not_called()
# Run the actual start method, including the final session submission, for
# all managed apps. The same driver is used in the preflight and launch.
eh.run_external_program = Mock(return_value=True)
eh.settings.getString.return_value = "native"
with patch.object(fp, "get_application_info", return_value={"name":"Test","scope":"--system"}), \
     patch.object(fp, "_graphics_driver", return_value=("nvidia-340","nvidia-340-108")), \
     patch.object(f.os.path,"isfile",return_value=True), \
     patch.object(f.subprocess,"run",return_value=ok()) as check:
    for app in f.ION_MANAGED:
        assert fp.start(app)
        assert check.call_args.args[0][-1] == "nvidia-340-108"
        assert eh.run_external_program.call_args.kwargs["env"]["FLATPAK_GL_DRIVERS"] == "nvidia-340-108"
        assert eh.run_external_program.call_args.kwargs["app"] == app
        assert "--nosocket=wayland" in eh.run_external_program.call_args.kwargs["args"]
with patch.object(fp, "get_application_info", return_value={"name":"Test","scope":"--system"}), \
     patch.object(fp, "_graphics_driver", return_value=("mesa","default")), \
     patch.object(f.os.path,"isfile",return_value=True), \
     patch.object(f.subprocess,"run",return_value=ok()):
    assert fp.start(f.ION_RETROARCH)
    assert eh.run_external_program.call_args.kwargs["env"]["FLATPAK_GL_DRIVERS"] == "default"
print("FLATPAK_GRAPHICS_RUNTIME_REPAIR=PASS (four apps, Mesa/NVIDIA scopes, trusted exact ref, failure/cancel paths, transaction environment, GUI handoff)")
