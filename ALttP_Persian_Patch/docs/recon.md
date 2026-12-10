# ROM and dialogue reconnaissance

The supplied ZIP contains one headerless USA ROM of 1,048,576 bytes. The
internal revision byte is zero (1.0). CRC32 is `777aac2f`, SHA-1 is
`6d4f10a8b10e10dbe624cb23cf03b88bb8252973`. Header location is PC `0x7FC0`.
Use LoROM mapping for SNES bus addresses.

The dialogue stream starts at `$9C8000`; opcode `$80` switches to
`$8EDF40`. It contains 397 message slots (zero-based IDs 0–396),
including empty/control-only slots. `$7F` ends a message and `$FF`
ends the table. Codes below `$67` denote glyphs, `$67–$7E` denote
commands, and `$88–$FE` expand dictionary entries. Wait, position,
speed, sound, number, window and color can carry a byte argument.
The startup scan builds 24-bit message pointers at `$7F71C0`.

ROM-verified entry points:

| Address | Purpose |
| --- | --- |
| `$8EC4E2` | Load, expand, and preprocess the selected message (ID at `$1CF0`) |
| `$8EC984` | Adjust Latin word wrapping and dispatch the current token |
| `$8ECAB8` | Render one Latin glyph, update typewriter timing |
| `$8ECB5E` | Merge VWF glyph into 2bpp text graphics |
| `$8ECFE2` | Scroll graphics vertically and reset the cursor for the last line |

The expanded command stream lives at `$7F1200`. The 2bpp staging buffer
at `$7F0000` contains 21 tiles per row, six tile rows, for three
168 × 16 px dialogue lines. The line selector at `$0722` holds
0, 2 or 4. File names use six stored character slots and follow
separate file-select, editing, and dialogue insertion paths.

Known text surfaces to audit separately include opening narration,
dialogue and signs, item descriptions and prices, dialogue choices,
file selection/copy/erase, name entry, pause inventory, HUD and map,
title graphics, ending scenes and captions/credits. This first pass
maps the dialogue path. It leaves compressed UI assets and their
addresses pending. Reserve added LoROM banks for the new implementation.
The reimplementation at snesrev/zelda3 (45a149d8b4bb8098f53d1009f76e76e7d8b79bbf)
was used as a reference and the hook-site bytes were read from the supplied image.
