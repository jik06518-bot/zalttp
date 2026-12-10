"""Generate the Arabic presentation tiles and the native name-entry stripes."""
import struct
import unicodedata
from PIL import Image, ImageDraw, ImageFont
from tools.script import GLYPHS

LETTERS = "ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی"
NAME_TOKEN = "[Name]"
GLYPH_BASE = 0x160
FONT_PALETTE = 0x1800
SPACE = 32
LIGATURE = 33
STRIPES_START = 0x669C1  # $8CE9C1, after the name screen's background.
STRIPES_AVAILABLE = 0x66D7A - STRIPES_START


def word(value):
    return struct.pack("<H", value)


def glyph_forms():
    keys = [*LETTERS, "لا"]
    forms = {key: {} for key in keys}
    for point in range(0xFB50, 0xFF00):
        char = chr(point)
        parts = unicodedata.decomposition(char).split()
        if len(parts) < 2:
            continue
        key = "".join(chr(int(item, 16)) for item in parts[1:])
        if key in forms:
            forms[key][parts[0][1:-1]] = char
    return forms


def render_glyph(char, font, connect_right, connect_left):
    # Work at 2× and retain a common baseline for joining across tile edges.
    image = Image.new("L", (32, 24))
    draw = ImageDraw.Draw(image)
    draw.text((16, 15), char, 255, font=font, anchor="ms")
    bbox = image.getbbox()
    middle = Image.new("L", (8, 8))
    if bbox:
        left, _, right, _ = bbox
        width = min(8, max(2, round((right - left) * .53)))
        scaled = image.crop((left, 0, right, 22)).resize((width, 8), Image.Resampling.BOX)
        x = 0 if connect_left else 8 - width if connect_right else (8 - width) // 2
        middle.paste(scaled, (x, 0))
        # The font's join terminals are at the Arabic baseline (tile row 5).
        # Extend only a connected edge, keeping dots and ascenders intact.
        for side, joined in [(0, connect_left), (7, connect_right)]:
            if joined:
                edge = x if side == 0 else x + width - 1
                rows = [y for y in range(2, 7) if middle.getpixel((edge, y)) >= 60]
                y = min(rows, key=lambda row: abs(5 - row)) if rows else 5
                ImageDraw.Draw(middle).line((edge, y, side, 5), fill=255)
    return middle


def keyboard_id(row, column):
    # Four rows of eight keys. The original carousel wraps every 32 slots.
    return row * 8 + (-column % 8)


def prepare_name_assets(source, font_path, encode_tiles):
    font = ImageFont.truetype(str(font_path), 16, layout_engine=ImageFont.Layout.BASIC)
    forms = glyph_forms()
    tiles = bytearray(16)   # ID 0 is a transparent blank.
    table = bytearray()
    classes = bytearray()
    for key in [*LETTERS, " ", "لا"]:
        available = forms.get(key, {})
        table_row = []
        classes.append((1 if "final" in available else 0) | (2 if "initial" in available else 0))
        for index, context in enumerate(("isolated", "final", "initial", "medial")):
            if context in available:
                table_row.append(len(tiles) // 16)
                image = render_glyph(available[context], font, bool(index & 1), bool(index & 2))
                tiles.extend(encode_tiles(image, 76))
            else:
                table_row.append(table_row[0] if table_row else 0)
        table.extend(table_row)

    labels = Image.new("L", (128, 16))
    draw = ImageDraw.Draw(labels)
    for center, label, size in [
        (6, "نام بازیکن", 10),
        (13, "ثبت Start   حذف B   فاصله X", 9),
    ]:
        label_font = ImageFont.truetype(str(font_path), size)
        draw.text((64, center), label, 255, font=label_font, anchor="ms", direction="rtl", language="fa")
    label_id = len(tiles) // 16
    tiles.extend(encode_tiles(labels, 93))
    if GLYPH_BASE + len(tiles) // 16 > 0x200:
        raise ValueError("Persian name font exceeds free file-menu VRAM")

    def stripe(address, tile_ids):
        payload = b"".join(word(FONT_PALETTE + tile_id) for tile_id in tile_ids)
        return struct.pack(">HH", address, len(payload) - 1) + payload

    stripes = bytearray()
    for row in range(2):
        stripes += stripe(0x60A7 + row * 32, [
            GLYPH_BASE + label_id + row * 16 + col for col in range(16)
        ])
    # The IRQ scrolls a 64-tile-wide BG3 keyboard. At column zero the
    # selection is screen x=128, which maps to tile 14 on the first page.
    for row in range(4):
        for page in range(2):
            tilemap = []
            for x in range(page * 32, page * 32 + 32):
                ordinal = keyboard_id(row, ((x - 14) % 64) // 2)
                tilemap.append(GLYPH_BASE + table[ordinal * 4] if not x & 1 else GLYPH_BASE)
            stripes += stripe(0x6220 + row * 64 + page * 0x400, tilemap)
    stripes.append(0xFF)
    if len(stripes) > STRIPES_AVAILABLE or source[STRIPES_START + STRIPES_AVAILABLE - 1] != 0xFF:
        raise ValueError("Name stripe replacement does not fit verified ROM data")
    def at_dialogue_baseline(tile):
        # The 8px menu glyph fits at y=6..13 of a dialogue column.
        return bytes(12) + tile + bytes(4)

    menu_glyphs = bytes(tiles[:label_id * 16])
    dialogue = bytearray()
    for i in range(0, len(menu_glyphs), 16):
        dialogue.extend(at_dialogue_baseline(menu_glyphs[i:i + 16]))
    dialogue.extend(bytes(0x100 * 32 - len(dialogue)))
    for letter in GLYPHS:
        image = render_glyph(letter, font, False, False) if len(letter) == 1 else Image.new("L", (8, 8))
        dialogue.extend(at_dialogue_baseline(encode_tiles(image, 76)))
    dialogue.extend(bytes(0x170 * 32 - len(dialogue)))
    for digit in "۰۱۲۳۴۵۶۷۸۹":
        dialogue.extend(at_dialogue_baseline(encode_tiles(render_glyph(digit, font, False, False), 76)))
    return bytes(tiles), bytes(table), bytes(classes), bytes(stripes), bytes(dialogue)
