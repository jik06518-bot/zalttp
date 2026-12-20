# راهنمای ادامهٔ پچ فارسی زلدا

## نقطهٔ توقف توسعهٔ Redux

این نسخه آزمایشی است. برای نصب با Floating IPS فقط یک ردیف را انتخاب کن.

| ورودی بدون هدر | CRC32 ورودی | پچ داخل پوشهٔ dist |
|---|---|---|
| نسخهٔ اصلی آمریکا ۱٫۰ | `777AAC2F` | [فارسی همراه Redux](../dist/ALttP_Persian_Redux.bps) |
| نسخهٔ انگلیسی Redux مطابق پچ ارسالی | `F609EE73` | [فارسی‌ساز مخصوص Redux](../dist/ALttP_Persian_for_Redux.bps) |

هر دو مسیر در زمان ساخت به خروجی یکسان ۴ مگابایتی با CRC32 برابر `4EA80243` رسیدند. پچ‌ها را روی هم یا روی فارسی‌ساز قدیمی نصب نکن. نسخه‌های استاندارد و کم‌چشمک جدا مانده‌اند.

ورودی سازنده، ROM اصلی و فایل [Link to the Past Redux.bps از پروژهٔ ShadowOne333 و همکاران](https://github.com/ShadowOne333/A-Link-to-the-Past-Redux/tree/10d39d9f4454bb0d45a8ae720955f424d9f0c7ca) است. SHA256 پچ ارسالی `5bddeba25c012103d4e4720cda87079ac9948b1b14c54dd39733d24d1d28f547` است. افزونه‌های اختیاری جداگانه وارد نشده‌اند.

```sh
python3 build.py /path/to/usa.sfc --asar /path/to/asar --redux "/path/to/Link to the Past Redux.bps"
python3 tools/smoke.py /path/to/snes9x_libretro.so build/test.sfc build/redux-shots --graphics
flips --apply dist/ALttP_Persian_Redux.bps /path/to/usa.sfc build/from-usa.sfc
flips --apply dist/ALttP_Persian_for_Redux.bps /path/to/redux.sfc build/from-redux.sfc
cmp build/from-usa.sfc build/from-redux.sfc
cmp build/test.sfc build/from-usa.sfc
```

### وضعیت و ترتیب کار پس از اجازهٔ ادامه

- آزمون عمومی Snes9x روی خروجی `4EA80243` موفق بود. آغاز بازی، راست‌چین، ورود نام، گفت‌وگو، منوهای فایل و توقف، تعویض سریع ابزار، نقشهٔ سیاه‌چال، ذخیره و بارگذاری، صحنه‌های پایانی و تیتراژ را پوشش داد.
- در `build.py` بانک‌های نقشهٔ Redux از `$A1` تا `$A8` حفظ شده‌اند. گفت‌وگوها از `$A9` شروع می‌شوند. متن آویزهای خرد و قدرت با ترتیب Redux هماهنگ شده است.
- در `tools/menus.py` و `src/asm/menus.asm` عنوان «ابزار و تجهیزات»، آویزها، بلورها، رقم‌های زمان‌سنج و کادر دو ردیفی نام وسیله اضافه شده‌اند. در اجرای دستی Snes9x روی ساخت میانی، به جای نوار قرمز نام «کمان» روی سرمه‌ای دیده شد. نام بیل و اوکارینا هم جدا بود. نوار افقی جادو و «جان» در `hud.asm` و `screens.asm` تنظیم شده‌اند.
- نخست فرمان آزمون بالا را دوباره اجرا کن. آزمون خودکار جدید `verify_redux_inventory` بعد از شروع اجرای قبلی اضافه شد و هنوز اجرا نشده است. تطبیق تصویر هر ۲۴ جایگاه، چهار بطری، جابه‌جایی L و R، جداکنندهٔ زمان‌سنج و حالت بدون وسیله را بررسی کن. پس از یک گفت‌وگو چند بار منو را باز و بسته کن تا از بازنگشتن نوار قرمز مطمئن شوی.
- هر دو نصب را با فرمان‌های Floating IPS بالا مقایسه کن. پس از آن خروجی‌های عادی و کم‌چشمک را در پوشه‌ای موقت بازسازی و با فایل‌های قبلی مقایسه کن. هر ساخت، `build/test.sfc` را جایگزین می‌کند.
- بررسی باقی‌ماندهٔ نوشته‌های تصویری، بازی کامل با ذخیرهٔ تازه، سازگاری قابلیت‌های Redux و آزمون سخت‌افزار واقعی هنوز باز است. تأیید کامل همهٔ قابلیت‌ها را به بعد از این آزمون‌ها موکول کن.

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
