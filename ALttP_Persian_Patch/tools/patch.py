"""Small BPS writer and independent four-action reader."""
from struct import pack, unpack_from
from zlib import crc32


def number(value):
    encoded = bytearray()
    while value >= 128:
        encoded.append(value & 127)
        value = (value >> 7) - 1
    encoded.append(value | 128)
    return encoded


def create(source, target):
    patch = bytearray(b"BPS1")
    for value in (len(source), len(target), 0):
        patch.extend(number(value))
    literal_end = max(len(source), len(target.rstrip(b"\0")))
    start = 0
    while start < len(target):
        if start == literal_end:
            # One zero literal, then copy it repeatedly from the growing target.
            patch.extend(number(1))
            patch.append(0)
            count = len(target) - start - 1
            if count:
                patch.extend(number(((count - 1) << 2) | 3))
                patch.extend(number(start << 1))
            break
        matches = start < len(source) and source[start] == target[start]
        end = start + 1
        limit = len(source) if start < len(source) else literal_end
        limit = min(limit, len(target))
        while end < limit and (end < len(source) and source[end] == target[end]) == matches:
            end += 1
        patch.extend(number(((end - start - 1) << 2) | (not matches)))
        if not matches:
            patch.extend(target[start:end])
        start = end
    patch.extend(pack("<II", crc32(source), crc32(target)))
    patch.extend(pack("<I", crc32(patch)))
    return bytes(patch)


def apply(source, patch):
    if patch[:4] != b"BPS1" or len(patch) < 19:
        raise ValueError("Invalid BPS header")
    source_crc, target_crc, patch_crc = unpack_from("<III", patch, len(patch) - 12)
    if crc32(source) != source_crc or crc32(patch[:-4]) != patch_crc:
        raise ValueError("Invalid source or patch checksum")
    offset = 4
    limit = len(patch) - 12

    def read_number():
        nonlocal offset
        value = 0
        shift = 1
        while offset < limit:
            byte = patch[offset]
            offset += 1
            value += (byte & 127) * shift
            if byte & 128:
                return value
            shift <<= 7
            value += shift
        raise ValueError("Truncated BPS number")

    if read_number() != len(source):
        raise ValueError("Invalid source size")
    size = read_number()
    metadata_length = read_number()
    offset += metadata_length
    target = bytearray()
    source_relative = target_relative = 0
    while len(target) < size:
        command = read_number()
        action = command & 3
        length = (command >> 2) + 1
        if length > size - len(target):
            raise ValueError("BPS action exceeds target size")
        if action == 0:
            end = len(target) + length
            if end > len(source):
                raise ValueError("BPS source read exceeds source size")
            target.extend(source[len(target):end])
        elif action == 1:
            if offset + length > limit:
                raise ValueError("Truncated BPS literal")
            target.extend(patch[offset:offset + length])
            offset += length
        else:
            delta = read_number()
            change = -(delta >> 1) if delta & 1 else delta >> 1
            if action == 2:
                source_relative += change
                if not 0 <= source_relative <= len(source) - length:
                    raise ValueError("Invalid BPS source-copy offset")
                target.extend(source[source_relative:source_relative + length])
                source_relative += length
            else:
                target_relative += change
                if not 0 <= target_relative < len(target):
                    raise ValueError("Invalid BPS target-copy offset")
                for _ in range(length):
                    target.append(target[target_relative])
                    target_relative += 1
    if offset != limit or crc32(target) != target_crc:
        raise ValueError("Invalid target checksum or trailing data")
    return bytes(target)
