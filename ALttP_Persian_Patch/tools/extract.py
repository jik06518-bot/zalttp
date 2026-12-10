"""Export a local translator's TSV with all source slots and current translations."""
import argparse
import csv
import json
from pathlib import Path

from build import ROOT, load_rom
from tools.script import decode, iter_messages


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    args = parser.parse_args()
    rom = load_rom(args.rom)
    translated = json.loads((ROOT / "translation/dialogue.json").read_text(encoding="utf-8"))
    output = ROOT / "build/dialogue-local.tsv"
    output.parent.mkdir(exist_ok=True)
    with output.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter="\t")
        writer.writerow(("id", "speaker", "scene", "line_budget", "english", "persian", "notes"))
        for index, tokens in enumerate(iter_messages(rom)):
            writer.writerow((index, "", "", "168×16 px", decode(rom, tokens),
                             " | ".join(translated.get(str(index), [])), ""))
    print(output)
