"""Generate BG3 dashboard tiles, palettes and maps for the 19-look build."""

from functools import lru_cache
import struct
from PIL import Image, ImageDraw, ImageFont

from tools.menus import pack_words

# Each 8px tile has one of eight three-color ramps and a shared backdrop.
BG = 0x0B1429
RAMPS = [
    (0x172842, 0x415B79, 0xE2EFFF),
    (0x113B50, 0x4EE7CA, 0xFFFFFF),
    (0x172842, 0xFFCE62, 0xFFF3C7),
    (0x172842, 0xFC606C, 0xFFE4DE),
    (0x172842, 0x63D78A, 0xDCFFBA),
    (0x172842, 0x6996FF, 0xC6EAFF),
    (0x172842, 0xA08DFF, 0xF5E9FF),
    (0x172842, 0x748DAE, 0xC4D7EF),
]
TABS = ["منو", "چیت‌ها", "ظاهر", "راهنما"]
CHEATS = ["جان کامل", "جادوی کامل", "۹۹۹ روپیه", "بمب نامحدود", "تیر نامحدود"]


def color(rgb):
    return (rgb >> 19) | ((rgb >> 11 & 31) << 5) | ((rgb >> 3 & 31) << 10)


@lru_cache(maxsize=4096)
def tile(raw):
    out = bytearray()
    for i in range(0, 64, 8):
        line = raw[i : i + 8]
        for plane in (0, 1):
            out.append(sum(((c >> plane) & 1) << (7 - x) for x, c in enumerate(line)))
    return bytes(out)


@lru_cache(maxsize=256)
def lettering(font, text, size, w, h):
    face = ImageFont.truetype(str(font), size)
    left, top, right, bottom = face.getbbox(text, direction="rtl", language="fa")
    if right - left > w or bottom - top > h:
        if size <= 7:
            raise ValueError(f"Text overflow: {text}")
        return lettering(font, text, size - 1, w, h)
    mask = Image.new("L", (right - left, bottom - top))
    ImageDraw.Draw(mask).text(
        (-left, -top), text, font=face, direction="rtl", language="fa", fill=255
    )
    return mask.point(lambda p: 255 if p >= 102 else 0)


class Page:
    def __init__(self, font, active):
        self.font = font
        self.img = Image.new("L", (256, 224))
        self.draw = d = ImageDraw.Draw(self.img)
        self.ramps = list(RAMPS)
        self.pal = [[0] * 32 for _ in range(28)]
        for i, caption in enumerate(TABS):
            x = 176 - 48 * i
            on = i == active
            self.area(x, 8, 48, 24, 1 if on else 7)
            d.rounded_rectangle((x + 1, 8, x + 46, 30), radius=4, fill=1)
            if on:
                d.line((x + 6, 30, x + 41, 30), fill=2, width=2)
            self.text(caption, x + 2, 10, 44, 17, 14, 3 if on else 2)
        for x, key in [(8, "L"), (232, "R")]:
            d.rounded_rectangle((x, 12, x + 15, 26), radius=4, outline=2)
            self.text(key, x, 12, 16, 15, 12)

    def text(self, text, x, y, w, h, size=14, ink=3, right=False):
        mask = lettering(self.font, text, size, w, h)
        dx = w - mask.width
        self.img.paste(ink, (x + (dx if right else dx // 2), y + (h - mask.height) // 2), mask)

    def area(self, x, y, w, h, p):
        for j in range(y // 8, (y + h) // 8):
            for i in range(x // 8, (x + w) // 8):
                self.pal[j][i] = p

    def footer(self, controls):
        self.draw.line((12, 193, 243, 193), fill=1)
        w = 240 // len(controls)
        for i, (key, text) in enumerate(controls):
            x = 248 - (i + 1) * w
            self.draw.rounded_rectangle(
                (x + w - 21, 199, x + w - 5, 215), radius=5, fill=1, outline=2
            )
            self.text(key, x + w - 21, 199, 17, 17, 12)
            self.text(text, x + 2, 198, w - 26, 18, 12)

    def encode(self, tiles):
        words = []
        raw = self.img.tobytes()
        for y in range(28):
            for x in range(32):
                start = y * 2048 + x * 8
                data = tile(b"".join(raw[p : p + 8] for p in range(start, start + 2048, 256)))
                idx = tiles.setdefault(data, len(tiles))
                words.append(idx | self.pal[y][x] << 10)
        if len(tiles) > 384:
            raise ValueError(f"Dashboard overflow: {len(tiles)} tiles")
        return pack_words(words).ljust(2048, b"\0")

    def palette(self):
        return pack_words([color(c) for ramp in self.ramps for c in (BG, *ramp)])


def cheats(font, cursor, flags):
    page = Page(font, 1)
    d = page.draw
    for i, text in enumerate(CHEATS):
        # Rows at multiples of eight let adjacent tiles share a clean outline.
        y = (40, 72, 104, 136, 168)[i]
        on = bool(flags & (1 << i))
        selected = cursor == i
        page.area(8, y, 240, 24, 1 if selected else 0)
        d.rounded_rectangle((12, y, 243, y + 23), radius=5, fill=1, outline=2 if selected else 1)
        page.text(text, 80, y + 2, 121, 20, 15, 3, True)
        page.area(208, y, 24, 24, (3, 4, 2, 5, 6)[i])
        x = 220
        cy = y + 11
        if i == 0:
            d.polygon(
                [
                    (x - 7, cy - 2),
                    (x - 4, cy - 5),
                    (x, cy - 3),
                    (x + 4, cy - 5),
                    (x + 7, cy - 2),
                    (x + 7, cy + 1),
                    (x, cy + 7),
                    (x - 7, cy + 1),
                ],
                fill=2,
            )
            d.line((x - 5, cy - 1, x - 3, cy - 3), fill=3, width=2)
        elif i == 1:
            d.polygon(
                [
                    (x, cy - 7),
                    (x + 5, cy + 1),
                    (x + 4, cy + 5),
                    (x, cy + 7),
                    (x - 4, cy + 5),
                    (x - 5, cy + 1),
                ],
                fill=2,
            )
            d.line((x - 2, cy, x - 2, cy + 3), fill=3, width=2)
        elif i == 2:
            d.polygon(
                [
                    (x, cy - 7),
                    (x + 5, cy - 3),
                    (x + 5, cy + 3),
                    (x, cy + 7),
                    (x - 5, cy + 3),
                    (x - 5, cy - 3),
                ],
                fill=2,
            )
            d.line((x - 2, cy - 3, x - 2, cy + 2), fill=3, width=2)
            d.line((x + 2, cy - 2, x + 2, cy + 3), fill=1)
        elif i == 3:
            d.ellipse((x - 6, cy - 4, x + 5, cy + 7), fill=2)
            d.line((x, cy - 4, x + 3, cy - 7, x + 5, cy - 6), fill=3)
            d.rectangle((x - 4, cy - 1, x - 3, cy + 1), fill=3)
        else:
            d.line((x - 6, cy + 6, x + 5, cy - 5), fill=3, width=2)
            d.polygon([(x, cy - 5), (x + 6, cy - 6), (x + 5, cy)], fill=2)
            d.line((x - 6, cy + 2, x - 6, cy + 6, x - 2, cy + 6), fill=2, width=2)
        page.area(24, y, 40, 24, 1 if on else 7)
        d.rounded_rectangle((26, y + 5, 57, y + 18), radius=7, fill=2)
        k = 50 if on else 33
        d.ellipse((k - 5, y + 7, k + 5, y + 16), fill=3 if on else 1)
        if on:
            d.line((31, y + 11, 34, y + 14, 39, y + 9), fill=1, width=2)
        if selected:
            d.polygon([(240, y + 8), (236, y + 12), (240, y + 16)], fill=2)
    page.footer([("A", "تغییر"), ("Y", "لغو همه"), ("B", "بازگشت")])
    return page


def guide(font):
    page = Page(font, 3)
    for i, (key, text) in enumerate(
        [
            ("X", "چیت‌ها در منوی فایل و ابزار"),
            ("L R", "ورق زدن صفحه‌ها"),
            ("A", "روشن یا خاموش کردن چیت"),
            ("Y", "خاموش کردن همهٔ چیت‌ها"),
            ("B", "برگشت به منوی قبلی"),
        ]
    ):
        y = 40 + i * 24
        page.area(8, y, 240, 24, 1 if not i else 0)
        page.draw.rounded_rectangle((16, y + 2, 53, y + 21), radius=5, fill=1)
        page.text(key, 16, y, 38, 24, 14)
        page.text(text, 58, y, 177, 24, 14, right=True)
    page.area(8, 160, 240, 32, 2)
    page.text("با شروع دوبارهٔ بازی چیت‌ها خاموش می‌شوند.", 10, 163, 236, 22, 13, 2)
    page.footer([("L", "بعدی"), ("R", "قبلی"), ("B", "بازگشت")])
    return page


def portrait(sheet):
    """Composite the same front-facing 4bpp cells as the file picker."""
    im = Image.new("L", (16, 24))
    for pos, top in ((0x3D00, 8), (0xC0, 0)):
        for y in range(16):
            for x in range(16):
                p = pos + (y // 8) * 512 + (x // 8) * 32 + 2 * (y % 8)
                c = sum(
                    ((sheet[p + (i // 2) * 16 + i % 2] >> (7 - x % 8)) & 1) << i for i in range(4)
                )
                if c:
                    im.putpixel((x, y + top), c)
    return im.resize((64, 96), Image.Resampling.NEAREST)


def appearance_footer(page):
    page.area(8, 184, 240, 40, 1)
    page.footer([("A", "ثبت"), ("Y", "پیش‌فرض"), ("B", "لغو")])
    page.draw.line((12, 193, 243, 193), fill=0)
    page.text("بالا و پایین برای تغییر بخش", 8, 182, 240, 16, 12, 2)


PORTRAIT_GROUPS = [(5, 11, 12), (5, 2, 6), (5, 2, 4), (5, 1, 4), (5, 7, 14), (5, 10, 12)]


def skin(font, skins, i):
    page = Page(font, 2)
    d = page.draw
    label, sheet, colors = skins[i]
    avatar = portrait(sheet)
    rgb = [BG]
    for v in struct.unpack_from("<15H", colors):
        r, g, b = [(v >> s & 31) * 255 // 31 for s in (0, 5, 10)]
        rgb.append(r << 16 | g << 8 | b)

    # Choose one shared ramp for each 2x2 block of original pixels.
    def distance(a, b):
        return sum(((a >> s & 255) - (b >> s & 255)) ** 2 for s in (0, 8, 16))

    # The portrait uses ramps 2..7, so inactive tabs use the neutral ramp.
    for inactive in (0, 1, 3):
        page.area(176 - 48 * inactive, 8, 48, 24, 0)
        page.text(TABS[inactive], 178 - 48 * inactive, 10, 44, 17, 14, 3)
    page.ramps[2:] = [tuple(rgb[n] for n in group) for group in PORTRAIT_GROUPS]
    for j in range(12):
        for k in range(8):
            cells = [avatar.getpixel((8 * k + x, 8 * j + y)) for y in (0, 4) for x in (0, 4)]
            ramp = min(
                range(2, 8),
                key=lambda p: sum(
                    min(distance(rgb[v], c) for c in page.ramps[p]) for v in cells if v
                ),
            )
            page.pal[5 + j][12 + k] = ramp
            for n, v in enumerate(cells):
                if v:
                    idx = min(range(3), key=lambda a: distance(rgb[v], page.ramps[ramp][a]))
                    x, y = 96 + 8 * k + n % 2 * 4, 40 + 8 * j + n // 2 * 4
                    d.rectangle((x, y, x + 3, y + 3), fill=idx + 1)
    for x, sign in [(26, 1), (229, -1)]:
        d.line((x + sign * 7, 82, x, 89, x + sign * 7, 96), fill=3, width=2)
        for k in range(3):
            u = x + sign * (31 + 9 * k)
            d.line((u, 89 - k, u, 89 + k), fill=2 if k == 1 else 1, width=2)
    page.area(40, 136, 176, 32, 1)
    page.text(label, 40, 138, 176, 24, 18)
    page.area(0, 168, 256, 16, 1)
    for k in range(len(skins)):
        x = 128 + (k - len(skins) // 2) * 10
        d.rounded_rectangle((x - 3, 173, x + 3, 177), radius=2, fill=2 if k == i else 1)
    appearance_footer(page)
    return page


def dashboard(target, font, skins, scratch):
    # Four screen slots per LoROM bank, 6144 bytes of tiles + 2048 map.
    start = 0x308000  # E1:8000
    maps = 0x338000  # E7:8000
    if any(target[0x300000 : maps + 160 * 2048]):
        raise ValueError("Dashboard overlaps another asset")
    common = {}
    # Pre-render only tilemaps for all toggle states; the cursor never
    # requires a forced blank or a full character upload.
    for cur in range(5):
        for flags in range(32):
            page = cheats(font, cur, flags)
            off = maps + (cur * 32 + flags) * 2048
            target[off : off + 2048] = page.encode(common)
    # Keep header/footer indices stable across the carousel. During
    # navigation only tiles 160..287 and map rows 5..22 need a DMA.
    static = {}
    base = skin(font, skins, 0)
    base.draw.rectangle((0, 40, 255, 183), fill=0)
    base.encode(static)
    if len(static) > 160:
        raise ValueError("Carousel footer too large")
    # Include unreachable padding in all images to ensure a stable tile offset.
    while len(static) < 160:
        static[bytes(15) + bytes([len(static)])] = len(static)
    palettes = bytearray()
    for i, page in enumerate(
        [cheats(font, 0, 0), guide(font)] + [skin(font, skins, j) for j in range(len(skins))]
    ):
        atlas = common if i == 0 else (dict(static) if i >= 2 else {})
        data = page.encode(atlas)
        if i >= 2 and len(atlas) > 288:
            raise ValueError("Carousel preview too large")
        off = start + i * 8192
        target[off : off + 8192] = b"".join(atlas).ljust(6144, b"\0") + data
        palettes.extend(page.palette())
    from tools.appearance import cards, AMOUNTS, THEMES

    if any(target[0x390000:]):
        raise ValueError("Appearance pages overlap existing data")
    filegear = bytearray()
    for bank in [0x1B, *range(0xD8, 0xDF)]:
        base = (bank & 127) * 32768 + 0x5630
        if bank >= 0xDD:
            base = 0x2C1000 + (bank - 0xDD) * 64
        filegear.extend(target[base : base + 48] + bytes(16))
    (scratch / "filegear.bin").write_bytes(filegear)
    themes = bytearray()
    for back, panel, accent in THEMES:
        for src in (cheats(font, 0, 0), guide(font)):
            src.ramps[0] = (panel, src.ramps[0][1], src.ramps[0][2])
            src.ramps[1] = (panel, accent, src.ramps[1][2])
            themes.extend(pack_words([color(c) for ramp in src.ramps for c in (back, *ramp)]))
    (scratch / "themes.bin").write_bytes(themes)
    # Use the same per-skin ramp indices as the portrait, replacing colors
    # only. Never upload another sheet while browsing costumes.
    for mode in range(8):
        for k, (_, _, colors) in enumerate(skins):
            p = 0x263000 + (mode - 1) * 0xB00 + k * 128
            actual = target[p : p + 30] if mode else colors[:30]
            values = [0] + list(struct.unpack_from("<15H", actual))
            palette = bytearray(palettes[(k + 2) * 64 : (k + 3) * 64])
            for i, group in enumerate(PORTRAIT_GROUPS):
                struct.pack_into("<3H", palette, 18 + i * 8, *(values[n] for n in group))
            start = 0x2C8000 + mode * 2048 + k * 64
            target[start : start + 64] = palette

    palettes = palettes.ljust(68 * 64, b"\0")
    for i, page in enumerate(cards(font)):
        appearance_footer(page)
        for t in (0, 1, 3):
            page.area(176 - 48 * t, 8, 48, 24, 0)
            page.text(TABS[t], 178 - 48 * t, 10, 44, 17, 14, 3)
        atlas = dict(static)
        data = page.encode(atlas)
        if len(atlas) > 288 or i >= 56:
            raise ValueError(f"Card {i} exceeds budget {len(atlas)}")
        off = 0x390000 + i * 8192
        target[off : off + 8192] = b"".join(atlas).ljust(6144, b"\0") + data
        palettes.extend(page.palette())
    (scratch / "categories.bin").write_bytes(
        bytes([len(skins), *AMOUNTS, 2] + [68 + sum(AMOUNTS[:i]) for i in range(9)])
    )
    (scratch / "dashboard_pal.bin").write_bytes(palettes)


def inventory(font, graphics, scratch):
    """Native two-row header, Y-slot and empty cells, reusing the title glyphs."""
    img = Image.new("L", (224, 16), 1)
    d = ImageDraw.Draw(img)

    def label(text, left, width, size=13):
        mask = lettering(font, text, size, width, 15)
        img.paste(2, (left + (width - mask.width) // 2, (16 - mask.height) // 2), mask)

    for i, caption in enumerate(["ابزار", *TABS[1:]]):
        x = 160 - 48 * i
        d.rounded_rectangle((x + 1, 0, x + 46, 15), radius=3, fill=1 if not i else 3)
        if i == 0:
            d.line((x + 5, 15, x + 42, 15), fill=2)
        label(caption, x + 1, 46, 14)
    for x, key in [(0, "L"), (208, "R")]:
        d.rounded_rectangle((x, 1, x + 15, 14), radius=4, outline=2)
        label(key, x, 16, 12)

    def cells():
        return [
            tile(img.crop((x, y, x + 8, y + 8)).tobytes())
            for y in (0, 8)
            for x in range(0, img.width, 8)
        ]

    # $192..$1BC contain the progress labels and timer. $1F0..$1FF stream captions.
    used = iter([*range(0x180, 0x192), *range(0x1BD, 0x1F0)])
    atlas = {}

    def store(data):
        if data not in atlas:
            atlas[data] = next(used)
        return 0x2C00 | atlas[data]

    header = cells()
    store(header[9])
    banner = [store(t) for t in header]
    img = Image.new("L", (16, 16), 3)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((1, 1, 14, 14), radius=4, outline=1)
    label("Y", 0, 16, 12)
    button = [store(t) | 0x1000 for t in cells()]
    img = Image.new("L", (16, 16), 3)
    d = ImageDraw.Draw(img)
    for x, sx in ((0, 1), (15, -1)):
        for y, sy in ((0, 1), (15, -1)):
            d.line((x + sx * 2, y, x + sx, y, x, y + sy, x, y + sy * 2), fill=1)
    empty = [store(t) for t in cells()]
    # Map the 24 logical tool positions to the native menu's 32-column grid.
    offsets = [(n // 6) * 192 + (n % 6) * 6 for n in range(24)]
    (scratch / "inventory.bin").write_bytes(pack_words(banner + button + empty + offsets))
    out = bytearray(graphics.ljust(0x700, b"\0"))
    for data, idx in atlas.items():
        p = (idx - 0x180) * 16
        out[p : p + 16] = data
    return bytes(out)
