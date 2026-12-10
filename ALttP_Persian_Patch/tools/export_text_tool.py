"""Generate a standalone local browser tool without including any game script."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build import ROOT, SHA1
from tools import script
from tools.translation_pack import HEADER, SCOPE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    config = {
        "sha1": SHA1,
        "starts": script.STARTS,
        "count": script.MESSAGE_COUNT,
        "dictionary": script.DICTIONARY,
        "glyphs": script.GLYPHS,
        "commands": script.COMMAND_NAMES,
        "arguments": sorted(script.ARGUMENTS),
        "header": HEADER,
        "glossary": (ROOT / "translation/glossary.md").read_text(encoding="utf-8"),
        "scope": SCOPE,
        "translated": sorted(map(int, json.loads(
            (ROOT / "translation/dialogue.json").read_text(encoding="utf-8")
        ))),
    }
    template = (ROOT / "tools/export-text.html.in").read_text(encoding="utf-8")
    page = template.replace("__EXTRACTOR_CONFIG__", json.dumps(config, ensure_ascii=False))
    output = args.output / "ALttP_Text_Extractor.zip"
    with ZipFile(output, "w") as archive:
        archive.writestr(ZipInfo("ALttP_Text_Extractor.html"), page, compress_type=ZIP_DEFLATED)
    print(output)


if __name__ == "__main__":
    main()
