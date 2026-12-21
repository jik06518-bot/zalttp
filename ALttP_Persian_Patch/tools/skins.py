"""Player-only graphics in the free LoROM banks of the Persian Redux build."""
from pathlib import Path
import struct

from tools.menus import Atlas, pack_words
from tools.palettes import bgr15
from tools.wind import wind_skin
from tools.skin_pack import FULL_SKINS, SOURCES, load_pack

BASE = 0x260000  # $CC:8000
MAX_CUSTOM = 4
SHEET = slice(0x80000, 0x87000)
ARMOR = slice(0xDD308, 0xDD380)
GLOVES = slice(0xDEDF5, 0xDEDF9)


def player_skin(data, fallback):
    """Read a user-supplied ZSPR v1 player or raw SPR. Never import code."""
    if data.startswith(b"ZSPR"):
        if len(data) < 29 or data[4] != 1:
            raise ValueError("Expected a ZSPR v1 file")
        pixels, size, colors, count, kind = struct.unpack_from("<IHIHH", data, 9)
        if (kind != 1 or size != 0x7000 or pixels < 29 or pixels + size > len(data)
                or count not in (0, 120, 124) or (count and (
                    colors < 29 or colors + count > len(data)
                    or (colors < pixels + size and pixels < colors + count)))):
            raise ValueError("Unsupported player sprite or invalid ZSPR offsets")
        return data[pixels:pixels + size], data[colors:colors + count] + fallback[count:]
    if len(data) not in (0x7000, 0x7078, 0x707C):
        raise ValueError("Expected a player ZSPR or SPR with 0x7000 bytes of graphics")
    return data[:0x7000], data[0x7000:] + fallback[len(data) - 0x7000:]


def recolor(palette, hair, tunic):
    # Leave the separate bunny palette, gloves, and upgraded tunic colors intact.
    colors = list(struct.unpack("<62H", palette))
    for i in (0, 15, 30):
        colors[i + 5], colors[i + 7] = (bgr15(*rgb) for rgb in hair)
    colors[8:12] = [bgr15(*rgb) for rgb in tunic]
    return pack_words(colors)


def write_skins(target, original, names, font, encode_tiles, scratch, pack=None, full=False):
    limit = len(FULL_SKINS) if full else MAX_CUSTOM
    if len(names) > limit:
        raise ValueError(f"At most {limit} additional player skins fit in the menu")
    # The full edition adds a pixel adaptation after the five ZSPR entries.
    capacity = 5 + (len(SOURCES) if pack else 0) + limit + int(full)
    if any(target[BASE:BASE + (capacity + 1) * 0x8000]):
        raise ValueError("Skin storage overlaps another asset")
    sheet = bytes(target[SHEET])
    palette = bytes(target[ARMOR] + target[GLOVES])
    skins = [
        ("ریداکس", sheet, palette),
        ("کلاسیک", original[SHEET], original[ARMOR] + original[GLOVES]),
        ("فیروزه‌ای", sheet, recolor(palette, [(9, 6, 12), (16, 10, 17)],
                                   [(5, 15, 18), (7, 25, 25), (2, 9, 12), (12, 29, 29)])),
        ("آتشی", sheet, recolor(palette, [(27, 20, 16), (31, 29, 24)],
                               [(18, 4, 3), (29, 10, 4), (10, 2, 2), (31, 18, 7)])),
        ("شب", sheet, recolor(palette, [(15, 18, 28), (24, 27, 31)],
                             [(7, 6, 16), (13, 9, 24), (4, 3, 9), (21, 16, 30)])),
    ]
    if pack:
        for label, image in load_pack(pack, original, target):
            skins.append((label, image[SHEET], image[ARMOR] + image[GLOVES]))
    builtin = len(skins)
    for spec in names:
        label, sep, path = spec.partition("=")
        if not sep or not label.strip() or len(label) > 22 or any(label == s[0] for s in skins):
            raise ValueError("Use a unique short caption in --skin NAME=FILE")
        skins.append((label, *player_skin(Path(path).read_bytes(), palette)))
    if full:
        minish = next(item for item in skins if item[0] == SOURCES[0xD4E4336C])
        skins.append(("نغمهٔ باد", *wind_skin(*minish[1:])))
        # Original community figures from the CC BY-SA collection, after
        # the nineteen published indices. Keep all existing SRAM IDs stable.
        from zlib import crc32
        for label, name, expected in [
            ("آدمک","stick_man.1",0x3F25026D),
            ("باب","bob.2",0xF9877673),
            ("سواچی","swatchy.2",0xB92A8A12),
        ]:
            data=(Path(__file__).resolve().parents[1]/"assets/characters"/(name+".zspr")).read_bytes()
            if crc32(data)!=expected:
                raise ValueError(f"Incorrect community sprite {name}")
            skins.append((label,*player_skin(data,palette)))
        from tools.dashboard import dashboard
        from tools.appearance import palettes
        palettes(target, original, skins)
        dashboard(target, font, skins, scratch)
    atlas = Atlas(0x160, font, encode_tiles)
    # The RTL shaper puts the final Latin run on the left.
    tiles = bytearray(atlas.raster("R   ظاهر   L", 8, 2, 14, inset=3, center=True))
    banks = {sheet: 0x10}
    target[BASE + 0xF00:BASE + 0xF06] = b"FASK" + struct.pack("<H", len(skins))
    for i, (label, art, colors) in enumerate(skins):
        if art not in banks:
            start = (0x2e8000+(i-19)*0x8000) if full and i>=19 else BASE + len(banks) * 0x8000
            if any(target[start:start+len(art)]):
                raise ValueError("Player art overlaps existing data")
            target[start:start + len(art)] = art
            banks[art] = 0x80 | (start >> 15)
        target[BASE + 0xF06 + i] = banks[art]
        dest = BASE + 0x1000 + i * 128
        target[dest:dest + 124] = colors
        tiles.extend(atlas.raster(label, 8, 2, 14, inset=2, center=True))
    # Reserve four labeled slots for the browser importer. Only populated
    # slots are reachable, including when loading an older battery save.
    for i in range(len(skins), capacity):
        label = "دلخواه " + "۱۲۳۴"[i - builtin]
        tiles.extend(atlas.raster(label, 8, 2, 14, inset=2, center=True))
    (scratch / "skin_tiles.bin").write_bytes(tiles)
