#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Static ION add-on diagnostics, not release approval."""
import argparse
from collections import Counter, deque
from fnmatch import fnmatchcase
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import runpy
import shlex
import struct
import subprocess
import tempfile
from typing import NamedTuple
import xml.etree.ElementTree as ET
import zipfile

INDEX = runpy.run_path(str(Path(__file__).with_name("ion-legacy-addon-index.py")))


def check(condition, message):
    if not condition:
        raise ValueError(message)

def process_diagnostics(args, returncode, stdout, stderr):
    def as_text(output):
        if isinstance(output, bytes):
            output = output.decode("utf-8", errors="backslashreplace")
        return output.rstrip() if output else "(empty)"

    return (f"Command: {shlex.join(map(str, args))}\n"
            f"Exit code: {returncode}\n"
            f"STDOUT:\n{as_text(stdout)}\nSTDERR:\n{as_text(stderr)}")

def failed_command(error, artifact=None):
    if isinstance(error, subprocess.TimeoutExpired):
        exit_code = f"timeout after {error.timeout}s"
    else:
        exit_code = error.returncode
    path = f"File: {artifact}\n" if artifact is not None else ""
    return (f"{path}Check: external image verification command must complete successfully\n"
            f"{process_diagnostics(error.cmd, exit_code, error.stdout, error.stderr)}")

def command(*args, artifact=None, binary=False, combine_output=False, **kwargs):
    env = kwargs.pop("env", {**os.environ, "LC_ALL": "C"})
    redirects = {"stderr": subprocess.PIPE}
    if "stdout" not in kwargs:
        redirects["stdout"] = subprocess.PIPE
    try:
        result = subprocess.run(args, text=not binary, env=env, check=True, **redirects, **kwargs)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        if binary and error.stdout:
            # Raw bytes can include protected file contents, not command diagnostics.
            error.stdout = f"(withheld {len(error.stdout)} bytes of extracted file data)"
        raise ValueError(failed_command(error, artifact)) from error
    if "stdout" in kwargs:
        return None
    output = result.stdout + result.stderr if combine_output else result.stdout
    return output if binary else output.strip()

def resolve_packed_path(entries, name):
    visited = set()
    while name in entries and name not in visited:
        visited.add(name)
        kind, target = entries[name]
        if kind.startswith("-"):
            return name
        if not kind.startswith("l"):
            break
        name = posixpath.normpath(target.lstrip("/") if target.startswith("/") else
                                  posixpath.join(posixpath.dirname(name), target))
    raise ValueError(f"missing packed executable or file: {name}")

def ion_gl_runtime_entries(entries, configure):
    # /var is writable at runtime. Only add the link made by this driver branch.
    _, marker, legacy = configure.partition(b'elif [ "${1}" = "nvidia-legacy" ]; then\n')
    check(marker and b"ln -sf /usr/lib/libGL_nvidia-legacy.so.1 /var/lib/libGL.so" in
          {line.strip() for line in legacy.split(b"\nelse\n", 1)[0].splitlines()},
          "the NVIDIA legacy Xorg setup does not create its libGL link")
    check(entries.get("usr/lib/libGL.so.1", ("", None))[1] == "/var/lib/libGL.so",
          "packed libGL.so.1 does not point to the Xorg-managed runtime link")
    runtime = {**entries, "var/lib/libGL.so": ("l", "/usr/lib/libGL_nvidia-legacy.so.1")}
    resolve_packed_path(runtime, "usr/lib/libGL.so.1")
    return runtime

def check_elf64_isa(binary):
    """Check declared x86-64 ISA requirements without relying on note rendering by readelf."""
    ident = binary.read(16)
    if not ident.startswith(b"\x7fELF"):
        return False
    check(len(ident) == 16 and ident[4] in (1, 2) and ident[5] in (1, 2) and ident[6] == 1,
          "invalid ELF identification")
    encoding = "<" if ident[5] == 1 else ">"
    initial = binary.read(4)
    check(len(initial) == 4, "truncated ELF header")
    kind, machine = struct.unpack(encoding + "HH", initial)
    if machine != 62:
        return False
    check(ident[4:6] == b"\x02\x01", "x86-64 ELF must be 64-bit little-endian")
    binary.seek(0, os.SEEK_END)
    size = binary.tell()

    def extent(offset, length, label):
        check(offset <= size and length <= size - offset, f"{label} extends beyond the ELF file")

    def record(fmt, offset, label):
        extent(offset, fmt.size, label)
        binary.seek(offset)
        return fmt.unpack(binary.read(fmt.size))

    header = struct.Struct("<16sHHIQQQIHHHHHH")
    (_, _, _, version, _, phoff, shoff, _, ehsize, phentsize, phnum,
     shentsize, shnum, shstrndx) = record(header, 0, "ELF header")
    check(kind in (1, 2, 3, 4) and version == 1 and ehsize == header.size, "invalid x86-64 ELF header")

    phdr = struct.Struct("<IIQQQQQQ")
    shdr = struct.Struct("<IIQQQQIIQQ")
    if shoff:
        check(shentsize == shdr.size and shoff >= header.size, "invalid ELF section header size or offset")
        section_zero = record(shdr, shoff, "ELF section zero")
        check(section_zero[1] == 0, "ELF section zero must be SHT_NULL")
        if not shnum:
            shnum = section_zero[5]
        if phnum == 0xffff:
            phnum = section_zero[7]
        if shstrndx == 0xffff:
            shstrndx = section_zero[6]
        check(shnum > 0 and shstrndx < shnum, "invalid ELF section count or name table index")
        extent(shoff, shentsize * shnum, "ELF section header table")
    else:
        check(shnum == 0 and shstrndx == 0 and phnum != 0xffff, "missing ELF section header table")
    if phnum:
        check(phoff >= header.size and phentsize == phdr.size, "invalid ELF program header size or offset")
        extent(phoff, phentsize * phnum, "ELF program header table")

    notes = set()
    for index in range(1, shnum):
        _, shtype, _, _, offset, length, _, _, alignment, _ = record(
            shdr, shoff + index * shentsize, f"ELF section {index}")
        if shtype != 8:  # SHT_NOBITS has no file contents.
            extent(offset, length, f"ELF section {index}")
        if shtype == 7:  # SHT_NOTE, including ET_REL modules without program headers.
            if length:
                notes.add((offset, length, max(alignment, 4)))

    for index in range(phnum):
        ptype, _, offset, _, _, length, memory, alignment = record(
            phdr, phoff + index * phentsize, f"ELF segment {index}")
        extent(offset, length, f"ELF segment {index}")
        if ptype == 1:
            check(length <= memory, f"ELF PT_LOAD segment {index} exceeds its memory size")
        if ptype in (4, 0x6474e553) and length:  # PT_NOTE, PT_GNU_PROPERTY.
            notes.add((offset, length, max(alignment, 4)))

    note_header = struct.Struct("<III")
    property_header = struct.Struct("<II")

    def align(value, boundary):
        return (value + boundary - 1) & -boundary

    for offset, length, alignment in sorted(notes):
        check(alignment in (4, 8), f"invalid ELF note alignment at offset {offset:#x}")
        end = offset + length
        while offset < end:
            check(end - offset >= note_header.size, f"truncated ELF note header at offset {offset:#x}")
            namesize, descsize, note_type = record(note_header, offset, "ELF note")
            name_offset = offset + note_header.size
            descriptor = offset + align(note_header.size + namesize, alignment)
            next_note = offset + align(descriptor - offset + descsize, alignment)
            check(next_note <= end, f"ELF note payload exceeds its section or segment at offset {offset:#x}")
            binary.seek(name_offset)
            owner = binary.read(4) if namesize == 4 else b""
            if owner == b"GNU\0" and note_type == 5:  # NT_GNU_PROPERTY_TYPE_0.
                start = descriptor
                limit = descriptor + descsize
                while start < limit:
                    check(limit - start >= property_header.size, "truncated GNU ELF property header")
                    tag, length = record(property_header, start, "GNU ELF property")
                    data = start + property_header.size
                    start = data + align(length, 8)
                    check(start <= limit, "GNU ELF property payload exceeds its note")
                    if tag == 0xc0008002:  # GNU_PROPERTY_X86_ISA_1_NEEDED, not optional ISA_USED.
                        check(length == 4, "invalid GNU x86 ISA-needed property size")
                        mask, = record(struct.Struct("<I"), data, "GNU x86 ISA-needed mask")
                        check(not mask & ~1,
                              f"Non-baseline target ELF in SYSTEM: x86 ISA needed mask {mask:#x}")
            offset = next_note
    return True

def verify_elf_path(path, artifact):
    try:
        with path.open("rb") as binary:
            return check_elf64_isa(binary)
    except ValueError as error:
        # External output is diagnostic only. readelf -n returns 1 for an empty
        # SHT_NOTE even when the remaining ELF metadata is entirely valid.
        args = ["readelf", "-W", "-h", "-l", "-S", "-n", str(path)]
        result = subprocess.run(args, capture_output=True, env={**os.environ, "LC_ALL": "C"})
        raise ValueError(f"File: {artifact}\nCheck: {error}\n"
                         f"{process_diagnostics(args, result.returncode, result.stdout, result.stderr)}") from error


LIBRARY = re.compile(r"[a-zA-Z0-9._+-]+")
INCOMPATIBLE_GL = ("libGLES", "libEGL", "libOpenGL", "libGLX", "libvulkan", "libgbm", "libwayland-client")
KODI_HOST = "usr/lib/kodi/kodi.bin"
# These services load their own plugins. Only the matching packaged executable
# contributes host symbols, as selected by vdr.start and LCDd's DriverPath.
SERVICE_HOSTS = {
    "service.multimedia.vdr-addon": ("plugin/libvdr*.so.*", "bin/vdr.bin"),
    "service.lcdd": ("lib/lcdproc/*.so", "bin/LCDd"),
    "service.pcscd": (("drivers/*.bundle/Contents/Linux/*.so", "drivers/serial/*.so"), "bin/pcscd.bin"),
    "service.rsyslog": ("lib/rsyslog/*.so", "bin/rsyslogd"),
}
ELF_BINDINGS = {"GLOBAL", "WEAK", "UNIQUE"}
ELF_TYPES = {"NOTYPE", "OBJECT", "FUNC", "COMMON", "TLS", "IFUNC"}


POST_BONNELL = re.compile(
    r"(?:v(?!err$|erw$)[a-z0-9]+|popcnt|lzcnt|tzcnt|crc32|andn|bextr|bls[imrs]+|"
    r"bzhi|mulx|pdep|pext|sarx|shlx|shrx|"
    r"pblend(?:vb|w)|blend(?:v?[pd]s|v?pd)|dpp[ds]|mpsadbw|"
    r"insertps|extractps|round(?:p[sd]|s[sd])|pmov(?:sx|zx)[bwqd]+|"
    r"p(?:min|max)(?:sb|sd|uw|ud)|pmuldq|pmulld|ptest|"
    r"pcmp(?:eq|gt)q|pcmp[ei]str[im]|packusdw|phminposuw|"
    r"pinsr[bdq]|pextr[bdq]|movntdqa|"
    r"aes[a-z0-9]+|pclmulqdq|sha(?:1|256)[a-z0-9]+|rdrand|rdseed)"
)


def verify_addon_opcodes(path, key):
    # Report every distinct unsupported mnemonic in the object, rather than
    # hiding the next one behind the first error. No instruction is exempted.
    findings = {}
    for line in command("objdump", "-d", "--no-show-raw-insn", "-M", "intel", str(path)).splitlines():
        instruction = re.match(r"\s*([0-9a-f]+):\s+(?:(?:lock|rep\w*|data16|addr32)\s+)*(\w+)", line)
        if instruction and POST_BONNELL.fullmatch(instruction[2]):
            mnemonic = instruction[2]
            if mnemonic not in findings:
                findings[mnemonic] = [instruction[1], 0]
            findings[mnemonic][1] += 1
    if findings:
        details = "; ".join(f"{mnemonic} (first=0x{address}, count={count})"
                            for mnemonic, (address, count) in findings.items())
        raise ValueError(f"{key}: instruction outside Atom baseline: {details}")


def elf_versions(path):
    output = command("readelf", "--version-info", "--wide", str(path))
    definitions = {}
    needs = {}
    section = None
    provider = None
    for line in output.splitlines():
        if line.startswith("Version "):
            section = line.split()[1]
            provider = None
        match = re.search(r"\bFile:\s+(\S+)", line)
        if section == "needs" and match:
            provider = match[1]
        match = re.search(r"\bName:\s+(\S+)", line)
        if not match:
            continue
        if section == "definition":
            index = re.search(r"\bIndex:\s+(\d+)", line)
            if index:
                definitions[match[1]] = int(index[1])
        elif section == "needs" and provider:
            version = re.search(r"\bFlags:\s+(.*?)\s+Version:\s+(\d+)", line)
            if version:
                needs[int(version[2])] = (provider, match[1], "weak" in version[1].lower().split())
    return definitions, needs


class ElfMetadata(NamedTuple):
    executable: bool
    interpreters: list
    dynamic: str
    needed: list
    soname: str | None
    definitions: dict
    version_needs: dict
    imports: set
    exports: set


def elf_tag(dynamic, name):
    return re.findall(rf"\({name}\).*\[([^\]]*)\]", dynamic)


def verify_library_name(library, context):
    if not LIBRARY.fullmatch(library) or library.startswith(INCOMPATIBLE_GL):
        raise ValueError(f"{context}: incompatible dependency {library}")


def elf_metadata(path, key, artifact):
    with path.open("rb") as stream:
        header = stream.read(20)
    if (header[:6] != b"\x7fELF\x02\x01" or header[18:20] != b"\x3e\x00"
            or path.name.startswith(INCOMPATIBLE_GL)):
        raise ValueError(f"{artifact}: incompatible ELF {key}")
    verify_elf_path(path, f"{artifact}:/{key}")
    if key.startswith("addon/"):
        verify_addon_opcodes(path, key)
    program_headers = command("readelf", "--wide", "--program-headers", str(path))
    interpreters = re.findall(r"\[Requesting program interpreter: ([^]]+)\]", program_headers)
    dynamic = command("readelf", "--wide", "-d", str(path))
    needed = elf_tag(dynamic, "NEEDED")
    sonames = elf_tag(dynamic, "SONAME")
    if len(sonames) > 1:
        raise ValueError(f"{artifact}: {key} has multiple ELF SONAMEs")
    for library in needed + sonames:
        verify_library_name(library, f"{artifact}: {key}")
    definitions, needs = elf_versions(path)
    relocations = command("readelf", "--wide", "--use-dynamic", "--relocs", str(path))
    copies = set(re.findall(r"^\s*[0-9a-f]+\s+[0-9a-f]+\s+R_X86_64_COPY\s+[0-9a-f]+\s+(\S+)",
                            relocations, re.M))
    imports, exports = set(), set()
    symbols = command("readelf", "--wide", "--use-dynamic", "--syms", str(path))
    if re.search(r"\(SYMTAB\)", dynamic) and not re.search(r"\bNum:\s+Value\s+", symbols):
        raise ValueError(f"{artifact}: {key} has no readable dynamic symbol table")
    for line in symbols.splitlines():
        fields = line.split()
        if len(fields) < 8 or not re.fullmatch(r"\d+:", fields[0]):
            continue
        _, value, _, kind, binding, visibility, section, label, *extra = fields
        if binding not in ELF_BINDINGS:
            continue
        name, _, version = label.partition("@")
        version = version.lstrip("@")
        imported = re.fullmatch(r"\((\d+)\)", extra[0]) if extra else None
        is_copy = section != "UND" and (label in copies or imported is not None)
        if section == "UND" or is_copy:
            provider = ""
            if version:
                dependency = needs.get(int(imported[1])) if imported else None
                if dependency is None or dependency[1] != version:
                    raise ValueError(f"{artifact}: {key} has no ELF version provider for {label}")
                provider = dependency[0]
            if binding != "WEAK":
                imports.add((name, version, kind == "TLS", provider, is_copy))
        # A COPY relocation also publishes the copied object in the executable.
        if (section != "UND" and kind in ELF_TYPES and visibility in {"DEFAULT", "PROTECTED"}
                and (int(value, 16) or kind == "TLS" or section == "ABS")):
            exports.add((name, version, kind == "TLS"))
            # glibc also supports legacy unversioned relocations to index 2.
            if "@@" in label or definitions.get(version) == 2 or imported:
                exports.add((name, "", kind == "TLS"))
    executable = bool(interpreters or header[16:18] == b"\x02\x00"
                      or re.search(r"\(FLAGS_1\).*\bPIE\b", dynamic))
    return ElfMetadata(executable, interpreters, dynamic, needed, next(iter(sonames), None),
                       definitions, needs, imports, exports)


def verify_symbol_scopes(artifact, root, graph, metadata, main):
    exports = set().union(*(metadata[key].exports for key in graph))
    failures = []
    for key, dependencies in sorted(graph.items()):
        info = metadata[key]
        # ld.so checks the recorded dependency's version node separately
        # from lookup of an exact-version symbol anywhere in the process scope.
        for provider, version, weak in sorted(set(info.version_needs.values())):
            if not weak and (provider not in dependencies
                             or version not in metadata[dependencies[provider]].definitions):
                failures.append(f"{key}: {provider} lacks symbol versions {version}")
        for name, version, tls, provider, is_copy in sorted(info.imports):
            symbol = (name, version, tls)
            if symbol in exports and (not is_copy or any(
                    symbol in metadata[item].exports for item in graph if item not in {main, key})):
                continue
            symbol_name = f"{name}@{version}" if version else name
            provider_name = f" from {provider}" if provider else ""
            failures.append(f"{key} needs unresolved ELF symbol {symbol_name}{provider_name}")
    if failures:
        raise ValueError("\n".join(f"{artifact}: {root}: {failure}" for failure in failures))


PULSE_LIBRARY = re.compile(r"usr/lib/(?:libpulse(?:-simple|-mainloop-glib)?"
                           r"\.so\.[0-9.]+|pulseaudio/libpulsecore-[0-9.]+\.so)")
SYSTEMD_LIBRARY = re.compile(r"usr/lib/(?:systemd/[^/]+|lib(?:systemd|udev)\.so\.[0-9.]+)")


def elf_search_paths(dynamic, key, addon, artifact):
    runpaths = elf_tag(dynamic, "RUNPATH")
    paths = runpaths or elf_tag(dynamic, "RPATH")
    if len(paths) > 1:
        raise ValueError(f"{artifact}: {key}: multiple ELF search path tags")
    result = []
    for directory in paths[0].split(":") if paths else ():
        relative = re.fullmatch(r"\$(?:ORIGIN|\{ORIGIN\})(/[^:$]*)?", directory)
        owner = f"addon/{addon}" if key.startswith("addon/") else "usr/lib"
        normalized = posixpath.normpath(posixpath.dirname(key) + (relative[1] or "")) if relative else ""
        if directory == "/usr/lib":
            result.append("usr/lib")
        elif directory == "/usr/lib/pulseaudio" and PULSE_LIBRARY.fullmatch(key):
            result.append("usr/lib/pulseaudio")
        elif directory == "/usr/lib/systemd" and SYSTEMD_LIBRARY.fullmatch(key):
            result.append("usr/lib/systemd")
        elif normalized == owner or normalized.startswith(owner + "/"):
            result.append(normalized)
        else:
            raise ValueError(f"{artifact}: unexpected ELF search path {directory} for {key}")
    return bool(runpaths), result


def verify_elf_tree(archive_path, addon, runtime_files, runtime_entries, work, runtime_cache=None):
    with zipfile.ZipFile(archive_path) as archive:
        INDEX["verify_zip_members"](archive, addon)
        manifest = ET.fromstring(archive.read(f"{addon}/addon.xml"))
        native = {f"addon/{name}" for name in INDEX["native_members"](manifest, archive)}
        if sum(item.file_size for item in archive.infolist()) > 1024**3:
            raise ValueError("archive exceeds inspection size limit")
        for item in archive.infolist():
            if item.is_dir():
                continue
            with archive.open(item) as stream:
                magic = stream.read(8)
            if magic.startswith((b"PK", b"MZ", b"!<arch>")):
                raise ValueError(f"nested or foreign binary container: {item.filename}")
        if archive.testzip() is not None:
            raise ValueError("invalid ZIP CRC")
        archive.extractall(work)

    files = dict(runtime_files)
    entries = dict(runtime_entries)
    members = set()
    for path in (work / addon).rglob("*"):
        if not path.is_file():
            continue
        key = f"addon/{path.relative_to(work).as_posix()}"
        files[key] = path
        entries[key] = ("-", None)
        with path.open("rb") as stream:
            if stream.read(4) == b"\x7fELF":
                members.add(key)

    if not native <= members:
        raise ValueError(f"{archive_path.name}: Kodi manifest names a non-ELF plugin")
    if not members:
        return 0
    plugin_hosts = {}
    if addon in SERVICE_HOSTS:
        pattern, host = SERVICE_HOSTS[addon]
        patterns = (pattern,) if isinstance(pattern, str) else pattern
        plugin_hosts = {key: f"addon/{addon}/{host}" for key in members
                        if any(fnmatchcase(key, f"addon/{addon}/{candidate}")
                               for candidate in patterns)}
        if not set(plugin_hosts.values()) <= members:
            raise ValueError(f"{archive_path.name}: missing packaged service plugin host")
    kodi_host = None
    if native:
        kodi_host = resolve_packed_path(entries, KODI_HOST)
    if runtime_cache is None:
        runtime_cache = {}
    metadata = {}
    search_paths = {}
    artifact = archive_path.name

    def inspect(key):
        if key in metadata:
            return metadata[key]
        path = files[key]
        info = runtime_cache.get(path)
        if info is None:
            info = elf_metadata(path, key, archive_path)
            if key not in members:
                runtime_cache[path] = info
        metadata[key] = info
        search_paths[key] = elf_search_paths(info.dynamic, key, addon, artifact)
        return info

    def interpreter_for(info):
        for interpreter in info.interpreters:
            if interpreter not in ("/lib64/ld-linux-x86-64.so.2", "/lib/ld-linux-x86-64.so.2",
                                   "/usr/lib/ld-linux-x86-64.so.2"):
                raise ValueError(f"{artifact}: unexpected ELF interpreter {interpreter}")
            directory, name = posixpath.split(interpreter.lstrip("/"))
            if directory != "usr/lib" and runtime_entries.get(directory) != ("l", "/usr/lib"):
                raise ValueError(f"{artifact}: missing target interpreter directory {interpreter}")
            yield interpreter, resolve_packed_path(runtime_entries, f"usr/lib/{name}")

    def resolve(library, key, ancestors, mapped):
        if library in mapped:
            return mapped[library]
        runpath, own = search_paths[key]
        search = own if runpath else [
            directory for ancestor in (key, *ancestors) if not search_paths[ancestor][0]
            for directory in search_paths[ancestor][1]]
        if not re.search(r"\(FLAGS_1\).*\bNODEFLIB\b", metadata[key].dynamic):
            search = [*search, "usr/lib"]
        for directory in search:
            candidate = f"{directory}/{library}"
            if candidate in entries:
                try:
                    return resolve_packed_path(entries, candidate)
                except ValueError:
                    if candidate not in runtime_entries:
                        raise
                    # glibc continues searching after a dangling system symlink.
        raise ValueError(f"{artifact}: missing target dependency {library} for {key}")

    def process(root, host=None):
        host_graph, host_mapped = hosts[host] if host is not None else ({}, {})
        graph, mapped = dict(host_graph), dict(host_mapped)
        pending = deque([(root, (host,) if host is not None else ())])

        def remember(library, key):
            if library == "libGL.so.1" and key != resolve_packed_path(
                    runtime_entries, "usr/lib/libGL.so.1"):
                raise ValueError(f"{artifact}: libGL overrides NVIDIA 340.108")
            if library.startswith(("libavcodec.so", "libavformat.so", "libavutil.so",
                                   "libavfilter.so", "libavdevice.so", "libswresample.so",
                                   "libswscale.so")):
                if key != resolve_packed_path(runtime_entries, f"usr/lib/{library}"):
                    raise ValueError(f"{artifact}: private FFmpeg override: {library}")
            mapped.setdefault(library, key)

        while pending:
            key, ancestors = pending.popleft()
            if key in graph:
                continue
            info = inspect(key)
            if info.soname:
                remember(info.soname, key)
            dependencies = graph[key] = dict(interpreter_for(info))
            for interpreter, loader in dependencies.items():
                remember(posixpath.basename(interpreter), loader)
            for library in info.needed:
                provider = resolve(library, key, ancestors, mapped)
                remember(library, provider)
                soname = inspect(provider).soname
                if soname:
                    remember(soname, provider)
                dependencies[library] = provider
            pending.extend((provider, (key, *ancestors)) for provider in dependencies.values())
        main = host if host is not None else root if metadata[root].executable else None
        verify_symbol_scopes(artifact, root, graph, metadata, main)
        return graph, mapped

    hosts = {}
    checked = set()
    executables = {key for key in members if inspect(key).executable}
    for key in sorted(executables | ({kodi_host} if kodi_host else set())):
        hosts[key] = process(key)
        checked.update(hosts[key][0])
    for key in sorted(native | plugin_hosts.keys()):
        host = plugin_hosts.get(key, kodi_host)
        if key in executables:
            raise ValueError(f"{artifact}: native plugin {key} is an executable")
        if host is not None and host not in hosts:
            raise ValueError(f"{artifact}: invalid plugin host {host}")
        checked.update(process(key, host)[0])

    # Check unreferenced DSOs independently. Start with objects that are not
    # expected DT_NEEDED targets so a private DSO can inherit its loader's RPATH.
    remaining = members - checked
    needed = {library for key in remaining for library in metadata[key].needed}
    roots = {key for key in remaining if posixpath.basename(key) not in needed}
    for key in sorted(roots) + sorted(remaining - roots):
        if key not in checked:
            checked.update(process(key)[0])
    if addon == "pvr.vdr.vnsi" and not any("libGL.so.1" in metadata[key].needed for key in native):
        raise ValueError(f"{artifact}: VNSI direct libGL dependency not demonstrated")
    return len(members)


def runtime_libraries(runtime):
    entries = {}
    files = {}
    for path in (runtime / "usr/lib").rglob("*"):
        key = path.relative_to(runtime).as_posix()
        if path.is_symlink():
            entries[key] = ("l", os.readlink(path))
        elif path.is_file():
            entries[key] = ("-", None)
            files[key] = path
    for key in ("lib", "lib64"):
        if (runtime / key).is_symlink():
            entries[key] = ("l", os.readlink(runtime / key))
    config = (runtime / "usr/lib/xorg/xorg-configure").read_bytes()
    return files, ion_gl_runtime_entries(entries, config)



def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inspect_selection(runtime, selection):
    if 'DISTRO_DEVICE="ION-legacy"' not in (runtime / "etc/os-release").read_text().splitlines():
        raise ValueError("expected an extracted ION Legacy SYSTEM")

    rows = json.loads(selection.read_text())

    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a nonempty selection")

    ids = set()

    for row in rows:
        aid = row["id"]

        if (not re.fullmatch(r"[A-Za-z0-9._-]+(?:@[A-Za-z0-9._-]+)?", aid)
                or aid in {".", ".."} or aid in ids
                or not re.fullmatch(r"[A-Za-z0-9.+~:_-]+", row["version"])
                or not re.fullmatch(r"[0-9a-f]{64}", row["sha256"])
                or row["origin"] not in {"generic", "ion", "kodi"}):
            raise ValueError(f"invalid or duplicate selection: {aid}")

        ids.add(aid)

    files, entries = runtime_libraries(runtime)
    cache = {}
    results = []

    for row in rows:
        aid, version, expected = (
            row[k] for k in ("id", "version", "sha256")
        )

        result = {
            k: row[k]
            for k in ("id", "version", "origin", "sha256")
        }

        result["compatibility_proven"] = False

        try:
            path = Path(row["archive"])

            if (path.is_symlink() or not path.is_file()
                    or path.name != f"{aid}-{version}.zip"
                    or digest(path) != expected):
                raise ValueError("package name or hash mismatch")

            with zipfile.ZipFile(path) as archive:
                INDEX["verify_zip_members"](archive, aid)

                info = archive.getinfo(f"{aid}/addon.xml")

                if info.file_size > 1024**2:
                    raise ValueError("manifest exceeds size limit")

                manifest = ET.fromstring(archive.read(info))

                if (manifest.tag != "addon"
                        or manifest.get("id") != aid
                        or manifest.get("version") != version):
                    raise ValueError("manifest identity mismatch")

            with tempfile.TemporaryDirectory(prefix="ion-elf-") as work:
                count = verify_elf_tree(
                    path, aid, files, entries, Path(work), cache
                )

            if digest(path) != expected:
                raise ValueError("package changed during inspection")

            result["elf_objects"] = count
            result["state"] = (
                "static-pass" if count else "no-direct-elf"
            )

        except (ValueError, OSError, KeyError, zipfile.BadZipFile,
                ET.ParseError, subprocess.SubprocessError) as error:

            result["state"] = "review-required"
            result["reason"] = str(error)

        results.append(result)

    return {
        "schema": 1,
        "diagnostic_only": True,
        "compatibility_certificates": 0,
        "summary": dict(Counter(r["state"] for r in results)),
        "packages": results
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("system_root", type=Path)
    parser.add_argument("selection", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    report = inspect_selection(
        args.system_root, args.selection
    )

    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")

    print(report["summary"])
    print("Diagnostic only; no compatibility certificates.")
