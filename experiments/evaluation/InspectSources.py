"""Inspect the frozen source packet locally without consulting method labels."""
import argparse
import json
import re
from pathlib import Path

CACHE = Path(__file__).resolve().parents[2] / "instance/d7a"


def groups():
    result = {}
    packet = json.loads((CACHE / "blind.json").read_text(encoding="utf8"))
    for code, item in packet.items():
        result.setdefault(item["question"], []).append((code, item))
    return list(result.items())


def inspect(question, items, pattern):
    print(question)
    turns = {}
    for j, (code, item) in enumerate(items):
        print(j, code, item["answer"])
        for text in item["context"].split("\n\n[session_"):
            text = text.removeprefix("[session_")
            if re.search(pattern, text, re.I):
                turns[text] = turns.get(text, "") + str(j)
    for text, present in turns.items():
        print(present, text.replace("\n", " "))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("filters", nargs="*", help="question-number=regex or question-number=.*")
    args = parser.parse_args()
    packet = groups()
    if not args.filters:
        for i, (q, items) in enumerate(packet):
            print(i, q)
    for spec in args.filters:
        i, regex = spec.split("=", 1)
        inspect(*packet[int(i)], regex)
