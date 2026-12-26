# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026-present Team LibreELEC (https://libreelec.tv)

import configparser
import os
import re
import subprocess

import externalhelper.utils as eh
import xbmc


ION_FIREFOX = "org.mozilla.firefox"
ION_CHROMIUM = {"com.google.Chrome", "rocks.shy.VacuumTube"}
ION_RETROARCH = "org.libretro.RetroArch"
ION_MANAGED = ION_CHROMIUM | {ION_FIREFOX, ION_RETROARCH}
ION_GL_POLICY = "/usr/lib/ion-legacy/flatpak-gl-policy"
ION_NVIDIA_DRIVERS = {"nvidia-340-108", "nvidia-580-196-11"}
OFFICIAL_FLATHUB = {"https://dl.flathub.org/repo", "https://dl.flathub.org/repo/",
                    "https://flathub.org/repo", "https://flathub.org/repo/"}


class Flatpak:
    def __init__(self, flatpak_exe: str = 'flatpak', flatpak_run: str = 'flatpak'):
        self.flatpak = flatpak_exe
        self.flatpak_run = flatpak_run
        self.target = '--system'
        self.icondir = '/storage/flatpak/exports/share/icons/hicolor'

    def _run(self, args: list):
        cmd = [self.flatpak, *args]
        policy = '/usr/lib/ion-legacy/flatpak-gl-policy'
        if os.path.isfile(policy):
            cmd = [policy, '--exec', *cmd]
        return subprocess.run(cmd, capture_output=True, text=True)

    def _run_dbus(self, args: list, driver: str | None = None):
        cmd = ['dbus-run-session', '--', self.flatpak, *args]
        policy = '/usr/lib/ion-legacy/flatpak-gl-policy'
        if os.path.isfile(policy):
            cmd = [policy, '--exec', *cmd]
        env = None
        if driver is not None:
            env = dict(os.environ, FLATPAK_GL_DRIVERS=driver)
        return subprocess.run(cmd, capture_output=True, text=True, env=env)

    def _graphics_driver(self, appid: str, gpu: bool) -> tuple[str, str]:
        profile = subprocess.check_output(
            ['/usr/lib/ion-legacy/gpu-runtime-profile'], text=True).strip()
        if profile not in {'nvidia-340', 'nvidia-580', 'mesa'}:
            raise ValueError('Unsupported graphics profile')
        if os.path.isfile(ION_GL_POLICY):
            driver = subprocess.check_output(
                [ION_GL_POLICY, '--driver', profile, appid, '1' if gpu else '0'],
                text=True).strip()
        elif profile != 'nvidia-580':
            # Compatibility with older ION images predating the policy helper.
            driver = 'nvidia-340-108' if profile == 'nvidia-340' and not (
                appid == ION_RETROARCH and not gpu) else 'default'
        else:
            raise OSError('NVIDIA 580 policy helper missing')
        if driver != 'default' and driver not in ION_NVIDIA_DRIVERS:
            raise ValueError('Unsupported Flatpak graphics driver')
        return profile, driver

    def _transaction_driver(self) -> str | None:
        if not getattr(eh, 'is_ion_legacy', lambda: False)():
            return None
        # The official Flatpak active-gl-driver condition selects/downloads
        # graphics extensions during install/update. Supply our selected
        # native vendor even when a particular application uses software GL.
        # This is scoped to the transaction, not the host or app session.
        # One stick is used on many PCs: always include Mesa, and name the
        # vendor runtimes that are present so that none of them is pruned.
        try:
            _, driver = self._graphics_driver(ION_RETROARCH, True)
            drivers = [driver] + [other for other in sorted(ION_NVIDIA_DRIVERS)
                                  if other != driver and self.graphics_runtime_present('--user', other)]
            if 'default' not in drivers:
                drivers.append('default')
            return ':'.join(drivers)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            xbmc.log(f'ION Flatpak transaction graphics detection failed: {error}', xbmc.LOGWARNING)
            return None

    def required_graphics_runtime(self, appid: str) -> tuple[str, str] | None:
        if appid not in ION_MANAGED or not getattr(eh, 'is_ion_legacy', lambda: False)():
            return None
        _, driver = self._graphics_driver(appid, eh.settings.getBool('ion_gpu'))
        return self.app_scope(appid), driver

    def default_graphics_refs(self, scope: str, appid: str) -> list:
        # The runtime of the application names the Mesa branches it can use.
        runtime = self._run(['info', scope, '--show-runtime', appid])
        metadata = self._run(['info', '--show-metadata', f'runtime/{runtime.stdout.strip()}'])
        if runtime.returncode or metadata.returncode:
            return []
        parser = configparser.ConfigParser(interpolation=None, strict=False)
        parser.read_string(metadata.stdout)
        versions = parser.get('Extension org.freedesktop.Platform.GL', 'versions', fallback='')
        return [f'runtime/org.freedesktop.Platform.GL.default/x86_64/{version}'
                for version in versions.split(';') if re.fullmatch(r'\d\d\.\d\d(-extra)?', version)]

    def default_graphics_present(self, scope: str, appid: str) -> bool:
        refs = [ref for ref in self.default_graphics_refs(scope, appid) if not ref.endswith('-extra')]
        return all(self._run(['info', '--show-ref', ref]).returncode == 0 for ref in refs)

    def install_default_graphics(self, scope: str, appid: str) -> bool:
        if not self.official_flathub(scope):
            return False
        # The codec variant is optional, it must not block the base runtime.
        for ref in self.default_graphics_refs(scope, appid):
            result = self._run_dbus(['install', scope, '--noninteractive', '-y', 'flathub', ref],
                                    driver=self._transaction_driver())
            if result.returncode:
                xbmc.log(f'ION graphics runtime installation failed: {result.stderr.strip()}', xbmc.LOGERROR)
        return self.default_graphics_present(scope, appid)

    def official_flathub(self, scope: str) -> bool:
        # Do not introduce a new or arbitrary repository to repair a runtime.
        result = self._run(['remotes', scope, '--columns=name,url'])
        urls = [parts[1] for line in result.stdout.splitlines()
                if len(parts := line.split()) == 2 and parts[0] == 'flathub']
        if result.returncode or len(urls) != 1 or urls[0] not in OFFICIAL_FLATHUB:
            xbmc.log('ION graphics runtime: official Flathub remote not available in selected scope',
                     xbmc.LOGERROR)
            return False
        return True

    def graphics_runtime_present(self, scope: str, driver: str) -> bool:
        if scope not in ('--system', '--user') or driver not in ION_NVIDIA_DRIVERS:
            return False
        return subprocess.run(
            [ION_GL_POLICY, '--check-extension', scope, self.flatpak, driver],
            capture_output=True, text=True).returncode == 0

    def install_graphics_runtime(self, scope: str, driver: str) -> bool:
        if scope not in ('--system', '--user') or driver not in ION_NVIDIA_DRIVERS:
            return False
        if self.graphics_runtime_present(scope, driver):
            return True
        if not self.official_flathub(scope):
            return False
        ref = f'runtime/org.freedesktop.Platform.GL.{driver}/x86_64/1.4'
        result = self._run_dbus(['install', scope, '--noninteractive', '-y', 'flathub', ref],
                                driver=driver)
        if result.returncode:
            xbmc.log(f'ION graphics runtime installation failed: {result.stderr.strip()}', xbmc.LOGERROR)
            return False
        return self.graphics_runtime_present(scope, driver)

    def ion_scopes(self):
        if getattr(eh, 'is_ion_legacy', lambda: False)():
            return (self.target, '--user')
        return (self.target,)

    def app_scope(self, appid: str) -> str:
        # Keep the existing system install preferred when both are present.
        scopes = self.ion_scopes()
        if len(scopes) == 1:
            return scopes[0]
        for scope in scopes:
            if self._run(['info', scope, '-c', appid]).returncode == 0:
                return scope
        return self.target

    def install_remote(self, remote: str, url: str) -> bool:
        result = self._run(['remote-add', self.target, '--if-not-exists', remote, url])
        if result.returncode != 0:
            xbmc.log(f'failed to install repository: {result.stderr.strip()}', xbmc.LOGERROR)
        return result.returncode == 0

    def install(self, appid: str, remote: str, reinstall: bool = False) -> bool:
        if appid is None:
            xbmc.log('install: appid needs to be set')
            return False

        if remote is None:
            xbmc.log('install: remote needs to be set')
            return False

        args = ['install', self.app_scope(appid), '--noninteractive', '-y']
        if reinstall:
            args.append('--reinstall')
        args.extend([remote, appid])

        result = self._run_dbus(args, driver=self._transaction_driver())
        if result.returncode != 0:
            xbmc.log(f'failed to install {appid} from {remote}: {result.stderr.strip()}', xbmc.LOGERROR)
        else:
            xbmc.log(f'installed {appid}')
        return result.returncode == 0

    def uninstall_unused(self, scope: str | None = None) -> bool:
        ok = True
        for target in (scope,) if scope else (self.target,):
            result = self._run_dbus(['uninstall', target, '--noninteractive', '-y', '--unused'],
                                    driver=self._transaction_driver())
            if result.returncode:
                xbmc.log(f'failed to uninstall unused {target} runtimes: {result.stderr}', xbmc.LOGERROR)
                ok = False
        return ok

    def uninstall(self, appid: str, delete_data: bool = False) -> bool:
        if appid is None:
            xbmc.log('uninstall requires appid to be set')
            return False

        args = ['uninstall', self.app_scope(appid), '--noninteractive', '-y']
        if delete_data:
            args.append('--delete-data')
        args.append(appid)

        result = self._run_dbus(args, driver=self._transaction_driver())
        if result.returncode != 0:
            xbmc.log(f'failed to uninstall {appid}: {result.stderr.strip()}', xbmc.LOGERROR)
            return False
        else:
            xbmc.log(f'uninstall {appid} succeeded')

        return result.returncode == 0

    def update(self, appid: str | None = None) -> bool:
        ok = True
        scopes = (self.app_scope(appid),) if appid else self.ion_scopes()
        for scope in scopes:
            args = ['update', scope, '--noninteractive', '-y']
            if appid:
                args.append(appid)
            result = self._run_dbus(args, driver=self._transaction_driver())
            if result.returncode:
                xbmc.log(f'failed to update {appid or "applications"} in {scope}: {result.stderr.strip()}',
                         xbmc.LOGERROR)
                ok = False
        return ok

    def get_commit(self, appid: str, quiet: bool = False) -> str | None:
        for scope in self.ion_scopes():
            result = self._run(['info', scope, '-c', appid])
            if not result.returncode:
                return result.stdout.strip()
        if not quiet:
            xbmc.log(f'failed to check commit of {appid}: {result.stderr.strip()}')
        return None

    def is_installed(self, appid: str) -> bool:
        return self.get_commit(appid=appid, quiet=True) is not None

    def get_remote_commit(self, appid: str, remote: str) -> str | None:
        result = self._run(['remote-info', self.app_scope(appid), '-c', remote, appid])
        if result.returncode != 0:
            xbmc.log(f'failed to get remote info of {appid} form {remote}: {result.stderr.strip()}', xbmc.LOGERROR)
            return None

        commit = result.stdout.strip()
        return commit

    def get_installed_applications(self) -> list | None:
        apps = {}
        listed = False
        for scope in self.ion_scopes():
            result = self._run(
                ['list', scope, '--app', '--columns=name,application,version,origin,description,active']
            )
            if result.returncode:
                xbmc.log(f'failed to list {scope} Flatpak applications: {result.stderr}', xbmc.LOGERROR)
                continue
            listed = True
            for line in result.stdout.splitlines():
                columns = line.split('\t')
                if len(columns) == 6:
                    name, appid, version, origin, description, commit = columns
                    apps.setdefault(appid, dict(name=name, appid=appid, version=version,
                                                 origin=origin, description=description,
                                                 commit=commit, scope=scope))
        return list(apps.values()) if listed else None

    def get_application_info(self, appid: str) -> dict | None:
        apps = self.get_installed_applications()
        if apps is None:
            return None
        app = list(filter(lambda a: a['appid'] == appid, apps))
        if len(app) == 0:
            xbmc.log(f'cannot get info of {appid}')
            return None
        if len(app) > 1:
            xbmc.log(f'found {len(app)} applications matching {appid} but expected one', xbmc.LOGWARNING)
        return app[0]

    def get_application_name(self, appid: str) -> str | None:
        info = self.get_application_info(appid)
        if info is None:
            return None
        return info['name']

    def start(
        self,
        appid: str,
        args: list | None = None,
        env: dict | None = None,
        flatpak_args: list | None = None,
        run_env: dict | None = None,
        wayland: bool = True,
        pulseaudio: bool = True,
        pulseaudio_channels: int | None = None,
        audiodevice: str | None = None,
        displayconfig: str | None = None,
    ) -> bool:

        info = self.get_application_info(appid)
        if info is None:
            xbmc.log(f'start: failed to get app info of {appid}')
            return False

        name = info['name']
        scope = info['scope']

        ion = getattr(eh, 'is_ion_legacy', lambda: False)()
        ion_browser = ion and (appid == ION_FIREFOX or appid in ION_CHROMIUM)
        ion_retroarch = ion and appid == ION_RETROARCH
        if ion and appid in ION_CHROMIUM and scope != "--system":
            xbmc.log(f"ION {appid} requires the system Flatpak installation", xbmc.LOGERROR)
            return False
        if ion_browser or ion_retroarch:
            # The selected Xorg stack, not the distro device name, defines GL policy.
            gpu = eh.settings.getBool('ion_gpu')
            try:
                profile, driver = self._graphics_driver(appid, gpu)
            except (OSError, subprocess.SubprocessError, ValueError) as error:
                xbmc.log(f'ION graphics profile unavailable: {error}', xbmc.LOGERROR)
                return False
            legacy_gpu = profile == 'nvidia-340'
            wayland = False
            args = list(args or [])
            prohibited = {'--no-sandbox', '--disable-gpu-sandbox', '--disable-setuid-sandbox'}
            if any(arg.split('=', 1)[0] in prohibited for arg in args):
                xbmc.log('ION browser launcher contains an obsolete sandbox bypass', xbmc.LOGERROR)
                return False
            env = dict(env or {})
            flatpak_args = list(flatpak_args or [])
            run_env = dict(run_env or {})
            flatpak_args += ['--socket=x11', '--nosocket=wayland', '--die-with-parent']
            if pulseaudio:
                flatpak_args.append('--socket=pulseaudio')
            run_env['ION_EXTERNAL_FLATPAK'] = self.flatpak
            run_env['ION_EXTERNAL_APP'] = appid
            run_env['ION_EXTERNAL_FLATPAK_SCOPE'] = scope
            if appid == 'rocks.shy.VacuumTube':
                run_env['ION_EXTERNAL_H264'] = eh.settings.getString('ion_h264')
            try:
                if os.path.isfile(ION_GL_POLICY):
                    subprocess.run([ION_GL_POLICY, '--check-extension', scope, self.flatpak, driver],
                                   check=True)
            except (OSError, subprocess.SubprocessError) as error:
                xbmc.log(f'ION Flatpak graphics runtime unavailable: {error}', xbmc.LOGERROR)
                return False
            run_env['FLATPAK_GL_DRIVERS'] = driver
            if profile == 'nvidia-580' and not gpu:
                env['LIBGL_ALWAYS_SOFTWARE'] = '1'
            run_env['ION_EXTERNAL_GPU'] = '1' if gpu else '0'
        if ion_retroarch:
            wayland = False
            env.update(XDG_SESSION_TYPE='x11', QT_QPA_PLATFORM='xcb')
            if not any(arg in ('-f', '--fullscreen') for arg in args):
                args.append('--fullscreen')
        if ion_browser:
            backend = eh.settings.getString('ion_backend')
            if appid == ION_FIREFOX:
                env['MOZ_ENABLE_WAYLAND'] = '0'
                if legacy_gpu and gpu and backend != 'native':
                    env.update(MOZ_WEBRENDER='1', MOZ_ACCELERATED='1')
                elif not gpu:
                    env.update(MOZ_ACCELERATED='0', MOZ_WEBRENDER='0')
            else:
                args += ['--ozone-platform=x11']
                if legacy_gpu and gpu and backend != 'native':
                    args += ['--use-gl=angle', '--use-angle=gl']
                elif not gpu:
                    args += ['--disable-gpu']
                if eh.settings.getString('ion_decode') == 'software':
                    args += ['--disable-accelerated-video-decode']

        runargs = [scope]
        if env is not None:
            for k, v in env.items():
                runargs.append(f'--env={k}={v}')

        if flatpak_args is not None:
            runargs.extend(flatpak_args)

        runargs.append(appid)
        if args is not None:
            runargs.extend(args)

        flatpak_run_env = {}
        if pulseaudio:
            flatpak_run_env['KODI_FLATPAK_PULSEAUDIO'] = 'yes'
            if pulseaudio_channels is not None:
                flatpak_run_env['KODI_FLATPAK_PULSEAUDIO_CHANNELS'] = str(pulseaudio_channels)
        else:
            flatpak_run_env['KODI_FLATPAK_PULSEAUDIO'] = 'no'

        if run_env is not None:
            flatpak_run_env.update(run_env)

        return eh.run_external_program(
            executable=self.flatpak_run,
            args=runargs,
            env=flatpak_run_env,
            name=name,
            wayland=wayland,
            audiodevice=audiodevice,
            displayconfig=displayconfig,
            **({"app": appid, "pulseaudio": pulseaudio} if ion_browser or ion_retroarch else {}),
        )

    def find_application_icon(self, appid: str) -> str | None:
        for i in ['512x512', '256x256', '128x128', '64x64', '48x48', '32x32']:
            icon = os.path.join(self.icondir, i, 'apps', appid + '.png')
            if os.path.isfile(icon):
                return icon

        return None
