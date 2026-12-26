# Tests • RetroGameFA Ultimate v1.1

| Check | Observed result |
|---|---|
| Clean USA 777AAC2F → Persian Full C6D36766 → Ultimate 3D8243C0 | Verified the files downloaded from commit cab63bc. Flips also produced identical bytes from the local one-step USA BPS and the public B7A75263 hotfix |
| Dark World regression | Reproduced a hang on both previous Persian editions during the no-Pearl bunny transformation. The same transition on English Redux completed. See [trace](PATCH_CONFLICTS.md) |
| 1.1 mountain and house area | Both cores passed warps with and without the Pearl and a controller-triggered Mirror return. Checked the resulting area, handler, bunny flags and bunny palette. Extended test repeated the no-Pearl mountain round trip across all 22 player slots with rotating clothing choices |
| 1.1 pyramid | Both cores reached both dialogue branches in separate post-Agahnim fixtures. Down input moved the player on the stairs after control returned. [Screenshots](README.md) |
| Rebuild with Asar | Pass after formatting. 4,194,304 bytes, valid ROM checksum and complement |
| Independent BPS validation | All 67 optional presets reproduced the requested initial value and SNES checksum. They were not individually played |
| Source integrity | Original SPC ranges, first 19 sheets and palettes and dedicated keyboard assets match their expected inputs |
| Snes9x libretro 8dc2d19, Linux | Extended graphics run passed. 136 screenshots, including the four Persian intro records, 22 file slots and opening-room renders, names, dialogues, inventory, file copy/erase, save/reload, dungeon map, cheat toggles, bunny, 16 ending scenes and credits |
| Snes9x 2010 libretro 7ed5736, Linux | Standard run passed. 43 screenshots, including name entry, appearance, pause, save/reload, intro and dialogue controls |
| Both appearance entry points | Checked BG3 map and tiles against the ROM for all 77 choices. Tested wrapping, cancel, confirm, reset, and retention across unload/reload with the same SRAM bytes. Native level bytes remained unchanged in the level-one equipment fixture |
| Sword usage | A fixture set normal post-introduction sword access and level-one gear. A held B input produced a swing after selecting non-default art. The test only changes fixture WRAM |
| Local importer (v1) | Slot 19 with user-supplied Dark Link, Persian caption and two menu views checked in Snes9x. Test patch excluded from release |

The first extended run caught a branch into a replaced instruction in the gear copy loop. Replacing the full loop fixed the intro hang. Both final runs reached the later dialogue fixtures. Saving a memory state from that early development build is unsupported.

The transition tests start with a normal exit from the house. The harness sets WRAM for the warp handler or the start of the post-fight sequence and advances the emulator through the actual transition. It does not navigate to the pad or defeat Agahnim. Each fixture restores the previous state. No fixture changes are written to the patch.

Sampling a sprite in the bedroom does not validate every animation. No exhaustive traversals, all-skin movement and transformation matrix, full boss fights, Dark World playthrough, blocking collision measurements, frame-time benchmark, Android session, bsnes/Mesen run or console test. Tests use controller input plus deliberate emulator memory fixtures for inaccessible states.

```sh
python tools/validators/release.py usa.sfc  # optional second argument: unmodified Ultimate v1 ROM
python tools/smoke.py /path/to/snes9x_libretro.so ultimate.sfc build/screens --graphics
python tools/smoke.py /path/to/snes9x2010_libretro.so ultimate.sfc build/older
```
