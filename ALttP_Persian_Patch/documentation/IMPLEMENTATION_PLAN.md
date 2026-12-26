# Implementation status

**Shipped** — native menu under ظاهر, character and clothing preview, shared appearance preferences, reset and cancel, independent weapon and shield visual selection, themed dashboard, HUD, item, environment, main and auxiliary sprite palette controls, external profile composer, optional local player importer and acquisition tools.

**Partial** — all visual cards use small symbolic drawings except the character portrait. The weapon systems use native animation-compatible shapes and palette alternatives. Items share accent colors. Original icon geometry remains intact. World, NPC and effect settings transform particular palette families. The selection is not a replacement tileset, comprehensive sprite redraw or per-effect editor. Some parts of the game load their own colors. Water, lightning, bosses and special transformations can ignore a chosen tint. The initial profile only initializes preferences on a fresh save.

**Tested in v1.1** — Dark World warp and Mirror return for all 22 player slots. Checked both Moon Pearl states on the default slot and both pyramid dialogue branches.

**Next** — verify on Android EX+ with normal SRAM and cold starts. Test every custom sheet against a reproducible action capture set, including swimming, lifting, spin, damage, death and rabbit. Check the three shield levels, beam colors, armor pickups, room transitions, Light/Dark World, bosses and frame timing. Validate individual equipment graphics and detached world or boss sheets only with a confirmed base, permission and compatible compression and animation layout. Preserve the existing save IDs and first 19 skin records.

**Access gaps** — see [manual downloads](MANUAL_DOWNLOADS.md). The catalog is a snapshot of the inspected sources. It cannot establish that every fork, release, forum attachment or desired design was found.
