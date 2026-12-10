# Preview validation

- Verified the user-supplied USA 1.0 source by size, CRC32 and SHA-1.
- Extracted 397 dialogue slots. Compared every decoded slot with the
  independent snesrev/zelda3 extractor.
- Checked image fit and preserved control bytes for the 77 enabled
  translations. Assembled a 2 MiB ROM and validated its header checksum.
- Reapplied the BPS and verified byte identity with the assembled image.
- Ran the Snes9x libretro core at revision
  `8dc2d19ce32e9037134c2a115b02432c861a17d9`. The smoke test
  verified live tile data for each of the four opening cutscenes and
  for Zelda's first telepathic message. Compared a partially drawn intro line
  with its completed bitmap to verify that the rightmost columns appear first. Controller input created a save
  file, dismissed and scrolled the Persian message, and reached gameplay
  and the following untranslated dialog. It walked outside, checked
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

Hardware, other choice prompts and menus, the ending, and a full
playthrough remain unverified. Most text
still uses the source language. Do not treat this preview as a complete
translation.
