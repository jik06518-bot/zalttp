#!/usr/bin/env python3
"""Boot a test ROM in Snes9x libretro, using controller input and real frames."""
import argparse
import ctypes as C
from pathlib import Path

from PIL import Image


class GameInfo(C.Structure):
    _fields_ = [
        ("path", C.c_char_p), ("data", C.c_void_p),
        ("size", C.c_size_t), ("meta", C.c_char_p),
    ]


def run_smoke(core_path, rom_path, output):
    output.mkdir(parents=True, exist_ok=True)
    core = C.CDLL(str(core_path.resolve()))
    rom = rom_path.read_bytes()
    buffer = C.create_string_buffer(rom)
    image = None
    pressed = None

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

    def expected_line(message, line_number):
        entry = 0x100800 + 4 * message
        pointer = int.from_bytes(rom[entry:entry + 3], "little")
        record = ((pointer >> 16) & 0x7F) * 0x8000 + (pointer & 0x7FFF)
        address = int.from_bytes(rom[record + 2 + line_number * 2:record + 4 + line_number * 2], "little")
        start = (record & ~0x7FFF) + (address & 0x7FFF)
        first = int.from_bytes(rom[start:start + 2], "little")
        tiles = bytearray(0x2A0)
        source = start + 2
        for offset in range(first, 0x150, 16):
            tiles[offset:offset + 16] = rom[source:source + 16]
            tiles[offset + 0x150:offset + 0x160] = rom[source + 16:source + 32]
            source += 32
        return tiles

    def verify_rendered_line(message, line_number, row):
        offset = 0x10000 + row * 0x2A0
        if bytes(ram[offset:offset + 0x2A0]) != expected_line(message, line_number):
            raise AssertionError(f"Incorrect SNES tile graphics for dialogue {message}")

    core.retro_init()
    try:
        ram = boot()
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
        tap(8, 80)  # A
        assert (ram[0x10], ram[0x11]) == (4, 3), "Name entry did not load"
        tap(8)
        tap(3, 90)
        assert (ram[0x10], ram[0x11]) == (1, 5), "File creation did not return"
        tap(8, 360)
        assert word(0x1CF0) == 31, "Opening telepathy did not load"
        verify_rendered_line(31, 0, 0)
        verify_rendered_line(31, 1, 2)
        snapshot("opening-telepathy")
        for _ in range(30):
            if word(0x1CF0) == 13 and ram[0x10] == 7:
                break
            tap(0, 65)
        assert word(0x1CF0) == 13 and ram[0x10] == 7, "English fallback or gameplay failed"
        advance(180)  # Let the opening cutscene release the movement lock.
        pointer = core.retro_get_memory_data(3)
        assert pointer, "Snes9x did not expose SNES VRAM"
        life_tiles = C.string_at(pointer + 0x7558 * 2, 32)
        assert life_tiles != bytes(32) and life_tiles in rom[0x101000:0x101100], "HUD label not uploaded"
        snapshot("gameplay")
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
        tap(2, 85)  # Select
        assert word(0x1CF0) == 390, (ram[0x10], ram[0x11], word(0x1CF0))
        verify_rendered_line(390, 0, 0)
        verify_rendered_line(390, 1, 1)
        snapshot("save-menu")
        tap(5, 65)  # Down
        assert word(0x1CF0) == 10, "Down did not select Save and Quit"
        snapshot("save-menu-down")
        tap(4, 65)  # Up
        assert word(0x1CF0) == 9, "Up did not select Continue"
        tap(8, 65)
        assert ram[0x10] == 9, "Continue did not return to gameplay"
        tap(2, 85)
        tap(5, 65)
        tap(8, 320)
        assert ram[0x10] == 0, "Save and Quit did not restart the title sequence"
        advance(1300)
        tap(3, 120)
        assert (ram[0x10], ram[0x11]) == (1, 5), "File selection failed after Save and Quit"
        tap(8, 360)
        assert ram[0x10] != 4, "Saved file was treated as a new name slot"
        core.retro_unload_game()
    finally:
        core.retro_deinit()
    print("Snes9x passed: four intro scenes, save creation, Persian telepathy, scrolling, gameplay and save menu navigation.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core", type=Path)
    parser.add_argument("rom", type=Path)
    parser.add_argument("screenshots", type=Path)
    args = parser.parse_args()
    run_smoke(args.core, args.rom, args.screenshots)
