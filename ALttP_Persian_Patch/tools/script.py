"""Read the verified USA 1.0 script from the user's local ROM."""
import string

STARTS = (0xE0000, 0x75F40)  # $9C8000 and $8EDF40
MESSAGE_COUNT = 397
DICTIONARY = 0x74703  # $8EC703: start words and one end sentinel.
GLYPHS = [
    *string.ascii_uppercase, *string.ascii_lowercase, *string.digits,
    "!", "?", "-", ".", ",", "…", ">", "(", ")", "[Ankh]", "[Waves]",
    "[Snake]", "[LinkL]", "[LinkR]", '"', "[Up]", "[Down]", "[Left]",
    "[Right]", "'", "[1HeartL]", "[1HeartR]", "[2HeartL]", "[3HeartL]",
    "[3HeartR]", "[4HeartL]", "[4HeartR]", " ", "<", "[A]", "[B]", "[X]", "[Y]",
]
COMMAND_NAMES = (
    "NextPic", "Choose", "Item", "Name", "Window", "Number", "Position",
    "ScrollSpd", "Selchg", "Unused", "Choose3", "Choose2", "Scroll", "1",
    "2", "3", "Color", "Wait", "Sound", "Speed", "Mark", "Mark2", "Clear",
    "Waitkey",
)
ARGUMENTS = {0x6B, 0x6C, 0x6D, 0x6E, 0x77, 0x78, 0x79, 0x7A}


def iter_messages(rom):
    """Yield messages as lists of single-byte glyphs/dictionary codes or control pairs."""
    banks = iter(STARTS)
    address = next(banks)
    tokens = []
    count = 0
    while address < len(rom):
        opcode = rom[address]
        address += 1
        if opcode == 0x7F:
            yield tokens
            tokens = []
            count += 1
        elif opcode == 0x80:
            address = next(banks)
        elif opcode == 0xFF:
            if tokens or count != MESSAGE_COUNT:
                raise ValueError(f"Unexpected end of dialogue script at slot {count}")
            return
        elif opcode in ARGUMENTS:
            tokens.append(bytes((opcode, rom[address])))
            address += 1
        else:
            tokens.append(bytes((opcode,)))
    raise ValueError("No end marker in dialogue script")


def decode(rom, tokens):
    def dictionary(index):
        pointer = DICTIONARY + index * 2
        bounds = [int.from_bytes(rom[p:p + 2], "little") for p in (pointer, pointer + 2)]
        start, stop = (0x70000 + (value & 0x7FFF) for value in bounds)
        return "".join(GLYPHS[byte] for byte in rom[start:stop])

    chunks = []
    for token in tokens:
        opcode = token[0]
        if opcode < 0x67:
            chunks.append(GLYPHS[opcode])
        elif opcode < 0x7F:
            name = COMMAND_NAMES[opcode - 0x67]
            chunks.append(f"[{name} {token[1]:02}]" if len(token) == 2 else f"[{name}]")
        elif opcode >= 0x88:
            chunks.append(dictionary(opcode - 0x88))
        else:
            raise ValueError(f"Unknown text byte {opcode:02x}")
    return "".join(chunks)
