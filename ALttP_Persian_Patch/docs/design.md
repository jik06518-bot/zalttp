# Dialogue renderer design

This implementation shapes complete static Persian lines in logical
order using Pillow/libraqm and the bundled Vazirmatn font. Contextual
joining, ligatures, zero-width non-joiners, and the ordering of Latin
letters and Persian text are resolved before quantization to two
SNES bitplanes. The pixel font preview is rendered with the same code.
Each line is drawn as a right-aligned 168 × 16 bitmap in the existing
21-tile dialogue area.

Three guarded 65816 hooks select the new message records, bypass the
Latin word-wrap routine for those records, and draw the selected bitmap
directly into the game's 2bpp staging area. Nonzero text speed
reveals the pre-shaped line one 8-pixel column at a time from the right.
Speed zero draws the complete line in one call, which preserves the
save menu behavior. Reveal is spatial, so a mixed Latin or numeric run
is already shaped and ordered when drawn, but can span reveal frames.
The game retains its wait, scroll, sound, background and scene controls.
Build-time validation compares the translated command byte sequence
with the original for each modified message and rejects overflow.
Other message IDs go through the original entry points. The SNES
header size and checksum describe the expanded 2 MiB image.

Code and the lookup table live in new bank `$A0`; message blocks begin in
`$A1`. Each block fits in a single LoROM bank. Its first word points to
the translated command stream and the following words point to
line records. Each record stores the leftmost occupied column and only
the tile pairs to its right, including that column. The renderer clears
a reused row once, then copies the interleaved top/bottom tiles in reverse
column order. The loader uses the original direct-page pointer scratch at
`$04–$07`, and the custom renderer uses `$00–$09`. It reuses the
existing cursor at `$0724`, timing and row selection state. No persistent WRAM
or SRAM fields are allocated.

Runtime name shaping requires an additional 65816 rendering path.
The stock six-character entry and save path is active in this milestone.
The save menu uses stock choice navigation and reserves the left
cursor area in the new bitmap. Other choice layouts and dynamic
insertion need separate support. File-select, pause, title, map
and credits use additional rendering and graphics paths.

The life meter uses two new 2bpp tiles for «جان». The upload hook at
`$80E334` writes only these two BG3 tiles in VRAM after the stock 0x6B
transfer, then continues with the stock 0x69 upload.
