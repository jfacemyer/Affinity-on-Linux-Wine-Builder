#!/usr/bin/env python3
"""Generate one combined Windows.winmd from Wine's own WinRT IDL.

    make-windows-winmd.py WINE_SOURCE WINE_BUILD OUTPUT

.NET programs find WinRT types by namespace (RoResolveNamespace), in the
.winmd files in system32\\WinMetadata. Wine installs a few per-namespace
files there, which cover a small part of the API and lack the generic
types .NET's async support needs; Affinity's document handoff and Canva
sign-in have so far relied on a third-party copy of Microsoft's combined
file. This writes the same kind of file from Wine's own headers, with the
widl just built (patch 0183 makes its output loadable as a whole).

Every WinRT windows.*.idl is joined into one IDL, in import order, with the
imports between them commented out, and compiled once: every type is then
local to one module named "Windows". Three things make that compile:

- A typedef of an enum or struct may appear once per namespace. Each
  header repeats those of the namespaces it uses, which widl tolerated
  because a file is imported once. The first is kept.
- The same goes for a specialization in a declare block: widl registers a
  new type for each declaration and defines only the last, leaving the
  first users of the name with an undefined interface. The first is kept.
- asyncinfo.idl declares AsyncStatus and IAsyncInfo outside any namespace,
  for C. The WinRT headers name them as Windows.Foundation types, so they
  are defined there, from the same text.

The COM interop headers (IUnknown interfaces only, such as
IGraphicsCaptureItemInterop) are left out: they are for C and C++, and
Microsoft's metadata does not carry them either.

The output is checked to be a PE file and to have compiled without widl
reporting a type it could not write. Standard library only.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

IMPORT = re.compile(r'^\s*import\s+"(windows\.[^"]+\.idl)"\s*;\s*$')
TYPEDEF = re.compile(r"^\s*typedef\s+(enum|struct)\s+(\w+)\s+(\w+)\s*;\s*$")
NAMESPACE = re.compile(r"^\s*namespace\s+([\w.]+)")
DECLARE = re.compile(r"^\s*declare\s*(\{\s*)?$")
ASYNC_STATUS = re.compile(r"typedef\s+(\[[^\]]*\]\s*)?enum\s+(\w+)\s*(\{.*?\})\s*\2\s*;", re.DOTALL)
INTERFACE = re.compile(r"^\s*interface\s+(\w+)\s*:\s*(\w+)", re.MULTILINE)
WINRT_KINDS = re.compile(r"^\s*(runtimeclass|apicontract|enum|struct|delegate)\b", re.MULTILINE)
# What widl prints for a type it cannot write into metadata.
WIDL_GAPS = re.compile(r"^(Unhandled type|Unknown generic parameter)", re.MULTILINE)


def is_com_interop(text: str) -> bool:
    """Only IUnknown interfaces (and interfaces built on them in the same
    file), and no WinRT type: runtime classes, enums, structs, delegates or
    API contracts."""
    if WINRT_KINDS.search(text):
        return False
    bases = INTERFACE.findall(text)
    local = {name for name, _ in bases}
    return bool(bases) and all(base == "IUnknown" or base in local for _, base in bases)


def winrt_idls(include: Path) -> dict[str, str]:
    """The WinRT IDL files, by name."""
    files = {}
    for path in sorted(include.glob("windows.*.idl")):
        text = path.read_text(encoding="utf-8")
        if "winrt ns_prefix" not in text:
            continue
        if is_com_interop(text):
            continue
        files[path.name] = text
    return files


def import_order(files: dict[str, str]) -> list[str]:
    """Each file after the files it imports. A cycle is cut where it closes:
    the headers forward-declare what they use from each other."""
    order: list[str] = []
    state: dict[str, int] = {}

    def visit(name: str) -> None:
        if name in state:
            return
        state[name] = 1
        for line in files[name].splitlines():
            m = IMPORT.match(line)
            if m and m.group(1) in files:
                visit(m.group(1))
        order.append(name)

    for name in files:
        visit(name)
    return order


def async_info(include: Path) -> str:
    """asyncinfo.idl's AsyncStatus and IAsyncInfo, in Windows.Foundation."""
    text = (include / "asyncinfo.idl").read_text(encoding="utf-8")
    body = "\n".join(line for line in text.splitlines()
                     if not line.lstrip().startswith(("import ", "#")))
    # widl writes metadata for an enum statement, not for a typedef of one.
    body, count = ASYNC_STATUS.subn(r"\1enum \2 \3;\ntypedef enum \2 \2;", body)
    if count != 1:
        sys.exit("asyncinfo.idl no longer declares AsyncStatus as expected")
    return ("/* ---- asyncinfo.idl, in Windows.Foundation ---- */\n"
            f'import "inspectable.idl";\nnamespace Windows.Foundation {{\n{body}\n}}')


def combine(include: Path) -> tuple[str, int]:
    files = winrt_idls(include)
    order = import_order(files)
    seen: set[tuple[str, str]] = {("Windows.Foundation", "AsyncStatus")}
    declared: set[str] = set()
    out = [async_info(include)]
    for name in order:
        out.append(f"/* ---- {name} ---- */")
        namespace = ""
        in_declare = False
        for line in files[name].splitlines():
            m = NAMESPACE.match(line)
            if m:
                namespace = m.group(1)
            if DECLARE.match(line):
                in_declare = True
            elif in_declare and line.strip() == "}":
                in_declare = False
            elif in_declare and line.strip().startswith("interface "):
                key = " ".join(line.split())
                out.append(line if key not in declared else f"/* {line.strip()} */")
                declared.add(key)
                continue
            typedef = TYPEDEF.match(line)
            if IMPORT.match(line):
                out.append(f"/* {line.strip()} */")
            elif typedef:
                key = (namespace, typedef.group(3))
                out.append(line if key not in seen else f"/* {line.strip()} */")
                seen.add(key)
            else:
                out.append(line)
    return "\n".join(out) + "\n", len(order)


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit(__doc__.split("\n\n")[1])
    source, build, output = (Path(a).resolve() for a in sys.argv[1:])
    include = source / "include"
    widl = build / "tools" / "widl" / "widl"
    if not widl.is_file():
        sys.exit(f"No widl at {widl}: build Wine first")

    idl, count = combine(include)
    work = build / "windows-winmd"
    work.mkdir(exist_ok=True)
    (work / "windows.idl").write_text(idl, encoding="utf-8")

    output.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [str(widl), "--winmd", "-o", str(output), "-m64", "--nostdinc",
         "-I", str(build / "include"), "-I", str(include), "-D__WINESRC__",
         str(work / "windows.idl")],
        capture_output=True, text=True, check=False)
    messages = result.stdout + result.stderr
    (work / "widl.log").write_text(messages, encoding="utf-8")
    if result.returncode != 0 or WIDL_GAPS.search(messages):
        sys.stderr.write(messages)
        sys.exit(f"widl could not write Windows.winmd (see {work / 'widl.log'})")
    data = output.read_bytes() if output.is_file() else b""
    if data[:2] != b"MZ" or len(data) < 100_000:
        sys.exit(f"{output} is not the metadata file expected")
    print(f"Windows.winmd: {count} IDL files, {len(data):,} bytes")


if __name__ == "__main__":
    main()
