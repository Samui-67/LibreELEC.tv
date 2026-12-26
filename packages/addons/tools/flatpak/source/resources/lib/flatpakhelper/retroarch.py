# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026-present Team LibreELEC (https://libreelec.tv)
"""Fill the RetroArch playlists from one folder per console.

Cores are downloaded on the device, from the server RetroArch itself uses.
BIOS files are never downloaded, only their absence is reported.
"""

import io
import json
import os
import re
import tempfile
import urllib.request
import zipfile
import zlib
from pathlib import Path
from typing import Callable, NamedTuple

APP_ID = 'org.libretro.RetroArch'
CORE_URL = 'https://buildbot.libretro.com/nightly/linux/x86_64/latest/'
ASSET_URL = 'https://buildbot.libretro.com/assets/system/'
CORE_LIMIT = 200 * 1024 * 1024
DISC = ('cue', 'chd', 'm3u', 'pbp', 'iso', 'ccd')


class System(NamedTuple):
    folder: str
    playlist: str
    core: str
    light_core: str  # for processors without SSE4.2
    extensions: tuple
    bios: tuple = ()  # one of these is enough
    bios_required: bool = False
    assets: str = ''  # free data files of the core: a folder, the archive has its name


SYSTEMS = (
    System('nes', 'Nintendo - Nintendo Entertainment System', 'fceumm', 'fceumm', ('nes', 'unf', 'unif', 'zip', '7z')),
    System('snes', 'Nintendo - Super Nintendo Entertainment System', 'snes9x', 'snes9x2010',
           ('sfc', 'smc', 'swc', 'fig', 'zip', '7z')),
    System('gb', 'Nintendo - Game Boy', 'gambatte', 'gambatte', ('gb', 'zip', '7z')),
    System('gbc', 'Nintendo - Game Boy Color', 'gambatte', 'gambatte', ('gbc', 'gb', 'zip', '7z')),
    System('gba', 'Nintendo - Game Boy Advance', 'mgba', 'gpsp', ('gba', 'zip', '7z')),
    System('n64', 'Nintendo - Nintendo 64', 'mupen64plus_next', 'mupen64plus_next', ('n64', 'v64', 'z64', 'zip', '7z')),
    System('mastersystem', 'Sega - Master System - Mark III', 'genesis_plus_gx', 'picodrive', ('sms', 'zip', '7z')),
    System('megadrive', 'Sega - Mega Drive - Genesis', 'genesis_plus_gx', 'picodrive',
           ('md', 'gen', 'smd', 'bin', 'zip', '7z')),
    System('gamegear', 'Sega - Game Gear', 'genesis_plus_gx', 'genesis_plus_gx', ('gg', 'zip', '7z')),
    System('megacd', 'Sega - Mega-CD - Sega CD', 'genesis_plus_gx', 'picodrive', DISC,
           ('bios_CD_E.bin', 'bios_CD_U.bin', 'bios_CD_J.bin'), True),
    System('psx', 'Sony - PlayStation', 'pcsx_rearmed', 'pcsx_rearmed', DISC,
           ('scph5502.bin', 'scph5501.bin', 'scph5500.bin')),
    System('dreamcast', 'Sega - Dreamcast', 'flycast', 'flycast', ('gdi', 'cdi', 'chd', 'cue', 'm3u'),
           ('dc/dc_boot.bin',)),
    System('psp', 'Sony - PlayStation Portable', 'ppsspp', 'ppsspp', ('iso', 'cso', 'chd', 'pbp'), assets='PPSSPP'),
    System('pcengine', 'NEC - PC Engine - TurboGrafx 16', 'mednafen_pce_fast', 'mednafen_pce_fast', ('pce', 'zip', '7z')),
    System('atari2600', 'Atari - 2600', 'stella2014', 'stella2014', ('a26', 'bin', 'zip', '7z')),
)

# RetroArch reads its own defaults only while no configuration exists. The ION
# session writes one first, so these paths ended up in empty folders.
APP_PATHS = {
    'content_database_path': ('database/rdb', '/app/share/libretro/database/rdb'),
    'cheat_database_path': ('cheats', '/app/share/libretro/database/cht'),
    'joypad_autoconfig_dir': ('autoconfig', '/app/share/libretro/autoconfig'),
    'libretro_info_path': ('cores', '/app/share/libretro/info'),
    'overlay_directory': ('overlays', '/app/share/libretro/overlays'),
    'video_shader_dir': ('shaders', '/app/share/libretro/shaders'),
    'video_filter_dir': ('filters/video', '/app/lib/retroarch/filters/video'),
    'audio_filter_dir': ('filters/audio', '/app/lib/retroarch/filters/audio'),
}

# RetroArch language numbers
LANGUAGES = {
    'en': 0, 'ja': 1, 'fr': 2, 'es': 3, 'de': 4, 'it': 5, 'nl': 6, 'pt': 8, 'ru': 9, 'ko': 10, 'zh': 12,
    'pl': 14, 'vi': 15, 'ar': 16, 'el': 17, 'tr': 18, 'sk': 19, 'fi': 23, 'id': 24, 'sv': 25, 'uk': 26, 'cs': 27,
}


class Result(NamedTuple):
    games: int
    failed_cores: list
    missing_bios: list  # (System, required)


def light_processor(cpuinfo: str = '/proc/cpuinfo') -> bool:
    try:
        text = Path(cpuinfo).read_text(encoding='utf-8', errors='replace')
    except OSError:
        return False
    match = re.search(r'^flags\s*:(.*)$', text, re.M)
    return match is not None and 'sse4_2' not in match.group(1).split()


def write_file(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix='.ion-')
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.chmod(temporary, path.stat().st_mode & 0o777 if path.exists() else 0o644)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


def fetch(url: str, limit: int) -> bytes:
    with urllib.request.urlopen(url, timeout=20) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f'{url} is too large')
    return data


class RetroArchLibrary:
    def __init__(self, home: str = '/storage', light: bool | None = None, fetch: Callable = fetch):
        self.config = Path(home, '.var/app', APP_ID, 'config/retroarch')
        self.games = Path(home, 'emulators')
        self.home = home
        self.light = light_processor() if light is None else light
        self.fetch = fetch
        self.index = None

    # configuration

    def _value(self, text: str, key: str) -> str | None:
        found = re.findall(rf'^[ \t]*{key}[ \t]*=[ \t]*"?([^"\r\n]*)"?', text, re.M)
        return found[-1] if found else None

    def _set(self, text: str, key: str, value: str) -> str:
        text = re.sub(rf'^[ \t]*{key}[ \t]*=.*(?:\r?\n|$)', '', text, flags=re.M)
        if text and not text.endswith('\n'):
            text += '\n'
        return f'{text}{key} = "{value}"\n'

    def _unused(self, value: str | None, folder: str) -> bool:
        """The setting still names RetroArch's own folder and nothing is in it."""
        if value in (None, '', 'default'):
            return True
        path = self.config / folder
        if Path(re.sub(r'^~(?=/)', lambda _: self.home, value)) != path:
            return False
        return not any(p.is_file() for p in path.rglob('*'))

    def prepare_config(self, defaults: str, language: str) -> None:
        path = self.config / 'retroarch.cfg'
        if path.exists():
            text = original = path.read_text(encoding='utf-8')
        else:
            original = None
            text = self._set(defaults, 'user_language', str(LANGUAGES.get(language, 0)))
            if self.light:
                text = self._set(text, 'menu_shader_pipeline', '0')
        for key, (folder, wanted) in APP_PATHS.items():
            value = self._value(text, key)
            # The core folder holds cores, never the information files.
            moved = key == 'libretro_info_path' and value and Path(
                re.sub(r'^~(?=/)', lambda _: self.home, value)) == self.config / 'cores'
            if value != wanted and (moved or self._unused(value, folder)):
                text = self._set(text, key, wanted)
        bios = str(self.games / 'bios')
        if self._value(text, 'system_directory') != bios and self._unused(
                self._value(text, 'system_directory'), 'system'):
            text = self._set(text, 'system_directory', bios)
        if text != original:
            write_file(path, text.encode())

    def bios_folder(self) -> Path:
        path = self.config / 'retroarch.cfg'
        value = self._value(path.read_text(encoding='utf-8'), 'system_directory') if path.exists() else None
        if value in (None, '', 'default'):
            return self.games / 'bios'
        return Path(re.sub(r'^~(?=/)', lambda _: self.home, value))

    # games

    def create_folders(self) -> None:
        for name in ('bios', *(s.folder for s in SYSTEMS)):
            (self.games / name).mkdir(parents=True, exist_ok=True)

    def find_games(self, system: System) -> list:
        found = []
        for root, dirs, files in os.walk(self.games / system.folder):
            dirs[:] = sorted(d for d in dirs if not d.startswith('.'))
            found += [Path(root, f) for f in files if not f.startswith('.')
                      and f.rpartition('.')[2].lower() in system.extensions]
        # The discs of a set are started through its m3u file.
        parts = set()
        for path in found:
            if path.suffix.lower() == '.m3u':
                for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
                    if line.strip() and not line.startswith('#'):
                        parts.add(Path(os.path.normpath(path.parent / line.strip())))
        return sorted((p for p in found if p not in parts), key=lambda p: p.stem.lower())

    def update_playlist(self, system: System, games: list, core: Path | None) -> None:
        path = self.config / 'playlists' / f'{system.playlist}.lpl'
        data = {'version': '1.5', 'default_core_path': '', 'default_core_name': '', 'label_display_mode': 0,
                'right_thumbnail_mode': 0, 'left_thumbnail_mode': 0, 'sort_mode': 0, 'items': []}
        original = None
        if path.exists():
            original = path.read_text(encoding='utf-8')
            data = json.loads(original)
        elif not games:
            return
        folder = str(self.games / system.folder) + '/'
        wanted = {str(p): p for p in games}
        # Entries RetroArch or the user added stay as they are.
        items = [i for i in data['items'] if not i.get('path', '').startswith(folder)
                 or i['path'].partition('#')[0] in wanted]
        known = {i.get('path', '').partition('#')[0] for i in items}
        items += [{'path': name, 'label': p.stem, 'core_path': 'DETECT', 'core_name': 'DETECT', 'crc32': 'DETECT',
                   'db_name': f'{system.playlist}.lpl'} for name, p in wanted.items() if name not in known]
        data['items'] = items
        # A core chosen by the user has priority.
        current = data.get('default_core_path') or ''
        if core and (current in ('', 'DETECT') or not Path(current).is_file()):
            data['default_core_path'] = str(core)
            data['default_core_name'] = core.name.removesuffix('_libretro.so')
        text = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
        if text != original:
            write_file(path, text.encode())

    # cores

    def core(self, system: System, progress: Callable) -> Path:
        name = (system.light_core if self.light else system.core) + '_libretro.so'
        path = self.config / 'cores' / name
        if path.is_file():
            return path
        progress(system.playlist)
        if self.index is None:
            self.index = {}  # without a connection, do not wait again for each console
            lines = self.fetch(CORE_URL + '.index-extended', 1024 * 1024).decode().splitlines()
            self.index = {f[2]: f[1] for f in map(str.split, lines) if len(f) == 3}
        checksum = int(self.index[name + '.zip'], 16)
        archive = self.fetch(CORE_URL + name + '.zip', CORE_LIMIT)
        with zipfile.ZipFile(io.BytesIO(archive)) as content:
            if content.getinfo(name).file_size > CORE_LIMIT:
                raise ValueError(f'{name} is too large')
            data = content.read(name)
        # The index lists the checksum of the core, not of the archive.
        if zlib.crc32(data) != checksum:
            raise ValueError(f'{name}: wrong checksum')
        if not data.startswith(b'\x7fELF'):
            raise ValueError(f'{name} is not a core')
        write_file(path, data)
        return path

    def install_assets(self, system: System, progress: Callable) -> None:
        folder = self.bios_folder()
        target = folder / system.assets
        # Written last, so an interrupted download is repeated.
        marker = target / '.ion-complete'
        if marker.exists():
            return
        progress(system.playlist)
        with zipfile.ZipFile(io.BytesIO(self.fetch(f'{ASSET_URL}{system.assets}.zip', CORE_LIMIT))) as content:
            files = [m for m in content.infolist() if not m.is_dir()]
            if sum(m.file_size for m in files) > CORE_LIMIT:
                raise ValueError(f'{system.assets} is too large')
            for member in files:
                path = Path(os.path.normpath(folder / member.filename))
                if target not in path.parents:
                    raise ValueError(f'unexpected file {member.filename}')
                if not path.exists():
                    write_file(path, content.read(member))
        write_file(marker, b'')

    def update(self, progress: Callable = lambda name: None, log: Callable = lambda text: None) -> Result:
        self.create_folders()
        bios = self.bios_folder()
        count, failed, missing = 0, [], []
        for system in SYSTEMS:
            try:
                games = self.find_games(system)
                core = None
                if games:
                    count += len(games)
                    try:
                        core = self.core(system, progress)
                        if system.assets:
                            self.install_assets(system, progress)
                    except Exception as error:  # broken downloads fail in many ways
                        log(f'RetroArch core for {system.folder}: {error!r}')
                        failed.append(system)
                    if system.bios and not any((bios / name).is_file() for name in system.bios):
                        missing.append((system, system.bios_required))
                self.update_playlist(system, games, core)
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
                log(f'RetroArch playlist for {system.folder} left unchanged: {error}')
        return Result(count, failed, missing)
