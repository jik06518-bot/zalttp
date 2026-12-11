# راهنمای ادامهٔ پچ فارسی زلدا

از شاخهٔ `main` مخزن `jik06518-bot/zalttp` و پوشهٔ `ALttP_Persian_Patch` ادامه بده. پچ آزمودهٔ هر نسخه در `dist/` همان شاخه ثبت می‌شود. ROM ورودی نسخهٔ SNES USA 1.0 بدون هدر با CRC32 برابر `777AAC2F` است. سازنده فایل ZIP و هدر ۵۱۲ بایتی را هم تشخیص می‌دهد. خروجی LoROM چهار مگابایتی در Snes9x آزموده شده است.

## ساخت و آزمون

با Python 3، Pillow دارای libraqm و Asar 1.91 از پوشهٔ پروژه اجرا کن.

```sh
python3 build.py /path/to/your-original-game.zip --asar /path/to/asar
python3 tools/smoke.py /path/to/snes9x_libretro.so build/test.sfc build/screenshots --graphics
flips --apply dist/ALttP_Persian_Dialogue_Preview.bps /path/to/original-headerless.sfc build/verified.sfc
cmp build/verified.sfc build/test.sfc
```

برای ساخت نسخهٔ کم‌چشمک، `--reduced-flashes` را به فرمان ساخت اضافه کن.
این نسخه پچ کامل خودش را در `dist/ALttP_Persian_Reduced_Flashes.bps` می‌سازد.

فقط پچ BPS، کد و مستندات را در GitHub ثبت کن. لینک دانلود مستقیم از `raw.githubusercontent.com` را با SHA کامل همان کامیت بساز و فایل دانلودشده را با پچ محلی مقایسه کن.

## محل تغییرات بعدی

- متن و شکست سطرها در `translation/dialogue.json` است. ترتیب فرمان‌ها را حفظ کن. `build.py` بدنهٔ گفت‌وگو را با اندازهٔ ثابت ۱۳ پیکسل می‌سازد. سطرهای بلند می‌توانند کمی باریک‌تر شوند.
- لبه و زمینهٔ شفاف کادر از خود بازی می‌آیند. `src/asm/dialogue.asm` دو صفحهٔ رنگ متن و سایه را که `build.py` می‌سازد به کاشی‌های BG3 منتقل می‌کند. پس از تغییر، گفت‌وگوی روشن و تاریک، اسکرول، گزینه‌ها و خاموش شدن کادر را بررسی کن.
- تیترهای منوی توقف در `tools/menus.py` و `src/asm/menus.asm`، رقم‌های HUD در `tools/screens.py` و رنگ‌های رابط و محیط در `tools/palettes.py` هستند.
- قلم پایه و قلم مشتق‌شده در `assets/font/` هستند. برای بازسازی فایل قلم از `python3 -m tools.screen_font` با FontTools استفاده کن.
- تغییرات مربوط به Start، ابزار Y، بارگذاری گرافیک منو و رنگ خرگوش در `src/asm/quality.asm` هستند. سه جلوهٔ کم‌چشمک در `build.py` تنظیم می‌شوند. [A Link to the Past Redux](https://github.com/ShadowOne333/A-Link-to-the-Past-Redux)

در مرحلهٔ بعد، گزینه‌ها و گفت‌وگوهای اختیاری را در مسیرهای واقعی بازی بازخوانی کن. یک بازی کامل و سخت‌افزار واقعی هنوز به آزمون نیاز دارند.
