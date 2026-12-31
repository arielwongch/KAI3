"""A25. Cross pair and user ranking with keyword and user-first selection."""
import csv
from statistics import mean

from experiments.ranking.ScoreRanking import verified, a5, a10, a14, mp, render, lm
from experiments.speaker_routing.SpeakerRanking import DEST as A24, GROUPS, ranks, speaker_scores

DEST = A24.parent / "user-first"


def user_first(pair, keyword):
    """Keep the keyword winner on same-role ties or when there is no user."""
    if keyword.metadata["speaker"] == "user":
        return keyword
    return next((e for e in pair if e.metadata["speaker"] == "user"), keyword)


def member_view(pairs, pool, keyword):
    view = list(pairs)
    for j in pool:
        view[j] = [user_first(pairs[j], keyword.pairs[j][0])]
    return view


def evaluate(case, entries, pairs, pool, packs, data, tok):
    base = packs["overlap"]
    view = member_view(pairs, pool, base)
    choices = dict(keyword=base, user=a10.Pack(view, base.original, case["question"], tok, "session_index"))
    assert choices["user"].base == base.base
    whole, turns = data["pair"]["scores"], data["turn"]["scores"]
    scores = dict(pair=whole, user=speaker_scores(pool, pairs, whole, turns, "user"))
    orders = {k: ranks(pool, s) for k, s in scores.items()}
    proposals = {(rank, member): a14.rerank(pack, pool, s, None)
                 for rank, s in scores.items() for member, pack in choices.items()}

    # No evidence annotations or question types enter any of the four decisions.
    key, kind = case["question_id"], case["question_type"]
    gold = a5.marked_ids(case)
    prior = set(base.base["ids"])
    owner = {mp.ident(e): j for j in pool for e in pairs[j]}
    assert prior.isdisjoint(owner)
    pos = {mp.ident(e): i for i, e in enumerate(entries)}
    role = {mp.ident(e): e.metadata["speaker"] for e in entries}
    missing = gold - prior
    reference = set(proposals["pair", "keyword"]["ids"])
    rows, traces = [], []
    for (rank, member), row in proposals.items():
        pack = choices[member]
        ids = set(row["ids"])
        added = ids - prior
        reader = tok.count(render(entries, row["ids"]))
        assert 0 < reader <= 3200 and row["tokens"] <= 3200 and row["incoming"] <= 800
        assert len(added) == len(row["added"]) <= 2
        assert added == {mp.ident(pack.pairs[j][0]) for j in row["added"]}
        offered = {mp.ident(pack.pairs[j][0]) for j in pool}
        same_rank = set(proposals[rank, "keyword"]["ids"])
        common = dict(key=key, group=GROUPS.get(kind, "other"), kind=kind, ranking=rank, member=member)
        for i in sorted(missing, key=pos.get):
            j = owner.get(i)
            offer = mp.ident(pack.pairs[j][0]) if j is not None else None
            traces.append(dict(**common, position=pos[i], speaker=role[i],
                               pair_index=j, rank=orders[rank].get(j),
                               offered_position=pos.get(offer), offered_speaker=role.get(offer),
                               offered_cost=pack.cost(j) if offer is not None else None,
                               matched=int(i in offered), accepted=int(j in row["added"]),
                               recovered=int(i in added)))
        evicted = (prior & gold) - ids
        stats = {}
        for speaker in ("user", "assistant"):
            marks = {i for i in gold if role[i] == speaker}
            stats[speaker + "_found"] = len(marks & ids)
            stats[speaker + "_added"] = sum(role[i] == speaker for i in added)
        rows.append(dict(**common, required=len(gold), missing=len(missing),
                         offered=len(missing & offered), recovered=len(added & gold),
                         evicted=len(evicted), found=len(ids & gold), complete=int(gold <= ids),
                         won=int(gold <= ids and not gold <= reference),
                         lost=int(gold <= reference and not gold <= ids),
                         member_win=int(gold <= ids and not gold <= same_rank),
                         member_loss=int(gold <= same_rank and not gold <= ids),
                         evicted_positions=" ".join(map(str, sorted(pos[i] for i in evicted))),
                         incoming=row["incoming"], reader=reader, context=lm.sha(row["ids"]), **stats))
    return rows, traces


def write(name, rows):
    with (DEST / name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    with (A24 / "cases.csv").open(encoding="utf8") as f:
        controls = {(r["key"], r["ranking"]): r for r in csv.DictReader(f)
                    if r["ranking"] in ("pair", "user")}
    tok = a5.get_provider_tokenizer()
    rows, traces = [], []
    for args in verified(tok):
        batch, clues = evaluate(*args, tok)
        for row in batch:
            if row["member"] == "keyword":
                old = controls.pop((row["key"], row["ranking"]))
                for field in ("context", "reader", "incoming", "found", "evicted", "complete"):
                    assert str(row[field]) == old[field]
        rows.extend(batch)
        traces.extend(clues)
    assert not controls and len(rows) == 168 and len(traces) == 88
    summary = []
    for group in ("all", "preference", "temporal", "other"):
        for rank, member in dict.fromkeys((r["ranking"], r["member"]) for r in rows):
            batch = [r for r in rows if (r["ranking"], r["member"]) == (rank, member)
                     and group in ("all", r["group"])]
            totals = {k: sum(r[k] for r in batch) for k in
                      ("required", "missing", "offered", "recovered", "evicted", "found", "complete",
                       "won", "lost", "member_win", "member_loss", "user_found", "assistant_found",
                       "user_added", "assistant_added")}
            summary.append(dict(group=group, ranking=rank, member=member, n=len(batch), **totals,
                                mean_incoming=round(mean(r["incoming"] for r in batch), 2),
                                mean_reader=round(mean(r["reader"] for r in batch), 2)))
    DEST.mkdir(exist_ok=True)
    write("summary.csv", summary)
    write("cases.csv", rows)
    write("clues.csv", traces)


if __name__ == "__main__":
    main()
