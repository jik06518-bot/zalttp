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
existing cursor at `$0724`, timing and row selection state. The renderer uses transient WRAM for shaped names (see below).

## Player names

Persian logical character IDs are stored in the stock six-word name field,
in the unused range `$0100–$0120`. Save-slot checksums, saves, and copy
operations remain native. Existing Latin saves use the original file-menu
renderer and are read in left-to-right order in Persian dialogue.

The editor reuses the SNES carousel controller and stripe uploader.
It displays four rows of eight Persian keys and reserves the cursor above
the glyphs. A inserts, B deletes, X inserts a space, and Start submits.
The runtime routine selects presentation glyphs with previous/next
joining classes. Lam–alef consumes two logical characters and one
display tile. The same routine feeds entry preview, file selection,
copy and erase screens, and translated dialogue.

The file-menu atlas occupies BG3 tiles `$160–$1F4`, uploaded while the
screen is blanked. A separate ROM atlas holds the dialogue versions.
Shaped IDs and their length use transient WRAM `$7F11E0–$7F11ED`, below
the stock command buffer at `$7F1200`. Dialogue accepts one `[Name]`
per visible line. The line record stores a name field up to six tiles
wide. The suffix shifts toward the actual name at runtime, removing
unused name width. Legacy English messages insert a Latin approximation
for names entered with Persian letters.

The save menu uses stock choice navigation and reserves the left
cursor area in the new bitmap. Choice commands keep the stock handlers and their separate cursor messages.
A left gutter reserves space for the stock cursor overlays. Number tokens
reserve tiles within shaped lines and read the native packed BCD fields. Pause, title, map and credits use additional
rendering and graphics paths.

The life meter uses two new 2bpp tiles for «جان». The upload hook at
`$80E334` writes only these two BG3 tiles in VRAM after the stock 0x6B
transfer, then continues with the stock 0x69 upload.


## File and inventory menus

The four file-menu screens use the native stripe tilemaps. Their labels
are right-aligned in the original text boxes. The atlas is uploaded to
an unused file-screen map after the original forced-blank clear.
Persian digit graphics occupy the original three top/bottom slot pairs,
which also serve the copy and erase selectors.

The Start inventory uploads its small static text atlas at the first
menu NMI. The following frame uploads the populated tilemap before the
panel scrolls into view. Item tables select a 16-tile bitmap through a
temporary marker in the WRAM tilemap. The NMI replaces the marker with a
tile index and uploads the selected item graphic before the map DMA.
Item bitmaps are stored in the dedicated LoROM bank `$BF`. Inventory
graphics are uploaded again when the menu reopens after dialogue.
