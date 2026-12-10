# پیش‌نمایش فارسی افسانهٔ زلدا برای SNES

این پچ آزمایشی مقدمهٔ داستانی، نخستین پیام‌های ذهنی زلدا و چند متن
دیگر را فارسی می‌کند. این نسخه ۷۵ رکورد گفت‌وگو، گزینه‌های
«ادامهٔ بازی / ذخیره و خروج» و نوشتهٔ «جان» را فارسی می‌کند.
بقیهٔ گفت‌وگوها، بیشتر منوها و ورود نام فارسی هنوز کامل نشده‌اند.

فایل BPS را با Floating IPS روی ROM بدون هدر کپی‌کننده اعمال کنید.
اگر ROM داخل ZIP است، قبل از اعمال پچ آن را استخراج کنید. دستور
ساخت زیر ZIP و هدر ۵۱۲ بایتی را هم تشخیص می‌دهد. خروجی موقت ROM و
فایل کامل استخراج‌شدهٔ متن فقط در پوشهٔ محلی `build/` ساخته می‌شوند.
برای ویرایش فارسی، `translation/dialogue.json` را تغییر دهید و
کدهای داخل کروشه را حفظ کنید.

اگر دانلود فایل متن در چت باز نمی‌شود، ابزار استخراج را دانلود و
از ZIP خارج کنید. فایل HTML را در مرورگر باز کنید و ROM یا ZIP بازی
را انتخاب کنید. دکمهٔ «دانلود فایل TXT» همان بستهٔ ترجمه را روی دستگاه
خودتان می‌سازد.

[دانلود ابزار استخراج متن](dist/ALttP_Text_Extractor.zip) ·
[دانلود پچ آزمایشی](dist/ALttP_Persian_Dialogue_Preview.bps) ·
[نمونهٔ فونت پیکسلی](assets/font/dialogue-preview.png)

## English

An experimental, incomplete Persian patch for the SNES USA 1.0 release.
The BPS is for the headerless 1 MiB ROM (CRC32 `777AAC2F`, SHA-1
`6d4f10a8b10e10dbe624cb23cf03b88bb8252973`). Supply your own game
image. This project ships the patch and rebuild tools without distributing
the game image or the extracted English script.

From this directory, with Python 3, Asar 1.91 and Pillow built with
libraqm:

```sh
python3 build.py /path/to/your-game.zip
python3 -m tools.extract /path/to/your-game.zip
python3 -m tools.translation_pack /path/to/your-game.zip build/to-translate.txt
python3 tools/smoke.py /path/to/snes9x_libretro.so build/test.sfc build/screenshots
```

The build produces a local test image and checks the BPS by applying it
back to the verified source. For matching rasterization, the reference
build used Pillow 13.0.0, libraqm 0.11.0. Translation responses from the text handoff can be checked with
`python3 -m tools.import_translation /path/to/your-game.zip response.json`.
The tool writes a proposed merge and a review report under `build/`.
The optional TSV export includes
all 397 source entries for editing and reviewing offline; only Persian
lines and control tokens are stored in the repository.

The renderer shapes each authored line into a connected right-aligned
bitmap at build time. Player-name entry and display use the original
game behavior in this milestone. See [design](docs/design.md) and
[test report](docs/test-report.md).
