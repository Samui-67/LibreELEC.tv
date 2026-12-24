#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Synthetic static ELF diagnostics; never execute target code."""

import runpy
import subprocess
import tempfile
import zipfile
from pathlib import Path

m = runpy.run_path(str(Path(__file__).with_name(
    "ion-legacy-elf-diagnostics.py")))

with tempfile.TemporaryDirectory(
        prefix="ion-elf-test-") as temp:

    root = Path(temp)
    aid = "test.ion.elf"

    def compile_so(name, text, *flags):
        src = root / (name + ".c")
        out = root / name

        src.write_text(text)

        subprocess.run([
            "cc", "-shared", "-fPIC",
            "-nostdlib", "-march=x86-64",
            "-Wl,--build-id=none",
            "-o", str(out), str(src), *flags
        ], check=True)

        return out

    provider = compile_so(
        "libiontest.so.1",
        "int ion_value(void) { return 7; }",
        "-Wl,-soname,libiontest.so.1"
    )

    consumer = compile_so(
        "consumer.so",
        "extern int ion_value(void); "
        "int answer(void) { return ion_value(); }",
        "-L" + str(root),
        "-l:libiontest.so.1"
    )

    unresolved = compile_so(
        "unresolved.so",
        "extern int ion_missing(void); "
        "int answer(void) { return ion_missing(); }"
    )

    unsupported = compile_so(
        "unsupported.so",
        'long answer(long x) { long y; '
        '__asm__("popcnt %1, %0" : "=r"(y) : "r"(x)); '
        'return y; }'
    )

    files = {
        "usr/lib/libiontest.so.1": provider
    }

    entries = {
        key: ("-", None) for key in files
    }

    def inspect(name, payload, expected=None,
                with_provider=True):

        archive = root / (name + ".zip")

        with zipfile.ZipFile(archive, "x") as z:
            z.writestr(
                f"{aid}/addon.xml",
                f'<addon id="{aid}" version="1.0.0"/>'
            )

            for filename, data in payload.items():
                z.writestr(f"{aid}/{filename}", data)

        work = root / name
        work.mkdir()

        try:
            count = m["verify_elf_tree"](
                archive,
                aid,
                files if with_provider else {},
                entries if with_provider else {},
                work
            )

        except ValueError as error:
            if expected is None or expected not in str(error):
                raise

            print(f"PASS: {name}: {expected}")

        else:
            assert expected is None, (
                f"unexpected acceptance: {name}"
            )

            assert count == (
                1 if name == "compatible" else 0
            ), count

            print(f"PASS: {name}: {count} ELF objects")

    inspect(
        "compatible",
        {consumer.name: consumer.read_bytes()}
    )

    inspect(
        "missing-library",
        {consumer.name: consumer.read_bytes()},
        "missing target dependency",
        False
    )

    inspect(
        "missing-symbol",
        {unresolved.name: unresolved.read_bytes()},
        "unresolved ELF symbol"
    )

    inspect(
        "unsupported-cpu",
        {unsupported.name: unsupported.read_bytes()},
        "popcnt"
    )

    inspect(
        "nested-archive",
        {"nested.zip": b"PK\x03\x04"},
        "nested or foreign binary container"
    )

    inspect(
        "data-only",
        {"data.txt": b"controller test data"}
    )

    print("PASS: six static ELF fixtures")
    print("PASS: no target code executed")
