"""Validate translated JSON and prepare a merge without overwriting authored lines."""
import argparse
import json
from pathlib import Path
import re

from PIL import ImageFont

from build import FONT, ROOT, control, encode_message, load_rom
from tools.script import iter_messages

MARKER = re.compile(r"(\[[^\[\]]+\])")
ICON = {
    "[Up]": "بالا", "[Down]": "پایین", "[Left]": "چپ", "[Right]": "راست",
    "[A]": "A", "[B]": "B", "[X]": "X", "[Y]": "Y",
}
NORMALIZE = str.maketrans("كي0123456789", "کی۰۱۲۳۴۵۶۷۸۹")


def script_tokens(text):
    """Keep control bytes separate from text and shape icons within their lines."""
    segment = ""
    for part in MARKER.split(text):
        if part in ICON:
            segment += ICON[part]
        elif MARKER.fullmatch(part):
            if segment.strip():
                yield segment.strip().translate(NORMALIZE)
            segment = ""
            yield part
        else:
            segment += part
    if segment.strip():
        yield segment.strip().translate(NORMALIZE)


def inspect_batch(source, current, supplied):
    font = ImageFont.truetype(str(FONT), 12)
    original = list(iter_messages(source))
    merged = dict(current)
    report = {}
    added = 0
    for key, entry in supplied.items():
        try:
            number = int(key)
            if str(number) != key or not 0 <= number < len(original):
                raise ValueError("Invalid message ID")
            if key in current:
                raise ValueError("Message already has an authored translation")
            if not isinstance(entry, dict) or not isinstance(entry.get("fa"), str):
                raise ValueError('Expected {"fa": "...", "notes": "..."}')
            tokens = list(script_tokens(entry["fa"]))
            authored_controls = b"".join(control(t) for t in tokens if t.startswith("["))
            original_controls = b"".join(t for t in original[number] if 0x67 <= t[0] < 0x7F)
            if authored_controls != original_controls:
                raise ValueError("Control commands differ from the original message")
            if not any(re.search(r"[آ-ی]", token) for token in tokens if not token.startswith("[")):
                raise ValueError("Message does not contain any Persian letters")
            encode_message(tokens, font)
        except ValueError as error:
            report[key] = {"reason": str(error), "submission": entry}
        else:
            merged[key] = tokens
            added += 1
    return merged, report, added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("translated_json", type=Path)
    args = parser.parse_args()
    source = load_rom(args.rom)
    current = json.loads((ROOT / "translation/dialogue.json").read_text(encoding="utf-8"))
    supplied = json.loads(args.translated_json.read_text(encoding="utf-8"))
    if isinstance(supplied, dict) and isinstance(supplied.get("messages"), dict):
        supplied = supplied["messages"]
    if not isinstance(supplied, dict):
        parser.error("Expected a JSON object keyed by message ID")
    merged, report, added = inspect_batch(source, current, supplied)
    output = ROOT / "build"
    output.mkdir(exist_ok=True)
    (output / "dialogue.review.json").write_text(
        json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "dialogue.needs-review.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"{added} eligible for merge; {len(report)} need review. Files written to {output}.")


if __name__ == "__main__":
    main()
