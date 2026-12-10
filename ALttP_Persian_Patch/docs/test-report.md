# Preview validation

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

Hardware, other choice prompts and menus, the ending, and a full
playthrough remain unverified. Most text
still uses the source language. Do not treat this preview as a complete
translation.

## Expanded script

The 382-message build passed the Snes9x regression run. Two test-scene
fixtures exercised native dialogue controls: BCD value `$47` produced
the Persian digit tiles in left-to-right numeric order, and Down changed
the selected response in a translated two-option dialogue. Floating IPS
reproduced the built ROM byte-for-byte. The complete story and every
choice branch still need individual playthrough coverage.
