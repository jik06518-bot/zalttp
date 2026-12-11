"""Build native BG3 stripes for the ending scenes and scrolling credits."""
import struct

from PIL import Image

from tools.screens import caption_mask, tiles_4bpp


SCENES = (
    ("بازگشت شاه", "قلعهٔ هایرول"),
    ("دانای وفادار", "نیایشگاه"),
    ("بازگشت ساساهالا", "روستای کاکاریکو"),
    ("کرکس‌ها فرمانروای بیابان‌اند", "کاخ بیابان"),
    ("قلدر دوستی پیدا می‌کند", "برج کوهستان"),
    ("عمویت بهبود می‌یابد", "خانهٔ تو"),
    ("باله‌های شنا برای فروش", "آبشار زورا"),
    ("جادوگر و شاگردش", "مغازهٔ جادو"),
    ("هیزم‌شکن‌های دوقلو", "کلبهٔ هیزم‌شکن‌ها"),
    ("پسرک دوباره اوکارینا می‌زند", "بیشهٔ تسخیرشده"),
    ("ونوس، ملکهٔ پری‌ها", "چاه آرزوها"),
    ("آهنگران کوتوله", "آهنگری"),
    ("پسرک حشره‌گیر", "روستای کاکاریکو"),
    ("پیرمرد گمشده", "کوه مرگ"),
    ("دزد جنگل", "جنگل گمشدگان"),
    ("و شمشیر استاد دوباره به خواب می‌رود", "برای همیشه"),
)

ATTRIBUTIONS = {
    0: "مدیر تولید اجرایی", 4: "هیروشی یامائوچی",
    14: "تهیه‌کننده", 18: "شیگرو میاموتو",
    28: "کارگردان", 32: "تاکاشی تزوکا",
    42: "نویسنده", 46: "کنسوکه تانابه",
    56: "دستیاران کارگردان", 60: "یاسوهیسا یامامورا", 64: "یوئیچی یامادا",
    74: "طراحان گرافیک صفحه", 76: "طراحان اشیا",
    80: "سوئیچیرو تومیتا", 84: "تاکایا ایمامورا",
    94: "طراحان پس‌زمینه", 98: "ماسانائو آریموتو", 102: "تسویوشی واتانابه",
    114: "مدیر برنامه‌نویسی", 118: "توشیهیکو ناکاگو",
    128: "برنامه‌نویس ارشد", 132: "یاسوناری سوئجیما",
    142: "برنامه‌نویس اشیا", 146: "کازوآکی موریتا",
    156: "برنامه‌نویسان", 160: "تاتسوئو نیشیاما", 164: "یوئیچی یاماموتو",
    168: "یوشیهیرو نوموتو", 172: "ایجی نوتو", 176: "ساتورو تاکاهاتا",
    180: "توشیو ایواواکی", 184: "شیگهیرو کاساماتسو", 188: "یاسوناری نیشیدا",
    200: "آهنگساز", 204: "کوجی کوندو",
    214: "هماهنگ‌کنندگان", 218: "کیزو کاتو", 222: "تاکائو شیمیزو",
    232: "تصویرگران آثار چاپی", 236: "یوئیچی کوتوبه", 240: "هیدکی فوجی",
    244: "یوشی‌آکی کوایزومی", 248: "یاسوهیرو ساکای", 252: "توموآکی کورومه",
    264: "نویسندگان متن انگلیسی", 268: "دنیل اوسن", 272: "هیرویوکی یامادا",
    282: "با سپاس ویژه از", 286: "نوبوئو اوکاجیما", 290: "یاسونوری تاکتانی",
    294: "کیوشی کودا", 298: "تاکامیتسو کوزوهارا", 302: "هیرونوبو کاکوئی",
    306: "شیگه‌کی یاماشیرو",
    322: "گزارش ماجراجویی",
}

LOCATIONS = {
    329: "قلعهٔ هایرول", 333: "سیاهچال قلعه", 337: "کاخ شرقی",
    341: "کاخ بیابان", 345: "برج کوهستان", 349: "۱. کاخ تاریکی",
    353: "۲. کاخ مرداب", 357: "۳. جنگل جمجمه‌ها", 361: "۴. شهر دزدان",
    365: "۵. کاخ یخ", 369: "۶. باتلاق اندوه", 373: "۷. صخرهٔ لاک‌پشت",
    377: "۸. برج گانون", 392: "مجموع دفعات بازی",
}


def stripe(address, data):
    return struct.pack(">HH", address, len(data) - 1) + data


def tile_words(first, count):
    return struct.pack(f"<{count}H", *(0x3C00 | slot for slot in range(first, first + count)))


def spans(mask, encode_tiles):
    width = mask.width // 8
    tiles = encode_tiles(mask, 100, shadow=False)
    for y in range(mask.height // 8):
        data = tiles[y * width * 16:(y + 1) * width * 16]
        visible = [x for x in range(width) if any(data[x * 16:(x + 1) * 16])]
        if visible:
            first, last = visible[0], visible[-1] + 1
            yield y, first, data[first * 16:last * 16]


def records(entries):
    """Store record offsets relative to the beginning of each table."""
    table = bytearray(len(entries) * 2)
    for index, entry in enumerate(entries):
        if entry:
            struct.pack_into("<H", table, index * 2, len(table))
            table.extend(entry)
    return bytes(table)


def scene_stripes(font, encode_tiles):
    entries = []
    for heading, location in SCENES:
        art = bytearray()
        rows = bytearray()
        for name, row, size in ((heading, 18, 15), (location, 23, 12)):
            mask = caption_mask(name, size, (192, 16), font)
            for y, col, tiles in spans(mask, encode_tiles):
                slot = 0x180 + len(art) // 16
                rows.extend(stripe(0x6000 + (row + y) * 32 + 4 + col,
                                   tile_words(slot, len(tiles) // 16)))
                art.extend(tiles)
        clear = bytes.fromhex("60 00 47 FE A9 3C")
        payload = clear + rows
        if len(payload) >= 0x100 or len(art) > 0x800:
            raise ValueError(f"Ending scene exceeds its transfer buffer: {heading}")
        entries.append(struct.pack("<HH", len(payload), len(art)) + art + payload)
    return records(entries)


def roll_stripes(font, encode_tiles):
    masks = {}
    for row, name in ATTRIBUTIONS.items():
        masks[row] = caption_mask(name, 15, (256, 16), font)
    for row, name in LOCATIONS.items():
        mask = Image.new("L", (256, 16))
        mask.paste(caption_mask(name, 13, (184, 16), font, align_right=True), (64, 0))
        masks[row] = mask
    header = Image.new("L", (256, 16))
    header.paste(caption_mask("مکان", 13, (184, 16), font, align_right=True), (64, 0))
    header.paste(caption_mask("دفعات", 13, (56, 16), font), (8, 0))
    masks[326] = header

    row_tiles = {}
    for row, mask in masks.items():
        for y, col, tiles in spans(mask, encode_tiles):
            if row + y in row_tiles:
                raise ValueError(f"Overlapping credits row {row + y}")
            row_tiles[row + y] = (col, tiles)

    active = []
    entries = [None] * 394
    for row, (column, tiles) in sorted(row_tiles.items()):
        count = len(tiles) // 16
        # Keep each row's tiles intact for its entire trip across the viewport.
        active = [(old_row, slot, end) for old_row, slot, end in active if row - old_row < 34]
        slot = 0x100
        for _, first, end in sorted(active, key=lambda span: span[1]):
            if first - slot >= count:
                break
            slot = end
        if slot + count > 0x200:
            raise ValueError(f"Credits tile pool exhausted at row {row}")
        active.append((row, slot, slot + count))
        gfx = stripe(0x7000 + slot * 8, tiles)
        mapping = stripe(column, tile_words(slot, count))
        entries[row] = struct.pack("<HH", len(gfx + mapping), len(gfx)) + gfx + mapping
    return records(entries[:120]), records(entries[120:])


def credit_warmup(first_table, font, encode_tiles):
    atlas = b"".join(encode_tiles(caption_mask(digit, 14, (8, 16), font), 100)
                     for digit in "۰۱۲۳۴۵۶۷۸۹")
    uploads = []
    for half, address in ((0, 0x7730), (16, 0x77B0)):
        tiles = b"".join(atlas[offset + half:offset + half + 16]
                         for offset in range(0, len(atlas), 32))
        uploads.append((address, tiles))
    first = struct.unpack_from("<H", first_table)[0]
    address, length = struct.unpack_from(">HH", first_table, first + 4)
    uploads.append((address, first_table[first + 8:first + 9 + length]))
    stripes = [stripe(address + offset // 2, data[offset:offset + 64])
               for address, data in uploads for offset in range(0, len(data), 64)]
    if len(stripes) > 14:
        raise ValueError("Initial credits graphics exceed the fade-in window")
    return records([struct.pack("<H", len(item)) + item for item in stripes] +
                   [None] * (14 - len(stripes)))


def end_art(font):
    mask = caption_mask("پایان", 20, (64, 16), font)
    image = Image.new("P", mask.size)
    image.paste(1, (0, 0), mask)
    return b"".join(tiles_4bpp(image))
