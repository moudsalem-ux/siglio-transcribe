"""Offline WER/CER evaluation. No inference or external services required."""
import argparse
import json
import unicodedata
from pathlib import Path


def normalize(text: str, arabic_light: bool = False) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    if arabic_light:
        text = "".join(c for c in text if c != "ـ" and not ("\u0600" <= c <= "\u06ff" and unicodedata.category(c) == "Mn"))
        text = text.translate(str.maketrans("أإآٱى", "ااااي"))
    text = "".join(" " if unicodedata.category(c).startswith("P") else c for c in text)
    return " ".join(text.split())


def edit_distance(a, b):
    previous = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        row = [i]
        for j, y in enumerate(b, 1):
            row.append(min(row[-1] + 1, previous[j] + 1, previous[j-1] + (x != y)))
        previous = row
    return previous[-1]


def evaluate(rows, arabic_light=False):
    we = ce = words = chars = 0
    for row in rows:
        ref = normalize(row["reference"], arabic_light)
        hyp = normalize(row["hypothesis"], arabic_light)
        we += edit_distance(ref.split(), hyp.split()); words += len(ref.split())
        ce += edit_distance(list(ref), list(hyp)); chars += len(ref)
    return {"word_errors": we, "reference_words": words, "wer": we / words if words else None,
            "character_errors": ce, "reference_characters": chars, "cer": ce / chars if chars else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="JSONL records: reference and hypothesis")
    parser.add_argument("--arabic-light", action="store_true")
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.file.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        parser.error("No evaluation records")
    print(json.dumps(evaluate(rows, args.arabic_light), indent=2))


if __name__ == "__main__":
    main()
