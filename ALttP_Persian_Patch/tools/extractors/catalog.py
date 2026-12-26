"""Inventory compatible art and reference patches by content. No ROM export."""

import gzip, hashlib, json, struct, sys, zlib
from pathlib import Path
from urllib.parse import quote
from PIL import Image
from io import BytesIO

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.skins import player_skin
from tools.skin_pack import read_ips
from tools.patch import apply
from tools.appearance import CATEGORIES, NAMES
from tools.patch_builder.ultimate import FULL, USA, ULTIMATE, checked

cache, clean, previous, game, pack = map(Path, sys.argv[1:])
base = checked(clean.read_bytes(), USA)
full = checked(previous.read_bytes(), FULL)
ultimate = checked(game.read_bytes(), ULTIMATE)
sources = json.loads((ROOT / "tools/downloaders/repositories.json").read_text())
redux = apply(base, (cache / "zalttp-redux/patches/Link to the Past Redux.bps").read_bytes())
sha = lambda b: hashlib.sha256(b).hexdigest()
records = {}
art = {}
conflicts = {}
local = cache / "extracted"
local.mkdir(exist_ok=True)


def register(b, filename, category, origin, direct, license, author=None):
    h = sha(b)
    if h in records:
        records[h]["mirrors"].append(dict(source=origin, direct=direct, filename=filename))
        return
    item = dict(
        name=filename,
        filename=filename,
        category=category,
        author=author,
        source=origin,
        direct=direct,
        format=filename.split(".")[-1].upper(),
        size=len(b),
        license=license,
        sha256=h,
        mirrors=[],
        compatibility="Not established",
        conversion="Review format and target before use",
        integration="Research only",
        preview=None,
        address=None,
    )
    records[h] = item
    return item


def ranges(a, b):
    result = []
    start = None
    for i, (old, new) in enumerate(zip(a, b)):
        if old != new:
            if start is None:
                start = i
        elif start is not None:
            result.append([start, i])
            start = None
    if start is not None:
        result.append([start, min(len(a), len(b))])
    if len(a) != len(b):
        result.append([min(len(a), len(b)), max(len(a), len(b))])
    return result


def compare(item, b, path):
    source = base
    if b.startswith(b"BPS1"):
        if struct.unpack_from("<I", b, len(b) - 12)[0] != zlib.crc32(base):
            item["compatibility"] = "Other base CRC. Not applied"
            return
        out = apply(base, b)
        item["compatibility"] = "USA 777AAC2F, BPS validated"
    elif b.startswith(b"PATCH"):
        if "Backups" in path.parts:
            item["compatibility"] = "Archived IPS, ambiguous revision. Not applied"
            return
        if "Optional" in path.parts or "REDUX" in path.name:
            source = redux
        item["compatibility"] = (
            f"IPS diagnostic only. Candidate base {zlib.crc32(source):08X}, no embedded CRC"
        )
        out = read_ips(source, b)
        size = max(len(source), len(out.rstrip(b"\0")))
        out = out[:size]
    else:
        return
    spans = ranges(source, out)
    overlaps = sum(
        full[i] != source[i] and full[i] != out[i]
        for a, e in spans
        for i in range(a, min(e, len(source), len(out)))
    )
    conflicts[item["sha256"]] = dict(
        filename=path.name,
        source_crc=f"{zlib.crc32(source):08X}",
        different_from_full_on_modified_source_bytes=overlaps,
        ranges=spans,
    )
    item["address"] = "documentation/ranges.json.gz#" + item["sha256"]
    item["conversion"] = "Manual extraction only. Do not stack"
    for kind, start, end in [
        ("character", 0x80000, 0x87000),
        ("sword", 0xDD630, 0xDD648),
        ("shield", 0xDD648, 0xDD660),
        ("hud", 0xDD660, 0xDD6E0),
    ]:
        if out[start:end] != source[start:end]:
            buf = out[start:end]
            (local / (item["sha256"] + "-" + kind + ".bin")).write_bytes(buf)
            item.setdefault("changed_regions", {})[kind] = sha(buf)


def sprite(item, b):
    try:
        sheet, pal = player_skin(b, bytes(124))
    except ValueError:
        item["compatibility"] = "Rejected ZSPR layout"
        return
    limit = struct.unpack_from("<I", b, 9)[0]
    fields = b[29:limit].decode("utf-16le", "ignore").split("\0")
    if len(fields) > 1:
        item["name"], item["author"] = fields[:2]
    item["compatibility"] = "ZSPR v1 player sheet, structural validation only"
    item["conversion"] = "Extract 0x7000 native 4bpp bytes and costume/glove table"
    item["sheet_sha256"] = sha(sheet)
    item["sheet_and_palette"] = sha(sheet + pal)
    art.setdefault(item["sheet_and_palette"], []).append(item["sha256"])
    (local / (item["sheet_and_palette"] + ".spr")).write_bytes(sheet + pal)
    item["colors"] = list(struct.unpack_from("<15H", pal))
    for i, bank in enumerate(ultimate[0x260F06 : 0x260F06 + 22]):
        p = (bank & 127) * 32768
        if (
            sheet == ultimate[p : p + 0x7000]
            and pal == ultimate[0x261000 + i * 128 : 0x261000 + i * 128 + 124]
        ):
            item.update(
                integration=f"Exact match, slot {i}",
                address=hex(p),
                preview=f"assets/previews/skin-{i}.png",
            )


for key, (repo, rev) in sources.items():
    folder = cache / key
    for path in sorted(folder.rglob("*")):
        ext = path.suffix.lower()
        if path.is_symlink() or ext not in (
            ".zspr",
            ".ips",
            ".bps",
            ".bin",
            ".pal",
            ".png",
            ".rdc",
        ):
            continue
        rel = path.relative_to(folder).as_posix()
        if ext not in (".zspr", ".ips", ".bps") and not (
            "snes/zelda3/link/" in rel or rel.startswith("code/gfx/")
        ):
            continue
        if ext in (".ips", ".bps") and not rel.startswith("patches/"):
            continue
        if ext == ".png" and "/icons/" not in rel and "/sheets/" not in rel:
            continue
        b = path.read_bytes()
        direct = (
            repo.replace("github.com", "raw.githubusercontent.com") + "/" + rev + "/" + quote(rel)
        )
        cat = (
            "characters"
            if ext == ".zspr"
            else "patches" if ext in (".bps", ".ips") else "reference"
        )
        for token in ("sword", "shield", "equipment", "agahnim", "subtitle", "palette"):
            if token in path.name.lower():
                cat = token
                break
        license = {
            "SpriteSomething-collections": "CC BY-SA 4.0 collection. Check underlying rights",
            "SpriteSomething": "CC BY-SA 4.0 project. Check underlying rights",
            "zalttp-redux": "GPL-3.0 project. No blanket permission for embedded art",
        }.get(key, "No verified art license. Do not redistribute")
        item = register(b, path.name, cat, repo + "/tree/" + rev, direct, license)
        if not item:
            continue
        if ext == ".zspr":
            sprite(item, b)
        elif ext == ".png":
            with Image.open(BytesIO(b)) as im:
                im.load()
                item["dimensions"] = im.size
                item["conversion"] = (
                    "Needs mapping and indexed SNES conversion. Editor icons are not animation sheets"
                )
        elif ext in (".ips", ".bps"):
            compare(item, b, path)
            if path.name == "Link to the Past Redux.bps":
                item.update(
                    author="ShadowOne333 and contributors", integration="Inherited Full base"
                )
for path in sorted(pack.rglob("*")):
    if path.suffix.lower() not in (".ips", ".bps"):
        continue
    b = path.read_bytes()
    item = register(
        b,
        path.name,
        "patches",
        "User-supplied archive",
        None,
        "Private input. No redistribution assumed",
    )
    if item:
        compare(item, b, path)
for path in sorted((ROOT / "patches").rglob("*.bps")):
    b = path.read_bytes()
    rel = path.relative_to(ROOT).as_posix()
    item = register(
        b,
        path.name,
        path.parent.name,
        "https://github.com/jik06518-bot/zalttp",
        "https://raw.githubusercontent.com/jik06518-bot/zalttp/main/ALttP_Persian_Patch/" + rel,
        "See documentation/LICENSES.md",
        "RetroGameFA",
    )
    if not item:
        continue
    item.update(
        compatibility=f"Input CRC {struct.unpack_from('<I',b,len(b)-12)[0]:08X}",
        integration="Published",
        conversion="Apply BPS once",
    )
    if path.parent.parent.name == "modular":
        key, n = path.stem.rsplit("-", 1)
        k = ["character"] + [v[0] for v in CATEGORIES]
        index = k.index(key)
        item.update(
            address=hex(0x302020 + index), name=path.stem if not index else NAMES[index - 1][int(n)]
        )
        if not index:
            item["preview"] = f"assets/previews/skin-{int(n)}.png"
    else:
        item["preview"] = "assets/previews/appearance-1.png"
conflicts["expansion"] = dict(
    filename="RetroGameFA-Ultimate-v1.1.bps", source_crc="C6D36766", ranges=ranges(full, ultimate)
)
(ROOT / "documentation/ranges.json.gz").write_bytes(
    gzip.compress((json.dumps(conflicts, separators=(",", ":")) + "\n").encode(), mtime=0)
)
out = dict(
    assets=list(records.values()),
    duplicates_by_sheet_and_palette=[v for v in art.values() if len(v) > 1],
    unique_player_payloads=len(art),
)
print(
    "unique records, sources including mirrors, player payloads, patch comparisons",
    len(records),
    sum(1 + len(i["mirrors"]) for i in records.values()),
    len(art),
    len(conflicts),
)

# A packed player resource here means 0x7000 sheet bytes + 124 palette
# bytes in that order. Only hashes and addresses of inherited art are published.
from tools.skin_pack import FULL_SKINS, SOURCES

labels = [
    "ریداکس",
    "کلاسیک",
    "فیروزه‌ای",
    "آتشی",
    "شب",
    *SOURCES.values(),
    *FULL_SKINS.values(),
    "نغمهٔ باد",
    "آدمک",
    "باب",
    "سواچی",
]
authors = [
    "Redux contributors",
    "Nintendo",
    "RetroGameFA",
    "RetroGameFA",
    "RetroGameFA",
    "ghillie",
    "Ninjagamer",
    "KeKeffect",
    None,
    None,
    None,
    None,
    None,
    "Vonyee",
    "Spiffy",
    "Pasta La Vista",
    "Jeffreygriggs2",
    "iBazly",
    "RetroGameFA, ghillie, cexlearning",
    "skovacs1",
    "kan",
    "Minnie Trethewey",
]
native = []
for i, name in enumerate(labels):
    addr = (ultimate[0x260F06 + i] & 127) * 32768
    color = 0x261000 + 128 * i
    data = ultimate[addr : addr + 0x7000] + ultimate[color : color + 124]
    matches = [x for x in records.values() if x.get("sheet_and_palette") == sha(data)]
    source = next((x for x in matches if x["author"] == authors[i]), None)
    native.append(
        dict(
            name=name,
            slot=i,
            author=authors[i],
            sha256=sha(data),
            size=len(data),
            format="SNES 4bpp + BGR555",
            category="characters",
            address=[hex(addr), hex(color)],
            source=source["source"] if source else "Inherited user-supplied Full",
            direct=source["direct"] if source else None,
            compatibility="Ultimate v1.1",
            integration="In game",
            preview=f"assets/previews/skin-{i}.png",
            conversion="Bank select and 128-byte palette stride",
            license=(
                source["license"] if i >= 19 else "Inherited. No standalone redistribution grant"
            ),
        )
    )
out["native_characters"] = native
(ROOT / "ASSET_MANIFEST.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
