# Tests • RetroGameFA Ultimate v1

| Check | Observed result |
|---|---|
| Clean USA 777AAC2F → Persian Full C6D36766 → Ultimate B7A75263 | Pass. Flips reapplied the upgrade. The local one-step USA BPS produced identical bytes |
| Rebuild with Asar | Pass after formatting. 4,194,304 bytes, valid ROM checksum and complement |
| Independent BPS validation | All 67 optional presets reproduced the requested initial value and SNES checksum. They were not individually played |
| Source integrity | Original SPC ranges, first 19 sheets and palettes and dedicated keyboard assets match their expected inputs |
| Snes9x libretro 8dc2d19, Linux | Extended graphics run passed. 130 screenshots, including the four Persian intro records, 22 file slots and opening-room renders, names, dialogues, inventory, file copy/erase, save/reload, dungeon map, cheat toggles, bunny, 16 ending scenes and credits |
| Snes9x 2010 libretro 7ed5736, Linux | Standard run passed. 37 screenshots, including name entry, appearance, pause, save/reload, intro and dialogue controls |
| Both appearance entry points | Checked BG3 map and tiles against the ROM for all 77 choices. Tested wrapping, cancel, confirm, reset, and retention across unload/reload with the same SRAM bytes. Native level bytes remained unchanged in the level-one equipment fixture |
| Sword usage | A fixture set normal post-introduction sword access and level-one gear. A held B input produced a swing after selecting non-default art. The test only changes fixture WRAM |
| Local importer | Slot 19 with user-supplied Dark Link, Persian caption and two menu views checked in Snes9x. Test patch excluded from release |

The first extended run caught a branch into a replaced instruction in the gear copy loop. Replacing the full loop fixed the intro hang. Both final runs reached the later dialogue fixtures. Saving a memory state from that early development build is unsupported.

Sampling a sprite in the bedroom does not validate every animation. No exhaustive traversals, all-skin movement and transformation matrix, full boss fights, Dark World playthrough, blocking collision measurements, frame-time benchmark, Android session, bsnes/Mesen run or console test. Tests use controller input plus deliberate emulator memory fixtures for inaccessible states.

```sh
python tools/validators/release.py usa.sfc
python tools/smoke.py /path/to/snes9x_libretro.so ultimate.sfc build/screens --graphics
python tools/smoke.py /path/to/snes9x2010_libretro.so ultimate.sfc build/older
```
