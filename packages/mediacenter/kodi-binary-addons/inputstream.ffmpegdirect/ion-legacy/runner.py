# SPDX-License-Identifier: GPL-2.0-or-later
"""Remove only abandoned ION Timeshift sessions from the add-on's local buffer."""

from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import re
import stat

import xbmcaddon
import xbmcvfs

DEFAULT = "special://userdata/addon_data/inputstream.ffmpegdirect/timeshift"
SESSION = r"ffmpegdirect-ion-v1-[0-9]{1,10}"
SESSION_V2 = re.compile(r"ffmpegdirect-ion-v2-[0-9a-f]{32}")
INDEX = re.compile(SESSION + r"\.idx")
SEGMENT = re.compile(r"(" + SESSION + r")-[0-9]{8,10}\.seg")
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
OWNER = b"ION Legacy FFmpeg Direct timeshift v1\n"


def mount_id(descriptor):
    with open(f"/proc/self/fdinfo/{descriptor}", encoding="ascii") as info:
        return next(line.split()[1] for line in info if line.startswith("mnt_id:"))


@contextmanager
def locked_owner(directory, session, version=1):
    marker = session + ".idx.ion-owner" if version == 1 else ".ion-owner"
    prefix = OWNER if version == 1 else b"ION Legacy FFmpeg Direct timeshift v2\n"
    expected = prefix + session.encode("ascii") + b"\n"
    with os.fdopen(os.open(marker, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory), "rb") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        info = os.fstat(stream.fileno())
        yield (stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.geteuid()
               and stream.read(len(expected) + 1) == expected)


def cleanup_session(directory, name, local_mount):
    try:
        session = os.open(name, DIRECTORY_FLAGS, dir_fd=directory)
    except OSError:
        return
    try:
        info = os.fstat(session)
        if info.st_uid != os.geteuid() or info.st_mode & 0o022 or mount_id(session) != local_mount:
            return
        with locked_owner(session, name, version=2) as owned:
            if not owned:
                return
            entry_pattern = re.compile(re.escape(name) + r"(?:\.idx|-[0-9]{8,10}\.seg)")
            with os.scandir(session) as entries:
                payloads = []
                for entry in entries:
                    if entry.name == ".ion-owner":
                        continue
                    file_info = entry.stat(follow_symlinks=False)
                    if (not entry_pattern.fullmatch(entry.name) or not stat.S_ISREG(file_info.st_mode) or
                            file_info.st_nlink != 1 or file_info.st_uid != os.geteuid()):
                        return
                    payloads.append(entry.name)
            for entry in payloads:
                os.unlink(entry, dir_fd=session)
            os.unlink(".ion-owner", dir_fd=session)
            current = os.stat(name, dir_fd=directory, follow_symlinks=False)
            if (info.st_dev, info.st_ino) == (current.st_dev, current.st_ino):
                os.rmdir(name, dir_fd=directory)
    except OSError:
        return
    finally:
        os.close(session)


def cleanup(setting, profile, translate, storage=Path("/storage")):
    # Custom paths still work for playback. The startup service never cleans them.
    if setting not in (DEFAULT, DEFAULT + "/"):
        return
    try:
        private = Path(translate(profile))
        target = Path(translate(DEFAULT))
        relative = target.relative_to(storage)
    except (TypeError, ValueError):
        return
    if (target != private / "timeshift" or ".." in relative.parts or relative.parts[:1] != (".kodi",) or
            relative.parts[-3:] != ("addon_data", "inputstream.ffmpegdirect", "timeshift")):
        return

    opened = []
    try:
        directory = os.open(storage, DIRECTORY_FLAGS)
        opened.append(directory)
        local_mount = mount_id(directory)
        for part in relative.parts:
            directory = os.open(part, DIRECTORY_FLAGS, dir_fd=directory)
            opened.append(directory)
            info = os.fstat(directory)
            if info.st_uid != os.geteuid() or info.st_mode & 0o022 or mount_id(directory) != local_mount:
                return

        with os.scandir(directory) as entries:
            regular = set()
            sessions_v2 = []
            for entry in entries:
                info = entry.stat(follow_symlinks=False)
                if stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.geteuid():
                    regular.add(entry.name)
                elif stat.S_ISDIR(info.st_mode) and SESSION_V2.fullmatch(entry.name):
                    sessions_v2.append(entry.name)
        for session in sessions_v2:
            cleanup_session(directory, session, local_mount)
        sessions = {name[:-4]: [] for name in regular if INDEX.fullmatch(name) and name + ".ion-owner" in regular}
        for name in regular:
            match = SEGMENT.fullmatch(name)
            if match and match[1] in sessions:
                sessions[match[1]].append(name)
        for session in sorted(sessions):
            with locked_owner(directory, session) as owned:
                if owned:
                    for segment in sorted(sessions[session]):
                        os.unlink(segment, dir_fd=directory)
                    os.unlink(session + ".idx", dir_fd=directory)
                    os.unlink(session + ".idx.ion-owner", dir_fd=directory)
    except (OSError, StopIteration, UnicodeError):
        return
    finally:
        for directory in reversed(opened):
            os.close(directory)


if __name__ == "__main__":
    addon = xbmcaddon.Addon()
    cleanup(addon.getSetting("timeshiftBufferPath"), addon.getAddonInfo("profile"), xbmcvfs.translatePath)
