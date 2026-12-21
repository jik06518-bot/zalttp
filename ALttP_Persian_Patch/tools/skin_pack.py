"""Extract only player graphics and the two Zelda sheets from known inputs."""
from zlib import crc32


# CRC32 of the unpacked IPS files and Parallel Worlds ROM, independent of filenames.
SOURCES = {
    0xD4E4336C: "لینک مینیش",
    0x803A1253: "زلدای مینیش",
    0x4690D6C4: "طرح اصلی",
    0xDDD61CBE: "دنیای موازی",
    0x17F885F7: "طلایی",
    0x07682495: "قهوه‌ای",
    0x3D78E731: "مسی",
    0xC3BDC058: "رنگ تازه",
}


# Fixed order keeps saved selections stable across builds and file renames.
FULL_SKINS = {
    0xD8D8F28A: "قهرمان بیداری",
    0x94D23BF2: "طرح نو",
    0xBAC888E0: "نفس وحش",
    0x67779A56: "ایزد خشم",
    0x70356A27: "لینک تاریک",
}


def full_skin_specs(directory):
    files = {}
    for path in directory.rglob("*"):
        if path.suffix.lower() == ".zspr" and path.is_file() and path.stat().st_size < 65536:
            files[crc32(path.read_bytes())] = path
    missing = [name for key, name in FULL_SKINS.items() if key not in files]
    if missing:
        raise ValueError("Missing or changed ZSPR: " + ", ".join(missing))
    return [f"{name}={files[key]}" for key, name in FULL_SKINS.items()]


def read_ips(clean, data):
    # These specific hacks include 2 MiB expansions and unrelated changes.
    # Decode into a temporary image and never copy code or whole banks out.
    rom = bytearray(clean.ljust(0x200000, b"\0"))
    if not data.startswith(b"PATCH"):
        raise ValueError("Expected an IPS file")
    pos = 5
    while data[pos:pos + 3] != b"EOF":
        if pos + 5 > len(data):
            raise ValueError("Truncated IPS record")
        offset = int.from_bytes(data[pos:pos + 3], "big")
        length = int.from_bytes(data[pos + 3:pos + 5], "big")
        pos += 5
        if length:
            chunk = data[pos:pos + length]
            pos += length
        else:
            length = int.from_bytes(data[pos:pos + 2], "big")
            chunk = data[pos + 2:pos + 3] * length
            pos += 3
        if not length or len(chunk) != length or offset + length > len(rom):
            raise ValueError("Invalid IPS payload")
        rom[offset:offset + length] = chunk
    return bytes(rom)


def install_zelda(target, art):
    # Only the two compressed NPC sheets and the five changed palette
    # entries. Keep Redux's other sprites, map layout and FastROM hooks.
    for index, start, length, address in (
        (0x55, 0xBE576, 1266, 0xCCA000),
        (0x64, 0xC1D43, 625, 0xCCA600),
    ):
        data = art[start:start + length]
        if data[-1] != 0xFF:
            raise ValueError("Invalid Zelda sheet")
        dest = ((address >> 16) & 127) * 32768 + (address & 0x7FFF)
        target[dest:dest + length] = data
        for table, shift in ((0x4FF3, 16), (0x50D2, 8), (0x51B1, 0)):
            target[table + index] = (address >> shift) & 255
    for pos in (0xDD274, 0xDD276, 0xDD278, 0xDD27C, 0xDD27E):
        target[pos:pos + 2] = art[pos:pos + 2]


def load_pack(directory, clean, target):
    files = {}
    for path in directory.rglob("*"):
        if path.suffix.lower() not in (".ips", ".sfc", ".smc") or path.stat().st_size > 0x200200:
            continue
        data = path.read_bytes()
        if len(data) == 0x200200:
            data = data[512:]
        key = crc32(data)
        if key in SOURCES:
            files[key] = data
    missing = [f"{i:08X}" for i in SOURCES if i not in files]
    if missing:
        raise ValueError("Missing skin pack inputs (CRC32): " + ", ".join(missing))
    for key, label in SOURCES.items():
        image = files[key] if key == 0xDDD61CBE else read_ips(clean, files[key])
        if key == 0x4690D6C4:
            install_zelda(target, image)
        yield label, image
