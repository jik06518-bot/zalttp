"""Render the observed HTTP results, retaining errors and redirects."""

import json, sys
from pathlib import Path

root = Path(__file__).resolve().parents[2] / "documentation"
records = json.loads(Path(sys.argv[1]).read_text())
by_url = {r["url"]: r for r in records}
hits = [r for r in by_url.values() if r["status"] == "200"]
out = [
    "# Sources and access checks",
    "",
    f"{len(hits)} of {len(by_url)} distinct page requests returned HTTP 200. HTTP success only establishes access to a page. The [manifest](../ASSET_MANIFEST.json) lists files actually read. Git resources were acquired by commit. Raw URLs in the manifest are commit permalinks derived from those checkouts, not individually probed requests.",
    "",
    "The moved Solarus pack now resolves on [GitLab](https://gitlab.com/solarus-games/resource-packs/solarus-alttp-pack). Flips redirects to Sir-Walrus. The working SNES sprite branch is testing. The unavailable maseya repository has no confirmed official replacement here. Sporchia and Archipelago are separate technical references.",
    "",
    "|Requested|HTTP|Result or redirect|",
    "|---|---|---|",
]
todo = [
    "# Manual downloads and blocked research",
    "",
    "No additional download is needed to play the upgrade with the specified Full ROM. Only the following research links failed. A missing URL or inaccessible listing does not prove an asset exists. No authentication or challenge was bypassed.",
    "",
    "If a page becomes accessible, check its author and rights. Keep third-party downloads out of Git. Place confirmed player ZSPR files under `input/characters/` and patches under `input/patches/`. For patches first identify the base and compare the affected ranges offline. For player sheets see [the local importer](GRAPHICS_DATABASE.md). Never patch Ultimate with an unknown IPS.",
    "",
    "|Resource or listing|Page|Reason|Priority / destination|",
    "|---|---|---|",
]
for u, r in by_url.items():
    result = (r["error"] or r["title"] or "no title").replace("|", "/").replace("\n", " ")
    if r["final"] != u:
        result += " → " + r["final"]
    out.append(f"|{u}|{r['status']}|{result}|")
    if r["status"] != "200":
        label = u.rstrip("/").split("/")[-1]
        if label in (
            "t1877-link-s-sword-animation-technical-data",
            "t1903-knight-link",
            "f39-sprites",
            "sprite_preview",
            "sprites",
        ):
            priority = "High / input/characters or input/patches"
        elif "sprites-gfx" in u or "alttpr.com" in u or "mymm1" in u:
            priority = "Covered in part by the pinned sprite collections"
        else:
            priority = "Reference / input/patches"
        todo.append(f"|{label}|{u}|{result}|{priority}|")
todo += [
    "",
    "No reliable filename or direct attachment was visible for those failed pages. For the old sprite index use the [working source tree](https://github.com/snesrev/sprites-gfx/tree/testing/snes/zelda3/link/sheets). The two guessed Zeldix hack links are unverified. No official individual patch was established for Parallel Remodel, Goddess of Wisdom, Conker’s High Rule Tail or A Link to the Islands.",
]
(root / "SOURCE_LINKS.md").write_text("\n".join(out) + "\n")
(root / "MANUAL_DOWNLOADS.md").write_text("\n".join(todo) + "\n")
