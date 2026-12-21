# Preview validation

## Redux

| Title | All four bottles |
|---|---|
| ![Persian title screen](redux/title-logo.png) | ![Twenty-fourth slot, golden bee](redux/redux-slot-24.png) |
| **Reopened after dialogue** | **Game over** |
| ![Lamp caption on a clean navy panel](redux/redux-reopen-1.png) | ![Life label remains visible at top left](redux/game-over-fa.png) |

Both Floating IPS installation paths produced the same 4 MiB ROM, CRC32
`72D4DCC0`, SHA-256 `1022fe34f8c0d8fea416379516dfaab723de6e7365db9d73e3200f19b8fc5bff`.
Rebuilding the standard and reduced-flash BPS files reproduced their previous bytes.

- Snes9x compared the visible pixels of all 24 item captions with their
  Persian tiles, checked an empty inventory, reopened the menu twice after
  the save dialogue and cycled through the four bottles with R. The full
  inventory was seeded in emulator RAM.
- The graphics test compared the entire title BG1 map in VRAM with the
  Persian stripe data and checked that the game-over transfer preserved
  the life and magic symbols.
- The three original SPC bank ranges were unchanged. With no external
  MSU-1 tracks, the English and Persian Redux builds produced identical
  stereo PCM over the first 1,160 frames in the same Snes9x core. The
  original USA release has different startup timing.
- These checks use scripted inputs and selected game states. Continuous
  play through the whole game, hardware and external MSU-1 audio remain untested.

### Player skins

Snes9x checked the file-select caption, player tiles and palette for each
built-in look, loaded a save with each selection and cycled in both directions.
Only the two preference bytes changed in SRAM. Rebooting with that SRAM
restored the selection. The browser importer ran in headless Chromium with
four local test inputs (ZSPR, SPR, IPS and BPS) derived from the provided
game and Redux graphics. Floating IPS applied its output and Snes9x
cycled through all nine entries. The four imports matched their source
player data. An unrelated byte in the test patches stayed unchanged.
These fixtures do not establish compatibility with specific third-party mods.

## Earlier standard builds

- Verified the user-supplied USA 1.0 source by size, CRC32 and SHA-1.
- Extracted 397 dialogue slots. Compared every decoded slot with the
  independent snesrev/zelda3 extractor.
- Checked image fit and preserved control bytes for the 77 enabled
  translations. Assembled a 2 MiB ROM and validated its header checksum.
- Reapplied the BPS with the project reader and Floating IPS. Both
  matched the assembled image byte-for-byte.
- Ran the Snes9x libretro core at revision
  `8dc2d19ce32e9037134c2a115b02432c861a17d9`. The smoke test
  verified live tile data for each of the four opening cutscenes and
  for Zelda's first telepathic message. Compared a partially drawn intro line
  with its completed bitmap to verify that the rightmost columns appear first. Controller input created a save
  file, dismissed and scrolled the Persian message, and reached gameplay
  and the following personalized dialogue. It walked outside, checked
  the Persian save-menu tiles, exercised both directions of navigation,
  chose Continue, then used Save and Quit and reselected the saved file.
  It also verified the Persian life label in VRAM.
- Checked the browser exporter against the Python exporter with the
  original ZIP, extracted SFC, and an SFC with a copier header. All
  outputs matched. A modified ROM was rejected. Clicked the download
  button in Chromium and compared the downloaded TXT byte-for-byte.
- The smoke tool writes screenshots to a local destination. The
  repository includes a preview of the new font rendering.
  [Preview](../assets/font/dialogue-preview.png)

The runtime name checks include entry, deletion, the six-character
limit, the initial/final forms in «باپ», lam–alef in «لاله», file
selection, copying a completed file, a legacy Latin save, save/reload,
and tile writes in the first personalized line.

The file menu checks cover Persian headings, slot copying, and rejecting
or confirming deletion of an emulator fixture slot. Other test slots
remain present. The Start-menu checks cover opening and closing the panel,
switching between bow and lamp, verifying the changed 2bpp item bitmap
in VRAM, and reopening the inventory after the save dialogue.

The submitted translation JSON contains all 397 IDs. A proposed
263-message build assembled and passed the BPS round trip. The preview
contains the prior 77 enabled messages while the submission is reviewed.
[Translation review](translation-review-fa.md)

## Expanded script

The 382-message build passed the Snes9x regression run. Two test-scene
fixtures exercised native dialogue controls: BCD value `$47` produced
the Persian digit tiles in left-to-right numeric order, and Down changed
the selected response in a translated two-option dialogue. Floating IPS
reproduced the built ROM byte-for-byte. The complete story and every
choice branch still need individual playthrough coverage.

## Title, map, HUD and ending

Snes9x rendered the Persian startup and title logos, the dungeon map labels and
floor numbers, and the 16 ending scenes. The ending fixture enters the native
ending from a clean title session and follows its transitions through the rolling
credits, the statistics and the final sprite. The map fixture starts from indoor
gameplay and checks both map headings, including the native stage-number lookup.
The HUD uses Persian glyphs for the main item and resource counters. The world
map is pictorial in the USA ROM and keeps its native icons and movement.

The ending loads scene glyphs alongside the native tileset while the screen is
blank. During the scroll, it uploads the next row's glyphs in short transfers on
frames between the native tilemap updates. The native statistics still compute
and display their counts. Floating IPS reproduced the built image byte for byte.

Hardware, a complete playthrough, every choice branch and every rare HUD state
still need individual verification.

## Readability update

The 4 MiB build adds a fixed Persian keyboard with 16-pixel-tall cells,
a separate control legend, two-row contextual names and a 16-pixel-tall
copyright strip. Its derived font separates Persian dots and the extra
stroke of gaf. The dialogue build fits every translated line at 11–15
pixels. Snes9x checks the name «گپ ژ» through the actual input path, including
its two tilemap rows, and still exercises lam–alef, legacy saves and copy/delete.

## Dialogue and interface update

Framed dialogue uses the game's original BG3 border and a solid navy
interior. The text uses the original white palette entry. One body font size
is used for the whole dialogue script. Dense lines can render slightly
narrower inside the original 168-pixel text area. The name-entry legend
draws controller buttons in separate outlines next to their Persian labels.

Pause-panel headings occupy two tile rows. Hand-drawn digit silhouettes
use the native counts for rupees, bombs, arrows and keys. The graphics
fixture checks those counts and the map and boomerang messages in lit and
dark indoor scenes. The original overworld and dungeon palette tables use
a restrained color grade. The build remains 4 MiB LoROM.

## Rare HUD states and death screen

The graphics run verifies the Persian digits and slash for half magic,
positive and negative floor indicators, and the Super Bomb countdown.
The death scene uses two rows of Persian sprite tiles and retains the
stock sweep and unfolding animation. Its right-aligned options use a
cursor on their right. The test enters the death module, checks the
loaded art, moves the cursor and continues without saving.

## Dialogue panels and stock audio

The Snes9x smoke test checks the border and uniform navy fill in lit and
dark rooms, including the lamp message, original white text, and the
background around the native save cursor.
The build verifies every original SPC upload stream byte for byte. Audio
captured over the first 1,160 Snes9x frames is identical in both builds
and the USA 1.0 ROM. Persian dialogue uses the native `$0C` character sound, and moving
around the name keyboard is silent as on the original screen.

## Early Start, item switching and menu graphics

The graphics suite exercises Start during the early title animation, L/R
item switching indoors and outdoors, the bird graphics flag in the inventory
and save menu, and the bunny palette with a blue tunic equipped on the dungeon
map. Both BPS files apply byte for byte with Floating IPS. Compared with the
standard ROM, the reduced-flash ROM changes seven effect bytes and the
checksum. During the title sword flash, Snes9x reports a fixed-color
intensity of 8 for the changed channels, down from 31 in the standard build.
