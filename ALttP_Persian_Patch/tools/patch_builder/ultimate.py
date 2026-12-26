"""Compose the two verified BPS stages locally. No ROM output or network access."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys
from zlib import crc32

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import patch

USA = "66871d66be19ad2c34c927d6b14cd8eb6fc3181965b6e517cb361f7316009cfb"
FULL = "ad21add699f26ff48d469bd4223f0fcf1c5c9a54e2d9a0bf7bea37804f89bbab"
V1 = "529e564ea55b24367a63536a966ff7feddd472155db68852d5cd87051d273ece"
ULTIMATE = "fb9742090f5731e08e7fccd33fda3b4b80e1c93b78f1633ce32ab3dc40d854a1"
EXPANSION = ROOT / "patches/combined/RetroGameFA-Ultimate-v1.1.bps"
HOTFIX = ROOT / "patches/combined/RetroGameFA-v1-to-v1.1.bps"
KEYS = "character sword shield clothing hud equipment world sprites menu effects".split()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(data, expected):
    if digest(data) != expected:
        raise ValueError("Unexpected ROM revision")
    if len(data) == 0x400000:
        check = struct.unpack_from("<HH", data, 0x7FDC)
        if check[0] ^ check[1] != 65535 or sum(data) & 65535 != check[1]:
            raise ValueError("SNES checksum mismatch")
    return data


def encode(source, target, path):
    if path.suffix.lower() != ".bps" or path.exists():
        raise ValueError(f"Use a new .bps filename: {path}")
    blob = patch.create(source, bytes(target))
    if patch.apply(source, blob) != target:
        raise ValueError("BPS reapplication failed")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(blob)
    print(path.name, f"{crc32(source):08X} -> {crc32(target):08X}")


def customize(data, values):
    target = bytearray(data)
    for k, v in values.items():
        i = KEYS.index(k)
        if not 0 <= v < data[0x302000 + i]:
            raise ValueError("Choice out of range for " + k)
        target[0x302020 + i] = v
    checksum = sum(target) & 65535
    struct.pack_into("<HH", target, 0x7FDC, checksum ^ 65535, checksum)
    return bytes(target)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--set", action="append", default=[], metavar="category=ID")
    parser.add_argument(
        "--release",
        type=Path,
        help="Developer: build the delta from Full and a newly assembled Ultimate ROM",
    )
    parser.add_argument(
        "--profiles",
        action="store_true",
        help="Generate every single-category preset into a new folder",
    )
    args = parser.parse_args()
    source = args.rom.read_bytes()
    if args.release:
        encode(checked(source, V1 if digest(source) == V1 else FULL), checked(args.release.read_bytes(), ULTIMATE), args.output)
        return
    base = source
    if digest(base) == USA:
        base = patch.apply(base, (ROOT / "dist/ALttP_Persian_Full.bps").read_bytes())
    if digest(base) == V1:
        base = patch.apply(checked(base, V1), HOTFIX.read_bytes())
    elif digest(base) != ULTIMATE:
        base = patch.apply(checked(base, FULL), EXPANSION.read_bytes())
    checked(base, ULTIMATE)
    if args.profiles:
        if base != source or args.set:
            parser.error("Profiles require unmodified Ultimate and no overrides")
        for i, key in enumerate(KEYS):
            for j in range(1, base[0x302000 + i]):
                encode(base, customize(base, {key: j}), args.output / key / f"{key}-{j:02}.bps")
        return
    changes = {}
    for item in args.set:
        k, v = item.split("=")
        changes[k] = int(v)
    target = customize(base, changes)
    if source == target:
        parser.error("No change selected")
    encode(source, target, args.output)


if __name__ == "__main__":
    run()
