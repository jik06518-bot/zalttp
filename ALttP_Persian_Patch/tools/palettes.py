"""Grade the USA 1.0 scene palettes in the SNES 15-bit color space."""
import struct

from tools.menus import pc


# Background tables used by the stock dungeon and overworld palette loaders.
SCENE_PALETTES = ((0x9BD734, 1800), (0x9BE604, 98), (0x9BE6C8, 210), (0x9BE86C, 420))


def bgr15(red, green, blue):
    return red | green << 5 | blue << 10


def grade(color):
    red, green, blue = (color >> shift & 31 for shift in (0, 5, 10))
    low, high = min(red, green, blue), max(red, green, blue)
    if high <= 4 or low >= 28:
        return color
    # Keep black/light endpoints distinct. Cool the stone shadows and
    # gently warm the brightest colors, retaining the original hue families.
    light = (3 * red + 6 * green + blue) / 10
    red = red + 0.10 * (red - light)
    green = green + 0.10 * (green - light)
    blue = blue + 0.10 * (blue - light)
    if 5 <= light < 16:
        blue += 1
    if light >= 17:
        red += 1
        green += 1
    return bgr15(*(max(0, min(31, round(channel))) for channel in (red, green, blue)))


def patch_palettes(target):
    for address, count in SCENE_PALETTES:
        start = pc(address)
        colors = struct.unpack_from(f"<{count}H", target, start)
        if any(color & 0x8000 for color in colors):
            raise ValueError(f"Unexpected palette data at {address:06X}")
        struct.pack_into(f"<{count}H", target, start, *map(grade, colors))

    start = pc(0x9BD660)
    panel = bgr15(2, 4, 7)
    for bank in (0, 32):
        # Empty item cells have a slightly deeper background than the panel.
        # Match the underlying backgrounds of all three text palettes.
        for index, color in ((3, bgr15(1, 2, 4)), (5, bgr15(27, 2, 3)),
                             (7, panel), (9, bgr15(28, 20, 9)), (11, panel),
                             (15, panel), (25, bgr15(2, 4, 8)),
                             (29, bgr15(7, 24, 18)), (31, panel)):
            struct.pack_into("<H", target, start + 2 * (bank + index), color)
