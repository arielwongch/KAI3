"""C7. Reuse the C6 packer without additional lexical queries."""
import csv
import sys
from functools import lru_cache

from experiments.event_retrieval import EventPackingAudit as audit
from experiments.event_retrieval.EventPacking import choose, coverage, split

DEST = audit.DEST.parent/"c7"
MODES = ("always", "pack", "one6", "pair12", "one12")


def single(pool, visible, scores, cost, remaining):
    if visible.count(1.0) != 1:
        return []
    side = 1 - visible.index(1.0)
    possible = [j for j in pool if cost(j) <= remaining and scores(j)[side] > 0]
    return [max(possible, key=lambda j: scores(j)[side])] if possible else []


def orders(question, full, prefix, words, cost, remaining, search):
    sides = split(question)
    choices = {m: [] for m in MODES}
    visible = ()
    if sides:
        visible = tuple(coverage(s, prefix) for s in sides)

        @lru_cache(None)
        def scores(i):
            return tuple(coverage(s, [words(i)]) for s in sides)

        for depth, pair in [(6, "pack"), (12, "pair12")]:
            pool = full[:depth]
            choices[pair] = choose(pool, pool, scores, cost, remaining)
            choices[f"one{depth}"] = single(pool, visible, scores, cost, remaining)
    orders = {m: list(dict.fromkeys(chosen + full)) for m, chosen in choices.items()}
    return orders, choices, visible, None, []


def save(name, rows):
    with (DEST/name).open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    tok = audit.archive.get_provider_tokenizer()
    manifest = audit.read(audit.C3/"cohort.json")
    path = audit.archive.lp.DATA/"longmemeval_s_cleaned.json"
    assert manifest["source"] == audit.sha256(path.read_bytes()).hexdigest()
    with (audit.DEST/"cases.csv").open(encoding="utf8") as f:
        prior = {(r["key"],r["mode"]):r for r in csv.DictReader(f) if r["mode"] in ("always","pack")}
    rows = []
    for job in audit.transfer():
        batch, _ = audit.evaluate(job, tok, manifest, policy=sys.modules[__name__])
        for r in batch:
            if r["mode"] in ("always", "pack"):
                ref = prior.pop((r["key"], r["mode"]))
                assert all(str(r[k]) == ref[k] for k in ("packed","prefix","complete","tokens","found"))
            assert r["calls"] == 1 and r["tokens"] <= 3200
        rows.extend(batch)
    assert not prior and len(rows) == 180
    results = []
    for group in ("all", *audit.GROUPS):
        subset = [r for r in rows if group in ("all", r["group"])]
        base = {r["key"]:r for r in subset if r["mode"] == "always"}
        for mode in MODES:
            arm = [r for r in subset if r["mode"] == mode]
            diff = [r["complete"] - base[r["key"]]["complete"] for r in arm]
            results.append(dict(group=group, mode=mode, n=len(arm), wins=diff.count(1),
                                losses=diff.count(-1), **{k:sum(r[k] for r in arm)
                                for k in ("complete","found","chosen","changed","tokens")}))
    save("cases.csv", rows)
    save("summary.csv", results)
    print("Verified 180 contexts and 72 C6 controls")


if __name__ == "__main__":
    main()
