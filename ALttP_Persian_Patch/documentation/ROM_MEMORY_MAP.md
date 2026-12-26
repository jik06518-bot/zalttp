# Ultimate v1.1 memory map

File positions are hexadecimal PC offsets without a copier header. CPU values use bank and address. The input is a 4 MiB FastROM LoROM with map byte 30, size byte 0C and 8 KiB battery SRAM. The expansion uses the same mapping and checksum scheme. No external chips or texture loaders are required.

| CPU or PC range | Use |
|---|---|
| PC 007FC0–007FDF | Existing title, mapping and checksum. Complement and checksum at 007FDC |
| PC 080000–086FFF | Inherited player sheet. No write for costume choice |
| PC 004FF3, 0050D2, 0051B1 | Split sprite sheet pointer tables used by inherited Zelda sheets 55 and 64 |
| PC 204000–2056FF | L/R prompt plus 22 streamed file captions |
| CC:8000–8EFF | Existing skin lookup, armor and glove loaders. Costume offset applies only to armor |
| PC 260F00, 261000 | FASK, 16-bit count, sheet banks then 128-byte color records |
| PC 262000–262870 | Inherited compressed NPC sheets. No new NPC geometry |
| PC 263000–267CFF | Seven 0B00-byte costume blocks, 22 records each. Rabbit colors remain at +90. Gloves use the original records |
| CD–D7 | Earlier custom 4bpp sheets. Duplicate art shares a bank |
| D8:8000–8C7F, D8:9000–907F | 25 HUD × equipment combinations, then two extra blade and guard palette pairs |
| D9:8000–BFFF | Eight portrait color sets, 2048-byte strides |
| D8–DC from D218 | Sparse mirrors of active tables in bank 1B. Normal, auxiliary, sword, shield, dungeon and outdoor palettes preserve source offsets |
| DD–DF at 8000–EFFF | Three independent player sheets, 7000 bytes each |
| E0:8000, A000, A020 | Dispatcher, limits and page offsets, ten initial profile bytes |
| E0:B000–E2FF | Card colors, tab themes, gear selectors and file palette reads |
| E1–E6, E7–F0 | Four 8192-byte pages per character bank, then existing cheat state maps |
| F1:8000, 9000 | Name-entry loader and keyboard. Keyboard asset bytes unchanged |
| F2–FF | 55 additional 2bpp cards. Four per bank, last slot unused |
| 70:0000–1DFF | Three 0500-byte saves and backups |
| 70:1FE0–1FE2 | Original skin ID and marker A5, temporary cheat flags |
| 70:1FE4–1FEC, 1FED–1FEE | Nine saved category IDs in UI order, RG marker. Range-checked on title. No per-save checksum change |
| 7F:1A40–1A5B | Dashboard controls, draft, category and confirmation flag |

## Video and execution

The original dispatcher hook at 80:8056 enters only on the stable file list or a paused inventory. The dashboard borrows 7F:1200–19FF and 7F:4000–57FF for backups. DMA channel 0 saves BG3 VRAM words 6000–63FF and 7000–7BFF plus the first 64 CGRAM bytes. A card has 6144 bytes of tiles and a 2048-byte map. While browsing, transfer 2048 bytes at VRAM word 7500, 1152 map bytes at 60A0 and 64 palette bytes. No extra OAM objects or animation timers are allocated. SNES limits of 128 sprites per frame, 32 sprites and 34 sprite slivers per scanline still apply.

Skin DMA at 80:8A01 chooses one source bank. Existing player animation offsets and hitboxes stay in place. At 80:D2D7 and 80:D317 only the index into native 3bpp sheets 5E/5F changes. The stock decompressor expands into 7E:9000 and 7E:9300, then transfers through the normal game path. Sword offsets are 000/120 and shield offsets 660/6F0/900. The four sword levels thus give two distinct shapes. Only three shield shapes are available.

Sword colors start at 9B:D630, shield at D648, shared HUD and item palettes at D660. 9B:EF36, EF51 and EF7D select the bank for existing color copies. 8E:D741 replaces a whole short copy loop, including its backward branch. 9B:F086 and F0AE select file-list colors. WRAM C300/C500 contain palette buffers, C6B2/C6B8 the active blade/guard colors, C6E2 armor. Player level bytes 7E:F359–F35B are read, never assigned by the appearance code. Auxiliary colors can affect multiple sprites and effects.

The armor copy at 8E:D72E and 9B:EE0B returns X=$0200, Y=$FFFF after writing 15 colors. The glove lookup at 9B:EE29 preserves X. These registers are part of the caller contract even when the visible palette is correct.
