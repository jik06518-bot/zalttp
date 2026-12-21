"""Full-edition name entry. Each key owns four by three aligned BG3 tiles."""

import struct

from PIL import Image, ImageDraw, ImageFont

from tools.dashboard import BG, color, lettering, tile
from tools.menus import pack_words
from tools.persian_names import LETTERS, glyph_forms

# Index 0 is transparent. The keyboard displays BG3 alone over the backdrop.
RAMPS = [
    (0x1D3250, 0x385475, 0xEFF7FF),  # key
    (0x5EF3CC, 0xAAFFE6, 0x09233A),  # selected key
    (0x162A45, 0x577698, 0xECFAFF),  # name well
    (0x162A45, 0xF9C75D, 0xFFF2BE),  # heading and Start
    (0x162A45, 0x5EF3CC, 0xE4FFF5),
    (0x162A45, 0xFF8C96, 0xFFF1ED),
    (0x162A45, 0x7EB5FF, 0xF1F6FF),
    (0x162A45, 0x92ACCA, 0xBBD3ED),
]
BASE = 0x180  # After the file picker's two caption slots. Wrap at $8000.


def label(image, font, text, box, size, ink=3):
    x, y, w, h = box
    mask = lettering(font, text, size, w, h)
    image.paste(ink, (x + (w - mask.width) // 2, y + (h - mask.height) // 2), mask)


def form_mask(font, char, context):
    """Align the pen and the two join edges to a single baseline."""
    tmp = Image.new("L", (48, 24))
    ImageDraw.Draw(tmp).text((24, 17), char, 255, font=font, anchor="ms")
    left, _, right, _ = tmp.getbbox()
    glyph = tmp.crop((left, 0, right, 24))
    if glyph.width > 16:
        glyph = glyph.resize((16, 24), Image.Resampling.BOX)
    joins_right = context in ("final", "medial")
    joins_left = context in ("initial", "medial")
    x = 16 - glyph.width if joins_right else 0 if joins_left else (16 - glyph.width) // 2
    im = Image.new("L", (16, 24))
    im.paste(glyph, (x, 0))
    draw = ImageDraw.Draw(im)
    for join, edge, dest in [(joins_left, x, 0), (joins_right, x + glyph.width - 1, 15)]:
        if join:
            rows = [y for y in range(13, 19) if im.getpixel((edge, y)) >= 80]
            y = min(rows, key=lambda n: abs(n - 16)) if rows else 16
            draw.line((edge, y, edge, 16, dest, 16), fill=255, width=2)
    return im.point(lambda p: 3 if p >= 90 else 1)


def generate(font, form_ids, scratch):
    atlas = {}

    def cells(im, palette):
        result = []
        for y in range(0, im.height, 8):
            for x in range(0, im.width, 8):
                data = tile(im.crop((x, y, x + 8, y + 8)).tobytes())
                idx = atlas.setdefault(data, BASE + len(atlas))
                result.append(idx | (palette << 10))
        return result

    # Static screen. Fully specify all 32x32 cells including the overscan.
    canvas = Image.new("L", (256, 256))
    draw = ImageDraw.Draw(canvas)
    label(canvas, font, "نام بازیکن", (68, 4, 120, 24), 19)
    for x in (72, 184):
        draw.polygon([(x - 4, 16), (x, 12), (x + 4, 16), (x, 20)], fill=2)
        draw.point((x, 16), fill=3)
    for x in (15, 191):
        draw.line((x, 16, x + 50, 16), fill=2)
        draw.line((x + 10, 18, x + 40, 18), fill=1)
    draw.rounded_rectangle((12, 32, 243, 71), radius=7, outline=2, fill=1)
    draw.line((79, 40, 79, 63), fill=2)
    draw.rounded_rectangle((229, 43, 231, 60), radius=1, fill=2)
    label(canvas, font, "نامت را بنویس", (120, 40, 96, 24), 15, 2)
    for i, letter in enumerate(LETTERS):
        x, y = (7 - i % 8) * 32, 80 + (i // 8) * 24
        draw.rounded_rectangle((x + 3, y + 1, x + 28, y + 22), radius=4, fill=1, outline=2)
        label(canvas, font, letter, (x + 4, y + 2, 24, 20), 19)
    draw.line((10, 184, 245, 184), fill=1)
    for x, width, key, action, cap in [
        (192, 56, "A", "انتخاب", 16),
        (136, 48, "B", "حذف", 16),
        (72, 56, "X", "فاصله", 16),
        (8, 56, "Start", "ثبت", 32),
    ]:
        k = x + width - cap
        draw.rounded_rectangle((k, 195, x + width - 1, 212), radius=4, outline=2, fill=1)
        label(canvas, font, key, (k + 1, 196, cap - 2, 16), 12)
        label(canvas, font, action, (x, 193, width - cap - 2, 21), 13)
    screen = cells(canvas, 0)

    def paint(x, y, w, h, pal):
        for j in range(y, y + h):
            for k in range(x, x + w):
                screen[32 * j + k] = (screen[32 * j + k] & 1023) | (pal << 10)

    paint(0, 0, 32, 4, 3)
    paint(0, 4, 32, 5, 2)
    paint(15, 5, 12, 3, 7)
    paint(28, 5, 2, 3, 4)
    for x, w, pal in [(1, 7, 3), (9, 7, 6), (17, 6, 5), (24, 7, 4)]:
        paint(x, 24, w, 3, pal)

    # The keyboard's native column 0 is the rightmost tile, 7 is beside it.
    stripes = bytearray()
    for active in (0, 1):
        for i in range(32):
            col, row = ((i - 1) % 8) * 4, 10 + (i // 8) * 3
            for y in range(row, row + 3):
                start = y * 32 + col
                stripes.extend(struct.pack(">HH", 0x6000 + start, 7))
                stripes.extend(pack_words([c | active << 10 for c in screen[start : start + 4]]))
            stripes.extend(bytes(64 - 36))
    paint(28, 10, 4, 3, 1)

    counters = bytearray()
    for n, digit in enumerate("۰۱۲۳۴۵۶"):
        counter = Image.new("L", (48, 24), 1)
        # Separate numbers to keep the direction independent of BiDi libraries.
        for x, t in ((4, digit), (17, "/"), (30, "۶")):
            label(counter, font, t, (x, 0, 14, 17), 15)
        for k in range(6):
            ImageDraw.Draw(counter).rectangle(
                (4 + 7 * k, 20, 8 + 7 * k, 21), fill=2 if k < n else 0
            )
        data = cells(counter, 4)
        for row in range(3):
            start = (5 + row) * 32 + 3
            if n == 0:
                screen[start : start + 6] = data[row * 6 : row * 6 + 6]
            counters.extend(struct.pack(">HH", 0x6000 + start, 11))
            counters.extend(pack_words(data[row * 6 : row * 6 + 6]))
        counters.extend(bytes(64 - 48))

    # Preview glyphs reuse exactly the form IDs selected by ShapeName, while
    # their larger drawings and palettes never appear in the file list.
    blank = cells(Image.new("L", (16, 24), 1), 2)
    face = ImageFont.truetype(str(font), 20, layout_engine=ImageFont.Layout.BASIC)
    forms = glyph_forms()
    previews = [blank] * 128
    for i, key in enumerate([*LETTERS, " ", "لا"]):
        for j, context in enumerate(("isolated", "final", "initial", "medial")):
            char = forms.get(key, {}).get(context)
            if char:
                previews[form_ids[i * 4 + j]] = cells(form_mask(face, char, context), 2)
    preview = bytearray()
    for entry in previews:
        preview.extend(pack_words(entry + [0, 0]))
    placeholder = []
    for row in range(3):
        start = (5 + row) * 32 + 15
        placeholder.extend(screen[start : start + 12])
    if len(atlas) > 1024 - BASE:
        raise ValueError(f"Name entry exceeds BG3 storage: {len(atlas)} tiles")
    palette = pack_words([color(c) for ramp in RAMPS for c in (BG, *ramp)])
    art = b"".join(atlas).ljust((1024 - BASE) * 16, b"\0")
    (scratch / "entry.bin").write_bytes(
        art + pack_words(screen) + palette + stripes + counters + preview + pack_words(placeholder)
    )
