"""Generate Persian lettering for the title and other native graphic surfaces."""
import struct

from PIL import Image, ImageDraw, ImageFont

from tools.menus import Atlas, pack_words, pc


def caption_mask(text, size, bounds, font_path, stroke=0, align_right=False):
    """Fit shaped text inside its pixel box without cutting off dots."""
    width, height = bounds
    image = Image.new("L", bounds)
    draw = ImageDraw.Draw(image)
    for point in range(size, 5, -1):
        font = ImageFont.truetype(str(font_path), point)
        options = dict(font=font, direction="rtl", language="fa", stroke_width=stroke)
        left, top, right, bottom = draw.textbbox((0, 0), text, **options)
        w, h = right - left, bottom - top
        if w <= width and h <= height:
            x = width - w if align_right else (width - w) // 2
            draw.text((x - left, (height - h) // 2 - top), text, 255, **options)
            return image.point(lambda value: 255 if value >= 105 else 0)
    raise ValueError(f"Graphic lettering does not fit: {text!r}")


def tiles_4bpp(image):
    for y0 in range(0, image.height, 8):
        for x0 in range(0, image.width, 8):
            planes = bytearray(32)
            for y in range(8):
                for x in range(8):
                    color = image.getpixel((x0 + x, y0 + y))
                    for bit in range(4):
                        planes[(bit // 2) * 16 + y * 2 + bit % 2] |= ((color >> bit) & 1) << (7 - x)
            yield bytes(planes)


def paint_caption(image, text, size, box, font_path, color, outline=0):
    x, y, w, h = box
    mask = caption_mask(text, size, (w, h), font_path)
    if outline:
        from PIL import ImageFilter
        image.paste(outline, (x, y), mask.filter(ImageFilter.MaxFilter(3)))
    image.paste(color, (x, y), mask)


def title_letters(target, font_path):
    """Reuse the title BG1 stripe footprint, with new 4bpp lettering."""
    image = Image.new("P", (256, 224))
    paint_caption(image, "افسانهٔ زلدا", 41, (80, 78, 128, 42), font_path, 12, 10)
    paint_caption(image, "پیوندی به گذشته", 20, (80, 124, 128, 24), font_path, 12, 1)

    atlas = {}
    # Redux loads a complete 32 x 32 BG1 map from $A1:8004 instead of
    # drawing the individual strips from bank $8C. Clear the English edges.
    title_map = bytearray(pack_words([0x01EC] * 1024))
    tiles = list(tiles_4bpp(image))
    offset, end = pc(0x8CDD6D), pc(0x8CDF15)
    while offset < end:
        address, length = struct.unpack_from(">HH", target, offset)
        count = (length + 1) // 2
        y, x = divmod(address - 0x1000, 32)
        x = (36 - count) // 2
        struct.pack_into(">H", target, offset, 0x1000 + y * 32 + x)
        row = tiles[y * 32 + x:y * 32 + x + count]
        values = [0x1800 | (0x100 + atlas.setdefault(tile, len(atlas))) if any(tile)
                  else 0x1800 | (0x100 + atlas.setdefault(bytes(32), len(atlas))) for tile in row]
        if not (0 <= y < 32 and 0 <= x <= 32 - count and len(values) == count):
            raise ValueError("Title stripe outside BG1")
        data = pack_words(values)
        target[offset + 4:offset + 4 + 2 * count] = data
        start = (y * 32 + x) * 2
        title_map[start:start + len(data)] = data
        offset += length + 5
    if offset != end or len(atlas) > 128:
        raise ValueError("Unexpected title stripe or tile capacity")

    # Eight 16×16 sprites provide a 128×16 line inside the bottom black bar.
    copyright_image = Image.new("P", (128, 16))
    paint_caption(copyright_image, "© ۱۹۹۱، ۱۹۹۲  نینتندو", 16, (0, 0, 128, 16), font_path, 9)
    copyright_tiles = b"".join(tiles_4bpp(copyright_image))
    sprite = pc(0x8CC868)
    for i in range(13):
        start = sprite + i * 8
        if target[start] != i * 8 or target[start + 6] != 0:
            raise ValueError("Unexpected copyright sprite descriptor")
        if i < 8:
            struct.pack_into("<hhBBH", target, start, 16*i-12, -3, 0x40+2*i, 0x0A, 0x0200)
        else:
            struct.pack_into("<h", target, start + 2, 48)
    return b"".join(atlas), copyright_tiles, bytes(title_map)


def boot_logo(target, font_path):
    start = pc(0x8CED7A)
    if target[start:start + 8] != bytes.fromhex("60 70 80 88 69 6B 6D 6E"):
        raise ValueError("Unexpected Nintendo startup logo")
    target[start:start + 8] = bytes.fromhex("60 70 80 90 80 82 84 86")
    image = Image.new("P", (64, 16))
    paint_caption(image, "نینتندو", 19, (0, 0, 64, 16), font_path, 1)
    return b"".join(tiles_4bpp(image))


# Pixel digits drawn for a 7-pixel height. Each glyph has a dedicated
# silhouette and keeps one pixel to the right for the HUD's dark shadow.
HUD_DIGITS = (
    (".....", ".....", ".###.", "##.##", "##.##", ".###.", "....."),  # ۰
    (".##..", "..##.", "..##.", "..##.", "..##.", "..##.", "..##."),  # ۱
    ("#..#.", "#..#.", "####.", "##...", "##...", "##...", ".#..."),  # ۲
    ("#.#.#", "#.#.#", "#####", "##...", "##...", "##...", ".#..."),  # ۳
    ("#..##", "#.#..", "####.", "###..", "##...", "##...", ".#..."),  # ۴
    ("..#..", ".###.", ".#.#.", "#...#", "#.#.#", ".#.#.", "....."),  # ۵
    (".###.", "##...", "###..", "..###", "..##.", ".##..", "##..."),  # ۶
    ("##..##", "##..##", ".#..#.", ".####.", "..##..", "..##..", "..##.."),  # ۷
    ("..##..", "..##..", ".####.", ".#..#.", "##..##", "##..##", "##..##"),  # ۸
    (".###.", "##.##", "##.##", ".####", "...##", "...##", "...##"),  # ۹
)


def counter_tiles(encode_tiles):
    tiles = bytearray()
    for rows in HUD_DIGITS:
        image = Image.new("L", (8, 8))
        for y, row in enumerate(rows):
            for x, pixel in enumerate(row):
                if pixel == "#":
                    image.putpixel((x + 1, y), 255)
        tiles.extend(encode_tiles(image, 100, hud_palette=True))
    return bytes(tiles)


def hud_symbols(encode_tiles):
    minus = Image.new("L", (8, 8))
    ImageDraw.Draw(minus).rectangle((1, 3, 5, 4), fill=255)
    slash = Image.new("L", (8, 8))
    ImageDraw.Draw(slash).line((5, 0, 1, 6), fill=255, width=2)
    return b"".join(encode_tiles(image, 100, hud_palette=True) for image in (minus, slash))


def game_over_letters(target, font_path):
    """Lay out the Persian message in the native animated death sprites."""
    image = Image.new("P", (128, 16))
    paint_caption(image, "پایان بازی", 23, (0, 0, 128, 16), font_path, 1, 4)
    expected = bytes.fromhex("40 50 41 51 42 52 43 53 44 54 45 55 43 53 46 56")
    start = pc(0x88F5B4)
    if target[start:start + 16] != expected:
        raise ValueError("Unexpected Game Over sprite tile table")
    for i in range(8):
        target[start + i * 2] = 0x40 + i * 2
    target[pc(0x88F565):pc(0x88F56D)] = bytes(range(0x40, 0xC0, 0x10))
    return b"".join(tiles_4bpp(image))


def dungeon_map_letters(target, font_path, encode_tiles):
    atlas = Atlas(0x180, font_path, encode_tiles)
    cells = atlas.line("نقشه", 6, 2, 0x2000, font_size=15, blank=0x207F)
    for index, address in enumerate((0x8EDACC, 0x8EDADC)):
        start = pc(address)
        if target[start + 2:start + 4] != b"\0\x0b":
            raise ValueError("Unexpected dungeon map heading stripe")
        target[start + 4:start + 16] = pack_words(cells[index * 6: index * 6 + 6])

    phase = atlas.line("مرحله", 4, 2, 0x2000, font_size=14, blank=0x207F)
    packet = bytearray()
    for row in range(2):
        packet.extend(struct.pack(">HH", 0x6084 + row * 32, 11))
        packet.extend(pack_words([0x207F, 0x207F, *phase[row * 4:row * 4 + 4]]))
    digits = [atlas.line(digit, 1, 2, 0x2000, font_size=14, blank=0x207F)
              for digit in "۱۲۳۴۵۶۷۸"]
    for row, address in enumerate((0x8AE176, 0x8AE186)):
        start = pc(address)
        target[start:start + 16] = pack_words([digit[row] for digit in digits])

    minus = Image.new("P", (8, 8))
    ImageDraw.Draw(minus).rectangle((1, 3, 5, 3), fill=6)
    floor_numbers = bytearray(next(tiles_4bpp(minus)) + bytes(32))
    for digit in "۱۲۳۴۵۶۷۸":
        mask = caption_mask(digit, 10, (8, 8), font_path)
        art = Image.new("P", (8, 8))
        art.paste(6, (0, 0), mask)
        floor_numbers.extend(next(tiles_4bpp(art)))
    return atlas.bytes(0x40), packet, floor_numbers
