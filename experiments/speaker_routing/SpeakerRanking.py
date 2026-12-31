"""A24. Change the scoring speaker only, retaining A17 keyword packing."""
import csv
from statistics import mean

from experiments.ranking.MessageRanking import DEST as A23, ranks, rankings, hits
from experiments.ranking.ScoreRanking import verified, a5, a14, mp, render, lm

DEST = A23.parent / "speaker-ranking"
GROUPS = {"single-session-preference": "preference", "temporal-reasoning": "temporal"}


def speaker_scores(pool, pairs, whole, turns, speaker):
    result = {}
    for j in pool:
        indices = [k for k, e in enumerate(pairs[j]) if e.metadata["speaker"] == speaker]
        if not indices or len(pairs[j]) == 1:
            result[j] = whole[j]
        else:
            result[j] = max(turns[f"{j}.{k}"] for k in indices)
    return result


def evaluate(case, entries, pairs, pool, packs, data, tok):
    whole, turns = data["pair"]["scores"], data["turn"]["scores"]
    maximum = rankings(pool, pairs, whole, turns)["maximum"]
    scores = dict(pair=whole, maximum=maximum)
    for speaker in ("user", "assistant"):
        scores[speaker] = speaker_scores(pool, pairs, whole, turns, speaker)
    pack = packs["overlap"]
    proposals = {m: a14.rerank(pack, pool, s, None) for m, s in scores.items()}
    orders = {m: ranks(pool, s) for m, s in scores.items()}
    winners = {}
    for j in pool:
        roles = {e.metadata["speaker"] for e in pairs[j]}
        assert roles <= {"user", "assistant"}
        if len(roles) == 2:
            u, a = scores["user"][j], scores["assistant"][j]
            winners[j] = "tie" if u == a else ("user" if u > a else "assistant")

    # Only diagnostics below use annotations and question types.
    key, kind = case["question_id"], case["question_type"]
    group = GROUPS.get(kind, "other")
    gold = a5.marked_ids(case)
    prior = set(pack.base["ids"])
    missing = gold - prior
    owner = {mp.ident(e): j for j in pool for e in pairs[j]}
    assert prior.isdisjoint(owner)
    reference = set(proposals["pair"]["ids"])
    role = {mp.ident(e): e.metadata["speaker"] for e in entries}
    rows, traces = [], []
    for pos, e in enumerate(entries):
        i = mp.ident(e)
        if i in missing:
            j = owner.get(i)
            traces.append(dict(key=key, group=group, position=pos, speaker=role[i],
                               pair_index="" if j is None else j, higher=winners.get(j, ""),
                               **{m: order.get(j, "") for m, order in orders.items()}))
    for m, row in proposals.items():
        ids = set(row["ids"])
        added = ids - prior
        reader = tok.count(render(entries, row["ids"]))
        assert 0 < reader <= 3200 and row["tokens"] <= 3200 and row["incoming"] <= 800
        assert len(added) == len(row["added"]) <= 2
        assert {owner[i] for i in added} == set(row["added"])
        stats = {}
        for speaker in ("user", "assistant"):
            marks = {i for i in gold if role[i] == speaker}
            stats[f"{speaker}_marks"] = len(marks)
            stats[f"{speaker}_found"] = len(marks & ids)
            stats[f"{speaker}_added"] = sum(role[i] == speaker for i in added)
        rows.append(dict(key=key, group=group, kind=kind, ranking=m, required=len(gold),
                         missing=len(missing), available=len(missing & owner.keys()),
                         top2=hits(missing, orders[m], owner, 2),
                         top5=hits(missing, orders[m], owner, 5),
                         selected=sum(owner.get(i) in row["added"] for i in missing),
                         recovered=len(added & gold), evicted=len((prior & gold) - ids),
                         found=len(ids & gold), complete=int(gold <= ids),
                         won=int(gold <= ids and not gold <= reference),
                         lost=int(gold <= reference and not gold <= ids),
                         changed=int(ids != reference), incoming=row["incoming"], reader=reader,
                         context=lm.sha(row["ids"]), **stats))
    audit = dict(key=key, group=group, pool=len(pool), mixed=len(winners),
                 **{s: list(winners.values()).count(s) for s in ("user", "assistant", "tie")})
    return rows, traces, audit


def write(name, rows):
    with (DEST / name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    with (A23 / "cases.csv").open(encoding="utf8") as f:
        controls = {(r["key"], r["ranking"]): r for r in csv.DictReader(f)
                    if r["member"] == "overlap" and r["ranking"] in ("pair", "maximum")}
    tok = a5.get_provider_tokenizer()
    rows, traces, audits = [], [], []
    for args in verified(tok):
        batch, clues, audit = evaluate(*args, tok)
        for row in batch:
            if row["ranking"] in ("pair", "maximum"):
                old = controls.pop((row["key"], row["ranking"]))
                for field in ("context", "reader", "found", "evicted", "top2", "top5"):
                    assert str(row[field]) == old[field]
        rows.extend(batch)
        traces.extend(clues)
        audits.append(audit)
    assert not controls and len(rows) == 168 and len(traces) == 22
    summary = []
    for group in ("all", "preference", "temporal", "other"):
        for mode in ("pair", "maximum", "user", "assistant"):
            batch = [r for r in rows if r["ranking"] == mode and group in ("all", r["group"])]
            totals = {k: sum(r[k] for r in batch) for k in rows[0]
                      if k not in ("key", "group", "kind", "ranking", "context", "reader", "incoming")}
            summary.append(dict(group=group, ranking=mode, n=len(batch), **totals,
                                mean_reader=round(mean(r["reader"] for r in batch), 2)))
    DEST.mkdir(exist_ok=True)
    write("summary.csv", summary)
    write("cases.csv", rows)
    write("clues.csv", traces)
    write("speaker-scores.csv", audits)


if __name__ == "__main__":
    main()
