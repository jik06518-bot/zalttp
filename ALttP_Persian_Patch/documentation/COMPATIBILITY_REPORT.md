# Compatibility

| Input | Action |
|---|---|
| USA 1.0 headerless, 1 MiB, CRC32 777AAC2F | Apply the pinned Full BPS in dist, then the v1 upgrade. Alternatively use the local builder once |
| Full 4 MiB, CRC32 C6D36766 | Apply patches/combined/RetroGameFA-Ultimate-v1.bps |
| Ultimate 4 MiB, CRC32 B7A75263 | Play as-is. Optional presets and custom sheet replacements target this exact build |
| Other revisions, translations, Redux alone or copier header | Unsupported. Do not force a BPS source mismatch |

ROM SHA-256 is `529e564ea55b24367a63536a966ff7feddd472155db68852d5cd87051d273ece`. Upgrade patch SHA-256 is `f9c666fac691397432cb54420debc3c934caeab73ad68aec5dfc20550f39dea7`.

Use normal battery saves. Copy the original .srm first and align its basename with the new ROM. Launch through the title screen. Preferences are global. An existing valid SRAM selection takes precedence over an optional initialization preset. Old savestates contain stale video and program state.

The output is a native FastROM LoROM. There is no PC runtime, special texture extension, custom CPU, or MSU dependency. Only the two desktop cores in [tests](TEST_RESULTS.md) were exercised. Snes9x EX+ is a target, unverified on Android.
