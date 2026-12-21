"""Pixel adaptation of the supplied LinkModel, using Minish Link's pose layout."""
import struct

# Each pose occupies four 8x8 SNES tiles. The brim and pointed ears have
# to stay within a 16px cell even when the game horizontally flips it.
FRONT = """
................
.....599995.....
...59BCCCCB95...
..5B62222226B5..
..562222222265..
.56222222222265.
E62222222226226E
3462262222646624
E362566226455623
.52E11566551125.
.52118544158125.
.56118544158165.
..564444444465..
...E344EE443E...
....EE3333EE....
................
"""
SIDE = """
................
.......59955....
.....5BCC62265..
....5CCC6222265.
...5CCC622222265
..5BCC6226222265
.5BCC6222366625.
5BCC6E2264EE66..
59BBE462641155..
.59BE4366411855.
..59E4362411855.
...55E562444445.
.....556234EE5..
.......5E3335...
.........555....
................
"""
BACK = """
................
.....5EEEE5.....
....E222222E....
...E26BBBB62E...
..E6BCCCCCCB6E..
.E6BCCCCCCCCB6E.
E4EBCCCCCCCCBE4E
34EBCCCCCCCCBE43
.3EBCCCCCCCCBE3.
..5BBCCCCCCBB5..
..56BBCCCCBB65..
..E265BBBB562E..
...E65BBBB56E...
....59BBBB95....
......5BB5......
.......55.......
"""


def pose(art):
    lines = art.strip().splitlines()
    if len(lines) != 16 or any(len(row) != 16 for row in lines):
        raise ValueError("Wind pose must be 16x16")
    return [[int(p, 16) if p != "." else 0 for p in row] for row in lines]


def update(sheet, cell, art, rows=range(16), flip=False, dy=0, columns=range(16)):
    # Preserve hands, objects, water and partial bodies in combined frames.
    base = (cell // 8) * 0x400 + (cell % 8) * 64
    for y in rows:
        for x in columns:
            color = art[y - dy][15 - x if flip else x]
            p = base + (y // 8) * 512 + (x // 8) * 32 + (y % 8) * 2
            bit = 128 >> (x % 8)
            for layer in range(4):
                pos = p + (layer // 2) * 16 + layer % 2
                sheet[pos] = (sheet[pos] & ~bit) | (bit if color & (1 << layer) else 0)


def wind_skin(sheet, palette):
    sheet, palette = bytearray(sheet), bytearray(palette)
    front, side, back = map(pose, (FRONT, SIDE, BACK))
    for i in (1, 3, 5, 54):
        update(sheet, i, front)
    update(sheet, 4, front, flip=True)
    update(sheet, 15, front, flip=True, dy=-1, rows=range(15))
    update(sheet, 7, front, range(2, 16), dy=1)
    update(sheet, 0, side)
    # Let the tip of the cap lift on each step.
    for i, lift in ((83, 1), (84, 2)):
        update(sheet, i, side)
        update(sheet, i, side, range(12), dy=-lift, columns=range(3))
    update(sheet, 34, side, range(2, 16), dy=1)
    update(sheet, 53, side, range(13))
    update(sheet, 161, side, range(2, 16), dy=1)
    # Only edit above the splashes in the swimming poses.
    for i in (61, 62):
        update(sheet, i, side, range(2, 11), dy=1)
    update(sheet, 63, side, range(10), dy=-1)
    for i in (75, 76):
        update(sheet, i, front, range(9), dy=-1)
        update(sheet, i, front, range(9, 11), dy=-1, columns=range(3, 13))
    for i in (2, 201):
        update(sheet, i, back)
    update(sheet, 35, front, range(14))
    update(sheet, 40, front, range(13))
    update(sheet, 41, back, range(2, 16), dy=2, columns=range(2, 14))
    update(sheet, 42, front, range(1, 14), dy=1)
    update(sheet, 43, side, range(14))
    update(sheet, 44, back, range(10), dy=-1, columns=range(2, 14))
    for i in (87, 199):
        update(sheet, i, front, range(12))
        update(sheet, i, front, range(12, 15), columns=range(12))
    update(sheet, 94, side, range(5))
    update(sheet, 94, side, range(5, 13), columns=range(5))
    update(sheet, 94, side, range(6, 14), columns=range(10, 16))
    update(sheet, 95, back, range(16), columns=range(4, 12))

    # Match the model's lemon fringe, peach cheeks, dark teal pupils, lime
    # sleeves and leather boots. Keep index 13 for gloves and row 3 for bunny.
    for row, tunic in enumerate(((0x175328, 0xB5EA39, 0x309439, 0x52B54A),
                                 (0x21397B, 0x7BDEFF, 0x316AC5, 0x419CDE),
                                 (0x7B1829, 0xFFAC52, 0xC52931, 0xEF5239))):
        colors = (0xFFFFFF, 0xFFEF18, 0xF69C62, 0xFFDE9C, 0x211821,
                  0xE69C18, 0xA45218, 0x00626B, *tunic, None, 0x6B3918)
        for index, rgb in enumerate(colors):
            if rgb is not None:
                value = (rgb >> 19) | ((rgb >> 11 & 31) << 5) | ((rgb >> 3 & 31) << 10)
                struct.pack_into("<H", palette, row * 30 + 2 * index, value)
    return bytes(sheet), bytes(palette)
