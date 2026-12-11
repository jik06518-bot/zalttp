"""Generate the Arabic presentation tiles and the native name-entry stripes."""
import struct
import unicodedata
from PIL import Image, ImageDraw, ImageFont
from tools.script import GLYPHS
from tools.screens import caption_mask
from tools.menus import pc

LETTERS = "ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی"
NAME_TOKEN = "[Name]"
KEY_BASE = 0x160
FONT_PALETTE = 0x1800
STRIPES_START = pc(0x8CE7BF)
STRIPES_BACKGROUND_END = pc(0x8CE9C1)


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


def render_glyph(char, font, connect_right, connect_left, size=16):
    """Draw an eight-pixel contextual glyph with a common joining row."""
    canvas = Image.new("L", (32, size))
    baseline = 11 if size == 16 else 6
    ImageDraw.Draw(canvas).text((16, baseline), char, 255, font=font, anchor="ms")
    box = canvas.getbbox()
    tile = Image.new("L", (8, size))
    if not box:
        return tile
    left, _, right, _ = box
    width = min(8, right - left)
    art = canvas.crop((left, 0, right, size))
    if art.width != width:
        art = art.resize((width, size), Image.Resampling.BOX)
    x = 0 if connect_left else 8 - width if connect_right else (8 - width) // 2
    tile.paste(art, (x, 0))
    join = baseline - 1
    for side, connected, edge in ((0, connect_left, x), (7, connect_right, x + width - 1)):
        if connected:
            # Keep both ends on the same scanline so adjacent cells join.
            rows = [y for y in range(join-2, join+2) if tile.getpixel((edge, y)) >= 70]
            y = min(rows, key=lambda row: abs(join - row)) if rows else join
            draw = ImageDraw.Draw(tile)
            draw.line((edge, y, edge, join), fill=255)
            draw.line((edge, join, side, join), fill=255)
    return tile


def name_screen(source, font_path, encode_tiles):
    atlas = {}

    def tiles(mask):
        data = encode_tiles(mask, 100, shadow=False)
        cells = []
        for i in range(0, len(data), 16):
            index = atlas.setdefault(data[i:i+16], len(atlas))
            slot = KEY_BASE + index if index < 0xA0 else 0x3C0 + index - 0xA0
            cells.append(FONT_PALETTE | slot)
        return cells

    def stripe(address, tile_ids):
        payload = b"".join(word(tile_id) for tile_id in tile_ids)
        return struct.pack(">HH", address, len(payload) - 1) + payload

    background = source[STRIPES_START:STRIPES_BACKGROUND_END]
    if background[-6:-4] != b"\x11\xf0":
        raise ValueError("Missing stock keyboard center divider")
    stripes = bytearray(background[:-6])
    # Extend the keyboard panel to put eight clear pixels between its rows.
    bottom = pc(0x8CE97F) - STRIPES_START
    if stripes[bottom:bottom+2] != b"\x13\x22":
        raise ValueError("Missing stock keyboard bottom border")
    struct.pack_into(">H", stripes, bottom, 0x1362)
    for row, left, right in ((25, 0x15AF, 0x15A8), (26, 0x15A7, 0x15AE)):
        stripes.extend(stripe(0x1002 + row*32, [left, *[0x147F]*26, right]))
    for row in (8, 9):
        stripes.extend(struct.pack(">HHH", 0x1004 + row*32, 0x402E, 0x7F14))
    heading = tiles(caption_mask("نام بازیکن", 17, (192, 16), font_path))
    for row in range(2):
        stripes.extend(stripe(0x60A4 + row*32, heading[row*24:(row+1)*24]))

    legend = Image.new("L", (192, 16))
    legend_border = ImageDraw.Draw(legend)
    for index, (button, action, split) in enumerate((
        ("A", "ورود", 12), ("B", "حذف", 12),
        ("X", "فاصله", 12), ("Start", "ثبت", 28),
    )):
        x = index * 48
        legend_border.rectangle((x, 1, x + split - 1, 14), outline=255)
        legend.paste(caption_mask(button, 11, (split - 4, 12), font_path), (x + 2, 2))
        legend.paste(caption_mask(action, 12, (46 - split, 16), font_path), (x + split + 2, 0))
    labels = tiles(legend)
    for row in range(2):
        stripes.extend(stripe(0x6104 + row*32, labels[row*24:(row+1)*24]))
    keys = [tiles(caption_mask(letter, 17, (24, 16), font_path)) for letter in LETTERS]
    for row in range(4):
        for half in range(2):
            cells = [tile for letter in reversed(keys[row*8:row*8+8])
                     for tile in letter[half*3:half*3+3]]
            stripes.extend(stripe(0x61E4 + row*96 + half*32, cells))
    stripes.append(0xFF)
    if len(atlas) > 0xE0:
        raise ValueError(f"Keyboard art needs {len(atlas)} tiles")
    return b"".join(atlas).ljust(0xA10, b"\0"), stripes


def prepare_name_assets(source, font_path, encode_tiles):
    face = ImageFont.truetype(str(font_path), 12, layout_engine=ImageFont.Layout.BASIC)
    forms = glyph_forms()
    tiles = [bytes(32)]  # ID zero is a transparent blank.
    table = bytearray()
    classes = bytearray()
    for key in [*LETTERS, " ", "لا"]:
        available = forms.get(key, {})
        table_row = []
        classes.append((1 if "final" in available else 0) | (2 if "initial" in available else 0))
        for index, context in enumerate(("isolated", "final", "initial", "medial")):
            if context in available:
                table_row.append(len(tiles))
                image = render_glyph(available[context], face, bool(index & 1), bool(index & 2))
                tiles.append(encode_tiles(image, 92, shadow=False))
            else:
                table_row.append(table_row[0] if table_row else 0)
        table.extend(table_row)
    if len(tiles) > 0x80:
        raise ValueError("Persian name font exceeds file-menu VRAM")
    name_tiles = b"".join(b"".join(tile[offset:offset+16] for tile in tiles).ljust(0x800, b"\0")
                         for offset in (0, 16))
    keyboard_tiles, stripes = name_screen(source, font_path, encode_tiles)

    dialogue = bytearray(b"".join(tiles).ljust(0x100 * 32, b"\0"))
    latin = ImageFont.truetype(str(font_path), 9, layout_engine=ImageFont.Layout.BASIC)
    for letter in GLYPHS:
        image = render_glyph(letter, latin, False, False) if len(letter) == 1 else Image.new("L", (8, 16))
        dialogue.extend(encode_tiles(image, 92, shadow=False))
    dialogue.extend(bytes(0x170 * 32 - len(dialogue)))
    for digit in "۰۱۲۳۴۵۶۷۸۹":
        dialogue.extend(encode_tiles(render_glyph(digit, face, False, False), 92, shadow=False))
    return name_tiles, keyboard_tiles, bytes(table), bytes(classes), bytes(stripes), bytes(dialogue)
