"""Write a plain-text handoff of untranslated dialogue without exporting to Git."""
import argparse
import json
from pathlib import Path
import re

from build import ROOT, load_rom
from tools.script import decode, iter_messages


HEADER = """راهنمای ترجمهٔ بازی The Legend of Zelda: A Link to the Past

این فایل از نسخهٔ USA 1.0 استخراج شده است. هر سطر پس از راهنما یک شناسهٔ عددی، یک تب و متن انگلیسی دارد.
ترجمهٔ روان فارسی بده. برای گزینه‌ها، تابلوها و پیام‌های سیستمی کوتاه و روشن بنویس. لحن گوینده، شوخی، قیمت، تعداد، جهت و راهنمای کنترل را حفظ کن.
شناسهٔ هر پیام را عوض نکن. کدهایی مثل [2]، [3]، [Scroll]، [Waitkey]، [Speed 03] و [Choose2] را با ترتیب و عددهای اصلی حفظ کن. [Name] و [Number 00] جای‌نگهدار پویا هستند.
برای کلیدها و جهت‌های نمادی مثل [A]، [X] و [Left] همان نشانگرها را حفظ کن. بین آن‌ها ترجمهٔ طبیعی بنویس. ترتیب حروف فارسی را دستی معکوس نکن.
بودجهٔ هر سطر در بازی ۱۶۸ پیکسل است. ترجمه را کوتاه بنویس و شکست سطر اضافی به فرمان‌های بازی اضافه نکن. اگر ترجمه جا نمی‌شود، در notes توضیح بده. بهتر است هر بار یک بخش را ترجمه کنی.
نتیجه را در JSON معتبر به شکل {"ID":{"fa":"متن فارسی با همان فرمان‌ها","notes":"اختیاری"}} تحویل بده. مثال ساختاری با ID فرضی: {"999":{"fa":"چراغ را بردار.[2]راه تاریک است.[Waitkey]","notes":""}}
از ک و ی فارسی، نیم‌فاصله و ارقام فارسی استفاده کن، به‌جز اعداد داخل فرمان‌های بازی. املای نام‌ها از واژه‌نامهٔ زیر پیروی کند.

"""


SCOPE = "این استخراج مربوط به سامانهٔ گفت‌وگو است. نوشته‌های گرافیکی منو، عنوان، HUD و تیتراژ در آن نیامده‌اند."


def write_pack(rom_path, output):
    rom = load_rom(rom_path)
    translated = json.loads((ROOT / "translation/dialogue.json").read_text(encoding="utf-8"))
    glossary = (ROOT / "translation/glossary.md").read_text(encoding="utf-8")
    rows = []
    internal = []
    for index, tokens in enumerate(iter_messages(rom)):
        if str(index) in translated:
            continue
        text = decode(rom, tokens).rstrip()
        if re.search(r"[A-Za-z0-9]", re.sub(r"\[[^]]*\]", "", text)):
            rows.append((index, text))
        else:
            internal.append(index)

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as file:
        file.write(HEADER)
        file.write(glossary)
        file.write(f"\nتعداد پیام‌های این فایل: {len(rows)}\n")
        file.write(SCOPE + "\n")
        for index, (message_id, text) in enumerate(rows):
            if index % 25 == 0:
                file.write(f"\n--- بخش {index // 25 + 1} ---\n")
            file.write(f"{message_id}\t{text}\n")
    print(f"{len(rows)} untranslated text records; {len(internal)} non-prose records excluded.")
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write_pack(args.rom, args.output)
