"""Generate right-aligned native menu lettering, using the existing tilemaps."""
import struct

from PIL import Image, ImageDraw, ImageFont

FILE_TILE_BASE = 0x300
PAUSE_TILE_BASE = 0x180


def pc(address):
    return ((address >> 16) & 0x7F) * 0x8000 + (address & 0x7FFF)


def pack_words(values):
    return struct.pack(f"<{len(values)}H", *values)


class Atlas:
    def __init__(self, base, font_path, encode_tiles, opaque=False, first_slots=()):
        self.base = base
        self.encode_tiles = encode_tiles
        self.font_path = font_path
        self.tiles = {}
        self.opaque = opaque
        self.first_slots = first_slots

    def raster(self, text, cols, rows, font_size=11, inset=0, center=False):
        image = Image.new("L", (cols * 8, rows * 8))
        font = ImageFont.truetype(str(self.font_path), font_size)
        draw = ImageDraw.Draw(image)
        # Tight crop keeps the baseline stable within each label and allows
        # small captions to fit a single native 8-pixel tile row.
        params = dict(font=font, anchor="rs", direction="rtl", language="fa")
        if text:
            left, top, right, bottom = draw.textbbox((0, 0), text, **params)
            height = bottom - top
            width = right - left
            if width > image.width - 2 * inset or height > image.height:
                if font_size <= 6:
                    raise ValueError(f"Menu label does not fit: {text!r}")
                return self.raster(text, cols, rows, font_size - 1, inset, center)
            # Put ascenders, descenders and dots inside the label's tile bounds.
            x = (image.width - width) // 2 - left if center else image.width - inset - right
            draw.text((x, (image.height - height) // 2 - top), text, 255, **params)
        tiles = self.encode_tiles(image, 99, shadow=False)
        if self.opaque:
            # Match the inventory's native tiles: color 2 for lettering
            # and opaque color 3 for the black interior of each panel.
            return bytes(component for ink in tiles[1::2] for component in (ink ^ 0xFF, 0xFF))
        return tiles

    def line(self, text, cols, rows, palette, font_size=13, blank=None, inset=0):
        tiles = self.raster(text, cols, rows, font_size, inset)
        out = []
        empty_tile = bytes([0xFF if self.opaque else 0]) * 16
        for offset in range(0, len(tiles), 16):
            tile = tiles[offset:offset + 16]
            if blank is not None and tile == empty_tile:
                out.append(blank)
            else:
                index = self.tiles.setdefault(tile, len(self.tiles))
                out.append(palette | (self.first_slots[index] if index < len(self.first_slots)
                                      else self.base + index - len(self.first_slots)))
        return out

    def bytes(self, capacity):
        if len(self.tiles) > capacity:
            raise ValueError(f"Menu atlas needs {len(self.tiles)} tiles, limit is {capacity}")
        return b"".join(self.tiles)


# Verified stripe pairs. Every replacement keeps the exact native payload
# length, so blinking, selection, and the next stripe still work.
FILE_LABELS = [
    (0x8CE2A8, 0x8CE2C8, 14, "انتخاب فایل"),
    (0x8CE2E8, 0x8CE304, 12, "کپی فایل"),
    (0x8CE320, 0x8CE33C, 12, "حذف فایل"),
    (0x8CE456, 0x8CE472, 12, "حذف فایل"),
    (0x8CE48E, 0x8CE4C2, 24, "کدام فایل را حذف می‌کنی؟"),
    (0x8CE4F6, 0x8CE50E, 10, ""),
    (0x8CE526, 0x8CE532, 4, "برگشت"),
    (0x8CE63C, 0x8CE658, 12, "کپی فایل"),
    (0x8CE674, 0x8CE680, 4, "برگشت"),
    (0x8CE68D, 0x8CE6A7, 11, "کدام فایل؟"),
    (0x8CE73A, 0x8CE754, 11, "به کدام فایل؟"),
    (0x8CD246, 0x8CD258, 7, "کپی شود؟"),
    (0x8CD436, 0x8CD45C, 17, "این فایل حذف شود؟"),
]


def patch_file_labels(target, font_path, encode_tiles, full=False):
    atlas = Atlas(FILE_TILE_BASE, font_path, encode_tiles)
    for upper, lower, width, text in FILE_LABELS:
        values = atlas.line(text, width, 2, 0x1800, blank=0x18A9)
        if full and upper == 0x8CE2A8:
            hint = atlas.line("چیت X", 6, 2, 0x1800, font_size=12, blank=0x18A9)
            for y in range(2):
                values[14*y:14*y+6] = hint[6*y:6*y+6]
        for row, address in enumerate((upper, lower)):
            start = pc(address)
            if int.from_bytes(target[start + 2:start + 4], "big") != 2 * width - 1:
                raise ValueError(f"Unexpected file stripe at {address:06X}")
            target[start + 4:start + 4 + 2 * width] = pack_words(values[row * width:(row + 1) * width])
    digits = [atlas.raster(f"{digit}.", 1, 2, 9) for digit in "۱۲۳"]
    digit_tiles = b"".join(tile[row:row + 16] for row in (0, 16) for tile in digits)
    return atlas.bytes(0xC0), digit_tiles


# Entry order is the stock item/variant indexing. Item art and numbers are
# still selected by the original inventory engine.
PAUSE_TABLES = [
    (0x8DF1C9, 8, 2, ["کمان", "بومرنگ", "قلاب پرتابی", "بمب", "قارچ",
                       "عصای آتش", "عصای یخ", "بومبوس", "اتر", "زلزله",
                       "فانوس", "چکش جادویی", "بیل", "تور حشرات", "کتاب مودورا",
                       "قارچ", "عصای سوماریا", "عصای بیرنا", "شنل جادویی", ""]),
    (0x8DF449, 8, 2, ["قارچ", "شیشه", "داروی جان", "داروی جادو", "داروی کامل",
                       "پری", "زنبور", "زنبور زرین"]),
    (0x8DF549, 8, 2, ["پودر جادویی"]),
    (0x8DF569, 8, 2, ["اوکارینا", "اوکارینا"]),
    (0x8DF5A9, 8, 2, ["آینهٔ جادویی"]),
    (0x8DF5C9, 8, 2, ["کمان نقره‌ای", "کمان", "کمان نقره‌ای"]),
    (0x8DF931, 5, 2, ["بلند کردن ۲", "بلند کردن ۳"]),
]


def patch_pause_labels(target, font_path, encode_tiles, redux=False):
    # The stock English ability and item font occupied $150–$16F.
    atlas = Atlas(PAUSE_TILE_BASE, font_path, encode_tiles, opaque=True,
                  first_slots=range(0x150, 0x170))

    def label(text, cols, rows, palette=0x2400, font_size=13, inset=0):
        return atlas.line(text, cols, rows, palette, font_size, blank=palette | 0xF5, inset=inset)

    item_images = {}
    for address, cols, rows, text in PAUSE_TABLES:
        if 0x8DF1C9 <= address < 0x8DF600:
            values = []
            for phrase in text:
                art = atlas.raster(phrase, cols, rows, font_size=13)
                index = item_images.setdefault(art, len(item_images))
                # The NMI replaces this marker before the tilemap DMA.
                values.extend([0x2700 | index, *range(0x25F1, 0x2600)])
        else:
            if redux:
                continue
            palette = 0x2C00 if address == 0x8DF931 else 0x2400
            values = [value for phrase in text
                      for value in label(phrase, cols, rows, palette, inset=2 if cols == 5 else 0)]
        start = pc(address)
        target[start:start + len(values) * 2] = pack_words(values)

    if redux:
        # Redux increments the header's tile number vertically, then horizontally.
        # Its banner background is palette index 1 and its lettering is index 2.
        title = atlas.raster("ابزار و تجهیزات", 9, 2, 14)
        banner = bytearray()
        for column in range(9):
            for row in range(2):
                start = (column + row * 9) * 16
                for background in title[start:start + 16:2]:
                    banner.extend((background, background ^ 0xFF))
        for title in ("آویزها", "بلورها"):
            banner.extend(atlas.raster(title, 8, 2, 15, inset=4))
        return bytes(banner), b"", b"".join(item_images)

    for address, title in ((0x8DE860, "آویزها"), (0x8DE914, "بلورها")):
        cells = label(title, 8, 2, font_size=16, inset=2)
        for row in range(2):
            start = pc(address) + (11 + row * 10) * 2
            target[start:start + 16] = pack_words(cells[row * 8:(row + 1) * 8])

    for entry, title in enumerate(("بلند کردن ۱", "خواندن", "گفت‌وگو", None,
                                  "کشیدن", "دویدن", "شنا", None)):
        if title:
            start = pc(0x8DF959) + entry * 20
            target[start:start + 20] = pack_words(label(title, 5, 2, 0x2C00, inset=2))

    # Free the lower title row by moving all action labels down one tile.
    for first, last, opcode in ((0x8DE6F6, 0x8DE732, 0x99), (0x8DE823, 0x8DE85F, 0x8D)):
        # Move the lower store first so the search cannot match a store
        # that was just moved into its old destination.
        for column in range(5):
            for row in (1, 0):
                destination = 0x1588 + column * 2 + row * 0x40
                pattern = bytes((opcode,)) + struct.pack("<H", destination)
                start = target.find(pattern, pc(first), pc(last))
                if start < 0:
                    raise ValueError(f"Missing action label store at {destination:04X}")
                struct.pack_into("<H", target, start + 1, destination + 0x40)

    items = label("ابزار", 6, 2, font_size=16, inset=2)
    actions = label("کنش‌ها", 6, 2, font_size=16, inset=2)
    equipment = label("تجهیزات", 8, 2, font_size=16, inset=2)
    dungeon = label("ابزار سیاه‌چال", 8, 2, font_size=15, inset=2)
    start = pc(0x8DED09)
    target[start:start + 32] = pack_words(equipment[8:] + dungeon[8:])
    if len(item_images) > 64:
        raise ValueError("Too many dynamic pause item labels")
    return (atlas.bytes(0x90), pack_words(items + actions + equipment[:8] + dungeon[:8]),
            b"".join(item_images))
