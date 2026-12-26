"""Validate all distributed stages and optional initializer patches against clean USA."""

from pathlib import Path
import sys, struct, json, hashlib
from zlib import crc32

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.patch_builder.ultimate import USA, FULL, V1, HOTFIX, ULTIMATE, KEYS, checked, customize, EXPANSION
from tools.patch import apply
from build import STOCK_AUDIO

source = checked(Path(sys.argv[1]).read_bytes(), USA)
full = checked(apply(source, (ROOT / "dist/ALttP_Persian_Full.bps").read_bytes()), FULL)
game = checked(apply(full, EXPANSION.read_bytes()), ULTIMATE)
if len(sys.argv) > 2:
    previous = checked(Path(sys.argv[2]).read_bytes(), V1)
    assert apply(previous, HOTFIX.read_bytes()) == game
    print("Ultimate v1 hotfix matches the Full upgrade")
for a, b in STOCK_AUDIO:
    assert game[a:b] == full[a:b] == source[a:b]
for i in range(19):
    bank = full[0x260F06 + i]
    assert game[0x260F06 + i] == bank
    p = (bank & 127) * 32768
    assert game[p : p + 0x7000] == full[p : p + 0x7000]
    o = 0x261000 + i * 128
    assert game[o : o + 124] == full[o : o + 124]
assert game[0x389000:0x38DA48] == full[0x389000:0x38DA48]
count = 0
for i, key in enumerate(KEYS):
    for n in range(1, game[0x302000 + i]):
        path = ROOT / "patches/modular" / key / f"{key}-{n:02}.bps"
        result = apply(game, path.read_bytes())
        assert result == customize(game, {key: n})
        assert struct.unpack_from("<H", result, 0x7FDE)[0] == sum(result) & 65535
        count += 1
for item in json.loads((ROOT / "ASSET_MANIFEST.json").read_text())["assets"]:
    if item["preview"]:
        assert (ROOT / item["preview"]).is_file()
    if item["integration"] == "Published":
        p = ROOT / item["direct"].split("/ALttP_Persian_Patch/")[1]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == item["sha256"]
print(
    f"USA -> Full -> {crc32(game):08X}, {count} profiles, audio, existing sheets, palettes and keyboard OK"
)
