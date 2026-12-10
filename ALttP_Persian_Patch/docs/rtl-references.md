# RTL references

- [Super Metroid Arabic](https://github.com/salman-0x/super-metroid-arabic/tree/089c483)
  uses tile-based Arabic messages and implements shaping in a separate
  Python module. It also documents why file select, pause, and intro
  require separate hooks on SNES. Its tile indices and DMA routines
  are specific to Super Metroid. Its Arabic normalizer discards ZWNJ,
  which is significant in Persian words such as «می‌رود».
- [Arabic GBA glyph pipeline](https://github.com/gn754061-design/arabic-gba-glyphs/tree/41f6643)
  separates contextual shaping, glyph widths and graphics generation.
  Its serialized glyph IDs and packed tile data are for the GBA.
- [libraqm](https://github.com/HOST-Oman/libraqm) is the upstream
  shaping and BiDi integration used here through Pillow. The project
  uses its installed implementation with the Vazirmatn face so lexical
  ZWNJ, ligatures and embedded LTR runs are handled together.

The build creates game-specific 2bpp columns from the shaped line.
The 65816 code reuses the original game's row selection, scroll and
speed controls. No game-specific code, font graphics, or text was copied
from the other localization patches.
