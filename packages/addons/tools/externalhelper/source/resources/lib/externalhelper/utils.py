# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026-present Team LibreELEC (https://libreelec.tv)

import json
import os
from pathlib import Path
import subprocess

import xbmc
import xbmcaddon
import xbmcgui

ADDON_ID = 'tools.externalhelper'
addon = xbmcaddon.Addon(ADDON_ID)
settings = addon.getSettings()
RUN_EXTERNAL = os.path.join(addon.getAddonInfo('path'), 'bin', 'kodi-run-external')

DISPLAYCONFIG_DEFAULT = 'default'
DISPLAYCONFIG_4K = '3840x2160'
DISPLAYCONFIG_HD = '1920x1080'
DISPLAYCONFIG_720 = '1280x720'

def get_kodi_setting(setting: str):
    query = '{"jsonrpc":"2.0", "method":"Settings.GetSettingValue", "params":{"setting":"' + setting + '"}, "id":1}'

    rpc_result = xbmc.executeJSONRPC(query)
    json_result = json.loads(rpc_result)

    if 'result' in json_result and 'value' in json_result['result']:
        return json_result['result']['value']
    else:
        return None


def get_confirm_start_setting() -> bool:
    return settings.getBool('confirmstart')


def get_display_config_setting() -> str | None:
    config = settings.getInt('displayconfig')
    match config:
        case 0:
            return DISPLAYCONFIG_DEFAULT
        case 1:
            return DISPLAYCONFIG_4K
        case 2:
            return DISPLAYCONFIG_HD
        case 3:
            return DISPLAYCONFIG_720
        case 999:
            custom = settings.getString('customdisplayconfig').strip()
            if custom == '':
                return None
            else:
                return custom
        case _:
            xbmc.log(f'invalid displayconfig {config}', xbmc.LOGERROR)
            return None


def get_kodi_keyboard_layout() -> str | None:
    return get_kodi_setting('input.libinputkeyboardlayout')


def translate_kodi_audio_device(device: str | None) -> str | None:
    if device is None:
        return None

    device = device.split('|')[0]

    if device.startswith('PULSE:') or device.startswith('PIPEWIRE:'):
        return device
    elif device.startswith('ALSA:'):
        alsadev = device[5:]
        if alsadev == '@' or alsadev == '@:':
            return 'ALSA:sysdefault'
        elif alsadev.startswith('@:'):
            devpos = alsadev.find(',DEV=')
            if devpos >= 0:
                dev = alsadev[2:devpos]
            else:
                dev = alsadev[2:]
            if len(dev) > 0:
                return f'ALSA:sysdefault:{dev}'
            else:
                return 'ALSA:sysdefault'
        else:
            return device
    else:
        return 'ALSA:sysdefault'


def get_kodi_audio_device() -> str | None:
    device = get_kodi_setting('audiooutput.audiodevice')
    translated_device = translate_kodi_audio_device(device)
    xbmc.log(f'audio device {device} translated to {translated_device}', xbmc.LOGDEBUG)
    return translated_device


def get_audio_device() -> str | None:
    if settings.getBool('customaudio'):
        audiodev = settings.getString('customaudiodevice')
        if audiodev is None:
            return None
        audiodev = audiodev.strip()
        if audiodev.strip() == '':
            return None
        xbmc.log(f'using custom audio device {audiodev}')
        return audiodev
    else:
        return get_kodi_audio_device()

def get_screensaver_timeout_setting() -> str | None:
    config = settings.getInt('screensavertimeout')
    if config == 0:
        return None
    else:
        return str(config * 60)


def is_ion_legacy():
    try:
        release = Path('/etc/os-release').read_text(encoding='utf-8')
    except OSError:
        return False
    return any(line in ('DISTRO_DEVICE="ION-legacy"', 'DISTRO_DEVICE=ION-legacy') for line in release.splitlines())


def ion_session_helper():
    return Path('/usr/lib/ion-legacy/external-session')


def selected_gpu_profile():
    profile = subprocess.check_output(
        ['/usr/lib/ion-legacy/gpu-runtime-profile'], text=True, timeout=5).strip()
    if profile not in {'nvidia-340', 'nvidia-580', 'mesa'}:
        raise ValueError('Unknown active graphics profile')
    return profile


def choose_external_alsa(profile, preference, audiodevice, hdmi_names=()):
    # Never infer the sound device from the graphics vendor.
    alsa = (audiodevice or '')[5:] if (audiodevice or '').startswith('ALSA:') else ''
    if preference == 'auto':
        preference = 'hdmi' if profile == 'nvidia-340' else 'kodi'
    if preference == 'pulse':
        return None
    if preference == 'kodi':
        if profile == 'nvidia-340':
            return alsa or None
        if not alsa:
            # Kodi can use PulseAudio rather than an ALSA PCM. On machines
            # exposing exactly one HDMI PCM, reuse that unambiguous output.
            # Never guess when multiple HDMI devices are advertised.
            names = sorted(set(hdmi_names))
            return names[0] if len(names) == 1 else None
        # Kodi's saved ALSA choice may refer to a different machine. Never
        # hand a stale HDMI PCM to the external PulseAudio session.
        if alsa.startswith('hdmi:CARD='):
            names = sorted(set(hdmi_names))
            if alsa in names:
                return alsa
            if len(names) == 1:
                return names[0]
            # Multiple HDMI PCMs: do not guess a connector or abort the app.
            # Leave dedicated ALSA routing disabled; the normal PulseAudio
            # path can handle the current machine without a stale PCM.
            return None
        return alsa
    if preference != 'hdmi':
        raise ValueError('Unknown external audio preference')
    if profile == 'nvidia-340':
        return 'hdmi:CARD=NVidia,DEV=0'
    # Explicit Kodi HDMI choice wins. Otherwise only an unambiguous listed PCM
    # is safe to select; listing is not a test of connection or playback.
    names = sorted(set(hdmi_names))
    if alsa in names:
        return alsa
    if len(names) == 1:
        return names[0]
    # No unique HDMI device: avoid passing a stale/guessed PCM to the
    # external session. This keeps app startup working across PCs.
    return None


def listed_hdmi_pcm():
    import re
    result = subprocess.run(['aplay', '-L'], capture_output=True, text=True,
                            timeout=5, check=True)
    return [line for line in result.stdout.splitlines()
            if re.fullmatch(r'hdmi:CARD=[A-Za-z0-9_-]+,DEV=[0-9]+', line)]


def starter_display_policy(profile, resolution, refresh, app, displayconfig):
    options = {}
    if resolution == 'auto':
        if profile == 'nvidia-340':
            options['KODI_DISPLAY_CONFIG'] = DISPLAYCONFIG_HD
    elif resolution and resolution != 'default':
        options['KODI_DISPLAY_CONFIG'] = resolution
    elif displayconfig in (DISPLAYCONFIG_HD, DISPLAYCONFIG_720, DISPLAYCONFIG_4K):
        options['KODI_DISPLAY_CONFIG'] = displayconfig
    if refresh == 'auto' and profile == 'nvidia-340':
        refresh = '59.94' if app == 'org.mozilla.firefox' else '60.00'
    if refresh in {'23.98', '24.00', '25.00', '29.97', '30.00', '50.00', '59.94', '60.00'}:
        options['ION_EXTERNAL_REFRESH'] = refresh
    return options


def ion_session_options(app, displayconfig, audiodevice, pulseaudio):
    profile = selected_gpu_profile()
    options = starter_display_policy(profile, settings.getString('ion_resolution'),
                                     settings.getString('ion_refresh'), app, displayconfig)
    if pulseaudio and settings.getBool('ion_audio_release'):
        audio = settings.getString('ion_audio')
        names = listed_hdmi_pcm() if profile != 'nvidia-340' and audio in ('hdmi', 'kodi', 'auto') else ()
        device = choose_external_alsa(profile, audio, audiodevice, names)
        if device:
            options['ION_EXTERNAL_ALSA'] = device
        options['ION_EXTERNAL_RATE'] = settings.getString('ion_rate') or '48000'
        options['ION_EXTERNAL_CHANNELS'] = settings.getString('ion_channels') or '2'
    if settings.getString('ion_return') == 'background':
        players = json.loads(xbmc.executeJSONRPC(
            '{"jsonrpc":"2.0","method":"Player.GetActivePlayers","id":1}'))
        if (app not in ('com.google.Chrome', 'rocks.shy.VacuumTube')
                and players.get('result') == [] and 'ION_EXTERNAL_ALSA' not in options
                and 'ION_EXTERNAL_REFRESH' not in options and 'KODI_DISPLAY_CONFIG' not in options):
            options['ION_EXTERNAL_KEEP_KODI'] = '1'
    return options


def run_external_program(
    executable: str,
    args: list | None = None,
    env: dict | None = None,
    name: str = '',
    wayland: bool = True,
    pulseaudio: bool = False,
    pulseaudio_channels: int | None = None,
    audiodevice: str | None = None,
    displayconfig: str | None = None,
    app: str | None = None,
) -> bool:
    addon = xbmcaddon.Addon(ADDON_ID)

    if get_confirm_start_setting():
        message = addon.getLocalizedString(30000).format(name=name)
        ok = xbmcgui.Dialog().yesno(name, message)
        if not ok:
            return False

    # try to determine keyboard layout
    layout = get_kodi_keyboard_layout()
    if audiodevice is None:
        audiodevice = get_audio_device()
    if displayconfig is None:
        displayconfig = get_display_config_setting()

    screensaver_timeout = get_screensaver_timeout_setting()

    environment = {}

    if is_ion_legacy():
        display = os.environ.get('DISPLAY')
        try:
            gbm = Path('/run/libreelec/ion-windowing').read_text().strip() == 'gbm'
        except OSError:
            gbm = False
        if gbm:
            display = ':0'
        if not display or settings.getString('ion_session') == 'wayland':
            xbmcgui.Dialog().notification(name, addon.getLocalizedString(30303),
                                          xbmcgui.NOTIFICATION_ERROR)
            return False
        helper = ion_session_helper()
        if not helper.is_file():
            xbmc.log('ION X11 session helper is missing', xbmc.LOGERROR)
            return False
        environment.update(env or {})
        environment.update(DISPLAY=display, XDG_SESSION_TYPE='x11',
                           KODI_EXTERNAL_SESSION='plain', ION_EXTERNAL_X11='1',
                           ION_EXTERNAL_MANAGED='1')
        for key in ('XAUTHORITY', 'PULSE_SERVER', 'PULSE_RUNTIME_PATH', 'HOME',
                    'XDG_DATA_HOME', 'XDG_CONFIG_HOME', 'FLATPAK_USER_DIR'):
            if os.environ.get(key):
                environment[key] = os.environ[key]
        if layout:
            environment['KODI_KEYBOARD_LAYOUT'] = layout
        try:
            environment.update(ion_session_options(app, displayconfig, audiodevice, pulseaudio))
            if gbm:
                environment.pop('ION_EXTERNAL_KEEP_KODI', None)
            # Private browser sessions require a dedicated ALSA PCM for audio.
            # If HDMI selection is ambiguous, start without audio instead of
            # submitting a session that the external-session helper rejects.
            if (app in ('rocks.shy.VacuumTube', 'com.google.Chrome')
                    and environment.get('KODI_FLATPAK_PULSEAUDIO') == 'yes'
                    and not environment.get('ION_EXTERNAL_ALSA')):
                environment['KODI_FLATPAK_PULSEAUDIO'] = 'no'
                xbmc.log('ION private browser: no unique ALSA PCM; starting without audio', xbmc.LOGWARNING)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            xbmc.log(f'External audio/display selection failed: {error}', xbmc.LOGERROR)
            xbmcgui.Dialog().notification(name, str(error), xbmcgui.NOTIFICATION_ERROR)
            return False
        cmd = ['systemd-run', '-u', 'kodi-run-external', '--collect',
               '-p', 'Type=exec', '-p', 'KillMode=control-group', '-p', 'TimeoutStopSec=30s',
               '-p', 'Slice=system-ionbrowser.slice',
               '-p', f'ExecStopPost=/usr/bin/python3 {helper} cleanup']
        cmd += [f'-E{key}={value}' for key, value in environment.items()]
        cmd += ['/usr/bin/python3', str(helper), 'run',
                os.path.join(addon.getAddonInfo('path'), 'bin', 'start-plain-session'),
                executable, *(args or [])]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        except (OSError, subprocess.SubprocessError) as error:
            xbmc.log(f'ION X11 session submission failed: {error}', xbmc.LOGERROR)
            xbmcgui.Dialog().notification(name, addon.getLocalizedString(30304),
                                          xbmcgui.NOTIFICATION_ERROR)
            return False
        if result.returncode:
            xbmc.log(
                f'ION X11 session submission failed (exit {result.returncode}): '
                f'{result.stderr.strip() or result.stdout.strip()}',
                xbmc.LOGERROR)
            xbmcgui.Dialog().notification(name, addon.getLocalizedString(30304),
                                          xbmcgui.NOTIFICATION_ERROR)
            return False
        # A successful systemd-run submission does not mean the Flatpak launched.
        # The unit's later failures are recorded in the system journal.
        xbmc.log('ION X11 external session submitted to kodi-run-external.service', xbmc.LOGINFO)
        return True

    if displayconfig is not None:
        environment['KODI_DISPLAY_CONFIG'] = displayconfig
    if layout is not None:
        environment['KODI_KEYBOARD_LAYOUT'] = layout
    if audiodevice is not None:
        environment['KODI_AUDIO_DEVICE'] = audiodevice
    if wayland:
        environment['KODI_EXTERNAL_SESSION'] = 'wayland'
    else:
        environment['KODI_EXTERNAL_SESSION'] = 'plain'
    if screensaver_timeout is not None:
        environment['KODI_SCREENSAVER_TIMEOUT'] = screensaver_timeout
    if pulseaudio:
        environment['KODI_FLATPAK_PULSEAUDIO'] = 'yes'
        if pulseaudio_channels is not None:
            environment['KODI_FLATPAK_PULSEAUDIO_CHANNELS'] = str(pulseaudio_channels)
    else:
        environment['KODI_FLATPAK_PULSEAUDIO'] = 'no'

    if env is not None:
        environment.update(env)

    cmd = ['systemd-run', '-u', 'kodi-run-external']

    for k, v in environment.items():
        cmd.append(f'-E{k}={v}')

    cmd.append(RUN_EXTERNAL)
    cmd.append(executable)

    if args is not None:
        cmd.extend(args)

    xbmc.log(f'starting {cmd!r}')

    result = subprocess.run(cmd, shell=False, close_fds=True, capture_output=True, text=True)
    if result.returncode != 0:
        xbmc.log(f'failed to start {cmd!r}: {result.stderr.strip()}', xbmc.LOGERROR)
    return result.returncode == 0
