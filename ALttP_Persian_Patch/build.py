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
from tools.skins import write_skins
from tools.skin_pack import full_skin_specs
from tools.script import MESSAGE_COUNT, iter_messages
from tools.persian_names import prepare_name_assets, NAME_TOKEN
from tools.menus import patch_file_labels, patch_pause_labels, pc
from tools.palettes import patch_palettes
from tools.credits import credit_warmup, end_art, roll_stripes, scene_stripes
from tools.screens import (boot_logo, caption_mask, counter_tiles, dungeon_map_letters,
                           game_over_letters, hud_symbols, title_letters)

ROOT = Path(__file__).resolve().parent
FONT = ROOT / "assets/font/PersianScreen-Regular.ttf"
PIXEL_FONT = ROOT / "assets/font/Unixel-Regular.ttf"
SHA1 = "6d4f10a8b10e10dbe624cb23cf03b88bb8252973"
REDUX_SHA256 = "5bddeba25c012103d4e4720cda87079ac9948b1b14c54dd39733d24d1d28f547"
WIDTH, HEIGHT = 168, 16
BODY_SIZE = 13
BANK_SIZE = 0x8000
# SPC upload streams in the verified USA 1.0 image. The light-world
# stream begins inside the first range.
STOCK_AUDIO = ((0xC8000, 0xD5337), (0xD5380, 0xD7424), (0xD8000, 0xDB1D7))
COMMANDS = {
    "NextPic": (0x67, False), "Name": (0x6A, False), "Window": (0x6B, True),
    "Choose": (0x68, False), "Item": (0x69, False), "Selchg": (0x6F, False),
    "Choose3": (0x71, False), "Choose2": (0x72, False), "Number": (0x6C, True),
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
    maximum = {0x6B: 2, 0x6D: 1, 0x77: 7, 0x78: 15, 0x6C: 3}.get(opcode, 99)
    if has_argument and argument > maximum:
        raise ValueError(f"Argument out of range for {token}")
    return bytes((opcode, argument)) if has_argument else bytes((opcode,))


def rasterize(line, font):
    return rasterize_line(line, font)[0]


def rasterize_line(line, font, gutter=0):
    cursor = line.startswith(("› ", ">"))
    if cursor:
        line = line[1:].lstrip()
    pieces = re.split(r"(\[Name\]|(?:\[Number 0[0-3]\])+)", line)
    numbers = {}
    if pieces.count(NAME_TOKEN) > 1:
        raise ValueError(f"Only one player name fits on a dialogue line: {line!r}")
    if any(ord(c) < 32 or c in "[]كي" for c in "".join(pieces[::2])):
        raise ValueError(f"Invalid dialogue characters: {line!r}")

    # Shape once at the common body size, then fit only the horizontal
    # advance. Dynamic fields retain their eight-pixel tile boundaries.
    layout = dict(font=font, anchor="rs", direction="rtl", language="fa")
    fragments = []
    for text in pieces[::2]:
        if not text.strip():
            fragments.append(None)
            continue
        left, top, right, bottom = font.getbbox(text, anchor="rs", direction="rtl", language="fa")
        fragment = Image.new("L", (right - left, bottom - top))
        ImageDraw.Draw(fragment).text((-left, -top), text, 255, **layout)
        fragments.append((fragment, top))

    minimum = max(gutter, 8 if cursor else 1)
    for percent in (100, 96, 92, 88, 84, 80, 76):
        image = Image.new("L", (WIDTH, HEIGHT))
        right = WIDTH - 4
        name_start = None
        numbers = {}
        for index, piece in enumerate(pieces):
            if index % 2 == 0:
                item = fragments[index // 2]
                if item is None:
                    continue
                art, top = item
                width = max(1, round(art.width * percent / 100))
                height = min(HEIGHT, art.height)
                right -= width
                if right < minimum:
                    break
                if (width, height) != art.size:
                    art = art.resize((width, height), Image.Resampling.BOX)
                y = max(0, min(11 + top, HEIGHT - height))
                image.paste(art, (right, y))
                continue
            edge = WIDTH if index == 1 and not pieces[0].strip() else ((right - 2) // 8) * 8
            if piece == NAME_TOKEN:
                name_start = edge - 48
                right = name_start
            else:
                for selector in reversed(re.findall(r"Number (\d+)", piece)):
                    edge -= 8
                    numbers[edge // 8] = int(selector)
                right = edge
            if right < minimum - 1:
                break
            right -= 2
        else:
            if cursor:
                x = 16 if gutter == 32 else 0
                ImageDraw.Draw(image).line(((x, 5), (x + 4, 8), (x, 11)), fill=255)
            return encode_tiles(image, 99), name_start, numbers
    raise ValueError(f"Line fails the {WIDTH}×{HEIGHT} pixel budget: {line!r}")


def encode_tiles(image, threshold, hud_palette=False, shadow=True):
    pixels = image.load()
    width, height = image.size
    tiles = bytearray()
    for tile_y in range(0, height, 8):
        for tile_x in range(0, width, 8):
            for y in range(tile_y, tile_y + 8):
                ink = shade = 0
                for x in range(tile_x, tile_x + 8):
                    mask = 128 >> (x - tile_x)
                    if pixels[x, y] >= threshold:
                        ink |= mask
                    elif shadow and x and y and pixels[x - 1, y - 1] >= threshold:
                        shade |= mask
                tiles.extend((shade, ink | shade if hud_palette else ink))
    return bytes(tiles)


def compact_line(pixels, name_start, numbers):
    """Trim left padding and interleave the two 8×8 tiles in each column."""
    row_bytes = WIDTH * 2
    columns = [
        pixels[offset:offset + 16] + pixels[row_bytes + offset:row_bytes + offset + 16]
        for offset in range(0, row_bytes, 16)
    ]
    first = next((index for index, col in enumerate(columns) if any(col)), len(columns) - 1)
    name_right = 0xFFFF
    if name_start is not None:
        first = min(first, name_start // 8)
        name_right = (name_start // 8 + 5) * 16
    first = min([first, *numbers])
    selectors = bytes(numbers.get(i, 255) for i in range(21)) + b"\xff"
    return struct.pack("<HH", first * 16, name_right) + selectors + b"".join(columns[first:])


def encode_message(tokens, font):
    stream = bytearray()
    lines = []
    can_draw = True
    pending = []
    gutter = 32 if any(t in {"[Choose]", "[Selchg]"} for t in tokens) else 8 if any(t in {"[Choose2]", "[Choose3]"} for t in tokens) else 0

    def flush():
        nonlocal can_draw
        if not pending:
            return
        if not can_draw or len(lines) >= 0x67:
            raise ValueError("Each bitmap needs its own row or scroll command")
        can_draw = False
        stream.append(len(lines))
        line = "".join(pending)
        lines.append(compact_line(*rasterize_line(line, font, gutter)))
        pending.clear()

    for token in tokens:
        if token.startswith("[") and token != NAME_TOKEN and not token.startswith("[Number "):
            flush()
            code = control(token)
            stream.extend(code)
            can_draw |= code[0] in {0x73, 0x74, 0x75, 0x76}
        else:
            pending.append(token)
    flush()
    stream.append(0x7F)
    return stream, lines


def message_record(stream, lines, address):
    stream_at = address + 2 + len(lines) * 2
    pointer = stream_at + len(stream)
    pointers = [stream_at]
    for line in lines:
        pointers.append(pointer)
        pointer += len(line)
    return struct.pack(f"<{len(pointers)}H", *pointers) + stream + b"".join(lines)


def verify_message_controls(source, messages):
    """Match control commands against the source stream without exporting its text."""
    for index, tokens in enumerate(iter_messages(source)):
        if index in messages:
            original = b"".join(t for t in tokens if 0x67 <= t[0] < 0x7F)
            authored = b"".join(control(t) for t in messages[index] if t.startswith("["))
            if authored != original:
                raise ValueError(f"Control stream changed for message {index}")


def reduce_flashes(target):
    """Use the gentler Virtual Console timings for three known flash effects."""
    edits = (
        (0x8CFE6F, b"\x1f", b"\x08"),            # Title sword flash intensity.
        (0x87A50D, b"\x03\x03", b"\x18\x18"),    # Ether's last two stages.
        (0x8ED805, b"\x0e\x00", b"\x02\x00"),    # Tower seal red ramp.
        (0x8ED818, b"\xc0\x01", b"\x40\x00"),    # Tower seal green ramp.
        (0x8ED82B, b"\x00\x38", b"\x00\x08"),    # Tower seal blue ramp.
    )
    for address, original, replacement in edits:
        start = pc(address)
        end = start + len(original)
        if target[start:end] != original:
            raise ValueError(f"Unexpected flash data at {address:06X}")
        target[start:end] = replacement


def assemble(source, messages, asar, scratch, dim_flashes=False, original=None, skins=(), skin_pack=None, full=False):
    redux = original is not None
    if not features.check_feature("raqm"):
        raise ValueError("Pillow must be built with libraqm for Arabic shaping and Unicode BiDi")
    font = ImageFont.truetype(str(FONT), BODY_SIZE)
    # Reserve $A0 for code and pointers. Store each message record inside one bank.
    target = bytearray(source.ljust(0x400000, b"\0"))
    pointers = bytearray(MESSAGE_COUNT * 4)
    # Redux stores maps and graphics in $A1–$A8.
    slot, used = (0x29 if redux else 0x21), 0
    for index, tokens in sorted(messages.items()):
        stream, lines = encode_message(tokens, font)
        size = 2 + 2 * len(lines) + len(stream) + sum(map(len, lines))
        if size > BANK_SIZE:
            raise ValueError(f"Message {index} exceeds its bank")
        if used + size > BANK_SIZE:
            slot, used = slot + 1, 0
        if slot == 0x3E:  # Banks $BE–$C0 hold screens, credits and file graphics.
            slot, used = 0x41, 0
        if slot >= 0x7E:
            raise ValueError("Translation data exceeds the expanded ROM")
        address = 0x8000 + used
        blob = message_record(stream, lines, address)
        struct.pack_into("<HH", pointers, index * 4, address, 0x80 | slot)
        offset = slot * BANK_SIZE + used
        target[offset:offset + len(blob)] = blob
        used += len(blob)

    target[0x7FD7] = 0x0C  # 4 MiB
    patch_palettes(target)
    if dim_flashes:
        reduce_flashes(target)
    name_tiles, keyboard, forms, classes, name_stripes, dialogue_tiles = prepare_name_assets(source, FONT, encode_tiles)
    if full:
        from tools.name_entry import generate
        if any(target[0x388000:0x390000]):
            raise ValueError("Name entry overlaps another asset")
        generate(FONT, forms, scratch)
    (scratch / "keyboard_tiles.bin").write_bytes(keyboard)
    (scratch / "name_screen.bin").write_bytes(name_stripes)
    (scratch / "name_tiles.bin").write_bytes(name_tiles)
    (scratch / "name_dialogue_tiles.bin").write_bytes(dialogue_tiles)
    (scratch / "name_forms.bin").write_bytes(forms)
    (scratch / "name_classes.bin").write_bytes(classes)
    file_tiles, file_digits = patch_file_labels(target, FONT, encode_tiles, full)
    (scratch / "file_tiles.bin").write_bytes(file_tiles)
    (scratch / "file_digits.bin").write_bytes(file_digits)
    pause_tiles, pause_titles, pause_items = patch_pause_labels(target, FONT, encode_tiles, redux)
    counters = counter_tiles(encode_tiles)
    if redux:
        # Use the same Persian digits in the pause timer, with the menu's
        # solid background instead of the HUD's transparent pixels.
        digits = bytes(b ^ a for a, b in zip(counters[::2], counters[1::2]))
        colon = bytes([0, 24, 24, 0, 0, 24, 24, 0])
        pause_tiles += bytes(v for mask in digits + colon for v in (mask ^ 255, 255))
    if full:
        from tools.dashboard import inventory
        pause_tiles = inventory(FONT, pause_tiles, scratch)
    (scratch / "pause_tiles.bin").write_bytes(pause_tiles)
    (scratch / "pause_titles.bin").write_bytes(pause_titles)
    (scratch / "pause_items.bin").write_bytes(pause_items)
    path = scratch / "target.sfc"
    (scratch / "table.bin").write_bytes(pointers)
    hud = caption_mask("جان", 11, (16, 8), FONT)
    (scratch / "hud.bin").write_bytes(encode_tiles(hud, 100, hud_palette=True, shadow=False))
    title, copyright_art, title_map = title_letters(target, FONT)
    if redux:
        if source[0x108000:0x108004] != bytes.fromhex("10 00 07 FF") or len(title_map) != 0x800:
            raise ValueError("Unexpected Redux title map")
        target[0x108004:0x108804] = title_map
    (scratch / "boot_logo.bin").write_bytes(boot_logo(target, FONT))
    (scratch / "title_tiles.bin").write_bytes(title)
    (scratch / "copyright_tiles.bin").write_bytes(copyright_art)
    map_tiles, map_level, map_floors = dungeon_map_letters(target, FONT, encode_tiles)
    (scratch / "dungeon_map_tiles.bin").write_bytes(map_tiles)
    (scratch / "dungeon_level.bin").write_bytes(map_level)
    (scratch / "dungeon_map_floors.bin").write_bytes(map_floors)
    (scratch / "counter_tiles.bin").write_bytes(counters)
    (scratch / "hud_symbols.bin").write_bytes(hud_symbols(encode_tiles))
    (scratch / "game_over_tiles.bin").write_bytes(game_over_letters(target, FONT))
    (scratch / "credits_scenes.bin").write_bytes(scene_stripes(FONT, encode_tiles))
    credits_first, credits_last = roll_stripes(FONT, encode_tiles)
    (scratch / "credits_roll_first.bin").write_bytes(credits_first)
    (scratch / "credits_roll_last.bin").write_bytes(credits_last)
    (scratch / "credits_warmup.bin").write_bytes(credit_warmup(credits_first, PIXEL_FONT, encode_tiles))
    (scratch / "end_tiles.bin").write_bytes(end_art(FONT))
    if redux:
        write_skins(target, original, skins, FONT, encode_tiles, scratch, skin_pack, full)
    path.write_bytes(target)
    for name in ("dialogue.asm", "hud.asm", "names.asm", "menus.asm", "screens.asm", "quality.asm", "skins.asm", "dashboard.asm", "name_entry.asm", "appearance.asm"):
        shutil.copyfile(ROOT / "src/asm" / name, scratch / name)
    subprocess.run([asar, f"-Dfull={int(full)}", f"-Dredux={int(redux)}", f"-Dextended={int(bool(skin_pack))}",
                    str(scratch / "dialogue.asm"), str(path)], check=True)
    target = path.read_bytes()
    if redux:
        expected = source[0x108000:0x108004] + title_map + source[0x108804:0x148000]
        if target[0x108000:0x148000] != expected:
            raise ValueError("Persian assets collided with Redux map data")
    if any(source[start:end] != target[start:end] for start, end in STOCK_AUDIO):
        raise ValueError("An original SPC sound bank was modified")
    checksum_inverse, checksum = struct.unpack_from("<HH", target, 0x7FDC)
    if checksum_inverse ^ checksum != 0xFFFF or sum(target) & 0xFFFF != checksum:
        raise ValueError("Assembler returned an invalid SNES header checksum")
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--asar", default="asar")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument("--reduced-flashes", action="store_true", help="build the reduced-flash variant")
    variant.add_argument("--redux", type=Path, help="combine the official Link to the Past Redux.bps with Persian")
    parser.add_argument("--skin", action="append", default=[], metavar="NAME=FILE",
                        help="add a local player ZSPR or SPR to Redux (repeat up to four times)")
    parser.add_argument("--skin-pack", type=Path, help="folder with the eight unpacked skin pack inputs")
    parser.add_argument("--full-skins", type=Path,
                        help="folder with five ZSPR files for the full USA patch only")
    args = parser.parse_args()
    if args.full_skins:
        if not args.skin_pack or args.skin:
            parser.error("--full-skins requires --skin-pack and cannot be combined with --skin")
        args.skin = full_skin_specs(args.full_skins)
    if (args.skin or args.skin_pack) and not args.redux:
        parser.error("Skin options require --redux")
    source = load_rom(args.rom)
    messages = {int(k): v for k, v in json.loads(
        (ROOT / "translation/dialogue.json").read_text(encoding="utf-8")).items()}
    verify_message_controls(source, messages)
    base = source
    name = "Reduced_Flashes" if args.reduced_flashes else "Dialogue_Preview"
    if args.redux:
        redux_patch = args.redux.read_bytes()
        if hashlib.sha256(redux_patch).hexdigest() != REDUX_SHA256:
            parser.error("Expected the supported Link to the Past Redux.bps (see README)")
        base = patch.apply(source, redux_patch)
        name = "Redux_Skins" if args.skin_pack else "Redux"
        if args.full_skins:
            name = "Full"
        # Redux awards Wisdom in the blue dungeon and Power in the red one.
        for index, phrase in ((90, "آویز خرد را به دست آوردی!"), (91, "آویز قدرت را به دست آوردی!"),
                              (131, "آویز خرد را گرفتی!"), (132, "آویز قدرت را گرفتی!")):
            messages[index][0] = phrase
    with tempfile.TemporaryDirectory() as temp:
        target = assemble(base, messages, args.asar, Path(temp), args.reduced_flashes,
                          source if args.redux else None, args.skin, args.skin_pack, bool(args.full_skins))
    bps = patch.create(source, target)
    if patch.apply(source, bps) != target:
        raise ValueError("BPS round trip returned different ROM bytes")
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build/test.sfc").write_bytes(target)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / f"ALttP_Persian_{name}.bps").write_bytes(bps)
    if args.redux and not args.full_skins:
        overlay = patch.create(base, target)
        if patch.apply(base, overlay) != target:
            raise ValueError("Redux overlay round trip failed")
        (args.output / f"ALttP_Persian_for_{name}.bps").write_bytes(overlay)
    if args.skin_pack and not args.skin:
        previous = ROOT / "dist/ALttP_Persian_Redux.bps"
        if previous.exists():
            old = patch.apply(source, previous.read_bytes())
            if crc32(old) == 0x72D4DCC0:
                upgrade = patch.create(old, target)
                if patch.apply(old, upgrade) != target:
                    raise ValueError("Skin upgrade round trip failed")
                (args.output / "ALttP_Persian_5_to_13.bps").write_bytes(upgrade)
    print(f"{len(messages)}/{MESSAGE_COUNT} dialogue slots patched. BPS reapplied byte-for-byte.")
    print(f"Output ROM CRC32: {crc32(target):08x}")


if __name__ == "__main__":
    main()
