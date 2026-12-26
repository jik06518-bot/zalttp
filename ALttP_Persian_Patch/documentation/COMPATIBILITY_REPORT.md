# Compatibility

| Input | Action |
|---|---|
| USA 1.0 headerless, 1 MiB, CRC32 777AAC2F | Apply the pinned Full BPS in dist, then the v1.1 upgrade. Alternatively use the local builder once |
| Full 4 MiB, CRC32 C6D36766 | Apply patches/combined/RetroGameFA-Ultimate-v1.1.bps |
| Ultimate 4 MiB, CRC32 B7A75263 | Apply patches/combined/RetroGameFA-v1-to-v1.1.bps |
| Ultimate 1.1, 4 MiB, CRC32 3D8243C0 | Play as-is. Optional presets and custom sheet replacements target this exact build |
| Other revisions, translations, Redux alone or copier header | Unsupported. Do not force a BPS source mismatch |

ROM SHA-256 is `fb9742090f5731e08e7fccd33fda3b4b80e1c93b78f1633ce32ab3dc40d854a1`. Upgrade patch SHA-256 is `f8ae268e9089908c01e51dec54bf19b374485d7d58976cce6aa90af6d9cbe478`.

The 364-byte v1 hotfix SHA-256 is `6dc102de37b7b8ef5f2785746efdda2f040f0287c20cf7a7b0d75154f71badff`. If you installed a v1 preset or imported custom sheets, start again with the unmodified Full ROM and apply the new upgrade, then rebuild your customizations.

Use normal battery saves. Copy the original .srm first and align its basename with the new ROM. Launch through the title screen. Preferences are global. An existing valid SRAM selection takes precedence over an optional initialization preset. Old savestates contain stale video and program state.

The output is a native FastROM LoROM. There is no PC runtime, special texture extension, custom CPU, or MSU dependency. Only the two desktop cores in [tests](TEST_RESULTS.md) were exercised. Snes9x EX+ is a target, unverified on Android.
