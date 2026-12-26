# RetroGameFA • Graphics database

The [manifest](../ASSET_MANIFEST.json) contains 500 unique file hashes from 852 records including mirrors and generated patches. 351 distinct ZSPR files yield 350 unique sheet and palette combinations. Only 22 characters are installed. The [local gallery](gallery.html) filters the player catalog by name and author. Open the HTML from the downloaded project to see the palette strips.

## Appearance choices

IDs start at 0. The first entry in each row follows the default behavior. A single optional profile under [patches/modular](../patches/modular) initializes a nonzero value on a new SRAM file. Character IDs follow the gallery.

|Builder key|بخش|انتخاب‌ها به ترتیب شماره|
|---|---|---|
|sword|شمشیر|خودکار، جنگجو، استاد، آبدیده، طلایی، یخ، آتش، سایه|
|shield|سپر|خودکار، جنگجو، آتش، آینه، سلطنتی، زمرد، خورشید، شب|
|clothing|لباس|خودکار، سبز، آبی، قرمز، مشکی، سفید، طلایی، بنفش|
|hud|رابط بازی|اصلی، یاقوت، زمرد، ارغوان، شب|
|equipment|رنگ ابزار|اصلی، مسی، قطبی، بهاری، کهربا|
|world|رنگ محیط|اصلی، سپیده، غروب، مهتاب، جنگل، کلاسیک|
|sprites|شخصیت‌های جهان|اصلی، آفتاب، زمستان، کهربا، زمرد|
|menu|رنگ منو|اصلی، سلطنتی، بنفش، جنگل، زغالی|
|effects|جلوه‌ها|اصلی، شعله، یخ، ارغوان، زمرد|

## Installed characters

|ID and portrait|ID and portrait|
|---|---|
|0 · ریداکس <br> ![Slot 0](../assets/previews/skin-0.png)|1 · کلاسیک <br> ![Slot 1](../assets/previews/skin-1.png)|
|2 · فیروزه‌ای <br> ![Slot 2](../assets/previews/skin-2.png)|3 · آتشی <br> ![Slot 3](../assets/previews/skin-3.png)|
|4 · شب <br> ![Slot 4](../assets/previews/skin-4.png)|5 · لینک مینیش <br> ![Slot 5](../assets/previews/skin-5.png)|
|6 · زلدای مینیش <br> ![Slot 6](../assets/previews/skin-6.png)|7 · طرح اصلی <br> ![Slot 7](../assets/previews/skin-7.png)|
|8 · دنیای موازی <br> ![Slot 8](../assets/previews/skin-8.png)|9 · طلایی <br> ![Slot 9](../assets/previews/skin-9.png)|
|10 · قهوه‌ای <br> ![Slot 10](../assets/previews/skin-10.png)|11 · مسی <br> ![Slot 11](../assets/previews/skin-11.png)|
|12 · رنگ تازه <br> ![Slot 12](../assets/previews/skin-12.png)|13 · قهرمان بیداری <br> ![Slot 13](../assets/previews/skin-13.png)|
|14 · طرح نو <br> ![Slot 14](../assets/previews/skin-14.png)|15 · نفس وحش <br> ![Slot 15](../assets/previews/skin-15.png)|
|16 · ایزد خشم <br> ![Slot 16](../assets/previews/skin-16.png)|17 · لینک تاریک <br> ![Slot 17](../assets/previews/skin-17.png)|
|18 · نغمهٔ باد <br> ![Slot 18](../assets/previews/skin-18.png)|19 · آدمک <br> ![Slot 19](../assets/previews/skin-19.png)|
|20 · باب <br> ![Slot 20](../assets/previews/skin-20.png)|21 · سواچی <br> ![Slot 21](../assets/previews/skin-21.png)|

## All ten panels

|Appearance|Appearance|
|---|---|
|![Panel 0](../assets/previews/appearance-0.png)|![Panel 1](../assets/previews/appearance-1.png)|
|![Panel 2](../assets/previews/appearance-2.png)|![Panel 3](../assets/previews/appearance-3.png)|
|![Panel 4](../assets/previews/appearance-4.png)|![Panel 5](../assets/previews/appearance-5.png)|
|![Panel 6](../assets/previews/appearance-6.png)|![Panel 7](../assets/previews/appearance-7.png)|
|![Panel 8](../assets/previews/appearance-8.png)|![Panel 9](../assets/previews/appearance-9.png)|

## Test views

|Inventory color|Selected player in a sword swing|
|---|---|
|![Pause](../assets/previews/appearance-inventory.png)|![Sword](../assets/previews/appearance-swing.png)|
|**Restored session**|**Dashboard**|
|![Session](../assets/previews/appearance-reload.png)|![Menu](../assets/previews/appearance-themed.png)|

## Research and limitations

NES Link, GBC Link, Hyrule Knight, several Princess Zelda sheets, Ganondorf, Wolf Link and multiple crossovers were found as catalog records. No verified exact Ocarina of Time, Young/Adult, Majora's Mask standard Link, human Twilight Princess Link, Skyward Sword Link, Tears of the Kingdom Link or Sheik sheet was identified by those names in this snapshot. Fierce Deity is its own entry. The earlier Wind design is a supplied model adaptation. Similar filenames do not prove identity or animation completeness.

SpriteSomething includes editor icons for four swords, three shields and equipment reference PNGs. Those icons are not complete, independently importable weapon sheets. No external, fully validated Kokiri, Razor, Gilded, Biggoron, Ancient, Fierce Deity, Four Sword or Hylian/Deku animation set was merged. The expansion uses original 3bpp shapes and newly designed color variants. The item option changes shared palette accents, not individual art for every tool, pickup or its world sprite.

## Reproduction

Run from ALttP_Persian_Patch. Python 3.12 is sufficient for the offline composer. A new output path is required. Use a leading zero only in filenames, not in command-line preset numbers. This example makes one BPS targeting the clean USA input.

```sh
python tools/patch_builder/ultimate.py usa.sfc build/my-ultimate.bps
python tools/patch_builder/ultimate.py usa.sfc build/my-preset.bps --set character=19 --set sword=5 --set shield=4 --set clothing=7 --set menu=1
python tools/validators/release.py usa.sfc
```

For custom character imports install Pillow with libraqm support and keep the repository fonts. Supply original or authorized player sheets in ZSPR v1 or raw SPR format. Only slots 19, 20 and 21 can be replaced. Reload the output ROM from its title screen. Use the same unmodified Ultimate source for each new combination, never chain profiles. The importer rebuilds the file caption, portrait, costume colors and graphics for the requested slots. The importer rejects static tile mismatches.

```sh
python tools/patch_builder/custom.py ultimate.sfc build/my-characters.bps --slot '19=نمونه=input/characters/mine.zspr'
```

For the full assembly path the previous input set is still required. See [the build notes](../docs/full-fa.md#ساخت-و-آزمون) for the inputs. At this revision the full builder writes Ultimate. Pass a separate output directory to keep the previous distribution intact. The three extension files are already included.

```sh
python build.py usa.sfc --asar /path/to/asar --redux redux.bps --skin-pack input/pack --full-skins input/zspr --output build/assembled
python tools/patch_builder/ultimate.py full.sfc build/upgrade.bps --release build/test.sfc
```

## Collection

Use a new cache outside the repository. Git checkouts are pinned in tools/downloaders/repositories.json. The page probe uses HTTPS, follows public redirects and logs failures. The extractor reads files as data, hashes and groups duplicates, retains extracted sheets locally and compares candidate patches in memory. Its private pack argument points to the extracted user-provided IPS/BPS files. It writes the manifest and compressed interval index. Archive pages, inaccessible forums, unrelated artwork and unverified mirrors are not a complete crawl. No game image is fetched.

```sh
python tools/downloaders/probe.py ../cache/pages
python tools/downloaders/report.py ../cache/pages/pages.json
python tools/downloaders/collect.py ../cache
python tools/extractors/catalog.py ../cache usa.sfc full.sfc ultimate.sfc input/pack
python tools/converters/gallery.py
```
