# راهنمای ادامهٔ پچ فارسی زلدا

**[دانلود پچ کامل فارسی Redux با ۱۹ ظاهر](https://raw.githubusercontent.com/jik06518-bot/zalttp/main/ALttP_Persian_Patch/dist/ALttP_Persian_Full.bps)** · [راهنمای نصب و تصاویر شبیه‌ساز](full-fa.md)

فقط روی رام اصلی آمریکا با CRC32 برابر `777AAC2F` نصب کن. برای چیت‌ها پیش از شروع بازی **X** و داخل بازی **Start** سپس **X** را بزن. با **L / R** بین صفحه‌های ابزار، چیت، ظاهر و راهنما جابه‌جا شو. چیت‌ها در شروع خاموش‌اند.

## بایگانی راهنمای نسخهٔ قبلی Redux

این نسخه آزمایشی است. برای نصب با Floating IPS فقط یک ردیف را انتخاب کن.

| ورودی بدون هدر | CRC32 ورودی | پچ داخل پوشهٔ dist |
|---|---|---|
| نسخهٔ اصلی آمریکا ۱٫۰ | `777AAC2F` | [فارسی همراه Redux](../dist/ALttP_Persian_Redux.bps) |
| نسخهٔ انگلیسی Redux مطابق پچ ارسالی | `F609EE73` | [فارسی‌ساز مخصوص Redux](../dist/ALttP_Persian_for_Redux.bps) |

هر دو مسیر در زمان ساخت به خروجی یکسان ۴ مگابایتی با CRC32 برابر `72D4DCC0` رسیدند. پچ‌ها را روی هم یا روی فارسی‌ساز قدیمی نصب نکن. نسخه‌های استاندارد و کم‌چشمک جدا مانده‌اند.

ورودی سازنده، ROM اصلی و فایل [Link to the Past Redux.bps از پروژهٔ ShadowOne333 و همکاران](https://github.com/ShadowOne333/A-Link-to-the-Past-Redux/tree/10d39d9f4454bb0d45a8ae720955f424d9f0c7ca) است. SHA256 پچ ارسالی `5bddeba25c012103d4e4720cda87079ac9948b1b14c54dd39733d24d1d28f547` است. افزونه‌های اختیاری جداگانه وارد نشده‌اند.

```sh
python3 build.py /path/to/usa.sfc --asar /path/to/asar --redux "/path/to/Link to the Past Redux.bps"
python3 tools/smoke.py /path/to/snes9x_libretro.so build/test.sfc build/redux-shots --graphics
flips --apply dist/ALttP_Persian_Redux.bps /path/to/usa.sfc build/from-usa.sfc
flips --apply dist/ALttP_Persian_for_Redux.bps /path/to/redux.sfc build/from-redux.sfc
cmp build/from-usa.sfc build/from-redux.sfc
cmp build/test.sfc build/from-usa.sfc
```

برای مقایسهٔ صدای شروع بازی، از یک هستهٔ Snes9x در دو اجرای جداگانه و بدون بستهٔ موسیقی خارجی استفاده کن.

```sh
python3 tools/smoke.py /path/to/snes9x_libretro.so /path/to/redux.sfc build/audio-en --startup-pcm
python3 tools/smoke.py /path/to/snes9x_libretro.so build/test.sfc build/audio-fa --startup-pcm
cmp build/audio-en/startup.pcm build/audio-fa/startup.pcm
```

### وضعیت فعلی

- [تصاویر شبیه‌ساز و گزارش آزمون](test-report.md#redux) مربوط به خروجی `72D4DCC0` است. هر دو نصب را با Floating IPS مقایسه کردیم. نسخه‌های استاندارد و کم‌چشمک بعد از بازسازی با فایل‌های پیشین یکسان ماندند.
- نوشتهٔ انگلیسی باقیمانده روی عنوان از لایهٔ جداگانهٔ Redux می‌آمد. `tools/screens.py` حالا هم سطرهای معمولی عنوان و هم نقشهٔ ۳۲ در ۳۲ آن را می‌سازد. در بانک‌های `$A1` تا `$A8` فقط همین نقشه در `$A1:8004` تغییر می‌کند. گفت‌وگوها از `$A9` شروع می‌شوند.
- کادر سرمه‌ای نام ابزار، ۲۴ جایگاه، چهار بطری، بیل، اوکارینا، زمان‌سنج، باز کردن منوی خالی و بازگشت از گفت‌وگو در Snes9x آزموده شدند. برای هر جایگاه، پیکسل‌های واقعی کادر با طرح فارسی مقایسه می‌شوند. متن‌ها در `tools/menus.py` و چیدمان در `src/asm/menus.asm` است.
- در `src/asm/hud.asm` انتقال گرافیک هنگام باخت، چهار کاشی آخر نوار وضعیت را حفظ می‌کند. در `dialogue.asm` انتخاب بانک FastROM برای فراخوانی‌های گرافیکی، تأخیر شروع موسیقی نسبت به Redux انگلیسی را رفع کرد. صدای ۱۱۶۰ فریم اول در دو نسخهٔ Redux بدون MSU-1 یکسان بود.

### مرحلهٔ بعد

۱. از یک ذخیرهٔ تازه، گرفتن بیل و اوکارینا، پر و خالی کردن بطری‌ها و بازگشت از نقشه به بازی را به ترتیب طبیعی بازی بررسی کن. آزمون فعلی برای پوشش همهٔ وسایل، محتویات کیف را در حافظهٔ شبیه‌ساز می‌گذارد.
۲. کاخ یخی، چهارراه‌های تغییرکردهٔ Redux، مسیر پایان بازی و متن‌های اختیاری را با بازی پیوسته بازبینی کن. پخش صحنه‌های پایانی از طریق آزمون مستقل انجام شده است.
۳. آزمون کنسول واقعی و بستهٔ خارجی MSU-1 هنوز انجام نشده‌اند. پس از هر تغییر، ابتدا آزمون‌های بالا را اجرا کن و پیش از ساخت نسخهٔ دیگر از `build/test.sfc` محلی نسخه بگیر، چون هر ساخت آن را جایگزین می‌کند.

## نسخهٔ استاندارد و کم‌چشمک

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
- لبهٔ کادر از خود بازی می‌آید. `src/asm/dialogue.asm` قلم فارسی و نشانگر اصلی گزینه‌ها را روی پس‌زمینهٔ سرمه‌ای کاشی‌های BG3 رسم می‌کند. پس از تغییر، گفت‌وگوی روشن و تاریک، اسکرول، گزینه‌ها و خاموش شدن کادر را بررسی کن.
- تیترهای منوی توقف در `tools/menus.py` و `src/asm/menus.asm`، رقم‌های HUD در `tools/screens.py` و رنگ‌های رابط و محیط در `tools/palettes.py` هستند.
- قلم پایه و قلم مشتق‌شده در `assets/font/` هستند. برای بازسازی فایل قلم از `python3 -m tools.screen_font` با FontTools استفاده کن.
- تغییرات مربوط به Start، ابزار Y، بارگذاری گرافیک منو و رنگ خرگوش در `src/asm/quality.asm` هستند. سه جلوهٔ کم‌چشمک در `build.py` تنظیم می‌شوند. [A Link to the Past Redux](https://github.com/ShadowOne333/A-Link-to-the-Past-Redux)

در مرحلهٔ بعد، گزینه‌ها و گفت‌وگوهای اختیاری را در مسیرهای واقعی بازی بازخوانی کن. یک بازی کامل و سخت‌افزار واقعی هنوز به آزمون نیاز دارند.
