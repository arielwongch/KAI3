"""A22. Attribute the A17 keyword gap to pair choice and within-pair choice."""
import csv
from functools import lru_cache

from experiments.retrieval.EvidenceCeiling import best, witness, DEST as A18
from experiments.transfer.TransferReplay import CACHE, verified, a5, mp, render, lp, lm

DEST = A18.parent / "pair-attribution"


def plans(units, chosen, keyword, missing, cost):
    """One member per distinct pair. Skipping is allowed except for literal replay."""
    owner = {i: j for j in keyword for i in units[j]}
    assert all(i in units[j] for j, i in keyword.items())
    assert len(chosen) == len(set(chosen)) == 2
    fixed = {keyword[j] for j in chosen}
    assert len(fixed) == 2 and sum(map(cost, fixed)) <= 800
    # Unmarked additions cannot improve the objective when skipping is allowed.
    return dict(fixed=fixed,
                change_member=best(missing, units[chosen[0]] | units[chosen[1]], cost, 2, owner),
                change_pair=best(missing, set(keyword.values()), cost, 2, owner),
                change_both=best(missing, set(owner), cost, 2, owner))


def cause(counts, required):
    if counts["fixed"] == required:
        return "already_complete"
    if counts["change_both"] < required:
        return "beyond_pool_or_budget"
    if counts["change_member"] == required:
        return "member"
    if counts["change_pair"] == required:
        return "pair"
    return "both"


def analyze(case, entries, pack, row, baseline, previous):
    key = case["question_id"]
    scores = {int(k): v for k, v in lp.read(CACHE / f"{key}.json")["scores"].items()}
    pairs = a5.group(entries, "session_index")
    units = [{mp.ident(e) for e in p} for p in pairs]
    original = [units[j] for j in pack.original]
    prior = set(pack.base["ids"])
    assert prior.isdisjoint(set().union(*(units[j] for j in scores)))
    keyword = {j: mp.ident(pack.pairs[j][0]) for j in scores}
    chosen = row["added"]
    lookup = {mp.ident(e): e for e in entries}
    pos = {mp.ident(e): n for n, e in enumerate(entries)}
    cost = lru_cache(None)(lambda i: pack.tok.count(lookup[i].text) + 1)
    gold = a5.marked_ids(case)
    missing = gold - prior
    options = plans(units, chosen, keyword, missing, cost)
    assert options["fixed"] == set(row["ids"]) - prior
    ranks = sorted(scores, key=lambda j: -scores[j])
    counts, proofs, traces = {}, {}, []
    for mode, added in options.items():
        label = frozenset(added)
        if label not in proofs:
            proofs[label] = witness(entries, original, gold & prior, added, pack.tok)
        assert proofs[label] is not None, (key, mode)
        ids, raw = proofs[label]
        assert set(ids) - prior == added
        counts[mode] = len(gold.intersection(ids))
        assert counts[mode] == len(gold & prior) + len(added & gold)
        traces.append(dict(key=key, mode=mode, found=counts[mode],
                           complete=int(counts[mode] == len(gold)),
                           incoming=sum(map(cost, added)), raw=raw,
                           reader=pack.tok.count(render(entries, ids)),
                           added_positions=" ".join(map(str, sorted(pos[i] for i in added))),
                           context=lm.sha(ids)))
    assert counts["fixed"] == int(previous["found"])
    assert counts["change_both"] == int(baseline["pair2"])
    for mode in ("change_member", "change_pair"):
        assert counts["fixed"] <= counts[mode] <= counts["change_both"]
    result = dict(key=key, kind=case["question_type"], required=len(gold),
                  prior=len(gold & prior), **counts, cause=cause(counts, len(gold)))
    details = []
    for j, unit in enumerate(units):
        for i in sorted(unit & missing):
            details.append(dict(key=key, pair=j, position=pos[i], cost=cost(i),
                                in_pool=int(j in scores), selected=int(j in chosen),
                                keyword_match=int(keyword.get(j) == i),
                                rank=ranks.index(j)+1 if j in scores else ""))
    return result, traces, details


def write(name, rows):
    with (DEST / name).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    with (A18 / "cases.csv").open(encoding="utf8") as f:
        baseline = {r["key"]: r for r in csv.DictReader(f)}
    with (A18.parent / "fixed-eviction/cases.csv").open(encoding="utf8") as f:
        previous = {r["key"]: r for r in csv.DictReader(f) if r["mode"] == "oracle"}
    cases, proofs, details = [], [], []
    for args in verified(a5.get_provider_tokenizer()):
        key = args[0]["question_id"]
        result, traces, clues = analyze(*args, baseline[key], previous[key])
        cases.append(result)
        proofs.extend(traces)
        details.extend(clues)
    assert len(cases) == len({r["key"] for r in cases}) == 42
    assert len(proofs) == 168 and len(details) == 22
    summary = []
    for mode in dict.fromkeys(r["mode"] for r in proofs):
        rows = [r for r in proofs if r["mode"] == mode]
        summary.append(dict(mode=mode, complete=sum(r["complete"] for r in rows),
                            marks=sum(r["found"] for r in rows)))
    DEST.mkdir(exist_ok=True)
    write("summary.csv", summary)
    write("cases.csv", cases)
    write("witnesses.csv", proofs)
    write("missing.csv", details)
    print(summary)


if __name__ == "__main__":
    main()
