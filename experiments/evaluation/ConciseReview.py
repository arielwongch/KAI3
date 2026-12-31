"""Join the blinded concise-reader review after the automatic comparison is locked."""
from collections import Counter
import re

from experiments.reader.ConciseAnswers import CACHE, DEST, read, rows, table, tag, main as replay


def labels(records, field, expected, allowed):
    values = {r["code"]: r[field] for r in records}
    if set(values) != expected or len(records) != len(values) or set(values.values()) - allowed:
        raise ValueError(f"Check completeness, uniqueness and values for {field}")
    return values


def main():
    replay(False)  # Rebuild contexts and metrics from checked inputs, without generation.
    packet = read(CACHE/"blind.json")
    if tag(packet) != read(DEST/"answers.json")["packet"]:
        raise ValueError("Blind packet changed")
    contexts = read(CACHE/"contexts.json")
    codes = {c: p["question"] for p in packet for c in p["choices"]}
    sample = [r for r in rows(DEST/"cases.csv") if r["sample"]=="1"]
    assert len(sample)==40 and {r["code"] for r in sample} == set(codes)
    grades = labels(rows(DEST/"grades.csv"), "grade", set(codes), {"full","partial","wrong","ambiguous"})
    full = {k for k,v in grades.items() if v=="full"}
    sources = rows(DEST/"support.csv")
    checks = labels(sources, "decision", full, {"supported","unverified","contradicted"})
    for r in sources:
        available = set(re.findall(r"\| (D\d+:\d+)\]", contexts[codes[r["code"]]]))
        cited = set(r["turns"].split())
        if not cited or not cited <= available:
            raise ValueError(f"Invalid source IDs for {r['code']}")
    review = [dict(key=r["key"],mode=r["mode"],code=r["code"],grade=grades[r["code"]],
                   support=checks.get(r["code"],"unchecked"),f1=r["f1"]) for r in sample]
    table("review.csv", review)
    correct = {}
    for mode in ("fixed","concise"):
        batch = [r for r in review if r["mode"]==mode]
        assert len({r["key"] for r in batch}) == len(batch) == 20
        correct[mode] = {r["key"] for r in batch if r["support"]=="supported"}
        print(mode,Counter(r["grade"] for r in batch),len(correct[mode]),"supported full")
    print("Gains",sorted(correct["concise"]-correct["fixed"]))
    print("Losses",sorted(correct["fixed"]-correct["concise"]))


if __name__ == "__main__":
    main()
