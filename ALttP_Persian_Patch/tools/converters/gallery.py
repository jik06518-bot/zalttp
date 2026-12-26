"""Local HTML search over the verified manifest. No remote scripts or art."""

from pathlib import Path
from html import escape
import json

ROOT = Path(__file__).resolve().parents[2]
assets = json.loads((ROOT / "ASSET_MANIFEST.json").read_text())["assets"]
entries = sorted(
    (x for x in assets if x["format"] == "ZSPR" and "colors" in x),
    key=lambda x: x["name"].casefold(),
)
page = [
    """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RetroGameFA · Player sheets</title>
<style>body{margin:0;background:#091325;color:#ecf6ff;font:16px system-ui}main{max-width:1100px;margin:auto;padding:24px}
input{background:#142642;color:white;padding:14px;border:1px solid #5989ad;border-radius:8px;width:92%;font:inherit}
section{margin-top:18px;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:12px}
article{background:#162a45;border-radius:12px;padding:16px}a{color:#70edd7}h1{font-weight:600}p,small{color:#bccde2}b{display:block;margin-bottom:6px}
i{display:inline-block;width:6.66%;height:20px}em{color:#ffdc84;font-style:normal}img{display:block;width:100%;image-rendering:pixelated}</style>
<main><em>RetroGameFA / SNES</em><h1>Player sheets</h1>
<p>Colors from the first 15 BGR555 entries. An entry is a file, not a guarantee of complete animation coverage or redistribution rights. Slots indicate exact installed data matches.</p>
<input type="search" aria-label="Find a sheet" placeholder="Filter by name, author or slot" id="filter"><p id="count"></p><section>"""
]
for x in entries:
    page.append(
        "<article><b>" + escape(x["name"]) + "</b>" + escape(x["author"] or "Unknown") + "<p>"
    )
    for word in x["colors"]:
        rgb = "".join(f"{(word>>shift&31)*255//31:02x}" for shift in (0, 5, 10))
        page.append(f'<i style="background:#{rgb}"></i>')
    page.append("</p><em>" + escape(x["integration"]) + "</em><p>" + escape(x["license"]) + "</p>")
    if x["preview"]:
        page.append('<img alt="SNES preview" src="../' + escape(x["preview"]) + '">')
    page.append(
        '<a href="'
        + escape(x["source"])
        + '">Source</a> · <a href="'
        + escape(x["direct"])
        + '">ZSPR</a></article>'
    )
page.append("""</section></main><script>
const q=document.querySelector('#filter'),items=Array.from(document.querySelectorAll('article'));
function filter(){let n=0;for(const item of items){item.hidden=!item.textContent.toLowerCase().includes(q.value.toLowerCase());if(!item.hidden)n++}document.querySelector('#count').textContent=n+' records'}
q.addEventListener('input',filter);filter()</script></html>""")
(ROOT / "documentation/gallery.html").write_text("\n".join(page))
