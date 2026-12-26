#!/usr/bin/env python3
"""Boot a test ROM in Snes9x libretro, using controller input and real frames."""
import argparse
import ctypes as C
import struct
from pathlib import Path

from PIL import Image


class GameInfo(C.Structure):
    _fields_ = [
        ("path", C.c_char_p), ("data", C.c_void_p),
        ("size", C.c_size_t), ("meta", C.c_char_p),
    ]


def run_smoke(core_path, rom_path, output, graphics=False, startup_pcm=False):
    output.mkdir(parents=True, exist_ok=True)
    core = C.CDLL(str(core_path.resolve()))
    rom = rom_path.read_bytes()
    redux = rom[0x7FD5] == 0x30  # FastROM in the supported Redux build.
    buffer = C.create_string_buffer(rom)
    image = None
    pressed = None
    pcm = bytearray()

    @C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
    def environment(command, data):
        if command == 10:  # RETRO_ENVIRONMENT_SET_PIXEL_FORMAT
            return C.cast(data, C.POINTER(C.c_int))[0] == 2  # RGB565
        if command in (3, 51):  # Frame duplication and joypad bitmask.
            C.cast(data, C.POINTER(C.c_bool))[0] = True
            return True
        return False

    @C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
    def video(data, width, height, pitch):
        nonlocal image
        if data:
            image = (C.string_at(data, height * pitch), width, height, pitch)

    @C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
    def audio(_data, count):
        if startup_pcm and _data:
            pcm.extend(C.string_at(_data, count * 4))  # stereo, signed 16-bit
        return count

    @C.CFUNCTYPE(None)
    def poll():
        pass

    @C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)
    def input_state(port, _device, _index, key):
        if port or pressed is None:
            return 0
        return 1 << pressed if key == 256 else key == pressed

    for suffix, callback in (
        ("environment", environment), ("video_refresh", video),
        ("audio_sample_batch", audio), ("input_poll", poll),
        ("input_state", input_state),
    ):
        getattr(core, "retro_set_" + suffix)(callback)

    core.retro_load_game.argtypes = [C.POINTER(GameInfo)]
    core.retro_load_game.restype = C.c_bool
    core.retro_get_memory_data.argtypes = [C.c_uint]
    core.retro_get_memory_data.restype = C.c_void_p
    core.retro_get_memory_size.argtypes = [C.c_uint]
    core.retro_get_memory_size.restype = C.c_size_t

    def boot():
        info = GameInfo(None, C.cast(buffer, C.c_void_p), len(rom), None)
        if not core.retro_load_game(C.byref(info)):
            raise RuntimeError("Snes9x rejected the ROM")
        size = core.retro_get_memory_size(2)
        if size < 0x20000:
            raise RuntimeError("Snes9x did not expose SNES WRAM")
        return (C.c_uint8 * size).from_address(core.retro_get_memory_data(2))

    def advance(count, key=None):
        nonlocal pressed
        pressed = key
        for _ in range(count):
            core.retro_run()

    def tap(key, settle=20):
        advance(1, key)
        advance(settle)

    def word(address):
        return ram[address] + 256 * ram[address + 1]

    def snapshot(name):
        data, width, height, pitch = image
        Image.frombytes("RGB", (width, height), data, "raw", "BGR;16", pitch).save(
            output / f"{name}.png")

    def vram_word(address):
        pointer = core.retro_get_memory_data(3)
        return int.from_bytes(C.string_at(pointer + 2 * address, 2), "little")

    def save_state():
        core.retro_serialize_size.restype = C.c_size_t
        state = C.create_string_buffer(core.retro_serialize_size())
        for action in (core.retro_serialize, core.retro_unserialize):
            action.argtypes = [C.c_void_p, C.c_size_t]
            action.restype = C.c_bool
        assert core.retro_serialize(state, len(state))
        return state

    entry = rom[0x65928:0x6592C] == bytes.fromhex("5c0080f1")

    def verify_keyboard(length=0):
        """Reconstruct the expected BG3 map independently of the stripe writer."""
        if not entry:
            return
        data = rom[0x389000:0x38DA48]
        vram = core.retro_get_memory_data(3)
        assert C.string_at(vram + 0xF800, 0x800) + C.string_at(vram, 0x2000) == data[:0x2800]
        expected = bytearray(data[0x2800:0x3000])
        assert ram[0x0B12] == length
        for row in range(3):
            # One selected key, even at the horizontal and vertical wrap.
            for x, y, selected in ((28, 10, False), (((ram[0xB10]-1) % 8)*4, 10+ram[0xB15]*3, True)):
                for dx in range(4):
                    pos = 2 * ((y+row)*32+x+dx) + 1
                    expected[pos] = (expected[pos] & ~4) | (4 if selected else 0)
            if length:
                start = 2 * ((5+row)*32+3)
                meter = 0x4040 + length*64 + row*16 + 4
                expected[start:start+12] = data[meter:meter+12]
                for i in range(6):
                    glyph = 0x4200 + 16 * word(0x111E0+2*i) + 4*row
                    pos = 2 * ((5+row)*32+25-2*i)
                    expected[pos:pos+4] = data[glyph:glyph+4]
        assert C.string_at(vram + 0xC000, 2048) == expected, "Unexpected tile on name page"

    def verify_keyboard_skins():
        # Skin captions used to replace both the heading and blank key tiles.
        initial = save_state()
        address = core.retro_get_memory_data(0)
        backup = C.string_at(address, 0x2000)
        reference = None
        for skin in range(rom[0x260F04]):
            if skin:
                tap(11, 15)
            selected = save_state()
            tap(8, 80)
            assert (ram[0x10], ram[0x11]) == (4, 3)
            verify_keyboard()
            data, width, height, pitch = image
            pixels = Image.frombytes("RGB", (width, height), data, "raw", "BGR;16", pitch).tobytes()
            if reference is None:
                reference = pixels
            assert pixels == reference, ("Skin affected keyboard", skin)
            assert core.retro_unserialize(selected, len(selected))
        assert core.retro_unserialize(initial, len(initial))
        C.memmove(address, backup, len(backup))

    def verify_keys():
        state = save_state()
        slot = core.retro_get_memory_data(0) + 0x3D9
        tap(9)  # No leading space
        tap(3)  # No empty name
        assert (ram[0x10], ram[0x11]) == (4, 3)
        verify_keyboard()
        for row in range(4):
            for col in range(8):
                assert (ram[0xB15], -ram[0xB10] % 8) == (row, col)
                tap(8, 4)
                assert C.string_at(slot, 2) == bytes([row*8+col, 1])
                verify_keyboard(1)
                tap(0, 4)
                verify_keyboard()
                tap(6, 4)
            tap(5, 4)
        verify_keyboard()
        assert core.retro_unserialize(state, len(state))

    def verify_room_ui():
        state = save_state()
        for dark, message, filename in (
            (False, 96, "map-item-dialogue"),
            (False, 81, "lamp-item-dialogue"),
            (True, 82, "dark-item-dialogue"),
        ):
            # Seed the quantities and open the two native item messages.
            struct.pack_into("<HH", ram, 0xF360, 294, 294)
            ram[0xF340], ram[0xF343], ram[0xF377], ram[0xF36F] = 1, 37, 65, 8
            advance(20)
            start = 14 if redux else 8
            counters = [word(0xC740 + 2 * col) & 0x3FF for col in range(start, start + 11)]
            assert set(range(0x92, 0x9A)).issubset(counters), counters
            if dark:
                # The stock dungeon subtraction settings. The background
                # renderer should preserve them while drawing its BG3 tiles.
                ram[0x1C], ram[0x1D] = 0x16, 1
                ram[0x99], ram[0x9A] = 2, 0xB3
                ram[0x9C], ram[0x9D], ram[0x9E] = 0x28, 0x48, 0x88
            ram[0x10], ram[0x11], ram[0x10C], ram[0x1CD8] = 14, 2, 7, 0
            struct.pack_into("<H", ram, 0x1CF0, message)
            advance(140)
            border = word(0x1CD2)
            assert vram_word(border) == 0x28F3, "Dialogue frame was removed"
            assert vram_word(border + 32 + 22) == 0x39FE
            assert vram_word(0x7FF0) == 0x00FF, "Dialogue padding has no fill"
            assert word(0x111EE) == 0x00FF, "Dialogue panel was disabled"
            assert word(0xC534) == 0x7FFF, "Dialogue white was changed"
            for row in range(3):
                verify_rendered_line(message, row, row)
            data, width, height, pitch = image
            frame = Image.frombytes("RGB", (width, height), data, "raw", "BGR;16", pitch)
            x, y = (border & 31) * 8, (border >> 5 & 31) * 8
            shades = frame.crop((x + 9, y + 9, x + 12, y + 55)).getcolors()
            assert shades == [(138, (16, 32, 65))], "Dialogue padding is not solid navy"
            if dark:
                assert (ram[0x99], ram[0x9A]) == (2, 0xB3)
            snapshot(filename)
            assert core.retro_unserialize(state, len(state))

    def verify_rare_ui():
        state = save_state()
        ram[0xF37B], ram[0x4A0], ram[0xA4] = 1, 1, 1
        advance(8)
        fraction = 0xC79C if redux else 0xC704
        assert [word(fraction + 2 * col) for col in range(3)] == [0x2491, 0x257F, 0x2492]
        if redux:
            assert ram[0xC789] == 0x2C, "Lost the blue magic upgrade"
        assert (word(0xC7F2), word(0xC7F4)) == (0x007F, 0x2492)
        snapshot("hud-magic-and-floor")
        ram[0xA4] = 0xFF
        advance(8)
        assert (word(0xC7F2), word(0xC7F4)) == (0x257E, 0x2491)
        assert (word(0xC832), word(0xC834)) == (0x007F, 0x007F)
        snapshot("hud-basement")
        assert core.retro_unserialize(state, len(state))

        pointer = core.retro_get_memory_data(3)
        hud_symbols = C.string_at(pointer + 2 * 0x7BE0, 64)
        ram[0x10], ram[0x11] = 0x12, 0
        advance(600)
        assert (ram[0x10], ram[0x11]) == (0x12, 9), "Death sequence did not reach its options"
        pointer = core.retro_get_memory_data(3)
        art = C.string_at(pointer + 2 * 0x4400, 0x400)
        assert any(art) and art in rom[0x101000:0x102000], "Persian death banner not uploaded"
        assert ram[0x850] == 0xEB, "Death cursor did not move to the right"
        snapshot("game-over-fa")
        if redux:
            assert C.string_at(pointer + 2 * 0x7BE0, 64) == hud_symbols, "Death damaged HUD symbols"
        previous_y = ram[0x851]
        tap(5, 25)
        assert ram[0x851] != previous_y, "Down did not move the death cursor"
        ram[0xB0] = 2      # Continue without saving this fixture.
        tap(8, 160)
        assert ram[0x10] != 0x12, "Continuing did not leave the death menu"
        assert core.retro_unserialize(state, len(state))

    def verify_map():
        state = save_state()
        for palace, name in ((4, "dungeon-map"), (10, "dungeon-level")):
            # Enter the native map module from stabilized indoor gameplay.
            ram[0x10], ram[0x11], ram[0x10C] = 14, 3, 7
            ram[0x200], ram[0x20D], ram[0x40C] = 0, 0, palace
            ram[0xA0], ram[0xA1] = 0xC8, 0
            ram[0xF368], ram[0xF369] = 255, 255
            advance(120)
            assert (ram[0x10], ram[0x11], ram[0x200]) == (14, 3, 3)
            if palace == 10:
                assert 0x2180 <= vram_word(0x6085) < 0x21C0, "Localized stage number was not selected"
            assert any(0x2180 <= vram_word(0x6084 + col) < 0x21C0 for col in range(6))
            snapshot(name)
            assert core.retro_unserialize(state, len(state))

    def verify_bunny_palette():
        state = save_state()
        ram[0x10], ram[0x11], ram[0x10C] = 14, 3, 7
        ram[0x200], ram[0x20D], ram[0x40C] = 0, 0, 4
        ram[0xA0], ram[0xA1] = 0xC8, 0
        ram[0xF35B], ram[0x56] = 1, 1   # Blue tunic equipped, bunny active.
        advance(120)
        start = 0xDD308 + 3 * 30
        assert bytes(ram[0xC6E2:0xC700]) == rom[start:start + 30], "Map used tunic colors for bunny"
        assert core.retro_unserialize(state, len(state))

    def verify_dark_world():
        """Enter the real warp and cutscene handlers from controlled overworld states."""
        outer = save_state()
        advance(75)
        outside = save_state()
        addr = core.retro_get_memory_data(0)
        backup = C.string_at(addr, 8192)

        def put(a, v):
            ram[a:a+2] = v.to_bytes(2, "little")

        def transition(area, pearl, skin=0):
            assert core.retro_unserialize(outside, len(outside))
            C.memmove(addr + 0x1FE0, bytes([skin, 0xA5]), 2)
            C.memmove(addr + 0x1FE6, bytes([skin % 8]), 1)
            ram[0xF357], ram[0xF3C5], ram[0xF353] = pearl, 2, 2
            ram[0x303] = ram[0x202] = 20  # Mirror on Y
            ram[0xF359:0xF35C] = bytes([2, 2, 1])
            ram[0xF354] = 2
            if area == 0x1B:
                # After the first Agahnim fight. The pyramid dialogue has two branches.
                put(0xA0, 0x20)
                ram[0xF3C5], ram[0xF3CA], ram[0x10C] = 3, 64, 8
                ram[0x10], ram[0x11], ram[0xB0], ram[0x2E4], ram[0x1B] = 21, 0, 0, 1, 1
                seen = set()
                for frame in range(8000):
                    if ram[0x11] in (7, 8):
                        seen.add(ram[0x11])
                    advance(1, 0 if frame % 16 == 0 and ram[0x11] in (7, 8) else None)
                    if ram[0x10] == 9:
                        break
                assert seen == ({7} if pearl else {7, 8}), seen
            else:
                if area == 3:
                    # Death Mountain screen, camera, position and map scroll offsets.
                    for a in (0x8A, 0x40A):
                        put(a, 3)
                    for a in (0xE8, 0xE6, 0x122, 0x124):
                        put(a, 0x102)
                    for a in (0xE2, 0xE0, 0x11E, 0x120):
                        put(a, 0x6F2)
                    for a, v in ((0x20, 0x150), (0x22, 0x778), (0x84, 0x81E), (0x88, 8),
                                 (0x86, 7), (0x618, 0x163), (0x61A, 0x161),
                                 (0x61C, 0x778), (0x61E, 0x776)):
                        put(a, v)
                else:
                    put(0x20, 0xB26)  # South of the house
                ram[0x11], ram[0x2DB], ram[0xB0] = 35, 1, 0
                ram[0x27], ram[0x28], ram[0x5D], ram[0x7B] = 0, 0, 20, 0
                advance(320)
            advance(20)

            def status():
                return tuple(ram[i] for i in (0x10, 0x11, 0x8A, 0xF3CA, 0x5D, 0x56, 0x2E0))

            assert status() == (9, 0, area | 64, 64, 0 if pearl else 23, 1-pearl, 1-pearl), (
                "Dark World", area, pearl, skin, status())
            if not pearl:
                start = 0x261000 + skin * 128 + 90
                assert bytes(ram[0xC6E2:0xC700]) == rom[start:start+30], ("bunny", area, skin)
            if area == 0x1B:
                y = word(0x20)
                advance(100, 5)
                advance(60)  # Wait out the native post-warp invincibility blink.
                assert word(0x20) > y and not ram[0x31F], ("Pyramid control", status())
            if not skin:
                snapshot(f"dark-{area:02x}-{pearl}")
            if area != 0x1B:
                ram[0x303] = 20
                tap(1, 3)
                assert ram[0x11] == 35, ("Mirror", status())
                advance(350)
                assert status() == (9, 0, area, 0, 0, 0, 0), ("Light World", area, skin, status())

        for area in (3, 0x2C, 0x1B):
            for pearl in (0, 1):
                transition(area, pearl)
        if graphics:
            for skin in range(1, rom[0x260F04]):
                transition(3, 0, skin)
        assert core.retro_unserialize(outer, len(outer))
        C.memmove(addr, backup, len(backup))
        print("Dark World, bunny, Mirror and pyramid dialogue transitions passed.")

    def verify_early_start():
        for _ in range(1100):
            advance(1)
            if ram[0x10] == 0 and ram[0x11] == 4:
                break
        else:
            raise AssertionError("Title never reached its early animation")
        tap(3, 100)
        assert (ram[0x10], ram[0x11]) == (1, 5), "Start did not skip the title animation"

    def verify_shoulder_items():
        state = save_state()
        advance(48)    # Let the introductory NPC release the input lock.
        ram[0xF340:0xF354] = bytes(20)
        ram[0x202], ram[0x303] = 0, 0
        tap(10)
        assert ram[0x202] == 0, "L equipped a nonexistent item"
        ram[0xF340], ram[0xF34A] = 1, 1   # Bow, lamp.
        if redux:
            ram[0x202], ram[0x303] = 1, 3  # Native Redux cycles from an equipped item.
        for button, expected in ((10, (11, 9)), (11, (1, 3)), (11, (11, 9)), (10, (1, 3))):
            tap(button)
            assert (ram[0x202], ram[0x303]) == expected, "L/R did not equip the displayed item"
        assert core.retro_unserialize(state, len(state))

    dashboard = rom[0x56:0x5A] == bytes.fromhex("220080e0")

    def video_backup():
        vram = core.retro_get_memory_data(3)
        return (C.string_at(vram + 0xC000, 2048), C.string_at(vram + 0xE000, 6144))

    expanded = rom[0x302000:0x30200A] == bytes([22,8,8,8,5,5,6,5,5,5])

    cosmetic_sram = None

    def verify_appearance(inside):
        nonlocal cosmetic_sram
        state = save_state()
        address = core.retro_get_memory_data(0)
        backup = C.string_at(address,8192)
        if inside:
            advance(70)
            ram[0xF3C5]=2 # Story progress enables the native sword input.
            ram[0xF359:0xF35C] = bytes([1,1,0])
            tap(3,110)
        base = video_backup()
        tap(9)
        tap(10)
        assert ram[0x11A40] == 2
        vram = core.retro_get_memory_data(3)
        for cat,limit in enumerate(rom[0x302000:0x30200A]):
            if cat:
                tap(5,6)
            assert ram[0x11A5A] == cat, (cat,ram[0x11A5A])
            for index in range(limit):
                assert ram[0x11A50+cat] == index, (cat,index,ram[0x11A50+cat])
                off = 0x308000+(rom[0x30200A+cat]+index)*8192
                assert C.string_at(vram+0xC000,2048)==rom[off+6144:off+8192],('map',cat,index)
                assert C.string_at(vram+0xE000,4608)==rom[off:off+4608],('tiles',cat,index)
                if index == min(limit-1,3):
                    snapshot(f"appearance-{cat}")
                tap(7,5)
            assert ram[0x11A50+cat]==0
            tap(6,6)
        choices=bytes([21,7,7,7,4,4,5,4,4,4])
        assert bytes(ram[0x11A50:0x11A5A])==choices
        tap(0)
        assert C.string_at(address,8192)==backup and base==video_backup()
        tap(9)
        tap(10)
        for i in range(10):
            if i: tap(5,6)
            tap(6,6)
        tap(8,25)
        assert C.string_at(address+0x1FE4,9)==choices[1:]
        assert C.string_at(address,0x1FE0)==backup[:0x1FE0]
        assert C.string_at(address+0x1FE0,2)==bytes([21,165])
        if inside:
            assert bytes(ram[0xF359:0xF35C])==b"\1\1\0"
            assert bytes(ram[0xC6B2:0xC6C0])==rom[0x2C1040:0x2C1046]+rom[0x2C1058:0x2C1060],bytes(ram[0xC6B2:0xC6C0]).hex()
            start=0x263000+6*0xB00+21*128
            assert bytes(ram[0xC6E2:0xC700])==rom[start:start+30]
            snapshot("appearance-inventory")
            # Confirm that the new art is usable in an actual swing. The
            # fixture has a level-one sword and shield, no upgraded armor.
            selected=save_state()
            tap(3,100)
            advance(6,0)
            assert ram[0x3C], "No sword swing"
            snapshot("appearance-swing")
            assert bytes(ram[0xF359:0xF35C])==bytes([1,1,0])
            assert core.retro_unserialize(selected,len(selected))
        else:
            cosmetic_sram=C.string_at(address,8192)
        tap(9)
        snapshot("appearance-themed")
        tap(10)
        assert bytes(ram[0x11A50:0x11A5A])==choices
        tap(1)
        assert not any(ram[0x11A50:0x11A5A])
        tap(8,25)
        assert C.string_at(address+0x1FE4,9)==bytes(9)
        if inside:
            tap(3,100)
            assert ram[0x10]==9
        assert core.retro_unserialize(state,len(state))
        C.memmove(address,backup,8192)

    def verify_file_dashboard():
        state = save_state()
        address = core.retro_get_memory_data(0)
        before = C.string_at(address, 8192)
        original = video_backup()
        tap(9, 12)  # X
        assert bytes(ram[0x11A40:0x11A42]) == bytes([1, 0])
        assert ram[0x11A49] == 0
        snapshot("dashboard-file")
        for i in range(5):
            tap(8, 4)
            assert ram[0x11A49] == (2 << i) - 1
            tap(5, 4)
        assert not ram[0x11A41]
        tap(4, 4)
        assert ram[0x11A41] == 4
        snapshot("dashboard-toggles")
        tap(0, 15)
        assert original == video_backup(), "File-list VRAM shifted on dashboard return"
        after = C.string_at(address, 8192)
        assert after == before[:0x1FE2] + bytes([31]) + before[0x1FE3:]
        tap(9)
        tap(1)  # Y clears all five
        tap(10)
        tap(6)
        assert ram[0x11A42] == rom[0x260F04] - 1
        tap(0)
        assert C.string_at(address, 8192) == before, "B applied an unconfirmed skin"
        assert core.retro_unserialize(state, len(state))

    def verify_game_dashboard():
        state = save_state()
        advance(70)
        ram[0xF340], ram[0x202] = 1, 1
        ram[0xF370], ram[0xF371] = 3, 4
        tap(3, 110)
        assert (ram[0x10], ram[0x11], ram[0x200]) == (14, 1, 4)
        original = video_backup()
        tap(10)
        for i in range(5):
            tap(8, 4)
            tap(5, 4)
        tap(10)
        for i in range(rom[0x260F04]):
            assert (ram[0x11A40], ram[0x11A42]) == (2, i)
            vram = core.retro_get_memory_data(3)
            off = 0x308000 + (i + 2) * 8192
            assert C.string_at(vram + 0xC000, 2048) == rom[off+6144:off+8192]
            assert C.string_at(vram + 0xE000, 4096) == rom[off:off+4096]
            if i in (0, 6, 15, 18, 19, 20, 21):
                snapshot(f"dashboard-skin-{i}")
            tap(7, 5)
        tap(6, 5)
        tap(8, 16)
        assert original == video_backup(), "Pause VRAM changed after preview"
        assert ram[0x202] == 1
        tap(3, 100)
        offset = 0x261000 + (rom[0x260F04] - 1) * 128
        assert bytes(ram[0xC6E2:0xC700]) == rom[offset:offset+30]
        ram[0xF36D], ram[0xF36E], ram[0x373] = 4, 1, 60
        ram[0xF360:0xF364] = bytes(4)
        ram[0xF343], ram[0xF377] = 0, 0
        advance(15)
        assert ram[0xF36D] == ram[0xF36C] and ram[0xF36E] == 128
        assert word(0xF360) == word(0xF362) == 999
        assert (ram[0xF343], ram[0xF377]) == (35, 70)
        snapshot("dashboard-hud")
        tap(3, 100)
        tap(11)
        assert ram[0x11A40] == 3
        snapshot("dashboard-guide")
        tap(0)
        tap(9)
        assert ram[0x11A49] == 31
        tap(1)
        tap(0)
        tap(3, 110)
        ram[0xF36D], ram[0xF36E] = 10, 14
        ram[0xF360:0xF364] = bytes(4)
        ram[0xF343], ram[0xF377] = 1, 1
        advance(12)
        assert (ram[0xF36D], ram[0xF36E], word(0xF360), ram[0xF343], ram[0xF377]) == (10, 14, 0, 1, 1)
        assert core.retro_unserialize(state, len(state))

    def verify_skins():
        state = save_state()
        address = core.retro_get_memory_data(0)
        initial = C.string_at(address, 0x2000)
        header = 0x260F00
        count = rom[header + 4]
        assert 5 <= count <= 9 or 13 <= count <= 22
        vram = core.retro_get_memory_data(3)
        for i in range(count):
            if i:
                tap(11, 15)
            assert (ram[0x10], ram[0x11]) == (1, 5)
            tile = 0x170 if count >= 13 else 0x170 + 16 * i
            assert vram_word(0x6313) == 0x1800 + tile
            label = 0x204100 + i * 256
            assert C.string_at(vram + 2 * (0x7000 + tile * 8), 256) == rom[label:label + 256], i
            palette = 0x261000 + i * 128
            assert bytes(ram[0xC402:0xC420]) == rom[palette:palette + 30], i
            bank = (rom[header + 6 + i] & 0x7F) * 0x8000
            for entry, dest in ((0xACC, 0x4000), (0xACE, 0x4100), (0xAD0, 0x4020), (0xAD2, 0x4120)):
                start = bank + (word(entry) & 0x7FFF)
                assert C.string_at(vram + 2 * dest, 64) == rom[start:start + 64], (i, hex(entry))
            snapshot(f"skin-{i}")
            selected = save_state()
            tap(8, 360)
            assert word(0x1CF0) == 31
            assert bytes(ram[0xC6E2:0xC700]) == rom[palette:palette + 30], ("armor", i)
            snapshot(f"skin-room-{i}")
            assert core.retro_unserialize(selected, len(selected))
        for key, index in ((11, 0), (10, count - 1), (11, 0)):
            tap(key, 15)
            assert C.string_at(address + 0x1FE0, 2) == bytes((index, 0xA5))
        after = C.string_at(address, 0x2000)
        assert initial[:0x1FE0] == after[:0x1FE0] and initial[0x1FE2:] == after[0x1FE2:]
        assert core.retro_unserialize(state, len(state))

    def verify_redux_caption(address=None):
        # Check the frame itself. The original regression left a red strip
        # from the last dialogue even though the inventory cursor worked.
        data, width, height, pitch = image
        frame = Image.frombytes("RGB", (width, height), data, "raw", "BGR;16", pitch)
        panel = frame.crop((64, 187, 192, 211))
        expected = Image.new("RGB", panel.size, (16, 32, 57))
        if address is None:
            assert panel.tobytes() == expected.tobytes(), "Stale pixels in empty caption"
            return
        start = 0x1F8000 + (rom[address] & 63) * 256
        actual = C.string_at(core.retro_get_memory_data(3) + 2 * 0x7F80, 256)
        assert actual == rom[start:start + 256], ("Wrong item caption", ram[0x202])
        assert word(0x1718) == 0x25F8 and word(0x1750) == 0x2CF2
        for tile in range(16):
            for row in range(8):
                ink = actual[tile * 16 + row * 2] ^ 255
                for x in range(8):
                    if ink & (128 >> x):
                        expected.putpixel((32 + tile % 8 * 8 + x, 4 + tile // 8 * 8 + row),
                                          (255, 255, 255))
        assert panel.tobytes() == expected.tobytes(), ("Clipped caption", ram[0x202])

    def verify_redux_reopen():
        state = save_state()
        advance(70)
        tap(3, 110)
        assert ram[0x202] == 0 and word(0x13EC) == 0x2592
        snapshot("redux-empty")
        if dashboard:
            tap(9)
            assert ram[0x11A40] == 1
            tap(0)
            assert ram[0x200] == 3
        verify_redux_caption()
        tap(3, 110)
        tap(2, 110)  # A save dialogue reuses some of the menu graphics.
        assert word(0x1CF0) == 390
        tap(8, 110)
        assert (ram[0x10], ram[0x11]) == (9, 0)
        ram[0xF34A] = 1
        for i in range(2):
            tap(3, 110)
            assert ram[0x202] == 11
            verify_redux_caption(0x6F1C9 + 32 * 10)
            snapshot(f"redux-reopen-{i}")
            tap(3, 110)
        assert core.retro_unserialize(state, len(state))

    def verify_redux_inventory():
        state = save_state()
        advance(70)
        ram[0xF340:0xF354] = bytes([1] * 20)
        ram[0xF34C], ram[0xF34F], ram[0xF353] = 2, 1, 2  # Ocarina, shovel, mirror.
        bottles = (2, 3, 6, 8)
        ram[0xF35C:0xF360] = bytes(bottles)
        ram[0x202], ram[0xF3C5], ram[0xF37A], ram[0xF339] = 1, 3, 127, 100
        advance(20)
        tap(3, 110)
        assert word(0x11D6) == 0x2D80 and word(0x13EC) == 0x25A2
        assert [word(a) for a in (0x136E, 0x1370, 0x1374, 0x1376)] == [
            0x25B2, 0x25B3, 0x25B6, 0x25B2]  # 01:40
        labels = [0x6F1C9 + 32 * i for i in range(20)]
        labels[12], labels[15], labels[19] = 0x6F569, 0x6F349, 0x6F5A9
        labels.extend(0x6F449 + 32 * (item - 1) for item in bottles)
        for slot, address in enumerate(labels, 1):
            assert ram[0x202] == slot, (slot, ram[0x202])
            verify_redux_caption(address)
            assert word(0x1372) in (0x25BC, 0x2CF5), "Invalid timer separator"
            if slot in (1, 13, 16, 24):
                snapshot(f"redux-slot-{slot}")
            tap(7, 30)
        assert ram[0x202] == 1
        tap(3, 110)
        for slot in range(2, 25):
            tap(11, 10)
            if slot <= 20:
                assert ram[0x202] == slot
            else:
                assert (ram[0x202], ram[0x15020], ram[0x15021]) == (16, slot - 20, 1)
        assert core.retro_unserialize(state, len(state))

    def verify_bird_graphics_suppressed():
        struct.pack_into("<H", ram, 0xAF4, 0x40)
        advance(2)
        assert word(0xAF4) == 0, "Bird graphics can leak into the menu"

    def verify_title_map():
        # Reconstruct the Persian BG1 map independently from the normal
        # stripe list. Redux loads this layer from a second location.
        expected = bytearray(b"\xec\x01" * 1024)
        offset = 0x65D6D
        while offset < 0x65F15:
            address, length = struct.unpack_from(">HH", rom, offset)
            start = 2 * (address - 0x1000)
            expected[start:start + length + 1] = rom[offset + 4:offset + 5 + length]
            offset += length + 5
        actual = C.string_at(core.retro_get_memory_data(3) + 0x2000, 2048)
        assert actual == expected, "Title map does not match Persian lettering"

    def verify_ending():
        for frame in range(1160):
            advance(1)
            if frame == 95:
                snapshot("startup-logo")
        snapshot("title-logo")
        verify_title_map()
        # Seed the original ending entry from a clean title session, then let
        # all scene transitions and the entire credit roll run uninterrupted.
        ram[0x10], ram[0x11], ram[0xB0] = 0x1A, 0, 0
        seen = set()
        for _ in range(30000):
            advance(1)
            assert ram[0x10] == 0x1A, "Ending left its native scene module"
            stage = ram[0x11]
            if stage < 32 and stage & 1 and word(0xC8) == 128:
                assert any(0x3D80 <= vram_word(0x6240 + col) < 0x3E00 for col in range(32))
                seen.add(stage)
                snapshot(f"ending-scene-{stage // 2 + 1:02}")
            if stage == 34 and word(0xCA) in (20, 131, 350) and word(0xEA) % 8 == 3 and ram[0x1A] % 4 == 2:
                snapshot(f"credits-row-{word(0xCA):03}")
            if stage == 38:
                assert seen == set(range(1, 32, 2)), "Some epilogue scenes were skipped"
                assert [vram_word(0x6903 + col) for col in range(3)] == [0x3CE6] * 3
                advance(60)
                snapshot("ending-final")
                return
        raise AssertionError("Credits did not finish scrolling")

    def expected_line(message, line_number):
        entry = 0x100800 + 4 * message
        pointer = int.from_bytes(rom[entry:entry + 3], "little")
        record = ((pointer >> 16) & 0x7F) * 0x8000 + (pointer & 0x7FFF)
        address = int.from_bytes(rom[record + 2 + line_number * 2:record + 4 + line_number * 2], "little")
        start = (record & ~0x7FFF) + (address & 0x7FFF)
        first = int.from_bytes(rom[start:start + 2], "little")
        tiles = bytearray(0x2A0)
        source = start + 26
        for offset in range(first, 0x150, 16):
            tiles[offset:offset + 16] = rom[source:source + 16]
            tiles[offset + 0x150:offset + 0x160] = rom[source + 16:source + 32]
            source += 32
        return tiles

    def verify_rendered_line(message, line_number, row):
        offset = 0x10000 + row * 0x2A0
        actual = bytes(ram[offset:offset + 0x2A0])
        expected = expected_line(message, line_number)
        if word(0x111EE):
            expected[::2] = bytes(pixel ^ 0xFF for pixel in expected[1::2])
        assert actual == expected, f"Incorrect text ink for dialogue {message}"


    core.retro_init()
    try:
        ram = boot()
        if startup_pcm:
            advance(1160)
            assert any(pcm), "No startup audio received"
            (output / "startup.pcm").write_bytes(pcm)
            core.retro_unload_game()
            return
        rendered = set()
        saw_rtl = False
        first_line = expected_line(274, 0)
        for _ in range(11000):
            advance(1)
            message = word(0x1CF0)
            if message == 274 and word(0x1CD9) == 5 and not saw_rtl:
                left = word(0x0724)
                if 0 < left < 0x150:
                    expected = first_line[:]
                    expected[:left] = bytes(left)
                    expected[0x150:0x150 + left] = bytes(left)
                    actual = bytes(ram[0x10000:0x102A0])
                    if any(actual):
                        assert actual == expected and actual != first_line, "Line did not reveal from the right"
                        saw_rtl = True
            if message not in (274, 275, 276, 277) or message in rendered:
                continue
            # All four intro records begin with three bitmap lines, followed
            # by a wait at which the bottom row is stable long enough to inspect.
            wait_index = 10 if message == 274 else 8
            if ram[0x10] == 20 and ram[0x1CD8] and word(0x1CD9) == wait_index:
                try:
                    verify_rendered_line(message, 2, 2)
                except AssertionError:
                    continue
                advance(2)
                rendered.add(message)
                snapshot(f"intro-{message}")
        assert rendered == {274, 275, 276, 277}, rendered
        assert saw_rtl, "Did not observe a partially revealed RTL line"
        core.retro_unload_game()

        ram = boot()
        advance(1160)
        tap(3, 85)  # Start
        assert (ram[0x10], ram[0x11]) == (1, 5), "File selection did not load"
        if graphics and entry:
            verify_keyboard_skins()
        tap(8, 80)  # A
        assert (ram[0x10], ram[0x11]) == (4, 3), "Name entry did not load"
        verify_keyboard()
        snapshot("name-keyboard")
        if entry:
            verify_keys()
        # From alef, move left to beh and type «باب». Then delete the
        # last letter and add peh. SRAM keeps the logical letter order.
        tap(6, 25)
        assert ram[0x0B10] == 31, ram[0x0B10]
        tap(8)
        tap(7, 25)
        tap(8)
        tap(6, 25)
        tap(8)
        tap(0)  # B deletes.
        tap(6, 25)
        tap(8)
        sram = core.retro_get_memory_data(0)
        assert sram
        assert C.string_at(sram + 0x3D9, 8) == bytes.fromhex("010100010201a900")
        verify_keyboard(3)
        snapshot("name-live")
        tap(3, 90)
        assert (ram[0x10], ram[0x11]) == (1, 5), "File creation did not return"
        file_vram = core.retro_get_memory_data(3)
        file_heading = struct.unpack("<14H", C.string_at(file_vram + 0x6065 * 2, 28))
        assert any(0x300 <= (tile & 0x3FF) < 0x400 for tile in file_heading)
        snapshot("name-file-select")
        if expanded:
            verify_appearance(False)
        if graphics and rom[0x260F00:0x260F04] == b"FASK":
            if dashboard:
                verify_file_dashboard()
            verify_skins()
        clean_slot = C.string_at(sram, 0x500)
        tap(8, 360)
        assert word(0x1CF0) == 31, "Opening telepathy did not load"
        verify_rendered_line(31, 0, 0)
        verify_rendered_line(31, 1, 2)
        snapshot("opening-telepathy")
        for _ in range(30):
            if word(0x1CF0) == 13:
                break
            tap(0, 65)
        assert word(0x1CF0) == 13, "Personalized dialogue did not load"
        for _ in range(220):
            if word(0x1CD9) >= 3:
                break
            advance(1)
        assert [word(0x111E0 + 2 * digit) for digit in range(3)] == [5, 2, 7], "Initial beh, final alef or isolated peh did not reach dialogue"
        assert not any(word(0x111E0 + 2 * digit) for digit in range(3, 6)), "Trailing name cells were not empty"
        assert any(ram[0x10000 + 656:0x10000 + 672]), "Name pixels missing from the first line"
        snapshot("name-in-dialogue")
        tap(0, 85)
        for _ in range(20):
            if word(0x1CF0) == 13 and ram[0x10] == 7:
                break
            tap(0, 65)
        assert word(0x1CF0) == 13 and ram[0x10] == 7, "Dialogue did not return to gameplay"
        advance(180)  # Let the opening cutscene release the movement lock.
        pointer = core.retro_get_memory_data(3)
        assert pointer, "Snes9x did not expose SNES VRAM"
        life_tiles = C.string_at(pointer + (0x7BE0 if redux else 0x7558) * 2, 32)
        bank = 0x1F0000 if redux else 0x101000
        assert life_tiles != bytes(32) and life_tiles in rom[bank:bank + 0x2000], "HUD label not uploaded"
        snapshot("gameplay")
        if graphics:
            verify_room_ui()
            verify_shoulder_items()
            verify_rare_ui()
            verify_map()
            verify_bunny_palette()
        # Walk from the bed to the doorway before trying Select. The
        # original game disables the save menu indoors at this point.
        advance(106, 5)  # Get off the bed and clear the table.
        for _ in range(120):
            if word(0x22) >= 0x978:
                break
            advance(1, 7)  # Right
        for _ in range(250):
            if ram[0x10] == 9 and ram[0x11] == 0:
                break
            advance(1, 5)  # Down
        assert ram[0x10] == 9, (word(0x20), word(0x22))
        if expanded:
            verify_dark_world()
            verify_appearance(True)
        if graphics:
            if redux:
                if dashboard:
                    verify_game_dashboard()
                verify_redux_reopen()
                verify_redux_inventory()
            verify_shoulder_items()
            time_fixture = save_state()
            ram[0x4B4], ram[0x4B5] = 37, 18
            advance(4)
            assert (word(0xC7F2), word(0xC7F4)) == (0x2493, 0x2497), "Incorrect Super Bomb timer"
            snapshot("hud-super-bomb-timer")
            assert core.retro_unserialize(time_fixture, len(time_fixture))
        # Give the emulator fixture two items, then change the selection
        # through the original inventory navigation and NMI transfer.
        ram[0xF340] = 1  # Bow
        ram[0xF34A] = 1  # Lamp
        tap(3, 110)
        assert (ram[0x10], ram[0x11]) == (14, 1)
        if graphics:
            verify_bird_graphics_suppressed()
        first_item = ram[0x0202]
        first_tiles = C.string_at(pointer + 0x7F80 * 2, 256)
        assert first_item in (1, 11) and first_tiles in rom[0x1F8000:0x1FC000]
        snapshot("pause-items")
        tap(7, 45)
        assert ram[0x0202] in (1, 11) and ram[0x0202] != first_item
        next_tiles = C.string_at(pointer + 0x7F80 * 2, 256)
        assert next_tiles != first_tiles and next_tiles in rom[0x1F8000:0x1FC000]
        snapshot("pause-item-changed")
        tap(3, 110)
        assert (ram[0x10], ram[0x11]) == (9, 0), "Closing the pause menu did not resume"
        tap(2, 85)  # Select
        assert word(0x1CF0) == 390, (ram[0x10], ram[0x11], word(0x1CF0))
        if graphics:
            verify_bird_graphics_suppressed()
        verify_rendered_line(390, 0, 0)
        verify_rendered_line(390, 1, 1)
        snapshot("save-menu")
        tap(5, 65)  # Down
        assert word(0x1CF0) == 10, "Down did not select Save and Quit"
        panel = ram[0x10000:0x107E0]
        assert all(bg ^ ink == 0xFF for bg, ink in zip(panel[::2], panel[1::2])), (
            "The native save cursor exposes the room behind the dialogue"
        )
        snapshot("save-menu-down")
        tap(4, 65)  # Up
        assert word(0x1CF0) == 9, "Up did not select Continue"
        tap(8, 65)
        assert ram[0x10] == 9, "Continue did not return to gameplay"
        tap(3, 110)
        assert (ram[0x10], ram[0x11]) == (14, 1)
        assert C.string_at(pointer + 0x7F80 * 2, 256) == next_tiles
        tap(3, 110)
        assert (ram[0x10], ram[0x11]) == (9, 0)
        tap(2, 85)
        tap(5, 65)
        tap(8, 320)
        assert ram[0x10] == 0, "Save and Quit did not restart the title sequence"
        advance(1300)
        tap(3, 120)
        assert (ram[0x10], ram[0x11]) == (1, 5), "File selection failed after Save and Quit"
        assert C.string_at(sram + 0x3D9, 8) == bytes.fromhex("010100010201a900")
        for _ in range(5):
            if ram[0xC8] == 1:
                break
            tap(5, 25)
        tap(8, 80)
        assert (ram[0x10], ram[0x11]) == (4, 3), "Could not create second file"

        def choose_key(row, column):
            for _ in range(32):
                current_row = ram[0x0B15]
                current_column = ram[0x0B10]
                if (current_row, current_column) == (row, column):
                    tap(8)
                    return
                if current_row != row:
                    tap(5 if current_row < row else 4, 28)
                else:
                    tap(7 if (column - current_column) % 32 < 16 else 6, 28)
            raise AssertionError("Could not reach the Persian keyboard key")

        # Exercise the six-letter limit and backspace on an empty field.
        for _ in range(7):
            tap(8)
        verify_keyboard(6)
        assert C.string_at(sram + 0x8D9, 12) == b"\x00\x01" * 6
        for _ in range(7):
            tap(0)
        verify_keyboard(0)
        assert C.string_at(sram + 0x8D9, 12) == b"\xA9\x00" * 6

        # Large keyboard glyphs must stay distinct in both the picker and a name.
        choose_key(3, 31)  # Gaf
        choose_key(0, 30)  # Peh
        tap(9)            # Space
        choose_key(1, 27)  # Zheh
        assert C.string_at(sram + 0x8D9, 10) == bytes.fromhex("1901020120010d01a900")
        if entry:
            verify_keyboard(4)
        else:
            top = vram_word(0x618F)
            bottom = vram_word(0x61AF)
            assert 0x1A00 < top < 0x1A80 and bottom == top+0x80
        snapshot("name-gaf-and-dots")
        for _ in range(4):
            tap(0)

        choose_key(3, 30)  # Lam
        choose_key(0, 0)   # Alef
        choose_key(3, 30)  # Lam
        choose_key(3, 26)  # Heh
        assert C.string_at(sram + 0x8D9, 10) == bytes.fromhex("1a0100011a011e01a900")
        assert word(0x111EC) == 6, "Lam–alef should consume one display cell"
        assert [word(0x111E0 + 2 * i) for i in range(6)] == [115, 95, 108, 0, 0, 0]
        verify_keyboard(4)
        snapshot("name-ligature")
        tap(3, 100)
        assert (ram[0x10], ram[0x11]) == (1, 5), "Second name did not save"
        for _ in range(5):
            if ram[0xC8] == 3:
                break
            tap(5, 25)
        tap(8, 80)
        assert (ram[0x10], ram[0x11]) == (2, 3), "Could not open Copy Player"
        snapshot("name-copy-source")
        tap(8, 60)
        assert (ram[0x10], ram[0x11]) == (2, 4), "Copy destination did not open"
        snapshot("name-copy-target")
        tap(5, 30)
        tap(8, 60)
        assert (ram[0x10], ram[0x11]) == (2, 5), "Copy confirmation did not open"
        snapshot("name-copy-confirm")
        tap(8, 100)
        assert (ram[0x10], ram[0x11]) == (1, 5), "Copy did not return to file select"
        assert C.string_at(sram + 0xDD9, 8) == bytes.fromhex("010100010201a900")
        for cancel in (True, False):
            for _ in range(5):
                if ram[0xC8] == 4:
                    break
                tap(5, 25)
            tap(8, 80)
            assert (ram[0x10], ram[0x11]) == (3, 3), "Could not open Erase Player"
            snapshot("file-erase-select")
            for _ in range(4):
                if ram[0xC8] == 2:
                    break
                tap(5, 25)
            assert ram[0xC8] == 2
            tap(8, 55)
            assert (ram[0x10], ram[0x11]) == (3, 4)
            snapshot("file-erase-confirm")
            if cancel:
                tap(5, 25)
            tap(8, 110)
            assert (ram[0x10], ram[0x11]) == (1, 5)
            signature = C.string_at(sram + 0xDE5, 2)
            assert signature == (b"\xaa\x55" if cancel else b"\0\0")
            assert C.string_at(sram + 0x3E5, 2) == b"\xaa\x55"
            assert C.string_at(sram + 0x8E5, 2) == b"\xaa\x55"
        for _ in range(5):
            if ram[0xC8] == 0:
                break
            tap(5, 25)
        tap(8, 360)
        assert ram[0x10] != 4, "Saved file was treated as a new name slot"
        core.retro_unload_game()

        if expanded:
            ram=boot()
            address=core.retro_get_memory_data(0)
            C.memmove(address,cosmetic_sram,8192)
            advance(1160)
            tap(3,85)
            tap(9)
            tap(10)
            assert bytes(ram[0x11A50:0x11A5A])==bytes([21,7,7,7,4,4,5,4,4,4])
            tap(0)
            tap(8,360)
            assert word(0x1CF0)==31
            snapshot("appearance-reload")
            core.retro_unload_game()

        # Seed the original six-word name representation for a legacy save.
        # This checks compatibility and the left-to-right run inside Persian.
        ram = boot()
        sram = core.retro_get_memory_data(0)
        legacy = bytearray(clean_slot)
        struct.pack_into("<6H", legacy, 0x3D9, 11, 8, 13, 10, 0xA9, 0xA9)
        checksum = (0x5A5A - sum(struct.unpack_from("<639H", legacy))) & 0xFFFF
        struct.pack_into("<H", legacy, 0x4FE, checksum)
        C.memmove(sram, bytes(legacy), len(legacy))
        C.memmove(sram + 0xF00, bytes(legacy), len(legacy))
        advance(1160)
        tap(3, 85)
        assert (ram[0x10], ram[0x11]) == (1, 5)
        tap(8, 360)
        for _ in range(30):
            if word(0x1CF0) == 13:
                break
            tap(0, 65)
        assert word(0x1CF0) == 13, "Legacy file did not reach the Persian dialogue"
        assert [word(0x111E0 + 2 * i) for i in range(6)] == [266, 269, 264, 267, 0, 0]
        core.retro_unload_game()

        def start_message_fixture(message):
            advance(1160)
            tap(3, 85)
            tap(8, 0)
            for _ in range(1200):
                if word(0x1CF0) == 31 and ram[0x1CD8] == 0:
                    ram[0x1CF0] = message & 255
                    ram[0x1CF1] = message >> 8
                    ram[0x1CD8] = 0
                    ram[0x1CD4] = 0
                    ram[0x1CD9] = 0
                    ram[0x1CDA] = 0
                    return
                advance(1)
            raise AssertionError("Opening message never reached its dispatch point")

        ram = boot()
        sram = core.retro_get_memory_data(0)
        C.memmove(sram, clean_slot, len(clean_slot))
        start_message_fixture(150)
        ram[0x1CF2] = 0x47
        for _ in range(270):
            if word(0x1CD9) == 5 and ram[0x1CD4] == 3:
                break
            advance(1)
        # Native Number 01/00 renders ۴۷ with the higher digit on the left.
        row = 0x10000 + 0x540
        atlas = 0x104000 + 0x0170 * 32
        actual = [bytes(ram[row + i:row + i + 16]) + bytes(ram[row + 0x150 + i:row + 0x160 + i])
                  for i in range(0, 0x150, 16)]
        four, seven = [rom[atlas + d * 32:atlas + (d + 1) * 32] for d in (4, 7)]
        assert any(a[1::2] == four[1::2] and b[1::2] == seven[1::2]
                   for a, b in zip(actual, actual[1:])), "Dynamic BCD digits did not render"
        snapshot("dynamic-number")
        core.retro_unload_game()

        ram = boot()
        sram = core.retro_get_memory_data(0)
        C.memmove(sram, clean_slot, len(clean_slot))
        start_message_fixture(254)
        for frame in range(1800):
            pos = word(0x1CD9)
            if ram[0x11200 + pos] == 0x68:
                break
            advance(1, 0 if ram[0x11200 + pos] == 0x7E and frame % 32 == 0 else None)
        assert ram[0x11200 + word(0x1CD9)] == 0x68, "Native choice command was not reached"
        snapshot("translated-choice")
        advance(45)  # Let the native Waitkey debounce expire.
        tap(5, 65)
        assert ram[0x1CE8] == 1, "Down did not change the native choice"
        core.retro_unload_game()
        if graphics:
            ram = boot()
            verify_early_start()
            core.retro_unload_game()
            ram = boot()
            verify_ending()
            core.retro_unload_game()
    finally:
        core.retro_deinit()
    print("Snes9x passed: intro/RTL, names, file menus, pause, save/reload and dialogue controls.")
    if graphics:
        print("Snes9x passed: dark dialogue panels, quick item switching, early Start, menu graphics,"
              " dungeon map and bunny colors, ending scenes and credits.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core", type=Path)
    parser.add_argument("rom", type=Path)
    parser.add_argument("screenshots", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--graphics", action="store_true", help="also run dungeon map and ending fixtures")
    mode.add_argument("--startup-pcm", action="store_true", help="only capture audio for the first 1160 frames")
    args = parser.parse_args()
    run_smoke(args.core, args.rom, args.screenshots, args.graphics, args.startup_pcm)
