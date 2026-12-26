"""Bundle up to three user-owned ZSPR/SPR sheets as a single optional Ultimate BPS."""

import argparse
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from build import FONT, encode_tiles
from tools.dashboard import dashboard
from tools.menus import Atlas
from tools.skins import player_skin
from tools.appearance import palettes
from tools.patch_builder.ultimate import ULTIMATE, checked, encode, customize


def replace(rom, entries):
    target = bytearray(checked(rom, ULTIMATE))
    fallback = target[0x261000:0x26107C]
    skins = []
    for i, bank in enumerate(rom[0x260F06 : 0x260F06 + 22]):
        start = (bank & 127) * 32768
        loc = 0x261000 + i * 128
        if i not in entries:
            skins.append(("نما", rom[start : start + 0x7000], rom[loc : loc + 124]))
            continue
        if i < 19 or bank != 0xDD + i - 19:
            raise ValueError("Only the three independent extension slots are safe")
        label, file = entries[i]
        if file.stat().st_size > 65535 or not label.strip() or len(label) > 24:
            raise ValueError("Invalid label or oversized sheet")
        sheet, colors = player_skin(file.read_bytes(), bytes(fallback))
        if any(x > 0x7FFF for x in struct.unpack("<62H", colors)):
            raise ValueError("Color outside BGR555 range")
        skins.append((label, sheet, colors))
        target[start : start + len(sheet)] = sheet
        target[loc : loc + 124] = colors
        start = 0x204100 + i * 256
        target[start : start + 256] = Atlas(0x160, FONT, encode_tiles).raster(
            label, 8, 2, 14, inset=3, center=True
        )
    work = bytearray(len(rom))
    with TemporaryDirectory() as tmp:
        palettes(work, rom, skins)
        dashboard(work, FONT, skins, Path(tmp))
        for i in entries:
            page = 0x308000 + (i + 2) * 8192
            if target[page : page + 2560] != work[page : page + 2560]:
                raise ValueError("Static tiles differ. Check the font and Pillow versions")
            target[page : page + 8192] = work[page : page + 8192]
            for n in range(8):
                start = 0x2C8000 + n * 2048 + i * 64
                target[start : start + 64] = work[start : start + 64]
                if n:
                    off = 0x263000 + (n - 1) * 0xB00 + i * 128
                    target[off : off + 120] = work[off : off + 120]
    return customize(target, {})


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("rom", type=Path)
    a.add_argument("output", type=Path)
    a.add_argument("--slot", action="append", required=True, metavar="19=NAME=FILE")
    args = a.parse_args()
    specs = {}
    for value in args.slot:
        slot, name, filename = value.split("=", 2)
        if int(slot) not in range(19, 22) or int(slot) in specs:
            a.error("Each slot must be unique and between 19 and 21")
        specs[int(slot)] = (name, Path(filename))
    source = args.rom.read_bytes()
    encode(source, replace(source, specs), args.output)
