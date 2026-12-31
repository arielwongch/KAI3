"""A23. Compare three pair rankings crossed with two within-pair selectors."""
import csv
from statistics import mean

from experiments.ranking.ScoreRanking import verified, a5, a14, mp, render, lm, DEST as SOURCE

DEST = SOURCE.parents[1] / "2026-12-26" / "message-ranking"


def ranks(pool, scores):
    return {j: k for k, j in enumerate(sorted(pool, key=lambda i: -scores[i]), 1)}


def rankings(pool, pairs, whole, turns):
    # A singleton has exactly the same input for both scoring methods.
    maximum = {j: whole[j] if len(pairs[j]) == 1 else
               max(turns[f"{j}.0"], turns[f"{j}.1"]) for j in pool}
    first, second = ranks(pool, whole), ranks(pool, maximum)
    fused = {j: 1 / (60 + first[j]) + 1 / (60 + second[j]) for j in pool}
    return dict(pair=whole, maximum=maximum, fusion=fused)


def hits(missing, order, owner, k):
    return sum(i in owner and order[owner[i]] <= k for i in missing)


def evaluate(case, entries, pairs, pool, packs, data, tok):
    key = case["question_id"]
    scores = rankings(pool, pairs, data["pair"]["scores"], data["turn"]["scores"])
    proposals = {(name, member): a14.rerank(pack, pool, logits, None)
                 for name, logits in scores.items() for member, pack in packs.items()}
    # Use labels only after all six contexts have been chosen.
    gold = a5.marked_ids(case)
    prior = set(packs["overlap"].base["ids"])
    owner = {mp.ident(e): j for j in pool for e in pairs[j]}
    assert prior.isdisjoint(owner)
    missing = gold - prior
    order = {name: ranks(pool, s) for name, s in scores.items()}
    traces = []
    for pos, entry in enumerate(entries):
        i = mp.ident(entry)
        if i in missing:
            traces.append(dict(key=key, position=pos, pair_index=owner.get(i, ""),
                               **{name: r.get(owner.get(i), "") for name, r in order.items()}))
    rows = []
    for (name, member), row in proposals.items():
        ids = set(row["ids"])
        added = ids - prior
        reference = set(proposals["pair", member]["ids"])
        reader = tok.count(render(entries, row["ids"]))
        assert 0 < reader <= 3200 and row["tokens"] <= 3200 and row["incoming"] <= 800
        assert len(added) == len(row["added"]) <= 2
        assert {owner[i] for i in added} == set(row["added"])
        rows.append(dict(key=key, kind=case["question_type"], ranking=name, member=member,
                         required=len(gold), missing=len(missing), available=len(missing & owner.keys()),
                         top2=hits(missing, order[name], owner, 2),
                         top5=hits(missing, order[name], owner, 5),
                         selected=sum(owner.get(i) in row["added"] for i in missing),
                         recovered=len(added & gold), evicted=len((prior & gold) - ids),
                         found=len(ids & gold), complete=int(gold <= ids),
                         won=int(gold <= ids and not gold <= reference),
                         lost=int(gold <= reference and not gold <= ids),
                         changed=int(ids != reference), incoming=row["incoming"], reader=reader,
                         picked=" ".join(map(str, row["added"])), context=lm.sha(row["ids"])))
    timing = dict(key=key, device=data["device"], pool=len(pool),
                  singletons=sum(len(pairs[j]) == 1 for j in pool),
                  pair_s=data["pair"]["seconds"], turn_s=data["turn"]["seconds"])
    return rows, traces, timing


def write(name, rows):
    with (DEST / name).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    tok = a5.get_provider_tokenizer()
    rows, clues, timings = [], [], []
    for args in verified(tok):
        batch, trace, timing = evaluate(*args, tok)
        rows.extend(batch)
        clues.extend(trace)
        timings.append(timing)
    assert len(rows) == 252 and len(clues) == 22 and len(timings) == 42
    summary = []
    for name, member in dict.fromkeys((r["ranking"], r["member"]) for r in rows):
        batch = [r for r in rows if (r["ranking"], r["member"]) == (name, member)]
        assert len({r["key"] for r in batch}) == len(batch) == 42
        totals = {k: sum(r[k] for r in batch) for k in
                  ("missing", "available", "top2", "top5", "selected", "recovered", "evicted",
                   "found", "complete", "won", "lost", "changed")}
        if name == "pair":
            assert totals["complete"] == 31
            assert totals["found"] == (54 if member == "overlap" else 52)
        summary.append(dict(ranking=name, member=member, **totals,
                            mean_reader=round(mean(r["reader"] for r in batch), 2)))
    DEST.mkdir(exist_ok=True)
    write("summary.csv", summary)
    write("cases.csv", rows)
    write("clues.csv", clues)
    write("timing.csv", timings)
    print("Mean seconds", mean(t["pair_s"] for t in timings), mean(t["turn_s"] for t in timings))
    print("Singletons", sum(t["singletons"] for t in timings))


if __name__ == "__main__":
    main()
