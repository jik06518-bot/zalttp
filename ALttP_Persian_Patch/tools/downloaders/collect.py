"""Cache pinned, public reference repositories without running downloaded software."""

from pathlib import Path
import json, subprocess, sys

repos = json.loads(Path(__file__).with_name("repositories.json").read_text())
root = Path(sys.argv[1])
root.mkdir(exist_ok=True, parents=True)
for key, (url, revision) in repos.items():
    folder = root / key
    if not folder.exists():
        subprocess.run(["git", "init", "-q", str(folder)], check=True)
        subprocess.run(
            ["git", "-C", str(folder), "remote", "add", "origin", url + ".git"], check=True
        )
    if not (folder / ".git").is_dir():
        raise SystemExit("Refusing to overwrite " + str(folder))

    def git(*args, **kwargs):
        return subprocess.run(
            ["git", "-C", str(folder), *args], capture_output=True, text=True, **kwargs
        )

    if git("rev-parse", "HEAD").stdout.strip() != revision:
        if git("status", "--porcelain").stdout:
            raise SystemExit("Dirty cache: " + key)
        git("fetch", "--depth=1", url + ".git", revision, check=True)
        git("checkout", "--detach", revision, check=True)
    if (
        git("rev-parse", "HEAD").stdout.strip() != revision
        or git("status", "--porcelain", "--untracked-files=no").stdout
    ):
        raise SystemExit("Revision mismatch: " + key)
    print(key, revision)
