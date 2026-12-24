#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Install an offline Kodi repository for the add-ons built with this image."""

import argparse
import ast
import gzip
import hashlib
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import xml.etree.ElementTree as ET
import zipfile


INPUTSTREAMS = {"inputstream.adaptive", "inputstream.ffmpegdirect", "inputstream.rtmp"}
MEDIA_EXTENSIONS = {**dict.fromkeys(INPUTSTREAMS, "kodi.inputstream"),
                    "pvr.iptvsimple": "kodi.pvrclient", "pvr.vdr.vnsi": "kodi.pvrclient"}
NATIVE_APIS = {
    "kodi.audiodecoder": "audiodecoder", "kodi.audioencoder": "audioencoder",
    "kodi.gameclient": "game", "kodi.imagedecoder": "imagedecoder",
    "kodi.inputstream": "inputstream", "kodi.peripheral": "peripheral",
    "kodi.pvrclient": "pvr", "kodi.shader.presets": "shaderpreset", "kodi.vfs": "vfs",
    "xbmc.player.musicviz": "visualization", "xbmc.ui.screensaver": "screensaver",
}
NATIVE_PREFIXES = {
    "audiodecoder": "kodi.audiodecoder", "audioencoder": "kodi.audioencoder",
    "game.libretro": "kodi.gameclient", "imagedecoder": "kodi.imagedecoder",
    "inputstream": "kodi.inputstream", "peripheral": "kodi.peripheral",
    "pvr": "kodi.pvrclient", "screensaver": "xbmc.ui.screensaver",
    "vfs": "kodi.vfs", "visualization": "xbmc.player.musicviz",
}
TOOLS = Path(__file__).resolve().parent
ADDON_ID = r"[a-zA-Z0-9._-]+"
def offline_packages():
    packages = {}
    catalogue = TOOLS / "ion-legacy-offline-addons.txt"

    for line in catalogue.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(rf"({ADDON_ID}|@controller) ({ADDON_ID})", line)
        if not match or match[2] in packages:
            raise ValueError("Invalid or duplicate catalogue entry")
        if match[1] == "@controller" and not match[2].startswith("game.controller."):
            raise ValueError("Invalid controller ID")
        packages[match[2]] = match[1]

    return packages


def offline_ids():
    return list(offline_packages())


def native_extensions(addon):
    return [ext for ext in addon.findall("extension")
            if ext.get("point") in NATIVE_APIS or ext.get("library_linux") is not None]


def libretro_core(addon):
    return (addon.get("id", "").startswith("game.libretro.") and
            addon.find("./extension[@point='kodi.gameclient']") is not None)


def read_index(data):
    return ET.fromstring(gzip.decompress(data)).findall("addon")


def system_manifests(root):
    for folder in ("usr/share/kodi/addons", "usr/lib/kodi/addons"):
        for manifest in sorted((root / folder).glob("*/addon.xml")):
            yield ET.parse(manifest).getroot()


def version_compare(left, right):
    # Match the Kodi CAddonVersion component ordering, including prerelease ~
    # and version epochs. Inputs are XML manifest versions.
    def components(value):
        prefix, colon, version = value.lower().partition(":")
        upstream, _, revision = (version if colon else prefix).partition("-")
        return int(prefix) if colon else 0, upstream or "0.0.0", revision

    left_epoch, *left_components = components(left)
    right_epoch, *right_components = components(right)
    if left_epoch != right_epoch:
        return 1 if left_epoch > right_epoch else -1
    for lhs, rhs in zip(left_components, right_components, strict=True):
        while lhs and rhs:
            if lhs[0].isdigit() and rhs[0].isdigit():
                a = re.match(r"[0-9]+", lhs)[0]
                b = re.match(r"[0-9]+", rhs)[0]
                if int(a) != int(b):
                    return 1 if int(a) > int(b) else -1
                lhs, rhs = lhs[len(a):], rhs[len(b):]
                continue
            a, b = lhs[0], rhs[0]
            if a != b:
                if a == "~" or b == "~":
                    return -1 if a == "~" else 1
                if a.isdigit() != b.isdigit():
                    return -1 if a.isdigit() else 1
                return 1 if a > b else -1
            lhs, rhs = lhs[1:], rhs[1:]
        if lhs or rhs:
            if lhs:
                return -1 if lhs.startswith("~") else 1
            return 1 if rhs.startswith("~") else -1
    return 0


def compatibility_floor(addon):
    compatibility = addon.find("backwards-compatibility")
    return "0.0.0" if compatibility is None else compatibility.get("abi", "0.0.0")


def verify_dependencies(addons, system, alternatives=()):
    candidates = {}
    for group in (system, addons, alternatives):
        for addon in group:
            candidates.setdefault(addon.attrib["id"], []).append(addon)

    def verify(addon, chain, visited):
        if addon in visited:
            return
        visited.add(addon)
        for dependency in addon.findall("./requires/import"):
            addon_id = dependency.attrib["addon"]
            maximum = dependency.get("version", "0.0.0")
            minimum = dependency.get("minversion") or maximum
            compatible = next((candidate for candidate in candidates.get(addon_id, [])
                               if version_compare(candidate.attrib["version"], minimum) >= 0 and
                               version_compare(maximum, compatibility_floor(candidate)) >= 0), None)
            if compatible is not None:
                verify(compatible, (*chain, addon_id), visited)
            elif dependency.get("optional") != "true":
                raise ValueError(f"{' -> '.join(chain)}: unsatisfied Kodi dependency {addon_id} {minimum}")

    for addon in addons:
        verify(addon, (addon.attrib["id"],), set())


def verify_offline_catalogue(addons, system, expected=None):
    by_id = {addon.attrib["id"]: addon for addon in addons}
    expected = set(offline_ids() if expected is None else expected)
    if len(by_id) != len(addons) or by_id.keys() != expected:
        raise ValueError(f"the ION offline catalogue must contain each of the {len(expected)} release add-ons exactly once")
    for addon_id, addon in by_id.items():
        prefix = "game.libretro" if addon_id.startswith("game.libretro") else addon_id.split(".", 1)[0]
        point = NATIVE_PREFIXES.get(prefix)
        if addon_id == "game.shader.presets":
            point = "kodi.shader.presets"
        if point and addon.find(f"./extension[@point='{point}']") is None:
            raise ValueError(f"{addon_id}: {point} extension is missing")
        for extension in native_extensions(addon):
            kind = NATIVE_APIS.get(extension.get("point"))
            if kind is None:
                raise ValueError(f"{addon_id}: unrecognised native Kodi extension")
            api = "game.libretro" if kind == "game" and libretro_core(addon) else f"kodi.binary.instance.{kind}"
            imports = addon.findall(f"./requires/import[@addon='{api}']")
            if len(imports) != 1 or imports[0].get("optional") not in (None, "false"):
                raise ValueError(f"{addon_id}: mandatory Kodi {kind} API import is missing")
    iptv = by_id["pvr.iptvsimple"]
    for addon_id in sorted(INPUTSTREAMS):
        imports = iptv.findall(f"./requires/import[@addon='{addon_id}']")
        if len(imports) != 1 or imports[0].get("optional") not in (None, "false"):
            raise ValueError(f"pvr.iptvsimple: mandatory dependency on {addon_id} was lost")
    verify_dependencies(addons, system)
    print(f"Verified the complete offline Kodi dependency graph for {len(addons)} add-ons.")


def native_members(manifest, archive):
    addon_id = manifest.attrib["id"]
    members = []
    for extension in native_extensions(manifest):
        library = extension.get("library_linux", "")
        if not re.fullmatch(r"[a-zA-Z0-9._+-]+\.so(?:\.[0-9.]+)?", library):
            raise ValueError(f"{addon_id}: missing Linux add-on library")
        member = f"{addon_id}/{library}"
        if archive.namelist().count(member) != 1:
            raise ValueError(f"{addon_id}: missing or duplicate ZIP member {member}")
        members.append(member)
    return list(dict.fromkeys(members))


def media_member(manifest, archive):
    member, = native_members(manifest, archive)
    return member


def verify_zip_members(archive, addon_id):
    seen = set()
    for member in archive.infolist():
        path = PurePosixPath(member.filename)
        mode = stat.S_IFMT(member.external_attr >> 16)
        if (path.parts[:1] != (addon_id,) or ".." in path.parts or path in seen
                or "\\" in member.filename or any(ord(char) < 32 or ord(char) == 127 for char in member.filename)
                or mode not in (0, stat.S_IFREG, stat.S_IFDIR)):
            raise ValueError(f"{addon_id}: invalid ZIP tree")
        seen.add(path)
    if addon_id == "flatpak.retroarch":
        for path in seen:
            relative = path.relative_to(addon_id).as_posix()
            if not re.fullmatch(r"(?:\.|addon\.xml|default\.py|changelog\.txt|resources|"
                                r"resources/(?:settings\.xml|icon\.png|fanart\.png|screenshot-[^/]+\.(?:jpg|png)|"
                                r"language(?:/resource\.language\.[a-z_]+(?:/strings\.po)?)?))", relative):
                raise ValueError(f"{addon_id}: unexpected content in the starter ZIP")
        launcher = archive.read(f"{addon_id}/default.py")
        tree = ast.parse(launcher)
        calls = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "FlatpakAddon"
        ]
        appids = [
            kw.value for call in calls
            for kw in call.keywords if kw.arg == "appid"
        ]
        if (len(calls) != 1 or len(appids) != 1
                or not isinstance(appids[0], ast.Constant)
                or appids[0].value != "org.libretro.RetroArch"
                or b"--no-sandbox" in launcher):
            raise ValueError(f"{addon_id}: invalid application ID or sandbox flags")


def pack_controllers(source, destination, ids):
    license_path = source / "LICENSE-ODBL.md"
    if not license_path.is_file() or license_path.is_symlink():
        raise ValueError("the controller data source is missing its licence")
    destination.mkdir(parents=True, exist_ok=True)
    for addon_id in ids:
        if not re.fullmatch(r"game\.controller\.[a-z0-9.]+", addon_id):
            raise ValueError("invalid controller ID")
        folder = source / "addons" / addon_id
        if folder.is_symlink() or (folder / "addon.xml").is_symlink():
            raise ValueError(f"{addon_id}: invalid controller source")
        manifest = ET.parse(folder / "addon.xml").getroot()
        version = manifest.attrib["version"]
        allowed = {"kodi.game.controller", "xbmc.addon.metadata"}
        points = {extension.get("point") for extension in manifest.findall("extension")}
        if (manifest.tag != "addon" or manifest.get("id") != addon_id or points != allowed
                or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", version)):
            raise ValueError(f"{addon_id}: invalid controller manifest")
        with zipfile.ZipFile(destination / f"{addon_id}-{version}.zip", "x", zipfile.ZIP_DEFLATED) as archive:
            members = []
            for path in folder.rglob("*"):
                if path.is_symlink():
                    raise ValueError(f"{addon_id}: unexpected link in controller data")
                if path.is_dir():
                    continue
                if not path.is_file() or path.suffix not in {".xml", ".png", ".jpg", ".po"}:
                    raise ValueError(f"{addon_id}: unexpected file type in controller data")
                with path.open("rb") as stream:
                    magic = stream.read(8)
                if (magic.startswith((b"\x7fELF", b"MZ", b"PK")) or
                        path.suffix == ".png" and magic != b"\x89PNG\r\n\x1a\n" or
                        path.suffix == ".jpg" and not magic.startswith(b"\xff\xd8\xff")):
                    raise ValueError(f"{addon_id}: invalid controller data payload")
                members.append((path.relative_to(folder).as_posix(), path))
            members.append((license_path.name, license_path))
            for name, path in sorted(members):
                entry = zipfile.ZipInfo(f"{addon_id}/{name}", date_time=(1980, 1, 1, 0, 0, 0))
                entry.create_system = 3  # Unix file mode, independent of the packaging host.
                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                archive.writestr(entry, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED,
                                 compresslevel=9)


def bundle_vnsi(archive, destination):
    seen = set()
    for member in archive.infolist():
        path = PurePosixPath(member.filename)
        if (path.is_absolute() or path.parts[:1] != ("pvr.vdr.vnsi",) or
                ".." in path.parts or "\\" in member.filename or path in seen or
                stat.S_ISLNK(member.external_attr >> 16)):
            raise ValueError(f"unexpected VNSI archive member: {member.filename}")
        seen.add(path)
    if (destination / "pvr.vdr.vnsi").exists():
        raise ValueError("the VNSI client is already present in the system add-ons")
    archive.extractall(destination)


def install_repository(source, destination, addon_ids, vnsi_bundle=None, system=None, expected=None):
    index = ET.Element("addons")
    packages = []
    for addon_id in addon_ids:
        archives = []
        for candidate in source.rglob(f"{addon_id}-*.zip"):
            with zipfile.ZipFile(candidate) as addon:
                if f"{addon_id}/addon.xml" in addon.namelist():
                    archives.append(candidate)
        if len(archives) != 1:
            raise ValueError(f"{addon_id}: expected exactly one freshly built ZIP")
        archive = archives[0]
        with zipfile.ZipFile(archive) as addon:
            manifest = ET.fromstring(addon.read(f"{addon_id}/addon.xml"))
            version = manifest.attrib["version"]
            if (manifest.tag != "addon" or manifest.get("id") != addon_id or
                    archive.name != f"{addon_id}-{version}.zip"):
                raise ValueError(f"{archive.name}: identity disagrees with addon.xml")
            verify_zip_members(addon, addon_id)
            if system is not None:
                native_members(manifest, addon)
        index.append(manifest)
        packages.append((addon_id, archive))

    if system is not None:
        verify_offline_catalogue(list(index), system_manifests(system), expected=expected)
    for addon_id, archive in packages:
        if vnsi_bundle is not None and addon_id == "pvr.vdr.vnsi":
            with zipfile.ZipFile(archive) as addon:
                bundle_vnsi(addon, vnsi_bundle)
        package = destination / addon_id / archive.name
        package.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(archive, package)
        with package.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        package.with_suffix(".zip.sha256").write_text(f"{digest}  {package.name}\n")

    data = gzip.compress(ET.tostring(index, encoding="utf-8", xml_declaration=True), mtime=0)
    (destination / "addons.xml.gz").write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    (destination / "addons.xml.gz.sha256").write_text(f"{digest}  addons.xml.gz\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="print the release's recipe and Kodi ID pairs")
    parser.add_argument("--controller-data", type=Path, help="pack the pinned controller data before staging")
    parser.add_argument("--vnsi-bundle", type=Path)
    parser.add_argument("--offline-system", type=Path, help="check the complete release catalogue against built Kodi")
    parser.add_argument("source", type=Path, nargs="?")
    parser.add_argument("destination", type=Path, nargs="?")
    parser.add_argument("addons", nargs="*")
    args = parser.parse_args()
    if args.list:
        for addon_id, package in offline_packages().items():
            print(package, addon_id)
    else:
        if not args.source or not args.destination:
            parser.error("source and destination are required")
        if args.controller_data:
            pack_controllers(args.controller_data, args.source,
                             [addon for addon, package in offline_packages().items() if package == "@controller"])
        install_repository(args.source, args.destination, args.addons or offline_ids(),
                           args.vnsi_bundle, args.offline_system)
