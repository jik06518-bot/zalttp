"""RetroGameFA cosmetic tables. Only the palette readers and sprite art use these IDs."""

import struct
from tools.menus import pack_words, pc
from tools.palettes import SCENE_PALETTES

# Active skin remains the global FASK preference. All other IDs start at zero.
CATEGORIES = [
    ("sword", "شمشیر", "خودکار جنگجو استاد آبدیده طلایی یخ آتش سایه"),
    ("shield", "سپر", "خودکار جنگجو آتش آینه سلطنتی زمرد خورشید شب"),
    ("clothing", "لباس", "خودکار سبز آبی قرمز مشکی سفید طلایی بنفش"),
    ("hud", "رابط بازی", "اصلی یاقوت زمرد ارغوان شب"),
    ("equipment", "رنگ ابزار", "اصلی مسی قطبی بهاری کهربا"),
    ("world", "رنگ محیط", "اصلی سپیده غروب مهتاب جنگل کلاسیک"),
    ("sprites", "شخصیت‌های جهان", "اصلی آفتاب زمستان کهربا زمرد"),
    ("menu", "رنگ منو", "اصلی سلطنتی بنفش جنگل زغالی"),
    ("effects", "جلوه‌ها", "اصلی شعله یخ ارغوان زمرد"),
]
NAMES = [s.split() for _, _, s in CATEGORIES]
AMOUNTS = list(map(len, NAMES))
SWATCH = [
    [0x67EFD3, 0xB2CADC, 0x77BCFF, 0xFF7246, 0xFFDE65, 0x78EDFF, 0xFF5735, 0xAF96FB],
    [0x67EFD3, 0x7599FD, 0xFF8751, 0xC0EFEF, 0xE9ACFF, 0x44E7A6, 0xFFCD54, 0x8983B3],
    [0x67EFD3, 0x74DE78, 0x5BAFFF, 0xFF6560, 0x55637A, 0xF7FAFF, 0xFFCE48, 0xC889FF],
    [0x67EFD3, 0xFF5477, 0x4AEEBE, 0xD589FF, 0x7CBCFF],
    [0x67EFD3, 0xF99068, 0x5FE1FF, 0x8DEC92, 0xFFD267],
    [0x67EFD3, 0xFFC296, 0xFF9159, 0x789DF6, 0x66E089, 0xEECA80],
    [0x67EFD3, 0xFFC296, 0x88D6FA, 0xE8AB55, 0x6ADE9F],
    [0x67EFD3, 0xFFC765, 0xE195FF, 0x8BEAA1, 0xD9E7F5],
    [0x67EFD3, 0xFF7737, 0x87E4FF, 0xD984FF, 0x51FFC4],
]
# RGB triplets deliberately ordered for the original sword and shield bitplanes.
BLADES = [
    (0xD4FFFF, 0x47CCFF, 0x2850AE),
    (0xFF611D, 0xFFEC74, 0x932441),
    (0xA35AFB, 0xE2D4FF, 0x402271),
]
GUARDS = [
    (0xFFDA71, 0x39204B, 0xC065EE, 0x663091),
    (0xBBFFCA, 0x113139, 0x26CC91, 0x116863),
    (0xFFF4C6, 0x482128, 0xFFC031, 0xB86519),
    (0xB8BDE9, 0x191630, 0x72739F, 0x383451),
]
TINTS = [(0, 0, 0), (3, 1, -1), (-2, 1, 4), (3, 0, -3), (-2, 3, 0)]
WORLD = [(0, 0, 0), (2, 1, 1), (4, 0, -3), (-3, -1, 4), (-2, 3, 0)]
THEMES = [
    (0x0B1429, 0x172842, 0x4EE7CA),
    (0x0A1430, 0x1C3354, 0xFFCD66),
    (0x1C102C, 0x352347, 0xE39BFF),
    (0x091C1C, 0x173830, 0x8DE498),
    (0x11151A, 0x272D33, 0xDDEAFA),
]


def rgb(n):
    return (n >> 19) | ((n >> 11 & 31) << 5) | ((n >> 3 & 31) << 10)


def tint(word, delta):
    rgb5 = [word >> i & 31 for i in (0, 5, 10)]
    if max(rgb5) < 5 or min(rgb5) > 26:
        return word
    return sum(max(0, min(31, v + d)) << (i * 5) for i, (v, d) in enumerate(zip(rgb5, delta)))


def palettes(target, original, skins):
    if any(target[0x2C0000:0x300000]) or any(target[0x263000:0x268000]):
        raise ValueError("Cosmetic table collision")
    for n in range(1, 8):

        def put(addr, data):
            pos = pc(((0xD7 + n) << 16) | addr)
            if n >= 6:
                pos = 0x2C1000 + (n - 6) * 64 + addr - 0xD630
            target[pos : pos + len(data)] = data

        for addr, count in [(0xD630, 3), (0xD648, 4)]:
            size = 2 * count
            if n <= (4 if count == 3 else 3):
                pos = pc(0x9B0000 + addr) + (n - 1) * size
                raw = target[pos : pos + size]
            else:
                raw = pack_words([rgb(c) for c in (BLADES[n - 5] if count == 3 else GUARDS[n - 4])])
            put(addr, raw * (4 if count == 3 else 3))
        # Each character supplies three 15-color costumes. Derive the custom
        # tints only from slots changed by armor, preserving hair and outline.
        for i, (_, _, colors) in enumerate(skins):
            rows = [struct.unpack_from("<15H", colors, j * 30) for j in range(3)]
            if n < 4:
                out = rows[n - 1]
            else:
                hue = [(7, 9, 13), (30, 31, 31), (31, 24, 6), (24, 11, 30)][n - 4]
                out = list(rows[0])
                for k, triple in enumerate(zip(*rows)):
                    if len(set(triple)) == 1 or k == 12:
                        continue
                    val = rows[0][k]
                    light = sum((val >> s) & 31 for s in (0, 5, 10)) / 93
                    out[k] = sum(
                        min(31, round(c * (0.32 + 0.87 * light))) << (5 * j)
                        for j, c in enumerate(hue)
                    )
            loc = 0x263000 + (n - 1) * 0xB00 + i * 128
            target[loc : loc + 120] = pack_words(out) * 3 + colors[90:120]

        def grade(address, count, delta):
            vals = struct.unpack_from(f"<{count}H", target, pc(address))
            put(address & 65535, pack_words([tint(v, delta) for v in vals]))

        if n < 6:
            for a, count in SCENE_PALETTES:
                if n == 5:
                    put(a & 65535, original[pc(a) : pc(a) + 2 * count])
                else:
                    grade(a, count, WORLD[n])
        if n < 5:
            grade(0x9BD218, 120, TINTS[n])
            for a, m in [(0x9BD39E, 84), (0x9BD446, 77), (0x9BD4E0, 168)]:
                grade(a, m, [(0, 0, 0), (4, 0, -3), (-3, 2, 5), (3, -2, 4), (-3, 4, 1)][n])
    for ui in range(5):
        for gear in range(5):
            table = list(struct.unpack_from("<64H", target, pc(0x9BD660)))
            for row in [0, 32]:
                if ui:
                    for i in (7, 11, 15, 31):
                        table[row + i] = rgb([0, 0x391927, 0x0C302D, 0x271B40, 0x080F1C][ui])
                    table[row + 5] = rgb(SWATCH[3][ui])
                    table[row + 29] = rgb(SWATCH[3][ui])
                if gear:
                    for i in [1, 2, 9, 13, 17, 18, 21, 22, 25, 27]:
                        table[row + i] = tint(
                            table[row + i],
                            [(0, 0, 0), (5, 0, -3), (-3, 2, 6), (-3, 5, 0), (5, 3, -4)][gear],
                        )
            p = 0x2C0000 + (ui * 5 + gear) * 128
            target[p : p + 128] = pack_words(table)


def cards(font):
    from tools.dashboard import Page

    for j, (_, title, _) in enumerate(CATEGORIES):
        for n, name in enumerate(NAMES[j]):
            page = Page(font, 2)
            d = page.draw
            accent = SWATCH[j][n]
            page.ramps[2] = (0x172842, accent, 0xFFFAFF)
            page.area(0, 40, 256, 144, 2)
            page.text(title, 38, 40, 180, 22, 17)
            for x, sign in [(24, 1), (231, -1)]:
                d.line((x + sign * 6, 94, x, 101, x + sign * 6, 108), fill=2, width=2)
            d.rounded_rectangle((50, 68, 205, 131), radius=10, fill=1)
            for x in [70, 182]:
                d.polygon([(x, 97), (x + 3, 100), (x, 103), (x - 3, 100)], fill=2)
            # Small graphic emblems. Swatches are representative, not a 4bpp composite.
            if j == 0:
                d.polygon([(128, 74), (133, 83), (133, 108), (123, 108), (123, 83)], fill=2)
                d.line((126, 83, 126, 106), fill=3, width=2)
                d.line((127, 110, 127, 120), fill=2, width=4)
                d.line((116, 111, 120, 108, 135, 108, 139, 111), fill=3, width=3)
                d.rectangle((124, 120, 131, 123), fill=3)
            elif j == 1:
                d.polygon(
                    [(128, 78), (147, 84), (144, 106), (128, 122), (112, 106), (109, 84)],
                    fill=2,
                    outline=3,
                    width=2,
                )
                d.polygon([(128, 87), (137, 98), (128, 111), (119, 98)], fill=1)
                d.line((127, 92, 127, 104), fill=3, width=2)
                d.line((123, 97, 132, 97), fill=3, width=2)
            elif j == 2:
                d.polygon(
                    [
                        (119, 80),
                        (105, 90),
                        (110, 101),
                        (116, 98),
                        (112, 117),
                        (144, 117),
                        (140, 98),
                        (146, 101),
                        (151, 90),
                        (137, 80),
                        (128, 89),
                    ],
                    fill=2,
                    outline=3,
                )
                d.rectangle((115, 104, 141, 108), fill=1)
                d.rectangle((125, 103, 131, 109), outline=3)
            elif j == 3:
                for x in (104, 128, 152):
                    d.polygon(
                        [
                            (x, 109),
                            (x - 9, 99),
                            (x - 9, 94),
                            (x - 5, 90),
                            (x, 94),
                            (x + 5, 90),
                            (x + 9, 94),
                            (x + 9, 99),
                        ],
                        fill=2,
                        outline=3,
                    )
            elif j == 4:
                d.rounded_rectangle((107, 87, 149, 115), radius=4, fill=2, outline=3, width=2)
                d.line((108, 99, 148, 99), fill=1, width=3)
                d.rectangle((124, 96, 132, 105), fill=3)
                d.arc((119, 77, 137, 96), 180, 360, 3, 3)
            elif j == 5:
                d.ellipse((139, 80, 153, 94), fill=3)
                d.polygon([(96, 115), (121, 82), (134, 100), (143, 91), (162, 115)], fill=2)
                d.polygon([(111, 96), (121, 82), (129, 94), (121, 91), (118, 96)], fill=3)
            elif j == 6:
                for x, y in [(109, 99), (147, 99), (128, 91)]:
                    d.ellipse((x - 7, y - 11, x + 7, y + 3), fill=3)
                    d.rounded_rectangle((x - 9, y + 6, x + 9, y + 17), radius=4, fill=2)
            elif j == 7:
                for y in (84, 97, 110):
                    d.rounded_rectangle((105, y, 151, y + 7), radius=3, fill=2 if y == 97 else 3)
            else:
                for x, y, r in [(119, 101, 19), (143, 86, 9), (148, 111, 6)]:
                    d.polygon(
                        [
                            (x, y - r),
                            (x + r // 3, y - r // 3),
                            (x + r, y),
                            (x + r // 3, y + r // 3),
                            (x, y + r),
                            (x - r // 3, y + r // 3),
                            (x - r, y),
                            (x - r // 3, y - r // 3),
                        ],
                        fill=2,
                    )
                    d.line((x - 1, y, x + 1, y), fill=3)
            page.text(name, 42, 137, 172, 24, 19, 2)
            for k in range(len(NAMES[j])):
                x = 128 + (2 * k - len(NAMES[j]) + 1) * 6
                d.rounded_rectangle((x - 3, 171, x + 3, 176), radius=2, fill=2 if n == k else 1)
            yield page
