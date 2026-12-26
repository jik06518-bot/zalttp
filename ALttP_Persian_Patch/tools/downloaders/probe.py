"""Cache reference pages locally. A successful HTTP request alone cannot verify a resource."""

import concurrent.futures, hashlib, json, re, subprocess, sys
from pathlib import Path

root = Path(sys.argv[1])
root.mkdir(parents=True, exist_ok=True)


def fetch(url):
    key = hashlib.sha256(url.encode()).hexdigest()[:16]
    path = root / key
    log = path.with_suffix(".json")
    if log.exists() and path.exists():
        return json.loads(log.read_text())
    p = subprocess.run(
        [
            "curl",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "-LsS",
            "--max-time",
            "25",
            "--max-filesize",
            "10000000",
            "-w",
            "%{http_code} %{url_effective}",
            "-o",
            str(path),
            url,
        ],
        capture_output=True,
        text=True,
    )
    code, _, resolved = p.stdout.partition(" ")
    b = path.read_bytes() if path.exists() else b""
    title = re.search(rb"<title[^>]*>(.*?)</title>", b, re.I | re.S)
    info = dict(
        url=url,
        status=code,
        final=resolved,
        title=" ".join(title[1].decode(errors="ignore").split())[:140] if title else "",
        error=p.stderr.strip(),
        size=len(b),
        sha256=hashlib.sha256(b).hexdigest() if b else None,
        key=key,
    )
    log.write_text(json.dumps(info))
    return info


urls = Path(__file__).with_name("sources.txt").read_text().splitlines()
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    records = list(pool.map(fetch, urls))
(root / "pages.json").write_text(json.dumps(records, indent=2))
for i, r in enumerate(records):
    print(i, r["status"], r["size"], r["title"][:68])
