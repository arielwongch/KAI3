"""Join the hidden answer grades to their verified reader contexts."""
from collections import Counter
import re

from experiments.evaluation.ConciseReview import labels, rows
from experiments.reader.PromptFactors import CACHE, DEST, PROMPTS, export, read, main as replay


def cited_ids(text):
    return set(re.findall(r"\| (D\d+:\d+)\]", text))


def changes(outcomes, control, treatment):
    before, after = outcomes[control], outcomes[treatment]
    return dict(control=control, treatment=treatment, gains=len(after-before),
                losses=len(before-after), net=len(after)-len(before),
                gained=" ".join(sorted(after-before)), lost=" ".join(sorted(before-after)))


def main():
    replay(False)
    packet = read(CACHE/"blind.json")
    contexts = read(CACHE/"contexts.json")
    codes = {c: p["question"] for p in packet for c in p["choices"]}
    cases = rows(DEST/"cases.csv")
    assert set(codes) == {r["code"] for r in cases}
    grades = labels(rows(DEST/"grades.csv"), "grade", set(codes), {"full","partial","wrong","ambiguous"})
    full = {k for k,v in grades.items() if v=="full"}
    sources = rows(DEST/"support.csv")
    checks = labels(sources, "decision", full, {"supported","unverified","contradicted"})
    for r in sources:
        available = cited_ids(contexts[codes[r["code"]]])
        cited = set(r["turns"].split())
        if not cited <= available or (not cited and r["decision"] != "unverified"):
            raise ValueError(f"Invalid source IDs for {r['code']}")
    review = [dict(key=r["key"], mode=r["mode"], code=r["code"], grade=grades[r["code"]],
                   support=checks.get(r["code"],"unchecked")) for r in cases]
    outcomes, summary = {}, []
    for mode in PROMPTS:
        batch = [r for r in review if r["mode"] == mode]
        assert len({r["key"] for r in batch}) == len(batch) == 20
        outcomes[mode] = {r["key"] for r in batch if r["support"]=="supported"}
        totals = Counter(r["grade"] for r in batch)
        summary.append(dict(mode=mode,supported_full=len(outcomes[mode]),
                            **{k:totals[k] for k in ("full","partial","wrong","ambiguous")}))
    pairs = [("original",m) for m in PROMPTS if m!="original"]
    pairs += [("neutral","value"),("check","both"),("neutral","check"),("value","both")]
    export("review.csv",review)
    export("grades_by_prompt.csv",summary)
    export("changes.csv",[changes(outcomes,*pair) for pair in pairs])


if __name__ == "__main__":
    main()
