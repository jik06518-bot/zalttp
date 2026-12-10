#!/usr/bin/env python3
"""Build a Persian dialogue patch from the supplied USA 1.0 game image."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
from zipfile import ZipFile
from zlib import crc32

from PIL import Image, ImageDraw, ImageFont, features

from tools import patch
from tools.script import MESSAGE_COUNT, iter_messages

ROOT = Path(__file__).resolve().parent
SHA1 = "6d4f10a8b10e10dbe624cb23cf03b88bb8252973"
WIDTH, HEIGHT = 168, 16
BANK_SIZE = 0x8000
COMMANDS = {
    "NextPic": (0x67, False), "Window": (0x6B, True),
    "Position": (0x6D, True), "ScrollSpd": (0x6E, True),
    "Scroll": (0x73, False), "1": (0x74, False), "2": (0x75, False),
    "3": (0x76, False), "Color": (0x77, True), "Wait": (0x78, True),
    "Sound": (0x79, True), "Speed": (0x7A, True), "Waitkey": (0x7E, False),
}


def load_rom(path):
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive:
            members = [f for f in archive.infolist()
                       if Path(f.filename).suffix.lower() in {".sfc", ".smc"}]
            if len(members) != 1 or members[0].file_size not in (0x100000, 0x100200):
                raise ValueError("The ZIP must contain one 1 MiB SNES image")
            source = archive.read(members[0])
    else:
        source = path.read_bytes()
    if len(source) == 0x100200:
        source = source[512:]
    if len(source) != 0x100000 or crc32(source) != 0x777AAC2F or hashlib.sha1(source).hexdigest() != SHA1:
        raise ValueError("Expected the USA 1.0 image with CRC32 777AAC2F")
    return source


def control(token):
    parsed = re.fullmatch(r"\[(\w+)(?: (\d\d))?\]", token)
    if parsed is None or parsed[1] not in COMMANDS:
        raise ValueError(f"Unknown control {token}")
    opcode, has_argument = COMMANDS[parsed[1]]
    if has_argument != (parsed[2] is not None):
        raise ValueError(f"Wrong argument count for {token}")
    argument = int(parsed[2]) if has_argument else None
    maximum = {0x6B: 2, 0x6D: 1, 0x77: 7, 0x78: 15}.get(opcode, 99)
    if has_argument and argument > maximum:
        raise ValueError(f"Argument out of range for {token}")
    return bytes((opcode, argument)) if has_argument else bytes((opcode,))


def rasterize(line, font):
    if any(ord(c) < 32 or c in "[]كي" for c in line):
        raise ValueError(f"Invalid dialogue characters: {line!r}")
    image = Image.new("L", (WIDTH, HEIGHT))
    layout = dict(font=font, anchor="rs", direction="rtl", language="fa")
    position = (WIDTH - 4, 11)
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = draw.textbbox(position, line, **layout)
    baseline_shift = max(0, -top)
    if left < 1 or right >= WIDTH - 1 or bottom + baseline_shift > HEIGHT:
        raise ValueError(f"Line fails the {WIDTH}×{HEIGHT} pixel budget: {line!r} {(left, top, right, bottom)}")
    draw.text((position[0], position[1] + baseline_shift), line, 255, **layout)
    pixels = image.load()
    tiles = bytearray()
    for tile_y in range(0, HEIGHT, 8):
        for tile_x in range(0, WIDTH, 8):
            for y in range(tile_y, tile_y + 8):
                ink = shadow = 0
                for x in range(tile_x, tile_x + 8):
                    mask = 128 >> (x - tile_x)
                    if pixels[x, y] >= 100:
                        ink |= mask
                    elif x and y and pixels[x - 1, y - 1] >= 100:
                        shadow |= mask
                tiles.extend((shadow, ink))
    return bytes(tiles)


def message_record(tokens, font, address):
    stream = bytearray()
    lines = []
    can_draw = True
    for token in tokens:
        if token.startswith("["):
            code = control(token)
            stream.extend(code)
            can_draw |= code[0] in {0x73, 0x74, 0x75, 0x76}
        else:
            if not can_draw or len(lines) >= 0x67:
                raise ValueError("Each bitmap needs its own row or scroll command")
            can_draw = False
            stream.append(len(lines))
            lines.append(rasterize(token, font))
    stream.append(0x7F)
    stream_at = address + 2 + len(lines) * 2
    glyphs_at = stream_at + len(stream)
    pointers = [stream_at, *(glyphs_at + i * WIDTH * HEIGHT // 4 for i in range(len(lines)))]
    return struct.pack(f"<{len(pointers)}H", *pointers) + stream + b"".join(lines)


def verify_message_controls(source, messages):
    """Match control commands against the source stream without exporting its text."""
    for index, tokens in enumerate(iter_messages(source)):
        if index in messages:
            original = b"".join(t for t in tokens if 0x67 <= t[0] < 0x7F)
            authored = b"".join(control(t) for t in messages[index] if t.startswith("["))
            if authored != original:
                raise ValueError(f"Control stream changed for message {index}")


def assemble(source, messages, asar, scratch):
    if not features.check_feature("raqm"):
        raise ValueError("Pillow must be built with libraqm for Arabic shaping and Unicode BiDi")
    font = ImageFont.truetype(str(ROOT / "assets/font/Vazirmatn-Medium.ttf"), 12)
    # Reserve $A0 for code and pointers. Store each message record inside one bank.
    target = bytearray(source.ljust(0x200000, b"\0"))
    pointers = bytearray(MESSAGE_COUNT * 4)
    slot, used = 0x21, 0
    for index, tokens in sorted(messages.items()):
        blob = message_record(tokens, font, 0)
        if len(blob) > BANK_SIZE:
            raise ValueError(f"Message {index} exceeds its bank")
        if used + len(blob) > BANK_SIZE:
            slot, used = slot + 1, 0
        if slot >= len(target) // BANK_SIZE:
            raise ValueError("Translation data exceeds the expanded ROM")
        address = 0x8000 + used
        blob = message_record(tokens, font, address)
        struct.pack_into("<HH", pointers, index * 4, address, 0x80 | slot)
        offset = slot * BANK_SIZE + used
        target[offset:offset + len(blob)] = blob
        used += len(blob)

    target[0x7FD7] = 0x0B  # 2 MiB
    path = scratch / "target.sfc"
    path.write_bytes(target)
    (scratch / "table.bin").write_bytes(pointers)
    shutil.copyfile(ROOT / "src/asm/dialogue.asm", scratch / "dialogue.asm")
    subprocess.run([asar, str(scratch / "dialogue.asm"), str(path)], check=True)
    target = path.read_bytes()
    checksum_inverse, checksum = struct.unpack_from("<HH", target, 0x7FDC)
    if checksum_inverse ^ checksum != 0xFFFF or sum(target) & 0xFFFF != checksum:
        raise ValueError("Assembler returned an invalid SNES header checksum")
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--asar", default="asar")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    source = load_rom(args.rom)
    messages = {int(k): v for k, v in json.loads(
        (ROOT / "translation/dialogue.json").read_text(encoding="utf-8")).items()}
    verify_message_controls(source, messages)
    with tempfile.TemporaryDirectory() as temp:
        target = assemble(source, messages, args.asar, Path(temp))
    bps = patch.create(source, target)
    if patch.apply(source, bps) != target:
        raise ValueError("BPS round trip returned different ROM bytes")
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build/test.sfc").write_bytes(target)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "ALttP_Persian_Dialogue_Preview.bps").write_bytes(bps)
    print(f"{len(messages)}/{MESSAGE_COUNT} dialogue slots patched. BPS reapplied byte-for-byte.")
    print(f"Output ROM CRC32: {crc32(target):08x}")


if __name__ == "__main__":
    main()
