#!/usr/bin/env python3
"""Build a local GMLoaderNext package from a user-provided Void War build."""

import argparse
from pathlib import Path
import shutil
import struct
import tempfile
import zipfile


def validate_data(path: Path) -> None:
    with path.open("rb") as stream:
        header = stream.read(8)
        if len(header) != 8:
            raise ValueError("data.win is incomplete")
        magic, size = struct.unpack("<4sI", header)
        if magic != b"FORM" or size + 8 != path.stat().st_size:
            raise ValueError("data.win is not a complete GameMaker FORM")
        bytecode = None
        has_code = False
        while stream.tell() < size + 8:
            header = stream.read(8)
            if len(header) != 8:
                raise ValueError("data.win contains an incomplete chunk header")
            name, length = struct.unpack("<4sI", header)
            end = stream.tell() + length
            if end > size + 8:
                raise ValueError(f"data.win contains a truncated {name!r} chunk")
            if name == b"GEN8" and length >= 2:
                bytecode = stream.read(2)[1]
            if name == b"CODE" and length >= 4:
                has_code = struct.unpack("<I", stream.read(4))[0] > 0
            stream.seek(end)
    if bytecode != 17 or not has_code:
        raise ValueError("expected GameMaker bytecode 17 with a non-empty CODE chunk")


def add_aligned(target: zipfile.ZipFile, destination, name: str, source) -> None:
    entry = zipfile.ZipInfo(name)
    # Android's runner can map stored assets directly out of the ZIP.
    local_header_size = 30 + len(name.encode("utf-8"))
    padding = -(destination.tell() + local_header_size + 4) % 16
    entry.extra = struct.pack("<HH", 0xA11E, padding) + bytes(padding)
    with target.open(entry, "w") as archive_entry:
        shutil.copyfileobj(source, archive_entry)


def prepare(data: Path, wrapper: Path, output: Path) -> None:
    if output.resolve() in (data.resolve(), wrapper.resolve()):
        raise ValueError("output must be separate from the game data and wrapper")
    validate_data(data)
    options = data.with_name("options.ini")
    with zipfile.ZipFile(wrapper) as source:
        runner = "lib/arm64-v8a/libyoyo.so"
        with source.open(runner) as stream:
            header = stream.read(20)
        if header[:5] != b"\x7fELF\x02" or header[18:20] != b"\xb7\x00":
            raise ValueError("wrapper does not contain an AArch64 libyoyo.so")
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as temp:
            temporary = Path(temp.name)
        try:
            with temporary.open("wb") as destination, zipfile.ZipFile(destination, "w") as target:
                libraries = {
                    path for path in source.namelist()
                    if path.rpartition("/")[0] == "lib/arm64-v8a" and path.endswith(".so")
                }
                for name in sorted(libraries):
                    with source.open(name) as original:
                        add_aligned(target, destination, name, original)
                with data.open("rb") as original:
                    add_aligned(target, destination, "assets/game.droid", original)
                if options.is_file():
                    with options.open("rb") as original:
                        add_aligned(target, destination, "assets/options.ini", original)
            temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_win", type=Path)
    parser.add_argument("wrapper_apk", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "voidwar" / "game.port")
    args = parser.parse_args()
    try:
        prepare(args.data_win, args.wrapper_apk, args.output)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        parser.exit(1, f"{error}\n")
    print(args.output)


if __name__ == "__main__":
    main()
