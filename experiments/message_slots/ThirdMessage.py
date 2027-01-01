"""A36. Rank optional user additions after A35 restoration without labels."""
from experiments.message_slots.SecondSlot import expand, mp, render, a10

MODES = ("terms", "sessions", "both", "gate", "both_gate")


def priority(mode, rank, overlap, novel, separate):
    if mode not in MODES:
        raise ValueError(mode)
    if mode in ("gate", "both_gate") and not (novel or (separate and overlap >= 2)):
        return None
    score = -rank
    if mode in ("terms", "both", "both_gate"):
        score += 2 * min(novel, 2)
    if mode in ("sessions", "both", "both_gate") and overlap and separate:
        score += 1.5
    return score


def select(entries, pairs, original, pool, whole, turns, first, restored, question, tok):
    units, _, _, scores = expand(pairs, original, pool, whole, turns)
    lookup = {mp.ident(e): e for e in entries}
    positions = {k: i for i, k in enumerate(lookup)}
    users = [mp.ident(units[i][0]) for i in sorted(scores, key=lambda i: -scores[i])
             if units[i][0].metadata["speaker"] == "user"][:4]
    prior = {mp.ident(e) for j in original for e in pairs[j]}
    kept = set(restored["ids"])
    incoming = kept - prior
    query = set(a10.a5.terms(question))

    def terms(i):
        return query.intersection(a10.a5.terms(a10.a9.spoken([lookup[i]])))

    covered = set().union(*(terms(i) for i in incoming))
    sessions = {lookup[i].metadata["session_index"] for i in incoming}
    trials, trace = {}, []
    if len(incoming) < 3:
        for rank, i in enumerate(users, 1):
            if i in kept or i in first["ids"]:
                continue  # A35 restoration already tried these.
            hit = terms(i)
            size = restored["incoming"] + tok.count(lookup[i].text) + 1
            d = dict(position=positions[i], rank=rank, overlap=len(hit), novel=len(hit-covered),
                     separate=int(lookup[i].metadata["session_index"] not in sessions),
                     incoming=size, reason="incoming_cap")
            trace.append(d)
            if size > 800:
                continue
            ids = [j for j in lookup if j in kept or j == i]
            raw = tok.count("\n\n".join(lookup[j].text for j in ids))
            reader = tok.count(render(entries, ids))
            if raw > 3200 or reader > 3200:
                d["reason"] = "raw_cap" if raw > 3200 else "reader_cap"
                continue
            d["reason"] = "feasible"
            trials[rank] = dict(ids=ids, tokens=raw, reader=reader, incoming=size)

    rows = {}
    for mode in MODES:
        options = {}
        for d in trace:
            score = priority(mode, d["rank"], d["overlap"], d["novel"], d["separate"])
            if d["rank"] in trials and score is not None:
                options[d["rank"]] = score
        winner = max(options, key=options.get, default=None)
        rows[mode] = trials.get(winner, restored)
        for d in trace:
            d[mode] = int(d["rank"] == winner)
    return rows, trace

